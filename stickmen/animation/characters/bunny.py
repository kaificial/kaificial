"""the bunny, which uses ready-made drawings instead of moving joints."""

import math
from dataclasses import dataclass

from ..moments import Moments
from ..page import Page
from ..timing import ease
from .performer import Performer
from .stick_figure import Pose


@dataclass(frozen=True)
class BunnyPose:
    """how the bunny looks on one frame. body and ears are names of drawings."""

    x: float
    up: float
    body: str
    ears: str
    awake: bool
    facing: int


class Bunny(Performer):
    def __init__(self):
        super().__init__(-18, facing=1)

    def perform(
        self, page: Page, moments: Moments, jumper_poses: list[Pose | None]
    ) -> None:
        self._bound(112, 26, 10, 7)  # nobody else around yet
        self._sit_until(self.now + 12)
        self.facing = -1  # someone's coming
        self._sit_until(self.now + 14)
        self._bound(page.nap_x, 26, 10, 7)
        self.facing = -1
        self._sit_until(self.now + 5)
        self._sit_until(moments.bump + 2, body="loaf", awake=False)
        self._jump(13)  # so much for the nap
        self._sit_until(moments.grab + 3)
        self._jump(7, 9)
        self._jump(7, 9)
        chased = next(
            frame
            for frame, pose in enumerate(jumper_poses)
            if frame > moments.grab and pose and pose.x > self.x - 62
        )
        self._sit_until(chased)
        self._bound(page.width + 20, 32, 9, 8)  # run, the jumper is coming!

    def _pose(
        self, body: str, up: float = 0.0, ears: str = "up", awake: bool = True
    ) -> None:
        self.poses.append(BunnyPose(self.x, up, body, ears, awake, self.facing))

    def _sit_until(self, frame: int, body: str = "stand", awake: bool = True) -> None:
        """sit there, blinking and flicking its ears."""
        for i in range(frame - self.now):
            flicking = i % 34 in (14, 15, 16, 20, 21, 22)
            blinking = i % 40 in (27, 28, 29)
            ears = "flicked" if flicking else "up"
            self._pose(body, ears=ears, awake=awake and not blinking)

    def _bound(self, target: float, hop: float, frames: int, height: float) -> None:
        """run like a bunny: tuck in, stretch out, repeat."""
        self.face(target)
        hops = max(1, round(abs(target - self.x) / hop))
        start_x, stride = self.x, (target - self.x) / hops
        for hops_done in range(hops):
            for i in range(1, frames + 1):
                t = i / frames
                air = min(t / 0.8, 1)  # touches the ground for a moment between hops
                self.x = start_x + stride * (hops_done + ease(air) * 0.5 + air * 0.5)
                up = height * math.sin(math.pi * air)
                if 0.1 < t < 0.65:
                    self._pose("stretch", up, ears="back")
                else:
                    self._pose("tuck", up, ears="flicked")

    def _jump(self, height: float, frames: int = 11) -> None:
        """jump straight up."""
        for i in range(1, frames + 1):
            body = "stand" if i < frames - 1 else "tuck"
            self._pose(body, height * math.sin(math.pi * i / frames))
