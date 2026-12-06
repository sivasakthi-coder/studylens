"""Phase 3: Tamil / English speech-to-text with Whisper (used when YouTube has no captions).

Two backends:
  * "groq"  - fast, free tier, but the audio file must be under 25 MB (ffmpeg compresses it if installed)
  * "local" - faster-whisper on your own PC (no size limit, slower). pip install faster-whisper
"""
import os
import shutil
import subprocess
from pathlib import Path

from core import config
from core.youtube_transcript import clean_text

MAX_GROQ_MB = 24


class WhisperError(Exception):
    """Friendly message for the UI."""


def download_audio(url, video_id):
    try:
        import yt_dlp
    except ImportError:
        raise WhisperError("yt-dlp is not installed. Run:  pip install yt-dlp")
    outtmpl = str(config.AUDIO_DIR / f"{video_id}.%(ext)s")
    options = {"format": "bestaudio[ext=m4a]/bestaudio/best", "outtmpl": outtmpl, "quiet": True, "noplaylist": True}
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            return Path(ydl.prepare_filename(info))
    except Exception as error:
        raise WhisperError(f"Could not download the audio: {error}")


def _compress(path):
    """Mono 16 kHz 32 kbps mp3 is ~14 MB per hour. Needs ffmpeg."""
    if not shutil.which("ffmpeg"):
        return None
    out = path.with_suffix(".small.mp3")
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", str(path), "-ac", "1", "-ar", "16000", "-b:a", "32k", str(out)],
        capture_output=True,
    )
    return out if result.returncode == 0 and out.exists() else None


def _transcribe_groq(path, language):
    from core.llm_client import get_client, LLMError

    work = path
    size_mb = work.stat().st_size / 1048576
    compressed = None
    if size_mb > MAX_GROQ_MB:
        compressed = _compress(path)
        if compressed is None:
            raise WhisperError(
                f"Audio is {size_mb:.0f} MB but the Groq limit is about 25 MB. Install ffmpeg "
                "(it shrinks the audio) or use the 'local' backend (pip install faster-whisper)."
            )
        work = compressed
        size_mb = work.stat().st_size / 1048576
        if size_mb > MAX_GROQ_MB:
            raise WhisperError("Even after compression the audio is too long for Groq. Use the 'local' backend.")
    try:
        client = get_client()
        kwargs = {
            "file": (work.name, work.read_bytes()),
            "model": config.GROQ_WHISPER_MODEL,
            "response_format": "verbose_json",
        }
        if language:
            kwargs["language"] = language
        response = client.audio.transcriptions.create(**kwargs)
    except LLMError as error:
        raise WhisperError(str(error))
    except Exception as error:
        raise WhisperError(f"Groq transcription failed: {error}")
    finally:
        if compressed and compressed.exists():
            compressed.unlink()

    data = response.model_dump() if hasattr(response, "model_dump") else dict(response)
    segments = []
    for seg in data.get("segments") or []:
        text = clean_text(seg.get("text", ""))
        if text:
            segments.append({"start": float(seg["start"]), "end": float(seg["end"]), "text": text})
    if not segments and data.get("text"):
        segments = [{"start": 0.0, "end": 0.0, "text": clean_text(data["text"])}]
    return segments


def _transcribe_local(path, language):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise WhisperError("Local Whisper is not installed. Run:  pip install faster-whisper")
    model = WhisperModel("small", compute_type="int8")
    raw_segments, _info = model.transcribe(str(path), language=language or None)
    segments = []
    for seg in raw_segments:
        text = clean_text(seg.text)
        if text:
            segments.append({"start": float(seg.start), "end": float(seg.end), "text": text})
    return segments


def transcribe_url(url, video_id, backend="groq", language=None):
    """Download audio, transcribe, delete the audio. language: 'ta', 'en' or None (auto)."""
    audio = download_audio(url, video_id)
    try:
        segments = _transcribe_local(audio, language) if backend == "local" else _transcribe_groq(audio, language)
    finally:
        if audio.exists():
            os.remove(audio)
    if not segments:
        raise WhisperError("Whisper returned no text.")
    return {
        "segments": segments,
        "language": language or "auto",
        "generated": True,
        "source": f"whisper-{backend}",
    }