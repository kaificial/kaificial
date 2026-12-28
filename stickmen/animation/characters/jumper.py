"""the one with the cap, who jumps up and hits words."""

from ..moments import Moments
from ..page import Page
from ..props import coin_path
from ..timing import to_frames
from .stick_figure import CHEER, PUNCH_UP, StickFigure


class Jumper(StickFigure):
    def __init__(self, page: Page):
        super().__init__(-14, page.ground_y, facing=1, start=to_frames(3.7))

    def perform(self, page: Page, moments: Moments) -> None:
        self._knock_out_the_coin(page, moments)
        self._chase_the_coin(page, moments)
        self._hit_the_second_word(page, moments)
        self.go(page.width + 16, 105, 13, 0.35, 5)

    def _headbutt(self) -> int:
        """jump into the word above, and give back the frame it gets hit."""
        self.crouch()
        start = self.now
        return start + to_frames(self.fly(0, 21, PUNCH_UP, bonk=True))

    def _knock_out_the_coin(self, page: Page, moments: Moments) -> None:
        self.go(page.coin_word.x + 6, 92, 12, 0.3, 4.5)
        self.rest(0.45, lean=-0.3)  # looks up at the word
        moments.still = self.now - 1
        moments.bump = self._headbutt()
        self.absorb()
        self.rest(0.35, lean=-0.25)

    def _chase_the_coin(self, page: Page, moments: Moments) -> None:
        coin = coin_path(page)
        landing_x, _ = coin[-1]
        self.go(landing_x - 9, 95, 12, 0.35, 4.5)
        self.stand_until(moments.bump + len(coin) + 2)
        moments.grab = self.now
        self.crouch(0.13)
        self.fly(3, 14, CHEER)
        self.absorb()
        self.rest(0.3, arms=CHEER)

    def _hit_the_second_word(self, page: Page, moments: Moments) -> None:
        self.go(page.fan_word.x + 4, 105, 13, 0.35, 5)
        self.rest(0.4, lean=-0.3)  # hmm, another one
        moments.hit = self._headbutt()
        self.absorb()
        self.rest(1.0, lean=-0.3)  # oops
