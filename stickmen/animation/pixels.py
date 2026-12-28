"""the basics of drawing with pixels."""

import math

from .settings import PIXEL
from .timing import mix

Point = tuple[float, float]  # a spot on the page
Pixels = set[tuple[int, int]]
Film = list[Pixels]  # one drawing per frame


def blank_film(length: int) -> Film:
    return [set() for _ in range(length)]


def add_line(pixels: Pixels, start: Point, end: Point) -> None:
    x0, y0 = (math.floor(value / PIXEL) for value in start)
    x1, y1 = (math.floor(value / PIXEL) for value in end)
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        x, y = mix(x0, x1, t), mix(y0, y1, t)
        pixels.add((math.floor(x + 0.5), math.floor(y + 0.5)))


def art_pixels(art: list[str], left: int, top: int) -> Pixels:
    """the filled in pixels of a drawing."""
    return {
        (left + column, top + row)
        for row, marks in enumerate(art)
        for column, mark in enumerate(marks)
        if mark == "#"
    }
