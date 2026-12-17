"""The OpenEye engine reproduces 4.x drawing calls byte for byte."""

import contextlib

import pytest

pytest.importorskip("openeye")

from openeye import oechem, oedepict, oegrapheme

from cnotebook import engines
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import EngineUnavailableError
from cnotebook.core.types import (
    LIGHT_BLUE,
    LIGHT_COLORS,
    BondColors,
    Color,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    NativeCallback,
    ObjectKind,
    Orientation,
    overlap_gradient,
)
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.openeye import convert, create_engine
from cnotebook.engines.openeye.canvas import encode_oeimage
from cnotebook.engines.openeye.depict import create_display, render_oeimage


def _mol(smiles, title=""):
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    mol.SetTitle(title)
    return mol


def _prepared(smiles, title="t"):
    mol = _mol(smiles, title)
    oedepict.OEPrepareDepiction(mol, True)
    return mol


def _svg(disp):
    image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
    oedepict.OERenderMolecule(image, disp)
    return oedepict.OEWriteImageToString("svg", image)


def _display(mol, ctx=None):
    ctx = ctx or CNotebookContext()
    opts = oedepict.OE2DMolDisplayOptions()
    opts.SetScale(ctx.structure_scale * oedepict.OEScale_Default)
    opts.SetTitleFontScale(ctx.title_font_scale)
    opts.SetBondWidthScaling(ctx.bond_width_scaling)
    opts.SetAtomLabelFontScale(ctx.atom_label_font_scale)
    disp = oedepict.OE2DMolDisplay(mol, opts)
    disp._keep = mol
    return disp


ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"


@pytest.fixture()
def engine():
    engines._reset_for_tests()
    yield engines.get_engine("openeye")
    engines._reset_for_tests()


class TestRegistry:
    """The registry finds the OpenEye engine for OpenEye objects."""

    def test_engine_for_molecule(self, engine):
        found = engines.engine_for(_mol("CCO"))
        assert found is not None and found[0] is engine and found[1] is ObjectKind.MOLECULE
        assert engines.toolkit_of(_mol("CCO")) == "openeye"
        assert engines.molecule_engine(_mol("CCO")) is engine

    def test_unlicensed(self, monkeypatch):
        monkeypatch.setattr(oechem, "OEChemIsLicensed", lambda *a: False)
        with pytest.raises(EngineUnavailableError, match="not licensed"):
            create_engine()


class TestObjects:
    """kind() and reference_kind() classify OpenEye objects."""

    def test_kind(self, engine):
        query = oechem.OEQMol()
        oechem.OEParseSmarts(query, "c1ccccc1")
        disp = _display(_prepared("CCO"))
        assert engine.kind(_mol("CCO")) is ObjectKind.MOLECULE
        assert engine.kind(oechem.OEMol()) is ObjectKind.MOLECULE
        assert engine.kind(query) is ObjectKind.QUERY
        assert engine.kind(disp) is ObjectKind.DISPLAY
        assert engine.kind(oedepict.OEImage(10, 10)) is ObjectKind.IMAGE
        assert engine.kind(oechem.OEDesignUnit()) is ObjectKind.DESIGN_UNIT
        # Search objects are queries since Task 7: highlighters accept them as patterns
        assert engine.kind(oechem.OESubSearch("c1ccccc1")) is ObjectKind.QUERY
        assert engine.kind(oechem.OEMCSSearch(oechem.OEMCSType_Approximate)) is ObjectKind.QUERY

    def test_reference_kind(self, engine):
        query = oechem.OEQMol()
        oechem.OEParseSmarts(query, "c1ccccc1")
        assert engine.reference_kind(oechem.OESubSearch("c1ccccc1")) == "substructure"
        assert engine.reference_kind(oechem.OEMCSSearch(oechem.OEMCSType_Approximate)) == "mcs"
        assert engine.reference_kind(query) == "query"
        assert engine.reference_kind(_mol("CCO")) == "molecule"
        assert engine.reference_kind("CCO") is None


