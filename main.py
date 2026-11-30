#!/usr/bin/env python3
"""Sunny the Golden Pup — a cute golden-retriever puppy portrait.

Draws the entry image with PIL vector shapes only (no embedded image data)
and writes it to /output/entry.png (1024x1024 PNG, deterministic).

Composition: one golden-retriever puppy, face filling most of the frame,
huge glossy dark eyes with white catchlights, pink tongue out in a happy
pant, floppy ears, soft cream-gold fur, sitting in a sunny meadow with a
few soft-focus flowers and a butterfly near one ear. Warm morning light,
gentle vignette. No text, no caption, no watermark, no border.

Stdlib + Pillow only. Deterministic: fixed seed, fixed draw order.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

W = 1024            # final size
S = 2               # supersample factor (draw at 2048, downscale)
C = W * S           # canvas size

SEED = 42
rng = random.Random(SEED)

# ---------------------------------------------------------------- palette
SKY_TOP = (253, 243, 216)
SKY_MID = (240, 236, 196)
SKY_LOW = (214, 226, 170)
GRASS_TOP = (168, 198, 134)
GRASS_BOT = (122, 165, 92)
FUR = (242, 213, 160)        # cream-gold base
FUR_DARK = (217, 168, 95)    # ear / shading gold
FUR_DEEP = (198, 143, 61)    # deepest ear gold
FUR_LIGHT = (251, 239, 210)  # muzzle / forehead highlight
FUR_CREAM = (247, 226, 184)
EYE = (26, 18, 16)
NOSE = (43, 35, 32)
MOUTH = (58, 32, 34)
TONGUE = (232, 122, 138)
TONGUE_DARK = (214, 96, 116)
BUTTERFLY = (240, 164, 74)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(size, stops):
    """Vertical gradient image. stops: list of (pos 0..1, rgb)."""
    img = Image.new("RGB", (1, size))
    px = img.load()
    for y in range(size):
        t = y / max(1, size - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                px[0, y] = lerp(c0, c1, f)
                break
        else:
            px[0, y] = stops[-1][1]
    return img.resize((size, size))


def soft_disc(layer, cx, cy, r, color, alpha):
    """Soft-edged filled disc on an RGBA layer."""
    d = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(d)
    dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    d = d.filter(ImageFilter.GaussianBlur(r * 0.45))
    layer.alpha_composite(d)


def petal(draw, cx, cy, length, width, angle_deg, color):
    """One ellipse petal rotated around (cx, cy)."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for t in range(0, 361, 12):
        th = math.radians(t)
        x = math.cos(th) * length
        y = math.sin(th) * width
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    draw.polygon(pts, fill=color)


def daisy(draw, cx, cy, r, white=(255, 255, 255), center=(250, 200, 60)):
    for k in range(8):
        petal(draw, cx, cy, r, r * 0.38, k * 45, white)
    draw.ellipse([cx - r * 0.34, cy - r * 0.34, cx + r * 0.34, cy + r * 0.34],
                 fill=center)


def flower_blob(draw, cx, cy, r, color):
    """Soft 5-petal flower (drawn on a layer that gets blurred later)."""
    for k in range(5):
        petal(draw, cx, cy, r, r * 0.55, k * 72 + 12, color)
    draw.ellipse([cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3],
                 fill=(250, 200, 90))


