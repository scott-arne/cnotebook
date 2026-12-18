import base64
import re

import pytest

pd = pytest.importorskip("pandas")
pl = pytest.importorskip("polars")

import importlib.util

import cnotebook.marimo_ext as me
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookWarning
from cnotebook.pandas_ext import render_dataframe
from cnotebook.polars_ext import render_polars_dataframe
from tests.conftest import installed
from tests.svg_html import SVG_DATA_URI, inline_svgs

SMILES = ["c1ccccc1O", "CCO", "C" * 130]


_TOOLKITS = {
    "openeye": ("openeye", "oepandas", "oepolars"),
    "rdkit": ("rdkit", "rdpandas", "rdpolars"),
}
_AVAILABLE = [name for name, modules in _TOOLKITS.items()
              if all(installed(m) for m in modules)]

# The toolkits disagree on the shared fixtures, and the warnings follow: OEChem's MCS finds
# nothing common to phenol and ethanol while RDKit's maps the C-O bond, and phenol and
# ethanol share tree-fingerprint bits but no RDKit path-fingerprint bit.
_ALIGN_WARNING = {
    "openeye": r"Depiction alignment failed for 2 of 5 rows",
    "rdkit": r"Depiction alignment failed for 1 of 5 rows",
}
_FINGERPRINT_WARNING = {
    "openeye": r"produced no per-bond attribution for 1 of 3 rows",
    "rdkit": r"Fingerprint overlap was empty for 1 of 3 rows",
}


@pytest.fixture(params=_AVAILABLE)
def toolkit(request):
    """One toolkit whose pandas and polars packages are installed."""
    return request.param


def _empty(toolkit):
    if toolkit == "openeye":
        from openeye import oechem

        return oechem.OEGraphMol()
    from rdkit import Chem

    return Chem.Mol()


def _mols(toolkit):
    from cnotebook.engines import get_engine

    engine = get_engine(toolkit)
    return [engine.from_smiles(s) for s in SMILES] + [None, _empty(toolkit)]


def _pandas_dtype(toolkit):
    import importlib

    return importlib.import_module(_TOOLKITS[toolkit][1]).MoleculeDtype()


def _polars_dtype(toolkit):
    import importlib

    return importlib.import_module(_TOOLKITS[toolkit][2]).MoleculeType()


_CANVAS = {
    "openeye": ("cnotebook.engines.openeye.canvas", "OpenEyeCanvas"),
    "rdkit": ("cnotebook.engines.rdkit.canvas", "RDKitCanvas"),
}


def _record_canvas_text(monkeypatch, toolkit) -> list[str]:
    """Record the text drawn on *toolkit*'s canvas; it is still drawn, so the images do not change."""
    module, name = _CANVAS[toolkit]
    canvas_cls = getattr(importlib.import_module(module), name)
    original = canvas_cls.draw_text
    drawn: list[str] = []

    def draw_text(self, x, y, text, **kwargs):
        drawn.append(text)
        return original(self, x, y, text, **kwargs)

    monkeypatch.setattr(canvas_cls, "draw_text", draw_text)
    return drawn


def _cells(html: str) -> list[str]:
    return re.findall(r"<td>(.*?)</td>", html, flags=re.DOTALL)


def _strip_svg_date(match: re.Match) -> str:
    # The creation date sits inside the base64 payload now, so decode, strip and re-encode it.
    svg = re.sub(r"Creation Date.*?-->", "", base64.b64decode(match.group(1)).decode("utf-8"))
    return "data:image/svg+xml;charset=utf-8;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _images(cells: list[str]) -> list[str]:
    return [re.sub(r"Creation Date.*?-->", "", SVG_DATA_URI.sub(_strip_svg_date, c)) for c in cells]


def _marimo_html(formatted) -> str:
    # Formatters return a _CtxBoundImage for molecules and a plain string (empty for None) otherwise;
    # every value, None included, goes through the formatter so the public path is what is compared.
    return formatted._mime_()[1] if hasattr(formatted, "_mime_") else str(formatted)


