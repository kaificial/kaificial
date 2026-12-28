"""puts everyone's part together into one story."""

from dataclasses import dataclass

from .characters import Angler, Bunny, Fan, Jumper, Pusher, Thief
from .moments import Moments
from .page import Page


@dataclass(frozen=True)
class Story:
    pusher: Pusher
    jumper: Jumper
    bunny: Bunny
    fan: Fan
    angler: Angler
    thief: Thief
    moments: Moments
    length: int  # in frames


def tell_story(page: Page) -> Story:
    """the whole story, start to finish.

    the order matters, since each part waits for moments set by the parts before it.
    """
    moments = Moments()

    jumper = Jumper(page)
    jumper.perform(page, moments)
    pusher = Pusher(page)
    pusher.push_and_nap(page, moments)
    bunny = Bunny()
    bunny.perform(page, moments, jumper.poses)
    fan = Fan(page)
    fan.perform(page, moments)

    angler = Angler(page, start=fan.now)
    angler.catch_a_word(page, moments)
    thief = Thief(start=moments.pull)
    thief.perform(page, moments, angler.x)
    angler.hook_the_dot(moments)
    pusher.save_the_dot(page, moments)
    angler.pack_up(page, moments)

    others = (jumper, bunny, fan, angler, thief)
    length = max(performer.now for performer in (pusher, *others)) + 15
    pusher.stand_until(length)
    for performer in others:
        performer.hide_until(length)
    return Story(pusher, jumper, bunny, fan, angler, thief, moments, length)
