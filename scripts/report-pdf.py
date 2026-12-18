"""Export the academic delivery PDF from its versioned source (reportlab required)."""
import argparse
from io import BytesIO
from pathlib import Path
import re
from xml.sax.saxutils import escape
from PIL import Image as Raster
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer, Image, KeepTogether, Table, TableStyle

p = argparse.ArgumentParser()
p.add_argument("--out", default="deliverables/Imagem Clara - Relatório de entrega.pdf")
p.add_argument("--fonts", type=Path, default=Path("/usr/share/fonts/truetype/liberation"))
p.add_argument("--font-names", nargs=2, default=["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"])
p.add_argument("--cup-photos", nargs=2, type=Path, metavar=("PRETA", "BRANCA"),
               help="Arquivos privados opcionais para a comparação das duas xícaras.")
p.add_argument("--cup-screenshots", nargs=2, type=Path, metavar=("PRETA", "BRANCA"),
               help="Prints privados opcionais da execução no navegador.")
p.add_argument("--corrected-screenshot", type=Path, help="Print opcional da revisão manual no app.")
p.add_argument("--translation-error-screenshot", type=Path,
               help="Print opcional da tradução automática antes da revisão do inglês.")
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

def cup_comparison(photos):
    images = []
    for path in photos:
        with Raster.open(path) as source:
            photo = source.convert("RGB")
            photo.thumbnail((1100, 1100), Raster.Resampling.LANCZOS)
            packed = BytesIO()
            photo.save(packed, format="JPEG", quality=93, optimize=True)
            packed.seek(0)
            images.append(Image(packed, width=230, height=126, kind="proportional"))
    texts = [
        mount("**Xícara preta · objeto certo** · “Uma xícara de café numa mesa com uma flor nela”.", "small"),
        mount("**Xícara branca e azul · erro** · “Um prato de alimentos numa mesa”.", "small"),
    ]
    # Each photo is reproduced intact. Box fit respects both original aspect ratios.
    grid = Table([images, texts], colWidths=[246, 246])
    grid.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, 0), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), light), ("BOX", (0, 0), (-1, -1), .5, light),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return KeepTogether([Spacer(1, 3), grid, Spacer(1, 5),
                         mount("Figura 3. Imagens usadas no teste e traduções automáticas exibidas pelo app.", "small")])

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
        if a.cup_photos and block.startswith("Repeti o teste no navegador com os dois arquivos originais."):
            story.append(cup_comparison(a.cup_photos))
if a.cup_screenshots:
    story.extend([PageBreak(), mount("Apêndice · Comprovação dos testes", "h"),
                  mount("Telas do Imagem Clara após enviar os dois arquivos originais no navegador. A descrição em inglês e a tradução aparecem como o app devolveu, antes de qualquer edição.")])
    imgs = [Image(str(path), width=240, height=550, kind="proportional") for path in a.cup_screenshots]
    table = Table([imgs, [mount("Teste 1. Xícara preta: reconhecida, com descrição imprecisa da posição da flor.", "small"),
                          mount("Teste 2. Xícara branca e azul: descrita como um prato de comida.", "small")]], colWidths=[251, 251])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, 0), "CENTER")]))
    story.append(table)
if a.translation_error_screenshot:
    story.extend([PageBreak(), mount("Apêndice · Erro na tradução para o inglês", "h"),
                  mount("Depois de corrigir o português, cliquei em Inglês. O app devolveu “A white and blue cup with coffee, over a pyres.” A descrição já reconhecia a xícara, mas “pyres” não é a tradução de “pires”. A captura abaixo mostra o resultado automático, antes da revisão do inglês."),
                  KeepTogether([
                      Image(str(a.translation_error_screenshot), width=470, height=555, kind="proportional"),
                      Spacer(1, 5),
                      mount("Teste 2 antes da revisão em inglês. O player corresponde ao texto automático, ainda com erro.", "small")])])
if a.corrected_screenshot:
    story.extend([PageBreak(), mount("Apêndice · Revisão do teste 2", "h"),
                  mount("A descrição original, “a plate of food on a table”, continuou visível. Primeiro, corrigi o campo editável em português para “Uma xícara branca e azul com café, sobre um pires.” e gerei o áudio a partir da revisão. O botão Inglês traduziu a revisão, mas errou “pires”. Corrigi o inglês para “A white and blue cup of coffee on a saucer.” e gerei o áudio de novo, sem alterar o português."),
                  KeepTogether([
                      Image(str(a.corrected_screenshot), width=470, height=555, kind="proportional"),
                      Spacer(1, 5),
                      mount("Teste 2 após revisão manual. O player mostra o áudio em inglês gerado a partir da revisão.", "small")])])
dest = Path(a.out)
dest.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=43, bottomMargin=55,
                        title="Imagem Clara | Documento teórico", author="Paulo Ricardo Takara Stefens")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
