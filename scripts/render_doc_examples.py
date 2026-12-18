"""Generate the example outputs the docs pages and README.md show (spec Part 3).

Usage, from the repository root, with the venv holding the rdkit, rdpandas, rdpolars,
openeye, oepandas, oepolars and notebook extras:

    venv/bin/python -c "import runpy; runpy.run_path('scripts/render_doc_examples.py', run_name='__main__')" -- [--only ID ...] [--engine {rdkit,openeye}] [--check]

Reads docs/engine_outputs.toml and writes the ``rdkit`` file of every generated entry
(kinds depiction, table, c3d-page and screenshot) under docs/, and the ``openeye`` file of
every generated entry that has an ``openeye_source``. Each source names a function in
scripts/doc_examples/ (OpenEye ones in scripts/doc_examples/openeye/) that returns the
object to render, or a marimo app in scripts/doc_examples/marimo/ that is served with
``marimo run`` and captured live. Screenshots are taken by scripts/capture_doc_screens.mjs.
Both engines go through the same rendering path, so their outputs come out at the same
size for the same example.

--only limits the run to the given ids, and --engine to one engine's outputs. Without
--engine each engine runs in its own process: rdpandas and oepandas both register the
pandas ``.chem`` accessor (rdpolars and oepolars the polars one), and the package imported
last owns it for the rest of the process. --check
renders the text outputs (table and c3d-page) into a temporary directory instead and
exits 1 listing the ids whose text differs from the committed files; PNGs are not
compared, nor the text chunks (such as the RDKit version) of PNGs a table embeds.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import importlib.util
import json
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
# Running a script by path does not put the repository on sys.path, so `import cnotebook`
# would resolve through whatever editable install is active (the main checkout, inside a
# worktree). Prepending the root makes the outputs come from the code they document.
sys.path.insert(0, str(ROOT))

DOCS = ROOT / "docs"
MANIFEST = DOCS / "engine_outputs.toml"
CAPTURE_SCRIPT = ROOT / "scripts" / "capture_doc_screens.mjs"

GENERATED_KINDS = ("depiction", "table", "c3d-page", "screenshot")
TEXT_KINDS = ("table", "c3d-page")
ENGINES = ("rdkit", "openeye")

# The size rule cnotebook/core/viewer3d.py:render_html writes after the GUI stylesheet.
_FIXED_APP_SIZE = re.compile(r"^#app \{ width: \d+px; height: \d+px; \}\n", re.MULTILINE)

_KINDS = {*GENERATED_KINDS, "unavailable", "shared"}
_SCREENSHOT_KEYS = {"viewport", "scale", "capture", "actions", "wait_for"}
_ENTRY_KEYS = {"id", "kind", "used_by", "openeye", "rdkit", "source", "openeye_source"} | _SCREENSHOT_KEYS

# Argument kinds per action verb, as VERBS in scripts/capture_doc_screens.mjs has them
# (tests/test_render_doc_examples.py checks the two agree): "string" is a non-empty
# string, "text" any string and "number" a non-negative number.
_VERBS: dict[str, tuple[str, ...]] = {
    "click": ("string",),
    "type": ("string", "text"),
    "select": ("string", "text"),
    "press": ("string",),
    "wait": ("number",),
}

# The wrapper of a Jupyter notebook's HTML output, so the generated tables pick up the
# notebook output styling from custom.css.
TABLE_OPEN = (
    '<div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output"'
    ' data-mime-type="text/html">'
)
TABLE_CLOSE = "</div>"

# Seconds a marimo app server gets to answer, and a stopped server gets to exit before it
# is killed. Starting includes importing the toolkits, which is slow on a cold cache.
MARIMO_START_TIMEOUT = 120.0
SERVER_STOP_TIMEOUT = 5.0
# Seconds one run of the capture script may take before it is killed.
CAPTURE_TIMEOUT = 300.0

_PNG_DATA_URI = re.compile(r"data:image/png;base64,([A-Za-z0-9+/=]+)")
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_TEXT_CHUNKS = {b"tEXt", b"zTXt", b"iTXt"}


class ManifestError(Exception):
    """The manifest, an ``--only`` id or a ``source`` reference is invalid."""


class RenderError(Exception):
    """Rendering or capturing one entry failed; the message starts with the entry id."""


@dataclass(frozen=True)
class OutputEntry:
    """One ``[[output]]`` table of the manifest."""

    id: str
    kind: str
    used_by: tuple[str, ...]
    openeye: str | None = None
    rdkit: str | None = None
    source: str | None = None
    openeye_source: str | None = None
    viewport: tuple[int, int] | None = None
    scale: float | None = None
    capture: str | None = None
    # Arguments stay as TOML loaded them: the capture script needs a wait time as a number.
    actions: tuple[tuple[str | int | float, ...], ...] = ()
    wait_for: str | None = None


def _is_string_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _is_action(value: object) -> bool:
    """Whether *value* is an action the capture script accepts: a known verb and its arguments."""
    if not isinstance(value, list) or not value or not isinstance(value[0], str) or value[0] not in _VERBS:
        return False
    kinds = _VERBS[value[0]]
    args = value[1:]
    if len(args) != len(kinds):
        return False
    for kind, arg in zip(kinds, args, strict=True):
        if kind == "string" and not (isinstance(arg, str) and arg):
            return False
        if kind == "text" and not isinstance(arg, str):
            return False
        if kind == "number" and not (_is_number(arg) and arg >= 0):
            return False
    return True


def _entry_problems(entry: dict[str, Any]) -> list[str]:
    """Return the schema problems of one manifest entry.

    :param entry: The entry as TOML loaded it.
    :returns: One message per problem; empty when the entry is valid.
    """
    problems = [f"unknown key {key!r}" for key in sorted(set(entry) - _ENTRY_KEYS)]
    kind = entry.get("kind")
    if not isinstance(entry.get("id"), str) or not entry["id"]:
        problems.append("id must be a non-empty string")
    if kind not in _KINDS:
        return [*problems, f"kind {kind!r} is not one of {sorted(_KINDS)}"]
    used_by = entry.get("used_by")
    if not _is_string_list(used_by) or not used_by:
        problems.append("used_by must be a non-empty list of paths")
    else:
        problems.extend(f"used_by path {path} does not exist" for path in used_by if not (ROOT / path).is_file())
    openeye = entry.get("openeye")
    has_openeye_source = "openeye_source" in entry
    if kind == "table":
        if openeye is not None and not has_openeye_source:
            problems.append("a table openeye path needs an openeye_source")
        if has_openeye_source and openeye is not None and openeye != f"_static/tables/{entry.get('id')}.html":
            problems.append(f"table openeye must be _static/tables/{entry.get('id')}.html")
    elif not isinstance(openeye, str):
        problems.append("openeye is required")
    if has_openeye_source:
        if kind not in GENERATED_KINDS:
            problems.append(f"openeye_source is not allowed for kind {kind}")
        elif not isinstance(entry["openeye_source"], str):
            problems.append("openeye_source must be a string")
        if openeye is None:
            problems.append("openeye_source needs an openeye path")
        elif isinstance(openeye, str) and openeye.startswith("_static/rdkit/"):
            problems.append("a generated openeye path must not be under _static/rdkit/")
    problems.extend(
        f"{key} must be a relative path without '..'"
        for key in ("openeye", "rdkit")
        if isinstance(entry.get(key), str)
        and (PurePosixPath(entry[key]).is_absolute() or ".." in PurePosixPath(entry[key]).parts)
    )
    if kind in GENERATED_KINDS:
        rdkit = entry.get("rdkit")
        if not isinstance(rdkit, str) or not rdkit.startswith("_static/rdkit/"):
            problems.append("rdkit must be a path starting _static/rdkit/")
        if kind == "table" and rdkit != f"_static/rdkit/tables/{entry.get('id')}.html":
            problems.append(f"table rdkit must be _static/rdkit/tables/{entry.get('id')}.html")
        if not isinstance(entry.get("source"), str):
            problems.append("source is required")
    else:
        problems.extend(f"{key} is not allowed for kind {kind}" for key in ("rdkit", "source") if key in entry)
    if kind == "screenshot":
        viewport = entry.get("viewport")
        if not (
            isinstance(viewport, list)
            and len(viewport) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in viewport)
        ):
            problems.append("viewport must be [width, height] of positive integers")
        if not (_is_number(entry.get("scale")) and entry["scale"] > 0):
            problems.append("scale must be a positive number")
        for key in ("capture", "wait_for"):
            if key in entry and not isinstance(entry[key], str):
                problems.append(f"{key} must be a CSS selector string")
        actions = entry.get("actions", [])
        if not isinstance(actions, list) or not all(_is_action(a) for a in actions):
            problems.append(f"actions must be a list of [verb, args...] with a verb from {sorted(_VERBS)} and its arguments")
    else:
        problems.extend(f"{key} is only allowed for screenshots" for key in sorted(_SCREENSHOT_KEYS & set(entry)))
    return problems


def load_manifest(path: Path = MANIFEST) -> list[OutputEntry]:
    """Read and validate the output manifest.

    :param path: The manifest file.
    :returns: The entries in file order.
    :raises ManifestError: Listing every problem, each prefixed with its entry's id.
    """
    with path.open("rb") as handle:
        raw = tomllib.load(handle).get("output", [])
    errors: list[str] = []
    seen: set[object] = set()
    for number, entry in enumerate(raw, start=1):
        label = entry.get("id") if isinstance(entry.get("id"), str) and entry["id"] else f"output #{number}"
        errors.extend(f"{label}: {problem}" for problem in _entry_problems(entry))
        if entry.get("id") in seen:
            errors.append(f"{label}: duplicate id")
        seen.add(entry.get("id"))
    if errors:
        raise ManifestError(f"{path}:\n  " + "\n  ".join(errors))
    return [
        OutputEntry(
            id=entry["id"],
            kind=entry["kind"],
            used_by=tuple(entry["used_by"]),
            openeye=entry.get("openeye"),
            rdkit=entry.get("rdkit"),
            source=entry.get("source"),
            openeye_source=entry.get("openeye_source"),
            viewport=(entry["viewport"][0], entry["viewport"][1]) if "viewport" in entry else None,
            scale=entry.get("scale"),
            capture=entry.get("capture"),
            actions=tuple(tuple(action) for action in entry.get("actions", [])),
            wait_for=entry.get("wait_for"),
        )
        for entry in raw
    ]


def select_entries(entries: Sequence[OutputEntry], only: Sequence[str] | None) -> list[OutputEntry]:
    """Keep the generated entries, limited to *only* when given.

    :param entries: The manifest entries.
    :param only: Ids to keep, or ``None`` for every generated entry.
    :returns: The selected entries in manifest order.
    :raises ManifestError: If an id in *only* is unknown or names an entry that is not generated.
    """
    generated = [entry for entry in entries if entry.kind in GENERATED_KINDS]
    if only is None:
        return generated
    kinds = {entry.id: entry.kind for entry in entries}
    unknown = [entry_id for entry_id in only if entry_id not in kinds]
    if unknown:
        raise ManifestError(f"unknown id(s): {', '.join(unknown)}")
    skipped = [f"{entry_id} ({kinds[entry_id]})" for entry_id in only if kinds[entry_id] not in GENERATED_KINDS]
    if skipped:
        raise ManifestError(f"not generated: {', '.join(skipped)}")
    wanted = set(only)
    return [entry for entry in generated if entry.id in wanted]


def load_source(source: str) -> Callable[[], Any] | Path:
    """Resolve an entry's ``source``.

    :param source: ``"scripts/doc_examples/<m>.py:<func>"`` for an example function, or
        ``"scripts/doc_examples/marimo/<app>.py"`` for a marimo app; relative to the
        repository root.
    :returns: The function, or the absolute app path.
    :raises ManifestError: If the file or the function does not exist.
    """
    file_part, _, func_name = source.partition(":")
    path = ROOT / file_part
    if not path.is_file():
        raise ManifestError(f"source file {file_part} does not exist")
    if not func_name:
        return path
    # The directory is part of the name, so scripts/doc_examples/openeye/rendering.py and
    # scripts/doc_examples/rendering.py are separate modules.
    spec = importlib.util.spec_from_file_location(f"doc_examples_{path.parent.name}_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ManifestError(f"cannot load {file_part}")
    module = importlib.util.module_from_spec(spec)
    # Registered before execution, as importlib documents, so @dataclass and pickling
    # in an example module can find it.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    func = getattr(module, func_name, None)
    if not callable(func):
        raise ManifestError(f"{file_part} has no function {func_name}")
    return func


def build_screenshot_job(entry: OutputEntry, page: str, output: Path) -> dict[str, Any]:
    """Build one job for scripts/capture_doc_screens.mjs.

    :param entry: A screenshot entry.
    :param page: Absolute path or URL of the page to capture.
    :param output: Absolute path of the PNG to write.
    :returns: The job, with exactly the keys of the capture script's job contract.
    :raises ManifestError: If the entry has no viewport or scale.
    """
    if entry.viewport is None or entry.scale is None:
        raise ManifestError(f"{entry.id}: a screenshot needs viewport and scale")
    return {
        "id": entry.id,
        "page": page,
        "viewport": list(entry.viewport),
        "scale": entry.scale,
        "actions": [list(action) for action in entry.actions],
        "wait_for": entry.wait_for,
        "capture": entry.capture,
        "output": str(output),
    }


def _frame_html(obj: Any) -> str | None:
    """Render a pandas or polars frame through cnotebook; ``None`` for anything else."""
    import cnotebook

    # The frame's own library is already imported when such a frame exists, so the
    # check needs no import of a library the example did not use.
    pd = sys.modules.get("pandas")
    if pd is not None and isinstance(obj, pd.DataFrame):
        return cnotebook.render_dataframe(obj)
    pl = sys.modules.get("polars")
    if pl is not None and isinstance(obj, pl.DataFrame):
        return cnotebook.render_polars_dataframe(obj)
    return None


def _table_text(obj: Any) -> str:
    html = _frame_html(obj)
    if html is None:
        raise TypeError(f"a table source must return a pandas or polars frame, not {type(obj).__name__}")
    return f"{TABLE_OPEN}{html.strip()}{TABLE_CLOSE}\n"


def _free_port() -> int:
    """Return a TCP port on 127.0.0.1 that is free at the time of the call."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


