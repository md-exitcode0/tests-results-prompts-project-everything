#!/usr/bin/env python3
"""Turns the profile pics, handles and captions into raw textures for the renderer,
and solves the final frame: Mikael with rank 1 beside him, the inner circle in a ring, everyone else around.
Order, handles and picture paths all come from vips.json; file names are never built from a rank.

usage: prep.py <asset-folder> <out-folder> [--preview preview.png]
"""
import json
import math
import random
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

ASSETS, OUT = sys.argv[1], sys.argv[2]
FONT = "/usr/share/fonts/truetype/adwaita/AdwaitaSans-Regular.ttf"
HANDLE_FEATURES = ["cv05", "cv08"]  # l with a tail, I with serifs: handles stay unambiguous
AV = 512  # avatar texture size
os.makedirs(OUT, exist_ok=True)

vips = sorted(json.load(open(os.path.join(ASSETS, "vips.json"))), key=lambda v: v["rank"])
NVIP = 33  # timeline.h expects the same
assert [v["rank"] for v in vips] == list(range(1, NVIP + 1)), f"expected ranks 1..{NVIP}"


# ---------------------------------------------------------------- avatars
def tibo_override(key, path):
    """A larger picture of the same person dropped into from-tibo/ wins."""
    folder = os.path.join(ASSETS, "from-tibo")
    best, best_w = path, Image.open(path).width
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        stem = os.path.splitext(name)[0].lower()
        stem = re.sub(r"^\d+[_-]", "", stem)
        stem = re.sub(r"_400(x400)?$", "", stem)
        if stem != key.lower():
            continue
        p = os.path.join(folder, name)
        try:
            w = Image.open(p).width
        except OSError:
            continue
        if w > best_w:
            best, best_w = p, w
    return best


