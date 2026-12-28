"""the big moments of the story, so everyone can react at the right time."""

from dataclasses import dataclass


@dataclass(init=False)
class Moments:
    """the frame each big moment happens on.

    they get filled in as the story is told. there are no starting values, so using one
    too early is an error instead of a quiet mistake.
    """

    still: int  # the frame shown to people who turn animations off
    push: int  # the pusher starts pushing the name
    snap: int  # the name springs back
    bump: int  # the jumper hits the first word and a coin pops out
    grab: int  # the jumper picks up the coin
    hit: int  # the jumper hits the second word and the fan lets go
    nap: int  # the pusher falls asleep
    sad: int  # the fan curls up
    cast: int  # the angler throws the line
    bite: int  # something tugs on the line
    pull: int  # a word gets pulled out
    drop: int  # the word falls back in
    steal: int  # the thief takes the dot
    fall: int  # the pusher gets knocked off the name
    snag: int  # the hook catches the dot
    back: int  # the pusher gets hold of the dot
    toss: int  # the pusher throws the dot back
    fixed: int  # the dot is back in place
