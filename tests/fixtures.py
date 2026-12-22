"""Synthetic representative fixtures (no real data)."""
import json, zipfile
from pathlib import Path
def make(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    (d/"sample.txt").write_text("Héllo Wörld\nSecond line — ünïcode ✓\n", encoding="utf-8")
    (d/"sample.md").write_text("# Title\n\n* a\n* b\n", encoding="utf-8")
    (d/"sample.csv").write_text("name,qty\nAlpha,1\nBéta,2\n", encoding="utf-8")
    (d/"sample.json").write_text(json.dumps({"k": "v", "n": [1, 2]}, indent=2), encoding="utf-8")
    (d/"sample.xml").write_text('<?xml version="1.0"?><root><item id="1">One</item></root>', encoding="utf-8")
    (d/"sample.html").write_text("<html><body><h1>Heading</h1><p>Para <b>bold</b></p><ul><li>x</li><li>y</li></ul><table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table></body></html>", encoding="utf-8")
    import docx
    D = docx.Document(); D.add_heading("Heading One", 1); D.add_paragraph("Body ünïcode text."); 
    t = D.add_table(rows=2, cols=2); 
    for i,v in enumerate(["A","B","1","2"]): t.cell(i//2,i%2).text=v
    D.save(d/"sample.docx")
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.title="Data"; ws.append(["name","qty"]); ws.append(["Alpha",1]); ws.append(["Beta",2]); wb.save(d/"sample.xlsx")
    import pptx
    P = pptx.Presentation(); s = P.slides.add_slide(P.slide_layouts[1]); s.shapes.title.text="Slide Title"; s.placeholders[1].text="Bullet text"; P.save(d/"sample.pptx")
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(d/"sample.pdf")); c.drawString(72,720,"Hello PDF world"); c.drawString(72,700,"Second line"); c.save()
    with zipfile.ZipFile(d/"sample.zip","w") as z: z.write(d/"sample.txt","inner.txt")
    with zipfile.ZipFile(d/"sample.epub","w") as z:
        z.writestr("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("content.opf",'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Synthetic Book</dc:title><dc:identifier id="id">x</dc:identifier><dc:language>en</dc:language></metadata><manifest><item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="c1"/></spine></package>')
        z.writestr("c1.xhtml",'<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Chapter One</h1><p>Epub body text.</p></body></html>')
    (d/"malformed.docx").write_bytes(b"not a zip")
    (d/"malformed.pdf").write_bytes(b"garbage, not a pdf")