class TestMolecules:
    """Molecule helpers never modify their argument."""

    def test_copy_keeps_model(self, engine):
        multi = oechem.OEMol(_mol("CCO"))
        copy = engine.copy(multi)
        assert isinstance(copy, oechem.OEMCMolBase) and copy is not multi

    def test_accessors(self, engine):
        mol = _mol(ASPIRIN, "aspirin")
        oechem.OESetSDData(mol, "source", "test")
        assert engine.is_valid(mol) and engine.num_atoms(mol) == 13 and engine.heavy_atom_count(mol) == 13
        assert engine.title(mol) == "aspirin"
        assert engine.sd_data(mol) == {"source": "test"}
        assert engine.to_smiles(mol) == oechem.OEMolToSmiles(mol)

    def test_from_smiles_and_smarts(self, engine):
        assert engine.is_valid(engine.from_smiles("CCO"))
        assert not engine.is_valid(engine.from_smiles("C1CC(("))
        assert isinstance(engine.from_smarts("[#6]~[#8]"), oechem.OEQMolBase)
        with pytest.raises(ValueError, match="Invalid SMARTS"):
            engine.from_smarts("[#6")

    def test_induced_bonds(self, engine):
        mol = _mol("CCO")
        assert engine.induced_bonds(mol, [0, 1]) == ((0, 1),)
        assert engine.induced_bonds(mol, [0, 2]) == ()


class TestPrepare:
    """prepare_2d reproduces 4.x prepare_depiction_copy."""

    def test_default_path_matches_4x(self, engine):
        source = _mol(ASPIRIN)
        expected = oechem.OEGraphMol(source)
        oedepict.OEPrepareDepiction(expected, True)
        work = engine.prepare_2d(source)
        assert source.GetDimension() == 0
        assert work is not source and work.GetDimension() == 2
        assert [tuple(work.GetCoords(a)) for a in work.GetAtoms()] == [
            tuple(expected.GetCoords(a)) for a in expected.GetAtoms()]

    def test_keeps_existing_2d(self, engine):
        source = _prepared(ASPIRIN)
        work = engine.prepare_2d(source)
        assert [tuple(work.GetCoords(a)) for a in work.GetAtoms()] == [
            tuple(source.GetCoords(a)) for a in source.GetAtoms()]

    def test_query_copy_stays_query(self, engine):
        query = oechem.OEQMol()
        oechem.OEParseSmarts(query, "c1ccccc1")
        assert isinstance(engine.prepare_2d(query), oechem.OEQMolBase)

    def test_orientation_and_preserve_type(self, engine):
        multi = oechem.OEMol(_mol(ASPIRIN))
        work = engine.prepare_2d(multi, PrepareOptions(clear_coords=True, orientation=Orientation.VERTICAL,
                                                       preserve_type=True))
        assert isinstance(work, oechem.OEMCMolBase) and work.GetDimension() == 2


