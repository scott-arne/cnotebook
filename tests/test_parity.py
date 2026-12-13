"""OpenEye and RDKit drawings of the same coordinates agree within the C4 tolerances."""

import pytest

pytest.importorskip("openeye.oedepict")
pytest.importorskip("rdkit.Chem")

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import make_depiction, render_molecule
from cnotebook.styles import OPENEYE
from tests.parity import TOLERANCES, drawing_unit_px, failures, known_gap, measure_pair, parity_corpus, shared_pair

_METRICS = (*TOLERANCES, "wrong_colours")
_CASES = [
    pytest.param(name, smiles, scale, metric, id=f"{name}-{scale}-{metric}",
                 marks=[pytest.mark.xfail(strict=True, reason=known_gap(name, metric, scale))]
                 if known_gap(name, metric, scale) else [])
    for name, smiles in parity_corpus()
    for scale in (0.6, 1.0)
    for metric in _METRICS
]
_cache: dict[tuple[str, float], dict[str, float]] = {}


def _metrics(name, smiles, scale):
    key = (name, scale)
    if key not in _cache:
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", structure_scale=scale)
        oe_svg = render_molecule(oemol, format="svg", ctx=ctx).decode()
        rd_svg = render_molecule(rdmol, format="svg", ctx=ctx).decode()
        _cache[key] = measure_pair(oe_svg, rd_svg, rdmol, OPENEYE,
                                   oe_unit_px=drawing_unit_px(make_depiction(oemol, ctx=ctx).display),
                                   rd_unit_px=drawing_unit_px(make_depiction(rdmol, ctx=ctx).display))
    return _cache[key]


class TestParity:
    """One test per corpus molecule, structure scale and metric."""

    @pytest.mark.parametrize(("name", "smiles", "scale", "metric"), _CASES)
    def test_metric_within_tolerance(self, name, smiles, scale, metric):
        """The metric is within its C4 tolerance (or the molecule cannot exercise it)."""
        metrics = _metrics(name, smiles, scale)
        if metric not in metrics:
            pytest.skip(f"{name} has nothing to measure for {metric}")
        assert metric not in failures(metrics), f"{name} {metric} = {metrics[metric]:.4f}"


class TestDrawingUnit:
    """The RDKit bond scale comes from the atom centres RDKit drew, not from ``fixedBondLength``."""

    @staticmethod
    def _rd_display(smiles, **ctx_options):
        _oemol, rdmol = shared_pair(smiles)
        return make_depiction(rdmol, ctx=CNotebookContext(image_format="svg", **ctx_options)).display

    def test_unlabelled_bonds_are_drawn_at_the_fixed_bond_length(self):
        """Butane fits its panel, so the drawn scale is the configured one."""
        disp = self._rd_display("CCCC")
        assert drawing_unit_px(disp) == pytest.approx(disp.draw_options["fixedBondLength"], rel=0.01)

    @pytest.mark.parametrize("smiles", ["C[Mg]Br", "N.N.Cl[Pt]Cl", "[13CH3]O"])
    def test_detects_shrinking_when_every_bond_touches_a_label(self, smiles):
        """With every bond at a labelled atom, a panel too small for the structure shows up as a shorter bond.

        Halving the canvas makes RDKit shrink the structure; ``fixedBondLength`` stays the same.
        """
        disp = self._rd_display(smiles, structure_scale=1.0)
        small = disp.copy()
        small.width, small.height = disp.width / 2, disp.height / 2
        assert small.draw_options["fixedBondLength"] == disp.draw_options["fixedBondLength"]
        assert drawing_unit_px(small) < 0.75 * drawing_unit_px(disp)

    def test_metric_reports_the_drawn_shrinkage(self):
        """A canvas too small for methylmagnesium bromide makes RDKit draw it smaller; bond_length says so."""
        oemol, rdmol = shared_pair("C[Mg]Br")
        ctx = CNotebookContext(image_format="svg", structure_scale=1.0)
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        rd_disp.width, rd_disp.height = rd_disp.width * 0.8, rd_disp.height * 0.8
        oe_unit = drawing_unit_px(make_depiction(oemol, ctx=ctx).display)
        rd_unit = drawing_unit_px(rd_disp)
        assert rd_unit < 0.97 * rd_disp.draw_options["fixedBondLength"]
        metrics = measure_pair(render_molecule(oemol, format="svg", ctx=ctx).decode(),
                               rd_disp.render("svg").decode(), rdmol, OPENEYE,
                               oe_unit_px=oe_unit, rd_unit_px=rd_unit)
        assert metrics["bond_length"] == pytest.approx(rd_unit / oe_unit - 1.0)
        assert metrics["bond_length"] < -TOLERANCES["bond_length"]


class TestUntitledCanvas:
    """An untitled molecule keeps the title band on both engines, so the canvas sizes still agree (C4)."""

    @pytest.mark.parametrize("smiles", ["CC(=O)Oc1ccccc1C(=O)O", "c1ccccc1", "CCO"])
    def test_canvas_within_tolerance(self, smiles):
        oemol, rdmol = shared_pair(smiles)
        oemol.SetTitle("")
        rdmol.ClearProp("_Name")
        ctx = CNotebookContext(image_format="svg")
        oe_disp = make_depiction(oemol, ctx=ctx).display
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        assert rd_disp.title == ""
        assert rd_disp.width == pytest.approx(oe_disp.GetWidth(), rel=TOLERANCES["canvas_width"])
        assert rd_disp.height == pytest.approx(oe_disp.GetHeight(), rel=TOLERANCES["canvas_height"])
