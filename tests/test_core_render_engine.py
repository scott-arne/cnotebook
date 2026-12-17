"""core/render.py on the engine layer (spec A6), checked against direct OpenEye calls."""

import ast
import re
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

try:
    from openeye import oechem, oedepict
except ImportError:
    # The RDKit-only CI job runs this module without OpenEye; the tests that need it skip.
    oechem = oedepict = None

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import (
    Depiction,
    _render_display_image,
    design_unit_image,
    display_to_html,
    image_to_html,
    make_depiction,
    molecule_image,
    molecule_to_html,
    oedisp_to_html,
    oedu_to_image,
    oeimage_to_html,
    oemol_to_disp,
    oemol_to_html,
    oemol_to_image,
    placeholder_image,
    render_design_unit,
    render_display,
    render_empty_molecule,
    render_molecule,
    save_image,
)
from cnotebook.core.types import Color, Highlight, HighlightStyle, Match, RenderedImage
from cnotebook.engines import get_engine
from tests.conftest import requires_openeye

try:
    from cnotebook.engines.openeye import OpenEyeEngine
except ImportError:
    OpenEyeEngine = None

ROOT = Path(__file__).resolve().parent.parent
DESIGN_UNIT = ROOT / "examples" / "assets" / "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu"
ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
if oedepict is not None:
    NORMAL, BOLD = oedepict.OEFontStyle_Normal, oedepict.OEFontStyle_Bold
    CENTER, RIGHT = oedepict.OEAlignment_Center, oedepict.OEAlignment_Right


def _mol(smiles, title=""):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    mol.SetTitle(title)
    return mol


def _invalid():
    mol = oechem.OEMol()
    mol.NewAtom(6)
    mol.DeleteConfs()
    return mol


# OpenEye stamps SVG output with a second-resolution creation date, so two separate renders
# can differ by that comment alone. Same pattern as normalise() in scripts/golden.py.
_CREATION_DATE = re.compile(rb"<!-- Creation Date [^>]*?-->")


def _strip_date(data):
    """*data* (bytes or str) without the SVG creation-date comment's timestamp."""
    if isinstance(data, str):
        return _CREATION_DATE.sub(b"<!-- Creation Date -->", data.encode()).decode()
    return _CREATION_DATE.sub(b"<!-- Creation Date -->", data)


def _expected(fmt, width, height, lines):
    """Bytes of an OEImage drawn with the 4.x placeholder calls.

    Encoded through encode_oeimage, as cnotebook encodes every OpenEye image, so a PNG
    carries the same density metadata on platforms whose OpenEye writes none.
    """
    from cnotebook.engines.openeye.canvas import encode_oeimage

    image = oedepict.OEImage(width, height)
    for x, y, text, style, align, color in lines:
        image.DrawText(oedepict.OE2DPoint(x, y), text,
                       oedepict.OEFont(oedepict.OEFontFamily_Arial, style, 14, align, color))
    return encode_oeimage(fmt, image)


def _holo():
    du = oechem.OEDesignUnit()
    assert oechem.OEReadDesignUnit(str(DESIGN_UNIT), du)
    return du


class TestNoToolkitImports:
    """The rewritten modules import no toolkit."""

    @pytest.mark.parametrize("path", ["cnotebook/core/context.py", "cnotebook/core/render.py"])
    def test_module_has_no_toolkit_import(self, path):
        names = set()
        for node in ast.walk(ast.parse((ROOT / path).read_text())):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names.add(node.module.split(".")[0])
        assert not names & {"openeye", "rdkit"}


