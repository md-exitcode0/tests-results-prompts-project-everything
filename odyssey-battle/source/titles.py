"""Title cards as full-frame RGBA overlays. Run with the system python (needs PIL)."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "titles")
F = "/usr/share/fonts/truetype/noto/"
W, H = 1920, 1080
CREAM, GOLD, DIM = (248, 238, 214, 255), (233, 180, 82, 255), (206, 190, 164, 255)


def font(name, size):
    return ImageFont.truetype(F + name + ".ttf", size)


def width(d, s, f, track):
    return sum(d.textlength(c, font=f) for c in s) + track * (len(s) - 1)


def text(d, x, y, s, f, fill, track=0, anchor="l"):
    w = width(d, s, f, track)
    if anchor == "m":
        x -= w / 2
    elif anchor == "r":
        x -= w
    if track == 0:
        d.text((x, y), s, font=f, fill=fill, anchor="ls")
        return w
    for c in s:
        d.text((x, y), c, font=f, fill=fill, anchor="ls")
        x += d.textlength(c, font=f) + track
    return w


def card(name, draw, shade=None):
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw(ImageDraw.Draw(top))
    alpha = top.split()[3]
    glow = alpha.filter(ImageFilter.GaussianBlur(16)).point(lambda a: min(255, int(a * 2.3)))
    tight = alpha.filter(ImageFilter.GaussianBlur(3)).point(lambda a: min(255, int(a * 1.4)))
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shade:
        base.alpha_composite(shade)
    for mask, k in ((glow, .80), (tight, .75)):
        layer = Image.new("RGBA", (W, H), (6, 3, 2, 0))
        layer.putalpha(mask.point(lambda a: int(a * k)))
        base.alpha_composite(layer, (0, 3))
    base.alpha_composite(top)
    base.save(os.path.join(OUT, name + ".png"))


def corner_shade():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((-560, 700, 1180, 1190), fill=185)
    m = m.filter(ImageFilter.GaussianBlur(95))
    layer = Image.new("RGBA", (W, H), (5, 2, 1, 0))
    layer.putalpha(m)
    return layer


def chapter(name, number, title):
    def draw(d):
        x = 118
        text(d, x, 838, number, font("NotoSerifDisplay-Bold", 40), GOLD, 8)
        d.rectangle((x, 860, x + 96, 864), fill=GOLD)
        f = font("NotoSerifDisplay-Bold", 76)
        text(d, x, 944, title, f, CREAM, 5)
    card(name, draw, corner_shade())


def opening(d):
    cx = 330
    text(d, cx, 412, "HOMER’S", font("NotoSerifDisplay-Regular", 46), DIM, 18, "m")
    text(d, cx, 548, "ODYSSEY", font("NotoSerifDisplay-Bold", 106), CREAM, 4, "m")
    d.rectangle((cx - 170, 590, cx + 170, 594), fill=GOLD)
    text(d, cx, 662, "one long battle", font("NotoSerifDisplay-Italic", 46), GOLD, 1, "m")
    cx = 1592
    f = font("NotoSerifDisplay-BoldItalic", 66)
    text(d, cx, 468, "watch what", f, CREAM, 0, "m")
    text(d, cx, 552, "happens to the", f, CREAM, 0, "m")
    text(d, cx, 636, "art style", f, GOLD, 0, "m")


def ending(d):
    cx = 330
    text(d, cx, 520, "ΟΔΥΣΣΕΙΑ", font("NotoSerifDisplay-Bold", 94), CREAM, 4, "m")
    d.rectangle((cx - 170, 562, cx + 170, 566), fill=GOLD)
    text(d, cx, 634, "THE ODYSSEY", font("NotoSerifDisplay-Regular", 42), DIM, 12, "m")
    cx = 1592
    f = font("NotoSerifDisplay-Italic", 50)
    text(d, cx, 488, "drawn, animated", f, CREAM, 0, "m")
    text(d, cx, 556, "and scored", f, CREAM, 0, "m")
    text(d, cx, 630, "entirely in code", font("NotoSerifDisplay-BoldItalic", 52), GOLD, 0, "m")


def main():
    os.makedirs(OUT, exist_ok=True)
    chapter("c1", "I", "THE HORSE")
    chapter("c2", "II", "TROY BURNS")
    chapter("c3", "III", "THE CYCLOPS")
    chapter("c4", "IV", "SCYLLA & CHARYBDIS")
    chapter("c5", "V", "ITHACA")
    chapter("c6", "VI", "TWELVE AXES, ONE ARROW")
    chapter("c7", "VII", "HOME")
    card("t1", opening)
    card("t2", ending)
    print(sorted(os.listdir(OUT)))


main()
