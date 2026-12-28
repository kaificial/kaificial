"""the one who pushes the name around, naps on it, and saves its dot."""

import math
from dataclasses import replace

from ..moments import Moments
from ..page import Page
from ..settings import FPS, HIP_HEIGHT, RULE_Y, SHORT_LETTER_Y
from ..timing import ease, mix, to_frames
from ..word_motion import name_squeeze
from .stick_figure import (
    CARRY,
    CHEER,
    FLAIL,
    LEAN_ON_LAP,
    PANIC,
    PROP_UP,
    SHADE_EYES,
    SHOVE,
    StickFigure,
)

DOT_TOSS_FRAMES = 16  # how long the dot takes to fly back to its letter


class Pusher(StickFigure):
    def __init__(self, page: Page):
        self.push_x = page.name_end + 13
        self.home_x = self.push_x + 26
        super().__init__(self.home_x, RULE_Y, facing=-1)

    def push_and_nap(self, page: Page, moments: Moments) -> None:
        """everything up to falling asleep on the name."""
        self._push_the_name(page, moments)
        self._get_bumped_off_the_word(moments)
        self._watch_the_others(moments)
        self._climb_up_for_a_nap(page, moments)

    def save_the_dot(self, page: Page, moments: Moments) -> None:
        """everything from waking up to putting the dot back."""
        self._get_knocked_off_the_name(moments)
        self._run_after_the_dot(page, moments)
        self._bring_the_dot_home(moments)

    def _push_the_name(self, page: Page, moments: Moments) -> None:
        self.rest(0.7)
        self.go(self.push_x, 34, 7, 0.1, 2.5)
        moments.push = self.now
        moments.snap = moments.push + to_frames(2.1)
        hip = HIP_HEIGHT - 1.5
        for i in range(moments.snap - moments.push):  # pushing hard, feet slipping
            x = self.push_x - name_squeeze(self.now, moments)
            slip = (i * 0.35) % 5
            back_foot_lift = 1.5 if slip > 2.5 else 0
            feet = [(4 + slip, hip), (9 - slip, hip - back_foot_lift)]
            lean = 0.62 + 0.05 * math.sin(i * 0.9)
            self.pose(x, RULE_Y - hip, feet, lean, SHOVE)
        self.x = self.push_x - name_squeeze(moments.snap - 1, moments)
        landing_x = page.coin_word.x - 14
        self.fly(landing_x - self.x, 26, FLAIL, spin=2 * math.pi, land_hip=3)

    def _get_bumped_off_the_word(self, moments: Moments) -> None:
        self._sit_until(self.now + to_frames(0.3), slide=8)
        self._sit_until(moments.bump + 1)
        self.fly(-10, 24, FLAIL, tuck=3)
        self.absorb()

    def _watch_the_others(self, moments: Moments) -> None:
        self.facing = 1  # watches the coin
        self.stand_until(moments.grab + 12, lean=0.15)
        self.rest(0.5, arms=SHADE_EYES)
        self.go(self.home_x, 30, 7, 0.08, 2.5)
        self.facing = -1
        self.stand_until(moments.hit + 8)
        self.facing = 1  # watches the light stick float off
        self.stand_until(moments.hit + 80, lean=-0.15)
        self.stand_until(moments.hit + 105)

    def _climb_up_for_a_nap(self, page: Page, moments: Moments) -> None:
        self.go(page.name_end + 14, 34, 7, 0.08, 2.5)
        self.crouch()
        self.floor = SHORT_LETTER_Y
        self.fly(page.name_end - 4 - self.x, 5, CHEER, land_hip=2)
        self.facing = 1
        self._swing_legs(1.0)
        moments.nap = self.now

    def _get_knocked_off_the_name(self, moments: Moments) -> None:
        self._sleep_until(moments.fall)
        self.floor = RULE_Y
        self.fly(30, 26, FLAIL, spin=2 * math.pi, land_hip=3)
        self._sit_until(self.now + to_frames(0.5), slide=5)

    def _run_after_the_dot(self, page: Page, moments: Moments) -> None:
        self.facing = -1  # hey, the dot is gone!
        self.rest(0.35, lean=-0.2)
        start = self.now
        # tiny panicked steps, arms everywhere
        self.go(page.caught_word.x - 18, 105, 9, 0.15, 3)
        for i, frame in enumerate(range(start, self.now)):
            arms = FLAIL if i // 4 % 2 else PANIC
            self.poses[frame] = replace(self.poses[frame], arms=arms)
        self.stand_until(moments.snag + 20, lean=0.1)
        self.crouch(0.13)
        start = self.now
        self.fly(4, 9, CARRY)
        moments.back = (start + self.now) // 2
        self.absorb()
        self.rest(0.3, arms=CARRY)

    def _bring_the_dot_home(self, moments: Moments) -> None:
        start = self.now
        self.go(self.home_x, 75, 8, -0.12, 6)
        self.change_arms(start, CARRY)
        self.rest(0.3, lean=-0.2, arms=CARRY)
        moments.toss = self.now
        moments.fixed = moments.toss + DOT_TOSS_FRAMES  # good as new
        self.rest(0.4, lean=0.3, arms=SHOVE)

    def _sit_until(self, frame: int, slide: float = 0.0) -> None:
        """sit on the floor with legs out, sliding a bit first."""
        frames = frame - self.now
        start_x = self.x
        feet = [(8.5 * self.facing, 1), (10 * self.facing, 1)]
        for i in range(frames):
            self.x = start_x + slide * (1 - (1 - (i + 1) / frames) ** 2)
            wobble = math.sin(i * 0.55) * max(0, 1 - i / 40)
            self.pose(self.x, RULE_Y - 2, feet, -0.35 + 0.35 * wobble, PROP_UP)

    def _perch(self, kick: float, lean: float) -> None:
        """one frame of sitting on a ledge."""
        feet = [((7 + kick) * self.facing, 7), ((7 - kick) * self.facing, 8)]
        self.pose(self.x, self.floor - 2, feet, lean, LEAN_ON_LAP)

    def _swing_legs(self, seconds: float) -> None:
        for i in range(to_frames(seconds)):
            self._perch(kick=1.8 * math.sin(i / FPS * 9), lean=0)

    def _sleep_until(self, frame: int) -> None:
        """nod off, then nearly tip over at the end."""
        frames = frame - self.now
        for i in range(frames):
            nod = mix(0.1, 0.55, ease(i / 25)) + 0.08 * math.sin(i / FPS * 3)
            tip = ease((i - frames + 14) / 14)
            self._perch(kick=0, lean=nod + 0.6 * tip)
