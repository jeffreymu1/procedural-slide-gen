from ctypes import c_float, c_int, c_uint
from math import hypot

import pypdfium2.raw as pdf
from clip import intersection, point


def rgba(obj, getter):
    values = [c_uint() for _ in range(4)]

    if not getter(obj, *values):
        return None

    return tuple(v.value for v in values)


def style(obj):
    mode, stroke = c_int(), c_int()
    pdf.FPDFPath_GetDrawMode(obj, mode, stroke)
    fill = rgba(obj, pdf.FPDFPageObj_GetFillColor) if mode.value else None
    line = rgba(obj, pdf.FPDFPageObj_GetStrokeColor) if stroke.value else None

    if (mode.value and not fill) or (stroke.value and not line):
        return None

    if stroke.value and pdf.FPDFPageObj_GetDashCount(obj):
        return None

    if fill and line and fill[3] != line[3]:
        return None

    if not (fill or line):
        return {}

    width = c_float()

    if line:
        pdf.FPDFPageObj_GetStrokeWidth(obj, width)

    matrix = obj.get_matrix()
    scale = hypot(matrix.a, matrix.b)

    if line and abs(scale - hypot(matrix.c, matrix.d)) > 0.02 * scale:
        return None

    return {
        "fill": "#" + bytes(fill[:3]).hex() if fill else "none",
        "stroke": "#" + bytes(line[:3]).hex() if line else "none",
        "strokeWidth": max(0.01, scale * width.value) if line else 0,
        "opacity": (fill or line)[3] / 255,
    }


def path_commands(obj, height):
    matrix = obj.get_matrix()
    commands = []
    controls = []
    for i in range(pdf.FPDFPath_CountSegments(obj)):
        segment = pdf.FPDFPath_GetPathSegment(obj, i)
        action = pdf.FPDFPathSegment_GetType(segment)
        x, y = matrix.on_point(*point(segment))
        xy = [x, height - y]

        if action == pdf.FPDF_SEGMENT_BEZIERTO:
            controls.extend(xy)

            if len(controls) == 6:
                commands.append(["C", *controls])
                controls = []
        elif action in (pdf.FPDF_SEGMENT_MOVETO, pdf.FPDF_SEGMENT_LINETO):
            commands.append(["M" if action == pdf.FPDF_SEGMENT_MOVETO else "L", *xy])
        else:
            return None

        if pdf.FPDFPathSegment_GetClose(segment):
            commands.append(["Z"])

    return None if controls else commands


def bounds(points):
    xs, ys = zip(*points)

    return min(xs), min(ys), max(xs), max(ys)


def frame(box):
    x, y, right, bottom = box

    return dict(x=x, y=y, w=right - x, h=bottom - y)


def ellipse(commands):
    if commands[-1][0] != "Z" or len(commands) not in (6, 10):
        return None

    if any(c[0] != "C" for c in commands[1:-1]):
        return None

    points = [commands[0][-2:]]
    for _, ax, ay, bx, by, x, y in commands[1:-1]:
        px, py = points[-1]
        points.extend([((px + 3 * ax + 3 * bx + x) / 8, (py + 3 * ay + 3 * by + y) / 8), (x, y)])
    left, top, right, bottom = bounds(points)
    cx, cy = (left + right) / 2, (top + bottom) / 2
    rx, ry = (right - left) / 2, (bottom - top) / 2

    if rx < 0.01 or ry < 0.01:
        return None

    if any(abs(hypot((x - cx) / rx, (y - cy) / ry) - 1) > 0.001 for x, y in points):
        return None

    return left, top, right, bottom


def is_rectangle(commands):
    codes = "".join(c[0] for c in commands)

    if codes not in ("MLLLZ", "MLLLLZ", "MLLLL"):
        return False

    pts = [c[1:] for c in commands if c[0] != "Z"]

    if len(pts) == 5 and pts[-1] != pts[0]:
        return False

    xs, ys = zip(*pts)

    return len(set(xs)) == len(set(ys)) == 2 and all(x == u or y == v for (x, y), (u, v) in zip(pts, pts[1:]))


def vector(obj, height, clip, rectangular):
    if not rectangular:
        return None

    options = style(obj)

    if not options:
        return options

    if not options["opacity"]:
        return {}

    commands = path_commands(obj, height)

    if not commands:
        return None

    visible = (clip[0], height - clip[3], clip[2], height - clip[1])
    points = [(c[j], c[j + 1]) for c in commands for j in range(1, len(c), 2)]
    raw_box = bounds(points)
    stroke = options["strokeWidth"]

    if is_rectangle(commands) and not stroke:
        clipped = intersection(raw_box, visible)

        return dict(type="rect", **frame(clipped), **options) if clipped else {}

    if len(commands) == 2 and commands[1][0] == "L" and stroke:
        l, t, r, b = raw_box

        if abs(r - l) < 1e-5 or abs(b - t) < 1e-5:
            half = stroke / 2

            if abs(r - l) < 1e-5:
                l, r = l - half, r + half
            else:
                t, b = t - half, b + half

            clipped = intersection((l, t, r, b), visible)

            if not clipped:
                return {}

            options.update(fill=options["stroke"], stroke="none", strokeWidth=0)

            return dict(type="rect", **frame(clipped), **options)

    axes = ellipse(commands) if len(commands) in (6, 10) else None
    box = axes or raw_box

    if any(v < -0.03 for v in (box[0] - visible[0], box[1] - visible[1], visible[2] - box[2], visible[3] - box[3])):
        return None

    if min(box[2] - box[0], box[3] - box[1]) < 0.001:
        return None if stroke else {}

    if axes:
        return dict(type="ellipse", **frame(axes), **options)

    if is_rectangle(commands):
        return dict(type="rect", **frame(box), **options)

    return dict(type="path", **frame(box), **options, commands=commands)
