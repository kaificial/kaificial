#!/usr/bin/env python3
"""makes the animation at the top of my github profile, in light and dark mode.

    pip install -r requirements.txt
    python make_stickmen.py

github doesn't run javascript in a readme, so all the movement is saved inside the svg.
"""

from dataclasses import asdict
from pathlib import Path

from animation.layers import build_layers
from animation.lettering import BOLD_FILES, REGULAR_FILES, Font
from animation.page import Page
from animation.settings import FPS, LAYOUTS, THEMES
from animation.story import tell_story
from animation.svg import render_svg

OUTPUT_FOLDER = Path(__file__).resolve().parent


def main() -> None:
    name_font, text_font = Font(BOLD_FILES, 32), Font(REGULAR_FILES, 16)
    for layout in LAYOUTS:
        page = Page(layout, name_font, text_font)
        story = tell_story(page)
        layers = build_layers(page, story)
        for theme in THEMES:
            svg = render_svg(page, story, layers, theme)
            path = OUTPUT_FOLDER / f"stickmen-{layout.prefix}{theme.name}.svg"
            path.write_text(svg, encoding="utf-8", newline="\n")
            print(
                f"{path.name}  {page.width}x{page.height}  "
                f"{story.length / FPS:g}s  {len(svg) / 1024:.0f} KB"
            )
        moments = asdict(story.moments).items()
        print("  ".join(f"{name} {frame / FPS:.2f}s" for name, frame in moments))


if __name__ == "__main__":
    main()
