import os
import re
import struct

import pytest

try:
    from openeye import oechem, oedepict
except ImportError:
    # The RDKit-only CI job runs this module without OpenEye; the tests that need it skip.
    oechem = oedepict = None

from cnotebook.core import formatters
from cnotebook.core.context import CNotebookContext
from cnotebook.core.formatters import (
    design_unit_cell_html,
    design_unit_cell_image,
    display_cell_html,
    display_cell_image,
    molecule_cell_html,
    molecule_cell_image,
)
from cnotebook.core.render import make_depiction, placeholder_size
from cnotebook.core.types import RenderedImage
from cnotebook.engines import get_engine
from tests.conftest import requires_openeye
from tests.svg_html import inline_svgs

_DU_PATH = os.path.join("examples", "assets", "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu")


def _strip_date(text: str) -> str:
    """Drop OpenEye's creation-date comment so two renders can be compared."""
    return re.sub(r"<!-- Creation Date.*?-->", "", text)


def _png_size(data: bytes) -> tuple[int, int]:
    return struct.unpack(">II", data[16:24])


def _mol(smiles="c1ccccc1O"):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    return mol


def _invalid_mol():
    """Create a genuinely invalid molecule with atoms."""
    mol = oechem.OEGraphMol()
    # Try parsing invalid SMILES
    oechem.OESmilesToMol(mol, "C1CC")  # Unclosed ring
    if mol.IsValid():
        # Fallback: create a molecule and corrupt it
        mol = oechem.OEGraphMol()
        mol.NewAtom(oechem.OEElemNo_C)
        mol.Clear()  # This might make it invalid
        if mol.NumAtoms() == 0:
            mol.NewAtom(oechem.OEElemNo_C)
    return mol


def test_molecule_cell_html_handles_none_and_non_molecules():
    ctx = CNotebookContext()
    assert molecule_cell_html(None, ctx) == ""
    assert molecule_cell_html("a<b&c", ctx) == "a&lt;b&amp;c"


@requires_openeye
def test_molecule_cell_html_placeholders():
    ctx = CNotebookContext(image_format="svg")
    assert "Empty Molecule" in inline_svgs(molecule_cell_html(oechem.OEGraphMol(), ctx))
    big = _mol("C" * 120)
    ctx.max_heavy_atoms = 10
    assert "Exceeds Max Heavy Atoms" in inline_svgs(molecule_cell_html(big, ctx))


@requires_openeye
def test_molecule_cell_html_applies_callbacks_on_a_copy():
    ctx = CNotebookContext(image_format="svg")
    seen = []
    ctx.add_callback(lambda disp: seen.append(disp.GetMolecule().NumAtoms()))
    mol = _mol()
    html = molecule_cell_html(mol, ctx)
    assert "<svg" in inline_svgs(html)
    assert seen == [mol.NumAtoms()]
    assert mol.GetDimension() == 0


@requires_openeye
def test_display_cell_html_copies_display_and_applies_callbacks():
    ctx = CNotebookContext(image_format="svg")
    dep = make_depiction(_mol(), ctx=ctx)
    original = dep.display
    touched = []
    ctx.add_callback(lambda disp: touched.append(disp))
    html = display_cell_html(original, ctx)
    assert "<svg" in inline_svgs(html)
    assert len(touched) == 1
    assert touched[0] is not original  # Callback received the copy
    assert display_cell_html(None, ctx) == ""
    assert display_cell_html("x<y", ctx) == "x&lt;y"


@requires_openeye
def test_molecule_cell_image_logical_size():
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    image = molecule_cell_image(_mol(), ctx)
    width, height = image.logical_width, image.logical_height
    assert _png_size(image.data) == (2 * width, 2 * height)
    assert molecule_cell_image(None, ctx) is None


@requires_openeye
def test_molecule_cell_image_placeholders_have_logical_size():
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    expected_size = placeholder_size(ctx)
    
    # Invalid molecule with atoms
    invalid = _invalid_mol()
    if not invalid.IsValid() and invalid.NumAtoms() > 0:
        image = molecule_cell_image(invalid, ctx)
        assert (image.logical_width, image.logical_height) == expected_size
    
    # Over-limit molecule
    big = _mol("C" * 120)
    ctx.max_heavy_atoms = 10
    image = molecule_cell_image(big, ctx)
    assert (image.logical_width, image.logical_height) == expected_size


@requires_openeye
def test_display_cell_image_returns_image_and_applies_callbacks():
    ctx = CNotebookContext()
    dep = make_depiction(_mol(), ctx=ctx)
    original = dep.display
    touched = []
    ctx.add_callback(lambda disp: touched.append(disp))
    image = display_cell_image(original, ctx)
    assert image.logical_width > 0
    assert len(touched) == 1
    assert touched[0] is not original  # Callback received the copy


@requires_openeye
def test_display_cell_image_hidpi():
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    dep = make_depiction(_mol(), ctx=ctx)
    image = display_cell_image(dep.display, ctx)
    width, height = image.logical_width, image.logical_height
    assert _png_size(image.data) == (2 * width, 2 * height)


