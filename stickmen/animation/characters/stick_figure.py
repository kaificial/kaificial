"""the moves a stick figure can do."""

import math
from dataclasses import dataclass, replace

from ..pixels import Point
from ..settings import FPS, GRAVITY, HIP_HEIGHT
from ..timing import ease, mix, to_frames
from .performer import Performer

Arms = tuple[Point, Point]

# (shoulder, elbow) for each arm. 0 is straight down and + is forward.
HANG: Arms = ((0.25, 0.3), (-0.2, 0.3))
CHEER: Arms = ((2.9, 0.1), (-0.5, 0.4))
CARRY: Arms = ((2.8, 0.2), (-2.8, -0.2))
FLAIL: Arms = ((2.4, 0.6), (-2.2, -0.6))
PANIC: Arms = ((1.3, 1.2), (-1.3, -1.2))
HOLD_ROD: Arms = ((1.4, 0.2), (1.1, 0.4))
SHOVE: Arms = ((1.45, 0.15), (1.15, 0.35))
REACH: Arms = ((2.6, 0.1), (2.2, 0.2))
DROOP: Arms = ((0.35, 0.1), (0.2, 0.1))
PUNCH_UP: Arms = ((3.0, 0.1), (-0.4, 0.3))
SWING_BACK: Arms = ((-1.0, 0.5), (-1.2, 0.5))
SNEAK: Arms = ((-0.9, 0.5), (-1.1, 0.5))
SHADE_EYES: Arms = ((1.9, 0.9), (-0.3, 0.3))
LEAN_ON_LAP: Arms = ((0.6, 0.5), (0.4, 0.5))
PROP_UP: Arms = ((-0.7, -0.2), (-0.9, -0.2))


@dataclass(frozen=True)
class Pose:
    """how a stick figure looks on one frame."""

    x: float
    hip_y: float
    feet: list[Point]  # measured from the hip
    lean: float
    arms: Arms
    spin: float  # turns the whole body
    facing: int


