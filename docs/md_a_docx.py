"""Convierte un Markdown a .docx con el formato de la cátedra (Arial 10, justificado,
interlineado 1,5, A4, número de página al pie). Solo biblioteca estándar: un .docx es un
ZIP de XML (OOXML), se arma con `zipfile` + strings XML.

Uso:
    python3 docs/md_a_docx.py [entrada.md] [salida.docx]
Por defecto: docs/entrega2-secciones-faltantes.md -> docs/entrega2-secciones-faltantes.docx

Soporta: títulos (#, ##, ###), párrafos, **negrita**, `monoespaciado`, listas (- y N.),
citas (>), reglas (---), bloques de fórmula (líneas indentadas) y tablas GFM con alineación.
"""
import sys
import re
import zipfile

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ── parser de runs en línea (**negrita**, *cursiva*, `mono`) ─────────────────
def runs_xml(texto, base_sz=None, mono_all=False, raw=False):
    """Devuelve XML de <w:r> para `texto`, interpretando **, * y backticks.
    Con `raw=True` no interpreta nada (literal, para fórmulas)."""
    runs = []  # (texto, bold, ital, mono)
    if raw:
        runs.append((texto, False, False, True))
    else:
        i, n = 0, len(texto)
        bold = ital = False
        buf = []

        def flush():
            if buf:
                runs.append(("".join(buf), bold, ital, False))
                buf.clear()

        while i < n:
            if texto.startswith("**", i):
                flush(); bold = not bold; i += 2
            elif texto[i] == "*":
                flush(); ital = not ital; i += 1
            elif texto[i] == "`":
                flush()
                j = texto.find("`", i + 1)
                if j == -1:
                    buf.append("`"); i += 1
                else:
                    runs.append((texto[i + 1:j], bold, ital, True)); i = j + 1
            else:
                buf.append(texto[i]); i += 1
        flush()

    out = []
    for t, b, it, m in runs:
        if t == "":
            continue
        rpr = []
        if m or mono_all:
            rpr.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
        if b:
            rpr.append("<w:b/>")
        if it:
            rpr.append("<w:i/>")
        if base_sz:
            rpr.append(f'<w:sz w:val="{base_sz}"/><w:szCs w:val="{base_sz}"/>')
        rpr_xml = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
        out.append(f'<w:r>{rpr_xml}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>')
    return "".join(out)


def parrafo(texto, estilo=None, jc=None, sz=None, mono=False, indent=None,
            spacing_after=None, line=None, raw=False):
    ppr = []
    if estilo:
        ppr.append(f'<w:pStyle w:val="{estilo}"/>')
    if indent:
        ppr.append(f'<w:ind w:left="{indent}"/>')
    sp = []
    if spacing_after is not None:
        sp.append(f'w:after="{spacing_after}"')
    if line is not None:
        sp.append(f'w:line="{line}" w:lineRule="auto"')
    if sp:
        ppr.append(f'<w:spacing {" ".join(sp)}/>')
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr_xml}{runs_xml(texto, base_sz=sz, mono_all=mono, raw=raw)}</w:p>"


# ── tablas GFM ──────────────────────────────────────────────────────────────
def split_fila(linea):
    linea = linea.replace(r"\|", "\x00").strip()
    if linea.startswith("|"):
        linea = linea[1:]
    if linea.endswith("|"):
        linea = linea[:-1]
    return [c.replace("\x00", "|").strip() for c in linea.split("|")]


def alineaciones(sep):
    al = []
    for c in split_fila(sep):
        c = c.strip()
        izq, der = c.startswith(":"), c.endswith(":")
        al.append("center" if izq and der else "right" if der else "left")
    return al


def tabla_xml(filas, aligns):
    ncol = max(len(f) for f in filas)
    ancho = 9020 // ncol
    grid = "".join(f'<w:gridCol w:w="{ancho}"/>' for _ in range(ncol))
    borde = ('<w:tblBorders>'
             + "".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                       for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
             + '</w:tblBorders>')
    tblpr = (f'<w:tblPr><w:tblW w:w="0" w:type="auto"/>{borde}'
             '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" '
             'w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>')
    trs = []
    for r, fila in enumerate(filas):
        celdas = []
        for c in range(ncol):
            txt = fila[c] if c < len(fila) else ""
            jc = aligns[c] if c < len(aligns) else "left"
            es_header = (r == 0)
            cont = ("**" + txt + "**") if (es_header and "**" not in txt) else txt
            p = (f'<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/>'
                 f'<w:jc w:val="{"center" if es_header else jc}"/></w:pPr>'
                 f'{runs_xml(cont, base_sz=18)}</w:p>')
            tcpr = f'<w:tcPr><w:tcW w:w="{ancho}" w:type="dxa"/></w:tcPr>'
            celdas.append(f"<w:tc>{tcpr}{p}</w:tc>")
        trs.append(f"<w:tr>{''.join(celdas)}</w:tr>")
    return f"<w:tbl>{tblpr}<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"


# ── conversor por BLOQUES (separados por líneas en blanco) ──────────────────
def formula(linea):
    """Línea preformateada (fórmula): monospace, literal, sin justificar."""
    return parrafo(linea.rstrip(), jc="left", mono=True, sz=18, raw=True,
                   line=240, spacing_after=0)


