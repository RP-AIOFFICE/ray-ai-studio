#!/usr/bin/env python3
"""Build the six team-avatar badges from the real Settok profile pictures.

Source: tmp/settok_896.jpg (the chat list screenshot the user sent) for five of
them, and the original 1254px Pickle avatar for Pickle.

Each source disc is cropped at its exact circle (centre x=231.5, radius 60),
upscaled to the 496px disc used by the dashboard badge, cleaned up (Tint's
"방 주인" crown badge is removed by mirroring the left half of its symmetric
artwork), then composed with the same white ring, thin dark edge and soft
shadow as the previous badge set.

    python3 tools/build_real_avatars.py
"""

import pathlib

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "img"
SHOT = ROOT.parent / "tmp" / "settok_896.jpg"
PICKLE_ORIGINAL = ROOT.parent / "attachments" / "2026-11-26" / "pickle-settok-avatar-original.png"

SIZE = 560
DISC_R = 248
CANVAS_SS = 2              # supersampling for ring/shadow edges
SRC_R = 60.0               # avatar disc radius in the screenshot
SRC_CX = 231.5

# name -> centre y in the screenshot (all discs share SRC_CX and SRC_R)
CENTERS = {
    "alpi": 91.5,
    "pickle": 270.5,
    "tint": 462.5,
    "jipiti": 655.0,
    "claude": 847.5,
    "codex": 1039.5,
}

# Tint's crown badge overlay (white circle drawn by Settok) in screenshot coords
TINT_BADGE = (273.5, 414.0, 27.0)


def crop_disc(img: np.ndarray, cx: float, cy: float, out_px: int) -> np.ndarray:
    """Cut a 2*SRC_R square around (cx, cy) and upscale to out_px."""
    d = int(SRC_R * 2)
    patch = cv2.getRectSubPix(img, (d, d), (cx, cy))
    patch = cv2.resize(patch, (out_px, out_px), interpolation=cv2.INTER_LANCZOS4)
    return patch


def soften_upscale(patch: np.ndarray, amount: float = 0.55) -> np.ndarray:
    """Light JPEG denoise + unsharp after the 4x upscale."""
    den = cv2.bilateralFilter(patch, 5, 28, 5)
    blur = cv2.GaussianBlur(den, (0, 0), 1.1)
    sharp = cv2.addWeighted(den, 1 + amount, blur, -amount, 0)
    return sharp


def fix_tint(patch: np.ndarray, cx: float, cy: float) -> np.ndarray:
    """Remove Settok's crown badge by mirroring the symmetric artwork.

    The robot/star artwork is mirror-symmetric about the disc centre, so the
    covered right side is rebuilt from the left side and feathered outward to
    hide the seam where the JPEG glow is not perfectly symmetric.
    """
    h, w = patch.shape[:2]
    scale = w / (SRC_R * 2)
    bx = (TINT_BADGE[0] - cx) * scale + w / 2
    by = (TINT_BADGE[1] - cy) * scale + h / 2
    br = (TINT_BADGE[2] + 3.0) * scale          # badge + its soft shadow
    feather = 11.0 * scale                      # blend band outside the badge

    ys, xs = np.mgrid[0:h, 0:w]
    dist = np.hypot(xs - bx, ys - by)
    mirrored = patch[:, ::-1].astype(np.float32)
    base = patch.astype(np.float32)

    mix = np.clip((br + feather - dist) / feather, 0, 1)[..., None]
    out = mirrored * mix + base * (1 - mix)

    # In the star band keep both halves equal so no half-lit edge remains.
    # `out` is already clean on both sides, so averaging it with its mirror
    # symmetrises the glow without dragging the badge back in.
    sym = 0.5 * (out + out[:, ::-1])
    star = ((xs > w * 0.10) & (xs < w * 0.58) & (ys < h * 0.44)).astype(np.float32)
    star = cv2.GaussianBlur(star, (0, 0), 2.5 * scale)[..., None]
    out = out * (1 - star) + sym * star
    return np.clip(out, 0, 255).astype(np.uint8)


