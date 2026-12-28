"""the one waving a light stick, who loses it and goes home sad."""

import math
from dataclasses import replace

from ..moments import Moments
from ..page import Page
from ..settings import FPS, HIP_HEIGHT, RULE_Y
from ..timing import ease, mix, pace, to_frames
from .stick_figure import DROOP, FLAIL, REACH, Arms, StickFigure


def wave_at(frame: int) -> float:
    """goes back and forth between -1 and 1, once a second."""
    return math.sin(2 * math.pi * frame / FPS)


def waving_arms(frame: int) -> Arms:
    wave = wave_at(frame)
    return (1.6 + 0.2 * wave, 0.8), (-0.5 + 0.2 * wave, 0.5)


class Fan(StickFigure):
    def __init__(self, page: Page):
        super().__init__(page.width + 22, RULE_Y, facing=-1)

    def perform(self, page: Page, moments: Moments) -> None:
        self._walk_in_waving(page)
        self._cheer_until_hit(moments)
        self._lose_the_light_stick()
        moments.sad = self.now
        self._curl_up(3.2)
        self._go_home(page)

    def _walk_in_waving(self, page: Page) -> None:
        target = page.fan_word.x
        # has to be there in time for the coin
        self.go(target, *pace(self.x - target, 36, 7, 5.5), 0.05, 2.5)
        self.poses = [
            replace(pose, arms=waving_arms(frame))
            for frame, pose in enumerate(self.poses)
        ]

    def _cheer_until_hit(self, moments: Moments) -> None:
        while self.now <= moments.hit:
            wave, up = wave_at(self.now), 0
            for moment in (moments.bump, moments.grab):  # jumps at the exciting parts
                since = self.now - moment - 3
                if 0 <= since < 12:
                    up = 9 * math.sin(math.pi * since / 12)
            hip, sway = HIP_HEIGHT - 1.2 * abs(wave), 1.5 * wave
            feet = [(-3 - sway, hip), (3 - sway, hip)]
            arms = waving_arms(self.now)
            self.pose(self.x + sway, RULE_Y - hip - up, feet, 0.08 * wave, arms)

    def _lose_the_light_stick(self) -> None:
        self.fly(14, 15, FLAIL)  # lets go
        self.absorb()
        self.rest(0.35, lean=-0.2, arms=REACH)
        self.crouch(0.13)
        self.fly(-9, 13, REACH)  # can't reach it
        self.absorb()
        self.rest(1.6, lean=-0.2, arms=REACH)
        self.rest(0.6, lean=0.35, arms=DROOP)

    def _curl_up(self, seconds: float) -> None:
        """sink down and hug their knees, sniffling."""
        for i in range(to_frames(seconds)):
            down = ease(i / 14)
            sniff = 0.08 * math.sin(i * 0.9) if i % 40 > 26 else 0
            hip = mix(HIP_HEIGHT, 2, down)
            feet = [
                (mix(-2.5, 5 * self.facing, down), hip),
                (mix(2.5, 6.5 * self.facing, down), hip),
            ]
            arms = ((mix(0.3, 1.0, down), 0.3), (mix(0.2, 0.7, down), 0.4))
            lean = mix(0.35, 0.6, down) + sniff
            self.pose(self.x, self.floor - hip, feet, lean, arms)

    def _go_home(self, page: Page) -> None:
        self.rest(0.4, lean=0.4, arms=DROOP)
        target = page.width + 22
        self.go(target, *pace(target - self.x, 34, 6, 6.5), 0.4, 1.5)
