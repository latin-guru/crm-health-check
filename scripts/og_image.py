"""Render the Open Graph / LinkedIn preview card (1200x627 PNG).

The built site copies ``templates/assets/`` into ``site/assets/``, so the file
written here is what GitHub Pages serves. LinkedIn reads that image from the
absolute URL in the page's og:image tag.

Regenerate (Pillow is only needed for this script, not for ``chc build``):

    pip install pillow==13.0.0
    python scripts/og_image.py

Prefers Inter, then Liberation Sans, then DejaVu Sans. The committed PNG is
the asset the site deploys.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "templates" / "assets" / "og-image.png"

WIDTH = 1200
HEIGHT = 627
SCALE = 2

# Same tokens as templates/assets/style.css, so the card matches the report
# without reproducing its layout.
INK = (11, 11, 11)
SECONDARY = (82, 81, 78)
MUTED = (109, 108, 103)
ACCENT = (28, 92, 171)
ACCENT_SOFT = (230, 239, 250)
SERIES_BLUE = (42, 120, 214)
SERIES_ORANGE = (235, 104, 52)
BG = (244, 244, 241)
HAIRLINE = (226, 225, 220)
WHITE = (255, 255, 255)
FOOTER = (11, 11, 11)
FOOTER_MUTED = (196, 194, 186)

TAGLINE = (
    "CRM hygiene, CRM-vs-billing ARR reconciliation, "
    "forecast and attribution for Bayline Loop, a fictional company."
)
TAGS = ("Python", "DuckDB", "SQL", "Chart.js")
WATERMARK = "Fictional demo data · © Kevin Gaviria"

# The chart sits to the right of the copy. Text must end at least this far left of it.
PANEL = (756, 112, 1136, 500)

FONT_FILES = {
    "regular": (
        "/usr/share/fonts/truetype/macos/Inter-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ),
    "semibold": (
        "/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
    "bold": (
        "/usr/share/fonts/truetype/macos/Inter-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
}


def px(value: float) -> int:
    """Scale a layout pixel up for supersampled drawing."""
    return int(round(value * SCALE))


def load_font(weight: str, size: float) -> ImageFont.FreeTypeFont:
    """Load the first installed face for this weight."""
    for path in FONT_FILES[weight]:
        if Path(path).is_file():
            return ImageFont.truetype(path, px(size))
    tried = ", ".join(FONT_FILES[weight])
    raise FileNotFoundError(f"No {weight} font found. Tried: {tried}")


def draw_tracked(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    tracking: float,
) -> None:
    """Draw text with extra space between letters (tracking is in layout pixels)."""
    x, y = xy
    for char in text:
        draw.text((px(x), px(y)), char, font=font, fill=fill, anchor="lt")
        x += font.getlength(char) / SCALE + tracking


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """Greedy word wrap. max_width is in layout pixels."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = word if not current else f"{current} {word}"
        if font.getlength(trial) / SCALE <= max_width:
            current = trial
        else:
            if not current:
                raise ValueError(f"Word does not fit on a line: {word}")
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def rounded_bar(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, int, int],
) -> None:
    """A bar with a rounded top and a square base, so it sits on a baseline."""
    left, top, right, bottom = box
    draw.rounded_rectangle(box, radius=radius, fill=fill)
    flat_top = min(bottom, top + radius)
    draw.rectangle((left, flat_top, right, bottom), fill=fill)


