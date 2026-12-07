"""Scenery, monsters and effects."""
import numpy as np
from core import *  # noqa: F401,F403
import rig


# ---------------------------------------------------------------- effects
def flames(fx, x, y, w, h, t, seed=0, z=0.0, power=1.0, n=3):
    for i in range(n):
        k = seed * 7 + i
        s = 1.0 - 0.55 * h1(k, 1) if i else 1.0
        dx = (h1(k, 2) - .5) * w * 1.5 if i else 0.0
        flick = .88 + .24 * noise1(t * 7 + k * 3.1, 4)
        fx.sprite((x + dx, y + h * s * flick), w * s, h * s * flick, FLAME, power, (k % 19) * .37, z - .01 * i)
    fx.sprite((x, y + h * .6), w * 2.6, h * 1.7, GLOW, .16 * power * (.8 + .4 * noise1(t * 9 + seed, 2)), seed, z - .05)


def embers(fx, x0, x1, y0, rise, t, n=120, seed=0, z=0.0, power=1.4, size=.028):
    for i in range(n):
        sp = .12 + .3 * h1(i, seed)
        p = (t * sp + h1(i, seed + 1)) % 1.0
        x = lerp(x0, x1, h1(i, seed + 2)) + np.sin(p * 9 + i) * .35 + p * (h1(i, seed + 3) - .3) * 3.0
        y = y0 + p * rise * (.4 + .9 * h1(i, seed + 4))
        s = size * (1.15 - p) * (.5 + h1(i, seed + 5))
        fx.sprite((x, y), s * 1.0, s * 2.6, SPARK, power * (1 - p * p), 0, z, ang=-.5 + .5 * np.sin(p * 11 + i))


def smoke(fx, x, y, t, n=7, rise=7.0, size=1.4, seed=0, z=1.0, power=.55, drift=2.5):
    for i in range(n):
        p = (t * .11 + i / n + h1(i, seed)) % 1.0
        s = size * (.45 + 1.2 * p)
        fx.sprite((x + p * drift + np.sin(i * 3 + p * 4) * .5, y + p * rise), s, s * .85, SMOKE, power * np.sin(PI * min(p * 1.15, 1.0)) , i * .31 + seed, z)


def sparks(fx, at, age, seed=0, z=-.2, n=34, speed=5.0, power=2.2):
    if not 0 <= age < .75:
        return
    if age < .12:
        fx.sprite(at, .9 * (1 - age * 4), .9 * (1 - age * 4), GLOW, 2.2, 0, z)
        for k in range(4):
            fx.sprite(at, 1.2 * (1 - age * 5), .022, SPARK, 2.5, 0, z, ang=k * PI / 4 + seed)
    for i in range(n):
        a = h1(i, seed) * 2 * PI
        v = speed * (.3 + h1(i, seed + 1))
        pos = (at[0] + np.cos(a) * v * age * (1 - .45 * age), at[1] + np.sin(a) * v * age - 4.5 * age * age)
        vx, vy = np.cos(a) * v, np.sin(a) * v - 9 * age
        fx.sprite(pos, .11 * (1 - age), .014, SPARK, power * (1 - age / .75), 0, z, ang=np.arctan2(vy, vx))


def dust(fx, x, y, age, seed=0, z=-.1, size=1.0):
    if not 0 <= age < 1.3:
        return
    for i in range(7):
        d = (h1(i, seed) - .5) * 2
        s = size * (.2 + age * .55) * (.6 + .6 * h1(i, seed + 1))
        fx.sprite((x + d * (.3 + age * 1.2) * size, y + .12 + h1(i, seed + 2) * age * .6 * size), s, s * .65, SMOKE,
                  .5 * (1 - age / 1.3), i + seed, z)


def arrow(geo, tip, ang, length=.9, z=0.0, order=0):
    d = np.array([np.cos(ang), np.sin(ang)])
    n = np.array([-d[1], d[0]])
    tail = np.asarray(tip) - d * length
    geo.stroke([tail, tip - d * .1], .022, WOOD, z, order=order)
    geo.add([tip, tip - d * .17 + n * .055, tip - d * .12, tip - d * .17 - n * .055], BLADE, z, order=order)
    for s in (1, -1):
        geo.add([tail + d * .24, tail + d * .02 + n * s * .085, tail - d * .06 + n * s * .075, tail + d * .05], RED, z, order=order)


def volley(geo, t, t0, x0, x1, y, apex, n=26, seed=3, z=3.0, dur=1.7):
    for i in range(n):
        s = t0 + h1(i, seed) * .9
        p = (t - s) / (dur * (.85 + .3 * h1(i, seed + 1)))
        if not 0 < p < 1:
            continue
        a = x0 + (h1(i, seed + 2) - .5) * 4
        b = x1 + (h1(i, seed + 3) - .5) * 7
        top = apex * (.7 + .5 * h1(i, seed + 4))
        pos = np.array([lerp(a, b, p), y + 4 * top * p * (1 - p)])
        ang = np.arctan2(4 * top * (1 - 2 * p), b - a)
        arrow(geo, pos, ang, .8, z + h1(i, seed + 5) * 3)


# ---------------------------------------------------------------- Troy
def ridge(geo, z, base, amp, mat, seed, x0=-90, x1=110, step=2.2):
    xs = np.arange(x0, x1, step)
    ys = [base + amp * (noise1(x * .09, seed) + .45 * noise1(x * .31, seed + 1)) for x in xs]
    geo.add(np.vstack([np.stack([xs, ys], 1), [(x1, -30), (x0, -30)]]), mat, z)


def moon(geo, fx, x, y, r, z=30.0):
    geo.circle((x, y), r, MOON, z, 48)
    fx.sprite((x, y), r * 3.4, r * 3.4, COOL, .09, 0, z - .1)


def wall(geo, x0, x1, h, z, seed=0):
    geo.rect(x0, -12, x1, h, STONE, z)
    for i, x in enumerate(np.arange(x0, x1 - .35, .95)):
        geo.rect(x, h - .02, x + .56, h + .5, STONE, z)
        geo.stroke([(x, h + .5), (x + .56, h + .5)], .05, INCISE, z)
    rows = int(h / .56)
    for r in range(rows + 1):
        y = r * .56
        geo.stroke([(x0, y), (x1, y)], .035, INCISE, z)
        x = x0 + (r % 2) * .6 + h1(r, seed) * .3
        k = 0
        while x < x1:
            geo.stroke([(x, y), (x, min(y + .56, h))], .032, INCISE, z)
            x += .95 + h1(k, r + seed) * .6
            k += 1
    geo.rect(x0, h - .30, x1, h - .13, RED, z)


