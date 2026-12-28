"""the one in the mask, who runs off with the dot of the i."""

from ..moments import Moments
from ..page import Page
from ..settings import RULE_Y, SHORT_LETTER_Y, TALL_LETTER_Y
from .stick_figure import CARRY, SNEAK, StickFigure

# the letters the thief steps on, and how high the top of each one is
STEPPING_STONES = (
    (0, TALL_LETTER_Y),
    (1, SHORT_LETTER_Y),
    (2, TALL_LETTER_Y),
    (4, TALL_LETTER_Y),
)


class Thief(StickFigure):
    def __init__(self, start: int):
        super().__init__(-14, TALL_LETTER_Y, facing=1, start=start)

    def perform(self, page: Page, moments: Moments, angler_x: float) -> None:
        self._tiptoe_over_the_name(page)
        self._take_the_dot(moments)
        self._jump_over_everyone(page, moments, angler_x)
        self._run_away(page)

    def _tiptoe_over_the_name(self, page: Page) -> None:
        first, *others = [(page.letters[i].x, top) for i, top in STEPPING_STONES]
        self.go(first[0], 34, 5, 0.35, 5)
        for x, top in others:
            self.rest(0.13, lean=0.35)
            self.floor = top
            self.fly(x - self.x, 9, SNEAK)

    def _take_the_dot(self, moments: Moments) -> None:
        self.rest(0.3, lean=0.2)
        self.crouch(0.2)
        self.poses += [self.poses[-1]] * 8  # holds still for a moment
        moments.steal = self.now
        self.rest(0.4, arms=CARRY)

    def _jump_over_everyone(
        self, page: Page, moments: Moments, angler_x: float
    ) -> None:
        self.crouch(0.13)
        moments.fall = self.now + 11
        self.floor = RULE_Y
        self.fly(page.name_end + 48 - self.x, 41, CARRY)  # right over the pusher
        self.absorb(0.13)
        self.go(page.caught_word.x - 14, 105, 13, 0.35, 5)
        start = self.now
        self.fly(angler_x + 26 - self.x, 32, CARRY)  # and over the angler too
        moments.snag = (start + self.now) // 2
        self.absorb(0.2)
        self.change_arms(moments.steal, CARRY)

    def _run_away(self, page: Page) -> None:
        self.rest(0.35, lean=-0.3, arms=CARRY)  # wait, where did it go?
        self.facing = -1
        self.rest(0.3, lean=0.2)
        self.go(page.width + 16, 110, 13, 0.4, 5)
