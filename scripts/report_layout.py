"""Shared A4 report layout; keep the Word content editable and fields native."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
import re

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/package/2006/relationships"
T="http://schemas.openxmlformats.org/package/2006/content-types"


class Report:
    def __init__(self, sources):
        self.doc=Document()
        self.sources=sources
        self.notes=[]
        self.pages=[]
        self.figures=[]
        self.doc.core_properties.title="CINEVERSE — AI Movie Recommendation System"
        self.doc.core_properties.author="[Student name]"
        sec=self.doc.sections[0]
        sec.page_width,sec.page_height=Cm(21),Cm(29.7)
        sec.left_margin,sec.right_margin=Cm(2.8),Cm(2.25)
        sec.top_margin,sec.bottom_margin=Cm(2.45),Cm(2.35)
        sec.header_distance=sec.footer_distance=Cm(1.15)
        sec.different_first_page_header_footer=True
        for name in ["Normal","Title","Heading 1","Heading 2","Caption","Footer","Header"]:
            style=self.doc.styles[name]
            style.font.name="Times New Roman"
            style.font.size=Pt(12 if name=="Normal" else 16 if name in ["Title","Heading 1"] else 14 if name=="Heading 2" else 10)
            style.font.color.rgb=RGBColor.from_string("202020")
            fonts=style.element.get_or_add_rPr().rFonts
            for key in ["asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme"]:
                fonts.attrib.pop(qn("w:"+key),None)
            for key in ["ascii","hAnsi","eastAsia","cs"]:
                fonts.set(qn("w:"+key),"Times New Roman")
        normal=self.doc.styles["Normal"]
        normal.paragraph_format.line_spacing=1.16
        normal.paragraph_format.space_after=Pt(7)
        for name in ["Heading 1","Heading 2"]:
            self.doc.styles[name].paragraph_format.space_before=Pt(9)
            self.doc.styles[name].paragraph_format.space_after=Pt(6)
        head=sec.header.paragraphs[0]
        head.add_run("CINEVERSE     /     AI Movie Recommendation System")
        footer=sec.footer.paragraphs[0]
        footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        footer.add_run("[Student name]      ·      ")
        field=OxmlElement("w:fldSimple")
        field.set(qn("w:instr"),"PAGE")
        footer._p.append(field)

    def page(self,title,show=True):
        self.pages.append(title)
        if show:
            p=self.doc.add_paragraph(style="Heading 1")
            p.paragraph_format.page_break_before=len(self.pages)>1
            p.add_run(title)
        return len(self.pages)

    def p(self,text):
        p=self.doc.add_paragraph()
        for part in re.split(r"(\[\[\d+\]\])",text):
            if part.startswith("[[") and part.endswith("]]"):
                ref=int(part[2:-2])
                self.notes.append(self.sources[ref])
                run=p.add_run()
                run.font.superscript=True
                tag=OxmlElement("w:footnoteReference")
                tag.set(qn("w:id"),str(len(self.notes)))
                run._r.append(tag)
            else:
                p.add_run(part)
        return p

    def sub(self,text):
        self.doc.add_heading(text,2)

    def table(self,caption,headers,rows,widths=None):
        p=self.doc.add_paragraph(caption,style="Caption")
        p.paragraph_format.keep_with_next=True
        table=self.doc.add_table(rows=1,cols=len(headers))
        table.style="Table Grid"
        table.autofit=False
        widths=widths or [15.8/len(headers)]*len(headers)
        for col,width in zip(table.columns,widths):
            col.width=Cm(width)
        for i,row in enumerate([headers,*rows]):
            cells=table.rows[0].cells if i==0 else table.add_row().cells
            for j,(cell,val,width) in enumerate(zip(cells,row,widths)):
                cell.width=Cm(width)
                p=cell.paragraphs[0]
                p.paragraph_format.space_after=Pt(3)
                p.paragraph_format.space_before=Pt(3)
                p.paragraph_format.line_spacing=1.04
                run=p.add_run(str(val))
                run.font.size=Pt(10.5)
                run.bold=i==0
                if i==0:
                    shading=OxmlElement("w:shd")
                    shading.set(qn("w:fill"),"EAE7E8")
                    cell._tc.get_or_add_tcPr().append(shading)
            tr=table.rows[i]._tr.get_or_add_trPr()
            tr.append(OxmlElement("w:cantSplit"))
            if i==0:
                tr.append(OxmlElement("w:tblHeader"))

    def image(self,path,caption,width=15.5):
        p=self.doc.add_paragraph()
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after=Pt(1)
        p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(path),width=Cm(width))
        title=f"Figure {len(self.figures)+1}. {caption}"
        self.figures.append((title,len(self.pages)))
        self.doc.add_paragraph(title,style="Caption")

    def contents(self,anchor,rows):
        for label,num in rows:
            p=anchor.insert_paragraph_before()
            p.paragraph_format.space_after=Pt(4)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(15.6),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
            p.add_run(label+"\t"+str(num))

    def save(self,path):
        self.doc.save(path)
        # python-docx has no public footnote API. Add the standard OOXML part.
        with ZipFile(path) as z:
            files={name:z.read(name) for name in z.namelist()}
        foot=etree.Element(qn("w:footnotes"),nsmap={"w":W})
        for n,typ in [(-1,"separator"),(0,"continuationSeparator")]:
            fn=etree.SubElement(foot,qn("w:footnote"),{qn("w:id"):str(n),qn("w:type"):typ})
            etree.SubElement(etree.SubElement(etree.SubElement(fn,qn("w:p")),qn("w:r")),qn("w:"+typ))
        for n,note in enumerate(self.notes,1):
            fn=etree.SubElement(foot,qn("w:footnote"),{qn("w:id"):str(n)})
            p=etree.SubElement(fn,qn("w:p"))
            ref=etree.SubElement(p,qn("w:r"))
            prop=etree.SubElement(ref,qn("w:rPr"))
            etree.SubElement(prop,qn("w:vertAlign"),{qn("w:val"):"superscript"})
            etree.SubElement(ref,qn("w:footnoteRef"))
            run=etree.SubElement(p,qn("w:r"))
            prop=etree.SubElement(run,qn("w:rPr"))
            etree.SubElement(prop,qn("w:sz"),{qn("w:val"):"19"})
            text=etree.SubElement(run,qn("w:t"))
            text.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
            text.text="  "+note
        files["word/footnotes.xml"]=etree.tostring(foot,encoding="UTF-8",xml_declaration=True)
        rel=etree.fromstring(files["word/_rels/document.xml.rels"])
        etree.SubElement(rel,"{"+R+"}Relationship",Id="rIdCineverseNotes",
                         Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes",Target="footnotes.xml")
        files["word/_rels/document.xml.rels"]=etree.tostring(rel)
        types=etree.fromstring(files["[Content_Types].xml"])
        etree.SubElement(types,"{"+T+"}Override",PartName="/word/footnotes.xml",
                         ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml")
        files["[Content_Types].xml"]=etree.tostring(types)
        with ZipFile(path,"w",ZIP_DEFLATED) as z:
            for name,data in files.items():
                z.writestr(name,data)

