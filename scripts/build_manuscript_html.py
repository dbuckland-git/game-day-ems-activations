#!/usr/bin/env python3
"""
Build a self-contained, responsive HTML5 webpage (`docs/index.html`) from
`docs/manuscript_draft.md`, `results/table1_cohort.csv`, and `results/figure1.png`.

Suitable for GitHub Pages (`https://dbuckland-git.github.io/game-day-ems-activations/`)
or standalone hosting on any personal webpage (Figure 1 is base64-embedded; zero
external CDN dependencies).
"""

from __future__ import annotations

import base64
import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT_MD = ROOT / "docs" / "manuscript_draft.md"
TABLE1_CSV = ROOT / "results" / "table1_cohort.csv"
FIG1_PNG = ROOT / "results" / "figure1.png"
OUT_HTML = ROOT / "docs" / "index.html"

REPO_URL = "https://github.com/dbuckland-git/game-day-ems-activations"
PAGES_URL = "https://dbuckland-git.github.io/game-day-ems-activations/"
PDF_URL = f"{PAGES_URL}manuscript_preprint.pdf"
ORCID_ID = "0000-0001-5274-3840"
ORCID_URL = f"https://orcid.org/{ORCID_ID}"
DOI = "10.5281/zenodo.25467017"
DOI_URL = f"https://doi.org/{DOI}"

TOKEN_RE = re.compile(
    r"(`[^`]+`|\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\)|https?://[^\s<>)\]]+(?<![.,;:]))"
)


def _convert_math(expr: str) -> str:
    s = expr.strip()
    s = s.replace(r"\%", "%")
    s = s.replace(r"\le", "&le;")
    s = s.replace(r"\ge", "&ge;")
    s = s.replace(r"\times", "&times;")
    s = s.replace(r"\hat{\phi}", "<i>&phi;</i>&#770;")
    s = re.sub(r"\\text\{([^}]*)\}", lambda m: html.escape(m.group(1)), s)
    s = re.sub(
        r"([A-Za-z0-9]+)\^\{([^}]+)\}",
        lambda m: f"{html.escape(m.group(1))}<sup>{html.escape(m.group(2))}</sup>",
        s,
    )
    s = re.sub(
        r"([A-Za-z0-9]+)_\{([^}]+)\}",
        lambda m: f"<i>{html.escape(m.group(1))}</i><sub>{html.escape(m.group(2))}</sub>",
        s,
    )
    s = re.sub(r"([A-Za-z])\^([A-Za-z0-9]+)", lambda m: f"<i>{m.group(1)}</i><sup>{m.group(2)}</sup>", s)
    s = re.sub(r"([A-Za-z])_([A-Za-z0-9]+)", lambda m: f"<i>{m.group(1)}</i><sub>{m.group(2)}</sub>", s)

    parts = re.split(r"(<[^>]+>|&[a-zA-Z0-9#]+;)", s)
    out = []
    for p in parts:
        if (p.startswith("<") and p.endswith(">")) or (p.startswith("&") and p.endswith(";")):
            out.append(p)
        else:
            esc = p.replace("<", "&lt;").replace(">", "&gt;")
            esc = re.sub(r"\b([pqI])\b", r"<i>\1</i>", esc)
            out.append(esc)
    return "".join(out)


def md_to_html(text: str) -> str:
    out: list[str] = []
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            out.append(html.escape(text[pos : m.start()]))
        tok = m.group(0)
        if tok.startswith("`") and tok.endswith("`"):
            out.append(f"<code>{html.escape(tok[1:-1])}</code>")
        elif tok.startswith("$") and tok.endswith("$"):
            out.append(_convert_math(tok[1:-1]))
        elif tok.startswith("**") and tok.endswith("**"):
            out.append(f"<strong>{md_to_html(tok[2:-2])}</strong>")
        elif tok.startswith("*") and tok.endswith("*"):
            out.append(f"<em>{md_to_html(tok[1:-1])}</em>")
        elif tok.startswith("[") and "](" in tok:
            sep = tok.index("](")
            label = html.escape(tok[1:sep])
            url = html.escape(tok[sep + 2 : -1], quote=True)
            out.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>')
        elif tok.startswith("http://") or tok.startswith("https://"):
            u = html.escape(tok, quote=True)
            out.append(f'<a href="{u}" target="_blank" rel="noopener noreferrer">{html.escape(tok)}</a>')
        pos = m.end()
    if pos < len(text):
        out.append(html.escape(text[pos:]))
    return "".join(out)


