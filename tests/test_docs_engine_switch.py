"""Source checks for the OpenEye/RDKit engine blocks and the docs output manifest.

These tests read the docs sources and ``docs/engine_outputs.toml``, and check the
manifest with the rules of ``scripts/render_doc_examples.py``; they need neither
Sphinx nor cnotebook, so they run in every pytest job.
"""

import ast
import fnmatch
import importlib.util
import itertools
import posixpath
import re
import sys
import textwrap
import tomllib
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_generator():
    """Load ``scripts/render_doc_examples.py``, whose manifest rules these checks apply."""
    spec = importlib.util.spec_from_file_location("render_doc_examples", _REPO_ROOT / "scripts" / "render_doc_examples.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Registered before execution: @dataclass resolves the defining module through sys.modules.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gen = _load_generator()
# One schema for the manifest: the generator's, which also rejects the actions the
# capture script would reject.
_entry_problems = gen._entry_problems

# Pages whose page-level checks (leakage, outputs, pair counts) are enforced.
# Each conversion task appends its repo-relative path here.
CONVERTED_PAGES: tuple[str, ...] = (
    "docs/quickstart.rst",
    "docs/rendering.rst",
    "docs/index.rst",
    "docs/installation.rst",
    "docs/configuration.rst",
    "docs/advanced_rendering.rst",
    "docs/migration-5.rst",
    "docs/dataframes.rst",
    "docs/molgrid.rst",
    "docs/c3d.rst",
    "README.md",
)

ENGINES = {"openeye", "rdkit"}

# The one section of ``dataframes.rst`` that may hold an unpaired RDKit block
# and name both toolkits' APIs in shared text; it is matched by its title
# because two references link to it by that title.
EXEMPT_SECTION = "RDKit columns (rdpandas and rdpolars)"

UNAVAILABLE_NOTE = "Not available with RDKit"

_DOC_EXCLUDED_DIRS = ("_build", "hyperpowers", "plans", "superpowers")

_DIRECTIVE = re.compile(r"^(\s*)\.\.\s+engine::(.*)$")
_UNDERLINE = re.compile(r"^([=\-~^\"])\1*$")
_URL = re.compile(r"https?://\S+")
_LEAKAGE_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"\b(oechem|oedepict|oegraphsim|oepandas|oepolars)\b",
        r"\bOE[A-Z]\w*",
        r"(?<![\"'])\brdkit\b(?![\"'])",
        r"\bChem\.",
        r"\brdMolDraw2D\b",
        r"\brdpandas\b",
        r"\brdpolars\b",
        r"\bRDKitDisplay\b",
    )
)
_RST_OUTPUT = re.compile(r"^\s*\.\.\s+(?:image|figure|iframe)::\s*(\S+)")
_RST_RAW_FILE = re.compile(r"^\s*:file:\s*(\S+)")
_CODE_BLOCK = re.compile(r"^\s*\.\.\s+code-block::")
# Spaced "=" only, so a "key=value," line inside a multi-line call is not an assignment.
_ASSIGNMENT = re.compile(r"^[A-Za-z_]\w* = (.+)$")
_README_IMG = re.compile(r"<img\b[^>]*\bsrc=\"([^\"]+)\"")
_README_SUMMARIES = {
    "<summary><b>OpenEye Toolkits</b></summary>": "openeye",
    "<summary><b>RDKit</b></summary>": "rdkit",
}


@dataclass(frozen=True)
class EngineBlock:
    """One ``.. engine::`` directive and its body.

    ``start`` is the directive line and ``end`` the line after the last
    non-blank body line, both 0-based.
    """

    engine: str
    unpaired: bool
    start: int
    end: int
    indent: int


@dataclass(frozen=True)
class _Output:
    """An output file a page shows: an image, figure or iframe target, or a raw ``:file:``."""

    line: int
    target: str
    engine: str | None
    raw_file: bool


@dataclass(frozen=True)
class _Details:
    """One README ``<details>`` element; ``engine`` is None for other summaries."""

    start: int
    end: int
    engine: str | None
    is_open: bool


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def parse_engine_blocks(text: str) -> list[EngineBlock]:
    """Return every ``.. engine::`` block of an RST source, nested ones included.

    The body is every following line that is blank or indented more than the
    directive; trailing blank lines are not part of it. ``unpaired`` is set
    when an ``:unpaired:`` option line precedes the first blank body line.

    :param text: The reStructuredText source.
    :returns: The blocks in source order.
    """
    lines = text.split("\n")
    blocks = []
    for index, line in enumerate(lines):
        match = _DIRECTIVE.match(line)
        if match is None:
            continue
        indent = len(match.group(1))
        end = index + 1
        unpaired = False
        in_options = True
        cursor = index + 1
        while cursor < len(lines) and (not lines[cursor].strip() or _indent(lines[cursor]) > indent):
            stripped = lines[cursor].strip()
            if not stripped:
                in_options = False
            else:
                if in_options and stripped == ":unpaired:":
                    unpaired = True
                end = cursor + 1
            cursor += 1
        blocks.append(EngineBlock(match.group(2).strip(), unpaired, index, end, indent))
    return blocks


