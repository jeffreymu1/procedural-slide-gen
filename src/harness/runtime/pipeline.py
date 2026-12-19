import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .agents import call, code_request, parameter_request, review_request
from .assets import stage_asset
from .components import FILES
from .execution import PROJECT_ROOT, execute, freeze, load_frozen
from .media import check_deck, dump, native_input, render

CONDITIONS = ("text", "visual", "native", "dsl", "loop")


def _named(prefix, files):
    return {f"{prefix}-{i:02}.png": file for i, file in enumerate(files, 1)}


def _merge(*mappings):
    result = {}
    for mapping in mappings:
        if result.keys() & mapping.keys(): raise ValueError

        result.update(mapping)

    return result


def _collection(task, base):
    if "collection" not in task:
        return {}

    folder = base / task["collection"]
    paths = sorted(
        p
        for p in folder.rglob("*")
        if p.suffix.lower() in (".pdf", ".pptx") and p.is_file() and not p.is_symlink()
    )

    if not paths: raise ValueError

    return {f"example-{i:03d}-{p.stem}{p.suffix.lower()}": p for i, p in enumerate(paths, 1)}


def _prepare(task, base, tmp, contexts, review, renderer, image_provider=None):

    def pages(key):
        spec = task[key]

        return render(base / spec["file"], spec["pages"], tmp / key, renderer, task["size"][0])

    if "asset_folder" in task and contexts != {"text"}:
        folder = base / task["asset_folder"]

        if folder.is_symlink() or not folder.is_dir(): raise ValueError

        files = [
            p
            for p in sorted(folder.iterdir())
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
        ]

        if not files: raise ValueError

        assets = task.setdefault("assets", {})
        for file in files:
            if file.name in assets: raise ValueError

            assets[file.name] = str(file)

    assets = {}

    if contexts != {"text"}:
        for name, value in task.get("assets", {}).items():
            if Path(name).name != name or Path(name).suffix.lower() not in (".png", ".jpg", ".jpeg"): raise ValueError

            assets[name] = stage_asset(base, value, tmp / name, image_provider)

    inputs = {"text": {}, "assets": {}}

    if "visual" in contexts:
        if not task.get("visual"): raise ValueError

        inputs["visual"] = _named("visual", pages("visual"))

    if "native" in contexts:
        if not task.get("native"): raise ValueError

        spec = task["native"]
        files = native_input(base / spec["file"], spec["pages"], tmp / "native")
        inputs["native"] = {p.name: p for p in files}

    targets = {}

    if review and task.get("target"):
        if len(task["target"]["pages"]) != task["count"]: raise ValueError

        images = inputs["visual"].values() if "visual" in contexts and task["target"] == task["visual"] else pages("target")
        targets = _named("target", images)

    return inputs, assets, targets


def _generate(task, folder, *, coder, reviewer, dsl, references, assets, targets, iterations, renderer, image):
    previous = feedback = None
    draft = {}
    for completed in range(iterations + 1):
        final = completed == iterations
        dest = folder / ("final" if final else f"pass-{completed + 1:02d}")
        dest.mkdir(parents=True)
        files = _merge(assets, references, draft)
        request = code_request(task, dsl, files, previous, feedback)
        answer = call(coder, request, files)

        if dsl:
            previous = {name: answer[name] for name in FILES}
            for name, file in FILES.items():
                (dest / file).write_text(previous[name], encoding="utf8")
        else:
            previous = answer["source"]
            (dest / "program.py").write_text(previous)

        if answer.get("notes"):
            dump(dest / "notes.json", answer["notes"])

        execute(previous, dest, task, assets, dsl, image=image)
        deck = dest / "deck.pptx"
        count = check_deck(deck, task["size"], task["count"])

        task = {**task, "count": count}
        pages = list(range(1, count + 1))
        previews = render(deck, pages, dest, renderer, task["size"][0])

        if final:
            if dsl:
                freeze(dest, task["size"])

            return

        examples = references if task.get("visual") != task.get("target") else {}
        visuals = {k: v for k, v in examples.items() if k.startswith("visual-")}
        views = _merge(assets, visuals, targets, _named("candidate", previews))
        review = call(reviewer, review_request(task, views), views)
        feedback = review["pages"]
        dump(dest / "review.json", feedback)
        draft = _named("draft", previews)