def emitir_generico(bloque, out):
    """Bloque de texto: une líneas NO indentadas en párrafos; cada línea indentada
    (fórmula) va en su propio párrafo monospace. Así no se rompe el wrap del Markdown."""
    buf = []
    for l in bloque:
        if l.startswith("   "):                 # línea indentada = fórmula
            if buf:
                out.append(parrafo(" ".join(buf), jc="both")); buf = []
            out.append(formula(l.strip()))
        else:
            buf.append(l.strip())
    if buf:
        out.append(parrafo(" ".join(buf), jc="both"))


def md_a_cuerpo(md):
    # 1) partir en bloques separados por líneas en blanco
    bloques, cur = [], []
    for ln in md.split("\n"):
        if ln.strip() == "":
            if cur:
                bloques.append(cur); cur = []
        else:
            cur.append(ln)
    if cur:
        bloques.append(cur)

    out = []
    primer_titulo = True
    for bloque in bloques:
        primera = bloque[0]
        s0 = primera.strip()

        # regla horizontal
        if len(bloque) == 1 and re.fullmatch(r"-{3,}", s0):
            out.append('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" '
                       'w:space="1" w:color="AAAAAA"/></w:pBdr></w:pPr></w:p>')
            continue

        # tabla (línea con | + separador |---| en la 2da línea)
        if "|" in primera and len(bloque) >= 2 and "|" in bloque[1] \
                and re.search(r"\|?\s*:?-{3,}", bloque[1]):
            filas = [split_fila(primera)]
            aligns = alineaciones(bloque[1])
            for l in bloque[2:]:
                if "|" in l:
                    filas.append(split_fila(l))
            out.append(tabla_xml(filas, aligns))
            continue

        # título (primera línea); el resto del bloque, si lo hay, va como párrafo
        m = re.match(r"(#{1,3})\s+(.*)", s0)
        if m:
            nivel, txt = len(m.group(1)), m.group(2)
            if primer_titulo and nivel == 1:
                out.append('<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="200"/>'
                           f'</w:pPr>{runs_xml("**" + txt + "**", base_sz=30)}</w:p>')
            else:
                out.append(parrafo(txt, estilo=f"Heading{nivel}"))
            primer_titulo = False
            if len(bloque) > 1:
                emitir_generico(bloque[1:], out)
            continue

        # cita (>)
        if s0.startswith(">"):
            txt = " ".join(re.sub(r"^>\s?", "", l.strip()) for l in bloque)
            out.append(parrafo(txt, jc="both", indent=360))
            continue

        # listas (viñeta - / * o numerada N.); une líneas de continuación al ítem
        if re.match(r"[-*]\s+", s0) or re.match(r"\d+\.\s+", s0):
            items, actual = [], None
            for l in bloque:
                ls = l.strip()
                mb = re.match(r"[-*]\s+(.*)", ls)
                mn = re.match(r"(\d+)\.\s+(.*)", ls)
                if mb:
                    if actual:
                        items.append(actual)
                    actual = ["•  " + mb.group(1)]
                elif mn:
                    if actual:
                        items.append(actual)
                    actual = [f"{mn.group(1)}.  {mn.group(2)}"]
                elif actual is not None:
                    actual.append(ls)                 # continuación del ítem
            if actual:
                items.append(actual)
            for it in items:
                out.append(parrafo(" ".join(it), jc="both", indent=360))
            continue

        # genérico: párrafos (unidos) + fórmulas (líneas indentadas)
        emitir_generico(bloque, out)
    return "".join(out)


# ── armado del paquete .docx ────────────────────────────────────────────────
def construir_docx(cuerpo, salida):
    sectpr = ('<w:sectPr><w:footerReference w:type="default" r:id="rId2"/>'
              '<w:pgSz w:w="11906" w:h="16838"/>'
              '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
              'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<w:body>{cuerpo}{sectpr}</w:body></w:document>')

    def style_head(idx, sz):
        return (f'<w:style w:type="paragraph" w:styleId="Heading{idx}">'
                f'<w:name w:val="heading {idx}"/><w:basedOn w:val="Normal"/>'
                '<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120" '
                'w:line="276" w:lineRule="auto"/><w:jc w:val="left"/>'
                f'<w:outlineLvl w:val="{idx-1}"/></w:pPr>'
                f'<w:rPr><w:b/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr></w:style>')

    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W}">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>'
        '<w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="es-AR"/>'
        '</w:rPr></w:rPrDefault>'
        '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/>'
        '<w:jc w:val="both"/></w:pPr></w:pPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
        '<w:name w:val="Normal"/></w:style>'
        + style_head(1, 28) + style_head(2, 24) + style_head(3, 22) +
        '</w:styles>')

    footer = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
        '<w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:rPr><w:sz w:val="18"/></w:rPr>'
        '<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
        '</Types>')

    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>')

    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
        '</Relationships>')

    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/footer1.xml", footer)
        z.writestr("word/_rels/document.xml.rels", doc_rels)


def main():
    entrada = sys.argv[1] if len(sys.argv) > 1 else "docs/entrega2-secciones-faltantes.md"
    salida = sys.argv[2] if len(sys.argv) > 2 else entrada.rsplit(".", 1)[0] + ".docx"
    with open(entrada, encoding="utf-8") as f:
        md = f.read()
    construir_docx(md_a_cuerpo(md), salida)
    print(f"Documento -> {salida}")


if __name__ == "__main__":
    main()
