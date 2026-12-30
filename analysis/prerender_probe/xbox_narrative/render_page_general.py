"""General Xbox 360 narrative-page renderer (variable paragraphs / lines).

Layout model derived from the official pages:
  * card 588 x 1050 at (0,0) of a 1024x2048 texture
  * text grid: line pitch 42 px, one blank grid row between paragraphs
  * line 0 ink top at y=5; ink left x=6
  * RGB inverted-colour layer: fill 41, outline 206, card 255, outside 0
  * alpha = coverage of fill + 2 px outline
  * on screen: colour = (255 - RGB) blended by alpha over the panel

Official PC pages typeset lines to fit the 588px card, horizontally condensing
long lines while keeping short lines at normal width.  We do the same: a fixed
33px bold font (ink height ~33px, close to the Xbox originals' 31-32px) with
per-line horizontal compression only when a line would exceed the card.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAGE_W, PAGE_H = 1024, 2048
CARD_W, CARD_H = 588, 1050
FILL_RGB = 41
OUTLINE_RGB = 206
BG_RGB = 255
BLOCK_TOP = 5
LINE_PITCH = 42
LEFT_X = 6
MAX_RIGHT = 584  # ink right limit; matches the widest official PC lines
DEFAULT_FONT = "C:/Windows/Fonts/msyhbd.ttc"
FONT_SIZE = 33
DEFAULT_STROKE = 2


def _measure(line: str, font: ImageFont.FreeTypeFont):
    strip = Image.new("L", (PAGE_W + 400, 140), 0)
    ImageDraw.Draw(strip).text((20, 20), line, font=font, fill=255)
    bb = strip.getbbox()
    return (bb[2] - bb[0]) if bb else 0, bb


def render_page_general(
    blocks: list[list[str]],
    font_path: str = DEFAULT_FONT,
    font_size: int = FONT_SIZE,
    stroke_width: int = DEFAULT_STROKE,
    left_x: int = LEFT_X,
    block_top: int = BLOCK_TOP,
    line_pitch: int = LINE_PITCH,
    allowed_right: int = MAX_RIGHT,
):
    """Render variable paragraphs and return (rgba PIL image, report dict)."""
    font = ImageFont.truetype(font_path, font_size)
    fill_mask = Image.new("L", (PAGE_W, PAGE_H), 0)
    out_mask = Image.new("L", (PAGE_W, PAGE_H), 0)
    df = ImageDraw.Draw(fill_mask)
    do = ImageDraw.Draw(out_mask)

    avail = allowed_right - left_x - stroke_width
    positions = []
    row = 0
    scaled = 0
    min_scale = 1.0
    for bi, block in enumerate(blocks):
        for li, line in enumerate(block):
            y_target = block_top + row * line_pitch
            row += 1
            if not line:
                continue
            width, bbox = _measure(line, font)
            if bbox is None or width <= 0:
                continue
            xscale = min(1.0, avail / width)
            min_scale = min(min_scale, xscale)
            if xscale >= 0.999:
                dx = left_x - bbox[0]
                dy = y_target - bbox[1]
                df.text((20 + dx, 20 + dy), line, font=font, fill=255)
                do.text((20 + dx, 20 + dy), line, font=font, fill=255,
                        stroke_width=stroke_width, stroke_fill=255)
                positions.append({"block": bi, "line": li, "text": line,
                                  "ink_top": int(y_target), "ink_left": int(left_x),
                                  "ink_right": int(left_x + width), "ink_height": int(bbox[3] - bbox[1]),
                                  "xscale": 1.0})
            else:
                scaled += 1
                sh = 140
                sF = Image.new("L", (PAGE_W + 400, sh), 0)
                sO = Image.new("L", (PAGE_W + 400, sh), 0)
                ImageDraw.Draw(sF).text((20, 20), line, font=font, fill=255)
                ImageDraw.Draw(sO).text((20, 20), line, font=font, fill=255,
                                        stroke_width=stroke_width, stroke_fill=255)
                nw = max(1, int(round(sF.width * xscale)))
                sF = sF.resize((nw, sh), Image.LANCZOS)
                sO = sO.resize((nw, sh), Image.LANCZOS)
                sx = int(round(left_x - bbox[0] * xscale))
                sy = int(round(y_target - bbox[1]))
                fill_mask.paste(sF, (sx, sy), sF)
                out_mask.paste(sO, (sx, sy), sO)
                positions.append({"block": bi, "line": li, "text": line,
                                  "ink_top": int(y_target), "ink_left": int(left_x),
                                  "ink_right": int(round(left_x + width * xscale)),
                                  "ink_height": int(bbox[3] - bbox[1]),
                                  "xscale": round(xscale, 4)})
        row += 1  # blank grid row between paragraphs

    F = np.asarray(fill_mask, dtype=np.float32) / 255.0
    O = np.asarray(out_mask, dtype=np.float32) / 255.0
    alpha = np.clip(O * 255.0 + 0.5, 0, 255).astype(np.uint8)

    card = np.zeros((PAGE_H, PAGE_W), dtype=bool)
    card[:CARD_H, :CARD_W] = True
    rgb = np.full((PAGE_H, PAGE_W), BG_RGB, dtype=np.float32)
    rgb = rgb * (1.0 - O) + OUTLINE_RGB * O
    rgb = rgb * (1.0 - F) + FILL_RGB * F
    rgb = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    rgb[~card] = 0
    alpha[~card] = 0

    rgba = np.dstack([rgb, rgb, rgb, alpha]).astype(np.uint8)
    report = {
        "font_size": font_size,
        "n_lines": len(positions),
        "n_blocks": len(blocks),
        "n_lines_scaled": scaled,
        "min_xscale": round(min_scale, 4),
        "max_ink_right": max((p["ink_right"] for p in positions), default=0),
        "last_ink_bottom": max((p["ink_top"] + p["ink_height"] for p in positions), default=0),
        "positions": positions,
    }
    return Image.fromarray(rgba, "RGBA"), report


def preview_on_panel(rgba: Image.Image, panel=(100, 100, 96)) -> Image.Image:
    im = rgba.convert("RGBA")
    r, g, b, a = [np.asarray(ch, dtype=np.float32) for ch in im.split()]
    al = a / 255.0
    fg = 255.0 - np.dstack([r, g, b])
    bg = np.array(panel, dtype=np.float32)
    out = bg[None, None, :] * (1.0 - al[..., None]) + fg * al[..., None]
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), "RGB")
