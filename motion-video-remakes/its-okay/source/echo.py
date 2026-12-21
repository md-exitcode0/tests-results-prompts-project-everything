"""Closing kinetic sequence (frames 682-926 inclusive) for It's Okay.

Pure procedural NumPy + OpenCV renderer. Exports render(f) -> (1080, 1920, 3) uint8 RGB.
Deterministic random access, single-threaded OpenCV, no writes or cwd dependencies.
"""

from __future__ import annotations

import math
import cv2
import numpy as np

cv2.setNumThreads(1)

W, H = 1920, 1080
PAPER = np.array([210, 211, 211], dtype=np.uint8)

# Precomputed normalized coordinate grids at half resolution for fast procedural fields
HW, HH = W // 2, H // 2
_HX = np.linspace(-1.0, 1.0, HW, dtype=np.float32)
_HY = np.linspace(-1.0, 1.0, HH, dtype=np.float32)
_HXX, _HYY = np.meshgrid(_HX, _HY)


def _rng(f: int, salt: int = 0) -> np.random.Generator:
    return np.random.default_rng((int(f) * 2654435761 + salt * 97531) & 0xFFFFFFFF)


def _paper(grid: bool = True, f: int = 682) -> np.ndarray:
    img = np.empty((H, W, 3), dtype=np.uint8)
    img[:] = PAPER
    if grid:
        c = (194, 196, 196)
        for x in (160, 480, 800, 1120, 1440, 1760):
            img[:, x] = c
        for y in (135, 360, 540, 720, 945):
            img[y, :] = c
        rng = _rng(f, 11)
        for _ in range(3):
            rx = int(rng.integers(120, W - 240))
            ry = int(rng.integers(100, H - 180))
            rw = int(rng.integers(40, 180))
            rh = int(rng.integers(30, 140))
            cv2.rectangle(img, (rx, ry), (rx + rw, ry + rh), (186, 189, 190), 1)
    return img


def _crt_bg(f: int, base=(53, 56, 60), noise_amp: float = 16.0) -> np.ndarray:
    rng = _rng(f, 23)
    g = rng.normal(0.0, noise_amp, (HH, HW, 1)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST)
    if g.ndim == 2:
        g = g[:, :, None]
    out = np.empty((H, W, 3), dtype=np.float32)
    out[:, :, 0] = base[0]
    out[:, :, 1] = base[1]
    out[:, :, 2] = base[2]
    out += g
    y_idx = np.arange(H, dtype=np.float32)
    scan = (
        np.sin(y_idx * math.pi * 0.5 + (f % 4) * 0.8) * 7.5
        + np.sin(y_idx * 0.045 + f * 0.35) * 6.0
    )[:, None, None]
    out += scan
    for _ in range(18):
        sy = int(rng.integers(0, H - 4))
        sh = int(rng.integers(1, 4))
        delta = float(rng.uniform(-18, 22))
        out[sy : sy + sh] += delta
    return np.clip(out, 0, 255).astype(np.uint8)


def _rgb_split(
    img: np.ndarray, dx_r: int, dy_r: int = 0, dx_b: int = 0, dy_b: int = 0
) -> np.ndarray:
    out = img.copy()
    if dx_r or dy_r:
        out[:, :, 0] = np.roll(img[:, :, 0], (dy_r, dx_r), axis=(0, 1))
    if dx_b or dy_b:
        out[:, :, 2] = np.roll(img[:, :, 2], (dy_b, dx_b), axis=(0, 1))
    return out


def _blur_h(img: np.ndarray, k: int) -> np.ndarray:
    k = max(1, int(k) | 1)
    if k <= 1:
        return img
    return cv2.blur(img, (k, 1))


def _scan_glitch(
    img: np.ndarray,
    f: int,
    n_slices: int = 12,
    max_shift: int = 120,
    y0: int = 0,
    y1: int = H,
    salt: int = 31,
) -> np.ndarray:
    rng = _rng(f, salt)
    out = img.copy()
    for _ in range(n_slices):
        sy = int(rng.integers(y0, max(y0 + 1, y1 - 6)))
        sh = int(rng.integers(4, max(8, min(64, (y1 - sy)))))
        dx = int(rng.integers(-max_shift, max_shift + 1))
        if dx != 0:
            out[sy : sy + sh] = np.roll(out[sy : sy + sh], dx, axis=1)
    return out


def _pixel_dissolve(
    img_a: np.ndarray,
    img_b: np.ndarray,
    frac_b: float,
    block: int,
    f: int,
    salt: int = 41,
) -> np.ndarray:
    rng = _rng(f, salt)
    height, width = img_a.shape[:2]
    bh = (height + block - 1) // block
    bw = (width + block - 1) // block
    m = (rng.random((bh, bw)) < frac_b).astype(np.uint8)
    mask = cv2.resize(m, (width, height), interpolation=cv2.INTER_NEAREST)[:, :, None]
    return np.where(mask > 0, img_b, img_a)


def _accents(
    img: np.ndarray,
    f: int,
    count: int = 5,
    salt: int = 53,
    colors=((245, 75, 165), (90, 235, 185), (245, 225, 95), (20, 20, 24)),
):
    rng = _rng(f, salt)
    for _ in range(count):
        x = int(rng.integers(60, W - 160))
        y = int(rng.integers(80, H - 120))
        w = int(rng.integers(18, 95))
        h = int(rng.integers(10, 58))
        col = colors[int(rng.integers(0, len(colors)))]
        img[y : y + h, x : x + w] = col


