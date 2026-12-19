import ast
import io
import json
import sys
import types
from contextlib import redirect_stdout
from pathlib import Path

from pptx import Presentation

sys.path.insert(0, str(Path.cwd()))


def load_module(name, source, allowed, layout=None):
    filename = name + ".py"
    tree = ast.parse(source, filename)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [n.name for n in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]

            if node.level: raise ValueError
        else:
            continue

        for module in modules:
            if (
                module == "sdk.transforms"
                and name == "visual_components"
                and isinstance(node, ast.ImportFrom)
                and all(n.name in {"rotated", "detail", "translucent"} for n in node.names)
            ):
                continue

            if module.split(".")[0] not in allowed or module.startswith("sdk."): raise ValueError

            if module == "sdk" and layout is not None:
                if not isinstance(node, ast.ImportFrom) or any(n.name not in layout for n in node.names): raise ValueError
    module = types.ModuleType(name)
    sys.modules[name] = module
    exec(compile(tree, filename, "exec"), module.__dict__)

    return module


def compile_program():
    task = json.loads(Path("task.json").read_text())
    common = {
        "math",
        "statistics",
        "random",
        "itertools",
        "collections",
        "functools",
        "dataclasses",
        "typing",
        "decimal",
        "fractions",
        "re",
        "string",
        "__future__",
    }

    if task.get("components"):
        from components import FILES, LAYOUT, assemble, catalog

        sources = {name: Path(file).read_text() for name, file in FILES.items()}
        api = catalog(sources)
        visuals = load_module("visual_components", sources["visual_components"], common | {"sdk"})
        slides = load_module("slide_components", sources["slide_components"], common | {"sdk", "visual_components"}, LAYOUT)
        pages = task["pages"] if "pages" in task else slides.build(task["data"])
        result = assemble(pages, api, visuals, slides)
    else:
        allowed = common | ({"sdk"} if task["dsl"] else {"pptx", "PIL", "io"})
        module = load_module("program", Path("program.py").read_text(), allowed)
        result = module.build(task["data"])

    buf = io.BytesIO()

    if task["dsl"]:
        from powerpoint import compile_deck

        compile_deck(result, task["size"]).save(buf)
    else:
        result.save(buf)

    buf.seek(0)
    Presentation(buf)

    return buf.getvalue()


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        contents = compile_program()
    sys.stdout.buffer.write(contents)
