"""small helpers for turning time into movement."""

import math

from .settings import FPS


def to_frames(seconds: float) -> int:
    return round(seconds * FPS)


def ease(t: float) -> float:
    """goes from 0 to 1, starting and ending gently."""
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def mix(a: float, b: float, t: float) -> float:
    """the spot part of the way from a to b."""
    return a + (b - a) * t


def pace(
    distance: float, speed: float, step: float, max_seconds: float
) -> tuple[float, float]:
    """speeds up a long walk so it doesn't take too long. gives back (speed, step)."""
    hurry = max(1, distance / speed / max_seconds)
    return speed * hurry, step * math.sqrt(hurry)
