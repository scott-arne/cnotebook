"""Layout checks for the example notebooks and apps under ``examples/``.

The OpenEye and RDKit examples live in two mirrored trees. A file's name starts with
its engine (``openeye_`` or ``rdkit_``), so the name says which toolkit a notebook uses
when it is open in Jupyter Lab; without that prefix the two trees have the same
relative paths. These tests read the files only; they need no kernel, no marimo and no
OpenEye license, so they run in every pytest job. The RDKit per-pair checks skip
until the RDKit counterpart of an example exists.
"""

import ast
import json
import re
import textwrap
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent

EXAMPLES = _REPO_ROOT / "examples"

EXAMPLE_PATHS: tuple[str, ...] = (
    "01-basics/pandas_jupyter.ipynb",
    "01-basics/pandas_marimo.py",
    "01-basics/polars_jupyter.ipynb",
    "01-basics/polars_marimo.py",
    "01-basics/pandas_query_jupyter.ipynb",
    "01-basics/pandas_svg_jupyter.ipynb",
    "02-molgrid/molgrid_jupyter.ipynb",
    "02-molgrid/molgrid_marimo.py",
    "03-clusters/pandas_clusters_jupyter.ipynb",
    "03-clusters/pandas_clusters_marimo.py",
    "03-clusters/polars_clusters_jupyter.ipynb",
    "03-clusters/polars_clusters_marimo.py",
    "04-c3d/c3d_jupyter.ipynb",
    "04-c3d/c3d_marimo.py",
    "05-styles/style_jupyter.ipynb",
    "05-styles/style_marimo.py",
)

ENGINE_DIRS = {"openeye": EXAMPLES / "openeye", "rdkit": EXAMPLES / "rdkit"}


def engine_path(engine: str, rel: str) -> str:
    """Put the engine prefix on the file name of an :data:`EXAMPLE_PATHS` entry.

    :param engine: ``"openeye"`` or ``"rdkit"``.
    :param rel: Example path without the prefix, relative to an engine directory.
    :returns: The path of that engine's file, relative to its engine directory.
    """
    folder, name = rel.rsplit("/", 1)
    return f"{folder}/{engine}_{name}"

_EXAMPLE_SUFFIXES = {".ipynb", ".py"}
_FENCE = re.compile(r"^\s*(```|~~~)")
_OPENEYE_IMPORT = re.compile(r"^\s*(import|from)\s+(openeye|oepandas|oepolars)\b")
_README_EXAMPLE_LINK = re.compile(r"\]\((examples/[^)\s]+)\)")


def example_files(root: Path) -> set[str]:
    """List the example files under a directory.

    Editors and Jupyter leave ignored copies behind (``.ipynb_checkpoints``,
    ``__pycache__``); those are not examples, so any path with a component that
    starts with ``.`` or equals ``__pycache__`` is left out.

    :param root: Directory to search.
    :returns: POSIX paths, relative to ``root``, of every ``.ipynb`` and ``.py`` file.
    """
    found = set()
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        if path.is_file() and path.suffix in _EXAMPLE_SUFFIXES:
            found.add(rel.as_posix())
    return found


def _cell_source(cell: dict) -> str:
    """Join a notebook cell's source, which nbformat allows as a string or a list of lines.

    :param cell: A cell from a parsed ``.ipynb`` file.
    :returns: The cell source as one string.
    """
    source = cell.get("source", "")
    return source if isinstance(source, str) else "".join(source)


def _notebook_cell_sources(path: Path, cell_type: str) -> list[str]:
    """Read the sources of a notebook's cells of one type, in cell order.

    :param path: Path of the ``.ipynb`` file.
    :param cell_type: ``"markdown"`` or ``"code"``.
    :returns: One source string per matching cell.
    """
    notebook = json.loads(path.read_text())
    return [_cell_source(cell) for cell in notebook["cells"] if cell["cell_type"] == cell_type]


