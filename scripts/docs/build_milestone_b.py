"""Build docs/MILESTONE_B_CHECKPOINT.pdf from docs/MILESTONE_B_CHECKPOINT.md.

    python scripts/docs/build_milestone_b.py

Needs: markdown, playwright (Chromium) and PyMuPDF; fonts ship in scripts/docs/fonts (SIL OFL).

Artifact: a 5-section checkpoint an examiner checks item by item against the brief (10-15 min read,
must find each item's status and evidence path). Document form, no concept: it is read for compliance.

Register
  paper  #FFFFFF  submitted and printed as is
  ink    #14171C  text, table header rule
  muted  #5C6169  captions, sources, running heads, cover footer
  rule   #D8D3C8  table hairlines (never text)
  structure  #1F3A5F navy  section numerals, the rule under a title, table/exhibit numbers, cover subtitle
  signal     #8A4B2A clay  the one open gap: "Partly" in Table 1 (always with the word)
Families (three roles)
  display + label  IBM Plex Sans 400/500/600
  reading          Literata 400, 400 italic, 600
  code / ids       IBM Plex Mono 400/500
Grid (A4 210 x 297 mm)
  margins head 22, foot 22, inner 22, outer 20 -> live 168 x 253 mm; 12 columns of 10.33 mm, gutter 4 mm
  body 110.7 mm (8 columns), margin column 53.3 mm at 114.7 mm from the live edge
  baseline 15.5 pt; body 10.5/15.5 (~62 characters); every vertical gap is a whole number of steps
  tables and exhibits sit in the body measure; numbers, numerals and running heads in the margin column
"""
import asyncio
import pathlib
import re
import tempfile

import fitz
import markdown
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "MILESTONE_B_CHECKPOINT.md"
OUT = ROOT / "docs" / "MILESTONE_B_CHECKPOINT.pdf"
FONTS = pathlib.Path(__file__).resolve().parent / "fonts"

INK, MUTED, RULE, NAVY, CLAY = "#14171C", "#5C6169", "#D8D3C8", "#1F3A5F", "#8A4B2A"
STEP = 15.5  # pt
MM = 72 / 25.4
BODY_W, MARGIN_X = 110.7, 114.7  # mm, from the left edge of the live area

FACES = [("IBM Plex Sans", 400, "normal", "IBMPlexSans-400.ttf"), ("IBM Plex Sans", 500, "normal", "IBMPlexSans-500.ttf"),
         ("IBM Plex Sans", 600, "normal", "IBMPlexSans-600.ttf"), ("Literata", 400, "normal", "Literata-400.ttf"),
         ("Literata", 400, "italic", "Literata-400i.ttf"), ("Literata", 600, "normal", "Literata-600.ttf"),
         ("IBM Plex Mono", 400, "normal", "IBMPlexMono-400.ttf"), ("IBM Plex Mono", 500, "normal", "IBMPlexMono-500.ttf")]
# The Latin files lack U+2192, U+2248 and U+2264; the -symbols files are subsets of the same families
# that carry only those glyphs, so no glyph falls back to another family.
SYMBOLS = "U+2192, U+2248, U+2264"
FONT_CSS = "\n".join(
    f"@font-face {{ font-family: '{f}'; font-weight: {w}; font-style: {s}; font-display: block;"
    f" src: url('{(FONTS / n).as_uri()}') format('truetype'); }}\n"
    f"@font-face {{ font-family: '{f}'; font-weight: {w}; font-style: {s}; font-display: block;"
    f" src: url('{(FONTS / n.replace('.ttf', '-symbols.ttf')).as_uri()}') format('truetype');"
    f" unicode-range: {SYMBOLS}; }}" for f, w, s, n in FACES)

BASE = FONT_CSS + f"""
@page {{ size: A4; margin: 22mm 20mm 22mm 22mm; }}
html {{ font: 400 10.5pt/{STEP}pt 'Literata', serif; color: {INK}; background: #FFFFFF; }}
body {{ margin: 0; }}
"""