def _headings(lines: list[str]) -> list[tuple[int, str]]:
    """Return ``(first_line, title)`` for every section heading, overline included."""
    headings = []
    for index in range(len(lines) - 1):
        text, underline = lines[index], lines[index + 1]
        if not text.strip() or text[0].isspace() or _UNDERLINE.match(text):
            continue
        if not _UNDERLINE.match(underline) or len(underline) < len(text.rstrip()):
            continue
        first = index
        if index > 0 and lines[index - 1] == underline:
            first = index - 1
        headings.append((first, text.strip()))
    return headings


def section_title(lines: list[str], index: int, headings: list[tuple[int, str]] | None = None) -> str | None:
    """Return the title of the section that line ``index`` belongs to.

    A heading's own lines (overline, text and underline) belong to the section
    it opens.

    :param lines: The source split into lines.
    :param index: A 0-based line index.
    :param headings: ``_headings(lines)``, passed by callers that look up many
        lines of one page so the map is built once; computed when omitted.
    :returns: The nearest heading text at or above ``index``, or None.
    """
    if headings is None:
        headings = _headings(lines)
    title = None
    for first, text in headings:
        if first > index:
            break
        title = text
    return title


def _next_nonblank(lines: list[str], index: int) -> int | None:
    while index < len(lines):
        if lines[index].strip():
            return index
        index += 1
    return None


def _block_pairs(text: str) -> list[tuple[EngineBlock, EngineBlock]]:
    """Return each ``openeye`` block with the ``rdkit`` block directly after it."""
    lines = text.split("\n")
    blocks = parse_engine_blocks(text)
    by_start = {block.start: block for block in blocks}
    pairs = []
    for block in blocks:
        if block.engine != "openeye" or block.unpaired:
            continue
        next_line = _next_nonblank(lines, block.end)
        follower = by_start.get(next_line) if next_line is not None else None
        if follower is not None and follower.engine == "rdkit" and follower.indent == block.indent:
            pairs.append((block, follower))
    return pairs


def _unpaired_allowed(path: str, lines: list[str], block: EngineBlock) -> bool:
    if path == "docs/migration-4.rst":
        return True
    return path == "docs/dataframes.rst" and section_title(lines, block.start) == EXEMPT_SECTION


def pairing_errors(path: str, text: str) -> list[str]:
    """Check that engine blocks come in adjacent openeye/rdkit pairs.

    An ``:unpaired:`` block needs no counterpart, but is accepted only on
    ``docs/migration-4.rst`` and in the exempt section of ``docs/dataframes.rst``.

    :param path: Repo-relative path of the page, used in messages and exemptions.
    :param text: The page source.
    :returns: One message per problem; empty when the page is well formed.
    """
    lines = text.split("\n")
    pairs = _block_pairs(text)
    paired_openeye = {oe.start for oe, _ in pairs}
    paired_rdkit = {rd.start for _, rd in pairs}
    errors = []
    for block in parse_engine_blocks(text):
        where = f"{path}:{block.start + 1}"
        if block.unpaired:
            if not _unpaired_allowed(path, lines, block):
                errors.append(f"{where}: :unpaired: is not allowed here")
        elif block.engine == "openeye" and block.start not in paired_openeye:
            errors.append(f"{where}: openeye block is not followed by an rdkit block")
        elif block.engine == "rdkit" and block.start not in paired_rdkit:
            errors.append(f"{where}: rdkit block does not follow an openeye block")
    return errors


def leakage_errors(path: str, text: str) -> list[str]:
    """Find toolkit API identifiers in the shared text of a page.

    Lines inside engine blocks, URLs and the quoted engine names ``"rdkit"``
    and ``'rdkit'`` are ignored, as is the exempt section of
    ``docs/dataframes.rst``.

    :param path: Repo-relative path of the page, used in messages and exemptions.
    :param text: The page source.
    :returns: One message per offending line; empty when the shared text is clean.
    """
    lines = text.split("\n")
    inside: set[int] = set()
    for block in parse_engine_blocks(text):
        inside.update(range(block.start, block.end))
    headings = _headings(lines)
    errors = []
    for index, line in enumerate(lines):
        if index in inside:
            continue
        if path == "docs/dataframes.rst" and section_title(lines, index, headings) == EXEMPT_SECTION:
            continue
        stripped = _URL.sub("", line)
        found = [match.group(0) for pattern in _LEAKAGE_PATTERNS for match in pattern.finditer(stripped)]
        if found:
            errors.append(f"{path}:{index + 1}: toolkit identifiers in shared text: {', '.join(found)}")
    return errors