def _md_call_text(node: ast.expr) -> str | None:
    """Rebuild the text of a ``mo.md`` argument.

    An f-string keeps its literal parts and has each formatted value replaced by
    ``{}``, so headings written inside f-strings are still found.

    :param node: The first argument of a ``mo.md(...)`` call.
    :returns: The text, or ``None`` when the argument is not a string literal or f-string.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(str(value.value))
            else:
                parts.append("{}")
        return "".join(parts)
    return None


def _marimo_markdown_texts(path: Path) -> list[str]:
    """Read the markdown texts of a marimo app in source order.

    ``ast.walk`` does not visit nodes in source order, so the calls are sorted by
    position; marimo indents the text inside each cell, so it is dedented.

    :param path: Path of the marimo ``.py`` file.
    :returns: The dedented first argument of every ``mo.md(...)`` call.
    """
    calls = []
    for node in ast.walk(ast.parse(path.read_text())):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "md"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "mo"
            and node.args
        ):
            text = _md_call_text(node.args[0])
            if text is not None:
                calls.append(((node.lineno, node.col_offset), textwrap.dedent(text)))
    return [text for _, text in sorted(calls)]


def markdown_headings(path: Path) -> list[str]:
    """List the markdown headings of a Jupyter notebook or marimo app, in source order.

    A heading is a line starting with ``#`` in a Jupyter markdown cell or in the
    text passed to ``mo.md(...)``; lines inside fenced code blocks are skipped.

    :param path: Path of the ``.ipynb`` or ``.py`` example.
    :returns: The heading lines, without trailing whitespace.
    """
    if path.suffix == ".ipynb":
        texts = _notebook_cell_sources(path, "markdown")
    else:
        texts = _marimo_markdown_texts(path)
    headings = []
    for text in texts:
        in_fence = False
        for line in text.splitlines():
            if _FENCE.match(line):
                in_fence = not in_fence
            elif not in_fence and line.startswith("#"):
                headings.append(line.rstrip())
    return headings


def readme_example_links(text: str) -> list[str]:
    """List the targets of Markdown links into ``examples/``, in order.

    :param text: Markdown source, such as ``README.md``.
    :returns: Each link target that starts with ``examples/``.
    """
    return _README_EXAMPLE_LINK.findall(text)


def openeye_imports(path: Path) -> list[str]:
    """List the imports of ``openeye``, ``oepandas`` or ``oepolars`` in an example.

    :param path: Path of a notebook, whose code cells are read, or of a ``.py`` file.
    :returns: The matching import lines, stripped of surrounding whitespace.
    """
    if path.suffix == ".ipynb":
        lines = "\n".join(_notebook_cell_sources(path, "code")).splitlines()
    else:
        lines = path.read_text().splitlines()
    return [line.strip() for line in lines if _OPENEYE_IMPORT.match(line)]


def _rdkit_counterpart(rel: str) -> Path:
    """Locate the RDKit copy of an example, skipping the test while it is missing.

    :param rel: Example path relative to an engine directory.
    :returns: The path of the RDKit example.
    """
    path = ENGINE_DIRS["rdkit"] / engine_path("rdkit", rel)
    if not path.is_file():
        pytest.skip(f"examples/rdkit/{engine_path('rdkit', rel)} not written yet")
    return path


# Helper tests


def test_example_files_skips_checkpoints_and_caches(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.py").write_text("")
    (tmp_path / "a" / ".ipynb_checkpoints").mkdir()
    (tmp_path / "a" / ".ipynb_checkpoints" / "x-checkpoint.py").write_text("")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "y.py").write_text("")
    (tmp_path / "b.ipynb").write_text("{}")
    (tmp_path / "c.sdf").write_text("")
    assert example_files(tmp_path) == {"a/x.py", "b.ipynb"}


def test_markdown_headings_reads_jupyter_markdown_and_skips_fences(tmp_path):
    nb_path = tmp_path / "nb.ipynb"
    nb_path.write_text(
        json.dumps(
            {
                "cells": [
                    {
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": ["# A\n", "```\n", "# not a heading\n", "```\n", "## B"],
                    },
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "execution_count": None,
                        "outputs": [],
                        "source": ["# comment"],
                    },
                    {"cell_type": "markdown", "metadata": {}, "source": "### C"},
                ],
                "metadata": {},
                "nbformat": 4,
                "nbformat_minor": 5,
            }
        )
    )
    assert markdown_headings(nb_path) == ["# A", "## B", "### C"]


def test_markdown_headings_reads_marimo_fstrings_in_source_order(tmp_path):
    app_path = tmp_path / "app.py"
    app_path.write_text(
        textwrap.dedent(
            '''\
            import marimo

            app = marimo.App()


            @app.cell
            def _(mo):
                mo.md(r"""
                # Title
                """)
                return


            @app.cell
            def _(mo, n):
                mo.md(f"""
                ### Selected {n}
                """)
                return


            @app.cell
            def _(mo):
                # not markdown
                mo.md("## Last")
                return
            '''
        )
    )
    assert markdown_headings(app_path) == ["# Title", "### Selected {}", "## Last"]


def test_openeye_imports_finds_toolkit_imports(tmp_path):
    py_path = tmp_path / "app.py"
    py_path.write_text(
        "import oepandas as oepd\n"
        "from openeye import oechem\n"
        "import rdpandas\n"
        "# import openeye\n"
    )
    assert openeye_imports(py_path) == ["import oepandas as oepd", "from openeye import oechem"]


# Repository tests


@pytest.mark.parametrize("engine", sorted(ENGINE_DIRS))
def test_engine_examples_are_the_example_paths(engine):
    assert example_files(ENGINE_DIRS[engine]) == {engine_path(engine, rel) for rel in EXAMPLE_PATHS}


def test_engine_path_prefixes_the_file_name():
    assert engine_path("rdkit", "02-molgrid/molgrid_marimo.py") == "02-molgrid/rdkit_molgrid_marimo.py"


def test_no_example_files_outside_engine_dirs():
    stray = {p for p in example_files(EXAMPLES) if p.split("/")[0] not in {"openeye", "rdkit", "assets"}}
    assert stray == set()


def test_readme_example_links_resolve():
    links = readme_example_links((_REPO_ROOT / "README.md").read_text())
    assert links
    missing = [target for target in links if not (_REPO_ROOT / target).is_file()]
    assert missing == []


def test_readme_example_notebooks_section_links_every_example():
    text = (_REPO_ROOT / "README.md").read_text()
    section = text.split("\n## Example Notebooks\n", 1)[1].split("\n## ", 1)[0]
    expected = {f"examples/{engine}/{engine_path(engine, rel)}" for engine in ENGINE_DIRS for rel in EXAMPLE_PATHS}
    assert set(readme_example_links(section)) == expected


@pytest.mark.parametrize("rel", EXAMPLE_PATHS)
def test_rdkit_example_has_no_openeye_imports(rel):
    assert openeye_imports(_rdkit_counterpart(rel)) == []


@pytest.mark.parametrize("rel", EXAMPLE_PATHS)
def test_pair_headings_match(rel):
    rdkit_path = _rdkit_counterpart(rel)
    assert markdown_headings(rdkit_path) == markdown_headings(ENGINE_DIRS["openeye"] / engine_path("openeye", rel))


@pytest.mark.parametrize("rel", [p for p in EXAMPLE_PATHS if p.endswith(".ipynb")])
def test_rdkit_notebook_is_executed(rel):
    notebook = json.loads(_rdkit_counterpart(rel).read_text())
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    unexecuted = [
        index
        for index, cell in enumerate(code_cells)
        if _cell_source(cell).strip() and cell.get("execution_count") is None
    ]
    assert unexecuted == []
    outputs = [output for cell in code_cells for output in cell.get("outputs", [])]
    assert outputs
    assert [output for output in outputs if output.get("output_type") == "error"] == []
