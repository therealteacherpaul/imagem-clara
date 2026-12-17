"""Export the academic delivery PDF from its versioned source (reportlab required)."""
import argparse
from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer, Image, KeepTogether

p = argparse.ArgumentParser()
p.add_argument("--out", default="deliverables/Imagem Clara - Relatório de entrega.pdf")
p.add_argument("--fonts", type=Path, default=Path("/usr/share/fonts/truetype/liberation"))
p.add_argument("--font-names", nargs=2, default=["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"])
a = p.parse_args()
for face, file in zip(("body", "strong"), a.font_names):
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
    canvas.drawString(44, 28, "Imagem Clara   ·   Relatório de entrega")
    canvas.drawRightString(w-44, 28, str(doc.page))

body = Path("docs/relatorio-teorico.md").read_text(encoding="utf-8")
body = body[body.index("## O problema"):]
story = title_block()
for block in re.split(r"\n\s*\n", body.strip()):
    if block.startswith("## "):
        title = block[3:].strip()
        if title in ("Como planejei e montei o app", "O que a consulta ao SQLite faz", "Validação, limites e próximos passos"):
            story.append(PageBreak())
        story.append(mount(title, "h"))
    elif block.startswith("!["):
        figure = re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", block.strip())
        if figure is None:
            raise ValueError(f"Unsupported figure: {block}")
        caption, src = figure.groups()
        picture = Image(str(Path("docs") / src), width=500, height=390 if "sqlite" in src else 415, kind="proportional")
        story.append(KeepTogether([Spacer(1, 4), picture, Spacer(1, 5), mount(caption, "small")]))
    else:
        key = "small" if body.index(block) > body.index("## Referências e documentação") else "p"
        cleaned = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", block.strip())
        story.append(mount(cleaned, key))
dest = Path(a.out)
dest.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=43, bottomMargin=55,
                        title="Imagem Clara | Documento teórico", author="Paulo Ricardo Takara Stefens")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