def readme_pairing_errors(text: str) -> list[str]:
    """Check that README engine examples are closed OpenEye/RDKit ``<details>`` pairs.

    :param text: The README source.
    :returns: One message per problem: a ``<details>`` that starts open, an
        unpaired OpenEye or RDKit one, or one whose summary names neither engine.
    """
    lines = text.split("\n")
    pairs = _pairs("README.md", text)
    paired_openeye = {oe for oe, _ in pairs}
    paired_rdkit = {rd for _, rd in pairs}
    errors = []
    for block in _readme_details(lines):
        where = f"README.md:{block.start + 1}"
        if block.is_open:
            errors.append(f"{where}: <details> must start closed")
        if block.engine is None:
            errors.append(f"{where}: <details> summary is not one of the two engine summaries")
        if block.engine == "openeye" and (block.start, block.end) not in paired_openeye:
            errors.append(f"{where}: OpenEye <details> is not followed by an RDKit one")
        if block.engine == "rdkit" and (block.start, block.end) not in paired_rdkit:
            errors.append(f"{where}: RDKit <details> has no OpenEye one before it")
    return errors


def _function_body_lines(function_source: str) -> list[str]:
    """Return the dedented body lines of the first function in *function_source*.

    The docstring, ``return`` statements, blank lines and comment-only lines are
    left out: the docs show the statements, and the example function returns the
    object the page displays.
    """
    lines = function_source.split("\n")
    func = next(node for node in ast.walk(ast.parse(function_source)) if isinstance(node, ast.FunctionDef))
    body = func.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        body = body[1:]
    if not body:
        return []
    returns = {
        number
        for statement in body
        if isinstance(statement, ast.Return)
        for number in range(statement.lineno, (statement.end_lineno or statement.lineno) + 1)
    }
    last = body[-1].end_lineno or body[-1].lineno
    kept = [lines[number - 1] for number in range(body[0].lineno, last + 1) if number not in returns]
    return [line for line in textwrap.dedent("\n".join(kept)).split("\n") if line.strip() and not line.lstrip().startswith("#")]


def page_code_lines(page_text: str, engine: str = "rdkit") -> list[str]:
    """Return the stripped ``code-block`` lines of a page that readers of one engine see.

    That is every code line outside the other engine's blocks: the engine's own
    blocks and the shared, engine-neutral blocks both count. Directive options
    are left out.

    :param page_text: The reStructuredText source of the page.
    :param engine: ``"rdkit"`` or ``"openeye"``.
    :returns: The non-blank code lines in source order.
    """
    lines = page_text.split("\n")
    other = {
        index
        for block in parse_engine_blocks(page_text)
        if block.engine in ENGINES and block.engine != engine
        for index in range(block.start, block.end)
    }
    code = []
    for index, line in enumerate(lines):
        if not _CODE_BLOCK.match(line) or index in other:
            continue
        indent = _indent(line)
        in_options = True
        for body in lines[index + 1 :]:
            if body.strip() and _indent(body) <= indent:
                break
            if not body.strip():
                in_options = False
            elif not (in_options and body.strip().startswith(":")):
                code.append(body.strip())
    return code


def snippet_mismatches(
    page_text: str, function_source: str, helpers: Collection[str] = (), engine: str = "rdkit"
) -> list[str]:
    """Find the lines of an example function's body that its page does not show.

    Each body line must equal, after stripping, a line of :func:`page_code_lines`,
    and the matches must come in the order of the body. A body line ``name = <expr>``
    also matches a page line that is the bare ``<expr>``, since the function has to
    keep the value it returns. A line ``name = <helper>()`` that calls one of
    *helpers* is skipped: the page shows that helper's code where it is defined.

    :param page_text: The reStructuredText source of the page.
    :param function_source: Source code holding the example function.
    :param helpers: Names of the functions defined in the example's module.
    :param engine: The engine whose readers see the code (see :func:`page_code_lines`).
    :returns: The body lines with no in-order match; empty when the page shows them all.
    """
    shown = page_code_lines(page_text, engine)
    mismatches = []
    cursor = 0
    for line in _function_body_lines(function_source):
        stripped = line.strip()
        assignment = _ASSIGNMENT.match(stripped)
        if assignment and any(assignment.group(1) == f"{name}()" for name in helpers):
            continue
        candidates = [stripped] + ([assignment.group(1)] if assignment else [])
        found = [shown.index(text, cursor) for text in candidates if text in shown[cursor:]]
        if found:
            cursor = min(found) + 1
        else:
            mismatches.append(line)
    return mismatches


