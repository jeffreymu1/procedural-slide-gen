import argparse
import csv
import hashlib
import os
import shutil
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from pptx import Presentation
from pptx.oxml.ns import qn

DATA = Path(__file__).resolve().parents[2] / "data"
CATEGORIES = ("corporate-keynotes", "analytical-reports")
FIELDS = ("category", "file", "page", "text_boxes", "pictures", "shapes", "charts", "tables", "groups", "hidden", "external_media")


def inventory(root):
    paths = set()
    for path in root.rglob("*"):
        if path.is_symlink(): raise ValueError

        if path.name.startswith("~$") or path.suffix.lower() != ".pptx":
            continue

        if not path.is_file(): raise ValueError

        paths.add(path.relative_to(root))

    return paths


def count_objects(shapes, counts):
    for shape in shapes:
        tag = shape._element.tag

        if tag == qn("p:grpSp"):
            counts["groups"] += 1
            count_objects(shape.shapes, counts)
        elif tag == qn("p:pic"):
            counts["pictures"] += 1
        elif shape.has_chart:
            counts["charts"] += 1
        elif shape.has_table:
            counts["tables"] += 1
        elif shape.has_text_frame and shape.text.strip():
            counts["text_boxes"] += 1
        else:
            counts["shapes"] += 1


def inspect(path):
    with ZipFile(path) as archive:
        names = archive.namelist()

        if len(names) != len(set(names)) or archive.testzip() is not None: raise ValueError

        types = archive.read("[Content_Types].xml").lower()

        if (any(k in types for k in (b"macroenabled", b"vbaproject", b"activex")) or any( "vbaproject" in n.lower() or "/activex/" in n.lower() for n in names )): raise ValueError
    slides = Presentation(path).slides

    if not len(slides): raise ValueError

    rows = []
    for page, slide in enumerate(slides, 1):
        counts = Counter()
        count_objects(slide.shapes, counts)
        counts["hidden"] = int(slide._element.get("show", "1") in {"0", "false", "off"})
        counts["external_media"] = sum(
            rel.is_external and rel.reltype.rsplit("/", 1)[-1] in {"image", "video", "audio", "media"} for rel in slide.part.rels.values()
        )
        rows.append((page, *(counts[field] for field in FIELDS[3:])))

    return rows


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def mirror(source, target, check, record):
    signature = digest(source)

    if signature.hex() != record["sha256"] or source.stat().st_size != int(record["bytes"]): raise ValueError

    if not target.exists():
        if check:
            raise FileNotFoundError

        target.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
            with source.open("rb") as stream:
                shutil.copyfileobj(stream, tmp)
            tmp.flush()

            if digest(Path(tmp.name)) != signature: raise ValueError

            rows = inspect(Path(tmp.name))

            if len(rows) != int(record["slides"]): raise ValueError

            os.link(tmp.name, target)
    else:
        if source.samefile(target) or digest(target) != signature: raise ValueError

        rows = inspect(target)

        if len(rows) != int(record["slides"]): raise ValueError

    return rows


def process(category, check):
    base = DATA / category
    src, dst = base / "original", base / "reconstruction"
    for path in (DATA, base, src, dst):
        if path.is_symlink(): raise ValueError
    originals = inventory(src)

    if not originals: raise ValueError

    with (src / "metadata" / "decks.csv").open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    index = {record["file"]: record for record in records}

    if len({record["sha256"] for record in records}) != len(records) or len(index) != len(records): raise ValueError

    difference = set(index) ^ {p.as_posix() for p in originals}

    if difference: raise ValueError

    extras = inventory(dst) - originals

    if extras: raise ValueError

    rows = []
    for rel in sorted(originals):
        try:
            slides = mirror(src / rel, dst / rel, check, index[rel.as_posix()])
        except Exception as exc:
            raise ValueError from exc
        rows.extend((category, rel.as_posix(), *slide) for slide in slides)
    print(f"{category}: {len(originals)} presentations, {len(rows)} slides")

    return rows


def report(path, rows, check):
    if path.suffix.lower() != ".csv" or path.is_symlink(): raise ValueError

    if check:
        with path.open(encoding="utf-8", newline="") as stream:
            if list(csv.reader(stream)) != [list(map(str, row)) for row in [FIELDS, *rows]]: raise ValueError

        return

    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent, delete=False) as tmp:
        try:
            csv.writer(tmp).writerows([FIELDS, *rows])
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Check or copy native PowerPoint collections.")
    parser.add_argument("--category", choices=CATEGORIES, help="Default is both categories")
    parser.add_argument("--check", action="store_true", help="Verify existing files without writing")
    parser.add_argument("--report", type=Path, help="Write a slide CSV, or verify it under --check")
    args = parser.parse_args()
    categories = [args.category] if args.category else CATEGORIES
    rows = [row for category in categories for row in process(category, args.check)]

    if args.report:
        report(args.report, rows, args.check)


if __name__ == "__main__":
    main()
