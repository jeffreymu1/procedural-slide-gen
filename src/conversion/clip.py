from ctypes import c_float

import pypdfium2.raw as pdf


def intersection(first, second):
    if first is None or second is None:
        return None

    left, bottom = max(first[0], second[0]), max(first[1], second[1])
    right, top = min(first[2], second[2]), min(first[3], second[3])

    return (left, bottom, right, top) if right > left and top > bottom else None


def point(segment):
    x, y = c_float(), c_float()

    if not pdf.FPDFPathSegment_GetPoint(segment, x, y): raise ValueError

    return x.value, y.value


def clip_box(obj, width, height):
    clip = pdf.FPDFPageObj_GetClipPath(obj)
    box = (0.0, 0.0, width, height)
    rectangular = True
    for i in range(pdf.FPDFClipPath_CountPaths(clip)):
        segments = [pdf.FPDFClipPath_GetPathSegment(clip, i, j) for j in range(pdf.FPDFClipPath_CountPathSegments(clip, i))]

        if not segments:
            continue

        xs, ys = zip(*(point(segment) for segment in segments))
        box = intersection(box, (min(xs), min(ys), max(xs), max(ys)))

        if len(set(xs)) != 2 or len(set(ys)) != 2 or len(xs) not in (4, 5):
            rectangular = False

    return box, rectangular


def clip_bounds(obj, width, height):
    return clip_box(obj, width, height)[0]
