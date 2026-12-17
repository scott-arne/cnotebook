"""The rdkit and acs1996 built-in style presets."""

import dataclasses
import re
import warnings

import pytest

from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import render_molecule
from cnotebook.styles import BUILTIN_STYLES, get_style, list_styles, register_style
from cnotebook.styles.presets import ACS1996, OPENEYE, RDKIT, REFERENCE_BOND_LENGTH

DEFAULT_BOND_PX = REFERENCE_BOND_LENGTH * CNotebookContext().structure_scale
"""Bond length in pixels at the default context: 22.5."""

SMILES = "COC(=O)[C@H](c1ccccc1Cl)N1CCc2sccc2C1"
"""Clopidogrel: N, O, S and Cl labels, a double bond and a stereocentre."""


def _label_em_per_bond(style):
    """Label font size over bond length at the default atom label font scale, before rounding."""
    return style.atom_label_font_size * 4 / 3 / REFERENCE_BOND_LENGTH * CNotebookContext().atom_label_font_scale


class TestRegistry:
    """Both presets are built in, like openeye."""

    @pytest.mark.parametrize("preset", [RDKIT, ACS1996])
    def test_registered_and_protected(self, preset):
        """Each preset is registered under its name and cannot be replaced."""
        assert preset.name in BUILTIN_STYLES
        assert preset.name in list_styles()
        assert get_style(preset.name) is preset
        with pytest.raises(ValueError, match=preset.name):
            register_style(dataclasses.replace(preset, bond_width=5.0), replace=True)
        assert get_style(preset.name) is preset

    def test_names(self):
        """The presets are named rdkit and acs1996."""
        assert (RDKIT.name, ACS1996.name) == ("rdkit", "acs1996")


class TestRDKitPreset:
    """rdkit: RDKit's default drawing values, hard-coded so importing them never imports RDKit."""

    @pytest.fixture
    def rdkit_defaults(self):
        rdMolDraw2D = pytest.importorskip("rdkit.Chem.Draw.rdMolDraw2D")
        return rdMolDraw2D.MolDraw2DSVG(10, 10).drawOptions()

    def test_atom_colors_match_the_installed_rdkit(self, rdkit_defaults):
        """Every element takes RDKit's default palette colour; unlisted elements use its fallback."""
        palette = dict(rdkit_defaults.getAtomPalette())
        fallback = palette.pop(-1)
        palette.pop(0)
        assert RDKIT.default_atom_color.to_floats()[:3] == pytest.approx(fallback[:3], abs=1 / 255)
        for z in range(1, 119):
            expected = palette.get(z, fallback)[:3]
            actual = RDKIT.atom_colors.get(z, RDKIT.default_atom_color).to_floats()[:3]
            assert actual == pytest.approx(expected, abs=1 / 255), z

    def test_drawing_values_match_the_installed_rdkit(self, rdkit_defaults):
        """Double bond spacing, line width and highlight colour are RDKit's defaults."""
        assert RDKIT.double_bond_offset == pytest.approx(rdkit_defaults.multipleBondOffset)
        assert RDKIT.bond_width == pytest.approx(rdkit_defaults.bondLineWidth)
        assert RDKIT.highlight_color.to_floats()[:3] == pytest.approx(rdkit_defaults.highlightColour[:3], abs=1 / 255)

    def test_first_highlight_colour_is_rdkits(self):
        """A highlight that names no colour takes the palette's first colour, so that one is RDKit's pink."""
        assert RDKIT.highlight_palette[0] == RDKIT.highlight_color
        assert len(RDKIT.highlight_palette) == len(OPENEYE.highlight_palette)

    def test_label_size_matches_rdkit(self):
        """RDKit draws labels 0.4 bond lengths tall at 22.5 px bonds (its 0.6 font scale over 1.5 A bonds)."""
        Chem = pytest.importorskip("rdkit.Chem")
        from rdkit.Chem import rdDepictor
        from rdkit.Chem.Draw import rdMolDraw2D

        mol = Chem.MolFromSmiles("CCO")
        rdDepictor.Compute2DCoords(mol)
        drawer = rdMolDraw2D.MolDraw2DSVG(-1, -1)
        drawer.drawOptions().fixedBondLength = DEFAULT_BOND_PX / rdMolDraw2D.MeanBondLength(mol)
        drawer.DrawMolecule(mol)
        assert _label_em_per_bond(RDKIT) == pytest.approx(drawer.FontSize() / DEFAULT_BOND_PX, rel=1e-3)

    def test_label_gap_and_title(self):
        """RDKit's unpadded label gap and its legend at the bottom."""
        assert RDKIT.atom_label_gap == pytest.approx(0.054)
        assert RDKIT.title_location == "bottom"


class TestACS1996Preset:
    """acs1996: ChemDraw's ACS Document 1996 style sheet, in proportion to cnotebook's default bond."""

    def test_black_atoms_and_bonds(self):
        """Every element, the fallback and the bonds are black."""
        black = (0, 0, 0)
        assert all((c.r, c.g, c.b) == black for c in ACS1996.atom_colors.values())
        assert set(ACS1996.atom_colors) >= set(range(1, 119))
        assert (ACS1996.default_atom_color.r, ACS1996.default_atom_color.g, ACS1996.default_atom_color.b) == black
        assert (ACS1996.bond_color.r, ACS1996.bond_color.g, ACS1996.bond_color.b) == black
        assert (ACS1996.title_color.r, ACS1996.title_color.g, ACS1996.title_color.b) == black

    def test_style_sheet_proportions(self):
        """Fixed length 14.4 pt, line width 0.6 pt, bond spacing 18%, Arial 10 pt, margin width 1.6 pt."""
        assert ACS1996.bond_width / DEFAULT_BOND_PX == pytest.approx(0.6 / 14.4)
        assert ACS1996.bond_width_scaling is False
        assert ACS1996.double_bond_offset == pytest.approx(0.18)
        assert _label_em_per_bond(ACS1996) == pytest.approx(10 / 14.4)
        assert ACS1996.atom_label_gap == pytest.approx(1.6 / 10)
        assert ACS1996.font_family == "sans"
        assert ACS1996.title_location == "bottom"


def _molecule(engine):
    if engine == "openeye":
        oechem = pytest.importorskip("openeye.oechem")
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, SMILES)
        mol.SetTitle("clopidogrel")
        return mol
    Chem = pytest.importorskip("rdkit.Chem")
    mol = Chem.MolFromSmiles(SMILES)
    mol.SetProp("_Name", "clopidogrel")
    return mol


_BLACK_OR_WHITE = re.compile(r"^(none|black|white|#0{3}|#0{6}|#f{3}|#f{6}|rgb\(0,\s*0,\s*0\))$", re.IGNORECASE)


@pytest.mark.parametrize("engine", ["openeye", "rdkit"])
class TestRendering:
    """Both engines draw both presets without warnings; acs1996 has no colour."""

    @pytest.mark.parametrize("preset", [RDKIT, ACS1996])
    def test_no_warnings(self, engine, preset):
        """Nothing in a built-in preset is beyond either engine."""
        from cnotebook.core import errors

        errors._reset_warn_once()
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            render_molecule(_molecule(engine), format="png", style=preset.name)

    def test_acs1996_svg_is_black_and_white(self, engine):
        """Every stroke and fill in the SVG is black, white or none."""
        svg = render_molecule(_molecule(engine), format="svg", style="acs1996").decode()
        colours = set(re.findall(r"(?:stroke|fill)[=:]\s*['\"]?([^;'\" >]+)", svg))
        assert colours
        assert {c for c in colours if not _BLACK_OR_WHITE.match(c)} == set()
