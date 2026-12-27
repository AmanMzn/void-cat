"""Void Cat: a desktop pet that walks on your windows, uses portals,
and reacts to git commits. X11 only (needs xdotool + python-xlib). Usage:
    python3 void_cat.py [path/to/git/repo]
"""
import random
import re
import subprocess
import sys
import tkinter as tk

from Xlib import X, display
from Xlib.ext import shape

from cat_core import Cat, Ledge, pick_portal_spots, react_to_commit

TICK_MS = 33
WINDOW_REFRESH_TICKS = 30
GIT_REFRESH_TICKS = 60
SCALE = 2
SIZE = int(32 * SCALE)
PORTAL_W, PORTAL_H = 16, 44
TITLE = "void-cat"
BODY, HALO, EYE, PUPIL = "#333333", "#7a7a8c", "#fcd847", "#333333"

# Silhouette in sprite coordinates (32x32 grid, facing right; mirrored when facing left).
# Overlapping blobs of one colour read as a single flat shape, like a cartoon sticker.
OVALS = [(2, 10, 20, 18), (13, 8, 18, 19),                    # body, head (x, y, w, h)
         (3, 22, 7, 10), (10, 23, 6, 9), (17, 23, 6, 9), (24, 22, 7, 10)]   # paws
POLYS = [[(15, 13), (16, 3), (22, 10)], [(23, 10), (28, 4), (30, 14)],    # ears
         [(4, 21), (1, 14), (1, 6), (3, 2), (6, 3), (5, 9), (7, 16), (8, 21)]]  # tail
EYES = [(17, 15, 6, 8), (24, 15, 6, 8)]
PUPILS = [(19, 16, 3, 6), (26, 16, 3, 6)]


def _sc(items):
    return [tuple(round(v * SCALE) for v in it) for it in items]


OVALS, EYES, PUPILS = _sc(OVALS), _sc(EYES), _sc(PUPILS)
POLYS = [[(round(x * SCALE), round(y * SCALE)) for x, y in p] for p in POLYS]


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def work_area(root):
    """Usable screen rectangle (excludes taskbars); falls back to the full screen."""
    m = re.search(r"=\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)", run(["xprop", "-root", "_NET_WORKAREA"]))
    if m:
        x, y, w, h = map(int, m.groups())
        return x, y, w, h
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def window_ledges(root):
    """Top edges of visible windows (including other pets such as eSheep) plus the floor."""
    ax, ay, aw, ah = work_area(root)
    ledges = [Ledge(ax, ax + aw, ay + ah)]
    for wid in run(["xdotool", "search", "--onlyvisible", "--name", "."]).split():
        out = run(["xdotool", "getwindowgeometry", wid])
        name = run(["xdotool", "getwindowname", wid]).strip()
        pos = re.search(r"Position: (-?\d+),(-?\d+)", out)
        geo = re.search(r"Geometry: (\d+)x(\d+)", out)
        if not pos or not geo or name == TITLE:
            continue
        x, y, gw, gh = int(pos[1]), int(pos[2]), int(geo[1]), int(geo[2])
        if gw > 80 and gh > 40 and ay < y < ay + ah - 40:
            ledges.append(Ledge(max(x, ax), min(x + gw, ax + aw), y))
    return ledges


def head_commit(repo):
    sha = run(["git", "-C", repo, "rev-parse", "HEAD"]).strip()
    stat = run(["git", "-C", repo, "show", "--shortstat", "--format=", "HEAD"])
    nums = [int(n) for n in re.findall(r"(\d+) (?:insertion|deletion)", stat)]
    return sha, sum(nums)


def mirror(x, w, flip):
    return x if flip > 0 else SIZE - x - w


class Shaper:
    """Clips a Tk window to a shape using the X11 Shape extension (no compositor needed)."""

    def __init__(self):
        self.disp = display.Display()

    def apply(self, tk_window, draw, w, h):
        inner = self.disp.create_resource_object("window", tk_window.winfo_id())
        targets = [inner]
        parent = inner.query_tree().parent  # Tk wraps toplevels in a parent window that must be clipped too
        if parent.id != self.disp.screen().root.id:
            targets.append(parent)
        pm = inner.create_pixmap(w, h, 1)
        gc = pm.create_gc(foreground=0, background=0)
        pm.fill_rectangle(gc, 0, 0, w, h)
        gc.change(foreground=1)
        draw(pm, gc)
        for t in targets:
            t.shape_mask(shape.SO.Set, shape.SK.Bounding, 0, 0, pm)
        pm.free()
        gc.free()
        self.disp.sync()


