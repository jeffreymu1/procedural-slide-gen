import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .components import FILES, catalog
from .media import HERE, dump

ROOT = HERE.parent
PROJECT_ROOT = ROOT.parents[1]
LIBRARY = ("sdk/__init__.py", "sdk/primitives.py", "sdk/transforms.py")


def stage_files(directory, names):
    for name in names:
        source = ROOT / name

        if not source.resolve().is_relative_to(ROOT) or source.is_symlink(): raise ValueError

        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def container(directory, image, command, *, payload=None, timeout=60):
    args = [
        "docker",
        "run",
        "--rm",
        "--interactive",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=64",
        "--memory=768m",
        "--cpus=1",
        "--tmpfs",
        "/tmp:size=64m",
        "--mount",
        f"type=bind,source={directory},target=/work,readonly",
        "--workdir=/work",
        image,
        *command,
    ]
    result = subprocess.run(args, input=payload, capture_output=True, timeout=timeout)

    if result.returncode:
        raise RuntimeError

    return result.stdout


def _fingerprints(sources, transforms=True):
    hashes = {file: hashlib.sha256(sources[key].encode()).hexdigest() for key, file in FILES.items()}

    for name in LIBRARY:
        if name == "sdk/transforms.py" and not transforms:
            continue

        hashes[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()

    return hashes


def freeze(dest, size):
    sources = {key: (dest / file).read_bytes().decode() for key, file in FILES.items()}
    catalog(sources)
    dump(dest / "frozen.json", {"size": size, "sha256": _fingerprints(sources)})
    for name in (*FILES.values(), "frozen.json"):
        (dest / name).chmod(0o444)


def load_frozen(folder):
    folder = Path(folder)

    if any((folder / name).is_symlink() or not (folder / name).is_file() for name in (*FILES.values(), "frozen.json")): raise ValueError

    manifest = json.loads((folder / "frozen.json").read_text())
    sources = {key: (folder / file).read_bytes().decode() for key, file in FILES.items()}
    hashes = manifest["sha256"]
    expected = {("sdk/" + Path(name).name if "/" in name else name): digest for name, digest in hashes.items()}

    if _fingerprints(sources, "sdk/transforms.py" in expected) != expected: raise ValueError

    (package,) = (Path(name).parent.name for name in hashes if name.endswith("/primitives.py"))

    if package != "sdk":
        sources = {
            key: source.replace(f"from {package} import ", "from sdk import ").replace(f"from {package}.", "from sdk.")
            for key, source in sources.items()
        }

    return sources, manifest["size"]


def execute(source, dest, task, assets, dsl, *, image, pages=None):
    with TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        shutil.copyfile(HERE / "worker.py", base / "worker.py")

        if dsl:
            stage_files(base, LIBRARY)
            shutil.copyfile(HERE / "powerpoint.py", base / "powerpoint.py")

        payload = {"dsl": dsl, "size": task["size"]}

        if isinstance(source, dict) and dsl:
            payload["components"] = True
            shutil.copyfile(HERE / "components.py", base / "components.py")
            for name, file in FILES.items():
                (base / file).write_text(source[name], encoding="utf8")
        else:
            if pages is not None: raise ValueError

            (base / "program.py").write_text(source)

        if pages is None:
            payload["data"] = task["data"]
        else:
            payload["pages"] = pages

        dump(base / "task.json", payload)
        for name, path in assets.items():
            if Path(name).name != name or Path(name).suffix.lower() not in (".png", ".jpg", ".jpeg",): raise ValueError

            shutil.copyfile(path, base / name)
        deck = container(base, image, ["python", "-I", "-B", "worker.py"])
        (dest / "deck.pptx").write_bytes(deck)
