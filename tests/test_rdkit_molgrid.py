"""MolGrid with RDKit molecules, mixed toolkits and SMILES input (spec D8)."""

import math
import re

import pytest

pytest.importorskip("rdkit")
pytest.importorskip("anywidget")

from rdkit import Chem

from cnotebook import engines
from cnotebook.core.types import Orientation
from cnotebook.grid import MolGrid
from cnotebook.grid.grid import BEST_FIT_ORIENTATION


def _mol(smiles, title, **props):
    mol = Chem.MolFromSmiles(smiles)
    mol.SetProp("_Name", title)
    for key, value in props.items():
        mol.SetProp(key, value)
    return mol


@pytest.fixture
def rdkit_default():
    engines.set_engine_preference("rdkit")
    yield
    engines.set_engine_preference(None)


class TestScaleBondWidths:
    """The engine member MolGrid uses to thin bonds on small cards."""

    def test_scales_from_the_original_width(self):
        """The width is max(1, original * factor), and repeated calls do not compound."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction

        rd = engines.get_engine("rdkit")
        disp = make_depiction(Chem.MolFromSmiles("CCO"), ctx=CNotebookContext()).display
        original = disp.draw_options["bondLineWidth"]
        rd.scale_bond_widths(disp, 0.75)
        assert disp.draw_options["bondLineWidth"] == pytest.approx(max(1.0, original * 0.75))
        rd.scale_bond_widths(disp, 0.75)
        assert disp.draw_options["bondLineWidth"] == pytest.approx(max(1.0, original * 0.75))
        rd.scale_bond_widths(disp, 0.1)
        assert disp.draw_options["bondLineWidth"] == 1.0

    def test_thinning_after_widening_scales_from_the_original_width(self):
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction

        rd = engines.get_engine("rdkit")
        disp = make_depiction(Chem.MolFromSmiles("c1ccccc1O"), ctx=CNotebookContext()).display
        rd.scale_bond_widths(disp, 3.0)
        assert disp.draw_options["bondLineWidth"] == 6.0
        rd.scale_bond_widths(disp, 0.5)
        assert disp.draw_options["bondLineWidth"] == 1.0                   # 0.5 * the original 2.0, not 0.5 * 6.0
        rd.scale_bond_widths(disp, 1.0)
        assert disp.draw_options["bondLineWidth"] == 2.0
        assert disp._ink_fits(disp.width, disp.height - disp.title_band())  # the measurement matches again

    def test_default_width_below_one_is_floored_and_drops_the_measurement(self):
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction
        from cnotebook.styles import OPENEYE

        rd = engines.get_engine("rdkit")
        ctx = CNotebookContext(style=OPENEYE.derive("thin", bond_width=0.5))
        disp = make_depiction(Chem.MolFromSmiles("c1ccccc1O"), ctx=ctx).display
        rd.scale_bond_widths(disp, 0.5)
        assert disp.draw_options["bondLineWidth"] == 1.0                   # the 1 px floor is wider than the default 0.5
        assert not disp._ink_fits(disp.width, disp.height - disp.title_band())

    def test_thinner_bonds_keep_the_measured_layout(self):
        """Thinning cannot grow the measured ink, so the display still draws at its own scale."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction

        rd = engines.get_engine("rdkit")
        disp = make_depiction(Chem.MolFromSmiles("c1ccccc1O"), ctx=CNotebookContext()).display
        assert disp._ink_fits(disp.width, disp.height - disp.title_band())
        rd.scale_bond_widths(disp, 0.6)
        assert disp._ink_fits(disp.width, disp.height - disp.title_band())

    def test_wider_bonds_drop_the_measured_layout(self):
        """Wider strokes may outgrow the measured ink, so RDKit fits the drawing itself."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction

        rd = engines.get_engine("rdkit")
        disp = make_depiction(Chem.MolFromSmiles("c1ccccc1O"), ctx=CNotebookContext()).display
        rd.scale_bond_widths(disp, 3.0)
        assert not disp._ink_fits(disp.width, disp.height - disp.title_band())

    def test_grid_draws_the_thinned_width(self):
        """A molecule shrunk to fit an auto-scaled card is drawn with the thinned stroke."""
        decane = _mol("OC(=O)CCCCCCCCCCCCCCCCCC(=O)O", "diacid")
        grid = MolGrid([decane], width=200, height=160, auto_scale=True, image_format="svg")
        disp = grid._create_molecule_display(grid._prepare_molecule_for_rendering(decane))
        default = disp.draw_options["defaultBondLineWidth"]
        assert disp.draw_options["bondLineWidth"] < default
        assert disp._drawer("svg").drawOptions().bondLineWidth == pytest.approx(disp.draw_options["bondLineWidth"])


_LONG_DIACID = "OC(=O)" + "C" * 40 + "C(=O)O"
_BOND_PATH = re.compile(r"<path class='bond-\d+ atom-(\d+) atom-(\d+)' d='M ([-\d.]+),([-\d.]+) L ([-\d.]+),([-\d.]+)'")


def _grid_display(mol, **kwargs):
    grid = MolGrid([mol], width=200, height=160, image_format="svg", **kwargs)
    return grid, grid._create_molecule_display(grid._prepare_molecule_for_rendering(mol))


def _svg_bond_px(disp, first, last):
    """Bond length in pixels as drawn, read from the SVG.

    Single bonds between bare carbons start and end on the atom centres, so the drawn
    distance between atoms *first* and *last* over their coordinate distance is the drawn
    scale; distant atoms keep the SVG's 0.1 px rounding small.
    """
    from cnotebook.engines.rdkit.depict import bond_unit_length

    centres = {}
    for match in _BOND_PATH.finditer(disp.render("svg").decode()):
        begin, end, x0, y0, x1, y1 = match.groups()
        centres[int(begin)] = (float(x0), float(y0))
        centres[int(end)] = (float(x1), float(y1))
    conf = disp.mol.GetConformer()
    coord = (conf.GetAtomPosition(first) - conf.GetAtomPosition(last)).Length()
    drawn = math.dist(centres[first], centres[last])
    return drawn / coord * bond_unit_length(disp.mol)


class TestDrawnScale:
    """``display_scale`` reports the bond length RDKit draws at, so MolGrid thins bonds in fixed-scale cards."""

    def test_shrunk_structure_reports_the_drawn_scale(self):
        """A chain too long for a 200x160 card reports the scale RDKit fits it at, and its bonds are thinned."""
        rd = engines.get_engine("rdkit")
        grid, disp = _grid_display(_mol(_LONG_DIACID, "diacid"))
        scale = rd.display_scale(disp)
        assert scale < grid._baseline_scale / 2
        # The drawn chain in the SVG is an independent reading of the scale.
        assert scale == pytest.approx(_svg_bond_px(disp, 5, 40), abs=0.05)
        expected = max(1.0, disp.draw_options["defaultBondLineWidth"] * scale / grid._baseline_scale)
        assert disp.draw_options["bondLineWidth"] == pytest.approx(expected)
        assert disp.draw_options["bondLineWidth"] < disp.draw_options["defaultBondLineWidth"]
        assert disp._drawer("svg").drawOptions().bondLineWidth == pytest.approx(expected)

    def test_thinning_keeps_the_drawn_scale(self):
        """RDKit's own fit ignores the stroke width, so the thinned display still draws at the reported scale."""
        rd = engines.get_engine("rdkit")
        _grid, disp = _grid_display(_mol(_LONG_DIACID, "diacid"))
        wide = disp.copy()
        wide.draw_options["bondLineWidth"] = wide.draw_options["defaultBondLineWidth"]
        assert rd.display_scale(disp) == pytest.approx(rd.display_scale(wide))
        assert rd.display_scale(disp) == pytest.approx(_svg_bond_px(disp, 5, 40), abs=0.05)
        # Thinning re-keys the measurement, which still does not fit, so RDKit keeps fitting the drawing.
        assert not disp._ink_fits(disp.width, disp.height - disp.title_band())

    def test_fitting_structure_keeps_the_requested_scale(self):
        """A molecule that fits the card reports the requested scale and keeps its stroke."""
        rd = engines.get_engine("rdkit")
        grid, disp = _grid_display(_mol("c1ccccc1CCO", "phenethyl alcohol"))
        assert rd.display_scale(disp) == grid._baseline_scale == disp.bond_px
        assert "defaultBondLineWidth" not in disp.draw_options

    @pytest.mark.parametrize("smiles", [_LONG_DIACID, "OC(=O)" + "C" * 18 + "C(=O)O",
                                        "Clc1ccc(cc1)C(c1ccccc1)N1CCN(CC1)CCOCC(=O)O"])
    def test_engines_agree_on_the_shrunk_scale(self, smiles):
        """Both engines report a similar scale for the same shrunk molecule and card.

        The engines lay out and fit the structure with their own geometry (2D layout,
        label sizes, how far ink may reach into the margins), so the scales are not equal.
        Measured over 8 molecules on 120x100, 200x160 and 300x240 cards, RDKit's scale is
        0.874 to 1.087 times OpenEye's (here 0.895, 0.919 and 1.084); the bound is 15%.
        Before the fix RDKit reported the unshrunk 22.5 px here, 1.5 to 4.1 times OpenEye's.
        """
        if "openeye" not in engines.available_engines():
            pytest.skip("needs OpenEye")
        oe = engines.get_engine("openeye")
        rd = engines.get_engine("rdkit")
        _grid, oe_disp = _grid_display(oe.from_smiles(smiles))
        _grid, rd_disp = _grid_display(_mol(smiles, "shrunk"))
        assert oe.display_scale(oe_disp) < _grid._baseline_scale
        assert rd.display_scale(rd_disp) == pytest.approx(oe.display_scale(oe_disp), rel=0.15)


