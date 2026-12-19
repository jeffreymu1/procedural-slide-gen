from collections import defaultdict
from ctypes import c_uint, c_void_p, cast
from functools import lru_cache
from math import atan2, degrees, hypot
from pathlib import Path

import pypdfium2.raw as pdf
from clip import clip_bounds, intersection
from PIL import ImageFont

FONTS = Path("/System/Library/Fonts")
SAMPLE_SIZE = 512


PRESERVE_GLYPHS = ("OpenDyslexic", "Dyslexie", "AppleColorEmoji", "ZapfDingbats", "STIXSize", "STIXVariants", "PingFang", "NotoSansTagalog")


@lru_cache(maxsize=None)
def _face(base):
    bold = "Bold" in base or "Black" in base or base == "LinLibertineB"
    italic = "Italic" in base or base == "LinLibertineI"
    index, scale = 0, 1.0
    sup = "Supplemental/"
    style = int(bold) + 2 * int(italic)

    if base.startswith("AgendaOneCondensed-ExtraBold"):
        filename, scale = "Avenir Next Condensed.ttc", 0.91
    elif base.startswith(("AgendaOne", "SFPro-Condensed")):
        filename, index, scale = sup + "PTSans.ttc", 2 if bold else 3, 0.97
    elif base.startswith(("SFMono", "Menlo", "Inconsolata")):
        filename, index = "Menlo.ttc", style

        if base.startswith("SFMono"):
            scale = 1.027

        if base.startswith("Inconsolata"):
            scale = 0.84
    elif base.startswith(("LinLibertine", "TimesNewRoman")):
        filename = sup + "Times New Roman" + ("", " Bold", " Italic", " Bold Italic")[style] + ".ttf"

        if base.startswith("LinLibertine"):
            scale = 1.02
    elif base.startswith("STIXGeneral"):
        filename = sup + "STIXGeneral" + ("", "Bol", "Italic", "BolIta")[style] + ".otf"
    elif base.startswith("Helvetica"):
        filename, index = "HelveticaNeue.ttc", style
    elif base == "LucidaGrande":
        filename = "LucidaGrande.ttc"
    else:
        filename = sup + "Arial" + ("", " Bold", " Italic", " Bold Italic")[style] + ".ttf"

    font = ImageFont.truetype(str(FONTS / filename), SAMPLE_SIZE, index=index)

    return font.getname()[0], bold, italic, font, scale


def _char_ranges(textpage):
    indices = defaultdict(list)
    for i in range(textpage.count_chars()):
        cp = pdf.FPDFText_GetUnicode(textpage, i)

        if cp <= 0 or cp > 0x10FFFF or chr(cp).isspace():
            continue

        handle = pdf.FPDFText_GetTextObject(textpage, i)

        if handle:
            indices[cast(handle, c_void_p).value].append(i)

    return indices


def _rgba(obj):
    rgba = [c_uint() for _ in range(4)]

    if not pdf.FPDFPageObj_GetFillColor(obj, *rgba):
        return None

    return tuple(c.value for c in rgba)


def _line(text, base, size, rgba, start, end, baseline, cosine, sine):
    family, bold, italic, face, nominal = _face(base)
    advance = face.getlength(text) / SAMPLE_SIZE
    width = end - start
    scale = width / (advance * size) if advance else nominal

    scale = min(nominal * 1.055, max(nominal * 0.945, scale))
    size *= scale
    asc, desc = (v * size / SAMPLE_SIZE for v in face.getmetrics())
    tracking = (width - advance * size) / max(1, len(text) - 1)
    tracking = min(0.08 * size, max(-0.055 * size, tracking)) if len(text) > 1 else 0.0
    x, y = start, baseline - asc
    angle = degrees(atan2(sine, cosine))

    if abs(angle) > 0.001:
        dx, dy = width / 2, (desc - asc) / 2
        x += (cosine - 1) * dx - sine * dy
        y += sine * dx + (cosine - 1) * dy

    return dict(
        type="text",
        text=text,
        x=x,
        y=y,
        w=width,
        h=asc + desc,
        font=family,
        bold=bold,
        italic=italic,
        size=size,
        color="#%02X%02X%02X" % rgba[:3],
        opacity=rgba[3] / 255,
        baseline=baseline,
        ascent=asc,
        tracking=tracking,
        rotation=angle,
        sourceFont=base,
    )


def _restore_columns(textpage, chars, text, pitch):
    if len(chars) != len(text.replace(" ", "")) or len(chars) < 2:
        return text

    positions = [textpage.get_charbox(c, loose=True)[0] for c in chars]
    columns = [(x - positions[0]) / pitch for x in positions]

    if any(abs(round(col) - col) > 0.1 for col in columns):
        return text

    gaps = [round(b) - round(a) - 1 for a, b in zip(columns, columns[1:])]

    if not all(0 <= n <= 64 for n in gaps):
        return text

    glyphs = text.replace(" ", "")

    return glyphs[0] + "".join(" " * n + c for n, c in zip(gaps, glyphs[1:]))


