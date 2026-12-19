import base64
import json
import mimetypes
import os
import shlex
import shutil
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from .components import FILES, catalog, validate_pages
from .execution import LIBRARY, ROOT, container, stage_files

AUTHOR = ("AGENTS.md", "SLIDE_GENERATION.md", "WRITING.md")
REVIEWER = ("REVIEW.md", "WRITING.md")
BASELINE = """Use python-pptx directly. Define build(data) returning a new pptx.Presentation
with the specified dimensions (Emu(round(px * 9525))). Create editable native objects.
Attached references are for inspection only. Recreate the result in Python.
Only supplied asset names will be available in the execution directory.
Return one JSON object with a Python string in source and optional notes."""


def _request(task, role, documents, attachments):
    return {
        "role": role,
        "instructions": "\n\n".join((ROOT / "instructions" / name).read_text() for name in documents),
        "documents": list(documents),
        "brief": task["brief"],
        "size": task["size"],
        "count": task["count"],
        "data": task["data"],
        "attachments": list(attachments),
    }


def code_request(task, dsl, attachments, previous=None, feedback=None):
    documents = AUTHOR + (("API.md",) if dsl else ())
    req = _request(task, "coder", documents, attachments)

    if not dsl:
        req["instructions"] += "\n\n" + BASELINE

    req["assets"] = [a for a in task.get("assets", {}) if a in attachments]

    if previous is not None:
        req["previous_source"] = previous
        req["feedback"] = feedback

    return req


def review_request(task, attachments):
    req = _request(task, "reviewer", REVIEWER, attachments)

    if "citations" in task:
        req["citations"] = task["citations"]

    return req


def parameter_request(task, attachments, sources):
    req = _request(task, "generator", ("PARAMETERS.md", "WRITING.md"), attachments)
    req["functions"] = catalog(sources)

    if "citations" in task:
        refs = task["citations"]

        if not isinstance(refs, list) or any(type(s) is not str or not s.strip() for s in refs): raise ValueError

        req["citations"] = refs

    req["assets"] = [a for a in task.get("assets", {}) if a in attachments]

    return req


def validate(req, response):
    if not isinstance(response, dict): raise ValueError

    if req["role"] == "generator":
        if set(response) != {"pages"}: raise ValueError

        validate_pages(response["pages"], req["functions"], req["count"])
    elif req["role"] == "coder":
        if "API.md" in req.get("documents", ()):
            if not set(FILES) <= response.keys() or response.keys() - {*FILES, "notes", "usage"}: raise ValueError

            catalog(response)
        elif not isinstance(response.get("source"), str) or not response["source"].strip(): raise ValueError
    else:
        pages = response.get("pages")

        if not isinstance(pages, list) or len(pages) != req["count"]: raise ValueError

        for i, row in enumerate(pages, 1):
            if not isinstance(row, dict) or row.get("page") != i: raise ValueError

            for key in ("issues", "fixes"):
                if not isinstance(row.get(key), list) or not all(isinstance(s, str) for s in row[key]): raise ValueError


def call(agent, req, files):
    if list(files) != req["attachments"]: raise ValueError

    result = agent(req, files)
    validate(req, result)

    return result


def command_agent(command, image):
    argv = shlex.split(command)

    if not argv: raise ValueError

    def invoke(req, files):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp).resolve()
            for name in req["documents"]:
                shutil.copyfile(ROOT / "instructions" / name, cwd / name)

            if "API.md" in req["documents"]:
                stage_files(cwd, LIBRARY)

            for name, file in files.items():
                if Path(name).name != name or (cwd / name).exists(): raise ValueError

                shutil.copyfile(file, cwd / name)
            output = container(cwd, image, argv, payload=json.dumps(req).encode(), timeout=600)

            return json.loads(output)

    return invoke


def openai_agent(model):

    def invoke(req, files):
        content = [{"type": "input_text", "text": json.dumps(req, ensure_ascii=False)}]
        for name, file in files.items():
            if name.endswith(".json"):
                content.append({"type": "input_text", "text": name + "\n" + file.read_text()})
                continue

            mime = mimetypes.guess_type(name)[0]
            url = f"data:{mime};base64," + base64.b64encode(file.read_bytes()).decode()
            content.append({"type": "input_text", "text": name})

            if name.endswith((".pptx", ".pdf")):
                content.append({"type": "input_file", "filename": name, "file_data": url})
            else:
                content.append({"type": "input_image", "image_url": url, "detail": "high"})
        body = {
            "model": model,
            "store": False,
            "input": [{"role": "user", "content": content}],
            "text": {"format": {"type": "json_object"}},
        }
        request = Request(
            "https://api.openai.com/v1/responses",
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
        )
        with urlopen(request, timeout=600) as res:
            response = json.load(res)

        if response.get("status") != "completed":
            raise RuntimeError

        raw = "".join(part["text"] for item in response["output"] for part in item.get("content", []) if part["type"] == "output_text")
        result = json.loads(raw)

        if req["role"] != "generator":
            result["usage"] = response.get("usage")

        return result

    return invoke