class TestRDKitItems:
    """Rendering and metadata for RDKit molecules."""

    def test_render_item(self):
        """Each item renders to an image tag."""
        grid = MolGrid([_mol("c1ccccc1O", "phenol"), _mol("CCO", "ethanol")])
        html = grid.render_item(0)
        assert "<img" in html or "<svg" in html

    def test_items_use_engine_metadata(self):
        """Title, SMILES and SD fields come from the RDKit engine."""
        grid = MolGrid([_mol("CCO", "ethanol", activity="5.2")])
        item = grid.items()[0]
        assert item["smiles"] == "CCO"
        assert item["title"] == "ethanol"

    @pytest.mark.parametrize("orientation", [BEST_FIT_ORIENTATION, Orientation.HORIZONTAL, Orientation.VERTICAL])
    def test_orientations_render(self, orientation):
        """Best fit and both fixed orientations render on RDKit."""
        grid = MolGrid([_mol("CCCCCCCCCCO", "decanol")], depict_orientation=orientation)
        assert grid.render_item(0)

    def test_search_smarts(self):
        """SMARTS search uses RDKit matching and skips query molecules."""
        grid = MolGrid([_mol("c1ccccc1O", "phenol"), _mol("CCO", "ethanol"), Chem.MolFromSmarts("c1ccccc1")])
        assert grid.search_smarts("c1ccccc1") == ([0], None)

    def test_invalid_smarts(self):
        """An invalid pattern reports an error and no matches."""
        indices, error = MolGrid([_mol("CCO", "ethanol")]).search_smarts("c1cc(")
        assert indices == []
        assert error is not None

    def test_export_rows_carry_smiles(self):
        """CSV/SMILES export rows use the engine's SMILES."""
        rows = MolGrid([_mol("CCO", "ethanol")])._prepare_export_data()
        assert rows[0]["smiles"] == "CCO"


class TestSmilesInput:
    """SMILES strings are parsed by the default engine."""

    def test_strings_become_default_engine_molecules(self, rdkit_default):
        """With the rdkit preference, strings become RDKit molecules."""
        grid = MolGrid(["CCO", "c1ccccc1"])
        assert [item["smiles"] for item in grid.items()] == ["CCO", "c1ccccc1"]
        assert all(engines.engine_for(m)[0].name == "rdkit" for m in grid._molecules)

    def test_invalid_smiles_renders_a_placeholder(self, rdkit_default):
        """An unparsable string becomes an invalid molecule, not an error."""
        grid = MolGrid(["C1CC"])
        assert grid.render_item(0)


class TestMixedToolkits:
    """Lists mixing OpenEye and RDKit molecules."""

    def test_each_item_renders_with_its_own_engine(self):
        """Both items render and both match a SMARTS search."""
        if "openeye" not in engines.available_engines():
            pytest.skip("needs both toolkits")
        oe_mol = engines.get_engine("openeye").from_smiles("c1ccccc1N")
        grid = MolGrid([oe_mol, _mol("c1ccccc1O", "phenol")])
        assert grid.render_item(0) and grid.render_item(1)
        assert grid.search_smarts("c1ccccc1") == ([0, 1], None)