@pytest.mark.parametrize("image_format", ["svg", "png"])
def test_pandas_and_polars_render_identical_cells(toolkit, image_format, monkeypatch):
    pdf = pd.DataFrame({"mol": pd.Series(_mols(toolkit), dtype=_pandas_dtype(toolkit))})
    pdf["mol"].chem.set_render_options(image_format=image_format, device_pixel_ratio=1.0, max_heavy_atoms=100)
    pdf["mol"].chem.highlight("c1ccccc1")
    with pytest.warns(CNotebookWarning, match=_ALIGN_WARNING[toolkit]):
        pdf["mol"].chem.align_depictions("first")
    plf = pl.DataFrame([pl.Series("mol", _mols(toolkit), dtype=_polars_dtype(toolkit))])
    plf = plf.chem.set_render_options("mol", image_format=image_format, device_pixel_ratio=1.0, max_heavy_atoms=100)
    plf = plf.chem.highlight("mol", "c1ccccc1")
    with pytest.warns(CNotebookWarning, match=_ALIGN_WARNING[toolkit]):
        plf = plf.chem.align_depictions("mol", "first")
    pandas_cells = _images(_cells(render_dataframe(pdf, max_rows=0)))
    polars_cells = _images(_cells(render_polars_dataframe(plf, max_rows=0)))
    assert pandas_cells == polars_cells
    assert "width:200px;height:200px" in pandas_cells[-1]
    assert "width:200px;height:200px" in pandas_cells[2]
    assert pandas_cells[-1] != pandas_cells[2]  # the empty and too-large placeholders differ
    if image_format == "png":
        assert "data:image/png;base64," in pandas_cells[0]
        assert "data:image/png;base64," in pandas_cells[2]
        assert "data:image/png;base64," in pandas_cells[-1]
    else:
        assert "<svg" in inline_svgs(pandas_cells[0])
        assert "<svg" in inline_svgs(pandas_cells[2])
        assert "<svg" in inline_svgs(pandas_cells[-1])
        if toolkit == "openeye":
            assert "Empty Molecule" in inline_svgs(pandas_cells[-1])
            assert "Exceeds Max Heavy Atoms" in inline_svgs(pandas_cells[2])
    # RDKit's SVG draws text as glyph outlines and no PNG carries text, so the labels are read
    # from the canvas instead: each placeholder row, rendered alone, must give the same cell as
    # in the full frame and draw exactly its own labels.
    drawn = _record_canvas_text(monkeypatch, toolkit)
    for row, labels in ((2, ["Exceeds Max Heavy Atoms", "for Rendering"]), (-1, ["Empty Molecule"])):
        drawn.clear()
        assert _images(_cells(render_dataframe(pdf.iloc[[row]], max_rows=0))) == [pandas_cells[row]]
        assert drawn == labels


def test_marimo_formatters_match_table_renderers(toolkit, monkeypatch):
    # Drive the public formatter functions, not the private factory, so the frame adapters,
    # the backend-specific value access and the format_mapping wiring are all exercised.
    captured: dict[str, object] = {}

    def fake_table(frame, **kwargs):
        captured.update(kwargs)

        class _T:
            def _mime_(self):
                return ("text/html", "")

        return _T()

    monkeypatch.setattr(me, "table", fake_table)

    pdf = pd.DataFrame({"mol": pd.Series(_mols(toolkit), dtype=_pandas_dtype(toolkit))})
    pdf["mol"].chem.set_render_options(image_format="svg", max_heavy_atoms=100)
    pdf["mol"].chem.highlight("c1ccccc1")
    with pytest.warns(CNotebookWarning, match=_ALIGN_WARNING[toolkit]):
        pdf["mol"].chem.align_depictions("first")
    me.marimo_pandas_formatter(pdf)
    pandas_formatter = captured["format_mapping"]["mol"]
    pandas_marimo = [_marimo_html(pandas_formatter(m)) for m in pdf["mol"]]
    assert _images(pandas_marimo) == _images(_cells(render_dataframe(pdf, max_rows=0)))

    captured.clear()
    plf = pl.DataFrame([pl.Series("mol", _mols(toolkit), dtype=_polars_dtype(toolkit))])
    plf = plf.chem.set_render_options("mol", image_format="svg", max_heavy_atoms=100)
    with pytest.warns(CNotebookWarning, match=_ALIGN_WARNING[toolkit]):
        plf = plf.chem.highlight("mol", "c1ccccc1").chem.align_depictions("mol", "first")
    me.marimo_polars_formatter(plf)
    polars_formatter = captured["format_mapping"]["mol"]
    polars_marimo = [_marimo_html(polars_formatter(m)) for m in plf.get_column("mol").to_list()]
    assert _images(polars_marimo) == _images(_cells(render_polars_dataframe(plf, max_rows=0)))
    assert _images(polars_marimo) == _images(pandas_marimo)


