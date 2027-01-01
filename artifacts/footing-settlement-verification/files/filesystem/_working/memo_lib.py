"""Helpers for building the Item 051 verification memo from the Thelbridge template."""
import json
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT

FONT = 'Calibri'
BODY = 9.5
SMALL = 8.5


class Memo:
    def __init__(self, template_path, j):
        self.doc = Document(template_path)
        self.j = j
        self.p = self.doc.paragraphs
        # anchors
        self.a_purpose = self.p[8]      # grey placeholder
        self.a_docs = self.p[11]
        self.a_basis = self.p[14]
        self.a_find = self.p[17]
        self.a_conc = self.p[20]
        self.sign_name = self.p[23]
        self.sign_title = self.p[24]
        self.sign_org = self.p[25]
        self.sign_date = self.p[26]
        self.placeholders = [self.a_purpose, self.a_docs, self.a_basis, self.a_find, self.a_conc]

    # ---------- paragraph primitives ----------
    def _style_runs(self, p, size=None, color=None):
        for r in p.runs:
            r.font.name = FONT
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = RGBColor.from_string(color)

    def para(self, anchor, text='', size=BODY, before=0, after=5, left=None,
             hanging=None, italic=False, bold=False, keep=False, align=None):
        """Insert a paragraph before `anchor` (a paragraph object)."""
        p = anchor.insert_paragraph_before()
        pf = p.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        if left is not None:
            pf.left_indent = Inches(left)
        if hanging is not None:
            pf.first_line_indent = Inches(-hanging)
        if keep:
            pf.keep_with_next = True
        if align:
            p.alignment = align
        if text:
            self.rich(p, text, size=size, italic=italic, bold=bold)
        return p

    def rich(self, p, text, size=BODY, italic=False, bold=False, color=None):
        """**bold** markers are honoured."""
        for i, seg in enumerate(text.split('**')):
            if seg == '':
                continue
            r = p.add_run(seg)
            r.font.name = FONT
            r.font.size = Pt(size)
            r.bold = bool(bold or (i % 2 == 1))
            r.italic = italic
            if color:
                r.font.color.rgb = RGBColor.from_string(color)
        return p

    def heading(self, anchor, text):
        p = self.para(anchor, text, size=BODY, bold=True, before=10, after=4, keep=True)
        return p

    def sub(self, anchor, text):
        return self.para(anchor, text, size=BODY, bold=True, before=6, after=3, keep=True)

    def bullet(self, anchor, text, after=3):
        p = self.para(anchor, '', after=after, left=0.22, hanging=0.22)
        self.rich(p, '\u2022\t' + text)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.22))
        return p

    def numitem(self, anchor, n, text, after=4):
        p = self.para(anchor, '', after=after, left=0.28, hanging=0.28)
        self.rich(p, '%s\t%s' % (n, text))
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.28))
        return p

    # ---------- tables ----------
    def table(self, anchor, headers, rows, widths, size=SMALL, header=True,
              align_right=None, after=8, caption=None):
        """Insert a bordered table before paragraph `anchor`. widths in inches."""
        align_right = align_right or []
        if caption:
            cp = anchor.insert_paragraph_before()
            cp.paragraph_format.space_before = Pt(5)
            cp.paragraph_format.space_after = Pt(2)
            cp.paragraph_format.keep_with_next = True
            rr = cp.add_run(caption)
            rr.font.name = FONT; rr.font.size = Pt(8.5); rr.bold = True
        t = self.doc.add_table(rows=0, cols=len(widths))
        anchor._p.addprevious(t._tbl)
        t.autofit = False
        t.alignment = WD_TABLE_ALIGNMENT.LEFT
        tblPr = t._tbl.tblPr
        layout = OxmlElement('w:tblLayout'); layout.set(qn('w:type'), 'fixed')
        tblPr.append(layout)
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            el = OxmlElement('w:' + edge)
            el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '4')
            el.set(qn('w:space'), '0'); el.set(qn('w:color'), '8C8C8C')
            borders.append(el)
        tblPr.append(borders)
        mar = OxmlElement('w:tblCellMar')
        for edge, w in (('top', 30), ('left', 70), ('bottom', 30), ('right', 70)):
            el = OxmlElement('w:' + edge)
            el.set(qn('w:w'), str(w)); el.set(qn('w:type'), 'dxa')
            mar.append(el)
        tblPr.append(mar)

        def fill(cells, values, bold=False, fillcolor=None, is_head=False):
            for k, val in enumerate(values):
                c = cells[k]
                c.width = Inches(widths[k])
                para = c.paragraphs[0]
                pf = para.paragraph_format
                pf.space_before = Pt(1.5); pf.space_after = Pt(1.5)
                if k in align_right:
                    para.alignment = AL.RIGHT
                for jj, seg in enumerate(str(val).split('**')):
                    if seg == '':
                        continue
                    r = para.add_run(seg)
                    r.font.name = FONT; r.font.size = Pt(size)
                    r.bold = bool(bold or jj % 2 == 1)
                    if is_head:
                        r.font.color.rgb = RGBColor.from_string('FFFFFF')
                if fillcolor:
                    tcPr = c._tc.get_or_add_tcPr()
                    shd = OxmlElement('w:shd')
                    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto')
                    shd.set(qn('w:fill'), fillcolor)
                    tcPr.append(shd)

        if header:
            row = t.add_row()
            fill(row.cells, headers, bold=True, fillcolor='1F3864', is_head=True)
            trPr = row._tr.get_or_add_trPr()
            th = OxmlElement('w:tblHeader'); trPr.append(th)
        for vals in rows:
            row = t.add_row()
            fill(row.cells, vals)
        # small spacer after table
        sp = anchor.insert_paragraph_before()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(0)
        r = sp.add_run('')
        r.font.size = Pt(after / 2.0)
        r.font.name = FONT
        return t

    def save(self, path):
        for ph in self.placeholders:
            ph._p.getparent().remove(ph._p)
        cp = self.doc.core_properties
        cp.author = 'Rahul Nimkar, Geotechnical Reviewer'
        cp.last_modified_by = 'Rahul Nimkar, Geotechnical Reviewer'
        cp.title = ('Verification Memorandum \u2014 Item 051 (Package A): Block C spread footings, '
                    'long-term consolidation settlement of the underlying clay')
        cp.subject = 'Thelbridge PM Services (Owner\u2019s Representative) \u2014 Verification Register Item 051'
        cp.comments = ''
        cp.category = 'Verification Memorandum'
        self.doc.save(path)


def fnum(x, n=2):
    return '{:,.{}f}'.format(x, n)
