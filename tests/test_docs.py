"""Checks that guard the documented API against the shipped one."""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent


def test_add_style_examples_use_style_then_selection():
    """Every ``add_style`` example passes the style before the selection."""
    for path in ("README.md", "docs/c3d.rst"):
        text = (_REPO_ROOT / path).read_text()
        assert 'add_style({"chain"' not in text, path
        assert re.search(r'add_style\("cartoon",\s*\{"chain": "A"\}', text), path


def test_migration_guide_covers_every_breaking_change():
    """The migration guide carries every identifier of the breaking-change ledger."""
    text = (_REPO_ROOT / "docs/migration-4.rst").read_text()
    for number in range(1, 24):
        assert f"M{number:02d}" in text, f"M{number:02d} missing from the migration guide"


def test_molgrid_docs_use_autodoc():
    """The MolGrid reference is generated from the class, not hand-written."""
    text = (_REPO_ROOT / "docs/molgrid.rst").read_text()
    assert ".. autoclass:: cnotebook.grid.MolGrid" in text
    assert "width=200, height=200" not in text


def test_rendering_docs_defaults_match_code():
    """The rendering options table states the defaults the context actually has."""
    from cnotebook.core.context import CNotebookContext

    text = (_REPO_ROOT / "docs/rendering.rst").read_text()
    ctx = CNotebookContext()
    assert f"``{ctx.atom_label_font_scale}``" in text
    assert "device_pixel_ratio" in text and "``2.0``" in text


_DISPLAY_BLOCK_SOURCES = (
    "README.md",
    "docs/c3d.rst",
    "docs/molgrid.rst",
    "docs/dataframes.rst",
    "docs/rendering.rst",
    "docs/quickstart.rst",
)


def _markdown_python_blocks(text):
    """Yield ``(line_number, block_lines)`` for every fenced Python block in *text*."""
    lines = text.split("\n")
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped.startswith("```") and stripped[3:].strip().lower() in ("python", "py"):
            start = index + 1
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                index += 1
            yield start + 1, lines[start:index]
        index += 1


def _rst_python_blocks(text):
    """Yield ``(line_number, block_lines)`` for every ``code-block:: python`` in *text*."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        match = re.match(r"^(\s*)\.\.\s+code-block::\s*(python|py)\s*$", line)
        if match is None:
            continue
        indent = len(match.group(1))
        cursor = index + 1
        # Skip the directive's own options and the blank line before the content.
        while cursor < len(lines) and (
            not lines[cursor].strip()
            or re.match(rf"^\s{{{indent + 1},}}:\w[\w-]*:", lines[cursor])
        ):
            cursor += 1
        start = cursor
        while cursor < len(lines) and (
            not lines[cursor].strip() or len(lines[cursor]) - len(lines[cursor].lstrip()) > indent
        ):
            cursor += 1
        yield start + 1, lines[start:cursor]


def _python_blocks(path, text):
    """Yield every Python code block of *text*, whichever markup *path* uses."""
    if path.endswith(".md"):
        yield from _markdown_python_blocks(text)
    else:
        yield from _rst_python_blocks(text)


def test_display_is_the_last_statement_of_its_example():
    """A block that displays a widget ends there, so a notebook actually renders it.

    ``display()`` returns a displayable object rather than publishing one, so a
    statement after it in the same cell means the widget is discarded and the
    interaction that follows has no front end to talk to.
    """
    for path in _DISPLAY_BLOCK_SOURCES:
        text = (_REPO_ROOT / path).read_text()
        for line_number, block in _python_blocks(path, text):
            if not any(".display(" in line for line in block):
                continue
            body = [
                line for line in block if line.strip() and not line.strip().startswith("#")
            ]
            assert ".display(" in body[-1], (
                f"{path}:{line_number}: the block continues after display(); "
                f"last statement is {body[-1].strip()!r}"
            )


_SEMVER_LITERAL = r"""["']([0-9]+\.[0-9]+\.[0-9]+[^"']*)["']"""


def _gui_bundle_version():
    """Return the version the 3dmol GUI bundle reports on its host API object."""
    text = (_REPO_ROOT / "cnotebook/core/static/3dmol-gui.js").read_text()
    direct = re.search(r"version\s*:\s*" + _SEMVER_LITERAL, text)
    if direct is not None:
        return direct.group(1)
    # Minification moves the literal into a module-level binding, so the host API
    # object only points at an identifier; resolve it before reading the string.
    indirect = re.search(r"version\s*:\s*([A-Za-z_$][\w$]*)\s*[,}]", text)
    assert indirect is not None, "3dmol-gui.js exposes no version on its host API"
    name = indirect.group(1)
    assignment = re.search(rf"\b{re.escape(name)}\s*=\s*" + _SEMVER_LITERAL, text)
    assert assignment is not None, f"3dmol-gui.js never assigns {name!r} a version"
    return assignment.group(1)


def test_embedded_c3d_documents_ship_the_current_viewer():
    """Every embedded viewer document carries the GUI bundle this package ships.

    The ``c3d-*.html`` files under ``docs/_static``, the RDKit ones in ``docs/_static/rdkit``
    included, are generated artifacts that inline the bundle, so a bundle upgrade that is
    not followed by a regeneration leaves the documentation demonstrating a viewer the
    release no longer installs.
    """
    version = _gui_bundle_version()
    documents = sorted((_REPO_ROOT / "docs/_static").glob("**/c3d-*.html"))
    assert documents, "no embedded C3D viewer documents found"
    for path in documents:
        text = path.read_text()
        # The OpenEye and RDKit copies share file names, so report the path.
        name = path.relative_to(_REPO_ROOT).as_posix()
        assert "window.c3d" in text, f"{name}: no window.c3d host API"
        assert version in text, f"{name}: does not embed GUI bundle version {version}"


def test_font_scale_range_is_documented_as_a_recommendation():
    """Nothing states the 0.5 to 2.0 font scale range as a hard limit.

    The context validates only finite values greater than zero, so the range is
    advice; every place that quotes it has to say so.
    """
    paths = [
        *sorted(p.relative_to(_REPO_ROOT).as_posix() for p in (_REPO_ROOT / "docs").glob("*.rst")),
        "README.md",
        "cnotebook/core/context.py",
    ]
    for path in paths:
        for number, line in enumerate((_REPO_ROOT / path).read_text().split("\n"), start=1):
            if "0.5 to 2.0" in line or "0.5-2.0" in line:
                assert "recommend" in line.lower(), f"{path}:{number}: {line.strip()!r}"


_MIGRATION_5 = range(1, 18)


def test_migration_5_guide_covers_every_breaking_change():
    """The 5.0 migration guide and the changelog carry every N identifier."""
    guide = (_REPO_ROOT / "docs/migration-5.rst").read_text()
    changelog = (_REPO_ROOT / "CHANGELOG.md").read_text()
    for number in _MIGRATION_5:
        assert f"N{number:02d}" in guide, f"N{number:02d} missing from the migration guide"
        assert f"N{number:02d}" in changelog, f"N{number:02d} missing from the changelog"


def test_new_pages_are_in_the_toctree():
    """Every 5.0 page is reachable from the index."""
    index = (_REPO_ROOT / "docs/index.rst").read_text()
    for page in ("engines", "styles", "capabilities", "parity_gallery", "migration-5"):
        assert (_REPO_ROOT / "docs" / f"{page}.rst").is_file(), page
        assert f"   {page}\n" in index, page


def test_capability_matrix_covers_section_13():
    """The capability page lists every row of the spec's section 13 table."""
    text = (_REPO_ROOT / "docs/capabilities.rst").read_text()
    for row in ("Cogwheel highlight", "Approximate MCS", "Fingerprint aligner", "Fingerprint ``maccs``",
                "Loading MOL2", "Design units", "``OEScalarGrid`` maps", "Display callbacks"):
        assert row in text, row


