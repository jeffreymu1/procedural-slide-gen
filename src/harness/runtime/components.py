import ast
import math

FILES = {"visual_components": "visual_components.py", "slide_components": "slide_components.py"}
LAYOUT = {"anchor", "row", "column", "grid", "group", "overlay", "slide"}
SCALARS = {"str": str, "int": int, "float": float, "bool": bool}


def _type(node, visual_slot):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        node = ast.parse(node.value, mode="eval").body

    if isinstance(node, ast.Name):
        if node.id in SCALARS or (node.id == "Visual" and visual_slot):
            return node.id

    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "list":
        return "list[" + _type(node.slice, visual_slot) + "]"

    raise ValueError


def _signature(fn, visual_slot):
    a = fn.args

    if a.vararg or a.kwarg or a.posonlyargs or fn.decorator_list: raise ValueError

    defaults = [None] * (len(a.args) - len(a.defaults)) + a.defaults + a.kw_defaults
    params = {}
    for arg, default in zip(a.args + a.kwonlyargs, defaults):
        spec = {"type": _type(arg.annotation, visual_slot)}

        if default is not None:
            if "Visual" in spec["type"]: raise ValueError

            spec["default"] = ast.literal_eval(default)
            _value(spec["default"], spec["type"], {})

        params[arg.arg] = spec

    return {"description": ast.get_docstring(fn) or "", "parameters": params}


def catalog(sources):
    result = {}
    for kind in ("visual", "slide"):
        key = kind + "_components"
        source = sources.get(key)

        if not isinstance(source, str) or not source.strip(): raise ValueError

        tree = ast.parse(source, FILES[key])
        defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

        if len(defs) != sum(isinstance(n, ast.FunctionDef) for n in tree.body): raise ValueError

        if kind == "slide":
            if "build" not in defs: raise ValueError

            imports = {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
            imports.update(a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names)

            if "visual_components" not in imports: raise ValueError

        result[kind] = {name: _signature(fn, kind == "slide") for name, fn in defs.items() if not name.startswith("_") and name != "build"}

        if not result[kind]: raise ValueError

    return result


def _value(value, tag, api):
    if tag == "Visual":
        _call(value, "visual", api)
    elif tag.startswith("list["):
        if type(value) is not list: raise ValueError

        for part in value:
            _value(part, tag[5:-1], api)
    elif type(value) is not SCALARS[tag] and (not (tag == "float" and type(value) is int)): raise ValueError
    elif type(value) is float and (not math.isfinite(value)): raise ValueError


def _call(call, kind, api):
    if type(call) is not dict or set(call) != {kind, "args"} or type(call["args"]) is not dict: raise ValueError

    name, args = call[kind], call["args"]

    if type(name) is not str or name not in api[kind]: raise ValueError

    params = api[kind][name]["parameters"]

    if args.keys() - params.keys(): raise ValueError

    for key, spec in params.items():
        if key in args:
            _value(args[key], spec["type"], api)
        elif "default" not in spec: raise ValueError


def validate_pages(pages, api, count=None):
    if type(pages) is not list or not pages: raise ValueError

    if count is not None and len(pages) != count: raise ValueError

    for page in pages:
        _call(page, "slide", api)


def assemble(pages, api, visuals, slides):
    from sdk.primitives import Node

    validate_pages(pages, api)

    def lookup(module, name):
        fn = vars(module)[name]

        if getattr(fn, "__module__", None) != module.__name__ or fn.__name__ != name: raise ValueError

        return fn

    def resolve(value):
        if isinstance(value, list):
            return [resolve(v) for v in value]

        if isinstance(value, dict):
            node = lookup(visuals, value["visual"])(**value["args"])

            if not isinstance(node, Node): raise ValueError

            return node

        return value

    result = []
    for page in pages:
        fn = lookup(slides, page["slide"])
        item = fn(**{k: resolve(v) for k, v in page["args"].items()})

        if not isinstance(item, tuple) or len(item) != 2: raise ValueError

        nodes = item[1]
        if not isinstance(nodes, tuple) or not nodes or not all(isinstance(n, Node) for n in nodes): raise ValueError

        result.append(item)

    return result