def load_manifest() -> list[dict]:
    """Return the ``[[output]]`` entries of ``docs/engine_outputs.toml``.

    :returns: The entries in file order.
    """
    with (_REPO_ROOT / "docs" / "engine_outputs.toml").open("rb") as handle:
        return tomllib.load(handle).get("output", [])


def _read(path: str) -> str:
    return (_REPO_ROOT / path).read_text()


def _rst_pages() -> list[str]:
    """Return the repo-relative paths of every docs page, without build output or planning notes."""
    docs = _REPO_ROOT / "docs"
    return sorted(
        path.relative_to(_REPO_ROOT).as_posix()
        for path in docs.rglob("*.rst")
        if path.relative_to(docs).parts[0] not in _DOC_EXCLUDED_DIRS
    )


def _grid_tables(text: str) -> list[list[list[str]]]:
    """Return the rows of each grid table after "This context object has the following attributes".

    Cells are cut at the ``+`` positions of the table's first border, because a
    type such as ``float | None`` holds a ``|``. Continuation lines of a wrapped
    description, whose first three cells are empty, are left out.
    """
    tail = text.split("This context object has the following attributes", 1)[1]
    tables: list[list[list[str]]] = []
    edges: list[int] = []
    for line in tail.split("\n"):
        if not line.startswith(("    |", "    +")):
            edges = []
            continue
        if not edges:
            edges = [index for index, char in enumerate(line) if char == "+"]
            tables.append([])
        if line.startswith("    | "):
            cells = [line[start + 1 : end].strip() for start, end in itertools.pairwise(edges)]
            if any(cells[:3]):
                tables[-1].append(cells)
    return tables


def _readme_details(lines: list[str]) -> list[_Details]:
    blocks = []
    index = 0
    while index < len(lines):
        match = re.search(r"<details\b([^>]*)>", lines[index])
        if match is None:
            index += 1
            continue
        end = index + 1
        while end < len(lines) and "</details>" not in lines[end]:
            end += 1
        end = min(end + 1, len(lines))
        summary = next((line.strip() for line in lines[index:end] if "<summary>" in line), "")
        is_open = re.search(r"\bopen\b", match.group(1)) is not None
        blocks.append(_Details(index, end, _README_SUMMARIES.get(summary), is_open))
        index = end
    return blocks


def _pairs(path: str, text: str) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """Return the ``(start, end)`` line ranges of each OpenEye/RDKit pair on a page.

    For README.md the pairs are ``<details>`` elements separated by blank lines only.
    """
    if not path.endswith(".md"):
        return [((oe.start, oe.end), (rd.start, rd.end)) for oe, rd in _block_pairs(text)]
    lines = text.split("\n")
    blocks = _readme_details(lines)
    pairs = []
    for first, second in itertools.pairwise(blocks):
        if first.engine == "openeye" and second.engine == "rdkit" and _next_nonblank(lines, first.end) == second.start:
            pairs.append(((first.start, first.end), (second.start, second.end)))
    return pairs


def _page_outputs(path: str, text: str) -> list[_Output]:
    """Return every output a page shows, as a ``docs/``-relative path tagged with its engine view.

    README ``<img>`` sources lose their leading ``docs/``; RST targets are
    resolved against the page's directory under ``docs/``.
    """
    lines = text.split("\n")
    engine_at: dict[int, str] = {}
    outputs = []
    if path.endswith(".md"):
        for details in _readme_details(lines):
            if details.engine is not None:
                engine_at.update(dict.fromkeys(range(details.start, details.end), details.engine))
        for index, line in enumerate(lines):
            for img in _README_IMG.finditer(line):
                target = img.group(1).removeprefix("docs/")
                outputs.append(_Output(index, target, engine_at.get(index), False))
        return outputs
    for block in parse_engine_blocks(text):
        engine_at.update(dict.fromkeys(range(block.start, block.end), block.engine))
    page_dir = posixpath.dirname(posixpath.relpath(path, "docs"))
    for index, line in enumerate(lines):
        match = _RST_OUTPUT.match(line) or _RST_RAW_FILE.match(line)
        if match is None:
            continue
        target = match.group(1)
        target = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(page_dir, target))
        outputs.append(_Output(index, target, engine_at.get(index), match.re is _RST_RAW_FILE))
    return outputs


