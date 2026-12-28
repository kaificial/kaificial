"""how the name and the words move when someone messes with them."""

import math

from .lettering import PlacedText
from .moments import Moments
from .page import Page
from .settings import FPS, GRAVITY
from .timing import ease, mix

Offset = tuple[float, float]

# how much the gap before each letter of the name can squash
LETTER_GAPS = (0, 1.5, 1.5, 0, 6, 2, 2.5)
PUSH_DISTANCES = (0, 6, 10.5, 15)  # how far the name has moved after each push
BUMP_HEIGHT = 9
CAUGHT_WORD_Y = 60  # how high the caught word gets pulled


def _tidy(value: float) -> float:
    """rounds to one decimal, and turns -0 into 0."""
    return round(value, 1) + 0.0


def name_squeeze(frame: int, moments: Moments) -> float:
    """how far the name has been pushed: three big pushes, slipping back after each."""
    t = (frame - moments.push) / (moments.snap - moments.push)
    if not 0 <= t < 1:
        return 0.0
    push = int(t * 3)
    u = t * 3 - push
    start = PUSH_DISTANCES[push] - (1.5 if push else 0)
    slip = 1.5 * ease((u - 0.65) / 0.35) if push < 2 else 0
    return mix(start, PUSH_DISTANCES[push + 1], ease(u / 0.5)) - slip


def letter_motion(index: int, moments: Moments, length: int) -> list[Offset]:
    """how one letter gets squashed and springs back, as (slide, tilt) per frame."""
    slack = sum(LETTER_GAPS[index + 1 :])

    def squash(frame: int) -> float:
        return max(0, name_squeeze(frame, moments) - slack)

    furthest, motion = squash(moments.snap - 1), []
    for frame in range(length):
        if frame < moments.snap:
            slide = -squash(frame)
        else:
            s = (frame - moments.snap + 1) / FPS
            slide = -furthest * math.exp(-4.5 * s) * math.cos(2 * math.pi * 3 * s)
        motion.append((_tidy(slide), _tidy(-slide * 0.9)))
    return motion


def _bump_motion(start: int, length: int) -> list[float]:
    """pops up, drops back and wobbles once."""
    motion = []
    for frame in range(length):
        s = (frame - start) / FPS
        if 0 <= s < 0.2:
            up = BUMP_HEIGHT * math.sin(math.pi * s / 0.2)
        elif 0.2 <= s < 0.33:
            up = -0.2 * BUMP_HEIGHT * math.sin(math.pi * (s - 0.2) / 0.13)
        else:
            up = 0
        motion.append(_tidy(-up))
    return motion


def caught_word_motion(page: Page, moments: Moments, length: int) -> list[Offset]:
    """the word that gets fished out: tugged, pulled up, then dropped back in."""
    height, motion = page.caught_word.y - CAUGHT_WORD_Y, []
    fall = math.sqrt(2 * height / GRAVITY)
    for frame in range(length):
        x = y = 0
        if moments.bite <= frame < moments.pull:
            tug, i = divmod(frame - moments.bite, 10)
            y = -(2 + 2 * tug) * math.sin(math.pi * i / 10)
        elif moments.pull <= frame < moments.drop:
            s = (frame - moments.pull) / FPS
            y = -height * (1 - math.exp(-9 * s) * math.cos(9 * s))
            x = 2 * math.sin(5 * s) * ease(s)
        elif frame >= moments.drop:
            s = (frame - moments.drop) / FPS
            if s < fall:
                y = -height + GRAVITY * s * s / 2
            else:
                bounce = s - fall
                y = -5 * math.exp(-6 * bounce) * abs(math.sin(11 * bounce))
        motion.append((_tidy(x), _tidy(y)))
    return motion


def word_motions(page: Page, moments: Moments, length: int) -> dict[str, list[Offset]]:
    """the (x, y) on each frame for every word that moves."""
    motions = {page.caught_word.text: caught_word_motion(page, moments, length)}
    for word, start in ((page.coin_word, moments.bump), (page.fan_word, moments.hit)):
        motions[word.text] = [(0, y) for y in _bump_motion(start, length)]
        above = page.word_above(word)
        if above:
            motions[above.text] = [(0, y) for y in _bump_motion(start + 1, length)]
    return motions


def rule_motion(page: Page, moments: Moments, length: int) -> list[tuple[float, float]]:
    """where the line under the name bulges on each frame, and by how much."""

    def bulge(word: PlacedText, start: int) -> list[float]:
        # a word in between passes the bump along one frame later
        delay = 1 if page.word_above(word) else 0
        return _bump_motion(start + delay, length)

    first = bulge(page.coin_word, moments.bump)
    second = bulge(page.fan_word, moments.hit)
    return [
        (page.fan_word.x, later) if later else (page.coin_word.x, earlier)
        for earlier, later in zip(first, second)
    ]
