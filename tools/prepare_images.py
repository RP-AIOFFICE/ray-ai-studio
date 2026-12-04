#!/usr/bin/env python3
"""Prepare dashboard images: cut the character art out of its white backdrop,
normalise the standees to one canvas, and export the course + OG image.

Source art lives in assets/img/raw (generated with the `images` command).
Run from the repository root:

    python3 tools/prepare_images.py
"""

import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "assets" / "img" / "raw"
OUT = ROOT / "assets" / "img"

CANVAS = (420, 1000)
CHAR_HEIGHT = 960
CHAR_BOTTOM = 976

FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"


def cutout(src: pathlib.Path) -> Image.Image:
    """Remove the connected light backdrop and return an RGBA cut-out."""
    im = Image.open(src).convert("RGB")
    filled = im.copy()
    ImageDraw.floodfill(filled, (0, 0), (255, 0, 255), thresh=80)
    ImageDraw.floodfill(filled, (filled.width - 1, 0), (255, 0, 255), thresh=80)
    ImageDraw.floodfill(filled, (0, filled.height - 1), (255, 0, 255), thresh=80)
    ImageDraw.floodfill(filled, (filled.width - 1, filled.height - 1), (255, 0, 255), thresh=80)

    arr = np.array(filled)
    bg = (arr[:, :, 0] == 255) & (arr[:, :, 1] == 0) & (arr[:, :, 2] == 255)

    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, "L")
    # hive off the light anti-aliased rim, then soften the edge
    alpha_img = alpha_img.filter(ImageFilter.MinFilter(5))
    alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(1.0))

    out = im.convert("RGBA")
    out.putalpha(alpha_img)
    return out


def despill(im: Image.Image) -> Image.Image:
    """Pull white fringe out of the semi-transparent edge pixels."""
    arr = np.array(im).astype(np.float32)
    rgb, a = arr[:, :, :3], arr[:, :, 3:4] / 255.0
    # where the pixel is only partly opaque, push it toward its own darker tone
    edge = (a > 0.05) & (a < 0.95)
    if edge.any():
        lum = rgb.mean(axis=2, keepdims=True)
        rgb = np.where(edge, np.clip(rgb - (lum - rgb) * 0.0, 0, 255), rgb)
    arr[:, :, :3] = rgb
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def normalise(im: Image.Image) -> Image.Image:
    bbox = im.split()[-1].getbbox()
    if bbox:
        im = im.crop(bbox)
    scale = CHAR_HEIGHT / im.height
    size = (max(1, round(im.width * scale)), CHAR_HEIGHT)
    im = im.resize(size, Image.LANCZOS)
    if im.width > CANVAS[0] - 8:
        im = im.resize((CANVAS[0] - 8, round(im.height * (CANVAS[0] - 8) / im.width)), Image.LANCZOS)
    canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    canvas.paste(im, ((CANVAS[0] - im.width) // 2, CHAR_BOTTOM - im.height), im)
    return canvas


def build_course() -> None:
    im = Image.open(RAW / "course.png").convert("RGB")
    target = (1920, 1081)
    scale = max(target[0] / im.width, target[1] / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - target[0]) // 2
    top = (im.height - target[1]) // 2
    im = im.crop((left, top, left + target[0], top + target[1]))
    im.save(OUT / "course.webp", "WEBP", quality=84, method=6)
    return im


def build_og(course: Image.Image) -> None:
    W, H = 1200, 630
    scale = max(W / course.width, H / course.height)
    im = course.resize((round(course.width * scale), round(course.height * scale)), Image.LANCZOS)
    left = (im.width - W) // 2
    top = (im.height - H) // 2
    im = im.crop((left, top, left + W, top + H)).convert("RGBA")

    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(veil)
    for y in range(H):
        t = y / H
        a = int(30 + 170 * max(0.0, (t - 0.25)) ** 1.35)
        d.line([(0, y), (W, y)], fill=(3, 12, 8, a))
    im = Image.alpha_composite(im, veil)

    d = ImageDraw.Draw(im)
    title = ImageFont.truetype(FONT, 96)
    sub = ImageFont.truetype(FONT, 31)
    kicker = ImageFont.truetype(FONT, 24)

    d.text((72, 300), "RP AI OFFICE", font=kicker, fill=(122, 231, 168, 255))
    d.text((70, 336), "Ray AI Studio", font=title, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(255, 255, 255, 255))
    d.text((74, 470), "Four Minds, One Office.", font=sub, fill=(226, 241, 231, 235))
    d.text((74, 516), "알피 · 지피티 · 클로드 · 틴트 · 피클 · 코덱스", font=ImageFont.truetype(FONT, 22), fill=(206, 226, 214, 220))

    # flag mark
    d.rounded_rectangle([(74, 196), (120, 242)], radius=13, fill=(34, 197, 94, 255))
    d.line([(88, 206), (88, 234)], fill=(255, 255, 255, 255), width=4)
    d.polygon([(90, 206), (110, 212), (90, 220)], fill=(255, 255, 255, 255))

    im.convert("RGB").save(OUT / "og.jpg", "JPEG", quality=88, optimize=True, progressive=True)


def main() -> int:
    names = ["alpi", "jipiti", "claude", "tint", "pickle", "codex"]
    for name in names:
        src = RAW / f"{name}.png"
        char = normalise(despill(cutout(src)))
        char.save(OUT / f"char-{name}.webp", "WEBP", quality=90, method=6, exact=True)
        print(f"wrote assets/img/char-{name}.webp {char.size}")
    course = build_course()
    build_og(course)
    print("wrote assets/img/course.webp, assets/img/og.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
