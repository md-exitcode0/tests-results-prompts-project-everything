"""Finish the frames (bloom, grade, vignette, captions) and encode the film.

  uv run --with pillow --with numpy python post.py                 # out/video.mp4 and out/thumbnail.png
  uv run --with pillow --with numpy python post.py --still 0 755   # a few finished frames
"""
import argparse
import os
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import timeline as TL  # noqa: E402

W, H = 1080, 1350
FONT = "/usr/share/fonts/truetype/ubuntu/Ubuntu[wdth,wght].ttf"
WHITE, GOLD, INK = (255, 255, 255, 255), (255, 208, 56, 255), (16, 18, 44, 235)

# words picked out in gold
ACCENT = {"pelican", "bicycle", "flight.", "THAT'S", "wants"}


def font(size):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name("Extra Bold")
    return f


@lru_cache(maxsize=None)
def caption(text):
    lines = text.split("\n")
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    big = len(max(lines, key=len)) < 16
    size = 128 if big else 104
    while max(probe.textlength(s, font=font(size)) for s in lines) > 940:
        size -= 2
    f = font(size)
    lh = int(size * 1.12)
    box = (W, lh * len(lines) + 120)
    top = Image.new("RGBA", box, (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    for i, line in enumerate(lines):
        x = (W - d.textlength(line, font=f)) / 2
        for word in line.split(" "):
            d.text((x, 50 + i * lh + lh * 0.78), word, font=f, anchor="ls", fill=GOLD if word in ACCENT else WHITE,
                   stroke_width=max(size // 15, 5), stroke_fill=INK)
            x += d.textlength(word + " ", font=f)
    alpha = top.split()[3]
    base = Image.new("RGBA", box, (0, 0, 0, 0))
    for radius, k, dy in ((20, 0.75, 8), (6, 0.60, 7)):
        shade = Image.new("RGBA", box, (10, 8, 30, 0))
        shade.putalpha(alpha.filter(ImageFilter.GaussianBlur(radius)).point(lambda a: int(min(255, a * 1.5) * k)))
        base.alpha_composite(shade, (0, dy))
    base.alpha_composite(top)
    return base


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def add_captions(img, t):
    for start, end, text in TL.CAPTIONS:
        if not (start - 0.001 <= t < end):
            continue
        layer = caption(text)
        first = start < 0.1  # the hook is already there on the very first frame
        u = 1.0 if first else min((t - start) / 0.26, 1.0)
        # overshooting pop
        s = 1.0 if u >= 1 else 0.62 + 0.38 * (1 + 2.9 * (u - 1) ** 3 + 1.9 * (u - 1) ** 2)
        a = (1.0 if first else min((t - start) / 0.09, 1.0)) * (1 - smooth(end - 0.12, end, t) if end < TL.DURATION else 1.0)
        if abs(s - 1) > 0.002:
            layer = layer.resize((max(int(layer.width * s), 1), max(int(layer.height * s), 1)), Image.LANCZOS)
        if a < 0.999:
            layer = layer.copy()
            layer.putalpha(layer.split()[3].point(lambda v: int(v * a)))
        cy = 215
        img.alpha_composite(layer, ((W - layer.width) // 2, max(cy - layer.height // 2, 0)))
    return img


@lru_cache(maxsize=None)
def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.72)) ** 2 + ((y - H / 2) / (H * 0.72)) ** 2)
    t = np.clip((r - 0.45) / 0.65, 0, 1)
    return (1 - 0.26 * t * t * (3 - 2 * t))[..., None].astype(np.float32)


def finish(i):
    t = i / TL.FPS
    img = Image.open(os.path.join(HERE, "out", "frames", "f%04d.png" % i)).convert("RGB")
    img = img.filter(ImageFilter.UnsharpMask(radius=1.3, percent=38, threshold=2))
    a = np.asarray(img, np.float32) / 255
    small = np.asarray(img.resize((W // 4, H // 4), Image.BILINEAR), np.float32) / 255
    luma = small @ np.array([0.30, 0.59, 0.11], np.float32)
    hot = small * np.clip((luma - 0.80) / 0.18, 0, 1)[..., None]
    hot = Image.fromarray((hot * 255).astype(np.uint8))
    bloom = 0.0
    for radius, k in ((3, 0.16), (11, 0.22), (32, 0.20)):
        bloom = bloom + k * np.asarray(hot.filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BICUBIC), np.float32) / 255
    a = 1 - (1 - a) * (1 - np.clip(bloom * np.array([1.0, 0.88, 0.74], np.float32), 0, 1))
    # grade: a touch more contrast and colour, warm light against cool shade
    a = a + 0.20 * (a * a * (3 - 2 * a) - a)
    luma = (a @ np.array([0.30, 0.59, 0.11], np.float32))[..., None]
    a = luma + (a - luma) * 1.09
    a = a + luma ** 2 * np.array([0.018, 0.004, -0.016], np.float32) + (1 - luma) ** 3 * np.array([-0.008, 0.000, 0.014], np.float32)
    a = a * vignette()
    # the splash washes over the lens and clears on a new world
    flash = smooth(22.50, 22.70, t) if t < 22.70 else 1 - smooth(22.70, 23.05, t)
    if flash > 0:
        a = a + (np.array([1.0, 0.94, 0.86], np.float32) - a) * (0.96 * flash)
    out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    return add_captions(out, t).convert("RGB")


def raw(i):
    return finish(i).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", nargs="*", type=int)
    ap.add_argument("--out", default=os.path.join(HERE, "out", "video.mp4"))
    a = ap.parse_args()
    if a.still is not None:
        for i in a.still:
            path = os.path.join(HERE, "out", "finished_%04d.png" % i)
            finish(i).save(path)
            print(path)
        return
    total = int(round(TL.DURATION * TL.FPS))
    missing = [i for i in range(total) if not os.path.exists(os.path.join(HERE, "out", "frames", "f%04d.png" % i))]
    if missing:
        sys.exit("missing %d frames, first %d" % (len(missing), missing[0]))
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(TL.FPS), "-i", "-",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
         "-maxrate", "18M", "-bufsize", "36M", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    with Pool(min(os.cpu_count() or 4, 8)) as pool:
        for n, data in enumerate(pool.imap(raw, range(total), chunksize=2)):
            enc.stdin.write(data)
            if n % 150 == 0:
                print("finished", n, flush=True)
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed")
    finish(0).save(os.path.join(HERE, "out", "thumbnail.png"))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
