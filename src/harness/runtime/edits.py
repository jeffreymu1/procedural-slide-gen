import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageChops


def _read(folder):
    calls = json.loads((folder / "parameters.json").read_text())["pages"]

    if not isinstance(calls, list) or not calls: raise ValueError

    return calls


def _difference(first, second):
    with Image.open(first) as a, Image.open(second) as b:
        if a.size != b.size: raise ValueError

        def opaque(image):
            return Image.alpha_composite(Image.new("RGBA", image.size, "white"), image.convert("RGBA")).convert("RGB")

        return ImageChops.difference(opaque(a), opaque(b)).getbbox()


def inspect_edit(original, candidate, instruction, *, scope=None):
    original, candidate = Path(original), Path(candidate)

    if not isinstance(instruction, str) or not instruction.strip(): raise ValueError

    before, after = _read(original), _read(candidate)

    if len(before) != len(after): raise ValueError

    numbers = set(range(1, len(before) + 1))
    required = numbers if scope is None else set(scope)

    if not required or not required <= numbers or any(type(i) is not int for i in required): raise ValueError

    key = sha256(json.dumps([instruction, sorted(required)]).encode())
    for folder in (original, candidate):
        for file in ["parameters.json", "deck.pptx", *(f"{i}.png" for i in sorted(numbers))]:
            key.update(sha256((folder / file).read_bytes()).digest())

    rows = []
    for i in sorted(numbers):
        bounds = _difference(original / f"{i}.png", candidate / f"{i}.png")
        changed = before[i - 1] != after[i - 1]
        outside_scope = i not in required and (changed or bounds is not None)
        rows.append(dict(page=i, required=i in required, call_changed=changed, bounds=bounds, outside_scope=outside_scope))

    return dict(
        instruction=instruction,
        fingerprint=key.hexdigest(),
        pages=rows,
        status="blocked" if any(r["outside_scope"] for r in rows) else "unreviewed",
    )


def adjudicate(report, review):
    if review.get("fingerprint") != report["fingerprint"]: raise ValueError

    required = [p["page"] for p in report["pages"] if p["required"]]
    decisions = review.get("pages")

    if not isinstance(decisions, list) or len(decisions) != len(required): raise ValueError

    for i, row in zip(required, decisions, strict=True):
        if not isinstance(row, dict): raise ValueError

        if type(row.get("page")) is not int or row["page"] != i: raise ValueError

        if type(row.get("satisfied")) is not bool: raise ValueError

        if not isinstance(row.get("evidence"), str) or not row["evidence"].strip(): raise ValueError

        if any(k in row for k in ("original_clear", "edited_clear", "clarity")):
            if type(row.get("original_clear")) is not bool or type(row.get("edited_clear")) is not bool: raise ValueError

            if not isinstance(row.get("clarity"), str) or not row["clarity"].strip(): raise ValueError

    if type(review.get("sequence_satisfied")) is not bool or not isinstance(review.get("rationale"), str) or not review["rationale"].strip(): raise ValueError

    passed = (
        report["status"] == "unreviewed"
        and all(d["satisfied"] and d.get("edited_clear", True) for d in decisions)
        and review["sequence_satisfied"]
    )

    return dict(status="accepted" if passed else "rejected", comparison=report, review=review)