class TestDisplay:
    """make_display reproduces the 4.x sizing rules."""

    @pytest.mark.parametrize("options", [
        {}, {"width": 300}, {"width": 300, "height": 200}, {"title": False},
        {"auto_scale": True, "min_width": 320, "min_height": 280},
        {"auto_scale": True, "max_width": 150, "max_height": 120},
    ])
    def test_create_display_matches_context(self, engine, options):
        """Until Task 5 the reference is the 4.x context method; afterwards it delegates here."""
        ctx = CNotebookContext(**options)
        mol = _prepared("Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1")
        reference = ctx.create_molecule_display(mol)
        disp = create_display(mol, ctx)
        assert (disp.GetWidth(), disp.GetHeight()) == (reference.GetWidth(), reference.GetHeight())
        assert _svg(disp) == _svg(reference)

    def test_make_display_sets_owner_and_overrides(self, engine):
        class _Dep:
            pass

        dep = _Dep()
        dep.mol = _prepared(ASPIRIN)
        ctx = CNotebookContext()
        disp = engine.make_display(dep, ctx, None)
        assert disp._cnotebook_owner is dep.mol
        assert _svg(disp) == _svg(create_display(dep.mol, ctx))
        wide = engine.make_display(dep, ctx, None, width=400, height=300, hide_title=True)
        assert (wide.GetWidth(), wide.GetHeight()) == (400, 300)
        opts = oedepict.OE2DMolDisplayOptions()
        opts.SetScale(ctx.structure_scale * oedepict.OEScale_Default)
        opts.SetTitleFontScale(ctx.title_font_scale)
        opts.SetBondWidthScaling(ctx.bond_width_scaling)
        opts.SetAtomLabelFontScale(ctx.atom_label_font_scale)
        opts.SetMargins(2.0)
        tight = engine.make_display(dep, ctx, None, margin=2.0)
        assert _svg(tight) == _svg(oedepict.OE2DMolDisplay(dep.mol, opts))

    def test_display_helpers(self, engine):
        mol = _prepared(ASPIRIN)
        disp = _display(mol)
        disp._cnotebook_owner = mol
        assert engine.display_molecule(disp).NumAtoms() == 13
        assert engine.display_size(disp) == (disp.GetWidth(), disp.GetHeight())
        assert engine.display_scale(disp) == disp.GetScale()
        copy = engine.copy_display(disp)
        assert copy is not disp and copy._cnotebook_owner is mol


class TestRules:
    """apply_rule produces the same drawing as the 4.x calls it replaces."""

    def _matches(self, disp, smarts):
        search = oechem.OESubSearch(smarts)
        return list(search.Match(disp.GetMolecule(), True))

    @pytest.mark.parametrize("style, style_int", [
        (HighlightStyle.COLOR, 1), (HighlightStyle.STICK, 2), (HighlightStyle.BALL_AND_STICK, 3),
        (HighlightStyle.COGWHEEL, 4), (HighlightStyle.LASSO, 5), (HighlightStyle.DEFAULT, 1),
        (HighlightStyle.OVERLAY_BALL_AND_STICK, 3),
    ])
    def test_highlight(self, engine, style, style_int):
        expected = _display(_prepared(ASPIRIN))
        for match in self._matches(expected, "c1ccccc1"):
            oedepict.OEAddHighlighting(expected, oechem.OELightBlue, style_int, match)
        actual = _display(_prepared(ASPIRIN))
        matches = tuple(convert.match_from_oe(m) for m in self._matches(actual, "c1ccccc1"))
        engine.apply_rule(actual, Highlight(matches, LIGHT_BLUE, style))
        assert _svg(actual) == _svg(expected)

    def test_overlay(self, engine):
        expected = _display(_prepared(ASPIRIN))
        oedepict.OEAddHighlightOverlay(
            expected, oedepict.OEHighlightOverlayByBallAndStick(oechem.OEGetLightColors()),
            oechem.OESubSearch("[#6]~[#8]").Match(expected.GetMolecule(), True))
        actual = _display(_prepared(ASPIRIN))
        matches = tuple(convert.match_from_oe(m) for m in self._matches(actual, "[#6]~[#8]"))
        engine.apply_rule(actual, HighlightOverlay(matches, LIGHT_COLORS))
        assert _svg(actual) == _svg(expected)

    def test_bond_colors_match_4x_glyph(self, engine):
        class Reference(oegrapheme.OEBondGlyphBase):
            def __init__(self, gradient, tag):
                oegrapheme.OEBondGlyphBase.__init__(self)
                self.gradient, self.tag = gradient, tag

            def RenderGlyph(self, disp, bond):
                bdisp = disp.GetBondDisplay(bond)
                if bdisp is None or not bdisp.IsVisible() or not bond.HasData(self.tag):
                    return False
                color = self.gradient.GetColorAt(bond.GetData(self.tag))
                pen = oedepict.OEPen(color, color, oedepict.OEFill_Off, disp.GetScale() / 3.0)
                disp.GetLayer(oedepict.OELayerPosition_Below).DrawLine(
                    disp.GetAtomDisplay(bond.GetBgn()).GetCoords(),
                    disp.GetAtomDisplay(bond.GetEnd()).GetCoords(), pen)
                return True

        tag = oechem.OEGetTag("golden_overlap_test")
        scores = [0, 1, 2, 3, 3, 2, 1, 0, 1, 2, 3, 1, 0]
        expected_mol = _prepared(ASPIRIN)
        for bond in expected_mol.GetBonds():
            bond.SetData(tag, scores[bond.GetIdx()])
        gradient = oechem.OELinearColorGradient()
        gradient.AddStop(oechem.OEColorStop(0.0, oechem.OEPinkTint))
        gradient.AddStop(oechem.OEColorStop(1.0, oechem.OEYellow))
        gradient.AddStop(oechem.OEColorStop(3, oechem.OEDarkGreen))
        expected = _display(expected_mol)
        oegrapheme.OEAddGlyph(expected, Reference(gradient, tag), oechem.IsTrueBond())

        actual_mol = _prepared(ASPIRIN)
        ours = overlap_gradient(3)
        colors = {tuple(sorted((b.GetBgnIdx(), b.GetEndIdx()))): ours.color_at(scores[b.GetIdx()])
                  for b in actual_mol.GetBonds()}
        actual = _display(actual_mol)
        engine.apply_rule(actual, BondColors(colors))
        assert _svg(actual) == _svg(expected)

    def test_native_callback_respects_engine(self, engine):
        seen = []
        disp = _display(_prepared("CCO"))
        engine.apply_rule(disp, NativeCallback(seen.append))
        engine.apply_rule(disp, NativeCallback(seen.append, engine="rdkit"))
        assert seen == [disp]