def linkify_reference(ref_html: str) -> str:
    # Turn DOI and PMID strings into clickable hyperlinks
    ref_html = re.sub(
        r"doi:(10\.\d{4,9}/[^\s<.;,]+)",
        r'doi:<a href="https://doi.org/\1" target="_blank" rel="noopener noreferrer">\1</a>',
        ref_html,
    )
    ref_html = re.sub(
        r"PMID:\s*(\d{7,9})",
        r'PMID: <a href="https://pubmed.ncbi.nlm.nih.gov/\1/" target="_blank" rel="noopener noreferrer">\1</a>',
        ref_html,
    )
    return ref_html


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


def render_blocks(lines: list[str]) -> str:
    html_parts: list[str] = []
    in_ul = False
    in_ol = False

    def _close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            html_parts.append("</ul>")
            in_ul = False
        if in_ol:
            html_parts.append("</ol>")
            in_ol = False

    for raw in lines:
        s = raw.strip()
        if not s or s == "---":
            continue
        if s.startswith("### "):
            _close_lists()
            h_txt = s[4:].strip()
            slug = re.sub(r"[^a-z0-9]+", "-", h_txt.lower()).strip("-")
            html_parts.append(f'<h3 id="{slug}">{md_to_html(h_txt)}</h3>')
        elif s.startswith("* "):
            if in_ol:
                html_parts.append("</ol>")
                in_ol = False
            if not in_ul:
                html_parts.append("<ul>")
                in_ul = True
            html_parts.append(f"<li>{md_to_html(s[2:].strip())}</li>")
        elif re.match(r"^\d+\.\s+", s):
            if in_ul:
                html_parts.append("</ul>")
                in_ul = False
            if not in_ol:
                html_parts.append("<ol>")
                in_ol = True
            m = re.match(r"^\d+\.\s+(.*)$", s)
            html_parts.append(f"<li>{md_to_html(m.group(1).strip())}</li>")
        else:
            _close_lists()
            html_parts.append(f"<p>{md_to_html(s)}</p>")

    _close_lists()
    return "\n".join(html_parts)


def build_table1_html() -> str:
    rows_csv = list(csv.DictReader(TABLE1_CSV.open("r", encoding="utf-8")))
    headers = [
        ("City &amp; Period", "left"),
        ("Franchises", "left"),
        ("Analyzed Units", "right"),
        ("Big-4 Games<br>(Reg / PO; NFL)", "right"),
        ("All EMS<br>(Stad. %)", "right"),
        ("Cardiac /<br>Chest Pain", "right"),
        ("Cardiac<br>Arrest", "right"),
        ("Stroke /<br>CVA", "right"),
        ("Controls<br>(Trauma / Low-Acuity)", "right"),
    ]
    thead = "".join(f'<th class="{align}">{lbl}</th>' for lbl, align in headers)
    trs = []
    for r in rows_csv:
        is_tot = r["City"].startswith("Total")
        row_cls = ' class="total-row"' if is_tot else ""
        city_short = (
            r["City"]
            .replace("New York City, NY", "New York City")
            .replace("Cincinnati, OH", "Cincinnati")
            .replace("Minneapolis, MN", "Minneapolis")
            .replace("Milwaukee, WI", "Milwaukee")
            .replace("Total / Combined", "Combined Cohort")
        )
        src_short = r["Source & Resolution"].replace("Hourly (", "").replace("Daily (", "").rstrip(")")
        units = html.escape(r["Analyzed Units"]).replace(" + ", "<br>+ ").replace(" / ", " /<br>")
        games = f"{html.escape(r['Big-4 Games (Reg / Playoff)'])}<br>NFL: {html.escape(r['NFL Games'])}"
        all_ems = f"{html.escape(r['All EMS Calls'])}<br>({html.escape(r['Stadium Buffer Share'])})"
        ctrl = f"{html.escape(r['Trauma / Intox Control'])}<br>/ {html.escape(r['Low-Acuity Control'])}"
        tds = [
            ("left", f"<strong>{html.escape(city_short)}</strong><br><span class=\"sub\">{html.escape(r['Period'])} &middot; {html.escape(src_short)}</span>"),
            ("left", html.escape(r["Franchises"])),
            ("right", units),
            ("right", games),
            ("right", all_ems),
            ("right", html.escape(r["Cardiac / Chest Pain"])),
            ("right", html.escape(r["Cardiac Arrest"])),
            ("right", html.escape(r["Stroke / CVA"])),
            ("right", ctrl),
        ]
        trs.append(f"<tr{row_cls}>" + "".join(f'<td class="{a}">{v}</td>' for a, v in tds) + "</tr>")

    return f"""
<div class="display-block" id="table-1">
  <div class="table-title">Table 1. Multi-City Cohort Characteristics, Professional Sports Exposure Counts, and EMS Activation Volumes (2015&ndash;2025)</div>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr>{thead}</tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table>
  </div>
  <p class="table-note"><em>Notes:</em> Abbreviations: Reg, regular season; PO, playoff; NFL, National Football League; Stad. %, share of calls within stadium ZIP codes (NYC/Milwaukee) or 1-km stadium buffers (Cincinnati/Minneapolis); NA, not applicable. Minneapolis is restricted to <code>Agency_Type == 'FIRE'</code> co-response calls (cardiac arrest and low-acuity sick calls excluded from pooled denominators). Milwaukee reflects <code>Final</code> MPDS categorization (2015&ndash;2023, excluding 13 truncated year-end portal dates). National Super Bowl exposures cover all 11 championship Sundays (2015&ndash;2025).</p>
</div>
"""