def tower(geo, fx, x, h, w, z, t, fire=0.0, tilt=0.0, seed=0):
    R = rot(tilt)
    piv = np.array([x + w / 2 * np.sign(-tilt), 0.0])

    def T(pts):
        return (np.asarray(pts, float) - piv) @ R.T + piv - (0, abs(tilt) * 1.6)
    geo.add(T([(x - w / 2, -3), (x + w / 2, -3), (x + w * .43, h), (x - w * .43, h)]), STONE, z)
    geo.add(T([(x - w * .56, h), (x + w * .56, h), (x + w * .56, h + .42), (x - w * .56, h + .42)]), STONE, z)
    for k in range(4):
        cx = x - w * .56 + k * w * .32
        geo.add(T([(cx, h + .4), (cx + w * .16, h + .4), (cx + w * .16, h + .9), (cx, h + .9)]), STONE, z)
    for r in range(int(h / .6)):
        geo.stroke(T([(x - w * .47, r * .6), (x + w * .47, r * .6)]), .035, INCISE, z)
    geo.stroke(T([(x - w * .56, h + .02), (x + w * .56, h + .02)]), .1, RED, z)
    for i, (dx, dy) in enumerate(((-.2, .62), (.2, .62), (0, .36))):
        cx, cy = x + dx * w, dy * h
        win = [(cx - .17, cy - .3), (cx + .17, cy - .3), (cx + .17, cy + .16), (cx + .09, cy + .3), (cx - .09, cy + .3), (cx - .17, cy + .16)]
        geo.add(T(win), BLACK, z)
        if fire > .05:
            p = T([(cx, cy - .28)])[0]
            flames(fx, p[0], p[1], .22, .5 * fire, t, seed + i, z - .1, 1.1 * fire, 2)
    if fire > .3:
        p = T([(x, h + .5)])[0]
        flames(fx, p[0], p[1], w * .42, 1.5 * fire, t, seed + 9, z - .2, fire, 4)
        smoke(fx, p[0], p[1] + 1.4, t, 6, 7, 1.2, seed, z - .3, .6 * fire)


def temple(geo, x, w, h, z):
    geo.rect(x - w / 2 - .5, -8, x + w / 2 + .5, .7, STONE, z)
    n = int(w / 1.15)
    for i in range(n + 1):
        cx = x - w / 2 + i * w / n
        geo.add([(cx - .24, .7), (cx + .24, .7), (cx + .18, h), (cx - .18, h)], STONE, z)
        geo.rect(cx - .3, h - .02, cx + .3, h + .18, STONE, z)
        for dx in (-.07, .07):
            geo.stroke([(cx + dx, .75), (cx + dx * .8, h - .05)], .03, INCISE, z)
    geo.rect(x - w / 2 - .45, h + .16, x + w / 2 + .45, h + .8, STONE, z)
    geo.add([(x - w / 2 - .55, h + .8), (x + w / 2 + .55, h + .8), (x, h + 2.2)], STONE, z)
    geo.stroke([(x - w / 2 - .5, h + .84), (x, h + 2.16), (x + w / 2 + .5, h + .84)], .08, INCISE, z)
    for i in range(int(w / .3)):
        geo.rect(x - w / 2 + i * .3, h + .36, x - w / 2 + i * .3 + .1, h + .62, INCISE, z)


def houses(geo, fx, x0, x1, z, t, fire, seed=0, lift=0.0):
    x, i = x0, 0
    while x < x1:
        w = 1.8 + 2.2 * h1(i, seed)
        h = 1.8 + 2.4 * h1(i, seed + 1) + lift
        geo.rect(x, -10, x + w, h, STONE, z)
        geo.add([(x - .2, h), (x + w + .2, h), (x + w / 2, h + .55 + h1(i, seed + 2) * .4)], FAR, z)
        for k in range(int(w / .8)):
            geo.rect(x + .3 + k * .8, (h + lift) * .5, x + .56 + k * .8, (h + lift) * .5 + .4, BLACK, z)
        if fire > .05 and h1(i, seed + 3) < .75:
            flames(fx, x + w * (.3 + .4 * h1(i, seed + 4)), h - .55, w * .28, (1.0 + h1(i, seed + 5)) * fire, t, seed + i * 3, z - .1, fire, 3)
            if i % 3 == 0:
                smoke(fx, x + w / 2, h + 1.5, t, 5, 8, 1.6, seed + i, z - .2, .5 * fire)
        x += w + .15
        i += 1


def wheel(geo, c, r, z, ang=0.0):
    geo.circle(c, r, WOOD2, z, 36)
    geo.circle(c, r * .80, INCISE, z, 36)
    geo.circle(c, r * .76, WOOD, z, 36)
    for k in range(4):
        a = ang + k * PI / 4
        d = np.array([np.cos(a), np.sin(a)]) * r * .76
        geo.stroke([np.asarray(c) - d, np.asarray(c) + d], r * .13, WOOD2, z)
    geo.circle(c, r * .22, BRONZE, z, 16)
    geo.circle(c, r * .07, BLACK, z, 10)
    for k in range(12):
        a = k * PI / 6
        geo.circle((c[0] + np.cos(a) * r * .9, c[1] + np.sin(a) * r * .9), r * .035, BRONZE, z, 8)


