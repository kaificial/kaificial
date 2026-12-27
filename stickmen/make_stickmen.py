#!/usr/bin/env python3
"""Makes the animation at the top of my GitHub profile, in light and dark mode

    pip install pillow fonttools
    python make_stickmen.py

GitHub doesn't run JavaScript in a README, so all the movement is saved inside the SVGzz
"""
import html
import math
import re
from itertools import groupby
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import ImageFont

NAME = "Kai Kim"
ABOUT = "Hi, I'm Kai. I make software and study CS @ Queen's. I'm based in Toronto."

# GitHub stretches the picture to fill the README, so each one is about as wide as the space it goes in.
# That keeps the text its normal size. The README is 846 wide on a computer, and the README picks which
# picture to use. The phone picture is narrow enough that GitHub doesn't have to shrink it. On phones the words Cap hits
# are on the second line, so they knock the word above into the line Ringo stands on.
LAYOUTS = {
    "wide-": {"size": (846, 156), "lines": [ABOUT], "line_y": [100], "ground": 150,
              "coin": "software", "fan": "Toronto.", "nap": 350, "catch": "@"},
    "": {"size": (560, 156), "lines": [ABOUT], "line_y": [100], "ground": 150,
         "coin": "software", "fan": "Toronto.", "nap": 350, "catch": "@"},
    "phone-": {"size": (300, 174), "lines": ["Hi, I'm Kai. I make software and study", "CS @ Queen's. I'm based in Toronto."],
               "line_y": [96, 118], "ground": 168, "coin": "based", "fan": "Toronto.", "nap": 266, "catch": "and"},
}


THEMES = {
    "light": {"ink": "#1f2328", "rule": "#d1d9e0", "coin": "#e5a50a", "shine": "#fff3b0", "string": "#8c959f"},
    "dark": {"ink": "#f0f6fc", "rule": "#3d444d", "coin": "#f2b91d", "shine": "#fff6c9", "string": "#9198a1"},
}

FPS = 30
PX = 2                                      # size of one pixel in the drawings
NAME_Y, RULE_Y = 54, 66                     # the name, and the line Ringo stands on
SEAT_Y = 37                                 # the top of the m, where he naps
TALL_Y = 31                                 # the top of the K
GRAVITY = 900
THIGH, SHIN, TORSO, UPPER_ARM, FOREARM = 5.5, 5.5, 8, 4.5, 4.5
HIP = 10                                    # how high the hips are when standing

# The text is saved as shapes. Phones use wider fonts, which made the words run into each other.
FONTS = {
    "regular": ["C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"],
    "bold": ["C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/Library/Fonts/Arial Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"],
}


def load(weight, size):
    """Gives back the font twice: once for measuring, once for the letter shapes."""
    for path in FONTS[weight]:
        if Path(path).exists():
            return ImageFont.truetype(path, size * 10), TTFont(path)
    raise SystemExit("Couldn't find Arial or Liberation Sans.")


def slots(pieces, font, gap=0.0):
    """Works out where each letter or word goes. Gives back (text, middle x, width)."""
    out, x = [], 0.0
    for piece in pieces:
        width = font.getlength(piece) / 10
        out.append((piece, x + width / 2, width))
        x += width + gap * font.getlength(" ") / 10
    return out


def outline(text, fonts, size, x, y):
    """Turns text into a shape, with its middle at x."""
    ruler, font = fonts
    glyphs, names, scale = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{round(v, 2) + 0:g}")
    left = x - ruler.getlength(text) / 20
    for i, letter in enumerate(text):
        before = (ruler.getlength(text[:i + 1]) - ruler.getlength(letter)) / 10
        glyphs[names[ord(letter)]].draw(TransformPen(pen, (scale, 0, 0, -scale, left + before, y)))
    return pen.getCommands()


BOLD, REGULAR = load("bold", 32), load("regular", 16)
LETTERS = slots(NAME, BOLD[0])
DOT_I = NAME.rindex("i")                                # the thief takes the dot off this one
NAME_END = LETTERS[-1][1] + LETTERS[-1][2] / 2 - 2      # where the name ends


def use_layout(layout):
    """Sets the page size and puts the words in place."""
    global W, H, GROUND_Y, ABOUT_Y, WORDS, COIN_WORD, FAN_WORD, WORD_X, FAN_X, NAP_X, CATCH
    (W, H), GROUND_Y, ABOUT_Y, NAP_X = layout["size"], layout["ground"], layout["line_y"][0], layout["nap"]
    WORDS = [(word, x, width, y) for text, y in zip(layout["lines"], layout["line_y"])
             for word, x, width in slots(text.split(" "), REGULAR[0], gap=1)]
    COIN_WORD, FAN_WORD = layout["coin"], layout["fan"]
    WORD_X = next(x for word, x, _, _ in WORDS if word == COIN_WORD)
    FAN_X = next(x for word, x, _, _ in WORDS if word == FAN_WORD)
    CATCH = next(w for w in WORDS if w[0] == layout["catch"])       # the word that gets fished out


def word_above(target):
    """The word on the line above that gets knocked by this one, if there is one."""
    _, x, width, y = next(w for w in WORDS if w[0] == target)
    above = [w for w in WORDS if w[3] < y]
    return max(above, key=lambda w: min(x + width / 2, w[1] + w[2] / 2) - max(x - width / 2, w[1] - w[2] / 2))[0] \
        if above else None


def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def pace(distance, speed, step, seconds):
    """Speeds up a long walk so it doesn't take more than this many seconds. Gives back (speed, step)."""
    hurry = max(1, distance / speed / seconds)
    return speed * hurry, step * math.sqrt(hurry)


# ---- a stick figure ----------------------------------------------------------------------------

HANG = ((0.25, 0.3), (-0.2, 0.3))       # (shoulder, elbow) for each arm. 0 is straight down, + is forward
CHEER = ((2.9, 0.1), (-0.5, 0.4))
CARRY = ((2.8, 0.2), (-2.8, -0.2))
FLAIL = ((2.4, 0.6), (-2.2, -0.6))
PANIC = ((1.3, 1.2), (-1.3, -1.2))
ROD = ((1.4, 0.2), (1.1, 0.4))
SHOVE = ((1.45, 0.15), (1.15, 0.35))
REACH = ((2.6, 0.1), (2.2, 0.2))
DROOP = ((0.35, 0.1), (0.2, 0.1))