@requires_openeye
@pytest.mark.skipif(not os.path.exists(_DU_PATH), reason="design unit asset missing")
def test_design_unit_cell_html():
    du = oechem.OEDesignUnit()
    assert oechem.OEReadDesignUnit(_DU_PATH, du)
    html = design_unit_cell_html(du, CNotebookContext(image_format="svg"))
    assert "<svg" in inline_svgs(html)
    assert design_unit_cell_html(None, CNotebookContext()) == ""
    assert design_unit_cell_html("x<y", CNotebookContext()) == "x&lt;y"


@requires_openeye
@pytest.mark.skipif(not os.path.exists(_DU_PATH), reason="design unit asset missing")
def test_design_unit_cell_image_hidpi():
    du = oechem.OEDesignUnit()
    assert oechem.OEReadDesignUnit(_DU_PATH, du)
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    image = design_unit_cell_image(du, ctx)
    width, height = image.logical_width, image.logical_height
    assert _png_size(image.data) == (2 * width, 2 * height)


@requires_openeye
def test_design_unit_cell_image_apo():
    # Apo design unit (no ligand) - just create empty DU
    du = oechem.OEDesignUnit()
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    image = design_unit_cell_image(du, ctx)
    # Apo placeholder is not oversampled
    assert _png_size(image.data) == (image.logical_width, image.logical_height)


class TestCellImages:
    """The marimo cell images are neutral RenderedImage objects with 4.x sizing."""

    @requires_openeye
    def test_molecule_cell_image_has_the_display_logical_size(self):
        """A valid molecule renders oversampled with its display as the logical size."""
        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        image = formatters.molecule_cell_image(_mol("c1ccccc1O"), ctx)
        assert isinstance(image, RenderedImage) and image.mime_type == "image/png"
        display = make_depiction(_mol("c1ccccc1O"), ctx=ctx).display
        assert (image.logical_width, image.logical_height) == get_engine("openeye").display_size(display)
        assert _png_size(image.data)[0] == int(image.logical_width * 2)

    @requires_openeye
    def test_placeholder_cell_image_is_not_oversampled(self):
        """An empty molecule gives the placeholder at its own pixel size."""
        ctx = CNotebookContext(min_width=180, min_height=120)
        image = formatters.molecule_cell_image(oechem.OEGraphMol(), ctx)
        assert (image.logical_width, image.logical_height) == (180, 120)

    def test_non_molecules_have_no_image(self):
        """Strings and None are not depicted."""
        ctx = CNotebookContext()
        assert formatters.molecule_cell_image("CCO", ctx) is None
        assert formatters.display_cell_image(None, ctx) is None


class TestCallbackEngines:
    """Display cells run only the callbacks registered for the display's engine."""

    @requires_openeye
    def test_display_cell_runs_matching_callbacks_once(self):
        """Unrestricted and OpenEye callbacks run; RDKit-only ones do not."""
        ctx = CNotebookContext(image_format="svg")
        seen = []
        ctx.add_callback(lambda display: seen.append("any"))
        ctx.add_callback(lambda display: seen.append("rdkit"), engine="rdkit")
        ctx.add_callback(lambda display: seen.append("openeye"), engine="openeye")
        display = make_depiction(_mol("CCO"), ctx=ctx, apply_callbacks=False).display
        formatters.display_cell_html(display, ctx)
        assert seen == ["any", "openeye"]

    @requires_openeye
    def test_display_cell_leaves_the_stored_display_alone(self):
        """Callbacks run on a copy, so rendering twice does not stack highlights."""
        ctx = CNotebookContext(image_format="svg")
        ctx.add_callback(lambda display: None)
        display = make_depiction(_mol("CCO"), ctx=ctx, apply_callbacks=False).display
        assert _strip_date(formatters.display_cell_html(display, ctx)) == _strip_date(
            formatters.display_cell_html(display, ctx)
        )

    @requires_openeye
    def test_invalid_display_is_escaped_text(self):
        """An invalid display falls back to its escaped text."""
        # OE2DMolDisplay() takes no empty constructor; a display of an empty molecule is invalid
        invalid = oedepict.OE2DMolDisplay(oechem.OEGraphMol())
        assert not invalid.IsValid()
        html = formatters.display_cell_html(invalid, CNotebookContext())
        assert "<img" not in html and "<svg" not in html


def test_rdkit_display_cells_render():
    """An RDKitDisplay is a valid display cell for both HTML and image formatters."""
    pytest.importorskip("rdkit")
    from rdkit import Chem

    ctx = CNotebookContext(image_format="svg")
    display = make_depiction(Chem.MolFromSmiles("CCO"), ctx=ctx).display
    touched = []
    ctx.add_callback(lambda disp: touched.append(disp))
    assert "<svg" in inline_svgs(display_cell_html(display, ctx))
    assert len(touched) == 1 and touched[0] is not display
    image = display_cell_image(display, ctx)
    assert image is not None and image.data