class StickFigure(Performer):
    def __init__(self, x: float, floor: float, facing: int, start: int = 0):
        super().__init__(x, facing)
        self.floor = floor
        self.hide_until(start)

    def pose(
        self,
        x: float,
        hip_y: float,
        feet: list[Point],
        lean: float = 0.0,
        arms: Arms = HANG,
        spin: float = 0.0,
    ) -> None:
        self.poses.append(Pose(x, hip_y, feet, lean, arms, spin, self.facing))

    def change_arms(self, start: int, arms: Arms) -> None:
        """go back and change what the arms were doing since this frame."""
        for frame in range(start, self.now):
            self.poses[frame] = replace(self.poses[frame], arms=arms)

    def stand_until(self, frame: int, lean: float = 0.0, arms: Arms = HANG) -> None:
        """stand still, breathing a little."""
        for i in range(frame - self.now):
            sway = math.sin(i / FPS * 2.6)
            hip = HIP_HEIGHT + 0.5 * sway
            feet = [(-2.5, hip), (2.5, hip)]
            self.pose(self.x, self.floor - hip, feet, lean + 0.04 * sway, arms)

    def rest(self, seconds: float, lean: float = 0.0, arms: Arms = HANG) -> None:
        self.stand_until(self.now + to_frames(seconds), lean, arms)

    def _plan_steps(
        self, target: float, speed: float, step: float
    ) -> tuple[int, int, float]:
        """splits a walk into equal steps. gives back (steps, frames each, stride)."""
        distance = abs(target - self.x)
        steps = max(1, round(distance / step))
        frames = max(3, round(distance / steps / speed * FPS))
        return steps, frames, (target - self.x) / steps

    def go(
        self, target: float, speed: float, step: float, lean: float, lift: float
    ) -> None:
        """walk or run to a spot. lift is how high the feet come up."""
        self.face(target)
        steps, frames, stride = self._plan_steps(target, speed, step)
        start_x = self.x
        for i in range(1, steps * frames + 1):
            u = i / frames
            self.x = start_x + stride * u
            hip = HIP_HEIGHT + lift * 0.25 * abs(math.sin(math.pi * u))
            feet = []
            for phase in (0, 1):
                # the first half is on the ground and the second half is in the air
                cycle = (u + phase) % 2
                if cycle < 1:
                    feet.append((stride * (0.5 - cycle), hip))
                else:
                    foot_lift = lift * math.sin(math.pi * (cycle - 1))
                    feet.append((stride * (ease(cycle - 1) - 0.5), hip - foot_lift))
            swing = math.cos(math.pi * u) * min(lift / 4, 1.1)
            arms = ((swing, 0.9), (-swing, 0.9))
            self.pose(self.x, self.floor - hip, feet, lean, arms)

    def skip(self, target: float, speed: float, step: float, arms: Arms) -> None:
        """skip along happily, one hop per step with a knee up."""
        self.face(target)
        steps, frames, stride = self._plan_steps(target, speed, step)
        start_x = self.x
        reach = 5 * self.facing
        for i in range(1, steps * frames + 1):
            hop, u = divmod(i / frames, 1)
            air = math.sin(math.pi * u)
            self.x = start_x + stride * (hop + u)
            feet = [
                (mix(reach, -reach, u), HIP_HEIGHT + 0.8 * air),
                (mix(-reach, reach, ease(u)), HIP_HEIGHT - 5 * air),
            ]
            if hop % 2 == 0:
                feet.reverse()
            self.pose(self.x, self.floor - HIP_HEIGHT - 5 * air, feet, -0.08, arms)

    def crouch(self, seconds: float = 0.17) -> None:
        """bend down, ready to jump."""
        frames = to_frames(seconds)
        for i in range(1, frames + 1):
            hip = HIP_HEIGHT - 4.5 * ease(i / frames)
            feet = [(-2.5, hip), (2.5, hip)]
            self.pose(self.x, self.floor - hip, feet, 0.4, SWING_BACK)

    def fly(
        self,
        distance: float,
        height: float,
        arms: Arms,
        spin: float = 0.0,
        land_hip: float = HIP_HEIGHT,
        tuck: float = 4.0,
        bonk: bool = False,
    ) -> float:
        """jump, and give back how many seconds the way up took.

        use bonk when they hit their head on something.
        """
        start_x, start_y = self.x, self.poses[-1].hip_y
        end_y = self.floor - land_hip
        top_y = self.floor - HIP_HEIGHT - height
        rise = math.sqrt(2 * (start_y - top_y) / GRAVITY) * (0.7 if bonk else 1)
        fall = math.sqrt(2 * (end_y - top_y) / GRAVITY)
        frames = to_frames(rise + fall)
        for i in range(1, frames):
            t = i / frames
            seconds = t * (rise + fall)
            if seconds < rise:
                slowdown = 1.3 if bonk else 2
                y = mix(start_y, top_y, 1 - (1 - seconds / rise) ** slowdown)
            else:
                y = top_y + GRAVITY * (seconds - rise) ** 2 / 2
            knees = tuck * math.sin(math.pi * t)
            feet = [(-3.5, HIP_HEIGHT - knees * 0.5), (3, HIP_HEIGHT - knees)]
            x = start_x + distance * t
            self.pose(x, min(y, end_y), feet, 0.05, arms, spin * ease(t))
        self.x = start_x + distance
        return rise

    def absorb(self, seconds: float = 0.27) -> None:
        """bend the knees after a landing."""
        frames = to_frames(seconds)
        for i in range(frames):
            left = 1 - i / frames
            hip = HIP_HEIGHT - 4.5 * math.sin(math.pi * (i + 1) / frames) * left
            self.pose(self.x, self.floor - hip, [(-3, hip), (3, hip)], 0.3 * left)