def _marimo_run_command(app: Path, port: int) -> list[str]:
    """Return the command that serves *app* on *port* (spec Decision 12).

    :param app: The marimo app file.
    :param port: A free local port.
    :returns: The argument list for :class:`subprocess.Popen`.
    """
    return [sys.executable, "-m", "marimo", "run", str(app), "--headless", "--port", str(port), "--no-token"]


def _wait_until_answering(url: str, process: subprocess.Popen[bytes], log: Path, timeout: float) -> None:
    """Poll *url* until it answers, the server exits or *timeout* seconds pass.

    :raises RuntimeError: If the server exits or does not answer in time; the message
        ends with the tail of the server's log.
    """
    # A local server must not be reached through the proxy the environment may name.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while True:
        try:
            with opener.open(url, timeout=2):
                return
        except (urllib.error.URLError, OSError):
            pass
        if process.poll() is not None:
            reason = f"server exited with {process.returncode} before {url} answered"
            break
        if time.monotonic() >= deadline:
            reason = f"server did not answer at {url} within {timeout:g} s"
            break
        time.sleep(0.25)
    tail = log.read_text(encoding="utf-8", errors="replace").strip()[-2000:]
    raise RuntimeError(f"{reason}: {tail}" if tail else reason)


@contextmanager
def _serve(command: Sequence[str], url: str, log: Path, timeout: float) -> Iterator[str]:
    """Run a server for the duration of the block and yield *url* once it answers.

    The server is stopped when the block exits, on success or failure: terminated, then
    killed if it has not exited after ``SERVER_STOP_TIMEOUT`` seconds.

    :param command: The server command.
    :param url: The page the server answers at.
    :param log: File that receives the server's stdout and stderr.
    :param timeout: Seconds to wait for the page to answer.
    :raises RuntimeError: If the server exits or does not answer within *timeout*.
    """
    with log.open("wb") as log_handle:
        process = subprocess.Popen(command, cwd=ROOT, stdout=log_handle, stderr=subprocess.STDOUT)
        try:
            _wait_until_answering(url, process, log, timeout)
            yield url
        finally:
            process.terminate()
            try:
                process.wait(timeout=SERVER_STOP_TIMEOUT)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