def _code_lines(replacements):
    prev, prev_index = None, -1
    for i, items in replacements.items():
        if not items:
            continue

        line = items[0]

        if line["font"] != "Menlo" or line["rotation"]:
            prev = None
            continue

        if prev and 1 <= i - prev_index <= 2:
            pitch = prev["w"] / len(prev["text"])
            gap = (line["x"] - prev["x"] - prev["w"]) / pitch

            if (
                abs(line["baseline"] - prev["baseline"]) < 0.1
                and abs(line["w"] / len(line["text"]) / pitch - 1) < 0.01
                and abs(line["opacity"] - prev["opacity"]) < 0.001
                and -0.05 <= gap < 6.05
                and abs(gap - round(gap)) < 0.05
                and all(replacements.get(k) == [] for k in range(prev_index + 1, i))
            ):
                keys = ("text", "color", "bold", "italic")

                if "runs" not in prev:
                    prev["runs"] = [{k: prev[k] for k in keys}]

                run = {k: line[k] for k in keys}
                run["text"] = " " * round(gap) + run["text"]
                prev["runs"].append(run)
                prev["text"] += run["text"]
                prev["w"] = line["x"] + line["w"] - prev["x"]
                replacements[i] = []
                prev_index = i
                continue

        prev, prev_index = line, i


def extract_text(page, objects, textpage):
    width, height = page.get_size()
    indices = _char_ranges(textpage)
    replacements, groups = {}, []
    for i, obj in enumerate(objects):
        if obj.type != pdf.FPDF_PAGEOBJ_TEXT:
            continue

        bounds = obj.get_bounds()
        visible = intersection(bounds, clip_bounds(obj, width, height))

        if visible is None:
            replacements[i] = []
            continue

        base = obj.get_font().get_base_name().split("+")[-1]

        if base.startswith(PRESERVE_GLYPHS):
            continue

        tolerance = max(1.0, 0.115 * (bounds[3] - bounds[1])) if base.startswith("Agenda") else 1.0

        if any(abs(a - b) > tolerance for a, b in zip(bounds, visible)):
            continue

        raw = obj.extract().replace("\x02", "-")
        text = raw.strip()

        if not text or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xF8FF for c in text):
            continue

        rgba = _rgba(obj)
        m = obj.get_matrix()
        length = hypot(m.a, m.b)
        size = obj.get_font_size() * length

        if rgba is None or size <= 0:
            continue

        cos, sin = m.a / length, -m.b / length
        baseline = height - m.f
        start = m.e
        chars = indices.get(cast(obj.raw, c_void_p).value)

        if chars and cos > 0.999999:
            start = textpage.get_charbox(chars[0], loose=True)[0]
            end = textpage.get_charbox(chars[-1], loose=True)[2]
            pitch = {"SFMono": 0.6182, "Menlo": 0.60205, "Inconsolata": 0.5}.get(base.split("-")[0])

            if pitch:
                text = _restore_columns(textpage, chars, text, pitch * size)
        elif chars and abs(sin) > 0.999999:
            boxes = [textpage.get_charbox(k, loose=True) for k in (chars[0], chars[-1])]
            end = start + max(b[3] for b in boxes) - min(b[1] for b in boxes)
        else:
            end = start

        if end <= start:
            _, _, _, face, nominal = _face(base)
            end = start + face.getlength(text) * size * nominal / SAMPLE_SIZE

        if end <= start:
            continue

        key = (base, size, rgba, cos, sin)
        replacements[i] = []

        if groups and groups[-1]["key"] == key:
            prev = groups[-1]

            if i == prev["last"] + 1 and abs(sin) > 0.999999 and abs(start - prev["start"]) < 0.01 * size:
                offset = (baseline - prev["baseline"]) * sin
                gap = offset - (prev["end"] - prev["start"])

                if -0.08 * size <= gap <= 0.3 * size:
                    prev["text"] += (" " if gap > 0.12 * size else "") + text
                    prev["end"] = prev["start"] + offset + end - start
                    prev["last"] = i
                    continue

            if (
                i == prev["last"] + 1
                and cos > 0.999999
                and abs(prev["baseline"] - baseline) < 0.01 * size
                and -0.09 * size <= start - prev["end"] <= 0.32 * size
                and end > prev["end"]
            ):
                gap = start - prev["end"]
                sep = " " if gap > 0.12 * size else ""
                prev["text"] += sep + text
                prev["end"] = end
                prev["last"] = i
                continue

        groups.append(dict(first=i, last=i, text=text, key=key, baseline=baseline, start=start, end=end))
    for g in groups:
        base, size, rgba, cos, sin = g["key"]
        replacements[g["first"]].append(_line(g["text"], base, size, rgba, g["start"], g["end"], g["baseline"], cos, sin))
    _code_lines(replacements)

    return replacements
