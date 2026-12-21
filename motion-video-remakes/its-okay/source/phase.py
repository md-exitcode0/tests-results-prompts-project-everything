"""Phase: green folding glass, torn signal windows and subtractive plates.

All coordinates on the cutting table are in sixths of the final resolution.
The moving reflections inside the windows are generated at pixel resolution.
"""

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
PAPER = (210, 211, 210)
INK = (15, 14, 18)
FOREST = (11, 51, 23)
ICE = (196, 239, 204)
ROSE = (191, 0, 76)
LEMON = (218, 226, 9)
POOL = (32, 230, 205)
NAVY = (25, 24, 86)
BLUE = (35, 48, 206)
MAGENTA = (202, 0, 150)
RED = (159, 0, 37)


def q(x):
    return round(6 * x)


def board(color=PAPER):
    return np.full((1080, 1920, 3), color, np.uint8)


def box(im, x, y, w, h, c):
    cv.rectangle(im, (q(x), q(y)), (q(x + w) - 1, q(y + h) - 1), c, -1)


def poly(im, pts, c):
    cv.fillPoly(im, [np.int32(np.array(pts) * 6)], c, cv.LINE_AA)


def line(im, x, y, X, Y, c, weight=1):
    cv.line(im, (q(x), q(y)), (q(X), q(Y)), c, weight, cv.LINE_AA)


def paste(im, m, x, y):
    u, v = q(x), q(y)
    h, w = m.shape[:2]
    a, b = max(u, 0), max(v, 0)
    r, s = min(u + w, 1920), min(v + h, 1080)
    if a < r and b < s:
        im[b:s, a:r] = m[b - v : s - v, a - u : r - u]


def chip(im, x, y, w=17, h=9, cold=False):
    colors = (
        [(38, 173, 162), (245, 129, 178)]
        if cold
        else [(243, 122, 162), (251, 237, 121)]
    )
    paste(
        im,
        np.broadcast_to(np.linspace(*colors, q(w), dtype="uint8"), (q(h), q(w), 3)),
        x,
        y,
    )


