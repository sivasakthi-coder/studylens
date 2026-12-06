"""Read text from PDFs (PyMuPDF) and save uploaded files."""
import re

import fitz  # PyMuPDF

from core.config import UPLOAD_DIR


def save_upload(uploaded_file, subfolder=""):
    """Save a Streamlit UploadedFile into data/uploads/<subfolder>/ and return its path."""
    folder = UPLOAD_DIR / subfolder if subfolder else UPLOAD_DIR
    folder.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", uploaded_file.name)
    path = folder / safe_name
    path.write_bytes(uploaded_file.getbuffer())
    return path


def read_pdf(path):
    """Return {"pages": [...], "text": str, "n_pages": int, "chars": int, "scanned": bool}.

    scanned=True means the PDF has (almost) no selectable text, so it is probably a photo/scan.
    OCR is not included yet, so the app shows a clear message in that case.
    """
    doc = fitz.open(str(path))
    try:
        pages = [page.get_text("text") for page in doc]
    finally:
        doc.close()
    text = "\n".join(pages)
    chars = len(text.strip())
    scanned = chars < 30 * max(1, len(pages))
    return {"pages": pages, "text": text, "n_pages": len(pages), "chars": chars, "scanned": scanned}