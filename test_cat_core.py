import random
import unittest

from cat_core import Ledge, Portal, Cat, pick_portal_spots, react_to_commit

FLOOR = Ledge(0, 1000, 800)


def run(cat, ledges, n):
    for _ in range(n):
        cat.step(ledges)


class CatTests(unittest.TestCase):
    def test_falls_and_lands_on_window_top(self):
        win = Ledge(100, 300, 400)
        s = Cat(150, 0)
        run(s, [FLOOR, win], 100)
        self.assertEqual(s.y, 400)

    def test_lands_on_floor_when_no_window(self):
        s = Cat(500, 0)
        run(s, [FLOOR], 100)
        self.assertEqual(s.y, 800)

    def test_climbs_to_nearby_higher_ledge(self):
        win = Ledge(0, 1000, 750)
        s = Cat(998, 800, random.Random(1))
        s.state, s.dir = "walk", 1
        run(s, [FLOOR, win], 3)
        self.assertEqual(s.y, 750)
        self.assertIn("climb", s.events)

    def test_portal_teleports_between_ledges(self):
        win = Ledge(100, 300, 400)
        s = Cat(500, 800)
        s.state, s.dir = "walk", 1
        s.set_portals(Portal(520, 800), Portal(200, 400))
        run(s, [FLOOR, win], 15)
        self.assertIn("portal", s.events)
        self.assertEqual(s.y, 400)

    def test_portal_cooldown_prevents_ping_pong(self):
        win = Ledge(100, 300, 400)
        s = Cat(500, 800)
        s.state, s.dir = "walk", 1
        s.set_portals(Portal(520, 800), Portal(200, 400))
        run(s, [FLOOR, win], 40)
        self.assertEqual(s.events.count("portal"), 1)

    def test_portal_spots_need_two_ledges(self):
        self.assertIsNone(pick_portal_spots([FLOOR], random.Random(0)))
        self.assertIsNotNone(pick_portal_spots([FLOOR, Ledge(0, 400, 300)], random.Random(0)))

    def test_commit_reactions(self):
        self.assertEqual(react_to_commit(5), "meow")
        self.assertEqual(react_to_commit(500), "celebrate")


if __name__ == "__main__":
    unittest.main()
