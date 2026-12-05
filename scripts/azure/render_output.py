#!/usr/bin/env python3
"""Render a real command transcript as a PNG terminal image (evidence).

Usage:
  python scripts/azure/render_output.py --title "az network nsg rule list" \
      --input docs/azure-evidence/step2/nsg-rules.txt \
      --output docs/azure-evidence/screenshots/step2-nsg-rules.png

The text file is the unmasked source captured from the command; the caller is
responsible for masking secrets in the text before rendering.
"""
import argparse
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (12, 12, 12)
BAR = (32, 32, 32)
FG = (220, 220, 220)
GREEN = (120, 220, 120)
DIM = (150, 150, 150)

FONT_PATH = r"C:\Windows\Fonts\consola.ttf"
BOLD_PATH = r"C:\Windows\Fonts\consolab.ttf"


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--width", type=int, default=120)
    ap.add_argument("--size", type=int, default=15)
    args = ap.parse_args()

    raw = Path(args.input).read_text(encoding="utf-8", errors="replace")
    lines = []
    for line in raw.replace("\t", "    ").splitlines():
        if not line:
            lines.append("")
            continue
        lines.extend(textwrap.wrap(line, width=args.width, replace_whitespace=False) or [""])

    font = load_font(FONT_PATH, args.size)
    bold = load_font(BOLD_PATH, args.size)
    line_h = args.size + 6
    pad = 18
    bar_h = 42
    width = args.width * (args.size * 0.61) + pad * 2
    height = bar_h + pad * 2 + line_h * max(1, len(lines))
    img = Image.new("RGB", (int(width), int(height)), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, bar_h], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([16 + i * 22, 14, 30 + i * 22, 28], fill=c)
    d.text((92, 12), args.title, font=bold, fill=DIM)

    y = bar_h + pad
    for line in lines:
        color = GREEN if line.startswith(("$", "PS>", "azureuser@")) else FG
        d.text((pad, y), line, font=font, fill=color)
        y += line_h

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"wrote {out} ({img.width}x{img.height})")


if __name__ == "__main__":
    main()
