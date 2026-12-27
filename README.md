# Void Cat

A cartoon void cat (flat dark blob, big yellow eyes) that walks along the tops of your windows, hops up onto nearby ledges, falls off edges,
and travels through portal pairs. When you make a git commit it spawns a new portal pair
(big commits, 100+ changed lines, turn its eyes pink).

## Run (Linux/X11)
    pip install -r requirements.txt   # python-xlib; also needs xdotool, xprop and Python tkinter
    python3 void_cat.py /path/to/your/repo

- Left-click the cat: spawn portals. Right-click: quit.
- The cat is clipped with the X11 Shape extension, so no compositor is needed.
- Other pets (e.g. eSheep) are ordinary windows, so the cat walks on them too.
  (eSheep itself is Windows-only; this port targets X11.)
- The floor is the work area, so the cat stays above the taskbar.

## Tests
    python3 -m unittest

Screenshots from a virtual display are in `screenshots/`.

## Ideas to monetize
- Free on GitHub, with GitHub Sponsors / tip link.
- Paid skin packs, such as sprites and portal themes ($3).
- Windows/macOS ports, since window enumeration and shaping are the only platform-specific code.
