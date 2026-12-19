from dataclasses import replace
from math import isfinite

from .primitives import image

# rendering
def rotated(node, degrees):
    if node.kind not in ("text", "image", "rect", "path", "circle") or not isfinite(degrees):
        raise ValueError
    return _set(node, "rotation", degrees % 360)

# crop information
def detail(file, region, width=None, height=None):
    x0, y0, x1, y1 = region
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1): raise ValueError
    
    full = image(file)
    w, h = full.w * (x1 - x0), full.h * (y1 - y0)
    scale = min([v / extent for v, extent in ((width, w), (height, h)) if v is not None], default=1)
    return replace(full, w=w * scale, h=h * scale, data=(*full.data, (x0, y0, 1 - x1, 1 - y1)))


def translucent(picture, opacity):
    if picture.kind != "image" or not 0 <= opacity <= 1: raise ValueError
    
    return _set(picture, "opacity", opacity)


# updated effects.
def _set(node, key, value):
    options = {}
    data = node.data
    if isinstance(data[-1], tuple) and data[-1][:1] == ("effects",):
        options.update(data[-1][1])
        data = data[:-1]

    options[key] = value
    return replace(node, data=(*data, ("effects", tuple(options.items()))))
