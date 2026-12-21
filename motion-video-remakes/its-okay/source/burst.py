"""Opening, frames 0..231 at 60 Hz. RGB. Coordinates are 256 x 144 board units.
The film cuts in ones and twos; don't interpolate the holds between exposures.
"""

from math import cos, pi, sin

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
P = (209, 213, 212)
K = (15, 14, 19)
T = (12, 60, 58)
M = (40, 170, 162)
L = (195, 255, 46)
V = (94, 17, 221)
B = (35, 50, 206)
F = (236, 49, 148)
ORANGE = (234, 75, 33)
R = (198, 17, 68)
A = (237, 124, 168)
Y = (248, 234, 127)
S = 7.5
rng = np.random.default_rng


def pt(x, y):
    return round(x * S), round(y * S)


def box(a, x, y, w, h, col):
    x1, y1 = pt(x, y)
    x2, y2 = pt(x + w, y + h)
    if x2 > 0 and y2 > 0:
        a[max(0, y1) : y2, max(0, x1) : x2] = col


def fade(a, x, y, w, h, c=M, d=A):
    x1, y1 = pt(x, y)
    x2, y2 = pt(x + w, y + h)
    a[max(y1, 0) : y2, max(x1, 0) : x2] = np.linspace(c, d, x2 - x1)[
        max(-x1, 0) : 1920 - x1
    ]


def poly(a, col, *pts):
    cv.fillPoly(a, [np.int32(np.array(pts) * S)], col, cv.LINE_AA)


def line(a, col, width, *pts):
    cv.polylines(
        a,
        [np.int32(np.array(pts) * S)],
        False,
        col,
        max(1, round(width * S)),
        cv.LINE_AA,
    )


def disk(a, x, y, r, col, w=-1):
    cv.circle(a, pt(x, y), round(S * r), col, round(S * w) if w > 0 else -1, cv.LINE_AA)


def paper(seed=1, col=P):
    a = np.full((1080, 1920, 3), col, np.uint8)
    g = rng(seed)
    for j in range(16):
        x, y = g.uniform(0, 256), g.uniform(0, 144)
        w = g.uniform(1, 12) if j < 8 else g.uniform(40, 250)
        line(a, (159, 143, 165), 0.14, (x, y), (x - w, y) if j % 2 else (x, y - w))
    for j in range(3):
        x, y = g.uniform(25, 230), g.uniform(20, 110)
        w, h = g.uniform(14, 60), g.uniform(10, 36)
        line(
            a,
            (175, 155, 170),
            0.1,
            (x, y),
            (x + w, y),
            (x + w, y + h),
            (x, y + h),
            (x, y),
        )
    return a


def terminal(a, f, y=17, col=K):
    for i, txt in enumerate(
        (
            "> map --letters --cols 96",
            "  frame 0047/0048  ok",
            "  0xA1 0x9C 0x00 0x7E 0x11_",
        )
    ):
        n = max(0, int(f * 2.1 + 10 - i * 25))
        cv.putText(
            a,
            txt[:n],
            pt(8, y + 4.5 * i),
            cv.FONT_HERSHEY_PLAIN,
            1.65,
            col,
            2,
            cv.LINE_AA,
        )


def pixel(a, size):
    return cv.resize(
        cv.resize(
            a, (round(1920 / size), round(1080 / size)), interpolation=cv.INTER_AREA
        ),
        (1920, 1080),
        interpolation=0,
    )


def smear(a, r, vertical=1):
    return cv.blur(a, (int(r * S) + 1, vertical))


def tear(a, seed, y, h, width, n=12):
    g = rng(seed)
    for _ in range(n):
        j = round((y + g.random() * 0.93 * h) * S)
        k = j + int(g.uniform(0.025, 0.18) * h * S)
        a[j:k] = np.roll(a[j:k], round(g.uniform(-width, width) * S), axis=1)


def noise(a, x, y, r, c, d, seed=20, cell=4):
    g = rng(seed)
    w = int(r * S / cell)
    yy, xx = np.ogrid[-1 : 1 : w * 2j, -1 : 1 : w * 2j]
    u = np.clip(1 - xx * xx - yy * yy, 0, 1)
    t = g.random(u.shape)
    b = np.where((g.random(u.shape) < u)[..., None], c, d)
    b = np.where((t < u**0.75)[..., None], b, P).astype("uint8")
    i, j = pt(x, y)
    p, q = i - w * cell, j - w * cell
    b = cv.resize(b, (w * 2 * cell, w * 2 * cell), interpolation=0)
    a[max(q, 0) : j + w * cell, max(p, 0) : i + w * cell] = b[
        max(-q, 0) : 1080 - q, max(-p, 0) : 1920 - p
    ]


