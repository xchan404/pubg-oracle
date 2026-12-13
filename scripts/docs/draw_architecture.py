"""Draw docs/architecture-report.svg: the architecture figure of the technical report, at final size.

    python scripts/docs/draw_architecture.py

The screen diagram (docs/architecture.svg, 1920 x 1080 px) prints at 2-4 pt when set in an A4 column.
This is the same system redrawn for print: 168 mm wide (the full live area), every label 8 pt or
larger, in the report's register (ink, muted, rule hairlines, navy for traffic only). The twelve
numbered flows are the ones README.md -> Architecture explains, so that key still applies.
Every label states a fact from docs/technical-report.md, README.md or docs/aws-evidence/.
The script measures each line with the real font files and stops if any text overflows its box.
"""
import pathlib

import fitz

ROOT = pathlib.Path(__file__).resolve().parents[2]
FONTS = pathlib.Path(__file__).resolve().parent / "fonts"
OUT = ROOT / "docs" / "architecture-report.svg"

INK, MUTED, RULE, NAVY = "#14171C", "#5C6169", "#D8D3C8", "#1F3A5F"
W = 476.2  # pt = 168 mm
SANS = {400: fitz.Font(fontfile=str(FONTS / "IBMPlexSans-400.ttf")),
        600: fitz.Font(fontfile=str(FONTS / "IBMPlexSans-600.ttf"))}
MONO = fitz.Font(fontfile=str(FONTS / "IBMPlexMono-400.ttf"))
BODY, TITLE, LEAD = 8.0, 9.0, 10.0  # pt; LEAD = line step inside a box
PAD = 5.0

out: list[str] = []
overflows: list[str] = []


def width(text: str, size: float = BODY, weight: int = 400, mono: bool = False) -> float:
    return (MONO if mono else SANS[weight]).text_length(text, fontsize=size)


def esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, t, size=BODY, weight=400, colour=INK, mono=False, anchor="start", room=None):
    if room is not None and width(t, size, weight, mono) > room + 0.01:
        overflows.append(f"{t!r}: {width(t, size, weight, mono):.1f} pt > {room:.1f} pt")
    fam = "'IBM Plex Mono', monospace" if mono else "'IBM Plex Sans', sans-serif"
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
               f'fill="{colour}" text-anchor="{anchor}">{esc(t)}</text>')


