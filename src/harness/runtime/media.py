import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

HERE = Path(__file__).resolve().parent


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def _pdf(file, pages, dest, width):
    with pdfium.PdfDocument(file) as pdf:
        for i, num in enumerate(pages, 1):
            page = pdf[num - 1]
            try:
                bitmap = page.render(scale=width / page.get_width())
                bitmap.to_pil().convert("RGB").save(dest / f"{i}.png")
                bitmap.close()
            finally:
                page.close()


def render(file, pages, dest, renderer, width):
    dest.mkdir(parents=True, exist_ok=True)

    if not pages or any(type(p) is not int or p < 1 for p in pages): raise ValueError

    suffix = file.suffix.lower()

    if suffix == ".pdf":
        _pdf(file, pages, dest, width)
    elif suffix == ".pptx":
        if renderer == "node":
            args = [os.environ.get("SLIDE_NODE", "node"), str(HERE / "render.mjs"), str(file), str(dest), *map(str, pages)]
            result = subprocess.run(args, capture_output=True, text=True, timeout=180)

            if result.returncode:
                raise RuntimeError
        elif renderer == "office":
            with tempfile.TemporaryDirectory() as tmp:
                profile = (Path(tmp) / "profile").as_uri()
                binary = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
                subprocess.run(
                    [binary, f"-env:UserInstallation={profile}", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(file)],
                    check=True,
                    timeout=180,
                    capture_output=True,
                )
                _pdf(Path(tmp) / (file.stem + ".pdf"), pages, dest, width)
        else:
            raise ValueError
    elif suffix in (".png", ".jpg", ".jpeg") and pages == [1]:
        with Image.open(file) as im:
            im.convert("RGB").save(dest / "1.png")
    else:
        raise ValueError

    paths = [dest / f"{i}.png" for i in range(1, len(pages) + 1)]
    for path in paths:
        with Image.open(path) as im:
            im.verify()

    return paths


def _shape(obj):
    info = {
        "name": obj.name,
        "kind": str(obj.shape_type),
        "box": [v / 9525 if v is not None else None for v in (obj.left, obj.top, obj.width, obj.height)],
    }

    if obj.shape_type == MSO_SHAPE_TYPE.GROUP:
        info["children"] = [_shape(s) for s in obj.shapes]

    if obj.has_text_frame and obj.text:
        info["text"] = obj.text

    if obj.has_table:
        info["rows"] = [[c.text for c in row.cells] for row in obj.table.rows]

    info["style"] = [
        dict(element.attrib, tag=element.tag.split("}")[-1])
        for element in obj.element.iter()
        if isinstance(element.tag, str) and element.tag.split("}")[-1] in ("srgbClr", "schemeClr", "rPr", "latin", "prstGeom", "alpha")
    ]

    return info


def native_input(file, pages, dest):
    if file.suffix.lower() != ".pptx": raise ValueError

    deck = Presentation(file)
    ids = deck.slides._sldIdLst
    original = list(ids)

    if not pages or len(set(pages)) != len(pages) or any(type(p) is not int or not 1 <= p <= len(original) for p in pages): raise ValueError

    for i, elem in enumerate(original, 1):
        ids.remove(elem)

        if i not in pages:
            deck.part.drop_rel(elem.rId)
    for p in pages:
        ids.append(original[p - 1])
    dest.mkdir(parents=True, exist_ok=True)
    deck.save(dest / "reference.pptx")

    deck = Presentation(dest / "reference.pptx")
    inventory = {
        "size": [deck.slide_width / 9525, deck.slide_height / 9525],
        "slides": [[_shape(s) for s in page.shapes] for page in deck.slides],
    }
    dump(dest / "objects.json", inventory)

    return [dest / "reference.pptx", dest / "objects.json"]


def check_deck(file, size, count):
    deck = Presentation(file)
    w, h = deck.slide_width, deck.slide_height

    if not len(deck.slides): raise ValueError

    if count is not None and len(deck.slides) != count: raise ValueError

    if (w, h) != tuple(round(n * 9525) for n in size): raise ValueError

    if any(page._element.get("show") in ("0", "false") for page in deck.slides): raise ValueError

    return len(deck.slides)