class Actor:
    """A stick figure. Every move adds one pose per frame."""

    def __init__(self, x, floor, facing, delay=0.0):
        self.x, self.floor, self.facing, self.poses = x, floor, facing, []
        self.hidden(delay)

    @property
    def now(self):
        return len(self.poses)

    def hidden(self, seconds):
        self.poses += [None] * round(seconds * FPS)

    def pose(self, x, hip, feet, lean=0.0, arms=HANG, spin=0.0):
        """Feet are measured from the hip. Spin turns the whole body."""
        self.poses.append((x, hip, feet, lean, arms, spin, self.facing))

    def stand(self, until, lean=0.0, arms=HANG):
        """Stand still until this frame, breathing a little."""
        for i in range(until - self.now):
            sway = math.sin(i / FPS * 2.6)
            hip = HIP + 0.5 * sway
            self.pose(self.x, self.floor - hip, [(-2.5, hip), (2.5, hip)], lean + 0.04 * sway, arms)

    def rest(self, seconds, **kw):
        self.stand(self.now + round(seconds * FPS), **kw)

    def go(self, target, speed, step, lean, lift):
        """Walk or run to a spot."""
        self.facing = 1 if target > self.x else -1
        steps = max(1, round(abs(target - self.x) / step))
        frames = max(3, round(abs(target - self.x) / steps / speed * FPS))
        x0, stride = self.x, (target - self.x) / steps
        for i in range(1, steps * frames + 1):
            u = i / frames
            self.x = x0 + stride * u
            hip = HIP + lift * 0.25 * abs(math.sin(math.pi * u))
            feet = []
            for phase in (0, 1):
                cycle = (u + phase) % 2         # first half on the ground, second half in the air
                if cycle < 1:
                    feet.append((stride * (0.5 - cycle), hip))
                else:
                    feet.append((stride * (ease(cycle - 1) - 0.5), hip - lift * math.sin(math.pi * (cycle - 1))))
            swing = math.cos(math.pi * u) * min(lift / 4, 1.1)
            self.pose(self.x, self.floor - hip, feet, lean, ((swing, 0.9), (-swing, 0.9)))

    def skip(self, target, speed, step, arms):
        """Skip along happily, one hop per step with a knee up."""
        self.facing = 1 if target > self.x else -1
        steps = max(1, round(abs(target - self.x) / step))
        frames = max(3, round(abs(target - self.x) / steps / speed * FPS))
        x0, stride = self.x, (target - self.x) / steps
        reach = 5 * self.facing
        for i in range(1, steps * frames + 1):
            hop, u = divmod(i / frames, 1)
            air = math.sin(math.pi * u)
            self.x = x0 + stride * (hop + u)
            feet = [(mix(reach, -reach, u), HIP + 0.8 * air), (mix(-reach, reach, ease(u)), HIP - 5 * air)]
            self.pose(self.x, self.floor - HIP - 5 * air, feet[::1 if hop % 2 else -1], -0.08, arms)

    def carry(self, start, arms):
        """Go back and change what his arms were doing since this frame."""
        self.poses[start:] = [p and (*p[:4], arms, *p[5:]) for p in self.poses[start:]]

    def crouch(self, seconds=0.17):
        n = round(seconds * FPS)
        for i in range(1, n + 1):
            hip = HIP - 4.5 * ease(i / n)
            self.pose(self.x, self.floor - hip, [(-2.5, hip), (2.5, hip)], 0.4, ((-1.0, 0.5), (-1.2, 0.5)))

    def fly(self, dx, up, arms, spin=0.0, land_hip=HIP, tuck=4.0, bonk=False):
        """Jump. Use bonk when he hits his head on something."""
        x0, y0 = self.x, self.poses[-1][1]
        y1 = self.floor - land_hip
        apex = self.floor - HIP - up
        rise = math.sqrt(2 * max(y0 - apex, 1) / GRAVITY) * (0.7 if bonk else 1)
        fall = math.sqrt(2 * max(y1 - apex, 1) / GRAVITY)
        n = max(2, round((rise + fall) * FPS))
        for i in range(1, n):
            s = i / n * (rise + fall)
            y = mix(y0, apex, 1 - (1 - s / rise) ** (1.3 if bonk else 2)) if s < rise \
                else apex + GRAVITY * (s - rise) ** 2 / 2
            t = i / n
            k = tuck * math.sin(math.pi * t)
            self.pose(x0 + dx * t, min(y, y1), [(-3.5, HIP - k * 0.5), (3, HIP - k)], 0.05, arms, spin * ease(t))
        self.x = x0 + dx
        return rise

    def curl_up(self, seconds):
        """Sink down and hug his knees, sniffling."""
        n = round(seconds * FPS)
        for i in range(n):
            down = ease(i / 14)
            sniff = 0.08 * math.sin(i * 0.9) if i % 40 > 26 else 0
            hip = mix(HIP, 2, down)
            f = self.facing
            self.pose(self.x, self.floor - hip, [(mix(-2.5, 5 * f, down), hip), (mix(2.5, 6.5 * f, down), hip)],
                      mix(0.35, 0.6, down) + sniff, ((mix(0.3, 1.0, down), 0.3), (mix(0.2, 0.7, down), 0.4)))

    def perch(self, seconds, asleep=False):
        """Sit on a ledge swinging his legs, or nod off until he's about to tip over."""
        n = round(seconds * FPS)
        for i in range(n):
            if asleep:
                kick, tip = 0, ease((i - n + 14) / 14)
                lean = mix(0.1, 0.55, ease(i / 25)) + 0.08 * math.sin(i / FPS * 3) + 0.6 * tip
            else:
                kick, lean = 1.8 * math.sin(i / FPS * 9), 0
            f = self.facing
            self.pose(self.x, self.floor - 2, [((7 + kick) * f, 7), ((7 - kick) * f, 8)], lean, ((0.6, 0.5), (0.4, 0.5)))

    def absorb(self, seconds=0.27):
        n = round(seconds * FPS)
        for i in range(n):
            hip = HIP - 4.5 * math.sin(math.pi * (i + 1) / n) * (1 - i / n)
            self.pose(self.x, self.floor - hip, [(-3, hip), (3, hip)], 0.3 * (1 - i / n))