def _matches(entry: dict, target: str) -> bool:
    """Whether ``target`` is this entry's OpenEye output (a glob for ``shared`` entries)."""
    openeye = entry.get("openeye")
    if openeye is None:
        return False
    if entry["kind"] == "shared":
        return fnmatch.fnmatchcase(target, openeye)
    return target == openeye


PAIR = ".. engine:: openeye\n\n    a\n\n.. engine:: rdkit\n\n    b\n"

PAIR_WITH_IDENTIFIERS = (
    ".. engine:: openeye\n\n    mol = oechem.OEGraphMol()\n\n.. engine:: rdkit\n\n    mol = Chem.MolFromSmiles('C')\n"
)


# Helper unit tests


def test_parser_finds_flagged_and_nested_blocks():
    text = (
        "Intro\n\n.. engine:: openeye\n\n    a\n\n.. engine:: rdkit\n   :unpaired:\n\n    b\n\n"
        "- item\n\n  .. engine:: openeye\n\n      c\n"
    )
    blocks = parse_engine_blocks(text)
    assert [(b.engine, b.unpaired, b.indent) for b in blocks] == [
        ("openeye", False, 0),
        ("rdkit", True, 0),
        ("openeye", False, 2),
    ]


def test_pairing_accepts_an_adjacent_pair():
    assert pairing_errors("docs/quickstart.rst", PAIR) == []


def test_pairing_rejects_a_lone_openeye_block():
    assert pairing_errors("docs/quickstart.rst", ".. engine:: openeye\n\n    a\n\nshared\n")


def test_pairing_rejects_rdkit_first():
    assert pairing_errors("docs/quickstart.rst", ".. engine:: rdkit\n\n    b\n\n.. engine:: openeye\n\n    a\n")


def test_unpaired_is_allowed_only_in_the_named_places():
    lone = ".. engine:: rdkit\n   :unpaired:\n\n    note\n"
    assert pairing_errors("docs/migration-4.rst", "Title\n=====\n\n" + lone) == []
    assert (
        pairing_errors(
            "docs/dataframes.rst", "RDKit columns (rdpandas and rdpolars)\n-------------------------------------\n\n" + lone
        )
        == []
    )
    assert pairing_errors("docs/dataframes.rst", "Polars Integration\n------------------\n\n" + lone)
    assert pairing_errors("docs/quickstart.rst", lone)


def test_leakage_flags_toolkit_identifiers_in_shared_text():
    assert leakage_errors("docs/quickstart.rst", "Use ``oechem.OEGraphMol`` here.\n")
    assert leakage_errors("docs/quickstart.rst", "Call ``Chem.MolFromSmiles``.\n")
    assert leakage_errors("docs/quickstart.rst", "    import rdpandas\n")


def test_leakage_allows_engine_names_urls_and_quoted_engine_values():
    text = 'OpenEye and RDKit both work.\n\n    cnotebook.configure(engine="rdkit")\n\nSee https://www.rdkit.org/docs.\n'
    assert leakage_errors("docs/quickstart.rst", text) == []


def test_leakage_ignores_engine_blocks_and_the_exempt_section():
    assert leakage_errors("docs/quickstart.rst", PAIR_WITH_IDENTIFIERS) == []
    exempt = (
        "RDKit columns (rdpandas and rdpolars)\n-------------------------------------\n\n"
        "Catch it from oepandas or rdpandas.\n"
    )
    assert leakage_errors("docs/dataframes.rst", exempt) == []


def test_section_title_handles_overlines_and_heading_lines():
    lines = ["=====", "Top", "=====", "", "body", "", "Sub", "---", "", "more", ""]
    assert section_title(lines, 0) == "Top"
    assert section_title(lines, 4) == "Top"
    assert section_title(lines, 6) == "Sub"
    assert section_title(lines, 7) == "Sub"
    assert section_title(lines, 9) == "Sub"
    assert section_title(["Short", "--", "", "text"], 3) is None


SNIPPET_FUNCTION = "def f():\n    x = 1\n    return x\n"


def test_snippet_mismatches_reports_a_body_line_the_page_lacks():
    page = ".. engine:: rdkit\n\n    .. code-block:: python\n\n        y = 2\n"
    assert snippet_mismatches(page, SNIPPET_FUNCTION) == ["x = 1"]


def test_snippet_mismatches_accepts_a_page_that_shows_the_body():
    page = ".. engine:: rdkit\n\n    .. code-block:: python\n\n        x = 1\n        x\n"
    assert snippet_mismatches(page, SNIPPET_FUNCTION) == []


def test_snippet_mismatches_ignores_openeye_blocks():
    page = ".. engine:: openeye\n\n    .. code-block:: python\n\n        x = 1\n"
    assert snippet_mismatches(page, SNIPPET_FUNCTION) == ["x = 1"]


