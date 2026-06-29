from io import BytesIO
from pathlib import Path
import sys

import pypdf
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


sys.path.insert(0, str(Path(".pdf_render_deps").resolve()))
import fitz  # PyMuPDF


ROOT = Path("resumes")
OUT = ROOT / "targeted"
OUT.mkdir(exist_ok=True)

SOURCE = next(p for p in ROOT.glob("*.pdf") if "前端AI全栈开发" in p.name)
FONT_FILE = r"C:\Windows\Fonts\msyh.ttc"


def redacted_source_bytes():
    doc = fitz.open(str(SOURCE))
    page = doc[0]
    # Original subtitle bbox: (39.68, 46.02, 179.17, 56.91).
    page.add_redact_annot(fitz.Rect(38, 44.5, 340, 58.8), fill=(1, 1, 1))
    page.apply_redactions()
    buf = BytesIO()
    doc.save(buf, garbage=4, deflate=True)
    doc.close()
    buf.seek(0)
    return buf


def overlay_page(width, height, subtitle):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    pdfmetrics.registerFont(TTFont("YaHei", FONT_FILE))
    c.setFont("YaHei", 11)
    c.setFillColorRGB(0.10, 0.36, 0.88)
    # Calibrated to the source resume title block after render review.
    c.drawString(39.68, height - 57.0, subtitle)
    c.save()
    buf.seek(0)
    return pypdf.PdfReader(buf).pages[0]


def write_target(subtitle, filename):
    reader = pypdf.PdfReader(redacted_source_bytes())
    writer = pypdf.PdfWriter()
    page = reader.pages[0]
    width = float(page.mediabox.width)
    height = float(page.mediabox.height)
    page.merge_page(overlay_page(width, height, subtitle))
    writer.add_page(page)
    writer.add_metadata({"/Title": filename.removesuffix(".pdf"), "/Author": "姚焱舒"})

    out = OUT / filename
    with out.open("wb") as f:
        writer.write(f)
    return out


targets = [
    ("AI应用全栈开发 · 苏州 · 18-22K", "姚焱舒-AI全栈开发-苏州18-22K-原版样式.pdf"),
    ("AI平台 / Agent全栈开发 · 上海 · 25-30K", "姚焱舒-AI全栈开发-上海25-30K-原版样式.pdf"),
]

for subtitle, filename in targets:
    print(write_target(subtitle, filename))
