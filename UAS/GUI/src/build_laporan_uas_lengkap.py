import os
import re
import time
import zlib
import numpy as np
from PIL import Image
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


BASE_UAS = r"F:\Coolyeah\Semester 7\PCD\UAS"
ASSETS_DIR = os.path.join(BASE_UAS, "assets")
FIGURES_DIR = os.path.join(BASE_UAS, "results", "figures")
PRINT_HD_DIR = os.path.join(FIGURES_DIR, "print_360dpi")

BLACK = RGBColor(0, 0, 0)


def prepare_print_hd_image(src_path, width_cm, target_dpi=360):
    """Create a crisp 360 DPI lossless RGB PNG sized to exact print width so Word PDF/A never hits GDI+ bitmap limits."""
    os.makedirs(PRINT_HD_DIR, exist_ok=True)
    target_w = int(round((width_cm / 2.54) * target_dpi))
    stem = os.path.splitext(os.path.basename(src_path))[0]
    out_path = os.path.join(PRINT_HD_DIR, f"{stem}_{target_w}px.png")
    im = Image.open(src_path).convert("RGB")
    if im.width > target_w:
        target_h = int(round(im.height * (target_w / im.width)))
        im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    im.save(out_path, format="PNG", optimize=True)
    return out_path


def style_run(run, size=12, bold=False, italic=False, color=(0, 0, 0), sub=False, sup=False, font_name="Times New Roman"):
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color) if color is not None else BLACK
    run.font.subscript = sub
    run.font.superscript = sup


def set_cell_margins(cell, top=60, bottom=60, left=85, right=85):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_full_box_borders(table, color="000000", sz="4"):
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'</w:tblBorders>'
        )
    )


def remove_table_borders(table):
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:bottom w:val="none"/>'
            '<w:left w:val="none"/><w:right w:val="none"/>'
            '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
        )
    )


def configure_page_margins(section):
    # Template UAS: Kertas A4; margin kiri 3,5 cm, kanan 2,7 cm, atas 3 cm, bawah 2,7 cm
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(3.0)
    section.bottom_margin = Cm(2.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.7)


