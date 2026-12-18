"""Export the academic delivery PDF from its versioned source (reportlab required)."""
import argparse
import json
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
p.add_argument("--logo", type=Path, help="PNG opcional da marca ViraFrase.")
p.add_argument("--out", default="deliverables/ViraFrase - Relatório de entrega.pdf")
p.add_argument("--fonts", type=Path, default=Path("/usr/share/fonts/truetype/liberation"))
p.add_argument("--font-names", nargs=2, default=["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"])
p.add_argument("--cup-photos", nargs=2, type=Path, metavar=("PRETA", "BRANCA"),
               help="Arquivos privados opcionais para a comparação das duas xícaras.")
p.add_argument("--cup-screenshots", nargs=2, type=Path, metavar=("PRETA", "BRANCA"),
               help="Prints privados opcionais da execução no navegador.")
p.add_argument("--corrected-screenshot", type=Path, help="Print opcional da revisão manual no app.")
p.add_argument("--translation-error-screenshot", type=Path,
               help="Print opcional da tradução automática antes da revisão do inglês.")
p.add_argument("--sqlite-matrix", type=Path, help="Matriz JSON e capturas de uma execução de scripts/sqlite-matrix.py.")
a = p.parse_args()
for face, file in zip(("body", "strong"), a.font_names):
    pdfmetrics.registerFont(TTFont(face, str(a.fonts / file)))
pdfmetrics.registerFontFamily("body", normal="body", bold="strong", italic="body", boldItalic="strong")
deep = colors.HexColor("#142742")
light = colors.HexColor("#F5EDDC")
ink = colors.HexColor("#172941")
muted = colors.HexColor("#435571")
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
            return f'<a href="{uri}" color="#274f78"><u>{label}</u></a>'
        return f'<b>{label}</b>'
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return Paragraph(text, pstyles[key])

def title_block():
    return [mount("UNIFECAF · IA GENERATIVA AVANÇADA", "sub"),
            mount("ViraFrase", "title"),
            mount("Descrição de imagens didáticas, tradução e síntese de voz", "sub"),
            mount("Paulo Ricardo Takara Stefens · Inteligência Artificial e Automação", "small"),
            Spacer(1, 13)]

def footer(canvas, doc):
    w, _ = A4
    canvas.setStrokeColor(colors.HexColor("#D5AF62")); canvas.line(44, 42, w-44, 42)
    canvas.setFont("body", 8.5); canvas.setFillColor(muted)
    canvas.drawString(44, 28, "ViraFrase   ·   Relatório de entrega")
    canvas.drawRightString(w-44, 28, str(doc.page))
    if doc.page == 1 and a.logo:
        canvas.drawImage(str(a.logo), w-108, A4[1]-109, 56, 56, mask="auto")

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
                  mount("Telas do ViraFrase após enviar os dois arquivos originais no navegador. A descrição em inglês e a tradução aparecem como o app devolveu, antes de qualquer edição.")])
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
if a.sqlite_matrix:
    matrix = json.loads(a.sqlite_matrix.read_text(encoding="utf-8"))
    rows = matrix["rows"]
    assert len(rows) == 9 and matrix["withRecord"] == 7 and matrix["withoutRecord"] == 2
    assert all(r["httpStatus"] == 200 and r["valid"] for r in rows)
    assert all(i["httpStatus"] == 400 for i in matrix["invalid"])
    columns = ("incluir", "posicao", "alt")
    context_ids = ("atividade", "apoio", "decorativa")
    labels = {"atividade": "Parte da atividade", "apoio": "Complementa uma explicação", "decorativa": "Só enfeita o material"}
    lookup = {(r["contextId"], r["questionId"]): r for r in rows}
    sr = lambda label: mount(label, "small")
    grid = [[sr("**Como a imagem será usada**"), sr("**O que incluir?**"), sr("**Posição ou cor?**"), sr("**Texto alternativo?**")]]
    for context in context_ids:
        grid.append([sr(labels[context]), *(sr(lookup[context, q].get("id") or "Sem ficha") for q in columns)])
    table = Table(grid, colWidths=[171, 112, 110, 114])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), light), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light]),
        ("LINEBELOW", (0, 0), (-1, -1), .45, light), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([PageBreak(), mount("Apêndice · Matriz completa do SQLite", "h"),
                  mount("Testei no navegador as três perguntas em cada um dos três contextos, sem precisar subir uma imagem. As nove combinações são válidas: sete retornaram a ficha com a fonte e duas retornaram “Sem registro para esta consulta” com a referência geral do W3C."),
                  table, Spacer(1, 10),
                  mount("Como diferenciei ausência de erro de entrada", "h"),
                  mount("**Com ficha:** HTTP 200, found: true, código e fonte da orientação. **Sem ficha:** HTTP 200, found: false, sem inventar resposta. Por exemplo, “Preciso mencionar posição ou cor?” não tem ficha nos contextos de apoio e decoração."),
                  mount("**Entrada inválida:** um contexto ou uma pergunta fora da lista não aparece nas opções da tela. Testei dois envios diretamente à API; ambos retornaram HTTP 400 com a mensagem “Escolha um contexto e uma pergunta da lista.”.")])
    for context in context_ids:
        group = [lookup[context, q] for q in columns]
        story.extend([PageBreak(), mount("Apêndice · " + labels[context], "h"),
                      mount(group[0]["context"] + ". Abaixo estão as três respostas reais do aplicativo.", "small")])
        for r in group:
            answer = a.sqlite_matrix.parent / r["answerScreenshot"]
            with Raster.open(answer) as img:
                flat = img.convert("RGB")
                flat.thumbnail((1000, 410), Raster.Resampling.LANCZOS)
                buf = BytesIO()
                flat.save(buf, format="PNG", optimize=True)
                buf.seek(0)
            status = "Com ficha " + r["id"] if r["found"] else "Sem ficha cadastrada"
            story.append(KeepTogether([Spacer(1, 7),
                                      mount("**" + r["question"] + "** · " + status, "p"),
                                      Image(buf, width=490, height=147, kind="proportional")]))
dest = Path(a.out)
dest.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=43, bottomMargin=55,
                        title="ViraFrase | Documento teórico", author="Paulo Ricardo Takara Stefens")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
