"""Rysuje ikonę Downloadly: czerwony „przycisk odtwarzania” ze strzałką w dół nad tacką.

Jedna geometria (siatka 512 × 512) daje:
  assets/icon.svg                      – README i strona
  packaging/icon.png (1024 px)         – ikona .app / .exe (PyInstaller)
  downloadly/assets/icon-*.png, .ico   – okno aplikacji

Użycie:  python scripts/make_icon.py   (potrzebny Pillow)
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
WHITE = "#f4f4f5"

# --- geometria (jednostki siatki 512) ---------------------------------------------------
TILE = (50, 50, 462, 462, 92)            # x0, y0, x1, y1, promień
BADGE = (120, 112, 392, 300, 64)         # czerwony „ekran”
SHAFT = ((256, 146), (256, 246))         # trzon strzałki
HEAD = ((208, 204), (256, 252), (304, 204))
TRAY = ((140, 334), (140, 396), (372, 396), (372, 334))
STROKE = 26
SPARKLES = ((404, 112, 30, WHITE), (110, 410, 18, "red"))


def svg() -> str:
    def sparkle(cx, cy, r, fill):
        fill = "url(#red)" if fill == "red" else fill
        return (f'<path d="M{cx},{cy - r} Q{cx},{cy} {cx + r},{cy} Q{cx},{cy} {cx},{cy + r} '
                f'Q{cx},{cy} {cx - r},{cy} Q{cx},{cy} {cx},{cy - r}Z" fill="{fill}"/>')

    x0, y0, x1, y1, r = TILE
    bx0, by0, bx1, by1, br = BADGE
    points = lambda pts: " ".join(f"{x},{y}" for x, y in pts)  # noqa: E731
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c1c1f"/><stop offset="1" stop-color="#060607"/></linearGradient>
<linearGradient id="red" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff5a68"/><stop offset="1" stop-color="#d10022"/></linearGradient>
<radialGradient id="glow" cx="0.5" cy="0.3" r="0.75"><stop offset="0" stop-color="#ff2a3d" stop-opacity=".30"/><stop offset="1" stop-color="#ff2a3d" stop-opacity="0"/></radialGradient>
</defs>
<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{r}" fill="url(#bg)"/>
<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{r}" fill="url(#glow)"/>
<rect x="{x0 + 1.5}" y="{y0 + 1.5}" width="{x1 - x0 - 3}" height="{y1 - y0 - 3}" rx="{r - 1.5}" fill="none" stroke="#ff2a3d" stroke-opacity=".5" stroke-width="3"/>
<rect x="{bx0}" y="{by0}" width="{bx1 - bx0}" height="{by1 - by0}" rx="{br}" fill="url(#red)"/>
<line x1="{SHAFT[0][0]}" y1="{SHAFT[0][1]}" x2="{SHAFT[1][0]}" y2="{SHAFT[1][1]}" stroke="{WHITE}" stroke-width="{STROKE}" stroke-linecap="round"/>
<polyline points="{points(HEAD)}" fill="none" stroke="{WHITE}" stroke-width="{STROKE}" stroke-linecap="round" stroke-linejoin="round"/>
<polyline points="{points(TRAY)}" fill="none" stroke="{WHITE}" stroke-width="{STROKE - 4}" stroke-linecap="round" stroke-linejoin="round"/>
{chr(10).join(sparkle(*s) for s in SPARKLES)}
</svg>
"""


def _gradient(size: int, top: str, bottom: str, diagonal: bool = False) -> Image.Image:
    a = Image.new("RGBA", (size, size), top)
    b = Image.new("RGBA", (size, size), bottom)
    mask = Image.linear_gradient("L").resize((size, size))
    if diagonal:
        mask = Image.linear_gradient("L").rotate(45, expand=True).resize((size, size))
    return Image.composite(b, a, mask)


def render(size: int) -> Image.Image:
    k = size * 4 / 512  # rysujemy 4× większe i zmniejszamy (gładkie krawędzie)
    big = round(512 * k)
    s = lambda v: round(v * k)  # noqa: E731
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))

    x0, y0, x1, y1, r = TILE
    tile_mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(tile_mask).rounded_rectangle((s(x0), s(y0), s(x1), s(y1)), s(r), fill=255)
    image.paste(_gradient(big, "#1c1c1f", "#060607"), (0, 0), tile_mask)

    glow = Image.new("RGBA", (big, big), (255, 42, 61, 0))
    glow_alpha = Image.new("L", (big, big), 0)
    ImageDraw.Draw(glow_alpha).ellipse((s(56), s(-40), s(456), s(300)), fill=70)
    glow_alpha = glow_alpha.filter(ImageFilter.GaussianBlur(s(90)))
    glow.putalpha(ImageChops.multiply(glow_alpha, tile_mask))
    image.alpha_composite(glow)

    outline = Image.new("RGBA", (big, big), (0, 0, 0, 0))  # osobna warstwa, żeby półprzezroczystość się mieszała
    ImageDraw.Draw(outline).rounded_rectangle((s(x0 + 1.5), s(y0 + 1.5), s(x1 - 1.5), s(y1 - 1.5)), s(r - 1.5),
                                              outline=(255, 42, 61, 128), width=max(1, s(3)))
    image.alpha_composite(outline)
    draw = ImageDraw.Draw(image)

    red = _gradient(big, "#ff5a68", "#d10022", diagonal=True)
    bx0, by0, bx1, by1, br = BADGE
    badge_mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(badge_mask).rounded_rectangle((s(bx0), s(by0), s(bx1), s(by1)), s(br), fill=255)
    image.paste(red, (0, 0), badge_mask)

    def stroke(points, width):
        pts = [(s(x), s(y)) for x, y in points]
        draw.line(pts, fill=WHITE, width=s(width), joint="curve")
        for x, y in pts:  # zaokrąglone końce i łączenia
            radius = s(width) / 2
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=WHITE)

    stroke(SHAFT, STROKE)
    stroke(HEAD, STROKE)
    stroke(TRAY, STROKE - 4)

    for cx, cy, rr, fill in SPARKLES:
        pts = []
        tips = [(cx, cy - rr), (cx + rr, cy), (cx, cy + rr), (cx - rr, cy)]
        for i in range(4):
            (ax, ay), (bx, by) = tips[i], tips[(i + 1) % 4]
            for step in range(16):
                t = step / 16
                pts.append((s((1 - t) ** 2 * ax + 2 * (1 - t) * t * cx + t * t * bx),
                            s((1 - t) ** 2 * ay + 2 * (1 - t) * t * cy + t * t * by)))
        if fill == "red":
            star = Image.new("L", (big, big), 0)
            ImageDraw.Draw(star).polygon(pts, fill=255)
            image.paste(red, (0, 0), star)
        else:
            draw.polygon(pts, fill=fill)

    return image.resize((size, size), Image.LANCZOS)


def main() -> None:
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "icon.svg").write_text(svg(), "utf-8")
    render(1024).save(ROOT / "packaging" / "icon.png")
    assets = ROOT / "downloadly" / "assets"
    for size in (32, 48, 64, 256):
        render(size).save(assets / f"icon-{size}.png")
    render(256).save(assets / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                                 (128, 128), (256, 256)])
    print("Gotowe: assets/icon.svg, packaging/icon.png, downloadly/assets/icon-*.png, icon.ico")


if __name__ == "__main__":
    main()