def test_snippet_mismatches_counts_shared_code_blocks():
    page = ".. code-block:: python\n    :caption: shared\n\n    x = 1\n"
    assert snippet_mismatches(page, SNIPPET_FUNCTION) == []


def test_snippet_mismatches_skips_calls_to_module_helpers():
    function = "def f():\n    df = frame()\n    df.plot()\n    return df\n"
    page = ".. code-block:: python\n\n    df.plot()\n"
    assert snippet_mismatches(page, function, helpers={"frame", "f"}) == []
    assert snippet_mismatches(page, function) == ["df = frame()"]


def test_snippet_mismatches_matches_an_assignment_to_a_bare_expression():
    function = "def f():\n    disp = show(mol)\n    return disp\n"
    page = ".. code-block:: python\n\n    show(mol)\n"
    assert snippet_mismatches(page, function) == []


def test_leakage_builds_the_heading_map_once(monkeypatch):
    calls = []
    real = _headings
    monkeypatch.setattr("tests.test_docs_engine_switch._headings", lambda lines: calls.append(1) or real(lines))
    leakage_errors("docs/dataframes.rst", "Title\n=====\n\n" + "plain line\n" * 50)
    assert len(calls) == 1


def test_readme_pairing_rejects_a_nonstandard_summary():
    text = "<details>\n<summary><b>Open Eye</b></summary>\n</details>\n"
    assert any("summary" in e for e in readme_pairing_errors(text))


# Page and manifest checks

NEUTRAL_PAGES = {
    "docs/parity_gallery.rst",
    "docs/capabilities.rst",
    "docs/engines.rst",
    "docs/styles.rst",
    "docs/migration-4.rst",
}


def test_engine_arguments_are_valid():
    """Every ``.. engine::`` directive names a known engine."""
    errors = []
    for path in _rst_pages():
        for block in parse_engine_blocks(_read(path)):
            if block.engine not in ENGINES:
                errors.append(f"{path}:{block.start + 1}: unknown engine {block.engine!r}")
    assert errors == []


def test_blocks_pair_on_every_page():
    """Every block has its counterpart, or is a permitted ``:unpaired:`` block."""
    errors = [error for path in _rst_pages() for error in pairing_errors(path, _read(path))]
    assert errors == []


def test_converted_pages_have_no_leakage():
    """Shared text on converted pages names no toolkit API."""
    errors = []
    for path in CONVERTED_PAGES:
        # README.md names both toolkits on purpose (install extras, feature list), so the
        # shared-text leakage rule applies to the .rst pages only.
        if not path.endswith(".rst"):
            continue
        assert path not in NEUTRAL_PAGES, f"{path} is engine-neutral and must not be converted"
        errors.extend(leakage_errors(path, _read(path)))
    assert errors == []


def test_converted_pages_have_a_pair_per_output():
    """Each non-shared output of a converted page sits in its own block pair."""
    manifest = load_manifest()
    errors = []
    for path in CONVERTED_PAGES:
        pairs = len(_pairs(path, _read(path)))
        outputs = sum(1 for entry in manifest if path in entry["used_by"] and entry["kind"] != "shared")
        if pairs < outputs:
            errors.append(f"{path}: {pairs} block pairs for {outputs} manifest outputs")
    assert errors == []


def test_manifest_entries_are_well_formed():
    """Every manifest entry follows the schema, and ids are unique."""
    errors = []
    seen = set()
    for number, entry in enumerate(load_manifest(), start=1):
        label = f"output #{number} ({entry.get('id')!r})"
        errors.extend(f"{label}: {problem}" for problem in _entry_problems(entry))
        if entry.get("id") in seen:
            errors.append(f"{label}: duplicate id")
        seen.add(entry.get("id"))
    assert errors == []


def test_manifest_paths_exist():
    """Every manifest output file is present under ``docs/``."""
    docs = _REPO_ROOT / "docs"
    errors = []
    for entry in load_manifest():
        openeye = entry.get("openeye")
        if openeye is not None:
            if entry["kind"] == "shared":
                if not any(docs.glob(openeye)):
                    errors.append(f"{entry['id']}: no file matches docs/{openeye}")
            elif not (docs / openeye).is_file():
                errors.append(f"{entry['id']}: docs/{openeye} is missing")
        rdkit = entry.get("rdkit")
        if rdkit is not None and not (docs / rdkit).is_file():
            errors.append(f"{entry['id']}: docs/{rdkit} is missing")
    assert errors == []