class TestDepiction:
    """Depiction builds its display once, applies rules, then the engine's callbacks."""

    @requires_openeye
    def test_display_built_once_and_cached(self):
        dep = make_depiction(_mol(ASPIRIN), ctx=CNotebookContext())
        assert dep.display is dep.display
        assert dep.display._cnotebook_owner is dep.mol

    @requires_openeye
    def test_input_not_modified(self):
        mol = _mol(ASPIRIN)
        dep = make_depiction(mol, ctx=CNotebookContext())
        dep.render()
        assert mol.GetDimension() == 0
        assert dep.mol is not mol

    @requires_openeye
    def test_rules_then_filtered_callbacks(self):
        seen = []

        def any_engine(disp):
            seen.append(("any", disp))

        def openeye_only(disp):
            seen.append(("openeye", disp))

        def rdkit_only(disp):
            seen.append(("rdkit", disp))

        ctx = CNotebookContext()
        ctx.add_callback(any_engine)
        ctx.add_callback(openeye_only, engine="openeye")
        ctx.add_callback(rdkit_only, engine="rdkit")
        rule = Highlight((Match((0, 1), ((0, 1),)),), Color(160, 160, 255), HighlightStyle.STICK)
        dep = make_depiction(_mol(ASPIRIN), ctx=ctx, rules=[rule])
        display = dep.display
        assert [name for name, _ in seen] == ["any", "openeye"]
        assert all(disp is display for _, disp in seen)
        assert dep.rules == (rule,)

    @requires_openeye
    def test_apply_callbacks_false(self):
        calls = []
        ctx = CNotebookContext()
        ctx.add_callback(calls.append)
        _ = make_depiction(_mol(ASPIRIN), ctx=ctx, apply_callbacks=False).display
        assert calls == []

    @requires_openeye
    @pytest.mark.parametrize("fmt", ["png", "svg"])
    def test_render_matches_engine(self, fmt):
        ctx = CNotebookContext(image_format=fmt, device_pixel_ratio=2.0)
        dep = make_depiction(_mol(ASPIRIN), ctx=ctx)
        assert _strip_date(dep.render().data) == _strip_date(
            get_engine("openeye").render_display(dep.display, ctx).data)
        assert Depiction.render_image is Depiction.render

    @requires_openeye
    def test_to_html_uses_logical_size(self):
        ctx = CNotebookContext(image_format="png")
        dep = make_depiction(_mol(ASPIRIN), ctx=ctx)
        image = dep.render()
        assert dep.to_html() == image_to_html(image, ctx=ctx, logical_width=image.logical_width,
                                              logical_height=image.logical_height)

    @requires_openeye
    def test_from_display_sets_owner(self):
        engine = get_engine("openeye")
        mol = engine.prepare_2d(_mol(ASPIRIN))
        disp = oedepict.OE2DMolDisplay(mol)
        dep = Depiction.from_display(engine, mol, disp, CNotebookContext())
        assert dep.display is disp
        assert disp._cnotebook_owner is mol


class TestPlaceholders:
    """Placeholders are drawn through the Canvas with the 4.x text, size and colours."""

    @requires_openeye
    @pytest.mark.parametrize("fmt", ["png", "svg"])
    def test_empty_and_invalid(self, fmt):
        ctx = CNotebookContext(min_width=200, min_height=150, image_format=fmt)
        assert _strip_date(placeholder_image("empty", ctx=ctx).data) == _strip_date(_expected(
            fmt, 200, 150, [(100.0, 75.0, "Empty Molecule", NORMAL, CENTER, oechem.OEDarkBlue)]))
        assert _strip_date(placeholder_image("invalid", ctx=ctx).data) == _strip_date(_expected(
            fmt, 200, 150, [(100.0, 75.0, "Invalid Molecule", NORMAL, CENTER, oechem.OERed)]))

    @requires_openeye
    @pytest.mark.parametrize("title", [True, False])
    def test_exceeds(self, title):
        ctx = CNotebookContext(min_width=200, min_height=150, image_format="svg", title=title)
        lines = [(100.0, 65.0, "Exceeds Max Heavy Atoms", NORMAL, CENTER, oechem.OEDarkBlue),
                 (100.0, 85.0, "for Rendering", NORMAL, CENTER, oechem.OEDarkBlue)]
        if title:
            lines.append((100.0, 110.0, "big one", NORMAL, CENTER, oechem.OEBlack))
        assert _strip_date(placeholder_image("exceeds", ctx=ctx, title="big one").data) == _strip_date(
            _expected("svg", 200, 150, lines))

    @requires_openeye
    def test_apo(self):
        ctx = CNotebookContext(min_width=200, min_height=150, image_format="svg")
        assert _strip_date(placeholder_image("apo", ctx=ctx).data) == _strip_date(_expected("svg", 200, 150, [
            (196.0, 146.0, "OEDesignUnit", BOLD, RIGHT, oechem.OEColor(180, 180, 180, 128)),
            (100.0, 75.0, "Apo DesignUnit", BOLD, CENTER, oechem.OEDarkBlue),
        ]))

    def test_logical_size_and_mime(self):
        image = placeholder_image("empty", ctx=CNotebookContext(min_width=200, min_height=150, image_format="png"))
        assert (image.logical_width, image.logical_height, image.mime_type) == (200, 150, "image/png")

    def test_unknown_kind(self):
        with pytest.raises(ValueError, match="placeholder"):
            placeholder_image("missing", ctx=CNotebookContext())


