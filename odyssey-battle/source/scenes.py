"""The film: one function of time that returns what to draw."""
import numpy as np
from core import *  # noqa: F401,F403
import rig
from rig import P, GUARD, THRUST, SWUP, SWDN, BLOCK, CHEER, WIND, HURL, HIT, DEAD, STAND, KNEEL, SIT, SIT_DRINK, blend, seq, run, march
import props
from gfx import Frame

DUR = 86.0
ASPECT = 16 / 9
AXIS_X0, AXIS_GAP, ARROW_Y = -0.55, 1.45, 1.44
AXIS_T = [66.85 + i * 0.42 for i in range(12)]
AXIS_STYLES = (0, 1, 3, 4, 5, 12, 11, 13, 14, 10, 8, 6)
(BF, RF, CINE, UKIYO, ENGRAVE, NEON, NOIR, MOSAIC, MARBLE, GILT, WATERC, BLUEP, PIXEL, POP, GLASS) = range(15)


def uv_of(cam, p):
    cx, cy, h, _ = cam
    return (0.5 + (p[0] - cx) / (h * ASPECT), 0.5 + (p[1] - cy) / h)


def camera(t, ks, shakes=()):
    cx, cy, h, r = keys(t, [(k[0], k[1:] if len(k) == 5 else (*k[1:], 0.0)) for k in ks])
    for t0, amp in shakes:
        a = t - t0
        if 0 <= a < .6:
            d = amp * np.exp(-a * 7) * h / 5
            cx += d * np.sin(a * 91)
            cy += d * np.sin(a * 73 + 1.4)
            r += d * .03 * np.sin(a * 57)
    return (float(cx), float(cy), float(h), float(r))


def man(g, kind, pose, x, face=1, z=0.0, weapon="spear", shield=None, emblem=0, ground=0.0, scale=1.0, cape=None, crest=RED, t=0.0, seed=0.0, gown=None):
    if shield == "auto":
        shield = "pelta" if kind == "trojan" else "hoplon"
    sk = rig.skeleton(pose, x, ground, face, scale)
    if cape is not None:
        rig.cloak(g, sk, t, cape, z, seed=seed, mat=RED if kind != "trojan" else CLOTH)
    rig.draw(g, rig.template(kind, weapon, shield, emblem, crest), sk, z)
    if gown is not None:
        rig.robe(g, sk, z, gown)
        for b in ("uarm_f",):
            v = rig.xf(sk, b, (0, 0)), rig.xf(sk, "farm_f", (0, 0)), rig.xf(sk, "hand_f", (0, 0))
            g.stroke([v[0], v[1], v[2]], [.12, .085, .05], SKINF if kind == "woman" else SKIN, z)
            g.stroke([v[0], v[0] * .45 + v[1] * .55], [.15, .12], gown, z)
    return sk


def falling(age, base=GUARD):
    """Struck, thrown back, and down."""
    pose = seq(age, [(0, base), (.12, HIT), (.30, HIT), (.85, DEAD)])
    back = .75 * ease(0, .8, age)
    lift = .28 * np.sin(PI * lin(.08, .6, age))
    pose = pose.copy()
    pose[rig.K["lift"]] += lift
    return pose, back


A_KEYS = [(0, GUARD), (.17, WIND), (.30, THRUST), (.43, GUARD), (.60, BLOCK), (.78, GUARD), (1, GUARD)]
B_KEYS = [(0, GUARD), (.22, GUARD), (.30, BLOCK), (.45, SWUP), (.58, SWUP), (.65, SWDN), (.82, GUARD), (1, GUARD)]


def duel(g, fx, t, t0, x, z, ph, die=None, who=1, seed=0, spark=True):
    """A greek (left) and a trojan (right) trading blows around x."""
    c = ((t - t0) / 2.1 + ph) % 1.0
    sway = .22 * np.sin(t * 1.7 + seed)
    for side in (0, 1):
        face = 1 if side == 0 else -1
        kind = "greek" if side == 0 else "trojan"
        weapon = ("spear" if seed % 3 else "sword") if side == 0 else ("sword" if seed % 2 else "spear")
        px = x - face * .86 + sway + .18 * np.sin(c * 2 * PI) * face
        dead = die is not None and who == side and t >= die
        winner = die is not None and who != side and t >= die
        if dead:
            pose, back = falling(t - die, BLOCK)
            px -= face * back
        elif winner:
            a = t - die
            pose = seq(a, [(0, THRUST), (.35, THRUST), (.7, CHEER), (1.4, CHEER), (1.8, GUARD)])
            if a > 1.8:
                pose = run(a * 8 + seed)
                px += face * (a - 1.8) * 2.4
        else:
            pose = seq(c, A_KEYS if side == 0 else B_KEYS)
            pose = pose + np.eye(len(pose))[rig.K["lean"]] * .05 * np.sin(t * 5 + seed + side)
        man(g, kind, pose, px, face, z + side * .02, weapon, "auto", (seed * 3 + side) % 6, t=t, seed=seed,
            cape=.35 if (seed % 4 == 1 and side == 0) else None)
        if dead:
            props.dust(fx, px - face * .3, .05, t - die - .65, seed, z - .1)
    if spark and (die is None or t < die):
        n = int((t - t0) / 2.1 + ph)
        for cc, off in ((.30, .45), (.65, -.45)):
            ts = t0 + (n + cc - ph) * 2.1
            props.sparks(fx, (x + off + sway, 1.35 if cc < .5 else 1.55), t - ts, seed * 5 + n, z - .2, 20, 3.8, 1.7)
    if die is not None:
        props.sparks(fx, (x + (.7 if who == 1 else -.7), 1.3), t - die, seed + 77, z - .2, 36, 5.5)


# ================================================================ TROY
def troy_ground(g, x0, x1):
    for z, shade in ((9.6, 0), (6.2, 1), (3.1, 2), (0.0, 3)):
        g.rect(x0, -14, x1, .02, GROUND, z, order=-9)
        g.stroke([(x0, 0), (x1, 0)], .05, INCISE, z, order=-8)
    for i in range(170):
        x = lerp(x0, x1, h1(i, 40))
        y = -.12 - 1.3 * h1(i, 41) ** 1.5
        g.ellipse((x, y), .05 + .16 * h1(i, 42), .03 + .05 * h1(i, 43), ROCK, -.01, ang=h1(i, 44) - .5, n=9, order=-5)
    for i in range(22):
        x = lerp(x0, x1, h1(i, 50))
        g.stroke([(x, .02), (x + .75, .10 + .2 * h1(i, 51))], .045, WOOD, -.02, order=-4)
        g.add([(x + .75, .06), (x + .92, .16 + .22 * h1(i, 51)), (x + .70, .17 + .2 * h1(i, 51))], BLADE, -.02)


# the melee: (x, depth, phase, time one of them falls, which side falls)
ARRIVE = [(7.1, 1.3, 0, None, 1), (16.3, 2.6, .4, 21.3, 1), (17.9, .8, .7, 27.4, 1), (6.6, 4.5, .2, 24.6, 0),
          (20.6, 1.8, .55, 23.9, 1), (3.9, 5.6, .85, None, 1), (14.4, 6.6, .3, 29.4, 0), (22.0, 4.4, .1, None, 1),
          (9.2, 7.8, .6, 22.2, 1), (18.4, 6.4, .9, None, 1), (24.2, 1.2, .35, 27.9, 1), (1.0, 5.8, .15, None, 1),
          (11.8, 8.0, .5, None, 1), (26.0, 5.2, .75, None, 1), (-3.5, 7.0, .45, 28.1, 1)]