@contextmanager
def _screenshot_page(obj: Any, directory: Path) -> Iterator[str]:
    """Provide the page a screenshot is captured from, for the duration of the block.

    A marimo app is served live with ``marimo run`` (spec Decision 12): a static export
    drops the table's pagination and download controls. Anything else is written to a
    page file.

    :param obj: A marimo app path, a pandas or polars frame, a ``MolGrid`` or a ``C3D``.
    :param directory: Temporary directory for the page and the server log.
    :returns: The page's URL or path.
    """
    if isinstance(obj, Path):
        port = _free_port()
        with _serve(
            _marimo_run_command(obj, port), f"http://localhost:{port}", directory / "marimo.log", MARIMO_START_TIMEOUT
        ) as url:
            yield url
        return
    page = directory / "page.html"
    html = _frame_html(obj)
    if html is not None:
        css = (DOCS / "_static" / "css" / "custom.css").as_uri()
        page.write_text(
            f'<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n<link rel="stylesheet" href="{css}">\n'
            f"</head>\n<body>\n{TABLE_OPEN}{html.strip()}{TABLE_CLOSE}\n</body>\n</html>\n",
            encoding="utf-8",
        )
        yield str(page)
        return
    from cnotebook import C3D, MolGrid

    if isinstance(obj, MolGrid | C3D):
        obj.save(page)
        yield str(page)
        return
    raise TypeError(f"a screenshot source must return a MolGrid, C3D or frame, not {type(obj).__name__}")