def test_rdkit_block_outputs_are_manifest_paths():
    """Every output shown in an RDKit block is one the manifest generates."""
    rdkit_paths = {entry["rdkit"] for entry in load_manifest() if "rdkit" in entry}
    errors = []
    for path in (*_rst_pages(), "README.md"):
        for output in _page_outputs(path, _read(path)):
            if output.engine == "rdkit" and output.target not in rdkit_paths:
                errors.append(f"{path}:{output.line + 1}: {output.target} is not a manifest rdkit path")
    assert errors == []


def test_manifest_outputs_appear_on_their_pages():
    """Each entry's outputs are shown on the converted pages that use it, in the right view."""
    errors = []
    for entry in load_manifest():
        for path in entry["used_by"]:
            if path not in CONVERTED_PAGES:
                continue
            outputs = _page_outputs(path, _read(path))
            openeye = entry.get("openeye")
            if openeye is not None:
                shown = [o.target for o in outputs if o.engine != "rdkit"]
                if not any(_matches(entry, target) for target in shown):
                    errors.append(f"{entry['id']}: {openeye} is not shown outside RDKit blocks of {path}")
            rdkit = entry.get("rdkit")
            if rdkit is not None and rdkit not in {o.target for o in outputs if o.engine == "rdkit"}:
                errors.append(f"{entry['id']}: {rdkit} is not shown in an RDKit block of {path}")
    assert errors == []


def test_converted_page_outputs_have_entries():
    """Every OpenEye or shared output on a converted page has a manifest entry."""
    manifest = load_manifest()
    errors = []
    for path in CONVERTED_PAGES:
        for output in _page_outputs(path, _read(path)):
            if output.engine == "rdkit" or not output.target.startswith("_static/"):
                continue
            if not any(_matches(entry, output.target) for entry in manifest):
                errors.append(f"{path}:{output.line + 1}: {output.target} has no manifest entry")
    assert errors == []


def test_unavailable_outputs_carry_the_note():
    """An OpenEye-only output is paired with an RDKit block that says so."""
    errors = []
    for entry in load_manifest():
        if entry["kind"] != "unavailable":
            continue
        for path in entry["used_by"]:
            if path not in CONVERTED_PAGES:
                continue
            text = _read(path)
            lines = text.split("\n")
            pairs = _pairs(path, text)
            hits = [o for o in _page_outputs(path, text) if o.engine == "openeye" and o.target == entry["openeye"]]
            if not hits:
                errors.append(f"{entry['id']}: {entry['openeye']} is not in an OpenEye block of {path}")
            for output in hits:
                partner = next((rd for oe, rd in pairs if oe[0] <= output.line < oe[1]), None)
                if partner is None or UNAVAILABLE_NOTE not in "\n".join(lines[partner[0] : partner[1]]):
                    errors.append(
                        f"{path}:{output.line + 1}: {entry['openeye']} lacks a paired {UNAVAILABLE_NOTE!r} note"
                    )
    assert errors == []


# Example-function lines a page leaves out on purpose, keyed by (entry id, stripped
# line), each with the reason from the function's docstring.
SNIPPET_DIVERGENCES: dict[tuple[str, str], str] = {
    ("c3d-full-ui", '.orient("resn LIG")'): "matches the orientation of the OpenEye 9Q03 output",
}


@pytest.mark.parametrize(("engine", "source_key"), [("rdkit", "source"), ("openeye", "openeye_source")])
def test_snippets_match_generator_bodies(engine, source_key):
    """The code a converted page shows each engine's readers is the code that generated its output."""
    errors = []
    for entry in load_manifest():
        file_part, _, func_name = entry.get(source_key, "").partition(":")
        if not func_name or not file_part.startswith("scripts/doc_examples/"):
            continue
        module_source = _read(file_part)
        functions = {node.name: node for node in ast.parse(module_source).body if isinstance(node, ast.FunctionDef)}
        assert func_name in functions, f"{entry['id']}: {file_part} has no function {func_name}"
        function_source = ast.get_source_segment(module_source, functions[func_name]) or ""
        for path in entry["used_by"]:
            if path not in CONVERTED_PAGES or not path.endswith(".rst"):
                continue
            page = _read(path)
            # A page with no code blocks (docs/index.rst shows outputs only, by design)
            # has no snippet to compare.
            if not page_code_lines(page, engine):
                continue
            errors.extend(
                f"{entry['id']} ({path}): {line}"
                for line in snippet_mismatches(page, function_source, helpers=functions, engine=engine)
                if (entry["id"], line.strip()) not in SNIPPET_DIVERGENCES
            )
    assert errors == []


_IMAGE_OPTION = re.compile(r"^\s*:(\w+):\s*(.*)$")


