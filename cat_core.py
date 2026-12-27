"""Pure game logic for the desktop void cat: ledges, gravity, climbing, portals."""
import random
from dataclasses import dataclass

GRAVITY = 0.8
WALK_SPEED = 2
CLIMB_REACH = 80  # max height the cat can hop up onto a ledge
PORTAL_COOLDOWN = 30


@dataclass(frozen=True)
class Ledge:
    x1: int
    x2: int
    y: int  # top edge of a window, or the screen floor


@dataclass
class Portal:
    x: int
    y: int  # feet-level position on a ledge


class Cat:
    def __init__(self, x, y, rng=None):
        self.x, self.y = float(x), float(y)
        self.vy = 0.0
        self.dir = 1
        self.rng = rng or random.Random()
        self.portals = []  # [blue, orange] or empty
        self.cooldown = 0
        self.state = "fall"  # fall | walk | climb | portal
        self.events = []

    def _ledge_below(self, ledges, y_from):
        cands = [l for l in ledges if l.x1 <= self.x <= l.x2 and l.y >= y_from]
        return min(cands, key=lambda l: l.y, default=None)

    def _ledge_here(self, ledges):
        for l in ledges:
            if l.x1 <= self.x <= l.x2 and abs(l.y - self.y) < 2:
                return l
        return None

    def set_portals(self, a, b):
        self.portals = [a, b]

    def _try_portal(self):
        if len(self.portals) != 2 or self.cooldown > 0:
            return
        for i, p in enumerate(self.portals):
            if abs(self.x - p.x) < WALK_SPEED + 1 and abs(self.y - p.y) < 3:
                dest = self.portals[1 - i]
                self.x, self.y = float(dest.x), float(dest.y)
                self.cooldown = PORTAL_COOLDOWN
                self.state = "portal"
                self.events.append("portal")
                return

    def step(self, ledges):
        if self.cooldown:
            self.cooldown -= 1
        if self.state in ("fall", "portal") and not self._ledge_here(ledges):
            self.state = "fall"
            self.vy += GRAVITY
            ny = self.y + self.vy
            land = self._ledge_below(ledges, self.y - 1)
            if land and ny >= land.y:
                self.y, self.vy, self.state = float(land.y), 0.0, "walk"
            else:
                self.y = ny
            return
        ledge = self._ledge_here(ledges)
        if not ledge:
            self.state, self.vy = "fall", 0.0
            return
        self.state = "walk"
        self.x += self.dir * WALK_SPEED
        self._try_portal()
        if self.state == "portal":
            return
        if self.x < ledge.x1 or self.x > ledge.x2:
            self._at_edge(ledge, ledges)
        elif self.rng.random() < 0.005:
            self.dir *= -1

    def _at_edge(self, ledge, ledges):
        self.x = min(max(self.x, ledge.x1), ledge.x2)
        higher = [l for l in ledges
                  if 0 < ledge.y - l.y <= CLIMB_REACH and l.x1 <= self.x <= l.x2]
        if higher:
            target = max(higher, key=lambda l: l.y)
            self.y = float(target.y)
            self.events.append("climb")
            return
        if self.rng.random() < 0.5:
            self.x += self.dir * (WALK_SPEED + 1)  # step off and fall
            self.state = "fall"
        else:
            self.dir *= -1


def pick_portal_spots(ledges, rng):
    """Choose two distinct ledge positions for a new portal pair."""
    usable = [l for l in ledges if l.x2 - l.x1 > 60]
    if len(usable) < 2:
        return None
    a, b = rng.sample(usable, 2)
    return (Portal(rng.randint(a.x1 + 20, a.x2 - 20), a.y),
            Portal(rng.randint(b.x1 + 20, b.x2 - 20), b.y))


COMMIT_REACTIONS = {"commit": "meow", "big": "celebrate"}


def react_to_commit(lines_changed):
    return COMMIT_REACTIONS["big" if lines_changed >= 100 else "commit"]
