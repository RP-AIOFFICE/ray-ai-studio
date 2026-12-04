#!/usr/bin/env python3
"""Prepare the course + OG images for the dashboard.

Character avatars are NOT built here: the six team portraits are the Settok
profile avatars, produced by `tools/build_settok_avatars.py`.

Source art lives in assets/img/raw (not committed).
Run from the repository root:

    python3 tools/prepare_images.py
"""

import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "assets" / "img" / "raw"
OUT = ROOT / "assets" / "img"

FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"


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
    course = build_course()
    build_og(course)
    print("wrote assets/img/course.webp, assets/img/og.jpg")
    print("character avatars: run tools/build_settok_avatars.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
