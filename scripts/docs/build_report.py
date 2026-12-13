"""Build docs/technical-report.pdf from docs/technical-report.md.

    python scripts/docs/build_report.py

Needs: markdown, playwright (Chromium) and PyMuPDF; fonts ship in scripts/docs/fonts (SIL OFL).

Artifact: the CSE363 technical report an examiner reads and marks (30-60 min, finds a section, a
claim and its evidence file). Document form, no concept. Same register, families and grid as
build_milestone_b.py, imported from it, so the two PDFs read as one project.

Register, families and grid: see build_milestone_b.py. Differences here:
  floor 8 pt everywhere in print (sources, table code, running heads, cover kicker)
  the markdown's eleven sections are grouped, in their own words, under the brief's six sections
  plus an appendix (GROUPS); a section whose title equals its group's title is not repeated
  evidence labels (measured, estimate, opinion) set as a mono uppercase tag
  clay marks the one open gap: the closing "Gap:" (teardown not tested)
  relative links point at the file on GitHub; the in-document link stays internal
  contents page with page numbers read back from the rendered body
"""
import asyncio
import pathlib
import re
import sys
import tempfile

import fitz
import markdown

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_milestone_b import (  # noqa: E402
    BASE,
    BODY_CSS,
    BODY_W,
    CLAY,
    FONTS,
    INK,
    MARGIN_X,
    MM,
    MUTED,
    NAVY,
    RULE,
    STEP,
    render,
    typeset,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "technical-report.md"
OUT = ROOT / "docs" / "technical-report.pdf"
REPO = "https://github.com/xchan404/pubg-oracle/blob/main/"
FIGURE = ROOT / "docs" / "architecture-report.svg"  # drawn by draw_architecture.py

# (numeral, title, running-head label, source sections in reading order)
GROUPS = [("1", "Introduction", "Introduction", [1]),
          ("2", "Architecture", "Architecture", [2, 3]),
          ("3", "Implementation", "Implementation", [4, 5, 6]),
          ("4", "Research and trade-offs", "Research and trade-offs", [8]),
          ("5", "Verification and recovery", "Verification and recovery", [7]),
          ("6", "Cost, reflection and conclusion", "Cost and reflection", [10, 9]),
          ("A", "Cleanup checklist", "Appendix A", [11])]
FIGURE_TITLE = "One EC2 instance in the public subnet runs every container; only Caddy publishes ports."
TABLE_COLS = {  # mm per column, last column takes the rest
    "r1": [15, 36], "r2": [22, 30, 24], "r3": [7, 24, 36], "r4": [62, 26], "r5": [20, 24, 37]}

# caption (sentence title) and source line per table; both only restate the table and its section
TABLE_CAPS = {
    "r1": ("Six AWS services: what we use of each and why, with its evidence.",
           "evidence files under <code>docs/aws-evidence/</code> and <code>docs/</code>, linked in each row."),
    "r2": ("Four kinds of data: where each lives, why there, and the test that proves it.",
           "tests T3 and T5 and <code>docs/aws-evidence/postgres/</code>, linked in each row."),
    "r3": ("Three engineering decisions, each with the alternatives weighed and the evidence.",
           "<code>docs/decisions/</code> and README, section Engineering decision."),
    "r4": ("Eight cloud tests pass; in T2 the bot is blocked by missing Telegram keys.",
           "<code>docs/evidence/test-matrix.md</code>."),
    "r5": ("About $14.3 a month at 24/7: usage measured, prices read from the AWS pages.",
           "AWS pricing pages linked in each row and AWS CLI output, both of <span class=\"nb\">2026-12-10</span>."),
}

REPORT_CSS = BODY_CSS + f"""
.src, .src code, .cap code, td code {{ font-size: 8pt; }}
.src {{ line-height: 11pt; }}
hr {{ display: none; }}
.nb {{ white-space: nowrap; }}
h3 {{ width: {BODY_W}mm; font: 600 13pt/{STEP}pt 'IBM Plex Sans', sans-serif; margin: {STEP}pt 0 {STEP / 2}pt;
      break-after: avoid; }}
h3 .sn {{ font: 500 10pt/{STEP}pt 'IBM Plex Mono', monospace; color: {MUTED}; margin-right: 3mm; }}
.opener + h3 {{ margin-top: 0; }}
.lead {{ margin-bottom: {STEP}pt; }}
ol {{ width: {BODY_W}mm; margin: 0 0 {STEP / 2}pt; padding: 0; list-style: none; counter-reset: n; }}
ol li {{ counter-increment: n; }}
ol li::before {{ content: counter(n); font: 400 8.5pt/{STEP}pt 'IBM Plex Mono', monospace; color: {MUTED}; }}
.ev {{ font: 500 8pt 'IBM Plex Mono', monospace; text-transform: uppercase; letter-spacing: .06em; font-style: normal;
       border: 0.5pt solid {MUTED}; padding: 0 1.5pt; white-space: nowrap; }}
p code, li code {{ font-size: 9pt; }}
ol li {{ break-inside: avoid; }}
.tbl.keep {{ break-inside: avoid; }}
.tbl .cap {{ margin-top: 0; }}
.gap {{ color: {CLAY}; }}
a {{ text-decoration: underline; text-decoration-color: {RULE}; text-decoration-thickness: 0.75pt;
     text-underline-offset: 2pt; }}
.tbl {{ position: relative; margin: {STEP / 2}pt 0 {STEP}pt; }}
tbody.tail {{ break-inside: avoid; }}
.keep {{ break-inside: avoid; }}
.tbl > .n, .arch .n {{ position: absolute; left: {MARGIN_X}mm; top: 0; white-space: nowrap;
                      font: 500 8pt/11pt 'IBM Plex Mono', monospace; color: {NAVY}; }}
td.fig, td .fig {{ font: 400 8pt/11.5pt 'IBM Plex Mono', monospace; font-variant-numeric: tabular-nums; }}
td.r, th.r {{ text-align: right; }}
tr.total td {{ border-bottom: 0.75pt solid {INK}; }}
figure.arch {{ margin: {STEP / 2}pt 0 {STEP}pt; break-inside: avoid; }}
.arch .head {{ position: relative; min-height: 64pt; }}
.arch .title {{ width: {BODY_W}mm; font: 500 10.5pt/14pt 'IBM Plex Sans', sans-serif; margin: 0; }}
.arch svg {{ display: block; width: 168mm; height: auto; margin-top: 6pt; }}
.arch .side {{ position: absolute; left: {MARGIN_X}mm; top: 0; width: 53.3mm;
              font: 400 8pt/11pt 'IBM Plex Sans', sans-serif; color: {MUTED}; }}
.arch .side .n {{ position: static; display: block; margin-bottom: 4pt; }}
"""


def split_sections(md: str) -> tuple[str, str, dict[int, tuple[str, str]]]:
    head, *parts = re.split(r"^## ", md, flags=re.M)
    blocks = head.split("\n\n")
    meta, intro = blocks[1].strip(), blocks[2].strip()
    sections = {}
    for part in parts:
        first, _, body = part.partition("\n")
        n, title = re.match(r"(\d+)\. (.+)", first).groups()
        sections[int(n)] = (title.strip(), body)
    return meta, intro, sections


def link(m: re.Match) -> str:
    href = m.group(1)
    if href.startswith(("http", "#")):
        return m.group(0)
    path = href[3:] if href.startswith("../") else "docs/" + href
    return f'href="{REPO}{path}"'


NUMBER = re.compile(r"(?<![\w/.$-])(T\d+|\d[\d.,/]*(?: (?:MiB|GiB|MB|GB))?)(?![\w/-])")


def mono_numbers(cell: str) -> str:
    """Every number in a table cell in mono with tabular digits, except inside code, links and spans."""
    parts, depth, out = re.split(r"(<[^>]+>)", cell), 0, []
    for part in parts:
        if part.startswith("<"):
            name = re.match(r"</?(\w+)", part)
            if name and name.group(1) in ("code", "a", "span"):
                depth += -1 if part.startswith("</") else 1
            out.append(part)
        else:
            out.append(part if depth else NUMBER.sub(r'<span class="fig">\1</span>', part))
    return "".join(out)


def tables(html: str) -> str:
    count = 0

    def one(m: re.Match) -> str:
        nonlocal count
        count += 1
        cls = f"r{count}"
        cols = "".join(f'<col style="width:{w}mm">' for w in TABLE_COLS[cls])
        table = m.group(0).replace("<table>", f'<table class="{cls}"><colgroup>{cols}<col></colgroup>', 1)
        title, source = TABLE_CAPS[cls]
        keep = " keep" if cls == "r3" else ""  # three rows: never split
        return (f'<div class="tbl{keep}"><p class="cap"><span class="n">Table {count}</span>{title}</p>{table}'
                f'<p class="src">Source: {source}</p></div>')
    html = re.sub(r"<table>.*?</table>", one, html, flags=re.S)
    html = re.sub(r"<td[^>]*>.*?</td>", lambda m: mono_numbers(m.group(0)), html, flags=re.S)
    # figures in mono with tabular digits: the decision number, dates (tests), money and hours (cost)
    html = re.sub(r'(<table class="r3">.*?</table>)',
                  lambda m: re.sub(r"<td>(\d+)</td>", r'<td class="fig r">\1</td>', m.group(1)), html, flags=re.S)
    html = re.sub(r'(<table class="r4">.*?</table>)',
                  lambda m: re.sub(r"<td>(<span class=\"nb\">[^<]+</span>(?: / <span class=\"nb\">[^<]+</span>)?)</td>",
                                   r'<td class="fig">\1</td>', m.group(1)), html, flags=re.S)

    def cost(m: re.Match) -> str:
        t = re.sub(r"([≈≤<]?\s?\$[\d.]+|\b\d+ h\b|\$0\b)", r'<span class="fig">\1</span>', m.group(1))
        t = re.sub(r"(<tr>\s*<td><strong>Total)", r'<tr class="total">\n<td><strong>Total', t)
        # the total row never stands alone on a page: it travels with the two rows above it
        rows = [r.start() for r in re.finditer(r"<tr", t)]
        t = t[:rows[-3]] + '</tbody><tbody class="tail">' + t[rows[-3]:]
        return re.sub(r"<th>(Monthly)", r'<th class="r">\1', re.sub(
            r"(<tr[^>]*>\s*(?:<td>.*?</td>\s*){3})<td>", r'\1<td class="r">', t, flags=re.S))
    return re.sub(r'(<table class="r5">.*?</table>)', cost, html, flags=re.S)


def subsections(num, title, members, sections):
    """(label, section number); a section titled like its group gets no heading and no label."""
    out, i = [], 0
    for n in members:
        if sections[n][0] == title:
            out.append(("", n))
        else:
            i += 1
            out.append((f"{num}.{i}", n))
    return out


def section_html(meta: str, intro: str, sections: dict[int, tuple[str, str]]) -> str:
    out = []
    for num, title, _, members in GROUPS:
        out.append(f'<div class="opener" id="g{num}"><span class="num">{num}</span><h2>{title}</h2>'
                   f'<div class="rule"></div></div>')
        if num == "1":
            out.append(f'<p class="lead">{markdown.markdown(intro)[3:-4]}</p>')
        for label, n in subsections(num, title, members, sections):
            sub_title, body = sections[n]
            anchor = re.sub(r"[^a-z0-9]+", "-", f"{n}. {sub_title}".lower()).strip("-")
            if label:
                out.append(f'<h3 id="{anchor}"><span class="sn">{label}</span>{sub_title}</h3>')
            else:
                out.append(f'<span id="{anchor}"></span>')
            out.append(markdown.markdown(body, extensions=["tables", "smarty"]))
    html = typeset("\n".join(out))
    html = re.sub(r"(?<![\w-])(\d{4}-\d{2}-\d{2})(?![\w-])", r'<span class="nb">\1</span>', html)
    html = re.sub(r'href="([^"]+)"', link, html)
    # a short file name never breaks at its own hyphen
    html = re.sub(r'<a href="([^"]+)">([^<\s]{1,26})</a>', r'<a class="nb" href="\1">\2</a>', html)
    html = re.sub(r"<em>((?:measured|estimate|opinion|Measured):?)</em>", r'<span class="ev">\1</span>', html)
    html = re.sub(r"\((measured|estimate)\)</th>", r'(<span class="ev">\1</span>)</th>', html)
    html = html.replace("<strong>Gap:</strong>", '<strong class="gap">Gap:</strong>')
    # the screen PNG prints at 2-4 pt; the report sets the print redraw inline, so its text uses the
    # embedded fonts (an SVG inside <img> cannot reach them)
    svg = FIGURE.read_text(encoding="utf-8")
    html = re.sub(r'<p><img alt="Architecture" src="architecture.png" /></p>\s*<p>Source: (.+?)</p>',
                  lambda m: f'<figure class="arch"><div class="head"><p class="title">{FIGURE_TITLE}</p>'
                            f'<div class="side"><span class="n">Figure 1</span>Source: redrawn for print from '
                            f'{m.group(1)}</div></div>{svg}</figure>',
                  html, flags=re.S)
    # a section opener never ends a page: it travels with its first heading and paragraph
    html = re.sub(r'(<div class="opener"[^>]*><span class="num">[^<]*</span><h2>[^<]*</h2><div class="rule"></div>'
                  r'</div>\s*(?:<span id="[^"]*"></span>\s*)?(?:<h3.*?</h3>\s*)?'
                  r'(?:<p[^>]*>.*?</p>|<figure class="arch">.*?</figure>))',
                  r'<div class="keep">\1</div>', html, flags=re.S)
    return tables(html)


def find_headings(doc: fitz.Document, sections: dict[int, tuple[str, str]]) -> list[tuple[str, str, int]]:
    """(kind, text, body page index) for every group and sub-section title, read from the render."""
    wanted = []
    for num, title, _, members in GROUPS:
        wanted.append(("g", f"{num} {title}", title))
        for label, n in subsections(num, title, members, sections):
            if label:
                wanted.append(("s", f"{label} {sections[n][0]}", sections[n][0]))
    found = []
    for kind, text, probe in wanted:
        size = 20 if kind == "g" else 13
        for idx, page in enumerate(doc):
            spans = [s for b in page.get_text("dict")["blocks"] for line in b.get("lines", [])
                     for s in line["spans"] if abs(s["size"] - size) < 0.6]
            hit = [s for s in spans if s["text"].strip() and probe.startswith(s["text"].strip())]
            if hit:
                found.append((kind, text, idx, hit[0]["bbox"][1]))
                break
        else:
            raise SystemExit(f"heading not found in render: {text}")
    return found


def contents_html(entries: list[tuple[str, str, int, float]], first_folio: int) -> str:
    rows = []
    for kind, text, idx, _ in entries:
        num, _, title = text.partition(" ")
        rows.append(f'<div class="{kind}"><span class="k">{num}</span><span class="t">{title}</span>'
                    f'<span class="p">{idx + first_folio}</span></div>')
    css = BASE + f"""
    h1 {{ font: 600 20pt/23pt 'IBM Plex Sans', sans-serif; margin: 0; width: {BODY_W}mm; }}
    .rule {{ width: {BODY_W}mm; border-top: 0.5pt solid {NAVY}; margin: 7.5pt 0 {STEP}pt; }}
    .toc div {{ display: grid; grid-template-columns: 11mm 1fr 12mm; width: {BODY_W}mm; }}
    .g {{ font: 600 10.5pt/{STEP}pt 'IBM Plex Sans', sans-serif; margin-top: {STEP / 2}pt; }}
    .s {{ font: 400 10pt/{STEP}pt 'Literata', serif; }}
    .k, .p {{ font: 500 8.5pt/{STEP}pt 'IBM Plex Mono', monospace; color: {MUTED}; }}
    .g .k {{ color: {NAVY}; }}
    .p {{ text-align: right; }}
    """
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{css}</style></head><body>"
            f"<h1>Contents</h1><div class='rule'></div><div class='toc'>{''.join(rows)}</div></body></html>")


