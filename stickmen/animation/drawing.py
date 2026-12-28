"""turns poses into pixels."""

import math
from dataclasses import replace

from .characters import BunnyPose, Pose
from .pixel_art import (
    ANGLER_HEAD,
    BUNNY_BODIES,
    BUNNY_EAR_LEAN,
    BUNNY_EARS,
    BUNNY_FACE_ASLEEP,
    BUNNY_FACE_AWAKE,
    FAN_HEAD,
)
from .pixels import Pixels, Point, add_line
from .props import add_light_stick
from .settings import PIXEL
from .timing import mix

HALF_LEG = 5.5  # from the hip to the knee, and from the knee to the foot
TORSO = 8
UPPER_ARM = FOREARM = 4.5
HEAD_WIDTH = 5
ROD_LENGTH = 19
LOOSENESS = 0.45  # how quickly the arms and body catch up. 1 is right away.


def smooth(poses: list[Pose | None]) -> list[Pose | None]:
    """makes the arms and body follow a little late so they look loose.

    after this, the angles are measured on the page instead of from the way they face.
    it runs the story twice so the end lines up with the start.
    """
    angles, smoothed = None, []
    for pose in poses * 2:
        if pose is None:
            angles = None
            smoothed.append(None)
            continue
        target = [pose.lean, *pose.arms[0], *pose.arms[1]]
        target = [angle * pose.facing for angle in target]
        if angles is None:
            angles = target
        else:
            angles = [mix(a, b, LOOSENESS) for a, b in zip(angles, target)]
        lean, shoulder_1, elbow_1, shoulder_2, elbow_2 = angles
        arms = ((shoulder_1, elbow_1), (shoulder_2, elbow_2))
        smoothed.append(replace(pose, lean=lean, arms=arms))
    return smoothed[len(poses) :]


def _bend_leg(foot: Point, side: int) -> tuple[Point, Point]:
    """finds the knee between the hip and the foot. gives back (knee, foot).

    if the foot is too far away, it gets pulled closer.
    """
    x, y = foot
    distance = math.hypot(x, y)
    reach = min(distance, 2 * HALF_LEG - 0.05)
    x, y = x / distance, y / distance
    along = reach / 2
    out = math.sqrt(HALF_LEG * HALF_LEG - along * along) * side
    return (x * along + y * out, y * along - x * out), (x * reach, y * reach)


class _Skeleton:
    """where the joints of a smoothed pose end up."""

    def __init__(self, pose: Pose):
        self._pose = pose
        self._cos, self._sin = math.cos(pose.spin), math.sin(pose.spin)
        self._neck = (TORSO * math.sin(pose.lean), -TORSO * math.cos(pose.lean))
        self.hip = self.to_page(0, 0)
        self.neck = self.to_page(*self._neck)

    def to_page(self, x: float, y: float) -> Point:
        """from a spot on the body, measured from the hip, to a spot on the page."""
        return (
            self._pose.x + x * self._cos - y * self._sin,
            self._pose.hip_y + x * self._sin + y * self._cos,
        )

    def above_neck(self, distance: float) -> Point:
        lean = self._pose.lean
        return self.to_page(
            self._neck[0] + distance * math.sin(lean),
            self._neck[1] - distance * math.cos(lean),
        )

    def legs(self) -> list[list[Point]]:
        """the joints of each leg, from the hip to the foot."""
        legs = []
        for foot in self._pose.feet:
            knee, (foot_x, foot_y) = _bend_leg(foot, self._pose.facing)
            legs.append(
                [self.hip, self.to_page(*knee), self.to_page(foot_x, foot_y - 0.5)]
            )
        return legs

    def arms(self) -> list[list[Point]]:
        """the joints of each arm, from the shoulder to the hand."""
        x, y = self._neck[0] * 0.8, self._neck[1] * 0.8
        arms = []
        for upper, bend in self._pose.arms:
            elbow_x = x + UPPER_ARM * math.sin(upper)
            elbow_y = y + UPPER_ARM * math.cos(upper)
            hand_x = elbow_x + FOREARM * math.sin(upper + bend)
            hand_y = elbow_y + FOREARM * math.cos(upper + bend)
            joints = ((x, y), (elbow_x, elbow_y), (hand_x, hand_y))
            arms.append([self.to_page(*joint) for joint in joints])
        return arms

    def front_hand(self) -> Point:
        return self.arms()[0][-1]