def blocks(m, n):
    if n <= 1:
        return m
    h, w = m.shape[:2]
    return cv.resize(
        cv.resize(m, (max(1, w // n), max(1, h // n)), interpolation=cv.INTER_AREA),
        (w, h),
        interpolation=cv.INTER_NEAREST,
    )


def smear(m, n):
    return cv.blur(m, (q(n), 1)) if n > 0 else m


def tear(im, y, h, offset):
    rows = im[q(y) : q(y + h)]
    rows[:] = np.roll(rows, q(offset), axis=1)


def split(im, dx, dy=0):
    for channel, d in ((0, -1), (2, 1)):
        im[:, :, channel] = np.roll(
            im[:, :, channel], (d * q(dy), d * q(dx)), axis=(0, 1)
        )
    return im


def ramp(z, *cols):
    table = np.vstack(
        [np.linspace(a, b, 64, endpoint=False) for a, b in zip(cols, cols[1:])]
    ).astype("uint8")
    return table[np.uint8(np.clip(z * (len(table) - 1), 0, len(table) - 1))]


def pixels(im, f, amount=1, x=160, y=90, r=60, size=3):
    rng = np.random.default_rng(f)
    pos = rng.normal([x, y], [r, r * 0.67], (int(1200 * amount), 2))
    for (u, v), s in zip(pos, rng.uniform(0.3, size, len(pos))):
        if 0 < u < 320 and 0 < v < 180:
            color = im[
                int(v * 6), int(u * 6 + rng.uniform(-r * 5, r * 5)) % 1920
            ].tolist()
            box(im, u, v, s, s, color)


def tracks(im, seed, c, count=22):
    rng = np.random.default_rng(seed)
    for i in range(count):
        x, y = rng.uniform(0, 320), rng.uniform(0, 180)
        d = rng.uniform(-180, 180)
        line(im, x, y, x + d, y, c, 1 if i % 7 else 3)
        if i % 3 == 0:
            line(im, x, y, x, y + 100, c)


def arrows(im, x, y, n, colors, blur=0, scale=1):
    dest = im.copy()
    for j in range(n):
        poly(
            dest,
            [
                (x + (a + j * 35) * scale, y + b * scale)
                for a, b in [(0, 0), (24, 0), (42, 21), (24, 42), (0, 42), (18, 21)]
            ],
            colors[j % len(colors)],
        )
    a, b = max(0, q(y)), min(1080, q(y + 42 * scale))
    im[a:b] = smear(dest[a:b], blur)


def arc(im, x, y, r, angle, width, c, span=260):
    cv.ellipse(im, (q(x), q(y)), (q(r), q(r)), angle, 0, span, c, q(width), cv.LINE_AA)


def terminal(im, x, y, c):
    for i, t in enumerate(
        ("> map --letters --cols 96", "  frame 0047/0048  0%", "  0x8F  RAW FEED_")
    ):
        cv.putText(
            im, t, (q(x), q(y + 5 * i)), cv.FONT_HERSHEY_PLAIN, 1.95, c, 2, cv.LINE_AA
        )


def dial(im, x, y, c):
    cv.putText(
        im, "82% 0xA1", (q(x), q(y)), cv.FONT_HERSHEY_COMPLEX, 5.8, c, 13, cv.LINE_AA
    )
    tear(im, y - 10, 3, -6)
    tear(im, y - 4, 2, 4)


def glass(w, h, t, palette, origin=(0.5, 0.5), fold=0, bend=0.35):
    """Reflect a strip light in successive planes of a folded aperture.
    Alter the angle before the folds to bend a flat prism into a ribbon.
    """
    x = (np.arange(q(w), dtype="f") / q(w) - origin[0]) * w / h * 2
    y = (np.arange(q(h), dtype="f")[:, None] / q(h) - origin[1]) * 2
    if fold:
        x, y = abs(x), abs(y)
    r = np.sqrt(x * x + y * y)
    a = np.arctan2(y, x)
    if fold == 2:
        a = np.minimum(a, np.pi / 2 - a)
    a += bend * np.sin(2.2 * r + t) + t * 0.42
    u, v = r * np.cos(a), r * np.sin(a)
    # A fan of mirror facets. Each changes the incidence angle of the
    # next strip. Keep the slope breaks hard, even in the dark facets.
    s = a * 3.6 + 0.22 * np.sin(7 * a + 2 * r) + 0.3 * r
    for j in range(3):
        ca, sa = np.cos(0.84 * j + 0.26 * t).item(), np.sin(0.84 * j + 0.26 * t).item()
        u, v = abs(u * ca - v * sa - 0.33 + j * 0.08), abs(u * sa + v * ca - 0.22)
        s += np.where(u < v, 0.95, -0.22) + u * 0.36
    s += np.sin(4 * u - v + t) * 0.24
    strip = s - np.floor(s)
    z = 0.09 + 0.31 * strip**3 + 0.13 * np.sin(v * 13 + s) + 0.1 * np.cos(s * 4)
    z += 0.43 * ((strip < 0.17) & (np.sin(s * 2) > 0.1)) + 0.44 * np.exp(-78 * strip)
    z += 0.24 * (np.cos(4 * u + 3 * v + t) > 0.93)
    if w == 282:
        z = np.where(z > 0.22, 1, 0.06)
    if w == 148:
        d = x * 0.37 + y + 0.18 * np.sin(2 * x + t)
        z += 0.96 * np.exp(-30 * abs(d + 0.19)) + 0.6 * np.exp(-9 * abs(d - 0.47))
    if w == 320:
        band = abs(x) + abs(y) * 0.87
        if 499 <= round(t / 0.51) <= 503:
            z += 0.61 * ((band < 1.01) & (band > 0.56))
    return ramp(z, *palette)


def ribbons(w, h, t, colors, origin=(0.5, 0.5), curl=1):
    """Fans of tapered, twisting slivers. Adjacent faces share a spine."""
    rng = np.random.default_rng(834)
    m = np.full((q(h), q(w), 3), colors[0], np.uint8)
    d = np.linspace(0, 1, 86)
    for k in range(55):
        a = rng.uniform(-np.pi, np.pi) + t * 0.28
        phase = rng.uniform(-3, 3)
        theta = a + curl * (
            d * rng.uniform(-1.7, 1.7) + 0.46 * np.sin(d * 5 + phase + t)
        )
        length = d * rng.uniform(0.51, 1.2)
        center = np.array(
            [
                q(w) * (origin[0] + length * np.cos(theta)),
                q(h) * (origin[1] + length * np.sin(theta)),
            ]
        ).T
        width = (
            q(h)
            * (0.41 if w in (137, 242, 231) else 0.17)
            * rng.uniform(0.05, 1)
            * np.sin(phase + d * 6 + t)
            * d**0.8
        )
        ortho = np.array([-np.sin(theta) * width, np.cos(theta) * width]).T
        for mul, idx in [
            (1, rng.integers(1, 4)),
            (0.25, rng.integers(1, 4)),
            (0.035, 4),
        ]:
            pts = np.vstack([center, (center + ortho * mul)[::-1]])
            cv.fillPoly(m, [np.int32(pts)], colors[idx], cv.LINE_AA)
    return m


def emerald(f):
    im = board(FOREST)
    if f < 480:
        rng = np.random.default_rng(99)
        im[:] = cv.resize(
            rng.integers(0, 19, (36, 64, 1), np.uint8), (1920, 1080), interpolation=0
        )[:, :, None] + (0, 38, 7)
        box(im, 0, 83, 320, 22, (6, 85, 19))
        box(im, 0, 109, 320, 48, (19, 24, 17))
        box(im, 0, 158, 320, 15, (13, 1, 15))
        pixels(im, 477, 1.4, 154, 91, 130, 6)
        for x, y in [(17, 72), (90, 70), (113, 44), (171, 17), (200, 43), (140, 18)]:
            box(im, x, y, 5, 5, (47, 165, 42))
        box(im, 205 + (f - 477) * 3, 55 - (f - 477) * 3, 33, 16, (35, 204, 76))
        chip(im, 52, 126, 26, 11)
        if f > 477:
            box(im, 254, 33, 34, 16, (140, 209, 103))
        return split(im, 4)
    if f <= 485 or f >= 492:
        size = {
            480: 238,
            481: 198,
            482: 118,
            483: 114,
            484: 67,
            485: 64,
            492: 232,
            493: 248,
        }.get(f, 320)
        t = {483: 482, 493: 492, 495: 494, 498: 497, 500: 499, 503: 502, 505: 504}.get(
            f, f
        )
        m = glass(
            320,
            180,
            t * 0.51,
            [FOREST, (13, 73, 32), (22, 108, 52), (57, 216, 95), ICE],
            fold=2,
            bend=0.16,
        )
        if 494 <= f <= 505:
            # Fold the polished surface along four moving, bevelled seams.
            b, a = np.ogrid[:540, :960]
            a = np.abs(a.astype("f") - 480) / 270
            b = np.abs(b.astype("f") - 270) / 270
            # Facets reflect across both axes; a square aperture opens for two frames.
            hi, lo = np.maximum(a, b), np.minimum(a, b)
            facet = hi + 0.1 * lo + 0.036 * np.sin(9 * lo + 5 * hi + t)
            glint = np.sin(17 * facet + 4 * np.sin(5 * lo + t) + t) ** 8
            if t == 502:
                aperture = hi + 0.09 * lo**2 + 0.045 * np.cos(6 * lo)
                edge = 1.12 * (
                    (aperture > 0.39) & (aperture < 0.545) & (lo < 0.34)
                ).astype("f")
                edge += 0.46 * np.exp(-2100 * (aperture - 0.376) ** 2)
                edge += 0.47 * ((hi < 0.325) & (hi > 0.26)) + 0.21 * (hi < 0.15)
                edge += 0.92 * ((hi > 0.78) & (hi < 0.94) & (lo > 0.44) & (lo < 0.70))
                edge += np.clip(3 * (a - 1.18) - 4 * b, 0, 1) * (0.5 + glint)
            elif t == 494:
                arc = np.abs(hi - 0.7 - 0.91 * lo**2)
                edge = 0.89 * ((arc < 0.049) & (lo < 0.233)) + 0.9 * (
                    (a > 1.05 + 2 * b) & (a < 1.7 + 1.3 * b) & (b < 0.25)
                )
                edge += 0.4 * glint * (lo > 0.35) * (hi < 1.15)
            elif t in (497, 504, 496):
                seam = np.maximum(hi * 0.28 + lo, hi - 0.37 * lo)
                corner = np.abs((a + 0.14) * (b + 0.14) - (0.49 if t == 497 else 0.28))
                edge = 0.81 * (np.abs(seam - 0.24) < 0.045) * (
                    lo < 0.11
                ) + 0.68 * np.clip(1 - corner * 33, 0, 1)
                edge += 0.66 * glint * ((hi > 1.12) & (lo > 0.26)) + 0.21 * (
                    np.abs(corner - 0.08) < 0.012
                )
                if t == 504:
                    edge *= 0.58
            elif t == 499:
                edge = np.clip(1 - abs(a + 2 * b - 1.42) * 8, 0, 1) * (
                    a > 0.92
                ) + glint * 0.28 * (hi > 0.91)
            elif t == 501:
                edge = np.clip((1.08 - hi - 0.42 * lo) * 10, 0, 1) * np.clip(
                    (hi + 0.4 * lo - 0.58) * 18, 0, 1
                )
            edge += (
                glint * 0.24 * (facet > 0.4) * np.clip(np.sin(12 * hi + t) + 0.5, 0, 1)
            )
            highlights = cv.resize(edge.astype("f"), (1920, 1080))
            m = np.clip(
                m * 0.53
                + np.array([1, 26, 6], dtype="f")
                + highlights[:, :, None] * np.array([98, 156, 104], dtype="f"),
                0,
                255,
            ).astype("uint8")
        y, x = np.ogrid[-540:540, -960:960]
        u, v = abs(x) / q(size / 2), abs(y) / q(size / 2)
        if f in (482, 483):
            mask = (np.maximum(u, v) - 0.2 * np.minimum(u, v) < 0.8) | (
                (abs(x) > 615) & (abs(y) > 345) & (abs(x) + abs(y) > 1190)
            )
        elif 492 <= f <= 493:
            mask = u + v * 1.38 < 1.1
            m[(u + v * 1.38 < 0.69) & (u + v * 1.38 > 0.33)] = (32, 171, 69)
            m[mask & (u > 0.81) & (u + v * 1.38 > 0.93)] = ICE
        elif size < 150:
            mask = (u * u + v * v) < 1
        else:
            mask = np.ones((1080, 1920), bool)
        cv.copyTo(m, mask.astype("uint8"), im)
        if f == 498:
            im[370:720, 760:1160] = np.flip(im[370:720, 760:1160], 0)
        if f in (499, 500):
            im[72:1008, 492:1428] = cv.addWeighted(
                im[72:1008, 492:1428], 0.25, board(FOREST)[72:1008, 492:1428], 0.75, 0
            )
        if f in (495, 496):
            tear(im, 68, 16, 11)
        if f >= 504:
            im = blocks(im, 15 if f == 504 else 28)
    if f <= 484:
        chip(im, 160, 114, 42, 17)
    if f == 480:
        box(im, 256, 35, 33, 15, ICE)
    if 483 <= f <= 484:
        box(im, 161, 157, 18, 8, ICE)
    if 485 <= f <= 489:
        dial(im, 69, 91, (120, 0, 216))
        if f <= 487:
            box(im, 154, 103, 30, 11, ICE)
        else:
            box(im, 265, 45, 18, 9, ICE)
    if 498 <= f <= 499:
        box(im, 275, 60, 12, 11, ICE)
    return im


def carrier(m, f):
    im = blocks(smear(m, [68, 26, 4][f - 577 if f >= 577 else f - 527]), 28)
    pixels(im, f, 1.5, 173, 76, 62, 8)
    for y, h, c in [
        (0, 20, (109, 112, 129)),
        (20, 25, (237, 240, 139)),
        (51, 84, (85, 15, 195)),
        (135, 19, (117, 21, 137)),
    ]:
        sl = im[q(y) : q(y + h)]
        sl[:] = cv.addWeighted(sl, 0.68, np.full_like(sl, c), 0.32, 0)
    return split(im, 4, 2)


def relay(f):
    if f in (506, 521, 569):
        im = board({506: (228, 73, 158), 521: (176, 0, 112), 569: (201, 0, 122)}[f])
        rng = np.random.default_rng(f)
        box(im, 147, 30, 180, 77, (216, 60, 137) if f == 506 else im[0, 0].tolist())
        return cv.add(
            im,
            cv.resize(
                rng.integers(0, 21 if f == 569 else 5, (45, 80, 3), np.uint8),
                (1920, 1080),
                interpolation=0,
            ),
        )
    im = board()
    if f <= 512:
        tracks(im, 22, (175, 168, 134))
        tracks(im, 1, (229, 204, 41), 9)
        m = ribbons(
            139,
            81,
            (f - 507) * 0.17,
            [(42, 35, 2), (65, 54, 0), (106, 95, 16), (219, 188, 55), (255, 238, 150)],
            (0.52, 0.38),
        )
        paste(im, m, 69 - (f - 507), 31)
        for x, y, w in [
            (70, 44, 14),
            (83, 91, 27),
            (116, 92, 25),
            (141, 34, 37),
            (92, 34, 14),
        ]:
            box(im, x, y, w, 9, (158, 153, 123))
        tear(im, 98, 5, -10)
        tear(im, 103, 2, 9)
        if f < 511:
            chip(im, 101, 63, 34, 9)
        if 509 <= f <= 510:
            chip(im, 185, 55, 26, 25)
        x = 291 - 24 * (f - 507)
        y = 74 + 16 * (f - 507)
        poly(
            im,
            [(x, y + 16), (x + 30, y - 10), (x + 42, y + 3), (x + 16, y + 23)],
            (244, 219, 5),
        )
        if f >= 511:
            chip(im, 118, 105, 43, 25)
            chip(im, 186, 144, 17, 17)
        if f == 507:
            im[:, q(113) :] = smear(im[:, q(113) :], 93)
    elif f <= 520:
        if f >= 516:
            im[:] = LEMON
        tracks(im, 40, (185, 155, 65), 13)
        box(im, 67, 38, 141, 76, (161, 255, 12))
        m = ribbons(
            231,
            122,
            (f - 513) * 0.21,
            [(220, 253, 18), (29, 15, 4), (184, 14, 22), (129, 3, 23), (245, 44, 20)],
            (0.46, 0.31),
            1.1,
        )
        m[:, :, 0][:, 30:840] //= 3
        paste(im, m, 51, 29)
        box(im, 218, 21, 42, 25, (27, 227, 29) if f >= 518 else (189, 34, 42))
        terminal(im, 13, 149, (87, 4, 23))
        box(im, 51, 155, 42, 17, (198, 155, 21))
        if f <= 515:
            im[:, :, 2] = cv.add(im[:, :, 2], 130)
            im = split(im, 13, 3)
        if f >= 516:
            im[34:750, 292:840] = smear(im[34:750, 292:840], 6)
        if f >= 518:
            box(im, 134, 69, 43, 27, (133, 140, 18))
        if f >= 519:
            pixels(im, f, 0.9, 130, 65, 70, 5)
            im = blocks(im, 12 if f == 519 else 26)
    elif f <= 526:
        im[:] = INK
        paste(
            im,
            glass(
                265,
                67,
                f * 0.24,
                [INK, (39, 25, 35), (72, 55, 61), (83, 69, 66)],
                (0.4, 0.48),
            ),
            3 - (f - 525) * 3,
            0,
        )
        m = ribbons(
            300,
            108,
            f * 0.15,
            [INK, (28, 8, 16), (99, 0, 34), (66, 0, 19), RED],
            (0.64, 0.39),
            0,
        )
        paste(im, smear(m, 15), 20, 68)
        arrows(
            im,
            33 + 8 * (526 - f),
            74,
            5,
            [RED, (141, 0, 29), (175, 4, 42), (122, 0, 29), (83, 0, 28)],
            (526 - f) * 5,
        )
        chip(im, 17, 88, 34, 17)
        chip(im, 195, 79, 35, 17)
        box(im, 184, 159, 35, 6, PAPER)
        dial(im, 138, 140, INK)
        if f < 524:
            im = smear(im, 55 if f == 522 else 10)
    elif f <= 535:
        tracks(im, 449, (145, 145, 161))
        tracks(im, 799, (50, 57, 144), 10)
        m = glass(
            160,
            82,
            (f - 530) * 0.14,
            [(2, 3, 33), (7, 11, 60), (26, 39, 113), (59, 76, 170), (96, 119, 201)],
            (0.59, 0.59),
        )
        paste(im, m, 73 + max(0, 530 - f) ** 3 * 5, 64)
        if f < 530:
            return carrier(im, f)
        box(im, 66, 100, 185, 10, PAPER)
        box(im, 190, 123, 48, 7, PAPER)
        tear(im, 106, 4, 20)
        if f >= 532:
            tear(im, 66, 15, 23)
            tear(im, 89, 10, 21)
        x = 182 + 10 * (f - 530)
        poly(
            im,
            [(193, f - 530 + 3), (x + 26, 78), (x, 98), (x - 11, 83), (x + 8, 70)],
            (46, 54, 170),
        )
        if f < 533:
            box(im, 69, 36, 30, 8, INK)
        if f == 535:
            chip(im, 263, 80, 34, 25, True)
    elif f <= 549:
        tracks(im, 604, (168, 181, 180), 12)
        if f >= 545:
            box(im, 22, 14, 295, 141, LEMON)
        box(im, 65, 40, 172, 100, (236, 120, 172))
        box(im, 69, 51, 162, 98 if f <= 540 else 78, POOL)
        c = ROSE if f < 541 else NAVY if f < 545 else INK
        cv.circle(im, (q(66), -39), q(66), c, -1, cv.LINE_AA)
        poly(
            im,
            [
                (228, 180),
                (253, 132),
                (253, 97),
                (275, 53),
                (275, 86),
                (292, 86),
                (292, 180),
            ],
            (239, 120, 181) if f < 546 else (246, 134, 34),
        )
        m = glass(
            148,
            78,
            0.05 * f,
            [INK, (4, 7, 21), (27, 8, 15), (75, 3, 26), (248, 253, 124)],
            (0.43, 0.62),
            bend=0.06,
        )
        paste(im, split(m, 8, 3), 78, 51)
        box(im, 0, 86, 74, 34, c)
        box(im, 42, 89, 33, 7, (141, 206, 118))
        box(im, 212, 71, 16, 8, (128, 231, 23))
        box(im, 180, 159, 103, 2, ROSE)
        tear(im, 94, 9, 22)
        overlay = im.copy()
        for k in range(3):
            poly(
                overlay,
                [(97, 106), (139 + 27 * k, 41), (243, 46 + 17 * k)],
                [(197, 1, 25), (6, 15, 139), (25, 186, 175)][k],
            )
        im = cv.addWeighted(im, 0.83, overlay, 0.17, 0)
        im[265:722, 375:1432] = split(im[265:722, 375:1432], 2, 1)
        if f >= 544:
            chip(im, 144, 8, 46, 8, True)
            chip(im, 264, 49, 32, 23, True)
        if f >= 545:
            box(im, 0, 0, 130, 14, BLUE)
            im[516:714, :, 2] = cv.add(im[516:714, :, 2], 112)
        if f == 536:
            im[310:746, 400:1270, 1] = cv.add(im[310:746, 400:1270, 1], 175)
        if f <= 538:
            im = split(smear(im, (538 - f) * 12), 4 + 8 * (538 - f), 2)
        if f >= 548:
            im = blocks(im, 14)
    elif f <= 561:
        palette = [(42, 0, 11), (90, 0, 24), (136, 1, 40), (159, 9, 51)]
        x = round(30 - 4 * (558 - f))
        for j in range(2):
            m = glass(196, 76, f * 0.43 + j * 0.26, palette, (0.5, 1 - j), 2, 0.13)
            paste(
                im,
                m,
                x + j * 198 - (f - 553) ** 2 * (f <= 551) * 16,
                10 + (559 - f) * 0.65,
            )
        if f >= 552:
            x = 102 - 4 * (f - 555) + max(554 - f, 0) ** 3 * 24
            m = glass(100, 76, f * 0.43, palette, (0, 0), 1, 0.13)
            paste(im, m[:, ::-1], x - 101, 91)
            paste(im, m, x + 2, 91)
        box(im, 234, 106, 50, 46, INK)
        chip(im, 160 if f > 554 else 250, 105 if f > 554 else 54, 42, 17, True)
        if f < 554:
            im = smear(im, max(0, 552 - f) * 39)
            im[543:] = smear(im[543:], max(0, 554 - f) * 52)
        if f in (556, 557, 560, 561):
            for j in range(3):
                tear(im, 29 + 10 * j + (f > 557) * 32, 5, 13 + j * 5)
        if f > 559:
            pixels(im, 561, 1.9, 125, 81, 65, 4)
            im = blocks(im, 13)
    elif f <= 568:
        im[:] = INK
        rng = np.random.default_rng(516)
        u, v = rng.normal(258, 39, 57000), rng.normal(73, 35, 57000)
        valid = (u < 320) & (v < 180) & (v >= 0) & (u >= 0)
        im[np.int32(v[valid] * 6), np.int32(u[valid] * 6)] = np.uint8(
            np.clip(np.column_stack([248 - 1 * v, 237 - v, 126 + v])[valid], 0, 255)
        )
        for j in range(7):
            a = j * 2.25 + 0.15 * f
            poly(
                im,
                [
                    (166, 96),
                    (166 + 160 * np.cos(a), 96 + 160 * np.sin(a)),
                    (166 + 160 * np.cos(a + 0.15), 96 + 160 * np.sin(a + 0.15)),
                ],
                [(121, 42, 23), (31, 29, 98)][j % 2],
            )
        im = (
            cv.GaussianBlur(im, (0, 0), 5)
            if f < 564
            else cv.addWeighted(im, 0.58, cv.blur(im, (49, 49)), 0.42, 0)
        )
        m = glass(
            264,
            67,
            0.33 * f,
            [
                (33, 42, 152),
                (42, 54, 196),
                (62, 74, 194),
                (81, 100, 220),
                (251, 201, 147),
            ],
            (0.57, 0.83),
        )
        paste(im, m, 34 - 11 * max(565 - f, 0) ** 2, 44)
        cv.circle(im, (1173, 1105), 266, BLUE, -1, cv.LINE_AA)
        chip(im, 84, 97, 9, 25)
        chip(im, 169, 105, 17, 17)
        chip(im, 228, 130, 33, 8)
        if f <= 564:
            im = blocks(im, [34, 17, 9][f - 562])
    else:
        tracks(im, 6, (159, 159, 159), 14)
        # The shutter nearly stops for the last two frames of the white burst.
        t = [0, 0.32, 0.55, 0.75, 1, 1.015, 1.42][f - 570]
        m = board((39, 38, 42))[: q(91), : q(282)].copy()
        center = (118 + 56 * t, 60 - 16 * t)
        rng = np.random.default_rng(571)
        for j in range(31):
            a = j * 0.21 + 0.58 * t
            light = j % 3 != 1 and (t < 1.3 or j in (9, 10, 11))
            shade = int(rng.uniform(208, 255) if light else rng.uniform(12, 51))
            pts = [center] + [
                (center[0] + 370 * np.cos(a + b), center[1] + 230 * np.sin(a + b))
                for b in (0, rng.uniform(0.04, 0.39))
            ]
            poly(m, pts, [shade] * 3)
        poly(
            m,
            [(0, 0), (0, 91), (center[0] + 8, center[1]), (0, 53 - 30 * t)],
            (35, 34, 40),
        )
        line(m, 0, 39, 278, 68 - 21 * t, (26, 25, 32), 43)
        if f == 576:
            poly(m, [(0, 91), (46, 59), (132, 91)], (251, 253, 242))
            poly(m, [(110, 91), (150, 70), (205, 91)], (245, 244, 233))
        # Curl the spokes like reflected steel before the shutter closes.
        yy, xx = np.mgrid[: m.shape[0], : m.shape[1]].astype("f")
        u, v = xx - q(center[0]), yy - q(center[1])
        dx = 0.15 * v * np.cos(u / 127 + t * 2)
        dy = 0.095 * u * np.sin(u / 204 + t * 2) * np.cos(v / 159)
        m = cv.remap(m, xx + dx, yy + dy, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
        m = cv.addWeighted(m, 0.66, cv.blur(m, (65, 9)), 0.34, 0)
        strip = cv.resize(m, (1710, 138))
        paste(im, split(m, max(1.4, 8 - 6 * t), 1), -1, 12)
        paste(im, smear(strip, 4), 11, 103)
        cv.circle(im, (990, -36), 269, (119, 8, 222), -1, cv.LINE_AA)
        tear(im, 58, 7, -32)
        for j in range(9):
            row, col = divmod(j, 3)
            i, jj = q(23 + row * 18), q(45 + col * 17 + row * 13)
            dest = im[i : i + 108, jj : jj + 102]
            dest[:, :, 1] = cv.add(dest[:, :, 1], int(rng.uniform(8, 89)))
        chip(im, 67, 54, 17, 17)
        chip(im, 236, 124, 9, 23)
        box(im, 75, 122, 17, 8, (49, 249, 74))
        line(im, 229, 117, 254, 91, (108, 0, 194), 31)
        terminal(im, 12, 149, INK)
        if f <= 571:
            mask = cv.resize(
                rng.random((42, 73)).astype("f"), (1920, 1080), interpolation=0
            )
            if f == 570:
                im = board()
                cv.circle(im, (990, -36), 269, (119, 8, 222), -1)
                im[mask < 0.39] = INK
                right = im[:, q(149) : q(245)]
                right[right[:, :, 0] < 65] = BLUE
                band = im[q(42) : q(103)]
                band[:] = cv.addWeighted(
                    band, 0.48, blocks(relay(568)[q(42) : q(103)], 17), 0.52, 0
                )
                im = smear(im, 2)
            else:
                im = blocks(im, 11)
                im[mask < 0.12] = INK
                im[mask < 0.09] = BLUE
                im[mask > 0.94] = PAPER
    return im


def circuit(im, f):
    rng = np.random.default_rng(20)
    for j in range(20):
        x, y = rng.uniform(94, 300), rng.uniform(0, 175)
        u, v = rng.uniform(160, 324), rng.uniform(0, 180)
        d = 0.65 * (f - 601)
        c = (131, 12, 55) if j % 2 else (62, 62, 62)
        pts = np.int32(np.array([(x - d, y), (u - d, y), (u - d, v)]) * 6)
        cv.polylines(im, [pts], False, c, 2, cv.LINE_AA)
        cv.circle(im, pts[-1], 5, c, 2, cv.LINE_AA)


def drive(f):
    im = board()
    if f < 592:
        tracks(im, 6, (169, 148, 173))
        tracks(im, 1, (97, 69, 143), 11)
        if f < 582:
            box(im, 0, 12, 279, 115, POOL)
            box(im, 0, 58, 280, 6, PAPER)
            cv.circle(im, (960, -34), 269, (127, 222, 212), -1)
            terminal(im, 12, 151, (62, 177, 176))
        if f >= 587:
            box(im, 115, 36, 141, 103, LEMON)
            box(im, 213, 36, 107, 66, LEMON)
        m = ribbons(
            137,
            81,
            0.12 * f,
            [
                (151, 151, 209) if f < 587 else LEMON,
                INK,
                NAVY,
                BLUE if f < 587 else RED,
                ROSE,
            ],
            (0.35, 0.5),
            1.25,
        )
        extra = ribbons(
            137,
            81,
            0.12 * f,
            [INK, (3, 6, 19), NAVY, (75, 3, 123), INK],
            (0.42, 0.52),
            0.9,
        )
        m = cv.addWeighted(m, 0.42, extra, 0.58, 0)
        paste(im, split(m, 7, 1), 109 + (f - 580) * 0.4, 37)
        box(im, 84, 105, 9, 26, POOL)
        box(im, 17, 46, 12, 25, POOL)
        box(im, 143, 21, 22, 4, INK)
        tear(im, 64, 5, -38)
        tear(im, 87, 8, 12)
        tear(im, 98, 3, -13)
        if f < 587:
            arrows(
                im, 132 + (f - 582) * 26, 99, 4, [MAGENTA], max(0, 587 - f) * 5, 0.72
            )
        if f >= 587:
            arc(
                im, 91, 87, [17, 35, 50, 59, 56][f - 587], -32, 3 + (f - 586) * 3, LEMON
            )
        arrows(
            im,
            218 + (f - 582) * 6,
            109,
            4,
            [LEMON if f < 587 else MAGENTA],
            max(0, 585 - f) * 3,
            0.73,
        )
        if f < 580:
            return carrier(im, f)
        if f < 584:
            im[:, :720] = smear(im[:, :720], 62)
    elif f <= 611:
        if f > 592:
            circuit(im, f)
        x = 113 - (f - 593) * 1.2 + max(0, 593 - f) * 89
        y = 36 - (f - 593) * 0.26
        m = ribbons(
            130,
            104,
            (f - 591) * 0.074,
            [(32, 0, 6), (46, 0, 11), (92, 1, 26), (155, 9, 45), (238, 46, 76)],
            (0.49, 0.58),
            0.12,
        )
        m[: q(32)] = np.maximum(
            m[: q(32)],
            glass(
                130,
                32,
                f * 0.138,
                [(30, 0, 5), (74, 0, 14), (141, 3, 43), (207, 26, 69)],
                (0.48, 1),
            ),
        )
        m[315:] = cv.addWeighted(
            m[315:], 0.27, np.full_like(m[315:], (26, 0, 7)), 0.73, 0
        )
        paste(im, smear(m, max(0, 595 - f) ** 3), x, y)
        if f == 592:
            box(im, 38, 38, 30, 6, INK)
        if 595 <= f <= 596:
            box(im, 85, 42, 23, 12, INK)
            tear(im, 101, 12, 17)
        if 593 <= f <= 604:
            arrows(
                im,
                243 - 4 * (f - 593),
                54 - (f - 593) * 2,
                4,
                [INK],
                max(0, 607 - f) * 1.8,
            )
        r = [16, 34, 52, 60, 57][min(f - 592, 4)]
        a = np.interp(f, [592, 596, 600, 603, 611], [270, 325, 41, 67, 116])
        if 597 <= f <= 599:
            ring = board()
            arc(ring, 90, 87, 57, 55, 20, INK, 238)
            ring = blocks(ring, 139)
            im[:, : q(x)] = ring[:, : q(x)]
            im[q(141) :] = ring[q(141) :]
        else:
            # Sweep a flat-ended black C through the signal window.
            th = np.radians(np.linspace(a, a + (285 if f < 597 else 290), 180))
            w = r * 0.17
            pts = [
                (91 - (f - 592) * 0.25 + rad * np.cos(t), 87 + rad * np.sin(t))
                for rad, ts in [(r + w, th), (r - w, th[::-1])]
                for t in ts
            ]
            poly(im, pts, INK)
        if f >= 598:
            p = np.interp(f, [598, 599, 600, 603, 608, 611], [99, 92, 87, 52, 22, 14])
            arrows(
                im,
                p,
                np.interp(f, [598, 603, 608], [34, 16, 9]),
                6,
                [
                    ROSE,
                    (181, 0, 39),
                    (155, 0, 38),
                    (103, 0, 26),
                    (62, 0, 20),
                    (32, 0, 16),
                ],
                max(0, 606 - f) * 1.9,
            )
        if 595 <= f <= 596:
            chip(im, 93, 88, 42, 17)
            chip(im, 33, 139)
        if 597 <= f <= 601:
            chip(im, 33, 105, 25, 25)
        if 600 <= f <= 604:
            chip(im, 229, 79, 26, 26)
        if f >= 605:
            tear(im, 49, 7, 38)
            box(im, 208, 115, 20, 14, PAPER)
        if f < 595:
            im[:, q(107) :] = smear(im[:, q(107) :], (595 - f) * 9)
    elif f <= 625:
        if f <= 613:
            im[:] = (34, 34, 36)
        tracks(im, 446, (78, 165, 193), 23)
        terminal(im, 12, 24, INK)
        x = 106 - (f - 614) * 1.6 + max(0, 614 - f) ** 3 * 10
        c = (107, 204, 239)
        m = ribbons(
            164,
            85,
            f * 0.22,
            [(9, 36, 50), (12, 44, 57), (47, 113, 142), c, (179, 236, 255)],
            (0.56, 0.48),
            1.12,
        )
        if f <= 613:
            m = 255 - m[:, :, ::-1]
        paste(im, m, x, 55)
        if 615 <= f <= 621:
            dial(im, 95, 154, (38, 47, 166))
        if f >= 615:
            tear(im, 76, 10, 19)
            tear(im, 104, 10, -25)
            tear(im, 65, 3, 16)
        if f <= 616:
            chip(im, 278, 97, 42, 17, True)
        if f >= 614:
            x = np.interp(f, [614, 617, 623], [319, 204, 89])
            y = np.interp(f, [614, 617, 623], [90, 124, 145])
            poly(
                im,
                [(x, y), (x + 69, 129), (x + 90, 179), (x + 15, 179)],
                (54, 183, 227),
            )
            line(im, x + 70, 116, x + 132, 183, (54, 183, 227), 77)
            im[q(122) :, q(x - 4) :] = smear(
                im[q(122) :, q(x - 4) :], max(0, 622 - f) * 4
            )
        if f < 614:
            im[:, q(105) :] = smear(im[:, q(105) :], 43 if f == 612 else 12)
        if f >= 624:
            pixels(im, f, 1.2, 177, 82, 58, 4)
            im = blocks(im, 15 if f == 624 else 29)
    elif f == 626:
        im[:] = (61, 66, 199)
    elif f < 633:
        tracks(im, 7, (148, 140, 172), 10)
        box(im, 21, 127, 90, 51, BLUE)
        box(im, 9, 21, 34, 25, BLUE)
        box(im, 77, 17, 11, 28, (236, 44, 140))
        m = glass(
            248,
            46,
            0.14 * f,
            [(3, 3, 28), (10, 9, 61), (18, 27, 105), (93, 113, 201)],
            (0.56, 0.59),
            bend=0.21,
        )
        paste(im, m, 40 - max(0, 631 - f) ** 3 * 3, 41)
        tear(im, 67, 11, -10)
        box(im, 160, 78, 42, 26, BLUE)
        chip(im, 139, 54, 18, 19, True)
        chip(im, 110, 147, 17, 18, True)
        if f <= 630:
            im = smear(im, (630 - f) ** 2 * 11)
            pixels(im, f, 0.3, 112, 57, 47, 6)
    return im


def plates(f):
    """Two overexposed fields, then an offset print with plates sliding past each other."""
    if f < 648:
        im = ribbons(
            320,
            180,
            0.15 * f,
            [(26, 27, 19), (53, 50, 14), (13, 113, 14), (233, 28, 151), (246, 25, 236)],
            (0.66, 0.42),
            0.2,
        )
        im = smear(im, 13)
        cv.circle(im, (q(158), q(81)), q(74), (48, 54, 8), -1)
        poly(
            im,
            [(0, 0), (127, 0), (56 if f == 646 else 175, 103), (0, 84)],
            (224, 13, 220),
        )
        poly(im, [(320, 0), (320, 99), (234, 83)], (221, 33, 139))
        if f == 647:
            cv.circle(im, (q(243), q(52)), q(75), (234, 53, 154), -1)
            box(im, 0, 91, 147, 82, (223, 101, 135))
        box(im, 107, 49, 73, 61, (53, 131, 10))
        im = cv.addWeighted(smear(im, 35), 0.77, im, 0.23, 0)
        chip(im, 67, 12, 41, 17, True)
    else:
        k = f - 648

        def key(values):
            return float(np.interp(k, [0, 1, 2, 3, 4, 5, 6, 7, 9, 11], values))

        x = key([58, 39, 23, 10, -2, -28, -49, -70, -84, -93])
        y = key([54, 57, 60, 64, 66, 60, 69, 64, 66, 67])
        im = board((237, 210, 205))
        # The yellow, magenta and red blocks cross over, exchanging inks.
        box(im, 0, y, 220, 116, (231, 217, 15))
        box(im, x + 73, y - 5, 132, 116, (182, 1, 156))
        box(im, x + 82, y + 2, 52, 110, (183, 5, 19))
        if k < 3:
            box(im, x, y, 132, 116, (172, 5, 24) if k < 2 else (195, 135, 8))
            box(im, -4, 6, 62, 125, (174, 10, 167) if k < 2 else (237, 192, 217))
        if k >= 7:
            box(im, x + 132, y, 95, 113, (33, 227, 0) if k >= 8 else (231, 226, 0))
            box(im, x + 85, y, 47, 113, (20, 12, 157) if k >= 9 else (187, 3, 31))
        cx, cy = 208, 68
        cv.circle(im, (q(cx), q(cy)), q(66), (189, 12, 69), -1, cv.LINE_AA)
        for j in range(6):
            cv.ellipse(
                im,
                (q(cx), q(cy)),
                (q(66), q(66)),
                j * 60 + 12 * k,
                0,
                27,
                (127, 0, 28),
                -1,
            )
        cv.circle(im, (q(cx), q(cy)), q(22), (178, 14, 81), -1)
        overlay = im.copy()
        u = key([271, 260, 238, 204, 188, 209, 257, 280, 302, 319])
        cv.circle(overlay, (q(u), q(72)), q(92), (195, 0, 151), -1)
        cv.circle(
            overlay,
            (q(152 + 8 * k), q(82)),
            q(51),
            (188, 0, 187) if k < 8 else (19, 6, 119),
            -1,
        )
        if k >= 3:
            cv.circle(
                overlay,
                (q(253 - 15 * (k - 4)), q(27 if k < 8 else 73)),
                q(73),
                (11, 13, 124) if k < 7 or k >= 9 else (15, 32, 29),
                -1,
            )
        else:
            poly(overlay, [(0, 0), (172, 0), (159, 65), (55, 79)], (168, 0, 164))
            poly(overlay, [(91, 0), (155, 0), (169, 49), (96, 43)], (93, 234, 213))
            poly(overlay, [(84, 74), (209, 51), (148, 106)], (26, 9, 65))
        # Offset transparent inks accumulate at the overlap, not across the paper.
        opacity = 0.77 if k < 7 else 0.49
        im = cv.addWeighted(
            im, 1 - opacity, smear(overlay, 8 if k < 6 else 3), opacity, 0
        )
        if k >= 7:
            ink = im.copy()
            edge = key([0, 0, 0, 141, 135, 126, 108, 83, 57, 20])
            box(ink, edge, 65, 135, 112, (235, 3, 174) if k < 8 else (247, 239, 7))
            box(ink, 0, 65, edge + 37, 114, (217, 0, 179))
            box(ink, edge + 37, 65, 48, 114, (6, 9, 123) if k >= 9 else (187, 0, 27))
            poly(ink, [(edge + 85, 65), (236, 113), (edge + 85, 178)], (33, 246, 25))
            poly(ink, [(284 - 7 * k, 0), (308, 0), (239, 89), (179, 64)], (10, 12, 130))
            poly(ink, [(320, 17), (253, 70), (320, 159)], (227, 0, 175))
            # Scattered light in the moving disc, with a broken, rough lower edge.
            y, x = np.mgrid[:360, :640].astype("f") * 0.5
            grain = np.random.default_rng(227).standard_normal((45, 80)).astype("f")
            field = cv.resize(
                np.roll(grain, 3 * k, axis=1), (640, 360), interpolation=cv.INTER_CUBIC
            )
            mask = (x - cx) ** 2 + (y - cy) ** 2 < 65**2
            texture = glass(
                137,
                125,
                k * 0.38,
                [INK, NAVY, (11, 2, 52), (14, 11, 121), RED, POOL, LEMON],
                (0.51, 0.37),
            )
            refraction = ink.copy()
            paste(refraction, texture, 140, 4)
            disc = cv.addWeighted(im, 0.47, refraction, 0.53, 0)
            cv.copyTo(
                disc,
                cv.resize(mask.astype("uint8"), (1920, 1080), interpolation=0),
                ink,
            )
            stain = (
                (field + np.sin(x * 0.08 + y * 0.05 - k * 0.65) > 0.41)
                & (abs(x - 161) < 82)
                & (abs(y - 87) < 64)
            )
            cv.copyTo(
                refraction,
                cv.resize(stain.astype("uint8"), (1920, 1080), interpolation=0),
                ink,
            )
            im = cv.addWeighted(im, 0.22, ink, 0.78, 0)
            im = cv.convertScaleAbs(im, alpha=1.19, beta=-14)
        if k < 2:
            chip(im, 75, 18, 31, 19, True)
        if k > 1:
            arrows(im, 9, -7, 2, [(233, 211, 0) if k < 7 else MAGENTA], 6, 0.85)
        a = 0.19 * k
        ygrid, xgrid = np.mgrid[-212:212, -212:212]
        checks = (
            (
                (xgrid * np.cos(a) - ygrid * np.sin(a)) // 25
                + (ygrid * np.cos(a) + xgrid * np.sin(a)) // 25
            )
            % 2
        ).astype("uint8")
        pat = np.zeros((424, 424, 3), np.uint8)
        pat[checks > 0] = (236, 193, 232) if k < 6 else (40, 248, 62)
        pat[checks == 0] = (139, 8, 128) if k < 6 else (15, 22, 93)
        u = int(q(key([2, 8, 11, 37, 58, 82, 104, 119, 144, 161])))
        v = q(2 if k >= 3 else 7)
        reg = im[v : v + 424, u : u + 424]
        reg[:] = cv.addWeighted(reg, 0.4, smear(pat, max(0, 7 - k)), 0.6, 0)
        im = smear(im, [10, 7, 11, 9, 5, 3, 3, 2, 2, 1, 1, 1][k])
    if f < 650:
        for j in range(20):
            tear(im, 69 + j * 1.8, 0.3 + j % 3, 19 * np.sin(f + j))
        terminal(im, 12, 151, (117, 14, 121))
    else:
        for j in range(5):
            tear(im, 67 + j * 6, 0.4, 8 * np.sin(f + j))
    return im


def bleed(f):
    """Ink plates separate into islands, exposing a second, faceted image."""
    k = f - 660
    rng = np.random.default_rng(44)
    blue = (14, 8, 153)
    red = (184, 0, 24)
    green = (3, 232, 34)
    im = board((211, 205, 203))
    box(im, 0, 0, 320, 119, (226, 201, 214))
    box(im, 0, 0, 34 - 3 * k, 97, MAGENTA)
    box(im, 20 - 10 * k, 61 + 2 * k, 132, 116, (26, 227, 211) if k < 5 else PAPER)
    poly(im, [(26, 0), (77, 0), (54, 62), (20, 62)], (65, 224, 218) if k < 4 else PAPER)
    line(im, 83, -4, 148, 131, (152, 25, 155), 26)
    box(im, 136, -5, 74, 53, red if k < 5 else blue)
    poly(im, [(67, 180), (145, 52), (153, 180)], green if k < 5 else (240, 235, 5))
    cv.circle(im, (q(149), q(189)), q(67), INK if k < 7 else blue, -1)
    if k < 5:
        ink = im[:, q(154 - 12 * k) :, 0]
        ink[ink < 30] = 180
    box(im, 151, 61, 114, 81, MAGENTA)
    cv.circle(im, (q(209), q(67)), q(65), (12, 12, 64), -1)
    poly(
        im,
        [(100, 72), (158, 0), (211, 68), (130, 90), (135, 134), (100, 146)],
        (14, 7, 117),
    )
    poly(im, [(132, 41), (180, 0), (234, 51), (136, 92)], red if k < 3 else MAGENTA)
    poly(im, [(179, 26), (255, 30), (266, 108), (192, 80)], green if k < 4 else blue)
    line(im, 10, 113, 62, 113, NAVY, 8)
    line(im, 62, 113, 112, 140, NAVY, 8)
    line(im, 163, 108, 317, 113, MAGENTA, 4)
    m = glass(
        137, 103, f * 0.27, [INK, NAVY, blue, MAGENTA, red, LEMON, POOL], (0.44, 0.27)
    )
    alt = im.copy()
    paste(alt, m, 124, 42)
    for j in range(8):
        t = j * np.pi / 4 + 0.054 * k
        poly(
            alt,
            [
                (119, 76),
                (119 + 260 * np.cos(t), 76 + 160 * np.sin(t)),
                (119 + 260 * np.cos(t + 0.26), 76 + 160 * np.sin(t + 0.26)),
            ],
            LEMON if j % 3 else POOL,
        )
    # Break the ink only along the moving front, preserving solid lower edges.
    y, x = np.mgrid[:270, :480].astype("f") / 1.5

    def turbulence(n):
        return cv.resize(
            rng.normal(size=(9 * n, 16 * n)).astype("f"),
            (480, 270),
            interpolation=cv.INTER_CUBIC,
        )

    field = turbulence(1) + 0.5 * turbulence(4) + 0.25 * turbulence(16)
    field = np.roll(field, (k * 3, k * 9), axis=(0, 1))
    wet = field + (y - 78) ** 2 / 9800 + ((x - 198) / 108) ** 2
    choice = cv.resize(
        (wet < -0.8 + k * 0.31).astype("uint8"), (1920, 1080), interpolation=0
    )
    cv.copyTo(alt, choice, im)
    blend = np.clip((k - 5) * 0.14, 0, 0.62)
    im = cv.addWeighted(im, 1 - blend, alt, blend, 0)
    h = np.exp(-(((x - 189) / 108) ** 4) - ((y - 80) / 64) ** 4)
    delta = h * (field + turbulence(9) * 0.26) * (1.5 + k * 0.88)

    def upscale(v):
        return cv.resize(v * 6, (1920, 1080), interpolation=cv.INTER_LINEAR)

    im = cv.remap(
        im,
        upscale(x + delta),
        upscale(y - 0.4 * delta),
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT,
    )
    for j in range(9 + k):
        tear(im, rng.uniform(36, 112), rng.uniform(0.2, 2.7), rng.normal() * k)
    # Small flecks stay suspended above the larger sliding facets.
    px, py = rng.normal(710, 148, 110000), rng.normal(550, 242, 110000)
    ux, uy = px.astype(int) % 1920, py.astype(int) % 1080
    im[uy, ux] = im[uy, (ux - 90 + k * 12) % 1920, ::-1]
    pixels(im, f, 0.07 + k * 0.032, 185, 90, 55, 3)
    if k >= 9:
        chip(im, 110, 116, 16, 27)
    return split(im, 1.1, 0.3)


def press(f):
    im = board()
    if f <= 639:
        cv.circle(im, (658, 1115), 393, INK, -1)
        box(im, 117, 2, 96, 58, INK)
        arc(im, 29 - 17 * (f - 636), 87, 55, 15, 19, (148, 9, 50), 280)
        poly(im, [(0, 0), (79, 0), (35, 47), (0, 60)], INK)
        m = glass(
            118,
            73,
            0.26 * f,
            [(34, 0, 11), (71, 1, 23), (119, 4, 38), (211, 27, 68), (255, 147, 165)],
            (0.55, 0.49),
        )
        paste(im, m, 147, 71)
        box(im, 177, 88, 25, 25, ROSE)
        tear(im, 88, 9, -19)
        tear(im, 119, 12, 9)
        rng = np.random.default_rng(24)
        u, v = rng.normal(128, 15, 33033), rng.normal(90, 24, 33033)
        im[np.int32(v * 6) % 1080, np.int32(u * 6)] = POOL
        chip(im, 108, 20, 44, 9, True)
        if f <= 635:
            k = f - 633
            im = board((177, 178, 179))
            box(im, 0, 48, 320, 117, (149, 193, 182))
            box(im, 0, 69, 320, 17, (150, 134, 171))
            box(im, 0, 111, 320, 16, (129, 224, 158))
            paste(im, smear(m, [60, 36, 11][k]), [-18, 43, 142][k], 70)
            if k:
                box(im, 105 - 16 * k, 0, 90 - 21 * k, 70, INK)
                box(im, 0, 37, 114, 50, (9, 5, 26))
                arc(im, 108 - 15 * k, 79, 51, 19, 22, (76, 7, 34), 271)
            im = smear(im, [72, 57, 23][k])
            cv.circle(im, (q(147), q(185)), q(66), (4, 15, 12), -1)
            box(im, 0, 158, 320, 7, (10, 58, 26))
            tear(im, 128, 7, 21)
            pixels(im, 633, 0.38, 151 - k * 15, 96, 25, 6)
            return split(blocks(im, 22), 4, 1)
        if f <= 638:
            im[:, : q(85)] = smear(im[:, : q(85)], (639 - f) * 7)
        if f <= 639:
            im[:, 0:651] = cv.GaussianBlur(im[:, 0:651], (0, 0), 9)
            for j in range(9):
                line(im, 275 + j * 3, 26, 253 + j * 3, 110, (120, 119, 128), 5)
    if 640 <= f <= 645:
        c = (41, 172, 163)
        m = ribbons(
            320,
            180,
            0.18 * f,
            [PAPER, PAPER, (197, 202, 203), c, (84, 126, 120)],
            (0.47, 0.45),
            0.15,
        )
        paste(im, smear(m, max(1, 646 - f) * 7), 0, 0)
        im = cv.addWeighted(im, 0.44, board(), 0.56, 0)
        if f >= 643:
            a = 0.16 * (645 - f)
            y, x = np.mgrid[:390, :390]
            pattern = (
                (x * np.cos(a) - y * np.sin(a)) // 26
                + (y * np.cos(a) + x * np.sin(a)) // 26
            ) % 2
            patch = np.repeat(np.uint8(39 + pattern * 171)[:, :, None], 3, axis=2)
            paste(
                im,
                smear(patch, 6 * (645 - f)),
                132 + 25 * (645 - f),
                76 + 19 * (645 - f),
            )
        box(
            im,
            66 if f < 645 else 126,
            11 if f < 645 else 26,
            42 if f < 645 else 24,
            17,
            c,
        )
        chip(im, 184 if f < 645 else 141, 12 if f < 645 else 77, 24, 18, True)
        terminal(im, 13, 149, INK)
        poly(im, [(126, 80), (151, 63), (183, 53), (177, 79), (143, 82), (146, 107)], c)
        box(im, 144, 155, 26, 17, c)
        if f < 645:
            tear(im, 78, 12, -48)
            tear(im, 98, 6, 18)
            im = smear(im, 13)
    if 646 <= f <= 659:
        im = plates(f)
    if 660 <= f <= 671:
        return bleed(f)
    if f >= 672:
        im = board()
        cv.circle(im, (846, 1110), 440, POOL, -1)
        m = ribbons(
            242,
            130,
            f * 0.29,
            [(235, 237, 208), (244, 219, 8), (197, 19, 151), (0, 219, 203), RED],
            (0.48, 0.39),
            0.23,
        )
        m = cv.addWeighted(m, 0.63, split(m.copy(), 13, 1), 0.37, 0)
        paste(im, m, 0, 14)
        pixels(im, 673, 0.8, 246, 24, 24, 3)
        if f <= 676:
            box(im, 23, 32, 26, 8, INK)
            chip(im, 104, 40, 30, 9)
        if f <= 678:
            chip(im, 48, 136, 24, 16)
            chip(im, 113 + (f - 672) * 8, 74, 17, 25)
        if f >= 677:
            im[q(145) :] = PAPER
            box(im, 252, 152, 30, 8, INK)
        if f >= 679:
            box(im, 245, 91, 64, 54, (221, 219, 71))
            box(im, 240, 38, 48, 40, LEMON)
        if f >= 680:
            im = blocks(im, 17 + 11 * (f - 680))
    return im


def render(f):
    if not 477 <= f <= 681:
        raise ValueError("phase: frame out of range")
    if f < 506:
        return emerald(f)
    if f < 577:
        return relay(f)
    if f < 633:
        return drive(f)
    return press(f)
