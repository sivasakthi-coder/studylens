"""Get a YouTube transcript (captions) with timestamps."""
import re

from youtube_transcript_api import YouTubeTranscriptApi


class TranscriptUnavailable(Exception):
    """Friendly message explaining why no transcript could be fetched."""


def extract_video_id(url):
    url = (url or "").strip()
    patterns = [
        r"[?&]v=([A-Za-z0-9_-]{11})",
        r"youtu\.be/([A-Za-z0-9_-]{11})",
        r"youtube\.com/(?:embed|shorts|live)/([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url):
        return url
    return None


def clean_text(text):
    text = re.sub(r"\[[^\]]*\]", " ", text)  # [Music], [Applause]
    return re.sub(r"\s+", " ", text).strip()


def _normalize(items):
    segments = []
    for item in items:
        if isinstance(item, dict):
            text, start, duration = item.get("text", ""), item.get("start", 0), item.get("duration", 0)
        else:  # newer library versions return objects
            text, start, duration = item.text, item.start, item.duration
        text = clean_text(text)
        if text:
            segments.append({"start": float(start), "end": float(start) + float(duration), "text": text})
    return segments


def get_transcript(video_id, prefer=("ta", "en", "en-IN", "hi")):
    """Return {"segments", "language", "generated", "source"} or raise TranscriptUnavailable."""
    try:
        api = YouTubeTranscriptApi()
        listing = api.list(video_id) if hasattr(api, "list") else YouTubeTranscriptApi.list_transcripts(video_id)
        transcripts = list(listing)
        if not transcripts:
            raise TranscriptUnavailable("No captions found for this video.")

        def rank(t):
            code = t.language_code.lower()
            order = next((i for i, lang in enumerate(prefer) if code.startswith(lang.lower())), 99)
            return (order, bool(t.is_generated))  # prefer our languages, then human-made captions

        chosen = min(transcripts, key=rank)
        segments = _normalize(chosen.fetch())
    except TranscriptUnavailable:
        raise
    except Exception as error:
        name = type(error).__name__
        if "Disabled" in name:
            raise TranscriptUnavailable("Captions are disabled for this video.")
        if "NoTranscript" in name:
            raise TranscriptUnavailable("This video has no captions.")
        if "Blocked" in name or "IpBlocked" in name:
            raise TranscriptUnavailable(
                "YouTube blocked the request (this happens on VPN/cloud IPs). Try from your home network."
            )
        if "VideoUnavailable" in name or "Unplayable" in name:
            raise TranscriptUnavailable("This video is unavailable or private.")
        raise TranscriptUnavailable(f"Could not fetch captions: {error}")

    if not segments:
        raise TranscriptUnavailable("The captions are empty.")
    return {
        "segments": segments,
        "language": chosen.language_code,
        "generated": bool(chosen.is_generated),
        "source": "youtube-captions",
    }