def _add_head(pixels: Pixels, centre: Point, art: list[str], facing: int) -> None:
    left = round(centre[0] / PIXEL - HEAD_WIDTH / 2)
    top = round(centre[1] / PIXEL - len(art) / 2)
    # keep the head empty inside
    pixels -= {(left + i, top + j) for i in range(HEAD_WIDTH) for j in range(len(art))}
    for row, marks in enumerate(art):
        overhang = (len(marks) - HEAD_WIDTH) // 2  # wider heads stick out on both sides
        for i, mark in enumerate(marks):
            if mark == "#":
                column = i - overhang
                if facing < 0:
                    column = HEAD_WIDTH - 1 - column
                pixels.add((left + column, top + row))


def draw_stick_figure(pose: Pose | None, head: list[str]) -> Pixels:
    if pose is None:
        return set()
    pixels, skeleton = set(), _Skeleton(pose)
    add_line(pixels, skeleton.hip, skeleton.neck)
    for start, middle, end in skeleton.legs() + skeleton.arms():
        add_line(pixels, start, middle)
        add_line(pixels, middle, end)
    head_centre = skeleton.above_neck(len(head) * PIXEL / 2)
    _add_head(pixels, head_centre, head, pose.facing)
    return pixels


def draw_fan(pose: Pose | None, has_light_stick: bool) -> Pixels:
    pixels = draw_stick_figure(pose, FAN_HEAD)
    if pose and has_light_stick:
        shoulder = pose.arms[0][0]
        tilt = (abs(shoulder) - 1.6) * 3 * pose.facing
        add_light_stick(pixels, _Skeleton(pose).front_hand(), tilt)
    return pixels


def rod_tip(pose: Pose | None) -> Point | None:
    """the end of the fishing rod. it points higher when the arm is lifted."""
    if pose is None:
        return None
    x, y = _Skeleton(pose).front_hand()
    shoulder = pose.arms[0][0]
    pitch = 0.8 + (abs(shoulder) - 1.4) * 0.9
    return (
        x + ROD_LENGTH * pose.facing * math.cos(pitch),
        y - ROD_LENGTH * math.sin(pitch),
    )


def draw_angler(pose: Pose | None) -> Pixels:
    pixels = draw_stick_figure(pose, ANGLER_HEAD)
    if pose:
        add_line(pixels, _Skeleton(pose).front_hand(), rod_tip(pose))
    return pixels


def draw_bunny(pose: BunnyPose | None, ground_y: float) -> Pixels:
    if pose is None:
        return set()
    body, head_column, head_height = BUNNY_BODIES[pose.body]
    face = BUNNY_FACE_AWAKE if pose.awake else BUNNY_FACE_ASLEEP
    face_lean = (0,) * len(face)
    head_lean = BUNNY_EAR_LEAN[pose.ears] + face_lean

    marks = {}  # the head goes on second, so it covers the body
    for row, line in enumerate(body):
        marks.update({(i, row): mark for i, mark in enumerate(line) if mark != " "})
    for row, (line, lean) in enumerate(zip(BUNNY_EARS + face, head_lean)):
        left, y = head_column - lean, row - head_height
        marks.update(
            {(left + i, y): mark for i, mark in enumerate(line) if mark != " "}
        )

    middle = round(pose.x / PIXEL)
    top = round((ground_y - pose.up) / PIXEL) - len(body)
    return {
        (middle + (column - 7 if pose.facing > 0 else 6 - column), top + row)
        for (column, row), mark in marks.items()
        if mark == "#"
    }