def _capture(entry: OutputEntry, obj: Any, target: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="cnotebook-doc-capture-") as tmp:
        directory = Path(tmp)
        job_file = directory / "job.json"
        with _screenshot_page(obj, directory) as page:
            job = build_screenshot_job(entry, page, target.resolve())
            job_file.write_text(json.dumps({"jobs": [job]}, indent=2), encoding="utf-8")
            try:
                result = subprocess.run(
                    ["node", str(CAPTURE_SCRIPT), str(job_file)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=CAPTURE_TIMEOUT,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError(f"capture timed out after {CAPTURE_TIMEOUT:g} s") from exc
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout).strip() or f"capture exited {result.returncode}")


def _fill_frame(page: Path) -> None:
    """Drop the fixed pixel size a saved C3D page gives ``#app``.

    ``C3D.save`` pins ``#app`` to the viewer's width and height, which suits a notebook
    cell but crops the page inside a narrower docs iframe. Without that rule the bundled
    GUI stylesheet's ``#app{width:100vw;height:100vh}`` applies, so the viewer fills
    whatever frame shows it.

    :param page: The saved C3D page, rewritten in place.
    :raises ValueError: If the page has no fixed-size ``#app`` rule to remove.
    """
    text = page.read_text(encoding="utf-8")
    text, count = _FIXED_APP_SIZE.subn("", text)
    if count != 1:
        raise ValueError(f"expected one fixed-size #app rule in {page.name}, found {count}")
    page.write_text(text, encoding="utf-8")