class TestMoleculeImage:
    """molecule_image picks the placeholder or the oversampled depiction."""

    @requires_openeye
    def test_valid(self):
        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        assert molecule_image(_mol(ASPIRIN), ctx=ctx).data == make_depiction(_mol(ASPIRIN), ctx=ctx).render().data

    @requires_openeye
    def test_placeholders(self):
        ctx = CNotebookContext(image_format="svg", max_heavy_atoms=3, title=True)
        assert _strip_date(molecule_image(oechem.OEGraphMol(), ctx=ctx).data) == _strip_date(
            placeholder_image("empty", ctx=ctx).data)
        assert _strip_date(molecule_image(_invalid(), ctx=ctx).data) == _strip_date(
            placeholder_image("invalid", ctx=ctx).data)
        assert _strip_date(molecule_image(_mol(ASPIRIN, "asp"), ctx=ctx).data) == _strip_date(
            placeholder_image("exceeds", ctx=ctx, title="asp").data)

    def test_rejects_non_molecules(self):
        with pytest.raises(TypeError):
            molecule_image("CCO", ctx=CNotebookContext())


class TestImageToHtml:
    """HTML sizing follows the 4.x oeimage_to_html rules on RenderedImage."""

    def _image(self):
        return RenderedImage(b"\x89PNG", "image/png", 200.0, 150.0)

    def test_auto_height_without_logical_size(self):
        html = image_to_html(self._image(), ctx=CNotebookContext(image_format="png"))
        assert "width:200px;height:auto" in html
        assert html.startswith("<img src='data:image/png;base64,")

    def test_explicit_height_with_logical_size(self):
        html = image_to_html(self._image(), ctx=CNotebookContext(image_format="png"),
                             logical_width=200, logical_height=150)
        assert "width:200px;height:150px" in html

    def test_clamping_forces_explicit_height(self):
        html = image_to_html(self._image(), ctx=CNotebookContext(image_format="png", max_width=100))
        assert "width:100px;height:75px" in html


class TestLegacyNames:
    """The 4.x names give the same output as the neutral functions."""

    @requires_openeye
    @pytest.mark.parametrize("make", [lambda: _mol(ASPIRIN), lambda: oechem.OEGraphMol(), _invalid])
    def test_oemol_to_html(self, make):
        ctx = CNotebookContext(image_format="svg")
        assert _strip_date(oemol_to_html(make(), ctx=ctx)) == _strip_date(molecule_to_html(make(), ctx=ctx))

    @requires_openeye
    def test_display_html_paths_agree(self):
        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        disp = make_depiction(_mol(ASPIRIN), ctx=ctx).display
        expected = display_to_html(disp, ctx=ctx)
        assert oedisp_to_html(disp, ctx=ctx) == expected
        assert oeimage_to_html(_render_display_image(disp, ctx), ctx=ctx) == expected

    @requires_openeye
    def test_oemol_to_image_returns_oeimage(self):
        ctx = CNotebookContext()
        image = oemol_to_image(_mol(ASPIRIN), ctx=ctx)
        disp = make_depiction(_mol(ASPIRIN), ctx=ctx).display
        assert isinstance(image, oedepict.OEImageBase)
        assert (image.GetWidth(), image.GetHeight()) == (int(disp.GetWidth()), int(disp.GetHeight()))

    @requires_openeye
    def test_render_empty_molecule(self):
        ctx = CNotebookContext(min_width=200, min_height=150, image_format="svg")
        image = placeholder_image("empty", ctx=ctx)
        assert _strip_date(render_empty_molecule(ctx=ctx)) == _strip_date(
            image_to_html(image, ctx=ctx, logical_width=200, logical_height=150))