def _image_options(text: str, target: str, engine: str) -> list[dict[str, str]]:
    """Return the options of each ``image`` directive for *target* inside *engine* blocks of a page."""
    lines = text.split("\n")
    inside = {
        index
        for block in parse_engine_blocks(text)
        if block.engine == engine
        for index in range(block.start, block.end)
    }
    found = []
    for index, line in enumerate(lines):
        match = re.match(r"^\s*\.\.\s+image::\s*(\S+)\s*$", line)
        if match is None or match.group(1) != target or index not in inside:
            continue
        options = {}
        for option_line in lines[index + 1 :]:
            option = _IMAGE_OPTION.match(option_line)
            if option is None:
                break
            options[option.group(1)] = option.group(2)
        found.append(options)
    return found


def test_generated_depiction_pairs_show_at_the_same_scale():
    """Both engines' generated depictions are drawn at the same pixel ratio, so they need the same image options.

    Otherwise one engine's image shows at twice the size of the other's for the same example.
    """
    errors = []
    for entry in load_manifest():
        if entry["kind"] != "depiction" or "openeye_source" not in entry:
            continue
        for path in entry["used_by"]:
            if not path.endswith(".rst"):
                continue
            text = _read(path)
            openeye = _image_options(text, entry["openeye"], "openeye")
            rdkit = _image_options(text, entry["rdkit"], "rdkit")
            if not openeye or openeye != rdkit[: len(openeye)] or len(openeye) != len(rdkit):
                errors.append(f"{entry['id']} ({path}): openeye options {openeye} differ from rdkit {rdkit}")
    assert errors == []


def _literal(path: str, name: str) -> object:
    """Return the value of the module-level assignment *name* in *path*, which must be a literal."""
    tree = ast.parse(_read(path))
    for node in tree.body:
        targets = [node.target] if isinstance(node, ast.AnnAssign) else getattr(node, "targets", [])
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            assert node.value is not None
            return ast.literal_eval(node.value)
    raise AssertionError(f"{path} has no {name}")


def test_index_examples_show_the_same_molecules_with_both_engines():
    assert _literal("scripts/doc_examples/openeye/index.py", "MOLECULES") == _literal(
        "scripts/doc_examples/index.py", "MOLECULES"
    )


def test_readme_details_come_in_pairs():
    """README engine examples are closed OpenEye/RDKit pairs, OpenEye first."""
    assert readme_pairing_errors(_read("README.md")) == []


# Completeness checks

FULL_INVENTORY = {
    "docs/index.rst",
    "docs/installation.rst",
    "docs/quickstart.rst",
    "docs/rendering.rst",
    "docs/advanced_rendering.rst",
    "docs/configuration.rst",
    "docs/dataframes.rst",
    "docs/molgrid.rst",
    "docs/c3d.rst",
    "docs/migration-5.rst",
    "README.md",
}


def test_every_inventory_page_is_converted():
    """Every page with toolkit-specific examples is registered as converted."""
    assert set(CONVERTED_PAGES) == FULL_INVENTORY


def test_every_static_output_has_an_entry():
    """Every output file under ``docs/_static/`` is a manifest path, so no image lacks its counterpart.

    OpenEye outputs are the ``.png`` and ``.html`` files directly under
    ``_static/``, every file under ``_static/tables/`` and every file under
    ``_static/parity/``; each must be an entry's ``openeye`` path or match the
    ``shared`` glob. Every file under ``_static/rdkit/`` must be an entry's
    ``rdkit`` path.
    """
    static = _REPO_ROOT / "docs" / "_static"
    assert (static / "parity").is_dir() and (static / "rdkit").is_dir()
    manifest = load_manifest()
    rdkit_paths = {entry["rdkit"] for entry in manifest if "rdkit" in entry}
    openeye_files = [path for path in static.iterdir() if path.is_file() and path.suffix in {".png", ".html"}]
    for directory in ("parity", "tables"):
        openeye_files += [
            path for path in (static / directory).rglob("*") if path.is_file() and not path.name.startswith(".")
        ]
    errors = []
    for path in sorted(openeye_files):
        target = path.relative_to(_REPO_ROOT / "docs").as_posix()
        if not any(_matches(entry, target) for entry in manifest):
            errors.append(f"docs/{target} has no manifest entry")
    for path in sorted(p for p in (static / "rdkit").rglob("*") if not p.name.startswith(".")):
        target = path.relative_to(_REPO_ROOT / "docs").as_posix()
        if path.is_file() and target not in rdkit_paths:
            errors.append(f"docs/{target} is not a manifest rdkit path")
    assert errors == []


def test_rendering_option_tables_agree_on_names_types_and_defaults():
    text = _read("docs/rendering.rst")
    tables = _grid_tables(text)
    assert len(tables) == 2
    assert [row[:3] for row in tables[0]] == [row[:3] for row in tables[1]]
