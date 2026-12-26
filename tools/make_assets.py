"""Builds the README images in the Neurosoft design system.

Colours and photos come from the neurosoft.dev repo; text is Geist, outlined to curves because
GitHub does not load fonts inside images. Each SVG has a light and a dark version.

    python3 tools/make_assets.py [neurosoft-webpage folder] [folder with Geist-Variable.ttf]

Needs: pip install fonttools pillow
"""
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw

APPS = Path.home() / "Documents/apps"
WEB = Path(sys.argv[1]) if len(sys.argv) > 1 else APPS / "dev/neurosoft-webpage"
FONTS = Path(sys.argv[2]) if len(sys.argv) > 2 else APPS / "test/neurosoft-instagram/brand/fonts"
OUT = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    # From src/theme.css: muted / foreground / muted-foreground / signal, and their pairs on black.
    "light": dict(panel="#f2f2ef", edge="#f2f2ef", ink="#111216", soft="#5d6068", accent="#a8432a", on_ink="#ffffff"),
    "dark": dict(panel="#111216", edge="#2a2b30", ink="#ffffff", soft="#b4b6bc", accent="#e07a5c", on_ink="#111216"),
}


class Face:
    def __init__(self, weight):
        self.font = instantiateVariableFont(TTFont(FONTS / "Geist-Variable.ttf"), {"wght": weight})
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def text(self, s, x, y, size, fill, tracking=0.0, center=False):
        k = size / self.upm
        advances = [(self.glyphs[self.cmap[ord(c)]].width * k + tracking * size) for c in s]
        if center:
            x -= (sum(advances) - tracking * size) / 2
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for c, a in zip(s, advances):
            self.glyphs[self.cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += a
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


regular, medium, bold = Face(400), Face(500), Face(700)


def svg(name, theme, w, h, label, body):
    (OUT / f"{name}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
        f"<title>{label}</title>{body}</svg>\n")


def wordmark(x, y, cap, fill):
    """The official outlined logo; `cap` is the capital height in pixels."""
    d = re.search(r' d="([^"]+)"', (WEB / "src/components/wordmark.astro").read_text()).group(1)
    k = cap / 710
    return f'<path fill="{fill}" transform="translate({x} {y}) scale({k:.5f}) translate(-74 0)" d="{d}"/>'


for theme, c in THEMES.items():
    svg("header", theme, 1200, 440, "Gabriel Minaya, co-founder de Neurosoft",
        f'<rect x="1" y="1" width="1198" height="438" rx="28" fill="{c["panel"]}" stroke="{c["edge"]}" stroke-width="2"/>'
        + wordmark(72, 98, 26, c["ink"])
        + medium.text("Co-founder", 70, 196, 30, c["accent"], -0.01)
        + bold.text("Gabriel Minaya", 64, 312, 124, c["ink"], -0.045)
        + regular.text("Sistemas, apps e inteligencia artificial para negocios.", 70, 376, 29, c["soft"], -0.01))
    svg("cta", theme, 300, 60, "Cuéntanos tu proyecto",
        f'<rect width="300" height="60" rx="12" fill="{c["ink"]}"/>'
        + medium.text("Cuéntanos tu proyecto", 150, 37, 20, c["on_ink"], -0.01, center=True))


def rounded(src, dst, size, radius):
    """Resize and bake rounded corners: GitHub strips CSS."""
    im = Image.open(src).convert("RGB").resize(size, Image.LANCZOS)
    mask = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] * 4 - 1, size[1] * 4 - 1), radius * 4, fill=255)
    im.putalpha(mask.resize(size, Image.LANCZOS))
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, quality=84, method=6)


for scene, name in {"scene-web": "web", "scene-mobile": "mobile", "scene-chat": "ai", "cloud": "cloud"}.items():
    rounded(WEB / f"public/images/{scene}.webp", OUT / f"services/{name}.webp", (840, 630), 28)
for product in ("rental-cars", "restaurants", "lottery"):
    rounded(WEB / f"public/products/{product}/og.jpg", OUT / f"products/{product}.webp", (1200, 630), 28)

# Personal Mac apps: their own icons, already rounded.
(OUT / "mac").mkdir(exist_ok=True)
for app in ("mishot", "midown", "mizip", "minode"):
    icon = Image.open(APPS / f"mi/{app}/AppIcon.icns").convert("RGBA")
    icon.resize((128, 128), Image.LANCZOS).save(OUT / f"mac/{app}.png", optimize=True)