class Bunny:
    """Like Actor, but it uses the drawings further down instead of moving joints."""

    def __init__(self, x):
        self.x, self.facing, self.poses = x, 1, []

    @property
    def now(self):
        return len(self.poses)

    def pose(self, body, up=0.0, ears=0, awake=True):
        self.poses.append((self.x, up, body, ears, awake, self.facing))

    def hidden(self, until):
        self.poses += [None] * (until - self.now)

    def sit(self, until, body="stand", awake=True):
        """Sit there, blinking and flicking its ears."""
        for i in range(until - self.now):
            self.pose(body, ears=1 if i % 34 in (14, 15, 16, 20, 21, 22) else 0, awake=awake and i % 40 not in (27, 28, 29))

    def bound(self, target, hop, frames, height):
        """Run like a bunny: tuck in, stretch out, repeat."""
        self.facing = 1 if target > self.x else -1
        hops = max(1, round(abs(target - self.x) / hop))
        x0, stride = self.x, (target - self.x) / hops
        for h in range(hops):
            for i in range(1, frames + 1):
                t = i / frames
                air = min(t / 0.8, 1)               # touches the ground for a moment between hops
                self.x = x0 + stride * (h + ease(air) * 0.5 + air * 0.5)
                body = "stretch" if 0.1 < t < 0.65 else "tuck"
                self.pose(body, height * math.sin(math.pi * air), ears=2 if body == "stretch" else 1)

    def jump(self, height, frames=11):
        """Jump straight up."""
        for i in range(1, frames + 1):
            self.pose("stand" if i < frames - 1 else "tuck", height * math.sin(math.pi * i / frames))


# ---- the story ---------------------------------------------------------------------------------

