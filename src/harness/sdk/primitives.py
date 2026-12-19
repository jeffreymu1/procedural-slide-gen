from dataclasses import dataclass, replace
from functools import lru_cache
from math import isfinite
from pathlib import Path

from PIL import Image, ImageFont

__all__ = ["text", "run", "rect", "circle", "line", "path", "image", "group", "row", "column", "grid", "overlay", "anchor", "slide"]

_AXIS = dict(start=0, center=0.5, end=1)
_PINS = {
    "top-left": (0, 0),
    "top": (0.5, 0),
    "top-right": (1, 0),
    "left": (0, 0.5),
    "center": (0.5, 0.5),
    "right": (1, 0.5),
    "bottom-left": (0, 1),
    "bottom": (0.5, 1),
    "bottom-right": (1, 1),
}


@dataclass(frozen=True)
class Node:
    kind: str
    w: float
    h: float
    data: tuple = ()
    x: float = 0
    y: float = 0
    name: str = ""

    def __post_init__(self):
        if not all(map(isfinite, self.bounds)) or min(self.w, self.h) < 0:
            raise ValueError
        if self.kind not in ("line", "path", "group") and not (self.w and self.h):
            raise ValueError

    @property
    def bounds(self):
        return self.x, self.y, self.w, self.h
    
    def at(self, x, y, pin="top-left"):
        ax, ay = _PINS[pin]
        return replace(self, x=x - ax * self.w, y=y - ay * self.h)

    def move(self, dx, dy):
        return self.at(self.x + dx, self.y + dy)

    def named(self, name):
        return replace(self, name=name)


# below are shapes
def rect(width, height, fill="#141414", *, stroke=None, weight=1):
    return Node("rect", width, height, (fill, stroke, weight))


def circle(radius, fill="#141414", *, stroke=None, weight=1):
    return Node("circle", 2 * radius, 2 * radius, (fill, stroke, weight))


def line(x1, y1, x2, y2, color="#141414", weight=2):
    return Node("line", abs(x2 - x1), abs(y2 - y1), (x1 > x2, y1 > y2, color, weight), min(x1, x2), min(y1, y2))


def path(points, *, fill=None, stroke="#141414", weight=2, closed=False):
    xs, ys = zip(*points)
    if len(xs) < 2:
        raise ValueError
    x, y = min(xs), min(ys)
    local = tuple((a - x, b - y) for a, b in zip(xs, ys))
    return Node("path", max(xs) - x, max(ys) - y, (local, closed, fill, stroke, weight), x, y)


# define the image constructor
def image(file, width=None, height=None, *, fit="contain"):
    if fit not in ("contain", "cover"):
        raise ValueError
    with Image.open(file) as picture:
        w, h = picture.size
    if width is None and height is None:
        width = w
    if width is None:
        width = height * w / h
    if height is None:
        height = width * h / w
    if fit == "contain":
        scale = min(width / w, height / h)
        width, height = scale * w, scale * h

    return Node("image", width, height, (str(file), w / h))


@dataclass(frozen=True)
class Run:
    text: str
    color: str | None
    bold: bool | None
    italic: bool | None


def run(value, *, color=None, bold=None, italic=None):
    return Run(str(value), color, bold, italic)


# font loader
@lru_cache(maxsize=128)
def _face(font, bold, italic):
    style = int(bold) + 2 * int(italic)
    mac = Path("/System/Library/Fonts")
    suffix = ("", " Bold", " Italic", " Bold Italic")[style]
    fallback = "DejaVuSansMono" if font in ("Menlo", "Courier New", "DejaVu Sans Mono") else "DejaVuSans"
    candidates = [(mac / "Supplemental" / (font + suffix + ".ttf"), 0)]
    if font == "PT Sans Narrow":
        candidates.insert(0, (mac / "Supplemental/PTSans.ttc", 2 if bold else 3))
    if font in ("Menlo", "Helvetica Neue"):
        candidates.insert(0, (mac / (font.replace(" ", "") + ".ttc"), style))
    candidates += [
        (fallback + ("", "-Bold", "-Oblique", "-BoldOblique")[style] + ".ttf", 0),
        (mac / "Supplemental" / ("Arial" + suffix + ".ttf"), 0),
    ]

    for file, index in candidates:
        try: return ImageFont.truetype(str(file), 256, index=index)
        except OSError: pass

    return ImageFont.load_default(size=256)