def troy(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    burn = .22 * ease(13.5, 17.5, t) + .18 * ease(18, 22, t) + .60 * ease(22.9, 25.0, t)
    shakes = [(18.40, .22), (20.85, .07), (24.1, .10), (26.45, .09), (28.95, .22), (29.9, .20), (30.9, .06)]
    cam = camera(t, [
        (0, .80, 4.85, 12.9), (6.5, .80, 4.85, 12.9), (7.9, .55, 4.35, 8.6), (9.2, .35, 3.40, 5.4), (11.0, .90, 2.35, 5.3),
        (12.8, 2.45, 1.62, 4.1), (14.6, 3.90, 1.42, 3.35, -.03), (16.0, 6.10, 1.95, 6.1), (17.7, 9.15, 1.50, 4.6),
        (18.4, 10.05, 1.33, 3.35, .05), (19.7, 10.8, 1.75, 5.8), (21.9, 12.5, 1.80, 5.1, -.02), (23.2, 11.0, 2.45, 7.3),
        (25.3, 5.60, 3.65, 11.6), (27.3, 10.2, 3.5, 9.8), (28.9, 14.0, 4.25, 10.9, .05), (29.7, 14.2, 3.7, 9.8, .03), (30.6, 12.8, 1.80, 5.0),
        (31.8, 13.5, 1.55, 3.7, -.05), (34.0, 13.75, 1.60, 3.25, -.06)], shakes)
    f.cam = cam
    f.light = (.85, .35) if t < 29 else (-.8, .45)
    f.sun = (float(np.clip(.78 - (cam[0] - 6) * .012, .55, .92)), None)
    f.glow = .25 + .85 * burn
    f.bloom = .05 if t < 22.8 else .12

    # sky furniture and the city
    props.moon(g, fx, -7.5, 12.6, 1.25)
    props.ridge(g, 27, 2.2, 3.4, FAR, 3)
    props.temple(g, 14.5, 7.5, 7.4, 17)
    props.temple(g, -17, 5.0, 6.2, 19)
    props.houses(g, fx, -34, 5, 13.2, t, ease(13.8, 17, t) * (.5 + .5 * burn), 2, lift=3.0)
    props.houses(g, fx, 22, 52, 13.2, t, ease(13.2, 16, t) * (.5 + .5 * burn), 9, lift=3.0)
    props.wall(g, -48, -8.6, 4.9, 9.2, 1)
    props.wall(g, -4.9, 64, 4.9, 9.2, 2)
    g.rect(-8.6, -2, -4.9, 4.2, BLACK, 9.4)
    g.add([(-8.6, 0), (-7.5, .1), (-7.25, 3.5), (-8.6, 4.2)], WOOD, 9.1)
    g.add([(-4.9, 0), (-6.1, .25), (-6.5, 3.1), (-4.9, 4.2)], WOOD, 9.1)
    for yy in (.7, 1.8, 2.9):
        g.stroke([(-8.55, yy), (-7.35, yy - .1)], .14, BRONZE, 9.05)
        g.stroke([(-6.3, yy - .1), (-4.95, yy)], .14, BRONZE, 9.05)
    props.tower(g, fx, -16.5, 8.2, 3.0, 8.6, t, burn * ease(15, 19, t), 0, 3)
    tilt = -.62 * ease(28.55, 29.95, t) ** 1.6
    props.tower(g, fx, 16.4, 8.6, 3.1, 8.5, t, burn * ease(14.5, 17.5, t), tilt, 11)
    props.tower(g, fx, 29.0, 7.6, 2.8, 8.7, t, burn, 0, 23)
    for k, tt in enumerate((28.9, 29.35, 29.9, 30.2)):
        props.dust(fx, 17.0 + k * 1.1, 1.0 + .4 * k, t - tt, 90 + k, 7.5, 3.4)
    for k in range(9):
        a = t - 28.8 - k * .06
        if 0 < a < 1.6:
            x, y = 17.2 + k * .33 + a * (h1(k, 1) * 3 - .5), 8.2 - k * .3 + a * (2.5 * h1(k, 2)) - 5.2 * a * a
            g.add(ellipse_pts((x, max(y, .1)), .22 + .2 * h1(k, 3), .18, a * 4, 6), STONE, 6.4)
    troy_ground(g, -48, 64)
    # torches along the wall
    for i, x in enumerate((-11.5, -2.6, 3.6, 9.8, 21.5, 25.0)):
        g.stroke([(x, 2.5), (x + .06, 3.15)], .09, WOOD2, 8.9)
        props.flames(fx, x + .07, 3.1, .16, .34, t, 60 + i, 8.8, .95, 2)

    door = ease(8.25, 9.15, t)
    props.horse(g, fx, 0.0, t, 1.6, door, ease(23.2, 25.0, t))

    # the revellers who dragged it in, wandering off to sleep
    if t < 9.0:
        for i in range(7):
            x0 = (-6.2, -4.4, -2.9, 3.6, 5.2, 6.7, 2.4)[i]
            leave = max(t - 6.4, 0)
            face = 1 if x0 < 0 else -1
            if leave > 0:
                face = -face
            x = x0 + face * leave * 3.3 * (leave > 0)
            ph = t * 4.6 + i * 1.9
            pose = run(ph * 1.7, amp=.75) if leave > 0 else blend(CHEER, STAND, .5 + .5 * np.sin(ph))
            if leave == 0:
                pose = pose.copy()
                pose[rig.K["lift"]] += .16 * abs(np.sin(ph))
                pose[rig.K["lfh"]] += .35 * max(np.sin(ph), 0)
                pose[rig.K["lfk"]] += .6 * max(np.sin(ph), 0)
            kind = "woman" if i in (1, 5) else "trojan"
            man(g, kind, pose, x, face, .6 + (i % 3) * .35, "cup" if i % 2 else "none", None, t=t, gown=(RED if i == 1 else TUNIC) if kind == "woman" else None)

    # rope and the men in the horse
    if t > 8.9:
        end = max(0.02, 3.75 - (t - 8.9) * 9)
        g.stroke(spline([(.05, 3.75), (.09 + .04 * np.sin(t * 5), (3.75 + end) / 2), (.05, end)], 8), .06, ROPE, .25)
    crew = [("greek", 9.25, 1.35, 0), ("greek", 9.85, 2.15, 4), ("odysseus", 10.55, 3.85, 3), ("greek", 11.30, -1.2, 5),
            ("greek", 11.85, .55, 2), ("greek", 12.40, -2.2, 1), ("greek", 12.95, -3.1, 0)]
    for i, (kind, ts, xf, em) in enumerate(crew):
        if t < ts:
            continue
        a = t - ts
        drop = 1.45
        if a < drop:
            u = a / drop
            man(g, kind, rig.climb(a * 11), .02 - .03, 1, .15 - i * .005, "none", "auto", em, ground=lerp(2.25, 0, u ** 1.25), t=t)
            continue
        land = a - drop
        props.dust(fx, .1, .03, land, 20 + i, -.2, .8)
        gox = lerp(.05, xf, ease(.30, 1.25, land))
        if kind == "odysseus" and t >= 15.0:
            continue
        if t >= 15.0 + i * .11:
            c = t - 15.0 - i * .11
            tx = xf + c * 3.4 - max(c - 2.4, 0) * 2.9
            pose = run(c * 10.5 + i)
            stop = (8.5, 6.7, 8.0, 5.4, 4.2, 6.1, 3.0)[i]
            if tx > stop:
                tx = stop + .12 * np.sin(t * 2 + i)
                pose = seq(((t * .55 + i * .27) % 1), A_KEYS)
            man(g, kind, pose, tx, 1, (0.0, .9, 2.2, 3.0, 1.5, 4.2, 5.0)[i], "spear", "auto", em, t=t, cape=.7 if i == 3 else None)
        else:
            face = 1 if xf >= .05 or land > 1.25 else -1
            pose = seq(land, [(0, KNEEL), (.22, KNEEL), (.45, STAND)])
            if .35 < land < 1.25:
                pose = run(land * 11)
            if land >= 1.25:
                pose = seq(land, [(1.25, STAND), (1.7, GUARD)])
            man(g, kind, pose, gox, face, -.01 * i, "spear", "auto", em, t=t)

    # Odysseus
    ts = 10.55 + 1.45
    if t >= ts:
        a = t - ts
        cape, face, z = .12, 1, -.12
        if t < 15.0:
            x = lerp(.05, 3.85, ease(.3, 1.35, a))
            pose = seq(a, [(0, KNEEL), (.25, KNEEL), (.45, STAND)])
            if .35 < a < 1.35:
                pose, cape = run(a * 10.5), .6
            if a >= 1.35:
                pose = seq(t, [(13.35, STAND), (13.9, STAND), (14.35, CHEER), (14.75, CHEER), (15.0, GUARD)])
                cape = .18 + .1 * np.sin(t * 2)
        elif t < 17.8:
            x = lerp(3.85, 9.25, lin(15.0, 17.8, t))
            pose, cape = run((t - 15) * 10.8), .95
        elif t < 19.4:
            x = keys(t, [(17.8, 9.25), (18.25, 9.1), (18.42, 9.62), (19.0, 9.75), (19.4, 10.2)])
            pose = seq(t, [(17.8, run(30.2)), (18.12, WIND), (18.25, WIND), (18.40, THRUST), (18.95, THRUST), (19.4, GUARD)])
            cape = .75
        elif t < 22.4:
            x = keys(t, [(19.4, 10.2), (20.4, 11.25), (20.88, 11.7), (22.4, 11.9)])
            pose = seq(t, [(19.4, GUARD), (19.9, BLOCK), (20.3, BLOCK), (20.65, SWUP), (20.87, SWDN), (21.4, SWDN), (21.7, GUARD), (22.4, GUARD)])
            cape = .45
        elif t < 27.6:
            x = keys(t, [(22.4, 11.9), (23.8, 12.0), (24.1, 12.35), (25.6, 11.8), (26.45, 12.5), (27.6, 12.7)])
            c = ((t - 22.4) / 1.55) % 1
            pose = seq(c, [(0, GUARD), (.3, SWUP), (.46, SWDN), (.62, GUARD), (.8, BLOCK), (1, GUARD)])
            if 26.0 < t < 27.0:
                pose = seq(t, [(26.0, GUARD), (26.25, WIND), (26.45, THRUST), (26.85, THRUST), (27.0, GUARD)])
            cape = .55
        else:
            x = keys(t, [(27.6, 12.7), (29.2, 13.5), (30.6, 13.85), (34, 13.9)])
            pose = seq(t, [(27.6, GUARD), (28.2, run(1.0)), (28.7, run(4.1)), (29.15, SWDN), (29.9, BLOCK), (30.5, STAND), (31.0, STAND), (31.55, CHEER), (34, CHEER)])
            cape = .55 + .35 * ease(30, 31.5, t)
        wpn = "sword" if 19.4 <= t < 26.0 or 28.9 <= t < 30.4 else "spear"
        man(g, "odysseus", pose, float(x), face, z, wpn, "hoplon", 3, t=t, cape=cape)

    # the garrison charges in
    if 14.8 <= t:
        # their captain takes the first blow
        if t < 18.4:
            x = keys(t, [(14.8, 24.0), (17.7, 11.4), (18.1, 10.95)])
            pose = run((t - 14.8) * 10) if t < 17.7 else seq(t, [(17.7, run(29.0)), (18.15, BLOCK)])
        else:
            pose, back = falling(t - 18.4, BLOCK)
            x = 10.95 + back * 2.1
        man(g, "trojan", pose, float(x), -1, -.06, "sword", "pelta", 1, t=t)
        props.sparks(fx, (10.42, 1.28), t - 18.4, 5, -.4, 70, 8.0, 2.6)
        props.dust(fx, 12.9, .05, t - 19.15, 31, -.3, 1.4)
        props.sparks(fx, (12.45, 1.5), t - 20.87, 15, -.4, 50, 6.0)
        props.sparks(fx, (13.2, 1.35), t - 26.45, 25, -.4, 50, 6.0)
        if 19.5 <= t:
            pose, x = (GUARD, 13.0) if t < 20.87 else falling(t - 20.87, SWUP)
            if t < 20.87:
                x = keys(t, [(19.5, 17.0), (20.35, 12.95)])
                pose = run(t * 10) if t < 20.35 else seq(t, [(20.35, SWUP), (20.65, SWDN), (20.87, BLOCK)])
            else:
                x = 12.95 + x * 1.4
            man(g, "trojan", pose, float(x), -1, -.08, "sword", "pelta", 3, t=t)
        if 24.4 <= t:
            if t < 26.45:
                x = keys(t, [(24.4, 18.5), (25.7, 13.7)])
                pose = run(t * 10) if t < 25.7 else seq(t, [(25.7, GUARD), (26.0, SWUP), (26.45, BLOCK)])
            else:
                pose, back = falling(t - 26.45, BLOCK)
                x = 13.7 + back * 1.6
            man(g, "trojan", pose, float(x), -1, -.09, "spear", "pelta", 2, t=t)
    for i, (x, z, ph, die, who) in enumerate(ARRIVE):
        start = 16.9 + (i % 5) * .22
        if t < start:
            continue
        if t < 18.3 + (i % 4) * .15:
            end = 18.3 + (i % 4) * .15
            u = lin(start, end, t)
            man(g, "greek", run(t * 10 + i), lerp(x - 5.5, x - .86, u), 1, z, "spear", "hoplon", i % 6, t=t)
            man(g, "trojan", run(t * 10 + i * 2), lerp(x + 7.5, x + .86, u), -1, z + .02, "sword" if i % 2 else "spear", "pelta", i % 6, t=t)
        else:
            duel(g, fx, t, 18.3, x, z, ph, die, who, i, spark=z < 5)
    # reinforcements keep pouring from the left once the city is alight
    if t > 20.5:
        for i in range(9):
            a = t - 20.5 - i * .95
            if a < 0:
                continue
            x = -13 + a * (3.1 + h1(i, 6))
            z = (4.0, 7.2, 2.8, 8.0, 5.7)[i % 5]
            if x < 30:
                man(g, "greek", run(a * 10 + i), x, 1, z, "spear" if i % 3 else "sword", "hoplon", i % 6, t=t, cape=.8 if i % 3 == 0 else None)
    # giants of the foreground sweep past the lens
    for t0, x0, v, kind in ((16.35, 3.0, 7.5, "greek"), (22.0, 19.0, -8.5, "trojan"), (25.9, -1.0, 11.0, "greek"), (30.0, 18.5, -7.0, "greek")):
        a = t - t0
        if 0 < a < 1.7:
            man(g, kind, run(a * 9), x0 + v * a, 1 if v > 0 else -1, -7.5, "spear", "auto", 2, ground=-.6, t=t, cape=1.0)

    props.volley(g, t, 16.3, 24, 1, 2.0, 6.5, 24, 3, 3.2)
    props.volley(g, t, 22.3, -9, 17, 2.5, 7.5, 34, 13, 2.8)
    props.volley(g, t, 24.9, 27, 2, 3.0, 8.0, 42, 23, 2.6)
    # fire, smoke and ash
    if burn > .45:
        for i, (x, z, w) in enumerate(((-9.0, 7.8, .7), (-1.5, 8.2, .9), (7.5, 8.0, .6), (12.5, 8.4, 1.0), (20.5, 7.6, 1.1), (24.0, 8.3, .8), (33.0, 6.5, 1.2),
                                       (4.2, 5.8, .35), (19.0, 3.0, .35), (-5.5, 2.4, .45))):
            k = ease(.45, 1.0, burn)
            props.flames(fx, x, .0, w * k, (1.1 + 1.6 * h1(i, 77)) * w * k * 1.3, t, 100 + i, z, 1.1 * k, 4)
            if i % 2 == 0:
                props.smoke(fx, x, 2.0, t, 6, 10, 2.1, 40 + i, z + .3, .5 * k, 3)
        props.flames(fx, 22.0, -1.2, 1.1, 2.1, t, 301, -4.5, .95, 4)
        props.flames(fx, .8, -1.5, 1.0, 1.7, t, 302, -4.8, .85, 3)
    props.embers(fx, -14, 34, -.3, 11, t, int(40 + 330 * burn), 7, -.5, 1.2 * (.3 + burn))
    props.embers(fx, cam[0] - 7, cam[0] + 7, -2.0, 8, t * 1.3, int(70 * burn), 19, -6.0, 1.0, .045)
    return f


# ================================================================ THE SEA
def ship_x(t):
    return float(keys(t, [(32.0, -2.0), (37.0, 2.6), (40.0, 5.2), (42.0, 7.1), (44.6, 7.9), (47.0, 10.8), (49.0, 13.6)]))


def sea_scene(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    sx = ship_x(t)
    off = keys(t, [(32.0, (.6, 2.55, 8.6, 0)), (34.2, (.5, 2.35, 7.4, .0)), (36.0, (.9, 2.05, 6.0, -.04)), (37.6, (3.2, 3.0, 10.2, .03)),
                   (39.4, (2.2, 2.7, 8.6, -.07)), (40.7, (3.0, 3.2, 9.6, 0)), (42.2, (3.4, 2.9, 7.4, .03)), (43.6, (3.3, 2.5, 5.4, -.03)),
                   (44.6, (3.1, 2.3, 5.6, .04)), (45.7, (-1.3, 1.5, 9.4, -.10)), (46.6, (-1.6, 1.9, 8.0, .07)), (47.4, (-4.6, .65, 6.2, -.12)), (48.8, (-5.9, -.25, 3.9, -.34))])
    shk = [(36.4, .09), (39.15, .22), (41.9, .07), (42.6, .09), (43.9, .16)]
    cam = camera(t, [(0, sx + off[0], off[1], off[2], off[3]), (99, sx + off[0], off[1], off[2], off[3])], shk)
    cam = (sx + float(off[0]) + cam[0] - (sx + float(off[0])), cam[1], cam[2], cam[3])
    f.cam = cam
    storm = ease(34.8, 37.0, t)
    f.rain = storm
    f.light = (.6, .6)
    f.sun = (.30, 0.5 + (1.35 - cam[1]) * (20 / 42) / cam[2])
    f.bloom = .05
    cx = cam[0]
    # sun disc, island, clouds
    g.circle((cx * 1.0 - 6.0 - (t - 33) * .12, 9.6), 2.5, RED, 31, 56)
    ix = 22 - (cx - 5) * .0 + 4
    g.add([(ix - 13, .6), (ix - 4.6, 5.4), (ix - 1.5, 7.9), (ix - .5, 7.5), (ix + .7, 8.0), (ix + 3.8, 5.3), (ix + 12, .6)], FAR, 27)
    g.add([(ix - 3.3, 6.45), (ix - 1.5, 7.9), (ix - .5, 7.5), (ix + .7, 8.0), (ix + 2.6, 6.3), (ix + 1.6, 6.7), (ix + .9, 5.8), (ix, 6.8), (ix - 1.0, 5.6), (ix - 1.8, 6.7)], WHITE, 26.9)
    for k, bt in enumerate((36.38, 39.62, 41.15, 44.55)):
        a = t - bt
        if 0 < a < .28 and (a < .09 or a > .15):
            bx = cx + (-9, 8, -3, 11)[k]
            pts = [(bx, 18)]
            for j in range(1, 11):
                pts.append((bx + (h1(j, k) - .5) * 2.6 + j * .12, 18 - j * 1.65))
            g.stroke(pts, np.linspace(.45, .06, len(pts)).tolist(), WHITE, 24)
            g.stroke([pts[4], (pts[4][0] + 2.0, pts[4][1] - 1.5), (pts[4][0] + 2.4, pts[4][1] - 3.6)], [.2, .1, .02], WHITE, 24)
        if 0 < a < .3:
            f.flash = .55 * (1 - a / .3)
    amp = 1.0 + .75 * storm
    props.sea(g, fx, cx, .95, .22 * amp, 6.0, 1.1, 19, t, WATER2, 4, 44, claws=False)
    props.sea(g, fx, cx, .45, .34 * amp, 8.5, 1.5, 10, t, WATER, 2, 30)
    if t > 38.9:
        pass
    props.sea(g, fx, cx, .20, .26 * amp, 6.6, 2.0, 4.6, t, WATER2, 5, 24)
    # the great wave rears up behind the ship
    wa = t - 37.05
    if 0 < wa < 4.4:
        wx = sx + keys(t, [(37.05, 13.5), (39.1, 5.4), (40.2, 1.0), (41.5, -9.0)])
        wy = keys(t, [(37.05, -4.8), (38.3, -.55), (39.3, -.1), (40.4, -1.4), (41.45, -6.0)])
        s = keys(t, [(37.05, .95), (38.9, 1.48), (39.6, 1.55), (41.4, 1.2)])
        props.great_wave(g, fx, float(wx), float(wy), float(s), t, 3.4)
        props.dust(fx, sx - 1.5, 1.2, t - 39.15, 55, -.5, 2.0)
    # Scylla on her cliff
    cliff_x = 17.2
    if t > 38.6:
        props.cliff(g, cliff_x, 1.9, 3, 9.6)
    sy_layer = lambda x: float(0.0 + .24 * amp * (np.sin(x * 2 * PI / 6.5 + t * 2.3) + .38 * np.sin(x * 2 * PI / 3.0 + t * 3.0 + 1.3)))
    y = sy_layer(sx) * .85 - .18
    roll = np.arctan((sy_layer(sx + 1.6) - sy_layer(sx - 1.6)) / 3.2) * .8
    roll += .30 * np.exp(-((t - 39.2) / .5) ** 2) - .12 * np.exp(-((t - 42.7) / .3) ** 2)
    roll += -.20 * ease(45.0, 45.9, t) * (1 - ease(46.6, 47.4, t))
    y += 1.0 * np.exp(-((t - 39.25) / .55) ** 2)
    gone = (1, 4) if t >= 43.0 else ((4,) if t >= 42.55 else ())
    hero_pose = seq(t, [(33, STAND), (35.8, STAND), (36.3, CHEER), (37.1, STAND), (38.2, GUARD), (39.2, BLOCK), (40.2, GUARD),
                        (43.35, GUARD), (43.65, WIND), (43.9, THRUST), (44.4, THRUST), (44.8, GUARD), (46.2, BLOCK), (47.4, STAND)])
    T = props.ship(g, fx, sx, y, roll, t, 0.0, True, gone, (hero_pose, "odysseus"))
    if t > 40.4:
        emerge = ease(40.5, 41.5, t)
        base_y = (5.0, 4.3, 3.7, 4.8, 3.1, 5.6)
        attack = (41.85, 43.0, 43.9, 42.55, 44.7, 45.3)
        victim = {3: 4, 1: 1}
        for k in range(6):
            base = np.array([cliff_x + 1.5 + (k % 3) * .35, base_y[k]])
            idle = np.array([cliff_x - 2.2 - (k % 3) * 1.15 + .35 * np.sin(t * 2.3 + k * 2), 3.1 + k * .78 + .35 * np.sin(t * 3.1 + k) - (k % 2) * .8])
            idle = base * (1 - emerge) + idle * emerge
            ta = attack[k]
            if k == 2:
                aim = np.array(T([(3.75, 2.35)])[0])
            else:
                aim = np.array(T([(-2.1 + victim.get(k, (2, 5, 0, 4, 3, 6)[k]) * .67, 1.55)])[0])
            p = ease(ta - .55, ta, t) - ease(ta + .08, ta + .9, t)
            head = idle * (1 - p) + aim * p
            if k == 2 and t > 43.9:
                rec = ease(43.9, 44.15, t) * (1 - ease(44.8, 45.6, t))
                head = head + np.array([2.4, 1.9]) * rec
            ctrl = base + np.array([-3.2 - (k % 2) * 1.2, (k - 2.4) * .75 + 1.2 * np.sin(t * 1.9 + k * 1.3)])
            mouth = .35 + .3 * np.sin(t * 6 + k) + .55 * ease(ta - .5, ta - .1, t) * (1 - ease(ta - .05, ta + .05, t))
            if k == 2 and 43.9 < t < 44.8:
                mouth = 1.0
            hp, ang = props.neck(g, base, ctrl, head, t, k, (-.35, .35, -.45, .5, .75, 1.0)[k], mouth, 1.0)
            if k in victim and t >= attack[k]:
                d = np.array([np.cos(ang), np.sin(ang)])
                at = hp + d * .65
                pose = blend(HIT, DEAD, .5 + .5 * np.sin(t * 13 + k))
                pose = pose.copy()
                pose[rig.K["rot"]] = 1.5 + .3 * np.sin(t * 7)
                man(g, "greek", pose, at[0] - .15, 1, -.6, "none", None, ground=at[1] - .85, scale=.82, t=t)
                props.sparks(fx, tuple(aim), t - attack[k], 40 + k, -.8, 24, 4.0)
        props.sparks(fx, tuple(T([(4.25, 2.35)])[0]), t - 43.9, 51, -.9, 60, 7.0, 2.6)
        for j in range(26):
            a = t - 43.9 - h1(j, 3) * .15
            if 0 < a < .9:
                q = T([(4.2, 2.35)])[0] + np.array([1.5 + 3.5 * h1(j, 4), 4 * h1(j, 5) - .5]) * a - (0, 5.5 * a * a)
                g.circle(q, .09 * (1 - a), BLOOD, -.7, 8)
    # Charybdis opens off the stern
    ca = ease(44.9, 45.8, t) * (1 + .25 * ease(46.6, 48.0, t))
    if ca > .01:
        c = np.array([sx - 6.4, -.55])
        for k in range(15):
            r = 4.6 * ca * (1 - k / 17)
            spin = t * (2.2 + k * .35) + k * 1.9
            a = np.linspace(spin, spin + 4.4, 40)
            rr = r * np.linspace(1.12, .78, 40)
            pts = np.stack([c[0] + rr * np.cos(a), c[1] - (1 - r / 4.6) * 1.2 * ca + rr * .30 * np.sin(a)], 1)
            g.stroke(pts, [.01, .28 * (1 - k / 19), .02], (WATER2, FOAM, WATER)[k % 3], -.9 - k * .004)
        g.ellipse((c[0], c[1] - 1.1 * ca), 1.0 * ca, .30 * ca, BLACK, -.99)
        for j in range(60):
            p = (t * .7 + h1(j, 8)) % 1
            a = t * 4 + j + p * 7
            r = 4.8 * (1 - p) * ca
            g.circle((c[0] + r * np.cos(a), c[1] + r * .3 * np.sin(a) - p * 1.1), .055, FOAM, -1.1, 8)
    props.sea(g, fx, cx, -.72, .20 * amp, 6.5, 2.3, -.15, t, WATER, 0, 18, claws=False, spray=False)
    props.sea(g, fx, cx, -1.75 - .5 * ca, .27 * amp, 5.2, 2.9, -2.6, t, WATER2, 7, 16, spray=storm > .5)
    if t > 36.8:
        props.sea(g, fx, cx, -3.2 - .4 * ca, .34 * amp, 7.5, 3.3, -5.5, t, WATER, 9, 14)
    for i in range(int(150 * storm)):
        p = (t * (1.1 + h1(i, 1)) + h1(i, 2)) % 1
        fx.sprite((cx + (h1(i, 3) - .5) * 20 - p * 4, 9 - p * 12), .15 + .1 * h1(i, 4), .010, SPARK, .45, 0, -3, ang=1.15)
    return f


# ================================================================ THE CYCLOPS
def giant_params(t):
    sit = keys(t, [(47, .92), (49.9, .92), (50.9, 0.0), (54.0, 0.0), (55.0, 1.0), (60, 1.0)])
    lean = keys(t, [(47, .22), (49.9, .22), (50.5, .55), (51.1, -.05), (52.0, .05), (52.9, -.28), (53.25, .62), (54.0, .55), (55.2, 1.05), (57.9, 1.08), (58.15, .65), (60, .2)])
    head = keys(t, [(47, -.08), (49.9, -.05), (51.1, .30), (51.8, .30), (52.4, 0), (53.4, -.12), (55.2, -.30), (57.85, -.30), (58.2, .45), (60, .6)])
    af = keys(t, [(47, (.75, .9)), (50.2, (.75, .9)), (51.1, (2.2, .8)), (51.9, (2.0, .9)), (52.9, (3.55, .55)), (53.05, (3.55, .55)), (53.27, (.95, .25)),
                  (54.0, (.9, .3)), (55.2, (.35, .35)), (57.9, (.35, .35)), (58.2, (2.6, 1.6)), (60, (2.4, 1.8))])
    ab = keys(t, [(47, (.35, .8)), (50.2, (.35, .8)), (51.1, (-.9, -.7)), (52.9, (-.7, -.4)), (53.3, (-1.1, -.2)), (55.2, (.55, .45)), (57.9, (.55, .45)), (58.2, (2.2, 1.7)), (60, (2.0, 1.9))])
    eye = keys(t, [(47, 0.0), (48.75, 0.0), (48.9, .35), (49.1, .10), (49.45, 1.0), (54.2, 1.0), (55.3, .45), (56.4, .12), (57.75, .12), (57.86, 1.0), (60, 1.0)])
    mouth = keys(t, [(47, 0), (50.3, 0), (51.1, 1.1), (52.0, 1.0), (52.35, .35), (53.1, .9), (54.0, .3), (55.1, .55), (56.0, .15), (57.9, .15), (58.1, 1.25), (60, 1.2)])
    club = t < 54.9
    ang = keys(t, [(47, 1.25), (50.4, 1.3), (51.2, 1.9), (52.0, 1.8), (52.9, .55), (53.05, .55), (53.27, 3.55), (54.9, 3.5)])
    blind = ease(57.95, 58.1, t)
    return dict(sit=sit, lean=lean, head=head, af=tuple(af), ab=tuple(ab), eye=eye, mouth=mouth, club=club, club_ang=ang, blind=blind)


GX = 4.3


def cave_scene(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    gp = giant_params(t)
    probe = props.cyclops(Geo(), GX, t, 1.0, 1.0, **gp)
    eye = probe["eye"]
    eye_hit = props.cyclops(Geo(), GX, 57.9, 1.0, 1.0, **giant_params(57.9))["eye"]
    wide = [(50.9, .9, 4.15, 9.9, 0), (52.2, .6, 4.20, 10.4, -.02), (53.0, .45, 4.25, 10.4, .03), (53.45, -.35, 2.95, 7.9, -.06),
            (54.4, .45, 3.25, 9.0, 0), (55.6, .2, 2.5, 7.4, .02), (56.6, -1.4, 2.25, 6.4, -.03), (57.45, -.7, 2.6, 5.4, .02),
            (57.92, eye_hit[0] - .5, eye_hit[1] - .2, 3.3, .06), (59.8, eye_hit[0], eye_hit[1], 2.5, .12)]
    if t < 50.15:
        h = keys(t, [(47, 2.7), (48.8, 2.05), (49.5, 1.55), (49.9, 1.65), (50.15, 2.2)])
        cam = (float(eye[0]) + .12, float(eye[1]) - .08, float(h), -.04 + .02 * (t - 48))
    else:
        start = (50.15, float(eye[0]) + .12, float(eye[1]) - .08, 2.2, .01)
        cam = camera(t, [start] + wide, [(51.15, .14), (53.27, .42), (57.9, .30), (58.1, .15)])
    f.cam = cam
    f.sun = (.2, None)
    f.glow = .9
    f.bloom = .10
    lamp = np.array([-3.9, .8])
    lu = uv_of(cam, lamp * .9 + np.array(cam[:2]) * .1)
    near = 1 - ease(49.7, 50.8, t)
    f.lamp = (float(lerp(np.clip(lu[0], -.2, 1.2), .20, near)), float(lerp(np.clip(lu[1], -.1, 1.0), .16, near)))
    f.light = (-.9, .1)
    # the cavern
    g.rect(-40, -14, 40, 26, ROCK, 11)
    mouth = [(-17, -1), (-16.4, 3.6), (-14.6, 6.2), (-12.2, 7.4), (-9.8, 6.5), (-8.7, 4.2), (-8.2, 1.4), (-7.9, -1)]
    g.add(mouth, SKY, 10.8)
    props.moon(g, fx, -15.6, 6.3, .8, 10.7)
    for k in range(46):
        x, y = -24 + 48 * h1(k, 81), -.5 + 12 * h1(k, 82)
        if -18.5 < x < -6.5 and y < 9.0:
            continue
        z = 9.4 - (k % 4) * .5
        rx, ry = .9 + 2.0 * h1(k, 83), .45 + 1.1 * h1(k, 84)
        pts = ellipse_pts((x, y), rx, ry, h1(k, 85) - .5, 26)
        bump = np.array([.62 + .75 * noise1(j * .9 + k * 7.0, 86) ** 2 + .28 * h1(k * 31 + j, 87) for j in range(len(pts))])
        pts = (pts - (x, y)) * bump[:, None] + (x, y)
        g.add(pts, STONE if k % 5 == 0 else ROCK, z)
        for j in range(3):
            i0 = int(h1(k, 88 + j) * 20)
            p0, p2 = pts[i0], pts[(i0 + 7 + j * 2) % len(pts)]
            mid = (p0 + p2) / 2 + (h1(k, 91 + j) - .5, h1(k, 94 + j) - .5)
            g.stroke(spline([p0, mid, mid * .4 + p2 * .6], 5), [.07, .05, .006], INCISE, z)
    for k in range(26):
        z = (6.4, 2.4, 7.6)[k % 3]
        x = -19 + k * 1.55 + h1(k, 91)
        L = 1.1 + 3.4 * h1(k, 92) ** 2
        top = 9.3 + (z > 3) * .8
        g.add([(x - .5, top + 3), (x - .45, top), (x - .16, top - L * .55), (x + .02, top - L), (x + .12, top - L * .5), (x + .55, top), (x + .7, top + 3)], ROCK, z)
        g.stroke([(x - .12, top - .1), (x, top - L * .9)], .05, INCISE, z)
    for z in (7.0, 3.5, 0.0):
        g.rect(-30, -14, 30, .02, GROUND if z == 0 else ROCK, z, order=-9)
        g.stroke([(-30, 0), (30, 0)], .06, INCISE, z, order=-8)
    for k in range(60):
        x = -14 + 28 * h1(k, 95)
        g.ellipse((x, -.15 - 1.2 * h1(k, 96)), .08 + .22 * h1(k, 97), .05 + .08 * h1(k, 98), ROCK, -.02, n=8, order=-3)
    for k in range(16):
        x, a = -9 + 15 * h1(k, 120), h1(k, 121) * PI
        d = np.array([np.cos(a) * .22, np.sin(a) * .08])
        g.stroke([(x, .06) - d, (x, .06) + d], .06, WHITE, -.03)
        g.circle((x, .06) - d, .055, WHITE, -.03, 8)
        g.circle((x, .06) + d, .05, WHITE, -.03, 8)
    for i, (x, s, z, face) in enumerate(((-9.4, 1.35, 4.2, 1), (-7.2, 1.2, 5.6, -1), (7.8, 1.5, 3.0, -1), (9.9, 1.3, 5.2, 1), (-11.5, 1.5, 2.4, 1))):
        props.sheep(g, x, 0, s, z, t, face)
    # the fire pit
    for k in range(7):
        g.ellipse((lamp[0] - .8 + k * .27, .12 + .04 * (k % 2)), .2, .13, STONE, .7, n=10)
    g.stroke([(lamp[0] - .7, .15), (lamp[0] + .6, .45)], .17, WOOD2, .75)
    g.stroke([(lamp[0] + .7, .15), (lamp[0] - .5, .45)], .17, WOOD, .74)
    props.flames(fx, lamp[0], .22, .55, 1.05, t, 5, .6, 1.15, 5)
    props.embers(fx, lamp[0] - .8, lamp[0] + .8, .4, 5, t, 46, 33, .4, 1.3)

    info = props.cyclops(g, GX, t, 1.0, 1.0, **gp)
    eye = info["eye"]
    if 48.75 < t < 50.1:
        fx.sprite(tuple(eye), 1.1, .8, GLOW, .20 * gp["eye"], 0, .5)
    props.dust(fx, GX - .5, .05, t - 50.7, 61, -.2, 2.4)
    club_hit = np.array([-1.9, .25])
    for k in range(3):
        props.dust(fx, club_hit[0] + (k - 1) * 1.0, .05, t - 53.28 - k * .04, 62 + k, -.4, 2.3)
    props.sparks(fx, (club_hit[0], .35), t - 53.27, 63, -.6, 70, 8.0)
    for k in range(18):
        a = t - 53.27
        if 0 < a < 1.2:
            vx, vy = (h1(k, 5) - .5) * 7, 2 + 5 * h1(k, 6)
            y = .15 + vy * a - 6 * a * a
            if y > 0:
                g.add(ellipse_pts((club_hit[0] + vx * a, y), .12 + .14 * h1(k, 7), .1, a * 7 + k, 5), ROCK, -.5)

    # Odysseus and his men
    if t < 55.15:
        for i, (x0, x1) in enumerate(((-2.2, -4.9), (-1.0, -.1), (-3.4, -6.1), (-.2, -3.5), (-5.0, -7.2))):
            z = -.2 + i * .3
            if i in (0, 3) and t >= 53.27:
                pose, back = falling(t - 53.27, BLOCK)
                x = (-2.3, -1.2)[i == 3] - back * (2.4 if i == 0 else 1.6)
                pose = pose.copy()
                pose[rig.K["lift"]] += 1.3 * np.sin(PI * lin(53.27, 54.15, t))
            elif t < 50.4:
                x, pose = x0 - 1.2, seq(t, [(47, SIT), (49.4, SIT), (50.2, STAND)])
            else:
                x = keys(t, [(50.4, x0 - 1.2), (51.4, x0 - 2.2), (52.5, x0), (54.2, x1), (55.15, x1 - .6)])
                pose = seq(t, [(50.4, STAND), (51.2, BLOCK), (51.9, GUARD), (52.6, BLOCK if i % 2 else WIND), (53.4, BLOCK), (54.6, GUARD)])
                if 51.2 < t < 52.2 or 53.5 < t < 54.2:
                    pose = run(t * 10 + i)
            man(g, "odysseus" if i == 1 else "hero", pose, float(x), 1, z, "spear" if i % 2 else "sword", "hoplon" if i != 4 else None, i, t=t, cape=.4 if i == 1 else None)
    if t >= 54.7:
        tip_goal = eye_hit
        ang = .50
        d = np.array([np.cos(ang), np.sin(ang)])
        L = 4.7
        tail_goal = tip_goal - d * L
        prog = keys(t, [(54.7, -5.0), (55.5, -3.4), (56.45, -2.9), (57.35, -2.4), (57.62, -3.0), (57.92, .12), (58.2, .05), (59.8, -.7)])
        lift = ease(55.4, 57.3, t)
        a_now = lerp(.08, ang, lift)
        d = np.array([np.cos(a_now), np.sin(a_now)])
        tail = np.array([tail_goal[0] + prog, lerp(.95, tail_goal[1], lift)])
        tip = tail + d * L
        n = np.array([-d[1], d[0]])
        g.add([tail + n * .17, tail + d * (L * .8) + n * .15, tip, tail + d * (L * .8) - n * .15, tail - n * .17], WOOD, -.5)
        g.add([tail + d * (L * .76) + n * .152, tip, tail + d * (L * .76) - n * .152, tail + d * (L * .82)], BLACK, -.51)
        for k in range(7):
            g.stroke([tail + d * (.3 + k * .5) + n * .13, tail + d * (.42 + k * .5) - n * .13], .028, INCISE, -.52)
        heat = 1.0 - ease(58.0, 59.0, t)
        props.flames(fx, tip[0] - .05, tip[1] - .08, .20, .45, t, 71, -.55, 1.25 * heat, 3)
        fx.sprite(tuple(tip), .8, .8, GLOW, .45 * heat, 0, -.56)
        props.embers(fx, tip[0] - .3, tip[0] + .1, tip[1], 1.5, t * 2, 18, 44, -.6, 1.5, .02)
        walking = 54.7 < t < 55.6 or 57.62 < t < 57.95
        for i, u in enumerate((.04, .20, .38, .56)):
            p = tail + d * L * u
            x = p[0] - .38
            base = run(t * (13 if t > 57.6 else 8) + i * 1.6) if walking else P(lean=.32, lfh=.7, lfk=.6, lbh=-.55, lbk=.2)
            pose = base.copy()
            gy = max(p[1] - 1.35, 0.0)
            s_, e_ = rig.ik(.42, min(max(p[1] - gy - 1.18, -.4), .55))
            pose[rig.K["afs"]], pose[rig.K["afe"]], pose[rig.K["abs"]], pose[rig.K["abe"]] = s_, e_, s_ - .18, e_ + .12
            pose[rig.K["lean"]] = .3
            man(g, "odysseus" if i == 0 else "hero", pose, float(x), 1, -.7 - i * .01 if i % 2 else -.35, "none", None, ground=float(gy), t=t, cape=.7 if i == 0 else None)
        a = t - 57.92
        props.sparks(fx, tuple(eye_hit), a, 81, -.9, 90, 9.0, 2.8)
        if 0 <= a < .5:
            fx.sprite(tuple(eye_hit), 2.4 * (1 - a), 2.4 * (1 - a), GLOW, 2.4 * (1 - 2 * a), 0, -1.0)
            f.flash = .5 * max(1 - a / .22, 0)
        for j in range(40):
            b = a - h1(j, 9) * .25
            if 0 < b < 1.1:
                q = eye_hit + np.array([-3.5 * h1(j, 10) - .3, 4.5 * h1(j, 11) - 1.0]) * b - (0, 4.8 * b * b)
                g.circle(q, .075 * (1 - b * .8), BLOOD, -.95, 8)
    # rocks between us and them
    for k, (x, w, h) in enumerate(((-9.5, 2.8, 1.5), (7.2, 3.2, 1.9), (13, 2.5, 3.0), (-14, 3, 4.2))):
        pts = [(x - w, -4), (x - w * .8, h * .3 - 1), (x - w * .3, h - .9), (x + w * .1, h * .6 - .9), (x + w * .45, h * .95 - 1), (x + w, -.9), (x + w * 1.1, -4)]
        g.add(pts, BLACK, -4.0)
    return f


# ================================================================ ITHACA
def hall_set(g, fx, t, cx=0.0):
    g.rect(-30, -14, 45, 24, STONE, 10.5)
    for y0, m in ((6.3, RED), (6.75, GOLD), (1.35, WOOD2)):
        g.rect(-30, y0, 45, y0 + .26, m, 10.3)
    for k in range(150):
        x = -30 + k * .5
        g.stroke([(x, 5.55), (x + .34, 5.55), (x + .34, 6.12), (x + .09, 6.12), (x + .09, 5.78), (x + .21, 5.78)], .06, INCISE, 10.2)
    for k in range(-5, 9):
        x = k * 5.2 + 1.2
        g.add(spline([(x - 1.0, 1.7), (x - 1.0, 3.9), (x, 4.9), (x + 1.0, 3.9), (x + 1.0, 1.7)], 6), SKY, 10.1)
        g.stroke(spline([(x - 1.08, 1.7), (x - 1.08, 3.95), (x, 5.0), (x + 1.08, 3.95), (x + 1.08, 1.7)], 8), .16, TUNIC, 10.0)
        g.stroke([(x, 1.7), (x, 4.85)], .07, WOOD2, 10.0)
        g.stroke([(x - 1, 3.0), (x + 1, 3.0)], .07, WOOD2, 10.0)
    for k in range(-5, 9):
        x = k * 5.2 - 1.4
        props.column(g, x, 6.6, .85, 7.6)
        if k % 2 == 0:
            bx = x + 2.6
            cloth = [(bx - .62, 8.4), (bx + .62, 8.4), (bx + .62 + .05 * np.sin(t * 2 + k), 5.0), (bx, 4.45), (bx - .62 + .05 * np.sin(t * 2 + k), 5.0)]
            g.add(cloth, RED, 7.9)
            g.circle((bx, 6.6), .36, GOLD, 7.85, 24)
            g.circle((bx, 6.6), .23, RED, 7.84, 20)
    for k in range(-3, 8):
        props.brazier(g, fx, k * 5.2 + 1.2, 1.7, t, 6.0, 200 + k, .85)
    for z in (8.4, 5.0, 2.4, 0.0):
        g.rect(-30, -14, 45, .02, GROUND, z, order=-9)
        g.stroke([(-30, 0), (45, 0)], .05, GOLD, z, order=-8)
    for k in range(75):
        x = -30 + k
        g.add([(x, -.06), (x + .5, -.06), (x + .18, -.55), (x - .32, -.55)], TUNIC, -.01, order=-6)
        g.add([(x + .18, -.55), (x + .68, -.55), (x + .36, -1.2), (x - .14, -1.2)], RED, -.01, order=-6)


def draw_bow_pose(u, lean=.0):
    """u: 0 relaxed, 1 at full draw. Returns pose and where the string hand is, relative to the bow hand."""
    p = P(lean=lean, head=.05, abs=lerp(.9, 1.58, ease(0, .35, u)), abe=lerp(.7, .02, ease(0, .35, u)), lfh=.50, lfk=.18, lbh=-.46, lbk=.08, wpn=0)
    sk = rig.skeleton(p, 0, 0, 1)
    grip = rig.xf(sk, "hand_b", (.05, 0))
    sh = rig.xf(sk, "uarm_f", (0, 0))
    jaw = rig.xf(sk, "head", (.065, -.03))
    rest = grip + (-.20, -.01)
    target = rest * (1 - ease(.25, 1, u)) + np.array([jaw[0] + .05, grip[1]]) * ease(.25, 1, u)
    s_, e_ = rig.ik(target[0] - sh[0], target[1] - sh[1], bend=1)
    s2, e2 = rig.ik(target[0] - sh[0], target[1] - sh[1], bend=-1)

    def elbow_x(s):
        return np.sin(s) * rig.UA
    if elbow_x(s2) < elbow_x(s_):
        s_, e_ = s2, e2
    p[rig.K["afs"]], p[rig.K["afe"]] = s_, e_
    return p, grip, target


def archer(g, x, u, t, z=-.1, nocked=True, cape=.2, kind="odysseus", loose=0.0):
    p, grip, pull = draw_bow_pose(u)
    sk = man(g, kind, p, x, 1, z, "none", None, t=t, cape=cape)
    grip = rig.xf(sk, "hand_b", (.05, 0))
    hand = rig.xf(sk, "hand_f", (.05, 0))
    string = hand if nocked else grip + (-.19, 0)
    props.bow(g, grip, string, 1, z - .02, nocked, ease(.25, 1, u) if nocked else 0.0)
    return grip, hand


def suitor(g, fx, t, i, x, z, mood=0.0):
    c = (t * .38 + h1(i, 4)) % 1
    drink = seq(c, [(0, SIT), (.3, SIT), (.45, SIT_DRINK), (.7, SIT_DRINK), (.85, SIT), (1, SIT)])
    face = -1 if i % 3 else 1
    laugh = drink.copy()
    laugh[rig.K["head"]] -= .25 * max(np.sin(t * 7 + i), 0) * (i % 2)
    laugh[rig.K["lean"]] += .05 * np.sin(t * 7 + i)
    g.rect(x - .36, .34, x + .36, .45, WOOD, z + .05)
    for k in (-.3, .3):
        g.stroke([(x + k, .4), (x + k * 1.25, 0)], .07, WOOD2, z + .06)
    man(g, "suitor", laugh, x - face * .05, face, z, "cup", None, t=t, scale=.98)
    return face


def hall_scene(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    ox = float(keys(t, [(58, -7.4), (59.2, -7.0), (61.3, -3.0)]))
    hall_set(g, fx, t)
    for i, (x, z) in enumerate(((.8, 3.1), (2.9, 3.5), (5.6, 3.0), (7.4, 3.6), (10.2, 3.2), (12.3, 3.7), (15.1, 3.1), (17.0, 3.5), (-9.6, 4.3), (20.5, 3.4))):
        suitor(g, fx, t, i, x, z)
        if i % 2 == 0:
            props.table(g, x + 1.05, z - .35, 1.4)
    if t < 66.3:
        for i, (x, z, face) in enumerate(((1.9, 1.9, -1), (6.4, 2.1, -1), (13.6, 1.8, -1))):
            jeer = blend(STAND, P(lean=-.15, head=-.15, afs=1.7, afe=.1, abs=.3, abe=.8), .5 + .5 * np.sin(t * 5 + i * 2))
            man(g, "suitor", jeer, x, face, z, "cup" if i == 1 else "none", None, t=t, cape=.12 if i == 0 else None, gown=(CLOTH, TUNIC, RED)[i])
    # Penelope and Telemachus
    pen = P(lean=-.02, head=.12, afs=.55, afe=1.9, abs=.5, abe=1.7, lfh=.05, lbh=-.05, lfk=0, lbk=0)
    man(g, "woman", pen, -6.1, 1, 1.5, "none", None, t=t, gown=CLOTH, scale=1.02)
    g.stroke(spline([(-6.14, 1.86), (-6.30, 1.66), (-6.29, 1.36), (-6.37, 1.10)], 8), [.17, .15, .03], HAIR, 1.52)
    man(g, "hero", STAND, -4.9, 1, .9, "spear", None, t=t, cape=.1, scale=.97)
    if t < 62.55:
        moving = t < 61.3
        pose = march(t * 5.2) if moving else STAND
        pose = pose.copy()
        pose[rig.K["lean"]] = .30 if moving else .22
        if t < 61.6:
            sk = man(g, "beggar", pose, ox, 1, -.1, "none", None, t=t)
            g.stroke([rig.xf(sk, "hand_f", (.0, 0)) + (.12, .5), (rig.xf(sk, "hand_f", (0, 0))[0] + .03, 0)], .07, WOOD, -.15)
        else:
            u = ease(61.6, 62.2, t) * .35
            p, _, _ = draw_bow_pose(u, .18)
            sk = man(g, "beggar", blend(pose, p, ease(61.6, 62.0, t)), ox, 1, -.1, "none", None, t=t)
        if t < 61.55:
            g.rect(-2.2, .55, -1.1, .66, WOOD, .2)
            g.stroke([(-2.1, .6), (-2.2, 0)], .08, WOOD2, .21)
            g.stroke([(-1.2, .6), (-1.1, 0)], .08, WOOD2, .21)
            g.stroke(spline([(-2.35, .80), (-1.9, .70), (-1.65, .76), (-1.4, .70), (-.95, .80)], 8), .075, WOOD2, .15)
        else:
            grip = rig.xf(sk, "hand_b", (.05, 0))
            props.bow(g, grip, grip + (-.19, 0), 1, -.2, False)
    else:
        u = float(keys(t, [(62.55, .30), (63.4, .25), (64.0, .45), (65.75, 1.0)]))
        archer(g, -3.0, u, t, -.1, True, .95 * (1 - ease(62.6, 64.2, t)) + .14)
        a = t - 62.55
        if a < 1.2:
            for k in range(11):
                vx, vy = -1.5 - 3.5 * h1(k, 3), 1.0 + 3.5 * h1(k, 4)
                c = np.array([-3.0 + vx * a, 1.2 + (h1(k, 5) - .5) + vy * a - 3.8 * a * a])
                if c[1] > -.2:
                    g.add(ellipse_pts(c, .28 * (1 - a * .4), .12, a * 6 + k, 5), WOOD2, -.35)
        props.dust(fx, -3.0, .05, a, 90, -.3, 1.7)
        props.sparks(fx, (-2.8, 1.45), a, 91, -.4, 55, 7.0)
    if t > 64.6:
        fx.sprite((-2.45, ARROW_Y), .8, .8, GLOW, .20 * ease(64.6, 65.8, t), 0, -.5)
    for i in range(12):
        props.axe_post(g, AXIS_X0 + i * AXIS_GAP, ARROW_Y, 0.0)
    for r, m in ((.55, WOOD), (.45, WHITE), (.32, RED), (.19, WHITE), (.08, RED)):
        g.ellipse((18.7, ARROW_Y), r * .55, r, m, .02 - r * .01, n=30)
    g.rect(18.62, 0, 18.8, ARROW_Y - .5, WOOD2, .05)
    cam = camera(t, [(58, -5.9, 2.35, 6.4), (59.6, -5.4, 1.95, 5.4), (61.3, -3.4, 1.55, 3.9), (62.4, -2.85, 1.45, 3.15, -.03), (62.75, -2.4, 1.65, 4.6, .05),
                     (63.7, -.6, 1.9, 5.6, 0), (64.7, -2.35, 1.50, 3.0, -.02), (65.9, -2.50, 1.47, 2.15, -.05), (66.25, -2.3, 1.46, 2.5, 0), (80, -2.3, 1.46, 2.5)],
                 [(62.55, .18), (66.0, .12)])
    f.cam = cam
    f.lamp = (.5, .35)
    f.light = (.75, .6)
    f.sun = (.5, None)
    f.bloom = .07
    return f


def arrow_x(t):
    pts = [(66.0, -2.0), (66.35, -1.65)]
    pts += [(AXIS_T[i], AXIS_X0 + i * AXIS_GAP) for i in range(12)]
    pts += [(AXIS_T[-1] + .5, 18.68)]
    xs, ys = zip(*pts)
    return float(np.interp(t, xs, ys))


def flight_scene(t):
    """The arrow, from release to the last ring and the long look back."""
    f = hall_scene(min(t, 80))
    f.t = t
    g, fx = f.geo, f.fx
    return f


def axes_scene(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    hall_set(g, fx, t)
    for i, (x, z) in enumerate(((.8, 3.1), (2.9, 3.5), (5.6, 3.0), (7.4, 3.6), (10.2, 3.2), (12.3, 3.7), (15.1, 3.1), (17.0, 3.5), (-9.6, 4.3), (20.5, 3.4))):
        suitor(g, fx, 66.0 + (t - 66) * .18, i, x, z)
        if i % 2 == 0:
            props.table(g, x + 1.05, z - .35, 1.4)
    man(g, "woman", P(lean=-.02, head=.12, afs=.55, afe=1.9, abs=.5, abe=1.7), -6.1, 1, 1.5, "none", None, t=t, gown=CLOTH)
    man(g, "hero", STAND, -4.9, 1, .9, "spear", None, t=t, cape=.1)
    archer(g, -3.0, 1.0 if t < 66.12 else .72, t, -.1, t < 66.12, .16 + .3 * ease(66.1, 66.5, t) * (1 - ease(67, 69, t)))
    for i in range(12):
        x = AXIS_X0 + i * AXIS_GAP
        props.axe_post(g, x, ARROW_Y, 0.0)
        props.sparks(fx, (x, ARROW_Y), (t - AXIS_T[i]) * 1.35, 120 + i, -.3, 26, 2.6, 1.8)
    for r, m in ((.55, WOOD), (.45, WHITE), (.32, RED), (.19, WHITE), (.08, RED)):
        g.ellipse((18.7, ARROW_Y), r * .55, r, m, .02 - r * .01, n=30)
    g.rect(18.62, 0, 18.8, ARROW_Y - .5, WOOD2, .05)
    if t >= 66.12:
        x = arrow_x(t)
        hit = AXIS_T[-1] + .5
        quiver = .05 * np.sin((t - hit) * 70) * np.exp(-(t - hit) * 6) if t > hit else .006 * np.sin(t * 47)
        props.arrow(g, (x + .2, ARROW_Y + quiver), quiver * .8, 1.12, 0.0, order=0)
        if t < hit:
            for k in range(11):
                lag = .25 + k * .21
                yy = ARROW_Y + (h1(k, 6) - .5) * .20
                if x - lag > -2.0:
                    fx.sprite((x - 1.0 - lag * .7, yy), .20 + .25 * h1(k, 7), .006, SPARK, .85 * (1 - k / 12), 0, -.1)
        props.sparks(fx, (18.65, ARROW_Y), t - hit, 140, -.4, 80, 8.0, 2.6)
    passed = sum(1 for a in AXIS_T if t >= a)
    if passed:
        age = (t - AXIS_T[passed - 1]) / (.42 if passed < 12 else .7)
        w = passed + min(age, .999)
        if passed == 12 and age >= 1:
            w = 13.0
    else:
        w = 0.0
    follow = (arrow_x(t) + .35, 1.56, 3.05, .035 * np.sin((t - 66) * 1.4))
    start = (-2.3, 1.46, 2.5, 0.0)
    wide = (6.45, 2.75, 11.75, 0.0)
    u0 = ease(66.1, 66.65, t)
    cam = tuple(lerp(a, b, u0) for a, b in zip(start, follow))
    u1 = ease(71.45, 72.85, t)
    drift = (6.45 - (t - 72.8) * .08, 2.75 - (t - 72.8) * .05, 11.75 - max(t - 72.8, 0) * .45, 0.0)
    cam = tuple(lerp(a, b if t < 72.8 else c, u1) for a, b, c in zip(cam, wide, drift))
    f.cam = cam
    f.axes = (1, AXIS_X0, AXIS_GAP, w, ARROW_Y)
    f.axis_styles = AXIS_STYLES
    f.sun = (.5, None)
    f.lamp = (.5, .35)
    f.light = (.75, .6)
    f.bloom = .07
    f.sa = f.sb = GILT
    return f


SUITORS_DIE = [(1.6, 74.95, .6), (3.7, 75.38, 1.6), (.4, 75.78, -.4), (6.2, 76.15, .9), (4.9, 76.5, 2.8), (9.0, 76.8, 1.9)]


def slaughter_scene(t):
    f = Frame(t=t)
    g, fx = f.geo, f.fx
    hall_set(g, fx, t)
    for i, (x, z) in enumerate(((10.4, 3.2), (12.5, 3.7), (15.3, 3.1), (-11.6, 4.3))):
        suitor(g, fx, t, i + 20, x, z)
        props.table(g, x + 1.05, z - .35, 1.4)
    for i, (x, z, tilt) in enumerate(((2.6, 2.6, .5), (7.1, 2.8, -.4), (-.2, 3.3, 1.2))):
        g.add(ellipse_pts((x, .3), .85, .09, tilt, 6), WOOD, z)
        g.stroke([(x - .3, .3), (x - .5, .75)], .09, WOOD2, z)
        props.amphora(g, x + .8, .02, .45, z - .1)
    ody_x = float(keys(t, [(73.8, -3.0), (76.9, -3.0), (78.4, -.45), (86, -.45)]))
    shots = [d[1] - .2 for d in SUITORS_DIE]
    if t < 76.95:
        u = 1.0
        nock = True
        for s in shots:
            a = t - s
            if -.22 < a < 0:
                u = ease(-.22, -.04, a) * .6 + .4
            elif 0 <= a < .16:
                u, nock = .75, False
        archer(g, ody_x, u, t, -.15, nock, .55 + .25 * np.sin(t * 9))
    for i, (x, td, z) in enumerate(SUITORS_DIE):
        s = td - .2
        a = t - s
        if 0 <= a < .2:
            p = a / .2
            tip = np.array([lerp(ody_x + 1.0, x + 1.0, p), lerp(ARROW_Y, 1.25, p)])
            props.arrow(g, tip, np.arctan2(1.25 - ARROW_Y, x + 1.0 - ody_x - 1.0), 1.1, z - .4)
        zz = max(z - .5, -.4) if z < 1 else z * .7
        sx_ = x + 1.2
        if t < td:
            pose = seq(t, [(73.5, SIT), (74.2 + i * .05, STAND), (74.7 + i * .08, WIND if i % 2 else BLOCK)])
            if i in (4, 5) and t > 75.2:
                sx_ += (t - 75.2) * .9
                pose = run(t * 11 + i)
        else:
            pose, back = falling(t - td, BLOCK)
            if i in (4, 5):
                sx_ += (td - 75.2) * .9
            sx_ += back * 1.2
        sk = man(g, "suitor", pose, sx_, -1 if not (i in (4, 5) and 75.2 < t < td) else 1, zz, "sword" if i % 2 else "cup", None, t=t, cape=.3 if i % 3 == 0 else None)
        if t >= td:
            chest = rig.xf(sk, "torso", (.34, -.12))
            props.arrow(g, chest + (.22, -.03), np.arctan2(-.25, 1) + (pose[rig.K["rot"]]) * -.8, .85, zz - .03)
            b = t - td
            for j in range(26):
                if b < .9:
                    q = chest + np.array([.6 + 3.4 * h1(j, i), 3.6 * h1(j, i + 9) - 1.2]) * b - (0, 4.5 * b * b)
                    g.circle(q, .085 * (1 - b), BLOOD, zz - .1, 8)
            g.ellipse((sx_ + .3, -.1), .75 * ease(.3, 1.2, b), .07 * ease(.3, 1.2, b), BLOOD, zz - .02, n=20)
    # the son joins the fight
    tx = float(keys(t, [(73.8, -4.9), (75.0, -4.9), (76.0, -1.4), (76.9, -.9), (77.9, -4.3), (86, -4.4)]))
    pose = seq(t, [(73.8, STAND), (74.9, GUARD), (75.0, run(0)), (75.9, WIND), (76.12, THRUST), (76.8, THRUST), (77.0, STAND), (77.8, STAND)])
    if 75.05 < t < 75.85 or 76.95 < t < 77.9:
        pose = run(t * 11)
    man(g, "hero", pose, tx, 1 if not 76.95 < t < 77.9 else -1, .5, "spear", "hoplon", 1, t=t, cape=.7 if t < 77 else .15)
    # reunion
    px = float(keys(t, [(73.8, -6.6), (77.1, -6.2), (79.0, .72), (86, .72)]))
    if t < 77.1:
        man(g, "woman", P(lean=-.03, head=.1, afs=.7, afe=2.0, abs=.6, abe=1.8), px, 1, 1.8, "none", None, t=t, gown=CLOTH)
    if t >= 76.95:
        a = t - 76.95
        pose = march(t * 6) if t < 78.4 else seq(t, [(78.4, STAND), (79.1, P(lean=.07, head=.16, afs=1.35, afe=.55, abs=.55, abe=.9, lfh=.2, lbh=-.15, wpn=PI / 2))])
        sk = man(g, "odysseus", pose, ody_x, 1, -.15, "none", None, t=t, cape=.5 - .2 * ease(78.6, 80, t))
        grip = rig.xf(sk, "hand_b", (.05, 0))
        props.bow(g, grip, grip + (-.19, 0), 1, -.17, False)
    if t >= 77.1:
        walking = t < 79.0
        if walking:
            pose = march(t * 4.2).copy()
            pose[[rig.K["afs"], rig.K["afe"], rig.K["abs"], rig.K["abe"]]] = (.8, 1.5, .7, 1.4)
            face = 1 if px < ody_x else -1
        else:
            pose = P(lean=.05, head=.14, afs=1.3, afe=.65, abs=1.0, abe=.8, lfh=.1, lbh=-.1)
            face = -1
        if t >= 78.1:
            px = float(keys(t, [(78.1, 3.8), (79.2, .78)]))
            face = -1
        if t < 78.1:
            px, face = float(keys(t, [(77.1, -6.2), (78.1, -7.4)])), -1
        man(g, "woman", pose, px, face, -.05, "none", None, t=t, gown=CLOTH, scale=1.01)
        g.stroke(spline([(px - face * .04, 1.88), (px - face * .20, 1.68), (px - face * .19, 1.38), (px - face * .27, 1.12)], 8), [.17, .15, .03], HAIR, -.03)
    for i in range(70):
        p = (t * (.12 + .1 * h1(i, 1)) + h1(i, 2)) % 1
        q = (-9 + 20 * h1(i, 3) + np.sin(p * 9 + i), 5.5 - p * 6.5)
        if t > 78.2:
            g.ellipse(q, .05, .025, RED if i % 4 else GOLD, -1.5, ang=p * 30 + i, n=7)
    cam = camera(t, [(73.8, -2.3, 1.5, 3.5, .04), (74.75, -1.6, 1.6, 4.1, -.05), (75.5, 1.3, 1.75, 5.9, .03), (76.55, 3.0, 1.7, 5.2, -.04),
                     (77.3, -1.4, 1.55, 4.6, 0), (78.6, .15, 1.42, 4.0, .0), (80.0, .17, 1.45, 3.75), (86, .17, 1.50, 4.25)],
                 [(74.95, .13), (75.38, .12), (75.78, .12), (76.15, .16), (76.5, .13), (76.8, .13)])
    f.cam = cam
    f.sun = (.5, None)
    f.light = (.85, .5)
    f.bloom = .07
    return f


# ================================================================ the edit
def trans_p(t, a, b):
    return float(np.clip((t - a) / (b - a), 0, 1))


TITLES = [("c1", 7.0, 9.6), ("c2", 23.9, 26.4), ("c3", 34.7, 36.4), ("c4", 45.2, 47.7), ("c5", 59.7, 61.9), ("c6", 64.25, 66.05), ("c7", 78.6, 80.0)]
CAVE_OFF, SEA_OFF = 14.4, 10.75   # film time -> scene time


def titles(f, t):
    for name, a, b in TITLES:
        if a <= t < b:
            f.text = [(name, ease(a, a + .35, t) * (1 - ease(b - .4, b, t)))]


def styled(f, s):
    f.sa = f.sb = s
    return f


def film(t):
    """Frame for a film time between the vase bookends (also used to paint the vase)."""
    if t < 18.40:
        f = styled(troy(t), BF)
    elif t < 22.8:
        f = troy(t)
        if t < 19.35:
            f.sa, f.sb = BF, RF
            f.trans = (1, trans_p(t, 18.40, 19.35), *uv_of(f.cam, (10.42, 1.28)))
        else:
            styled(f, RF)
    elif t < 32.25:
        f = troy(t)
        if t < 24.35:
            f.sa, f.sb = RF, CINE
            f.trans = (2, trans_p(t, 22.8, 24.35), .38, .30)
        else:
            styled(f, CINE)
    elif t < 33.9:
        f = styled(troy(t), CINE)
        f.other = cave_scene(t + CAVE_OFF)
        f.sb = ENGRAVE
        f.trans = (3, trans_p(t, 32.25, 33.9), .62, .55)
    elif t < 43.75:
        f = styled(cave_scene(t + CAVE_OFF), ENGRAVE)
    elif t < 44.95:
        f = styled(cave_scene(t + CAVE_OFF), ENGRAVE)
        f.other = sea_scene(t - SEA_OFF)
        f.sb = UKIYO
        eye = props.cyclops(Geo(), GX, 57.9, 1.0, 1.0, **giant_params(57.9))["eye"]
        f.trans = (5, trans_p(t, 43.75, 44.95), *uv_of(f.cam, eye))
    elif t < 57.95:
        f = styled(sea_scene(t - SEA_OFF), UKIYO)
    elif t < 59.45:
        f = styled(sea_scene(t - SEA_OFF), UKIYO)
        f.other = hall_scene(t)
        f.sb = MOSAIC
        centre = uv_of(f.cam, (ship_x(t - SEA_OFF) - 6.4, -1.0))
        f.trans = (6, trans_p(t, 57.95, 59.45), float(np.clip(centre[0], .2, .8)), float(np.clip(centre[1], .2, .8)))
    elif t < 62.55:
        f = styled(hall_scene(t), MOSAIC)
    elif t < 66.1:
        f = hall_scene(t)
        if t < 63.3:
            f.sa, f.sb = MOSAIC, GILT
            f.trans = (4, trans_p(t, 62.55, 63.3), .5, .5)
        else:
            styled(f, GILT)
    elif t < 73.75:
        f = axes_scene(t)
    elif t < 74.45:
        f = axes_scene(t)
        f.other = slaughter_scene(t)
        f.sb = NOIR
        f.trans = (4, trans_p(t, 73.75, 74.45), .5, .5)
    else:
        f = slaughter_scene(t)
        if t < 80.0:
            styled(f, NOIR)
        elif t < 80.85:
            f.sa, f.sb = NOIR, BF
            f.trans = (1, trans_p(t, 80.0, 80.85), *uv_of(f.cam, (.2, 1.7)))
        else:
            styled(f, BF)
    f.t = t
    if f.other is not None:
        f.other.t = t
    titles(f, t)
    return f


INTRO_END, OUTRO_START = 6.5, 80.9