def _engine_output(entry: OutputEntry, engine: str) -> tuple[str | None, str | None]:
    """Return the entry's output path and source for *engine*."""
    if engine == "openeye":
        return entry.openeye, entry.openeye_source
    return entry.rdkit, entry.source


def render_entry(entry: OutputEntry, docs_root: Path = DOCS, engine: str = "rdkit") -> Path:
    """Render one engine's output of a generated entry to ``docs_root / <path>``.

    The global render context is reset before the example runs and again afterwards, so
    an example that changes it cannot leak into the next one. The output is written while
    the example's changes are still in place, since showing them is the example's point.

    :param entry: An entry of one of the ``GENERATED_KINDS``.
    :param docs_root: Directory the output paths are relative to.
    :param engine: ``"rdkit"`` renders ``source`` to ``rdkit``; ``"openeye"`` renders
        ``openeye_source`` to ``openeye``.
    :returns: The written file.
    :raises RenderError: If the entry has no source for *engine*, or the source, rendering
        or capture fails; the message names the id.
    """
    if engine not in ENGINES:
        raise RenderError(f"{entry.id}: unknown engine {engine!r}")
    output, source_ref = _engine_output(entry, engine)
    if entry.kind not in GENERATED_KINDS or output is None or source_ref is None:
        raise RenderError(f"{entry.id}: no {engine} source and path to render")
    import cnotebook

    target = docs_root / output
    # The manifest check rejects '..' and absolute paths; this guards the write itself,
    # including entries built by hand and paths that escape through a symlink.
    if not target.resolve().is_relative_to(docs_root.resolve()):
        raise RenderError(f"{entry.id}: {engine} path {output} is outside {docs_root}")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        source = load_source(source_ref)
        cnotebook.cnotebook_context.get().reset()
        try:
            obj = source if isinstance(source, Path) else source()
            if entry.kind == "depiction":
                cnotebook.save_image(obj, target)
            elif entry.kind == "table":
                target.write_text(_table_text(obj), encoding="utf-8")
            elif entry.kind == "c3d-page":
                if not isinstance(obj, cnotebook.C3D):
                    raise TypeError(f"a c3d-page source must return a C3D, not {type(obj).__name__}")
                obj.save(target)
                _fill_frame(target)
            else:
                _capture(entry, obj, target)
        finally:
            cnotebook.cnotebook_context.get().reset()
    except Exception as exc:
        raise RenderError(f"{entry.id}: {type(exc).__name__}: {exc}") from exc
    return target


