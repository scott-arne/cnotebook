"""OpenEye and RDKit drawings of the same coordinates agree within the C4 tolerances."""

import re

import pytest

pytest.importorskip("openeye.oedepict")
pytest.importorskip("rdkit.Chem")

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import make_depiction, render_molecule
from cnotebook.styles import OPENEYE
from tests.parity import (
    KNOWN_GAPS,
    PARITY_SCALES,
    TOLERANCES,
    drawing_unit_px,
    failures,
    known_gap,
    measure_pair,
    parity_corpus,
    parse_rdkit_svg,
    shared_pair,
)

_METRICS = (*TOLERANCES, "wrong_colours")
_CASES = [
    pytest.param(name, smiles, scale, metric, id=f"{name}-{scale}-{metric}",
                 marks=[pytest.mark.xfail(strict=True, reason=known_gap(name, metric, scale))]
                 if known_gap(name, metric, scale) else [])
    for name, smiles in parity_corpus()
    for scale in PARITY_SCALES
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


class TestKnownGaps:
    def test_every_gap_names_a_corpus_molecule_metric_and_scale(self):
        names = {name for name, _smiles in parity_corpus()}
        for (name, metric), gap in KNOWN_GAPS.items():
            assert name in names, name
            assert metric in _METRICS, (name, metric)
            assert gap.scales and set(gap.scales) <= set(PARITY_SCALES), (name, metric)

    def test_a_gap_applies_only_at_its_scales(self):
        assert known_gap("atp", "title_bottom", 0.6) and known_gap("atp", "title_bottom", 1.0)
        assert known_gap("atorvastatin", "title_bottom", 1.0)
        assert known_gap("atorvastatin", "title_bottom", 0.6) is None


class TestParserCoverage:
    PENICILLIN = dict(parity_corpus())["penicillin-g"]

    def _svgs(self):
        oemol, rdmol = shared_pair(self.PENICILLIN)
        ctx = CNotebookContext(image_format="svg")
        return (render_molecule(oemol, format="svg", ctx=ctx).decode(),
                render_molecule(rdmol, format="svg", ctx=ctx).decode(), rdmol)

    def test_wedges_are_parsed(self):
        _oe, rd_svg, rdmol = self._svgs()
        geometry = parse_rdkit_svg(rd_svg)
        # RDKit draws the one wedge bond in pieces, and the piece count depends on the release
        # (two on 2026.09, three on 2025.09.2), so only the totals and the bond are pinned.
        bond_paths = len(re.findall(r"<path class='bond-", rd_svg))
        assert len(geometry.segments) + len(geometry.wedges) == bond_paths >= rdmol.GetNumBonds()
        assert len(geometry.wedges) >= 2
        assert {wedge.atoms for wedge in geometry.wedges} == {(5, 6)}

    def test_every_glyph_of_an_atom_is_colour_checked(self):
        oe_svg, rd_svg, rdmol = self._svgs()
        assert measure_pair(oe_svg, rd_svg, rdmol, OPENEYE)["wrong_colours"] == 0
        # atom 6 draws two glyph paths; recolour the second one
        paths = list(re.finditer(r"(<path class='atom-6' d='[^']+' fill=')(#[0-9A-Fa-f]{6})", rd_svg))
        assert len(paths) == 2
        second = paths[1]
        broken = rd_svg[:second.start(2)] + "#00FF00" + rd_svg[second.end(2):]
        assert measure_pair(oe_svg, broken, rdmol, OPENEYE)["wrong_colours"] >= 1

    def test_a_wedge_in_the_wrong_colour_is_counted(self):
        oe_svg, rd_svg, rdmol = self._svgs()
        broken = rd_svg.replace("fill:#0000FF;fill-rule:evenodd;fill-opacity:1;stroke:#0000FF",
                                "fill:#00FF00;fill-rule:evenodd;fill-opacity:1;stroke:#00FF00", 1)
        assert broken != rd_svg
        assert measure_pair(oe_svg, broken, rdmol, OPENEYE)["wrong_colours"] >= 1

    def test_a_parser_that_captures_no_bonds_fails_loudly(self):
        oe_svg, rd_svg, rdmol = self._svgs()
        stripped = re.sub(r"<path class='bond-[^>]*>", "", rd_svg)
        with pytest.raises(AssertionError, match="parsed no bond segments"):
            measure_pair(oe_svg, stripped, rdmol, OPENEYE)

    @pytest.mark.parametrize("name", ["alkane-c120", "polyglycine-30"])
    def test_a_placeholder_on_both_sides_is_not_a_parser_failure(self, name):
        oemol, rdmol = shared_pair(dict(parity_corpus())[name])
        ctx = CNotebookContext(image_format="svg")
        metrics = measure_pair(render_molecule(oemol, format="svg", ctx=ctx).decode(),
                               render_molecule(rdmol, format="svg", ctx=ctx).decode(), rdmol, OPENEYE)
        assert "bond_length" not in metrics


def test_bond_length_metric_is_the_ratio_of_drawing_units():
    oemol, rdmol = shared_pair("CCO")
    ctx = CNotebookContext(image_format="svg")
    metrics = measure_pair(render_molecule(oemol, format="svg", ctx=ctx).decode(),
                           render_molecule(rdmol, format="svg", ctx=ctx).decode(), rdmol, OPENEYE,
                           oe_unit_px=20.0, rd_unit_px=25.0)
    assert metrics["bond_length"] == pytest.approx(0.25)
