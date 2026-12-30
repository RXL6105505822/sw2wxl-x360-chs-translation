"""Render a Simplified-Chinese chapter narrative page in the Xbox 360 layout.

Reference (decoded XB 2941 k2, Japanese original):
  * texture 1024x2048, white card x=0..587, y=0..1049 (588x1050)
  * 5 paragraphs x 3 lines, line pitch 42 px, block pitch 168 px
  * glyph fill ink height ~31 px, ink top of line 1 at y=5, ink left ~x=6
  * RGB = inverted colour layer: glyph fill 41, stroke 206, card 255, outside 0
  * A   = coverage of glyph fill + ~2 px stroke
  * on screen: colour = (255 - RGB) blended by A over the dark panel

The same design is used by the PC official Traditional-Chinese page
(IM00_00 k2): fill 41 / outline ~206 / card 255 / outside 0.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAGE_W, PAGE_H = 1024, 2048
CARD_W, CARD_H = 588, 1050
FILL_RGB = 41
OUTLINE_RGB = 206
BG_RGB = 255
BLOCK_TOP = 5
LINE_PITCH = 42
BLOCK_PITCH = 168
LEFT_X = 6
DEFAULT_FONT = "C:/Windows/Fonts/msyhbd.ttc"
DEFAULT_SIZE = 33
DEFAULT_STROKE = 2


def render_page(
    blocks: list[list[str]],
    font_path: str = DEFAULT_FONT,
    font_size: int = DEFAULT_SIZE,
    stroke_width: int = DEFAULT_STROKE,
    left_x: int = LEFT_X,
    block_top: int = BLOCK_TOP,
    line_pitch: int = LINE_PITCH,
    block_pitch: int = BLOCK_PITCH,
    fill_rgb: int = FILL_RGB,
    outline_rgb: int = OUTLINE_RGB,
):
    font = ImageFont.truetype(font_path, font_size)
    fill_mask = Image.new("L", (PAGE_W, PAGE_H), 0)
    out_mask = Image.new("L", (PAGE_W, PAGE_H), 0)
    df = ImageDraw.Draw(fill_mask)
    do = ImageDraw.Draw(out_mask)

    positions = []
    for bi, block in enumerate(blocks):
        for li, line in enumerate(block):
            y_target = block_top + bi * block_pitch + li * line_pitch
            strip = Image.new("L", (PAGE_W, 140), 0)
            ds = ImageDraw.Draw(strip)
            ds.text((20, 20), line, font=font, fill=255)
            bbox = strip.getbbox()
            if bbox is None:
                continue
            dx = left_x - bbox[0]
            dy = y_target - bbox[1]
            df.text((20 + dx, 20 + dy), line, font=font, fill=255)
            do.text(
                (20 + dx, 20 + dy),
                line,
                font=font,
                fill=255,
                stroke_width=stroke_width,
                stroke_fill=255,
            )
            positions.append(
                {
                    "block": bi,
                    "line": li,
                    "text": line,
                    "ink_top": int(bbox[1] + dy),
                    "ink_left": int(bbox[0] + dx),
                    "ink_right": int(bbox[2] + dx),
                    "ink_height": int(bbox[3] - bbox[1]),
                }
            )

    F = np.asarray(fill_mask, dtype=np.float32) / 255.0
    O = np.asarray(out_mask, dtype=np.float32) / 255.0
    alpha = np.clip(O * 255.0 + 0.5, 0, 255).astype(np.uint8)

    card = np.zeros((PAGE_H, PAGE_W), dtype=bool)
    card[:CARD_H, :CARD_W] = True
    rgb = np.full((PAGE_H, PAGE_W), BG_RGB, dtype=np.float32)
    rgb = rgb * (1.0 - O) + outline_rgb * O
    rgb = rgb * (1.0 - F) + fill_rgb * F
    rgb = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    rgb[~card] = 0
    alpha[~card] = 0

    rgba = np.dstack([rgb, rgb, rgb, alpha]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA"), positions


def preview_on_panel(rgba: Image.Image, panel=(100, 100, 96)) -> Image.Image:
    """Approximate the in-game composite: (255-RGB)*A over the dark panel."""
    im = rgba.convert("RGBA")
    r, g, b, a = [np.asarray(ch, dtype=np.float32) for ch in im.split()]
    al = a / 255.0
    fg = 255.0 - np.dstack([r, g, b])
    bg = np.array(panel, dtype=np.float32)
    out = bg[None, None, :] * (1.0 - al[..., None]) + fg * al[..., None]
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), "RGB")


def main():
    base = Path(__file__).resolve().parent
    data = json.loads((base / "stage_2941_text.json").read_text(encoding="utf-8"))
    blocks = data["blocks"]
    outdir = base / "render"
    outdir.mkdir(exist_ok=True)
    rgba, positions = render_page(blocks)
    rgba.save(outdir / "page_2941_cn_rgba.png")
    prev = preview_on_panel(rgba)
    prev.crop((0, 0, 620, 1080)).save(outdir / "page_2941_cn_onpanel_crop.png")
    # texture-space RGB / alpha channels for inspection
    rgba.convert("RGB").crop((0, 0, 620, 1080)).save(outdir / "page_2941_cn_rgb_crop.png")
    rgba.split()[3].crop((0, 0, 620, 1080)).save(outdir / "page_2941_cn_alpha_crop.png")
    report = {
        "positions": positions,
        "card": [CARD_W, CARD_H],
        "font": DEFAULT_FONT,
        "font_size": DEFAULT_SIZE,
        "stroke_width": DEFAULT_STROKE,
        "max_ink_right": max(p["ink_right"] for p in positions),
        "min_ink_left": min(p["ink_left"] for p in positions),
        "last_ink_bottom": max(p["ink_top"] + p["ink_height"] for p in positions),
    }
    (outdir / "render_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "positions"}, ensure_ascii=False))
    for p in positions:
        print(f"  b{p['block']+1}l{p['line']+1} top={p['ink_top']:4d} x={p['ink_left']:3d}..{p['ink_right']:3d} h={p['ink_height']:2d} {p['text']}")


if __name__ == "__main__":
    main()
