"""Convert presentation/TRANSCRIPT.md into presentation/TRANSCRIPT.docx (python-docx). Usage: python3 presentation/transcript_to_docx.py"""
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor

HERE = Path(__file__).resolve().parent
src = (HERE / "TRANSCRIPT.md").read_text(encoding="utf-8")
doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(12)


def runs(par, text):
    """Add **bold**, *italic* and `code` spans as runs."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*"):
            r = par.add_run(part[1:-1]); r.italic = True; r.font.color.rgb = RGBColor(0x5E, 0x8C, 0x7F)
        elif part.startswith("`"):
            r = par.add_run(part[1:-1]); r.font.name = "Courier New"
        else:
            par.add_run(part)


for block in src.split("\n\n"):
    b = block.strip()
    if not b:
        continue
    if b.startswith("# "):
        doc.add_heading(b[2:], level=0)
    elif b.startswith("## "):
        doc.add_heading(b[3:], level=1)
    else:
        runs(doc.add_paragraph(), b.replace("\n", " "))
doc.core_properties.author = "Jacob Ignatius Lain"
doc.core_properties.title = "EDUINTEL presenter transcript"
doc.save(HERE / "TRANSCRIPT.docx")
print("wrote", HERE / "TRANSCRIPT.docx")
