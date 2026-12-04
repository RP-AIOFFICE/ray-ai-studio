#!/usr/bin/env python3
"""Build the six Settok profile-avatar badges used by the dashboard.

The SVG bodies below are copied verbatim from the Settok chat app
(https://chat.gonipro.app/): `Xn.human`, `Xn.gpt`, `Xn.claude`, `Xn.pickle`,
`Di("틴트")` (fallback avatar generator, FNV-1a hash + palette) and
`Hu("코덱스")` (registry portrait: hexagon body + code brackets).
Nothing is redrawn or re-coloured here - only composed into a circular badge:
the 40x40 avatar clipped to a disc, a crisp white ring, and a soft shadow on a
transparent canvas.

Needs `resvg-py` (SVG -> PNG) and `Pillow` (PNG -> WebP):

    pip install resvg-py pillow
    python3 tools/build_settok_avatars.py
"""

import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "img"
WORK = ROOT / "assets" / "img" / "raw"

SIZE = 560        # exported canvas (badge disc + shadow bleed)
DISC_R = 248      # disc radius; the avatar is clipped to this
AVATAR_BOX = 496  # avatar is 40 units wide -> x12.4

AVATARS = [
    ("alpi", "알피", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"fbg4\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><radialGradient id=\"fh\" cx=\"40%\" cy=\"35%\" r=\"70%\"><stop offset=\"0\" stop-color=\"#ffdcc0\"/><stop offset=\"1\" stop-color=\"#e9b08a\"/></radialGradient><linearGradient id=\"hr\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#4a3428\"/><stop offset=\"1\" stop-color=\"#2a1c15\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#fbg4)\"/><path d=\"M8 24c0-10 5.4-15.5 12-15.5S32 14 32 24v6H8z\" fill=\"url(#hr)\"/><circle cx=\"20\" cy=\"22\" r=\"10\" fill=\"url(#fh)\"/><path d=\"M10.5 19c1.2-6 5-8.6 9.5-8.6 5 0 8.6 3 9.6 8.4-3.4-1.2-6.4-3.4-8.2-6-2.2 3-6.4 5.2-10.9 6.2z\" fill=\"url(#hr)\"/><ellipse cx=\"16.6\" cy=\"23\" rx=\"1.5\" ry=\"2.1\" fill=\"#2a1d14\"/><ellipse cx=\"23.4\" cy=\"23\" rx=\"1.5\" ry=\"2.1\" fill=\"#2a1d14\"/><ellipse cx=\"14\" cy=\"26.5\" rx=\"1.8\" ry=\"1\" fill=\"#f19b8a\" opacity=\".55\"/><ellipse cx=\"26\" cy=\"26.5\" rx=\"1.8\" ry=\"1\" fill=\"#f19b8a\" opacity=\".55\"/><path d=\"M18.4 27.2q1.6 1.2 3.2 0\" stroke=\"#8a4a3a\" stroke-width=\"1.1\" fill=\"none\" stroke-linecap=\"round\"/></svg>"),
    ("jipiti", "지피티", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"fbg5\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><linearGradient id=\"fg\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#e9ecef\"/><stop offset=\"1\" stop-color=\"#a9b0b8\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#fbg5)\"/><rect x=\"9\" y=\"11\" width=\"22\" height=\"19\" rx=\"9.5\" fill=\"url(#fg)\"/><ellipse cx=\"15\" cy=\"14.5\" rx=\"4\" ry=\"1.6\" fill=\"#fff\" opacity=\".5\"/><ellipse cx=\"16.8\" cy=\"21\" rx=\"1.6\" ry=\"2.3\" fill=\"#1b1f24\"/><ellipse cx=\"23.2\" cy=\"21\" rx=\"1.6\" ry=\"2.3\" fill=\"#1b1f24\"/></svg>"),
    ("claude", "클로드", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"fbg\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><linearGradient id=\"fc\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#f08a5d\"/><stop offset=\"1\" stop-color=\"#c8502a\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#fbg)\"/><rect x=\"9\" y=\"10\" width=\"22\" height=\"21\" rx=\"7\" fill=\"url(#fc)\"/><ellipse cx=\"15\" cy=\"14\" rx=\"5\" ry=\"2.2\" fill=\"#fff\" opacity=\".28\"/><ellipse cx=\"16.5\" cy=\"21\" rx=\"1.7\" ry=\"2.4\" fill=\"#1a1412\"/><ellipse cx=\"23.5\" cy=\"21\" rx=\"1.7\" ry=\"2.4\" fill=\"#1a1412\"/></svg>"),
    ("tint", "틴트", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"fbgO\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><linearGradient id=\"fO\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#ff9f8a\"/><stop offset=\"1\" stop-color=\"#d0503a\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#fbgO)\"/><circle cx=\"20\" cy=\"21\" r=\"11\" fill=\"url(#fO)\"/><ellipse cx=\"16\" cy=\"15.5\" rx=\"3.6\" ry=\"1.7\" fill=\"#fff\" opacity=\".35\"/><circle cx=\"16.5\" cy=\"21.5\" r=\"1.4\" fill=\"#14202a\"/><circle cx=\"23.5\" cy=\"21.5\" r=\"1.4\" fill=\"#14202a\"/></svg>"),
    ("pickle", "피클", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"fbg2\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><linearGradient id=\"fp\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#7cc24f\"/><stop offset=\"1\" stop-color=\"#3f8a2a\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#fbg2)\"/><rect x=\"12\" y=\"7\" width=\"16\" height=\"27\" rx=\"8\" fill=\"url(#fp)\"/><ellipse cx=\"17\" cy=\"12\" rx=\"3\" ry=\"2\" fill=\"#fff\" opacity=\".3\"/><ellipse cx=\"17.3\" cy=\"19\" rx=\"1.6\" ry=\"2.3\" fill=\"#14200f\"/><ellipse cx=\"22.7\" cy=\"19\" rx=\"1.6\" ry=\"2.3\" fill=\"#14200f\"/></svg>"),
    ("codex", "코덱스", "<svg viewBox=\"0 0 40 40\" aria-hidden=\"true\"><defs><radialGradient id=\"afb\" cx=\"50%\" cy=\"35%\" r=\"75%\"><stop offset=\"0\" stop-color=\"#2c3346\"/><stop offset=\"1\" stop-color=\"#161a24\"/></radialGradient><linearGradient id=\"afc\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#b9c2cc\"/><stop offset=\"1\" stop-color=\"#5f6b78\"/></linearGradient></defs><rect width=\"40\" height=\"40\" fill=\"url(#afb)\"/><path d=\"M20 7.5l11.5 6.5v14L20 34.5 8.5 28V14Z\" fill=\"url(#afc)\" stroke-linejoin=\"round\"/><ellipse cx=\"15.5\" cy=\"14.5\" rx=\"4\" ry=\"1.8\" fill=\"#fff\" opacity=\".45\"/><ellipse cx=\"16\" cy=\"21\" rx=\"1.7\" ry=\"2.4\" fill=\"#1d1a24\"/><ellipse cx=\"24\" cy=\"21\" rx=\"1.7\" ry=\"2.4\" fill=\"#1d1a24\"/><path d=\"M11.5 18l-2 3 2 3M28.5 18l2 3-2 3\" stroke=\"#fff\" stroke-width=\"1.5\" fill=\"none\" stroke-linecap=\"round\" opacity=\".85\"/></svg>"),
]

