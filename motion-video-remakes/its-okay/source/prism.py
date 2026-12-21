"""Procedural centerpiece renderer for frames 232-476 inclusive.

Exports render(f: int) -> np.ndarray of shape (1080, 1920, 3), dtype uint8 (RGB).
Deterministic random access, single-threaded OpenCV, no writes at import, no cwd deps.
"""

from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)

W, H = 1920, 1080
PAPER = np.array([209, 213, 212], dtype=np.uint8)
PAPER_F = np.array([209.0, 213.0, 212.0], dtype=np.float32)


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(
        np.uint64((seed * 2654435761 + 1013904223) & 0xFFFFFFFF)
    )


@lru_cache(maxsize=8)
def _mono_font(size: int) -> ImageFont.ImageFont:
    for name in (
        "DejaVuSansMono.ttf",
        "LiberationMono-Regular.ttf",
        "consola.ttf",
        "Menlo.ttc",
        "NotoSansMono-Regular.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _paper_bg() -> np.ndarray:
    out = np.empty((H, W, 3), dtype=np.uint8)
    out[:] = PAPER
    return out


def _draw_tech_grid(img: np.ndarray, color=(155, 160, 178), seed: int = 0) -> None:
    """Subtle thin architectural/circuit hairlines on paper."""
    r = _rng(seed + 71)
    for y in (120, 285, 540, 795, 960):
        if r.random() < 0.75:
            cv2.line(img, (0, y), (W, y), color, 1, cv2.LINE_AA)
    for x in (180, 460, 960, 1460, 1740):
        if r.random() < 0.75:
            cv2.line(img, (x, 0), (x, H), color, 1, cv2.LINE_AA)
    for _ in range(7):
        x0 = int(r.integers(100, W - 200))
        y0 = int(r.integers(80, H - 150))
        dx = int(r.integers(-190, 190))
        dy = int(r.integers(-130, 130))
        cv2.line(img, (x0, y0), (x0 + dx, y0), color, 1, cv2.LINE_AA)
        cv2.line(img, (x0 + dx, y0), (x0 + dx, y0 + dy), color, 1, cv2.LINE_AA)
        cv2.circle(img, (x0 + dx, y0 + dy), 3, color, -1, cv2.LINE_AA)


def _draw_terminal_text(
    img: np.ndarray,
    lines: list[str],
    x: int,
    y: int,
    size: int = 19,
    color=(45, 48, 52),
    accent_last: tuple[int, int, int] | None = None,
) -> None:
    pil = Image.fromarray(img)
    draw = ImageDraw.Draw(pil)
    font = _mono_font(size)
    cy = y
    for i, ln in enumerate(lines):
        col = (
            accent_last if (accent_last is not None and i == len(lines) - 1) else color
        )
        draw.text((x, cy), ln, fill=col, font=font)
        cy += int(size * 1.32)
    img[:] = np.asarray(pil)


def _rgb_split(
    img: np.ndarray, dx_r: int, dy_r: int, dx_b: int, dy_b: int
) -> np.ndarray:
    out = img.copy()
    if dx_r or dy_r:
        out[:, :, 0] = np.roll(np.roll(img[:, :, 0], dy_r, axis=0), dx_r, axis=1)
    if dx_b or dy_b:
        out[:, :, 2] = np.roll(np.roll(img[:, :, 2], dy_b, axis=0), dx_b, axis=1)
    return out


def _glitch_slices(
    img: np.ndarray, seed: int, count: int = 10, max_shift: int = 60, y_range=(0, H)
) -> None:
    r = _rng(seed)
    y0, y1 = y_range
    for _ in range(count):
        sy = int(r.integers(y0, max(y0 + 1, y1 - 24)))
        sh = int(r.integers(4, 30))
        sx = int(r.integers(-max_shift, max_shift + 1))
        if sx != 0:
            img[sy : sy + sh] = np.roll(img[sy : sy + sh], sx, axis=1)


def _mosaic_glitch(
    img: np.ndarray, seed: int, block: int = 28, chroma_boost: float = 1.0
) -> np.ndarray:
    r = _rng(seed)
    bh, bw = max(1, H // block), max(1, W // block)
    small = cv2.resize(img, (bw, bh), interpolation=cv2.INTER_AREA).astype(np.float32)
    noise = r.random((bh, bw))
    for _ in range(int(bw * bh * 0.16)):
        by = int(r.integers(0, bh))
        bx = int(r.integers(0, bw))
        ch = int(r.integers(0, 3))
        small[by, bx, ch] = np.clip(
            small[by, bx, ch] + r.uniform(90, 220) * chroma_boost, 0, 255
        )
    for _ in range(max(4, bh // 5)):
        by = int(r.integers(0, bh))
        shift = int(r.integers(-6, 7))
        small[by] = np.roll(small[by], shift, axis=0)
    mask = noise < 0.09
    if np.any(mask):
        palette = np.array(
            [[20, 255, 110], [255, 30, 170], [40, 120, 255], [10, 12, 35]],
            dtype=np.float32,
        )
        small[mask] = palette[r.integers(0, len(palette), size=int(mask.sum()))]
    return cv2.resize(
        np.clip(small, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST
    )


def _draw_grad_rect(
    img: np.ndarray, x0: int, y0: int, x1: int, y1: int, c0, c1, horiz: bool = True
) -> None:
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    c0a = np.array(c0, dtype=np.float32)
    c1a = np.array(c1, dtype=np.float32)
    if horiz:
        t = np.linspace(0.0, 1.0, x1 - x0, dtype=np.float32)[None, :, None]
    else:
        t = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)[:, None, None]
    grad = c0a * (1.0 - t) + c1a * t
    img[y0:y1, x0:x1] = np.clip(grad, 0, 255).astype(np.uint8)


def _draw_wavy_checker(
    img: np.ndarray,
    cx: int,
    cy: int,
    size: int,
    angle_deg: float,
    color_a,
    color_b,
    phase: float = 0.0,
    freq: float = 9.0,
    striped: bool = False,
) -> None:
    hs = size // 2
    x0, y0 = max(0, cx - hs - 48), max(0, cy - hs - 48)
    x1, y1 = min(W, cx + hs + 48), min(H, cy + hs + 48)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    u = (dx * ct + dy * st) / max(1.0, hs)
    v = (-dx * st + dy * ct) / max(1.0, hs)
    uw = u + 0.13 * np.sin(v * 4.0 + phase)
    vw = v + 0.11 * np.cos(u * 3.6 - phase * 1.1)
    mask = (np.abs(uw) <= 1.0) & (np.abs(vw) <= 1.0)
    if not np.any(mask):
        return
    if striped:
        pat = np.sin(vw * math.pi * freq + 0.5 * np.sin(uw * 4.0)) > 0
    else:
        pat = (np.sin(uw * math.pi * freq) * np.sin(vw * math.pi * freq)) > 0
    sub = img[y0:y1, x0:x1].astype(np.float32)
    ca = np.array(color_a, dtype=np.float32)
    cb = np.array(color_b, dtype=np.float32)
    edge = np.clip(1.0 - np.maximum(np.abs(uw), np.abs(vw)), 0.0, 0.10) / 0.10
    alpha = edge * mask.astype(np.float32) * 0.95
    col = np.where(pat[..., None], ca, cb)
    sub = sub * (1.0 - alpha[..., None]) + col * alpha[..., None]
    img[y0:y1, x0:x1] = np.clip(sub, 0, 255).astype(np.uint8)


# ==============================================================================
# 1. f232-251: Green Noise Flash -> Chromatic Circles & Rings -> Halftone Flash
# ==============================================================================


def _render_circles_phase(f: int) -> np.ndarray:
    r = _rng(f * 37 + 11)

    if f <= 233:
        canvas = np.full((H, W, 3), [36, 48, 18], dtype=np.float32)
    elif f in (247, 248):
        canvas = np.full((H, W, 3), [224, 234, 134], dtype=np.float32)
    else:
        canvas = np.broadcast_to(PAPER_F, (H, W, 3)).copy()

    rw, rh = 960, 540
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    xn = xx / rw
    yn = yy / rh
    asp = rw / rh
    bg = cv2.resize(canvas, (rw, rh), interpolation=cv2.INTER_LINEAR)

    # 1) Bold overlapping chromatic rings right-of-center (large scale matching REF 235/243)
    rcx = 0.67 - 0.008 * max(0, f - 234)
    rcy = 0.50
    # Cyan inner translucent disc
    c_dist = np.sqrt(((xn - (rcx - 0.02)) * asp) ** 2 + (yn - (rcy + 0.01)) ** 2)
    c_disc = np.clip((0.30 - c_dist) / 0.04, 0.0, 1.0) * (0.18 if f <= 235 else 0.58)
    bg = bg * (1.0 - c_disc[..., None] * 0.65) + np.array([38.0, 232.0, 242.0]) * (
        c_disc[..., None] * 0.72
    )

    ring_specs = [
        (rcx + 0.02, rcy + 0.00, 0.31, 0.095, np.array([248.0, 242.0, 32.0])),
        (rcx - 0.03, rcy + 0.01, 0.27, 0.075, np.array([32.0, 228.0, 238.0])),
        (rcx + 0.03, rcy - 0.02, 0.29, 0.072, np.array([232.0, 32.0, 185.0])),
    ]
    if f >= 240:
        ring_specs.append(
            (rcx + 0.00, rcy - 0.02, 0.30, 0.068, np.array([235.0, 35.0, 32.0]))
        )

    for cx, cy, rad, thick, col in ring_specs:
        dist = np.sqrt(((xn - cx) * asp) ** 2 + (yn - cy) ** 2)
        a = np.clip(1.0 - np.abs(dist - rad) / thick, 0.0, 1.0) ** 1.25
        a *= 0.45 if f <= 233 else 0.78
        bg = bg * (1.0 - a[..., None] * 0.62) + col * (a[..., None] * 0.88)

    # 2) Far-right sweeping magenta/violet/red organic ribbons + bottom-right grain spray
    if 235 <= f <= 248:
        ang = np.arctan2(yn - 0.34, (xn - 0.92) * asp)
        rad_r = np.sqrt(((xn - 0.92) * asp) ** 2 + (yn - 0.34) ** 2)
        wave = (
            np.sin(ang * 2.8 + f * 0.24) * 0.14 + np.cos(rad_r * 11.0 - f * 0.32) * 0.06
        )
        smask = np.clip(1.0 - np.abs(rad_r - (0.34 + wave)) / 0.13, 0.0, 1.0)
        smask *= (xn > 0.62).astype(np.float32)
        scol = (
            np.array([220.0, 20.0, 182.0]) if f < 245 else np.array([32.0, 62.0, 228.0])
        )
        bg = bg * (1.0 - smask[..., None] * 0.78) + scol * (smask[..., None] * 0.85)

        # Secondary deep-blue/red sweep
        smask2 = np.clip(1.0 - np.abs(rad_r - (0.48 - wave * 0.8)) / 0.10, 0.0, 1.0) * (
            xn > 0.70
        ).astype(np.float32)
        bg = bg * (1.0 - smask2[..., None] * 0.72) + np.array([218.0, 24.0, 48.0]) * (
            smask2[..., None] * 0.78
        )

        sp_dist = np.sqrt(((xn - 0.85) * asp) ** 2 + (yn - 0.83) ** 2)
        sp_mask = (sp_dist < 0.24) & (
            r.random((rh, rw)) < np.clip((0.24 - sp_dist) * 3.8, 0, 0.88)
        )
        if np.any(sp_mask):
            bg[sp_mask] = r.uniform(25, 250, size=(int(sp_mask.sum()), 3))

    # 3) Large left textured orb (radius 0.355 so it dominates the left half like REF 235/243)
    ocx, ocy, orad = 0.205, 0.485, 0.355
    odist = np.sqrt(((xn - ocx) * asp) ** 2 + (yn - ocy) ** 2)
    omask = np.clip((orad - odist) / 0.008, 0.0, 1.0)
    u = (xn - ocx) * 18.0
    v = (yn - ocy) * 18.0
    # Fine organic fibrous nebula filaments inside orb
    fil1 = np.sin(u * 1.4 + np.cos(v * 1.9 + f * 0.11) * 2.8)
    fil2 = np.cos(v * 2.1 - np.sin(u * 1.7 - f * 0.08) * 2.4)
    fil3 = np.sin((u + v) * 3.2 + fil1 * 1.8)
    fil = np.clip((fil1 + fil2 + 0.6 * fil3) * 0.24 + 0.54, 0.0, 1.0)

    warm = float(np.clip((f - 236) / 7.0, 0.0, 1.0))
    c_green = np.array([18.0, 205.0, 38.0]) * (0.42 + 0.85 * fil[..., None])
    grad_w = np.clip((xn - 0.08) * 3.2, 0.0, 1.0)[..., None]
    c_warm = (
        np.array([248.0, 224.0, 34.0]) * (1.0 - grad_w)
        + np.array([236.0, 68.0, 22.0]) * grad_w
    ) * (0.72 + 0.42 * fil[..., None])
    orb_col = c_green * (1.0 - warm) + c_warm * warm
    # Add vivid bright green/red crescent rim
    rim_mask = np.clip(1.0 - np.abs(odist - orad) / 0.015, 0.0, 1.0)
    bg = bg * (1.0 - omask[..., None]) + orb_col * omask[..., None]
    bg = bg * (1.0 - rim_mask[..., None] * 0.55) + np.array([28.0, 55.0, 24.0]) * (
        rim_mask[..., None] * 0.55
    )

    # 4) Bottom-left solid black semicircle
    bcx, bcy, brad = 0.225, 1.05, 0.275
    bdist = np.sqrt(((xn - bcx) * asp) ** 2 + (yn - bcy) ** 2)
    bmask = np.clip((brad - bdist) / 0.006, 0.0, 1.0)
    bcol = (
        np.array([225.0, 242.0, 225.0])
        if f <= 233
        else (
            np.array([16.0, 26.0, 132.0]) if f >= 247 else np.array([14.0, 16.0, 18.0])
        )
    )
    bg = bg * (1.0 - bmask[..., None]) + bcol * bmask[..., None]

    # 5) Green/blue directional smear + pixel noise on f232-238
    if f <= 238:
        strength = 1.0 if f <= 233 else max(0.0, 1.0 - (f - 233) / 6.0)
        if f >= 234:
            # Vivid green/blue smeared streak right of orb (seen in REF 235)
            sm_m = (
                np.exp(-(((xn - 0.48) / 0.16) ** 2 + ((yn - 0.58) / 0.18) ** 2))
                * strength
            )
            bg = bg * (1.0 - sm_m[..., None] * 0.75) + np.array([22.0, 228.0, 62.0]) * (
                sm_m[..., None] * 0.78
            )
            bl_m = (
                np.exp(-(((xn - 0.44) / 0.09) ** 2 + ((yn - 0.58) / 0.14) ** 2))
                * strength
            )
            bg = bg * (1.0 - bl_m[..., None] * 0.85) + np.array([20.0, 28.0, 232.0]) * (
                bl_m[..., None] * 0.88
            )
        b_sz = 12 if f <= 234 else 18
        nh, nw = rh // b_sz, rw // b_sz
        gn = r.random((nh, nw))
        gx = np.linspace(0, 1, nw)[None, :]
        gy = np.linspace(0, 1, nh)[:, None]
        zone = (gx > 0.02) & (gx < 0.65) & (gy > 0.12) & (gy < 0.86)
        hit = zone & (gn < (0.65 if f <= 233 else 0.24) * strength)
        g_layer = np.zeros((nh, nw, 3), dtype=np.float32)
        g_alpha = np.zeros((nh, nw), dtype=np.float32)
        g_alpha[hit] = 0.90
        g_layer[hit] = np.array([42.0, 248.0, 72.0])
        g_layer[hit & (gn < 0.12)] = np.array([215.0, 255.0, 220.0])
        gl_up = cv2.resize(g_layer, (rw, rh), interpolation=cv2.INTER_NEAREST)
        ga_up = cv2.resize(g_alpha, (rw, rh), interpolation=cv2.INTER_NEAREST)
        bg = bg * (1.0 - ga_up[..., None]) + gl_up * ga_up[..., None]

    if f in (247, 248):
        bg = 255.0 - np.abs(bg - 150.0) * 1.48
        bg[:, :, 0] = np.clip(bg[:, :, 0] * 1.06, 0, 255)
        bg[:, :, 2] = np.clip(bg[:, :, 2] * 0.84, 0, 255)

    out = cv2.resize(
        np.clip(bg, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC
    )

    # 7) B&W Halftone Newspaper Flash on f249-251 (fast, crisp organic grain like REF 249)
    if f >= 249:
        gray = (
            cv2.cvtColor(
                np.clip(bg, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY
            ).astype(np.float32)
            / 255.0
        )
        gray = np.clip((gray - 0.45) * 1.35 + 0.58, 0.0, 1.0)
        gray = np.roll(gray, (f - 249) * 8, axis=1)
        p = 4.0
        u_h = (xx * 0.7071 + yy * 0.7071) * (2.0 * math.pi / p)
        v_h = (-xx * 0.7071 + yy * 0.7071) * (2.0 * math.pi / p)
        screen = (np.sin(u_h) * np.sin(v_h)) * 0.46 + 0.50
        grain = r.normal(0.0, 0.10, size=(rh, rw)).astype(np.float32)
        dots = ((gray + grain) > screen).astype(np.float32)
        ink = np.array([22.0, 24.0, 26.0], dtype=np.float32)
        half = np.clip(
            ink * (1.0 - dots[..., None]) + PAPER_F * dots[..., None], 0, 255
        ).astype(np.uint8)
        out = cv2.resize(half, (W, H), interpolation=cv2.INTER_LINEAR)
        cv2.rectangle(out, (335, 620), (455, 662), (18, 20, 22), -1)
        return out

    if 243 <= f <= 246:
        cv2.rectangle(out, (410, 175), (780, 196), (235, 62, 36), -1)
        cv2.rectangle(out, (615, 184), (845, 198), (242, 236, 224), -1)

    if f <= 248:
        _glitch_slices(out, f * 91, count=4 if f >= 240 else 8, max_shift=28)
    return out


# ==============================================================================
# 2. f252-280: Deep Blue Reflected Star Chrome (Hero Centerpiece #1)
# ==============================================================================


def _render_star_chrome(f: int) -> np.ndarray:
    """Deep-navy negative space + hypnotic slow-drifting cobalt metallic star/petal sculpture."""
    rw, rh = 800, 450
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    x = (xx - rw * 0.5) / (rh * 0.5)
    y = (yy - rh * 0.5) / (rh * 0.5)

    t = (f - 252) / 28.0
    zoom = 1.05 - 0.16 * t
    rot = t * 0.24 + (0.45 if f == 252 else 0.0)
    cr, sr = math.cos(rot), math.sin(rot)
    xr = (x * cr - y * sr) * zoom
    yr = (x * sr + y * cr) * zoom

    morph = float(np.clip((f - 263) / 10.0, 0.0, 1.0))

    # Two balanced kaleidoscopic centers with generous midnight-navy negative space (REF 261/273)
    centers = [
        (xr + 0.56, yr + 0.12, 5.0, 1.0),
        (xr - 0.72, yr - 0.10, 5.0, 0.92),
    ]

    h_lobes = np.zeros_like(xr)
    h_wires = np.zeros_like(xr)

    for idx, (cx, cy, folds, weight) in enumerate(centers):
        rad = np.sqrt(cx * cx + cy * cy) + 1e-5
        ang = np.arctan2(cy, cx) + t * (0.18 if idx == 0 else -0.15)
        sec = 2.0 * math.pi / folds
        af = np.abs(((ang + sec * 0.5) % sec) - sec * 0.5)
        px = rad * np.cos(af)
        py = rad * np.sin(af)

        petal_r = 0.44 + 0.14 * np.cos(af * folds * 1.1 + t * 0.7)
        lobe1 = np.exp(-(((rad - petal_r) / 0.095) ** 2))
        lobe2 = np.exp(
            -(((rad - 0.96 - 0.12 * np.sin(af * folds - t * 0.6)) / 0.10) ** 2)
        )
        rib = np.exp(
            -(((py - 0.22 * np.sin(px * 3.8 - t * 0.8 + idx)) / 0.042) ** 2)
        ) * np.exp(-(((rad - 0.72) / 0.55) ** 2))
        h_lobes = np.maximum(
            h_lobes, weight * (0.95 * np.maximum(lobe1, lobe2) + 0.75 * rib)
        )

        star_r = 0.70 / np.maximum(0.30, np.cos(af * 1.95 - 0.26))
        star_r2 = 1.24 / np.maximum(0.30, np.cos(af * 1.95 - 0.26))
        w1 = np.exp(-(((rad - star_r) / 0.032) ** 2))
        w2 = np.exp(-(((rad - star_r2) / 0.036) ** 2))
        w3 = np.exp(-((np.abs(py - (px - 0.36) * 0.66) / 0.022) ** 2)) * (rad < 1.35)
        h_wires = np.maximum(
            h_wires, weight * np.maximum(np.maximum(w1, w2), 0.85 * w3)
        )

    height = (1.0 - 0.50 * morph) * h_lobes + (0.35 + 0.80 * morph) * h_wires
    height = np.clip(height, 0.0, 1.50)

    metal = np.clip((height - 0.34) / 0.16, 0.0, 1.0)
    h_smooth = cv2.GaussianBlur(np.maximum(height - 0.30, 0.0), (5, 5), 0)
    gy, gx = np.gradient(h_smooth)
    scale_n = 6.2
    nx = -gx * scale_n
    ny = -gy * scale_n
    nz = np.ones_like(nx)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-6)
    nx *= inv_l
    ny *= inv_l
    nz *= inv_l

    rx = 2.0 * nz * nx
    ry = 2.0 * nz * ny
    rz = 2.0 * nz * nz - 1.0

    env1 = 0.5 + 0.5 * np.sin(rx * 3.2 + ry * 2.0 + t * 0.8)
    env2 = np.exp(-(((ry - 0.28 * np.sin(rx * 2.5 + t * 0.6)) / 0.26) ** 2))
    spec1 = np.clip(rx * 0.38 + ry * -0.52 + rz * 0.76, 0.0, 1.0) ** 14
    spec2 = np.clip(rx * -0.58 + ry * 0.42 + rz * 0.69, 0.0, 1.0) ** 20
    rim = (1.0 - np.clip(nz, 0.0, 1.0)) ** 2.0

    c_navy = np.array([3.0, 6.0, 40.0], dtype=np.float32)
    c_royal = np.array([22.0, 44.0, 198.0], dtype=np.float32)
    c_peri = np.array([98.0, 124.0, 248.0], dtype=np.float32)
    c_ice = np.array([220.0, 228.0, 255.0], dtype=np.float32)

    chrome = (
        c_navy * (0.30 + 0.55 * (1.0 - env1))[..., None]
        + c_royal * (0.62 * env1 + 0.58 * env2)[..., None]
        + c_peri * (0.48 * rim + 0.36 * spec1)[..., None]
        + c_ice * (0.82 * spec1 + 0.85 * spec2)[..., None]
    )

    bg = np.broadcast_to(
        np.array([2.0, 5.0, 38.0], dtype=np.float32), (rh, rw, 3)
    ).copy()
    bg += c_royal * (0.12 * np.clip(height, 0, 0.38))[..., None]

    img_f = bg * (1.0 - metal[..., None]) + chrome * metal[..., None]
    out = cv2.resize(
        np.clip(img_f, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC
    )
    out = _rgb_split(out, 2, -1, -2, 1)

    if f in (253, 254, 255):
        out = _mosaic_glitch(out, f * 113, block=34, chroma_boost=1.1)
    elif f == 252:
        cv2.rectangle(out, (1120, 235), (1320, 256), (230, 238, 255), -1)
        _glitch_slices(out, 252, count=5, max_shift=40)
    else:
        rr = _rng(f * 53)
        if f in (260, 261, 262, 264, 265, 270, 271):
            bx = int(rr.integers(980, 1380))
            by = int(rr.integers(520, 740))
            cv2.rectangle(out, (bx, by), (bx + 175, by + 125), (30, 56, 224), -1)
            cv2.rectangle(
                out, (bx - 110, by + 132), (bx - 35, by + 158), (235, 240, 255), -1
            )
    return out


# ==============================================================================
# 3. Custom Procedural Bold Y2K / Cyber Typography ("0x9C 1100")
# ==============================================================================


def _draw_cyber_text(
    img: np.ndarray,
    text: str,
    cx: int,
    cy: int,
    glyph_w: int = 128,
    glyph_h: int = 178,
    gap: int = 20,
    color=(42, 68, 218),
    mirror_x: bool = False,
    slice_seed: int = 0,
) -> None:
    """Bold, chunky, slightly curved/spiked futuristic Y2K cyber display lettering."""
    total_w = sum((glyph_w // 2 if ch == " " else glyph_w) + gap for ch in text) - gap
    pad = 48
    bw, bh = total_w + pad * 2, glyph_h + pad * 2
    mask = np.zeros((bh, bw), dtype=np.uint8)

    def poly(pts):
        cv2.fillPoly(mask, [np.array(pts, dtype=np.int32)], 255)

    def line(p0, p1, t):
        cv2.line(mask, p0, p1, 255, t, cv2.LINE_AA)

    st = max(22, glyph_w // 4)
    ox, oy = pad, pad
    gw, gh = glyph_w, glyph_h

    for ch in text:
        if ch == " ":
            ox += gw // 2 + gap
            continue
        x0, y0, x1, y1 = ox, oy, ox + gw, oy + gh
        ym, xm = (y0 + y1) // 2, (x0 + x1) // 2
        if ch == "0":
            cv2.ellipse(
                mask, (xm, ym), (gw // 2, gh // 2), 0, 0, 360, 255, -1, cv2.LINE_AA
            )
            cv2.ellipse(
                mask,
                (xm, ym),
                (gw // 2 - st, gh // 2 - st),
                0,
                0,
                360,
                0,
                -1,
                cv2.LINE_AA,
            )
            line((x0 + st // 2, y1 - st), (x1 - st // 2, y0 + st), max(14, st // 2))
            # Futuristic top-left spike flare
            poly([(x0 - 8, y0 - 6), (x0 + st + 8, y0), (x0 + st // 2, y0 + st)])
        elif ch == "x":
            line((x0 + 8, y0 + gh // 6), (x1 - 8, y1 - 8), st)
            line((x1 - 8, y0 + gh // 6), (x0 + 8, y1 - 8), st)
            poly(
                [
                    (x0, y0 + gh // 6 - 10),
                    (x0 + st, y0 + gh // 6),
                    (x0 + 12, y0 + gh // 3),
                ]
            )
        elif ch == "9":
            cv2.ellipse(
                mask,
                (xm, y0 + gh // 3 + 4),
                (gw // 2, gh // 3 + 4),
                0,
                0,
                360,
                255,
                -1,
                cv2.LINE_AA,
            )
            cv2.ellipse(
                mask,
                (xm, y0 + gh // 3 + 4),
                (gw // 2 - st, gh // 3 + 4 - st),
                0,
                0,
                360,
                0,
                -1,
                cv2.LINE_AA,
            )
            poly(
                [
                    (x1 - st, y0 + gh // 4),
                    (x1, y0 + gh // 4),
                    (x1, y1 - 12),
                    (x1 - 24, y1),
                    (x0 + 12, y1),
                    (x0 + 6, y1 - st),
                    (x1 - st, y1 - st),
                ]
            )
        elif ch == "C":
            cv2.ellipse(
                mask, (xm + 8, ym), (gw // 2, gh // 2), 0, 42, 318, 255, -1, cv2.LINE_AA
            )
            cv2.ellipse(
                mask,
                (xm + 8, ym),
                (gw // 2 - st, gh // 2 - st),
                0,
                0,
                360,
                0,
                -1,
                cv2.LINE_AA,
            )
            poly([(x1 - 14, y0), (x1 + 8, y0 - 8), (x1 - 6, y0 + st + 8)])
        elif ch == "1":
            poly(
                [
                    (xm - st // 2, y0),
                    (xm + st // 2 + 6, y0),
                    (xm + st // 2 + 6, y1 - st),
                    (x1 - 4, y1 - st),
                    (x1 - 4, y1),
                    (x0 + 4, y1),
                    (x0 + 4, y1 - st),
                    (xm - st // 2, y1 - st),
                    (xm - st // 2, y0 + st + 14),
                    (x0 + 6, y0 + st + 26),
                    (x0 + 6, y0 + 12),
                ]
            )
        ox += gw + gap

    if mirror_x:
        mask = cv2.flip(mask, 1)

    r = _rng(slice_seed + 409)
    for _ in range(7):
        sy = int(r.integers(pad, bh - pad - 12))
        sh = int(r.integers(4, 16))
        sx = int(r.integers(-18, 19))
        mask[sy : sy + sh] = np.roll(mask[sy : sy + sh], sx, axis=1)

    x_dst0, y_dst0 = cx - bw // 2, cy - bh // 2
    sx0, sy0 = max(0, -x_dst0), max(0, -y_dst0)
    dx0, dy0 = max(0, x_dst0), max(0, y_dst0)
    cw, ch_h = min(bw - sx0, W - dx0), min(bh - sy0, H - dy0)
    if cw > 0 and ch_h > 0:
        m = mask[sy0 : sy0 + ch_h, sx0 : sx0 + cw] > 127
        roi = img[dy0 : dy0 + ch_h, dx0 : dx0 + cw]
        roi[m] = color


# ==============================================================================
# 4. f281-420: Intermediate Graphic Hits, Collages, Pink Wireframe & Typography
# ==============================================================================


def _render_burgundy_block(f: int) -> np.ndarray:
    if f <= 283:
        img = np.full((H, W, 3), [138, 92, 128], dtype=np.uint8)
        cv2.rectangle(img, (210, 170), (1710, 880), (48, 8, 28), -1)
        cv2.rectangle(img, (280, 260), (1600, 740), (105, 16, 52), -1)
        cv2.rectangle(img, (420, 390), (1440, 620), (24, 6, 16), -1)
        cv2.rectangle(img, (720, 485), (960, 560), (195, 28, 78), -1)
        img = cv2.GaussianBlur(img, (61, 7), 0)
        _glitch_slices(img, f * 29, count=18, max_shift=95)
        return _rgb_split(img, 10, 0, -10, 0)

    img = _paper_bg()
    _draw_tech_grid(img, color=(178, 184, 182), seed=f)
    # Sculptural folded dark-olive + burgundy metallic foil block (REF 285)
    bx0, by0, bx1, by1 = 290, 175, 1640, 895
    bw, bh = bx1 - bx0, by1 - by0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    ph = (f - 284) * 0.35
    # Multi-frequency metallic liquid fold height
    h = (
        np.sin(v * 13.0 + np.sin(u * 6.0 + ph) * 2.2)
        + 0.65 * np.cos(u * 9.0 - v * 11.0 + ph)
        + 0.45 * np.sin((u * 14.0 + v * 8.0) - np.cos(v * 7.0))
    )
    gy, gx = np.gradient(h)
    spec = np.clip((-gx * 3.5 + gy * 4.5 + 0.4), 0.0, 1.0) ** 4
    ridge = np.exp(-(((v - 0.36 - 0.09 * np.sin(u * 5.0 + ph)) / 0.14) ** 2))
    c_olive = np.array([18.0, 44.0, 24.0])
    c_burg = np.array([104.0, 52.0, 66.0])
    c_hi = np.array([242.0, 198.0, 212.0])
    mix = np.clip((v - 0.28 + 0.08 * np.sin(u * 7.0)) * 2.8, 0.0, 1.0)[..., None]
    block = (
        c_olive * (1.0 - mix)
        + c_burg * mix
        + c_hi * (0.72 * spec + 0.42 * ridge * (u > 0.68))[..., None]
    )
    top_edge = 0.06 + 0.05 * np.sin(u * 8.0 + ph)
    bot_edge = 0.94 + 0.03 * np.cos(u * 7.0 - ph)
    mask = (v >= top_edge) & (v <= bot_edge)
    roi = img[by0:by1, bx0:bx1]
    roi[mask] = np.clip(block[mask], 0, 255).astype(np.uint8)

    _draw_wavy_checker(
        img,
        540,
        290,
        285,
        -28.0,
        (238, 240, 242),
        (76, 80, 84),
        phase=f * 0.4,
        freq=9.5,
    )
    cv2.rectangle(img, (1240, 510), (1680, 585), (56, 224, 122), -1)
    cv2.rectangle(img, (980, 525), (1210, 578), (222, 34, 82), -1)
    cv2.line(img, (1520, 635), (1860, 1045), (52, 212, 112), 22, cv2.LINE_AA)
    _draw_terminal_text(
        img, ["> map --letters --cols 96", "> _"], 220, 895, size=18, color=(38, 42, 46)
    )
    _glitch_slices(img, f * 19, count=8, max_shift=42)
    return img


def _render_acid_yellow_text(f: int) -> np.ndarray:
    if f == 288:
        r = _rng(288)
        img = np.full((H, W, 3), [212, 22, 144], dtype=np.uint8)
        noise = r.integers(-28, 28, size=(H // 4, W // 4), dtype=np.int16)
        n_up = cv2.resize(
            noise.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST
        )[..., None]
        return np.clip(img.astype(np.float32) + n_up, 0, 255).astype(np.uint8)

    # The type and the lower half-disc arrive two beats before the acid paper.
    early = f < 291
    img = _paper_bg() if early else np.full((H, W, 3), (222, 228, 19), np.uint8)
    if f <= 293:
        cells = _rng(291).random((30, 54))
        if not early:
            mask = cv2.resize(cells, (W, H), interpolation=cv2.INTER_NEAREST)
            img[mask < (0.42, 0.22, 0.09)[f - 291]] = PAPER
    _draw_tech_grid(img, seed=289)
    if early:
        _draw_grad_rect(img, 165, 377, 1475, 910, (60, 237, 225), (187, 235, 149))
        cv2.line(img, (1420, 702), (1870, 1030), (36, 193, 172), 22)
    cv2.rectangle(img, (110, 155), (1620, 465), (218, 212, 238), -1)
    _draw_cyber_text(
        img,
        "0x9C 1100",
        880,
        295,
        glyph_w=138,
        glyph_h=184,
        gap=20,
        color=(64, 52, 228),
        mirror_x=True,
        slice_seed=f,
    )
    cv2.rectangle(img, (190, 255), (1500, 355), (105, 68, 235), -1)
    _draw_cyber_text(
        img,
        "0x9C 1100",
        880,
        295,
        glyph_w=138,
        glyph_h=184,
        gap=20,
        color=(42, 198, 245),
        mirror_x=True,
        slice_seed=f + 3,
    )

    _draw_grad_rect(img, 210, 465, 1640, 635, (64, 238, 82), (188, 224, 38))
    cv2.circle(
        img, (771, 1100), 383, (135, 0, 114) if early else (194, 3, 32), -1, cv2.LINE_AA
    )
    # Pull out the speculars from the preceding blue shards for both overprints.
    shards = cv2.resize(_render_star_chrome(266 + f - 289)[:, :, 2], (836, 485))
    relief = cv2.convertScaleAbs(shards, alpha=1.5, beta=12)
    ink = cv2.merge([relief // 2, cv2.add(relief, 40), relief // 4])
    if f <= 292:
        ink[:181] = cv2.merge([relief[:181] // 2, relief[:181] // 3, relief[:181] // 2])
    else:
        ink[:181] = cv2.merge(
            [relief[:181] // 2, relief[:181] // 3, cv2.add(relief[:181], 135)]
        )
    img[210:695, 638:1474] = cv2.addWeighted(img[210:695, 638:1474], 0.22, ink, 0.78, 0)
    img[415:693] = cv2.blur(img[415:693], (29, 1))
    if early:
        img[:405] = img[:405, :, [2, 1, 0]]
    r = _rng(f * 73)
    for _ in range(52):
        bx = int(r.integers(60, W - 120))
        by = int(r.integers(400, 940))
        bw = int(r.integers(14, 88))
        bh = int(r.integers(8, 36))
        col = [(42, 238, 76), (225, 42, 145), (218, 238, 34), (48, 22, 18)][
            int(r.integers(0, 4))
        ]
        cv2.rectangle(img, (bx, by), (bx + bw, by + bh), col, -1)
    _glitch_slices(img, f * 31, count=33, max_shift=148, y_range=(384, 692))
    specks = _rng(289).random((53, 94))
    cover = cv2.resize(specks, (W, H), interpolation=cv2.INTER_NEAREST)
    x = np.arange(W)[None, :]
    density = (0.39, 0.18, 0.25, 0.18, 0.10, 0.05, 0.02)[f - 289]
    y = np.arange(H)[:, None]
    hit = (
        (cover < density)
        & (x > 92)
        & (x < 1510)
        & (((y > 369) & (y < 921)) | (x < 440))
    )
    tint = (117, 7, 158) if early else (48, 221, 57)
    img[hit] = cv2.addWeighted(img, 0.27, np.full_like(img, tint), 0.73, 0)[hit]
    return _rgb_split(img, 9, 0, -9, 0)


def _render_dither_to_dark(f: int) -> np.ndarray:
    # The chrome from the opening reappears inside the strip as the two
    # plates trade places. The same projected tiles persist for three frames.
    rng = _rng(296)
    img = np.full((H, W, 3), (12, 12, 15), np.uint8)
    t = f - 298
    x = 78 - 11 * t
    plate = cv2.resize(_render_star_chrome(267 + t), (1590, 396))
    blue = cv2.add(cv2.convertScaleAbs(plate, alpha=0.77), (34, 61, 178, 0))
    for _ in range(140):
        y = int(rng.normal(73, 67))
        cv2.line(blue, (707 + t * 18, 235), (1589, y), (114, 157, 238), 1, cv2.LINE_AA)
    img[162:558, x : x + 1590] = blue
    beams = np.zeros((270, 480, 3), np.uint8)
    for j, angle in enumerate([1.06, 1.46, 2.39, 2.99]):
        ang = angle + 0.08 * t
        end = np.array([np.cos(ang), np.sin(ang)]) * 226
        perp = np.array([-end[1], end[0]]) * 0.081
        cv2.fillConvexPoly(
            beams,
            np.int32([[0, 0], end - perp, end + perp]) + (216, 122),
            (6, 18, 49) if j % 2 == 0 else (10, 49, 64),
        )
    img = cv2.add(img, cv2.resize(cv2.GaussianBlur(beams, (15, 15), 3), (W, H)))
    if t <= 0:
        old = np.full_like(img, (218, 218, 214))
        cv2.circle(old, (771, 1100), 378, (197, 0, 118), -1)
        green = plate[:, 400:1200, 2]
        old[210:681, 660:1460] = cv2.resize(
            cv2.merge([green, cv2.add(green, 32), green // 5]), (800, 471)
        )
        old[168:560, 114:1668] = cv2.addWeighted(
            old[168:560, 114:1668], 0.7, blue[:392, :1554], 0.3, 0
        )
        mask = rng.random((28, 50)).astype(np.float32)
        cells = cv2.resize(mask, (W, H), interpolation=cv2.INTER_NEAREST)
        if t < 0:
            img[:] = (12, 12, 15)
            if t == -1:
                img[162:558, x : x + 1590] = blue
        keep = cells < (0.62, 0.43, 0.077)[t + 2]
        img[keep] = old[keep]
    else:
        cv2.rectangle(img, (653, 272), (855, 309), (58, 183, 226), -1)
        cx = 1120 - 191 * t
        cv2.ellipse(img, (cx, 708), (368, 376), -30, 0, 360, (14, 13, 17), -1)
        img = cv2.blur(img, (61 if t < 3 else 9, 31 if t < 3 else 5))
        img[328:479, 1570:1820] = (64, 184, 226)
        img[590:651, 1370:1572] = (68, 182, 214)
        if t < 3:
            img[810:890, 146:265] = (230, 230, 233)
        else:
            _draw_grad_rect(img, 300, 489, 505, 641, (61, 197, 146), (239, 138, 189))
    return _rgb_split(img, -7, 0, 9, 0)


def _render_c_ring_magenta(f: int) -> np.ndarray:
    img = _paper_bg()
    _draw_tech_grid(img, color=(168, 174, 176), seed=306)
    _draw_terminal_text(
        img, ["> map --letters --cols 96", "#"], 300, 62, size=18, color=(42, 46, 50)
    )

    # Larger bold black C-ring matching REF 306
    cx, cy, r_out, r_in = 560, 505, 375, 255
    cv2.ellipse(
        img, (cx, cy), (r_out, r_out), 0, 26, 304, (18, 20, 24), -1, cv2.LINE_AA
    )
    cv2.circle(img, (cx, cy), r_in, tuple(int(c) for c in PAPER), -1, cv2.LINE_AA)
    cv2.rectangle(img, (465, 555), (665, 608), (18, 20, 24), -1)
    cv2.circle(img, (760, 1095), 345, (30, 32, 36), -1, cv2.LINE_AA)

    # 3D-like faceted metallic magenta crystal shard panel (sliced horizontally)
    px0, py0, px1, py1 = 910, 245, 1690, 845
    ph, pw = py1 - py0, px1 - px0
    panel = np.full((ph, pw, 3), [176, 18, 112], dtype=np.uint8)
    r = _rng(f * 47 + 9)
    for _ in range(42):
        x_c = int(r.integers(0, pw))
        y_c = int(r.integers(0, ph))
        pts = np.array(
            [
                [x_c, y_c],
                [x_c + int(r.integers(-220, 220)), y_c + int(r.integers(-140, 140))],
                [x_c + int(r.integers(-220, 220)), y_c + int(r.integers(-140, 140))],
            ],
            np.int32,
        )
        lum = float(r.uniform(0.08, 1.0))
        col = (int(55 + 200 * lum), int(8 + 95 * (lum**2)), int(35 + 165 * lum))
        cv2.fillPoly(panel, [pts], col)
    for row_band in range(10):
        y_a = row_band * (ph // 10)
        y_b = min(ph, y_a + ph // 10 - 6)
        sx = int(r.integers(-105, 125))
        x_a = max(0, px0 + sx)
        x_b = min(W, px1 + sx)
        if x_b > x_a:
            img[py0 + y_a : py0 + y_b, x_a:x_b] = panel[y_a:y_b, : x_b - x_a]

    if f <= 304:
        # Reveal the open arc from its lowest point in coarse RGB steps.
        t = f - 302
        img[:] = PAPER
        img[py0:py1, px0:px1] = cv2.blur(panel, ((355, 150, 48)[t], 7))
        img[py0:py1] = np.roll(img[py0:py1], (400, 189, 0)[t], axis=1)
        img[py0:py1, :660] = PAPER
        cv2.ellipse(
            img,
            (538, 472),
            ((90, 210, 325)[t], (90, 210, 325)[t]),
            0,
            (-45, -35, -40)[t],
            (164, 213, 247)[t],
            (12, 12, 22),
            (45, 75, 106)[t],
        )
        cv2.circle(img, (765, 1100), 380, (19, 10, 27), -1)
        img = cv2.resize(
            cv2.resize(img, (52, 30), interpolation=cv2.INTER_AREA),
            (W, H),
            interpolation=cv2.INTER_NEAREST,
        )
        for y, col in enumerate(
            [
                (202, 177, 132),
                (175, 116, 154),
                (134, 122, 154),
                (107, 243, 154),
                (102, 106, 160),
                (169, 139, 147),
            ]
        ):
            j, k = [0, 135, 266, 568, 614, 815, 1080][y : y + 2]
            img[j:k] = cv2.addWeighted(
                img[j:k], 0.68, np.full_like(img[j:k], col), 0.32, 0
            )
        img = _rgb_split(img, -17, 0, 21, 0)
    return img


def _render_glitch_cascade(f: int) -> np.ndarray:
    if f in (324, 325):
        img = np.full((H, W, 3), [42, 44, 48], dtype=np.uint8)
        cv2.ellipse(img, (320, 540), (340, 240), 0, 0, 360, (210, 214, 218), -1)
        img = cv2.GaussianBlur(img, (151, 31), 0)
        r = _rng(f * 33)
        for _ in range(12):
            sx = int(r.integers(520, 1280))
            sy = int(r.integers(260, 740))
            cv2.rectangle(img, (sx, sy), (sx + 18, sy + 12), (90, 215, 155), -1)
        return img

    if f <= 311:
        base = _render_c_ring_magenta(306)
        base = cv2.addWeighted(base, 0.55, np.full_like(base, (224, 232, 34)), 0.45, 0)
        return _mosaic_glitch(base, f * 83, block=26, chroma_boost=1.2)

    rw, rh = 480, 270
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    u = np.abs(xx / rw - 0.5) * 2.0
    v = np.abs(yy / rh - 0.5) * 2.0
    t = (f - 312) * 0.35
    pat = np.sin(u * 12.0 + np.cos(v * 9.0 + t) * 2.0) * np.cos(
        v * 11.0 - np.sin(u * 8.0 - t) * 2.0
    )
    pat = np.clip(pat * 0.5 + 0.5, 0, 1)

    if f <= 318:
        c1, c2, c3 = (
            np.array([218.0, 36.0, 28.0]),
            np.array([58.0, 168.0, 48.0]),
            np.array([232.0, 148.0, 22.0]),
        )
    else:
        c1, c2, c3 = (
            np.array([28.0, 78.0, 235.0]),
            np.array([42.0, 224.0, 118.0]),
            np.array([112.0, 188.0, 248.0]),
        )

    surf = c1 * pat[..., None] + c2 * (1.0 - pat[..., None])
    surf = np.where((pat > 0.72)[..., None], c3, surf)
    out = cv2.resize(
        np.clip(surf, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC
    )

    paper_t = tuple(int(c) for c in PAPER)
    cv2.rectangle(out, (0, 0), (W, 95), paper_t, -1)
    cv2.rectangle(out, (0, 995), (W, H), paper_t, -1)
    cv2.rectangle(out, (0, 505), (W, 540), paper_t, -1)
    cv2.rectangle(out, (940, 0), (980, H), paper_t, -1)
    cv2.rectangle(out, (540, 150), (740, 420), (14, 16, 20), -1)
    _glitch_slices(out, f * 59, count=10, max_shift=48)
    return _rgb_split(out, 10, 0, -10, 0)


def _render_radial_starburst(f: int) -> np.ndarray:
    img = _paper_bg()
    _draw_tech_grid(img, color=(175, 178, 192), seed=f)

    if f <= 337:
        t_box = float(np.clip((f - 329) / 4.0, 0.0, 1.0))
        bx0 = int(200 - 70 * t_box)
        by0 = int(105 + 35 * t_box)
        bx1 = int(1640 - 360 * t_box)
        by1 = int(945 - 25 * t_box)
        bh, bw = by1 - by0, bx1 - bx0
        box = np.full((bh, bw, 3), 246, dtype=np.uint8)
        cx, cy = int(bw * 0.48), int(bh * 0.54)
        r = _rng(327)
        n_rays = 36 if f <= 329 else 18
        for k in range(n_rays):
            base_ang = (k / n_rays) * 2.0 * math.pi + r.uniform(-0.12, 0.12)
            ang = base_ang + (f - 326) * 0.025
            w_ang = r.uniform(0.012, 0.048)
            rad_l = max(bw, bh) * 1.15
            pts = np.array(
                [
                    [cx, cy],
                    [
                        int(cx + math.cos(ang - w_ang) * rad_l),
                        int(cy + math.sin(ang - w_ang) * rad_l),
                    ],
                    [
                        int(cx + math.cos(ang + w_ang) * rad_l),
                        int(cy + math.sin(ang + w_ang) * rad_l),
                    ],
                ],
                np.int32,
            )
            if f <= 329:
                palette = [
                    (18, 22, 28),
                    (22, 178, 218),
                    (235, 38, 118),
                    (42, 82, 232),
                    (242, 204, 34),
                    (18, 22, 28),
                ]
                col = palette[k % len(palette)]
            else:
                col = (22, 24, 28) if k % 3 != 0 else (58, 62, 70)
            cv2.fillPoly(box, [pts], col, cv2.LINE_AA)
        if f <= 329:
            box = _rgb_split(box, 14, -4, -14, 4)
            cv2.rectangle(box, (180, 390), (540, 560), (92, 232, 184), -1)
            cv2.rectangle(box, (840, 170), (1260, 410), (84, 228, 176), -1)
            img[by0:by1, bx0:bx1] = box
        else:
            if f >= 336:
                small = cv2.resize(
                    box, (bw // 10, bh // 10), interpolation=cv2.INTER_AREA
                )
                box = cv2.resize(small, (bw, bh), interpolation=cv2.INTER_NEAREST)
            img[by0:by1, bx0:bx1] = box
            cv2.rectangle(img, (1240, 760), (1520, 845), (84, 228, 172), -1)
            if f >= 333:
                ch_shift = int((f - 333) * 35)
                for i in range(3):
                    ox = 1120 + i * 155 + ch_shift
                    pts = np.array(
                        [
                            [ox, 65],
                            [ox + 95, 65],
                            [ox + 175, 195],
                            [ox + 95, 325],
                            [ox, 325],
                            [ox + 80, 195],
                        ],
                        np.int32,
                    )
                    cv2.fillPoly(img, [pts], (242, 68, 168))
                cv2.rectangle(img, (1180, 330), (1460, 410), (96, 232, 178), -1)
        return img

    # f338-343: Crisp angular neon-green + violet starburst rays (REF 342)
    grow = float(np.clip((f - 338) / 4.0, 0.25, 1.15))
    out = _paper_bg()
    _draw_tech_grid(out, color=(168, 162, 198), seed=342)
    cx, cy = int(W * 0.46), int(H * 0.50)

    # Draw sharp tapered violet & green polygonal rays + slight bloom
    ray_layer = np.zeros((H, W, 3), dtype=np.uint8)
    ray_angles = [-2.65, -2.05, -1.42, -0.78, -0.22, 0.38, 1.05, 1.38, 1.98, 2.52]
    for idx, ang in enumerate(ray_angles):
        length = int((680 + (idx % 3) * 190) * grow)
        spread = 0.055 if idx % 2 == 0 else 0.035
        p1 = (
            int(cx + math.cos(ang - spread) * 60),
            int(cy + math.sin(ang - spread) * 60),
        )
        p2 = (int(cx + math.cos(ang) * length), int(cy + math.sin(ang) * length))
        p3 = (
            int(cx + math.cos(ang + spread) * 60),
            int(cy + math.sin(ang + spread) * 60),
        )
        col = (128, 52, 236) if idx % 3 != 1 else (58, 245, 108)
        cv2.fillPoly(ray_layer, [np.array([p1, p2, p3], np.int32)], col, cv2.LINE_AA)
    ray_blur = cv2.GaussianBlur(ray_layer, (21, 21), 0)
    mask_r = np.clip(ray_blur.max(axis=2).astype(np.float32) / 210.0, 0.0, 1.0)[
        ..., None
    ]
    out = np.clip(
        out.astype(np.float32) * (1.0 - mask_r * 0.85)
        + ray_blur.astype(np.float32) * 0.95,
        0,
        255,
    ).astype(np.uint8)

    # Jagged central neon-green splash polygon
    core_pts = []
    for k in range(18):
        a = (k / 18.0) * 2.0 * math.pi + 0.2
        rad = (125 + (95 if k % 3 == 0 else (45 if k % 2 == 0 else -15))) * grow
        core_pts.append([int(cx + math.cos(a) * rad), int(cy + math.sin(a) * rad)])
    cv2.fillPoly(out, [np.array(core_pts, np.int32)], (56, 246, 102), cv2.LINE_AA)

    _draw_terminal_text(
        out, ["> map --letters --cols /4", "2"], 130, 875, size=18, color=(45, 48, 52)
    )
    _draw_wavy_checker(
        out,
        1650,
        520,
        310,
        16.0,
        (142, 92, 232),
        (225, 224, 238),
        phase=f * 0.45,
        freq=9.5,
    )
    _draw_grad_rect(out, 360, 560, 500, 640, (242, 152, 178), (245, 225, 118))
    cv2.rectangle(out, (365, 245), (510, 295), (68, 242, 108), -1)
    return out


def _render_collage_phase(f: int) -> np.ndarray:
    if f <= 346:
        img = np.full((H, W, 3), [158, 126, 178], dtype=np.uint8)
        cv2.rectangle(img, (0, 210), (480, 540), (18, 24, 138), -1)
        _draw_grad_rect(img, 0, 560, W, 720, (132, 94, 162), (186, 148, 194))
        img = cv2.GaussianBlur(img, (91, 9), 0)
        _glitch_slices(img, f * 23, count=12, max_shift=65)
        return img

    img = _paper_bg()
    _draw_tech_grid(img, color=(178, 182, 188), seed=f)
    k = f - 347

    # The checker outruns the ring, then crosses back underneath the blade.
    def key(values):
        return round(float(np.interp(k, [0, 2, 4, 7, 10, 16, 20], values)))

    def cut(points, color, dx=0, dy=0):
        cv2.fillPoly(img, [np.int32(points) + np.int32([dx, dy])], color, cv2.LINE_AA)

    pink = (234, 53, 151)
    blue = (43, 55, 193)
    black = (14, 12, 20)
    r = _rng(347)
    yy, xx = np.mgrid[:720:4, :740:4]
    noise = (
        r.random(xx.shape)
        < np.clip(1.0 - np.hypot(xx - 285, yy - 345) / 350, 0, 1) ** 1.4
    )
    dots = img[:720, :740:4][::4].copy()
    dots[noise & (yy < 390)] = (51, 67, 123)
    dots[noise & (yy >= 390)] = (157, 82, 129)
    img[:720, :740] = cv2.resize(dots, (740, 720), interpolation=cv2.INTER_NEAREST)
    rx = key([1800, 1380, 1040, 690, 400, 170, 90])
    cv2.circle(
        img, (rx, key([735, 700, 680, 652, 625, 602, 580])), 225, blue, 95, cv2.LINE_AA
    )
    if k < 6:
        cv2.ellipse(img, (rx, 700), (230, 230), -15, -105, 120, pink, 84, cv2.LINE_AA)
    if k >= 3:
        for n in range(3):
            cut(
                [(0, 0), (155, 0), (344, 207), (155, 410), (0, 410), (178, 207)],
                blue,
                key([0, 980, 720, 500, 260, -60, -220]) + n * 244,
                key([226, 226, 216, 95, 9, 0, 0]),
            )
    else:
        img[152:176, :1010] = (246, 155, 206)
    if k < 7:
        x = key([410, 715, 1310, 1610, 1650, 1650, 1650])
        cut([(0, -80), (1070, -80), (980, 102), (425, 224)], pink, x)
    else:
        cut(
            [(0, 0), (790, 0), (790, 1010), (330, 775)],
            pink,
            key([0, 0, 0, 1530, 1580, 1730, 1750]),
        )
    if k < 5:
        img = cv2.GaussianBlur(img, (0, 0), 21, sigmaY=8)
    wx0, wy0 = key([76, 90, 96, 106, 113, 116, 140]), 220
    ww, wh = 640, 384
    wy, wx = np.mgrid[0:wh, 0:ww].astype("f")
    ang = np.arctan2(wy - 185, wx - 335)
    fold = np.maximum(0, np.sin(ang * 9.0 + k * 0.37 + 1.6 * np.sin(ang * 4))) ** 3
    fold += 0.45 * np.maximum(0, np.cos(ang * 32 + k)) ** 28
    if k == 4:
        fold *= 0.07
    img[wy0 : wy0 + wh, wx0 : wx0 + ww] = np.minimum(
        255, np.array([5, 7, 42]) + fold[..., None] * [23, 38, 101]
    ).astype("uint8")
    if 1 <= k <= 4:
        img[120:220, 95:247] = blue
    # Sweep in two interlocked angular outlines. Their streaks fade as they settle.
    bx = key([1650, 1380, 1130, 786, 440, 300, 110])
    by = key([-300, -108, 0, 0, 80, 130, 100])
    angle = math.radians(key([70, 35, 7, -20, -4, 20, 20]))
    rot = np.array(
        [[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]]
    )
    blade = np.array(
        [
            (0, 180),
            (255, 81),
            (474, 100),
            (587, 34),
            (960, 63),
            (1015, 145),
            (841, 264),
            (544, 275),
            (800, 224),
            (854, 107),
            (521, 120),
            (482, 223),
            (270, 229),
            (114, 286),
            (0, 231),
        ]
    )
    blade = (blade - [490, 180]) @ rot + [490, 180]
    under = img.copy()
    cut(blade, black, bx + 96, by - 25)
    img = cv2.addWeighted(img, 0.31, under, 0.69, 0)
    cut(blade, black, bx, by)
    cut(
        [(0, 0), (398, -60), (714, 64), (948, 90), (829, 177), (143, 187), (12, 108)]
        @ rot,
        blue,
        key([1480, 1350, 1210, 801, 376, 142, 36]),
        key([480, 386, 427, 670, 870, 913, 873]),
    )
    if k <= 5:
        img = cv2.GaussianBlur(img, (0, 0), 11, sigmaY=4)
    _draw_wavy_checker(
        img,
        key([2010, 1740, 1390, 1010, 735, 505, 456]),
        key([415, 450, 568, 690, 755, 849, 875]),
        330,
        key([-25, -25, 0, 28, 38, 0, 0]),
        (235, 74, 156),
        (248, 243, 246),
        phase=f * 0.15,
        freq=7,
        striped=k < 10,
    )
    y = key([222, 380, 508, 635, 727, 825, 837])
    x = key([1380, 955, 797, 534, 323, 55, 11])
    img[y : y + 33, x : x + 910] = black
    if k >= 14:
        img[719:802, 1420:1560] = black
    if k <= 5:
        img = cv2.GaussianBlur(img, (0, 0), max(1, 15 - k * 3), sigmaY=3)

    if f >= 367:
        r = _rng(f * 37)
        for _ in range(180):
            px = int(r.integers(0, W - 24))
            py = int(r.integers(0, H - 24))
            col = (28, 36, 165) if r.random() < 0.5 else (188, 108, 138)
            cv2.rectangle(img, (px, py), (px + 18, py + 18), col, -1)
    return img


def _render_pink_wireframe_tiles(f: int) -> np.ndarray:
    img = _paper_bg()
    _draw_tech_grid(img, color=(174, 168, 178), seed=378)
    t = (f - 369) * 0.18

    rose_bg = (168, 86, 122)
    boxes = [
        (0, 115, W, 315),
        (0, 350, 580, 610),
        (615, 350, 1360, 610),
        (1395, 350, W, 610),
        (0, 650, 420, 990),
        (890, 650, 1820, 990),
    ]
    for idx, (x0, y0, x1, y1) in enumerate(boxes):
        bw, bh = x1 - x0, y1 - y0
        if idx == 0:
            cv2.rectangle(img, (x0, y0), (x1, y1), rose_bg, -1)
            r = _rng(f * 13 + 7)
            for sy in range(y0, y1, 3):
                c_add = int(r.integers(-28, 44))
                col = (
                    int(np.clip(rose_bg[0] + c_add, 0, 255)),
                    int(np.clip(rose_bg[1] + c_add, 0, 255)),
                    int(np.clip(rose_bg[2] + c_add, 0, 255)),
                )
                cv2.line(img, (x0, sy), (x1, sy), col, 2)
        else:
            # Dense glowing geometric wireframe web with bright additive intersections (REF 378)
            tile = np.full((bh, bw, 3), rose_bg, dtype=np.float32)
            web = np.zeros((bh, bw), dtype=np.float32)
            r = _rng(378 + idx * 17)
            # Two symmetric convergence hubs per tile
            hubs = [(int(bw * 0.34), int(bh * 0.62)), (int(bw * 0.66), int(bh * 0.62))]
            for hx, hy in hubs:
                for k in range(34):
                    ang = (k / 34.0) * math.pi * 2.0 + t * 0.25 + idx * 0.5
                    ex = int(hx + math.cos(ang) * bw * 0.85)
                    ey = int(hy + math.sin(ang) * bh * 0.95)
                    cv2.line(web, (hx, hy), (ex, ey), 0.55, 1, cv2.LINE_AA)
            # Cross-chords for crystalline mesh feel
            for _ in range(28):
                p1 = (int(r.integers(0, bw)), int(r.integers(0, bh)))
                p2 = (int(r.integers(0, bw)), int(r.integers(0, bh)))
                cv2.line(web, p1, p2, 0.35, 1, cv2.LINE_AA)
            glow = cv2.GaussianBlur(web, (15, 15), 0)
            lum = np.clip(web * 0.85 + glow * 1.45, 0.0, 1.0)[..., None]
            tile = tile + np.array([115.0, 145.0, 128.0]) * lum
            img[y0:y1, x0:x1] = np.clip(tile, 0, 255).astype(np.uint8)
            cv2.rectangle(img, (x0, y0), (x1, y1), (209, 213, 212), 4)

    cv2.rectangle(img, (520, 690), (775, 935), (14, 16, 20), -1)
    _draw_grad_rect(img, 1580, 95, 1745, 260, (82, 232, 168), (242, 128, 178))
    cv2.rectangle(img, (1180, 775), (1380, 805), (238, 240, 242), -1)

    if f <= 371:
        r = _rng(f * 29)
        mask = r.random((H // 18, W // 18)) < (0.65 - (f - 369) * 0.2)
        m_up = (
            cv2.resize(mask.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
            > 0
        )
        img[m_up] = PAPER
    return img


def _render_yellow_mosaic_and_emerald(f: int) -> np.ndarray:
    if f == 386:
        return np.full((H, W, 3), [56, 60, 194], dtype=np.uint8)
    if f in (400, 401):
        # Two exposures of the next burst register on the dark ground first.
        scale = 32 if f == 400 else 15
        h, w = H // scale, W // scale
        y, x = np.mgrid[:h, :w].astype("f") * scale
        r = _rng(871 + f)
        img = np.full((h, w, 3), [35, 35, 38], dtype=np.float32)
        d = ((x - 705) / 430) ** 2 + ((y - 240) / 490) ** 2
        ink = np.exp(-d * 1.45) * (r.random((h, w)) > 0.4)
        img += ink[..., None] * np.array([164, 76, 189])
        dx, dy = x - 905, y - 480
        angle = np.arctan2(dy, dx)
        rays = np.zeros_like(x)
        for a in (-2.3, -1.86, -1.54, -0.48, -0.1, 0.41, 0.59, 0.76, 1.83, 3.12):
            rays += np.exp(-np.square(np.sin(angle - a) * 10) * 2) * (
                dx * np.cos(a) + dy * np.sin(a) > 0
            )
        radius = np.hypot(dx, dy)
        rays = np.clip(
            (rays + 0.6) * np.exp(-((radius / (335 if f == 400 else 445)) ** 2))
            + np.exp(-((radius / 130) ** 2)),
            0,
            1,
        )
        rays += 0.6 * np.exp(-(((x - 1570) / 198) ** 2) - ((y - 700) / 155) ** 2)
        img += rays[..., None] * np.array([-5, 112, 152])
        img = cv2.resize(
            np.clip(img, 0, 255).astype("uint8"),
            (W, H),
            interpolation=cv2.INTER_NEAREST,
        )
        for x0, y0, x1, y1 in [(995, 55, 1240, 215), (700, 863, 790, 1010)]:
            cv2.rectangle(img, (x0, y0), (x1, y1), (10, 141, 186), -1)
        cv2.rectangle(img, (1050, 573), (1190, 615), (180, 214, 228), -1)
        if f == 401:
            _draw_grad_rect(img, 1600, 580, 1750, 723, (9, 131, 103), (111, 67, 100))
        _glitch_slices(img, f * 17, count=6, max_shift=20)
        return img

    if f <= 393:
        base = _render_pink_wireframe_tiles(384)
        yellow = np.full_like(base, (226, 236, 42))
        mix = cv2.addWeighted(base, 0.55, yellow, 0.45, 0)
        out = _mosaic_glitch(
            mix, f * 71, block=28 if f <= 389 else 36, chroma_boost=1.3
        )
        if f >= 390:
            cv2.rectangle(out, (120, 620), (380, 860), (222, 22, 34), -1)
            cv2.rectangle(out, (680, 260), (1080, 560), (54, 218, 68), -1)
            cv2.rectangle(out, (1140, 320), (1540, 740), (228, 42, 46), -1)
        return out

    img = _paper_bg()
    _draw_tech_grid(img, color=(166, 174, 172), seed=399)
    paper_t = tuple(int(c) for c in PAPER)

    if f == 394:
        cv2.ellipse(
            img, (540, 560), (96, 96), 0, 30, 320, (18, 20, 24), 26, cv2.LINE_AA
        )
        smear = np.array(
            [[1280, 0], [1920, 0], [1920, 1080], [1460, 1080], [1220, 520]], np.int32
        )
        cv2.fillPoly(img, [smear], (34, 42, 40))
        img = cv2.GaussianBlur(img, (31, 5), 0)
        small = cv2.resize(img, (160, 90), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)

    if f == 395:
        cv2.ellipse(
            img, (530, 550), (210, 210), 0, 30, 320, (16, 18, 22), 52, cv2.LINE_AA
        )
        slab = np.array([[1180, 0], [1640, 0], [1080, 1080], [640, 1080]], np.int32)
        cv2.fillPoly(img, [slab], (28, 34, 32))
        cv2.rectangle(img, (1120, 460), (1780, 920), (22, 82, 64), -1)
        img = cv2.GaussianBlur(img, (45, 7), 0)
        small = cv2.resize(img, (240, 135), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)

    cv2.ellipse(img, (430, 540), (330, 330), 0, 32, 325, (14, 16, 20), -1, cv2.LINE_AA)
    cv2.circle(img, (430, 540), 230, paper_t, -1, cv2.LINE_AA)

    gx0, gy0, gx1, gy1 = 760, 220, 1650, 860
    gh, gw = gy1 - gy0, gx1 - gx0
    win = np.full((gh, gw, 3), [10, 36, 28], dtype=np.float32)
    acc = np.zeros((gh, gw), dtype=np.float32)
    t = (f - 394) * 0.45
    for k in range(28):
        cx = int(gw * 0.55 + 150 * math.sin(k * 0.7 + t))
        cy = int(gh * 0.56 + 130 * math.cos(k * 0.9 - t))
        rx = 55 + (k % 5) * 34
        ry = 40 + ((k + 2) % 4) * 30
        cv2.ellipse(acc, (cx, cy), (rx, ry), k * 25, 0, 270, 0.45, 2, cv2.LINE_AA)
    glow = cv2.GaussianBlur(acc, (31, 31), 0)
    l_em = np.clip(acc * 0.9 + glow * 2.2, 0.0, 1.0)[..., None]
    win += np.array([75.0, 235.0, 172.0]) * l_em
    img[gy0:gy1, gx0:gx1] = np.clip(win, 0, 255).astype(np.uint8)

    p = (f - 396) / 3.0
    slab = np.array(
        [
            [int(1140 - 820 * p), int(40 + 380 * p)],
            [int(1460 - 520 * p), int(160 + 490 * p)],
            [int(480 - 340 * p), int(920 - 110 * p)],
            [int(180 - 180 * p), int(680 - 200 * p)],
        ],
        np.int32,
    )
    cv2.fillPoly(img, [slab], (14, 16, 18))
    if f == 396:
        img = cv2.GaussianBlur(img, (15, 5), 0)
    cv2.rectangle(img, (1520, 95), (1655, 220), (88, 232, 174), -1)
    cv2.rectangle(img, (820, 835), (960, 945), (84, 228, 170), -1)
    return img


def _render_cyan_starburst_type(f: int) -> np.ndarray:
    t = (f - 402) / 12.0
    out = _paper_bg()
    _draw_tech_grid(out, color=(154, 166, 202), seed=411)

    # Purple-magenta stipple mist in upper-left quadrant (REF 411)
    rw, rh = 960, 540
    r = _rng(408)
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    sp_dist = np.sqrt(((xx / rw - 0.36) * 1.55) ** 2 + (yy / rh - 0.28) ** 2)
    sp_prob = np.clip((0.38 - sp_dist) * 1.65, 0.0, 0.78)
    sp_mask = r.random((rh, rw)) < sp_prob
    sp_up = (
        cv2.resize(sp_mask.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
        > 0
    )
    out[sp_up] = (158, 86, 182)

    # Crisp angular geometric rays (bold razor wedges in royal blue & cyan like REF 411)
    cx, cy = int(W * 0.50), int(H * 0.48)
    scale = 0.65 + 0.55 * min(1.0, t * 1.35)
    ray_specs = [
        (-1.32, 0.068, 920, (44, 72, 222)),
        (-0.92, 0.042, 860, (44, 72, 222)),
        (-0.56, 0.036, 780, (44, 72, 222)),
        (-2.22, 0.048, 860, (66, 198, 242)),
        (0.68, 0.052, 920, (44, 72, 222)),
        (1.04, 0.044, 860, (66, 198, 242)),
        (1.42, 0.058, 900, (66, 198, 242)),
        (2.05, 0.048, 880, (66, 198, 242)),
        (2.58, 0.038, 800, (66, 198, 242)),
    ]
    for ang, spread, length, col in ray_specs:
        ray_length = int(length * scale)
        perp = ang + math.pi * 0.5
        base_w = 24.0 + spread * 420.0
        p1 = (int(cx + math.cos(perp) * base_w), int(cy + math.sin(perp) * base_w))
        p2 = (
            int(cx + math.cos(ang - spread * 0.35) * ray_length),
            int(cy + math.sin(ang - spread * 0.35) * ray_length),
        )
        p3 = (
            int(cx + math.cos(ang + spread * 0.35) * ray_length),
            int(cy + math.sin(ang + spread * 0.35) * ray_length),
        )
        p4 = (int(cx - math.cos(perp) * base_w), int(cy - math.sin(perp) * base_w))
        cv2.fillPoly(out, [np.array([p1, p2, p3, p4], np.int32)], col, cv2.LINE_AA)

    core_pts = []
    for k in range(16):
        a = (k / 16.0) * 2.0 * math.pi + 0.15
        rad = (155 + (115 if k % 3 == 0 else (35 if k % 2 == 0 else -25))) * scale
        core_pts.append([int(cx + math.cos(a) * rad), int(cy + math.sin(a) * rad)])
    cv2.fillPoly(out, [np.array(core_pts, np.int32)], (58, 194, 242), cv2.LINE_AA)

    splash = np.array(
        [[0, 860], [260, 680], [390, 780], [240, 1080], [0, 1080]], np.int32
    )
    cv2.fillPoly(out, [splash], (72, 198, 238))
    _draw_grad_rect(out, 320, 240, 560, 278, (186, 134, 212), (218, 184, 224))

    if f >= 407:
        _draw_cyber_text(
            out,
            "0x9C 1100",
            cx=985,
            cy=705,
            glyph_w=134,
            glyph_h=178,
            gap=22,
            color=(44, 68, 216),
            mirror_x=False,
            slice_seed=f,
        )
    return out


def _render_teal_viewport(f: int) -> np.ndarray:
    if f == 415:
        return np.full((H, W, 3), [224, 88, 52], dtype=np.uint8)

    img = _paper_bg()
    _draw_tech_grid(img, color=(158, 178, 176), seed=418)
    _draw_terminal_text(
        img,
        ["> map --letters --cols 96", "[090/ B_"],
        135,
        865,
        size=18,
        color=(42, 48, 50),
    )

    vx0, vy0, vx1, vy1 = 550, 230, 1460, 760
    cv2.rectangle(img, (vx0, vy0), (vx1, vy1), (20, 26, 30), -1)
    _draw_grad_rect(img, vx0, vy0, vx0 + 420, vy1, (72, 82, 88), (18, 24, 28))
    ucx, ucy = 960 + (f - 418) * 14, 465
    for k in range(36):
        ang = k * (2.0 * math.pi / 36.0) + (f - 416) * 0.1
        length = 95 + (k % 3) * 48
        ex = int(ucx + math.cos(ang) * length)
        ey = int(ucy + math.sin(ang) * length)
        cv2.line(img, (ucx, ucy), (ex, ey), (10, 14, 16), 4, cv2.LINE_AA)
    cv2.circle(img, (ucx, ucy), 56, (10, 14, 16), -1, cv2.LINE_AA)

    teal = (52, 186, 174)
    dark_teal = (30, 88, 84)
    cv2.rectangle(img, (570, 625), (1610, 1080), teal, -1)
    cv2.rectangle(img, (1430, 225), (1610, 1080), teal, -1)
    cv2.rectangle(img, (vx0, vy0), (vx1, 670), (0, 0, 0), 2)
    arm = np.array(
        [
            [180, 390],
            [420, 310],
            [480, 420],
            [340, 560],
            [640, 1080],
            [580, 1080],
            [280, 580],
        ],
        np.int32,
    )
    cv2.fillPoly(img, [arm], dark_teal)
    cv2.rectangle(img, (480, 115), (1120, 142), dark_teal, -1)
    return img


# ==============================================================================
# 5. f421-445: Glossy Black Lacquer Moving Loop / Sculptural Blades (Hero #3)
# ==============================================================================


def _sd_lacquer_knot(
    px: np.ndarray, py: np.ndarray, pz: np.ndarray, t: float
) -> np.ndarray:
    """Nested, tapering bands. Leave an aperture as the outer blade rolls forward."""
    rad = np.sqrt(px * px + py * py)
    ang = np.arctan2(py, px) - t * 2.1
    wave = np.cos(ang * 2 + 0.55)
    twist = np.sin(ang * 2 + 0.55)
    rim = np.sqrt((rad - 0.92 - 0.13 * wave) ** 2 + (0.67 * pz - 0.29 * twist) ** 2) - (
        0.16 + 0.139 * wave
    )
    mid = np.sqrt(
        (rad - 0.60 + 0.058 * twist) ** 2 + (0.75 * pz - 0.22 * wave - 0.06) ** 2
    ) - (0.121 - 0.078 * wave)
    inner = np.sqrt((rad - 0.329 - 0.04 * twist) ** 2 + (pz + 0.17 * twist) ** 2) - (
        0.078 + 0.054 * wave
    )
    spoke = np.maximum(np.abs(np.sin(ang * 1.5)) * rad - 0.06, np.abs(pz + 0.09) - 0.09)
    return (
        np.minimum(
            np.minimum(inner, mid), np.minimum(rim, np.maximum(spoke, rad - 0.47))
        )
        * 0.72
    )


def _render_black_lacquer_loop(f: int) -> np.ndarray:
    t = (f - 421) / 24.0
    rw, rh = 560, 315
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    u = (xx - rw * 0.5) / (rh * 0.5)
    v = (rh * 0.5 - yy) / (rh * 0.5)

    bg_top = np.array([162.0, 188.0, 224.0], dtype=np.float32)
    bg_bot = np.array([196.0, 214.0, 238.0], dtype=np.float32)
    bg_mix = (yy / rh)[..., None]
    bg = bg_top * (1.0 - bg_mix) + bg_bot * bg_mix

    cam_dist = 2.08 - 0.28 * t
    # Roll the camera off-axis through the opening, then settle into the zoom.
    tilt = float(np.interp(f, [421, 425, 431, 437, 445], [0.55, 0.55, 0.33, 0.12, 0]))
    u = (u + 0.22 - 0.12 * t) * (0.91 - 0.22 * t)
    v = (v + 0.04) * (0.89 + 0.11 * t)
    # Fan out the bottom lip of the lacquer as it comes toward the lens.
    u += 0.53 * np.clip(-v, 0, 1) * np.clip(-u + 0.12, 0, 1) * (1 - t)
    u, v = (
        u * math.cos(tilt) + v * math.sin(tilt),
        v * math.cos(tilt) - u * math.sin(tilt),
    )
    yaw = 0.74 - 0.93 * t
    pitch = 0.39 - 0.24 * t
    cam_shift_x = -0.06 + 0.14 * t
    cam_shift_y = -0.01 - 0.02 * t

    cy_a, sy_a = math.cos(yaw), math.sin(yaw)
    cp_a, sp_a = math.cos(pitch), math.sin(pitch)

    rd_x = u
    rd_y = v
    rd_z = np.full_like(u, -1.65)
    inv_l = 1.0 / np.sqrt(rd_x * rd_x + rd_y * rd_y + rd_z * rd_z)
    rd_x *= inv_l
    rd_y *= inv_l
    rd_z *= inv_l

    def rot_vec(vx, vy, vz):
        y1 = vy * cp_a - vz * sp_a
        z1 = vy * sp_a + vz * cp_a
        x2 = vx * cy_a + z1 * sy_a
        z2 = -vx * sy_a + z1 * cy_a
        return x2, y1, z2

    rox, roy, roz = rot_vec(cam_shift_x, cam_shift_y, cam_dist)
    dx, dy, dz = rot_vec(rd_x, rd_y, rd_z)

    R_bound = 1.55
    b = rox * dx + roy * dy + roz * dz
    c = (rox * rox + roy * roy + roz * roz) - R_bound * R_bound
    disc = b * b - c
    hit_bound = disc > 0.0

    idx = np.flatnonzero(hit_bound)
    img_f = bg.copy()

    if idx.size > 0:
        dxf = dx.ravel()[idx]
        dyf = dy.ravel()[idx]
        dzf = dz.ravel()[idx]
        bf = b.ravel()[idx]
        sd = np.sqrt(disc.ravel()[idx])
        t_cur = np.maximum(0.05, -bf - sd)
        t_max = -bf + sd

        hit = np.zeros(idx.size, dtype=bool)
        active = np.ones(idx.size, dtype=bool)

        for _ in range(56):
            a_idx = np.flatnonzero(active)
            if a_idx.size == 0:
                break
            tc = t_cur[a_idx]
            px = rox + dxf[a_idx] * tc
            py = roy + dyf[a_idx] * tc
            pz = roz + dzf[a_idx] * tc
            dist = _sd_lacquer_knot(px, py, pz, t)
            newly_hit = dist < 0.004
            hit[a_idx[newly_hit]] = True
            tc_next = tc + dist * 0.85
            t_cur[a_idx] = tc_next
            active[a_idx[newly_hit | (tc_next > t_max[a_idx])]] = False

        h_idx = np.flatnonzero(hit)
        if h_idx.size > 0:
            th = t_cur[h_idx]
            px = rox + dxf[h_idx] * th
            py = roy + dyf[h_idx] * th
            pz = roz + dzf[h_idx] * th

            eps = 0.003
            d1 = _sd_lacquer_knot(px + eps, py - eps, pz - eps, t)
            d2 = _sd_lacquer_knot(px - eps, py - eps, pz + eps, t)
            d3 = _sd_lacquer_knot(px - eps, py + eps, pz - eps, t)
            d4 = _sd_lacquer_knot(px + eps, py + eps, pz + eps, t)
            nx = d1 - d2 - d3 + d4
            ny = -d1 - d2 + d3 + d4
            nz = -d1 + d2 - d3 + d4
            inv_n = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
            nx *= inv_n
            ny *= inv_n
            nz *= inv_n

            vx, vy, vz = -dxf[h_idx], -dyf[h_idx], -dzf[h_idx]
            ndotv = np.clip(nx * vx + ny * vy + nz * vz, 0.0, 1.0)
            rx = 2.0 * ndotv * nx - vx
            ry = 2.0 * ndotv * ny - vy
            rz = 2.0 * ndotv * nz - vz

            fresnel = 0.045 + 0.92 * ((1.0 - ndotv) ** 3.8)
            sky_dome = np.clip((ry + 0.12) * 1.4, 0.0, 1.0)
            s1 = np.clip(rx * -0.45 + ry * 0.72 + rz * 0.52, 0.0, 1.0)
            spec1 = (s1**32) * 1.15 + (s1**8) * 0.20
            s2 = np.clip(rx * 0.76 + ry * 0.34 + rz * 0.55, 0.0, 1.0)
            spec2 = (s2**38) * 0.92 + (s2**10) * 0.14
            ao = np.clip(0.32 + 0.55 * np.sqrt(px * px + py * py + pz * pz), 0.22, 1.0)

            base_col = np.array([5.0, 6.0, 14.0], dtype=np.float32)
            sky_refl = np.array([150.0, 180.0, 224.0], dtype=np.float32)
            white_spec = np.array([232.0, 242.0, 255.0], dtype=np.float32)

            shaded = (
                base_col
                + sky_refl
                * (fresnel * (0.26 + 0.68 * sky_dome))[..., None]
                * ao[..., None]
                + white_spec * (0.35 * spec1 + 0.28 * spec2)[..., None]
                + np.array([31, 40, 55]) * ((ry > 0.01) & (ry < 0.79))[..., None]
                + np.array([7, 13, 53]) * ((rx < -0.44) & (ry < 0.01))[..., None]
            )
            flat_img = img_f.reshape(-1, 3)
            flat_img[idx[h_idx]] = np.clip(shaded, 0, 255)

    out = cv2.resize(
        np.clip(img_f, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC
    )

    if f >= 436:
        dp = (f - 436) / 9.0
        dcx = int(860 - 60 * dp)
        dcy = int(1340 - 210 * dp)
        cv2.ellipse(
            out, (dcx, dcy), (680, 420), -12, 0, 360, (12, 16, 36), -1, cv2.LINE_AA
        )
        cv2.ellipse(
            out, (dcx, dcy), (680, 420), -12, 195, 290, (74, 96, 148), 5, cv2.LINE_AA
        )

    if 424 <= f <= 444:
        hx0, hy0, hx1, hy1 = 210, 436, 800, 828
        hy, hx = np.mgrid[hy0:hy1, hx0:hx1]
        stripes = ((hx + hy) % 14) < 5
        roi = out[hy0:hy1, hx0:hx1].astype(np.float32)
        roi[stripes] = roi[stripes] * 0.68 + np.array([192.0, 128.0, 212.0]) * 0.32
        out[hy0:hy1, hx0:hx1] = np.clip(roi, 0, 255).astype(np.uint8)

    if f >= 423:
        p = np.clip((f - 424) / 16, 0, 1)
        anchor = np.array([315 + p * 1000, 865 - p * 208])
        nib = np.array(
            [
                [-122, 20],
                [-69, -20],
                [-72, -98],
                [4, -119],
                [79, -228],
                [154, -186],
                [170, 12],
                [29, 137],
                [-60, 149],
                [-115, 105],
            ]
        )
        tail = np.array(
            [
                [-81, 92],
                [-72, 284],
                [57, 263],
                [231, 111],
                [231, 85],
                [355, -39],
                [355, 11],
                [276, 93],
                [275, 130],
                [67, 348],
                [-102, 377],
                [-103, 92],
            ]
        )
        pink_mask = np.zeros((H, W), np.uint8)
        angle = 1.85 * (1 - p)
        sn, cs = math.sin(angle), math.cos(angle)
        for polygon in [nib, tail]:
            pts = polygon @ np.array([[cs, sn], [-sn, cs]]) + anchor
            cv2.fillPoly(pink_mask, [pts.astype(np.int32)], 255)
        blur = int(2 + 17 * (1 - p))
        pink_mask = cv2.GaussianBlur(pink_mask, (blur * 6 + 1, blur * 2 + 1), 0)
        pm = (pink_mask.astype("f") / 255)[..., None] * 0.95
        out = np.clip(out * (1 - pm) + np.float32([247, 39, 155]) * pm, 0, 255).astype(
            np.uint8
        )
        if f in (424, 425, 426, 427, 428):
            cv2.rectangle(out, (1370, 215), (1520, 365), (244, 38, 153), -1)
        if f in (439, 440, 441, 442, 445):
            cv2.rectangle(out, (870, 853), (1011, 887), (226, 229, 249), -1)

    _glitch_slices(out, f * 43, count=8, max_shift=28, y_range=(420, 660))

    if 426 <= f <= 435:
        cv2.rectangle(out, (1690, 110), (1920, 165), (252, 42, 148), -1)
        _draw_grad_rect(out, 1730, 285, 1920, 348, (242, 112, 162), (242, 224, 108))

    if f <= 423:
        small = cv2.resize(
            out,
            (65 + 19 * (f - 421), 37 + 11 * (f - 421)),
            interpolation=cv2.INTER_AREA,
        )
        out = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
        out = _rgb_split(out, 22, 0, -20, 0)
        for y, color in [
            (260, (94, 245, 218)),
            (742, (220, 43, 168)),
            (952, (70, 235, 192)),
        ]:
            band = out[y : y + 115]
            cv2.addWeighted(band, 0.72, np.full_like(band, color), 0.28, 0, dst=band)
        out = cv2.addWeighted(out, 0.80, np.full_like(out, (45, 78, 105)), 0.20, 0)
    if f >= 438:
        scale = 1 + 0.55 * ((f - 437) / 8) ** 2
        mat = cv2.getRotationMatrix2D((960, 540), 0, scale)
        out = cv2.warpAffine(out, mat, (W, H))
    if f == 445:
        cv2.ellipse(out, (1630, 1460), (780, 800), -15, 0, 360, (4, 8, 41), -1)
        cv2.line(out, (1255, 1060), (1670, 817), (242, 38, 151), 65)
        small = cv2.resize(out, (80, 45), interpolation=cv2.INTER_AREA)
        out = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
    return out


# ==============================================================================
# 6. f446-457: Clean Paper Pause -> Minimal Glitch -> Dark Forest Glitch Flash
# ==============================================================================


def _render_paper_pause(f: int) -> np.ndarray:
    if f in (456, 457):
        r = _rng(f * 89)
        img = np.full((H, W, 3), [52, 82, 42], dtype=np.uint8)
        for _ in range(110):
            x0 = int(r.integers(0, W - 140))
            y0 = int(r.integers(0, H - 90))
            x1 = x0 + int(r.integers(24, 220))
            y1 = y0 + int(r.integers(14, 110))
            col = [(212, 32, 112), (42, 178, 62), (18, 32, 18), (128, 212, 64)][
                int(r.integers(0, 4))
            ]
            cv2.rectangle(img, (x0, y0), (x1, y1), col, -1)
        return _mosaic_glitch(img, f * 19, block=18, chroma_boost=0.8)

    img = _paper_bg()
    _draw_tech_grid(img, color=(184, 188, 188), seed=447)

    if f <= 448:
        _draw_grad_rect(img, 690, 370, 975, 550, (124, 232, 198), (234, 152, 182))
        _draw_grad_rect(img, 1020, 210, 1460, 410, (162, 242, 206), (206, 226, 214))
        cv2.rectangle(img, (1120, 420), (1220, 475), (18, 42, 26), -1)
        cv2.rectangle(img, (680, 810), (720, 845), (18, 20, 22), -1)
        cv2.rectangle(img, (750, 860), (795, 892), (18, 20, 22), -1)
        cv2.rectangle(img, (1380, 740), (1425, 860), (18, 20, 22), -1)
        return img

    # Rich metallic-glass emerald refraction top strip (REF 453)
    sx0, sy0, sx1, sy1 = 140, 0, 1660, 218
    sh, sw = sy1 - sy0, sx1 - sx0
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    u = (xx - sw * 0.55) / sh
    v = (yy - sh * 0.5) / sh
    rad = np.sqrt(u * u + v * v) + 1e-4
    ang = np.arctan2(v, u)
    ph = (f - 449) * 0.35
    refract = np.sin(rad * 14.0 - ang * 3.0 + ph) * np.cos(
        u * 6.0 + np.sin(v * 8.0) * 1.8
    )
    spec = np.clip(refract, 0.0, 1.0) ** 2.2
    strip = np.zeros((sh, sw, 3), dtype=np.float32)
    strip[:, :, 0] = 36.0 + 135.0 * spec + 45.0 * np.clip(-refract, 0, 1)
    strip[:, :, 1] = 108.0 + 135.0 * (0.5 + 0.5 * refract)
    strip[:, :, 2] = 88.0 + 115.0 * spec
    strip_u8 = _rgb_split(np.clip(strip, 0, 255).astype(np.uint8), 8, 0, -8, 0)
    img[sy0:sy1, sx0:sx1] = strip_u8
    cv2.rectangle(img, (sx0, sy0), (sx1, sy1), (22, 34, 28), 4)

    cv2.rectangle(img, (0, 218), (1760, 315), (154, 246, 202), -1)
    cv2.rectangle(img, (0, 445), (1080, 560), (168, 246, 210), -1)
    _draw_wavy_checker(
        img,
        1140,
        910,
        275,
        14.0,
        (228, 232, 230),
        (54, 58, 60),
        phase=f * 0.4,
        freq=9.5,
    )
    cv2.rectangle(img, (720, 820), (775, 1020), (16, 18, 20), -1)
    cv2.rectangle(img, (1480, 740), (1545, 980), (16, 18, 20), -1)
    _draw_grad_rect(img, 450, 920, 710, 1020, (124, 236, 198), (236, 148, 178))
    return img


# ==============================================================================
# 7. f458-476: Waving Iridescent Flag -> Acid Yellow Flash -> Blush Pink Dissolve
# ==============================================================================


def _render_waving_flag(f: int) -> np.ndarray:
    if f in (472, 473):
        img = _render_waving_flag(f - 2)
        img = cv2.transform(
            img, np.float32([[1, 0, 0, 4], [0, 1, 0, 10], [0, 0, 0.23, 0]])
        )
        cv2.polylines(
            img,
            [np.int32([[1570, 290], [1490, 437], [1504, 591], [1644, 400]])],
            False,
            (184, 10, 19),
            31,
            cv2.LINE_AA,
        )
        return img

    is_pink_end = f >= 474
    bg_col = (
        np.array([204.0, 174.0, 182.0], dtype=np.float32) if is_pink_end else PAPER_F
    )
    t = (f - 458) / 14.0

    rw, rh = 960, 540
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    xn, yn = xx / rw, yy / rh
    sub = np.broadcast_to(bg_col, (rh, rw, 3)).copy()

    u = (xn - 0.015) / 0.75
    amp = 0.038 + 0.052 * np.clip(u, 0.0, 1.0)
    wave_y = amp * np.sin(u * 10.2 - t * 4.0) + 0.022 * np.cos(u * 15.5 - t * 6.5)
    wave_x = 0.018 * np.sin((yn - 0.5) * 8.5 + u * 4.8 - t * 5.0)
    v = (yn - (0.21 + wave_y)) / (0.64 + 0.04 * np.cos(u * 5.0 - t * 4.0))
    u_w = u + wave_x
    in_flag = (u_w >= 0.0) & (u_w <= 1.0) & (v >= 0.0) & (v <= 1.0)

    slope = np.cos(u * 10.2 - t * 4.0) * 0.65 + np.sin(u * 15.5 - t * 6.5) * 0.35
    shade = 0.80 + 0.24 * slope

    if not is_pink_end:
        # Soft acid-lime ambient glow spilling off the left edge onto paper (REF 465)
        glow_l = np.exp(-(((xn - 0.07) / 0.14) ** 2 + ((yn - 0.56) / 0.34) ** 2)) * 0.65
        sub = sub * (1.0 - glow_l[..., None] * 0.55) + np.array(
            [208.0, 248.0, 54.0]
        ) * (glow_l[..., None] * 0.65)

        c_lime = np.array([174.0, 242.0, 52.0])
        c_amber = np.array([232.0, 168.0, 62.0])
        c_coral = np.array([218.0, 108.0, 102.0])
        c_cyan = np.array([72.0, 218.0, 196.0])
        c_mag = np.array([216.0, 78.0, 178.0])

        w1 = np.clip(1.0 - u_w * 2.1, 0.0, 1.0)
        w2 = np.exp(-(((u_w - 0.42) / 0.30) ** 2))
        w3 = np.exp(-(((u_w - 0.72) / 0.25) ** 2))
        w4 = np.clip((u_w - 0.76) * 3.5, 0.0, 1.0)
        flag_col = (
            c_lime * w1[..., None]
            + c_amber * w2[..., None]
            + c_coral * w3[..., None]
            + c_cyan
            * (0.48 * np.clip(np.sin(u_w * 11.0 + v * 5.0 + t * 3.0), 0, 1))[..., None]
            + c_mag
            * (0.58 * w4 + 0.32 * np.clip(np.cos(v * 7.0 - u_w * 6.0), 0, 1))[..., None]
        )
        w_sum = np.maximum(1.0, w1 + w2 + w3 + w4)
        flag_col = (flag_col / w_sum[..., None]) * shade[..., None]

        # Vertical chromatic glitch streaks on right half (REF 465)
        r = _rng(f * 23 + 7)
        v_streak = r.normal(0.0, 32.0, size=(1, rw, 3)).astype(np.float32)
        v_streak = cv2.GaussianBlur(v_streak, (5, 1), 0)
        right_mix = np.clip((u_w - 0.38) * 1.8, 0.0, 1.0)[..., None]
        flag_col += (
            v_streak * right_mix * (0.55 + 0.55 * np.clip((f - 461) / 8.0, 0.0, 1.0))
        )

        # Chromatic cyan/magenta fringe along bottom & right edges
        bot_fringe = np.exp(-(((v - 0.96) / 0.05) ** 2)) * in_flag
        flag_col = flag_col * (1.0 - bot_fringe[..., None] * 0.55) + np.array(
            [152.0, 118.0, 245.0]
        ) * (bot_fringe[..., None] * 0.65)

        edge_a = np.clip(
            np.minimum(np.minimum(u_w, 1.0 - u_w), np.minimum(v, 1.0 - v)) / 0.035,
            0.0,
            1.0,
        )
        alpha = edge_a * in_flag.astype(np.float32) * 0.94
        sub = (
            sub * (1.0 - alpha[..., None])
            + np.clip(flag_col, 0, 255) * alpha[..., None]
        )
    else:
        r = _rng(f * 47)
        edge_a = np.clip(
            np.minimum(np.minimum(u_w, 1.0 - u_w), np.minimum(v, 1.0 - v)) / 0.08,
            0.0,
            1.0,
        )
        stipple = (r.random((rh, rw)) < edge_a * 0.72) & in_flag
        sub[stipple] = np.array([154.0, 74.0, 118.0]) * shade[stipple][..., None]

    out = cv2.resize(
        np.clip(sub, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC
    )

    if not is_pink_end:
        # Pull a bundle of registration lines across the same undulating surface.
        ink = out.copy()
        rng = _rng(917)
        for i in range(144):
            a = np.linspace(0, 1, 36, dtype="f")
            b = rng.uniform(0.0, 1.0) + 0.038 * np.sin(12 * a + 3 * t + i)
            if i < 94:
                a, b = b, a
            x = 28 + a * 1440 - 35 * np.sin((b - 0.45) * 6 + a * 4.8 - t * 5)
            y = 1080 * (
                0.21
                + (0.038 + 0.052 * a) * np.sin(a * 10.2 - t * 4)
                + 0.022 * np.cos(a * 15.5 - t * 6.5)
                + b * (0.64 + 0.04 * np.cos(a * 5 - t * 4))
            )
            y += 53 * np.sin(a * 11 + 3 * b + t * 4) * np.sin(b * 5) + rng.normal(
                0, 6, len(x)
            )
            x += 48 * np.cos(a * 13 + b * 9 - t * 3) * np.sin(b * 6)
            points = np.int32(np.column_stack((x, y)))
            color = [(60, 22, 19), (92, 0, 83), (13, 124, 75), (72, 43, 83)][i % 4]
            cv2.polylines(ink, [points], False, color, 1 if i % 5 else 3, cv2.LINE_AA)
        out = cv2.addWeighted(
            out, 0.58 if f < 468 else 0.39, ink, 0.42 if f < 468 else 0.61, 0
        )
        if f <= 461:
            out[0:410, 150:1680] = cv2.addWeighted(
                out[:410, 150:1680],
                0.61,
                np.full_like(out[:410, 150:1680], (12, 255, 218)),
                0.5,
                0,
            )
            for x in (655, 1290, 1610):
                for row in range(5):
                    cv2.rectangle(
                        out,
                        (x, 694 + row * 51),
                        (x + 126, 718 + row * 51),
                        (22, 212, 183),
                        -1,
                    )
        # Chaotic tangled angular crystal/sketch facets inside right half of flag (REF 465)
        r = _rng(465 + (f - 458) // 2)
        for _ in range(103):
            x0 = int(r.integers(310, 1430))
            y0 = int(r.integers(250, 860))
            pts = np.array(
                [
                    [x0, y0],
                    [x0 + int(r.integers(-110, 110)), y0 + int(r.integers(-95, 95))],
                    [x0 + int(r.integers(-110, 110)), y0 + int(r.integers(-95, 95))],
                ],
                np.int32,
            )
            col = [(64, 58, 72), (186, 48, 128), (48, 172, 164)][int(r.integers(0, 3))]
            cv2.polylines(out, [pts], True, col, 1, cv2.LINE_AA)

        _draw_tech_grid(out, color=(168, 152, 182), seed=465)
        _draw_terminal_text(
            out,
            [
                "> map --letters --cols 96",
                f"frame {47 + (f - 458):04d}/0048  ok",
                "0x3B F5#1_",
            ],
            75,
            85,
            size=19,
            color=(52, 54, 58),
            accent_last=(208, 34, 48),
        )
        ry_off = int(28 * math.sin(t * 5.0))
        ribbon = np.array(
            [
                [1540, 285 + ry_off],
                [1645, 225 + ry_off],
                [1675, 365 + ry_off],
                [1595, 515 + ry_off],
                [1680, 610 + ry_off],
                [1560, 710 + ry_off],
                [1515, 620 + ry_off],
                [1590, 485 + ry_off],
            ],
            np.int32,
        )
        cv2.fillPoly(out, [ribbon], (244, 32, 138))
        if 461 <= f <= 467:
            cv2.rectangle(out, (460, 210), (528, 430), (62, 248, 72), -1)
        out = _rgb_split(out, 5, 0, -5, 0)
    else:
        ink = _render_waving_flag(470 + f % 2)
        halftone = (np.arange(H)[:, None] % 8 + np.arange(W)[None, :] % 8) < 4
        out = cv2.addWeighted(
            out,
            0.45,
            cv2.transform(
                ink, np.float32([[0.34, 0, 0, 130], [0, 0.4, 0, 59], [0, 0, 0.3, 99]])
            ),
            0.55,
            0,
        )
        out[halftone] = (143, 53, 111)
        _glitch_slices(out, f * 21, count=36, max_shift=180, y_range=(82, 895))
    return out


# ==============================================================================
# Main Deterministic Dispatcher
# ==============================================================================


def render(f: int) -> np.ndarray:
    """Render absolute frame f (232..476 inclusive) -> uint8 RGB (1080, 1920, 3)."""
    f = int(f)
    if f <= 251:
        return _render_circles_phase(f)
    if f <= 280:
        return _render_star_chrome(f)
    if f <= 287:
        return _render_burgundy_block(f)
    if f <= 295:
        return _render_acid_yellow_text(f)
    if f <= 301:
        return _render_dither_to_dark(f)
    if f <= 308:
        return _render_c_ring_magenta(f)
    if f <= 325:
        return _render_glitch_cascade(f)
    if f <= 343:
        return _render_radial_starburst(f)
    if f <= 368:
        return _render_collage_phase(f)
    if f <= 385:
        return _render_pink_wireframe_tiles(f)
    if f <= 401:
        return _render_yellow_mosaic_and_emerald(f)
    if f <= 414:
        return _render_cyan_starburst_type(f)
    if f <= 420:
        return _render_teal_viewport(f)
    if f <= 445:
        return _render_black_lacquer_loop(f)
    if f <= 457:
        return _render_paper_pause(f)
    return _render_waving_flag(f)
