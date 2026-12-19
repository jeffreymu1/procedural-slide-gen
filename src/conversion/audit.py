import argparse
import csv
import posixpath
import re
import unicodedata
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

import numpy as np
import pypdfium2 as pdfium
import pypdfium2.raw as pdf
from clip import clip_bounds, intersection
from links import annotations
from lxml import etree as xml
from PIL import Image, ImageChops
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "1377"
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
RGB = re.compile(r"rgb\(\s*(\d+),\s*(\d+),\s*(\d+)\)", re.I)


def require(ok):
    if not ok: raise ValueError


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)

        return h.hexdigest()


def normalize(text):
    text = unicodedata.normalize("NFKC", text.replace("\x02", "-"))

    return "".join(c for c in text if not c.isspace() and c != "\u00ad")


def editable_source(page, textpage, text_pictures):
    parts = []
    seen = set()
    emoji = 0
    size = page.get_size()
    for index, obj in enumerate(page.get_objects(max_depth=1, textpage=textpage), 1):
        if obj.type != pdf.FPDF_PAGEOBJ_TEXT:
            continue

        if not intersection(obj.get_bounds(), clip_bounds(obj, *size)):
            continue

        if index in text_pictures:
            seen.add(index)
            continue

        if obj.get_font().get_base_name().split("+")[-1].startswith("AppleColorEmoji"):
            emoji += len(normalize(obj.extract()))
            continue

        parts.append(obj.extract())
    require(seen == text_pictures)

    return normalize("".join(parts)), emoji


def inspect_package(z):
    names = set(z.namelist())
    require(len(names) == len(z.namelist()) and z.testzip() is None)
    for name in names:
        if name.endswith(".xml"):
            xml.fromstring(z.read(name))
        elif name.endswith(".rels"):
            ids = set()
            for link in xml.fromstring(z.read(name)):
                key = link.get("Id")
                require(key and key not in ids)
                ids.add(key)

                if link.get("TargetMode") == "External":
                    require(link.get("Type").endswith("/hyperlink"))
                    continue

                base = posixpath.dirname(posixpath.dirname(name))
                dest = unquote(link.get("Target")).split("#")[0]
                part = posixpath.normpath(posixpath.join(base, dest)).lstrip("/")
                require(part in names)