def set_section_page_number(section, fmt="decimal", start=None, show=True):
    section.footer.is_linked_to_previous = False
    section.header.is_linked_to_previous = False
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNum.set(qn("w:start"), str(start))
    sectPr.append(pgNum)

    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if show:
        r = p.add_run()
        style_run(r, size=11)
        r._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w")))
        r._r.append(parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w")))
        r._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w")))
        r._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w")))


def add_field_paragraph(doc, field_instr, placeholder="Perbarui bidang di Microsoft Word"):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run()
    style_run(r, size=12)
    r._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w")))
    r._r.append(parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {field_instr} </w:instrText>'))
    r._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w")))
    style_run(p.add_run(placeholder), size=12)
    r_end = p.add_run()
    r_end._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w")))
    return p


def enable_update_fields_on_open(doc):
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)
    if settings.find(qn("w:doNotCompressImages")) is None:
        settings.append(OxmlElement("w:doNotCompressImages"))


def configure_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(12)
    h1.font.bold = True
    h1.font.color.rgb = BLACK
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.space_before = Pt(0)
    h1.paragraph_format.space_after = Pt(12)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.font.color.rgb = BLACK
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.color.rgb = BLACK
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.line_spacing = 1.5
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(2)
    h3.paragraph_format.keep_with_next = True

    for sname in ["TOC 1", "TOC 2", "TOC 3", "Table of Figures"]:
        try:
            st = doc.styles[sname]
        except KeyError:
            st = doc.styles.add_style(sname, 1)
        st.font.name = "Times New Roman"
        st.font.size = Pt(12)
        st.font.color.rgb = BLACK
        st.paragraph_format.line_spacing = 1.3
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(1)


def add_body_p(doc, parts, indent=True, space_after=0, line_spacing=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Cm(1.25)
    if isinstance(parts, str):
        style_run(p.add_run(parts))
    else:
        for item in parts:
            if isinstance(item, str):
                style_run(p.add_run(item))
            else:
                style_run(p.add_run(item[0]), **item[1])
    return p


def add_numbered_item(doc, num_str, parts):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.left_indent = Cm(1.25)
    pf.first_line_indent = Cm(-0.6)
    style_run(p.add_run(f"{num_str}\t"))
    if isinstance(parts, str):
        style_run(p.add_run(parts))
    else:
        for item in parts:
            if isinstance(item, str):
                style_run(p.add_run(item))
            else:
                style_run(p.add_run(item[0]), **item[1])
    return p


def add_chapter(doc, bab_line, title_line, page_break=True):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(12)
    if page_break:
        p.paragraph_format.page_break_before = True
    r1 = p.add_run(bab_line)
    style_run(r1, size=12, bold=True)
    r1.add_break()
    r2 = p.add_run(title_line)
    style_run(r2, size=12, bold=True)
    return p


def add_front_heading(doc, title_text, page_break=False):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(12)
    if page_break:
        p.paragraph_format.page_break_before = True
    style_run(p.add_run(title_text), size=12, bold=True)
    return p


def add_h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    style_run(p.add_run(text), size=12, bold=True)
    return p


def add_h3(doc, text):
    p = doc.add_paragraph(style="Heading 3")
    style_run(p.add_run(text), size=12, bold=True)
    return p


def add_caption_seq(doc, label_word, chapter_num, title_text, is_table=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.15
    if is_table:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
    else:
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)

    style_run(p.add_run(f"{label_word} {chapter_num}."), size=10)
    r_seq = p.add_run()
    style_run(r_seq, size=10)
    r_seq._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w")))
    r_seq._r.append(
        parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> SEQ {label_word} \\* ARABIC \\s 1 </w:instrText>')
    )
    r_seq._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w")))
    style_run(p.add_run("1"), size=10)
    r_end = p.add_run()
    r_end._r.append(parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w")))
    style_run(p.add_run(f". {title_text}"), size=10)
    return p


def add_caption_plain(doc, prefix_text, title_text, is_table=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.15
    if is_table:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
    else:
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)
    style_run(p.add_run(f"{prefix_text} {title_text}"), size=10)
    return p


def add_figure_block(doc, img_path, chapter_num, caption_text, embedded_images, width_cm=14.2, plain_prefix=None):
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Figure not found: {img_path}")
    hd_path = prepare_print_hd_image(img_path, width_cm)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(hd_path, width=Cm(width_cm))
    embedded_images.append(hd_path)
    if plain_prefix is not None:
        add_caption_plain(doc, plain_prefix, caption_text, is_table=False)
    else:
        add_caption_seq(doc, "Gambar", chapter_num, caption_text, is_table=False)


def add_before_after_pair(doc, example_title, before_path, after_path, chapter_num, caption_text, explanation_text, embedded_images):
    for pth in (before_path, after_path):
        if not os.path.exists(pth):
            raise FileNotFoundError(f"Pair image not found: {pth}")

    p_ex = doc.add_paragraph()
    p_ex.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_ex.paragraph_format.line_spacing = 1.5
    p_ex.paragraph_format.space_before = Pt(8)
    p_ex.paragraph_format.space_after = Pt(4)
    p_ex.paragraph_format.keep_with_next = True
    style_run(p_ex.add_run(example_title), size=11, bold=True)

    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_full_box_borders(tbl, color="000000", sz="4")

    headers = ["CITRA SEBELUM (INPUT)", "CITRA SESUDAH (OUTPUT)"]
    tbl.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    tbl.rows[1]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    for j, htext in enumerate(headers):
        c = tbl.rows[0].cells[j]
        c.width = Cm(7.2)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(c, top=55, bottom=55, left=60, right=60)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = True
        style_run(p.add_run(htext), size=9.5, bold=True)

    for j, img_p in enumerate((before_path, after_path)):
        hd_p = prepare_print_hd_image(img_p, 6.7)
        c = tbl.rows[1].cells[j]
        c.width = Cm(7.2)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(c, top=60, bottom=60, left=60, right=60)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(hd_p, width=Cm(6.7))
        embedded_images.append(hd_p)

    add_caption_seq(doc, "Gambar", chapter_num, caption_text, is_table=False)
    add_body_p(doc, explanation_text, indent=False, space_after=4)


def add_equation(doc, eq_parts, eq_number):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    remove_table_borders(tbl)
    c0, c1 = tbl.rows[0].cells
    c0.width = Cm(12.8)
    c1.width = Cm(1.8)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    p0.paragraph_format.line_spacing = 1.15
    for item in eq_parts:
        if isinstance(item, str):
            style_run(p0.add_run(item), size=11)
        else:
            style_run(p0.add_run(item[0]), size=11, **item[1])

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    style_run(p1.add_run(f"({eq_number})"), size=11)


def add_black_table(doc, headers, rows, col_widths_cm, font_size=9.5, center_cols=None):
    """Tabel hitam-putih polos (tanpa warna latar, garis hitam 000000, teks hitam)."""
    center_cols = set(center_cols or [])
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_full_box_borders(tbl, color="000000", sz="4")

    hdr_row = tbl.rows[0]
    hdr_row._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, htext in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=60, bottom=60, left=75, right=75)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j in center_cols else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = True
        style_run(p.add_run(htext), size=font_size, bold=True)

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            if isinstance(val, str):
                style_run(p.add_run(val), size=font_size)
            else:
                for item in val:
                    if isinstance(item, str):
                        style_run(p.add_run(item), size=font_size)
                    else:
                        style_run(p.add_run(item[0]), size=font_size, **item[1])

    p_gap = doc.add_paragraph()
    p_gap.paragraph_format.space_before = Pt(0)
    p_gap.paragraph_format.space_after = Pt(4)
    return tbl


def add_code_box(doc, title_text, code_text):
    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_t.paragraph_format.space_before = Pt(6)
    p_t.paragraph_format.space_after = Pt(2)
    p_t.paragraph_format.keep_with_next = True
    style_run(p_t.add_run(title_text), size=10, bold=True)

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_full_box_borders(tbl, color="000000", sz="4")
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(14.6)
    set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.1
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    style_run(p.add_run(code_text), size=8.5, font_name="Courier New")

    p_gap = doc.add_paragraph()
    p_gap.paragraph_format.space_after = Pt(4)


def add_ieee_ref(doc, num, parts):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.left_indent = Cm(1.15)
    pf.first_line_indent = Cm(-1.15)
    style_run(p.add_run(f"[{num}]\t"), size=12)
    for item in parts:
        if isinstance(item, str):
            style_run(p.add_run(item), size=12)
        else:
            style_run(p.add_run(item[0]), size=12, **item[1])


def build_report(out_docx):
    doc = Document()
    configure_styles(doc)
    enable_update_fields_on_open(doc)
    embedded_images = []

    # =========================================================
    # SECTION 1: HALAMAN SAMPUL (TANPA NOMOR HALAMAN, TEMPLATE UAS)
    # =========================================================
    sec1 = doc.sections[0]
    configure_page_margins(sec1)
    set_section_page_number(sec1, fmt="lowerRoman", start=1, show=False)

    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.line_spacing = 1.5
    p_top.paragraph_format.space_before = Pt(0)
    p_top.paragraph_format.space_after = Pt(10)
    style_run(
        p_top.add_run(
            "LAPORAN UJIAN AKHIR SEMESTER\n"
            "PENGOLAHAN CITRA DIGITAL\n"
            "IMPLEMENTASI, EVALUASI, DAN HASIL PENGOLAHAN CITRA"
        ),
        size=12,
        bold=True,
    )

    p_ttl = doc.add_paragraph()
    p_ttl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ttl.paragraph_format.line_spacing = 1.4
    p_ttl.paragraph_format.space_before = Pt(10)
    p_ttl.paragraph_format.space_after = Pt(22)
    style_run(
        p_ttl.add_run(
            "Segmentasi Area Genangan Banjir pada Citra Udara Menggunakan\n"
            "K-Means Clustering pada Ruang Warna CIE L*a*b* dan\n"
            "Ekstraksi Fitur Tekstur GLCM"
        ),
        size=13,
        bold=True,
    )

    logo_path = os.path.join(ASSETS_DIR, "logo_ulm.png")
    if os.path.exists(logo_path):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(4)
        p_logo.paragraph_format.space_after = Pt(24)
        p_logo.add_run().add_picture(logo_path, width=Cm(4.8))
        embedded_images.append(logo_path)

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_after = Pt(8)
    style_run(p_by.add_run("Disusun oleh:"), size=12)

    id_rows = [
        ("Nama", ":", "Naufal Elyzar"),
        ("NIM", ":", "2310817210019"),
        ("Kelas", ":", "Teknologi Informasi (Semester 7)"),
        ("Dosen Pengampu", ":", "Erika Maulidiya, S.Kom., M.Kom."),
    ]
    id_tbl = doc.add_table(rows=len(id_rows), cols=3)
    id_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    id_tbl.autofit = False
    remove_table_borders(id_tbl)
    for i, (k, sep, v) in enumerate(id_rows):
        row = id_tbl.rows[i]
        widths = [3.6, 0.5, 6.9]
        vals = [k, sep, v]
        for j, (w, txt) in enumerate(zip(widths, vals)):
            cell = row.cells[j]
            cell.width = Cm(w)
            set_cell_margins(cell, top=25, bottom=25, left=30, right=30)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            style_run(p.add_run(txt), size=12, bold=(j == 2 and i < 2))

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(46)
    p_spacer.paragraph_format.space_after = Pt(0)

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.line_spacing = 1.5
    style_run(
        p_inst.add_run(
            "PROGRAM STUDI TEKNOLOGI INFORMASI\n"
            "FAKULTAS TEKNIK\n"
            "UNIVERSITAS LAMBUNG MANGKURAT\n"
            "2026"
        ),
        size=12,
        bold=True,
    )

    # =========================================================
    # SECTION 2: DAFTAR ISI, DAFTAR TABEL, DAFTAR GAMBAR (ROMAN ii, iii, ...)
    # =========================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_page_margins(sec2)
    set_section_page_number(sec2, fmt="lowerRoman", start=2, show=True)

    add_front_heading(doc, "DAFTAR ISI", page_break=False)
    add_field_paragraph(doc, r'TOC \o "1-3" \h \z \u')

    add_front_heading(doc, "DAFTAR TABEL", page_break=True)
    add_field_paragraph(doc, r'TOC \h \z \c "Tabel"')

    add_front_heading(doc, "DAFTAR GAMBAR", page_break=True)
    add_field_paragraph(doc, r'TOC \h \z \c "Gambar"')

    # =========================================================
    # SECTION 3: BAB I - BAB V, DAFTAR PUSTAKA, LAMPIRAN (ARABIC 1, 2, ...)
    # =========================================================
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_page_margins(sec3)
    set_section_page_number(sec3, fmt="decimal", start=1, show=True)

    # ---------------------------------------------------------
    # BAB I PENDAHULUAN (1.1 - 1.8 SESUAI TEMPLATE)
    # ---------------------------------------------------------
    add_chapter(doc, "BAB I", "PENDAHULUAN", page_break=False)

    add_h2(doc, "1.1 Latar Belakang")
    add_body_p(doc, [
        "Banjir merupakan bencana hidrometeorologi yang kerap menimbulkan kerusakan infrastruktur, memutus akses jalan, serta merendam kawasan permukiman padat. Pada fase tanggap darurat, tim penyelamat dan pengambil keputusan memerlukan peta cakupan wilayah tergenang secara cepat untuk menentukan jalur evakuasi, distribusi bantuan, dan taksiran kerusakan awal [1]. Survei langsung ke lapangan sering terkendala oleh jalan yang tidak dapat dilalui serta risiko keselamatan petugas, sementara pemantauan melalui citra satelit optik kerap terhalang tutupan awan tebal saat hujan lebat berlangsung [2]."
    ])
    add_body_p(doc, [
        "Pemanfaatan wahana nirawak atau ",
        ("Unmanned Aerial Vehicle", {"italic": True}),
        " (UAV) menawarkan alternatif pemantauan yang lebih fleksibel karena mampu merekam citra udara resolusi tinggi di bawah lapisan awan pada ketinggian rendah hingga menengah [3], [4]. Sebagian besar studi pemetaan banjir terkini mengandalkan jaringan saraf tiruan mendalam seperti DeepLabV3+, U-Net, maupun ",
        ("Segment Anything Model", {"italic": True}),
        " (SAM) yang telah disetel ulang [5], [10]. Pendekatan ",
        ("deep learning", {"italic": True}),
        " memang mencapai akurasi tinggi, tetapi menuntut ribuan data beranotasi piksel, perangkat GPU berkapasitas besar, dan waktu pelatihan yang panjang [4], [10]."
    ])
    add_body_p(doc, [
        "Sebagai alternatif yang ringan dan transparan, Simantiris dan Panagiotakis [7] menunjukkan bahwa segmentasi banjir tanpa pengawasan (",
        ("unsupervised", {"italic": True}),
        ") berbasis ruang warna CIE L*a*b* pada kumpulan data publik ",
        ("Flood Area Segmentation", {"italic": True}),
        " [11] mampu memisahkan komponen kecerahan (L*) dari kromatisitas warna (a* dan b*), dengan capaian akurasi 87,4% dan F1-Score 80,9% tanpa pelatihan model. Di sisi lain, Feng et al. [2] membuktikan bahwa fitur tekstur orde kedua ",
        ("Gray-Level Co-occurrence Matrix", {"italic": True}),
        " (GLCM) [14] membantu membedakan karakteristik permukaan air dan objek perkotaan pada citra UAV. Penelitian ini mengimplementasikan rangkaian pengolahan citra klasik yang menggabungkan ",
        ("Median Filter", {"italic": True}),
        " [15], transformasi CIE L*a*b* dengan ",
        ("Contrast Limited Adaptive Histogram Equalization", {"italic": True}),
        " (CLAHE) pada kanal L* [8], [12], [13], segmentasi ",
        ("K-Means Clustering", {"italic": True}),
        " [16], [17] beserta operasi morfologi matematika [18], serta ekstraksi fitur tekstur GLCM tertopeng (",
        ("masked GLCM", {"italic": True}),
        ") dan estimasi persentase luas genangan."
    ])

    add_h2(doc, "1.2 Masalah Nyata (Real-World Problem)")
    add_body_p(doc, [
        "Masalah nyata di lapangan saat bencana banjir terjadi adalah lambatnya pemetaan batas dan luas wilayah terendam apabila petugas tanggap darurat harus memeriksa ratusan foto drone secara manual satu per satu [1], [5]. Pelabelan manual oleh operator memakan waktu lama, rentan terhadap perbedaan penilaian antarpetugas, dan menunda pengambilan keputusan prioritas evakuasi, penyaluran logistik, serta taksiran kerugian fisik di kawasan permukiman terdampak. Instansi penanggulangan bencana maupun tim relawan membutuhkan metode pemrosesan otomatis yang ringan, dapat dijalankan pada komputer standar tanpa GPU khusus, dan mampu menyajikan estimasi luas genangan secara cepat."
    ])

    add_h2(doc, "1.3 Masalah Teknologi Informasi / Computing")
    add_body_p(doc, "Apabila masalah lapangan tersebut diterjemahkan ke ranah pengolahan citra digital, pemisahan piksel genangan banjir pada citra udara RGB menghadapi tiga kendala komputasional utama:", indent=False)
    add_numbered_item(doc, "1.", [
        ("Kontras antar-kelas rendah pada ruang warna RGB: ", {"bold": True}),
        "Air banjir membawa sedimen tersuspensi dan lumpur sehingga pantulan spektralnya bergeser ke rona cokelat keruh atau hijau kekuningan. Warna tersebut tumpang tindih dengan piksel tanah basah, jalan berlumpur, dan atap bangunan kusam sehingga pengambangan global sederhana pada citra derajat keabuan seperti Otsu sering menghasilkan kesalahan deteksi tinggi [5], [6], [7]."
    ])
    add_numbered_item(doc, "2.", [
        ("Ketidakseragaman iluminasi dan pantulan spekular: ", {"bold": True}),
        "Pencahayaan di ruang terbuka memicu pantulan spekular cahaya langit di bagian air yang terbuka sekaligus bayangan gelap pohon dan bangunan di tepi genangan. Karena RGB menyatukan informasi kecerahan dan warna pada ketiga kanalnya, satu badan air yang sama mudah terpecah ke beberapa klaster intensitas berbeda [8]."
    ])
    add_numbered_item(doc, "3.", [
        ("Derau frekuensi tinggi dan bias latar belakang pada ekstraksi tekstur: ", {"bold": True}),
        "Riak permukaan air, ranting pepohonan, dan puing mengapung menimbulkan derau lokal yang memicu lubang kecil di dalam air serta bercak salah deteksi di daratan [9]. Selain itu, perhitungan GLCM pada objek bertopeng yang tidak mengecualikan piksel latar belakang nol menyebabkan pasangan (0, 0) mendominasi matriks dan membiaskan fitur tekstur."
    ])

    add_h2(doc, "1.4 Rumusan Masalah")
    add_body_p(doc, "Berdasarkan uraian di atas, pertanyaan penelitian yang dijawab melalui implementasi dan pengujian adalah:", indent=False)
    add_numbered_item(doc, "1.", [
        "Bagaimana pengaruh prapemrosesan citra menggunakan ",
        ("Median Filter", {"italic": True}),
        " dan CLAHE pada kanal luminansi ruang warna CIE L*a*b* terhadap pelestarian struktur citra (MSE, PSNR, dan SSIM) serta terhadap hasil segmentasi dibandingkan tanpa prapemrosesan?"
    ])
    add_numbered_item(doc, "2.", [
        "Bagaimana kinerja segmentasi ",
        ("K-Means Clustering", {"italic": True}),
        " pada ruang warna CIE L*a*b* dengan seleksi klaster air otomatis dan operasi morfologi (",
        ("closing", {"italic": True}),
        " dan ",
        ("opening", {"italic": True}),
        ") jika dibandingkan dengan metode dasar Otsu ",
        ("grayscale", {"italic": True}),
        " dan K-Means RGB terhadap ",
        ("ground-truth mask", {"italic": True}),
        " pada metrik Accuracy, Precision, Recall, F1-Score, dan Intersection over Union (IoU)?"
    ])
    add_numbered_item(doc, "3.", [
        "Bagaimana karakteristik tekstur permukaan genangan banjir berdasarkan fitur ",
        ("masked GLCM", {"italic": True}),
        " (Contrast, Correlation, Energy, dan Homogeneity) serta seberapa akurat estimasi ",
        ("Flood Coverage Ratio", {"italic": True}),
        " dibandingkan dengan rasio luas pada ",
        ("ground-truth mask", {"italic": True}),
        "?"
    ])

    add_h2(doc, "1.5 Tujuan")
    add_body_p(doc, "Tujuan yang hendak dicapai dan diukur melalui keluaran citra serta metrik evaluasi meliputi:", indent=False)
    add_numbered_item(doc, "1.", [
        "Menerapkan dan mengevaluasi prapemrosesan ",
        ("Median Filter", {"italic": True}),
        " serta CLAHE pada ruang warna CIE L*a*b* dengan mengukur tingkat kemiripan struktur menggunakan MSE, PSNR, dan SSIM, serta memverifikasi kontribusinya melalui studi ablasi segmentasi."
    ])
    add_numbered_item(doc, "2.", [
        "Mengimplementasikan segmentasi ",
        ("K-Means Clustering", {"italic": True}),
        " berbasis ruang warna CIE L*a*b* dengan seleksi klaster air otomatis dan penyempurnaan morfologi, lalu membandingkan kinerjanya terhadap metode ",
        ("baseline", {"italic": True}),
        " menggunakan ",
        ("Confusion Matrix", {"italic": True}),
        " tingkat piksel (Accuracy, Precision, Recall, F1-Score, dan IoU)."
    ])
    add_numbered_item(doc, "3.", [
        "Mengekstraksi empat fitur tekstur ",
        ("masked GLCM", {"italic": True}),
        " (Contrast, Correlation, Energy, dan Homogeneity) khusus pada area genangan hasil segmentasi serta menghitung ",
        ("Flood Coverage Ratio", {"italic": True}),
        " beserta galat estimasinya (",
        ("Mean Absolute Error", {"italic": True}),
        ") terhadap ",
        ("ground-truth", {"italic": True}),
        "."
    ])

    add_h2(doc, "1.6 Manfaat")
    add_body_p(doc, [
        "Secara akademis, penelitian ini memberikan bukti eksperimental mengenai sejauh mana kombinasi ruang warna CIE L*a*b*, CLAHE, K-Means, dan operasi morfologi mampu menangani segmentasi objek amorf berkontras rendah tanpa bergantung pada komputasi GPU maupun pelatihan data berlabel dalam jumlah besar. Evaluasi ablasi yang disertakan juga memperjelas kondisi saat metode pengolahan citra klasik bekerja baik maupun saat mengalami kegagalan."
    ])
    add_body_p(doc, [
        "Secara praktis, implementasi alur pemrosesan ini menghasilkan prototipe estimasi persentase luas genangan banjir yang ringan dan dapat dijalankan pada komputer standar maupun Google Colaboratory. Hasil karakterisasi tekstur GLCM dan peta kontur genangan diharapkan dapat menjadi referensi awal pemetaan cepat pascabencana serta bahan pembelajaran bagi mahasiswa mata kuliah Pengolahan Citra Digital."
    ])

    add_h2(doc, "1.7 Batasan Masalah")
    add_body_p(doc, "Agar pembahasan terarah dan sesuai ruang lingkup evaluasi, penelitian ini dibatasi pada ketentuan berikut:", indent=False)
    add_numbered_item(doc, "1.", [
        "Data yang diolah berasal dari ",
        ("Flood Area Segmentation Dataset", {"italic": True}),
        " pada repositori Kaggle [11] sebanyak 290 pasang citra udara RGB berformat .jpg dan ",
        ("ground-truth mask", {"italic": True}),
        " berformat .png."
    ])
    add_numbered_item(doc, "2.", [
        "Seluruh citra masukan dan ",
        ("ground-truth mask", {"italic": True}),
        " diseragamkan ukurannya menjadi 512 x 512 piksel untuk menstandarkan skala jarak piksel GLCM serta menjaga efisiensi komputasi, dengan menyadari adanya penyesuaian rasio aspek pada citra non-persegi."
    ])
    add_numbered_item(doc, "3.", [
        "Segmentasi dilakukan secara biner ke dalam dua kelas, yaitu kelas genangan banjir (",
        ("foreground", {"italic": True}),
        ", nilai 1 atau putih) dan kelas non-banjir atau daratan (",
        ("background", {"italic": True}),
        ", nilai 0 atau hitam)."
    ])
    add_numbered_item(doc, "4.", [
        "Dataset dibagi secara terstratifikasi menjadi 20% subset kalibrasi (58 citra) untuk menentukan parameter dan profil warna acuan klaster air, serta 80% subset pengujian (232 citra) untuk pelaporan evaluasi akhir."
    ])
    add_numbered_item(doc, "5.", [
        "Implementasi berfokus pada metode pengolahan citra klasik menggunakan Python (OpenCV, Scikit-Image, Scikit-Learn, NumPy, Pandas, Matplotlib) tanpa pelatihan model ",
        ("deep learning", {"italic": True}),
        "."
    ])

    add_h2(doc, "1.8 Impact dan Insight yang Diharapkan")
    add_body_p(doc, [
        "Dampak (",
        ("impact", {"italic": True}),
        ") yang diharapkan dari penelitian ini adalah tersedianya alur pemetaan genangan banjir berbasis pengolahan citra klasik yang transparan, dapat direproduksi pada CPU biasa, dan mampu membantu pemetaan cepat area terendam tanpa kebutuhan GPU mahal. Sementara itu, wawasan teknis (",
        ("insight", {"italic": True}),
        ") yang diharapkan diperoleh meliputi pemahaman empiris tentang kontribusi peningkatan kontras lokal CLAHE pada kanal L* terhadap segmentasi, identifikasi batas nyata performa K-Means pada berbagai proporsi luas banjir (dari sempit hingga luas), serta pembuktian kuantitatif mengenai pentingnya prosedur ",
        ("masked GLCM", {"italic": True}),
        " dibandingkan perhitungan GLCM naif pada objek bertopeng."
    ])

    # ---------------------------------------------------------
    # BAB II LANDASAN TEORI DAN PENELITIAN TERKAIT (2.1 - 2.6)
    # ---------------------------------------------------------
    add_chapter(doc, "BAB II", "LANDASAN TEORI DAN PENELITIAN TERKAIT", page_break=True)

    add_h2(doc, "2.1 Objek dan Karakteristik Citra")
    add_body_p(doc, [
        "Objek utama penelitian ini adalah area genangan air banjir pada citra udara optik yang direkam oleh wahana UAV dari ketinggian rendah hingga menengah [1], [3]. Citra masukan bertipe citra berwarna RGB 8-bit per kanal (3 kanal: merah, hijau, dan biru) dengan resolusi spasial beragam, didampingi citra topeng biner (",
        ("ground-truth mask", {"italic": True}),
        ") 1-kanal sebagai acuan evaluasi [11]. Berbeda dengan badan air jernih seperti laut dalam atau danau bersih yang menyerap cahaya merah sehingga tampak gelap atau kebiruan, genangan banjir di daratan mengandung sedimen lumpur, tanah liat, dan bahan organik tersuspensi dalam konsentrasi tinggi. Kondisi tersebut meningkatkan pantulan spektrum merah dan hijau sehingga air banjir tampak cokelat pekat, kekuningan, atau hijau keruh [5]."
    ])
    add_body_p(doc, [
        "Tantangan visual utama pada citra udara banjir mencakup tiga aspek: kemiripan warna antara air berlumpur dan permukaan tanah atau atap kusam, ketidakseragaman iluminasi akibat pantulan spekular cahaya matahari maupun bayangan pepohonan di tepi genangan [7], serta bentuk genangan yang tidak beraturan (amorf) dengan riak air atau puing mengapung di permukaannya [9]. Karakteristik tersebut menuntut pemrosesan citra yang mampu memisahkan kecerahan dari warna murni sekaligus menjaga batas tepi objek."
    ])

    add_h2(doc, "2.2 Konsep Dasar Pengolahan Citra")
    add_body_p(doc, [
        "Pengolahan citra digital pada penelitian ini memadukan tiga operasi inti secara berurutan sesuai kerangka Gonzalez dan Woods [9]. Pertama, perbaikan kualitas citra (",
        ("image enhancement", {"italic": True}),
        ") bertujuan meredam derau impulsif dan memperbaiki kontras lokal agar fitur visual objek lebih mudah dibedakan dari latar belakang. Kedua, segmentasi citra (",
        ("image segmentation", {"italic": True}),
        ") mempartisi matriks piksel ke dalam wilayah homogen berdasarkan kesamaan vektor warna dan kecerahan tanpa memerlukan data latih berlabel, lalu menyempurnakan bentuk geometris hasil biner melalui operasi morfologi matematika. Ketiga, ekstraksi fitur (",
        ("feature extraction", {"italic": True}),
        ") mengisolasi wilayah objek (",
        ("Region of Interest", {"italic": True}),
        " atau ROI) untuk menghitung deskriptor tekstur orde kedua serta fitur geometris rasio luas genangan."
    ])

    add_h2(doc, "2.3 Metode yang Digunakan")

    add_h3(doc, "2.3.1 Reduksi Derau dengan Median Filter")
    add_body_p(doc, [
        "Menurut Gonzalez dan Woods [9] serta Huang et al. [15], ",
        ("Median Filter", {"italic": True}),
        " adalah penapis spasial non-linier berbasis statistik urutan yang menggantikan nilai intensitas piksel pusat dengan nilai median dari seluruh piksel di dalam jendela ketetanggaan ",
        ("S", {"italic": True}), ("xy", {"sub": True}),
        " berukuran ",
        ("m", {"italic": True}), " x ", ("m", {"italic": True}),
        ", sebagaimana Persamaan (2.1). Metode ini dipilih dibanding ",
        ("Mean Filter", {"italic": True}),
        " atau ",
        ("Gaussian Filter", {"italic": True}),
        " karena mampu meredam bintik riak air dan derau impulsif sambil mempertahankan ketajaman transisi tepi antara genangan air dan daratan [9], [15]."
    ])
    add_equation(doc, [
        ("g", {"italic": True}), ("(x, y) = median { ", {}),
        ("f", {"italic": True}), ("(s, t) | (s, t) ∈ ", {}),
        ("S", {"italic": True}), ("xy", {"sub": True}), (" }", {})
    ], "2.1")

    add_h3(doc, "2.3.2 Transformasi Ruang Warna CIE L*a*b* dan CLAHE pada Kanal L*")
    add_body_p(doc, [
        "Ruang warna CIE L*a*b* dirancang mendekati keseragaman persepsi visual manusia sehingga jarak Euclidean antardua titik warna selaras dengan perbedaan warna yang diamati mata [8], [9]. Berbeda dengan RGB yang menyatukan kecerahan dan warna pada ketiga kanalnya, CIE L*a*b* memisahkan kanal kecerahan L* (",
        ("lightness", {"italic": True}),
        ", 0 hingga 100) dari sumbu kromatisitas hijau-merah (a*) dan biru-kuning (b*). Pada representasi OpenCV 8-bit, ketiga kanal dipetakan ke [0, 255] dengan titik netral kromatisitas pada nilai 128. Pemisahan L* dari a* dan b* membuat warna lumpur kekuningan lebih terpisah dari vegetasi hijau dan lebih stabil terhadap bayangan [7]."
    ])
    add_body_p(doc, [
        "Untuk memperbaiki kontras lokal di tepi genangan yang tertutup bayangan tanpa mengubah rona kromatisitas asli, diterapkan ",
        ("Contrast Limited Adaptive Histogram Equalization", {"italic": True}),
        " (CLAHE) [12], [13] khusus pada kanal L*. CLAHE membagi citra menjadi blok lokal berukuran tetap (",
        ("tiles", {"italic": True}),
        ", misalnya 8 x 8), memotong puncak histogram pada ambang batas (",
        ("clip limit", {"italic": True}),
        ") agar derau pada area homogen tidak ikut teramplifikasi, mendistribusikan kelebihannya ke seluruh ",
        ("bin", {"italic": True}),
        ", lalu menghaluskan perbatasan blok dengan interpolasi bilinear [12], [13]."
    ])

    add_h3(doc, "2.3.3 Segmentasi Otsu, K-Means Clustering, dan Operasi Morfologi")
    add_body_p(doc, [
        "Sebagai pembanding dasar, pengambangan Otsu memilih satu nilai ambang global ",
        ("T", {"italic": True}),
        " pada citra derajat keabuan dengan memaksimalkan varians antar-kelas (",
        ("between-class variance", {"italic": True}),
        ") [6]. Namun, ambang satu dimensi kurang memadai saat air keruh dan jalan memiliki tingkat kecerahan serupa. Untuk memanfaatkan seluruh kanal warna secara tanpa pengawasan, digunakan ",
        ("K-Means Clustering", {"italic": True}),
        " [16] yang mempartisi ",
        ("N", {"italic": True}),
        " vektor piksel ",
        ("x", {"italic": True}), ("i", {"sub": True}),
        " ke dalam ",
        ("K", {"italic": True}),
        " klaster ",
        ("C", {"italic": True}), ("j", {"sub": True}),
        " dengan meminimalkan fungsi objektif ",
        ("Within-Cluster Sum of Squares", {"italic": True}),
        " (WCSS) pada Persamaan (2.2), menggunakan inisialisasi ",
        ("k-means++", {"italic": True}),
        " agar pusat klaster awal tersebar optimal [17]."
    ])
    add_equation(doc, [
        ("J", {"italic": True}), (" = Σ", {}), ("j=1..K", {"sub": True}),
        (" Σ", {}), ("i∈C", {"sub": True}), ("j", {"sub": True}),
        (" || ", {}), ("x", {"italic": True}), ("i", {"sub": True}),
        (" - ", {}), ("μ", {"italic": True}), ("j", {"sub": True}),
        (" ||", {}), ("2", {"sup": True})
    ], "2.2")
    add_body_p(doc, [
        "Karena K-Means bekerja per piksel tanpa informasi ketetanggaan spasial, topeng biner awal disempurnakan dengan operasi morfologi matematika [9], [18] menggunakan elemen penstruktur ",
        ("B", {"italic": True}),
        ". Operasi ",
        ("closing", {"italic": True}),
        " pada Persamaan (2.3) menambal lubang kecil pantulan cahaya di dalam air, sedangkan operasi ",
        ("opening", {"italic": True}),
        " pada Persamaan (2.4) menghilangkan bintik salah deteksi berukuran kecil di daratan."
    ], indent=False)
    add_equation(doc, [
        ("A", {"italic": True}), (" • ", {}), ("B", {"italic": True}),
        (" = (", {}), ("A", {"italic": True}), (" ⊕ ", {}), ("B", {"italic": True}),
        (") ⊖ ", {}), ("B", {"italic": True})
    ], "2.3")
    add_equation(doc, [
        ("A", {"italic": True}), (" ○ ", {}), ("B", {"italic": True}),
        (" = (", {}), ("A", {"italic": True}), (" ⊖ ", {}), ("B", {"italic": True}),
        (") ⊕ ", {}), ("B", {"italic": True})
    ], "2.4")

    add_h3(doc, "2.3.4 Ekstraksi Fitur Masked GLCM dan Flood Coverage Ratio")
    add_body_p(doc, [
        ("Gray-Level Co-occurrence Matrix", {"italic": True}),
        " (GLCM) [14] mencatat probabilitas kemunculan bersama ",
        ("P(i, j)", {"italic": True}),
        " dua piksel beraras keabuan ",
        ("i", {"italic": True}),
        " dan ",
        ("j", {"italic": True}),
        " pada jarak ",
        ("d", {"italic": True}),
        " dan sudut orientasi θ (0°, 45°, 90°, 135°). Empat deskriptor tekstur utama dirumuskan pada Persamaan (2.5) hingga (2.8), sedangkan rasio luas genangan (",
        ("Flood Coverage Ratio", {"italic": True}),
        ") dirumuskan pada Persamaan (2.9) [2], [3], [14]. Pada objek bertopeng, baris dan kolom ke-0 (piksel latar belakang di luar ",
        ("mask", {"italic": True}),
        ") dibuang sebelum normalisasi probabilitas agar fitur ",
        ("Energy", {"italic": True}),
        " dan ",
        ("Homogeneity", {"italic": True}),
        " tidak meningkat semu."
    ])
    add_equation(doc, [
        ("Contrast = Σ", {}), ("i,j", {"sub": True}),
        (" |", {}), ("i", {"italic": True}), (" - ", {}), ("j", {"italic": True}), ("|", {}), ("2", {"sup": True}),
        (" P(i, j)", {"italic": True})
    ], "2.5")
    add_equation(doc, [
        ("Correlation = Σ", {}), ("i,j", {"sub": True}),
        (" [ (i - μ", {"italic": True}), ("i", {"sub": True}), (")(j - μ", {"italic": True}), ("j", {"sub": True}),
        (") P(i, j) ] / (σ", {"italic": True}), ("i", {"sub": True}), (" σ", {"italic": True}), ("j", {"sub": True}), (")", {})
    ], "2.6")
    add_equation(doc, [
        ("Energy = [ Σ", {}), ("i,j", {"sub": True}),
        (" P(i, j)", {"italic": True}), ("2", {"sup": True}), (" ]", {}), ("1/2", {"sup": True})
    ], "2.7")
    add_equation(doc, [
        ("Homogeneity = Σ", {}), ("i,j", {"sub": True}),
        (" P(i, j) / (1 + |i - j|)", {"italic": True})
    ], "2.8")
    add_equation(doc, [
        ("Flood Coverage Ratio (%) = [ Σ", {}), ("x,y", {"sub": True}),
        (" M", {"italic": True}), ("pred", {"sub": True}), ("(x, y) / (H × W) ] × 100%", {})
    ], "2.9")

    add_h2(doc, "2.4 Dasar Metrik Evaluasi")
    add_body_p(doc, [
        "Evaluasi penelitian menggunakan dua kelompok metrik yang selaras dengan jenis keluaran setiap tahap. Pertama, tahap prapemrosesan dievaluasi secara ",
        ("Full-Reference", {"italic": True}),
        " menggunakan ",
        ("Mean Squared Error", {"italic": True}),
        " (MSE), ",
        ("Peak Signal-to-Noise Ratio", {"italic": True}),
        " (PSNR), dan ",
        ("Structural Similarity Index Measure", {"italic": True}),
        " (SSIM) pada Persamaan (2.10) hingga (2.12) [19]. MSE dan PSNR mengukur selisih intensitas piksel terhadap citra referensi asli, sedangkan SSIM menilai pelestarian struktur spasial tepi objek sehingga tetap relevan saat CLAHE sengaja menggeser distribusi kontras [19]."
    ])
    add_equation(doc, [
        ("MSE = [ 1 / (H × W) ] Σ", {}), ("x=0..H-1", {"sub": True}),
        (" Σ", {}), ("y=0..W-1", {"sub": True}),
        (" [ I", {"italic": True}), ("ref", {"sub": True}), ("(x, y) - I", {"italic": True}),
        ("prep", {"sub": True}), ("(x, y) ]", {}), ("2", {"sup": True})
    ], "2.10")
    add_equation(doc, [
        ("PSNR = 10 × log", {}), ("10", {"sub": True}),
        (" ( MAX", {}), ("I", {"sub": True}), ("2", {"sup": True}), (" / MSE )", {})
    ], "2.11")
    add_equation(doc, [
        ("SSIM(x, y) = [ (2μ", {}), ("x", {"sub": True}), ("μ", {}), ("y", {"sub": True}),
        (" + C", {}), ("1", {"sub": True}), (")(2σ", {}), ("xy", {"sub": True}),
        (" + C", {}), ("2", {"sub": True}), (") ] / [ (μ", {}), ("x", {"sub": True}),
        ("2", {"sup": True}), (" + μ", {}), ("y", {"sub": True}), ("2", {"sup": True}),
        (" + C", {}), ("1", {"sub": True}), (")(σ", {}), ("x", {"sub": True}),
        ("2", {"sup": True}), (" + σ", {}), ("y", {"sub": True}), ("2", {"sup": True}),
        (" + C", {}), ("2", {"sub": True}), (") ]", {})
    ], "2.12")
    add_body_p(doc, [
        "Kedua, karena tersedia ",
        ("ground-truth mask", {"italic": True}),
        " biner, hasil segmentasi dievaluasi pada tingkat piksel menggunakan ",
        ("Confusion Matrix", {"italic": True}),
        " (TP, TN, FP, FN) melalui Accuracy, Precision, Recall, F1-Score (koefisien Dice), dan ",
        ("Intersection over Union", {"italic": True}),
        " (IoU atau indeks Jaccard) pada Persamaan (2.13) hingga (2.17) [5], [20]. Penekanan diberikan pada F1-Score dan IoU sebab akurasi piksel saja dapat menyesatkan saat proporsi kelas banjir dan daratan tidak seimbang [20]. Selain itu, akurasi estimasi luas genangan diukur dengan ",
        ("Mean Absolute Error", {"italic": True}),
        " (MAE) dalam satuan poin persentase (pp) antara ",
        ("Flood Coverage Ratio", {"italic": True}),
        " prediksi dan ",
        ("ground-truth", {"italic": True}),
        "."
    ], indent=False)
    add_equation(doc, [("Accuracy = (TP + TN) / (TP + TN + FP + FN)", {})], "2.13")
    add_equation(doc, [("Precision = TP / (TP + FP)", {})], "2.14")
    add_equation(doc, [("Recall = TP / (TP + FN)", {})], "2.15")
    add_equation(doc, [("F1-Score (Dice) = 2 × TP / (2 × TP + FP + FN)", {})], "2.16")
    add_equation(doc, [("IoU (Jaccard) = TP / (TP + FP + FN)", {})], "2.17")

    add_h2(doc, "2.5 Ringkasan Penelitian Terkait")
    add_body_p(doc, [
        "Kajian segmentasi genangan banjir pada citra udara UAV berkembang melalui jalur pengolahan citra klasik [2], [3], [7] dan jalur pembelajaran mendalam [4], [5], [10]. Ringkasan enam penelitian relevan beserta masalah, dataset, metode, hasil, serta keterkaitannya disajikan pada Tabel 2.1."
    ])

    add_caption_seq(doc, "Tabel", 2, "Ringkasan Penelitian Terkait Segmentasi Genangan Banjir pada Citra Udara", is_table=True)
    lit_headers = ["Judul / Penulis / Tahun", "Masalah & Dataset", "Metode & Hasil", "Gap & Keterkaitan"]
    lit_rows = [
        [
            "Unsupervised Color-Based Flood Segmentation in UAV Imagery; Simantiris & Panagiotakis (2024) [7], Remote Sensing (Q1)",
            "Air banjir keruh, pantulan cahaya, dan bayangan tanpa data latih; Flood Area Segmentation (290 citra UAV) & FloodNet",
            "Komponen ruang warna CIE L*a*b*, indeks warna RGB, dan peta probabilitas; Akurasi 87,4% dan F1-Score 80,9% tanpa pelatihan",
            "Belum menguji peningkatan kontras lokal (CLAHE) dan belum mengekstraksi tekstur GLCM; menjadi acuan utama dataset dan pembanding eksternal."
        ],
        [
            "Rapid Flood Mapping from Aerial Imagery Using Fine-Tuned SAM and ResNet-Backboned U-Net; Shokati et al. (2026) [10], HESS (Q1)",
            "Batas genangan kompleks antar lokasi geografis; citra udara resolusi tinggi (UAV dan helikopter)",
            "Fine-tuned SAM dan ResNet-backboned U-Net (ResNet-50/101); pemetaan batas banjir akurat berbasis IoU dan F1-Score",
            "Membutuhkan GPU besar, data berlabel, dan tidak menghasilkan fitur tekstur eksplisit; memotivasi alternatif klasik yang ringan."
        ],
        [
            "FloodNet: A High Resolution Aerial Imagery Dataset for Post Flood Scene Understanding; Rahnemoonfar et al. (2021) [5], IEEE Access (Q1)",
            "Kemiripan visual air keruh dengan jalan basah dan objek amorf; FloodNet (2.343 citra UAV pasca-Badai Harvey)",
            "Segmentasi semantik DeepLabV3+, PSPNet, dan ENet; menetapkan tolok ukur evaluasi IoU tingkat piksel",
            "Model terawasi butuh anotasi mahal dan rentan perubahan iluminasi; mendasari protokol evaluasi IoU dan F1-Score."
        ],
        [
            "Deep Convolutional Neural Network for Flood Extent Mapping Using UAV Data; Gebrehiwot et al. (2019) [4], Sensors (Q1/Q2)",
            "Pemetaan batas genangan di bawah kanopi vegetasi; citra UAV banjir North Carolina",
            "Fully Convolutional Network (FCN) berbasis VGG dibanding SVM; FCN melampaui SVM",
            "Bergantung pada pelatihan terawasi dan tidak menguji ruang warna perseptual tanpa pelatihan."
        ],
        [
            "Unmanned Aerial Vehicle Systems for Remote Estimation of Flooded Areas; Popescu et al. (2017) [3], Sensors (Q1/Q2)",
            "Estimasi cepat luas daerah tergenang di pedesaan; citra UAV wilayah banjir Rumania",
            "Matriks ko-okurensi kromatik (CCM), dimensi fraktal, dan jaringan saraf; estimasi proporsi wilayah tergenang",
            "Belum dievaluasi pada dataset publik standar dengan ground-truth piksel; menginspirasi fitur Flood Coverage Ratio."
        ],
        [
            "Urban Flood Mapping Based on UAV Remote Sensing and Random Forest; Feng et al. (2015) [2], Water (Q1/Q2)",
            "Tumpang tindih spektral antara air banjir dan objek perkotaan; citra mini-UAV Yuyao, Tiongkok",
            "Fitur spektral + tekstur GLCM dengan Random Forest; Akurasi 87,3% dan Kappa 0,746",
            "Bersifat supervised dan belum memakai CIE L*a*b* unsupervised; mendasari penambahan ekstraksi tekstur GLCM."
        ],
    ]
    add_black_table(doc, lit_headers, lit_rows, [3.6, 3.3, 3.8, 3.9], font_size=8.6)

    add_h2(doc, "2.6 Research Gap dan Posisi Penelitian")
    add_body_p(doc, [
        "Berdasarkan Tabel 2.1, penelitian ini menempatkan diri pada celah antara segmentasi tanpa pengawasan berbasis ruang warna CIE L*a*b* [7] dan karakterisasi tekstur permukaan air menggunakan GLCM pada citra UAV banjir [2]. Tanpa mengklaim penciptaan algoritma baru, kebaruan penerapan yang realistis pada penelitian ini adalah mengintegrasikan prapemrosesan ",
        ("Median Filter", {"italic": True}),
        " + CLAHE pada kanal L*, pengelompokan K-Means terkalibrasi pada subset terpisah, studi ablasi terkontrol terhadap ",
        ("baseline", {"italic": True}),
        " Otsu dan K-Means RGB, serta prosedur ",
        ("masked GLCM", {"italic": True}),
        " yang membandingkan langsung bias piksel nol terhadap GLCM naif pada 232 citra uji publik [11]."
    ])

    # ---------------------------------------------------------
    # BAB III METODOLOGI PENELITIAN (3.1 - 3.6 SESUAI TEMPLATE)
    # ---------------------------------------------------------
    add_chapter(doc, "BAB III", "METODOLOGI PENELITIAN", page_break=True)

    add_h2(doc, "3.1 Rancangan dan Jenis Proses Citra")
    add_body_p(doc, [
        "Penelitian ini menerapkan kombinasi tiga proses pengolahan citra secara berurutan: perbaikan kualitas citra (",
        ("image enhancement", {"italic": True}),
        ") untuk meredam derau riak air dan menajamkan kontras lokal di area berbayang, segmentasi citra (",
        ("image segmentation", {"italic": True}),
        ") untuk memisahkan piksel genangan banjir dari daratan ke dalam topeng biner, serta ekstraksi fitur (",
        ("feature extraction", {"italic": True}),
        ") untuk mengarakterisasi kehalusan tekstur permukaan air melalui ",
        ("masked GLCM", {"italic": True}),
        " dan menghitung rasio luas genangan."
    ])

    add_h2(doc, "3.2 Alat dan Bahan")
    add_body_p(doc, "Ringkasan perangkat keras, perangkat lunak, dan bahan data yang digunakan dalam implementasi disajikan pada Tabel 3.1.", indent=False)
    add_caption_seq(doc, "Tabel", 3, "Spesifikasi Alat dan Bahan Penelitian", is_table=True)
    ab_tool_headers = ["Komponen", "Spesifikasi / Fungsi"]
    ab_tool_rows = [
        ["Perangkat keras", "Komputer pribadi (CPU multi-core, RAM minimal 8 GB, tanpa akselerasi GPU khusus) untuk eksekusi seluruh pipeline dan evaluasi."],
        ["Perangkat lunak", "Python 3.13 (serta versi notebook Google Colaboratory); pustaka OpenCV (cv2), Scikit-Image (skimage), Scikit-Learn (sklearn), NumPy, Pandas, dan Matplotlib."],
        ["Bahan / dataset", "Flood Area Segmentation Dataset (Faizal Karim, Kaggle, 2022) [11] sebanyak 290 pasang citra udara RGB dan ground-truth mask biner, serta 20 literatur ilmiah acuan."],
    ]
    add_black_table(doc, ab_tool_headers, ab_tool_rows, [3.6, 11.0], font_size=9.5)

    add_h2(doc, "3.3 Dataset dan Sumber Data")
    add_body_p(doc, "Informasi lengkap mengenai sumber, jumlah, format, kelas, pembagian data, serta karakteristik dataset dirangkum pada Tabel 3.2.", indent=False)
    add_caption_seq(doc, "Tabel", 3, "Informasi dan Karakteristik Dataset Penelitian", is_table=True)
    ds_headers = ["Aspek Dataset", "Informasi"]
    ds_rows = [
        ["Sumber / URL", "Flood Area Segmentation Dataset oleh Faizal Karim (Kaggle, 2022), tersedia terbuka untuk keperluan riset dan edukasi pada https://www.kaggle.com/datasets/faizalkarim/flood-area-segmentation [11]."],
        ["Jumlah dan format", "290 pasang citra (total 580 berkas): 290 citra udara RGB (.jpg, 8-bit per kanal) pada direktori Image dan 290 ground-truth mask (.png, 1 kanal) pada direktori Mask, dipetakan melalui metadata.csv."],
        ["Kelas / label", "2 kelas biner pada tingkat piksel: Kelas 1 (putih / intensitas >= 128) = Area Genangan Banjir (foreground); Kelas 0 (hitam / intensitas < 128) = Daratan / Non-Banjir (background)."],
        ["Pembagian data", "Split terstratifikasi berdasarkan kuartil persentase luas banjir (random_state = 42): 20% subset kalibrasi (58 citra) untuk profil acuan klaster air dan 80% subset pengujian (232 citra) untuk evaluasi akhir."],
        ["Karakteristik", "Resolusi asli sangat beragam: lebar 330 hingga 5.472 px (median 900 px), tinggi 219 hingga 3.648 px (median 540 px), rasio aspek 0,67 hingga 3,47 (median 1,60). Proporsi luas banjir berkisar 4,25% hingga 87,87% (rata-rata 40,70%). Seluruh 290 mask asli memiliki piksel perantara (anti-aliasing) di tepi objek sehingga memerlukan binerisasi eksplisit."],
    ]
    add_black_table(doc, ds_headers, ds_rows, [3.6, 11.0], font_size=9.2)

    add_h2(doc, "3.4 Alur Penelitian / Flowchart")
    add_body_p(doc, [
        "Diagram alir menyeluruh mulai dari akuisisi citra, pembagian subset kalibrasi dan uji, prapemrosesan, segmentasi beserta skenario pembanding, ekstraksi fitur, hingga evaluasi metrik diperlihatkan pada Gambar 3.1 dan diringkas pada Tabel 3.3."
    ])
    add_figure_block(
        doc,
        os.path.join(ASSETS_DIR, "flowchart_metodologi.png"),
        3,
        "Diagram Alir Metodologi Segmentasi Genangan Banjir dan Ekstraksi Fitur GLCM",
        embedded_images,
        width_cm=13.8,
    )

    add_caption_seq(doc, "Tabel", 3, "Ringkasan Kegiatan Setiap Tahap pada Alur Penelitian", is_table=True)
    flow_headers = ["Tahap", "Ringkasan Kegiatan"]
    flow_rows = [
        ["Input", "Memuat 290 pasang citra RGB (.jpg) dan mask (.png) berdasarkan metadata.csv, menyeragamkan ukuran ke 512 x 512 px (bilinear untuk RGB, nearest-neighbor untuk mask), binerisasi mask (>= 128), serta membagi data secara terstratifikasi menjadi 58 citra kalibrasi dan 232 citra uji."],
        ["Prapemrosesan", "Menerapkan Median Filter kernel 5 x 5 untuk meredam riak air, mengonversi RGB ke ruang warna CIE L*a*b*, serta menerapkan CLAHE (clipLimit = 2,0; tileGridSize = 8 x 8) khusus pada kanal luminansi L*."],
        ["Metode inti", "Normalisasi fitur per kanal (z-score), pengelompokan K-Means Clustering (k-means++, n_init = 10, max_iter = 300, K=2 dan K=3), pemilihan klaster air otomatis berbasis profil warna dan gradien Sobel hasil kalibrasi, serta pascapemrosesan morfologi Closing elips 7 x 7 dan Opening elips 5 x 5."],
        ["Output", "Menghasilkan Binary Mask prediksi, citra overlay kontur batas genangan pada citra RGB asli, 4 fitur tekstur masked GLCM (32 level, d=1, rata-rata 4 sudut), dan nilai Flood Coverage Ratio (%)."],
        ["Evaluasi", "Mengukur MSE, PSNR, dan SSIM tahap prapemrosesan; menghitung Confusion Matrix tingkat piksel (Accuracy, Precision, Recall, F1-Score, IoU) dan MAE luas pada 6 skenario (baseline, ablasi, usulan) di 232 citra uji; serta membandingkan masked GLCM terhadap GLCM Bitwise-AND naif."],
    ]
    add_black_table(doc, flow_headers, flow_rows, [3.2, 11.4], font_size=9.2)

    add_h2(doc, "3.5 Tahapan Prapemrosesan dan Metode")

    add_h3(doc, "3.5.1 Akuisisi, Standardisasi Dimensi, dan Binerisasi Mask")
    add_body_p(doc, [
        "Setiap pasangan citra RGB dan ",
        ("ground-truth mask", {"italic": True}),
        " dibaca sesuai daftar pada metadata.csv [11], lalu diseragamkan dimensinya menjadi 512 x 512 piksel. Citra RGB diubah ukurannya dengan interpolasi bilinear agar transisi intensitas tetap halus, sedangkan ",
        ("ground-truth mask", {"italic": True}),
        " diubah ukurannya dengan interpolasi ",
        ("nearest-neighbor", {"italic": True}),
        " [9] dan segera dibinerisasi pada ambang 128 (nilai >= 128 dipetakan menjadi 1 untuk banjir, selainnya 0 untuk daratan). Penyeragaman ke 512 x 512 menjaga konsistensi jarak ketetanggaan piksel (d = 1) pada GLCM serta waktu komputasi seragam."
    ])

    add_h3(doc, "3.5.2 Prapemrosesan Citra (Median Filter, CIE L*a*b*, dan CLAHE)")
    add_body_p(doc, [
        "Citra RGB 512 x 512 mula-mula disaring menggunakan ",
        ("Median Filter", {"italic": True}),
        " kernel 5 x 5 untuk menekan bintik riak air dan dedaunan halus tanpa mengaburkan garis tepi genangan [9], [15]. Hasil tapisan dikonversi dari RGB ke ruang warna CIE L*a*b* [8]. Selanjutnya, CLAHE dengan parameter ",
        ("clipLimit", {"italic": True}),
        " = 2,0 dan ",
        ("tileGridSize", {"italic": True}),
        " = (8, 8) diterapkan khusus pada kanal luminansi L* [12], [13] sehingga menghasilkan kanal ",
        ("L*", {"italic": True}), ("CLAHE", {"sub": True}),
        ", lalu digabungkan kembali bersama kanal a* dan b* asli. Untuk evaluasi ",
        ("Full-Reference", {"italic": True}),
        ", citra hasil prapemrosesan dikonversi kembali ke RGB dan dibandingkan dengan citra 512 x 512 sebelum prapemrosesan [19]."
    ])

    add_h3(doc, "3.5.3 Skenario Eksperimen Segmentasi (Baseline, Ablation, dan Metode Usulan)")
    add_body_p(doc, [
        "Untuk membuktikan kontribusi tiap komponen secara objektif, enam skenario segmentasi diujikan paralel pada 232 citra uji sebagaimana dirangkum pada Tabel 3.4. Pada seluruh skenario K-Means, matriks fitur 262.144 x ",
        ("D", {"italic": True}),
        " dinormalisasi per kanal (z-score) agar skala L*, a*, dan b* seimbang. Pusat klaster dicari dengan inisialisasi ",
        ("k-means++", {"italic": True}),
        " [16], [17] sebanyak 10 kali pengulangan, maksimum 300 iterasi, dan ",
        ("random seed", {"italic": True}),
        " 42. Seleksi klaster air dilakukan otomatis menggunakan profil rata-rata warna dan gradien Sobel 3 x 3 yang dikalibrasi pada 58 citra kalibrasi. Topeng biner awal dirapikan menggunakan ",
        ("Morphological Closing", {"italic": True}),
        " elips 7 x 7 diikuti ",
        ("Morphological Opening", {"italic": True}),
        " elips 5 x 5 [9], [18]."
    ])

    add_caption_seq(doc, "Tabel", 3, "Skenario Pengujian Segmentasi (Baseline, Ablation, dan Metode Usulan)", is_table=True)
    ab_headers = ["Kode", "Nama Skenario", "Prapemrosesan", "Fitur Segmentasi", "Pascapemrosesan"]
    ab_rows = [
        ["B1", "Baseline Otsu Grayscale", "Konversi Grayscale", "Intensitas 1-kanal (Otsu)", "Tanpa morfologi"],
        ["B2", "Baseline K-Means RGB", "Tanpa prapemrosesan", "Kanal R, G, B (N x 3)", "Closing 7x7 + Opening 5x5"],
        ["A1", "Ablation K-Means a*b*", "Median Filter 5x5", "Kanal a*, b* saja (N x 2)", "Closing 7x7 + Opening 5x5"],
        ["A2", "Ablation K-Means L*a*b* (Tanpa CLAHE)", "Median Filter 5x5", "Kanal L*, a*, b* (N x 3)", "Closing 7x7 + Opening 5x5"],
        ["P1", "Usulan: Median + CLAHE + K-Means L*a*b* (K=2)", "Median 5x5 + CLAHE L*", "Kanal L*_CLAHE, a*, b* (N x 3)", "Closing 7x7 + Opening 5x5"],
        ["P2", "Usulan: Median + CLAHE + K-Means L*a*b* (K=3)", "Median 5x5 + CLAHE L*", "Kanal L*_CLAHE, a*, b* (N x 3)", "Closing 7x7 + Opening 5x5"],
    ]
    add_black_table(doc, ab_headers, ab_rows, [1.2, 3.9, 2.8, 3.6, 3.1], font_size=9.0, center_cols=[0])

    add_h3(doc, "3.5.4 Isolasi ROI, Masked GLCM, dan Rasio Luas Genangan")
    add_body_p(doc, [
        "Area genangan banjir diisolasi dari citra derajat keabuan memakai topeng biner ",
        ("M", {"italic": True}), ("pred", {"sub": True}),
        ". Pada prosedur ",
        ("masked GLCM", {"italic": True}),
        ", piksel di dalam ROI banjir dikuantisasi ke 32 aras (nilai 1 hingga 32), sedangkan seluruh piksel non-banjir diberi label 0. Matriks ko-okurensi 33 x 33 dihitung pada jarak ",
        ("d", {"italic": True}),
        " = 1 piksel untuk sudut 0°, 45°, 90°, dan 135°, lalu baris ke-0 dan kolom ke-0 dibuang sebelum normalisasi probabilitas sehingga pasangan latar belakang maupun perbatasan tepi mask tidak terhitung [2], [14]. Selain empat fitur tekstur, dihitung pula ",
        ("Flood Coverage Ratio", {"italic": True}),
        " menggunakan Persamaan (2.9) pada ",
        ("M", {"italic": True}), ("pred", {"sub": True}),
        " dan dibandingkan dengan ",
        ("M", {"italic": True}), ("GT", {"sub": True}),
        "."
    ])

    add_h2(doc, "3.6 Rancangan Pengujian dan Evaluasi")
    add_body_p(doc, [
        "Pengujian dilakukan secara menyeluruh pada 232 citra uji tak terlihat (total 60.817.408 piksel) yang tidak pernah digunakan saat kalibrasi. Evaluasi mencakup tiga aspek: (1) uji ",
        ("Full-Reference", {"italic": True}),
        " (MSE, PSNR, SSIM) pada tahap Median Filter dan Median Filter + CLAHE [19]; (2) perbandingan kinerja segmentasi keenam skenario pada Tabel 3.4 menggunakan Accuracy, Precision, Recall, F1-Score, IoU (baik ",
        ("macro-average", {"italic": True}),
        " maupun ",
        ("pooled", {"italic": True}),
        "), serta MAE estimasi luas [20]; dan (3) evaluasi fitur tekstur ",
        ("masked GLCM", {"italic": True}),
        " dibanding GLCM ",
        ("Bitwise AND", {"italic": True}),
        " naif serta profil tekstur air dan daratan aktual. Capaian metode ",
        ("unsupervised", {"italic": True}),
        " Simantiris dan Panagiotakis [7] (Accuracy 87,4%, F1-Score 80,9%) dijadikan tolok ukur pembanding eksternal. Ringkasan transformasi data dari masukan sampai evaluasi disajikan pada Tabel 3.5."
    ])

    add_caption_seq(doc, "Tabel", 3, "Rancangan Transformasi Data dari Input hingga Evaluasi", is_table=True)
    io_headers = ["Tahap", "Input", "Operasi Utama", "Output dan Metrik"]
    io_rows = [
        ["1. Standardisasi", "Citra RGB (.jpg) & Mask (.png) berdimensi beragam", "Resize 512x512 (bilinear & nearest), binerisasi >= 128, split 20%/80%", "Matriks RGB (512x512x3) & Ground-Truth biner (512x512)"],
        ["2. Prapemrosesan", "Citra RGB (512x512x3)", "Median Filter 5x5, konversi CIE L*a*b*, CLAHE pada kanal L*", "Citra terpraproses + nilai MSE, PSNR, dan SSIM"],
        ["3. Segmentasi", "Citra L*a*b* terpraproses (dan skenario pembanding)", "K-Means Clustering (k-means++), seleksi klaster otomatis, Closing 7x7, Opening 5x5", "Binary Mask Prediksi + TP, TN, FP, FN, Accuracy, Precision, Recall, F1, IoU"],
        ["4. Ekstraksi Fitur", "Citra Grayscale + Binary Mask Prediksi", "ROI masking, Masked GLCM (32 level, d=1, 4 sudut), hitung rasio piksel", "Nilai Contrast, Correlation, Energy, Homogeneity + Flood Coverage Ratio (%) & MAE"],
        ["5. Penyajian Hasil", "Seluruh matriks hasil dan metrik", "Overlay kontur banjir, agregasi tabel ablasi & visualisasi before-after", "Gambar before-after, grafik evaluasi, dan tabel rekap kinerja akhir"],
    ]
    add_black_table(doc, io_headers, io_rows, [2.5, 3.3, 4.6, 4.2], font_size=9.0)

    # ---------------------------------------------------------
    # BAB IV HASIL DAN PEMBAHASAN (4.1 - 4.6 SESUAI TEMPLATE)
    # ---------------------------------------------------------
    add_chapter(doc, "BAB IV", "HASIL DAN PEMBAHASAN", page_break=True)

    add_h2(doc, "4.1 Lingkungan Implementasi dan Pengaturan Metode")
    add_body_p(doc, [
        "Seluruh rancangan pada Bab III diimplementasikan menggunakan Python 3.13 dalam modul utama flood_pipeline.py, skrip visualisasi generate_figures.py dan generate_paired_before_after.py, serta versi mandiri untuk Google Colaboratory (Implementasi_Segmentasi_Banjir_Colab.ipynb). Ringkasan parameter implementasi aktual dirangkum pada Tabel 4.1, sedangkan profil acuan warna dan gradien lokal hasil kalibrasi pada 58 citra disajikan pada Tabel 4.2."
    ])

    add_caption_seq(doc, "Tabel", 4, "Ringkasan Lingkungan Implementasi dan Pengaturan Parameter Aktual", is_table=True)
    env_headers = ["Parameter Implementasi", "Nilai / Keterangan"]
    env_rows = [
        ["Jumlah citra yang diproses", "290 pasang citra total: 58 citra subset kalibrasi (rata-rata luas banjir 42,51%) dan 232 citra subset pengujian (rata-rata luas banjir 40,23%)."],
        ["Ukuran input / format", "512 x 512 piksel, RGB 8-bit (.jpg) dan ground-truth mask biner 1-kanal (.png, ambang >= 128)."],
        ["Metode, library, parameter utama", "OpenCV (cv2): Median Filter 5x5, CIE L*a*b*, CLAHE L* (clipLimit=2,0; tileGridSize=8x8), z-score per kanal, cv2.kmeans (k-means++, n_init=10, max_iter=300, seed=42, K=2 & K=3), Closing elips 7x7 + Opening elips 5x5. Scikit-Image: MSE, PSNR, SSIM, Masked GLCM (32 level, d=1, 4 sudut). Scikit-Learn: stratified split & metrik."],
        ["Lingkungan eksekusi", "CPU komputer pribadi standar (tanpa GPU), Python 3.13 (tersedia juga notebook Google Colab). Total waktu eksekusi seluruh 232 citra uji untuk 6 skenario + FR + 4 mode GLCM: 284,5 detik (rata-rata 1,23 detik/citra)."],
    ]
    add_black_table(doc, env_headers, env_rows, [4.2, 10.4], font_size=9.2)

    add_caption_seq(doc, "Tabel", 4, "Profil Acuan Warna dan Gradien Lokal Hasil Kalibrasi (58 Citra Kalibrasi)", is_table=True)
    cal_headers = ["Fitur Acuan", "Kelas Genangan Air", "Kelas Daratan / Non-Banjir", "Selisih Pemisahan"]
    cal_rows = [
        ["Rata-rata RGB (R, G, B)", "(171,20; 156,92; 137,84)", "(100,21; 104,70; 93,50)", "Jarak Euclidean = 98,53"],
        ["CIE L*a*b* Sebelum CLAHE", "(166,79; 130,45; 140,03)", "(108,89; 124,52; 134,20)", "Selisih L* = 57,90"],
        ["CIE L*a*b* Sesudah CLAHE", "(179,93; 130,45; 140,03)", "(114,14; 124,52; 134,20)", "Selisih L* = 65,79 (+7,89)"],
        ["Gradien Lokal Sobel (3x3)", "26,87", "54,16", "Daratan 2,02x lebih kasar"],
    ]
    add_black_table(doc, cal_headers, cal_rows, [4.0, 3.6, 3.6, 3.4], font_size=9.2, center_cols=[1, 2])

    add_h2(doc, "4.2 Pelaksanaan Proses Pengolahan Citra")
    add_body_p(doc, [
        "Urutan eksekusi pada setiap citra uji berjalan konsisten: citra masukan dibaca dan diseragamkan ke 512 x 512 piksel, ditapis dengan ",
        ("Median Filter", {"italic": True}),
        " 5 x 5, dikonversi ke CIE L*a*b*, ditingkatkan kontras lokalnya dengan CLAHE pada kanal L*, dinormalisasi per kanal (z-score), dikelompokkan dengan K-Means++ pada kisi sampel deterministik berjarak 4 piksel (16.384 piksel representatif) sebelum seluruh 262.144 piksel dipetakan ke pusat klaster terdekat, dipilih klaster airnya memakai profil kalibrasi Tabel 4.2 (bobot gradien Sobel 0,5), dirapikan dengan ",
        ("Closing", {"italic": True}),
        " 7 x 7 dan ",
        ("Opening", {"italic": True}),
        " 5 x 5, lalu diekstraksi fitur ",
        ("masked GLCM", {"italic": True}),
        " dan rasio luasnya."
    ])
    add_body_p(doc, [
        "Selama tahap kalibrasi ditemukan dua penyempurnaan penting dibanding rancangan awal UTS: pertama, penambahan normalisasi z-score per kanal sebelum K-Means terbukti menaikkan F1-Score subset kalibrasi sebesar 4,44 poin persentase (dari 69,84% menjadi 74,28%) karena rentang L* jauh lebih lebar daripada a* dan b*; kedua, penggunaan ",
        ("masked GLCM", {"italic": True}),
        " (membuang baris/kolom ke-0) menggantikan ",
        ("Bitwise AND", {"italic": True}),
        " langsung agar piksel latar belakang nol tidak mendominasi statistik tekstur. Perubahan visual tahap prapemrosesan beserta pergeseran histogram kanal L* ditunjukkan pada Gambar 4.1."
    ])
    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_1_preprocessing_before_after.png"),
        4,
        "Hasil Before-After Prapemrosesan Median Filter 5x5 dan CLAHE pada Kanal L* Beserta Histogram Luminansi (25.jpg dan 3.jpg)",
        embedded_images,
        width_cm=14.4,
    )

    add_h2(doc, "4.3 Hasil Visual Sebelum dan Sesudah")
    add_body_p(doc, [
        "Untuk memperlihatkan hasil nyata pengolahan dari citra masukan yang sama, Gambar 4.2 hingga Gambar 4.5 menyajikan empat pasangan citra sebelum (input RGB 512 x 512) dan sesudah pengolahan menggunakan metode usulan P1 (Median Filter 5 x 5 + CLAHE L* + K-Means CIE L*a*b* K=2 + Closing 7 x 7 + Opening 5 x 5) dalam bentuk ",
        ("overlay", {"italic": True}),
        " kontur batas prediksi (garis kuning) terhadap ",
        ("ground-truth", {"italic": True}),
        " (garis hijau). Tiga contoh pertama mewakili kondisi keberhasilan pada luas banjir sedang hingga luas, sedangkan contoh keempat memperlihatkan keterbatasan metode pada banjir sempit."
    ])

    add_before_after_pair(
        doc,
        "Contoh 1 - Citra 25.jpg (Permukiman Tergenang Air Cokelat Keruh, Luas Banjir 51,1%)",
        os.path.join(FIGURES_DIR, "pair1_before_25.png"),
        os.path.join(FIGURES_DIR, "pair1_after_25.png"),
        4,
        "Perbandingan Input dan Output P1 pada Citra 25.jpg (F1 94,8%, IoU 90,1%)",
        "Pada citra 25.jpg, kontur prediksi (kuning) mengikuti batas air cokelat keruh di sekitar rumah dan kanopi pohon dengan F1-Score 94,8%, IoU 90,1%, serta estimasi luas 55,1% (aktual 51,1%). Operasi closing 7 x 7 efektif menambal lubang pantulan cahaya di tengah air.",
        embedded_images,
    )

    add_before_after_pair(
        doc,
        "Contoh 2 - Citra 3006.jpg (Alur Sungai Meluap di Lembah Bervegetasi, Luas Banjir 31,1%)",
        os.path.join(FIGURES_DIR, "pair2_before_3006.png"),
        os.path.join(FIGURES_DIR, "pair2_after_3006.png"),
        4,
        "Perbandingan Input dan Output P1 pada Citra 3006.jpg (F1 86,9%, IoU 76,8%)",
        "Pada citra 3006.jpg, alur genangan sungai terpisah rapi dari bukit bervegetasi hijau berkat kanal kromatisitas a*b* dan CLAHE L*, meraih F1-Score 86,9%, IoU 76,8%, serta estimasi luas 32,5% (selisih hanya 1,4 poin persentase dari aktual 31,1%).",
        embedded_images,
    )

    add_before_after_pair(
        doc,
        "Contoh 3 - Citra 3032.jpg (Genangan Luas dengan Jembatan dan Deretan Pohon, Luas Banjir 86,6%)",
        os.path.join(FIGURES_DIR, "pair3_before_3032.png"),
        os.path.join(FIGURES_DIR, "pair3_after_3032.png"),
        4,
        "Perbandingan Input dan Output P1 pada Citra 3032.jpg (F1 96,5%, IoU 93,2%)",
        "Pada citra 3032.jpg, meski genangan mendominasi bidang citra, jembatan dan deretan pohon sempit di tengah air tetap terpisahkan sebagai kelas non-banjir dengan F1-Score 96,5%, IoU 93,2%, dan estimasi luas 92,7% (aktual 86,6%).",
        embedded_images,
    )

    add_before_after_pair(
        doc,
        "Contoh 4 - Citra 2033.jpg (Kasus Tantangan Banjir Sempit 8,0% di Tengah Daratan Terang)",
        os.path.join(FIGURES_DIR, "pair4_before_2033.png"),
        os.path.join(FIGURES_DIR, "pair4_after_2033.png"),
        4,
        "Perbandingan Input dan Output P1 pada Citra 2033.jpg (Kasus Keterbatasan, F1 3,6%)",
        "Pada citra 2033.jpg, luas air aktual hanya 8,0% sedangkan tanah gundul dan jalan terang mendominasi citra. K-Means K=2 menarik daratan terang ke klaster banjir sehingga luas prediksi melonjak menjadi 62,6% (Precision 2,0%, F1-Score 3,6%).",
        embedded_images,
    )

    add_h2(doc, "4.4 Hasil Pengujian Kuantitatif / Kualitatif")
    add_body_p(doc, [
        "Ringkasan capaian seluruh metrik utama metode usulan P1 beserta cara interpretasinya pada 232 citra uji disajikan pada Tabel 4.3, diikuti rincian evaluasi ",
        ("Full-Reference", {"italic": True}),
        " (Tabel 4.4), perbandingan enam skenario segmentasi (Tabel 4.5 dan Gambar 4.6), distribusi ",
        ("Pooled Confusion Matrix", {"italic": True}),
        " (Gambar 4.7), stratifikasi kinerja berdasarkan luas genangan (Tabel 4.6), serta hasil ekstraksi fitur tekstur GLCM dan ",
        ("Flood Coverage Ratio", {"italic": True}),
        " (Tabel 4.7 dan Gambar 4.8)."
    ])

    add_caption_seq(doc, "Tabel", 4, "Ringkasan Hasil Evaluasi Metrik Utama Metode Usulan P1 (232 Citra Uji)", is_table=True)
    sum_headers = ["Metrik / Kriteria", "Hasil", "Cara Interpretasi Singkat"]
    sum_rows = [
        ["PSNR & SSIM (Median 5x5)", "27,39 dB | SSIM 0,7978", "Derau riak air berhasil diredam tanpa merusak struktur tepi objek."],
        ["PSNR & SSIM (Median + CLAHE L*)", "19,64 dB | SSIM 0,7669", "PSNR turun akibat peregangan kontras lokal yang disengaja, tetapi struktur tepi tetap terjaga (SSIM 0,7669)."],
        ["Macro F1-Score & IoU (P1, K=2)", "65,45% (Median 71,37%) | IoU 52,46%", "Tertinggi di antara seluruh 6 skenario; naik +3,20 pp F1 dari tanpa CLAHE dan +4,00 pp dari K-Means RGB."],
        ["Pooled F1-Score & Recall (P1, K=2)", "Pooled F1 69,11% | Recall 84,82%", "Sensitivitas tinggi (FN hanya 6,13% dari 60,82 juta piksel); meminimalkan risiko area tergenang terlewat."],
        ["MAE Luas Genangan (P1 vs P2)", "21,60 pp (K=2) | 14,24 pp (K=3)", "K=3 memisahkan atap terang ke klaster ketiga sehingga estimasi persentase luas jauh lebih akurat."],
        ["Masked GLCM (ROI P1 vs Air GT)", "Contrast 4,82 | Energy 0,22 | Homog. 0,71", "Mengonfirmasi air lebih halus daripada daratan (Homog. GT air 0,79 vs daratan 0,55) dan bebas bias nol (+103% pada naif)."],
        ["Waktu Proses Eksekusi (CPU)", "284,5 detik / 232 citra (1,23 dtk/citra)", "Ringan dan operasional pada CPU standar tanpa GPU untuk seluruh 6 skenario sekaligus."],
    ]
    add_black_table(doc, sum_headers, sum_rows, [4.2, 4.1, 6.3], font_size=8.8)

    add_caption_seq(doc, "Tabel", 4, "Rekapitulasi Evaluasi Full-Reference Prapemrosesan pada 232 Citra Uji", is_table=True)
    fr_headers = ["Tahap Prapemrosesan", "MSE (Mean ± SD)", "PSNR (dB, Mean ± SD)", "SSIM (Mean ± SD)"]
    fr_rows = [
        ["Median Filter 5x5", "169,99 ± 148,52", "27,39 ± 3,91", "0,7978 ± 0,1015"],
        ["Median Filter 5x5 + CLAHE (Kanal L*)", "769,27 ± 316,56", "19,64 ± 1,85", "0,7669 ± 0,0844"],
    ]
    add_black_table(doc, fr_headers, fr_rows, [5.0, 3.2, 3.4, 3.0], font_size=9.2, center_cols=[1, 2, 3])

    add_caption_seq(doc, "Tabel", 4, "Perbandingan Kinerja Segmentasi Baseline, Ablation, dan Metode Usulan (232 Citra Uji)", is_table=True)
    ab_res_headers = ["Skenario", "Macro Acc (%)", "Macro Prec (%)", "Macro Rec (%)", "Macro F1 (%)", "Macro IoU (%)", "Pooled F1 (%)", "MAE Luas (pp)"]
    ab_res_rows = [
        ["B1: Otsu Grayscale", "71,06", "56,69", "76,74", "62,98", "50,12", "68,29", "16,04"],
        ["B2: K-Means RGB (K=2)", "67,19", "53,59", "79,39", "61,45", "48,39", "66,18", "20,79"],
        ["A1: K-Means a*b* (K=2)", "59,51", "45,17", "59,42", "48,22", "37,61", "53,98", "21,61"],
        ["A2: K-Means L*a*b* No CLAHE", "67,26", "54,54", "79,84", "62,25", "50,12", "66,70", "21,60"],
        [
            [("P1: CLAHE + L*a*b* (K=2)", {"bold": True})],
            [("69,51", {"bold": True})],
            [("56,94", {"bold": True})],
            [("84,82", {"bold": True})],
            [("65,45", {"bold": True})],
            [("52,46", {"bold": True})],
            [("69,11", {"bold": True})],
            [("21,60", {"bold": True})],
        ],
        ["P2: CLAHE + L*a*b* (K=3)", "71,22", "59,72", "70,32", "61,98", "49,82", "66,07", "14,24"],
    ]
    add_black_table(doc, ab_res_headers, ab_res_rows, [3.8, 1.54, 1.54, 1.54, 1.54, 1.54, 1.54, 1.56], font_size=8.4, center_cols=[1, 2, 3, 4, 5, 6, 7])

    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_2_ablation_comparison_bar.png"),
        4,
        "Grafik Perbandingan Kinerja Baseline, Ablation, dan Metode Usulan pada 232 Citra Uji",
        embedded_images,
        width_cm=14.4,
    )

    add_body_p(doc, [
        "Distribusi prediksi tingkat piksel secara kumulatif dari metode usulan P1 pada 232 citra uji (60,82 juta piksel) diperlihatkan pada Gambar 4.7. Proporsi ",
        ("True Positive", {"italic": True}),
        " mencapai 34,10% (20,74 juta piksel) dan ",
        ("True Negative", {"italic": True}),
        " 35,41% (21,53 juta piksel). ",
        ("False Negative", {"italic": True}),
        " terjaga rendah pada 6,13% (3,73 juta piksel), sedangkan sumber galat dominan adalah ",
        ("False Positive", {"italic": True}),
        " sebesar 24,36% (14,81 juta piksel)."
    ])
    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_6_confusion_matrix_pooled.png"),
        4,
        "Pooled Confusion Matrix Metode Usulan P1 pada 232 Citra Uji (60,82 Juta Piksel)",
        embedded_images,
        width_cm=11.4,
    )

    add_body_p(doc, [
        "Sebaran F1-Score metode usulan P1 bersifat miring ke atas: persentil ke-50 (median) berada pada 71,37%, persentil ke-75 pada 82,92%, dan persentil ke-90 pada 89,50%. Sebanyak 121 dari 232 citra uji (52,2%) meraih F1-Score >= 70% dan 76 citra (32,8%) meraih F1-Score >= 80%. Stratifikasi berdasarkan luas genangan aktual pada Tabel 4.6 memperlihatkan peningkatan kinerja yang tajam saat luas banjir mencapai 40% atau lebih."
    ])
    add_caption_seq(doc, "Tabel", 4, "Kinerja Metode Usulan P1 Berdasarkan Tingkatan Luas Genangan Aktual (232 Citra Uji)", is_table=True)
    tier_headers = ["Tingkat Luas Banjir (GT)", "Accuracy (%)", "Precision (%)", "Recall (%)", "F1-Score (%)", "IoU (%)", "MAE Luas (pp)"]
    tier_rows = [
        ["Sempit (< 20%)", "59,31", "23,56", "78,42", "35,15", "22,76", "35,52"],
        ["Sedang-Bawah (20% - 40%)", "68,40", "51,07", "87,37", "63,17", "48,26", "24,04"],
        ["Sedang-Atas (40% - 60%)", "74,77", "69,90", "88,46", "77,22", "64,81", "16,03"],
        ["Luas (> 60%)", "71,68", "77,57", "77,55", "76,61", "66,72", "13,33"],
    ]
    add_black_table(doc, tier_headers, tier_rows, [3.8, 1.8, 1.8, 1.8, 1.8, 1.7, 1.9], font_size=8.8, center_cols=[1, 2, 3, 4, 5, 6])

    add_caption_seq(doc, "Tabel", 4, "Rekapitulasi Fitur Tekstur GLCM (32 Level, d=1, Rata-Rata 4 Sudut) pada 232 Citra Uji", is_table=True)
    glcm_headers = ["Mode Ekstraksi GLCM", "Contrast (Mean ± SD)", "Correlation (Mean ± SD)", "Energy (Mean ± SD)", "Homogeneity (Mean ± SD)"]
    glcm_rows = [
        ["Masked GLCM (ROI Prediksi P1)", "4,8231 ± 4,5045", "0,8922 ± 0,0802", "0,2161 ± 0,0789", "0,7119 ± 0,1196"],
        ["Naive Bitwise-AND (Terkontaminasi 0)", "7,7063 ± 4,2373", "0,9549 ± 0,0271", "0,4387 ± 0,1303", "0,8181 ± 0,0748"],
        ["Masked GLCM (Ground-Truth Air)", "2,3844 ± 2,1399", "0,9214 ± 0,0516", "0,2759 ± 0,0973", "0,7874 ± 0,0980"],
        ["Masked GLCM (Ground-Truth Daratan)", "7,5560 ± 6,2739", "0,8986 ± 0,0780", "0,1219 ± 0,0458", "0,5549 ± 0,1202"],
    ]
    add_black_table(doc, glcm_headers, glcm_rows, [4.4, 2.55, 2.65, 2.5, 2.5], font_size=8.6, center_cols=[1, 2, 3, 4])

    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_5_fcr_and_glcm.png"),
        4,
        "Evaluasi Estimasi Flood Coverage Ratio (a) dan Perbandingan Fitur Masked GLCM vs Naive GLCM (b)",
        embedded_images,
        width_cm=14.4,
    )

    add_h2(doc, "4.5 Pembahasan Keberhasilan dan Keterbatasan")
    add_body_p(doc, [
        "Hasil studi ablasi pada Tabel 4.5 membuktikan peran tiap komponen metode. Membuang kanal luminansi L* (skenario A1) menurunkan F1-Score ke titik terendah (48,22%, IoU 37,61%) karena air berlumpur dan tanah basah kerap berbagi kromatisitas serupa. Penggunaan seluruh kanal CIE L*a*b* (A2) mengangkat F1-Score ke 62,25% dan mengungguli K-Means RGB (B2, 61,45%). Penambahan CLAHE pada kanal L* (P1) kembali menaikkan F1-Score sebesar +3,20 poin persentase menjadi 65,45% dan IoU menjadi 52,46%, selaras dengan pelebaran jarak kecerahan rata-rata air terhadap daratan dari 57,90 menjadi 65,79 pada Tabel 4.2, meskipun PSNR prapemrosesan turun ke 19,64 dB."
    ])
    add_body_p(doc, [
        "Perbandingan kasus berhasil (Gambar 4.2 hingga Gambar 4.4, F1 86,9% hingga 96,5%) melawan kasus kegagalan (Gambar 4.5 dan Gambar 4.9) mengungkap dua keterbatasan struktural K-Means murni. Pertama, pada citra banjir sempit (< 20%) seperti 2033.jpg (luas aktual 8,0%), K-Means K=2 cenderung mempartisi sebaran warna ke dua bagian mendekati seimbang sehingga tanah gundul dan jalan terang ikut terseret ke klaster banjir (",
        ("over-segmentation", {"italic": True}),
        ", Precision turun ke 23,56% pada Tabel 4.6). Penambahan jumlah klaster ke K=3 (P2) memisahkan atap terang ke klaster ketiga sehingga Precision naik ke 59,72% dan MAE luas turun dari 21,60 menjadi 14,24 pp, tetapi sebagian genangan berbayang terpecah sehingga Recall turun dari 84,82% ke 70,32%. Kedua, pada kasus ekstrem seperti 2023.jpg (Gambar 4.9), air banjir berwarna hitam pekat di bawah bayangan awan tebal sementara atap rumah berwarna krem terang; aturan seleksi klaster berbasis satu profil warna air rata-rata keliru memilih atap terang sebagai air (inversi klaster, Recall 5,6%, F1 5,0%)."
    ])
    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_4_segmentation_failure_cases.png"),
        4,
        "Peta Galat Tingkat Piksel (Hijau=TP, Merah=FP, Biru=FN) pada Dua Kasus Kegagalan Utama: Over-Segmentation Banjir Sempit (2033.jpg) dan Inversi Klaster Air Gelap (2023.jpg)",
        embedded_images,
        width_cm=14.4,
    )
    add_body_p(doc, [
        "Dibandingkan tolok ukur jurnal acuan Simantiris dan Panagiotakis [7] pada dataset yang sama (Accuracy 87,4%, F1-Score 80,9%), metode usulan P1 meraih ",
        ("Pooled F1-Score", {"italic": True}),
        " 69,11% (median 71,37%), serta mencapai F1-Score 76,61% hingga 77,22% pada citra berluasan genangan >= 40%. Selisih keseluruhan sekitar 11 hingga 15 pp terutama disebabkan oleh belum adanya penyaringan awal indeks vegetasi dan ketergantungan pada profil warna tunggal. Sementara itu, pada tahap ekstraksi tekstur (Tabel 4.7 dan Gambar 4.8b), perbandingan antara ",
        ("masked GLCM", {"italic": True}),
        " dan GLCM naif ",
        ("Bitwise AND", {"italic": True}),
        " membuktikan besarnya bias kontaminasi piksel nol: tanpa pembuangan baris dan kolom ke-0, nilai ",
        ("Energy", {"italic": True}),
        " melonjak semu sebesar +103,0% (0,2161 ke 0,4387), ",
        ("Homogeneity", {"italic": True}),
        " naik +14,9% (ke 0,8181), dan ",
        ("Contrast", {"italic": True}),
        " terdorong +59,8% (ke 7,7063)."
    ])

    add_h2(doc, "4.6 Kesesuaian Hasil dengan Rumusan Masalah dan Tujuan")
    add_body_p(doc, "Evaluasi ketercapaian ketiga tujuan penelitian pada Bab I berdasarkan bukti empiris dirinci sebagai berikut:", indent=False)
    add_numbered_item(doc, "1.", [
        ("Tujuan 1 (Prapemrosesan Median Filter + CLAHE L*) - Tercapai Penuh: ", {"bold": True}),
        "Bukti pada Tabel 4.2, Tabel 4.4, dan Gambar 4.1 menunjukkan ",
        ("Median Filter", {"italic": True}),
        " 5 x 5 menjaga struktur citra (PSNR 27,39 dB, SSIM 0,7978), sedangkan penambahan CLAHE L* mempertahankan struktur tepi (SSIM 0,7669), melebarkan jarak kecerahan air-daratan (+7,89 satuan), dan terbukti menaikkan F1-Score segmentasi sebesar +3,20 pp pada uji ablasi (Tabel 4.5)."
    ])
    add_numbered_item(doc, "2.", [
        ("Tujuan 2 (Segmentasi K-Means CIE L*a*b* + Morfologi vs Baseline) - Sebagian Tercapai (Tercapai secara Komparatif): ", {"bold": True}),
        "Bukti pada Tabel 4.5, Gambar 4.2 hingga Gambar 4.4, Gambar 4.6, dan Gambar 4.7 mengonfirmasi metode usulan P1 mengungguli seluruh ",
        ("baseline", {"italic": True}),
        " (Otsu +2,47 pp F1; K-Means RGB +4,00 pp F1) dengan Recall 84,82% dan F1 76,6% hingga 77,2% pada banjir >= 40% (Tabel 4.6). Namun, rata-rata keseluruhan (Macro F1 65,45%, Pooled F1 69,11%) belum melampaui tolok ukur 80,9% milik [7] karena galat ",
        ("False Positive", {"italic": True}),
        " pada banjir sempit dan inversi air gelap (Gambar 4.5 dan Gambar 4.9)."
    ])
    add_numbered_item(doc, "3.", [
        ("Tujuan 3 (Ekstraksi Masked GLCM dan Estimasi Flood Coverage Ratio) - Tercapai Penuh: ", {"bold": True}),
        "Bukti pada Tabel 4.7 dan Gambar 4.8 menunjukkan empat fitur tekstur ",
        ("masked GLCM", {"italic": True}),
        " berhasil diekstraksi bebas bias nol, membedakan tekstur air yang halus (",
        ("Contrast", {"italic": True}),
        " 2,3844; ",
        ("Homogeneity", {"italic": True}),
        " 0,7874) dari daratan (",
        ("Contrast", {"italic": True}),
        " 7,5560; ",
        ("Homogeneity", {"italic": True}),
        " 0,5549), serta menghasilkan estimasi luas genangan dengan MAE terukur (21,60 pp pada P1 dan 14,24 pp pada P2)."
    ])
    add_body_p(doc, [
        "Wawasan utama (",
        ("insight", {"italic": True}),
        ") yang diperoleh dari eksperimen ini adalah bahwa penurunan PSNR akibat peningkatan kontras lokal (CLAHE) tidak otomatis menandakan kegagalan prapemrosesan bila tugas hilirnya berupa segmentasi, serta bahwa evaluasi ablasi dan pemetaan kasus gagal sangat diperlukan untuk memahami batas kerja nyata algoritma pengolahan citra klasik."
    ])

    # ---------------------------------------------------------
    # BAB V PENUTUP (5.1 - 5.2 SESUAI TEMPLATE)
    # ---------------------------------------------------------
    add_chapter(doc, "BAB V", "PENUTUP", page_break=True)

    add_h2(doc, "5.1 Kesimpulan")
    add_body_p(doc, "Berdasarkan implementasi dan pengujian pada 232 citra uji dari dataset Flood Area Segmentation (dengan kalibrasi terpisah pada 58 citra), diperoleh tiga kesimpulan utama:", indent=False)
    add_numbered_item(doc, "1.", [
        "Prapemrosesan ",
        ("Median Filter", {"italic": True}),
        " 5 x 5 menjaga struktur citra dengan PSNR 27,39 dB dan SSIM 0,7978. Penambahan CLAHE pada kanal luminansi L* CIE L*a*b* menurunkan PSNR menjadi 19,64 dB akibat peregangan kontras lokal, tetapi mempertahankan struktur tepi (SSIM 0,7669), melebarkan jarak kecerahan rata-rata air terhadap daratan dari 57,90 menjadi 65,79, serta terbukti pada uji ablasi menaikkan F1-Score segmentasi sebesar +3,20 poin persentase (dari 62,25% menjadi 65,45%) dan IoU sebesar +2,34 poin persentase."
    ])
    add_numbered_item(doc, "2.", [
        "Metode usulan K-Means pada ruang warna CIE L*a*b* terpraproses dengan seleksi klaster otomatis dan morfologi (P1, K=2) menghasilkan kinerja terbaik dibanding seluruh skenario pembanding dengan ",
        ("Macro F1-Score", {"italic": True}),
        " 65,45% (median 71,37%), ",
        ("Macro IoU", {"italic": True}),
        " 52,46%, ",
        ("Recall", {"italic": True}),
        " 84,82%, dan ",
        ("Pooled F1-Score", {"italic": True}),
        " 69,11%, mengungguli Otsu ",
        ("grayscale", {"italic": True}),
        " (F1 62,98%), K-Means RGB (F1 61,45%), dan K-Means kanal a*b* saja (F1 48,22%). Metode bekerja kuat pada genangan >= 40% (F1 76,61% hingga 77,22%), tetapi masih terkendala ",
        ("over-segmentation", {"italic": True}),
        " pada banjir sempit (< 20%, F1 35,15%) dan inversi klaster pada air sangat gelap, sedangkan konfigurasi K=3 (P2) menurunkan MAE estimasi luas menjadi 14,24 poin persentase."
    ])
    add_numbered_item(doc, "3.", [
        "Ekstraksi ",
        ("masked GLCM", {"italic": True}),
        " mengarakterisasi permukaan genangan pada ROI prediksi P1 dengan rata-rata ",
        ("Contrast", {"italic": True}),
        " 4,8231, ",
        ("Correlation", {"italic": True}),
        " 0,8922, ",
        ("Energy", {"italic": True}),
        " 0,2161, dan ",
        ("Homogeneity", {"italic": True}),
        " 0,7119, selaras dengan sifat permukaan air aktual yang lebih halus dibanding daratan (",
        ("Homogeneity", {"italic": True}),
        " 0,7874 vs 0,5549; ",
        ("Contrast", {"italic": True}),
        " 2,3844 vs 7,5560) sekaligus menghilangkan bias latar belakang nol yang pada GLCM ",
        ("Bitwise AND", {"italic": True}),
        " naif menaikkan ",
        ("Energy", {"italic": True}),
        " semu sebesar +103,0%. Estimasi ",
        ("Flood Coverage Ratio", {"italic": True}),
        " berkorelasi positif sedang terhadap ",
        ("ground-truth", {"italic": True}),
        " (r = 0,463)."
    ])

    add_h2(doc, "5.2 Saran")
    add_body_p(doc, "Sejalan dengan keterbatasan yang teramati pada Bab IV, tiga saran pengembangan spesifik untuk penelitian berikutnya adalah:", indent=False)
    add_numbered_item(doc, "1.", [
        "Memasukkan fitur kehalusan tekstur lokal (varians lokal atau magnitudo gradien) serta indeks vegetasi RGB (misalnya ",
        ("Excess Green", {"italic": True}),
        ") langsung ke dalam vektor fitur pengelompokan, sekaligus menerapkan seleksi jumlah klaster K secara adaptif per citra atau berbasis superpiksel SLIC guna menekan ",
        ("False Positive", {"italic": True}),
        " pada banjir sempit (< 20%)."
    ])
    add_numbered_item(doc, "2.", [
        "Mengganti aturan seleksi klaster berbasis satu profil warna rata-rata dengan mekanisme multi-profil warna air (mencakup profil air cokelat keruh maupun air gelap di bawah bayangan awan tebal) untuk mencegah terjadinya inversi klaster."
    ])
    add_numbered_item(doc, "3.", [
        "Menguji teknik ",
        ("letterbox padding", {"italic": True}),
        " atau pemrosesan berbasis ",
        ("patch", {"italic": True}),
        " pada resolusi asli untuk menghindari distorsi rasio aspek pada citra berbidang lebar, serta menguji pemurnian pascasegmentasi menggunakan pengklasifikasi ringan (seperti ",
        ("Random Forest", {"italic": True}),
        " berbasis fitur ",
        ("masked GLCM", {"italic": True}),
        " tingkat superpiksel)."
    ])

    # ---------------------------------------------------------
    # DAFTAR PUSTAKA (IEEE [1]-[20] KONSISTEN)
    # ---------------------------------------------------------
    add_front_heading(doc, "DAFTAR PUSTAKA", page_break=True)

    ieee_refs = [
        (1, [
            "H. S. Munawar, F. Ullah, S. Qayyum, S. I. Khan, and M. Mojtahedi, \"UAVs in Disaster Management: Application of Integrated Aerial Imagery and Convolutional Neural Network for Flood Detection,\" ",
            ("Sustainability", {"italic": True}),
            ", vol. 13, no. 14, p. 7547, 2021, doi: https://doi.org/10.3390/su13147547."
        ]),
        (2, [
            "Q. Feng, J. Liu, and J. Gong, \"Urban Flood Mapping Based on Unmanned Aerial Vehicle Remote Sensing and Random Forest Classifier: A Case of Yuyao, China,\" ",
            ("Water", {"italic": True}),
            ", vol. 7, no. 4, pp. 1437-1455, 2015, doi: https://doi.org/10.3390/w7041437."
        ]),
        (3, [
            "D. Popescu, L. Ichim, and F. Stoican, \"Unmanned Aerial Vehicle Systems for Remote Estimation of Flooded Areas Based on Complex Image Processing,\" ",
            ("Sensors", {"italic": True}),
            ", vol. 17, no. 3, p. 446, 2017, doi: https://doi.org/10.3390/s17030446."
        ]),
        (4, [
            "A. Gebrehiwot, L. Hashemi-Beni, G. Thompson, P. Kordjamshidi, and T. E. Langan, \"Deep Convolutional Neural Network for Flood Extent Mapping Using Unmanned Aerial Vehicles Data,\" ",
            ("Sensors", {"italic": True}),
            ", vol. 19, no. 7, p. 1486, 2019, doi: https://doi.org/10.3390/s19071486."
        ]),
        (5, [
            "M. Rahnemoonfar, T. Chowdhury, A. Sarkar, D. Varshney, M. Yari, and R. R. Murphy, \"FloodNet: A High Resolution Aerial Imagery Dataset for Post Flood Scene Understanding,\" ",
            ("IEEE Access", {"italic": True}),
            ", vol. 9, pp. 89644-89654, 2021, doi: https://doi.org/10.1109/ACCESS.2021.3090981."
        ]),
        (6, [
            "N. Otsu, \"A Threshold Selection Method from Gray-Level Histograms,\" ",
            ("IEEE Transactions on Systems, Man, and Cybernetics", {"italic": True}),
            ", vol. SMC-9, no. 1, pp. 62-66, 1979, doi: https://doi.org/10.1109/TSMC.1979.4310076."
        ]),
        (7, [
            "G. Simantiris and C. Panagiotakis, \"Unsupervised Color-Based Flood Segmentation in UAV Imagery,\" ",
            ("Remote Sensing", {"italic": True}),
            ", vol. 16, no. 12, p. 2126, 2024, doi: https://doi.org/10.3390/rs16122126."
        ]),
        (8, [
            "C. Connolly and T. Fleiss, \"A Study of Efficiency and Accuracy in the Transformation from RGB to CIELAB Color Space,\" ",
            ("IEEE Transactions on Image Processing", {"italic": True}),
            ", vol. 6, no. 7, pp. 1046-1048, 1997, doi: https://doi.org/10.1109/83.597279."
        ]),
        (9, [
            "R. C. Gonzalez and R. E. Woods, ",
            ("Digital Image Processing", {"italic": True}),
            ", 4th ed. Pearson, 2018."
        ]),
        (10, [
            "H. Shokati, K. D. Seufferheld, P. Fiener, and T. Scholten, \"Rapid Flood Mapping from Aerial Imagery Using Fine-Tuned SAM and ResNet-Backboned U-Net,\" ",
            ("Hydrology and Earth System Sciences", {"italic": True}),
            ", vol. 30, pp. 743-756, 2026, doi: https://doi.org/10.5194/hess-30-743-2026."
        ]),
        (11, [
            "F. Karim, \"Flood Area Segmentation,\" Kaggle, 2022. [Online]. Available: https://www.kaggle.com/datasets/faizalkarim/flood-area-segmentation"
        ]),
        (12, [
            "K. Zuiderveld, \"Contrast Limited Adaptive Histogram Equalization,\" in ",
            ("Graphics Gems IV", {"italic": True}),
            ", P. S. Heckbert, Ed. Academic Press, 1994, pp. 474-485, doi: https://doi.org/10.1016/B978-0-12-336156-1.50061-6."
        ]),
        (13, [
            "A. M. Reza, \"Realization of the Contrast Limited Adaptive Histogram Equalization (CLAHE) for Real-Time Image Enhancement,\" ",
            ("The Journal of VLSI Signal Processing-Systems for Signal, Image, and Video Technology", {"italic": True}),
            ", vol. 38, no. 1, pp. 35-44, 2004, doi: https://doi.org/10.1023/B:VLSI.0000028532.53893.82."
        ]),
        (14, [
            "R. M. Haralick, K. Shanmugam, and I. Dinstein, \"Textural Features for Image Classification,\" ",
            ("IEEE Transactions on Systems, Man, and Cybernetics", {"italic": True}),
            ", vol. SMC-3, no. 6, pp. 610-621, 1973, doi: https://doi.org/10.1109/TSMC.1973.4309314."
        ]),
        (15, [
            "T. S. Huang, G. J. Yang, and G. Y. Tang, \"A Fast Two-Dimensional Median Filtering Algorithm,\" ",
            ("IEEE Transactions on Acoustics, Speech, and Signal Processing", {"italic": True}),
            ", vol. 27, no. 1, pp. 13-18, 1979, doi: https://doi.org/10.1109/TASSP.1979.1163188."
        ]),
        (16, [
            "J. B. MacQueen, \"Some Methods for Classification and Analysis of Multivariate Observations,\" in ",
            ("Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability", {"italic": True}),
            ", vol. 1, University of California Press, 1967, pp. 281-297."
        ]),
        (17, [
            "D. Arthur and S. Vassilvitskii, \"k-means++: The Advantages of Careful Seeding,\" in ",
            ("Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms (SODA '07)", {"italic": True}),
            ", 2007, pp. 1027-1035, doi: https://doi.org/10.1145/1283383.1283494."
        ]),
        (18, [
            "R. M. Haralick, S. R. Sternberg, and X. Zhuang, \"Image Analysis Using Mathematical Morphology,\" ",
            ("IEEE Transactions on Pattern Analysis and Machine Intelligence", {"italic": True}),
            ", vol. PAMI-9, no. 4, pp. 532-550, 1987, doi: https://doi.org/10.1109/TPAMI.1987.4767941."
        ]),
        (19, [
            "Z. Wang, A. C. Bovik, H. R. Sheikh, and E. P. Simoncelli, \"Image Quality Assessment: From Error Visibility to Structural Similarity,\" ",
            ("IEEE Transactions on Image Processing", {"italic": True}),
            ", vol. 13, no. 4, pp. 600-612, 2004, doi: https://doi.org/10.1109/TIP.2003.819861."
        ]),
        (20, [
            "A. A. Taha and A. Hanbury, \"Metrics for Evaluating 3D Medical Image Segmentation: Analysis, Selection, and Tool,\" ",
            ("BMC Medical Imaging", {"italic": True}),
            ", vol. 15, art. 29, 2015, doi: https://doi.org/10.1186/s12880-015-0068-x."
        ]),
    ]
    for num, parts in ieee_refs:
        add_ieee_ref(doc, num, parts)

    # ---------------------------------------------------------
    # LAMPIRAN (A, B, C, D SESUAI TEMPLATE)
    # ---------------------------------------------------------
    add_front_heading(doc, "LAMPIRAN", page_break=True)

    add_h2(doc, "Lampiran A. Bukti Kode dan Proses Implementasi")
    add_body_p(doc, [
        "Implementasi lengkap tersedia dalam berkas lokal maupun versi Google Colaboratory agar mudah direproduksi. Daftar berkas kode sumber dan data keluaran eksperimen disajikan pada Tabel L.1, diikuti cuplikan inti fungsi prapemrosesan, segmentasi K-Means CIE L*a*b*, dan ekstraksi ",
        ("masked GLCM", {"italic": True}),
        " dari modul flood_pipeline.py."
    ], indent=False)

    add_caption_plain(doc, "Tabel L.1.", "Daftar Berkas Kode, Notebook, dan Keluaran Evaluasi", is_table=True)
    code_list_headers = ["Berkas", "Fungsi Utama"]
    code_list_rows = [
        ["UAS/src/flood_pipeline.py", "Pipeline utama: split terstratifikasi 20%/80%, kalibrasi profil air, 6 skenario segmentasi, evaluasi FR, Confusion Matrix, dan 4 mode GLCM."],
        ["UAS/src/Implementasi_Segmentasi_Banjir_Colab.ipynb", "Versi mandiri Google Colaboratory yang menghasilkan angka evaluasi identik tanpa instalasi lokal."],
        ["UAS/src/generate_figures.py & generate_paired_before_after.py", "Pembangkit seluruh grafik evaluasi, peta galat, dan gambar pasangan before-after beresolusi 450 DPI."],
        ["UAS/results/tables/*.csv & *.json", "Data mentah hasil evaluasi per-citra (232 citra uji), rekapitulasi ablasi, FR, GLCM, dan profil kalibrasi."],
        ["Dataset publik (Kaggle)", "https://www.kaggle.com/datasets/faizalkarim/flood-area-segmentation (290 pasang citra UAV & mask)."],
    ]
    add_black_table(doc, code_list_headers, code_list_rows, [5.8, 8.8], font_size=8.8)

    core_snippet = (
        "def preprocess_image(rgb):\n"
        "    med = cv2.medianBlur(rgb, 5)\n"
        "    lab = cv2.cvtColor(med, cv2.COLOR_RGB2LAB)\n"
        "    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))\n"
        "    lab_clahe = lab.copy()\n"
        "    lab_clahe[:, :, 0] = clahe.apply(lab[:, :, 0])\n"
        "    rgb_prep = cv2.cvtColor(lab_clahe, cv2.COLOR_LAB2RGB)\n"
        "    return med, lab, lab_clahe, rgb_prep\n\n"
        "def kmeans_segment(feat_img, k, seed=42):\n"
        "    h, w, d = feat_img.shape\n"
        "    flat = feat_img.reshape(-1, d).astype(np.float32)\n"
        "    mean, std = flat.mean(axis=0), flat.std(axis=0) + 1e-6\n"
        "    norm = (flat - mean) / std\n"
        "    sample = norm[::16]  # kisi deterministik 16.384 piksel\n"
        "    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 300, 0.2)\n"
        "    cv2.setRNGSeed(seed)\n"
        "    _, _, centers = cv2.kmeans(sample, k, None, criteria, 10, cv2.KMEANS_PP_CENTERS)\n"
        "    dists = np.linalg.norm(norm[:, None, :] - centers[None, :, :], axis=2)\n"
        "    return np.argmin(dists, axis=1).reshape(h, w)\n\n"
        "def compute_masked_glcm(gray, mask_bin, levels=32):\n"
        "    quant = np.zeros_like(gray, dtype=np.uint8)\n"
        "    quant[mask_bin == 1] = (gray[mask_bin == 1].astype(np.int32) * levels // 256) + 1\n"
        "    glcm = graycomatrix(quant, [1], [0, np.pi/4, np.pi/2, 3*np.pi/4], levels=levels+1,\n"
        "                        symmetric=True, normed=False)\n"
        "    sub = glcm[1:, 1:, :, :].astype(np.float64)  # buang baris & kolom ke-0\n"
        "    sub /= (sub.sum(axis=(0, 1), keepdims=True) + 1e-12)\n"
        "    return {p: float(graycoprops(sub, p).mean()) for p in ['contrast','correlation','energy','homogeneity']}"
    )
    add_code_box(doc, "Cuplikan Inti Algoritma (UAS/src/flood_pipeline.py):", core_snippet)

    add_h2(doc, "Lampiran B. Hasil Tambahan")
    add_body_p(doc, [
        "Tabel L.2 memuat sampel hasil evaluasi tingkat piksel untuk 10 citra uji representatif dari berkas test232_per_image_P1.csv (mencakup kasus terbaik, persentil atas, median, persentil bawah, hingga kasus gagal), sedangkan Gambar L.1 menampilkan perbandingan 5 tahap lengkap (RGB asli, praproses, ground-truth mask, mask prediksi P1, dan overlay kontur) untuk tiga citra representatif."
    ], indent=False)

    add_caption_plain(doc, "Tabel L.2.", "Sampel Evaluasi Per-Citra Metode Usulan P1 pada 10 Citra Uji Representatif", is_table=True)
    samp_headers = ["ID Citra", "Luas GT (%)", "Luas Pred (%)", "Acc (%)", "Prec (%)", "Rec (%)", "F1 (%)", "IoU (%)"]
    samp_rows = [
        ["3032.jpg", "86,58", "92,74", "93,72", "93,29", "99,93", "96,50", "93,23"],
        ["25.jpg", "51,13", "55,13", "94,46", "91,35", "98,51", "94,79", "90,10"],
        ["3.jpg", "36,41", "41,76", "92,80", "84,97", "97,46", "90,79", "83,13"],
        ["3006.jpg", "31,09", "32,54", "91,65", "84,94", "88,89", "86,87", "76,79"],
        ["3079.jpg", "55,09", "65,22", "79,37", "76,42", "90,47", "82,85", "70,73"],
        ["13.jpg", "84,41", "53,35", "60,46", "92,06", "58,18", "71,30", "55,40"],
        ["1032.jpg", "19,88", "53,56", "65,50", "36,35", "97,91", "53,02", "36,07"],
        ["1022.jpg", "13,64", "42,93", "59,01", "18,14", "57,10", "27,54", "15,97"],
        ["2023.jpg", "34,52", "43,37", "25,98", "4,46", "5,61", "4,97", "2,55"],
        ["2033.jpg", "8,01", "62,64", "31,91", "2,04", "15,95", "3,62", "1,84"],
    ]
    add_black_table(doc, samp_headers, samp_rows, [2.2, 1.75, 1.95, 1.7, 1.75, 1.75, 1.75, 1.75], font_size=8.6, center_cols=[1, 2, 3, 4, 5, 6, 7])

    add_figure_block(
        doc,
        os.path.join(FIGURES_DIR, "fig4_3_segmentation_good_cases.png"),
        4,
        "Visualisasi 5 Tahap Lengkap (Citra Asli, Praproses, Ground-Truth Mask, Mask Prediksi P1, dan Overlay Kontur) pada Citra 3006.jpg, 25.jpg, dan 3032.jpg",
        embedded_images,
        width_cm=14.4,
        plain_prefix="Gambar L.1.",
    )

    add_h2(doc, "Lampiran C. Poster Edukasi / Mading A3")
    add_body_p(doc, [
        "Rancangan isi poster edukasi ukuran A3 berwarna untuk Mading Karya Pengolahan Citra Digital telah disusun secara lengkap pada berkas UAS/Konten_Poster_Mading_A3.md dan berkas desain cetak A3 berwarna dikumpulkan terpisah untuk pencetakan. Ringkasan seluruh komponen wajib poster mading dirangkum pada Tabel L.3."
    ], indent=False)

    add_caption_plain(doc, "Tabel L.3.", "Ringkasan Struktur Isi Poster Edukasi Mading A3", is_table=True)
    pos_headers = ["Bagian Poster A3", "Ringkasan Konten"]
    pos_rows = [
        ["1. Judul & Identitas", "Memetakan Genangan Banjir dari Foto Drone Tanpa Deep Learning: Segmentasi CIE L*a*b* + K-Means dan Analisis Tekstur GLCM; Naufal Elyzar (2310817210019), TI FT ULM 2026."],
        ["2. Masalah", "Lambatnya analisis manual ratusan foto drone banjir; warna air lumpur tumpang tindih di RGB, bayangan & silau spekular, serta derau riak permukaan."],
        ["3. Dataset", "Flood Area Segmentation Dataset (Kaggle, 290 pasang citra UAV + mask biner, resize 512x512 px, split 58 kalibrasi / 232 uji)."],
        ["4. Metode & Alur", "5 tahap ringkas: Input & Resize -> Median 5x5 + CIE L*a*b* + CLAHE L* -> K-Means++ & Morfologi -> Masked GLCM & FCR -> Output & Evaluasi."],
        ["5. Hasil Visual", "Pasangan before-after prapemrosesan (25.jpg, 3.jpg), segmentasi berhasil (25.jpg F1 94,8%; 3006.jpg F1 86,9%), dan kasus gagal (2033.jpg, 2023.jpg) sebagai bahan belajar."],
        ["6. Hasil Evaluasi", "Tabel ringkas 6 skenario (P1 Macro F1 65,45%, Median 71,37%, Recall 84,82%; P2 MAE 14,24 pp) dan perbandingan Masked GLCM vs Naive Bitwise-AND (+103% bias Energy)."],
        ["7. Kesimpulan & Insight", "Poin pembelajaran kunci: penurunan PSNR CLAHE menaikkan F1 segmentasi; wajib memakai Masked GLCM pada objek bertopeng; perlunya fitur tekstur & multi-profil warna."],
    ]
    add_black_table(doc, pos_headers, pos_rows, [3.6, 11.0], font_size=8.8)

    add_h2(doc, "Lampiran D. Lembar Konsultasi")
    add_body_p(doc, [
        "Lembar konsultasi mahasiswa (berkas terpisah Lembar Konsultasi.pdf pada folder proyek mata kuliah Pengolahan Citra Digital) dilampirkan secara terpisah bersama pengumpulan cetak sesuai ketentuan dosen pengampu."
    ], indent=False)

    doc.save(out_docx)
    print("Saved template-aligned UAS docx:", out_docx, "| embedded images:", len(embedded_images))
    return embedded_images


