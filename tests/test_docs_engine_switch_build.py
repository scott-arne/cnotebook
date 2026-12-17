"""Build tests for the local ``engine`` Sphinx directive and the engine bar."""

import io
import os
import re
from pathlib import Path

import pytest

try:
    import sphinx.application
    from sphinx.util.docutils import docutils_namespace
except ImportError:
    if os.environ.get("CNOTEBOOK_REQUIRE_SPHINX") == "1":
        raise
    pytest.skip("sphinx is not installed", allow_module_level=True)

try:
    import sphinx_rtd_theme  # noqa: F401
except ImportError:
    if os.environ.get("CNOTEBOOK_REQUIRE_SPHINX") == "1":
        raise
    pytest.skip("sphinx_rtd_theme is not installed", allow_module_level=True)

_REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS = _REPO_ROOT / "docs"

_CONF = f"""\
import sys
sys.path.insert(0, {str(DOCS / "_ext")!r})
extensions = ["engine_switch"]
html_theme = "sphinx_rtd_theme"
templates_path = [{str(DOCS / "_templates")!r}]
"""

_INDEX = """\
Sample
======

.. toctree::

   page2

.. engine:: openeye

   Body for OpenEye.

.. engine:: rdkit

   Body for RDKit.

.. engine:: rdkit
   :unpaired:

   Unpaired note.
"""

_PAGE2 = """\
Second page
===========

One shared paragraph.
"""

_BAD_INDEX = """\
Sample
======

.. engine:: chemaxon

   Body line.
"""


def build(path: Path, buildername: str, index: str = _INDEX) -> Path:
    """Write the sample project under ``path`` and build it.

    :param path: Empty directory that receives the project.
    :param buildername: Sphinx builder name.
    :param index: Contents of ``index.rst``.
    :returns: The output directory.
    :raises RuntimeError: When the build logs a warning or an error. Sphinx
        reports these through its exit status rather than an exception.
    """
    (path / "conf.py").write_text(_CONF)
    (path / "index.rst").write_text(index)
    (path / "page2.rst").write_text(_PAGE2)
    out = path / f"_build_{buildername}"
    doctrees = path / f"_doctrees_{buildername}"
    warnings = io.StringIO()
    # The namespace unregisters nodes and directives after the build, so a
    # second build in the same process does not warn about re-registration.
    with docutils_namespace():
        app = sphinx.application.Sphinx(
            str(path), str(path), str(out), str(doctrees), buildername,
            warningiserror=True, status=None, warning=warnings,
        )
        app.build()
    if app.statuscode != 0:
        raise RuntimeError(f"Sphinx build failed: {warnings.getvalue()}")
    return out


@pytest.fixture(scope="module")
def html_build(tmp_path_factory):
    return build(tmp_path_factory.mktemp("engine_html"), "html")


@pytest.fixture(scope="module")
def text_build(tmp_path_factory):
    return build(tmp_path_factory.mktemp("engine_text"), "text")


def test_blocks_carry_engine_classes(html_build):
    index = (html_build / "index.html").read_text()
    assert re.search(r'class="[^"]*\bengine-block\b[^"]*\bengine-openeye\b', index)
    assert re.search(r'class="[^"]*\bengine-block\b[^"]*\bengine-rdkit\b', index)
    # The paired and the unpaired block; counting class attributes, not the bare
    # string, so a repeated class name inside one attribute cannot pass for two.
    assert len(re.findall(r'class="[^"]*\bengine-block\b[^"]*\bengine-rdkit\b', index)) == 2
    assert len(re.findall(r'class="[^"]*\bengine-block\b[^"]*\bengine-openeye\b', index)) == 1


def test_blocks_start_with_their_label(html_build):
    index = (html_build / "index.html").read_text()
    assert '<p class="engine-label">OpenEye Toolkits</p>' in index
    assert '<p class="engine-label">RDKit</p>' in index


def test_bar_is_on_every_page_above_the_breadcrumbs(html_build):
    for name in ("index.html", "page2.html"):
        page = (html_build / name).read_text()
        assert 'class="engine-bar"' in page, name
        assert '<label for="engine-select">Engine:</label>' in page, name
        # Without autocomplete="off", Firefox can restore a stale choice on reload.
        assert '<select id="engine-select" autocomplete="off">' in page, name
        assert '<option value="openeye">OpenEye Toolkits</option>' in page, name
        assert '<option value="rdkit">RDKit</option>' in page, name
        assert page.index('class="engine-bar"') < page.index('class="wy-breadcrumbs"'), name


def test_script_and_stylesheet_load_in_the_head(html_build):
    page = (html_build / "page2.html").read_text()
    head = page[: page.index("</head>")]
    assert re.search(r'<script src="[^"]*_static/js/engine-switch\.js[^"]*"></script>', head)
    assert "_static/css/engine-switch.css" in head


def test_text_builder_keeps_both_engines_labelled(text_build):
    lines = (text_build / "index.txt").read_text().splitlines()
    for expected in ("Body for OpenEye.", "Body for RDKit.", "Unpaired note."):
        assert expected in lines
    # Each label is its own line, apart from the body text that also names the engine.
    assert lines.count("OpenEye Toolkits") == 1
    assert lines.count("RDKit") == 2  # the paired and the unpaired block


def test_unknown_engine_fails_the_build(tmp_path):
    with pytest.raises(Exception, match="chemaxon"):
        build(tmp_path, "html", index=_BAD_INDEX)


def test_css_hides_the_other_engine_only_when_scripted():
    css = (DOCS / "_static/css/engine-switch.css").read_text()
    assert re.search(r'html\.engine-js\[data-engine="openeye"\]\s+\.engine-rdkit\s*\{\s*display:\s*none', css)
    assert re.search(r'html\.engine-js\[data-engine="rdkit"\]\s+\.engine-openeye\s*\{\s*display:\s*none', css)
    assert re.search(r'(^|\})\s*\.engine-bar\s*\{[^}]*display:\s*none', css)
    assert re.search(r'html\.engine-js\s+\.engine-label\s*\{\s*display:\s*none', css)