class TestRendering:
    """render_display and the canvas reproduce the 4.x image calls."""

    @pytest.mark.parametrize("fmt, dpr", [("png", 1.0), ("svg", 2.0)])
    def test_render_display(self, engine, fmt, dpr):
        disp = _display(_prepared(ASPIRIN))
        ctx = CNotebookContext(image_format=fmt, device_pixel_ratio=dpr)
        scale = dpr if fmt == "png" else 1.0
        image = oedepict.OEImage(max(1, int(disp.GetWidth() * scale)), max(1, int(disp.GetHeight() * scale)))
        oedepict.OERenderMolecule(image, disp)
        rendered = engine.render_display(disp, ctx)
        assert rendered.data == encode_oeimage(fmt, image)
        assert (rendered.logical_width, rendered.logical_height) == (disp.GetWidth(), disp.GetHeight())
        assert rendered.mime_type == ctx.image_mime_type

    def test_render_oeimage_native_size(self, engine):
        disp = _display(_prepared(ASPIRIN))
        image = render_oeimage(disp, None)
        assert (image.GetWidth(), image.GetHeight()) == (int(disp.GetWidth()), int(disp.GetHeight()))

    @pytest.mark.parametrize("fmt", ["png", "svg"])
    def test_canvas_text_matches_placeholder(self, engine, fmt):
        expected = oedepict.OEImage(200, 200)
        expected.DrawText(oedepict.OE2DPoint(100.0, 100.0), "Empty Molecule",
                          oedepict.OEFont(oedepict.OEFontFamily_Arial, oedepict.OEFontStyle_Normal, 14,
                                          oedepict.OEAlignment_Center, oechem.OEDarkBlue))
        expected.DrawText(oedepict.OE2DPoint(196.0, 196.0), "OEDesignUnit",
                          oedepict.OEFont(oedepict.OEFontFamily_Arial, oedepict.OEFontStyle_Bold, 14,
                                          oedepict.OEAlignment_Right, oechem.OEColor(180, 180, 180, 128)))
        canvas = engine.canvas(200, 200, fmt)
        canvas.draw_text(100.0, 100.0, "Empty Molecule", size=14, color=Color(0, 0, 128))
        canvas.draw_text(196.0, 196.0, "OEDesignUnit", size=14, color=Color(180, 180, 180, 128),
                         align="right", bold=True)
        assert canvas.finish().data == encode_oeimage(fmt, expected)

    def test_canvas_full_frame_display(self, engine):
        disp = _display(_prepared(ASPIRIN))
        expected = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
        oedepict.OERenderMolecule(expected, disp)
        canvas = engine.canvas(disp.GetWidth(), disp.GetHeight(), "svg")
        canvas.draw_display(disp, 0, 0, disp.GetWidth(), disp.GetHeight())
        assert canvas.finish().data == bytes(oedepict.OEWriteImageToString("svg", expected))

    def test_quiet_restores_level(self, engine):
        level = oechem.OEThrow.GetLevel()
        with engine.quiet():
            assert oechem.OEThrow.GetLevel() == oechem.OEErrorLevel_Error
        assert oechem.OEThrow.GetLevel() == level