def upgrade_pdf_images_to_hd(pdf_path, ordered_images):
    """Replace downsampled Word PDF/A images in-place with lossless Predictor-12 450 DPI RGB streams and rebuild clean 20-byte xref."""
    data = open(pdf_path, "rb").read()
    m_sx = list(re.finditer(rb"startxref\r?\n(\d+)\r?\n%%EOF", data))
    if not m_sx:
        raise RuntimeError("Could not locate startxref in PDF/A")
    xref_pos = int(m_sx[-1].group(1))
    m_tr = re.search(rb"trailer\r?\n<<(.*?)>>\r?\nstartxref", data[xref_pos:], re.S)
    if not m_tr:
        raise RuntimeError("Could not parse PDF/A trailer")
    trailer_dict_bytes = m_tr.group(1)

    xref_lines = data[xref_pos : xref_pos + m_tr.start()].splitlines()
    if xref_lines[0].strip() != b"xref":
        raise RuntimeError("Expected classic xref table in PDF/A")
    sub_hdr = xref_lines[1].split()
    start_id, count = int(sub_hdr[0]), int(sub_hdr[1])
    if start_id != 0 or len(xref_lines) < 2 + count:
        raise RuntimeError(f"Unexpected xref layout: start={start_id}, count={count}")

    orig_offsets = {}
    free_ids = set()
    for idx in range(count):
        parts = xref_lines[2 + idx].split()
        off = int(parts[0])
        gen = int(parts[1])
        kind = parts[2]
        oid = start_id + idx
        if kind == b"n":
            orig_offsets[oid] = (off, gen)
        else:
            free_ids.add((oid, off, gen))

    sorted_objs = sorted((off, oid, gen) for oid, (off, gen) in orig_offsets.items())
    header_end = sorted_objs[0][0]

    # Identify all Image XObjects strictly within each object's own span
    img_objs = []
    for idx, (off, oid, _gen) in enumerate(sorted_objs):
        end_off = sorted_objs[idx + 1][0] if idx + 1 < len(sorted_objs) else xref_pos
        span = data[off:end_off]
        sm = re.search(rb"\r?\n?stream\r?\n", span)
        if not sm:
            continue
        hdr = span[:sm.start()]
        if b"endobj" in hdr:
            continue
        if b"/Subtype/Image" in hdr or b"/Subtype /Image" in hdr:
            w_m = re.search(rb"/Width\s+(\d+)", hdr)
            h_m = re.search(rb"/Height\s+(\d+)", hdr)
            if w_m and h_m:
                img_objs.append((oid, int(w_m.group(1)), int(h_m.group(1))))

    if len(img_objs) != len(ordered_images):
        raise RuntimeError(f"Expected {len(ordered_images)} PDF images, found {len(img_objs)}")

    replacements = {}
    for (oid, pw, ph), path in zip(img_objs, ordered_images):
        im = Image.open(path).convert("RGB")
        if abs((pw / ph) - (im.width / im.height)) > 0.03:
            raise RuntimeError(f"Aspect ratio mismatch obj {oid} ({pw}x{ph}) vs {path} ({im.size})")
        arr = np.asarray(im, dtype=np.uint8)
        h, w, c = arr.shape
        flat = arr.reshape(h, w * c)
        diff = np.empty_like(flat)
        diff[0] = flat[0]
        diff[1:] = (flat[1:].astype(np.int16) - flat[:-1].astype(np.int16)) & 0xFF
        with_tag = np.hstack([np.full((h, 1), 2, dtype=np.uint8), diff])
        comp = zlib.compress(np.ascontiguousarray(with_tag).tobytes(), level=9)
        hdr = (
            f"{oid} 0 obj\r\n"
            f"<</Type/XObject/Subtype/Image/Width {w}/Height {h}"
            f"/ColorSpace/DeviceRGB/BitsPerComponent 8/Interpolate true"
            f"/Filter/FlateDecode/DecodeParms<</Predictor 12/Colors 3/BitsPerComponent 8/Columns {w}>>"
            f"/Length {len(comp)}>>\r\nstream\r\n"
        ).encode("ascii")
        replacements[oid] = hdr + comp + b"\r\nendstream\r\nendobj\r\n"

    out = bytearray(data[:header_end])
    new_offsets = {}
    for idx, (off, oid, gen) in enumerate(sorted_objs):
        end_off = sorted_objs[idx + 1][0] if idx + 1 < len(sorted_objs) else xref_pos
        new_offsets[oid] = (len(out), gen)
        if oid in replacements:
            out.extend(replacements[oid])
        else:
            out.extend(data[off:end_off])

    new_xref_pos = len(out)
    out.extend(f"xref\r\n0 {count}\r\n".encode("ascii"))
    free_map = {oid: (off, gen) for oid, off, gen in free_ids}
    for oid in range(count):
        if oid in new_offsets:
            off, gen = new_offsets[oid]
            entry = f"{off:010d} {gen:05d} n\r\n".encode("ascii")
        else:
            off, gen = free_map.get(oid, (0, 65535))
            entry = f"{off:010d} {gen:05d} f\r\n".encode("ascii")
        assert len(entry) == 20, f"Bad xref entry length: {len(entry)}"
        out.extend(entry)

    out.extend(b"trailer\r\n<<")
    out.extend(trailer_dict_bytes)
    out.extend(f">>\r\nstartxref\r\n{new_xref_pos}\r\n%%EOF\r\n".encode("ascii"))
    with open(pdf_path, "wb") as f:
        f.write(out)
    print(f"Rebuilt clean HD PDF with {len(replacements)} lossless 360 DPI images ({len(out) / (1024*1024):.2f} MB)")