# ---------------------------------------------------------------- background
def make_background():
    bg = vgrad(C, [(0.0, SKY_TOP), (0.45, SKY_MID), (0.62, SKY_LOW),
                   (0.72, GRASS_TOP), (1.0, GRASS_BOT)])
    bg = bg.convert("RGBA")

    # warm sun glow, upper right
    glow = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    soft_disc(glow, int(C * 0.80), int(C * 0.16), int(C * 0.34),
              (255, 244, 190), 150)
    soft_disc(glow, int(C * 0.80), int(C * 0.16), int(C * 0.16),
              (255, 250, 220), 170)
    bg.alpha_composite(glow)

    # soft-focus bokeh circles in the sky
    bok = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bok)
    for (bx, by, br, col, al) in [
            (0.12, 0.14, 0.045, (255, 255, 255), 70),
            (0.30, 0.08, 0.030, (255, 246, 200), 90),
            (0.55, 0.05, 0.055, (255, 255, 255), 55),
            (0.90, 0.38, 0.040, (255, 244, 190), 80),
            (0.06, 0.42, 0.035, (255, 255, 255), 60),
            (0.94, 0.10, 0.028, (255, 250, 210), 90)]:
        bd.ellipse([C * (bx - br), C * (by - br), C * (bx + br), C * (by + br)],
                   fill=col + (al,))
    bok = bok.filter(ImageFilter.GaussianBlur(C * 0.012))
    bg.alpha_composite(bok)

    # meadow flowers, soft focus (blurred layer)
    fl = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    flower_blob(fd, int(C * 0.10), int(C * 0.86), int(C * 0.040), (255, 255, 255))
    flower_blob(fd, int(C * 0.90), int(C * 0.82), int(C * 0.036), (186, 148, 214))
    flower_blob(fd, int(C * 0.05), int(C * 0.66), int(C * 0.028), (255, 255, 255))
    flower_blob(fd, int(C * 0.96), int(C * 0.62), int(C * 0.026), (244, 170, 200))
    flower_blob(fd, int(C * 0.16), int(C * 0.97), int(C * 0.032), (186, 148, 214))
    flower_blob(fd, int(C * 0.84), int(C * 0.96), int(C * 0.034), (255, 255, 255))
    flower_blob(fd, int(C * 0.70), int(C * 0.90), int(C * 0.024), (244, 170, 200))
    fl = fl.filter(ImageFilter.GaussianBlur(C * 0.010))
    bg.alpha_composite(fl)

    # crisp daisies at the very bottom corners (in focus, foreground)
    fg = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    fd2 = ImageDraw.Draw(fg)
    daisy(fd2, int(C * 0.085), int(C * 0.945), int(C * 0.032))
    daisy(fd2, int(C * 0.925), int(C * 0.925), int(C * 0.028))
    daisy(fd2, int(C * 0.045), int(C * 0.80), int(C * 0.022))
    bg.alpha_composite(fg)
    return bg


# ---------------------------------------------------------------- puppy
def fur_strokes(draw, cx, cy, rx, ry, n, color, length, width, alpha=255):
    """Short fluffy strokes ringing an ellipse (deterministic)."""
    for _ in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        x = cx + math.cos(ang) * rx
        y = cy + math.sin(ang) * ry
        a2 = ang + rng.uniform(-0.25, 0.25)
        ln = rng.uniform(length * 0.6, length * 1.4)
        x2 = x + math.cos(a2) * ln
        y2 = y + math.sin(a2) * ln
        draw.line([x, y, x2, y2], fill=color + (alpha,),
                  width=max(2, int(width)))


def draw_eye(draw, cx, cy, rx, ry):
    # soft socket shadow
    draw.ellipse([cx - rx * 1.18, cy - ry * 1.12, cx + rx * 1.18, cy + ry * 1.12],
                 fill=(226, 190, 138, 255))
    # dark glossy eyeball
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=EYE + (255,))
    # warm brown rim light, lower half
    draw.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=25, end=155,
             fill=(96, 58, 34, 255), width=max(3, int(rx * 0.09)))
    # big white catchlight, upper left
    draw.ellipse([cx - rx * 0.52, cy - ry * 0.62, cx - rx * 0.02, cy - ry * 0.12],
                 fill=(255, 255, 255, 255))
    # small secondary catchlight, lower right
    draw.ellipse([cx + rx * 0.30, cy + ry * 0.28, cx + rx * 0.58, cy + ry * 0.56],
                 fill=(255, 255, 255, 235))
    # tiny sparkle
    draw.ellipse([cx - rx * 0.30, cy - ry * 0.40, cx - rx * 0.12, cy - ry * 0.22],
                 fill=(255, 255, 255, 255))


def draw_butterfly(draw, cx, cy, s, flip=False):
    """Small orange butterfly near the left ear."""
    d = -1 if flip else 1
    # wings: two rounded petals each side
    for side in (-1, 1):
        wx = cx + side * s * 0.55 * d
        petal(draw, wx, cy - s * 0.42, s * 0.72, s * 0.42, side * 28, BUTTERFLY)
        petal(draw, wx, cy + s * 0.42, s * 0.55, s * 0.34, side * -24,
              (236, 150, 66))
    # wing spots
    for (sx, sy) in [(-0.55, -0.55), (-0.85, -0.25), (0.55, -0.55), (0.85, -0.25),
                     (-0.5, 0.45), (0.5, 0.45)]:
        draw.ellipse([cx + sx * s - s * 0.07, cy + sy * s - s * 0.07,
                      cx + sx * s + s * 0.07, cy + sy * s + s * 0.07],
                     fill=(52, 36, 28, 255))
    # body + antennae
    draw.ellipse([cx - s * 0.09, cy - s * 0.62, cx + s * 0.09, cy + s * 0.62],
                 fill=(52, 36, 28, 255))
    draw.line([cx, cy - s * 0.60, cx - s * 0.22, cy - s * 0.95],
              fill=(52, 36, 28, 255), width=max(2, int(s * 0.05)))
    draw.line([cx, cy - s * 0.60, cx + s * 0.22, cy - s * 0.95],
              fill=(52, 36, 28, 255), width=max(2, int(s * 0.05)))


