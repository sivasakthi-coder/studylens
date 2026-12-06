"""Central settings: folder paths and values read from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
AUDIO_DIR = DATA_DIR / "audio"
CHROMA_DIR = DATA_DIR / "chroma_db"
DB_PATH = DATA_DIR / "studylens.db"
PROMPTS_DIR = BASE_DIR / "prompts"
FONT_DIR = BASE_DIR / "assets" / "fonts"

for _folder in (DATA_DIR, UPLOAD_DIR, AUDIO_DIR, CHROMA_DIR):
    _folder.mkdir(parents=True, exist_ok=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3")

# Multilingual model so Tamil + English questions both work (~470 MB download, first run only)
EMBED_MODEL = os.getenv(
    "EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

# Minimum similarity (0-1) for a search result to be treated as "found in your material"
RELEVANCE_MIN = float(os.getenv("RELEVANCE_MIN", "0.30"))