BODY_CSS = BASE + f"""
p, ul {{ width: {BODY_W}mm; margin: 0 0 {STEP / 2}pt; text-align: left; hyphens: manual; orphans: 3; widows: 3; }}
p > strong:first-child {{ font: 600 10.5pt/14pt 'IBM Plex Sans', sans-serif; }}
strong {{ font-weight: 600; }}
code {{ font: 400 8pt 'IBM Plex Mono', monospace; }}
code .tok {{ white-space: nowrap; }}
ul {{ list-style: none; padding: 0; }}
li {{ position: relative; padding-left: 5mm; margin-bottom: 3pt; }}
li::before {{ content: '–'; position: absolute; left: 0; color: {MUTED}; }}

.intro {{ margin-bottom: {STEP}pt; }}
.opener {{ position: relative; width: 168mm; margin: {2 * STEP}pt 0 {STEP}pt; break-inside: avoid; break-after: avoid; }}
.opener .num {{ position: absolute; left: {MARGIN_X}mm; top: 0; font: 500 28pt/23pt 'IBM Plex Sans', sans-serif; color: {NAVY}; }}
.opener h2 {{ width: {BODY_W}mm; margin: 0; font: 600 20pt/23pt 'IBM Plex Sans', sans-serif; }}
.opener .rule {{ width: {BODY_W}mm; border-top: 0.5pt solid {NAVY}; margin-top: 7.5pt; }}
.standfirst {{ font-size: 12.5pt; line-height: 18pt; margin-bottom: {STEP}pt; break-after: avoid; }}

.cap {{ position: relative; font: 400 8pt/11pt 'IBM Plex Sans', sans-serif; margin: {STEP}pt 0 4pt; break-after: avoid; }}
.cap .n {{ position: absolute; left: {MARGIN_X}mm; top: 0; white-space: nowrap; font: 500 8pt/11pt 'IBM Plex Mono', monospace; color: {NAVY}; }}
.cap code {{ font-size: 7.5pt; }}
.src {{ font: 400 7.5pt/10pt 'IBM Plex Sans', sans-serif; color: {MUTED}; margin: 4pt 0 {STEP}pt; }}
.src code {{ font-size: 7.5pt; }}

table {{ width: {BODY_W}mm; border-collapse: collapse; font: 400 8.5pt/11.5pt 'IBM Plex Sans', sans-serif; margin: 0; }}
thead {{ display: table-header-group; }}
th {{ text-align: left; font-weight: 600; border-bottom: 0.75pt solid {INK}; padding: 0 4pt 3pt; vertical-align: bottom; }}
td {{ border-bottom: 0.5pt solid {RULE}; padding: 2pt 4pt; vertical-align: top; }}
th:first-child, td:first-child {{ padding-left: 0; }}
th:last-child, td:last-child {{ padding-right: 0; }}
td.num, th.num {{ text-align: right; font: 400 8pt/11.5pt 'IBM Plex Mono', monospace; font-variant-numeric: tabular-nums; }}
table {{ table-layout: fixed; }}
th, td {{ box-sizing: border-box; }}
tr {{ break-inside: avoid; }}
td code {{ font-size: 7.5pt; }}
td .what {{ display: block; color: {MUTED}; }}
table.t1 th:nth-child(1) {{ width: 46mm; }} table.t1 th:nth-child(3) {{ width: 16mm; }}
table.t2 th:nth-child(1) {{ width: 33mm; }} table.t2 th:nth-child(2) {{ width: 36mm; }} table.t2 th:nth-child(3) {{ width: 18mm; }}
table.t3 th:nth-child(2), table.t3 th:nth-child(3) {{ width: 24mm; }}
table.t4 th:nth-child(1) {{ width: 29mm; }} table.t4 th:nth-child(2) {{ width: 41mm; }}
table.t5 th:nth-child(1) {{ width: 8mm; }} table.t5 th:nth-child(5) {{ width: 22mm; }} table.t5 th:nth-child(6) {{ width: 13mm; }}
table.t1 th:nth-child(3), table.t5 th:nth-child(1), table.t5 th:nth-child(5) {{ text-align: right; }}
table.t6 th:nth-child(1) {{ width: 28mm; }} table.t6 th:nth-child(3) {{ width: 40mm; }}
.warn {{ color: {CLAY}; font-weight: 500; }}

pre {{ width: {BODY_W}mm; box-sizing: border-box; margin: 0; padding: 4pt 0 4pt 4mm; border-left: 0.75pt solid {RULE};
       font: 400 8pt/11pt 'IBM Plex Mono', monospace; white-space: pre; break-inside: avoid; }}
pre code {{ font: inherit; white-space: pre; }}
a {{ color: inherit; text-decoration: none; }}
"""


