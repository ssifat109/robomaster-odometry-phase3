"""Render the generated Markdown report as a print-ready PDF."""
import html
import re
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def markup(value):
    value = html.escape(value)
    return re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", value)


def build():
    source = Path("results/phase5_report.md")
    output = Path("output/pdf/SCE672_Phase5_Report.pdf")
    output.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#1b2e45"), spaceAfter=10))
    styles.add(ParagraphStyle(name="ReportH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#1b2e45"), spaceBefore=13, spaceAfter=5))
    styles.add(ParagraphStyle(name="ReportH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=colors.HexColor("#325d79"), spaceBefore=8, spaceAfter=4))
    styles.add(ParagraphStyle(name="ReportBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9, leading=12.8, spaceAfter=7))
    styles.add(ParagraphStyle(name="ReportCell", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.3, leading=9))
    styles.add(ParagraphStyle(name="ReportHeadCell", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.2, leading=9, textColor=colors.white))
    story = []
    lines = source.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(markup(line[2:]), styles["ReportTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(markup(line[3:]), styles["ReportH1"]))
        elif line.startswith("### "):
            story.append(Paragraph(markup(line[4:]), styles["ReportH2"]))
        elif line.startswith("!["):
            match = re.search(r"\(([^)]+)\)", line)
            if match:
                path = source.parent / match.group(1)
                with PILImage.open(path) as pil:
                    width, height = pil.size
                scale = min(145*mm/width, 75*mm/height)
                if "setup" in path.name:
                    scale = min(145*mm/width, 115*mm/height)
                story += [Image(str(path), width*scale, height*scale), Spacer(1, 4*mm)]
        elif line.startswith("|"):
            group = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                if not all(set(cell) <= {"-", ":"} for cell in row):
                    group.append(row)
                i += 1
            i -= 1
            cols = len(group[0])
            usable = 270*mm
            if cols == 9:
                widths = [29, 27, 27, 29, 29, 23, 23, 43, 40]
                widths = [w*mm*270/sum(widths) for w in widths]
            elif cols == 6:
                widths = [36*mm, 25*mm, 39*mm, 44*mm, 44*mm, 43*mm]
                widths = [w*usable/sum(widths) for w in widths]
            else:
                widths = [usable/cols]*cols
            data = [[Paragraph(markup(cell), styles["ReportHeadCell"] if r == 0 else styles["ReportCell"]) for cell in row] for r, row in enumerate(group)]
            table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1b2e45")),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f1f5f7")]),
                ("VALIGN", (0,0), (-1,-1), "TOP"),
                ("BOTTOMPADDING", (0,0), (-1,-1), 5),
                ("TOPPADDING", (0,0), (-1,-1), 5),
                ("LEFTPADDING", (0,0), (-1,-1), 5),
                ("RIGHTPADDING", (0,0), (-1,-1), 5),
                ("LINEBELOW", (0,0), (-1,0), .5, colors.HexColor("#4b7793")),
            ]))
            story += [table, Spacer(1, 4*mm)]
        else:
            story.append(Paragraph(markup(line), styles["ReportBody"]))
        i += 1

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#687784"))
        canvas.drawString(14*mm, 10*mm, "SCE-672 | Phase 5 | measured hardware run")
        canvas.drawRightString(282*mm, 10*mm, f"Page {doc.page}")

    doc = SimpleDocTemplate(str(output), pagesize=landscape(A4), leftMargin=14*mm, rightMargin=14*mm,
                            topMargin=13*mm, bottomMargin=16*mm, title="SCE-672 Phase 5 Report",
                            author="Shakib Al Sifat")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(output)


if __name__ == "__main__":
    build()