def text(value, size=32, *, font="Arial", color="#141414", bold=False, italic=False, width=None, height=None, align="left"):
    if align not in ("left", "center", "right") or not isfinite(size) or size <= 0: raise ValueError
    
    parts = value if isinstance(value, (tuple, list)) else [value]
    lines = [[]]
    # start tracking line widths
    lengths = [0.0]

    # text parts
    for item in parts:
        part = item if isinstance(item, Run) else run(item)
        # stylization
        b = bold if part.bold is None else part.bold
        i = italic if part.italic is None else part.italic
        for n, fragment in enumerate(part.text.split("\n")):
            if n:
                lines.append([])
                lengths.append(0.0)
            if fragment:
                lines[-1].append(Run(fragment, part.color or color, b, i))
                lengths[-1] += _face(font, b, i).getlength(fragment) * size / 256

    # some mall perturbations
    if width is None: width = max(lengths) + size * 0.05
    if height is None: height = len(lines) * size * 1.25

    return Node("text", width, height, (tuple(map(tuple, lines)), size, font, align))


# groups of nodes
def group(*items):
    if not items: raise ValueError

    x, y = min(n.x for n in items), min(n.y for n in items)
    children = tuple(n.move(-x, -y) for n in items)

    return Node("group", max(n.x + n.w for n in children), max(n.y + n.h for n in children), children, x, y)


def overlay(*items, pin="center"):
    return group(*(n.at(0, 0, pin) for n in items)).at(0, 0)


# layout helper for below
def _stack(items, vertical, gap, align, span):
    if not items: raise ValueError

    lengths = [n.h if vertical else n.w for n in items]
    breadths = [n.w if vertical else n.h for n in items]

    if span is not None:
        if gap or len(items) < 2 or span < sum(lengths): raise ValueError
        gap = (span - sum(lengths)) / (len(items) - 1)

    result, cursor = [], 0
    breadth = max(breadths)

    for node, length, cross in zip(items, lengths, breadths):
        offset = _AXIS[align] * (breadth - cross) # advance by object size and gap
        result.append(node.at(offset, cursor) if vertical else node.at(cursor, offset))
        cursor += length + gap

    return group(*result).at(0, 0)

# return horizontal row
def row(*items, gap=0, align="center", span=None):
    return _stack(items, False, gap, align, span)

# return vertical col
def column(*items, gap=0, align="center", span=None):
    return _stack(items, True, gap, align, span)


# this function defiens a coarse grid layout
def grid(items, columns, gap=0, pin="center"):
    items = tuple(items)
    if not items or not isinstance(columns, int) or columns < 1: raise ValueError
    
    dx, dy = gap if isinstance(gap, (list, tuple)) else (gap, gap)
    w, h = max(n.w for n in items), max(n.h for n in items)
    ax, ay = _PINS[pin]

    children = tuple(n.at(i % columns * (w + dx) + w * ax, i // columns * (h + dy) + h * ay, pin) for i, n in enumerate(items))
    nx, ny = min(columns, len(items)), (len(items) - 1) // columns + 1
    
    # return entire grid as group
    return Node("group", nx * w + (nx - 1) * dx, ny * h + (ny - 1) * dy, children)


# this function defines placements of items relative to another.
def anchor(item, reference, side="bottom", gap=0, align="center"):
    x, y, w, h = reference.bounds
    a = _AXIS[align]

    # placement
    if side in ("left", "right"):
        return item.at(x - gap - item.w if side == "left" else x + w + gap, y + a * (h - item.h))
    if side in ("top", "bottom"):
        return item.at(x + a * (w - item.w), y - gap - item.h if side == "top" else y + h + gap)
    
    raise ValueError


# a slide with a background color
def slide(*items, background="#FFFFFF"):
    if not all(isinstance(n, Node) for n in items): raise TypeError
    
    return background, items