def tell():
    """The whole story, start to finish. `at` remembers when the big moments happen."""
    at = {}

    cap = Actor(-14, GROUND_Y, 1, delay=3.7)
    cap.go(WORD_X + 6, 92, 12, 0.3, 4.5)
    cap.rest(0.45, lean=-0.3)                       # looks up at the word
    at["still"] = cap.now - 1
    cap.crouch()
    start = cap.now
    rise = cap.fly(0, 21, ((3.0, 0.1), (-0.4, 0.3)), bonk=True)
    at["bump"] = start + round(rise * FPS)
    cap.absorb()
    cap.rest(0.35, lean=-0.25)
    coin = toss_coin(at["bump"])
    cap.go(coin[-1][0] - 9, 95, 12, 0.35, 4.5)
    cap.stand(max(cap.now, at["bump"] + len(coin) + 2))
    at["grab"] = cap.now
    cap.crouch(0.13)
    cap.fly(3, 14, CHEER)
    cap.absorb()
    cap.rest(0.3, arms=CHEER)
    cap.go(FAN_X + 4, 105, 13, 0.35, 5)
    cap.rest(0.4, lean=-0.3)                        # hmm, another one
    cap.crouch()
    start = cap.now
    rise = cap.fly(0, 21, ((3.0, 0.1), (-0.4, 0.3)), bonk=True)
    at["hit"] = start + round(rise * FPS)
    cap.absorb()
    cap.rest(1.0, lean=-0.3)                        # oops
    cap.go(W + 16, 105, 13, 0.35, 5)

    push_x = NAME_END + 13
    ringo = Actor(push_x + 26, RULE_Y, -1)
    ringo.rest(0.7)
    ringo.go(push_x, 34, 7, 0.1, 2.5)
    at["push"] = ringo.now
    at["snap"] = at["push"] + round(2.1 * FPS)
    while ringo.now < at["snap"]:                   # pushing hard, feet slipping
        i = ringo.now - at["push"]
        shift, strain = squeeze(ringo.now, at), math.sin(i * 0.9)
        slip = (i * 0.35) % 5
        hip = HIP - 1.5
        ringo.pose(push_x - shift, RULE_Y - hip, [(4 + slip, hip), (9 - slip, hip - (slip > 2.5) * 1.5)],
                   0.62 + 0.05 * strain, SHOVE)
    ringo.x = push_x - squeeze(at["snap"] - 1, at)
    ringo.fly(WORD_X - 14 - ringo.x, 26, FLAIL, spin=2 * math.pi, land_hip=3)

    def sit(seconds, slide=0.0, until=None):        # sit on the floor with his legs out
        frames = until - ringo.now if until else round(seconds * FPS)
        x0 = ringo.x
        for i in range(frames):
            ringo.x = x0 + slide * (1 - (1 - (i + 1) / frames) ** 2)
            f = ringo.facing
            wobble = math.sin(i * 0.55) * max(0, 1 - i / 40)
            ringo.pose(ringo.x, RULE_Y - 2, [(8.5 * f, 1), (10 * f, 1)], -0.35 + 0.35 * wobble,
                       ((-0.7, -0.2), (-0.9, -0.2)))
    sit(0.3, slide=8)
    sit(0, until=at["bump"] + 1)
    ringo.fly(-10, 24, FLAIL, tuck=3)               # the bump sends him flying
    ringo.absorb()
    ringo.facing = 1                                # watch the coin
    ringo.stand(at["grab"] + 12, lean=0.15)
    ringo.rest(0.5, arms=((1.9, 0.9), (-0.3, 0.3)))
    ringo.go(push_x + 26, 30, 7, 0.08, 2.5)
    ringo.facing = -1
    ringo.stand(at["hit"] + 8)
    ringo.facing = 1                                # watches the light stick float off
    ringo.stand(at["hit"] + 80, lean=-0.15)
    ringo.stand(at["hit"] + 105)
    ringo.go(NAME_END + 14, 34, 7, 0.08, 2.5)       # climbs up on the name for a nap
    ringo.crouch()
    ringo.floor = SEAT_Y
    ringo.fly(NAME_END - 4 - ringo.x, 5, CHEER, land_hip=2)
    ringo.facing = 1
    ringo.perch(1.0)
    at["nap"] = ringo.now                           # he sleeps until the thief wakes him up

    bunny = Bunny(-18)
    bunny.bound(112, 26, 10, 7)                     # nobody else around yet
    bunny.sit(bunny.now + 12)
    bunny.facing = -1                               # someone's coming
    bunny.sit(bunny.now + 14)
    bunny.bound(NAP_X, 26, 10, 7)
    bunny.facing = -1
    bunny.sit(bunny.now + 5)
    bunny.sit(at["bump"] + 2, body="loaf", awake=False)
    bunny.jump(13)                                  # so much for the nap
    bunny.sit(at["grab"] + 3)
    bunny.jump(7, 9)
    bunny.jump(7, 9)
    chased = next(i for i, p in enumerate(cap.poses) if i > at["grab"] and p and p[0] > bunny.x - 62)
    bunny.sit(chased)
    bunny.bound(W + 20, 32, 9, 8)                   # run, Cap is coming!

    fan = Actor(W + 22, RULE_Y, -1)
    fan.go(FAN_X, *pace(fan.x - FAN_X, 36, 7, 5.5), 0.05, 2.5)      # has to be there for the coin
    for i, (x, hip, feet, lean, _, spin, facing) in enumerate(fan.poses):
        fan.poses[i] = (x, hip, feet, lean, waving(i), spin, facing)
    while fan.now <= at["hit"]:
        wave, up = math.sin(2 * math.pi * fan.now / FPS), 0
        for moment in (at["bump"] + 3, at["grab"] + 3):     # jumps when something exciting happens
            if 0 <= fan.now - moment < 12:
                up = 9 * math.sin(math.pi * (fan.now - moment) / 12)
        hip, sway = HIP - 1.2 * abs(wave), 1.5 * wave
        fan.pose(fan.x + sway, RULE_Y - hip - up, [(-3 - sway, hip), (3 - sway, hip)], 0.08 * wave, waving(fan.now))
    fan.fly(14, 15, FLAIL)                          # lets go
    fan.absorb()
    fan.rest(0.35, lean=-0.2, arms=REACH)
    fan.crouch(0.13)
    fan.fly(-9, 13, REACH)                          # can't reach it
    fan.absorb()
    fan.rest(1.6, lean=-0.2, arms=REACH)
    fan.rest(0.6, lean=0.35, arms=DROOP)
    at["sad"] = fan.now
    fan.curl_up(3.2)
    fan.rest(0.4, lean=0.4, arms=DROOP)
    fan.go(W + 22, *pace(W + 22 - fan.x, 34, 6, 6.5), 0.4, 1.5)     # goes home

    word, word_x, width, _ = CATCH
    angler = Actor(W + 16, RULE_Y, -1, delay=fan.now / FPS)
    seat = word_x + 14 + width / 2
    angler.skip(seat, *pace(angler.x - seat, 75, 19, 4.5), ROD)

    def fish(seconds, arm=1.4, lean=0.0):           # sit on the line, legs dangling
        for i in range(round(seconds * FPS)):
            kick = 1.5 * math.sin(angler.now / FPS * 5)
            angler.pose(angler.x, RULE_Y - 2, [(-7 - kick, 7), (-7 + kick, 8)], lean, ((arm, 0.2), (arm - 0.3, 0.4)))
    fish(0.4)
    fish(0.2, 2.3)
    at["cast"] = angler.now
    fish(1.4)
    at["bite"] = angler.now                         # got one!
    for _ in range(3):
        fish(0.2, 1.9, -0.35)
        fish(0.13, 1.5, -0.1)
    at["pull"] = angler.now
    fish(0.5, 2.1, -0.4)
    fish(1.0, 1.4, 0.25)                            # that's not a fish
    at["drop"] = angler.now
    fish(0.8, 1.3, 0.2)

    tops = [(LETTERS[i][1], y) for i, y in ((0, TALL_Y), (1, SEAT_Y), (2, TALL_Y), (4, TALL_Y))]
    thief = Actor(-14, TALL_Y, 1, delay=at["pull"] / FPS)
    thief.go(tops[0][0], 34, 5, 0.35, 5)            # tiptoes over the letters
    for x, y in tops[1:]:
        thief.rest(0.13, lean=0.35)
        thief.floor = y
        thief.fly(x - thief.x, 9, ((-0.9, 0.5), (-1.1, 0.5)))
    thief.rest(0.3, lean=0.2)
    thief.crouch(0.2)
    for _ in range(8):
        thief.poses.append(thief.poses[-1])
    at["steal"] = thief.now
    thief.rest(0.4, arms=CARRY)
    thief.crouch(0.13)
    start = thief.now
    thief.floor = RULE_Y
    thief.fly(NAME_END + 48 - thief.x, 41, CARRY)   # right over Ringo's head
    at["fall"] = start + 11
    thief.absorb(0.13)
    thief.go(word_x - 14, 105, 13, 0.35, 5)
    start = thief.now
    thief.fly(angler.x + 26 - thief.x, 32, CARRY)   # and over the angler too
    at["snag"] = (start + thief.now) // 2
    thief.absorb(0.2)
    thief.carry(at["steal"], CARRY)
    thief.rest(0.35, lean=-0.3, arms=CARRY)         # wait, where did it go?
    thief.facing = -1
    thief.rest(0.3, lean=0.2)
    thief.go(W + 16, 110, 13, 0.4, 5)
    fish((at["snag"] - 6 - angler.now) / FPS)
    fish(0.4, 2.3, -0.3)

    ringo.perch((at["fall"] - ringo.now) / FPS, asleep=True)
    ringo.floor = RULE_Y
    ringo.fly(30, 26, FLAIL, spin=2 * math.pi, land_hip=3)
    sit(0.5, slide=5)
    ringo.facing = -1                               # hey, the dot is gone!
    ringo.rest(0.35, lean=-0.2)
    start = ringo.now
    ringo.go(word_x - 18, 105, 9, 0.15, 3)          # tiny panicked steps, arms everywhere
    for i in range(start, ringo.now):
        ringo.carry(i, FLAIL if (i - start) // 4 % 2 else PANIC)
    ringo.stand(max(ringo.now, at["snag"] + 20), lean=0.1)
    ringo.crouch(0.13)
    start = ringo.now
    ringo.fly(4, 9, CARRY)
    at["back"] = (start + ringo.now) // 2
    ringo.absorb()
    ringo.rest(0.3, arms=CARRY)
    start = ringo.now
    ringo.go(push_x + 26, 75, 8, -0.12, 6)          # marches it home
    ringo.carry(start, CARRY)
    ringo.rest(0.3, lean=-0.2, arms=CARRY)
    at["toss"] = ringo.now                          # good as new
    ringo.rest(0.4, lean=0.3, arms=SHOVE)

    fish((at["back"] + 12 - angler.now) / FPS)
    angler.rest(0.3, arms=ROD)
    angler.skip(W + 24, *pace(W + 24 - angler.x, 75, 19, 4.5), ROD)

    n = max(ringo.now, angler.now, thief.now) + 15
    ringo.stand(n)
    bunny.hidden(n)
    for who in (cap, fan, angler, thief):
        who.hidden((n - who.now) / FPS)


    everyone = (ringo, cap, bunny, fan, angler, thief)
    assert all(len(who.poses) == n for who in everyone), "someone's part is the wrong length"
    return everyone, coin, at, n


def squeeze(frame, at):
    """How far the name has been pushed. Three big pushes, slipping back a bit after each."""
    t = (frame - at["push"]) / (at["snap"] - at["push"])
    if not 0 <= t < 1:
        return 0.0
    heave = min(int(t * 3), 2)
    u = t * 3 - heave
    reach = (0, 6, 10.5, 15)
    held = reach[heave] - (1.5 if heave else 0)
    slip = 1.5 * ease((u - 0.65) / 0.35) if heave < 2 else 0
    return mix(held, reach[heave + 1], ease(u / 0.5)) - slip


SLACK = [0, 1.5, 1.5, 0, 6, 2, 2.5]                 # how much each gap can squash


def letter_motion(index, at, n):
    """How one letter slides and tilts: it gets squashed, then springs back."""
    slack = sum(SLACK[index + 1:]) if len(SLACK) == len(NAME) else 2.5 * (len(NAME) - 1 - index)

    def held(frame):
        return max(0, squeeze(frame, at) - slack)
    peak, out = held(at["snap"] - 1), []
    for frame in range(n):
        if frame < at["snap"]:
            shift = -held(frame)
        else:
            s = (frame - at["snap"] + 1) / FPS
            shift = -peak * math.exp(-4.5 * s) * math.cos(2 * math.pi * 3 * s)
        out.append((round(shift, 1) + 0.0, round(-shift * 0.9, 1) + 0.0))
    return out


def bump_motion(start, n, height):
    """The word pops up, drops back, and wobbles once."""
    out = []
    for frame in range(n):
        s = (frame - start) / FPS
        up = height * math.sin(math.pi * s / 0.2) if 0 <= s < 0.2 else \
            -0.2 * height * math.sin(math.pi * (s - 0.2) / 0.13) if 0.2 <= s < 0.33 else 0
        out.append(round(-up, 1) + 0.0)
    return out


def catch_motion(at, n):
    """The word that gets fished out: tugged, pulled up, then dropped back in. Gives back (x, y)."""
    up, out = CATCH[3] - 60, []
    for frame in range(n):
        x = y = 0
        if at["bite"] <= frame < at["pull"]:
            heave, i = divmod(frame - at["bite"], 10)
            y = -(2 + 2 * heave) * math.sin(math.pi * i / 10)
        elif at["pull"] <= frame < at["drop"]:
            s = (frame - at["pull"]) / FPS
            y = -up * (1 - math.exp(-9 * s) * math.cos(9 * s))
            x = 2 * math.sin(5 * s) * ease(s)
        elif frame >= at["drop"]:
            s, fall = (frame - at["drop"]) / FPS, math.sqrt(2 * up / GRAVITY)
            y = -up + GRAVITY * s * s / 2 if s < fall else -5 * math.exp(-6 * (s - fall)) * abs(math.sin(11 * (s - fall)))
        out.append((round(x, 1) + 0.0, round(y, 1) + 0.0))
    return out


def stolen_dot(ringo, thief, at, n):
    """Where the dot of the i is on each frame, or None when it's where it should be."""
    home, hook = (LETTERS[DOT_I][1], TALL_Y + 2), (CATCH[1], 54)
    at["fixed"] = at["toss"] + 16
    out = [None] * n
    for frame in range(at["steal"], at["fixed"]):
        def held(who):
            return who.poses[frame][0], who.poses[frame][1] - 22
        if frame < at["snag"]:
            a, b, t = home, held(thief), (frame - at["steal"]) / 5
        elif frame < at["back"]:
            a, b, t = held(thief), hook, (frame - at["snag"]) / 9
            a = thief.poses[at["snag"]][0], thief.poses[at["snag"]][1] - 22
        elif frame < at["toss"]:
            a, b, t = hook, held(ringo), (frame - at["back"]) / 4
        else:
            a, b, t = held(ringo), home, (frame - at["toss"]) / 16
        t = min(t, 1)
        high = 14 * math.sin(math.pi * t) if frame >= at["toss"] else 0
        out[frame] = (mix(a[0], b[0], t), mix(a[1], b[1], t) - high)
    return out


def fishing_string(tips, dot, catch, at, n):
    """The string, from the end of the rod to whatever is on it."""
    out = [set() for _ in range(n)]
    _, x, _, y = CATCH
    for frame in range(at["cast"], at["back"] + 1):
        tip = tips[frame]
        loose = (tip[0], tip[1] + 10)
        if frame < at["drop"]:
            end = (x + catch[frame][0], y - 10 + catch[frame][1])
            end = [mix(a, b, ease((frame - at["cast"]) / 9)) for a, b in zip(tip, end)]
        elif frame < at["snag"] - 5:
            end = loose
        elif frame < at["snag"]:
            end = [mix(a, b, (frame - at["snag"] + 6) / 6) for a, b in zip(loose, dot[at["snag"]])]
        else:
            end = dot[min(frame, at["back"] - 1)] if frame < at["back"] else loose
        line(out[frame], tip, end)
    return out


def waving(frame):
    """The fan's arms while he waves the light stick, one wave a second."""
    wave = math.sin(2 * math.pi * frame / FPS)
    return (1.6 + 0.2 * wave, 0.8), (-0.5 + 0.2 * wave, 0.5)


def float_away(hit, n):
    """The light stick drifting up and off the page like a lost balloon."""
    out = [set() for _ in range(n)]
    for frame in range(hit + 1, n):
        t = (frame - hit) / FPS
        x = FAN_X - 8 - 42 * t - 14 * ease(t / 0.4) + 4 * math.sin(2.6 * t)
        y = RULE_Y - HIP - 11 - 4 * t - 2.2 * t * t + 2 * math.sin(3.4 * t)
        if y < -4:
            break
        add_light_stick(out[frame], (x, y), 0.25 * math.cos(2.6 * t))
    return out


def tears(x, sad, n):
    """Little drops that fall while the fan is curled up."""
    out = [set() for _ in range(n)]
    for start in (24, 48, 72):
        for i in range(9):
            y = RULE_Y - 9 + i
            if y < RULE_Y:
                out[sad + start + i] = {(round(x / PX) - 8, round(y / PX))}
    return out


SNORES = [["###", " # ", "###"], ["####", "  # ", " #  ", "####"]]


def snores(at, n):
    """Little z's that drift up while Ringo naps."""
    out = [set() for _ in range(n)]
    for start in range(at["nap"] + 16, at["fall"] - 24, 20):
        for i in range(26):
            art = SNORES[i > 9]
            left, top = round((NAME_END + 13 + i * 0.5 + 2 * math.sin(i / 5)) / PX), round((20 - i * 0.7) / PX)
            out[start + i] |= {(left + c, top + r) for r, row in enumerate(art) for c, m in enumerate(row) if m == "#"}
    return out


def toss_coin(bump):
    """Where the coin is on each frame, until it stops bouncing."""
    x, y, vx, vy = WORD_X + 14, ABOUT_Y - 12, 46, -math.sqrt(2 * GRAVITY * 42)
    path, substeps = [], 10
    while True:
        path.append((x, y))
        for _ in range(substeps):
            dt = 1 / FPS / substeps
            vy += GRAVITY * dt
            x, y = x + vx * dt, y + vy * dt
            if y >= GROUND_Y and vy > 0:
                y, vy, vx = GROUND_Y, -vy * 0.56, vx * 0.85
                if vy > -45:
                    path.append((x, GROUND_Y))
                    return path


# ---- drawing the pixels --------------------------------------------------------------------

def bend(ax, ay, bx, by, l1, l2, side):
    """Finds where the knee goes. If the foot is too far away, it gets pulled closer."""
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy) or 0.01
    reach = min(d, l1 + l2 - 0.05)
    dx, dy = dx / d, dy / d
    along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
    out = math.sqrt(max(l1 * l1 - along * along, 0)) * side
    return (ax + dx * along + dy * out, ay + dy * along - dx * out), (ax + dx * reach, ay + dy * reach)


