import argparse
import csv
import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from links import apply_links
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, MSO_VERTICAL_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Pt

DATA = Path(__file__).resolve().parents[2] / "data" / "1377"

EMU_PER_UNIT = 9525
RGB = re.compile(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", re.I)


def element(tag, attributes=None):
    node = OxmlElement(tag)

    if attributes:
        node.attrib.update(attributes)

    return node


def length(value):
    return Emu(round(value * EMU_PER_UNIT))


def box(x, y, w, h):
    return length(x), length(y), max(1, length(w)), max(1, length(h))


def paint(fill, color, opacity=1):
    if not color or color == "none":
        fill.background()

        return

    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color.removeprefix("#").upper())

    if opacity != 1:
        if not 0 <= opacity <= 1: raise ValueError

        rgb = fill._xPr.find("a:solidFill/a:srgbClr", fill._xPr.nsmap)
        rgb.append(element("a:alpha", {"val": str(round(opacity * 100000))}))


def add_text(shapes, item):
    size = item["size"]
    x, y, w, h = (item[k] for k in ("x", "y", "w", "h"))
    rotation = item.get("rotation", 0)

    offset = item.get("ascent", item["baseline"] - y) - size
    angle = math.radians(rotation)
    x -= offset * math.sin(angle)
    y += offset * math.cos(angle)
    shape = shapes.add_textbox(*box(x, y, w, h))
    frame = shape.text_frame
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = False
    frame.margin_left = frame.margin_top = frame.margin_right = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.LEFT
    paragraph.line_spacing = 1.0
    paragraph.space_before = paragraph.space_after = Pt(0)
    runs = item.get("runs", [item])

    if "".join(r["text"] for r in runs) != item["text"]: raise ValueError

    for fragment in runs:
        add_run(paragraph, {**item, **fragment})

    if rotation:
        shape.rotation = rotation

    return shape


def add_run(paragraph, item):
    size = item["size"]
    run = paragraph.add_run()
    run.text = item["text"]
    font = run.font
    font.name = item["font"]
    font.bold = item.get("bold", False)
    font.italic = item.get("italic", False)

    font.size = Emu(max(100, round(size * 75)) * 127)
    paint(font.fill, item["color"], item.get("opacity", 1))
    props = run._r.get_or_add_rPr()
    tracking = round(item.get("tracking", 0) * 75)

    if tracking:
        props.set("spc", str(tracking))

    if any("\u3000" <= c <= "\u9fff" for c in run.text):
        props.append(element("a:ea", {"typeface": item["font"]}))


def set_path(shape, item):
    props = shape._element.spPr
    props._remove_prstGeom()
    geom = props.get_or_add_custGeom()
    for tag in ("avLst", "gdLst", "ahLst", "cxnLst"):
        geom.append(element("a:" + tag))
    geom.append(element("a:rect", {"l": "l", "t": "t", "r": "r", "b": "b"}))
    paths = element("a:pathLst")
    path = element("a:path", {"w": str(shape.width), "h": str(shape.height)})
    ops = {"M": "moveTo", "L": "lnTo", "C": "cubicBezTo", "Z": "close"}
    for op, *values in item["commands"]:
        cmd = element("a:" + ops[op])
        for x, y in zip(values[::2], values[1::2]):
            cmd.append(element("a:pt", {"x": str(length(x - item["x"])), "y": str(length(y - item["y"]))}))
        path.append(cmd)
    paths.append(path)
    geom.append(paths)


def add_vector(shapes, item):
    commands = item.get("commands", [])
    is_line = [c[0] for c in commands] == ["M", "L"] and item["fill"] == "none"

    if is_line:
        points = [length(v) for c in commands for v in c[1:]]
        shape = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *points)
    else:
        kind = MSO_SHAPE.OVAL if item["type"] == "ellipse" else MSO_SHAPE.RECTANGLE
        shape = shapes.add_shape(kind, *box(item["x"], item["y"], item["w"], item["h"]))

        if item["type"] == "path":
            set_path(shape, item)

        paint(shape.fill, item["fill"], item.get("fillOpacity", item.get("opacity", 1)))

        shape._element._remove_txBody()

    element = shape._element
    style = element.find(qn("p:style"))

    if style is not None:
        element.remove(style)

    paint(shape.line.fill, item["stroke"], item.get("strokeOpacity", item.get("opacity", 1)))

    if item["stroke"] != "none":
        shape.line.width = length(item["strokeWidth"])
        shape._element.spPr.ln.set("cap", item.get("strokeCap", "flat"))

    return shape


def bind_rgb(objects):
    labels = [o for o in objects if o["type"] == "text" and RGB.fullmatch(o["text"].strip())]

    if not labels:
        return

    samples = [o for o in objects if o["type"] == "rect" and abs(o["w"] - o["h"]) < 1]

    if len(labels) != len(samples): raise ValueError

    for index, (sample, label) in enumerate(zip(sorted(samples, key=lambda o: o["x"]), sorted(labels, key=lambda o: o["x"]))):
        channels = RGB.fullmatch(label["text"].strip()).groups()
        fill = "#" + bytes(map(int, channels)).hex()

        if fill != sample["fill"].lower(): raise ValueError

        sample["fill"] = fill
        sample["name"] = f"Brightness sample {index + 1}"
        label["name"] = f"RGB label {index + 1}"


