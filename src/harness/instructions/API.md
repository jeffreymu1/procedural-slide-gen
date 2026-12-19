# SDK agent contract

The harness supplies SDK. Author the two modules below. Use ordinary
Python functions, composition, loops and math. Use only supplied asset names
as local filenames. No other file access, network calls or side effects.

## Module boundaries

1. In `visual_components.py`, import the needed primitives from `sdk`.
   Each public function returns one editable node, using `group` or a layout
   helper for multiple objects. This module cannot import the slide module.
2. In `slide_components.py`, import `visual_components` or its functions.
   From `sdk` import only named layout helpers and `slide`, listed under
   Composition below. Use visual functions for all marks, text and images.
   Each public slide function returns exactly one nonempty `slide(...)`.
3. In the same slide module, define `build(data)`. It receives the task data
   and returns a nonempty ordered list of **calls**. Each entry has the form
   `{"slide": "function_name", "args": {"parameter_name": value}}`.
   The harness resolves calls and exports the resulting slides. No drawing,
   dispatch by page number or slide objects in this list.

## Public arguments

The harness discovers top-level functions by name. Use a leading underscore
for private helpers. Public functions other than `build` are available for future
generation. Write a short docstring for each, explaining its purpose, units,
constraints and suitable inputs. Describe what each text argument should say.
The next agent sees this description and signature. For an explanatory visual,
say what a viewer can infer, which arguments control which visible properties,
what stays fixed, and what the function cannot show. For a slide taking a
visual, state what the visual needs to demonstrate. Keep these descriptions
specific enough to choose a function for unfamiliar subject matter.

Use explicit named parameters annotated with `str`, `int`, `float`, `bool`,
or `list[T]` of these, including nested lists. Defaults must be literals of
the declared type. No decorators, positional-only arguments, `*args` or `**kwargs`
on public functions. Use private helpers for internal structures.

A slide function may also declare an argument annotated `"Visual"` (quoted)
or `list["Visual"]`. At call time supply `{"visual": "function_name", "args": {...}}`
in each such slot. Visual arguments require explicit values. Inside the slide
function this value is already a node.
The visual's arguments are data only. A slide may instead call its visual
helpers directly with values derived from its own parameters.

All lengths and font sizes use pixels at 96 dpi. Coordinates start at the
top left, with positive y down. Colors are "#RRGGBB" or three integer channels
from 0 to 255. Use None to remove a fill or stroke.

## Transfer contract

Use plain Unicode text in all public text arguments. Apply emphasis in the
function with run() or named parameters. Never require inline markup, custom
tokens, Markdown or HTML in a string. Do not leak formatting syntax into text.
If a source has mixed typography, keep its style data separate from its words.

Provide a public visual for a replaceable picture or figure, composed with
at least one public slide. It must work from a bare asset filename, without
the reconstruction adapter. Explain the defaults and dimensions in the
docstrings. Keep aspect ratio, credit, optional caption and any callouts
separate. Fit an entire scientific panel including labels and legend. An
original illustration may be cropped for composition. Support a new image
with a different aspect ratio and a sparse page with no commentary. Describe
how to pass the visual through the slide in the public catalog.

For each recurring substantive structure, give the writer a direct call with
semantic arguments. The function owns layout, alignment, labels derived from
data and any comparison controls. Never require the writer to supply both
a value and its formatted equivalent. A later call must work independently
of module state left behind by build(). Keep archival import details private.
Use `credit` or `source` for public attributions.

Use sparse defaults for new calls. Reserve the same geometry for every
step of a reveal. Compute extents, ordering, scales and label anchors from
the complete inputs before hiding anything. Test the final positioned slide,
since centering a partially visible group can move every earlier mark.

Choose interpretable tick steps, consistent units and shared precision from
the data. Prefer direct labels. Suppress redundant summaries by default.
Keep exact values for computation, use precision sufficient to distinguish
meaningful differences and handle zero, ties and missing data explicitly.
Keep necessary qualifications legible. Do not change source values or
wording when reconstructing an existing example.

## Drawing

- `text(value, size=32, *, font="Arial", color="#141414", bold=False, italic=False, width=None, height=None, align="left")`. Natural size by default. Use explicit newlines. A width sets the alignment box without wrapping or shrinking. Align left, center or right. Font measurement is approximate.
- `run(value, *, color=None, bold=None, italic=None)` overrides a style in a list passed to text, e.g. `text(["Total ", run(10, bold=True)])`.
- `rect(width, height, fill="#141414", *, stroke=None, weight=1)`
- `circle(radius, fill="#141414", *, stroke=None, weight=1)`
- `line(x1, y1, x2, y2, color="#141414", weight=2)`
- `path([(x,y), ...], *, fill=None, stroke="#141414", weight=2, closed=False)` makes editable polygons and polylines.
- `image(file, width=None, height=None, *, fit="contain")` keeps the aspect ratio. Cover crops to fill a box with both dimensions specified.

## Composition

Every node exposes `x, y, w, h` and `bounds` (x, y, w, h). Methods return
**new** nodes. Use `.named("role")` for an editable object name,
`.move(dx,dy)` to translate or `.at(x,y,pin="top-left")` to position a pin.
Pins are center, left, right, top, bottom and the four corners such as bottom-right.

- `group(*items)` preserves positions. Later objects are in front.
- `row(*items, gap=0, align="center", span=None)` and `column(*items, ...)` place children from scratch. Align start, center or end across the stack. Pass a total span instead of a gap to distribute the space equally.
- `grid(items, columns, gap=0, pin="center")` takes an iterable and uses equal cells. Gap can be a number or (horizontal, vertical).
- `overlay(*items, pin="center")` aligns pins. Stacks, grids and overlays start at (0,0).
- `anchor(item, reference, side="bottom", gap=0, align="center")` returns just the repositioned item, outside the reference on the specified side.
- `slide(*items, background="#FFFFFF")` accepts positioned nodes in drawing order.

For filled shapes, a color may also be "#RRGGBBAA", with AA the hexadecimal
opacity from 00 to FF. Use it only when overlap carries information. Keep
the underlying marks independently editable. Inspect the exported overlap.

For native transformations in visual_components.py only, use
`from sdk.transforms import rotated, detail`. Call `rotated(node, degrees)`
once on a text, image, path, circle or rectangle. It rotates clockwise about
the center. The object's layout box stays unrotated. Use
`detail(file, [left, top, right, bottom], width=None, height=None)` to fit a
rectangular region of an original picture by cropping the editable picture
in PowerPoint. Edges are fractions of original width and height between 0
and 1. Preserve aspect ratio, provenance and essential source context.

`from sdk.transforms import translucent` also makes
`translucent(picture, opacity)` available for a single image or detail.
0 is invisible and 1 is opaque. The full source stays embedded, so a
crop is not a redaction. Use only images already safe to include in full.