def line(pixels, a, b):
    (x0, y0), (x1, y1) = ((math.floor(x / PX), math.floor(y / PX)) for x, y in (a, b))
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        pixels.add((math.floor(mix(x0, x1, i / n) + 0.5), math.floor(mix(y0, y1, i / n) + 0.5)))


HEADS = {  # facing right
    "ringo": [".###.", "#...#", "#...#", "#...#", ".###."],
    "cap": [".###..", "######", ".###..", ".###.."],
    "fan": [".###.", "#####", "#####", "#####", ".###."],
    "angler": ["..###..", ".#####.", "#######", "#.....#", "#.....#", ".#...#.", "..###.."],
    "thief": [".###.", "#...#", "#####", "#...#", ".###."],
}

LIGHT_STICK = [
    " ##   ## ",
    "#..# #..#",
    "#..###..#",
    "#.......#",
    "#.#...#.#",
    "#.......#",
    " #.....# ",
    "  #####  "]
HANDLE = 7


def add_light_stick(pixels, hand, tilt):
    """Puts the light stick in his hand, leaning whichever way he's waving."""
    x, y = round(hand[0] / PX), round(hand[1] / PX)
    top = x + round(HANDLE * tilt)
    line(pixels, (x * PX, (y + 1) * PX), (top * PX, (y - HANDLE) * PX))
    for j, row in enumerate(LIGHT_STICK):
        for i, mark in enumerate(row):
            spot = (top + i - 4, y - HANDLE - len(LIGHT_STICK) + j)
            if mark == "#":
                pixels.add(spot)
            elif mark == ".":
                pixels.discard(spot)