def render() -> Image.Image:
    """Compose the card at 2x and downsample so edges stay smooth."""
    image = Image.new("RGB", (px(WIDTH), px(HEIGHT)), BG)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, px(WIDTH), px(6)), fill=ACCENT)

    eyebrow = load_font("semibold", 14)
    title = load_font("bold", 62)
    body = load_font("regular", 23)
    pill_font = load_font("semibold", 16)
    footer_font = load_font("semibold", 20)
    mark_font = load_font("regular", 16)
    chart_mark = load_font("regular", 14)

    margin = 64
    text_width = 660

    draw_tracked(
        draw,
        (margin, 72),
        "BAYLINE LOOP  ·  FICTIONAL COMPANY",
        eyebrow,
        ACCENT,
        tracking=1.2,
    )
    draw.text((px(margin), px(108)), "CRM Health Check", font=title, fill=INK, anchor="lt")
    draw.rounded_rectangle(
        (px(margin), px(190), px(margin + 52), px(195)),
        radius=px(2),
        fill=ACCENT,
    )

    lines = wrap_text(TAGLINE, body, text_width)
    if len(lines) != 2:
        raise ValueError(f"Tagline should wrap to 2 lines, got {len(lines)}: {lines}")
    tagline_y = 214
    line_height = 33
    for index, line in enumerate(lines):
        width = body.getlength(line) / SCALE
        if margin + width > PANEL[0] - 48:
            raise ValueError(f"Tagline runs into the chart: {line}")
        draw.text(
            (px(margin), px(tagline_y + index * line_height)),
            line,
            font=body,
            fill=SECONDARY,
            anchor="lt",
        )

    pill_y = tagline_y + len(lines) * line_height + 28
    pill_h = 38
    cursor = margin
    for tag in TAGS:
        text_w = pill_font.getlength(tag) / SCALE
        pill_w = text_w + 36
        draw.rounded_rectangle(
            (px(cursor), px(pill_y), px(cursor + pill_w), px(pill_y + pill_h)),
            radius=px(pill_h / 2),
            fill=ACCENT_SOFT,
        )
        draw.text(
            (px(cursor + pill_w / 2), px(pill_y + pill_h / 2)),
            tag,
            font=pill_font,
            fill=ACCENT,
            anchor="mm",
        )
        cursor += pill_w + 10

    _draw_chart(image, chart_mark)

    footer_top = 549
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, px(footer_top), px(WIDTH), px(HEIGHT)), fill=FOOTER)
    footer_mid = footer_top + (HEIGHT - footer_top) / 2
    draw.text(
        (px(margin), px(footer_mid)),
        "Built by Kevin Gaviria",
        font=footer_font,
        fill=WHITE,
        anchor="lm",
    )
    draw.text(
        (px(WIDTH - margin), px(footer_mid)),
        WATERMARK,
        font=mark_font,
        fill=FOOTER_MUTED,
        anchor="rm",
    )

    return image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def _draw_chart(image: Image.Image, mark_font: ImageFont.FreeTypeFont) -> None:
    """Abstract bars and a trend line. Not a copy of any report page."""
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    left, top, right, bottom = PANEL
    pad = 28
    draw.rounded_rectangle(
        (px(left), px(top), px(right), px(bottom)),
        radius=px(28),
        fill=(*ACCENT_SOFT, 255),
    )
    inner_left, inner_right = left + pad, right - pad
    for y in (top + 78, top + 168, top + 258):
        draw.line(
            (px(inner_left), px(y), px(inner_right), px(y)),
            fill=(*HAIRLINE, 255),
            width=px(1),
        )

    baseline = bottom - 52
    bar_w = 30
    gap = 16
    # Uneven on purpose, and not the report's severity chart.
    heights = (118, 172, 96, 204, 140, 236, 178)
    colors = (
        SERIES_BLUE,
        ACCENT,
        SERIES_BLUE,
        SERIES_ORANGE,
        SERIES_BLUE,
        ACCENT,
        SERIES_BLUE,
    )
    total = len(heights) * bar_w + (len(heights) - 1) * gap
    x = inner_left + (inner_right - inner_left - total) / 2
    centers = []
    for height, color in zip(heights, colors, strict=True):
        rounded_bar(
            draw,
            (px(x), px(baseline - height), px(x + bar_w), px(baseline)),
            radius=px(7),
            fill=(*color, 255),
        )
        centers.append(x + bar_w / 2)
        x += bar_w + gap

    # Float a separate trend above the bars so the two don't read as one UI chart.
    trend = (228, 190, 246, 170, 214, 154, 188)
    points = [(px(center), px(y)) for center, y in zip(centers, trend, strict=True)]
    draw.line(points, fill=(*ACCENT, 230), width=px(3), joint="curve")
    for point in points:
        radius = px(5)
        draw.ellipse(
            (point[0] - radius, point[1] - radius, point[0] + radius, point[1] + radius),
            fill=(*ACCENT, 255),
        )
        inner = px(2.2)
        draw.ellipse(
            (point[0] - inner, point[1] - inner, point[0] + inner, point[1] + inner),
            fill=(*WHITE, 255),
        )

    # On the graphic itself, so cropping the footer still leaves the attribution.
    draw.text(
        (px((left + right) / 2), px(bottom - 16)),
        WATERMARK,
        font=mark_font,
        fill=(*MUTED, 255),
        anchor="mb",
    )
    image.paste(layer, (0, 0), layer)


def save(image: Image.Image, path: Path) -> None:
    """Write an opaque PNG with attribution stored in the file metadata."""
    info = PngInfo()
    info.add_text("Title", "CRM Health Check")
    info.add_text("Author", "Kevin Gaviria")
    info.add_text("Copyright", "Copyright Kevin Gaviria. Fictional demo data.")
    info.add_text(
        "Description",
        "Preview card for the CRM Health Check fictional demo. Not for reuse.",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", optimize=True, compress_level=9, pnginfo=info)


def main() -> None:
    """Write the preview card and print its size."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    image = render()
    save(image, args.out)
    size = args.out.stat().st_size
    print(f"wrote {args.out} ({image.size[0]}x{image.size[1]}, {size / 1024:.1f} KB)")
    if image.size != (WIDTH, HEIGHT):
        raise SystemExit(f"expected {WIDTH}x{HEIGHT}, got {image.size}")
    if size > 300 * 1024:
        raise SystemExit(f"{args.out} is over 300 KB")


if __name__ == "__main__":
    main()