def test_fingerprint_similarity_parity(toolkit):
    mols = _mols(toolkit)[:2] + [None]
    with pytest.warns(CNotebookWarning, match=_FINGERPRINT_WARNING[toolkit]):
        pdf = pd.DataFrame({"mol": pd.Series(mols, dtype=_pandas_dtype(toolkit))}).chem.fingerprint_similarity("mol")
    with pytest.warns(CNotebookWarning, match=_FINGERPRINT_WARNING[toolkit]):
        plf = pl.DataFrame([pl.Series("mol", mols, dtype=_polars_dtype(toolkit))]).chem.fingerprint_similarity("mol")
    assert list(pdf["fingerprint_tanimoto"].fillna(-1)) == [(-1 if t is None else t) for t in plf["fingerprint_tanimoto"].to_list()]
    ctx = CNotebookContext(image_format="svg")
    p_html = _images(_cells(render_dataframe(pdf[["target_similarity"]], ctx=ctx)))
    l_html = _images(_cells(render_polars_dataframe(plf.select("target_similarity"), ctx=ctx)))
    assert p_html == l_html


class TestOpenEyeOnly:
    """OEChem cannot produce an invalid molecule with atoms, so this branch is reached through a subclass."""

    @pytest.fixture(autouse=True)
    def _needs_openeye(self):
        if "openeye" not in _AVAILABLE:
            pytest.skip("needs OpenEye, oepandas and oepolars")

    def test_invalid_molecule_placeholder(self, monkeypatch):
        import oepandas
        import oepolars
        from openeye import oechem

        class _InvalidMol(oechem.OEGraphMol):
            """OEChem never yields an invalid molecule that still has atoms, so the defensive
            'Invalid Molecule' branch is reached through a subclass that reports itself invalid.

            The aligned fixture cannot carry one because alignment copies molecules
            (_copy() in cnotebook/core/columnops.py) which yields a plain valid OEGraphMol.
            """

            def IsValid(self):
                return False

        # Test the invalid-with-atoms branch without alignment (which normalizes the double).
        # Build frames with [valid, invalid, None], apply only set_render_options (no copying).
        valid = oechem.OEGraphMol()
        oechem.OESmilesToMol(valid, "CCO")
        invalid = _InvalidMol()
        oechem.OESmilesToMol(invalid, "CCO")
        mols = [valid, invalid, None]

        # Pandas path
        pdf = pd.DataFrame({"mol": pd.Series(mols, dtype=oepandas.MoleculeDtype())})
        pdf["mol"].chem.set_render_options(image_format="svg")
        pandas_cells = _cells(render_dataframe(pdf, max_rows=0))
        assert "Invalid Molecule" in inline_svgs(pandas_cells[1])
        assert pandas_cells[2] == ""

        # Polars path
        plf = pl.DataFrame([pl.Series("mol", mols, dtype=oepolars.MoleculeType())])
        plf = plf.chem.set_render_options("mol", image_format="svg")
        polars_cells = _cells(render_polars_dataframe(plf, max_rows=0))
        assert "Invalid Molecule" in inline_svgs(polars_cells[1])
        assert polars_cells[2] == ""

        # Marimo formatters
        captured: dict[str, object] = {}

        def fake_table(frame, **kwargs):
            captured.update(kwargs)

            class _T:
                def _mime_(self):
                    return ("text/html", "")

            return _T()

        monkeypatch.setattr(me, "table", fake_table)

        # Pandas formatter
        me.marimo_pandas_formatter(pdf)
        pandas_formatter = captured["format_mapping"]["mol"]
        pandas_marimo = [_marimo_html(pandas_formatter(m)) for m in pdf["mol"]]
        assert "Invalid Molecule" in inline_svgs(pandas_marimo[1])
        assert pandas_marimo[2] == ""

        # Polars formatter
        captured.clear()
        me.marimo_polars_formatter(plf)
        polars_formatter = captured["format_mapping"]["mol"]
        polars_marimo = [_marimo_html(polars_formatter(m)) for m in plf.get_column("mol").to_list()]
        assert "Invalid Molecule" in inline_svgs(polars_marimo[1])
        assert polars_marimo[2] == ""

        # All four outputs agree cell for cell
        assert _images(pandas_cells) == _images(polars_cells)
        assert _images(pandas_marimo) == _images(pandas_cells)
        assert _images(polars_marimo) == _images(polars_cells)