class TestLegacyDuckTyping:
    """The 4.x oe* names hand duck-typed OpenEye objects to the OpenEye engine, not engine_for."""

    @pytest.fixture
    def boundary(self):
        """Patch the OpenEye drawing boundary and make engine dispatch raise."""
        display = MagicMock(spec=oedepict.OE2DMolDisplay)
        display.GetWidth.return_value = 100
        display.GetHeight.return_value = 80
        image = RenderedImage(b"img", "image/png", 100, 80)
        with patch.object(OpenEyeEngine, "prepare_2d", autospec=True) as prepare, \
                patch.object(OpenEyeEngine, "make_display", autospec=True, return_value=display), \
                patch.object(OpenEyeEngine, "render_target", autospec=True,
                             side_effect=lambda self, disp, ctx: disp), \
                patch.object(OpenEyeEngine, "render_display", autospec=True, return_value=image), \
                patch("cnotebook.engines.engine_for", side_effect=AssertionError("engine_for used")), \
                patch("cnotebook.core.render.engine_for", side_effect=AssertionError("engine_for used")), \
                patch("cnotebook.core.render.molecule_engine", side_effect=AssertionError("molecule_engine used")):
            prepare.side_effect = lambda self, mol, *args: mol
            yield prepare, display

    @requires_openeye
    def test_oemol_to_disp(self, boundary):
        prepare, display = boundary
        mol = MagicMock(spec=oechem.OEMolBase)
        assert oemol_to_disp(mol, ctx=CNotebookContext()) is display
        assert prepare.call_args[0][1] is mol

    @requires_openeye
    def test_oemol_to_html(self, boundary):
        prepare, _ = boundary
        mol = MagicMock(spec=oechem.OEMolBase)
        mol.IsValid.return_value = True
        html = oemol_to_html(mol, ctx=CNotebookContext(max_heavy_atoms=None))
        assert html.startswith("<img")
        assert prepare.call_args[0][1] is mol

    @requires_openeye
    def test_oemol_to_image(self, boundary):
        prepare, display = boundary
        mol = MagicMock(spec=oechem.OEMolBase)
        mol.IsValid.return_value = True
        with patch("cnotebook.engines.openeye.legacy.render_oeimage", return_value="image") as draw:
            assert oemol_to_image(mol, ctx=CNotebookContext(max_heavy_atoms=None)) == "image"
        assert prepare.call_args[0][1] is mol
        assert draw.call_args[0][0] is display


class TestDesignUnits:
    """design_unit_image keeps the 4.x ligand, label and apo output."""

    @requires_openeye
    @pytest.mark.parametrize("fmt", ["png", "svg"])
    def test_holo(self, fmt):
        from cnotebook.engines.openeye.canvas import encode_oeimage

        ctx = CNotebookContext(image_format=fmt, device_pixel_ratio=2.0)
        image = design_unit_image(_holo(), ctx=ctx)
        assert _strip_date(image.data) == _strip_date(
            encode_oeimage(fmt, oedu_to_image(_holo(), ctx=ctx)))
        assert _strip_date(image.data) == _strip_date(render_design_unit(_holo(), format=fmt, ctx=ctx))

    @requires_openeye
    def test_apo(self):
        ctx = CNotebookContext(image_format="svg")
        assert _strip_date(design_unit_image(oechem.OEDesignUnit(), ctx=ctx).data) == _strip_date(
            placeholder_image("apo", ctx=ctx).data)

    @requires_openeye
    def test_rejects_molecules(self):
        with pytest.raises(TypeError):
            design_unit_image(_mol(ASPIRIN), ctx=CNotebookContext())


class TestBytesAndSave:
    """render_* and save_image dispatch through the engine."""

    @requires_openeye
    def test_render_display_matches_engine(self):
        ctx = CNotebookContext(image_format="png")
        disp = make_depiction(_mol(ASPIRIN), ctx=ctx).display
        assert render_display(disp, format="png", ctx=ctx) == get_engine("openeye").render_display(disp, ctx).data

    @requires_openeye
    def test_save_image_each_kind(self, tmp_path):
        ctx = CNotebookContext()
        disp = make_depiction(_mol(ASPIRIN), ctx=ctx).display
        assert _strip_date(save_image(_mol(ASPIRIN), tmp_path / "m.svg", ctx=ctx).read_bytes()) == _strip_date(
            render_molecule(_mol(ASPIRIN), format="svg", ctx=ctx))
        assert save_image(disp, tmp_path / "d.png", ctx=ctx).read_bytes() == render_display(disp, format="png", ctx=ctx)
        assert _strip_date(save_image(_holo(), tmp_path / "u.svg", ctx=ctx).read_bytes()) == _strip_date(
            render_design_unit(_holo(), format="svg", ctx=ctx))

    def test_save_image_rejects_other_objects(self, tmp_path):
        with pytest.raises(TypeError, match="Cannot render object of type int"):
            save_image(3, tmp_path / "x.png")