def typeset(html: str) -> str:
    """Dates never break; inline code breaks only at spaces and after "/"."""
    months = "January|February|March|April|May|June|July|August|September|October|November|December|Jan|Aug|Nov|Dec"
    # dates never break: "13 December 2026", "4 Dec", "Dec 2026"
    html = re.sub(rf"(\d{{1,2}}) ({months})\b", "\\1\u00a0\\2", html)
    html = re.sub(rf"\b({months}) (\d{{4}})", "\\1\u00a0\\2", html)

    def tokens(m):  # inline code breaks only at spaces and after "/", never at a hyphen
        parts = re.split(r"(\s+)", m.group(1))
        out = []
        for part in parts:
            if part.isspace() or not part:
                out.append(part)
            else:
                segs = re.split(r"(?<=/)", part)
                out.append("<wbr>".join(f'<span class="tok">{x}</span>' for x in segs if x))
        return "<code>" + "".join(out) + "</code>"
    return re.sub(r"(?<!<pre>)<code>([^<]*)</code>", tokens, html)


def body_html(md_body: str) -> tuple[str, list[str]]:
    html = typeset(markdown.markdown(md_body, extensions=["tables", "fenced_code", "smarty"]))
    html = re.sub(r"<td>(\d+)</td>", r'<td class="num">\1</td>', html)
    titles = re.findall(r"<h2>\d+\. (.+?)</h2>", html)
    html = re.sub(r"<h2>(\d+)\. (.+?)</h2>\s*<p>(.+?)</p>",
                  r'<div class="opener"><span class="num">\1</span><h2>\2</h2><div class="rule"></div></div>'
                  r'<p class="standfirst">\3</p>', html, flags=re.S)
    html = re.sub(r"<p><strong>((?:Table|Exhibit) \d+)\.</strong> (.+?)</p>",
                  r'<p class="cap"><span class="n">\1</span>\2</p>', html)
    html = re.sub(r'(<p class="cap"><span class="n">Table (\d+)</span>.*?</p>\s*)<table>', r'\1<table class="t\2">', html, flags=re.S)
    html = re.sub(r"<p>Source: (.+?)</p>", r'<p class="src">Source: \1</p>', html)
    html = re.sub(r"<td>(<code>[^<]+</code>)<br />(.+?)</td>", r'<td>\1<span class="what">\2</span></td>', html)
    html = html.replace("<td>Partly:", '<td><span class="warn">Partly:</span>')
    html = html.replace("<p>This checkpoint answers", '<p class="intro">This checkpoint answers', 1)
    return html, [re.sub(r"<[^>]+>", "", t) for t in titles]