def add_slide(deck, page, assets, width, height):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shapes = slide.shapes

    shapes.turbo_add_enabled = True
    objects = page["objects"]
    bind_rgb(objects)
    for n, item in enumerate(objects, 1):
        kind = item["type"]
        bounds = [item[k] for k in ("x", "y", "w", "h")]

        if (
            n == 1
            and kind == "rect"
            and item.get("opacity", 1) == 1
            and item["stroke"] == "none"
            and item["fill"] != "none"
            and all(abs(a - b) < 0.01 for a, b in zip(bounds, [0, 0, width, height]))
        ):
            paint(slide.background.fill, item["fill"])
            continue

        if kind == "text":
            shape = add_text(shapes, item)
        elif kind == "image":
            image = assets / item["src"]
            shape = shapes.add_picture(str(image), *box(*bounds))
        elif kind in {"path", "rect", "ellipse"}:
            shape = add_vector(shapes, item)
        else:
            raise ValueError

        default_name = f"{kind.title()} {n}"

        if kind == "text":
            default_name += " " + " ".join(item["text"].split())[:55]

        shape.name = item.get("name") or default_name
    shapes.turbo_add_enabled = False


def stamp_metadata(deck, scene):
    deck.core_properties.last_modified_by = ""
    deck.core_properties.created = deck.core_properties.modified = datetime.now(timezone.utc)
    deck._element.sldSz.set("type", "custom")
    package = deck.part.package
    for rel in list(package._rels.values()):
        if rel.reltype == RT.THUMBNAIL:
            package.drop_rel(rel.rId)

    part = package.part_related_by(RT.EXTENDED_PROPERTIES)
    namespace = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
    props = etree.Element(f"{{{namespace}}}Properties", nsmap={None: namespace})
    lines = [o["text"] for page in scene["slides"] for o in page["objects"] if o["type"] == "text"]
    metadata = {
        "Application": "python-pptx",
        "PresentationFormat": f"{scene['width']:g} × {scene['height']:g}",
        "Slides": len(scene["slides"]),
        "Paragraphs": len(lines),
        "Words": sum(len(line.split()) for line in lines),
    }
    for name, value in metadata.items():
        etree.SubElement(props, f"{{{namespace}}}{name}").text = str(value)
    part.blob = etree.tostring(props, encoding="UTF-8", xml_declaration=True, standalone=True)


def write_deck(scene_path, source, output, expected_pages, replace=False):
    identifier = "CSCI1377/" + source.parent.name + "/" + source.name

    if output.exists():
        if not replace or Presentation(output).core_properties.identifier != identifier:
            raise FileExistsError

    scene = json.loads(scene_path.read_text(encoding="utf-8"))

    if scene["source"] != source.relative_to(DATA).as_posix(): raise ValueError

    if [page["page"] for page in scene["slides"]] != list(range(1, expected_pages + 1)): raise ValueError

    deck = Presentation()
    width, height = scene["width"], scene["height"]
    deck.slide_width, deck.slide_height = length(width), length(height)
    props = deck.core_properties
    props.title = source.stem.replace("_", " ")
    props.subject = f"CSCI 1377 / {source.parent.name}"
    props.author = ""
    props.identifier = identifier
    props.comments = "Editable reconstruction from the course PDF. Refer to that PDF for visual ground truth."
    for number, page in enumerate(scene["slides"], 1):
        try:
            add_slide(deck, page, scene_path.parent, width, height)
        except Exception as exc:
            raise RuntimeError from exc
    apply_links(deck, source)
    stamp_metadata(deck, scene)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as f:
        temp = Path(f.name)
    try:
        deck.save(temp)

        if len(Presentation(temp).slides) != expected_pages: raise ValueError

        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Write extracted slide scenes to PowerPoint.")
    parser.add_argument("scene_root", type=Path)
    parser.add_argument("decks", nargs="*", help="Optional keys such as 2026-fall/09_Visualization_I")
    parser.add_argument("--output-dir", type=Path, default=DATA / "reconstruction")
    parser.add_argument("--replace", action="store_true", help="Regenerate previously converted decks")
    args = parser.parse_args()
    with (DATA / "original/metadata/decks.csv").open(encoding="utf-8", newline="") as f:
        inventory = {Path(row["file"]).relative_to("original").with_suffix("").as_posix(): row for row in csv.DictReader(f)}
    unknown = set(args.decks) - inventory.keys()

    if unknown:
        parser.exit(2)

    for key in args.decks or inventory:
        entry = inventory[key]
        scene = args.scene_root / key / "scene.json"
        output = args.output_dir / (key + ".pptx")
        write_deck(scene, DATA / entry["file"], output, int(entry["pages"]), args.replace)
        print(f"{key}: {entry['pages']} slides, {output.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