def horse(geo, fx, x, t, z=1.6, door=0.0, burn=0.0):
    o = np.array([x, 0.0])

    def add(pts, mat, smooth=False, closed=True):
        p = np.asarray(pts, float)
        if smooth:
            p = spline(p, 7, closed)
        geo.add(p + o, mat, z)

    def line(pts, w, mat=INCISE, smooth=True):
        p = np.asarray(pts, float)
        if smooth and len(p) > 2:
            p = spline(p, 8)
        geo.stroke(p + o, w, mat, z)
    for lx, top, kink, mat in ((-1.45, 4.2, -.15, WOOD2), (1.55, 4.2, .15, WOOD2), (-2.05, 4.3, -.28, WOOD), (2.15, 4.3, .22, WOOD)):
        add([(lx - .30, top), (lx + .34, top), (lx + .20 + kink, 2.35), (lx + .17, .55), (lx - .17, .55), (lx - .18 + kink, 2.35)], mat)
        for yy in (.75, 2.35, 2.55):
            add([(lx - .22 + (kink if yy > 1 else 0), yy), (lx + .24 + (kink if yy > 1 else 0), yy), (lx + .24 + (kink if yy > 1 else 0), yy + .13), (lx - .22 + (kink if yy > 1 else 0), yy + .13)], BRONZE)
        line([(lx + .02, 3.8), (lx + kink + .02, 2.45), (lx + .01, .62)], .03, INCISE, False)
        add([(lx - .24, .55), (lx + .27, .55), (lx + .22, .78), (lx - .19, .78)], BLACK)
    # tail
    for k in range(9):
        s = np.sin(t * 2.0 + k) * .06
        line([(-2.55, 5.45 - k * .03), (-3.3 - k * .05, 5.35 - k * .07), (-3.55 - k * .09 + s, 4.2 - k * .08), (-3.35 - k * .13 + s * 2, 2.9 + k * .02)], .085, RED if k % 3 == 0 else WOOD2)
    neck = [(1.35, 5.5), (1.95, 6.8), (2.62, 7.95), (3.50, 8.52), (3.70, 7.75), (3.10, 6.70), (2.92, 5.85), (2.75, 4.9)]
    add(neck, WOOD, True)
    for k in range(5):
        line([(1.65 + k * .27, 5.5 - k * .06), (2.15 + k * .24, 6.75 - k * .08), (2.85 + k * .17, 7.95 - k * .08)], .035)
    for k in range(11):
        u = k / 10
        p = np.array([1.42 + 1.75 * u + .18 * np.sin(u * PI), 5.75 + 3.0 * u - .1 * np.sin(u * PI)])
        s = np.sin(t * 3 + k) * .05
        add([p + (-.02, -.18), p + (-.55 + s, .12), p + (-.34 + s, .28), p + (-.05, .20), p + (.20, .14)], RED)
        line([p + (-.02, .04), p + (-.4 + s, .17)], .025, INCISE, False)
    head = [(2.62, 7.92), (2.74, 8.72), (3.25, 9.02), (3.86, 8.74), (4.45, 8.12), (4.95, 7.66), (4.98, 7.34), (4.68, 7.16), (4.22, 7.40), (3.72, 7.52), (3.30, 7.34), (2.95, 7.45)]
    add(head, WOOD, True)
    for e in (((2.88, 8.82), (2.80, 9.55), (3.18, 9.02)), ((3.22, 9.0), (3.36, 9.62), (3.55, 8.9))):
        add(e, WOOD)
        line(e, .03, INCISE, False)
    geo.circle(o + (3.55, 8.40), .19, INCISE, z, 20)
    geo.circle(o + (3.55, 8.40), .15, WHITE, z, 20)
    geo.circle(o + (3.60, 8.39), .075, BLACK, z, 14)
    line([(3.18, 8.62), (3.58, 8.74), (3.92, 8.52)], .08, WOOD2)
    line([(4.20, 7.48), (4.60, 7.34), (4.92, 7.42)], .055)
    geo.circle(o + (4.72, 7.72), .075, BLACK, z, 10)
    line([(2.95, 8.25), (3.45, 7.85), (4.35, 7.78), (4.7, 7.95)], .09, BRONZE)
    line([(4.35, 8.24), (4.35, 7.34)], .09, BRONZE, False)
    line([(3.2, 7.95), (2.9, 6.9), (2.0, 5.9)], .06, ROPE)
    body = [(-2.72, 4.35), (-2.62, 5.35), (-1.75, 5.95), (-.30, 5.78), (1.10, 5.82), (2.30, 5.92), (2.85, 5.25), (2.70, 4.40), (1.95, 3.82), (.50, 3.62), (-1.00, 3.62), (-2.20, 3.82)]
    add(body, WOOD, True)
    for k, yy in enumerate((5.52, 5.16, 4.80, 4.44, 4.08)):
        line([(-2.62 + .1 * k * (k > 2), yy), (-1.2, yy + .12 - k * .035), (.4, yy - .02), (1.8, yy + .1), (2.76 - .12 * k * (k > 2), yy - .02)], .036)
        for j in range(5):
            xx = -2.1 + j * 1.05 + (k % 2) * .5
            line([(xx, yy), (xx + .02, yy - .34)], .028, INCISE, False)
            geo.circle(o + (xx + .1, yy - .17), .032, BRONZE, z, 8)
    for bx in (-1.62, 1.52):
        line([(bx - .1, 5.9), (bx + .16, 4.9), (bx - .02, 3.72)], .24, BRONZE)
        for j in range(8):
            u = j / 7
            geo.circle(o + (bx - .08 + .22 * np.sin(u * PI) , 5.74 - u * 1.9), .045, INCISE, z, 8)
    line([(-1.5, 5.62), (-.2, 5.5), (1.35, 5.58)], .2, RED)
    for j in range(13):
        geo.circle(o + (-1.34 + j * .21, 5.53 + .02 * np.sin(j)), .045, WHITE, z, 10)
    add([(-3.0, .36), (3.1, .36), (3.0, .64), (-2.9, .64)], WOOD2)
    line([(-2.95, .5), (3.05, .5)], .035)
    for wx in (-2.35, -.85, .95, 2.45):
        wheel(geo, o + (wx, .36), .40, z - .02, ang=.2 + wx)
    if door > 0:
        add([(-.55, 3.72), (.62, 3.72), (.62, 4.40), (-.55, 4.40)], BLACK)
        R = rot(door * 1.95)
        panel = np.array([(0, 0), (-1.17, 0), (-1.17, .13), (0, .13)]) @ R.T + (.62, 3.70)
        add(panel, WOOD)
        line([panel[2], panel[3]], .03, INCISE, False)
        fx.sprite((x, 4.0), 1.0, .6, GLOW, .45 * door, 0, z - .05)
    if burn > 0:
        for i, (fxp, fyp, w, h) in enumerate(((-1.9, 5.5, .55, 1.3), (.2, 5.7, .75, 1.7), (2.1, 6.1, .5, 1.5), (3.2, 8.7, .45, 1.1),
                                              (-3.2, 3.5, .35, .9), (1.6, 2.2, .3, .8), (-.5, .5, .8, 1.0))):
            flames(fx, x + fxp, fyp - .2, w * (.5 + .5 * burn), h * burn, t, 31 + i, z - .1, burn, 3)
        smoke(fx, x + .5, 8.0, t, 9, 8, 1.8, 5, z - .2, .6 * burn, 4)


# ---------------------------------------------------------------- the sea
def sea(geo, fx, cx, base, amp, wl, speed, z, t, mat=WATER, seed=0, half=22.0, claws=True, spray=False):
    def height(x):
        a = x * 2 * PI / wl + t * speed + seed
        return base + amp * (np.sin(a) + .38 * np.sin(a * 2.17 + 1.3 + t * .7) + .16 * np.sin(a * 4.9 - t * 1.9))
    xs = np.linspace(cx - half, cx + half, 260)
    ys = height(xs)
    top = np.stack([xs, ys], 1)
    geo.add(np.vstack([top, [(xs[-1], -14), (xs[0], -14)]]), mat, z)
    geo.stroke(top, .09, FOAM, z)
    for k, d in enumerate((.26, .60, 1.05, 1.65)):
        w = np.sin(xs * (2.6 + k * .5) + t * (1 + k * .3) + k) * .07
        geo.stroke(np.stack([xs + .1 * k, ys - d + w], 1), .055 - k * .007, WATER2 if mat == WATER else WATER, z)
        if k % 2 == 0:
            geo.stroke(np.stack([xs + .1 * k, ys - d - .08 + w * 1.4], 1), .02, FOAM, z)
    if claws:
        first = int(np.floor(((cx - half) * 2 * PI / wl + t * speed + seed) / (2 * PI)))
        for n in range(first, first + int(2 * half / wl) + 3):
            x = (n * 2 * PI + PI / 2 - .22 - t * speed - seed) * wl / (2 * PI)
            y = float(height(np.array(x)))
            s = amp * 1.35
            curl = np.array([(.55, -.30), (.10, .06), (-.28, .16), (-.58, .02), (-.64, -.24), (-.46, -.34), (-.36, -.18), (-.28, -.02), (0, -.12), (.30, -.34)]) * s + (x, y)
            geo.add(spline(curl, 5, True), FOAM, z)
            for j in range(6):
                q = np.array([-.62 - .05 * j + .17 * j * (j > 2), -.14 - .09 * j + .04 * j * j * .3]) * s + (x, y)
                hook = np.array([(.14, .09), (-.05, .06), (-.13, -.07), (-.07, -.13)]) * s * (.8 + .4 * h1(j, n)) + q
                geo.stroke(spline(hook, 5), [.075 * s, .012], FOAM, z)
                geo.circle(q + (-.19 * s, -.13 * s - .1 * s * ((t * 1.7 + h1(j, n + 3)) % 1)), .028 * s, FOAM, z, 8)
            if spray:
                fx.sprite((x - .6 * s, y + .1), .8 * s, .5 * s, SPRAY, .75, n % 13, z - .05)
    return height