def _checker_patch(
    img: np.ndarray,
    x0: int,
    y0: int,
    w: int,
    h: int,
    cell: int,
    c1,
    c2,
    diagonal: bool = False,
):
    x1, y1 = min(W, x0 + w), min(H, y0 + h)
    x0, y0 = max(0, x0), max(0, y0)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    if diagonal:
        pat = (((xx + yy) // cell) % 2) == 0
    else:
        pat = (((xx // cell) + (yy // cell)) % 2) == 0
    patch = img[y0:y1, x0:x1]
    patch[pat] = c1
    patch[~pat] = c2


def _striped_disc(
    img: np.ndarray,
    cx: int,
    cy: int,
    radius: int,
    angle_deg: float = -32.0,
    stripe_w: int = 16,
    c1=(115, 118, 215),
    c2=(228, 232, 245),
):
    x0, x1 = max(0, cx - radius), min(W, cx + radius)
    y0, y1 = max(0, cy - radius), min(H, cy + radius)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = xx - cx
    dy = yy - cy
    mask = (dx * dx + dy * dy) <= radius * radius
    ang = math.radians(angle_deg)
    proj = dx * math.cos(ang) + dy * math.sin(ang)
    stripes = ((np.floor(proj / stripe_w).astype(np.int32)) % 2) == 0
    region = img[y0:y1, x0:x1]
    region[mask & stripes] = c1
    region[mask & (~stripes)] = c2


def _swirl_tile(tw: int, th: int, phase: float, style: int = 0) -> np.ndarray:
    sw, sh = max(32, tw // 2), max(32, th // 2)
    x = np.linspace(-1.3, 1.3, sw, dtype=np.float32)
    y = np.linspace(-1.0, 1.0, sh, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)
    r = np.sqrt(xx * xx + yy * yy) + 1e-5
    a = np.arctan2(yy, xx)
    w1 = np.sin(r * 5.2 - a * 2.0 + phase * 1.4)
    w2 = np.cos(r * 3.6 + a * 3.0 - phase * 1.1 + w1 * 1.6)
    rib = np.abs(np.sin((w1 + w2) * 2.2 + phase * 0.7))
    spec = np.power(np.clip(1.0 - rib, 0.0, 1.0), 3.2)
    mid = np.power(np.clip(np.sin(r * 4.0 + w2 * 2.0) * 0.5 + 0.5, 0.0, 1.0), 1.4)
    tile = np.zeros((sh, sw, 3), dtype=np.float32)
    if style == 0:
        # Zoom through a turning ribbon. The same exposure repeats in each pane.
        lens = max(0.44, 1.24 - 0.16 * phase)
        u = xx * lens + 0.23 * np.sin(phase)
        v = yy * lens + 0.35 * np.cos(phase * 1.4)
        radius = np.hypot(u, v)
        angle = np.arctan2(v, u) + 1.9 * radius - 0.28 * phase
        fold = radius + 0.22 * np.sin(3 * angle + radius) + 0.12 * np.cos(2 * angle)
        edge = np.abs(np.sin(fold * 6.5 + 0.32 * phase))
        shine = np.maximum(0.0, np.cos(angle + 0.4))
        spec = np.exp(-edge * 14) * (0.35 + 0.65 * shine)
        belt = (np.sin(fold * 13 + 0.64 * phase) > 0) * np.exp(-edge * 2.5)
        mid = 0.23 * mid + belt * (0.32 + 0.5 * np.sin(angle * 2) ** 2)
        tile[:, :, 0] = 41 + 151 * mid + 225 * spec
        tile[:, :, 1] = 5 + 38 * mid + 128 * spec
        tile[:, :, 2] = 31 + 86 * mid + 163 * spec
    else:
        sym = np.abs(xx)
        lat = np.abs(
            np.sin(sym * 8.0 + yy * 5.0 + phase) * np.cos(yy * 7.0 - sym * 4.0)
        )
        edge = np.power(np.clip(1.0 - lat * 1.8, 0.0, 1.0), 2.5)
        tile[:, :, 0] = 48 + 95 * mid + 125 * edge
        tile[:, :, 1] = 22 + 45 * mid + 95 * edge
        tile[:, :, 2] = 38 + 65 * mid + 110 * edge
    tile = np.clip(tile, 0, 255).astype(np.uint8)
    return cv2.resize(tile, (tw, th), interpolation=cv2.INTER_LINEAR)


def _draw_chevrons(
    img: np.ndarray,
    x0: int,
    y0: int,
    w: int,
    h: int,
    offset: int,
    fg=(22, 22, 26),
    bg=None,
):
    if bg is not None:
        img[y0 : y0 + h, x0 : x0 + w] = bg
    cy = y0 + h // 2
    half_h = int(h * 0.44)
    thick = max(24, w // 6)
    step = int(w * 0.36)
    sub = img[y0 : y0 + h, x0 : x0 + w]
    for k in range(-1, 4):
        cx = x0 + k * step - (offset % step)
        pts = np.array(
            [
                [cx + thick, cy - half_h],
                [cx, cy],
                [cx + thick, cy + half_h],
                [cx + thick * 2, cy + half_h],
                [cx + thick, cy],
                [cx + thick * 2, cy - half_h],
            ],
            dtype=np.int32,
        )
        local_pts = pts - np.array([x0, y0], dtype=np.int32)
        cv2.fillPoly(sub, [local_pts], fg)


# ---------------------------------------------------------------------------
# SHOT 1: f682 orange-red flash
# ---------------------------------------------------------------------------
def _shot_orange_flash(f: int) -> np.ndarray:
    img = np.empty((H, W, 3), dtype=np.uint8)
    img[:] = (229, 94, 62)
    yy, xx = np.mgrid[0:HH, 0:HW]
    blob = np.exp(
        -(((xx - HW * 0.42) / (HW * 0.38)) ** 2 + ((yy - HH * 0.35) / (HH * 0.32)) ** 2)
    )
    blob = cv2.resize(blob.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    out = img.astype(np.float32)
    out[:, :, 0] -= blob * 16.0
    out[:, :, 1] -= blob * 28.0
    out[:, :, 2] -= blob * 26.0
    out = np.clip(out, 0, 255).astype(np.uint8)
    out[930:975, 860:895] = (180, 48, 28)
    return out


# ---------------------------------------------------------------------------
# SHOT 2: f683-698 magenta swirl tile grid + f699-701 halftone B&W hold
# ---------------------------------------------------------------------------
def _shot_magenta_tiles(f: int) -> np.ndarray:
    t = f - 683
    img = _paper(grid=True, f=f)
    y_top0, y_top1 = 166, 534
    y_bot0, y_bot1 = 546, 914
    th = y_top1 - y_top0

    phase = t * 0.34
    center_tile = _swirl_tile(1321 - 724, th, phase, style=0)

    if f == 683:
        strip = _paper(grid=False, f=f)
        strip[y_top0:y_top1, 295:597] = (28, 26, 30)
        strip[y_top0:y_top1, 724:1321] = center_tile
        strip[y_top0:y_top1, 1462:1763] = (32, 30, 34)
        strip = _blur_h(strip, 185)
        img[y_top0:y_top1] = strip[y_top0:y_top1]
        img[y_top0:y_top1, 724:1321] = cv2.addWeighted(
            img[y_top0:y_top1, 724:1321], 0.4, center_tile, 0.6, 0
        )
        img[205:270, 1010:1200] = (242, 185, 115)
        img[920:985, 865:892] = (25, 25, 30)
        return img

    img[y_top0:y_top1, 724:1321] = center_tile
    right = 1462 + min(t * 5, 66)
    img[203:474, right : right + 301] = (18, 16, 20)
    left = 295 + min(t * 5, 66)
    img[203:474, left : left + 301] = (18, 16, 20)
    if f >= 689:
        cut = min(880, 252 + (f - 689) * 87)
        panel = img[204:472, :cut].copy()
        _draw_chevrons(img, 0, 204, cut, 268, (f - 689) * 35, fg=(34, 31, 37))
        img[204:472, :cut] = _blur_h(
            cv2.min(img[204:472, :cut], panel), 61 if f < 695 else 26
        )
        if f >= 694:
            img[347:415, 202:308] = (16, 14, 19)
    for i, line in enumerate(
        (
            "> map --letters --cols 96",
            f"  frame {f - 648:04d}/0048  ok",
            "  0x3F 0xA1 0x9C 0x00 0x7E 0x11",
        )
    ):
        cv2.putText(
            img,
            line,
            (40, 117 + 34 * i),
            cv2.FONT_HERSHEY_PLAIN,
            1.75,
            (21, 18, 27),
            2,
            cv2.LINE_AA,
        )

    if f == 684:
        sm = np.full((th, W, 3), PAPER, dtype=np.uint8)
        sm[:, 1260:1920] = _swirl_tile(660, th, phase + 0.5, style=0)
        sm = _blur_h(sm, 241)
        img[y_bot0:y_bot1] = sm
        img[655:672, 870:1035] = (24, 24, 28)
    elif f == 685:
        sm = _swirl_tile(W, th, phase + 0.8, style=0)
        sm = _blur_h(sm, 221)
        img[y_bot0:y_bot1] = sm
        img[855:925, 1170:1360] = (245, 65, 165)
    else:
        for x0, x1 in ((38, 622), (634, 1226), (1244, 1842)):
            img[y_bot0:y_bot1, x0:x1] = cv2.resize(center_tile, (x1 - x0, th))

    if 686 <= f <= 691:
        for cx in (330, 930, 1540):
            img[718:734, cx - 55 : cx + 55] = (235, 220, 232)
        _accents(
            img,
            f,
            count=4,
            salt=61,
            colors=((245, 72, 165), (242, 195, 118), (240, 235, 240)),
        )

    if f in (697, 698):
        rng = _rng(f, 77)
        for y in range(y_top0, y_top1, 12):
            h_bar = 6
            if rng.random() < 0.72:
                shift = int(rng.integers(-140, 140))
                img[y : y + h_bar, :] = np.roll(img[y : y + h_bar, :], shift, axis=1)
            if rng.random() < 0.35:
                img[y : y + h_bar, 250:1780] = (210, 211, 211)
        _checker_patch(img, 724, y_top0, 597, th // 2, 14, (22, 18, 24), (210, 80, 155))

    if f >= 699:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 45, 115)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
        yy, xx = np.mgrid[0:H, 0:W]
        dot_bg = (xx % 6 < 3) & (yy % 6 < 3)
        dot_dk = ((xx // 4 + yy // 4) % 2) == 0
        bg_ht = np.where(dot_bg, 165, 226).astype(np.uint8)
        dark_ht = np.where(dot_dk, 38, 112).astype(np.uint8)
        out_g = np.where(gray < 168, dark_ht, bg_ht)
        out_g = np.where((edges > 0) & (gray < 175), 244, out_g)
        img = np.stack([out_g, out_g, out_g], axis=2)
    return img


# ---------------------------------------------------------------------------
# SHOT 3: f702-704 purple pixelated wash -> f705-709 periwinkle block + cobalt
# ---------------------------------------------------------------------------
def _shot_periwinkle_cobalt(f: int) -> np.ndarray:
    if f <= 704:
        t = (f - 702) / 2.0
        small = np.zeros((34, 60, 3), dtype=np.float32)
        yy, xx = np.mgrid[0:34, 0:60]
        small[:, :, 0] = 115 + 65 * (xx / 60.0) + 25 * np.sin(yy * 0.25 + t)
        small[:, :, 1] = 85 + 55 * (xx / 60.0) + 30 * np.cos(yy * 0.3)
        small[:, :, 2] = 155 + 40 * (1.0 - xx / 60.0) + 20 * np.sin(xx * 0.2)
        small[4:22, 2:42, 0] -= 35
        small[4:22, 2:42, 1] -= 42
        small[4:22, 2:42, 2] += 18
        rng = _rng(f, 89)
        cy_c, cx_c = 28, 28
        pal = [(35, 130, 95), (210, 225, 220), (45, 75, 145), (15, 25, 35)]
        for dy in range(-7, 6):
            for dx in range(-10, 10):
                if dx * dx * 0.5 + dy * dy < 38 and rng.random() < 0.72:
                    py, px = (
                        int(np.clip(cy_c + dy, 0, 33)),
                        int(np.clip(cx_c + dx, 0, 59)),
                    )
                    small[py, px] = pal[int(rng.integers(0, len(pal)))]
        img = cv2.resize(
            np.clip(small, 0, 255).astype(np.uint8),
            (W, H),
            interpolation=cv2.INTER_NEAREST,
        )
        img = _blur_h(img, 25 if f == 702 else 13)
        if f == 704:
            pts = np.array(
                [[1380, 420], [1920, 720], [1920, 1080], [1260, 1080]], dtype=np.int32
            )
            cv2.fillPoly(img, [pts], (35, 52, 228))
            img = cv2.GaussianBlur(img, (21, 21), 0)
        img = _rgb_split(img, 14, 0, -14, 0)
        return img

    t = f - 705
    img = _paper(grid=True, f=f)

    rng = _rng(f, 97)
    tx0, tx1, ty0, ty1 = 680, 1260, 860, 1080
    th, tw = ty1 - ty0, tx1 - tx0
    yy, xx = np.mgrid[0:th, 0:tw]
    dens = np.exp(
        -(((xx - tw * 0.5) / (tw * 0.42)) ** 2 + ((yy - th * 0.65) / (th * 0.55)) ** 2)
    )
    noise = rng.random((th // 4, tw // 4))
    noise = cv2.resize(noise, (tw, th), interpolation=cv2.INTER_NEAREST)
    tuft = noise < dens * 0.85
    sub = img[ty0:ty1, tx0:tx1]
    sub[tuft] = (55, 105, 92)
    sub[tuft & (noise < 0.28)] = (22, 42, 46)

    bx0, bx1, by0, by1 = 310, 1570, 155, 875
    bw, bh = bx1 - bx0, by1 - by0
    px = np.linspace(-1, 1, bw // 4, dtype=np.float32)
    py = np.linspace(-1, 1, bh // 4, dtype=np.float32)
    pxx, pyy = np.meshgrid(px, py)
    fold = np.sin(pxx * 6.0 + pyy * 3.5 + t * 0.4) * np.cos(pyy * 5.0 - pxx * 2.0)
    ur = np.clip((pxx + 0.2) * 0.7 + (-pyy + 0.2) * 0.7, 0.0, 1.0)
    block = np.zeros((bh // 4, bw // 4, 3), dtype=np.float32)
    block[:, :, 0] = 140 - 65 * ur * (0.5 + 0.5 * fold)
    block[:, :, 1] = 148 - 70 * ur * (0.5 + 0.5 * fold)
    block[:, :, 2] = 208 - 45 * ur * (0.5 + 0.5 * fold)
    block = cv2.resize(
        np.clip(block, 0, 255).astype(np.uint8),
        (bw, bh),
        interpolation=cv2.INTER_LINEAR,
    )
    edge_n = (
        np.sin(np.linspace(0, 18, bw) + t) * 14 + np.cos(np.linspace(0, 31, bw)) * 8
    )
    mask = np.ones((bh, bw), dtype=bool)
    for x in range(0, bw, 4):
        cut = max(0, int(18 + edge_n[x]))
        mask[:cut, x : x + 4] = False
    roi = img[by0:by1, bx0:bx1]
    roi[mask] = block[mask]

    cobalt = (30, 56, 226)
    if f <= 706:
        shift = (f - 705) * 90
        pts = np.array(
            [
                [1020 - shift, 350],
                [1280 - shift, 280],
                [1890 - shift // 2, 740],
                [1920, 1080],
                [1540 - shift // 2, 1080],
                [980 - shift, 560],
            ],
            dtype=np.int32,
        )
        cv2.fillPoly(img, [pts], cobalt)
    else:
        dx = (f - 707) * 55
        pts = np.array(
            [
                [620 - dx, 410],
                [1280 - dx // 2, 410],
                [1680 - dx // 2, 620],
                [1760 - dx // 2, 820],
                [1520 - dx // 2, 910],
                [1150 - dx // 2, 860],
                [640 - dx, 840],
            ],
            dtype=np.int32,
        )
        cv2.fillPoly(img, [pts], cobalt)

    img[290:360, 220:390] = (32, 62, 224)
    if f >= 707:
        img[790:875, 1340:1510] = (145, 225, 175)
        img[790:875, 1440:1510] = (235, 145, 175)
    return img


# ---------------------------------------------------------------------------
# SHOT 4: f710-712 dissolve -> f713-730 hot-pink starburst with dark radial rays
# ---------------------------------------------------------------------------
def _shot_pink_starburst(f: int) -> np.ndarray:
    img = _paper(grid=True, f=f)
    if f <= 711:
        base = _shot_periwinkle_cobalt(709)
        frac = 0.42 if f == 710 else 0.68
        img = _pixel_dissolve(base, img, frac, block=28, f=f, salt=107)
        rng = _rng(f, 109)
        for _ in range(110 if f == 710 else 80):
            px = int(rng.integers(320, 1560)) // 24 * 24
            py = int(rng.integers(160, 900)) // 24 * 24
            col = (30, 56, 226) if rng.random() < 0.65 else (28, 32, 48)
            img[py : py + 22, px : px + 22] = col
        return img

    t = max(0, f - 712)
    cx, cy = 970, 550

    ray_angles = [-2.55, -2.02, -1.35, -0.52, -0.05, 0.72, 1.38, 1.85, 2.38, 2.88]
    ray_layer = np.full((H, W, 3), PAPER, dtype=np.uint8)
    grow = min(1.0, (t + 2) / 10.0)
    for i, ang in enumerate(ray_angles):
        a = ang + math.sin(t * 0.14 + i * 1.1) * 0.08
        length = (360 + 280 * ((i * 37 % 10) / 10.0)) * (0.55 + 0.55 * grow)
        w_base = 22 + (i % 3) * 10
        dx, dy = math.cos(a), math.sin(a)
        nx, ny = -dy, dx
        pts = np.array(
            [
                [int(cx + nx * w_base), int(cy + ny * w_base)],
                [int(cx - nx * w_base), int(cy - ny * w_base)],
                [int(cx + dx * length), int(cy + dy * length)],
            ],
            dtype=np.int32,
        )
        col = (24, 26, 42) if i % 2 == 0 else (58, 52, 78)
        cv2.fillPoly(ray_layer, [pts], col)
    blur_k = max(3, int(33 - t * 1.6)) | 1
    if blur_k > 3:
        ray_layer = cv2.GaussianBlur(ray_layer, (blur_k, blur_k), 0)
    img = np.minimum(img, ray_layer)

    pink_layer = np.zeros((H, W), dtype=np.uint8)
    n_pts = 28
    star_pts = []
    for i in range(n_pts):
        ang = (i / n_pts) * math.tau
        ul_boost = max(0.0, math.cos(ang + 2.55)) ** 2 * (180 + t * 22)
        r_base = (110 + t * 6.5) + (150 if i % 2 == 0 else -45) * (
            0.65 + 0.35 * math.sin(i * 1.7 + t * 0.25)
        )
        r = max(35, r_base + ul_boost)
        px = int(cx + math.cos(ang) * r)
        py = int(cy + math.sin(ang) * r * 0.85)
        star_pts.append([px, py])
    cv2.fillPoly(pink_layer, [np.array(star_pts, dtype=np.int32)], 255)

    if t >= 4:
        ext = min(1.0, (t - 3) / 10.0)
        for k, (a_deg, dist, rad) in enumerate(
            [(-155, 420, 68), (-135, 360, 52), (-172, 480, 44), (-22, 340, 36)]
        ):
            ar = math.radians(a_deg + math.sin(t * 0.2 + k) * 4)
            ex = int(cx + math.cos(ar) * dist * ext)
            ey = int(cy + math.sin(ar) * dist * ext)
            cv2.line(pink_layer, (cx, cy), (ex, ey), 255, int(rad * (0.7 + 0.3 * ext)))
            cv2.circle(pink_layer, (ex, ey), int(rad * 0.55), 255, -1)

    if t <= 8:
        halo_k = max(15, int(85 - t * 8)) | 1
        halo = (
            cv2.GaussianBlur(pink_layer, (halo_k, halo_k), 0).astype(np.float32) / 255.0
        )
        pink_col = np.array([248, 138, 182], dtype=np.float32)
        img = (
            img.astype(np.float32) * (1.0 - halo[:, :, None] * 0.85)
            + pink_col * (halo[:, :, None] * 0.85)
        ).astype(np.uint8)

    core_blur = 9 if t < 8 else 3
    core = (
        cv2.GaussianBlur(pink_layer, (core_blur, core_blur), 0).astype(np.float32)
        / 255.0
    )
    pink_core = np.array([242, 126, 174], dtype=np.float32)
    img = (
        img.astype(np.float32) * (1.0 - core[:, :, None]) + pink_core * core[:, :, None]
    ).astype(np.uint8)

    if f == 712:
        rng = _rng(f, 113)
        for _ in range(95):
            px = int(rng.integers(380, 1520)) // 24 * 24
            py = int(rng.integers(180, 880)) // 24 * 24
            col = (32, 58, 224) if rng.random() < 0.5 else (24, 24, 34)
            img[py : py + 22, px : px + 22] = col

    _accents(
        img,
        f,
        count=3,
        salt=117,
        colors=((24, 24, 28), (110, 220, 185), (242, 126, 174)),
    )
    return img


# ---------------------------------------------------------------------------
# SHOT 5: f731-732 dark emerald blur -> f733-737 mint/pink collage
# ---------------------------------------------------------------------------
def _shot_mint_pink(f: int) -> np.ndarray:
    if f in (731, 732):
        img = np.full((H, W, 3), (26, 30, 28), dtype=np.uint8)
        gx0 = 420 if f == 731 else 260
        img[290:820, gx0 : gx0 + 780] = (58, 178, 118)
        img[380:700, gx0 + 140 : gx0 + 600] = (115, 225, 165)
        img = _blur_h(img, 241)
        img = cv2.GaussianBlur(img, (41, 41), 0)
        if f == 732:
            cv2.circle(img, (1760, 110), 340, (195, 25, 115), -1)
            img = cv2.GaussianBlur(img, (45, 45), 0)
        img[140:175, 200:1800] = cv2.addWeighted(
            img[140:175, 200:1800],
            0.4,
            np.full((35, 1600, 3), (210, 45, 135), dtype=np.uint8),
            0.6,
            0,
        )
        return img

    t = f - 733
    img = _paper(grid=True, f=f)
    # Mint refractions passing behind the checker and the two sweeping blades.
    mint = (61, 226, 165)
    pink = (233, 89, 165)
    rng = _rng(733)
    yy, xx = np.mgrid[:610, :788].astype("f")
    phi = np.arctan2(yy - 332, xx - 360) + 0.002 * np.hypot(yy - 288, xx - 438)
    shine = np.clip(
        1.12 * np.cos(phi * 11 + t * 0.18) ** 18
        + 0.8 * np.sin(0.024 * xx + np.sin(0.021 * yy) * 4) ** 14,
        0,
        1,
    )
    tile = (np.array([25, 126, 98]) + shine[..., None] * [167, 123, 134]).astype(
        "uint8"
    )
    for _ in range(24):
        pos = rng.integers((-340, -310), (1160, 860))
        cv2.ellipse(
            tile,
            tuple(pos),
            (590, 265),
            float(rng.uniform(-80, 80)),
            0,
            360,
            (27, 102, 73),
            int(rng.integers(4, 35)),
        )
    img[248:858, :788] = _rgb_split(tile, 5)
    img[220:262, 900:1740] = pink
    img[881:906, 1258:1495] = (15, 17, 19)

    def sweep(x, y, angle, color, span):
        poly = cv2.boxPoints(((x, y), (span, 491), angle))
        cv2.fillPoly(img, [np.int32(poly)], color, cv2.LINE_AA)

    sweep(
        [419, 886, 1170, 1527, 1580][t],
        [826, 670, 664, 649, 640][t],
        [-51, -25, -14, -5, -2][t],
        mint,
        1240,
    )
    sweep(
        [1310, 914, 673, 520, 482][t],
        [312, 183, 137, 81, 58][t],
        [63, -45, -31, -14, -8][t],
        pink,
        1440,
    )
    _checker_patch(
        img,
        [185, 538, 803, 968, 1010][t],
        [551, 568, 572, 582, 581][t],
        329,
        323,
        26,
        pink,
        (249, 244, 247),
        diagonal=t < 2,
    )
    if t < 3:
        img = cv2.GaussianBlur(img, (0, 0), [34, 22, 10][t], sigmaY=5)
    else:
        img[77:176, 760:808] = mint
        img[172:265, 860:1110] = (148, 191, 172)
    if t == 1:
        img[625:715, 532:670] = (50, 3, 24)
    img = _scan_glitch(img, f, 8, 96, 576, 860)
    return img


# ---------------------------------------------------------------------------
# SHOT 6: f738-745 acid rainbow prismatic glitch banner
# ---------------------------------------------------------------------------
def _shot_rainbow_banner(f: int) -> np.ndarray:
    t = f - 738
    img = _paper(grid=True, f=f)
    rng = _rng(f, 131)

    # Soft prismatic ambient bleed behind the banner
    halo = np.zeros((HH, HW, 3), dtype=np.float32)
    if t <= 1:
        cv2.rectangle(halo, (10, 95), (HW - 40, HH - 120), (195, 228, 70), -1)
        cv2.circle(halo, (int(HW * 0.16), int(HH * 0.45)), 200, (95, 85, 245), -1)
    else:
        cv2.circle(halo, (int(HW * 0.78), int(HH * 0.56)), 220, (245, 238, 45), -1)
        cv2.circle(halo, (int(HW * 0.22), int(HH * 0.72)), 195, (75, 238, 125), -1)
        cv2.circle(halo, (int(HW * 0.48), int(HH * 0.28)), 190, (245, 65, 185), -1)
    halo = cv2.GaussianBlur(halo, (95, 95), 0)
    halo_full = cv2.resize(halo, (W, H), interpolation=cv2.INTER_LINEAR)
    a = np.clip(halo_full.max(axis=2, keepdims=True) / 255.0 * 0.58, 0.0, 0.58)
    img = np.clip(img.astype(np.float32) * (1.0 - a) + halo_full * a, 0, 255).astype(
        np.uint8
    )

    bx0 = 0 if t <= 1 else 380
    bx1 = 1660 if t <= 1 else 1540
    by0, by1 = 190, 720
    bw, bh = bx1 - bx0, by1 - by0
    sx, sy = bw // 8, bh // 8
    yy, xx = np.mgrid[0:sy, 0:sx]
    nx = xx / max(1.0, sx - 1.0)
    ny = yy / max(1.0, sy - 1.0)
    # Horizontal rainbow sweep: cobalt/violet -> magenta/red -> orange/yellow -> lime
    hue_base = (128 - nx * 112 + ny * 18 + t * 8) % 180
    if t >= 2:
        hue_base = (155 - nx * 70 + np.sin(nx * 9.0 + ny * 5.0 + t) * 28) % 180
    sat = np.clip(215 + 35 * np.sin(nx * 12 + t), 160, 255).astype(np.uint8)
    val = np.clip(185 + 65 * np.cos(ny * 8.0 - nx * 5.0 + t * 0.8), 85, 255).astype(
        np.uint8
    )
    hsv = np.stack([hue_base.astype(np.uint8), sat, val], axis=2)
    banner = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    banner = cv2.resize(
        banner,
        (bw, bh),
        interpolation=cv2.INTER_NEAREST if t <= 1 else cv2.INTER_LINEAR,
    )

    # Fine chaotic diagonal rays inside the banner on f740-745
    if t >= 2:
        for _ in range(42):
            x_a = int(rng.integers(0, bw))
            y_a = int(rng.integers(0, bh))
            x_b = int(np.clip(x_a + rng.integers(-240, 240), 0, bw - 1))
            y_b = int(np.clip(y_a + rng.integers(-220, 220), 0, bh - 1))
            col = [
                (245, 45, 165),
                (40, 75, 245),
                (245, 225, 30),
                (35, 235, 205),
                (240, 45, 45),
            ][int(rng.integers(0, 5))]
            cv2.line(banner, (x_a, y_a), (x_b, y_b), col, int(rng.integers(2, 7)))

    # Digital mosaic chunks
    pal = [
        (245, 35, 165),
        (35, 65, 245),
        (245, 225, 25),
        (35, 235, 215),
        (235, 40, 45),
        (28, 32, 48),
    ]
    for _ in range(38):
        gx = int(rng.integers(0, max(1, bw - 30)))
        gy = int(rng.integers(0, max(1, bh - 20)))
        gw = int(rng.integers(14, 150))
        gh = int(rng.integers(8, 56))
        banner[gy : gy + gh, gx : gx + gw] = pal[int(rng.integers(0, len(pal)))]

    if t <= 2:
        cv2.putText(
            banner,
            "0030 3B50",
            (int(bw * 0.22), int(bh * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            3.2,
            (20, 24, 30),
            16,
        )
        cv2.putText(
            banner,
            "0030 3B50",
            (int(bw * 0.22) - 5, int(bh * 0.68) - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            3.2,
            (255, 185, 30),
            7,
        )

    img[by0:by1, bx0:bx1] = banner
    if t <= 1:
        img = _blur_h(img, 29)

    # Dissolving right-edge pixel cloud
    pal2 = [
        (245, 55, 155),
        (30, 55, 235),
        (245, 215, 25),
        (35, 195, 145),
        (242, 95, 45),
    ]
    for _ in range(150):
        px = int(rng.integers(1400, 1780)) // 14 * 14
        py = int(rng.integers(200, 740)) // 14 * 14
        img[py : py + 12, px : px + 12] = pal2[int(rng.integers(0, len(pal2)))]

    if t >= 4:
        _checker_patch(
            img, 140, 820, 230, 220, 16, (215, 45, 195), (235, 235, 238), diagonal=True
        )
    img = _rgb_split(img, 10, 0, -10, 0)
    return img


# ---------------------------------------------------------------------------
# SHOT 7: f746-751 dark charcoal/emerald tumbling shapes + mint wireframe orb
# ---------------------------------------------------------------------------
def _shot_charcoal_emerald(f: int) -> np.ndarray:
    t = f - 746
    img = _paper(grid=True, f=f)

    if t >= 1:
        ox = int(40 + t * 28)
        oy = 560
        cv2.circle(img, (ox, oy), 270, (24, 58, 52), -1)
        for r in range(36, 270, 28):
            cv2.ellipse(img, (ox, oy), (r, 260), 18 * t, 0, 360, (72, 230, 170), 3)
            cv2.ellipse(img, (ox, oy), (260, r), -14 * t, 0, 360, (48, 178, 132), 2)

    # Heavy motion-blurred dark 3D cross/ribbon silhouette sweeping across center-right
    shape_layer = np.full((H, W, 3), PAPER, dtype=np.uint8)
    cx = int(780 + t * 145)
    cy = int(520 + math.sin(t * 0.8) * 55)
    for ang_deg, rw, rh, ox_s, oy_s in [
        (18 + t * 14, 340, 140, -120, -60),
        (-65 + t * 18, 390, 150, 90, 35),
        (42 - t * 12, 280, 135, 210, -40),
    ]:
        ang = math.radians(ang_deg)
        box = np.array([[-rw, -rh], [rw, -rh], [rw, rh], [-rw, rh]], dtype=np.float32)
        rot = np.array(
            [[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]
        )
        pts = (box @ rot.T + np.array([cx + ox_s, cy + oy_s])).astype(np.int32)
        cv2.fillPoly(shape_layer, [pts], (18, 22, 20))
        cv2.polylines(shape_layer, [pts], True, (52, 165, 118), 18)

    shape_layer = _blur_h(shape_layer, 85 if t <= 2 else 45)
    shape_layer = cv2.GaussianBlur(
        shape_layer, (55 if t <= 2 else 35, 55 if t <= 2 else 35), 0
    )
    img = np.minimum(img, shape_layer)

    cv2.line(img, (520, 680), (1920, 680), (16, 20, 18), 10)
    cv2.putText(
        img,
        "2x9C",
        (115, 690),
        cv2.FONT_HERSHEY_SCRIPT_COMPLEX,
        3.2,
        (118, 245, 198),
        10,
    )
    img[640:685, min(1760, 1280 + t * 35) : min(1880, 1385 + t * 35)] = (118, 240, 195)
    return img


# ---------------------------------------------------------------------------
# SHOT 8: f752-758 black void + hot-magenta banner & radial beams
# ---------------------------------------------------------------------------
def _shot_magenta_banner(f: int) -> np.ndarray:
    if f == 752:
        img = np.empty((H, W, 3), dtype=np.uint8)
        img[:] = (214, 52, 148)
        yy, xx = np.mgrid[0:HH, 0:HW]
        g = np.exp(
            -(
                ((xx - HW * 0.45) / (HW * 0.45)) ** 2
                + ((yy - HH * 0.55) / (HH * 0.45)) ** 2
            )
        )
        g = cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        out = img.astype(np.float32) + g[:, :, None] * np.array([25, 28, 32])
        out = np.clip(out, 0, 255).astype(np.uint8)
        out[805:835, 790:1040] = (232, 125, 188)
        return out

    t = f - 753
    img = np.full((H, W, 3), (12, 10, 14), dtype=np.uint8)

    # Throw a fan through the glass plate. A blurred shutter opens from the
    # origin so the beams flare out rather than reading as solid spokes.
    rays = np.zeros((270, 480, 3), np.uint8)
    for i, theta in enumerate([0.55, 0.98, 1.33, 3.45, 4.26, 5.17]):
        a = theta + (t - 4) * (0.12 if i % 2 else -0.08)
        d = 145 * np.array([math.cos(a), math.sin(a)])
        n = np.array([-d[1], d[0]]) * 0.116
        cv2.fillConvexPoly(
            rays,
            np.int32([[0, 0], d + n, d - n]) + (225, 147),
            (48, 63, 202) if i % 2 == 0 else (201, 36, 128),
        )
    yy, xx = np.mgrid[:270, :480]
    strength = np.clip(1 - ((xx - 225) ** 2 + (yy - 147) ** 2) / 20300, 0, 1)
    rays = (cv2.GaussianBlur(rays, (19, 19), 4) * strength[:, :, None]).astype(np.uint8)
    rays = cv2.resize(rays, (W, H))
    img = cv2.add(img, rays)
    rng = _rng(758, 149)
    x = 51 + 13 * t
    band = np.full((394, 1590, 3), (219, 51, 151), np.uint8)
    for _ in range(46):
        tip = rng.integers([-180, -120], [1750, 535])
        base = tip + rng.integers(-522, 522, 2)
        tri = np.int32([tip, base, base + rng.integers(-83, 83, 2)])
        col = (188, 39, 135) if rng.random() < 0.53 else (246, 103, 180)
        cv2.fillConvexPoly(band, tri, col)
        cv2.line(band, tuple(tip), tuple(base), (247, 165, 207), 1, cv2.LINE_AA)
    img[76:470, x - 26 : x + 1610] = (55, 42, 128)
    img[76:470, x - 24 : x] = (218, 36, 27)
    img[76:470, x : x + 1590] = cv2.addWeighted(
        band, 0.78, np.full_like(band, (219, 48, 156)), 0.22, 0
    )
    img[76:470] = cv2.addWeighted(img[76:470], 1, rays[76:470], 0.36, 0)
    img[76:470, :, 0] = cv2.subtract(img[76:470, :, 0], rays[76:470, :, 2])
    for px, py in [(724, 472), (1381, 571), (1645, 219), (1063, 790)][
        : 0 if t < 2 else 2 if t < 4 else 4
    ]:
        img[py : py + 96, px : px + 102] = np.linspace(
            (61, 173, 178), (217, 125, 164), 102, dtype=np.uint8
        )
    if t < 4:
        img[778:824, 761:960] = np.linspace(
            (61, 173, 178), (217, 125, 164), 199, dtype=np.uint8
        )
    rr, cc = np.mgrid[:540, :1050]
    z = np.hypot(cc - 740 + t * 152, rr - 522 + min(3, t) * 168)
    stripes = (((cc + rr * 0.67) // 14) % 2) if t < 5 else ((cc // 16 + rr // 16) % 2)
    m = (z < 212) if t < 5 else ((cc < 314) & (rr < 217))
    patch = img[:540, :1050]
    patch[m] = np.where(stripes[m, None] > 0, (253, 218, 232), (209, 53, 136))
    for px, py in rng.normal((934, 77), (128, 71), (1450, 2)).astype(int):
        if 0 <= px < W and 0 <= py < H:
            img[py : py + 5, px : px + 5] = (180, 105, 172)
    if t < 2:
        img = _blur_h(img, 127 if not t else 55)
    return img


# ---------------------------------------------------------------------------
# SHOT 9: f759-761 static dissolve -> f762-772 emerald sliced metallic block
# ---------------------------------------------------------------------------
def _shot_emerald_block(f: int) -> np.ndarray:
    img = _paper(grid=True, f=f)
    t = max(0, f - 762)

    bw, bh = 1120, 552
    yy, xx = np.mgrid[0:bh:4, 0:bw:4]
    # Sliced reflections stay registered across adjacent horizontal slats.
    x = xx / bw
    y = yy / bh
    u = x + 0.14 * np.sin(2.4 * y + t * 0.27)
    hot = np.exp(
        -(
            (x - 0.68 - 0.09 * np.sin(t * 0.45)) ** 2 * 33
            + (y - 0.28 - 0.18 * np.sin(t * 0.6)) ** 2 * 16
        )
    )
    light = (
        hot * 178
        + 27 * np.exp(-np.abs(u - y * 0.48 - 0.05) * 95)
        + 18 * np.sin(u * 7 + y * 11)
    )
    light += np.where(((u - 0.45 * y) % 1) < 0.29, 36, -9)
    block = cv2.resize(
        np.clip(
            np.stack([14 + light * 0.44, 68 + light, 50 + light * 0.82], 2), 0, 255
        ).astype(np.uint8),
        (1120, 552),
    )
    for i in range(7):
        sy = i * 78
        dx = 468 + (int(112 * math.sin(i * 2.56 + t * 0.67)) if f >= 762 else 0)
        sh = 78 if f < 762 or i % 2 == 0 else 61
        img[374 + sy : 374 + sy + sh, dx : dx + 1120] = block[sy : sy + sh]
    if 760 <= f <= 763:
        cv2.putText(
            img, "0x9C 0xA0", (258, 311), cv2.FONT_HERSHEY_DUPLEX, 7.9, (16, 14, 26), 29
        )
        img[201:229] = np.roll(img[201:229], 67, axis=1)
        img[126:211, 1300:1450] = (69, 224, 180)
        dx = 478 - max(0, f - 761) * 408
        tint = np.full_like(img[242:523], (217, 43, 139))
        opacity = np.linspace(0.63, 0, 281)[:, None, None]
        k = max(0, dx)
        end = dx + 1132
        a = img[242:523, k:end]
        a[:] = _blur_h(a, 103) * (0.97 - opacity) + opacity * tint[:, k:end]
    if f <= 761:
        prev = _shot_magenta_banner(758)
        if f == 759:
            img = _pixel_dissolve(prev, img, 0.42, 21, f, 173)
        elif f == 760:
            img[:463] = _pixel_dissolve(img, prev, 0.32, 21, f, 174)[:463]
        mask = _rng(f, 171).random((52, 92)).astype(np.float32)
        noise = cv2.resize(mask, (W, H), interpolation=cv2.INTER_NEAREST)
        img[noise < (0.22, 0.25, 0.077)[f - 759]] = (16, 14, 23)
        if f == 759:
            img[noise > 0.91] = (218, 218, 215)
    return img


# ---------------------------------------------------------------------------
# SHOT 10: f773-789 top red->black->blue hemisphere disc + glitch blocks
# ---------------------------------------------------------------------------
def _shot_top_disc_glitch(f: int) -> np.ndarray:
    t = f - 773
    img = _paper(grid=True, f=f)
    rng = _rng(f, 191)

    cx, cy, rad = 740, -10, 390
    if f <= 777:
        disc_col = (196, 16, 22)
    elif f <= 782:
        disc_col = (14, 14, 18)
    elif f <= 784:
        disc_col = (22, 26, 128)
    else:
        disc_col = (26, 34, 218)

    if f <= 777:
        img[240:440, 180:1680] = (232, 65, 205) if f >= 776 else (125, 232, 145)
        img[440:860, 380:1520] = (45, 225, 235)
        img[650:890, 620:1360] = (42, 75, 225)
    elif f <= 782:
        img[210:480, 180:1680] = (225, 58, 198)
        img[480:840, 360:1460] = (65, 195, 235)
        img[680:920, 560:1340] = (52, 62, 228)
    else:
        u = min(1.0, (f - 782) / 4.0)
        top_c = tuple(
            int(round(a * (1.0 - u) + b * u))
            for a, b in zip((190, 95, 205), (235, 245, 55))
        )
        img[220:500, 160:1720] = top_c
        img[400:810, 320:1560] = (52, 212, 228)
        img[640:910, 520:1380] = (36, 52, 226)
        yw = int(140 + 260 * u)
        img[240:720, 140 : 140 + yw] = (235, 245, 62)
        img[240:720, 1740 - yw : 1740] = (235, 245, 62)

    for k in range(18):
        ang = math.radians(15 + k * 9 + (t % 3) * 4)
        ex = int(cx + math.cos(ang) * 720)
        ey = int(cy + 200 + math.sin(ang) * 520)
        col = [(245, 45, 165), (45, 235, 225), (245, 235, 35), (35, 45, 225)][k % 4]
        cv2.line(img, (cx, 240), (ex, ey), col, 8)

    cv2.circle(img, (cx, cy), rad, disc_col, -1)

    if f in (783, 784, 785):
        yy, xx = np.mgrid[0:H, 0:W]
        in_d = ((xx - cx) ** 2 + (yy - cy) ** 2) <= rad * rad
        n = rng.random((H // 22, W // 22))
        n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
        thresh = 0.65 if f == 783 else (0.45 if f == 784 else 0.22)
        img[in_d & (n < thresh)] = (14, 14, 22)

    pal = [
        (24, 24, 30),
        (240, 45, 175),
        (45, 235, 230),
        (35, 55, 230),
        (242, 238, 45),
        tuple(PAPER.tolist()),
    ]
    for _ in range(28):
        gx = int(rng.integers(120, 1740))
        gy = int(rng.integers(240, 920))
        gw = int(rng.integers(40, 260))
        gh = int(rng.integers(22, 130))
        img[gy : gy + gh, gx : gx + gw] = pal[int(rng.integers(0, len(pal)))]

    if f <= 775:
        k = 135 - (f - 773) * 40
        img = _blur_h(img, k)
        cv2.circle(img, (cx, cy), rad, disc_col, -1)
        img = _rgb_split(img, 18, 0, -18, 0)

    if f in (788, 789):
        bg = _paper(grid=True, f=f)
        img = _pixel_dissolve(
            img, bg, 0.56 if f == 788 else 0.62, block=22, f=f, salt=199
        )
        _checker_patch(img, cx - 260, 0, 520, 260, 22, (20, 20, 26), (225, 225, 228))
    return img


# ---------------------------------------------------------------------------
# SHOT 11: f790-795 dusty-pink tiles + dark static dissolve
# ---------------------------------------------------------------------------
def _shot_dusty_pink_tiles(f: int) -> np.ndarray:
    t = f - 790
    img = _paper(grid=True, f=f)
    y_top0, y_top1 = 166, 534
    y_bot0, y_bot1 = 546, 914
    th = y_top1 - y_top0
    phase = t * 0.45

    for y0, y1 in ((y_top0, y_top1), (y_bot0, y_bot1)):
        if f == 791 and y0 == y_bot0:
            sm = _swirl_tile(W, th, phase + 1.0, style=1)
            img[y0:y1] = _blur_h(sm, 185)
            continue
        img[y0:y1, 60:640] = _swirl_tile(580, th, phase + y0 * 0.002, style=1)
        img[y0:y1, 1280:1860] = _swirl_tile(580, th, phase + 0.8 + y0 * 0.002, style=1)
        img[y0 + 35 : y1 - 35, 810:1110] = (18, 16, 20)
        img[y0 + 130 : y0 + 230, 810:910] = PAPER

    if f == 790:
        img = _pixel_dissolve(
            img, _paper(grid=True, f=f), 0.35, block=24, f=f, salt=211
        )
        return img

    if f >= 794:
        dark = np.full((H, W, 3), (26, 26, 30), dtype=np.uint8)
        img = _pixel_dissolve(
            img, dark, 0.55 if f == 794 else 0.48, block=20, f=f, salt=215
        )
        if f == 795:
            teal = np.full((H, W, 3), (45, 165, 155), dtype=np.uint8)
            mask = np.zeros((H, W), dtype=bool)
            mask[340:880, 620:1580] = True
            rng = _rng(f, 217)
            m = (
                cv2.resize(
                    (rng.random((H // 20, W // 20)) < 0.65).astype(np.uint8),
                    (W, H),
                    interpolation=cv2.INTER_NEAREST,
                )
                > 0
            )
            img[mask & m] = teal[mask & m]
        _checker_patch(img, 540, 420, 260, 260, 18, (235, 235, 240), (22, 22, 28))
    return img


# ---------------------------------------------------------------------------
# SHOT 12: f796-814 clean teal glass block + stippled teal puff on paper
# ---------------------------------------------------------------------------
def _shot_teal_block(f: int) -> np.ndarray:
    t = f - 796
    img = _paper(grid=True, f=f)
    rng = _rng(f, 229)

    bx0, bx1, by0, by1 = 540 - min(t, 15) * 2, 1380 - min(t, 15) * 2, 337, 836
    bw, bh = bx1 - bx0, by1 - by0
    yy, xx = np.mgrid[:bh, :bw].astype("f")
    ang = np.arctan2(yy - 227, xx - 531)
    facets = np.sin(ang * 33 + t * 0.036) ** 6 + np.cos(ang * 14 + 0.023 * xx) ** 18
    grad = (1 - xx / bw) * 40 + np.cos(0.026 * xx + 0.04 * yy) * 6 + 18 * facets
    tile = np.clip(np.array([4, 104, 103]) + grad[..., None], 0, 255).astype("uint8")
    tile[:126, 520:689] = (78, 146, 141)
    tile[211:456, 354:442] = (33, 125, 121)
    tile[197:201, :561] = (77, 164, 163)
    if f <= 808:
        tile[83:205, 110:153] = (148, 192, 185)
    if 809 <= f <= 810:
        tile[395:438, 690:] = (156, 208, 196)
    img[by0:by1, bx0:bx1] = tile
    for x, y, w in [
        (342, 111, 1400),
        (415, 162, 797),
        (519, 333, 1017),
        (187, 533, 1552),
        (502, 868, 1110),
        (0, 994, 1920),
    ]:
        img[y : y + 3, x : x + w] = (80, 155, 152)
    pcx, pcy, pr = 742 - t * 2, 226, 291
    y0, y1 = max(0, pcy - pr), min(H, pcy + pr)
    x0, x1 = max(0, pcx - pr), min(W, pcx + pr)
    py, px = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt((px - pcx) ** 2 + (py - pcy) ** 2) / pr
    dens = np.clip(1.0 - d, 0.0, 1.0) ** 0.61 * (py < by0)
    n = rng.random(((y1 - y0) // 4 + 1, (x1 - x0) // 4 + 1))
    n = cv2.resize(n, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
    puff = n < dens * 0.72
    roi = img[y0:y1, x0:x1]
    roi[puff] = (105, 182, 176)
    roi[puff & (n < 0.22)] = (45, 138, 132)

    if 797 <= f <= 801:
        img[420:540, 140:260] = (238, 142, 178)
        img[420:540, 260:340] = (125, 222, 195)
        cv2.line(img, (0, 560), (580, 560), (85, 175, 168), 3)

    if f == 796:
        img = _pixel_dissolve(
            img, _paper(grid=True, f=f), 0.32, block=20, f=f, salt=233
        )
        for _ in range(75):
            px_i = int(rng.integers(260, 1560)) // 18 * 18
            py_i = int(rng.integers(140, 920)) // 18 * 18
            img[py_i : py_i + 16, px_i : px_i + 16] = (20, 48, 46)

    if f >= 812:
        # Tear only the bottom of the frame; reveal paper behind the displaced plate.
        base = img.copy()
        for sy in range(566, 768, 2):
            if f == 814 and sy < 682:
                continue
            dx = int(rng.normal([-562, -555, 252][f - 812], [86, 62, 6][f - 812]))
            if f == 814:
                img[sy : sy + 2, bx1 - dx : bx1] = (209, 213, 212)
                continue
            img[sy : sy + 2] = (209, 213, 212)
            x0 = max(0, bx0 + dx)
            x1 = min(W, bx1 + dx)
            img[sy : sy + 2, x0:x1] = base[sy : sy + 2, x0 - dx : x1 - dx]
        if f == 812:
            img[643:704, 328:389] = (116, 193, 189)
        if f == 814:
            img[542:611, 340:400] = (22, 24, 28)
    return img


# ---------------------------------------------------------------------------
# SHOT 13: f815 magenta flash -> f816-836 petrol-teal liquid-chrome kaleidoscope
# ---------------------------------------------------------------------------
def _shot_petrol_kaleidoscope(f: int) -> np.ndarray:
    if f == 815:
        img = np.empty((H, W, 3), dtype=np.uint8)
        img[:] = (196, 18, 128)
        xx, yy = _HXX, _HYY
        v = np.sin(xx * 5.0 + np.cos(yy * 4.0) * 2.0) > 0.45
        v_full = cv2.resize(v.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
        img[v_full > 0] = (172, 14, 112)
        return img

    t = f - 816
    # Push through an offset prism. Hold the camera almost still on double beats.
    phase = (
        0,
        0.28,
        0.31,
        0.8,
        0.88,
        1.4,
        1.73,
        1.735,
        1.84,
        1.91,
        2.27,
        2.47,
        2.51,
        2.77,
        2.82,
        3.5,
        3.78,
        3.79,
        4.2,
        4.217,
        4.51,
    )[t]
    x = _HXX * 1.78
    y = _HYY
    arch = t in (6, 7)
    sparse = t < 3 or 15 <= t <= 17
    u = np.abs(x - 0.72) if arch else np.abs(x + 0.96) - 0.77
    v = y + 0.36 * math.cos(phase * 2)
    rim = np.maximum(u, 0.72 * u - 0.52 * y) - 0.73
    if not arch:
        u = np.abs(u - 0.39 * v + 0.18 * math.sin(phase))
    # Successive beveled mirror planes and localized curved reflections.
    for i in range(5):
        angle = 0.69 + i * 0.53 + phase * 0.32
        c, s = math.cos(angle), math.sin(angle)
        a = np.abs(c * u - s * v) - 0.53
        b = np.abs(s * u + c * v) - 0.43
        scale = np.minimum(2.12, 0.64 / (0.09 + a * a + b * b))
        u, v = a * scale + 0.16, b * scale + 0.29
        if i == 1:
            plane = np.maximum(u - 0.38 * v, -0.62 * u + 0.8 * v)

    d = np.maximum(v - 0.27 * u, -0.63 * v + 0.84 * u)
    out = np.full((HH, HW, 3), (22, 77, 99), np.uint8)
    out[d < 0.29] = (8, 34, 48)
    out[(d > 0.29) & (d < 0.34)] = (31, 100, 127)
    out[(d > 0.34) & (d < 0.36)] = (114, 182, 209)
    out[
        (np.abs(d - 0.39) < 0.009)
        | (np.abs(u + 0.51 * v) < 0.012)
        | ((v > 0.89) & (u < 0.28) & (plane < 0.32))
    ] = (192, 230, 244)
    out[plane > 0.68] = (8, 34, 48)
    out[np.abs(plane - 0.64) < 0.018] = (142, 206, 231)
    out[(plane > 0.47) & (plane < 0.61) & (d > 0.7)] = (62, 133, 158)
    if sparse:
        out[(u + 0.42 * v < 0.65) & (d > -0.14)] = (23, 78, 98)
        if t == 15:
            out[(v > 0.52) & (u > 0.58)] = (191, 227, 242)
    if arch:
        out[rim > 0.16] = (21, 74, 95)
        out[(rim < -0.09) & (y > -0.13 + 0.28 * u)] = (8, 34, 48)
        out[(rim > 0.04) & (rim < 0.11) & (y < -0.55)] = (190, 228, 245)

    img = cv2.resize(out, (W, H), interpolation=cv2.INTER_LINEAR)
    _accents(img, f, count=2, salt=241, colors=((235, 138, 178), (115, 225, 195)))
    return img


# ---------------------------------------------------------------------------
# SHOT 14: f837-839 olive/lime pixel smear -> f840-849 dark debris band
# ---------------------------------------------------------------------------
def _shot_debris_band(f: int) -> np.ndarray:
    if f <= 839:
        t = f - 837
        img = np.full((H, W, 3), (176, 212, 174), dtype=np.uint8)
        img[360:800, 0:1640] = (42, 95, 24)
        img[420:720, 120:1480] = (68, 138, 36)
        img[240:420, 1260:1520] = (225, 245, 35)
        rng = _rng(f, 251)
        pal = [(24, 62, 18), (145, 215, 55), (235, 245, 45), (18, 32, 16)]
        for _ in range(28):
            gx = int(rng.integers(0, 1680))
            gy = int(rng.integers(340, 820))
            gw = int(rng.integers(45, 180))
            gh = int(rng.integers(25, 95))
            img[gy : gy + gh, gx : gx + gw] = pal[int(rng.integers(0, 4))]
        small = cv2.resize(img, (48 + t * 12, 27 + t * 6), interpolation=cv2.INTER_AREA)
        img = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
        if f == 837:
            img = _blur_h(img, 145)
        img = _rgb_split(img, 14, 0, -14, 0)
        return img

    if f in (844, 845):
        rng = _rng(f, 257)
        img = np.full((H, W, 3), (36, 36, 40), dtype=np.uint8)
        # Smeared lavender-white horizontal block on dark charcoal ground
        bx0, bx1, by0, by1 = 220, 1840, 270, 830
        bw, bh = bx1 - bx0, by1 - by0
        n = rng.normal(0, 18, (bh // 6, bw // 6, 3)).astype(np.float32)
        n = cv2.resize(n, (bw, bh), interpolation=cv2.INTER_NEAREST)
        band = np.empty((bh, bw, 3), dtype=np.float32)
        band[:, :, 0] = 208
        band[:, :, 1] = 198
        band[:, :, 2] = 210
        band = np.clip(band + n, 0, 255).astype(np.uint8)
        band = _blur_h(band, 45 if f == 845 else 21)
        img[by0:by1, bx0:bx1] = band
        # Pixelated break-up on left edge
        for _ in range(160):
            px = int(rng.integers(140, 920 if f == 844 else 620)) // 18 * 18
            py = int(rng.integers(240, 860)) // 18 * 18
            img[py : py + 18, px : px + 18] = (
                (36, 36, 40) if rng.random() < 0.6 else (228, 222, 230)
            )
        return img

    img = _paper(grid=True, f=f)
    rng = _rng(f, 263)

    if f in (842, 843):
        _checker_patch(
            img, 420, 0, 290, 210, 12, (118, 120, 122), (210, 211, 211), diagonal=True
        )

    y0, y1 = (420, 770) if f <= 843 else (240, 850)
    base_col = (24, 24, 26) if f not in (846, 847) else (66, 48, 82)
    # Dense contiguous core mass first so there are no empty paper holes
    cv2.rectangle(img, (280, y0 + 45), (1680, y1 - 45), base_col, -1)
    for _ in range(44):
        cx = int(rng.integers(220, 1740))
        cy = int(rng.integers(y0 + 30, y1 - 30))
        n_v = int(rng.integers(4, 7))
        ang = np.sort(rng.uniform(0, math.tau, n_v))
        rad = rng.uniform(75, 230, n_v)
        pts = np.stack(
            [cx + np.cos(ang) * rad * 1.45, cy + np.sin(ang) * rad * 0.72], axis=1
        ).astype(np.int32)
        c_var = int(rng.integers(-14, 28))
        col = tuple(int(np.clip(c + c_var, 8, 240)) for c in base_col)
        cv2.fillPoly(img, [pts], col)

    hi_pal = [(245, 224, 42), (242, 242, 245), (242, 165, 178), (245, 195, 135)]
    for k in range(18):
        cx = int(rng.integers(280, 1680))
        cy = int(rng.integers(y0 + 50, y1 - 50))
        pts = np.array(
            [
                [cx, cy],
                [cx + int(rng.integers(-120, 120)), cy + int(rng.integers(-70, 70))],
                [cx + int(rng.integers(-120, 120)), cy + int(rng.integers(-70, 70))],
            ],
            dtype=np.int32,
        )
        cv2.fillPoly(img, [pts], hi_pal[k % len(hi_pal)])

    if f in (846, 847):
        pts = np.array(
            [[1320, 420], [1860, 740], [1860, 960], [1220, 760]], dtype=np.int32
        )
        cv2.fillPoly(img, [pts], (32, 34, 118))
        if f == 847:
            img[700:960] = _blur_h(img[700:960], 95)

    img = _scan_glitch(img, f, n_slices=10, max_shift=95, y0=y0, y1=y1, salt=269)
    return img


# ---------------------------------------------------------------------------
# SHOT 15: f850-868 psychedelic RGB chaos -> giant C-ring + top disc
# ---------------------------------------------------------------------------
def _draw_c_ring(
    img: np.ndarray,
    cx: int,
    cy: int,
    r_out: int,
    r_in: int,
    gap_half_deg: float = 28.0,
    color=(235, 245, 248),
    segments=None,
    gap_angle=0,
):
    x0, x1 = max(0, cx - r_out - 2), min(W, cx + r_out + 2)
    y0, y1 = max(0, cy - r_out - 2), min(H, cy + r_out + 2)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = xx - cx
    dy = yy - cy
    dist2 = dx * dx + dy * dy
    ring = (dist2 <= r_out * r_out) & (dist2 >= r_in * r_in)
    ang = np.degrees(np.arctan2(dy, dx))
    ring &= np.abs((ang - gap_angle + 180) % 360 - 180) >= gap_half_deg
    roi = img[y0:y1, x0:x1]
    if segments is None:
        roi[ring] = color
    else:
        for a0, a1, col in segments:
            m = ring & (ang >= a0) & (ang < a1)
            roi[m] = col


def _shot_c_ring_reveal(f: int) -> np.ndarray:
    img = _paper(grid=True, f=f)
    rng = _rng(f, 281)

    cx_ring, cy_ring = 1445, 540
    r_out, r_in = 415, 290

    if f >= 855:
        if f <= 859:
            disc_col = (224, 245, 38)
        elif f <= 864:
            disc_col = (205, 18, 26)
        else:
            disc_col = (26, 36, 218)
        cv2.circle(img, (720, -20), 390, disc_col, -1)
        if f in (864, 865):
            yy, xx = np.mgrid[0:400, 320:1120]
            in_d = ((xx - 720) ** 2 + (yy + 20) ** 2) <= 390 * 390
            n = cv2.resize(
                rng.random((20, 40)), (800, 400), interpolation=cv2.INTER_NEAREST
            )
            sub = img[0:400, 320:1120]
            sub[in_d & (n < 0.4)] = (238, 35, 145) if f == 864 else (18, 22, 65)

    # Dense contiguous psychedelic mass (not sparse scattered boxes)
    mass_x0 = 260 if f <= 859 else 350
    mass_x1 = 1620 if f <= 859 else 1240
    mass_y0 = 260 if f <= 859 else 310
    mass_y1 = 830 if f <= 859 else 910
    if f <= 864:
        pal = [
            (225, 28, 138),
            (35, 215, 105),
            (34, 48, 228),
            (228, 32, 36),
            (45, 225, 225),
            (235, 232, 38),
            (22, 22, 28),
        ]
        base_mass = (48, 24, 62) if f <= 859 else (45, 165, 118)
    else:
        pal = [
            (35, 65, 235),
            (58, 215, 238),
            (118, 78, 235),
            (235, 245, 55),
            (28, 38, 145),
        ]
        base_mass = (48, 92, 212)

    cv2.rectangle(img, (mass_x0, mass_y0 + 35), (mass_x1, mass_y1 - 35), base_mass, -1)
    for _ in range(65 if f <= 859 else 42):
        gx = int(rng.integers(mass_x0 - 40, mass_x1 - 60))
        gy = int(rng.integers(mass_y0, mass_y1 - 40))
        gw = int(rng.integers(75, 280))
        gh = int(rng.integers(32, 145))
        img[gy : gy + gh, gx : gx + gw] = pal[int(rng.integers(0, len(pal)))]
    img[mass_y0:mass_y1, mass_x0:mass_x1] = _scan_glitch(
        img[mass_y0:mass_y1, mass_x0:mass_x1],
        f,
        n_slices=14,
        max_shift=95,
        y0=0,
        y1=mass_y1 - mass_y0,
        salt=283,
    )

    if f >= 860:
        y0, y1 = cy_ring - r_in, cy_ring + r_in
        x0, x1 = cx_ring - r_in, cx_ring + r_in
        yy, xx = np.mgrid[y0:y1, x0:x1]
        in_c = ((xx - cx_ring) ** 2 + (yy - cy_ring) ** 2) <= r_in * r_in
        n = cv2.resize(
            rng.random(((y1 - y0) // 6, (x1 - x0) // 6)),
            (x1 - x0, y1 - y0),
            interpolation=cv2.INTER_NEAREST,
        )
        roi = img[y0:y1, x0:x1]
        if f <= 864:
            roi[in_c & (n < 0.55)] = (78, 232, 228)
            roi[in_c & (n < 0.14)] = (238, 85, 155)
        else:
            roi[in_c & (n < 0.40)] = (145, 215, 235)
            if f >= 867:
                glow = np.clip((xx - (cx_ring - 40)) / (r_in * 1.1), 0.0, 1.0)
                roi[in_c & (glow > 0.42)] = (235, 245, 125)

    if f >= 852:
        if f <= 859:
            segs = [
                (-180, -90, (242, 238, 45)),
                (-90, -28, (238, 52, 185)),
                (28, 110, (45, 62, 235)),
                (110, 180, (48, 235, 225)),
            ]
            _draw_c_ring(img, cx_ring, cy_ring, r_out, r_in, 28, segments=segs)
            img = _scan_glitch(
                img, f, n_slices=14, max_shift=85, y0=120, y1=960, salt=287
            )
        elif f <= 864:
            segs = [
                (-180, -135, (28, 28, 32)),
                (-135, -28, (215, 24, 34)),
                (28, 105, (42, 225, 225)),
                (105, 145, (215, 24, 34)),
                (145, 180, (28, 28, 32)),
            ]
            _draw_c_ring(img, cx_ring, cy_ring, r_out, r_in, 28, segments=segs)
        else:
            segs = [
                (-180, -65, (32, 42, 222)),
                (-65, -28, (65, 195, 235)),
                (28, 85, (48, 52, 225)),
                (85, 180, (32, 42, 222)),
            ]
            _draw_c_ring(img, cx_ring, cy_ring, r_out, r_in, 28, segments=segs)

    if f >= 860:
        img[975:1005, 1340:1510] = (22, 22, 26)
    return img


# ---------------------------------------------------------------------------
# SHOT 16: f869-871 cobalt flash & dither -> f872-886 navy starburst tiles
# ---------------------------------------------------------------------------
def _starburst_tile(
    tw: int, th: int, phase: float, petals: int = 7, flip_y: bool = False
) -> np.ndarray:
    sw, sh = max(32, tw // 2), max(32, th // 2)
    x = np.linspace(-1.0, 1.0, sw, dtype=np.float32)
    y = (
        np.linspace(-1.0, 0.25, sh, dtype=np.float32)
        if not flip_y
        else np.linspace(0.25, -1.0, sh, dtype=np.float32)
    )
    xx, yy = np.meshgrid(x, y)
    r = np.sqrt(xx * xx + yy * yy) + 1e-4
    a = np.arctan2(yy, xx)
    # Botanical fan-blades radiating from the center seam (mirrors top/bottom rows like REF)
    # Folding vanes meet at the reflected seam. Displace their edges, not the seam.
    folded = np.arctan2(yy, np.abs(xx) + 0.02)
    q = folded * (petals - 1) + 0.48 * np.sin(r * 4 + phase) + phase * 0.42
    blade = np.cos(q) + 0.45 * np.exp(-(yy**2) * 40) + 0.22 * np.cos(5 * q + r * 3)
    ink = (blade > 0.39) | (np.abs(yy) < 0.15 * np.abs(xx)) | (r < 0.054)
    grain = np.sin(yy * 215 + phase + np.sin(a * 4)) * 8 + np.sin(yy * 130 + xx * 2) * 6
    out = np.where(ink[:, :, None], np.array([9, 10, 67]), np.array([204, 204, 221]))
    out = np.clip(out + grain[:, :, None], 0, 255).astype("uint8")
    return cv2.resize(out, (tw, th), interpolation=cv2.INTER_LINEAR)


def _shot_navy_starbursts(f: int) -> np.ndarray:
    if f == 869:
        img = np.full((H, W, 3), (62, 76, 226), dtype=np.uint8)
        _draw_c_ring(img, 1465, 540, 455, 315, 28, color=(38, 48, 178))
        rng = _rng(f, 301)
        m = cv2.resize(
            (rng.random((H // 24, W // 24)) < 0.25).astype(np.uint8),
            (W, H),
            interpolation=cv2.INTER_NEAREST,
        )
        img[(m > 0) & (np.arange(W)[None, :] < 1100)] = (42, 52, 192)
        return img

    if f == 870:
        img = _paper(grid=True, f=f)
        _draw_c_ring(img, 1465, 540, 455, 315, 28, color=(155, 162, 205))
        mask = cv2.resize(
            _rng(f, 303).random((36, 64)), (W, H), interpolation=cv2.INTER_NEAREST
        )
        roi = img[:889, 396:1108]
        roi[mask[:889, 396:1108] < 0.49] = (23, 26, 35)
        img = _pixel_dissolve(
            img, _paper(grid=True, f=f), 0.29, block=24, f=f, salt=304
        )
        strip = np.hstack([_starburst_tile(910, 415, 0.3)] * 2)
        img[122:537, 40:1860] = cv2.addWeighted(
            img[122:537, 40:1860], 0.44, strip, 0.56, 0
        )
        img = _scan_glitch(img, f, n_slices=9, max_shift=64, y0=130, y1=551, salt=305)
        return img

    t = f - 871
    img = _paper(grid=True, f=f)
    y_top0, y_top1 = 122, 535
    y_bot0, y_bot1 = 545, 950
    th_top = y_top1 - y_top0
    th_bot = y_bot1 - y_bot0
    phase = t * 0.24
    petals = 7 if f < 880 else 9

    # Two coupled pairs up top. Their centers slide toward the fold together.
    left = int(np.interp(t, [0, 3, 8, 15], [90, 138, 157, 168]))
    width = 898 - t * 2
    unit = _starburst_tile(width // 2, th_top, phase, petals=petals)
    pair = np.hstack([unit, unit[:, ::-1]])
    if 874 <= f <= 877:
        reach = int(np.interp(f, [874, 876, 877], [95, 234, 132]))
        for x in (0, width):
            cv2.ellipse(
                pair,
                (x, th_top),
                (width // 2 - 10, reach),
                0,
                180,
                360,
                (12, 24, 113),
                -1,
            )
    for x0 in (left, left + width + int(28 + t * 4)):
        img[y_top0:y_top1, x0 : min(W, x0 + width)] = pair[:, : W - x0]
    if 873 <= f <= 879:
        img[175:329, 400:610] = np.linspace(
            (73, 187, 177), (215, 113, 160), 210
        ).astype("uint8")
    if 878 <= f <= 881:
        img[y_top0:y_top1] = _scan_glitch(
            img[y_top0:y_top1], f, n_slices=7, max_shift=28, y0=0, y1=th_top, salt=300
        )

    if f == 871:
        img[y_bot0:y_bot1] = cv2.addWeighted(
            img[y_bot0:y_bot1],
            0.52,
            _blur_h(_starburst_tile(W, th_bot, 1.0), 355),
            0.48,
            0,
        )
        img = _pixel_dissolve(
            img, _shot_navy_starbursts(870), 0.23, block=22, f=f, salt=307
        )
        return img

    if f == 872:
        sm = _starburst_tile(W, th_bot, phase + 1.0, petals=petals)
        img[y_bot0:y_bot1] = _blur_h(sm, 241)
        return img

    img[y_bot0 + 60 : y_bot1 - 40, 45:320] = (14, 14, 18)
    for idx, (x0, x1) in enumerate(((340, 845), (860, 1365), (1380, 1885))):
        img[y_bot0:y_bot1, x0:x1] = _starburst_tile(
            x1 - x0, th_bot, -phase * 0.9 + idx * 0.55, petals=petals, flip_y=True
        )

    if f >= 874:
        sweep = int(450 * np.exp(-(f - 874) * 0.32)) - 26 * (f - 878)
        for k in range(2):
            cx = 1260 + k * 265 + sweep
            cy = 240 + k * 55
            pts = np.array(
                [
                    [cx - 190, cy - 260],
                    [cx - 40, cy - 180],
                    [cx + 160, cy + 210],
                    [cx + 30, cy + 240],
                    [cx - 120, cy - 40],
                ],
                dtype=np.int32,
            )
            cv2.fillPoly(img, [pts], (12, 12, 18))

    return img


# ---------------------------------------------------------------------------
# SHOT 17: f887-888 noise dissolve -> f889-898 glowing cyan-orb tiles + striped disc
# ---------------------------------------------------------------------------
def _orb_tile(tw: int, th: int, phase: float, rng: np.random.Generator) -> np.ndarray:
    sw, sh = max(32, tw // 2), max(32, th // 2)
    x = np.linspace(-1.2, 1.2, sw, dtype=np.float32)
    y = np.linspace(-1.0, 1.0, sh, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)
    r = np.sqrt(xx * xx + yy * yy)
    pulse = 0.85 + 0.15 * math.sin(phase)
    cloud = cv2.resize(rng.standard_normal((20, 30), dtype=np.float32), (sw, sh))
    ray = np.sin(29 * np.arctan2(yy, xx) + phase + cloud)
    core = np.exp(-r * r * (6.3 / pulse)) * (0.92 + 0.16 * cloud + 0.16 * ray)
    halo = np.exp(-r * 2.5) * (1.0 + 0.23 * cloud)
    tile = np.zeros((sh, sw, 3), dtype=np.float32)
    tile[:, :, 0] = 3 + 18 * halo + 71 * core
    tile[:, :, 1] = 10 + 58 * halo + 154 * core
    tile[:, :, 2] = 29 + 146 * halo + 115 * core
    stars = rng.random((sh, sw)) < 0.005
    tile[stars] = (134, 194, 238)
    tile = np.clip(tile, 0, 255).astype(np.uint8)
    return cv2.resize(tile, (tw, th), interpolation=cv2.INTER_LINEAR)


def _shot_orb_tiles(f: int) -> np.ndarray:
    if f in (887, 888):
        prev = _shot_navy_starbursts(886)
        rng = _rng(f, 311)
        st = cv2.resize(
            rng.choice([18, 210, 222], size=(60, 107)).astype("uint8"),
            (W, H),
            interpolation=cv2.INTER_NEAREST,
        )
        img = _pixel_dissolve(
            prev,
            cv2.merge([st] * 3),
            0.32 if f == 887 else 0.56,
            block=18,
            f=f,
            salt=313,
        )
        incoming = _orb_tile(1480, 370, 0.6, rng)
        img[160:530, :1480] = _pixel_dissolve(
            incoming,
            img[160:530, :1480],
            0.43 if f == 887 else 0.22,
            block=18,
            f=f,
            salt=314,
        )
        return img

    t = f - 889
    rng = _rng(f, 317)
    noise = rng.normal(0, 7, (HH, HW, 1)).astype(np.float32)
    noise = cv2.resize(noise, (W, H), interpolation=cv2.INTER_NEAREST)
    if noise.ndim == 2:
        noise = noise[:, :, None]
    img = np.clip(np.full((H, W, 3), 193.0, dtype=np.float32) + noise, 0, 255).astype(
        np.uint8
    )

    img = cv2.add(img, (15, 15, 15, 0))
    y_top0, y_top1 = 161, 536
    y_bot0, y_bot1 = 544, 919
    th = y_top1 - y_top0
    phase = t * 0.5

    img[y_top0:y_top1, 127:726] = _orb_tile(599, th, phase, rng)
    img[y_top0:y_top1, 753:1348] = _orb_tile(595, th, phase + 0.7, rng)
    img[y_top0 + 40 : y_top1 - 20, 1482:1782] = (14, 16, 22)

    if f == 890:
        sm = _orb_tile(W, th, phase + 1.2, rng)
        img[y_bot0:y_bot1] = _blur_h(sm, 241)
    else:
        img[y_bot0 + 60 : y_bot1 - 30, 80:360] = (14, 16, 22)
        img[y_bot0:y_bot1, 568:1169] = _orb_tile(601, th, phase + 1.4, rng)
        img[y_bot0:y_bot1, 1214:1816] = _orb_tile(602, th, phase + 2.1, rng)

    if f == 889:
        img[y_bot0:y_bot1, :1200] = 205
        img[y_bot0:y_bot1] = _blur_h(img[y_bot0:y_bot1], 215)
        return _pixel_dissolve(img, _shot_orb_tiles(888), 0.16, block=18, f=f, salt=321)

    if 892 <= f <= 896:
        # Catch and drag the bright exposure into the next scanlines.
        if f <= 894:
            trail = img[322:327].mean(axis=0).astype(np.uint8)
            gain = np.linspace(1.42, 0.0, 164, dtype="f")[:, None, None]
            gain = gain * rng.uniform(0.3, 1.8, (1, W, 1)).astype("f")
            img[326:490] = np.clip(
                img[326:490] * 0.43 + trail[None, :, :] * gain, 0, 255
            ).astype("uint8")
        for y0, h, dx in [
            (225, 25, -28),
            (267, 54, 62),
            (383, 69, -105),
            (485, 18, 29),
        ]:
            img[y0 : y0 + h] = np.roll(img[y0 : y0 + h], dx, axis=1)
    if f >= 892:
        cx = 92 + 90 * (f - 893)
        disc = img.copy()
        _striped_disc(
            disc,
            cx,
            805,
            246,
            angle_deg=-102 + 9 * (f - 893),
            stripe_w=21,
            c1=(71, 63, 159),
            c2=(213, 193, 219),
        )
        section = slice(0, max(1, cx + 290))
        img[550:, section] = _blur_h(disc[550:, section], 77 if f <= 894 else 45)

    def badge(x, y, w, h):
        img[y : y + h, x : x + w] = np.linspace(
            (92, 230, 182), (226, 135, 180), w, dtype="uint8"
        )

    if 892 <= f <= 895:
        badge(655 - 36 * (f - 892), 745 - 42 * (f - 892), 244, 95)
    if 893 <= f <= 896:
        badge(629, 188, 144, 137)
        img[810:903, 35:221] = (55, 172, 222)
    if 894 <= f <= 897:
        badge(1635, 823, 240, 143)
        img[142:206, 1432:1555] = (225, 222, 218)
    if f >= 896:
        img[320:542, :1368] = np.roll(img[320:542, :1368], 33 * (f - 895), axis=1)
    return img


# ---------------------------------------------------------------------------
# SHOT 18: f899-906 dark CRT scanline room + bright cyan/periwinkle panels
# ---------------------------------------------------------------------------
def _signal(img, f):
    # Nonuniform horizontal phase and noise, with a trail from the left on bright lines.
    rng = _rng(f, 871)
    y = np.arange(H, dtype=np.float32)[:, None]
    x = np.arange(W, dtype=np.float32)[None, :]
    dy = rng.normal(0, 2.1, (H, 1)).astype("f")
    drift = dy * 2 + np.sin(0.31 * y + f) * 2
    drift += (rng.random((H, 1)) < 0.13) * dy * 16
    if f >= 914:
        frost = np.exp(-(((x - 1250) / 420) ** 2) - ((y - 540) / 380) ** 2)
        drift = drift + frost * dy * 7
    else:
        frost = 0.46 if 901 <= f <= 905 else 0.09
    img = cv2.remap(
        img,
        x + drift,
        np.broadcast_to(y, (H, W)),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )
    ghost = cv2.blur(img, (85, 1), anchor=(84, 0))
    img = cv2.addWeighted(img, 0.72, ghost, 0.28, 0)
    if f < 899:
        img = cv2.addWeighted(img, 0.94, cv2.GaussianBlur(img, (9, 9), 2), 0.06, 0)
    scan = (27 if f < 899 else 14) * np.sin(y * 1.26) + rng.normal(
        0, 12, (H, 1)
    ).astype("f")
    snow = cv2.resize(
        rng.standard_normal((H // 3, W // 4), dtype=np.float32),
        (W, H),
        interpolation=cv2.INTER_NEAREST,
    )
    voltage = scan + snow * (5 + frost * 62)
    wide = cv2.resize(rng.standard_normal((H // 4, W // 110), dtype=np.float32), (W, H))
    voltage += wide * (14 + 29 * frost)
    return np.clip(img.astype("f") + voltage[:, :, None], 0, 255).astype("uint8")


def _crt_panel(tw: int, th: int, tint, rng: np.random.Generator) -> np.ndarray:
    sw, sh = max(32, tw // 2), max(32, th // 2)
    x = np.linspace(-1.0, 1.0, sw, dtype=np.float32)
    y = np.linspace(-1.0, 1.0, sh, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)
    dip = np.exp(-((xx * 1.4) ** 2 + (yy * 1.3) ** 2) * 2.2) * 0.77
    scan = (np.sin(np.arange(sh, dtype=np.float32) * math.pi * 0.5) * 0.08)[:, None]
    n = rng.normal(0.0, 0.05, (sh, sw)).astype(np.float32)
    lum = np.clip(1.0 - dip + scan + n, 0.15, 1.1)
    p = np.zeros((sh, sw, 3), dtype=np.float32)
    for c in range(3):
        p[:, :, c] = tint[c] * lum
    p = np.clip(p, 0, 255).astype(np.uint8)
    out = cv2.resize(p, (tw, th), interpolation=cv2.INTER_LINEAR)
    for _ in range(10):
        sy = int(rng.integers(0, th - 6))
        sh_b = int(rng.integers(2, 8))
        out[sy : sy + sh_b] = np.clip(
            out[sy : sy + sh_b].astype(np.int32) + int(rng.integers(-35, 35)), 0, 255
        ).astype(np.uint8)
    return out


def _shot_crt_panels(f: int) -> np.ndarray:
    rng = _rng(f, 331)
    is_blue = 901 <= f <= 905
    bg_base = (48, 52, 66) if is_blue else (58, 61, 64)
    img = _crt_bg(f, base=bg_base, noise_amp=18.0)

    tint = (148, 162, 232) if is_blue else (212, 240, 248)
    edge_col = (142, 155, 225) if is_blue else (238, 244, 246)

    y_top0, y_top1 = 154, 535
    y_bot0, y_bot1 = 546, 927
    th = y_top1 - y_top0

    img[y_top0:y_top1, 133:749] = _crt_panel(616, th, tint, rng)
    img[y_top0:y_top1, 785:1406] = _crt_panel(621, th, tint, rng)
    img[y_top0 + 40 : y_top1 - 30, 1521:1831] = edge_col

    img[y_bot0 + 60 : y_bot1 - 30, 28:336] = edge_col
    img[y_bot0:y_bot1, 493:1112] = _crt_panel(619, th, tint, rng)
    img[y_bot0:y_bot1, 1167:1783] = _crt_panel(616, th, tint, rng)

    if f <= 900:
        _striped_disc(img, 690 + (f - 899) * 40, 825, 225, angle_deg=-25, stripe_w=18)
    elif f <= 905:
        _checker_patch(img, 760, 680, 320, 340, 20, (55, 62, 85), (125, 138, 185))
    else:
        _checker_patch(img, 830, 680, 320, 340, 24, (28, 30, 36), (225, 232, 238))
    return img


# ---------------------------------------------------------------------------
# SHOT 19: f907-913 phosphor-green CRT glitch cloud
# ---------------------------------------------------------------------------
def _shot_phosphor_green(f: int) -> np.ndarray:
    t = f - 907
    img = _crt_bg(f, base=(51, 54, 57), noise_amp=15.0)
    rng = _rng(f, 347)

    mask = np.zeros((H, W), dtype=np.uint8)
    shift_x = -260 if t == 0 else (-110 if t == 1 else 0)
    pts = np.array(
        [
            [360 + shift_x, 340],
            [820 + shift_x, 310],
            [920 + shift_x, 420],
            [1140 + shift_x, 450],
            [1220 + shift_x, 680],
            [960 + shift_x, 740],
            [440 + shift_x, 730],
            [240 + shift_x, 620],
            [320 + shift_x, 470],
        ],
        dtype=np.int32,
    )
    cv2.fillPoly(mask, [pts], 255)
    cv2.rectangle(mask, (480 + shift_x, 260), (760 + shift_x, 410), 255, -1)
    cv2.rectangle(mask, (520 + shift_x, 450), (780 + shift_x, 515), 0, -1)

    if t <= 1:
        mask = _blur_h(mask, 225 if t == 0 else 115)
    else:
        mask = _blur_h(mask, 35)

    m_f = mask.astype(np.float32) / 255.0
    y_scan = (0.78 + 0.22 * np.sin(np.arange(H, dtype=np.float32) * 0.7 + t))[:, None]
    m_f *= y_scan
    green_col = np.array([72, 215, 118], dtype=np.float32)
    out = img.astype(np.float32) * (1.0 - m_f[:, :, None] * 0.88) + green_col * (
        m_f[:, :, None] * 0.88
    )
    img = np.clip(out, 0, 255).astype(np.uint8)

    img = _scan_glitch(img, f, n_slices=16, max_shift=130, y0=240, y1=780, salt=353)
    for _ in range(10):
        sy = int(rng.integers(240, 780))
        img[sy : sy + 3, 0:1500] = (55, 165, 92)
    if t >= 2:
        img[885:912, 820:1040] = (205, 212, 210)
    return img


# ---------------------------------------------------------------------------
# SHOT 20: f914-916 glitch transition -> f917-926 final CRT panel + white C-ring
# ---------------------------------------------------------------------------
def _shot_closing_ring(f: int) -> np.ndarray:
    img = _crt_bg(f, base=(54, 57, 60), noise_amp=16.0)
    rng = _rng(f, 367)

    # Left glowing CRT panel matching REF proportions (x=0..820, y=245..835)
    px0, px1, py0, py1 = 0, 820, 245, 835
    panel = _crt_panel(px1 - px0, py1 - py0, (196, 232, 238), rng)
    for _ in range(24):
        sy = int(rng.integers(0, py1 - py0 - 10))
        sh = int(rng.integers(3, 12))
        panel[sy : sy + sh] = (
            panel[sy : sy + sh].astype(np.float32) * rng.uniform(0.55, 0.88)
        ).astype(np.uint8)
    img[py0:py1, px0:px1] = panel

    # Right glowing white C-ring (cx=1415, r_out=380, r_in=260) + textured interior cloud
    cx, cy, r_out, r_in = 1415, 540, 380, 260
    y0, y1 = cy - r_out, cy + r_out
    x0, x1 = cx - r_out, min(W, cx + r_out)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r_out
    cloud = np.exp(-d * d * 1.85)
    n = rng.normal(0.0, 0.28, ((y1 - y0) // 4, (x1 - x0) // 4)).astype(np.float32)
    n = cv2.resize(n, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
    alpha = np.clip(cloud * 0.78 + n * cloud * 0.50, 0.0, 0.90)[:, :, None]
    cloud_col = np.array([156, 186, 192], dtype=np.float32)
    roi = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = np.clip(roi * (1.0 - alpha) + cloud_col * alpha, 0, 255).astype(
        np.uint8
    )

    turn = np.interp(f, [914, 917, 918, 921, 924, 926], [-136, -69, -53, -28, 33, 61])
    _draw_c_ring(
        img,
        cx,
        cy,
        r_out,
        r_in,
        gap_half_deg=34.0,
        color=(246, 244, 245),
        gap_angle=turn,
    )
    if f >= 923:
        _checker_patch(img, 1280, 80, 136, 125, 60, (54, 90, 96), (106, 78, 85))
        img[520:570, 468:1010] = _blur_h(img[516:566, 610:1152], 65)
        cv2.rectangle(img, (96, 45), (300, 153), (85, 92, 94), 2)
        cv2.rectangle(img, (150, 900), (430, 1020), (93, 105, 102), 2)

    if 918 <= f <= 921:
        shift = (f - 918) * 18
        img[420:540, 120 + shift : 260 + shift] = (32, 108, 102)
        img[520:650, 260 + shift : 455 + shift] = (118, 32, 52)
        img[520:650, 405 + shift : 505 + shift] = (28, 95, 92)
        img[520:640, 1460:1660] = (128, 38, 56)
        img[520:640, 1380:1475] = (32, 112, 96)

    if f == 914:
        prev = _shot_phosphor_green(913)
        img = _pixel_dissolve(prev, img, 0.34, block=24, f=f, salt=373)
        img = _scan_glitch(img, f, n_slices=20, max_shift=160, y0=120, y1=960, salt=375)
        return img
    elif f == 915:
        prev = _shot_phosphor_green(913)
        img = _pixel_dissolve(prev, img, 0.72, block=24, f=f, salt=377)
        img = _scan_glitch(img, f, n_slices=24, max_shift=190, y0=120, y1=960, salt=379)
        return img
    elif f == 916:
        img = _scan_glitch(img, f, n_slices=26, max_shift=150, y0=100, y1=980, salt=381)
        return img

    n_sl = 14 if f <= 921 else 10
    max_sh = 75 if f <= 921 else 55
    img = _scan_glitch(
        img, f, n_slices=n_sl, max_shift=max_sh, y0=100, y1=980, salt=383
    )
    if f in (919, 920, 921):
        sub = img[120:960, 1020:1900]
        pix = cv2.resize(sub, (44, 42), interpolation=cv2.INTER_AREA)
        pix = cv2.resize(pix, (880, 840), interpolation=cv2.INTER_NEAREST)
        img[120:960, 1020:1900] = cv2.addWeighted(sub, 0.55, pix, 0.45, 0)
    img = _rgb_split(img, 4, 0, -4, 0)
    return img


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------
def render(f: int) -> np.ndarray:
    """Render absolute frame f (682..926 inclusive) as (1080, 1920, 3) uint8 RGB."""
    f = int(f)
    if f <= 682:
        return _shot_orange_flash(f)
    if f <= 701:
        return _shot_magenta_tiles(f)
    if f <= 709:
        return _shot_periwinkle_cobalt(f)
    if f <= 730:
        return _shot_pink_starburst(f)
    if f <= 737:
        return _shot_mint_pink(f)
    if f <= 745:
        return _shot_rainbow_banner(f)
    if f <= 751:
        return _shot_charcoal_emerald(f)
    if f <= 758:
        return _shot_magenta_banner(f)
    if f <= 772:
        return _shot_emerald_block(f)
    if f <= 789:
        return _shot_top_disc_glitch(f)
    if f <= 795:
        return _shot_dusty_pink_tiles(f)
    if f <= 814:
        return _shot_teal_block(f)
    if f <= 836:
        return _shot_petrol_kaleidoscope(f)
    if f <= 849:
        return _shot_debris_band(f)
    if f <= 868:
        return _shot_c_ring_reveal(f)
    if f <= 886:
        navy = _shot_navy_starbursts(f)
        return _signal(navy, f) if f >= 883 else navy
    if f <= 898:
        return _signal(_shot_orb_tiles(f), f)
    if f <= 906:
        return _signal(_shot_crt_panels(f), f)
    if f <= 913:
        return _signal(_shot_phosphor_green(f), f)
    return _signal(_shot_closing_ring(f), f)
