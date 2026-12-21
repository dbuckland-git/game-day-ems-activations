#!/usr/bin/env python3
"""
Build a publication-style peer-review PDF (`docs/manuscript_review.pdf`) from
`docs/manuscript_draft.md`, `results/table1_cohort.csv`, and `results/figure1.png`,
placing Table 1 and Figure 1 inline within Results and References at the end.
"""

from __future__ import annotations

import os

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")

import csv
import html
import re
from pathlib import Path

import matplotlib
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
DRAFT_MD = ROOT / "docs" / "manuscript_draft.md"
TABLE1_CSV = ROOT / "results" / "table1_cohort.csv"
FIG1_PNG = ROOT / "results" / "figure1.png"
OUT_PDF = ROOT / "docs" / "manuscript_preprint.pdf"

NAVY = colors.HexColor("#1B365D")
SLATE = colors.HexColor("#475569")
BORDER_GRAY = colors.HexColor("#CBD5E1")
BG_LIGHT = colors.HexColor("#F8FAFC")
ROW_ALT = colors.HexColor("#F3F6FA")
TEXT_DARK = colors.HexColor("#111827")


def register_fonts() -> None:
    ttf_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    fonts = {
        "Serif": ttf_dir / "DejaVuSerif.ttf",
        "Serif-Bold": ttf_dir / "DejaVuSerif-Bold.ttf",
        "Serif-Italic": ttf_dir / "DejaVuSerif-Italic.ttf",
        "Serif-BoldItalic": ttf_dir / "DejaVuSerif-BoldItalic.ttf",
        "Sans": ttf_dir / "DejaVuSans.ttf",
        "Sans-Bold": ttf_dir / "DejaVuSans-Bold.ttf",
        "Sans-Italic": ttf_dir / "DejaVuSans-Oblique.ttf",
        "Sans-BoldItalic": ttf_dir / "DejaVuSans-BoldOblique.ttf",
        "Mono": ttf_dir / "DejaVuSansMono.ttf",
        "Mono-Bold": ttf_dir / "DejaVuSansMono-Bold.ttf",
    }
    for name, path in fonts.items():
        pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily(
        "Serif",
        normal="Serif",
        bold="Serif-Bold",
        italic="Serif-Italic",
        boldItalic="Serif-BoldItalic",
    )
    pdfmetrics.registerFontFamily(
        "Sans",
        normal="Sans",
        bold="Sans-Bold",
        italic="Sans-Italic",
        boldItalic="Sans-BoldItalic",
    )


def _convert_math(expr: str) -> str:
    """Convert inline LaTeX math into clean ReportLab XML markup."""
    s = expr.strip()
    s = s.replace(r"\%", "%")
    s = s.replace(r"\le", "≤")
    s = s.replace(r"\ge", "≥")
    s = s.replace(r"\times", "×")
    s = s.replace(r"\hat{\phi}", "<i>φ</i>̂")
    # Convert \text{...} -> plain escaped text placeholder
    s = re.sub(r"\\text\{([^}]*)\}", lambda m: html.escape(m.group(1)), s)
    # Superscripts and subscripts with braces: X^{...} / X_{...}
    s = re.sub(r"([A-Za-z0-9]+)\^\{([^}]+)\}", lambda m: f"{html.escape(m.group(1))}<sup>{html.escape(m.group(2))}</sup>", s)
    s = re.sub(r"([A-Za-z0-9]+)_\{([^}]+)\}", lambda m: f"<i>{html.escape(m.group(1))}</i><sub>{m.group(2)}</sub>", s)
    # Single-char superscripts/subscripts: I^2, T_0
    s = re.sub(r"([A-Za-z])\^([A-Za-z0-9]+)", lambda m: f"<i>{m.group(1)}</i><sup>{m.group(2)}</sup>", s)
    s = re.sub(r"([A-Za-z])_([A-Za-z0-9]+)", lambda m: f"<i>{m.group(1)}</i><sub>{m.group(2)}</sub>", s)
    # Italicize standalone math letters p, q, I when not inside tags
    def _italic_vars(seg: str) -> str:
        return re.sub(r"\b([pqI])\b", r"<i>\1</i>", seg)

    parts = re.split(r"(<[^>]+>)", s)
    out = []
    for p in parts:
        if p.startswith("<") and p.endswith(">"):
            out.append(p)
        else:
            # Escape remaining plain math characters cleanly (only < > & not part of tags)
            esc = p.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            out.append(_italic_vars(esc))
    return "".join(out)


