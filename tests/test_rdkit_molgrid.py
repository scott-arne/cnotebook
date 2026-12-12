"""MolGrid with RDKit molecules, mixed toolkits and SMILES input (spec D8)."""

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