def build_figure1_html(caption_raw: str) -> str:
    b64 = base64.b64encode(FIG1_PNG.read_bytes()).decode("ascii")
    cap_clean = re.sub(r"\s*Files:\s*\[figure1\.png\].*$", "", caption_raw).strip()
    return f"""
<figure class="display-block figure-block" id="figure-1">
  <img src="data:image/png;base64,{b64}" alt="Figure 1: Time-course and stratified incidence rate ratios for EMS activations during U.S. professional sporting events (2015-2025)" loading="lazy">
  <figcaption>{md_to_html(cap_clean)}</figcaption>
</figure>
"""


def build_html() -> None:
    md_text = DRAFT_MD.read_text(encoding="utf-8")
    sections = parse_sections(md_text)

    hdr_lines = [ln.strip() for ln in sections["_HEADER"] if ln.strip() and ln.strip() != "---"]
    title_plain = hdr_lines[0].lstrip("# ").strip()
    meta_items = "\n".join(f"<div class=\"meta-item\">{md_to_html(ln)}</div>" for ln in hdr_lines[1:])

    abs_html = render_blocks(sections["Abstract"])
    intro_html = render_blocks(sections["Introduction"])
    methods_html = render_blocks(sections["Methods"])

    res_lines = sections["Results"]
    sub_idx = next(i for i, ln in enumerate(res_lines) if ln.strip().startswith("### Big-4 Broadcasts"))
    next_sub_idx = next(i for i, ln in enumerate(res_lines) if ln.strip().startswith("### Effect Modification"))

    fig_caption_full = " ".join(
        ln.strip() for ln in sections["Figure 1 Caption"] if ln.strip() and ln.strip() != "---"
    )

    results_html = "\n".join(
        [
            render_blocks(res_lines[:sub_idx]),
            build_table1_html(),
            render_blocks(res_lines[sub_idx:next_sub_idx]),
            build_figure1_html(fig_caption_full),
            render_blocks(res_lines[next_sub_idx:]),
        ]
    )

    disc_html = render_blocks(sections["Discussion"])
    ai_html = render_blocks(sections["Artificial Intelligence Disclosure"])

    ref_items = []
    for ln in sections["References"]:
        s = ln.strip()
        if not s or s == "---":
            continue
        m = re.match(r"^\d+\.\s+(.*)$", s)
        txt = m.group(1) if m else s
        ref_items.append(f"<li>{linkify_reference(md_to_html(txt))}</li>")
    refs_html = '<ol class="references-list">\n' + "\n".join(ref_items) + "\n</ol>"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title_plain)}</title>
  <meta name="description" content="Multi-city time-stratified case-crossover analysis of 18,461,317 U.S. EMS activations during Big-4 professional sporting events and the Super Bowl (2015–2025).">
  <meta name="author" content="Daniel M. Buckland">
  <meta name="citation_title" content="{html.escape(title_plain, quote=True)}">
  <meta name="citation_author" content="Daniel M. Buckland">
  <meta name="citation_author_orcid" content="{ORCID_ID}">
  <meta name="citation_publication_date" content="2026/12/20">
  <meta name="citation_doi" content="{DOI}">
  <meta name="citation_pdf_url" content="{PDF_URL}">
  <meta property="og:title" content="{html.escape(title_plain, quote=True)}">
  <meta property="og:type" content="article">
  <meta property="og:description" content="Preprint: 18.46 million EMS activations across four U.S. cities (2015–2025) evaluating cardiac, stroke, and behavioral responses to major sporting events.">
  <style>
    :root {{
      --navy: #1B365D;
      --navy-hover: #142947;
      --slate: #475569;
      --border: #CBD5E1;
      --bg-card: #F8FAFC;
      --bg-tint: #F3F6FA;
      --bg-total: #E8EEF5;
      --text: #111827;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      background: #FFFFFF;
      color: var(--text);
      font-family: Georgia, "Times New Roman", Times, serif;
      font-size: 16.5px;
      line-height: 1.62;
    }}
    .container {{
      max-width: 880px;
      margin: 0 auto;
      padding: 2.2rem 1.4rem 4rem;
    }}
    .doc-badge {{
      display: inline-block;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--navy);
      background: var(--bg-total);
      padding: 0.25rem 0.65rem;
      border-radius: 4px;
      margin-bottom: 0.85rem;
    }}
    h1.paper-title {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: clamp(1.45rem, 3vw, 2rem);
      line-height: 1.25;
      color: var(--navy);
      margin: 0 0 1.1rem;
      font-weight: 700;
    }}
    .action-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
      margin: 0 0 1.2rem;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.52rem 1rem;
      border-radius: 6px;
      text-decoration: none;
      font-size: 0.9rem;
      font-weight: 600;
      border: 1.5px solid var(--navy);
      transition: background 0.15s ease, color 0.15s ease;
    }}
    .btn-primary {{
      background: var(--navy);
      color: #FFFFFF;
    }}
    .btn-primary:hover {{ background: var(--navy-hover); border-color: var(--navy-hover); }}
    .btn-secondary {{
      background: #FFFFFF;
      color: var(--navy);
    }}
    .btn-secondary:hover {{ background: var(--bg-tint); }}
    .meta-card {{
      background: var(--bg-tint);
      border-left: 4px solid var(--navy);
      padding: 1rem 1.15rem;
      margin-bottom: 1.25rem;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.86rem;
      line-height: 1.48;
      border-radius: 0 6px 6px 0;
    }}
    .meta-item {{ margin-bottom: 0.32rem; }}
    .meta-item:last-child {{ margin-bottom: 0; }}
    .meta-card a, a {{
      color: var(--navy);
      text-decoration: underline;
      text-decoration-thickness: 1px;
      text-underline-offset: 2px;
    }}
    nav.toc {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem 0.85rem;
      padding: 0.65rem 0;
      margin-bottom: 1.3rem;
      border-top: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.84rem;
    }}
    nav.toc a {{
      text-decoration: none;
      font-weight: 600;
      color: var(--slate);
    }}
    nav.toc a:hover {{ color: var(--navy); text-decoration: underline; }}
    .abstract-box {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-left: 4px solid var(--navy);
      padding: 1.1rem 1.3rem;
      border-radius: 0 6px 6px 0;
      margin-bottom: 1.8rem;
    }}
    .abstract-box h2 {{
      margin-top: 0;
      font-size: 1.15rem;
      border-bottom: none;
      padding-bottom: 0;
      margin-bottom: 0.5rem;
    }}
    .abstract-box p {{
      font-size: 0.96rem;
      line-height: 1.56;
      margin: 0 0 0.65rem;
    }}
    .abstract-box p:last-child {{ margin-bottom: 0; }}
    h2 {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 1.35rem;
      color: var(--navy);
      margin: 2.1rem 0 0.7rem;
      padding-bottom: 0.25rem;
      border-bottom: 1.5px solid var(--bg-total);
    }}
    h3 {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 1.04rem;
      color: var(--navy);
      margin: 1.35rem 0 0.45rem;
    }}
    p {{
      margin: 0 0 0.95rem;
      text-align: left;
    }}
    ul, ol {{
      margin: 0.35rem 0 1.05rem;
      padding-left: 1.45rem;
    }}
    li {{ margin-bottom: 0.48rem; }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.85em;
      background: var(--bg-tint);
      padding: 0.1rem 0.28rem;
      border-radius: 3px;
    }}
    .display-block {{
      margin: 1.65rem 0;
      padding: 1rem;
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 6px;
    }}
    .table-title {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.92rem;
      font-weight: 700;
      color: var(--navy);
      margin-bottom: 0.65rem;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table.data-table {{
      width: 100%;
      border-collapse: collapse;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.77rem;
      line-height: 1.34;
    }}
    table.data-table th {{
      background: var(--navy);
      color: #FFFFFF;
      font-weight: 600;
      padding: 0.48rem 0.42rem;
      vertical-align: bottom;
      border-bottom: 2px solid var(--navy);
    }}
    table.data-table td {{
      padding: 0.45rem 0.42rem;
      vertical-align: top;
      border-bottom: 1px solid #E5E7EB;
    }}
    table.data-table tbody tr:nth-child(even) {{ background: var(--bg-tint); }}
    table.data-table tbody tr.total-row {{
      background: var(--bg-total);
      font-weight: 700;
      border-top: 1.5px solid var(--navy);
      border-bottom: 2px solid var(--navy);
    }}
    table.data-table .sub {{ color: var(--slate); font-size: 0.72rem; font-weight: 400; }}
    th.left, td.left {{ text-align: left; }}
    th.right, td.right {{ text-align: right; white-space: nowrap; }}
    .table-note {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.78rem;
      line-height: 1.44;
      color: var(--slate);
      margin: 0.6rem 0 0;
    }}
    .figure-block img {{
      display: block;
      width: 100%;
      height: auto;
      border-radius: 3px;
    }}
    .figure-block figcaption {{
      font-size: 0.88rem;
      line-height: 1.48;
      color: #1F2937;
      margin-top: 0.75rem;
    }}
    .references-list {{
      font-size: 0.91rem;
      line-height: 1.5;
      padding-left: 1.65rem;
    }}
    .references-list li {{ margin-bottom: 0.55rem; }}
    footer.page-footer {{
      margin-top: 2.8rem;
      padding-top: 1rem;
      border-top: 1px solid var(--border);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 0.82rem;
      color: var(--slate);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 0.5rem;
    }}
    @media print {{
      body {{ font-size: 10.5pt; }}
      .container {{ max-width: 100%; padding: 0; }}
      .action-bar, nav.toc {{ display: none; }}
      .display-block {{ break-inside: avoid; border: none; padding: 0; }}
    }}
  </style>