def rod_tip(hand, arm, facing):
    """The end of the fishing rod. It points higher when he lifts his arm."""
    pitch = 0.8 + (abs(arm) - 1.4) * 0.9
    return hand[0] + 19 * facing * math.cos(pitch), hand[1] - 19 * math.sin(pitch)


def smooth(poses):
    """Makes the arms and body follow a little late so they look loose.

    Runs the story twice so the end lines up with the start.
    """
    state, out = None, []
    for pose in poses * 2:
        if pose is None:
            state = None
            out.append(None)
            continue
        x, hip, feet, lean, arms, spin, facing = pose
        target = [lean * facing] + [angle * facing for arm in arms for angle in arm]
        state = target if state is None else [mix(s, t, 0.45) for s, t in zip(state, target)]
        out.append((x, hip, feet, state, spin, facing))
    return out[len(poses):]


def draw(pose, who, holding=False, tips=None):
    if pose is None:
        if tips is not None:
            tips.append(None)
        return set()
    x, hip, feet, (lean, *angles), spin, facing = pose
    cos, sin = math.cos(spin), math.sin(spin)

    def place(px, py):      # from the body to the page
        return x + px * cos - py * sin, hip + px * sin + py * cos
    pixels, neck = set(), (TORSO * math.sin(lean), -TORSO * math.cos(lean))
    shoulder = (neck[0] * 0.8, neck[1] * 0.8)
    line(pixels, place(0, 0), place(*neck))
    for foot in feet:
        knee, foot = bend(0, 0, *foot, THIGH, SHIN, facing)
        line(pixels, place(0, 0), place(*knee))
        line(pixels, place(*knee), place(foot[0], foot[1] - 0.5))
    hands = []
    for a, b in (angles[:2], angles[2:]):
        elbow = (shoulder[0] + UPPER_ARM * math.sin(a), shoulder[1] + UPPER_ARM * math.cos(a))
        hand = (elbow[0] + FOREARM * math.sin(a + b), elbow[1] + FOREARM * math.cos(a + b))
        line(pixels, place(*shoulder), place(*elbow))
        line(pixels, place(*elbow), place(*hand))
        hands.append(place(*hand))
    art = HEADS[who]
    tall = len(art) * PX / 2
    cx, cy = place(neck[0] + tall * math.sin(lean), neck[1] - tall * math.cos(lean))
    left, top = round(cx / PX - 2.5), round(cy / PX - len(art) / 2)
    box = {(left + i, top + j) for i in range(5) for j in range(len(art))}
    pixels -= box           # keep the head empty inside
    for j, row in enumerate(art):
        for i, mark in enumerate(row):
            if mark == "#":
                i -= (len(row) - 5) // 2            # wider heads stick out on both sides
                pixels.add((left + (i if facing > 0 else 4 - i), top + j))
    if holding:
        add_light_stick(pixels, hands[0], (abs(angles[0]) - 1.6) * 3 * facing)
    if tips is not None:    # he's the one with the fishing rod
        tips.append(rod_tip(hands[0], angles[0], facing))
        line(pixels, hands[0], tips[-1])
    return pixels