def make_puppy():
    """Puppy (head + ears + chest) on a transparent layer, slight tilt."""
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = C // 2
    hy = int(C * 0.44)          # head centre y
    hrx = int(C * 0.335)        # head radius x
    hry = int(C * 0.315)        # head radius y

    # ---- chest / body (bottom, goes off-frame)
    d.rounded_rectangle([cx - int(C * 0.30), int(C * 0.72),
                         cx + int(C * 0.30), int(C * 1.02)],
                        radius=int(C * 0.16), fill=FUR_CREAM + (255,))
    # chest shading strokes
    fur_strokes(d, cx, int(C * 0.80), int(C * 0.28), int(C * 0.10),
                90, FUR, int(C * 0.012), 4, 90)

    # ---- floppy ears (behind the head): tapered, rounded at the bottom
    for side in (-1, 1):
        ex = cx + side * int(C * 0.315)
        ey = int(C * 0.47)
        ear = Image.new("RGBA", (C, C), (0, 0, 0, 0))
        ed = ImageDraw.Draw(ear)
        # tall ellipse = floppy ear with a rounded tip
        ed.ellipse([ex - int(C * 0.088), ey - int(C * 0.17),
                    ex + int(C * 0.088), ey + int(C * 0.24)],
                   fill=FUR_DARK + (255,))
        # soft inner-ear shading
        ed.ellipse([ex - int(C * 0.055), ey - int(C * 0.09),
                    ex + int(C * 0.055), ey + int(C * 0.19)],
                   fill=FUR_DEEP + (130,))
        ear = ear.rotate(side * -14, center=(ex, ey), resample=Image.BICUBIC)
        layer.alpha_composite(ear)
    # ear fur fringe
    fur_strokes(d, cx - int(C * 0.36), int(C * 0.62), int(C * 0.06),
                int(C * 0.14), 50, FUR_DARK, int(C * 0.014), 4, 150)
    fur_strokes(d, cx + int(C * 0.36), int(C * 0.62), int(C * 0.06),
                int(C * 0.14), 50, FUR_DARK, int(C * 0.014), 4, 150)

    # ---- head
    d.ellipse([cx - hrx, hy - hry, cx + hrx, hy + hry], fill=FUR + (255,))
    # fluffy rim around the head (short, soft strokes)
    fur_strokes(d, cx, hy, hrx, hry, 300, FUR, int(C * 0.013), 5, 150)
    fur_strokes(d, cx, hy, hrx, hry, 140, FUR_LIGHT, int(C * 0.009), 4, 110)
    # soft forehead glow (blurred, not a hard blob)
    soft_disc(layer, cx, hy - int(C * 0.17), int(C * 0.13),
              FUR_LIGHT, 70)
    # cheek fur tufts
    fur_strokes(d, cx - int(C * 0.24), hy + int(C * 0.10), int(C * 0.07),
                int(C * 0.05), 40, FUR_LIGHT, int(C * 0.018), 4, 140)
    fur_strokes(d, cx + int(C * 0.24), hy + int(C * 0.10), int(C * 0.07),
                int(C * 0.05), 40, FUR_LIGHT, int(C * 0.018), 4, 140)

    # ---- muzzle (lighter, two cheek bumps)
    mx, my = cx, hy + int(C * 0.115)
    d.ellipse([mx - int(C * 0.16), my - int(C * 0.075),
               mx + int(C * 0.16), my + int(C * 0.095)],
              fill=FUR_LIGHT + (255,))
    # subtle pink blush
    d.ellipse([mx - int(C * 0.175), my + int(C * 0.015),
               mx - int(C * 0.09), my + int(C * 0.055)],
              fill=(235, 110, 130, 115))
    d.ellipse([mx + int(C * 0.09), my + int(C * 0.015),
               mx + int(C * 0.175), my + int(C * 0.055)],
              fill=(235, 110, 130, 115))

    # ---- eyes (upper third of the head)
    ey_y = hy - int(C * 0.075)
    ex_off = int(C * 0.135)
    erx, ery = int(C * 0.052), int(C * 0.058)
    draw_eye(d, cx - ex_off, ey_y, erx, ery)
    draw_eye(d, cx + ex_off, ey_y, erx, ery)

    # ---- nose (big, round)
    ny = my - int(C * 0.045)
    nw = int(C * 0.075)
    nh = int(C * 0.052)
    d.polygon([(cx - nw, ny - nh * 0.4), (cx + nw, ny - nh * 0.4),
               (cx + nw * 0.55, ny + nh), (cx - nw * 0.55, ny + nh)],
              fill=NOSE + (255,))
    d.ellipse([cx - nw, ny - nh, cx + nw, ny + nh * 0.55],
              fill=NOSE + (255,))
    # nostrils
    d.ellipse([cx - nw * 0.72, ny - nh * 0.1, cx - nw * 0.28, ny + nh * 0.35],
              fill=(12, 8, 8, 255))
    d.ellipse([cx + nw * 0.28, ny - nh * 0.1, cx + nw * 0.72, ny + nh * 0.35],
              fill=(12, 8, 8, 255))
    # nose shine
    d.ellipse([cx - nw * 0.55, ny - nh * 0.72, cx - nw * 0.05, ny - nh * 0.22],
              fill=(255, 255, 255, 235))

    # ---- happy open mouth + tongue
    mouth_y = my + int(C * 0.075)
    mw = int(C * 0.145)
    mh = int(C * 0.075)
    d.pieslice([cx - mw, mouth_y - mh, cx + mw, mouth_y + mh],
               start=0, end=180, fill=MOUTH + (255,))
    # tongue: rounded, hanging out of the mouth
    tw = int(C * 0.056)
    ty0 = mouth_y - int(C * 0.01)
    ty1 = mouth_y + int(C * 0.105)
    d.rounded_rectangle([cx - tw, ty0, cx + tw, ty1],
                        radius=tw, fill=TONGUE + (255,))
    d.line([cx, ty0 + int(C * 0.015), cx, ty1 - int(C * 0.02)],
           fill=TONGUE_DARK + (255,), width=max(3, int(C * 0.004)))
    # smile lines from nose down to mouth corners
    d.line([cx, ny + nh, cx, mouth_y - int(C * 0.01)],
           fill=(120, 84, 60, 255), width=max(3, int(C * 0.005)))
    d.arc([cx - mw, mouth_y - mh, cx, mouth_y + mh], start=90, end=180,
          fill=(120, 84, 60, 255), width=max(3, int(C * 0.005)))
    d.arc([cx, mouth_y - mh, cx + mw, mouth_y + mh], start=0, end=90,
          fill=(120, 84, 60, 255), width=max(3, int(C * 0.005)))

    # ---- whiskers
    for side in (-1, 1):
        for k, (wy, wlen, wang) in enumerate([
                (my + int(C * 0.01), int(C * 0.13), -14),
                (my + int(C * 0.035), int(C * 0.14), -4),
                (my + int(C * 0.06), int(C * 0.12), 8)]):
            x0 = cx + side * int(C * 0.16)
            x1 = x0 + side * wlen
            y1 = wy + int(wlen * math.tan(math.radians(wang)))
            d.line([x0, wy, x1, y1], fill=(255, 250, 240, 170),
                   width=max(2, int(C * 0.002)))

    # ---- butterfly near the left ear
    draw_butterfly(d, int(C * 0.135), int(C * 0.30), int(C * 0.032))

    # slight head tilt: rotate whole puppy layer about the head centre
    return layer.rotate(-4, center=(cx, hy), resample=Image.BICUBIC)


