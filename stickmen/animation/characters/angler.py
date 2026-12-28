"""the one who goes fishing and catches a word."""

import math

from ..moments import Moments
from ..page import Page
from ..settings import FPS, RULE_Y
from ..timing import pace, to_frames
from .stick_figure import HOLD_ROD, StickFigure


class Angler(StickFigure):
    def __init__(self, page: Page, start: int):
        super().__init__(page.width + 16, RULE_Y, facing=-1, start=start)

    def catch_a_word(self, page: Page, moments: Moments) -> None:
        """sit down, throw the line in and pull out a word."""
        word = page.caught_word
        self._skip_to(word.x + 14 + word.width / 2)
        self._fish(0.4)
        self._fish(0.2, arm=2.3)
        moments.cast = self.now
        self._fish(1.4)
        moments.bite = self.now  # got one!
        for _ in range(3):
            self._fish(0.2, arm=1.9, lean=-0.35)
            self._fish(0.13, arm=1.5, lean=-0.1)
        moments.pull = self.now
        self._fish(0.5, arm=2.1, lean=-0.4)
        self._fish(1.0, arm=1.4, lean=0.25)  # that's not a fish
        moments.drop = self.now
        self._fish(0.8, arm=1.3, lean=0.2)

    def hook_the_dot(self, moments: Moments) -> None:
        self._fish_until(moments.snag - 6)
        self._fish(0.4, arm=2.3, lean=-0.3)

    def pack_up(self, page: Page, moments: Moments) -> None:
        self._fish_until(moments.back + 12)
        self.rest(0.3, arms=HOLD_ROD)
        self._skip_to(page.width + 24)

    def _skip_to(self, target: float) -> None:
        speed, step = pace(abs(target - self.x), 75, 19, 4.5)
        self.skip(target, speed, step, HOLD_ROD)

    def _fish(self, seconds: float, arm: float = 1.4, lean: float = 0.0) -> None:
        self._fish_until(self.now + to_frames(seconds), arm, lean)

    def _fish_until(self, frame: int, arm: float = 1.4, lean: float = 0.0) -> None:
        """sit on the line under the name with legs dangling."""
        arms = ((arm, 0.2), (arm - 0.3, 0.4))
        while self.now < frame:
            kick = 1.5 * math.sin(self.now / FPS * 5)
            feet = [(-7 - kick, 7), (-7 + kick, 8)]
            self.pose(self.x, RULE_Y - 2, feet, lean, arms)