def _png_size(data):
    import struct

    return struct.unpack(">II", bytes(data)[16:24])


def _depiction(smiles, ctx, rules=()):
    from cnotebook.core.render import make_depiction

    return make_depiction(_mol(smiles, "title"), ctx=ctx, rules=rules)


class TestDeviceSize:
    """Oversampled PNGs draw a display built at device size; OpenEye never scales a display up.

    Until 5.1.1 the image was doubled but the display drawn into it was not, so the
    molecule filled the top-left quarter and the browser showed it at half size.
    """

    @pytest.mark.parametrize("ctx_kwargs", [{}, {"title": True}, {"width": 300, "height": 200},
                                            {"width": 250, "height": 250, "auto_scale": True}])
    @pytest.mark.parametrize("smiles", ["n1cnccc1", ASPIRIN])
    def test_device_display_doubles_the_drawing(self, smiles, ctx_kwargs):
        """The device display is about twice the logical size, at about twice the scale.

        OpenEye rounds a size it computes from the molecule, so such a side comes out a few
        pixels off; the image is exactly twice the logical size and the drawing is centred.
        """
        from cnotebook.engines.openeye.depict import device_display

        disp = _depiction(smiles, CNotebookContext(**ctx_kwargs)).display
        device = device_display(disp, 2.0)
        assert device is not None
        assert device.GetWidth() == pytest.approx(2 * disp.GetWidth(), rel=0.05)
        assert device.GetHeight() == pytest.approx(2 * disp.GetHeight(), rel=0.05)
        assert device.GetScale() == pytest.approx(2 * disp.GetScale(), rel=0.1)

    def test_png_is_device_size_and_reports_the_logical_size(self, engine):
        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        dep = _depiction("n1cnccc1", ctx)
        rendered = dep.render()
        assert _png_size(rendered.data) == (int(dep.display.GetWidth() * 2), int(dep.display.GetHeight() * 2))
        assert (rendered.logical_width, rendered.logical_height) == (dep.display.GetWidth(), dep.display.GetHeight())

    def test_drawing_fills_the_oversampled_image(self):
        """The structure reaches past the middle of the image in both directions."""
        Image = pytest.importorskip("PIL.Image")
        import io

        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        data = _depiction("n1cnccc1", ctx).render().data
        image = Image.open(io.BytesIO(data)).convert("L")
        _left, _top, right, bottom = image.point(lambda v: 255 if v < 200 else 0).getbbox()
        assert right > 0.75 * image.width and bottom > 0.75 * image.height

    def test_rules_and_bond_widths_are_repeated_at_device_size(self, engine):
        """The rules and bond widths cnotebook applied are applied again to the device copy."""
        from cnotebook.engines.openeye.depict import device_display

        ring = engine.match_from_atoms(_mol(ASPIRIN), [4, 5, 6, 7, 8, 9])
        dep = _depiction(ASPIRIN, CNotebookContext(), rules=(Highlight((ring,), LIGHT_BLUE, HighlightStyle.STICK),))
        engine.scale_bond_widths(dep.display, 1.5)
        device = device_display(dep.display, 2.0)
        bare = device_display(_depiction(ASPIRIN, CNotebookContext()).display, 2.0)
        assert device is not None and bare is not None
        assert _svg(device) != _svg(bare)
        default_width = oedepict.OE2DMolDisplayOptions().GetDefaultBondPen().GetLineWidth()
        widths = {bd.GetBgnPen().GetLineWidth() for bd in device.GetBondDisplays()}
        assert widths == {max(1.0, default_width * 1.5) * 2}

    def test_callbacks_run_once_on_the_device_display(self, engine):
        """A render runs each callback once, on the device-size display it draws."""
        seen = []

        def highlight_oxygens(disp):
            seen.append(disp)
            oedepict.OEAddHighlighting(disp, oechem.OEColor(255, 0, 0), oedepict.OEHighlightStyle_Stick,
                                       oechem.OEHasAtomicNum(8))

        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0, callbacks=[highlight_oxygens])
        dep = _depiction(ASPIRIN, ctx)
        rendered = dep.render()
        assert len(seen) == 1
        width, height = engine.display_size(seen[0])
        assert seen[0].GetWidth() == pytest.approx(2 * width, rel=0.05)
        assert _png_size(rendered.data) == (int(width * 2), int(height * 2))
        plain = _depiction(ASPIRIN, CNotebookContext(image_format="png", device_pixel_ratio=2.0)).render()
        assert rendered.data != plain.data

    def test_user_display_with_only_options_is_oversampled(self):
        """A display built from options alone, like the atom-index example, can be rebuilt."""
        from cnotebook.engines.openeye.depict import device_display

        opts = oedepict.OE2DMolDisplayOptions(250, 250, oedepict.OEScale_AutoScale)
        opts.SetAtomPropertyFunctor(oedepict.OEDisplayAtomIdx())
        mol = _prepared("n1cnccc1")
        disp = oedepict.OE2DMolDisplay(mol, opts)
        device = device_display(disp, 2.0)
        assert device is not None and (device.GetWidth(), device.GetHeight()) == (500, 500)

    def test_hand_edited_display_renders_at_logical_size(self, engine):
        """An edit cnotebook did not make cannot be repeated, so the display is drawn as it is."""
        from cnotebook.engines.openeye.depict import device_display

        disp = _depiction(ASPIRIN, CNotebookContext()).display
        oedepict.OEAddHighlighting(disp, oechem.OEColor(255, 0, 0), oedepict.OEHighlightStyle_Stick,
                                   oechem.OEHasAtomicNum(8))
        assert device_display(disp, 2.0) is None
        rendered = engine.render_display(disp, CNotebookContext(image_format="png", device_pixel_ratio=2.0))
        assert _png_size(rendered.data) == (int(disp.GetWidth()), int(disp.GetHeight()))
        image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
        oedepict.OERenderMolecule(image, disp)
        assert rendered.data == encode_oeimage("png", image)

    def test_copied_display_keeps_what_cnotebook_did(self, engine):
        """A display cell renders a copy; the copy is rebuilt with the original's rules."""
        from cnotebook.engines.openeye.depict import device_display

        ring = engine.match_from_atoms(_mol(ASPIRIN), [4, 5, 6, 7, 8, 9])
        dep = _depiction(ASPIRIN, CNotebookContext(), rules=(Highlight((ring,), LIGHT_BLUE, HighlightStyle.STICK),))
        copy = engine.copy_display(dep.display)
        device = device_display(copy, 2.0)
        assert device is not None and _svg(device) == _svg(device_display(dep.display, 2.0))