# ---------------------------------------------------------------- compose
def foreground_grass():
    """A few crisp grass blades along the bottom edge (in focus)."""
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(150):
        x = rng.uniform(0, C)
        y = C
        h = rng.uniform(C * 0.012, C * 0.042)
        lean = rng.uniform(-C * 0.018, C * 0.018)
        col = (96, 138, 66, 255) if rng.random() < 0.5 else (70, 112, 52, 255)
        d.line([x, y, x + lean, y - h], fill=col, width=max(2, int(C * 0.003)))
    return layer


def vignette():
    vig = Image.new("L", (C, C), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-C * 0.25, -C * 0.25, C * 1.25, C * 1.25], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(C * 0.16))
    dark = Image.new("RGBA", (C, C), (60, 40, 20, 0))
    dark.putalpha(Image.eval(vig, lambda v: 255 - v).point(lambda v: v // 4))
    return dark


def build():
    img = make_background()
    img.alpha_composite(make_puppy())
    img.alpha_composite(foreground_grass())
    # warm morning light wash, top
    wash = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    soft_disc(wash, int(C * 0.78), int(C * 0.10), int(C * 0.42),
              (255, 240, 180), 46)
    img.alpha_composite(wash)
    img.alpha_composite(vignette())
    return img.convert("RGB").resize((W, W), Image.LANCZOS)


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    outdir = os.path.dirname(out)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    img = build()
    img.save(out, format="PNG", optimize=True)
    print("wrote", out, img.size, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    sys.exit(main())
