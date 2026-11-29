"""Generate the 1280x640 social preview banner for the weather-app repository.

Run:  python assets/make_banner.py
Output: assets/banner.png

Palette is taken straight from the app itself (main.py colour constants):
    BG #0f172a   CARD #1e293b   ACCENT #38bdf8   TEXT #e2e8f0   MUTED #94a3b8
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent / "banner.png"

W, H = 1280, 640
S = 2  # supersample factor, then downscale for smooth edges

BG_TOP = (11, 18, 32)
BG_BOTTOM = (15, 33, 55)
CARD = (30, 41, 59)
CARD_EDGE = (51, 65, 85)
ACCENT = (56, 189, 248)
ACCENT_DIM = (14, 165, 233)
TEXT = (226, 232, 240)
MUTED = (148, 163, 184)
SUN = (251, 191, 36)
CLOUD = (226, 232, 240)

FONT_DIR = Path("C:/Windows/Fonts")


def font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        path = FONT_DIR / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


BOLD = ["segoeuib.ttf", "arialbd.ttf"]
SEMI = ["seguisb.ttf", "segoeuib.ttf", "arialbd.ttf"]
REG = ["segoeui.ttf", "arial.ttf"]
MONO = ["consola.ttf", "cour.ttf"]


def vertical_gradient(size: tuple[int, int]) -> Image.Image:
    w, h = size
    base = Image.new("RGB", (1, h))
    px = base.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        t = t ** 0.85
        px[0, y] = tuple(
            round(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3)
        )
    return base.resize((w, h), Image.BILINEAR)


def glow(size: tuple[int, int], center: tuple[int, int], radius: int, colour, alpha=110):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=colour + (alpha,))
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.55))


def draw_spaced(draw: ImageDraw.ImageDraw, xy, text, fnt, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing
    return x


def cloud(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, fill):
    """A soft three-bump cloud with a flat base."""
    r1, r2, r3 = 46 * scale, 62 * scale, 44 * scale
    draw.ellipse((cx - r1 * 2.1, cy - r1 * 0.9, cx - r1 * 0.1, cy + r1 * 1.1), fill=fill)
    draw.ellipse((cx - r2, cy - r2 * 1.35, cx + r2 * 0.5, cy + r2 * 0.5), fill=fill)
    draw.ellipse((cx + r3 * 0.35, cy - r3 * 1.05, cx + r3 * 2.0, cy + r3 * 0.95), fill=fill)
    draw.rounded_rectangle(
        (cx - r1 * 2.1, cy - r1 * 0.15, cx + r3 * 2.0, cy + r1 * 1.05),
        radius=int(r1 * 0.7),
        fill=fill,
    )


def sun(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill):
    for i in range(8):
        angle = math.radians(i * 45 + 12)
        inner = r * 1.35
        outer = r * 1.72
        draw.line(
            (
                cx + math.cos(angle) * inner,
                cy + math.sin(angle) * inner,
                cx + math.cos(angle) * outer,
                cy + math.sin(angle) * outer,
            ),
            fill=fill,
            width=max(3, int(r * 0.13)),
        )
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def main() -> None:
    canvas = vertical_gradient((W * S, H * S)).convert("RGBA")

    # Soft colour fields: cyan top-right, a second faint one bottom-left.
    canvas = Image.alpha_composite(
        canvas, glow((W * S, H * S), (int(W * S * 0.79), int(H * S * 0.22)), 520, ACCENT, 95)
    )
    canvas = Image.alpha_composite(
        canvas, glow((W * S, H * S), (int(W * S * 0.06), int(H * S * 0.95)), 380, ACCENT_DIM, 60)
    )

    d = ImageDraw.Draw(canvas)

    # Faint blueprint grid.
    grid = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 64 * S
    for x in range(0, W * S, step):
        gd.line((x, 0, x, H * S), fill=(148, 163, 184, 9), width=1)
    for y in range(0, H * S, step):
        gd.line((0, y, W * S, y), fill=(148, 163, 184, 9), width=1)
    canvas = Image.alpha_composite(canvas, grid)
    d = ImageDraw.Draw(canvas)

    # Decorative arcs, right side.
    arc = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc)
    for r in (250, 330, 410):
        ad.arc(
            (int(W * S * 0.795) - r * S, int(H * S * 0.5) - r * S,
             int(W * S * 0.795) + r * S, int(H * S * 0.5) + r * S),
            start=200,
            end=340,
            fill=(56, 189, 248, 40),
            width=2 * S,
        )
    canvas = Image.alpha_composite(canvas, arc)
    d = ImageDraw.Draw(canvas)

    # ---------- weather card (right) ----------
    cx0, cy0, cx1, cy1 = 1520, 372, 2340, 916
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((cx0 + 6, cy0 + 22, cx1 + 6, cy1 + 22), radius=48 * S // 2, fill=(2, 8, 20, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    canvas = Image.alpha_composite(canvas, shadow)
    d = ImageDraw.Draw(canvas)

    d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=44, fill=CARD, outline=CARD_EDGE, width=3)

    # sun + cloud inside the card
    sun(d, 2062, 500, 62, SUN)
    cloud(d, 1990, 566, 1.0, CLOUD)

    f_city = font(SEMI, 30)
    f_temp = font(BOLD, 132)
    f_meta = font(REG, 24)
    f_badge = font(SEMI, 22)

    d.text((1596, 424), "KARACHI, PK", font=f_city, fill=MUTED)
    d.text((1588, 470), "31°", font=f_temp, fill=TEXT)
    d.text((1600, 616), "Haze · feels like 36°", font=f_meta, fill=MUTED)

    d.rounded_rectangle((1596, 690, 1800, 740), radius=14, fill=(11, 43, 61))
    d.text((1616, 700), "5-DAY FORECAST", font=font(BOLD, 19), fill=ACCENT)

    # tiny forecast strip
    days = ["MON", "TUE", "WED", "THU", "FRI"]
    temps = ["32/26", "33/27", "31/25", "30/24", "29/23"]
    for i, (day, temp) in enumerate(zip(days, temps)):
        x = 1596 + i * 146
        d.rounded_rectangle((x, 764, x + 128, 872), radius=18, fill=(36, 52, 73))
        d.text((x + 22, 778), day, font=font(SEMI, 17), fill=MUTED)
        d.text((x + 22, 812), temp, font=font(BOLD, 24), fill=TEXT)

    # ---------- text block (left) ----------
    x = 112

    d.rounded_rectangle((x, 380, x + 6, 452), radius=3, fill=ACCENT)

    draw_spaced(d, (x + 28, 392), "DESKTOP WEATHER APP", font(BOLD, 24), ACCENT, 5)

    f_title = font(BOLD, 148)
    d.text((x - 8, 458), "weather-app", font=f_title, fill=TEXT)

    d.line((x, 700, x + 118, 700), fill=ACCENT, width=6)

    f_tag = font(REG, 40)
    d.text((x, 736), "Live conditions, a 5-day forecast", font=f_tag, fill=(203, 213, 225))
    d.text((x, 790), "and a one-click °C / °F switch.", font=f_tag, fill=(203, 213, 225))

    # stack badges
    badges = ["Python 3.10+", "CustomTkinter", "OpenWeatherMap"]
    bx = x
    by = 872
    f_b = font(SEMI, 23)
    for label in badges:
        tw = d.textlength(label, font=f_b)
        w = int(tw + 48)
        d.rounded_rectangle(
            (bx, by, bx + w, by + 48),
            radius=24,
            outline=(56, 189, 248, 150),
            width=2,
            fill=(14, 42, 61),
        )
        d.text((bx + 24, by + 11), label, font=f_b, fill=(186, 230, 253))
        bx += w + 16

    d.text((x, 958), "github.com/Mi03cs/weather-app", font=font(MONO, 22), fill=(100, 116, 139))

    # thin accent line along the top edge
    top = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    td.rectangle((0, 0, W * S, 4 * S), fill=(56, 189, 248, 170))
    canvas = Image.alpha_composite(canvas, top)

    out = canvas.convert("RGB").resize((W, H), Image.LANCZOS)
    out.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} ({out.size[0]}x{out.size[1]})")


if __name__ == "__main__":
    main()
