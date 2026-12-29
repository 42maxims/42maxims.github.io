"""Generate app icons and favicons. Run manually: python3 tools/make_icons.py
Needs Pillow and EB Garamond (SIL OFL), as tools/make_og.py does. Output has no metadata."""
import math, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.environ.get("OG_FONT", "/usr/share/fonts/truetype/sand-box/google/EB Garamond/EBGaramond-VariableFont_wght.ttf")
BG, FG = "#8a5a2b", "#fbf7ef"


def render(scale=0.66, maskable=False):
    size = 1024
    img = Image.new("RGB", (size, size), BG)
    f = ImageFont.truetype(FONT, 700)
    try:
        f.set_variation_by_axes([800])
    except Exception:
        pass
    mask = Image.new("L", (2400, 1400), 0)
    ImageDraw.Draw(mask).text((200, 200), "42", font=f, fill=255)
    mask = mask.crop(mask.getbbox())
    w = round(size * scale)
    h = round(mask.height * w / mask.width)
    mask = mask.resize((w, h), Image.Resampling.LANCZOS)
    img.paste(FG, ((size - w) // 2, (size - h) // 2), mask)
    if maskable:
        # Every foreground pixel must lie within the maskable safe circle (radius 40%).
        box = img.copy()
        px = box.load()
        bg = Image.new("RGB", (1, 1), BG).getpixel((0, 0))
        for y in range(0, size, 2):
            for x in range(0, size, 2):
                if px[x, y] != bg:
                    assert math.hypot(x + .5 - size / 2, y + .5 - size / 2) <= size * .4, (x, y)
    return img


def save(path, img):
    p = os.path.join(ROOT, "tools", "icons", path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p, optimize=True)


if __name__ == "__main__":
    normal = render(.76)
    maskable = render(.64, maskable=True)
    for size in (192, 512):
        save(f"icons/icon-{size}.png", normal.resize((size, size), Image.Resampling.LANCZOS))
    save("icons/icon-maskable-512.png", maskable.resize((512, 512), Image.Resampling.LANCZOS))
    save("apple-touch-icon.png", normal.resize((180, 180), Image.Resampling.LANCZOS))
    for size in (16, 32):
        save(f"icons/favicon-{size}.png", normal.resize((size, size), Image.Resampling.LANCZOS))
    normal.save(os.path.join(ROOT, "tools", "icons", "favicon.ico"), format="ICO",
                sizes=[(16, 16), (32, 32), (48, 48)])