def compare_pngs(ref, out):
    with Image.open(ref) as a, Image.open(out) as b:
        require(a.size == b.size)
        a, b = a.convert("RGB"), b.convert("RGB")
    hist = np.asarray(ImageChops.difference(a, b).histogram()).reshape(3, 256)
    error = float((hist @ np.arange(256)).sum() / hist.sum())
    size = (a.width // 16, a.height // 16)
    left, right = [np.array(im.resize(size, Image.Resampling.BOX), dtype=np.float32) for im in (a, b)]
    diff = np.abs(left - right)

    return {
        "rgb_mae": round(error, 4),
        "block_mae": round(float(diff.mean()), 4),
        "large_block_differences": int((diff.mean(2) > 64).sum()),
    }


def check_rgb(squares, labels, key, page, rendered):
    require(len(squares) == len(labels))
    height = page.get_height()
    with closing(page.render(scale=1)) as bitmap:
        source = bitmap.to_pil()
        for (x, y, value), (_, digits) in zip(sorted(squares), sorted(labels)):
            rgb = tuple(map(int, digits))
            require(bytes(rgb).hex() == value.lower())
            require(0 <= y < height and source.getpixel((x, y))[:3] == rgb)

            if rendered:
                with Image.open(rendered) as im:
                    require(im.getpixel((x, y))[:3] == rgb)


def inspect_page(z, slide, page, key, number, renders):
    location = f"{key} p{number}"
    tree = xml.fromstring(z.read(str(slide.part.partname).lstrip("/")))
    ids = tree.xpath(".//p:cNvPr/@id", namespaces=NS)
    require(len(ids) == len(set(ids)))
    links = {r.target_ref for r in slide.part.rels.values() if r.is_external}
    require(links == {url for url, _ in annotations(page.pdf, page)})
    text, labels, squares = [], [], []
    pictures = vectors = outside = 0
    text_pictures = set()
    vector_pictures = 0
    width, height = page.get_size()
    for shape in slide.shapes:
        require(shape.name)
        x, y, w, h = (v / 9525 for v in (shape.left, shape.top, shape.width, shape.height))

        if x >= width or y >= height or x + w < 0 or y + h < 0:
            outside += 1

        if shape.has_text_frame and shape.text:
            text.append(shape.text)
            found = RGB.fullmatch(shape.text.strip())

            if found:
                labels.append((x, found.groups()))
        elif shape._element.tag == xml.QName(NS["p"], "pic"):
            pictures += 1

            if shape.name.startswith("Text "):
                text_pictures.add(int(shape.name.removeprefix("Text ")))

            vector_pictures += shape.name.startswith("Vector ")
        else:
            vectors += 1

            if w > 1 and abs(w - h) < 1:
                fill = shape._element.find("p:spPr/a:solidFill/a:srgbClr", NS)

                if fill is not None:
                    squares.append((round(x + w / 2), round(y + h / 2), fill.get("val")))
    require(text or pictures or vectors)
    with closing(page.get_textpage()) as tp:
        expected = Counter(normalize(tp.get_text_bounded()))
        source_text, emoji = editable_source(page, tp, text_pictures)
    actual_text = normalize("".join(text))
    require(source_text == actual_text)
    got = Counter(actual_text)
    file = Path(key) / f"p-{number:02d}.png"
    rendered = renders / "render" / file if renders else None

    if labels:
        check_rgb(squares, labels, location, page, rendered)

    item = dict(
        deck=key,
        page=number,
        text_boxes=len(text),
        vectors=vectors,
        pictures=pictures,
        text_pictures=len(text_pictures),
        vector_pictures=vector_pictures,
        emoji_chars=emoji,
        editable_text_match=source_text == actual_text,
        hyperlinks=len(links),
        rgb_pairs=len(labels),
        pdf_chars=expected.total(),
        pptx_chars=got.total(),
        absent_chars=(expected - got).total(),
        additional_chars=(got - expected).total(),
        fully_outside=outside,
    )

    if renders:
        item.update(compare_pngs(renders / "ref" / file, rendered))

    return item


def inspect_deck(row, renders=None, pptx_dir=DATA / "reconstruction"):
    key = Path(row["file"]).relative_to("original").with_suffix("").as_posix()
    src, pptx = DATA / row["file"], pptx_dir / (key + ".pptx")
    require(digest(src) == row["sha256"])
    signature = digest(pptx)

    if renders:
        stamp = renders / "render" / key / "digest"

        if stamp.exists():
            require(stamp.read_text().strip() == signature)

    out = []
    with ZipFile(pptx) as z, pdfium.PdfDocument(src) as pdf:
        inspect_package(z)
        deck = Presentation(pptx)
        require(len(pdf) == len(deck.slides) == int(row["pages"]))
        for i, slide in enumerate(deck.slides):
            page = pdf[i]
            try:
                dims = tuple(round(v * 9525) for v in page.get_size())
                require(dims == (deck.slide_width, deck.slide_height))
                out.append(inspect_page(z, slide, page, key, i + 1, renders))
            finally:
                page.close()
    target = pptx.relative_to(DATA) if pptx.is_relative_to(DATA) else pptx
    summary = dict(deck=key, source=row["file"], pptx=target.as_posix(), pages=len(out), pdf_sha256=row["sha256"], pptx_sha256=signature)

    return summary, out


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".tmp").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    path.with_suffix(".tmp").replace(path)


def main():
    parser = argparse.ArgumentParser(description="Validate reconstructed PowerPoints.")
    parser.add_argument("--pptx-dir", type=Path, default=DATA / "reconstruction", help="Directory containing the semester folders to audit")
    parser.add_argument("--renders", type=Path, help="Optional root of ref/ and render/ directories")
    parser.add_argument("--report", type=Path, help="Write decks.csv and slides.csv here")
    args = parser.parse_args()
    with (DATA / "original/metadata/decks.csv").open(encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    results, slides = [], []
    for entry in manifest:
        summary, checks = inspect_deck(entry, args.renders, args.pptx_dir.resolve())
        results.append(summary)
        slides.extend(checks)
        print(summary["deck"], len(checks), flush=True)

    if args.report:
        write_csv(args.report / "decks.csv", results)
        write_csv(args.report / "slides.csv", slides)

    print(f"Checked {len(results)} presentations and {len(slides)} slides.")


if __name__ == "__main__":
    main()