def great_wave(geo, fx, x, base, s, t, z):
    """A curling wall of water with clawed foam, rearing to the left."""
    o = np.array([x, base])

    def P(p):
        return np.asarray(p, float) * s + o
    outer = [(7.5, -.6), (4.6, .35), (3.0, 1.6), (1.9, 3.4), (.65, 4.8), (-.9, 5.45), (-2.5, 5.25), (-3.55, 4.5), (-3.9, 3.55)]
    under = [(-3.9, 3.55), (-3.25, 4.0), (-2.2, 4.15), (-1.25, 3.7), (-.9, 2.75), (-1.25, 1.65), (-2.2, .75), (-3.8, .1), (-6.0, -.5)]
    so, su_ = spline(outer, 10), spline(under, 10)
    geo.add(P(np.vstack([so, su_[1:], [(-6.0, -4), (7.5, -4)]])), WATER, z)
    for k in range(1, 8):
        u = k / 8.5
        pts = spline([(6.8 - u * 5.4, -.7), (4.2 - u * 3.8, .2 + u * .1), (2.6 - u * 2.6, 1.45), (1.4 - u * 1.8, 3.1 - u * .25),
                      (.1 - u * 1.3, 4.42 - u * .45), (-1.2 - u * .75, 4.98 - u * .62), (-2.55 - u * .15, 4.8 - u * .55)], 8)
        geo.stroke(P(pts), np.linspace(.04, .20, len(pts) // 2).tolist() + np.linspace(.20, .02, len(pts) - len(pts) // 2).tolist(), WATER2 if k % 3 else FOAM, z)
    geo.stroke(P(so), .17 * s, FOAM, z)
    lip = spline([(1.0, 4.62), (-.3, 5.35), (-1.8, 5.45), (-3.1, 4.92), (-3.8, 4.1), (-3.9, 3.45)], 7)
    for i, q in enumerate(lip):
        d = lip[min(i + 1, len(lip) - 1)] - lip[max(i - 1, 0)]
        d /= np.linalg.norm(d) + 1e-9
        n = np.array([-d[1], d[0]])
        w = np.sin(t * 5 + i * .9) * .06
        L = .45 + .35 * h1(i, 8)
        geo.circle(P(q), (.17 + .1 * h1(i, 9)) * s, FOAM, z, 14)
        claw = [q, q + n * L * .62 + d * .14, q + n * L * .85 + d * (.42 + w), q + n * L * .55 + d * (.60 + w)]
        geo.stroke(P(spline(claw, 6)), [.22 * s, .13 * s, .015 * s], FOAM, z)
        if i % 2 == 0:
            for j in range(3):
                p = (t * 1.3 + h1(i, j)) % 1
                geo.circle(P(q + n * (L + .25 + p * .9) + d * (j * .22 + p * .5) - (0, p * p * .7)), .055 * s * (1 - p * .6), FOAM, z, 8)
    for i in range(5):
        c = lip[3 + i * 6]
        fx.sprite(P(c + (-.2, .35)), .95 * s, .75 * s, SPRAY, .7, i, z - .1)


def ship_transform(x, y, roll):
    R = rot(roll)

    def T(pts):
        return np.asarray(pts, float) @ R.T + (x, y)
    return T, R


def rotate_sk(sk, T, R):
    out = sk.copy()
    for i in range(len(sk)):
        A = R @ np.array([[sk[i, 0], sk[i, 1]], [sk[i, 2], sk[i, 3]]])
        t = T(sk[i, 4:6])
        out[i] = (A[0, 0], A[0, 1], A[1, 0], A[1, 1], t[0], t[1])
    return out


def ship(geo, fx, x, y, roll, t, z=0.0, crew=True, gone=(), hero=None):
    T, R = ship_transform(x, y, roll)

    def add(p, mat):
        geo.add(T(p), mat, z)

    def line(p, w, mat=INCISE, smooth=True):
        p = np.asarray(p, float)
        if smooth and len(p) > 2:
            p = spline(p, 8)
        geo.stroke(T(p), w, mat, z)
    add([(-.30, .9), (-.10, .9), (-.13, 5.6), (-.25, 5.6)], WOOD)
    b = .55 + .12 * np.sin(t * 2.7)
    sail = np.vstack([spline([(-1.95, 5.15), (-.2, 5.30), (1.75, 5.15)], 8), spline([(1.75, 5.15), (1.75 + b, 4.0), (1.55 + b * .3, 2.55)], 8),
                      spline([(1.55 + b * .3, 2.55), (-.1, 2.95), (-1.75 + b * .3, 2.50)], 8), spline([(-1.75 + b * .3, 2.50), (-1.9 + b, 3.9), (-1.95, 5.15)], 8)])
    add(sail, SAIL)
    for k in (-1.3, -.65, .65, 1.3):
        line([(k, 5.18), (k + b * .95, 3.95), (k * .92 + b * .25, 2.75 - .04 * abs(k))], .17, RED)
    c = np.array([-.1 + b * .8, 3.95])
    for k in range(12):
        a = k * PI / 6 + .1
        add([c + (np.cos(a - .13) * .30, np.sin(a - .13) * .34), c + (np.cos(a) * .62, np.sin(a) * .66), c + (np.cos(a + .13) * .30, np.sin(a + .13) * .34)], GOLD)
    geo.circle(T([c])[0], .34, GOLD, z, 24)
    geo.circle(T([c])[0], .22, RED, z, 20)
    line([(-2.05, 5.20), (1.85, 5.20)], .11, WOOD2, False)
    for a in ((-3.15, 2.55), (3.3, 1.3), (-1.8, 2.5), (1.6, 2.55)):
        line([(-.18, 5.55), a], .025, ROPE, False)
    add([(-.18, 5.62), (-1.15 - .1 * np.sin(t * 8), 5.52 + .08 * np.sin(t * 9)), (-.18, 5.36)], RED)
    if crew:
        for i in range(7):
            if i in gone:
                continue
            ph = t * 3.6 + i * .12
            pose = rig.blend(rig.P(lean=.35, afs=1.35, afe=.25, abs=1.25, abe=.35, lfh=1.35, lfk=1.4, lbh=1.2, lbk=1.3, wpn=0),
                             rig.P(lean=-.25, afs=.75, afe=1.25, abs=.65, abe=1.35, lfh=1.45, lfk=1.2, lbh=1.3, lbk=1.15, wpn=0), .5 + .5 * np.sin(ph))
            sx = -2.1 + i * .67
            sk = rig.skeleton(pose, sx, .42, 1, .82)
            rig.draw(geo, rig.template("greek" if i % 3 else "hero", "none", None), rotate_sk(sk, T, R), z)
    if hero is not None:
        pose, kind = hero
        sk = rotate_sk(rig.skeleton(pose, 2.45, 1.0, 1, 1.0), T, R)
        rig.cloak(geo, sk, t, .75, z)
        rig.draw(geo, rig.template("odysseus", "spear", "hoplon", 3), sk, z)
    hull = [(-3.05, 1.45), (-3.55, 2.05), (-3.60, 2.85), (-3.15, 3.15), (-2.85, 2.85), (-3.10, 2.62), (-3.20, 2.30), (-2.80, 1.55),
            (-1.4, 1.28), (.8, 1.28), (2.45, 1.30), (3.15, 1.75), (3.35, 1.35), (3.45, .90), (4.45, .55), (3.20, .38), (1.9, .02), (-1.6, .02), (-2.75, .45)]
    add(hull, WOOD)
    line([(-3.0, 1.25), (-1.2, 1.08), (1.4, 1.08), (3.2, 1.2)], .13, RED)
    line([(-2.95, 1.02), (-1.2, .86), (1.4, .86), (3.25, .98)], .055, GOLD)
    for k, yy in enumerate((.62, .38)):
        line([(-2.7 + k * .2, yy + .12), (-1.0, yy), (1.5, yy), (3.0 - k * .2, yy + .08)], .03)
    for j in range(16):
        geo.circle(T([(-2.4 + j * .31, 1.20)])[0], .035, GOLD, z, 8)
    geo.circle(T([(2.85, .98)])[0], .27, INCISE, z, 24)
    geo.circle(T([(2.85, .98)])[0], .23, WHITE, z, 24)
    geo.circle(T([(2.90, .98)])[0], .11, BLACK, z, 16)
    line([(2.45, 1.30), (2.88, 1.40), (3.30, 1.15)], .09, BLACK)
    line([(-3.45, 2.75), (-3.2, 2.95), (-2.98, 2.82)], .07, GOLD)
    for i in range(9):
        ph = t * 3.6 + i * .12
        px = -2.25 + i * .52
        end = (px - .15 + .55 * np.sin(ph), -.82 + .28 * max(np.cos(ph), 0))
        line([(px, .72), end], .06, WOOD2, False)
        d = np.array(end) - (px, .72)
        d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        add([np.array(end) - d * .05, end + d * .18 + n * .09, end + d * .44, end + d * .18 - n * .09], WOOD)
        geo.circle(T([(px, .72)])[0], .075, BLACK, z, 10)
    return T


def cliff(geo, x, z, seed=0, h=9.0):
    pts = [(x - 1.2, -6), (x - 1.6, .4), (x - .4, 1.7), (x - 1.1, 2.9), (x + .3, 3.7), (x - .35, 5.2), (x + .9, 6.0), (x + .6, h - 1), (x + 2.2, h), (x + 3.6, h - .6), (x + 5.2, h + 1.2), (x + 12, h + .5), (x + 12, -6)]
    geo.add(pts, ROCK, z)
    for i in range(16):
        y = -1 + i * .62
        x0 = x - .5 + 2.3 * h1(i, seed) + max(y - 4, 0) * .25
        geo.stroke(spline([(x0, y), (x0 + 1.1, y + .25 * (h1(i, seed + 1) - .3)), (x0 + 2.4, y - .2), (x0 + 3.5 + h1(i, 4), y + .1)], 6), [.02, .09, .015], INCISE, z)
    geo.ellipse((x + 1.7, 4.0), 1.15, 1.35, BLACK, z)


def beast_head(geo, p, ang, mouth, z, s=1.0, flip=1.0, order=0):
    R = rot(ang)

    def T(q):
        q = np.asarray(q, float) * s
        q = q * (1, flip)
        return q @ R.T + p
    for k in range(5):
        geo.add(T([(.05 - k * .09, .20 - k * .01), (-.30 - k * .12, .52 - k * .06), (-.14 - k * .1, .12 - k * .02)]), RED, z, order=order)
    low = rot(-mouth * .75)

    def L(q):
        return T(np.asarray(q, float) @ low.T)
    geo.add(L([(-.10, -.04), (.42, -.07), (.92, -.04), (.80, -.17), (.35, -.24), (-.08, -.22)]), SCALES, z, order=order)
    for k in range(4):
        x = .38 + k * .13
        geo.add(L([(x, -.065), (x + .04, .06), (x + .085, -.062)]), WHITE, z, order=order)
    if mouth > .15:
        geo.add(T([(.05, .0), (.55, -.04), (.30, -.18 * mouth - .06)]), BLOOD, z, order=order)
        geo.stroke(L(spline([(.15, -.10), (.55, -.05), (.80, -.14), (1.12, -.06)], 6)), [.06 * s, .012], RED, z, order=order)
    geo.add(T([(-.20, -.12), (-.18, .22), (.10, .33), (.34, .25), (.62, .20), (1.02, .17), (1.08, .02), (.90, -.01), (.40, .0), (.12, -.08)]), SCALES, z, order=order)
    for k in range(5):
        x = .36 + k * .13
        geo.add(T([(x, .012), (x + .048, -.13), (x + .095, .014)]), WHITE, z, order=order)
    geo.circle(T([(.22, .17)])[0], .085 * s, IRIS, z, 14, order=order)
    geo.stroke(T([(.22, .22), (.235, .115)]), .026 * s, BLACK, z, order=order)
    geo.stroke(T([(.07, .27), (.24, .275), (.40, .22)]), .045 * s, INCISE, z, order=order)
    geo.circle(T([(.95, .11)])[0], .027 * s, BLACK, z, 8, order=order)


def neck(geo, base, ctrl, head, t, k, z, mouth=.6, s=1.0, order=0):
    p = spline([base, ctrl, (ctrl + head) / 2 + (0, np.sin(t * 3 + k * 2) * .35), head], 14)
    p = p + np.stack([np.zeros(len(p)), np.sin(np.linspace(0, 7, len(p)) - t * 5 + k) * .12 * np.sin(np.linspace(0, PI, len(p)))], 1)
    w = np.linspace(.80, .30, len(p)) * s
    geo.stroke(p, w.tolist(), SCALES, z, order=order)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nr = np.stack([-d[:, 1], d[:, 0]], 1)
    sign = np.where(nr[:, 1:] >= 0, 1.0, -1.0)
    nr = nr * sign
    geo.stroke(p - nr * (w * .25)[:, None], (w * .30).tolist(), TUNIC, z, order=order)
    for i in range(2, len(p) - 2, 2):
        a = p[i] + nr[i] * w[i] * .46
        geo.add([a - d[i] * .14 * s, a + nr[i] * .28 * s - d[i] * .22 * s, a + d[i] * .12 * s], RED, z, order=order)
        geo.stroke([p[i] - nr[i] * w[i] * .45, p[i] + d[i] * .06 - nr[i] * w[i] * .1], .025, INCISE, z, order=order)
    dh = p[-1] - p[-4]
    ang = np.arctan2(dh[1], dh[0])
    beast_head(geo, p[-1], ang, mouth, z, s * 1.05, -1.0 if np.cos(ang) < 0 else 1.0, order)
    return p[-1], ang


# ---------------------------------------------------------------- Polyphemus
def cyclops(geo, x, t, z=1.0, s=1.0, lean=.08, head=0.0, af=(0.5, .6), ab=(.2, .5), eye=1.0, mouth=0.0, sit=0.0,
            club=True, club_ang=1.1, blind=0.0):
    face = -1.0
    hip = np.array([0.0, lerp(3.0, 1.35, sit)])
    ta = PI / 2 - lean
    RT = rot(ta)

    def W(p):
        p = np.asarray(p, float)
        return p * (face * s, s) + (x, 0)

    def D(a):
        return np.array([np.sin(a), -np.cos(a)])

    def limb(a, b, prof, mat, lines=True):
        d = b - a
        L = np.linalg.norm(d)
        ang = np.arctan2(d[1], d[0])
        pts = rig.limb(L, prof) @ rot(ang).T + a
        geo.add(W(pts), mat, z)
        if lines:
            ln = np.array([(L * .12, prof[0][1] * .35), (L * .38, prof[1][1] * .66), (L * .66, prof[1][1] * .28)]) @ rot(ang).T + a
            geo.stroke(W(spline(ln, 7)), .05 * s, INCISE, z)

    def arm(side, angs, offset, with_club):
        sh = hip + RT @ np.array(offset)
        el = sh + D(angs[0]) * 1.55
        hd = el + D(angs[0] + angs[1]) * 1.45
        limb(sh, el, [(0, .48, .45), (.4, .50, .40), (1, .28, .27)], GIANT)
        limb(el, hd, [(0, .30, .30), (.3, .38, .34), (1, .19, .19)], GIANT)
        geo.add(W(ellipse_pts(el + D(angs[0] + angs[1]) * 1.12, .24, .22, 0, 16)), HAIR, z) if False else None
        mid = el + D(angs[0] + angs[1]) * 1.05
        dd = D(angs[0] + angs[1])
        nn = np.array([-dd[1], dd[0]])
        geo.add(W([mid + nn * .25, mid + dd * .2 + nn * .23, mid + dd * .2 - nn * .23, mid - nn * .25]), HAIR, z)
        if with_club:
            cd = np.array([np.cos(club_ang), np.sin(club_ang)])
            cn = np.array([-cd[1], cd[0]])
            c0 = hd - cd * .7
            shape = [c0 + cn * .13, hd + cd * .9 + cn * .20, hd + cd * 2.2 + cn * .52, hd + cd * 3.15 + cn * .40, hd + cd * 3.3,
                     hd + cd * 3.1 - cn * .45, hd + cd * 2.15 - cn * .48, hd + cd * .85 - cn * .18, c0 - cn * .13]
            geo.add(W(shape), WOOD, z)
            for k in range(7):
                a = hd + cd * (1.2 + k * .29) + cn * ((h1(k, 2) - .5) * .6)
                geo.circle(W([a])[0], .11 * s, WOOD2, z, 12)
                geo.add(W([a + cn * .38, a + cn * .75 + cd * .16, a + cd * .24 + cn * .33]), WOOD2, z) if k % 2 == 0 else None
            geo.stroke(W([c0 + cd * .2, hd + cd * 2.9]), .045 * s, INCISE, z)
        geo.add(W(ellipse_pts(hd, .33, .29, 0, 20)), GIANT, z)
        for k in range(3):
            q = hd + np.array([.05, .13 - k * .13])
            geo.stroke(W([q, q + (.27, -.02)]), .035 * s, INCISE, z)
        return hd

    def leg(dx, hk, kk, mat):
        hj = hip + (dx, 0)
        h_, k_ = lerp(hk, 1.55, sit), lerp(kk, 2.0, sit)
        kn = hj + D(h_) * 1.55
        an = kn + D(h_ - k_) * 1.45
        limb(hj, kn, [(0, .60, .62), (.35, .60, .46), (1, .33, .30)], mat)
        limb(kn, an, [(0, .33, .32), (.28, .30, .50), (1, .18, .19)], mat)
        geo.add(W([an + (-.3, .1), an + (.2, .15), an + (.8, -.12), an + (.85, -.30), an + (-.32, -.30)]), mat, z)
        for k in range(3):
            geo.circle(W([an + (.58 + k * .12, -.27)])[0], .075 * s, WOOD2, z, 10)

    hand_b = arm("b", ab, (2.05, .35), False)
    leg(-.35, -.22, .15, GIANT)
    torso = [(0, -.62), (0, .62), (.7, .62), (1.5, .82), (2.25, .98), (2.75, .72), (2.9, .20), (2.9, -.55), (2.45, -1.0), (1.7, -.92), (.8, -.68)]
    tp = np.array([(u, -f) for u, f in torso]) @ RT.T + hip
    geo.add(W(spline(tp, 6, True)), GIANT, z)

    def Tb(u, f):
        return RT @ np.array([u, -f]) + hip
    for ln in ([(2.3, .9), (1.75, .62), (1.7, .15), (2.05, -.15)], [(1.3, .6), (1.15, .1), (1.28, -.35)], [(.75, .5), (.62, .12), (.75, -.28)], [(1.6, .22), (1.0, .18), (.35, .2)]):
        geo.stroke(W(spline([Tb(*q) for q in ln], 7)), .055 * s, INCISE, z)
    for k in range(26):
        u, f = 1.75 + h1(k, 61) * .75, .15 + h1(k, 62) * .55
        geo.stroke(W([Tb(u, f), Tb(u - .12, f + .05)]), .022 * s, HAIR, z)
    leg(.35, .30, .38, GIANT)
    fur = [Tb(.72, .78), Tb(.75, -.80), Tb(-.25, -.95)]
    for k in range(9):
        f = -.95 + k * .24
        fur += [Tb(-.55 - .55 * h1(k, 71), f + .08), Tb(-.25, f + .22)]
    fur += [Tb(-.15, .95)]
    geo.add(W(fur), WOOD2, z)
    geo.stroke(W([Tb(.68, .76), Tb(.7, -.78)]), .22 * s, ROPE, z)
    for k in range(14):
        f = -.65 + k * .1
        geo.stroke(W([Tb(.45 - .2 * h1(k, 5), f), Tb(-.1 - .3 * h1(k, 6), f + .06)]), .035 * s, INCISE, z)

    neck_top = hip + RT @ np.array([3.0, .06])
    RH = rot(-lean * .4 + head)

    def H(f, u):
        return RH @ np.array([f, u]) + neck_top

    def Hs(pts):
        return W([H(*q) for q in pts])
    mane = [(.1, 1.78), (-.5, 2.05), (-.55, 1.72), (-1.15, 1.7), (-.9, 1.35), (-1.45, 1.05), (-1.05, .85), (-1.5, .4), (-1.0, .35), (-1.25, -.2), (-.7, -.05), (-.7, -.5), (-.2, -.15), (-.2, .6), (-.1, 1.4)]
    geo.add(Hs(mane), HAIR, z)
    geo.add(Hs([(-.45, -.45), (.35, -.55), (.4, .1), (-.4, .2)]), GIANT, z)
    skull = spline(np.array([(-.62, .05), (-.86, .72), (-.68, 1.45), (-.05, 1.80), (.58, 1.63), (.90, 1.22), (.99, .90), (.86, .76), (1.10, .56), (1.22, .42), (.98, .30), (.86, .28), (.90, .08), (.66, -.22), (.10, -.24)]), 4, True)
    geo.add(Hs(skull), GIANT, z)
    geo.add(Hs([(-.30, .62), (-.62, 1.22), (-.35, .98), (-.02, .88), (-.10, .62)]), GIANT, z)
    geo.stroke(Hs(spline([(-.30, .70), (-.46, 1.02), (-.20, .86)], 6)), .05 * s, INCISE, z)
    if mouth > .05:
        mo = [(.38, .20), (.92, .24), (.84, .16 - mouth * .48), (.55, .08 - mouth * .52)]
        geo.add(Hs(mo), BLACK, z)
        geo.add(Hs([(.55, .09 - mouth * .45), (.80, .12 - mouth * .42), (.68, .16 - mouth * .30)]), BLOOD, z)
        for k in range(4):
            f = .46 + k * .12
            geo.add(Hs([(f, .22), (f + .05, .22 - .17 * min(mouth, 1)), (f + .1, .23)]), WHITE, z)
            geo.add(Hs([(f + .08, .115 - mouth * .52 + .02 * k), (f + .12, .11 - mouth * .36 + .02 * k), (f + .17, .13 - mouth * .50 + .02 * k)]), WHITE, z)
    else:
        geo.stroke(Hs(spline([(.40, .17), (.66, .22), (.90, .17)], 6)), .065 * s, INCISE, z)
    drop = mouth * .5
    beard = [(.30, .12 - drop), (.55, -.02 - drop), (.95, .02 - drop), (.86, -.42 - drop), (1.02, -.62 - drop), (.62, -.66 - drop), (.60, -1.15 - drop), (.28, -.78 - drop), (.05, -1.18 - drop), (-.10, -.70 - drop), (-.55, -.82 - drop), (-.42, -.35), (-.56, .05), (-.2, -.02), (.05, .30)]
    geo.add(Hs(beard), HAIR, z)
    for k in range(13):
        f = -.35 + k * .095
        geo.stroke(Hs(spline([(f, -.10 - drop * .5), (f + .09, -.38 - drop), (f + .01, -.68 - drop - .2 * h1(k, 9))], 6)), .026 * s, INCISE, z)
    geo.stroke(Hs(spline([(.28, .34), (.62, .30), (.94, .36)], 7)), [.04 * s, .20 * s, .03 * s], HAIR, z)
    geo.circle(Hs([(1.0, .40)])[0], .052 * s, BLACK, z, 10)
    c = np.array([.50, 1.02])
    geo.add(W([H(*q) for q in ellipse_pts(c, .46, .36, .06, 32)]), WOOD2, z)
    op = max(eye, 0.0) * (1 - blind)
    if op > .06:
        geo.add(W([H(*q) for q in ellipse_pts(c, .38, .27 * op, .06, 32)]), WHITE, z)
        geo.add(W([H(*q) for q in ellipse_pts(c + (.07, 0), .19, .19 * min(op * 1.15, 1), 0, 24)]), IRIS, z)
        geo.add(W([H(*q) for q in ellipse_pts(c + (.09, 0), .075, .12 * op, 0, 18)]), BLACK, z)
        geo.circle(Hs([c + (.02, .07 * op)])[0], .032 * s, WHITE, z, 10)
        for k in range(5):
            a = .6 + k * .5
            geo.stroke(Hs([c + (np.cos(a) * .22, np.sin(a) * .2 * op), c + (np.cos(a) * .36, np.sin(a) * .26 * op)]), .012 * s, BLOOD, z)
    geo.stroke(Hs(spline([c + (-.42, 0), c + (0, .30 * op + .015), c + (.42, .02)], 9)), .07 * s, INCISE, z)
    geo.stroke(Hs(spline([c + (-.42, 0), c + (0, -.29 * op - .015), c + (.42, .02)], 9)), .045 * s, INCISE, z)
    if blind > 0:
        geo.stroke(Hs([c + (-.3, .24), c + (.34, -.26)]), .09 * s * blind, BLOOD, z)
        geo.stroke(Hs(spline([c + (.05, -.1), c + (.12, -.45), c + (.06, -.85 * blind - .1)], 8)), [.09 * s, .03 * s], BLOOD, z)
    geo.stroke(Hs(spline([(.00, 1.40), (.45, 1.56), (1.00, 1.30)], 8)), [.06 * s, .22 * s, .05 * s], HAIR, z)
    for k, ln in enumerate(([(-.1, 1.62), (.35, 1.72)], [(-.55, 1.2), (-.75, .7)], [(-.35, 1.5), (-.62, 1.2)])):
        geo.stroke(Hs(ln), .035 * s, INCISE, z)
    hand_f = arm("f", af, (2.25, -.18), club)
    return dict(eye=W([H(*(c + (.1, 0)))])[0], hand=W([hand_f])[0], mouth=W([H(.9, .0)])[0])


def sheep(geo, x, y, s, z, t=0.0, face=1):
    o = np.array([x, y])
    for dx in (-.34, -.18, .16, .32):
        geo.stroke([o + (dx * s * face, .34 * s), o + ((dx + .02) * s * face, 0)], .065 * s, HAIR, z)
    base = geo.next_oid()
    for i in range(13):
        a = i / 13 * 2 * PI
        geo.circle(o + (np.cos(a) * .40 * s, .55 * s + np.sin(a) * .22 * s), .17 * s, WOOL, z, 14, oid=base + i + 1)
    geo.next_oid(16)
    geo.ellipse(o + (0, .55 * s), .42 * s, .26 * s, WOOL, z)
    for i in range(9):
        c = o + ((h1(i, 3) - .5) * .62 * s, (.56 + (h1(i, 4) - .5) * .32) * s)
        geo.stroke(ellipse_pts(c, .07 * s, .06 * s, 0, 10, i, i + 4.2), .018 * s, INCISE, z)
    h = o + (face * .55 * s, (.70 + .03 * np.sin(t * 2 + x)) * s)
    geo.ellipse(h, .20 * s, .13 * s, HAIR, z, ang=-.5 * face)
    geo.ellipse(h + (-.07 * s * face, .10 * s), .12 * s, .05 * s, HAIR, z, ang=.7 * face)
    geo.circle(h + (.05 * s * face, .03 * s), .027 * s, WHITE, z, 8)


# ---------------------------------------------------------------- Ithaca
def column(geo, x, h, w, z, mat=TUNIC):
    geo.rect(x - w * .72, -8, x + w * .72, .35, STONE, z)
    geo.add([(x - w / 2, .35), (x + w / 2, .35), (x + w * .40, h), (x - w * .40, h)], mat, z)
    for k in (-.26, -.09, .09, .26):
        geo.stroke([(x + k * w, .45), (x + k * w * .82, h - .1)], .03, INCISE, z)
    geo.add(spline([(x - w * .40, h), (x - w * .66, h + .16), (x - w * .72, h + .30), (x + w * .72, h + .30), (x + w * .66, h + .16), (x + w * .40, h)], 5), mat, z)
    geo.rect(x - w * .82, h + .30, x + w * .82, h + .52, mat, z)
    geo.stroke([(x - w * .5, h - .02), (x + w * .5, h - .02)], .1, RED, z)


def amphora(geo, x, y, s, z):
    pts = np.array([(-.10, 0), (.10, 0), (.13, .07), (.27, .30), (.30, .55), (.22, .72), (.10, .80), (.09, .93), (.15, .98), (-.15, .98), (-.09, .93), (-.10, .80), (-.22, .72), (-.30, .55), (-.27, .30), (-.13, .07)]) * s + (x, y)
    geo.add(pts, RED, z)
    geo.stroke([(x - .29 * s, y + .52 * s), (x + .29 * s, y + .52 * s)], .12 * s, BLACK, z)
    geo.stroke([(x - .26 * s, y + .68 * s), (x + .26 * s, y + .68 * s)], .04 * s, GOLD, z)
    for k in (-1, 1):
        geo.stroke(spline([(x + k * .10 * s, y + .92 * s), (x + k * .30 * s, y + .86 * s), (x + k * .25 * s, y + .68 * s)], 7), .05 * s, BLACK, z)


def brazier(geo, fx, x, h, t, z, seed=0, power=1.0):
    for k in (-.28, .28):
        geo.stroke([(x + k, 0), (x - k * .2, h)], .06, BRONZE, z)
    geo.add([(x - .34, h + .22), (x + .34, h + .22), (x + .2, h - .02), (x - .2, h - .02)], BRONZE, z)
    flames(fx, x, h + .16, .27, .48, t, seed, z - .02, power, 3)


def table(geo, x, z, w=1.7):
    geo.rect(x - w / 2, .60, x + w / 2, .72, WOOD, z)
    geo.stroke([(x - w / 2, .66), (x + w / 2, .66)], .02, INCISE, z)
    for k in (-.42, .42):
        geo.stroke(spline([(x + k * w, .6), (x + k * w * 1.12, .3), (x + k * w * 1.02, 0)], 6), .09, WOOD2, z)
    amphora(geo, x - w * .22, .72, .42, z)
    geo.ellipse((x + w * .2, .77), .20, .055, GOLD, z)
    for k in range(5):
        geo.circle((x + w * .2 - .12 + k * .06, .83 + .02 * (k % 2)), .045, RED if k % 2 else CLOTH, z, 10)


def axe_post(geo, x, y, z=0.0):
    """One of the twelve axes: an arrow passes clean through the ring."""
    geo.rect(x - .035, 0, x + .035, y - .17, WOOD, z + .02)
    geo.add([(x - .22, 0), (x + .22, 0), (x + .09, .17), (x - .09, .17)], BRONZE, z)
    a = np.linspace(PI / 2, 3 * PI / 2, 22)
    geo.stroke(np.stack([x + .095 * np.cos(a), y + .175 * np.sin(a)], 1), .048, BRONZE, z + .02, order=-1)
    a = np.linspace(-PI / 2, PI / 2, 22)
    geo.stroke(np.stack([x + .095 * np.cos(a), y + .175 * np.sin(a)], 1), .052, BRONZE, z - .02, order=2)
    geo.rect(x - .035, y + .16, x + .035, y + .62, WOOD, z)
    for s in (-1, 1):
        blade = [(x + s * .03, y + .34), (x + s * .17, y + .27), (x + s * .30, y + .16), (x + s * .36, y + .36), (x + s * .36, y + .50), (x + s * .30, y + .70), (x + s * .17, y + .57), (x + s * .03, y + .52)]
        geo.add(spline(blade, 4, True), BLADE, z)
        geo.stroke(spline([(x + s * .27, y + .22), (x + s * .315, y + .43), (x + s * .27, y + .64)], 8), .022, INCISE, z)
    geo.circle((x, y + .43), .045, GOLD, z, 10)
    geo.circle((x, y + .66), .05, GOLD, z, 10)


def bow(geo, grip, pull, face=1, z=0.0, nocked=True, flex=0.0, order=1):
    gx, gy = grip
    pts = np.array([(-.17 - flex * .13, .66 - flex * .05), (-.03 - flex * .07, .58), (.075, .34), (-.005, .08), (.01, 0), (-.005, -.08), (.075, -.34), (-.03 - flex * .07, -.58), (-.17 - flex * .13, -.66 + flex * .05)])
    pts = pts * (face, 1) + (gx, gy)
    c = spline(pts, 8)
    n = len(c)
    geo.stroke(c, (.02 + .055 * np.sin(np.linspace(0, PI, n))).tolist(), WOOD2, z, order=order)
    geo.stroke(c[n // 2 - 4:n // 2 + 5], .085, GOLD, z, order=order)
    for p in (c[5], c[-6], c[16], c[-17]):
        geo.circle(p, .028, GOLD, z, 8, order=order)
    geo.stroke([pts[0], pull, pts[-1]], .013, WHITE, z, order=order)
    if nocked:
        d = np.array([gx - pull[0], gy - pull[1]])
        d /= np.linalg.norm(d) + 1e-9
        arrow(geo, np.asarray(pull) + d * 1.12, np.arctan2(d[1], d[0]), 1.12, z, order=order)