class TestPngDensity:
    """Every OpenEye PNG carries 144 dpi, including on builds that write none (Linux)."""

    @staticmethod
    def _bare_png():
        """A one-pixel PNG with no density chunks, built without Pillow."""
        import struct
        import zlib

        def chunk(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"\x00\xff")) + chunk(b"IEND", b""))

    def test_a_png_without_density_is_stamped(self, monkeypatch):
        from cnotebook.core.png_density import add_png_density
        from cnotebook.engines.openeye import canvas

        bare = self._bare_png()
        monkeypatch.setattr(canvas.oedepict, "OEWriteImageToString", lambda fmt, image: bare)
        assert canvas.encode_oeimage("png", object()) == add_png_density(bare)

    def test_bytes_that_are_not_png_are_returned_as_written(self, monkeypatch):
        from cnotebook.engines.openeye import canvas

        monkeypatch.setattr(canvas.oedepict, "OEWriteImageToString", lambda fmt, image: b"not a png")
        assert canvas.encode_oeimage("png", object()) == b"not a png"

    def test_svg_is_returned_as_written(self, monkeypatch):
        from cnotebook.engines.openeye import canvas

        monkeypatch.setattr(canvas.oedepict, "OEWriteImageToString", lambda fmt, image: b"<svg/>")
        assert canvas.encode_oeimage("svg", object()) == b"<svg/>"

    @pytest.mark.parametrize("dpr", [1.0, 2.0])
    def test_rendered_molecule_png_has_density(self, dpr):
        """The pHYs chunk says 144 dpi (5669 pixels per metre) on every platform."""
        import struct

        from cnotebook.core.render import render_molecule

        data = render_molecule(_mol("c1ccccc1O"), format="png", ctx=CNotebookContext(device_pixel_ratio=dpr))
        pos = data.find(b"pHYs")
        assert pos > 0 and data[pos + 4:pos + 13] == struct.pack(">IIB", 5669, 5669, 1)