def _transfer(task, folder, frozen, sources, generator, references, assets, renderer, image, reviewer=None, iterations=0):
    draft = {}
    feedback = previous = None
    for index in range(iterations + 1):
        files = _merge(assets, references, draft)
        req = parameter_request(task, files, sources)

        if previous is not None:
            req.update(previous_pages=previous, feedback=feedback)

        answer = call(generator, req, files)

        if load_frozen(frozen) != (sources, task["size"]): raise ValueError

        final = index == iterations
        dest = folder if final else folder / f"pass-{index + 1:02d}"
        dest.mkdir(parents=True, exist_ok=final and index > 0)
        dump(dest / "parameters.json", answer)
        execute(sources, dest, task, assets, True, image=image, pages=answer["pages"])
        deck = dest / "deck.pptx"
        count = check_deck(deck, task["size"], len(answer["pages"]))
        previews = render(deck, list(range(1, count + 1)), dest, renderer, task["size"][0])

        if final:
            return

        task = {**task, "count": count}
        views = _merge(assets, _named("candidate", previews))
        review = call(reviewer, review_request(task, views), views)
        feedback = review["pages"]
        dump(dest / "review.json", feedback)
        previous = answer["pages"]
        draft = _named("draft", previews)


def run_case(
    case,
    out,
    *,
    coder,
    reviewer=None,
    conditions=None,
    passes=None,
    dsl_context=None,
    renderer="node",
    image="slide-worker",
    frozen=None,
    image_provider=None,
):
    case, out = Path(case).resolve(), Path(out).resolve()
    task = json.loads(case.read_text())
    task.setdefault("data", {})

    if frozen is not None:
        if conditions is not None or dsl_context is not None: raise ValueError

        if passes is None:
            passes = 1 if reviewer is not None else 0

        if out.is_relative_to(Path(frozen).resolve()): raise ValueError

        sources, size = load_frozen(frozen)

        if task.setdefault("size", size) != size: raise ValueError

        task.pop("target", None)

    if passes is None:
        passes = 1 if reviewer is not None or (conditions is not None and "loop" in conditions) else 0

    conditions = ("loop",) if conditions is None else conditions
    task.setdefault("size", [1280, 720])
    task.setdefault("count", len(task["target"]["pages"]) if task.get("target") else None)

    if not isinstance(task.get("brief"), str) or not task["brief"].strip(): raise ValueError

    if task["count"] is not None and (type(task["count"]) is not int or task["count"] < 1): raise ValueError

    if len(task["size"]) != 2 or any(type(v) is not int or v < 1 for v in task["size"]): raise ValueError

    if not conditions or set(conditions) - set(CONDITIONS) or dsl_context not in ("text", "visual", "native", "assets", None): raise ValueError

    if type(passes) is not int or passes < 0: raise ValueError

    reserved = [PROJECT_ROOT / name for name in ("data", "results", "src")]

    if any(out.is_relative_to(folder) for folder in reserved): raise ValueError

    if out.exists():
        raise FileExistsError

    reviewing = "loop" in conditions and passes > 0

    if reviewing and (reviewer is None or reviewer == coder): raise ValueError

    if dsl_context is None:
        available = [k for k in ("visual", "native") if task.get(k)]

        if len(available) > 1 and any(c in ("dsl", "loop") for c in conditions): raise ValueError

        dsl_context = available[0] if len(available) == 1 else "assets"

    contexts = {name: dsl_context if name in ("dsl", "loop") else name for name in conditions}
    with TemporaryDirectory() as tmp:
        inputs, assets, targets = _prepare(task, case.parent, Path(tmp), set(contexts.values()), reviewing, renderer, image_provider)
        examples = (
            _collection(task, case.parent)
            if any(name in ("dsl", "loop") and context != "text" for name, context in contexts.items())
            else {}
        )

        if frozen is not None:
            _transfer(task, out, frozen, sources, coder, _merge(inputs[dsl_context], examples), assets, renderer, image, reviewer, passes)

            return out

        out.mkdir(parents=True)
        for name, context in contexts.items():
            dsl = name in ("dsl", "loop")
            refs = _merge(inputs[context], examples) if dsl and context != "text" else inputs[context]
            _generate(
                task,
                out / name,
                coder=coder,
                reviewer=reviewer,
                dsl=dsl,
                references=refs,
                assets={} if context == "text" else assets,
                targets=targets,
                iterations=passes if name == "loop" else 0,
                renderer=renderer,
                image=image,
            )

    return out