def update_fields_and_export_pdf(docx_path, pdf_path, ordered_images):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    word = None
    doc_com = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        time.sleep(1.0)
        doc_com = word.Documents.Open(docx_path)
        time.sleep(0.5)
        doc_com.Fields.Update()
        for toc in doc_com.TablesOfContents:
            toc.Update()
        for tof in doc_com.TablesOfFigures:
            tof.Update()
        for sec in doc_com.Sections:
            sec.Footers(1).Range.Fields.Update()
        doc_com.Repaginate()
        for toc in doc_com.TablesOfContents:
            toc.Update()
        for tof in doc_com.TablesOfFigures:
            tof.Update()
        doc_com.Save()
        doc_com.ExportAsFixedFormat(
            OutputFileName=pdf_path,
            ExportFormat=17,
            OpenAfterExport=False,
            OptimizeFor=0,
            Range=0,
            Item=0,
            IncludeDocProps=True,
            KeepIRM=True,
            CreateBookmarks=1,
            DocStructureTags=True,
            BitmapMissingFonts=True,
            UseISO19005_1=True,
        )
        print("Updated fields and exported PDF/A:", pdf_path)
    finally:
        if doc_com is not None:
            doc_com.Close(False)
        if word is not None:
            word.Quit()
        pythoncom.CoUninitialize()
    upgrade_pdf_images_to_hd(pdf_path, ordered_images)


if __name__ == "__main__":
    out_docx = os.path.join(BASE_UAS, "Laporan_UAS_PCD_Naufal_Elyzar.docx")
    out_pdf = os.path.join(BASE_UAS, "Laporan_UAS_PCD_Naufal_Elyzar.pdf")
    embedded = build_report(out_docx)
    update_fields_and_export_pdf(out_docx, out_pdf, embedded)