BADGE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {c} {c}" width="{c}" height="{c}">
<defs>
<clipPath id="disc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
<filter id="soft" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur stdDeviation="12"/></filter>
<radialGradient id="ring" cx="50%" cy="22%" r="80%">
<stop offset="0" stop-color="#ffffff" stop-opacity="1"/>
<stop offset="1" stop-color="#eef3f0" stop-opacity="0.92"/>
</radialGradient>
</defs>
<circle cx="{cx}" cy="{shadow_cy}" r="{shadow_r}" fill="#08120d" opacity="0.42" filter="url(#soft)"/>
<g clip-path="url(#disc)"><g transform="translate({off},{off}) scale({scale})">{inner}</g></g>
<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="none" stroke="url(#ring)" stroke-width="{ring_w}"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#0b1410" stroke-opacity="0.28" stroke-width="1.5"/>
</svg>
"""


def badge(avatar_svg: str) -> str:
    inner = avatar_svg[avatar_svg.index(">") + 1: avatar_svg.rindex("</svg>")]
    return BADGE.format(
        c=SIZE,
        cx=SIZE / 2,
        cy=SIZE / 2,
        r=DISC_R,
        shadow_cy=SIZE / 2 + 16,
        shadow_r=DISC_R - 4,
        off=(SIZE - AVATAR_BOX) / 2,
        scale=AVATAR_BOX / 40,
        inner=inner,
        ring_r=DISC_R - 1,
        ring_w=11,
    )


def main() -> int:
    import resvg_py

    WORK.mkdir(parents=True, exist_ok=True)
    for key, name, svg in AVATARS:
        svg_path = WORK / f"avatar-{key}.svg"
        svg_path.write_text(badge(svg), encoding="utf-8")
        png_bytes = bytes(resvg_py.svg_to_bytes(svg_path=str(svg_path), width=SIZE, height=SIZE))
        (WORK / f"avatar-{key}.png").write_bytes(png_bytes)
        img = Image.open(WORK / f"avatar-{key}.png").convert("RGBA")
        img.save(OUT / f"char-{key}.webp", "WEBP", quality=90, method=6, alpha_quality=95)
        print(f"wrote assets/img/char-{key}.webp  {name}  {img.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