def dropout(a, b, t, cell=28, seed=6):
    mask = rng(seed).random((1080 // cell, 1920 // cell)) < t
    m = cv.resize(mask.astype("uint8"), (1920, 1080), interpolation=0)
    return cv.copyTo(b, m, a.copy())


def split(a, dx, dy=0):
    a[:, :, 0] = np.roll(a[:, :, 0], (-round(dy * S), -round(dx * S)), (0, 1))
    a[:, :, 2] = np.roll(a[:, :, 2], (round(dy * S), round(dx * S)), (0, 1))
    return a


def confetti(a, x, y, w, h, seed, n=22):
    g = rng(seed)
    for i in range(n):
        s = g.uniform(0.5, 3)
        box(a, x + w * g.random(), y + h * g.random(), s, s, (K, F, P, M, B)[i % 5])


def check(a, x, y, z, angle, blur=0, split_by=0, col=K):
    g = np.indices((16, 16)).sum(0) % 2
    b = np.uint8(np.where(g[..., None], col, (255, 255, 255)))
    b = cv.resize(b, (320, 320), interpolation=0)
    h = round(z * S * 0.76)
    m = cv.getRotationMatrix2D((160, 160), angle, z * S / 320)
    m[:, 2] += h - 160
    b = cv.warpAffine(
        np.dstack((b, np.full((320, 320), 255, "uint8"))), m, (2 * h, 2 * h)
    )
    if blur:
        b = cv.blur(b, (blur * 2 + 1, 3))
    i, j = pt(x, y)
    for k in range(3):
        p = i - h + int(split_by * S * (k - 1))
        q = j - h
        src = b[max(-q, 0) : 1080 - q, max(-p, 0) : 1920 - p]
        dst = a[max(0, q) : j + h, max(0, p) : p + 2 * h, k]
        dst[:] = np.minimum(
            255, dst.astype("float32") * (1 - src[:, :, 3] / 255.0) + src[:, :, k]
        )


def chevrons(a, x, y, n, w, h, blur, c, d, direction=1):
    v = np.zeros((round(h * S), int((w * (n + 1) + blur * 2) * S), 4), np.uint8)
    for i in range(n):
        col = tuple(np.linspace(c, d, n)[i])
        u = w * i + blur
        poly(
            v,
            (*col, 255),
            (u, 0),
            (u + w * 0.68, 0),
            (u + w * 1.2, h / 2),
            (u + w * 0.68, h),
            (u, h),
            (u + w * 0.52, h / 2),
        )
    if blur:
        v = smear(v, blur)
    if direction < 0:
        v = cv.flip(v, 1)
    i, j = pt(x - blur, y)
    b = v[:, max(-i, 0) : 1920 - i]
    dst = a[j : j + len(v), max(0, i) : i + v.shape[1]]
    dst[:] = np.minimum(
        255, dst.astype("float32") * (1 - b[:, :, 3:] / 255.0) + b[:, :, :3]
    )


def foil(w, h, f, dark, light, origin=(0.5, 0.5), seed=4, rays=90):
    """Folded foil, with specular filaments cast from a moving vanishing point."""
    width, height = pt(w, h)
    g = rng(seed)
    y, x = np.ogrid[:height, :width]
    u = x.astype("f") / width - origin[0]
    v = y.astype("f") / height - origin[1]
    r = np.sqrt(u * u + v * v)
    theta = np.arctan2(v, u) + 0.4 * np.sin(r * 7 + f * 0.09) + f * 0.034
    t = (
        np.sin(theta * 5 + r * 9)
        + np.cos(theta * 3 + r * 4)
        + np.sin(3 * theta + r * 23) * 0.3
    )
    val = (
        0.19
        + 0.23 * np.sin(3 * t)
        + 0.62 * np.exp(-np.abs(t - 0.31) * 10)
        + 0.12 * np.cos(theta * 37 + r * 9)
    )
    a = np.uint8(np.clip(val, 0, 1) * 255)
    for i in range(rays):
        ang = g.random() * 2 * pi + f * 0.036
        ray_length = g.uniform(0.13, 1.55)
        b = g.uniform(0.01, 0.32)

        def point(r, da=0, ang=ang):
            return (
                (origin[0] + cos(ang + da) * r) * w,
                (origin[1] + sin(ang + da) * r) * h,
            )

        poly(
            a,
            int(g.choice([5, 22, 53, 143, 209, 251])),
            point(b),
            point(ray_length, g.uniform(-0.22, 0.22)),
            point(ray_length + 0.1, g.uniform(-0.17, 0.17))
            if i < rays // 4
            else point(ray_length + 0.04),
        )
        if i % 2:
            line(a, 219, 0.08, point(b), point(ray_length))
    return np.uint8(np.linspace(dark, light, 256))[a]


def paste(a, b, x, y):
    i, j = pt(x, y)
    h, w = b.shape[:2]
    if i < 1920 and i + w > 0 and j < 1080 and j + h > 0:
        a[max(0, j) : j + h, max(0, i) : i + w] = b[
            max(0, -j) : 1080 - j, max(0, -i) : 1920 - i
        ]


def impact(f):
    a = paper(0)
    noise(a, 90, 69, 52, (22, 58, 71), (102, 179, 203), cell=5)
    b = foil(224, 62, f, (1, 1, 2), (255, 255, 255), (0.55, 0.59), 3, 60)
    poly(b, (1, 1, 2), (0, 0), (93, 0), (17, 59), (0, 59))
    paste(a, b, 10, 31)
    if f < 2:
        a = smear(a, [135, 32][f])
    poly(
        a,
        (55, 182, 224),
        (0, 52),
        (54, 62),
        (101, 122),
        (69, 122),
        (69, 148),
        (-1, 148),
    )
    if f < 3:
        poly(
            a,
            (56, 73, 177),
            (27, 61),
            (165 - 27 * f, -10),
            (222 - 19 * f, 13),
            (57, 86),
        )
        a = smear(a, [29, 17, 11][f], 19)
        if f == 0:
            a = paper(0)
            box(a, 81, 31, 175, 62, (11, 11, 12))
            a = smear(a, 87)
            poly(
                a, (55, 182, 224), (10, 70), (68, 116), (53, 116), (53, 132), (10, 132)
            )
            a = smear(a, 10, 31)
            noise(a, 88, 68, 47, (46, 78, 99), (121, 170, 197), cell=5)
            fade(a, 149, 0, 106, 15, P, (144, 154, 222))
        else:
            a[:385] = (
                cv.addWeighted(a[:385], 0.55, np.full_like(a[:385], P), 0.45, 0)
                if f == 1
                else a[:385]
            )
        box(a, 192, 94, 8, 6, K)
    if 3 <= f <= 4:
        tear(a, 3, 46, 43, 19)
        tear(a, 15, 62, 18, 54, 50)
    if f < 5:
        fade(a, [42, 42, 42, 7, 7][f], 57 if f > 2 else 70, 20, 20, (82, 234, 188))
        fade(a, 108 if f < 2 else 108 - 28 * f, 56, 20, 20)
        if f >= 2:
            box(a, 71, 41, 10, 11, (255, 251, 249))
    else:
        box(a, 169, 56, 21, 21, (47, 181, 229))
        box(a, 202, 66, 11, 10, (47, 181, 229))
        box(a, 149, 84, 14, 14, (47, 181, 229))
        box(a, 125, 122, 24, 4, K)
    if f >= 3:
        fade(a, 128, 125, 14, 13)
    terminal(a, f)
    line(a, B, 0.9, (214, 19), (220, 30), (218, 35))
    return a


def lime(f):
    x = np.interp(f, [9, 12, 17, 20, 26], [50, 40, 32, 30, 27])
    d = (f - 9) // 2
    a = paper(12)
    for j in (19, 28, 30, 48, 61, 107, 137, 140):
        line(
            a,
            (207, 237, 119),
            0.45,
            ((j * 13) % 128, j),
            (min(268, (j * 13) % 128 + 148), j),
        )
    b = foil(112, 66, d, (35, 46, 2), (189, 246, 58), (0.41, 0.52), 11, 85)
    for i in range(14):
        t = np.linspace(0, 2 * pi, 165)
        u = (0.5 + 0.5 * np.cos(t)) * (0.8 + i * 0.036)
        v = 0.51 + (0.06 + i * 0.024) * np.sin(t * 2 + i * 0.32 + d * 0.25) * u
        cv.polylines(
            b,
            [np.int32(np.c_[u * b.shape[1], v * b.shape[0]])],
            True,
            (221, 255, 89),
            2,
            16,
        )
    b[:, :200] = cv.addWeighted(
        b[:, :200], 0.45, np.full_like(b[:, :200], (39, 49, 8)), 0.55, 0
    )
    paste(a, b, x, 41)
    box(a, x + 61, 45, 12, 17, (98, 116, 49))
    box(a, x + 61, 98, 12, 13, (88, 104, 45))
    box(a, x + 96, 61, 19, 15, (104, 120, 63))
    if f < 15:
        box(a, x + 99, 50, 21, 7, L)
        fade(a, x + 132, 71, 14, 6)
    if 13 <= f <= 18:
        box(
            a,
            x + 56 if f < 17 else 47,
            33 if f < 17 else 29,
            14 if f < 17 else 22,
            8 if f < 17 else 10,
            K,
        )
    if 15 <= f <= 16:
        box(a, 197, 50, 34, 20, L)
        box(a, 20, 95, 18, 4, K)
    if f >= 20:
        box(a, 187, 69, 11, 8, K)
    if f in (19, 20, 21):
        area = a[307:800, pt(x, 0)[0] : pt(x + 112, 0)[0]]
        cv.addWeighted(area, 0.56, np.full_like(area, L), 0.44, 0, area)
    if f > 8:
        x = np.interp(
            f,
            [9, 10, 11, 12, 14, 15, 17, 19, 20, 22, 26],
            [218, 204, 188, 153, 117, 100, 83, 67, 60, 52, 42],
        )
        chevrons(
            a,
            x,
            79 if f < 12 else 84 if f < 17 else 87,
            6,
            29,
            35,
            max(1, 27 - f * 1.1),
            L if f >= 14 else (139, 149, 95),
            V,
        )
        if f < 12:
            box(a, 222, 118, 7, 20, L)
    if f in (17, 18, 19):
        tear(a, 13, 54, 49, 11, 14)
    if f >= 24:
        if f >= 25:
            tear(a, 15, 46, 56, 16, 8)
            check(a, 179, 56, 15, 0)
        v = cv.cvtColor(a, cv.COLOR_RGB2GRAY).astype("f") / 216
        yy, xx = np.ogrid[:1080, :1920]
        dots = (xx // 5 + yy // 5) % 2
        v = (
            0.55 * v
            + 0.45 * (1 - dots * 0.42)
            + 0.16 * np.sin((xx // 7) * 2.4) * np.cos((yy // 7) * 2.44)
        )
        a = np.uint8(np.linspace((73, 0, 184), (216, 216, 221), 256))[
            np.uint8(np.clip(v * 255, 0, 255))
        ]
    return a


def render(f):
    if f < 7:
        return impact(f)
    if f < 10:
        a = dropout(impact(6), lime(10), [0.22, 0.56, 0.94][f - 7])
        if f < 9:
            gray = cv.cvtColor(a, cv.COLOR_RGB2GRAY)
            a[gray > 201] = (36, 35, 39)
            a[gray < 12] = (255, 255, 255)
            a = dropout(a, np.full_like(a, (35, 36, 40)), 0.38, 26, 4)
        return a
    if f < 27:
        return lime(f)
    if f < 56:
        return ribbon(f)
    if f < 77:
        return hinge(f)
    if f < 112:
        return tiles(f)
    if f < 142:
        return tabs(f)
    if f < 162:
        return iris(f)
    if f < 197:
        return star(f)
    if f < 222:
        return orange(f)
    return exit_fold(f)


def glitch(a, f, tint, amount):
    b = split(pixel(smear(a, amount), 15), amount / 2, amount * 0.24)
    g = rng(f)
    for _ in range(24):
        y = int(g.uniform(0, 1080))
        r = b[y : y + g.integers(6, 119)]
        r[:] = np.roll(r, int(g.uniform(-14, 14) * amount), axis=1)
    return cv.addWeighted(b, 0.74, np.full_like(b, tint), 0.26, 0)


def ribbon(f):
    if f == 27:
        return split(lime(20), 27, 15)
    if f <= 30:
        return glitch(ribbon(35), f, (145, 48, 80), 22 - (f - 28) * 5)
    a = paper(3)
    noise(a, 211, 53, 50, (36, 128, 141), (229, 90, 212), cell=3)
    x = round(26 - (f - 33) * 0.28)
    u = (f - 31) / 24
    fade(a, x, 22, 185, 100, (205, 210, 208), (199, 196, 197))
    for j in range(24):
        b = x + min(72, 34 + u * 30)
        poly(
            a,
            tuple(np.linspace((85, 77, 84), (195, 205, 213), 24)[23 - j]),
            (x, 22),
            (b + 35 - j * 2.1, 22),
            (x, 90 - j * 2.5),
        )
    for i in range(3):
        p = -1.12 + u * 2.3 + i * 0.39
        poly(
            a,
            [(192, 197, 58), (41, 202, 191), (121, 18, 167)][i],
            (106 + 54 * cos(p), 66 + 66 * sin(p)),
            (148, 119),
            (208 - 32 * i, 122),
            (177 + 26 * cos(p), 30 + 33 * sin(p)),
        )
    c = a.copy()
    poly(c, (170, 35, 53), (69, 57), (202, 107), (209, 123), (166, 117))
    a = cv.addWeighted(c, 0.47, a, 0.53, 0)
    for j, col in enumerate([(153, 74, 129), (147, 220, 201), (167, 156, 72)]):
        cv.ellipse(
            a, pt(161, 90), pt(51 + j, 89), -35 + u * 11, 135, 265, col, j * 4 + 3, 16
        )
    poly(
        a,
        A,
        (43, 40),
        (52, 42),
        (82, 38),
        (82, 24),
        (84, 22),
        (105, 22),
        (105, 60),
        (99, 60),
        (91, 111),
        (84, 112),
        (84, 115),
        (62, 114),
        (75, 91),
        (76, 61),
        (48, 49),
    )
    disk(a, 76, 53, 5, (163, 155, 174))
    line(a, A, 4, (77, 55), (153, 88))
    line(a, A, 15, (136, 80), (167, 94))
    if f < 44:
        fade(a, 94, 43, 12, 14)
        box(a, 17, 92, 27, 20, (251, 189, 198))
    else:
        box(a, 22, 70, 11, 6, (55, 54, 40))
        poly(a, V, (160, 78), (167, 72), (173, 79), (166, 85))
    # Offset the two earlier colour exposures as the checker swings in.
    if f < 49:
        for delay, channel in [(7, 0), (4, 1)]:
            b = a.copy()
            v = u - delay / 24
            check(b, 58 + 121 * v, 79 + 42 * v, 53, -16 - 50 * sin(v * 3.1), 15)
            a[:, :, channel] = cv.addWeighted(
                a[:, :, channel], 0.65, b[:, :, channel], 0.35, 0
            )
    b = a.copy()
    check(
        b,
        58 + 121 * min(1, u * 1.18),
        79 + 42 * u,
        55,
        -14 - 55 * sin(u * 3.1),
        max(0, 51 - f),
        max(4, 52 - f) * 0.67,
    )
    alpha = float(np.interp(f, [31, 39, 45, 55], [0.39, 0.59, 0.92, 1]))
    a = cv.addWeighted(a, 1 - alpha, b, alpha, 0)
    if f < 34:
        tear(a, f, 28, 68, 18, 6)
    if f >= 51:
        b = a.copy()
        disk(b, 129, 69, 103, (222, 219, 11), 65)
        b = smear(b, 30, 91)
        if f > 51:
            a = cv.addWeighted(a, 0.47, b, 0.64, 0)
        a = split(a, 7 if f < 54 else 3)
        if f >= 53:
            tear(a, f, 46, 42, 22, 6)
            confetti(a, 50, 15, 86, 82, 8)
        if f >= 54:
            a = dropout(a, pixel(a, 22), 0.4, 18)
    return a


def hinge(f):
    if f == 56:
        return paper(1, (60, 64, 196))
    if f == 71:
        return cv.addWeighted(
            pixel(hinge(70), 33),
            0.12,
            np.full((1080, 1920, 3), ORANGE, "uint8"),
            0.88,
            0,
        )
    a = paper(5)
    if f < 63:
        box(a, 110, 8, 137, 74, (46, 253, 96))
        paste(
            a,
            foil(79, 51, f, (1, 49, 26), (186, 255, 186), (0.25, 0.02), 2, 9),
            111,
            20,
        )
        chevrons(a, 14, 55, 5, 22, 31, 6, (82, 144, 121), V, -1)
        # Independent shutters cross the frame, then brake against the top edge.
        k = f - 57
        upper, lower = [
            ((11, 78, -26), (298, 15, -28)),
            ((41, 65, 67), (223, 106, -19)),
            ((54, 44, 109), (157, 127, -49)),
            ((78, 7, 137), (127, 144, -67)),
            ((91, -7, 159), (115, 146, -82)),
            ((102, -9, 171), (102, 146, -88)),
        ][k]
        if k < 2:
            box(a, 0, 0, 91 - 12 * k, 53, (48, 248, 107))
            box(a, 157, 13, 30, 6, K)
        a = smear(a, [18, 9, 3, 1, 0, 0][k], 3)
        if k < 4:
            tear(a, f, 59, 17, 34, 43)
        for dx, dy, alpha, col in [(55, 39, 0.35, (81, 77, 92)), (0, 0, 1, K)]:
            m = np.zeros(a.shape[:2], np.uint8)
            for x, y, ang in (upper, lower):
                poly(m, 255, *cv.boxPoints(((x + dx, y + dy), (177, 57), float(ang))))
            if k >= 4:
                poly(
                    m,
                    255,
                    (146 + dx, dy - 25),
                    (229 + dx, dy - 12),
                    (237 + dx, dy + 30),
                    (195 + dx, dy + 13),
                )
            r = [29, 19, 13, 10, 5, 1][k] + (27 if dx else 0)
            m = smear(m, r, 1 + r * 4)
            b = np.full_like(a, col)
            a = cv.blendLinear(
                a, b, 1.0 - m.astype("f") * (alpha / 255), m.astype("f") * (alpha / 255)
            )
        if k < 4:
            fade(a, 228, 84, 20, 14, A, Y)
            fade(
                a,
                55 if k < 2 else 121,
                38 if k < 2 else 43,
                13 if k < 2 else 20,
                19 if k < 2 else 7,
                A,
                Y,
            )
        else:
            box(a, 19, 20, 22, 5, (226, 224, 230))
            fade(a, 61, 64, 6, 7, A, Y)
        if k > 1:
            terminal(a, 11, 124)
        if f == 62:
            confetti(a, 107, 17, 83, 60, 8)
    elif f < 71:
        if f == 63:
            box(a, 180, 63, 91, 81, M)
            disk(a, 187, 39, 52, T)
            a = pixel(smear(a, 24, 38), 22)
            confetti(a, 111, 28, 71, 72, 6)
            return a
        u = (f - 64) / 6
        cx = 212 - u * 72
        cy = 22 + 66 * u
        box(a, 106 - u * 100, 89, 83, 57, M)
        disk(a, cx, cy, 47, T, 18)
        b = foil(79, 80, f, (2, 39, 38), (85, 181, 175), (0.4, 0.5), 6, 43)
        d = a.copy()
        paste(d, b, cx - 100, 11)
        m = np.zeros(a.shape[:2], "uint8")
        disk(m, cx - 61, 51, 40, 255)
        cv.copyTo(d, m, a)
        poly(a, T, (-58, -15), (1, 0), (75, 25), (73, 104), (-19, 58))
        line(a, T, 6, (51, 95), (127, 86), (166, 41))
        poly(a, T, (-12, 112), (65, 95), (92, 127), (51, 139), (-20, 125))
        a = smear(a, max(1, 13 - 2 * (f - 64)), max(1, 14 - 3 * (f - 64)))
        if f < 68:
            tear(a, f // 2, 25, 64, 36, 7)
        check(
            a,
            24 + (f - 65) * 25,
            116 - 2 * (f - 65),
            58,
            15 * (70 - f),
            max(0, (70 - f) * 6),
        )
        if f >= 68:
            fade(a, 80, 36, 33, 20, (81, 227, 167))
            box(a, 187, 96, 28, 8, K)
        if f >= 69:
            a = pixel(a, 14 if f == 69 else 27)
            check(a, 150, 103, 58, 7 if f == 69 else 0)
            confetti(a, 110, 56, 56, 50, 1)
    else:
        a[:] = (12, 10, 14)
        g = rng(10)
        b = np.where(g.random((45, 114, 1)) > 0.58, (156, 145, 71), K).astype("uint8")
        paste(a, cv.resize(b, pt(103, 43), interpolation=0), 30, 5)
        paste(
            a,
            foil(212, 53, f, (26, 25, 27), (116, 103, 115), (0.4, 0.58), 4, 18),
            12,
            48,
        )
        for i in range(6):
            t = i * 1.22 + (f - 72) * 0.41
            for j in range(31):
                r = 29 + j * 2.6
                col = (244, 47, 150)
                cv.ellipse(
                    a,
                    pt(137 + cos(t) * r, 67 + sin(t) * r),
                    pt(3, 1 + j * 0.23),
                    t * 180 / pi,
                    0,
                    360,
                    col,
                    -1,
                )
        a = smear(a, 11 - (f - 72) * 2, 11)
        tear(a, 7, 46, 52, 18, 8)
        box(a, 40, 29, 14, 14, F)
        fade(a, 67, 90, 27, 20, A, Y)
        fade(a, 209, 30, 6, 13, A, Y)
    return a


def tiles(f):
    if f <= 79:
        return glitch(tiles(80), f, (0, 20, 45), [65, 27, 6][f - 77])
    if 84 <= f <= 86:
        a = tiles(83)
        b = tiles(87)
        t = f - 84
        return dropout(
            dropout(a, np.full_like(a, P), 0.47 + 0.16 * t, 19),
            b,
            [0.03, 0.39, 0.86][t],
            19,
            9,
        )
    a = paper(17)
    if f < 84:
        b = foil(182, 101, 2, (8, 3, 11), (63, 24, 47), (0.32, 0.58), 51, 34)
        y, x = np.indices(b.shape[:2], dtype="f")
        v = cv.remap(
            b,
            x + 41 * np.sin(0.02 * y + 0.007 * x) + 13 * np.cos(x * 0.04),
            y + 37 * np.sin(0.034 * x),
            1,
            borderMode=cv.BORDER_REFLECT,
        )
        paste(a, v, 48, 32)
        poly(a, K, (206, 27), (211, 24), (240, 38))
        terminal(a, 16)
        poly(a, (146, 0, 45), (5, 89), (24, 85), (49, 96), (27, 99))
        tear(a, 11, 79, 20, 8, 4)
        fade(a, 169, 36, 34, 14, A, Y)
        fade(a, 168, 24, 7, 18, A, Y)
        if f >= 82:
            box(a, 94, 99, 34, 13, (164, 2, 37))
        else:
            fade(a, 69, 77, 13, 10, A, Y)
            box(a, 78, 41, 12, 7, (252, 224, 244))
        if f == 83:
            confetti(a, 119, 5, 98, 44, 84)
        return a
    if f >= 100:
        if f <= 102:
            return dropout(
                split(tiles(99), 15, 4),
                split(tiles(103), 10, -2),
                0.4 + 0.14 * (f - 100),
                35,
            )
        d = 0 if f < 107 else 1
        bg = (120, 6, 62) if not d else (63, 5, 138)
        fg = (255, 241, 67) if not d else (133, 252, 251)
        b = foil(79, 48, f, bg, fg, (0.44, 0.6), 18, 26)
        t = np.linspace(0, pi * 4, 300)
        for i in range(12):
            u = t + i * 0.12
            pts = np.c_[
                40 + 18 * np.sin(u * 1.5 + i * 0.2) + 13 * np.cos(u),
                24 + 12 * np.sin(2 * u) + 8 * np.cos(4 * u + f * 0.18),
            ]
            cv.polylines(b, [np.int32(pts * S)], False, fg, 2, 16)
        for i, j in [(15, 22), (99, 22), (89, 73), (171, 73)]:
            paste(a, b, i, j)
        box(a, 196, 30, 40, 32, (18, 11, 73))
        box(a, 28, 81, 40, 32, (45, 3, 62))
        if f <= 109:
            check(a, 135 + (f - 103) * 23, 46, 62, (107 - f) * 19, 23, 13, F)
        if 106 <= f <= 108:
            box(a, 0, 100, 256, 10, (95, 63, 150))
            tear(a, 5, 88, 33, 25, 9)
        a = split(a, 10 if not d else 4, 3)
        if f >= 109:
            box(a, 42, 0, 173, 18, (227, 233, 10))
            box(a, 79, 85, 9, 48, L)
        if f >= 110:
            a = dropout(pixel(a, 30), split(a.copy(), 3, 7), 0.58, 26)
        return a
    # Two strips of opposing radial vanishing points.
    b = np.full((455, 610, 3), (188, 248, 226), np.uint8)
    for i in range(16):
        t = i * 0.4 + 0.023 * (f - 88)
        u = 41 + 72 * cos(t)
        v = 31 + 74 * sin(t)
        poly(b, T, (41, 31), (u, v), (u + 11 * sin(t), v - 13 * cos(t)))
        line(b, (12, 50, 41), 0.52, (41, 31), (u + 14 * sin(t), v - 15 * cos(t)))
    cv.ellipse(b, pt(47, 19), pt(10, 26), 23, 0, 360, T, 31, 16)
    x = 10 + (f - 87) * 1.4
    paste(a, np.hstack([b, b[:, ::-1]]), x, 10)
    box(a, 197, 22, 40, 37, K)
    paste(a, np.hstack([b, b[:, ::-1], b])[::-1, :1774], 5 - (f - 87), 73)
    if f == 87:
        a[544:] = smear(a[544:], 84)
    if f <= 93:
        fade(a, 169, 98, 27, 20)
        fade(a, 89, 91, 6, 20)
        fade(a, min(197, 33 + 40 * (f - 87)), 22, 34, 20, (96, 214, 166))
    if f >= 88:
        chevrons(
            a,
            99 + 3.1 * (f - 88),
            35 if f < 94 else 41,
            4,
            23,
            27,
            max(0.3, 29 - (f - 88) * 3.2),
            (171, 194, 193) if f < 93 else (150, 85, 124),
            F,
        )
    if 92 <= f <= 96:
        tear(a, 2, 8, 6, 52, 12)
        box(a, 0, 9, 256, 4, (201, 249, 233))
    if f == 99:
        tear(a, 19, 18, 126, 12, 32)
    return a


def tabs(f):
    a = paper(117)
    if f < 119:
        d = f - 117
        box(a, 48, 53, 62, 66, R)
        box(a, 48, 86, 72, 33, R)
        box(a, 73, 88, 6, 43, (43, 204, 101))
        box(a, 22, 59, 14, 34, (45, 208, 96))
        box(a, 100, 35, 68, 36, R)
        box(a, 189, 57, 34, 14, R)
        box(a, 77, 81, 20, 5, A)
        paste(
            a,
            foil(199, 25, 3, (41, 1, 15), (222, 27, 76), (0.39, 0.52), 1, 9),
            15 + max(0, -d - 1) ** 2 * 23,
            0,
        )
        chevrons(a, 18 - 25 * d - 47, 46, 4, 26, 39, max(1, -d * 3), R, (164, 89, 81))
        tear(a, 7, 41, 12, 55, 63)
        if f >= 117:
            fade(a, 196, 118, 34, 14)
            fade(a, 54, 124, 34, 22)
            fade(a, 189, 16, 34, 6)
        terminal(a, 14, 119)
        if f < 115:
            a = np.roll(a, round((-d - 3) * 87 * S), axis=1)
            a = smear(a, -d * 10)
            box(a, 0, 0, 256, 26, P)
            if f == 112:
                box(a, 60, 0, 196, 80, P)
                confetti(a, 63, 84, 79, 54, 91)
        if f == 118:
            confetti(a, 100, 23, 73, 65, 3)
        return a
    if f == 119:
        return cv.addWeighted(
            pixel(tabs(118), 30), 0.12, np.full_like(a, ORANGE), 0.88, 0
        )
    if f < 127:
        noise(a, 43, 66, 48, (99, 135, 165), (186, 94, 132))
        box(a, 12, 0, 201, 25, (71, 227, 211))
        fade(a, 21, 110, 11, 20)
        paste(
            a,
            foil(103, 85, f, (188, 0, 123), (243, 142, 154), (0.32, 0.8), 4, 29),
            87,
            27,
        )
        cv.ellipse(a, pt(73, 70), pt(49, 47), 0, 39, 275, (177, 0, 150), 122, 16)
        box(a, 73, 89, 7, 41, T)
        check(
            a, 89 - (f - 122) * 8, 42, 52, 17 * (126 - f), max(0, (126 - f) * 9), 2, V
        )
        fade(a, 196, 118, 35, 13)
        if f < 122:
            a = dropout(
                split(a, 8, 6), pixel(tabs(118), 38), 0.44 if f == 120 else 0.18, 37
            )
        if f >= 124:
            a = dropout(a, split(a.copy(), 17, -6), 0.7, 30)
        return a
    if f <= 129:
        return glitch(tabs(131), f, (0, 198, 169), [64, 26, 11][f - 127])
    x = 57 - 0.94 * (f - 130)
    noise(a, 115, 57, 61, (69, 102, 114), (169, 213, 210), cell=3)
    box(a, x, 33, 139, 79, B)
    paste(
        a,
        foil(122, 62, f // 2, (44, 17, 42), (163, 148, 185), (0.56, 0.58), 4, 51),
        x + 4,
        41,
    )
    poly(
        a,
        B,
        (x + 94, 111),
        (x + 94, 99),
        (x + 113, 97),
        (x + 113, 66),
        (220, 66),
        (225, 71),
        (256, 73),
        (256, 122),
        (211, 122),
        (211, 111),
    )
    poly(
        a,
        F,
        (-1, 24),
        (81, 6),
        (84, 7),
        (88, 27),
        (114, 23),
        (96, 36),
        (104, 75),
        (75, 82),
        (71, 68),
        (44, 61),
        (-1, 93),
    )
    chevrons(
        a,
        -2 - (f - 130) * 7,
        64,
        4,
        25,
        29,
        max(0.3, 17 - 1.8 * (f - 130)),
        B,
        (151, 72, 154),
        -1,
    )
    if f >= 134:
        tear(a, 11, 70, 4, 25, 18)
    if 137 <= f <= 139:
        tear(a, 2, 33, 14, 70, 64)
    if f < 141:
        box(a, 135, 122, 79, 2, F)
        fade(a, 210, 118, 27, 13)
    else:
        confetti(a, 165, 78, 77, 55, 48)
    return a


def iris(f):
    # A folded mirror about both axes. Alternate square and octagonal apertures.
    if f < 145:
        return dropout(tabs(141), iris(145), [0.26, 0.6, 0.93][f - 142], 35)
    black = (2, 29, 28)
    pale = (195, 227, 219)
    mid = (10, 68, 68)
    a = np.full((1080, 1920, 3), black, np.uint8)
    d = (f - 145) // 2
    theta = np.linspace(0, 2 * pi, 513)

    def ring(rad, p, n, depth, col, w=0):
        u = np.cos(theta)
        v = np.sin(theta)
        if n == 8:
            # Eight flat facets with moving triangular caustics.
            r = (
                rad
                * (1 + depth * 0.32 * np.cos(8 * theta))
                / np.cos((theta + pi / 8) % (pi / 4) - pi / 8)
            )
        else:
            r = (
                rad
                * (1 + depth * np.cos(n * theta))
                / (abs(u) ** p + abs(v) ** p) ** (1 / p)
            )
        if rad > 49:
            r += np.sin(12 * theta + 0.6 * rad) * 1.6 + np.cos(8 * theta) * 0.75
        pts = np.int32(np.c_[128 + u * r, 72 + v * r] * S)
        if w:
            cv.polylines(a, [pts], True, col, max(1, round(w * S)), 16)
        else:
            cv.fillPoly(a, [pts], col, 16)

    if f < 154:
        for j in range(30):
            ring(
                70 + 3 * d + j * 0.38,
                5,
                4,
                -0.07 + 0.042 * sin(j + d),
                (mid, M, mid, T, pale, mid)[j % 6],
                0.9,
            )
        ring(52, 2.4, 8, 0.014, mid, 13 if f >= 149 else 3)
        for j in range(6):
            ring(
                51 + j * 0.75,
                2.2,
                8,
                0.03 * sin(j + d),
                [mid, M, T, pale, M, T][j],
                0.55,
            )
        for j in range(9):
            ring(
                22 + j * 0.76, 10, 4, 0.028 * sin(j + d), (T, M, mid, pale)[j % 4], 0.74
            )
        ring(6 + 3 * d, 2, 8, 0.04, mid, 4)
        ring(6 + 3 * d, 2, 8, 0.04, pale, 0.8)
        if f in (151, 152):
            ring(23, 2, 4, 0.23, pale)
            ring(10, 1, 4, 0.06, black)
        if f == 153:
            for j in range(8):
                ring(37 + j * 1.2, 2, 8, 0.038, pale if j % 3 else T, 1.25)
    else:
        for j in range(8):
            ring(
                72 + (f - 154) * 4 + j * 0.88,
                2.8,
                4,
                0.042 * sin(j),
                [mid, mid, T, M, pale, M, T, mid][j],
                2,
            )
        if f < 158:
            r = 49 if f < 156 else 30
            ring(r + 17, 7, 4, 0.04, mid)
            for j in range(21):
                ring(
                    r + 11 - j,
                    2.1,
                    8,
                    0.03 * sin(j * 0.65),
                    (pale, M, mid, pale, T)[j % 5],
                    2,
                )
            ring(r - 12, 2, 8, 0.038, mid)
            ring(16 if f < 156 else 1, 2, 4, 0.24, pale)
            ring(3 if f < 156 else 12, 2, 8, 0.04, black)
        else:
            r = 64 if f == 158 else 60 if f < 161 else 42
            ring(r, 10, 4, -0.05, mid, 14)
            ring(r - 2, 10, 4, -0.05, M, 0.7)
            ring(46 if f < 161 else 25, 6, 4, 0.16, pale)
            ring(22, 2, 4, -0.39, mid, 6)
            if f >= 159:
                ring(16, 2, 4, 0.1, pale)
    a = cv.GaussianBlur(a, (11, 11), 3.2)
    split(a, max(0.35, 4.8 - (f - 145) * 1.4))
    terminal(a, 16, 16)
    if f < 153:
        fade(a, 176 if f >= 147 else 81, 15 if f >= 147 else 84, 7, 20)
    if f < 147:
        fade(a, 230, 124, 27, 14)
    if 149 <= f < 153:
        box(a, 91, 52, 18, 3, pale)
        box(a, 169, 111, 27, 21, M)
    if f in (145, 146, 151, 152, 153):
        tear(a, 13, 77, 6, 5, 9)
    return a


def claw(a, x, y, angle, col):
    def p(i, j):
        return (
            x + i * cos(angle) - j * sin(angle),
            y + i * sin(angle) + j * cos(angle),
        )

    poly(
        a,
        col,
        *[
            p(*v)
            for v in [
                (0, 0),
                (14, -8),
                (48, -6),
                (65, 10),
                (87, 6),
                (81, -16),
                (47, -36),
                (37, -36),
                (23, -50),
                (38, -45),
                (101, -9),
                (105, 12),
                (67, 14),
                (57, 22),
                (34, 18),
            ]
        ],
    )


def star(f):
    if f < 175:
        dark = f < 164
        bg = (36, 36, 37) if dark else (218, 218, 217)
        a = paper(14, bg)
        t = (f - 162) * 0.28
        z = 10 if f == 162 else 26
        for i in range(4):
            for j in range(45, -1, -1):
                u = i * pi / 2 + t - 0.8
                col = np.linspace([F, L, (172, 4, 93), L][i], bg, 47)[j]
                r = z * 0.62 + j * 1.74
                u + pi / 2
                line(
                    a,
                    tuple(col),
                    3 + j * 0.29,
                    (128 + r * cos(u), 71 + r * sin(u)),
                    (128 + (r + 3) * cos(u), 71 + (r + 3) * sin(u)),
                )
        u = np.linspace(0, 2 * pi, 160)
        r = z * (1 + 0.24 * np.cos(4 * u - 4 * t))
        cv.fillPoly(
            a,
            [np.int32(np.c_[128 + r * np.cos(u), 71 + r * np.sin(u)] * S)],
            L if not dark else (43, 86, 1),
            16,
        )
        if f > 162:
            x = np.interp(f, [163, 165, 168, 172, 174], [-31, 109, 108, 134, 139])
            angle = np.interp(f, [163, 166, 169, 174], [2.7, 1.81, 0.98, 0.24])
            b = a.copy()
            claw(b, x - 27, 87, angle + 0.12, (79, 78, 80))
            a = cv.addWeighted(smear(b, 25, 50), 0.42, a, 0.58, 0)
            claw(
                a,
                x,
                np.interp(f, [163, 165, 168, 174], [92, 47, 58, 97]),
                angle,
                K if not dark else P,
            )
        a = smear(a, max(0, (173 - f) * 1.45), max(1, (173 - f) * 3))
        if 167 <= f <= 171:
            b = np.full((166, 1150, 3), bg, np.uint8)
            cv.putText(
                b,
                "1100.0011",
                (5, 150),
                cv.FONT_HERSHEY_DUPLEX,
                6,
                (199, 5, 127),
                22,
                16,
            )
            paste(a, b[::-1], 95, 15)
            tear(a, 42, 15, 16, 8, 6)
        fade(
            a,
            154,
            90,
            21,
            13,
            A if not dark else (118, 19, 48),
            Y if not dark else (51, 45, 16),
        )
        box(a, 175, 117, 13, 7, L if not dark else (42, 86, 8))
        if 169 <= f < 173:
            fade(a, 186, 45, 39, 13, A, Y)
            fade(a, 182, 110, 34, 13, A, Y)
            box(a, 156, 69, 9, 8, K)
        if f == 174:
            confetti(a, 80, 2, 84, 65, 0)
        return a
    if f <= 177:
        return dropout(star(174), star(178), [0.33, 0.56, 0.86][f - 175], 32)
    a = paper(18)
    if f <= 181:
        b = foil(79, 49, 4, (244, 156, 132), (89, 17, 1), (0.6, 0.61), 21, 102)
        for x, y in [(14, 22), (95, 22), (174, 22), (85, 73), (167, 73)]:
            paste(a, b, x, y)
        box(a, 24, 82, 40, 32, K)
        box(a, 67, 36, 34, 14, ORANGE)
        fade(a, 94, 98, 20, 13, A, Y)
        fade(a, 129, 64, 13, 13, A, Y)
        fade(a, 202, 22, 35, 7, A, Y)
        if f <= 179:
            a[542:] = smear(a[542:], 85 if f == 178 else 6)
            check(a, 241 + (f - 178) * 21, 50, 53, -37, 23, 1, B)
        return a
    if f <= 184:
        return glitch(split(star(188), 14, 5), f, (58, 46, 103), [53, 27, 15][f - 182])
    if f <= 189:
        noise(a, 151, 78, 51, (255, 23, 199), Y)
        box(a, 0, 26, 93, 76, (42, 223, 192))
        box(a, 38, 26, 146, 78, (122, 55, 131))
        fade(a, 56, 40, 125, 53, (33, 46, 221), F)
        for i in range(16):
            box(a, 31 + i * 2, 48 + i * 2.16, 114, 1.1, (42, 188, 12))
        tear(a, 3, 42, 52, 36, 68)
        a = split(a, 16 if f < 187 else 9, 6)
        terminal(a, 15, 119, V)
        if f < 187:
            a = cv.addWeighted(a, 0.67, np.full_like(a, (255, 75, 9)), 0.37, 17)
        check(
            a, 155 + (f - 185) * 14, 33, 42, 16 * (189 - f), max(0, 189 - f) * 10, 1, R
        )
        return a
    if f == 196:
        return cv.addWeighted(star(195), 0.04, np.full_like(a, F), 0.96, 12)
    box(a, 66, 33, 138, 78, (165, 0, 39))
    paste(
        a,
        foil(121, 62, f // 2, (3, 2, 5), (185, 137, 150), (0.5, 0.55), 3, 122),
        74,
        41,
    )
    poly(
        a,
        K,
        (-8, 67),
        (21, 73),
        (21, 42),
        (44, 64),
        (77, 64),
        (77, 73),
        (107, 73),
        (107, 109),
        (74, 109),
        (-2, 86),
    )
    line(a, R, 3, (209, 10), (224, 28), (238, 10))
    line(a, R, 1, (205, 57), (221, 48), (236, 56))
    line(a, K, 2, (4, 122), (34, 127), (51, 111))
    if f >= 193:
        claw(a, 131, 114, 0.18, K)
        fade(a, 74, 37, 13, 7, A, Y)
        box(a, 60, 26, 39, 2, K)
        box(a, 10, 90, 34, 16, K)
    if f < 192:
        a = smear(np.roll(a, -(192 - f) * 355, 1), 42 * (192 - f))
        box(a, 202 if f == 191 else 139, 0, 120, 144, P)
        a = split(a, 4)
    if f == 195:
        confetti(a, 131, 5, 63, 41, 55)
    return a


def orange(f):
    if f >= 210:
        # Block-coherent feedback offsets displace the travelling slash in two scales.
        a = orange(199)
        g = rng(90)
        d = f - 210
        if d >= 7:
            box(a, 185, 13, 55, 30, ORANGE)
            box(a, 210, 42, 14, 19, ORANGE)
            line(a, K, 4, (2, 158), (29, 125 - d), (64, 123 - d), (98, 147), (143, 159))
        y, x = np.indices((540, 960), dtype="f")
        r = np.hypot(x - 452, y - 271)
        phase = 0.032 * r + d * 0.52
        g1 = cv.resize(
            g.standard_normal((20, 32, 2), dtype="f"), (960, 540), interpolation=2
        )
        g1 += (
            cv.resize(
                g.standard_normal((142, 244, 2), dtype="f"), (960, 540), interpolation=0
            )
            * 0.16
        )
        weight = np.clip(2 - r / 264, 0, 1)
        dx = (
            46 * np.cos(phase)
            + np.sin(y * 0.036 + d * 0.37) * 33
            + g1[:, :, 0] * 23
            + 58
        ) * weight
        dy = (49 * np.sin(phase) + g1[:, :, 1] * 24 + 4 * d - 9) * weight
        dx = cv.resize(dx, (1920, 1080), interpolation=0)
        dy = cv.resize(dy, (1920, 1080), interpolation=0)
        x, y = np.meshgrid(np.arange(1920, dtype="f"), np.arange(1080, dtype="f"))
        # Compression blocks keep a thin undisturbed perimeter.
        dx = dx * 0.76 + cv.resize(
            g.normal(0, 5, (46, 80)).astype("f"), (1920, 1080), interpolation=0
        )
        dy = dy * 0.74 + cv.resize(
            g.normal(0, 4, (46, 80)).astype("f"), (1920, 1080), interpolation=0
        )
        b = cv.remap(a, x + dx * 2, y + dy * 2, 0, borderMode=cv.BORDER_REPLICATE)
        fadeout = np.clip((x[0] - 1090) / 540, 0, 1).astype("f")
        b[:] = b * (1 - fadeout[None, :, None]) + np.float32(P) * fadeout[None, :, None]
        if d > 6:
            box(b, 185, 13, 53, 30, ORANGE)
            box(b, 210, 42, 14, 19, ORANGE)
        return b
    a = paper(45)
    d = f - 197
    box(a, 66, 16, 44, 44, ORANGE)
    box(a, 66, 26, 64, 34, ORANGE)
    box(a, 79, 22, 12, 26, B)
    box(a, 69, 39, 10, 24, B)
    box(a, 141, 42, 6, 25, B)
    box(a, 201, 12, 53, 31, ORANGE)
    if f >= 198:
        b = foil(100, 19, f // 2, (0, 4, 27), (72, 96, 149), (1, 1), 24, 15)
        b = np.hstack([b, b[:, ::-1]])
        paste(a, np.vstack([b, b[::-1]]), 42 if d >= 9 else 31, 68)
        tear(a, 9, 77, 24, 19, 6)
    if d < 4:
        a = smear(np.roll(a, -max(0, 3 - d) * 87, 1), max(1, 43 - 13 * d))
    fade(a, 6, 30, 34, 7, A, Y)
    fade(a, 139 if d >= 7 else 112, 88 if d >= 7 else 105, 34, 7, A, Y)
    if d > 8:
        box(a, 140, 115, 28, 7, K)
    ang = np.interp(
        d,
        [0, 1, 2, 3, 4, 5, 6, 7, 9, 12],
        [2.72, 2.25, 1.95, 1.46, 1.16, 0.95, 0.8, 0.57, 0.45, 0.32],
    )
    x = 111 + 3 * d
    y = max(22 - 12 * d, 7)
    b = a.copy()
    for j in range(11):
        q = ang + j * 0.041
        u = cos(q)
        v = sin(q)
        w = 21
        poly(
            b,
            ORANGE,
            (x - w * v, y + w * u),
            (x + w * v, y - w * u),
            (x + 219 * u + w * v, y + 219 * v - w * u),
            (x + 219 * u - w * v, y + 219 * v + w * u),
        )
        if j == 0:
            c = b.copy()
    a = cv.addWeighted(smear(b, 27, 57), 0.29, c, 0.71, 0)
    return smear(a, max(0, 11 - d * 1.45), max(1, 17 - d * 2))


def exit_fold(f):
    a = np.full((1080, 1920, 3), P, np.uint8)
    d = f - 222
    box(a, 0, 0, 127 - 5 * d, 49, M)
    disk(a, 8, 82, 41, M, 22)
    b = foil(57, 80, d, (0, 29, 33), (53, 137, 137), (0.97, 0.51), 23, 26)
    paste(a, np.hstack([b, b[:, ::-1]]), 62, 39)
    x = 137 + 3 * d
    69 - d * 2
    poly(a, T, (-6, 5), (59, 24), (105, 56), (108, 87), (87, 94), (32, 81), (-6, 69))
    line(a, T, 14, (65, 70), (100, 99 - d * 2), (x, 88 - d), (x + 9, 47))
    line(a, T, 5, (85, 157), (107 + 7 * d, 130), (x + 21, 95))
    line(a, T, 4, (0, 104 - d), (45 - d * 2, 104 - d))
    disk(a, 56, 152, 49, T)
    for i in range(7):
        line(a, K, 0.44, (i * 3, 7), (i * 3 - 14, 49))
    for j in range(142):
        cv.ellipse(a, pt(83, 65), pt(52, 67), 0, j * 360 / 142, j * 360 / 142 + 1, K, 1)
    if d < 4:
        tear(a, d, 30, 22, 9, 9)
        box(a, 109, 61, 29, 7, (214, 244, 237))
        a = smear(a, 5 - d)
    if d < 3:
        check(a, 2 - d * 9, 31, 46, -29, 9)
    if 3 <= d <= 7:
        fade(a, 172, 38, 25, 13)
        fade(a, 217, 72, 13, 12)
    if d >= 6:
        tear(a, 4, 30, 14, 8, 5)
        confetti(a, 151, 48, 56, 57, 15, 5)
    terminal(a, 36, 14)
    return a