def cover_html(meta: str) -> str:
    iso = re.search(r"\*\*Date:\*\* (\d{4})-(\d{2})-(\d{2})", meta).groups()
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
              "October", "November", "December"]
    date = f"{int(iso[2])} {months[int(iso[1]) - 1]} {iso[0]}"
    repo = re.search(r"\*\*Repository:\*\* `([^`]+)`", meta).group(1)
    region = re.search(r"\*\*Region:\*\* AWS `([^`]+)` \(([^)]+)\)", meta).groups()
    team = [("Mohamed Soliman", "23101462", "Docker and deployment"),
            ("Ahmed Ebrahem", "23102354", "AWS compute and networking"),
            ("Mahmoud Emad", "23101474", "Solution architect and researcher"),
            ("Kareem Mahmoud", "23101440", "Identity and storage"),
            ("Youssef Ahmed Saad", "23101507", "Automation and cost"),
            ("Ahmed Fadlallah", "22101408", "Testing and documentation")]
    people = "".join(f"<div><b>{n}</b><br>{i} · {a}</div>" for n, i, a in team)
    css = BASE + f"""
    .c {{ position: relative; height: 252mm; }}
    .kicker {{ font: 500 8pt/10pt 'IBM Plex Sans', sans-serif; letter-spacing: .06em; text-transform: uppercase;
               color: {MUTED}; padding-top: {4 * STEP}pt; }}
    h1 {{ font: 600 44pt/46pt 'IBM Plex Sans', sans-serif; margin: {STEP}pt 0 6pt; }}
    .sub {{ font: 400 15pt/20pt 'IBM Plex Sans', sans-serif; color: {NAVY}; margin: 0; }}
    .date {{ font: 400 12pt/18pt 'Literata', serif; margin: {2 * STEP}pt 0 0; }}
    .rule {{ width: {BODY_W}mm; border-top: 0.5pt solid {NAVY}; margin: {8 * STEP}pt 0 {STEP}pt; }}
    .team {{ display: grid; grid-template-columns: 1fr 1fr; column-gap: 4mm; row-gap: 9pt; width: {BODY_W}mm;
             font: 400 8.5pt/12pt 'IBM Plex Sans', sans-serif; color: {MUTED}; }}
    .team b {{ font-weight: 600; color: {INK}; }}
    .foot {{ position: absolute; bottom: 0; font: 400 8pt/11pt 'IBM Plex Mono', monospace; color: {MUTED}; }}
    """
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{css}</style></head><body><div class="c">
<div class="kicker">CSE363 Cloud Computing · Final project</div>
<h1>PUBG Oracle</h1><p class="sub">Technical report</p>
<p class="date">{date}</p>
<div class="rule"></div><div class="team">{people}</div>
<div class="foot">github.com/{repo} · AWS {region[0]} ({region[1]})</div>
</div></body></html>"""


def furniture(doc: fitz.Document, entries: list[tuple[str, str, int, float]], body_start: int) -> None:
    """Running head: the group in force at the top of the page (a group opening at the head of the
    page counts), in the margin column; folio at the outer edge; nothing on the cover."""
    plex = str(FONTS / "IBMPlexSans-500.ttf")
    font = fitz.Font(fontfile=plex)
    muted = tuple(int(MUTED[i:i + 2], 16) / 255 for i in (1, 3, 5))
    opens = [(idx, y, text.split(" ")[0]) for kind, text, idx, y in entries if kind == "g"]
    labels = {num: (f"{num}  {head}" if num != "A" else head) for num, _, head, _ in GROUPS}
    y = 12 * MM
    for page_no in range(1, len(doc)):
        page = doc[page_no]
        body_idx = page_no - body_start
        label = "CONTENTS"
        if body_idx >= 0:
            before = [num for idx, top, num in opens if idx < body_idx or (idx == body_idx and top < 40 * MM)]
            label = labels[before[-1]].upper() if before else label
        page.insert_text(((22 + MARGIN_X) * MM, y), label, fontsize=8, fontname="plexm", fontfile=plex, color=muted)
        folio = str(page_no + 1)
        page.insert_text((page.rect.width - 20 * MM - font.text_length(folio, fontsize=8), y), folio,
                         fontsize=8, fontname="plexm", fontfile=plex, color=muted)


def in_document_links(doc: fitz.Document, entries: list[tuple[str, str, int, float]],
                      sections: dict[int, tuple[str, str]], body_start: int) -> None:
    """Chromium's #anchor links do not survive the merge, so each one is linked again to its heading."""
    md = SRC.read_text(encoding="utf-8")
    for text, n in re.findall(r"\[([^\]]+)\]\(#(\d+)-[^)]*\)", md):
        title = sections[int(n)][0]
        target = next(idx for _, t, idx, _ in entries if t.endswith(title))
        pages = [(p, doc[p].search_for(text)) for p in range(body_start, len(doc))]
        pages = [(p, rects) for p, rects in pages if rects]
        if len(pages) != 1:
            raise SystemExit(f"in-document link text not found on exactly one page: {text}")
        page, rects = pages[0]
        for rect in rects:  # one rectangle per line when the link text wraps
            doc[page].insert_link({"kind": fitz.LINK_GOTO, "from": rect, "page": target + body_start,
                                   "to": fitz.Point(0, 0)})