</head>
<body>
  <main class="container">
    <div class="doc-badge">Brief Research Report &middot; Preprint</div>
    <h1 class="paper-title">{md_to_html(title_plain)}</h1>

    <div class="action-bar">
      <a class="btn btn-primary" href="manuscript_preprint.pdf" target="_blank" rel="noopener">Download Preprint PDF</a>
      <a class="btn btn-secondary" href="{DOI_URL}" target="_blank" rel="noopener noreferrer">DOI: {DOI}</a>
      <a class="btn btn-secondary" href="{REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub Repository</a>
      <a class="btn btn-secondary" href="{ORCID_URL}" target="_blank" rel="noopener noreferrer">ORCID: {ORCID_ID}</a>
    </div>

    <div class="meta-card">
      {meta_items}
    </div>

    <nav class="toc" aria-label="Article sections">
      <a href="#abstract">Abstract</a>
      <a href="#introduction">Introduction</a>
      <a href="#methods">Methods</a>
      <a href="#results">Results</a>
      <a href="#table-1">Table 1</a>
      <a href="#figure-1">Figure 1</a>
      <a href="#discussion">Discussion</a>
      <a href="#ai-disclosure">AI Disclosure</a>
      <a href="#references">References</a>
    </nav>

    <section class="abstract-box" id="abstract">
      <h2>Abstract</h2>
      {abs_html}
    </section>

    <section id="introduction">
      <h2>Introduction</h2>
      {intro_html}
    </section>

    <section id="methods">
      <h2>Methods</h2>
      {methods_html}
    </section>

    <section id="results">
      <h2>Results</h2>
      {results_html}
    </section>

    <section id="discussion">
      <h2>Discussion</h2>
      {disc_html}
    </section>

    <section id="ai-disclosure">
      <h2>Artificial Intelligence Disclosure</h2>
      {ai_html}
    </section>

    <section id="references">
      <h2>References</h2>
      {refs_html}
    </section>

    <footer class="page-footer">
      <span>Daniel M. Buckland (<a href="{ORCID_URL}" target="_blank" rel="noopener noreferrer">ORCID {ORCID_ID}</a>) &middot; <a href="{DOI_URL}" target="_blank" rel="noopener noreferrer">DOI: {DOI}</a></span>
      <span><a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">Source Code &amp; Data Repository</a> &middot; <a href="manuscript_preprint.pdf">Preprint PDF</a></span>
    </footer>
  </main>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"[SAVED] {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_html()