TOKEN_RE = re.compile(
    r"(`[^`]+`|\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\)|https?://[^\s<>)\]]+(?<![.,;:]))"
)


def md_to_rl(text: str) -> str:
    """Safely convert inline markdown + LaTeX into ReportLab Paragraph XML."""
    out: list[str] = []
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            out.append(html.escape(text[pos : m.start()]))
        tok = m.group(0)
        if tok.startswith("`") and tok.endswith("`"):
            inner = html.escape(tok[1:-1])
            out.append(f'<font name="Mono" size="8.6">{inner}</font>')
        elif tok.startswith("$") and tok.endswith("$"):
            out.append(_convert_math(tok[1:-1]))
        elif tok.startswith("**") and tok.endswith("**"):
            out.append(f"<b>{md_to_rl(tok[2:-2])}</b>")
        elif tok.startswith("*") and tok.endswith("*"):
            out.append(f"<i>{md_to_rl(tok[1:-1])}</i>")
        elif tok.startswith("[") and "](" in tok:
            sep = tok.index("](")
            label = html.escape(tok[1:sep])
            url = html.escape(tok[sep + 2 : -1], quote=True)
            out.append(f'<a href="{url}" color="#1B365D">{label}</a>')
        elif tok.startswith("http://") or tok.startswith("https://"):
            url_esc = html.escape(tok, quote=True)
            label_esc = html.escape(tok)
            out.append(f'<a href="{url_esc}" color="#1B365D">{label_esc}</a>')
        pos = m.end()
    if pos < len(text):
        out.append(html.escape(text[pos:]))
    return "".join(out)


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas rendering running headers (pages 2+) and Page X of N footers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, page_count: int) -> None:
        page_num = self._pageNumber
        width, height = letter
        margin = 0.72 * inch

        self.saveState()
        # Top running header on pages 2+
        if page_num >= 2:
            self.setFont("Sans", 7.8)
            self.setFillColor(SLATE)
            self.drawString(margin, height - 0.45 * inch, "Sporting Events and Multi-City Prehospital EMS Activations")
            self.drawRightString(width - margin, height - 0.45 * inch, "Brief Research Report — Preprint")
            self.setStrokeColor(BORDER_GRAY)
            self.setLineWidth(0.5)
            self.line(margin, height - 0.52 * inch, width - margin, height - 0.52 * inch)

        # Bottom footer on all pages
        self.setStrokeColor(BORDER_GRAY)
        self.setLineWidth(0.5)
        self.line(margin, 0.52 * inch, width - margin, 0.52 * inch)
        self.setFont("Sans", 7.8)
        self.setFillColor(SLATE)
        self.drawString(margin, 0.36 * inch, "Multi-City Prehospital EMS Activations — Preprint · DOI: 10.5281/zenodo.25467017")
        self.drawRightString(width - margin, 0.36 * inch, f"Page {page_num} of {page_count}")
        self.restoreState()


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "Title": ParagraphStyle(
            "TitleCustom",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=14.5,
            leading=18.5,
            textColor=NAVY,
            spaceAfter=6,
            alignment=TA_LEFT,
        ),
        "Meta": ParagraphStyle(
            "MetaCustom",
            parent=base["Normal"],
            fontName="Sans",
            fontSize=8.4,
            leading=11.8,
            textColor=TEXT_DARK,
            spaceAfter=3,
        ),
        "AbsHeader": ParagraphStyle(
            "AbsHeader",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=10.5,
            leading=14,
            textColor=NAVY,
            spaceAfter=4,
        ),
        "AbsBody": ParagraphStyle(
            "AbsBody",
            parent=base["Normal"],
            fontName="Serif",
            fontSize=9.3,
            leading=13.2,
            textColor=TEXT_DARK,
            alignment=TA_JUSTIFY,
            spaceAfter=4,
        ),
        "H1": ParagraphStyle(
            "H1Custom",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=12.0,
            leading=15.5,
            textColor=NAVY,
            spaceBefore=12,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "H2": ParagraphStyle(
            "H2Custom",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=10.1,
            leading=13.5,
            textColor=NAVY,
            spaceBefore=8,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "Body": ParagraphStyle(
            "BodyCustom",
            parent=base["Normal"],
            fontName="Serif",
            fontSize=9.8,
            leading=14.2,
            textColor=TEXT_DARK,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "Bullet": ParagraphStyle(
            "BulletCustom",
            parent=base["Normal"],
            fontName="Serif",
            fontSize=9.6,
            leading=13.8,
            textColor=TEXT_DARK,
            alignment=TA_JUSTIFY,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=4,
        ),
        "Ref": ParagraphStyle(
            "RefCustom",
            parent=base["Normal"],
            fontName="Serif",
            fontSize=8.7,
            leading=12.2,
            textColor=TEXT_DARK,
            alignment=TA_LEFT,
            leftIndent=18,
            firstLineIndent=-18,
            spaceAfter=3.5,
            splitLongWords=False,
        ),
        "TblTitle": ParagraphStyle(
            "TblTitle",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=9.2,
            leading=12.2,
            textColor=NAVY,
            spaceBefore=4,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "TblHdr": ParagraphStyle(
            "TblHdr",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=7.0,
            leading=8.8,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "TblHdrR": ParagraphStyle(
            "TblHdrR",
            parent=base["Normal"],
            fontName="Sans-Bold",
            fontSize=7.0,
            leading=8.8,
            textColor=colors.white,
            alignment=TA_RIGHT,
        ),
        "TblCell": ParagraphStyle(
            "TblCell",
            parent=base["Normal"],
            fontName="Sans",
            fontSize=6.6,
            leading=8.6,
            textColor=TEXT_DARK,
            alignment=TA_LEFT,
        ),
        "TblCellR": ParagraphStyle(
            "TblCellR",
            parent=base["Normal"],
            fontName="Sans",
            fontSize=6.6,
            leading=8.6,
            textColor=TEXT_DARK,
            alignment=TA_RIGHT,
        ),
        "TblNote": ParagraphStyle(
            "TblNote",
            parent=base["Normal"],
            fontName="Sans",
            fontSize=7.5,
            leading=10.2,
            textColor=SLATE,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "FigCap": ParagraphStyle(
            "FigCap",
            parent=base["Normal"],
            fontName="Serif",
            fontSize=8.6,
            leading=11.8,
            textColor=TEXT_DARK,
            alignment=TA_JUSTIFY,
            spaceBefore=5,
            spaceAfter=8,
        ),
    }


def build_table1_block(styles: dict[str, ParagraphStyle], doc_width: float) -> KeepTogether:
    rows_csv = list(csv.DictReader(TABLE1_CSV.open("r", encoding="utf-8")))
    headers = [
        ("City & Period", False),
        ("Franchises", False),
        ("Analyzed Units", True),
        ("Big-4 Games\n(Reg / PO; NFL)", True),
        ("All EMS\n(Stad. %)", True),
        ("Cardiac /\nChest Pain", True),
        ("Cardiac\nArrest", True),
        ("Stroke /\nCVA", True),
        ("Controls\n(Trauma / Low-Acuity)", True),
    ]
    col_widths = [73, 66, 52, 62, 68, 48, 43, 42, 62]
    scale = doc_width / sum(col_widths)
    col_widths = [w * scale for w in col_widths]

    tbl_data: list[list[Paragraph]] = []
    hdr_cells = []
    for txt, is_num in headers:
        st = styles["TblHdrR"] if is_num else styles["TblHdr"]
        hdr_cells.append(Paragraph(txt.replace("\n", "<br/>"), st))
    tbl_data.append(hdr_cells)

    for idx, r in enumerate(rows_csv):
        is_tot = r["City"].startswith("Total")
        b_open = "<b>" if is_tot else ""
        b_close = "</b>" if is_tot else ""
        city_short = r["City"].replace("New York City, NY", "New York City").replace("Cincinnati, OH", "Cincinnati").replace("Minneapolis, MN", "Minneapolis").replace("Milwaukee, WI", "Milwaukee").replace("Total / Combined", "Combined Cohort")
        src_short = r["Source & Resolution"].replace("Hourly (", "").replace("Daily (", "").rstrip(")")
        units = r["Analyzed Units"].replace(" + ", "<br/>+ ").replace(" / ", " /<br/>")
        games = f"{r['Big-4 Games (Reg / Playoff)']}<br/>NFL: {r['NFL Games']}"
        all_ems = f"{r['All EMS Calls']}<br/>({r['Stadium Buffer Share']})"
        ctrl = f"{r['Trauma / Intox Control']}<br/>/ {r['Low-Acuity Control']}"
        vals = [
            (f"{b_open}{city_short}{b_close}<br/>{r['Period']} · {src_short}", False),
            (f"{b_open}{r['Franchises']}{b_close}", False),
            (f"{b_open}{units}{b_close}", True),
            (f"{b_open}{games}{b_close}", True),
            (f"{b_open}{all_ems}{b_close}", True),
            (f"{b_open}{r['Cardiac / Chest Pain']}{b_close}", True),
            (f"{b_open}{r['Cardiac Arrest']}{b_close}", True),
            (f"{b_open}{r['Stroke / CVA']}{b_close}", True),
            (f"{b_open}{ctrl}{b_close}", True),
        ]
        row_cells = []
        for txt, is_num in vals:
            st = styles["TblCellR"] if is_num else styles["TblCell"]
            row_cells.append(Paragraph(txt, st))
        tbl_data.append(row_cells)

    table = Table(tbl_data, colWidths=col_widths, repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
        ("LINEBELOW", (0, 0), (-1, 0), 1.0, NAVY),
        ("LINEBELOW", (0, -2), (-1, -2), 0.8, NAVY),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, NAVY),
    ]
    for r_idx in range(1, len(tbl_data) - 1):
        if r_idx % 2 == 0:
            ts.append(("BACKGROUND", (0, r_idx), (-1, r_idx), ROW_ALT))
    ts.append(("BACKGROUND", (0, len(tbl_data) - 1), (-1, len(tbl_data) - 1), colors.HexColor("#E8EEF5")))
    table.setStyle(TableStyle(ts))

    title_p = Paragraph(
        "Table 1. Multi-City Cohort Characteristics, Professional Sports Exposure Counts, and EMS Activation Volumes (2015–2025)",
        styles["TblTitle"],
    )
    note_p = Paragraph(
        "<i>Notes:</i> Abbreviations: Reg, regular season; PO, playoff; NFL, National Football League; Stad. %, share of calls within stadium ZIP codes (NYC/Milwaukee) or 1-km stadium buffers (Cincinnati/Minneapolis); NA, not applicable. Minneapolis is restricted to <font name=\"Mono\" size=\"7.0\">Agency_Type == 'FIRE'</font> co-response calls (cardiac arrest and low-acuity sick calls excluded from pooled denominators). Milwaukee reflects <font name=\"Mono\" size=\"7.0\">Final</font> MPDS categorization (2015–2023, excluding 13 truncated year-end portal dates). National Super Bowl exposures cover all 11 championship Sundays (2015–2025).",
        styles["TblNote"],
    )
    return KeepTogether([Spacer(1, 4), title_p, table, note_p])


def build_figure1_block(styles: dict[str, ParagraphStyle], caption_raw: str, doc_width: float) -> KeepTogether:
    with PILImage.open(FIG1_PNG) as im:
        w_px, h_px = im.size
    fig_w = doc_width
    fig_h = fig_w * (h_px / w_px)
    # Clean caption markdown links/files note at the end for PDF prose
    cap_clean = re.sub(r"\s*Files:\s*\[figure1\.png\].*$", "", caption_raw).strip()
    img = Image(str(FIG1_PNG), width=fig_w, height=fig_h)
    cap_p = Paragraph(md_to_rl(cap_clean), styles["FigCap"])
    return KeepTogether([Spacer(1, 6), img, cap_p])


def parse_sections(md_text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    cur = "_HEADER"
    sections[cur] = []
    for line in md_text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections[cur] = []
        else:
            sections[cur].append(line)
    return sections


def render_markdown_lines(lines: list[str], styles: dict[str, ParagraphStyle]) -> list:
    flow = []
    for raw in lines:
        s = raw.strip()
        if not s or s == "---":
            continue
        if s.startswith("### "):
            flow.append(Paragraph(md_to_rl(s[4:].strip()), styles["H2"]))
        elif s.startswith("* ") or re.match(r"^\d+\.\s+", s):
            if s.startswith("* "):
                txt = "•  " + md_to_rl(s[2:].strip())
            else:
                m = re.match(r"^(\d+\.)\s+(.*)$", s)
                txt = f"<b>{m.group(1)}</b> " + md_to_rl(m.group(2).strip())
            flow.append(Paragraph(txt, styles["Bullet"]))
        else:
            flow.append(Paragraph(md_to_rl(s), styles["Body"]))
    return flow


def build_pdf() -> None:
    register_fonts()
    styles = build_styles()
    md_text = DRAFT_MD.read_text(encoding="utf-8")
    sections = parse_sections(md_text)

    margin = 0.72 * inch
    doc_width = letter[0] - 2 * margin
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=letter,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=0.72 * inch,
        bottomMargin=0.68 * inch,
        title="Acute Cardiovascular, Cerebrovascular, and Behavioral EMS Activations During Major U.S. Professional Sporting Events",
        author="Daniel M. Buckland",
    )

    story: list = []

    # 1. Title & Metadata Header Block
    hdr_lines = [ln.strip() for ln in sections["_HEADER"] if ln.strip() and ln.strip() != "---"]
    title_line = hdr_lines[0].lstrip("# ").strip()
    story.append(Paragraph(md_to_rl(title_line), styles["Title"]))

    meta_flows = []
    for ln in hdr_lines[1:]:
        meta_flows.append(Paragraph(md_to_rl(ln), styles["Meta"]))
    meta_table = Table([[meta_flows]], colWidths=[doc_width])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F6F9")),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 10))

    # 2. Structured Abstract Box
    abs_lines = [ln.strip() for ln in sections["Abstract"] if ln.strip() and ln.strip() != "---"]
    abs_flows = [Paragraph("Abstract", styles["AbsHeader"])]
    for ln in abs_lines:
        abs_flows.append(Paragraph(md_to_rl(ln), styles["AbsBody"]))
    abs_box = Table([[abs_flows]], colWidths=[doc_width])
    abs_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_GRAY),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(abs_box)
    story.append(Spacer(1, 6))

    # 3. Introduction
    story.append(Paragraph("Introduction", styles["H1"]))
    story.extend(render_markdown_lines(sections["Introduction"], styles))

    # 4. Methods
    story.append(Paragraph("Methods", styles["H1"]))
    story.extend(render_markdown_lines(sections["Methods"], styles))

    # 5. Results with Inline Table 1 & Inline Figure 1
    story.append(Paragraph("Results", styles["H1"]))
    res_lines = sections["Results"]
    fig_caption_lines = [
        ln.strip()
        for ln in sections["Figure 1 Caption"]
        if ln.strip() and ln.strip() != "---"
    ]
    fig_caption_full = " ".join(fig_caption_lines)

    # Split Results lines around first paragraph (Table 1 right after opening cohort para)
    # and around Big-4 subsection (Figure 1 right after Big-4 tier bullets)
    sub_idx = next(i for i, ln in enumerate(res_lines) if ln.strip().startswith("### Big-4 Broadcasts"))
    next_sub_idx = next(i for i, ln in enumerate(res_lines) if ln.strip().startswith("### Effect Modification"))

    # Opening cohort paragraph + Inline Table 1
    story.extend(render_markdown_lines(res_lines[:sub_idx], styles))
    story.append(build_table1_block(styles, doc_width))

    # Big-4 Broadcasts subsection + Inline Figure 1
    story.extend(render_markdown_lines(res_lines[sub_idx:next_sub_idx], styles))
    story.append(build_figure1_block(styles, fig_caption_full, doc_width))

    # Remaining Results subsections
    story.extend(render_markdown_lines(res_lines[next_sub_idx:], styles))

    # 6. Discussion
    story.append(Paragraph("Discussion", styles["H1"]))
    story.extend(render_markdown_lines(sections["Discussion"], styles))

    # 7. Artificial Intelligence Disclosure
    if "Artificial Intelligence Disclosure" in sections:
        story.append(Paragraph("Artificial Intelligence Disclosure", styles["H1"]))
        story.extend(render_markdown_lines(sections["Artificial Intelligence Disclosure"], styles))

    # 8. References (always at the very end)
    story.append(HRFlowable(width="100%", thickness=0.75, color=BORDER_GRAY, spaceBefore=6, spaceAfter=4))
    story.append(Paragraph("References", styles["H1"]))
    for ln in sections["References"]:
        s = ln.strip()
        if not s or s == "---":
            continue
        s = s.replace("PMID: ", "PMID:\u00a0")
        m = re.match(r"^(\d+\.)\s+(.*)$", s)
        if m:
            p = Paragraph(f"<b>{m.group(1)}</b> {md_to_rl(m.group(2))}", styles["Ref"])
        else:
            p = Paragraph(md_to_rl(s), styles["Ref"])
        story.append(KeepTogether([p]))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[SAVED] {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
