#!/usr/bin/env python3
"""Build the 부이 and 지피티 badges from the newest Settok member-list screenshot.

Source: tmp/settok_931.jpg (738x1600, the chat member panel the user sent on
12-04) — 부이 joined the room and 지피티 switched to a purple helmet portrait,
so those two are rebuilt here while the other five stay as they are
(tools/build_real_avatars.py made them from the earlier screenshot).

Geometry of this screenshot (measured, not guessed):
    disc centre x = 144.5, disc radius = 38 px
    부이  row centre y = 706.0
    지피티 row centre y = 1187.5
    (rows are 120.4 px apart; the disc edge fades out at r ≈ 39)

The crop is cut at the exact circle, upscaled to the 496 px disc the badge
uses, lightly denoised + unsharpened, then composed with the same white ring,
thin dark edge and soft shadow as the other badges.

    python3 tools/build_bui_jipiti_avatars.py
"""

import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_real_avatars import compose_badge, soften_upscale  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHOT = ROOT.parent / "tmp" / "settok_931.jpg"
OUT = ROOT / "assets" / "img"
WORK = ROOT / "tmp" / "real-avatars"
USER_OUT = ROOT.parent / "downloads" / "ray-ai-studio-아바타"

DISC_BOX = 496          # disc pixels inside the badge
SRC_CX = 144.5          # disc centre x in the screenshot
SRC_R = 38.2            # disc radius in the screenshot

# key -> row centre y in the screenshot
ROWS = {
    "bui": 706.0,       # 노란 캐릭터 · 짙은 남색 배경 (2번째 줄)
    "jipiti": 1187.5,   # 보라 헬멧 로봇 · 보라 배경 (6번째 줄)
}

# order used by data/live-status.json -> preview sheet
SHEET_ORDER = ["alpi", "jipiti", "claude", "tint", "pickle", "codex", "bui"]


def build(key: str, cy: float, shot: np.ndarray) -> Image.Image:
    box = int(round(SRC_R * 2))
    patch = cv2.getRectSubPix(shot, (box, box), (SRC_CX, cy))
    patch = cv2.resize(patch, (DISC_BOX, DISC_BOX), interpolation=cv2.INTER_LANCZOS4)
    patch = soften_upscale(patch, 0.55)
    WORK.mkdir(parents=True, exist_ok=True)
    Image.fromarray(patch).save(WORK / f"{key}-disc.png")
    badge = compose_badge(patch)
    badge.save(WORK / f"{key}-badge.png")
    return badge


def main() -> int:
    shot = cv2.cvtColor(cv2.imread(str(SHOT)), cv2.COLOR_BGR2RGB)
    if shot.shape[:2] != (1600, 738):
        print(f"unexpected source size {shot.shape[:2]} for {SHOT}", file=sys.stderr)
        return 1

    badges = {}
    for key, cy in ROWS.items():
        badges[key] = build(key, cy, shot)
        print(f"built {key} (row y={cy})")

    for key, badge in badges.items():
        badge.save(OUT / f"char-{key}.webp", "WEBP", quality=92, method=6)
        badge.save(USER_OUT / f"char-{key}.png")
        badge.save(USER_OUT / f"char-{key}.webp", "WEBP", quality=92, method=6)
        print(f"wrote assets/img/char-{key}.webp + downloads copy")

    # 7-person preview sheet for the user
    sheet = Image.new("RGB", (4 * 280, 2 * 280), (20, 20, 20))
    for i, key in enumerate(SHEET_ORDER):
        path = WORK / f"{key}-badge.png"
        if path.exists():
            badge = Image.open(path).convert("RGBA")
        else:
            badge = Image.open(OUT / f"char-{key}.webp").convert("RGBA")
        bg = Image.new("RGBA", badge.size, (20, 20, 20, 255))
        bg.alpha_composite(badge)
        x, y = (i % 4) * 280, (i // 4) * 280
        sheet.paste(bg.convert("RGB").resize((280, 280), Image.LANCZOS), (x, y))
    USER_OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(USER_OUT / "7인-아바타-미리보기.jpg", quality=93)
    stale = USER_OUT / "6인-아바타-미리보기.jpg"
    if stale.exists():
        stale.unlink()
    print("wrote downloads/ray-ai-studio-아바타/7인-아바타-미리보기.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