class App:
    def __init__(self, repo=None):
        self.root = tk.Tk()
        self.root.withdraw()
        self.rng = random.Random()
        self.shaper = Shaper()
        ax, ay, aw, ah = work_area(self.root)
        self.cat = Cat(ax + aw // 2, ay, self.rng)
        self.sprite = self._make_window(SIZE, SIZE, BODY)
        self.canvas = tk.Canvas(self.sprite, width=SIZE, height=SIZE, bg=BODY, highlightthickness=0)
        self.canvas.pack()
        self.portal_wins = [self._make_window(PORTAL_W, PORTAL_H, c) for c in ("#2a7fff", "#ff9a1f")]
        self.root.update()
        for p in self.portal_wins:
            self.shaper.apply(p, lambda pm, gc: pm.fill_arc(gc, 0, 0, PORTAL_W, PORTAL_H, 0, 360 * 64),
                              PORTAL_W, PORTAL_H)
            p.withdraw()
        self.ledges = window_ledges(self.root)
        self.repo = repo
        self.last_sha = head_commit(repo)[0] if repo else None
        self.mood, self.mood_ticks, self.tick = "meow", 0, 0
        self.shape_key = None
        self.sprite.bind("<Button-1>", lambda e: self.new_portals())
        self.sprite.bind("<Button-3>", lambda e: self.root.destroy())
        self.loop()

    def _make_window(self, w, h, color):
        win = tk.Toplevel(self.root)
        win.title(TITLE)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=color)
        win.geometry(f"{w}x{h}")
        return win

    def new_portals(self):
        spots = pick_portal_spots(self.ledges, self.rng)
        if not spots:
            return
        self.cat.set_portals(*spots)
        for win, p in zip(self.portal_wins, spots):
            win.geometry(f"{PORTAL_W}x{PORTAL_H}+{p.x - PORTAL_W // 2}+{p.y - PORTAL_H}")
            win.deiconify()

    def _shape_draw(self, flip):
        def draw(pm, gc):
            for x, y, w, h in OVALS:
                pm.fill_arc(gc, mirror(x, w, flip), y, w, h, 0, 360 * 64)
            for poly in POLYS:
                pm.fill_poly(gc, X.Complex, X.CoordModeOrigin, [(mirror(px, 0, flip), py) for px, py in poly])
        return draw

    def draw(self):
        flip = self.cat.dir
        c = self.canvas
        c.delete("all")

        def oval(box, **kw):
            x, y, w, h = box
            c.create_oval(mirror(x, w, flip), y, mirror(x, w, flip) + w, y + h, **kw)

        def poly(points, **kw):
            c.create_polygon([v for px, py in points for v in (mirror(px, 0, flip), py)], **kw)

        # Pass 1 draws a thick halo, pass 2 covers the seams, leaving one outlined silhouette.
        for style in (dict(fill=BODY, outline=HALO, width=4), dict(fill=BODY, outline=BODY, width=1)):
            for box in OVALS:
                oval(box, **style)
            for points in POLYS:
                poly(points, **style)
        eye = "#ff8ad8" if self.mood_ticks and self.mood == "celebrate" else EYE
        for e, pupil in zip(EYES, PUPILS):
            oval(e, fill=eye, outline="")
            oval(pupil, fill=PUPIL, outline="")
        if flip != self.shape_key:
            self.shape_key = flip
            self.shaper.apply(self.sprite, self._shape_draw(flip), SIZE, SIZE)

    def loop(self):
        self.tick += 1
        if self.tick % WINDOW_REFRESH_TICKS == 0:
            self.ledges = window_ledges(self.root)
            self.shape_key = None  # re-apply the mask in case the window manager reset it
        if self.repo and self.tick % GIT_REFRESH_TICKS == 0:
            sha, lines = head_commit(self.repo)
            if sha and sha != self.last_sha:
                self.last_sha = sha
                self.mood, self.mood_ticks = react_to_commit(lines), 90
                self.new_portals()
        if self.mood_ticks:
            self.mood_ticks -= 1
        self.cat.step(self.ledges)
        self.draw()
        self.sprite.geometry(f"{SIZE}x{SIZE}+{int(self.cat.x - SIZE / 2)}+{int(self.cat.y - SIZE)}")
        self.root.after(TICK_MS, self.loop)


if __name__ == "__main__":
    App(sys.argv[1] if len(sys.argv) > 1 else None).root.mainloop()