def floor(html: str) -> str:
    """Chromium stores 8pt (10.667 px) as 7.99 pt; 10.67 px keeps the measured floor at 8 pt or above."""
    html = re.sub(r"(?<![\d.])8pt", "10.67px", html)
    return html.replace('font-size="8.0"', 'font-size="8.01"')


def main() -> None:
    meta, intro, sections = split_sections(SRC.read_text(encoding="utf-8"))
    body = (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{REPORT_CSS}</style></head>"
            f"<body>{section_html(meta, intro, sections)}</body></html>")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        asyncio.run(render(floor(cover_html(meta)), tmp / "cover.pdf"))
        asyncio.run(render(floor(body), tmp / "body.pdf"))
        with fitz.open(tmp / "body.pdf") as b:
            entries = find_headings(b, sections)
            body_pages = len(b)
        toc = body_pages + 1 > 6
        body_start = 2 if toc else 1
        if toc:
            asyncio.run(render(floor(contents_html(entries, body_start + 1)), tmp / "toc.pdf"))
        doc = fitz.open(tmp / "cover.pdf")
        if toc:
            with fitz.open(tmp / "toc.pdf") as t:
                doc.insert_pdf(t)
        with fitz.open(tmp / "body.pdf") as b:
            doc.insert_pdf(b)
        if toc:
            # one page number per entry, right-aligned at the end of the measure: link the whole row
            folios = sorted((w for w in doc[1].get_text("words") if w[0] > (22 + BODY_W - 15) * MM
                             and w[2] < (22 + BODY_W + 1) * MM), key=lambda w: w[1])
            for (_, _, idx, _), w in zip(entries, folios, strict=True):
                rect = fitz.Rect(22 * MM, w[1] - 2, (22 + BODY_W) * MM, w[3] + 2)
                doc[1].insert_link({"kind": fitz.LINK_GOTO, "from": rect, "page": idx + body_start,
                                    "to": fitz.Point(0, 0)})
        in_document_links(doc, entries, sections, body_start)
        furniture(doc, entries, body_start)
        doc.set_metadata({"title": "PUBG Oracle — Technical report", "subject": "CSE363 Cloud Computing"})
        doc.save(OUT)
        pages = len(doc)
        doc.close()
    print(f"built {OUT.relative_to(ROOT)}: {pages} pages")


if __name__ == "__main__":
    main()
