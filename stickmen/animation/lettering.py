"""measures text and turns it into shapes.

the text is saved as shapes because phones use wider fonts, which made the words run
into each other.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import ImageFont

REGULAR_FILES = (
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)
BOLD_FILES = (
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
RULER_SCALE = 10  # text is measured this many times bigger, which is more exact


@dataclass(frozen=True)
class PlacedText:
    """a letter or word and where it goes. x is its middle, y is its bottom."""

    text: str
    x: float
    y: float
    width: float

    @property
    def left(self) -> float:
        return self.x - self.width / 2

    @property
    def right(self) -> float:
        return self.x + self.width / 2


class Font:
    """a font at one size, for both measuring text and getting its shape."""

    def __init__(self, files: Iterable[str], size: int):
        path = next((path for path in files if Path(path).exists()), None)
        if path is None:
            raise SystemExit("Couldn't find Arial or Liberation Sans.")
        font = TTFont(path)
        self._ruler = ImageFont.truetype(path, size * RULER_SCALE)
        self._glyphs = font.getGlyphSet()
        self._glyph_names = font.getBestCmap()
        self._scale = size / font["head"].unitsPerEm

    def place(self, pieces: Iterable[str], y: float, gap: str = "") -> list[PlacedText]:
        """lines up letters or words from left to right, with a gap between them."""
        placed, x = [], 0.0
        gap_width = self._ruler.getlength(gap) / RULER_SCALE
        for piece in pieces:
            width = self._ruler.getlength(piece) / RULER_SCALE
            placed.append(PlacedText(piece, x + width / 2, y, width))
            x += width + gap_width
        return placed

    def outline(self, text: str, x: float, y: float) -> str:
        """turns text into an svg path, with its middle at x."""
        measure = self._ruler.getlength
        pen = SVGPathPen(self._glyphs, ntos=lambda v: f"{round(v, 2) + 0:g}")
        left = x - measure(text) / RULER_SCALE / 2
        for i, letter in enumerate(text):
            before = (measure(text[: i + 1]) - measure(letter)) / RULER_SCALE
            position = (self._scale, 0, 0, -self._scale, left + before, y)
            glyph = self._glyphs[self._glyph_names[ord(letter)]]
            glyph.draw(TransformPen(pen, position))
        return pen.getCommands()