def compose_badge(content: np.ndarray) -> Image.Image:
    """content: RGB disc image (2*DISC_R square) -> 560px RGBA badge."""
    s = CANVAS_SS
    size = SIZE * s
    cx = cy = size / 2
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.hypot(xx - cx, yy - cy)

    canvas = np.zeros((size, size, 4), np.float32)

    # soft shadow under the badge (matches the previous badge set)
    sh_cy = cy + 16 * s
    sh = np.hypot(xx - cx, yy - sh_cy)
    shadow_a = np.clip((DISC_R - 4) * s - sh + 12 * s, 0, 255) / (24 * s)
    shadow_a = np.clip(shadow_a, 0, 1) * 0.42
    shadow_a = cv2.GaussianBlur(shadow_a.astype(np.float32), (0, 0), 5 * s)
    canvas[..., 0] = 8
    canvas[..., 1] = 18
    canvas[..., 2] = 13
    canvas[..., 3] = shadow_a * 255

    # the avatar disc itself
    disc = cv2.resize(content, (int(DISC_R * 2 * s), int(DISC_R * 2 * s)), interpolation=cv2.INTER_LANCZOS4)
    top = int(cy - DISC_R * s)
    left = int(cx - DISC_R * s)
    dsize = disc.shape[0]
    disc_a = np.clip((DISC_R * s - dist[top:top + dsize, left:left + dsize]) + 0.5, 0, 1)
    region = canvas[top:top + dsize, left:left + dsize]
    rgb = disc.astype(np.float32)
    a = disc_a[..., None]
    region[..., :3] = rgb * a + region[..., :3] * (1 - a)
    region[..., 3] = np.clip(region[..., 3] + disc_a * 255, 0, 255)

    # white ring + thin dark edge
    ring_in, ring_out = (DISC_R - 5.5) * s, (DISC_R + 4.5) * s
    ring_a = np.clip(np.minimum(dist - ring_in, ring_out - dist) + 0.5, 0, 1)
    ring_col = np.zeros((size, size, 3), np.float32)
    t = np.clip((yy - cy) / (DISC_R * s) * 0.5 + 0.5, 0, 1)[..., None]
    ring_col[:] = np.array([255, 255, 255]) * (1 - t) + np.array([238, 243, 240]) * t
    ra = ring_a[..., None]
    canvas[..., :3] = ring_col * ra + canvas[..., :3] * (1 - ra)
    canvas[..., 3] = np.clip(canvas[..., 3] + ring_a * 255, 0, 255)

    edge_a = np.clip(1.0 - np.abs(dist - DISC_R * s) / (0.9 * s), 0, 1) * 0.28
    canvas[..., :3] = np.array([11, 20, 16]) * edge_a[..., None] + canvas[..., :3] * (1 - edge_a[..., None])
    canvas[..., 3] = np.clip(canvas[..., 3] + edge_a * 255, 0, 255)

    out = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), "RGBA")
    return out.resize((SIZE, SIZE), Image.LANCZOS)


def main() -> int:
    shot = cv2.cvtColor(cv2.imread(str(SHOT)), cv2.COLOR_BGR2RGB)
    out_dir = ROOT / "tmp" / "real-avatars"
    out_dir.mkdir(parents=True, exist_ok=True)

    for key, cy in CENTERS.items():
        box = int(DISC_R * 2)
        if key == "pickle":
            pil = Image.open(PICKLE_ORIGINAL).convert("RGB").resize((box, box), Image.LANCZOS)
            content = np.array(pil)
            # the original file carries a faint grey guide ring on the white
            # background; lift near-white pixels to clean white
            flat = content.reshape(-1, 3)
            grey = (flat.min(1) > 232) & (flat.max(1) - flat.min(1) < 7)
            flat[grey] = 255
            content = flat.reshape(box, box, 3)
        else:
            content = crop_disc(shot, SRC_CX, cy, box)
            content = soften_upscale(content)
            if key == "tint":
                content = fix_tint(content, SRC_CX, cy)
        badge = compose_badge(content)
        badge.save(out_dir / f"{key}-badge.png")
        Image.fromarray(content).save(out_dir / f"{key}-disc.png")
        print("wrote", key)

    # final assets in the repo + a copy for the user
    order = ["alpi", "jipiti", "claude", "tint", "pickle", "codex"]
    user_out = ROOT.parent / "downloads" / "ray-ai-studio-\uc544\ubc14\ud0c0"
    user_out.mkdir(parents=True, exist_ok=True)
    for key in order:
        badge = Image.open(out_dir / f"{key}-badge.png").convert("RGBA")
        badge.save(OUT / f"char-{key}.webp", "WEBP", quality=92, method=6)
        badge.save(user_out / f"char-{key}.png")
        badge.save(user_out / f"char-{key}.webp", "WEBP", quality=92, method=6)

    sheet = Image.new("RGB", (840, 560), (20, 20, 20))
    for i, key in enumerate(order):
        badge = Image.open(out_dir / f"{key}-badge.png").convert("RGBA")
        x, y = (i % 3) * 280, (i // 3) * 280
        bg = Image.new("RGBA", badge.size, (20, 20, 20, 255))
        bg.alpha_composite(badge)
        sheet.paste(bg.convert("RGB").resize((280, 280), Image.LANCZOS), (x, y))
    sheet.save(user_out / "6\uc778-\uc544\ubc14\ud0c0-\ubbf8\ub9ac\ubcf4\uae30.jpg", quality=93)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
