"""what every character has in common."""


class Performer:
    """someone in the story. every move adds one pose per frame, or none if hidden."""

    def __init__(self, x: float, facing: int):
        self.x = x
        self.facing = facing  # 1 is right, -1 is left
        self.poses = []

    @property
    def now(self) -> int:
        return len(self.poses)

    def hide_until(self, frame: int) -> None:
        self.poses += [None] * (frame - self.now)

    def face(self, target: float) -> None:
        self.facing = 1 if target > self.x else -1
