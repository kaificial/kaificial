"""where all the words sit in one version of the picture."""

from .lettering import Font, PlacedText
from .settings import NAME, NAME_Y, Layout

STOLEN_DOT_LETTER = NAME.rindex("i")  # the letter that loses its dot


class Page:
    """the size of the picture and the place of every word in it."""

    def __init__(self, layout: Layout, name_font: Font, text_font: Font):
        self.width = layout.width
        self.height = layout.height
        self.ground_y = layout.ground_y
        self.nap_x = layout.nap_x
        self.name_font = name_font
        self.text_font = text_font

        self.letters = name_font.place(NAME, NAME_Y)
        self.name_end = self.letters[-1].right - 2
        self.words = [
            word
            for line, y in layout.lines
            for word in text_font.place(line.split(" "), y, gap=" ")
        ]
        self.first_line_y = layout.lines[0][1]
        self.coin_word = self._find_word(layout.coin_word)
        self.fan_word = self._find_word(layout.fan_word)
        self.caught_word = self._find_word(layout.caught_word)

    def _find_word(self, text: str) -> PlacedText:
        return next(word for word in self.words if word.text == text)

    def word_above(self, word: PlacedText) -> PlacedText | None:
        """the word on the line above that this one would knock into, if any."""

        def overlap(other: PlacedText) -> float:
            return min(word.right, other.right) - max(word.left, other.left)

        above = [other for other in self.words if other.y < word.y]
        return max(above, key=overlap, default=None)
