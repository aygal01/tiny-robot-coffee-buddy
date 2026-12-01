#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — make.fun art jam entry.

Renders one square PNG (1024x1024) of the cutest tiny robot buddy holding
a cup of coffee, to /output/entry.png.

Pure Pillow vector-style drawing, fully deterministic: no randomness, no
network, no time dependence. Drawn at 4x supersampling and downscaled with
LANCZOS for clean, confident edges that read at icon size.

Run:  python3 main.py            (writes /output/entry.png)
       python3 main.py out.png   (writes to the given path instead)
"""

import math
import os
import sys

from PIL import Image, ImageDraw

SIZE = 1024          # final square size
SS = 4               # supersampling factor
W = SIZE * SS        # working canvas size

# ---------------------------------------------------------------- palette ---
# Warm, cozy indie-game palette.
CREAM_BG_TOP = (255, 243, 220)
CREAM_BG_BOT = (255, 217, 168)
GLOW = (255, 251, 239)
BODY = (255, 253, 246)          # robot shell, warm white
BODY_OUTLINE = (201, 123, 74)   # warm taupe outline
BELLY = (255, 233, 200)
ACCENT = (232, 96, 60)          # terracotta mug / antenna heart
ACCENT_DARK = (194, 74, 40)
ACCENT_SOFT = (240, 138, 75)
COFFEE = (107, 58, 31)
COFFEE_LIGHT = (150, 96, 52)
INK = (58, 42, 34)              # eyes / smile
BLUSH = (255, 158, 122)
WHITE = (255, 255, 255)
SHADOW = (146, 94, 52)
SPARKLE = (255, 196, 120)


def s(v):
    """Scale a 1024-space coordinate to the supersampled canvas."""
    return int(round(v * SS))


class Painter:
    """Thin wrapper so all drawing is expressed in 1024-space coords."""

    def __init__(self):
        self.img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse([s(v) for v in box], fill=fill, outline=outline,
                       width=max(1, s(width)))

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        self.d.rounded_rectangle([s(v) for v in box], radius=s(radius),
                                 fill=fill, outline=outline,
                                 width=max(1, s(width)))

    def line(self, points, fill, width):
        self.d.line([(s(x), s(y)) for x, y in points], fill=fill,
                    width=max(1, s(width)), joint="curve")

    def arc(self, box, start, end, fill, width):
        self.d.arc([s(v) for v in box], start, end, fill=fill,
                   width=max(1, s(width)))

    def polygon(self, points, fill=None, outline=None):
        self.d.polygon([(s(x), s(y)) for x, y in points], fill=fill,
                       outline=outline)

    def pieslice(self, box, start, end, fill=None):
        self.d.pieslice([s(v) for v in box], start, end, fill=fill)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def draw_background(p):
    """Warm vertical gradient + soft radial glow behind the robot."""
    # Vertical gradient, built as a tiny strip and stretched (deterministic).
    strip = Image.new("RGB", (1, 256))
    px = strip.load()
    for y in range(256):
        px[0, y] = lerp(CREAM_BG_TOP, CREAM_BG_BOT, y / 255.0)
    bg = strip.resize((W, W))
    p.img = Image.alpha_composite(
        bg.convert("RGBA"),
        Image.new("RGBA", (W, W), (0, 0, 0, 0)))
    p.d = ImageDraw.Draw(p.img, "RGBA")

    # Soft radial glow: a smooth computed alpha mask (no banding rings).
    n = 256
    mask = Image.new("L", (n, n), 0)
    px = mask.load()
    mcx, mcy = n * 512 / 1024, n * 470 / 1024
    mr = n * 430 / 1024
    for yy in range(n):
        for xx in range(n):
            d = math.hypot(xx - mcx, yy - mcy) / mr
            if d < 1.0:
                px[xx, yy] = int(34 * (1.0 - d) ** 1.6)
    mask = mask.resize((W, W), Image.BICUBIC)
    glow_img = Image.new("RGBA", (W, W), GLOW + (255,))
    p.img = Image.composite(glow_img, p.img, mask)
    p.d = ImageDraw.Draw(p.img, "RGBA")

    # A few faint warm bokeh dots, kept far from the subject.
    for (x, y, r, a) in [(150, 180, 26, 46), (880, 150, 20, 40),
                         (905, 830, 30, 38), (120, 850, 22, 36),
                         (830, 300, 14, 44), (180, 420, 12, 40)]:
        p.ellipse((x - r, y - r, x + r, y + r), fill=SPARKLE + (a,))


def draw_sparkle(p, cx, cy, r, color, alpha):
    """A tiny four-point star sparkle."""
    pts = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
           (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
           (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
           (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)]
    p.polygon(pts, fill=color + (alpha,))


def draw_heart(p, cx, cy, size, fill):
    """A simple heart centred at (cx, cy), `size` = half-width."""
    r = size * 0.55
    p.ellipse((cx - size, cy - size * 0.75, cx - size + 2 * r,
               cy - size * 0.75 + 2 * r), fill=fill)
    p.ellipse((cx + size - 2 * r, cy - size * 0.75, cx + size,
               cy - size * 0.75 + 2 * r), fill=fill)
    p.polygon([(cx - size, cy - size * 0.25),
               (cx + size, cy - size * 0.25),
               (cx, cy + size)], fill=fill)


def draw_robot(p):
    """The tiny robot buddy: big round body, warm face, cup in both hands."""
    # Ground shadow.
    p.ellipse((262, 868, 762, 916), fill=SHADOW + (52,))

    # Feet peeking out under the body.
    for fx in (390, 634):
        p.ellipse((fx - 64, 828, fx + 64, 896), fill=ACCENT_SOFT,
                  outline=BODY_OUTLINE, width=7)

    # Antenna: thin stem + glowing heart tip.
    p.line([(512, 272), (512, 178)], fill=BODY_OUTLINE, width=13)
    p.ellipse((484, 128, 540, 184), fill=ACCENT + (255,))
    draw_heart(p, 512, 152, 26, WHITE + (235,))

    # Side ears / bolts.
    for ex in (226, 798):
        p.ellipse((ex - 34, 396, ex + 34, 464), fill=ACCENT_SOFT,
                  outline=BODY_OUTLINE, width=7)
        p.ellipse((ex - 15, 415, ex + 15, 445), fill=WHITE + (220,))

    # Main body: one big friendly rounded shell.
    p.rrect((238, 250, 786, 856), radius=195, fill=BODY,
            outline=BODY_OUTLINE, width=8)

    # Soft top-left sheen so the shell reads round, not flat.
    sheen = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.ellipse([s(300), s(290), s(470), s(420)], fill=WHITE + (70,))
    p.img = Image.alpha_composite(p.img, sheen)
    p.d = ImageDraw.Draw(p.img, "RGBA")

    # Belly panel (mostly hidden behind the cup, edges peeking out).
    p.rrect((330, 618, 694, 824), radius=64, fill=BELLY)

    # --- face: big warm eyes, blush, happy smile -------------------------
    for ex in (410, 614):
        # Eye: tall dark oval.
        p.ellipse((ex - 40, 392, ex + 40, 500), fill=INK)
        # Big upper-left highlight + tiny lower sparkle.
        p.ellipse((ex - 24, 408, ex + 2, 434), fill=WHITE)
        p.ellipse((ex + 12, 456, ex + 26, 470), fill=WHITE + (230,))

    # Rosy cheeks.
    for cx in (322, 702):
        p.ellipse((cx - 44, 516, cx + 44, 566), fill=BLUSH + (200,))

    # Open happy smile.
    p.arc((452, 522, 572, 612), 15, 165, fill=INK, width=12)

    # --- arms + coffee cup, held with both hands -------------------------
    # Arms: thick rounded strokes from the body sides to the cup.
    for (x0, x1) in ((302, 436), (722, 588)):
        p.line([(x0, 648), ((x0 + x1) // 2, 700), (x1, 724)],
               fill=BODY_OUTLINE, width=58)
        p.line([(x0, 648), ((x0 + x1) // 2, 700), (x1, 724)],
               fill=BODY, width=42)

    # Mug handle (right side), drawn before the mug body edge overlaps it.
    p.arc((566, 676, 676, 782), -75, 75, fill=ACCENT_DARK, width=24)

    # Mug body.
    p.rrect((412, 636, 612, 806), radius=38, fill=ACCENT,
            outline=ACCENT_DARK, width=8)
    # Cream band with a little heart on the mug.
    p.rrect((412, 700, 612, 752), radius=18, fill=(255, 244, 224))
    draw_heart(p, 512, 726, 17, ACCENT)

    # Coffee surface seen from above.
    p.ellipse((426, 636, 598, 668), fill=COFFEE)
    p.ellipse((452, 642, 572, 662), fill=COFFEE_LIGHT)

    # Mitten hands gripping the cup sides, in front of the mug.
    for hx in (424, 600):
        p.ellipse((hx - 34, 692, hx + 34, 760), fill=BODY,
                  outline=BODY_OUTLINE, width=7)

    # Steam: two short gentle wisps rising from the coffee, kept in the
    # gap between cup and smile so they never touch the eyes or mouth.
    for (bx, ex, phase) in ((452, 434, 0.0), (572, 590, 1.6)):
        pts = []
        for i in range(31):
            t = i / 30.0
            y = 636 - t * 82
            x = bx + (ex - bx) * t + 8 * math.sin(t * 5.0 + phase) * t
            pts.append((x, y))
        p.line(pts, fill=WHITE + (175,), width=9)

    # Small floating hearts + sparkles for warmth (clear of the body).
    draw_heart(p, 860, 350, 14, (255, 120, 110, 220))
    draw_heart(p, 150, 330, 11, (255, 120, 110, 190))
    draw_sparkle(p, 872, 520, 16, SPARKLE, 200)
    draw_sparkle(p, 150, 600, 13, SPARKLE, 180)
    draw_sparkle(p, 690, 180, 12, SPARKLE, 170)


def render():
    """Render the picture and return the final 1024x1024 RGB image."""
    p = Painter()
    draw_background(p)
    draw_robot(p)
    img = p.img.resize((SIZE, SIZE), Image.LANCZOS)
    return img.convert("RGB")


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    img = render()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    print(f"wrote {out} ({img.size[0]}x{img.size[1]})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
