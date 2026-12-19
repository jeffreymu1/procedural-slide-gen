import argparse
import csv
import hashlib
import json
import math
import os
import shutil
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdf
from clip import clip_box, intersection
from PIL import Image
from text import extract_text
from vectors import frame, vector

DATA = Path(__file__).resolve().parents[2] / "data" / "1377"
KIND = {1: "text", 2: "vector", 3: "image", 4: "shading", 5: "form"}


def image_inventory(source):
    rows = defaultdict(list)
    masks = set()
    with (DATA / "original/metadata" / "assets.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["term"] != source.parent.name or row["deck"] != source.stem:
                continue

            if row["kind"] == "image":
                rows[int(row["page"])].append(row)
            elif row["mask_for"]:
                masks.add(row["mask_for"])

    return rows, masks


def original_image(obj, row, masks, clip, rectangular, height, directory):
    matrix = obj.get_matrix()
    bounds = obj.get_bounds()

    if (
        not rectangular
        or matrix.a <= 0
        or matrix.d <= 0
        or matrix.b
        or matrix.c
        or intersection(clip, bounds) != bounds
        or row["file"] in masks
        or pdf.FPDFPageObj_HasTransparency(obj)
    ):
        return None

    source = DATA / row["file"]

    if not source.exists():
        return None

    with Image.open(source) as image:
        if image.mode not in ("RGB", "L") or image.size != obj.get_px_size():
            return None
    target = directory / (row["sha256"] + source.suffix.lower())

    if not target.exists():
        if hashlib.sha256(source.read_bytes()).hexdigest() != row["sha256"]: raise ValueError

        shutil.copyfile(source, target)

    l, b, r, t = bounds

    return dict(type="image", src=target.name, sourceKind="image", **frame((l, height - t, r, height - b)))


def isolate(page, obj, bounds, directory):
    width, height = page.get_size()
    scale = 2

    if obj.type == pdf.FPDF_PAGEOBJ_IMAGE:
        matrix = obj.get_matrix()

        if max(obj.get_px_size()) <= 1.15 * max(abs(matrix.a), abs(matrix.d)):
            scale = 1
        else:
            scale = 1.5
    elif obj.type == pdf.FPDF_PAGEOBJ_TEXT:
        scale = 3

    left, bottom, right, top = bounds

    cut = [max(0, math.floor(scale * v) - 1) for v in (left, bottom, width - right, height - top)]

    if not pdf.FPDFPageObj_SetIsActive(obj, 1): raise ValueError

    try:
        bitmap = page.render(
            scale=scale,
            crop=tuple(v / scale for v in cut),
            fill_color=(0, 0, 0, 0),
            draw_annots=False,
            may_draw_forms=False,
            rev_byteorder=True,
        )
        try:
            im = bitmap.to_pil()

            box = im.getbbox()

            if box is None:
                return None

            visible = im.crop(box)
        finally:
            bitmap.close()
    finally:
        if not pdf.FPDFPageObj_SetIsActive(obj, 0): raise ValueError

    if visible.getextrema()[3][0] == 255:
        visible = visible.convert("RGB")

    key = hashlib.sha256(str(visible.size).encode() + visible.tobytes()).hexdigest()
    target = directory / f"{key}.png"

    if not target.exists():
        visible.save(target, compress_level=3)

    return dict(
        type="image",
        src=target.name,
        sourceKind=KIND[obj.type],
        x=(cut[0] + box[0]) / scale,
        y=(cut[3] + box[1]) / scale,
        w=visible.width / scale,
        h=visible.height / scale,
    )


def read_slide(page, number, rows, masks, directory):
    width, height = page.get_size()
    textpage = page.get_textpage()
    try:
        objects = list(page.get_objects(max_depth=1, textpage=textpage))
        replacements = extract_text(page, objects, textpage)
        image_indices = [i for i, obj in enumerate(objects) if obj.type == 3]
        image_rows = dict(zip(image_indices, rows, strict=True))
        result = []
        omitted = Counter()
        for obj in objects:
            if not pdf.FPDFPageObj_SetIsActive(obj, 0): raise ValueError
        for index, obj in enumerate(objects):
            if index in replacements:
                for item in replacements[index]:
                    item.setdefault("pdfIndex", index)
                    result.append(item)
                continue

            clip, rectangular = clip_box(obj, width, height)
            bounds = intersection(obj.get_bounds(), clip)

            if not bounds:
                omitted["outsideClip"] += 1
                continue

            item = None

            if obj.type == pdf.FPDF_PAGEOBJ_PATH:
                item = vector(obj, height, clip, rectangular)
            elif obj.type == pdf.FPDF_PAGEOBJ_IMAGE:
                row = image_rows[index]

                if obj.get_px_size() != (int(row["width"]), int(row["height"])): raise ValueError

                item = original_image(obj, row, masks, clip, rectangular, height, directory)

            if item is None:
                item = isolate(page, obj, bounds, directory)

            if not item:
                omitted["noVisibleInk"] += 1
                continue

            item["pdfIndex"] = index
            role = item.get("sourceKind", item["type"])
            item["name"] = f"{role.capitalize()} {index + 1}"
            result.append(item)

        return dict(page=number, objects=result, sourceObjects=dict(Counter(KIND[o.type] for o in objects)), omitted=dict(omitted))
    finally:
        textpage.close()


def extract(source, destination):
    source = Path(source)
    directory = destination / source.parent.name / source.stem
    directory.mkdir(parents=True, exist_ok=True)
    images, masks = image_inventory(source)
    slides = []
    with pdfium.PdfDocument(source) as doc:
        size = doc.get_page_size(0)
        for i in range(len(doc)):
            page = doc[i]
            try:
                if page.get_size() != size or page.get_rotation(): raise ValueError

                slides.append(read_slide(page, i + 1, images[i + 1], masks, directory))
            except Exception as exc:
                raise RuntimeError from exc
            finally:
                page.close()
    scene = dict(width=size[0], height=size[1], slides=slides, source=source.relative_to(DATA).as_posix())
    draft = directory / f"scene-{os.getpid()}.tmp"
    draft.write_text(json.dumps(scene, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    draft.replace(directory / "scene.json")
    kinds = Counter(item["type"] for slide in slides for item in slide["objects"])
    print(source.parent.name, source.stem, len(slides), "pages", dict(kinds), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Extract slide scenes from lecture PDFs.")
    parser.add_argument("destination", type=Path)
    parser.add_argument("sources", nargs="*", type=Path, help="Optional subset of archived PDFs")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--resume", action="store_true", help="Skip scenes already staged")
    args = parser.parse_args()
    sources = [f.resolve() for f in args.sources] or sorted((DATA / "original").glob("*/*.pdf"))

    if args.resume:
        sources = [s for s in sources if not (args.destination / s.parent.name / s.stem / "scene.json").exists()]

    if len(sources) == 1 or args.jobs == 1:
        for source in sources:
            extract(source, args.destination)
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(extract, sources, [args.destination] * len(sources)))


if __name__ == "__main__":
    main()