# The bunny, facing right. # is a pixel, . is empty but covers what's behind it.
EARS = [
    "  ## ##  ",
    " #..#..# ",
    " #..#..# ",
    " #..#..# "]
FACE = [
    "#.......#",
    "#..#..#.#",
    "#..#..#.#",
    "#....#..#",
    " ####### "]
NAPPING = [
    "#.......#",
    "#.......#",
    "#.##.##.#",
    "#...#...#",
    " ####### "]
BODIES = {  # each body, then where the head goes: how far across, and how far up
    "stand": ([
        "  ###        ",
        "##...        ",
        "#.#..        ",
        " ##.......#  ",
        "  #..##...#  ",
        "  ###  ####  "], 4, 6),
    "tuck": ([
        "  ###        ",
        "##...        ",
        "#.#..        ",
        " ##.......#  ",
        "  #########  "], 4, 6),
    "stretch": ([
        "  ######        ",
        "##.......       ",
        "#.#......       ",
        " ##............#",
        "#..########....#",
        "####      ##### "], 6, 5),
    "loaf": ([
        "  ###         ",
        "##....        ",
        "#.#...        ",
        " ##.........# ",
        "  #.........# ",
        "  ##########  "], 4, 5),
}


def draw_bunny(pose):
    if pose is None:
        return set()
    x, up, body, ears, awake, facing = pose
    art, column, above = BODIES[body]
    cells = {(i, j): mark for j, row in enumerate(art) for i, mark in enumerate(row) if mark != " "}
    for j, row in enumerate(EARS + (FACE if awake else NAPPING)):
        lean = -((0, 0, 0, 0), (1, 1, 0, 0), (2, 2, 1, 0))[ears][j] if j < 4 else 0    # ears blow back when running
        cells.update({(column + i + lean, j - above): mark for i, mark in enumerate(row) if mark != " "})
    middle, bottom = round(x / PX), round((GROUND_Y - up) / PX) - len(art)
    return {(middle + (i - 7 if facing > 0 else 6 - i), bottom + j) for (i, j), mark in cells.items() if mark == "#"}


COIN = [  # the coin spinning, and where it shines
    ([".###.", "#####", "#####", "#####", "#####", ".###."], (1, 1, 3)),
    (["..#..", ".###.", ".###.", ".###.", ".###.", "..#.."], (2, 1, 3)),
    (["..#..", "..#..", "..#..", "..#..", "..#..", "..#.."], None),
    (["..#..", ".###.", ".###.", ".###.", ".###.", "..#.."], (2, 1, 3)),
]


