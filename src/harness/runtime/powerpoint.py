import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.shapes.autoshape import CT_Shape
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Pt


def px(n):
    return Emu(round(n * 9525))


def rgb(value):
    if isinstance(value, str):
        if not re.fullmatch("#?[0-9a-fA-F]{6}", value): raise ValueError

        return RGBColor.from_string(value.removeprefix("#").upper())

    return RGBColor(*value)


def paint(fill, color):
    if color is None:
        fill.background()
    else:
        fill.solid()

        if isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{8}", color):
            fill.fore_color.rgb = rgb(color[:7])
            alpha = OxmlElement("a:alpha")
            alpha.set("val", str(round(int(color[7:], 16) * 100000 / 255)))
            fill._xPr.solidFill.srgbClr.append(alpha)
        else:
            fill.fore_color.rgb = rgb(color)


def draw(shapes, node, x=0, y=0):
    x, y = x + node.x, y + node.y
    w, h = node.w, node.h
    box = tuple(map(px, (x, y, w, h)))
    effects = {}

    if node.data and isinstance(node.data[-1], tuple) and node.data[-1][:1] == ("effects",):
        from dataclasses import replace

        effects.update(node.data[-1][1])
        node = replace(node, data=node.data[:-1])

    if node.kind == "group":
        obj = shapes.add_group_shape()

        children = obj.shapes

        if all(c.kind != "group" for c in node.data):
            children.turbo_add_enabled = True

        recalc = children._recalculate_extents
        children._recalculate_extents = lambda: None
        try:
            for child in node.data:
                draw(children, child, x, y)
        finally:
            del children._recalculate_extents
        recalc()
    elif node.kind == "text":
        lines, size, font, align = node.data
        obj = shapes.add_textbox(*box)
        frame = obj.text_frame
        frame.vertical_anchor = MSO_ANCHOR.TOP
        frame.auto_size = MSO_AUTO_SIZE.NONE
        frame.word_wrap = False
        frame.margin_left = frame.margin_top = frame.margin_right = frame.margin_bottom = 0
        for i, line in enumerate(lines):
            p = frame.add_paragraph() if i else frame.paragraphs[0]
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
            p.space_before = p.space_after = Pt(0)
            p.line_spacing = 1.0
            p.font.size = Pt(round(0.75 * size, 2))
            for part in line:
                r = p.add_run()
                r.text = part.text
                r.font.name = font
                r.font.size = p.font.size
                r.font.bold, r.font.italic = part.bold, part.italic
                paint(r.font.fill, part.color)
    elif node.kind == "image":
        file, ratio, *region = node.data
        obj = shapes.add_picture(file, *box)

        if region:
            obj.crop_left, obj.crop_top, obj.crop_right, obj.crop_bottom = region[0]
        elif ratio > w / h:
            obj.crop_left = obj.crop_right = (1 - w / h / ratio) / 2
        else:
            obj.crop_top = obj.crop_bottom = (1 - ratio * h / w) / 2
    else:
        if node.kind == "line":
            left, up, stroke, weight = node.data
            ends = (x + w * left, y + h * up, x + w * (not left), y + h * (not up))
            obj = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *map(px, ends))
        else:
            if node.kind == "path":
                points, closed, fill, stroke, weight = node.data
                pts = [(px(a), px(b)) for a, b in points]

                ident = shapes._next_shape_id
                element = CT_Shape.new_freeform_sp(ident, f"Freeform {ident - 1}", *box)
                shapes._spTree.insert_element_before(element, "p:extLst")
                outline = element.add_path(w=box[2], h=box[3])
                outline.add_moveTo(*pts[0])
                for point in pts[1:]:
                    outline.add_lnTo(*point)

                if closed:
                    outline.add_close()

                obj = shapes._shape_factory(element)
            else:
                fill, stroke, weight = node.data
                kind = {"circle": MSO_SHAPE.OVAL, "rect": MSO_SHAPE.RECTANGLE}[node.kind]
                obj = shapes.add_shape(kind, *box)

            paint(obj.fill, fill)

        style = obj._element.find(qn("p:style"))

        if style is not None:
            obj._element.remove(style)

        paint(obj.line.fill, stroke)

        if stroke is not None:
            obj.line.width = px(weight)

    if "rotation" in effects:
        obj.rotation = effects["rotation"]

    if "opacity" in effects:
        alpha = OxmlElement("a:alphaModFix")
        alpha.set("amt", str(round(effects["opacity"] * 100000)))
        obj._element.xpath(".//a:blip")[0].append(alpha)

    if node.name:
        name = node.name

        if isinstance(name, (tuple, list)):
            name = "".join(str(getattr(part, "text", part)) for part in name)

        obj.name = str(name)


def compile_deck(slides, size):
    deck = Presentation()
    deck.slide_width, deck.slide_height = map(px, size)
    deck.core_properties.author = ""
    for background, items in slides:
        page = deck.slides.add_slide(deck.slide_layouts[6])
        paint(page.background.fill, background)
        for node in items:
            draw(page.shapes, node)

    if not len(deck.slides): raise ValueError

    return deck
