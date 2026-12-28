"""draws every frame of the story, one layer per character or prop."""

from dataclasses import dataclass
from itertools import groupby

from .drawing import (
    draw_angler,
    draw_bunny,
    draw_fan,
    draw_stick_figure,
    rod_tip,
    smooth,
)
from .page import Page
from .pixel_art import JUMPER_HEAD, PUSHER_HEAD, THIEF_HEAD
from .pixels import Film, Pixels
from .props import (
    coin_films,
    dot_film,
    lost_light_stick_film,
    snores_film,
    stolen_dot_path,
    string_film,
    tears_film,
)
from .story import Story
from .word_motion import caught_word_motion

NOTHING = "M-9 0"  # a path that doesn't draw anything


@dataclass(frozen=True)
class Layer:
    paths: list[str]  # one svg path per frame
    colour: str  # the name of a colour in the theme


def _strokes(pixels: Pixels) -> str:
    """turns pixels into short lines, which keeps the file small."""
    path = []
    by_row = sorted(pixels, key=lambda pixel: (pixel[1], pixel[0]))
    for y, row in groupby(by_row, key=lambda pixel: pixel[1]):
        columns = enumerate(x for x, _ in row)
        # side by side pixels all have the same gap between their place and their x
        for _, group in groupby(columns, key=lambda item: item[1] - item[0]):
            run = [x for _, x in group]
            path.append(f"M{run[0]} {y}h{len(run)}")
    return "".join(path) or NOTHING


def _layer(film: Film, colour: str = "ink") -> Layer:
    return Layer([_strokes(pixels) for pixels in film], colour)


def build_layers(page: Page, story: Story) -> list[Layer]:
    """everything drawn in pixels, from back to front."""
    moments, length = story.moments, story.length
    pusher, thief = story.pusher.poses, story.thief.poses
    dot_path = stolen_dot_path(page, moments, pusher, thief, length)
    word_motion = caught_word_motion(page, moments, length)
    angler = smooth(story.angler.poses)
    rod_tips = [rod_tip(pose) for pose in angler]
    fan = [
        draw_fan(pose, has_light_stick=frame <= moments.hit)
        for frame, pose in enumerate(smooth(story.fan.poses))
    ]
    sad_fan_x = story.fan.poses[moments.sad].x
    coin, shine = coin_films(page, moments, length)
    return [
        _layer(string_film(page, moments, rod_tips, dot_path, word_motion), "string"),
        _layer([draw_angler(pose) for pose in angler]),
        _layer([draw_stick_figure(pose, THIEF_HEAD) for pose in smooth(thief)]),
        _layer(dot_film(dot_path)),
        _layer([draw_stick_figure(pose, PUSHER_HEAD) for pose in smooth(pusher)]),
        _layer(
            [
                draw_stick_figure(pose, JUMPER_HEAD)
                for pose in smooth(story.jumper.poses)
            ]
        ),
        _layer([draw_bunny(pose, page.ground_y) for pose in story.bunny.poses]),
        _layer(fan),
        _layer(lost_light_stick_film(page, moments, length)),
        _layer(tears_film(sad_fan_x, moments, length)),
        _layer(snores_film(page, moments, length)),
        _layer(coin, "coin"),
        _layer(shine, "shine"),
    ]