def draw_coin(coin, at, n):
    """The coin, its shine, and the sparkle when it gets picked up."""
    gold, shine = [set() for _ in range(n)], [set() for _ in range(n)]
    for frame in range(at["bump"], at["grab"] + 3):
        x, y = coin[min(frame - at["bump"], len(coin) - 1)]
        art, glint = COIN[(frame - at["bump"]) // 3 % 4]
        left, top = round(x / PX - 2.5), round(y / PX) - 6
        gold[frame] = {(left + i, top + j) for j, row in enumerate(art) for i, m in enumerate(row) if m == "#"}
        if glint:
            shine[frame] = {(left + glint[0], top + glint[1] + j) for j in range(glint[2])}
    cx, cy = round(coin[-1][0] / PX), round(GROUND_Y / PX) - 3
    for i in range(9):
        r = 2 + i // 2
        gold[at["grab"] + 3 + i] = {(cx + dx * r, cy + dy * r) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                                    if (dx or dy) and (i < 6 or dx * dy == 0)}
    return gold, shine


# ---- making the SVG ---------------------------------------------------------------------------

def strokes(pixels):
    """Turns pixels into short lines, which keeps the file small."""
    out = []
    for y, row in groupby(sorted(pixels, key=lambda p: (p[1], p[0])), lambda p: p[1]):
        for _, run in groupby(enumerate(x for x, _ in row), lambda p: p[1] - p[0]):
            run = [x for _, x in run]
            out.append(f"M{run[0]} {y}h{len(run)}")
    return "".join(out) or "M-9 0"


def flipbook(frames, tag="animate", attribute="d", extra=""):
    """Plays the frames like a flipbook, skipping any that didn't change."""
    values, times = [], []
    for i, value in enumerate(frames):
        if not values or value != values[-1]:
            values.append(value)
            times.append(f"{i / len(frames):.5f}".rstrip("0").rstrip(".") or "0")
    if len(values) == 1:
        return ""
    return (f'<{tag} attributeName="{attribute}"{extra} dur="{len(frames) / FPS:g}s" repeatCount="indefinite" '
            f'calcMode="discrete" keyTimes="{";".join(times)}" values="{";".join(map(str, values))}"/>')


def moving(kind, frames):
    return flipbook(frames, "animateTransform", "transform", f' type="{kind}"')


def rule_path(up, x):
    """The line under the name. It bulges when the word hits it."""
    return f"M0 {RULE_Y}.5H{x - 40:.0f}c20 0 20 {up:g} 40 {up:g}s20 {-up:g} 40 {-up:g}H{W}"


def scene(theme, films, at, n, alive):
    """Draws everything. alive=False gives a still picture, for people who turn animations off."""
    c = THEMES[theme]
    a = (lambda markup: markup) if alive else (lambda markup: "")
    bumps, rule = {CATCH[0]: catch_motion(at, n)}, []
    for word, x, start in ((COIN_WORD, WORD_X, at["bump"]), (FAN_WORD, FAN_X, at["hit"])):
        bumps[word], above = [(0, y) for y in bump_motion(start, n, 9)], word_above(word)
        if above:
            start += 1
            bumps[above] = [(0, y) for y in bump_motion(start, n, 9)]
        rule.append((x, bump_motion(start, n, 9)))
    (x1, first), (x2, second) = rule
    hump = [rule_path(v, x2) if v else rule_path(u, x1) for u, v in zip(first, second)]
    out = [f'<path d="{hump[0]}" fill="none" stroke="{c["rule"]}">{a(flipbook(hump))}</path><g fill="{c["ink"]}">']
    for i, (letter, x, _) in enumerate(LETTERS):
        if letter == " ":
            continue
        motion, shape = letter_motion(i, at, n), f'<path d="{outline(letter, BOLD, 32, 0, 0)}"/>'
        if i == DOT_I:                              # its dot gets stolen, so that's a separate shape
            stem, dot = sorted(outline(letter, BOLD, 32, 0, 0).split("M")[1:], key=lambda d: -float(re.split("[ ,HVLQZ]", d)[1]))
            gone = [int(not at["steal"] <= f < at["fixed"]) for f in range(n)]
            shape = f'<path d="M{stem}"/><path d="M{dot}">{a(flipbook(gone, attribute="opacity"))}</path>'
        out.append(f'<g transform="translate({x:.1f} {NAME_Y})"><g>{a(moving("translate", [m[0] for m in motion]))}'
                   f'<g>{a(moving("skewX", [m[1] for m in motion]))}{shape}</g></g></g>')
    for word, x, _, y in WORDS:
        text = f'<path d="{outline(word, REGULAR, 16, x, y)}"/>'
        if word in bumps:
            text = f'<g>{a(moving("translate", [f"{u:g} {v:g}" for u, v in bumps[word]]))}{text}</g>'
        out.append(text)
    out.append(f'</g><path d="M0 {GROUND_Y}.5H{W}" stroke="{c["rule"]}"/>'
               f'<g fill="none" shape-rendering="crispEdges" transform="scale({PX})translate(0 .5)">')
    for name, film in films.items():
        colour = {"gold": "coin", "shine": "shine", "string": "string"}.get(name, "ink")
        still = film[at["still"]] if not alive and name not in ("gold", "shine") else film[0]
        out.append(f'<path d="{still}" stroke="{c[colour]}">{a(flipbook(film))}</path>')
    return "".join(out) + "</g>"


def make(prefix):
    (ringo, cap, bunny, fan, angler, thief), coin, at, n = tell()
    gold, shine = draw_coin(coin, at, n)
    dot, tips = stolen_dot(ringo, thief, at, n), []
    rod = [draw(p, "angler", tips=tips) for p in smooth(angler.poses)]
    films = {"string": fishing_string(tips, dot, catch_motion(at, n), at, n), "angler": rod,
             "thief": [draw(p, "thief") for p in smooth(thief.poses)],
             "dot": [{(round(d[0] / PX) + i, round(d[1] / PX) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} if d else set()
                     for d in dot],
             "ringo": [draw(p, "ringo") for p in smooth(ringo.poses)],
             "cap": [draw(p, "cap") for p in smooth(cap.poses)],
             "bunny": [draw_bunny(p) for p in bunny.poses],
             "fan": [draw(p, "fan", holding=i <= at["hit"]) for i, p in enumerate(smooth(fan.poses))],
             "light stick": float_away(at["hit"], n), "tears": tears(fan.poses[at["sad"]][0], at["sad"], n), "snores": snores(at, n),
             "gold": gold, "shine": shine}
    films = {name: [strokes(f) for f in film] for name, film in films.items()}
    for theme in THEMES:
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
               f'<title>{html.escape(f"{NAME}. {ABOUT}")}</title>'
               "<style>.still{display:none}@media(prefers-reduced-motion:reduce)"
               "{.still{display:inline}.moving{display:none}}</style>"
               f'<g class="moving">{scene(theme, films, at, n, True)}</g>'
               f'<g class="still">{scene(theme, films, at, n, False)}</g></svg>')
        path = Path(__file__).resolve().parent / f"stickmen-{prefix}{theme}.svg"
        path.write_text(svg, encoding="utf-8", newline="\n")
        print(f"{path.name}  {W}x{H}  {n / FPS:g}s  {len(svg) / 1024:.0f} KB")
    print("  ".join(f"{name} {frame / FPS:.2f}s" for name, frame in at.items()))


def main():
    for prefix, layout in LAYOUTS.items():
        use_layout(layout)
        make(prefix)


if __name__ == "__main__":
    main()