def load_avatar(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if w != h:  # centre crop, never stretch
        s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
    tiny = im.width < 128
    im = im.resize((AV, AV), Image.LANCZOS)
    if ImageStat.Stat(im.convert("L")).mean[0] < 32:  # lift the shadows, keep black and white where they are
        im = im.point([round(255 * (i / 255) ** 0.6) for i in range(256)] * 3)
    if tiny:  # soften the upscaling blocks of a very small source
        im = im.filter(ImageFilter.GaussianBlur(3.0)).filter(ImageFilter.UnsharpMask(4, 70, 2))
    return im.convert("RGBA")


avatars = []
notes = []
owner = tibo_override("owner", os.path.join(ASSETS, "owner.jpg"))
owner = tibo_override("exitcode0dev", owner)
avatars.append(load_avatar(owner))
for v in vips:
    p = tibo_override(v["handle"], os.path.join(ASSETS, v["pfp"]))
    w = Image.open(p).width
    if w < 128:
        notes.append(f"low resolution: @{v['handle']} is {w}px ({p})")
    avatars.append(load_avatar(p))

# pictures whose only true source is tiny get a gentler treatment on screen
soft = []
for v in vips:
    originals = [n for n in os.listdir(os.path.join(ASSETS, "vip-pfps"))
                 if re.sub(r"^\d+_", "", os.path.splitext(n)[0]) == v["handle"]]
    if any(Image.open(os.path.join(ASSETS, "vip-pfps", n)).width < 128 for n in originals):
        soft.append(v["rank"])
with open(os.path.join(OUT, "soft.txt"), "w") as f:
    f.write(" ".join(map(str, soft)) + "\n")

vip_keys = {v["handle"].lower() for v in vips} | {"exitcode0dev", "aichitra2004"}  # last: default egg avatar
crowd = {}
cdir = os.path.join(ASSETS, "crowd-pfps")
for name in sorted(os.listdir(cdir)):
    stem, ext = os.path.splitext(name)
    if ext.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    key = re.sub(r"_(400|crop48)$", "", stem).lower()
    if key in vip_keys:  # a VIP never shows up a second time as an anonymous face
        continue
    p = os.path.join(cdir, name)
    if key not in crowd or Image.open(p).width > Image.open(crowd[key]).width:
        crowd[key] = p
for key in sorted(crowd):
    avatars.append(load_avatar(crowd[key]))

with open(os.path.join(OUT, "avatars.bin"), "wb") as f:
    for im in avatars:
        f.write(im.tobytes())
with open(os.path.join(OUT, "avatars.txt"), "w") as f:
    f.write(f"{len(avatars)} {AV} {len(crowd)}\n")


# ---------------------------------------------------------------- text
def font(px, weight=800):
    f = ImageFont.truetype(FONT, px)
    f.set_variation_by_axes([32, weight])
    return f


def text_width(s, px, weight=800, features=None, tracking=0.0):
    f = font(px, weight)
    if not tracking:
        return f.getlength(s, features=features)
    return sum(f.getlength(c, features=features) for c in s) + tracking * px * (len(s) - 1)


SIZE = 128
entries, blob = [], bytearray()


def add_text(name, s, weight=800, features=None, tracking=0.0):
    f = font(SIZE, weight)
    adv = text_width(s, SIZE, weight, features, tracking)
    pad = int(SIZE * 0.45)
    W, H = int(math.ceil(adv)) + pad * 2, int(SIZE * 1.8)
    base = int(SIZE * 1.22)

    def mask(stroke):
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        x = pad
        for chunk in ([s] if not tracking else list(s)):
            d.text((x, base), chunk, font=f, fill=255, anchor="ls", features=features,
                   stroke_width=stroke, stroke_fill=255)
            x += f.getlength(chunk, features=features) + tracking * SIZE
        return m

    fill = mask(0)
    outline = mask(int(SIZE * 0.075))
    glow = mask(int(SIZE * 0.12)).filter(ImageFilter.GaussianBlur(SIZE * 0.13))
    im = Image.merge("RGB", (fill, outline, glow))
    entries.append((name, W, H, len(blob), pad, base, adv))
    blob.extend(im.tobytes())


for v in vips:
    add_text(f"h{v['rank']}", "@" + v["handle"], features=HANDLE_FEATURES)
add_text("owner", "@exitcode0dev", features=HANDLE_FEATURES)
add_text("intro", "every light is one of you", weight=750)
for key, s in [("c0", "BASE CAMP"), ("c1", "SWITCHBACKS"), ("c2", "THE RIDGE"),
               ("c3", "SUMMIT PUSH"), ("c4", "BY THE FIRE")]:
    add_text(key, s, weight=700, tracking=0.22)
add_text("followers", "FOLLOWERS", weight=800, tracking=0.34)
add_text("thanks", "thank you", weight=900)
add_text("climb", "for climbing with me", weight=700)
add_text("next", "see you at the next summit", weight=600)
add_text("count", "150 FOLLOWERS", weight=800, tracking=0.2)
add_text("inner", "THE INNER CIRCLE", weight=800, tracking=0.24)

with open(os.path.join(OUT, "text.bin"), "wb") as f:
    f.write(blob)
with open(os.path.join(OUT, "text.idx"), "w") as f:
    for name, W, H, off, pad, base, adv in entries:
        f.write(f"{name} {W} {H} {off} {pad} {base} {adv:.2f}\n")

# ---------------------------------------------------------------- hero frame layout
# Screen space, 1920x1080, y down. Two clean rings: Mikael in the middle with rank 1 beside him,
# ranks 2..12 on the inner ring, everyone else on the outer one, all of them named.
# show.h holds the same centre and ring sizes.
CX, CY = 960.0, 526.0
RING1 = (556.0, 240.0)
RING2 = (840.0, 422.0)
INNER = sum(1 for v in vips if v["inner_circle"])
assert [v["rank"] for v in vips if v["inner_circle"]] == list(range(1, INNER + 1)), "inner circle must be ranks 1..N"
assert INNER == 12, "timeline.h expects an inner circle of 12"
OWNER = (850.0, CY, 184, 38)  # x, y, diameter, name size
FIRST = (1098.0, CY, 150, 36)
MARGIN = 64
INNER_SIZE = (114, 31)  # diameter, name size
OUTER_SIZE = (92, 26)
GLASS_MARGIN = 34  # a lantern may come nearer the edge than any lettering


def handle_width(i, fpx):
    return text_width("@" + vips[i - 1]["handle"] if i else "@exitcode0dev", fpx, 800, HANDLE_FEATURES)


def boxes(i, x, y, d, fpx):
    """the rectangles a lantern really covers: cap and glass, then the wider name tag under it"""
    w = handle_width(i, fpx) / 2 + 0.36 * fpx
    ty = y + d * 0.5 + fpx * 0.95 + 6 if i == 0 else y + d * 0.59 + fpx * 0.68
    return [(x - d * 0.55, y - d * 0.66, x + d * 0.55, y + d * 0.60), (x - w, ty - fpx * 0.66, x + w, ty + fpx * 0.66)]


def inter(a, b, gap):
    """how badly two rectangles collide, in pixels of the shallower axis (0 when clear)"""
    w = min(a[2], b[2]) - max(a[0], b[0]) + gap
    if w <= 0:
        return 0.0
    h = min(a[3], b[3]) - max(a[1], b[1]) + gap
    return min(w, h) if h > 0 else 0.0


def spread(radii, n, start):
    """n angles at equal steps along the ellipse, clockwise from `start`"""
    a, b = radii
    steps = 3000
    ang = [start + math.tau * i / steps for i in range(steps + 1)]
    run = [0.0]
    for i in range(steps):
        m = (ang[i] + ang[i + 1]) / 2
        run.append(run[-1] + math.hypot(a * math.sin(m), b * math.cos(m)))
    out, j = [], 0
    for k in range(n):
        want = run[-1] * k / n
        while run[j] < want:
            j += 1
        out.append(ang[j])
    return out


def anneal(seed, steps):
    rng = random.Random(seed)
    ids = list(range(2, NVIP + 1))
    radii = {i: RING1 if i <= INNER else RING2 for i in ids}
    size = {i: INNER_SIZE if i <= INNER else OUTER_SIZE for i in ids}
    base = {}
    for group, start in ((ids[:INNER - 1], -math.pi / 2), (ids[INNER - 1:], -math.pi / 2 + 0.15)):
        for i, a in zip(group, spread(radii[group[0]], len(group), start)):
            base[i] = a
    state = {i: (base[i], 0.0) for i in ids}  # angle, push in or out

    def where(i, st):
        a, push = st
        rx, ry = radii[i]
        return CX + (rx + push) * math.cos(a), CY + (ry + push * 0.6) * math.sin(a)

    def at(i, st):
        x, y = where(i, st)
        return boxes(i, x, y, *size[i])

    rects = {0: boxes(0, *OWNER), 1: boxes(1, *FIRST)}
    for i in ids:
        rects[i] = at(i, state[i])

    def cost(i, st, rs):
        hard = 0.0
        for part, b in enumerate(rs):
            m = MARGIN if part else GLASS_MARGIN
            hard += max(0, m - b[0]) + max(0, b[2] - (1920 - m)) + max(0, m - b[1]) + max(0, b[3] - (1080 - m))
            for j, other in rects.items():
                if j != i:
                    for c in other:
                        hard += inter(b, c, 6)
        soft = abs(st[0] - base[i]) * 8 + abs(st[1]) * 0.05
        return hard * 3 + soft, hard

    for step in range(steps):
        u = step / steps
        i = rng.choice(ids)
        old = cost(i, state[i], rects[i])[0]
        a = state[i][0] + rng.gauss(0, 0.07 * (1 - u) + 0.004)
        push = state[i][1] + rng.gauss(0, 14 * (1 - u) + 0.8)
        limit = 24 if i <= INNER else 30
        st = (min(base[i] + 0.20, max(base[i] - 0.20, a)), min(limit, max(-limit, push)))
        rs = at(i, st)
        new = cost(i, st, rs)[0]
        if new <= old or rng.random() < math.exp((old - new) / (0.05 + 20 * (1 - u) ** 3)):
            state[i], rects[i] = st, rs
    bad = sum(cost(i, state[i], rects[i])[1] for i in ids)
    return bad, {i: (*where(i, state[i]), *size[i]) for i in ids}


best = None
for seed in range(6):
    bad, pos = anneal(seed % 3, 40000 if seed < 3 else 80000)
    print(f"layout seed {seed}: violation {bad:.1f}", flush=True)
    if best is None or bad < best[0]:
        best = (bad, pos)
    if bad < 1.0:  # under a pixel in total: nothing a viewer could see
        break
bad, pos = best
assert bad < 1.0, f"could not set out both rings cleanly (violation {bad:.1f})"
layout = {0: OWNER, 1: FIRST, **pos}

with open(os.path.join(OUT, "layout.txt"), "w") as f:
    for r in sorted(layout):
        x, y, d, fpx = layout[r]
        f.write(f"{r} {x:.1f} {y:.1f} {d} {fpx}\n")

# the rest of the 150: points of light in the corners and gaps, never touching anyone
LIGHTS = 150 - NVIP
vip_boxes = [b for r, v in layout.items() for b in boxes(r, *v)]
rng = random.Random(20261207)
spots = []
for _ in range(200000):
    if len(spots) >= LIGHTS:
        break
    x, y, d = rng.uniform(40, 1880), rng.uniform(40, 1040), rng.uniform(5.0, 9.5)
    b = (x - d, y - d, x + d, y + d)
    if any(inter(b, v, 10) for v in vip_boxes) or any(math.hypot(x - s[0], y - s[1]) < 46 for s in spots):
        continue
    spots.append((x, y, d))
with open(os.path.join(OUT, "crowd.txt"), "w") as f:
    for x, y, d in spots:
        f.write(f"{x:.0f} {y:.0f} {d:.1f}\n")
print(f"lights placed in the final frame: {len(spots)} of {LIGHTS}")

for n in notes:
    print("note:", n)
print(f"avatars: 1 owner + {NVIP} VIPs + {len(crowd)} crowd; texts: {len(entries)}")

# ---------------------------------------------------------------- optional flat preview
if "--preview" in sys.argv:
    path = sys.argv[sys.argv.index("--preview") + 1]
    im = Image.new("RGB", (1920, 1080), (9, 13, 28))
    d_ = ImageDraw.Draw(im)
    for rx, ry in (RING1, RING2):
        d_.ellipse((CX - rx, CY - ry, CX + rx, CY + ry), outline=(120, 100, 50))

    def disc(a, x, y, d):
        d = int(d)
        m = Image.new("L", (d * 4, d * 4), 0)
        ImageDraw.Draw(m).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
        im.paste(a.resize((d, d), Image.LANCZOS), (int(x - d / 2), int(y - d / 2)), m.resize((d, d), Image.LANCZOS))

    for x, y, d in spots:
        d_.ellipse((x - d / 2, y - d / 2, x + d / 2, y + d / 2), fill=(255, 190, 90))
    for r, (x, y, d, fpx) in layout.items():
        disc(avatars[r], x, y, d)
        d_.text((x, boxes(r, x, y, d, fpx)[1][1] + 4), "@" + (vips[r - 1]["handle"] if r else "exitcode0dev"),
                font=font(fpx), fill=(255, 255, 255), anchor="ma", features=HANDLE_FEATURES)
    im.save(path)