def cover_html(meta: str) -> str:
    commit = re.search(r"commit `([0-9a-f]+)`", meta).group(1)
    prepared = re.search(r"prepared ([^·]+?) ·", meta).group(1).strip()
    due = re.search(r"due ([^.]+\d{2}:\d{2})", meta).group(1)
    team = [("Mohamed Soliman", "23101462", "Docker and deployment"),
            ("Ahmed Ebrahem", "23102354", "AWS compute and networking"),
            ("Mahmoud Emad", "23101474", "Solution architect and researcher"),
            ("Kareem Mahmoud", "23101440", "Identity and storage"),
            ("Youssef Ahmed Saad", "23101507", "Automation and cost"),
            ("Ahmed Fadlallah", "22101408", "Testing and documentation")]
    people = "".join(f"<div><b>{n}</b><br>{i} · {a}</div>" for n, i, a in team)
    css = BASE + f"""
    .c {{ position: relative; height: 252mm; }}
    .kicker {{ font: 500 7.5pt/9pt 'IBM Plex Sans', sans-serif; letter-spacing: .06em; text-transform: uppercase;
               color: {MUTED}; padding-top: {4 * STEP}pt; }}
    h1 {{ font: 600 44pt/46pt 'IBM Plex Sans', sans-serif; margin: {STEP}pt 0 6pt; }}
    .sub {{ font: 400 15pt/20pt 'IBM Plex Sans', sans-serif; color: {NAVY}; margin: 0; }}
    .pull {{ font: 500 64pt/66pt 'IBM Plex Mono', monospace; margin: {6 * STEP}pt 0 {STEP / 2}pt; }}
    .ctx {{ font: 400 12pt/18pt 'Literata', serif; width: {BODY_W}mm; margin: 0; }}
    .rule {{ width: {BODY_W}mm; border-top: 0.5pt solid {NAVY}; margin: {3 * STEP}pt 0 {STEP}pt; }}
    .team {{ display: grid; grid-template-columns: 1fr 1fr; column-gap: 4mm; row-gap: 9pt; width: {BODY_W}mm;
             font: 400 8.5pt/12pt 'IBM Plex Sans', sans-serif; color: {MUTED}; }}
    .team b {{ font-weight: 600; color: {INK}; }}
    .foot {{ position: absolute; bottom: 0; font: 400 8pt/11pt 'IBM Plex Mono', monospace; color: {MUTED}; }}
    """
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{css}</style></head><body><div class="c">
<div class="kicker">CSE363 Cloud Computing · Milestone B · due {due}</div>
<h1>PUBG Oracle</h1><p class="sub">Technical checkpoint</p>
<div class="pull">4/5</div>
<p class="ctx">Milestone B items fully evidenced. The fifth, EC2 and VPC setup, has CLI evidence but no console
screenshots yet.</p>
<div class="rule"></div><div class="team">{people}</div>
<div class="foot">github.com/xchan404/pubg-oracle · main @ {commit} · prepared {prepared}</div>
</div></body></html>"""


async def render(html: str, pdf: pathlib.Path) -> None:
    page_file = pdf.with_suffix(".html")
    page_file.write_text(html, encoding="utf-8")
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(page_file.as_uri(), wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        await page.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True)
        await browser.close()


HEADS = ["Local multi-container system", "Dockerfile and Compose", "EC2 and VPC setup", "Vertical slice",
         "Restrictions and risks"]


def running_heads(doc: fitz.Document, titles: list[str]) -> None:
    """Section title in the margin column and folio at the outer edge, on body pages only."""
    plex = str(FONTS / "IBMPlexSans-500.ttf")
    font = fitz.Font(fontfile=plex)
    muted = tuple(int(MUTED[i:i + 2], 16) / 255 for i in (1, 3, 5))
    current = None
    for idx in range(1, len(doc)):
        page = doc[idx]
        y = 22 * MM - 10 * MM
        at_top = current
        for t in titles:
            hits = page.search_for(t.split(":")[0][:40])
            if hits:
                if hits[0].y0 < 40 * MM:
                    at_top = t
                current = t
        if at_top:
            n = titles.index(at_top)
            label = f"{n + 1}  {HEADS[n]}".upper()
            page.insert_text(((22 + MARGIN_X) * MM, y), label, fontsize=7.5, fontname="plexm", fontfile=plex,
                             color=muted)
        folio = str(idx + 1)
        page.insert_text((page.rect.width - 20 * MM - font.text_length(folio, fontsize=7.5), y), folio,
                         fontsize=7.5, fontname="plexm", fontfile=plex, color=muted)


def main() -> None:
    md = SRC.read_text(encoding="utf-8")
    meta = md.split("\n\n")[1].strip()
    html, titles = body_html(md.split("\n\n", 2)[2])
    body = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{BODY_CSS}</style></head><body>{html}</body></html>"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        asyncio.run(render(cover_html(meta), tmp / "cover.pdf"))
        asyncio.run(render(body, tmp / "body.pdf"))
        doc = fitz.open(tmp / "cover.pdf")
        with fitz.open(tmp / "body.pdf") as b:
            doc.insert_pdf(b)
        running_heads(doc, titles)
        doc.set_metadata({"title": "PUBG Oracle — Milestone B technical checkpoint", "subject": "CSE363 Cloud Computing"})
        doc.save(OUT)
        pages = len(doc)
        doc.close()
    print(f"built {OUT.relative_to(ROOT)}: {pages} pages")


if __name__ == "__main__":
    main()
