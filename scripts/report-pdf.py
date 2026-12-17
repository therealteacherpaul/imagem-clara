"""Export the academic draft from its versioned source (reportlab required)."""
import argparse
from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer, Table, TableStyle, Image

p = argparse.ArgumentParser()
p.add_argument("--out", default="deliverables/Imagem Clara - relatorio para revisao.pdf")
p.add_argument("--fonts", type=Path, default=Path("/usr/share/fonts/truetype/liberation"))
a = p.parse_args()
for face, file in [("body", "LiberationSans-Regular.ttf"), ("strong", "LiberationSans-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(face, str(a.fonts / file)))
pdfmetrics.registerFontFamily("body", normal="body", bold="strong", italic="body", boldItalic="strong")
deep = colors.HexColor("#143B32")
light = colors.HexColor("#EDF5EC")
ink = colors.HexColor("#1F302A")
muted = colors.HexColor("#415A50")
pstyles = {
    "title": ParagraphStyle("title", fontName="strong", fontSize=30, leading=33, textColor=deep, spaceAfter=13),
    "sub": ParagraphStyle("sub", fontName="strong", fontSize=10, leading=15, textColor=muted, spaceAfter=7),
    "h": ParagraphStyle("h", fontName="strong", fontSize=17, leading=20, textColor=deep, spaceBefore=15, spaceAfter=8, keepWithNext=True),
    "p": ParagraphStyle("p", fontName="body", fontSize=11, leading=16.7, textColor=ink, spaceAfter=9),
    "small": ParagraphStyle("small", fontName="body", fontSize=9, leading=13, textColor=muted, spaceAfter=5),
}

def mount(text, key="p"):
    # Source uses only Markdown links, strong and the single figure.
    text = escape(text)
    def link(m):
        label, uri = m.group(1), m.group(2)
        if uri.startswith("https://"):
            return f'<a href="{uri}" color="#175845"><u>{label}</u></a>'
        return f'<b>{label}</b>'
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return Paragraph(text, pstyles[key])

def title_block():
    return [mount("UNIFECAF · IA GENERATIVA AVANÇADA", "sub"),
            mount("Imagem Clara", "title"),
            mount("Descrição de imagens didáticas, tradução e síntese de voz", "sub"),
            mount("Paulo Ricardo Takara Stefens · Inteligência Artificial e Automação", "small"),
            Spacer(1, 13)]

def footer(canvas, doc):
    w, _ = A4
    canvas.setStrokeColor(light); canvas.line(44, 42, w-44, 42)
    canvas.setFont("body", 8.5); canvas.setFillColor(muted)
    canvas.drawString(44, 28, "Imagem Clara   ·   Documento teórico para revisão")
    canvas.drawRightString(w-44, 28, str(doc.page))

body = Path("docs/relatorio-teorico.md").read_text(encoding="utf-8")
body = body[body.index("## O problema"):]
story = title_block()
for block in re.split(r"\n\s*\n", body.strip()):
    if block.startswith("## "):
        title = block[3:].strip()
        if title in ("Conhecimento que não vem da foto", "Desempenho, limites e containerização"):
            story.append(PageBreak())
        story.append(mount(title, "h"))
    elif block.startswith("!["):
        picture = Image("docs/evidencias/interface.png", width=450, height=450, kind="proportional")
        story.extend([Spacer(1, 4), picture, Spacer(1, 4),
                      mount("Figura 1. Interface real após revisão da tradução, síntese de áudio e consulta SQLite.", "small")])
    else:
        story.append(mount(block.strip()))
story += [mount("Referências", "h"), mount(
    "[Tutorial de imagens W3C WAI](https://www.w3.org/WAI/tutorials/images/) · "
    "[Transformers.js](https://huggingface.co/docs/transformers.js/index) · "
    "[ViT-GPT2](https://huggingface.co/Xenova/vit-gpt2-image-captioning) · "
    "[Marian OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-en-ROMANCE) · "
    "[Piper](https://github.com/OHF-Voice/piper1-gpl) · "
    "[Docker Compose](https://docs.docker.com/compose/)", "small")]
dest = Path(a.out)
dest.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=43, bottomMargin=55,
                        title="Imagem Clara | Documento teórico", author="Paulo Ricardo Takara Stefens")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
