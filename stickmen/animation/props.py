"""the things that move on their own: the coin, the stolen dot, the string and so on."""

import math

from .moments import Moments
from .page import STOLEN_DOT_LETTER, Page
from .pixel_art import BIG_Z, COIN_SPIN, LIGHT_STICK, SMALL_Z
from .pixels import Film, Pixels, Point, add_line, art_pixels, blank_film
from .settings import FPS, GRAVITY, HIP_HEIGHT, PIXEL, RULE_Y, TALL_LETTER_Y
from .timing import ease, mix

HANDLE_LENGTH = 7  # of the light stick, in pixels
CARRY_HEIGHT = 22  # how far above the hips a carried dot is


def coin_path(page: Page) -> list[Point]:
    """where the coin is on each frame, until it stops bouncing."""
    x, y = page.coin_word.x + 14, page.first_line_y - 12
    speed_x, speed_y = 46, -math.sqrt(2 * GRAVITY * 42)
    path, substeps = [], 10
    dt = 1 / FPS / substeps
    while True:
        path.append((x, y))
        for _ in range(substeps):
            speed_y += GRAVITY * dt
            x, y = x + speed_x * dt, y + speed_y * dt
            if y >= page.ground_y and speed_y > 0:
                y, speed_y, speed_x = page.ground_y, -speed_y * 0.56, speed_x * 0.85
                if speed_y > -45:
                    path.append((x, y))
                    return path


def coin_films(page: Page, moments: Moments, length: int) -> tuple[Film, Film]:
    """the coin with its sparkle when it gets picked up, and the shine on it."""
    path = coin_path(page)
    coin, shine = blank_film(length), blank_film(length)
    for frame in range(moments.bump, moments.grab + 3):
        age = frame - moments.bump
        x, y = path[min(age, len(path) - 1)]
        art, glint = COIN_SPIN[age // 3 % len(COIN_SPIN)]
        left, top = round(x / PIXEL - 2.5), round(y / PIXEL) - 6
        coin[frame] = art_pixels(art, left, top)
        if glint:
            across, down, height = glint
            shine[frame] = {(left + across, top + down + j) for j in range(height)}

    x, y = round(path[-1][0] / PIXEL), round(page.ground_y / PIXEL) - 3
    for i in range(9):
        coin[moments.grab + 3 + i] = _sparkle(x, y, 2 + i // 2, corners=i < 6)
    return coin, shine


def _sparkle(x: int, y: int, radius: int, corners: bool) -> Pixels:
    """dots spreading out from the middle."""
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]
    if corners:
        directions += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    return {(x + dx * radius, y + dy * radius) for dx, dy in directions}


def stolen_dot_path(
    page: Page, moments: Moments, pusher_poses: list, thief_poses: list, length: int
) -> list[Point | None]:
    """where the stolen dot is on each frame, or none when it's where it should be."""
    home = (page.letters[STOLEN_DOT_LETTER].x, TALL_LETTER_Y + 2)
    hook = (page.caught_word.x, 54)

    def held(poses: list, frame: int) -> Point:
        return poses[frame].x, poses[frame].hip_y - CARRY_HEIGHT

    path = [None] * length
    for frame in range(moments.steal, moments.fixed):
        height = 0
        if frame < moments.snag:
            start, end = home, held(thief_poses, frame)
            t = (frame - moments.steal) / 5
        elif frame < moments.back:
            start, end = held(thief_poses, moments.snag), hook
            t = (frame - moments.snag) / 9
        elif frame < moments.toss:
            start, end = hook, held(pusher_poses, frame)
            t = (frame - moments.back) / 4
        else:
            start, end = held(pusher_poses, frame), home
            t = (frame - moments.toss) / (moments.fixed - moments.toss)
            height = 14 * math.sin(math.pi * t)
        t = min(t, 1)
        path[frame] = (mix(start[0], end[0], t), mix(start[1], end[1], t) - height)
    return path


def dot_film(path: list[Point | None]) -> Film:
    film = blank_film(len(path))
    for pixels, spot in zip(film, path):
        if spot:
            x, y = round(spot[0] / PIXEL), round(spot[1] / PIXEL)
            pixels |= {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return film


def string_film(
    page: Page,
    moments: Moments,
    rod_tips: list[Point | None],
    dot_path: list[Point | None],
    word_motion: list[tuple[float, float]],
) -> Film:
    """the string, from the end of the rod to whatever is on it."""
    film = blank_film(len(rod_tips))
    word = page.caught_word

    def between(start: Point, end: Point, t: float) -> Point:
        return mix(start[0], end[0], t), mix(start[1], end[1], t)

    for frame in range(moments.cast, moments.back + 1):
        tip = rod_tips[frame]
        loose = (tip[0], tip[1] + 10)
        if frame < moments.drop:
            x, y = word_motion[frame]
            on_word = (word.x + x, word.y - 10 + y)
            end = between(tip, on_word, ease((frame - moments.cast) / 9))
        elif frame < moments.snag - 5:
            end = loose
        elif frame < moments.snag:
            end = between(loose, dot_path[moments.snag], (frame - moments.snag + 6) / 6)
        elif frame < moments.back:
            end = dot_path[frame]
        else:
            end = loose
        add_line(film[frame], tip, end)
    return film


def add_light_stick(pixels: Pixels, hand: Point, tilt: float) -> None:
    """puts the light stick in a hand, leaning whichever way it's being waved."""
    x, y = round(hand[0] / PIXEL), round(hand[1] / PIXEL)
    top_x, top_y = x + round(HANDLE_LENGTH * tilt), y - HANDLE_LENGTH
    add_line(pixels, (x * PIXEL, (y + 1) * PIXEL), (top_x * PIXEL, top_y * PIXEL))
    for row, marks in enumerate(LIGHT_STICK):
        for column, mark in enumerate(marks):
            spot = (top_x + column - 4, top_y - len(LIGHT_STICK) + row)
            if mark == "#":
                pixels.add(spot)
            elif mark == ".":
                pixels.discard(spot)


def lost_light_stick_film(page: Page, moments: Moments, length: int) -> Film:
    """the light stick drifting up and off the page like a lost balloon."""
    film = blank_film(length)
    for frame in range(moments.hit + 1, length):
        t = (frame - moments.hit) / FPS
        x = page.fan_word.x - 8 - 42 * t - 14 * ease(t / 0.4) + 4 * math.sin(2.6 * t)
        y = RULE_Y - HIP_HEIGHT - 11 - 4 * t - 2.2 * t * t + 2 * math.sin(3.4 * t)
        if y < -4:
            break
        add_light_stick(film[frame], (x, y), 0.25 * math.cos(2.6 * t))
    return film


def tears_film(fan_x: float, moments: Moments, length: int) -> Film:
    """little drops that fall while the fan is curled up."""
    film = blank_film(length)
    for start in (24, 48, 72):
        for i in range(9):
            drop = (round(fan_x / PIXEL) - 8, round((RULE_Y - 9 + i) / PIXEL))
            film[moments.sad + start + i] = {drop}
    return film


def snores_film(page: Page, moments: Moments, length: int) -> Film:
    """little z's that drift up during the nap."""
    film = blank_film(length)
    for start in range(moments.nap + 16, moments.fall - 24, 20):
        for i in range(26):
            left = round((page.name_end + 13 + i * 0.5 + 2 * math.sin(i / 5)) / PIXEL)
            top = round((20 - i * 0.7) / PIXEL)
            film[start + i] |= art_pixels(BIG_Z if i > 9 else SMALL_Z, left, top)
    return film