def _strip_png_text(png: bytes) -> bytes:
    """Return *png* without its ``tEXt``, ``zTXt`` and ``iTXt`` chunks; other data is returned unchanged."""
    if not png.startswith(_PNG_SIGNATURE):
        return png
    kept = [_PNG_SIGNATURE]
    offset = len(_PNG_SIGNATURE)
    while offset + 8 <= len(png):
        (length,) = struct.unpack(">I", png[offset : offset + 4])
        end = offset + 12 + length
        if png[offset + 4 : offset + 8] not in _PNG_TEXT_CHUNKS:
            kept.append(png[offset:end])
        offset = end
    kept.append(png[offset:])
    return b"".join(kept)


def _without_png_text(text: str) -> str:
    """Drop the text chunks of every base64 PNG embedded in *text*.

    RDKit stores its version in a ``zTXt`` chunk of every PNG it draws, so a table that
    embeds PNG depictions changes with each RDKit release although its images do not.

    :param text: HTML holding ``data:image/png;base64,...`` URIs.
    :returns: The text with each PNG re-encoded without its text chunks.
    """

    def strip(match: re.Match[str]) -> str:
        try:
            png = base64.b64decode(match.group(1), validate=True)
        except binascii.Error:
            return match.group(0)
        return "data:image/png;base64," + base64.b64encode(_strip_png_text(png)).decode("ascii")

    return _PNG_DATA_URI.sub(strip, text)