def test_installation_names_every_extra():
    """The installation page documents the extras pyproject defines."""
    text = (_REPO_ROOT / "docs/installation.rst").read_text()
    for extra in ("openeye", "rdkit", "oepandas", "oepolars", "rdpandas", "rdpolars", "notebook", "all"):
        assert f"cnotebook[{extra}]" in text, extra


def test_rdkit_query_column_example_runs():
    """The rdpandas query-column example in the dataframes guide runs and makes query columns."""
    pytest.importorskip("rdkit")
    pytest.importorskip("rdpandas")
    text = (_REPO_ROOT / "docs/dataframes.rst").read_text()
    after = text.split("rdpandas query columns use", 1)[1]
    body = after.split(".. code-block:: python", 1)[1]
    lines = []
    for line in body.split("\n")[1:]:
        # The block ends at the first non-blank line indented no deeper than the directive.
        if line.strip() and not line.startswith("        "):
            break
        lines.append(line)
    # A fresh interpreter, because pandas keeps one .chem accessor per session: when an
    # earlier test has imported oepandas, its accessor would make an OpenEye query column.
    script = textwrap.dedent("\n".join(lines)) + '\nprint(queries["Query"].dtype, len(queries))\n'
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=_REPO_ROOT, capture_output=True, text=True, timeout=300, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["rdquery", "2"]


def test_docstring_fields_for_stage_six_text():
    """The MolGrid, _coerce_item, prepare_2d and make_fingerprint docstrings keep valid reST fields."""
    pytest.importorskip("rdkit")
    import inspect

    from cnotebook.engines.rdkit import depict, fingerprints
    from cnotebook.grid import grid

    orientation = inspect.getdoc(grid.MolGrid.__init__).split(":param depict_orientation:")[1]
    assert "oedepict" not in orientation.split(":param max_heavy_atoms:")[0]
    coerce = inspect.getdoc(grid._coerce_item)
    assert ":param item:" in coerce and ":returns:" in coerce
    prepare = inspect.getdoc(depict.prepare_2d).splitlines()
    assert prepare.index(next(line for line in prepare if line.startswith(":returns:"))) == len(prepare) - 1
    assert "query molecule" in inspect.getdoc(fingerprints.make_fingerprint)


def test_installation_license_heading_is_neutral_and_keeps_the_old_anchor():
    text = (_REPO_ROOT / "docs/installation.rst").read_text()
    assert ".. _openeye-toolkits-license:\n\n" in text
    assert "OpenEye Toolkits License\n---" not in text


def test_capabilities_lists_where_the_engines_draw_differently():
    text = (_REPO_ROOT / "docs/capabilities.rst").read_text()
    head = "Where the engines draw differently\n"
    assert head in text
    section = text.split(head, 1)[1].split("\n\n\n", 1)[0].split("\n---", 1)[-1]
    paragraphs = [p for p in section.split("\n\n") if p.strip() and not p.startswith("---")]
    assert len(paragraphs) >= 8
    for phrase in ("existing display", "unreadable first", "bond_width_scaling", "-10.7%", "+2.10", "auto_scale",
                   "past the canvas", "6-17%"):
        assert phrase in section, phrase
    assert "``rdkit``" not in section