class TestQuietToolkit:
    def test_overlapping_threads_restore_the_original_level(self):
        import threading

        from cnotebook.engines.openeye.quiet import quiet_toolkit

        original = oechem.OEThrow.GetLevel()
        oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Warning)
        a_inside, b_inside, release_a = (threading.Event() for _ in range(3))

        def hold():
            with quiet_toolkit():
                a_inside.set()
                release_a.wait(5)

        def overlap():
            with quiet_toolkit():
                b_inside.set()

        try:
            a = threading.Thread(target=hold); a.start()
            assert a_inside.wait(5)
            b = threading.Thread(target=overlap); b.start()
            assert not b_inside.wait(0.2)  # b is blocked while a holds the helper
            release_a.set()
            assert b_inside.wait(5)        # b enters once a has left
            a.join(5); b.join(5)
            assert not a.is_alive() and not b.is_alive()
            assert oechem.OEThrow.GetLevel() == oechem.OEErrorLevel_Warning
        finally:
            oechem.OEThrow.SetLevel(original)

    def test_only_the_outermost_exit_restores(self):
        from cnotebook.engines.openeye.quiet import quiet_toolkit
        original = oechem.OEThrow.GetLevel()
        oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Warning)
        try:
            with quiet_toolkit():
                with quiet_toolkit():
                    pass
                assert oechem.OEThrow.GetLevel() == oechem.OEErrorLevel_Error
            assert oechem.OEThrow.GetLevel() == oechem.OEErrorLevel_Warning
        finally:
            oechem.OEThrow.SetLevel(original)

    def test_engine_quiet_uses_the_shared_helper(self, engine, monkeypatch):
        from cnotebook.engines.openeye import molecules
        calls = []
        monkeypatch.setattr(molecules, "quiet_toolkit", lambda: calls.append(1) or contextlib.nullcontext())
        with engine.quiet():
            pass
        assert calls == [1]

    def test_a_paused_read_generator_does_not_block_another_thread(self, engine):
        # Review Focus: quiet_toolkit must never be held across a generator yield.
        import threading

        from cnotebook.engines.openeye.io import read

        sdf = engine.to_sdf(engine.from_smiles("CCO")) + engine.to_sdf(engine.from_smiles("CCN"))
        paused = read(sdf, "sdf")
        assert next(paused) is not None          # suspended at its first yield, in this thread
        counts: list[int] = []

        def consume():
            counts.extend(engine.num_atoms(m) for m in read(sdf, "sdf"))

        other = threading.Thread(target=consume)
        other.start()
        other.join(5)
        assert not other.is_alive() and counts == [3, 3]
        assert len(list(paused)) == 1             # the paused generator still finishes
