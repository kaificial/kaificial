"""writes the finished picture as an svg."""

import html
import re
from collections.abc import Sequence

from .layers import Layer
from .page import STOLEN_DOT_LETTER, Page
from .settings import ABOUT, FPS, NAME, NAME_Y, PIXEL, RULE_Y, Theme
from .story import Story
from .word_motion import letter_motion, rule_motion, word_motions

# shows a still picture to people who turn animations off
STYLE = (
    "<style>.still{display:none}@media(prefers-reduced-motion:reduce)"
    "{.still{display:inline}.moving{display:none}}</style>"
)


def render_svg(page: Page, story: Story, layers: list[Layer], theme: Theme) -> str:
    title = html.escape(f"{NAME}. {ABOUT}")
    moving = _Scene(page, story, layers, theme, moving=True).render()
    still = _Scene(page, story, layers, theme, moving=False).render()
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page.width}" '
        f'height="{page.height}" viewBox="0 0 {page.width} {page.height}" role="img">'
        f"<title>{title}</title>{STYLE}"
        f'<g class="moving">{moving}</g>'
        f'<g class="still">{still}</g></svg>'
    )


def _flipbook(
    frames: Sequence, attribute: str, tag: str = "animate", extra: str = ""
) -> str:
    """plays the frames like a flipbook, skipping any that didn't change."""
    values, times = [], []
    for i, value in enumerate(frames):
        if not values or value != values[-1]:
            values.append(value)
            times.append(f"{i / len(frames):.5f}".rstrip("0").rstrip(".") or "0")
    return (
        f'<{tag} attributeName="{attribute}"{extra} dur="{len(frames) / FPS:g}s" '
        f'repeatCount="indefinite" calcMode="discrete" keyTimes="{";".join(times)}" '
        f'values="{";".join(map(str, values))}"/>'
    )


class _Scene:
    """the markup for one theme, either moving or still."""

    def __init__(
        self,
        page: Page,
        story: Story,
        layers: list[Layer],
        theme: Theme,
        moving: bool,
    ):
        self._page = page
        self._moments = story.moments
        self._length = story.length
        self._layers = layers
        self._theme = theme
        self._moving = moving

    def render(self) -> str:
        return (
            f'{self._rule()}<g fill="{self._theme.ink}">'
            f"{self._name()}{self._words()}</g>"
            f"{self._ground()}{self._drawings()}"
        )

    def _animate(self, attribute: str, frames: Sequence) -> str:
        return _flipbook(frames, attribute) if self._moving else ""

    def _animate_transform(self, kind: str, frames: Sequence) -> str:
        if not self._moving:
            return ""
        return _flipbook(frames, "transform", "animateTransform", f' type="{kind}"')

    def _rule(self) -> str:
        """the line under the name. it bulges when a word hits it."""
        width = self._page.width
        paths = [
            f"M0 {RULE_Y}.5H{x - 40:.0f}c20 0 20 {up:g} 40 {up:g}"
            f"s20 {-up:g} 40 {-up:g}H{width}"
            for x, up in rule_motion(self._page, self._moments, self._length)
        ]
        return (
            f'<path d="{paths[0]}" fill="none" stroke="{self._theme.rule}">'
            f"{self._animate('d', paths)}</path>"
        )

    def _name(self) -> str:
        markup = []
        for i, letter in enumerate(self._page.letters):
            if letter.text == " ":
                continue
            outline = self._page.name_font.outline(letter.text, 0, 0)
            if i == STOLEN_DOT_LETTER:
                shape = self._letter_with_loose_dot(outline)
            else:
                shape = f'<path d="{outline}"/>'
            slides, tilts = zip(*letter_motion(i, self._moments, self._length))
            markup.append(
                f'<g transform="translate({letter.x:.1f} {NAME_Y})">'
                f"<g>{self._animate_transform('translate', slides)}"
                f"<g>{self._animate_transform('skewX', tilts)}{shape}</g></g></g>"
            )
        return "".join(markup)

    def _letter_with_loose_dot(self, outline: str) -> str:
        """splits off the dot so it can disappear while it's stolen."""

        def first_y(part: str) -> float:
            return float(re.split("[ ,HVLQZ]", part)[1])

        dot, stem = sorted(outline.split("M")[1:], key=first_y)
        steal, fixed = self._moments.steal, self._moments.fixed
        visible = [int(not steal <= frame < fixed) for frame in range(self._length)]
        return (
            f'<path d="M{stem}"/>'
            f'<path d="M{dot}">{self._animate("opacity", visible)}</path>'
        )

    def _words(self) -> str:
        motions = word_motions(self._page, self._moments, self._length)
        markup = []
        for word in self._page.words:
            outline = self._page.text_font.outline(word.text, word.x, word.y)
            shape = f'<path d="{outline}"/>'
            if word.text in motions:
                moves = [f"{x:g} {y:g}" for x, y in motions[word.text]]
                shape = f"<g>{self._animate_transform('translate', moves)}{shape}</g>"
            markup.append(shape)
        return "".join(markup)

    def _ground(self) -> str:
        return (
            f'<path d="M0 {self._page.ground_y}.5H{self._page.width}" '
            f'stroke="{self._theme.rule}"/>'
        )

    def _drawings(self) -> str:
        markup = []
        for layer in self._layers:
            first = layer.paths[0 if self._moving else self._moments.still]
            colour = getattr(self._theme, layer.colour)
            animation = self._animate("d", layer.paths)
            markup.append(f'<path d="{first}" stroke="{colour}">{animation}</path>')
        return (
            '<g fill="none" shape-rendering="crispEdges" '
            f'transform="scale({PIXEL})translate(0 .5)">{"".join(markup)}</g>'
        )
