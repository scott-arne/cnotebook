"""Source checks for the OpenEye/RDKit engine blocks and the docs output manifest.

These tests read the docs sources and ``docs/engine_outputs.toml`` only; they
need neither Sphinx nor cnotebook, so they run in every pytest job.
"""

import fnmatch
import itertools
import posixpath
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent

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

KINDS = {"depiction", "table", "c3d-page", "screenshot", "unavailable", "shared"}
_GENERATED_KINDS = {"depiction", "table", "c3d-page", "screenshot"}
_SCREENSHOT_KEYS = {"viewport", "scale", "capture", "actions", "wait_for"}
_ENTRY_KEYS = {"id", "kind", "used_by", "openeye", "rdkit", "source"} | _SCREENSHOT_KEYS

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


def _is_string_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _entry_problems(entry: dict) -> list[str]:
    """Return the schema problems of one manifest entry."""
    problems = [f"unknown key {key!r}" for key in sorted(set(entry) - _ENTRY_KEYS)]
    kind = entry.get("kind")
    if not isinstance(entry.get("id"), str) or not entry["id"]:
        problems.append("id must be a non-empty string")
    if kind not in KINDS:
        return [*problems, f"kind {kind!r} is not one of {sorted(KINDS)}"]
    used_by = entry.get("used_by")
    if not _is_string_list(used_by) or not used_by:
        problems.append("used_by must be a non-empty list of paths")
    else:
        problems.extend(f"used_by path {path} does not exist" for path in used_by if not (_REPO_ROOT / path).is_file())
    if kind == "table":
        if "openeye" in entry:
            problems.append("table entries have no openeye key")
    elif not isinstance(entry.get("openeye"), str):
        problems.append("openeye is required")
    problems.extend(
        f"{key} must be a relative path without '..'"
        for key in ("openeye", "rdkit")
        if isinstance(entry.get(key), str)
        and (posixpath.isabs(entry[key]) or ".." in entry[key].split("/"))
    )
    if kind in _GENERATED_KINDS:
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
        # A wait takes its milliseconds as a number: the capture script rejects a string.
        if not isinstance(actions, list) or not all(
            isinstance(a, list) and a and isinstance(a[0], str) and all(isinstance(x, str) or _is_number(x) for x in a[1:])
            for a in actions
        ):
            problems.append("actions must be a list of [verb, args...] lists of strings and numbers")
    else:
        problems.extend(f"{key} is only allowed for screenshots" for key in sorted(_SCREENSHOT_KEYS & set(entry)))
    return problems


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
            if openeye is not None and entry["kind"] != "table":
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
            if output.engine == "rdkit" or output.raw_file or not output.target.startswith("_static/"):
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
    ``_static/`` and every file under ``_static/parity/``; each must be an
    entry's ``openeye`` path or match the ``shared`` glob. Every file under
    ``_static/rdkit/`` must be an entry's ``rdkit`` path.
    """
    static = _REPO_ROOT / "docs" / "_static"
    assert (static / "parity").is_dir() and (static / "rdkit").is_dir()
    manifest = load_manifest()
    rdkit_paths = {entry["rdkit"] for entry in manifest if "rdkit" in entry}
    openeye_files = [path for path in static.iterdir() if path.is_file() and path.suffix in {".png", ".html"}]
    openeye_files += [path for path in (static / "parity").rglob("*") if path.is_file() and not path.name.startswith(".")]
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