def _jobs(entries: Sequence[OutputEntry], engines: Sequence[str]) -> list[tuple[OutputEntry, str]]:
    """Pair each entry with every engine in *engines* it has a source for, in manifest order."""
    return [
        (entry, engine)
        for entry in entries
        for engine in engines
        if all(_engine_output(entry, engine))
    ]


def check_text_outputs(entries: Sequence[OutputEntry], engines: Sequence[str] = ENGINES) -> list[str]:
    """Render the text entries afresh and compare them with the committed files.

    The text chunks of embedded PNGs are left out of the comparison, so a new RDKit
    version alone does not make a table stale.

    :param entries: Entries to consider; only ``TEXT_KINDS`` are rendered.
    :param engines: Engines whose outputs are compared.
    :returns: The changed outputs, each an id for its RDKit output or ``"<id> (openeye)"``
        for its OpenEye one, whose fresh text differs from, or is missing under, ``DOCS``.
    :raises RenderError: If an entry fails to render.
    """
    changed = []
    with tempfile.TemporaryDirectory(prefix="cnotebook-doc-check-") as tmp:
        for entry, engine in _jobs([e for e in entries if e.kind in TEXT_KINDS], engines):
            fresh = render_entry(entry, Path(tmp) / engine, engine=engine)
            committed = DOCS / (_engine_output(entry, engine)[0] or "")
            if not committed.is_file() or _without_png_text(
                committed.read_text(encoding="utf-8")
            ) != _without_png_text(fresh.read_text(encoding="utf-8")):
                changed.append(entry.id if engine == "rdkit" else f"{entry.id} ({engine})")
    return changed


def _run_each_engine(argv: Sequence[str]) -> int:
    """Run this script once per engine, each in its own process, with *argv* and ``--engine``.

    :param argv: The arguments of this run, without ``--engine``.
    :returns: 0 when every run succeeds, otherwise 1. Every engine runs even when an
        earlier one fails, so ``--check`` reports both engines' differences.
    """
    failed = False
    for engine in ENGINES:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *argv, "--engine", engine], cwd=ROOT, check=False
        )
        failed = failed or result.returncode != 0
    return 1 if failed else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the generator.

    :param argv: Command-line arguments; ``None`` for ``sys.argv[1:]``.
    :returns: 0 on success; 1 on a manifest error, a render or capture failure (naming the
        id) or a ``--check`` difference (listing the ids).
    """
    if argv is None:
        argv = sys.argv[1:]
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--only", nargs="+", metavar="ID", help="render only these manifest ids")
    parser.add_argument("--engine", choices=ENGINES, help="render only this engine's outputs")
    parser.add_argument("--check", action="store_true", help="compare the text outputs with the committed files")
    args = parser.parse_args(argv)
    if args.engine is None:
        return _run_each_engine(argv)
    try:
        entries = select_entries(load_manifest(), args.only)
    except ManifestError as exc:
        print(f"manifest error: {exc}", file=sys.stderr)
        return 1
    engines = (args.engine,)
    try:
        if args.check:
            changed = check_text_outputs(entries, engines)
            if changed:
                print("text outputs differ from the committed files:", file=sys.stderr)
                for entry_id in changed:
                    print(f"  {entry_id}", file=sys.stderr)
                return 1
            checked = len(_jobs([e for e in entries if e.kind in TEXT_KINDS], engines))
            print(f"text outputs match the committed files ({checked} checked)")
            return 0
        for entry, engine in _jobs(entries, engines):
            path = render_entry(entry, engine=engine)
            print(f"wrote {entry.id} ({engine}): {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    except RenderError as exc:
        print(f"render failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] if len(sys.argv) > 1 and sys.argv[1] != "--" else sys.argv[2:]))