def frame(x, y, w, h, stroke=RULE, sw=0.75, dash=None, fill="none"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


def box(x, y, w, title, lines, stroke=INK, title_colour=INK):
    """A container or service: title in Plex Sans 600, lines in 8 pt; (text, muted, mono) per line."""
    h = PAD + TITLE + 2 + LEAD * len(lines) + PAD - 2
    frame(x, y, w, h, stroke=stroke, sw=0.75, fill="#FFFFFF")
    text(x + PAD, y + PAD + 7.5, title, TITLE, 600, title_colour, room=w - 2 * PAD)
    for i, line in enumerate(lines):
        t, muted, mono = (line, False, False) if isinstance(line, str) else line
        text(x + PAD, y + PAD + TITLE + 2 + LEAD * (i + 1) - 2.5, t, BODY, 400, MUTED if muted else INK,
             mono=mono, room=w - 2 * PAD)
    return h


def arrow(points, label=None, at=None, dash=False, both=False):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    extra = ' stroke-dasharray="3,2"' if dash else ""
    start = ' marker-start="url(#ah)"' if both else ""
    out.append(f'<path d="{d}" fill="none" stroke="{NAVY}" stroke-width="0.9"{extra}{start} marker-end="url(#ah)"/>')
    if label:
        lx, ly = at
        wl = width(label, BODY, mono=True)
        out.append(f'<rect x="{lx - wl / 2 - 1.5:.1f}" y="{ly - 6.5:.1f}" width="{wl + 3:.1f}" height="9" fill="#FFFFFF"/>')
        text(lx, ly, label, BODY, 500, NAVY, mono=True, anchor="middle")


# ---- columns (pt) -------------------------------------------------------------------------------
LX, LW = 0.0, 100.0                  # internet column
VX, VR = 122.0, 368.0               # VPC frame
RX, RW = 380.0, W - 380.0           # AWS services column
SX, SR = VX + 6, VR - 6             # public subnet
EX, ER = SX + 6, SR - 6             # EC2 instance
CX, CR = EX + 6, ER - 6             # Compose network
AX, AW = CX + 6, 91.0               # container column A
BX = CR - 6 - AW                    # container column B (gutter between A and B carries arrows)
GUT = (AX + AW + BX) / 2

# ---- VPC, subnet, security group, EC2, Compose frames (heights fixed after the containers) --------
ROW1 = 120.0
caddy_h_lines = ["only public entry", ("publishes 80 and 443", False, False), "TLS (Let's Encrypt)",
                 ("403: /internal*,", True, False), ("/user*, /rules*,", True, False), ("/mlops/retrain", True, False)]
mcp_lines = [("Streamable HTTP", False, False), "checks Bearer token", "→ user, read or write",
             "7 tools: 5 read, 2 write", ("no database access", True, False)]
start = len(out)
h1 = max(box(AX, ROW1, AW, "caddy", caddy_h_lines), box(BX, ROW1, AW, "mcp  :8001", mcp_lines))
ROW2 = ROW1 + h1 + 16
bot_lines = ["Telethon: scrapes", "deal channels,", "alerts, pushes deals", ("needs Telegram keys", True, False)]
api_lines = ["FastAPI: /evaluate,", "/market, /deals,", "dashboards, /user/*", ("user id from mcp", True, False)]
h2 = max(box(AX, ROW2, AW, "bot", bot_lines), box(BX, ROW2, AW, "api  :8000", api_lines))
ROW3 = ROW2 + h2 + 16
sch_lines = ["freshness, dataset,", "drift, lifecycle,", "CSV sync to S3"]
db_lines = ["PostgreSQL 16.16", ("no published port", False, False), "reached as db:5432", ("health: pg_isready", True, False)]
h3 = max(box(AX, ROW3, AW, "scheduler", sch_lines), box(BX, ROW3, AW, "db", db_lines))
containers = out[start:]
del out[start:]

C_TOP, C_BOT = ROW1 - 16, ROW3 + h3 + 8
E_TOP, E_BOT = C_TOP - 26, C_BOT + 6
SG_TOP = E_TOP - 32
S_TOP, S_BOT = SG_TOP - 16, E_BOT + 6
V_TOP = S_TOP - 20
P_TOP = S_BOT + 8
P_BOT = P_TOP + 40
V_BOT = P_BOT + 6

frame(VX, V_TOP, VR - VX, V_BOT - V_TOP, stroke=INK, sw=0.9)
text(VX + 8, V_TOP + 13, "VPC 10.0.0.0/16", TITLE, 600)
text(VR - 8, V_TOP + 13, "vpc-07bd230cf1328deca", BODY, 400, MUTED, mono=True, anchor="end")
frame(SX, S_TOP, SR - SX, S_BOT - S_TOP, stroke=MUTED, sw=0.6, dash="4,2")
text(SX + 6, S_TOP + 11, "Public subnet 10.0.1.0/24 · us-east-1a · route to IGW", BODY, 600, room=SR - SX - 12)
frame(EX, SG_TOP, ER - EX, 26, stroke=RULE, sw=0.75)
text(EX + 5, SG_TOP + 10, "Security group: 443 and 80 from anywhere,", BODY, room=ER - EX - 10)
text(EX + 5, SG_TOP + 20, "22 from two /32s only; no rule for 5432", BODY, room=ER - EX - 10)
frame(EX, E_TOP, ER - EX, E_BOT - E_TOP, stroke=INK, sw=0.75)
text(EX + 5, E_TOP + 11, "EC2 t3.micro · Amazon Linux 2023 · 1.5 GiB swap", BODY, 600, room=ER - EX - 10)
text(EX + 5, E_TOP + 21, "i-0a52583fd325b9e87", BODY, 400, MUTED, mono=True)
frame(CX, C_TOP, CR - CX, C_BOT - C_TOP, stroke=MUTED, sw=0.6, dash="2,2")
text(CX + 5, C_TOP + 10, "Docker Compose network (internal)", BODY, 400, MUTED)
out.extend(containers)
frame(SX, P_TOP, SR - SX, P_BOT - P_TOP, stroke=MUTED, sw=0.6, dash="4,2")
text(SX + 6, P_TOP + 11, "Private subnet 10.0.2.0/24 · no IGW route, no NAT", BODY, 600, room=SR - SX - 12)
text(SX + 6, P_TOP + 22, "Nothing runs here. The database is isolated by its", BODY, room=SR - SX - 12)
text(SX + 6, P_TOP + 32, "unpublished port and the security group instead.", BODY, room=SR - SX - 12)

# ---- internet column ------------------------------------------------------------------------------
key_lines = [("number: README step", True, False), ("solid: traffic", True, False),
             ("dashed: batch copy", True, False), ("dashed frame: boundary", True, False)]
box(LX, V_TOP, LW, "How to read", key_lines, stroke=RULE)
text(LX, ROW1 - 6, "INTERNET", BODY, 600, MUTED)
users_h = box(LX, ROW1, LW, "Users (browser)", ["dashboard, /evaluate", ("needs sign-in or a", True, False),
                                                 ("token; anonymous 401", True, False)])
AI_Y = ROW1 + users_h + 10
ai_h = box(LX, AI_Y, LW, "AI clients (MCP)", ["Claude, Codex CLI,", "in-app agent", "Bearer token → /mcp"])
TG_Y = max(AI_Y + ai_h + 10, ROW2 + h2 / 2 - 22)
tg_h = box(LX, TG_Y, LW, "Telegram", ["deal channels,", "bot users"])
BL_Y = TG_Y + tg_h + 10
box(LX, BL_Y, LW, "Blocked (T6)", [("measured, time out:", True, False),
                                               "5432 db, 8000 api,", "8001 mcp; 22 from", "other networks",
                                               ("allowed: api → db:5432,", True, False),
                                               ("443 and 80 to caddy", True, False)], stroke=INK)

# ---- AWS services column --------------------------------------------------------------------------
iam_h = box(RX, E_TOP, RW, "IAM (Learner Lab)", ["LabInstanceProfile →", "LabRole on the instance",
                                                   ("denied: iam:CreateUser", True, False),
                                                   ("no access keys on host", True, False)])
EBS_Y = ROW3 - 40
ebs_h = box(RX, EBS_Y, RW, "EBS 10 GiB gp3", [("/mnt/pubg-data", False, True), "postgres/: db data dir",
                                              ("owner 999, mode 700", True, False), "models/, data/,",
                                              "sessions/, backups/", ("snapshot restore tested", True, False)])
S3_Y = EBS_Y + ebs_h + 10
s3_h = box(RX, S3_Y, RW, "Amazon S3 bucket", ["versioning on, Block", "Public Access on",
                                              ("backups/postgres/", False, True), "models/, exports",
                                              ("media/: presigned only", True, False)])

# ---- the twelve flows -----------------------------------------------------------------------------
IGW_X, IGW_W = VX - 8, 16
users_mid, ai_mid = ROW1 + users_h / 2, AI_Y + ai_h / 2
caddy_mid = ROW1 + 22
frame(IGW_X, users_mid - 9, IGW_W, ai_mid - users_mid + 18, stroke=INK, sw=0.75, fill="#FFFFFF")
for i, ch in enumerate("IGW"):
    text(IGW_X + IGW_W / 2, (users_mid + ai_mid) / 2 - 7 + i * 9, ch, BODY, 600, anchor="middle")
arrow([(LX + LW, users_mid), (IGW_X - 1, users_mid)], "1", (LX + LW + 7, users_mid - 3))
arrow([(LX + LW, ai_mid), (IGW_X - 1, ai_mid)], "2", (LX + LW + 7, ai_mid - 3))
arrow([(IGW_X + IGW_W, caddy_mid), (AX - 1, caddy_mid)], "3", ((IGW_X + IGW_W + AX) / 2, caddy_mid - 3))
arrow([(AX + AW, ROW1 + 22), (BX - 1, ROW1 + 22)], "4", (GUT, ROW1 + 19))
arrow([(BX + AW / 2, ROW1 + h1 - 0), (BX + AW / 2, ROW2 - 1)], "5", (BX + AW / 2 + 8, ROW1 + h1 + 10))
arrow([(AX + AW, ROW1 + h1 - 10), (GUT, ROW1 + h1 - 10), (GUT, ROW2 + 12), (BX - 1, ROW2 + 12)],
      "6", (GUT, ROW1 + h1 + 9))
arrow([(AX + AW, ROW2 + h2 / 2 + 6), (BX - 1, ROW2 + h2 / 2 + 6)], "7", (GUT, ROW2 + h2 / 2 + 3))
tg_mid = TG_Y + tg_h / 2
arrow([(LX + LW, tg_mid), (LX + LW + 14, tg_mid), (LX + LW + 14, ROW2 + 14), (AX - 1, ROW2 + 14)],
      "8", (LX + LW + 7, tg_mid - 3), both=True)
arrow([(BX + AW / 2, ROW2 + h2), (BX + AW / 2, ROW3 - 1)], "9", (BX + AW / 2 + 8, ROW2 + h2 + 10))
arrow([(AX + AW, ROW2 + h2 - 8), (GUT - 3, ROW2 + h2 - 8), (GUT - 3, ROW3 + 12), (BX - 1, ROW3 + 12)])
arrow([(AX + AW, ROW3 + h3 / 2 + 4), (BX - 1, ROW3 + h3 / 2 + 4)], "9", (GUT, ROW3 + h3 / 2 + 1))
db_r = BX + AW
arrow([(db_r, ROW3 + 14), (RX - 1, ROW3 + 14)], "10", ((ER + RX) / 2 + 2, ROW3 + 11))
arrow([(db_r, ROW3 + h3 - 8), (RX - 7, ROW3 + h3 - 8), (RX - 7, S3_Y + 16), (RX - 1, S3_Y + 16)],
      "11", ((ER + RX) / 2 - 4, ROW3 + h3 - 11), dash=True)
arrow([(RX, E_TOP + 18), (ER + 1, E_TOP + 18)], "12", ((ER + RX) / 2, E_TOP + 15))

H = max(V_BOT, BL_Y + 120, S3_Y + s3_h) + 1
if overflows:
    raise SystemExit("text overflows its box:\n  " + "\n  ".join(overflows))
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W / 72 * 25.4:.1f}mm" height="{H / 72 * 25.4:.1f}mm" '
       f'viewBox="0 0 {W:.1f} {H:.1f}" role="img" aria-label="PUBG Oracle architecture on AWS">\n'
       f'<defs><marker id="ah" viewBox="0 0 6 6" refX="5.5" refY="3" markerWidth="5" markerHeight="5" '
       f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0.4 L6 3 L0 5.6 z" fill="{NAVY}"/>'
       f'</marker></defs>\n' + "\n".join(out) + "\n</svg>\n")
OUT.write_text(svg, encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)}: {W / 72 * 25.4:.0f} x {H / 72 * 25.4:.0f} mm")
