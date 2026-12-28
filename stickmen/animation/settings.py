"""the words, sizes and colours. most tweaks start here."""

from dataclasses import dataclass

NAME = "Kai Kim"
ABOUT = "Hi, I'm Kai. I make software and study CS @ Queen's. I'm based in Toronto."

FPS = 30
PIXEL = 2  # size of one pixel in the drawings
GRAVITY = 900
HIP_HEIGHT = 10  # how high the hips are when standing

NAME_Y = 54  # the bottom of the name
RULE_Y = 66  # the line under the name
SHORT_LETTER_Y = 37  # the top of the m
TALL_LETTER_Y = 31  # the top of the k


@dataclass(frozen=True)
class Layout:
    """one version of the picture, made for one width of screen."""

    prefix: str  # goes in the file name
    width: int
    height: int
    lines: tuple[tuple[str, int], ...]  # each line of text and how far down it sits
    ground_y: int
    coin_word: str  # the word with a coin in it
    fan_word: str  # the word the fan stands above
    caught_word: str  # the word that gets fished out
    nap_x: int  # where the bunny naps


@dataclass(frozen=True)
class Theme:
    name: str
    ink: str
    rule: str
    coin: str
    shine: str
    string: str


# github stretches the picture to fill the readme, so each one is about as wide as the
# space it goes in. that keeps the text its normal size. the readme is 846 wide on a
# computer, and it picks which picture to show.
LAYOUTS = (
    Layout(
        prefix="wide-",
        width=846,
        height=156,
        lines=((ABOUT, 100),),
        ground_y=150,
        coin_word="software",
        fan_word="Toronto.",
        caught_word="@",
        nap_x=350,
    ),
    Layout(
        prefix="",
        width=560,
        height=156,
        lines=((ABOUT, 100),),
        ground_y=150,
        coin_word="software",
        fan_word="Toronto.",
        caught_word="@",
        nap_x=350,
    ),
    # narrow enough that github doesn't have to shrink it on a phone. the words that get
    # hit are on the second line, so they knock the word above into the line under the
    # name.
    Layout(
        prefix="phone-",
        width=300,
        height=174,
        lines=(
            ("Hi, I'm Kai. I make software and study", 96),
            ("CS @ Queen's. I'm based in Toronto.", 118),
        ),
        ground_y=168,
        coin_word="based",
        fan_word="Toronto.",
        caught_word="and",
        nap_x=266,
    ),
)

THEMES = (
    Theme(
        name="light",
        ink="#1f2328",
        rule="#d1d9e0",
        coin="#e5a50a",
        shine="#fff3b0",
        string="#8c959f",
    ),
    Theme(
        name="dark",
        ink="#f0f6fc",
        rule="#3d444d",
        coin="#f2b91d",
        shine="#fff6c9",
        string="#9198a1",
    ),
)
