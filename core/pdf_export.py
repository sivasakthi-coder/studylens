"""Phase 5: export answers to PDF (fpdf2).

English works out of the box. For Tamil text put a Tamil font here:
    assets/fonts/NotoSansTamil-Regular.ttf
and run:  pip install uharfbuzz   (needed so Tamil letters join correctly).
Without the font, Tamil characters are replaced by '?', so download the Markdown instead.
"""
import re

from fpdf import FPDF

from core import config

FONT_FILE = config.FONT_DIR / "NotoSansTamil-Regular.ttf"


def _plain(text):
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"^\s*[-*]\s+", "• ", text, flags=re.MULTILINE)
    return text


def answers_to_pdf(title, sections):
    """sections: list of (heading, text). Returns the PDF as bytes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    unicode_font = FONT_FILE.exists()
    if unicode_font:
        pdf.add_font("Noto", "", str(FONT_FILE))
        try:
            pdf.set_text_shaping(True)
        except Exception:
            pass
        family = "Noto"
    else:
        family = "Helvetica"

    def safe(text):
        if unicode_font:
            return text
        return text.replace("•", "-").encode("latin-1", "replace").decode("latin-1")

    pdf.set_font(family, "B" if not unicode_font else "", 16)
    pdf.multi_cell(0, 9, safe(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for heading, body in sections:
        pdf.set_font(family, "B" if not unicode_font else "", 13)
        pdf.multi_cell(0, 8, safe(heading), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(family, "", 11)
        pdf.multi_cell(0, 6, safe(_plain(body)), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
    return bytes(pdf.output())