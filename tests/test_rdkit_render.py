"""RDKit display, style application, rendering and canvas (spec C2, C3)."""

import io
import math
import re
import struct
from pathlib import Path

import pytest

Chem = pytest.importorskip("rdkit.Chem")
from PIL import Image

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import make_depiction, render_molecule
from cnotebook.core.types import Color, Highlight, HighlightStyle, Match, NativeCallback, ObjectKind, Orientation
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.rdkit import ENGINE
from cnotebook.engines.rdkit.canvas import RDKitCanvas
from cnotebook.engines.rdkit.display import RDKitDisplay
from cnotebook.engines.rdkit.fonts import font_path
from cnotebook.engines.rdkit.style import LIBERATION_CAP_HEIGHT, label_font_px, title_font_px
from cnotebook.styles import OPENEYE, TITLE_HEIGHT_RANGE


def _mol(smiles="c1ccccc1CCO", title="MOL 1234"):
    mol = Chem.MolFromSmiles(smiles)
    if title:
        mol.SetProp("_Name", title)
    return mol


def _display(mol=None, **ctx_options):
    ctx = CNotebookContext(**ctx_options)
    return make_depiction(mol if mol is not None else _mol(), ctx=ctx).display, ctx


def _glyph_ys(svg, with_class):
    pattern = r"<path class='atom-\d+' d='([^']*)'" if with_class else r"<path d='([^']*)' fill='#[0-9A-Fa-f]{6}'"
    ys = []
    for d in re.findall(pattern, svg):
        ys += [float(y) for _x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d)]
    return ys


class TestFonts:
    """The bundled font ships with its licence."""

    def test_font_files(self):
        """Regular and bold TrueType files exist next to the OFL licence."""
        for bold in (False, True):
            path = Path(font_path(bold=bold))
            assert path.is_file()
            assert path.read_bytes()[:4] == b"\x00\x01\x00\x00"
        licence = (Path(font_path()).parent / "LICENSE-LiberationSans.txt").read_text()
        assert "SIL OPEN FONT LICENSE Version 1.1" in licence
        assert "Liberation" in licence


class TestFontRules:
    """Label and title sizes follow the OpenEye rules measured in the dev venv."""

    @pytest.mark.parametrize(
        ("bond_px", "font_scale", "expected"),
        [(15, 1.0, 6), (22.5, 1.0, 9), (37.5, 1.0, 16), (75, 1.0, 32),
         (15, 1.15, 6), (22.5, 1.15, 10), (30, 1.15, 13), (37.5, 1.15, 18), (75, 1.15, 36)],
    )
    def test_label_font_px(self, bond_px, font_scale, expected):
        """floor(floor(12 * 4/3 * bond_px / 37.5) * atom_label_font_scale)."""
        ctx = CNotebookContext(atom_label_font_scale=font_scale)
        assert label_font_px(OPENEYE, ctx, bond_px) == expected

    @pytest.mark.parametrize(
        ("size", "bond_px", "expected"),
        [(24.0, 22.5, 20), (6.0, 22.5, 5), (16.98, 22.5, 14), (24.0, 37.5, 36), (9.0, 75, 27)],
    )
    def test_label_font_px_follows_the_style_size(self, size, bond_px, expected):
        """A style's size joins the font scale, as OpenEye applies it: floor(floor(16 * b / 37.5) * 1.15 * size / 12)."""
        style = OPENEYE.derive("labels", atom_label_font_size=size)
        assert label_font_px(style, CNotebookContext(), bond_px) == expected

    @pytest.mark.parametrize(("height", "expected"), [(53, 5), (79, 7), (132, 13), (263, 26)])
    def test_title_font_px(self, height, expected):
        """floor(title_height% of the image height)."""
        assert title_font_px(OPENEYE, CNotebookContext(), height) == expected


def _title_ink_rows(png, band_px):
    """First and last image rows with dark pixels in the bottom *band_px* rows of a PNG."""
    image = Image.open(io.BytesIO(png)).convert("L")
    width, height = image.size
    pixels = image.load()
    rows = [y for y in range(height - band_px, height) if any(pixels[x, y] < 128 for x in range(width))]
    return rows[0], rows[-1], height


class TestTitlePlacement:
    """Titles sit where OpenEye puts them."""

    @pytest.mark.parametrize("height", [80, 120, 200])
    def test_bottom_title_matches_openeye(self, height):
        """A bottom title's ink, descenders included, stays on the canvas where OpenEye draws it."""
        oechem = pytest.importorskip("openeye.oechem")
        smiles, title = "c1ccccc1O", "gypsy"
        oe = oechem.OEGraphMol()
        oechem.OESmilesToMol(oe, smiles)
        oe.SetTitle(title)
        options = {"width": 200, "height": height, "auto_scale": True,
                   "style": OPENEYE.derive("bottom", title_location="bottom")}
        oe_top, oe_bottom, device_height = _title_ink_rows(render_molecule(oe, format="png", **options), height // 5)
        rd_top, rd_bottom, _ = _title_ink_rows(render_molecule(_mol(smiles, title), format="png", **options), height // 5)
        assert rd_bottom < device_height - 1
        assert rd_top == pytest.approx(oe_top, abs=3)
        assert rd_bottom == pytest.approx(oe_bottom, abs=3)


class TestDisplay:
    """make_display builds an RDKitDisplay sized by the 4.x rules."""

    def test_kind_and_fields(self):
        """The display is a DISPLAY of this engine and carries the style's options."""
        disp, _ctx = _display()
        assert isinstance(disp, RDKitDisplay)
        assert ENGINE.kind(disp) is ObjectKind.DISPLAY
        assert disp.title == "MOL 1234"
        assert disp.style_name == "openeye"
        assert disp.draw_options["bondLineWidth"] == OPENEYE.bond_width
        assert disp.bond_px == pytest.approx(OPENEYE.bond_length * 0.6)

    def test_title_off(self):
        """ctx.title=False and title_location='hidden' both remove the band."""
        no_title, _ = _display(title=False)
        hidden, _ = _display(style=OPENEYE.derive("hidden", title_location="hidden"))
        with_title, _ = _display()
        assert no_title.title == "" and hidden.title == ""
        assert no_title.title_band() == 0.0
        assert with_title.height > no_title.height

    def test_fixed_scale_grows_with_structure_scale(self):
        """A larger structure_scale gives a larger canvas."""
        small, _ = _display(structure_scale=0.6)
        big, _ = _display(structure_scale=1.2)
        assert big.width > 1.7 * small.width

    def test_explicit_size(self):
        """Explicit width and height set the canvas."""
        disp, _ = _display(width=300, height=200)
        assert (disp.width, disp.height) == (300, 200)

    def test_margin_is_percent_per_side(self):
        """margin= replaces style.margin (5 percent); auto-scaled bonds shrink with 1 - 2m."""
        ctx = CNotebookContext(auto_scale=True, width=200, height=200, title=False)
        dep = make_depiction(_mol(), ctx=ctx)
        at5 = ENGINE.make_display(dep, ctx, None)
        at20 = ENGINE.make_display(dep, ctx, None, margin=20.0)
        assert at20.bond_px / at5.bond_px == pytest.approx(0.6 / 0.9, rel=0.02)
        assert at20.draw_options["marginX"] == pytest.approx(40.0)
        assert at5.draw_options["marginX"] == pytest.approx(10.0)

    def test_auto_scale_min_and_max(self):
        """Under auto_scale, min sizes grow small drawings and max sizes shrink big ones."""
        tiny, _ = _display(_mol("C", title=""), auto_scale=True, min_width=250, min_height=None)
        assert tiny.width == pytest.approx(250)
        huge, _ = _display(_mol("C" * 40, title=""), auto_scale=True, max_width=150)
        assert huge.width == pytest.approx(150)

    def test_copy_is_independent(self):
        """copy() duplicates the molecule and every mutable field."""
        disp, _ = _display()
        dup = disp.copy()
        dup.highlight_atoms[0] = Color(1, 2, 3)
        dup.draw_options["bondLineWidth"] = 9.0
        assert disp.highlight_atoms == {}
        assert disp.draw_options["bondLineWidth"] == OPENEYE.bond_width
        assert dup.mol is not disp.mol

    def test_copy_deep_copies_nested_highlight_lists(self):
        """Mutating nested colour lists on the copy leaves the source untouched."""
        disp, _ = _display()
        red = Color(255, 0, 0)
        disp.multi_highlights.append(({0: [red]}, {0: [red]}))
        dup = disp.copy()
        dup.multi_highlights[0][0][0].append(Color(0, 0, 255))
        dup.multi_highlights[0][1][0].append(Color(0, 0, 255))
        dup.multi_highlights.append(({}, {}))
        assert disp.multi_highlights == [({0: [red]}, {0: [red]})]

    def test_hashes_and_compares_by_identity(self):
        """Like OpenEye displays, a display is hashable and equals only itself, so pandas can index it."""
        disp, _ = _display()
        dup = disp.copy()
        assert hash(disp) == hash(disp)
        assert disp == disp  # noqa: PLR0124 - the self-comparison is the point
        assert disp != dup
        assert {disp: 1}[disp] == 1

    def test_repr_omits_font_file(self):
        """The repr leaves out the font path, which would expose a local directory in saved notebook outputs."""
        disp, _ = _display()
        disp.font_file = "/home/someone/cnotebook/fonts/LiberationSans-Regular.ttf"
        text = repr(disp)
        assert "RDKitDisplay(" in text
        assert disp.font_file not in text

    def test_never_modifies_the_source(self):
        """Displaying a molecule leaves it unchanged."""
        mol = _mol()
        before = Chem.MolToMolBlock(mol)
        _display(mol)
        assert Chem.MolToMolBlock(mol) == before


@pytest.mark.filterwarnings(
    "ignore:Style '.*'. (margin|title_height) .* is outside the:cnotebook.core.errors.CNotebookWarning"
)
class TestBounds:
    """Margins and title bands outside OpenEye's ranges are bounded, not fatal."""

    @pytest.mark.parametrize("margin", [0, 1, 40, 50, 60])
    def test_margin_boundaries_render(self, margin):
        """Any margin renders both formats; out-of-range values warn once."""
        style = OPENEYE.derive(f"m{margin}", margin=margin)
        disp, _ = _display(style=style)
        assert disp.width > 0 and disp.height > 0
        assert disp.render("png")[:4] == b"\x89PNG"
        assert b"<svg" in disp.render("svg")

    @pytest.mark.parametrize("height", [100, 150])
    def test_title_height_boundaries_render(self, height):
        """A title band of 100 percent or more is clamped and still renders."""
        style = OPENEYE.derive(f"t{height}", title_height=height)
        disp, _ = _display(style=style)
        assert disp.title_band() < disp.height
        assert disp.render("png")[:4] == b"\x89PNG"
        assert b"<svg" in disp.render("svg")

    @pytest.mark.parametrize("margin", [0, 1])
    def test_small_margins_match_the_minimum(self, margin):
        """Margins below 2.5 give the layout of 2.5."""
        small, _ = _display(style=OPENEYE.derive("small", margin=margin))
        minimum, _ = _display(style=OPENEYE.derive("minimum", margin=2.5))
        assert (small.width, small.height) == (minimum.width, minimum.height)
        assert small.draw_options["marginX"] == minimum.draw_options["marginX"]

    @pytest.mark.parametrize("margin", [45, 50])
    def test_large_margins_match_the_maximum(self, margin):
        """Margins above 40 give the layout of 40."""
        large, _ = _display(style=OPENEYE.derive("large", margin=margin))
        maximum, _ = _display(style=OPENEYE.derive("maximum", margin=40))
        assert (large.width, large.height) == (maximum.width, maximum.height)
        assert large.draw_options["marginX"] == maximum.draw_options["marginX"]

    def test_out_of_range_warns(self):
        """A margin outside 2.5 to 40 warns through warn_once."""
        with pytest.warns(Warning, match="margin"):
            _display(style=OPENEYE.derive("warn-margin", margin=77))
        with pytest.warns(Warning, match="title_height"):
            _display(style=OPENEYE.derive("warn-title", title_height=88))
        with pytest.warns(Warning, match="title_height"):
            _display(style=OPENEYE.derive("warn-title-low", title_height=2))

    def test_title_height_warning_does_not_name_openeye(self):
        with pytest.warns(Warning, match="title_height") as record:
            _display(style=OPENEYE.derive("warn-title-text", title_height=88))
        assert "OpenEye" not in str(record[0].message)
        assert "percent range supported; using 25.0" in str(record[0].message)

    @pytest.mark.parametrize(("height", "bound"), [(1, TITLE_HEIGHT_RANGE[0]), (88, TITLE_HEIGHT_RANGE[1])])
    def test_title_height_clamps_both_ends(self, height, bound):
        """A title height outside the range gives the layout of the nearest bound."""
        out, _ = _display(style=OPENEYE.derive("t-out", title_height=height))
        edge, _ = _display(style=OPENEYE.derive("t-edge", title_height=bound))
        assert (out.width, out.height) == (edge.width, edge.height)
        assert out.title_band() == edge.title_band()

    def test_title_font_uses_the_clamped_height(self):
        """The title font for an oversized title_height equals the font for the range maximum."""
        ctx = CNotebookContext()
        huge = OPENEYE.derive("t-huge", title_height=100)
        top = OPENEYE.derive("t-top", title_height=TITLE_HEIGHT_RANGE[1])
        assert title_font_px(huge, ctx, 200) == title_font_px(top, ctx, 200)


class TestRender:
    """PNG and SVG output."""

    def test_png_size_follows_device_pixel_ratio(self):
        """PNG pixels are the logical size times device_pixel_ratio; the logical size is kept."""
        disp, ctx = _display(image_format="png", device_pixel_ratio=2.0)
        image = ENGINE.render_display(disp, ctx)
        assert image.mime_type == "image/png"
        assert (image.logical_width, image.logical_height) == (disp.width, disp.height)
        assert Image.open(io.BytesIO(image.data)).size == (round(disp.width * 2), round(disp.height * 2))

    def test_svg_is_not_oversampled(self):
        """SVG is written at the logical size."""
        disp, ctx = _display(image_format="svg", device_pixel_ratio=2.0)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert f"width='{round(disp.width)}px'" in svg

    def test_bond_stroke_and_colours(self):
        """Bonds use the style's width; oxygen's label uses the style's oxygen colour."""
        disp, ctx = _display(image_format="svg")
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert "stroke-width:2.0px" in svg
        assert re.search(r"<path class='atom-\d+'[^>]*fill='" + OPENEYE.atom_colors[8].hex().upper() + "'", svg)

    def test_sparse_atom_palette_uses_default_atom_color(self):
        """Elements missing from atom_colors take default_atom_color, not RDKit's own colour."""
        import dataclasses

        style = dataclasses.replace(
            OPENEYE, name="sparse", atom_colors={6: OPENEYE.atom_colors[6]},
            default_atom_color=Color(0, 255, 0),
        )
        disp, ctx = _display(_mol("C[Se]CO", title=""), image_format="svg", style=style)
        palette = disp.draw_options["atomPalette"]
        assert set(range(1, 119)) <= set(palette)
        assert palette[34] == palette[8] == (0.0, 1.0, 0.0)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert len(re.findall(r"<path class='atom-\d+'[^>]*fill='#00FF00'", svg, re.IGNORECASE)) >= 2

    def test_label_glyph_height(self):
        """Atom label capitals are fixedFontSize * the Liberation Sans cap height tall."""
        disp, ctx = _display(_mol("C=O", title=""), image_format="svg", structure_scale=1.0)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        ys = _glyph_ys(svg, with_class=True)
        expected = disp.draw_options["fixedFontSize"] * LIBERATION_CAP_HEIGHT
        assert max(ys) - min(ys) == pytest.approx(expected, rel=0.1)

    def test_title_glyphs_sit_in_the_band(self):
        """The title is drawn with the bundled font inside the top band."""
        disp, ctx = _display(image_format="svg", structure_scale=1.0)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        ys = _glyph_ys(svg, with_class=False)
        assert ys, "no title glyphs found"
        assert max(ys) <= disp.title_band() + 1.0
        assert max(ys) - min(ys) == pytest.approx(disp.draw_options["titleFontSize"] * LIBERATION_CAP_HEIGHT, rel=0.15)

    def test_background(self):
        """The background covers the whole canvas, including the title band; None is transparent."""
        disp, ctx = _display(image_format="png", style=OPENEYE.derive("grey", background="#808080"))
        corner = Image.open(io.BytesIO(ENGINE.render_display(disp, ctx).data)).convert("RGBA").getpixel((1, 1))
        assert corner[:3] == (128, 128, 128)
        clear, ctx = _display(image_format="png", style=OPENEYE.derive("clear", background=None))
        corner = Image.open(io.BytesIO(ENGINE.render_display(clear, ctx).data)).convert("RGBA").getpixel((1, 1))
        assert corner[3] == 0

    def test_highlight_fields_render(self):
        """Single- and multi-colour highlight fields set directly on the display are all drawn."""
        disp, ctx = _display(image_format="svg")
        # Orange, because the molecule's oxygen is already drawn in red.
        disp.highlight_atoms = {0: Color(255, 128, 0)}
        disp.multi_highlights = [({1: [Color(0, 255, 0), Color(0, 0, 255)]}, {})]
        svg = ENGINE.render_display(disp, ctx).data.decode().upper()
        assert "#FF8000" in svg and "#00FF00" in svg and "#0000FF" in svg


_BOND_STROKE = re.compile(r"<path class='bond-\d+ atom-\d+ atom-\d+' d='[^']*' style='[^']*stroke-width:([\d.]+)px")


class TestBondWidthScaling:
    """``bond_width_scaling=True``: OpenEye's scaled stroke, in both formats."""

    @pytest.mark.parametrize("image_format,ratio", [("svg", 1.0), ("png", 1.0), ("png", 2.0)])
    @pytest.mark.parametrize("background", ["#FFFFFF", None])
    def test_renders(self, image_format, ratio, background):
        """The background, the structure and the title are drawn with the scaled stroke."""
        style = OPENEYE.derive("scaled-bg", background=background)
        disp, ctx = _display(image_format=image_format, device_pixel_ratio=ratio, bond_width_scaling=True,
                             style=style)
        assert ENGINE.render_display(disp, ctx).data

    @pytest.mark.parametrize(("structure_scale", "stroke"), [
        (0.2, 1.0), (0.3, 1.0), (0.6, 1.0), (0.8, 2.0), (1.0, 3.0), (1.2, 3.0), (1.5, 4.0), (2.0, 6.0),
    ])
    def test_stroke_follows_the_drawing_scale(self, structure_scale, stroke):
        """A smaller drawing gets a thinner stroke, in whole pixels, as OpenEye 2026.1 draws it.

        OpenEye's scaled pen is the style's bond width times the bond length over 25 px,
        rounded down, and at least 1 px; the expected strokes were probed at these scales.
        """
        disp, ctx = _display(image_format="svg", structure_scale=structure_scale, bond_width_scaling=True)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert set(map(float, _BOND_STROKE.findall(svg))) == {stroke}

    @pytest.mark.parametrize("structure_scale", [0.3, 0.6, 1.0, 1.5, 2.0])
    def test_stroke_matches_openeye(self, structure_scale):
        """Both engines draw the same scaled stroke at the same structure scale."""
        openeye = _openeye_engine()
        ctx = CNotebookContext(image_format="svg", structure_scale=structure_scale, bond_width_scaling=True)
        oe_svg = openeye.render_display(make_depiction(openeye.from_smiles("c1ccccc1CCO"), ctx=ctx).display, ctx)
        # An OpenEye line without a stroke-width attribute has SVG's default width of 1.
        oe_strokes = {float(w or 1) for w in re.findall(r"<line [^>]*?(?:stroke-width=\"([\d.]+)\"[^>]*)?/>",
                                                         oe_svg.data.decode())}
        disp, _ = _display(image_format="svg", structure_scale=structure_scale, bond_width_scaling=True)
        rd_strokes = set(map(float, _BOND_STROKE.findall(ENGINE.render_display(disp, ctx).data.decode())))
        assert rd_strokes == oe_strokes

    def test_png_stroke_is_oversampled(self):
        """A PNG at device pixel ratio 2 draws the scaled stroke twice as wide, like the rest of the drawing."""
        disp, _ = _display(image_format="png", structure_scale=1.0, bond_width_scaling=True)
        assert disp._drawer("png", 1.0).drawOptions().bondLineWidth == 3.0
        assert disp._drawer("png", 2.0).drawOptions().bondLineWidth == 6.0

    @pytest.mark.parametrize("image_format", ["svg", "png"])
    def test_grid_shrink_and_margin(self, image_format):
        """MolGrid's stroke shrink and a margin override draw on top of the scaled stroke."""
        from types import SimpleNamespace

        from cnotebook.engines.rdkit.render import make_display

        ctx = CNotebookContext(image_format=image_format, structure_scale=1.0, bond_width_scaling=True)
        disp = make_display(SimpleNamespace(mol=make_depiction(_mol(), ctx=ctx).display.mol), ctx, None, margin=20)
        ENGINE.apply_rule(disp, Highlight((Match((0, 1)),), Color(255, 0, 0), HighlightStyle.STICK))
        ENGINE.scale_bond_widths(disp, 0.5)
        assert disp.draw_options["bondLineWidth"] == 1.5
        assert ENGINE.render_display(disp, ctx).data

    @pytest.mark.parametrize("image_format", ["svg", "png"])
    def test_rdkit_scaled_stroke_renders(self, image_format):
        """RDKit's own ``scaleBondWidth``, set by a callback, draws the background without a molecule yet."""
        disp, ctx = _display(image_format=image_format)
        disp.draw_options["scaleBondWidth"] = True
        assert ENGINE.render_display(disp, ctx).data


def _linear(orientation):
    # But-2-yne: drawn without labels on both engines; ethane gets OpenEye's "C" labels.
    return ENGINE.prepare_2d(_mol("CC#CC", title=""), PrepareOptions(clear_coords=True, orientation=orientation))


class TestLinearMolecules:
    """A molecule whose bonds share one axis still gets a canvas that shows its bonds."""

    @pytest.mark.parametrize("orientation", [Orientation.HORIZONTAL, Orientation.VERTICAL])
    def test_logical_size_covers_the_stroke(self, orientation):
        """The thin axis is at least the bond stroke wide, so neither dimension collapses to 0."""
        disp, _ = _display(_linear(orientation))
        stroke = disp.draw_options["bondLineWidth"]
        assert min(disp.width, disp.height) >= stroke + 1
        assert max(disp.width, disp.height) > 20

    @pytest.mark.parametrize("orientation", [Orientation.HORIZONTAL, Orientation.VERTICAL])
    def test_png_shows_the_bond(self, orientation):
        """PNG pixels follow the logical size, and dark bond pixels run the bond's length.

        But-2-yne's thin side is raised to OpenEye's minimum canvas.
        """
        disp, ctx = _display(_linear(orientation), image_format="png", device_pixel_ratio=2.0)
        image = Image.open(io.BytesIO(ENGINE.render_display(disp, ctx).data)).convert("RGBA")
        assert image.size == (round(disp.width * 2), round(disp.height * 2))
        dark = [(x, y) for x in range(image.width) for y in range(image.height)
                if image.getpixel((x, y))[3] > 128 and max(image.getpixel((x, y))[:3]) < 128]
        along = {x for x, _y in dark} if orientation is Orientation.HORIZONTAL else {y for _x, y in dark}
        assert len(along) >= 2 * disp.bond_px

    @pytest.mark.parametrize("orientation", [Orientation.HORIZONTAL, Orientation.VERTICAL])
    def test_svg_bond_stroke_lies_inside_the_canvas(self, orientation):
        """The SVG has the bond path at full length, and its stroke fits inside the viewBox.

        RDKit shrinks the whole drawing when the panel is thinner than it needs, so the
        length check catches a canvas that is positive but still too thin.
        """
        disp, ctx = _display(_linear(orientation), image_format="svg")
        svg = ENGINE.render_display(disp, ctx).data.decode()
        match = re.search(r"<path class='bond-0[^']*' d='([^']*)'[^>]*stroke-width:([\d.]+)px", svg)
        assert match, "no bond path"
        points = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", match.group(1))]
        half = float(match.group(2)) / 2
        across = [y for _x, y in points] if orientation is Orientation.HORIZONTAL else [x for x, _y in points]
        thin_side = disp.height if orientation is Orientation.HORIZONTAL else disp.width
        assert min(across) - half >= 0
        assert max(across) + half <= thin_side
        (x1, y1), (x2, y2) = points
        assert ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 == pytest.approx(disp.bond_px, rel=0.05)


class TestHydrogenOnlyMolecules:
    """Molecules without heavy atoms, where CoordGen alone gives NaN coordinates, still render."""

    def test_h2_display_has_a_sensible_size(self):
        """[H][H] spans a bond plus two labels (32x8), like ethane's 28-pixel bond axis, not 1x1 or 2x2.

        Unlike ethane, the H labels give the cross axis a height, so it is not padded to
        two bond lengths.
        """
        disp, _ = _display(_mol("[H][H]", title=""))
        assert disp.width >= 25 and disp.height >= 6
        assert max(disp.width, disp.height) <= 100

    def test_h2_svg_has_a_finite_bond(self):
        """The SVG carries no NaN and draws the H-H bond at a visible length."""
        disp, ctx = _display(_mol("[H][H]", title=""), image_format="svg")
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert "nan" not in svg.lower()
        match = re.search(r"<path class='bond-0[^']*' d='([^']*)'", svg)
        assert match, "no bond path"
        points = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", match.group(1))]
        (x1, y1), (x2, y2) = points[0], points[-1]
        assert ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 > 5

    def test_h2_png_has_ink(self):
        """The PNG has opaque ink (the grey hydrogen colour) on the white background."""
        disp, ctx = _display(_mol("[H][H]", title=""), image_format="png")
        image = Image.open(io.BytesIO(ENGINE.render_display(disp, ctx).data)).convert("RGBA")
        ink = [(x, y) for x in range(image.width) for y in range(image.height)
               if image.getpixel((x, y))[3] > 128 and max(image.getpixel((x, y))[:3]) < 200]
        assert len(ink) > 20
        assert len({x for x, _y in ink}) > 2 * disp.bond_px

    def test_lone_hydrogen_draws_its_label(self):
        """[H] renders with finite coordinates and a filled label glyph."""
        disp, ctx = _display(_mol("[H]", title=""), image_format="svg")
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert "nan" not in svg.lower()
        assert re.search(r"<path class='atom-0' d='[^']*\d", svg), "no label glyph"
        assert disp.width >= 5 and disp.height >= 5

    def test_measuring_nan_coordinates_raises(self):
        """A molecule that bypassed preparation with NaN coordinates is an error, not a 1x1 drawing."""
        from rdkit.Chem import rdCoordGen

        from cnotebook.engines.rdkit.render import measure_structure
        from cnotebook.engines.rdkit.style import draw_options_for

        mol = _mol("[H][H]", title="")
        rdCoordGen.AddCoords(mol)
        values = draw_options_for(OPENEYE, CNotebookContext(), mol, bond_px=22.5)
        with pytest.raises(ValueError, match="non-finite"):
            measure_structure(mol, values, font_path())


class TestRules:
    """apply_rule in this stage."""

    def test_native_callback_runs_for_rdkit_and_any(self):
        """Callbacks restricted to rdkit or unrestricted run; openeye-only ones are skipped."""
        disp, _ = _display()
        seen = []
        ENGINE.apply_rule(disp, NativeCallback(lambda d: seen.append("any"), None))
        ENGINE.apply_rule(disp, NativeCallback(lambda d: seen.append("rdkit"), "rdkit"))
        ENGINE.apply_rule(disp, NativeCallback(lambda d: seen.append("openeye"), "openeye"))
        assert seen == ["any", "rdkit"]

    def test_highlight_is_recorded(self):
        """Highlight rules are recorded on the display (details in test_rdkit_highlight.py)."""
        from cnotebook.core.types import HighlightStyle

        disp, _ = _display()
        ENGINE.apply_rule(disp, Highlight((Match((0,)),), Color(255, 0, 0), HighlightStyle.STICK))
        assert disp.highlight_atoms == {0: Color(255, 0, 0)}

    def test_unknown_rule_is_a_type_error(self):
        """Anything that is not a display rule is rejected."""
        disp, _ = _display()
        with pytest.raises(TypeError, match="Not a display rule"):
            ENGINE.apply_rule(disp, object())

    def test_context_callback_receives_rdkit_display(self):
        """A context callback gets the per-render RDKitDisplay and may change its fields."""
        def recolour(display):
            assert isinstance(display, RDKitDisplay)
            display.highlight_atoms = {0: Color(255, 0, 0)}

        ctx = CNotebookContext(image_format="svg")
        ctx.add_callback(recolour)
        dep = make_depiction(_mol(), ctx=ctx)
        assert dep.display.highlight_atoms == {0: Color(255, 0, 0)}


class TestCanvas:
    """RDKitCanvas draws text and composes displays."""

    def test_text_svg(self):
        """Text is drawn with the bundled font; baseline at y."""
        canvas = RDKitCanvas(200, 200, "svg")
        canvas.draw_text(100, 100, "EMPTY", size=20, color=Color(0, 0, 128))
        image = canvas.finish()
        assert image.mime_type == "image/svg+xml"
        ys = _glyph_ys(image.data.decode(), with_class=False)
        assert max(ys) == pytest.approx(100, abs=1.0)
        assert max(ys) - min(ys) == pytest.approx(20 * LIBERATION_CAP_HEIGHT, rel=0.1)
        assert "#000080" in image.data.decode().upper()

    def test_png_with_display(self):
        """A PNG canvas composes a display and honours the scale."""
        disp, _ = _display()
        canvas = RDKitCanvas(400, 300, "png", scale=2.0)
        canvas.draw_display(disp, 10, 10, disp.width, disp.height)
        canvas.draw_text(200, 290, "label", size=12, color=Color(0, 0, 0), align="center", bold=True)
        image = canvas.finish()
        assert Image.open(io.BytesIO(image.data)).size == (800, 600)
        assert (image.logical_width, image.logical_height) == (400, 300)

    def test_png_canvas_composites_display_and_text(self):
        """The display's ink and the drawn text both reach the PNG pixels."""
        disp, _ = _display()

        def dark_pixels(with_text, box):
            canvas = RDKitCanvas(400, 300, "png", scale=2.0)
            canvas.draw_display(disp, 10, 10, disp.width, disp.height)
            if with_text:
                canvas.draw_text(200, 290, "label", size=12, color=Color(0, 0, 0), align="center", bold=True)
            image = Image.open(io.BytesIO(canvas.finish().data)).convert("L")
            return sum(image.crop(box).histogram()[:96])

        text_box = (300, 540, 500, 600)
        assert dark_pixels(False, text_box) == 0
        assert dark_pixels(True, text_box) > 100                           # measured 376
        assert dark_pixels(False, (20, 20, int(20 + disp.width * 2), int(20 + disp.height * 2))) > 1000   # measured 2047

    def test_svg_with_display(self):
        """An SVG canvas nests the display's SVG at the requested position."""
        disp, _ = _display()
        canvas = RDKitCanvas(400, 300, "svg")
        canvas.draw_display(disp, 25, 30, disp.width, disp.height)
        svg = canvas.finish().data.decode()
        assert re.search(r"<svg[^>]* x='25(\.0)?' y='30(\.0)?'", svg)

    def test_rejects_foreign_displays(self):
        """Only RDKitDisplay objects can be drawn."""
        with pytest.raises(TypeError):
            RDKitCanvas(10, 10, "svg").draw_display(object(), 0, 0, 10, 10)


def _openeye_engine():
    """The OpenEye engine, or a skip when the toolkit is missing or unlicensed."""
    pytest.importorskip("openeye.oedepict")
    from cnotebook.core.errors import EngineUnavailableError
    from cnotebook.engines import get_engine

    try:
        return get_engine("openeye")
    except EngineUnavailableError as exc:
        pytest.skip(str(exc))


_ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
_PROBE_MOLECULES = ("C", "CC", "[H][H]", "[He]", "CO", "CCO", "C=CC", "c1ccccc1", _ASPIRIN)
_PROBE_SETTINGS = {
    "fixed-0.6": {"structure_scale": 0.6},
    "fixed-0.6-untitled": {"structure_scale": 0.6, "title": False},
    "fixed-1.0": {"structure_scale": 1.0},
    "fixed-1.0-untitled": {"structure_scale": 1.0, "title": False},
    "auto": {"auto_scale": True},
    "auto-no-min": {"auto_scale": True, "min_width": None, "min_height": None},
    "auto-no-min-untitled": {"auto_scale": True, "min_width": None, "min_height": None, "title": False},
    "width-150": {"width": 150},
    "height-150": {"height": 150},
    "width-height-150": {"width": 150, "height": 150},
    "auto-width-150": {"auto_scale": True, "width": 150},
    "auto-height-150": {"auto_scale": True, "height": 150},
    "auto-width-height-150": {"auto_scale": True, "width": 150, "height": 150},
    "auto-no-min-width-150": {"auto_scale": True, "width": 150, "min_width": None, "min_height": None},
    "auto-no-min-height-150": {"auto_scale": True, "height": 150, "min_width": None, "min_height": None},
}
# Task 57 fix round 3 measured the extent OpenEye's one-side AutoScale fits, in bond lengths:
# CC 1.98 wide, CO 2.20, CCO 2.26 wide and 1.20 high, propene 1.73 wide and 1.00 high, methane
# 0.98 by 1.09, He 1.21 by 1.02, water 1.71 by 1.09. Unlabelled molecules fit their span
# exactly, but the room added for labels is 2.0 font sizes for ethane and methane, 2.5 for
# helium and 3.5 for water, which neither OpenEye's label boxes nor its glyphs reproduce.
_AUTOSCALE_FIT = ("with one side set, OpenEye's AutoScale fits more room around labels and terminal "
                  "double bonds than it draws (CCO 1.20 bond lengths high against 1.09 drawn, propene "
                  "1.73 wide against 1.50 drawn); RDKit fills the set side with OpenEye-sized label "
                  "boxes and sizes the free side from the ink it draws")
_LONE_LABEL_FIT = ("with one side set, OpenEye fits a molecule that is only labels by an extent its label "
                   "boxes do not give (methane 0.98 by 1.09 bond lengths, He 1.21 by 1.02); OpenEye's "
                   "layout puts both atoms of [H][H] on one point")
# Cases outside the C4 canvas tolerance, as {(smiles, setting): (OpenEye size, RDKit size, cause)}.
# The test asserts these sizes, so a change in either engine shows up.
_PROBE_DOCUMENTED = {
    ("[H][H]", "auto-no-min-width-150"): ((150, 80), (150, 56), _LONE_LABEL_FIT),
    ("[H][H]", "auto-no-min-height-150"): ((50, 150), (82, 150), _LONE_LABEL_FIT),
    ("[He]", "auto-no-min-width-150"): ((150, 64), (150, 57), _LONE_LABEL_FIT),
    ("[He]", "auto-no-min-height-150"): ((94, 150), (76, 150), _LONE_LABEL_FIT),
    ("CCO", "auto-height-150"): ((231, 150), (244, 150), _AUTOSCALE_FIT),
    ("CCO", "auto-no-min-width-150"): ((150, 81), (150, 86), _AUTOSCALE_FIT),
    ("CCO", "auto-no-min-height-150"): ((231, 150), (244, 150), _AUTOSCALE_FIT),
    ("C=CC", "auto-no-min-width-150"): ((150, 85), (150, 98), _AUTOSCALE_FIT),
}


def _probe_params():
    return [pytest.param(smiles, setting, id=f"{smiles}-{setting}")
            for smiles in _PROBE_MOLECULES for setting in _PROBE_SETTINGS]


def _ink_box(svg, band_top, band_bottom):
    """Bounding box of every drawn path point outside the title band."""
    xs, ys = [], []
    for d in re.findall(r"<path\b[^>]*\bd='([^']*)'", svg):
        for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d):
            if not band_top <= float(y) <= band_bottom:
                xs.append(float(x))
                ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


class TestMinimumCanvas:
    """Very small molecules get OpenEye's minimum canvas on the same coordinates (Task 57)."""

    @pytest.mark.parametrize(("smiles", "setting"), _probe_params())
    def test_canvas_matches_openeye(self, smiles, setting):
        """RDKit's canvas is within the C4 canvas tolerance (5%) of OpenEye's.

        The few cases outside it are listed, with their cause, in ``_PROBE_DOCUMENTED``.
        """
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(**_PROBE_SETTINGS[setting])
        oe_w, oe_h = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        rd_w, rd_h = ENGINE.display_size(make_depiction(rdmol, ctx=ctx).display)
        documented = _PROBE_DOCUMENTED.get((smiles, setting))
        if documented is not None:
            oe_size, rd_size, _cause = documented
            assert (oe_w, oe_h) == pytest.approx(oe_size, abs=1)
            assert (rd_w, rd_h) == pytest.approx(rd_size, abs=1)
            return
        assert rd_w == pytest.approx(oe_w, rel=0.05)
        assert rd_h == pytest.approx(oe_h, rel=0.05)

    @pytest.mark.parametrize("title", [True, False])
    @pytest.mark.parametrize("smiles", ["C", "[He]", "CO", "C=CC", "c1ccccc1"])
    def test_structure_is_centred(self, smiles, title):
        """In the enlarged canvas the structure sits in the middle, as on OpenEye.

        RDKit's ink box is centred in the structure area. For molecules drawn without
        labels the bond lines sit where OpenEye puts them; OpenEye places labelled atoms
        by its own label box (methane's atom is 5.6 px below the centre at 0.6), which
        RDKit does not reproduce.
        """
        from tests.parity import parse_openeye_svg, parse_rdkit_svg, shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", title=title)
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        assert rd_disp.width > 50 and rd_disp.height > 50
        band = rd_disp.title_band()
        rd_svg = ENGINE.render_display(rd_disp, ctx).data.decode()
        x0, y0, x1, y1 = _ink_box(rd_svg, -1.0, band - 0.5 if band else -1.0)
        assert (x0 + x1) / 2 == pytest.approx(rd_disp.width / 2, abs=1.5)
        assert (y0 + y1) / 2 == pytest.approx(band + (rd_disp.height - band) / 2, abs=1.5)
        oe_disp = make_depiction(oemol, ctx=ctx).display
        oe_lines = parse_openeye_svg(oe_engine.render_display(oe_disp, ctx).data.decode()).segments
        rd_geometry = parse_rdkit_svg(rd_svg)
        rd_lines = rd_geometry.segments
        if oe_lines and rd_lines and not rd_geometry.atom_label_heights:
            def centre(segments):
                xs = [v for s in segments for v in (s.x1, s.x2)]
                ys = [v for s in segments for v in (s.y1, s.y2)]
                return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

            assert centre(rd_lines) == pytest.approx(centre(oe_lines), abs=3.0)

    def test_molecules_above_the_floor_keep_their_size(self):
        """Benzene-ethanol is larger than the floor, so its canvas is the fitted one."""
        disp, _ = _display(title=False)
        assert disp.width > 60 and disp.height > 30
        wide, _ = _display(title=False, width=300)
        assert wide.height == disp.height

    def test_floor_follows_the_margin(self):
        """The square floor is a 50-pixel structure area plus the margins (OpenEye: 84 at 20%)."""
        ctx = CNotebookContext(title=False)
        dep = make_depiction(_mol("C", title=""), ctx=ctx)
        assert ENGINE.display_size(ENGINE.make_display(dep, ctx, None)) == (56, 56)
        assert ENGINE.display_size(ENGINE.make_display(dep, ctx, None, margin=20.0)) == (84, 84)

    def test_labelled_molecule_with_a_set_width_gets_the_50_pixel_floor(self):
        """With only the width set, a labelled molecule's height is at least 50 pixels."""
        disp, _ = _display(_mol("CO", title=""), width=150)
        assert (disp.width, disp.height) == (150, 50)
        bare, _ = _display(_mol("CCCC", title=""), width=150)
        assert bare.height < 50


class TestOpenEyeLabelBoxes:
    """RDKit sizes its canvas from OpenEye-sized label boxes and still draws its own glyphs (Task 57)."""

    @staticmethod
    def _extent(smiles, scale=1.0):
        from cnotebook.engines.rdkit.fonts import font_path
        from cnotebook.engines.rdkit.render import _measure
        from cnotebook.engines.rdkit.style import draw_options_for
        from cnotebook.styles import OPENEYE

        ctx = CNotebookContext(title=False, structure_scale=scale)
        mol = make_depiction(_mol(smiles, title=""), ctx=ctx).mol
        values = draw_options_for(OPENEYE, ctx, mol, bond_px=37.5 * scale)
        return _measure(mol, values, font_path()), values

    def test_box_reaches_past_the_glyphs(self):
        """Ethane's "C" boxes are OpenEye's 0.76/0.9 font sizes wide, wider than RDKit's glyph ink."""
        extent, values = self._extent("CC")
        assert values["fixedFontSize"] == 18
        left, right = (v / 18 for v in extent.overhang[:2])
        assert left == pytest.approx(0.76 / 0.9 / 2, abs=0.02)
        assert right == pytest.approx(0.76 / 0.9 / 2, abs=0.02)
        assert extent.width > extent.drawn[0] + 2

    # (symbol, hydrogens, charge, isotope, side) -> OpenEye's label box width in font sizes at
    # font 73, measured from its canvas sizes by margin bisection (Task 57 fix rounds 2 and 3).
    @pytest.mark.parametrize(("label", "width"), [
        (("He", 0, 0, 0, "E"), 1.4778), (("Na", 0, 0, 0, "E"), 1.4444), (("Na", 0, 1, 0, "E"), 1.7403),
        (("N", 3, 0, 0, "E"), 1.7737), (("C", 4, 0, 0, "E"), 1.8403), (("O", 2, 0, 0, "W"), 1.9181),
        (("Cl", 1, 0, 0, "W"), 1.7667), (("O", 1, -1, 0, "W"), 1.8195), (("N", 4, 1, 0, "E"), 1.7737),
        (("C", 4, 0, 13, "E"), 2.5636), (("Fe", 0, 2, 0, "E"), 1.9918),
    ])
    def test_label_box_width_matches_openeye(self, label, width):
        """The modelled box is within 0.03 font sizes of OpenEye's (0.06 for the doubly charged iron)."""
        from cnotebook.engines.rdkit.render import _openeye_label_box

        x0, x1, _y0, _y1 = _openeye_label_box(*label, 73)
        assert x1 - x0 == pytest.approx(width, abs=0.06 if label[2] == 2 else 0.03)

    @pytest.mark.parametrize(("label", "height"), [
        (("He", 0, 0, 0, "E"), 0.9259), (("Na", 0, 1, 0, "E"), 0.9259), (("N", 3, 0, 0, "E"), 1.0287),
        (("C", 4, 0, 13, "E"), 1.0287), (("O", 2, 0, 0, "W"), 1.0287),
    ])
    def test_label_box_height_matches_openeye(self, label, height):
        """Charges and isotopes add no height; a hydrogen-count subscript adds 0.103 font sizes below."""
        from cnotebook.engines.rdkit.render import _openeye_label_box

        _x0, _x1, y0, y1 = _openeye_label_box(*label, 73)
        assert y1 - y0 == pytest.approx(height, abs=0.005)

    @pytest.mark.parametrize("smiles", ["CNC", "CCN", "CO", "O", "N", "Cl", "[OH-]", "[NH4+]", "OC=O", "c1cc[nH]c1",
                                        "[Fe+2].c1cc[cH-]c1.c1cc[cH-]c1", "NCC(=O)O", "CC(N)C", "C1CCNC1"])
    def test_hydrogen_side_matches_openeye(self, smiles):
        """OpenEye writes each atom's hydrogens on the side ``_hydrogen_side`` predicts, on the same coordinates."""
        from cnotebook.engines.rdkit.render import _hydrogen_side
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", title=False, structure_scale=2.0)
        disp = make_depiction(oemol, ctx=ctx).display
        svg = oe_engine.render_display(disp, ctx).data.decode()
        texts = re.findall(r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*>\s*([^<]*?)\s*</text>', svg)
        checked = 0
        for oe_atom in disp.GetMolecule().GetAtoms():
            rd_atom = rdmol.GetAtomWithIdx(oe_atom.GetIdx())
            if rd_atom.GetTotalNumHs() == 0 or rd_atom.GetAtomicNum() == 6 and not rd_atom.GetFormalCharge():
                continue
            centre = disp.GetAtomDisplay(oe_atom).GetCoords()
            font = disp.GetAtomDisplay(oe_atom).GetLabelFont().GetSize()
            offsets = [(float(x) - centre.GetX(), float(y) - centre.GetY()) for x, y, text in texts if text == "H"]
            dx, dy = min(offsets, key=lambda o: math.hypot(*o))
            oe_side = "S" if dy > 0.6 * font else "N" if dy < -0.2 * font else "E" if dx > 0 else "W"
            assert _hydrogen_side(rdmol, rd_atom) == oe_side, (smiles, rd_atom.GetIdx())
            checked += 1
        assert checked

    def test_box_height_is_openeye_s(self):
        """A lone label's box is 5/6 of the font divided by 0.9 tall (OpenEye: 0.926 font sizes)."""
        extent, values = self._extent("[He]", scale=3.0)
        assert extent.height == pytest.approx(5 / 6 / 0.9 * values["fixedFontSize"], abs=1.0)
        assert extent.drawn[1] < extent.height - 5

    def test_ethane_canvas_is_openeye_s_and_the_drawing_is_rdkit_s(self):
        """Ethane at the default bond length gets OpenEye's 59x50; RDKit's bond and font are unchanged."""
        disp, ctx = _display(_mol("CC", title=""), image_format="svg", structure_scale=1.0)
        assert (disp.width, disp.height) == (59, 50)
        assert disp.draw_options["fixedBondLength"] == pytest.approx(37.5)
        assert disp.draw_options["fixedFontSize"] == 18
        svg = ENGINE.render_display(disp, ctx).data.decode()
        xs = [float(x) for d in re.findall(r"<path class='(?:atom|bond)-[^']*' d='([^']*)'", svg)
              for x, _y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d)]
        assert (min(xs) + max(xs)) / 2 == pytest.approx(disp.width / 2, abs=1.0)
        assert max(xs) - min(xs) == pytest.approx(self._extent("CC")[0].drawn[0], abs=1.5)


def _drawn_unit(display):
    """Median drawn pixels per coordinate unit over the bonds, from RDKit's drawn atom centres."""
    import math
    import statistics

    drawer = display._drawer("svg")
    conf = display.mol.GetConformer()
    ratios = []
    for bond in display.mol.GetBonds():
        a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        p, q = drawer.GetDrawCoords(a), drawer.GetDrawCoords(b)
        ratios.append(math.dist((p.x, p.y), (q.x, q.y)) / (conf.GetAtomPosition(a) - conf.GetAtomPosition(b)).Length())
    return statistics.median(ratios)


def _ink_in_panel(display, svg):
    """How far the structure's ink reaches past the panel inside the margins (negative when inside)."""
    xs, ys = [], []
    for d in re.findall(r"<path class='(?:atom|bond)[^']*' d='([^']*)'", svg):
        for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d):
            xs.append(float(x))
            ys.append(float(y))
    values, band = display.draw_options, display.title_band()
    return max(values["marginX"] - min(xs), max(xs) - (display.width - values["marginX"]),
               band + values["marginY"] - min(ys), max(ys) - (display.height - values["marginY"]))


def _ink_past_canvas(display, svg, kinds="atom|bond"):
    """How far the structure's ink reaches past the canvas, title band excluded (negative when on it).

    *kinds* is the alternation of SVG path classes counted as ink (``note`` for a molecule note).
    """
    xs, ys = [], []
    for d in re.findall(rf"<path class='(?:{kinds})[^']*' d='([^']*)'", svg):
        for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d):
            xs.append(float(x))
            ys.append(float(y))
    band = display.title_band()
    top = band if display.title_location == "top" else 0.0
    bottom = display.height - (band if display.title_location == "bottom" else 0.0)
    return max(-min(xs), max(xs) - display.width, top - min(ys), max(ys) - bottom)


_SHRINKING = ("[NH3+]CC(=O)[O-]", "O[C@H]([C@@H](O)C(=O)O)C(=O)O", "C[Mg]Br", "[13CH3]O", "C[C@H](N)C(=O)O")


class TestDrawnAtTheBondLength:
    """RDKit draws at fixedBondLength whenever its ink fits the panel, as OpenEye does (Task 57 fix round 3).

    RDKit fits its own label boxes, which are larger than the glyphs, into the panel; the
    display gives it a larger panel with the same centre so it does not shrink the structure.
    """

    @pytest.mark.parametrize("scale", [0.6, 1.0])
    @pytest.mark.parametrize("smiles", _SHRINKING)
    def test_labelled_molecules_are_not_shrunk(self, smiles, scale):
        """Glycine zwitterion, tartaric acid and others were drawn 1.4 to 6.5 percent too small.

        Placed where OpenEye puts its label boxes, the glyphs may reach into the margins
        (by up to 2 px at 1.0, alanine), as OpenEye's text does, but stay on the canvas.
        """
        pytest.importorskip("openeye.oedepict")
        from tests.parity import shared_pair

        _oemol, rdmol = shared_pair(smiles)
        disp, ctx = _display(rdmol, image_format="svg", structure_scale=scale)
        assert _drawn_unit(disp) == pytest.approx(disp.draw_options["fixedBondLength"], rel=0.002)
        assert _ink_past_canvas(disp, ENGINE.render_display(disp, ctx).data.decode()) <= 0.0

    @pytest.mark.parametrize("smiles", _SHRINKING)
    def test_filled_canvas_keeps_the_ink_inside(self, smiles):
        """Under auto scale with both sides set the ink fills the panel without crossing it."""
        disp, ctx = _display(_mol(smiles), image_format="svg", auto_scale=True, width=150, height=150)
        assert _ink_in_panel(disp, ENGINE.render_display(disp, ctx).data.decode()) <= 0.6

    def test_a_canvas_too_small_still_fits_the_structure(self):
        """A callback that shrinks the canvas below the ink gets RDKit's fit, not an overflowing drawing."""
        disp, ctx = _display(_mol("[NH3+]CC(=O)[O-]"), image_format="svg", structure_scale=1.0)
        disp.width, disp.height = disp.width * 0.7, disp.height * 0.7
        assert _drawn_unit(disp) < 0.8 * disp.draw_options["fixedBondLength"]
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert _ink_in_panel(disp, svg) < min(disp.draw_options["marginX"], disp.draw_options["marginY"])

    def test_a_changed_bond_length_is_fitted(self):
        """A callback that raises fixedBondLength gets RDKit's fit, since the measured ink no longer applies."""
        disp, ctx = _display(_mol("[NH3+]CC(=O)[O-]"), image_format="svg", structure_scale=1.0)
        disp.draw_options["fixedBondLength"] *= 2
        assert _ink_in_panel(disp, ENGINE.render_display(disp, ctx).data.decode()) <= 0.6

    @pytest.mark.parametrize("margin", [2.5, 5.0])
    @pytest.mark.parametrize("scale", [0.6, 1.0, 3.0])
    @pytest.mark.parametrize("smiles", ["CC(=C)C", "CC=CC", "C=CC(C)=C", "[Na+]", "Cl", "[13CH3]O", "C=C=C"])
    def test_ink_stays_on_the_canvas(self, smiles, scale, margin):
        """Side lines of double bonds and label glyphs may reach into the margins, but not past the canvas."""
        ctx = CNotebookContext(image_format="svg", title=False, structure_scale=scale)
        dep = make_depiction(_mol(smiles, title=""), ctx=ctx)
        disp = ENGINE.make_display(dep, ctx, None, margin=margin)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        values = disp.draw_options
        assert _ink_past_canvas(disp, svg) <= 0.0
        if disp.mol.GetNumBonds():
            assert _drawn_unit(disp) == pytest.approx(values["fixedBondLength"], rel=0.002)

    def test_large_structures_are_measured_at_their_size(self):
        """A 120-carbon chain at 1.5 is wider than the old 4000 px scratch canvas; it is measured and drawn whole."""
        from tests.parity import parity_corpus, shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(dict(parity_corpus())["alkane-c120"])
        ctx = CNotebookContext(image_format="svg", structure_scale=1.5)
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        oe_w, oe_h = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        assert rd_disp.width == pytest.approx(oe_w, rel=0.05)
        assert rd_disp.height == pytest.approx(oe_h, rel=0.05)
        assert _ink_in_panel(rd_disp, ENGINE.render_display(rd_disp, ctx).data.decode()) <= 0.6

    def test_highlighted_molecules_are_fitted(self):
        """Highlight circles are not in the measured ink, so RDKit fits them into the panel as before."""
        disp, _ = _display(_mol("[NH3+]CC(=O)[O-]"), image_format="svg", structure_scale=1.0)
        plain = _drawn_unit(disp)
        disp.highlight_atoms = {i: Color(255, 0, 0) for i in range(disp.mol.GetNumAtoms())}
        assert _drawn_unit(disp) < plain

    @staticmethod
    def _scale_coordinates(display):
        conf = display.mol.GetConformer()
        for i in range(display.mol.GetNumAtoms()):
            p = conf.GetAtomPosition(i)
            conf.SetAtomPosition(i, (10 * p.x, 10 * p.y, p.z))

    @staticmethod
    def _replace_molecule(display):
        from rdkit.Chem import rdDepictor

        mol = Chem.MolFromSmiles("c1ccccc1O")
        rdDepictor.Compute2DCoords(mol)
        display.mol = mol

    @staticmethod
    def _relabel_atom(display):
        display.draw_options["atomLabels"] = {0: "CF3"}

    @staticmethod
    def _set_display_label(display):
        display.mol.GetAtomWithIdx(0).SetProp("_displayLabel", "CF<sub>3</sub>")

    @pytest.mark.parametrize("change", ["_scale_coordinates", "_replace_molecule", "_relabel_atom",
                                        "_set_display_label"])
    def test_a_callback_that_changes_the_molecule_is_fitted(self, change):
        """The ink and placement measured for another molecule are ignored; RDKit fits the new one.

        Scaling butane's coordinates tenfold once drew it 97 px past the canvas at 11.6 px
        per unit, from the extent measured before the callback ran (Codex gate round 2).
        """
        ctx = CNotebookContext(image_format="svg", structure_scale=1.0)
        ctx.add_callback(getattr(self, change))
        disp = make_depiction(_mol("CCCC", title="butane"), ctx=ctx).display
        assert _ink_past_canvas(disp, ENGINE.render_display(disp, ctx).data.decode()) <= 0.0
        unmeasured = disp.copy()
        del unmeasured.draw_options["inkExtent"]
        assert _drawn_unit(disp) == pytest.approx(_drawn_unit(unmeasured))

    @pytest.mark.parametrize("smiles", ["CC", "CCCC"])
    def test_a_callback_that_adds_a_molecule_note_is_fitted(self, smiles):
        """A ``molNote`` added by a callback stays on the canvas, drawn exactly as RDKit's own fit draws it.

        Molecule properties were not in the measured key, so the note was once drawn wholly
        off ethane's 59x50 canvas, at x 92 to 103 and y -26 to -13 (Codex gate round 3).
        """
        ctx = CNotebookContext(image_format="svg", structure_scale=1.0)
        ctx.add_callback(lambda display: display.mol.SetProp("molNote", "X"))
        disp = make_depiction(_mol(smiles, title=smiles), ctx=ctx).display
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert "class='note'" in svg
        assert _ink_past_canvas(disp, svg, kinds="note") <= 0.0
        unmeasured = disp.copy()
        del unmeasured.draw_options["inkExtent"]
        assert svg == ENGINE.render_display(unmeasured, ctx).data.decode()

    def test_an_unchanged_display_and_its_copy_keep_the_bond_length(self):
        """A callback that leaves the molecule alone, and a copy of the display, still draw at fixedBondLength.

        RDKit's own fit shrinks the glycine zwitterion by 4 percent at 1.0, so the bond
        length shows which path drew it.
        """
        ctx = CNotebookContext(image_format="svg", structure_scale=1.0)
        ctx.add_callback(lambda display: setattr(display, "title", "renamed"))
        disp = make_depiction(_mol("[NH3+]CC(=O)[O-]"), ctx=ctx).display
        for shown in (disp, disp.copy()):
            assert _drawn_unit(shown) == pytest.approx(shown.draw_options["fixedBondLength"], rel=0.002)


_RULE_MOLECULES = (
    "COC", "CSC", "CNC", "C=CCC", "CC=CC", "CC#CC", "CCOCC", "CCC[N+](C)(C)C", "c1ccncc1", "C[n+]1ccccc1",
    "CC#N", "C=O", "C#N", "OC=O", "C=C=C", "N#N", "C=N", "CCN", "CC(=C)C", "CCCO", "CCCCl", "CCC", "CCCC",
    "Cc1ccccc1", "O", "F", "Cl", "Br", "S", "I", "N", "[Na+]", "[He]", "C=C(C)CC", "CC(=C)C(C)=C", "C=CC",
    "[13CH3]O", "[Fe+2].c1cc[cH-]c1.c1cc[cH-]c1",
)
_RULE_SETTINGS = {
    "0.6": {"structure_scale": 0.6}, "0.6-untitled": {"structure_scale": 0.6, "title": False},
    "1.0": {"structure_scale": 1.0}, "1.0-untitled": {"structure_scale": 1.0, "title": False},
    "1.5-untitled": {"structure_scale": 1.5, "title": False},
}


class TestMinimumCanvasRule:
    """OpenEye's square and per-side minimum canvas, decided from its label boxes (Task 57 fix round 2)."""

    @pytest.mark.parametrize("setting", list(_RULE_SETTINGS))
    @pytest.mark.parametrize("smiles", _RULE_MOLECULES)
    def test_canvas_matches_openeye(self, smiles, setting):
        """Small molecules get OpenEye's canvas within 5%: square, 50 px floor or the square's side.

        Butane, dimethyl ether, butyne and N-methylpyridinium (narrow side) keep the square's
        56 px on a short side; ethanol, acetonitrile and pyridine (narrow side) get 50; lone
        halides and water switch to 50x50 at the default bond length.
        """
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(**_RULE_SETTINGS[setting])
        oe_size = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        rd_size = ENGINE.display_size(make_depiction(rdmol, ctx=ctx).display)
        assert rd_size[0] == pytest.approx(oe_size[0], rel=0.05)
        assert rd_size[1] == pytest.approx(oe_size[1], rel=0.05)

    @pytest.mark.parametrize("scale", [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5])
    @pytest.mark.parametrize("smiles", ["CC", "CO", "CF", "CC#N", "CCO", "O", "F", "C#N"])
    def test_square_switch_follows_openeye(self, smiles, scale):
        """Across bond lengths of 19 to 56 px the square/50 px switch lands where OpenEye's does."""
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(title=False, structure_scale=scale)
        oe_w, oe_h = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        rd_w, rd_h = ENGINE.display_size(make_depiction(rdmol, ctx=ctx).display)
        assert rd_w == pytest.approx(oe_w, rel=0.05)
        assert rd_h == pytest.approx(oe_h, rel=0.05)


def _oe_atom_centroid(display):
    mol = display.GetMolecule()
    points = [display.GetAtomDisplay(atom).GetCoords() for atom in mol.GetAtoms()]
    return (sum(p.GetX() for p in points) / len(points), sum(p.GetY() for p in points) / len(points))


def _rd_atom_centroid(display):
    drawer = display._drawer("svg")
    points = [drawer.GetDrawCoords(i) for i in range(display.mol.GetNumAtoms())]
    return (sum(p.x for p in points) / len(points), sum(p.y for p in points) / len(points))


# OpenEye's square minimum canvas, and sides it raises to the square's side (butyne's
# 56 px height up to 1.5): Task 57 fix round 3 found RDKit 5.8 to 14.2 px off here.
_MINIMUM_PLACEMENT = [("C", 0.6), ("[He]", 0.6), ("[Na+]", 0.6), ("O", 0.6), ("CC", 0.6), ("CO", 0.6),
                      ("C#CC", 1.0), ("C#CC", 1.5), ("CC#CC", 0.6), ("CC#CC", 1.0), ("C=C=C", 1.0)]


def _placement_offset(smiles, **options):
    """RDKit minus OpenEye atom centroid, canvas size difference split, in px."""
    from tests.parity import shared_pair

    oe_engine = _openeye_engine()
    oemol, rdmol = shared_pair(smiles)
    ctx = CNotebookContext(image_format="svg", **options)
    oe_disp, rd_disp = make_depiction(oemol, ctx=ctx).display, make_depiction(rdmol, ctx=ctx).display
    (oe_x, oe_y), (rd_x, rd_y) = _oe_atom_centroid(oe_disp), _rd_atom_centroid(rd_disp)
    oe_w, oe_h = oe_engine.display_size(oe_disp)
    return rd_x - (rd_disp.width - oe_w) / 2 - oe_x, rd_y - (rd_disp.height - oe_h) / 2 - oe_y


_CHOLESTEROL = "C[C@H](CCCC(C)C)[C@H]1CC[C@@H]2[C@@]1(CC[C@H]3[C@H]2CC=C4[C@@]3(CC[C@@H](C4)O)C)C"
_MORPHINE = "CN1CC[C@]23c4c5ccc(O)c4O[C@H]2[C@@H](O)C=C[C@H]3[C@H]1C5"
_TESTOSTERONE = "C[C@]12CC[C@H]3[C@@H](CCC4=CC(=O)CC[C@]34C)[C@@H]1CC[C@@H]2O"
_NICKEL_CARBONYL = "[C-]#[O+].[C-]#[O+].[C-]#[O+].[C-]#[O+].[Ni]"


class TestLabelledPlacement:
    """Where labelled molecules sit on the canvas, against OpenEye on the same coordinates."""

    @pytest.mark.parametrize(("smiles", "scale"), [
        ("CCO", 0.6), ("CCO", 1.0), (_ASPIRIN, 0.6), (_ASPIRIN, 1.0), ("CC(=O)[O-]", 1.0),
        ("C[n+]1ccccc1", 1.0), ("CC", 1.0), ("CO", 1.0), ("CCO", 1.5), ("CCCCl", 1.5), ("[13CH3]O", 1.0),
        ("[NH3+]CC(=O)[O-]", 1.0), ("C[Mg]Br", 1.0), ("CC#N", 1.0), ("[He]", 1.0), ("O", 1.5),
    ])
    def test_atoms_sit_where_openeye_puts_them(self, smiles, scale):
        """Above the minimum canvas, the atom centroids agree within 1 px once the canvases' size difference is split.

        OpenEye centres the atom centres together with its label boxes; RDKit is moved to
        the same place (Task 57 fix round 3; it centred its own boxes, up to 11 px away).
        """
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", structure_scale=scale)
        oe_disp = make_depiction(oemol, ctx=ctx).display
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        assert rd_disp.draw_options["atomLabels"] or re.search(
            r"class='atom-\d+'", ENGINE.render_display(rd_disp, ctx).data.decode())
        (oe_x, oe_y), (rd_x, rd_y) = _oe_atom_centroid(oe_disp), _rd_atom_centroid(rd_disp)
        oe_w, oe_h = oe_engine.display_size(oe_disp)
        assert rd_x - (rd_disp.width - oe_w) / 2 == pytest.approx(oe_x, abs=1.0)
        assert rd_y - (rd_disp.height - oe_h) / 2 == pytest.approx(oe_y, abs=1.0)

    @pytest.mark.parametrize(("smiles", "scale"), _MINIMUM_PLACEMENT)
    def test_minimum_canvas_placement_matches_openeye(self, smiles, scale):
        """Where OpenEye's minimum canvas sets a side, RDKit's atoms sit within 1 px of OpenEye's."""
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", structure_scale=scale)
        oe_disp = make_depiction(oemol, ctx=ctx).display
        rd_disp = make_depiction(rdmol, ctx=ctx).display
        (oe_x, oe_y), (rd_x, rd_y) = _oe_atom_centroid(oe_disp), _rd_atom_centroid(rd_disp)
        oe_w, oe_h = oe_engine.display_size(oe_disp)
        assert rd_x - (rd_disp.width - oe_w) / 2 == pytest.approx(oe_x, abs=1.0)
        assert rd_y - (rd_disp.height - oe_h) / 2 == pytest.approx(oe_y, abs=1.0)

    # Pinned as measured; the large offsets are the entry's known gap, so a fix fails the test and the pin moves.
    @pytest.mark.parametrize(("smiles", "dx", "dy"), [
        ("C", -3.39, 0.16), ("[He]", -0.12, 0.46), ("[Na+]", -0.48, -0.39), ("CO", -8.55, -0.27),
        ("CC", 0.0, -0.30), ("O", 13.94, -0.98), ("[Ni]", 0.45, 0.0), ("N.N.Cl[Pt]Cl", 4.13, 0.41),
        (_NICKEL_CARBONYL, 11.49, 0.12),
    ])
    def test_autoscale_placement_is_pinned(self, smiles, dx, dy):
        assert _placement_offset(smiles, auto_scale=True) == pytest.approx((dx, dy), abs=1.0)

    @pytest.mark.parametrize(("smiles", "dx", "dy"), [
        (_CHOLESTEROL, 0.98, -2.83), (_MORPHINE, -2.14, 3.52), (_TESTOSTERONE, 1.90, -4.14), ("[Na+]", -5.07, 0.37),
    ])
    def test_fixed_scale_placement_at_1_5_is_pinned(self, smiles, dx, dy):
        assert _placement_offset(smiles, structure_scale=1.5) == pytest.approx((dx, dy), abs=1.0)


class TestDrawCost:
    """The expensive RDKit drawer calls are not repeated for an unchanged display."""

    @staticmethod
    def _count_svg_drawers(monkeypatch):
        from rdkit.Chem.Draw import rdMolDraw2D

        made = []
        real = rdMolDraw2D.MolDraw2DSVG
        monkeypatch.setattr(rdMolDraw2D, "MolDraw2DSVG", lambda *a, **k: made.append(1) or real(*a, **k))
        return made

    def test_display_scale_of_a_non_fitting_display_draws_once(self, monkeypatch):
        disp, _ = _display(_mol("c1ccccc1O"))
        small = disp.copy()
        small.width, small.height = disp.width / 2, disp.height / 2     # the ink no longer fits
        made = self._count_svg_drawers(monkeypatch)
        first = ENGINE.display_scale(small)
        assert ENGINE.display_scale(small) == first
        assert len(made) == 1                                           # was 2
        small.width = disp.width / 3
        ENGINE.display_scale(small)
        assert len(made) == 2                                           # a changed display is redrawn

    def test_in_place_option_and_highlight_changes_invalidate_the_cache(self, monkeypatch):
        # A callback that mutates draw_options or a highlight dict in place between two
        # calls must get a fresh drawing, not the cached one.
        disp, _ = _display(_mol("c1ccccc1O"))
        small = disp.copy()
        small.width, small.height = disp.width / 2, disp.height / 2
        made = self._count_svg_drawers(monkeypatch)
        ENGINE.display_scale(small)
        drawn = len(made)
        small.draw_options["bondLineWidth"] = 4.0
        ENGINE.display_scale(small)
        assert len(made) > drawn
        drawn = len(made)
        small.highlight_atoms[0] = Color(255, 0, 0)
        ENGINE.display_scale(small)
        assert len(made) > drawn
        drawn = len(made)
        ENGINE.display_scale(small)
        assert len(made) == drawn                                       # unchanged again: cached

    def test_repeat_render_reuses_the_placement_shift(self, monkeypatch):
        disp, _ = _display(_mol("CCO"), auto_scale=True)
        assert "placement" in disp.draw_options
        made = self._count_svg_drawers(monkeypatch)
        disp.render("svg")
        disp.render("svg")
        assert len(made) == 3                                           # was 4: 2 on the first render, 1 on the repeat


class TestCarbonLabels:
    """OpenEye labels both carbons of a two-carbon molecule; RDKit does the same (Task 57)."""

    @pytest.mark.parametrize(("smiles", "expected"), [
        ("CC", {0: "C", 1: "C"}), ("C=C", {0: "C", 1: "C"}), ("C#C", {0: "C", 1: "C"}),
        ("[CH2]C", {1: "C"}), ("[13CH3]C", {1: "C"}), ("C", {}), ("CO", {}), ("CCC", {}),
        ("CC.CC", {}), ("CC.O", {}), ("C.C", {}),
    ])
    def test_labels(self, smiles, expected):
        """Only a molecule that is two bonded carbons gets labels, and only on carbons RDKit leaves bare."""
        from cnotebook.engines.rdkit.style import carbon_labels

        assert carbon_labels(Chem.MolFromSmiles(smiles)) == expected

    def test_ethane_svg_draws_both_labels(self):
        """Both carbons get a label glyph, and the bond still joins them."""
        disp, ctx = _display(_mol("CC", title=""), image_format="svg")
        svg = ENGINE.render_display(disp, ctx).data.decode()
        assert sorted(set(re.findall(r"<path class='(atom-\d+)' d=", svg))) == ["atom-0", "atom-1"]
        assert "class='bond-0 atom-0 atom-1'" in svg

    @pytest.mark.parametrize("smiles", ["C", "CC", "C=C", "C#C", "CO", "CN", "CCC", "CC(C)C", "CC.CC",
                                        "[CH2]C", "C=C=C"])
    def test_labelled_carbons_match_openeye(self, smiles):
        """The number of carbon labels RDKit draws equals OpenEye's on the same coordinates."""
        from tests.parity import shared_pair

        _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", title=False)
        oe_svg = render_molecule(oemol, format="svg", ctx=ctx).decode()
        rd_svg = render_molecule(rdmol, format="svg", ctx=ctx).decode()
        oe_carbons = sum(1 for text in re.findall(r"<text[^>]*>([^<]*)</text>", oe_svg) if text.strip() == "C")
        labelled = {int(i) for i in re.findall(r"<path class='atom-(\d+)' d=", rd_svg)}
        rd_carbons = sum(1 for i in labelled if rdmol.GetAtomWithIdx(i).GetAtomicNum() == 6)
        assert rd_carbons == oe_carbons


_LIMITS = {
    "max-width-40": {"max_width": 40}, "max-width-50": {"max_width": 50},
    "max-width-55": {"max_width": 55}, "max-width-57": {"max_width": 57},
    "max-height-40": {"max_height": 40}, "max-height-50": {"max_height": 50},
    "max-height-60": {"max_height": 60},
    "min-width-40": {"min_width": 40}, "min-width-56": {"min_width": 56}, "min-width-60": {"min_width": 60},
    "min-height-40": {"min_height": 40}, "min-height-63": {"min_height": 63}, "min-height-70": {"min_height": 70},
}
# {(smiles, limit): (OpenEye size, RDKit size, cause)} for cases outside the 5% tolerance.
_LIMITS_DOCUMENTED = {
    ("C", "min-height-70"): ((51, 70), (54, 70), _LONE_LABEL_FIT),
}


class TestSizeLimitsAroundTheFloor:
    """Under auto_scale, min/max sizes see the canvas with OpenEye's minimum applied (Task 57).

    4.x ``create_molecule_display`` compares the limits with the display OpenEye built,
    minimum canvas included, and rebuilds it with the limited side set.
    """

    @pytest.mark.parametrize("limit", list(_LIMITS))
    @pytest.mark.parametrize("smiles", ["C", "CO", "[He]", "C=CC", "c1ccccc1"])
    def test_matches_openeye(self, smiles, limit):
        """Limits below, at and around the 50/56 px floors give OpenEye's canvas within 5%."""
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(auto_scale=True, **{"min_width": None, "min_height": None, **_LIMITS[limit]})
        oe_w, oe_h = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        rd_w, rd_h = ENGINE.display_size(make_depiction(rdmol, ctx=ctx).display)
        documented = _LIMITS_DOCUMENTED.get((smiles, limit))
        if documented is not None:
            oe_size, rd_size, _cause = documented
            assert (oe_w, oe_h) == pytest.approx(oe_size, abs=1)
            assert (rd_w, rd_h) == pytest.approx(rd_size, abs=1)
            return
        assert rd_w == pytest.approx(oe_w, rel=0.05)
        assert rd_h == pytest.approx(oe_h, rel=0.05)

    @pytest.mark.parametrize("max_width", [40, 45, 50, 55])
    def test_max_width_below_the_floor_is_honoured(self, max_width):
        """Methane's 56 px floor does not override a smaller max_width."""
        disp, _ = _display(_mol("C", title=""), auto_scale=True, min_width=None, min_height=None,
                           max_width=max_width)
        assert disp.width == max_width

    @pytest.mark.parametrize("max_height", [40, 45, 50, 55])
    def test_max_height_below_the_floor_is_honoured(self, max_height):
        """Methane's 56 px floor does not override a smaller max_height."""
        disp, _ = _display(_mol("C", title=""), auto_scale=True, min_width=None, min_height=None,
                           max_height=max_height)
        assert disp.height == max_height

    def test_min_below_the_floor_keeps_the_floor(self):
        """A min_width below the floor changes nothing: the floored canvas already meets it.

        The height includes the title band, which OpenEye keeps for an untitled molecule (56 x 63).
        """
        disp, _ = _display(_mol("C", title=""), auto_scale=True, min_width=40, min_height=None)
        assert (disp.width, disp.height) == (56, 63)
        disp, _ = _display(_mol("C", title=""), auto_scale=True, min_width=None, min_height=40)
        assert (disp.width, disp.height) == (56, 63)


def _png_chunks(data):
    """(type, body) for every chunk, checking each CRC."""
    import struct
    import zlib

    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    chunks, pos = [], 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])
        assert crc == zlib.crc32(kind + body), f"bad CRC on {kind!r}"
        chunks.append((kind.decode("ascii"), body))
        pos += 12 + length
    return chunks


def _exif_density(body):
    """(XResolution, YResolution, ResolutionUnit, PixelXDimension, PixelYDimension) from an eXIf body."""
    import struct

    order = ">" if body[:2] == b"MM" else "<"

    def entries(offset):
        (count,) = struct.unpack(order + "H", body[offset:offset + 2])
        for i in range(count):
            tag, kind, _n, value = struct.unpack(order + "HHII", body[offset + 2 + 12 * i:offset + 14 + 12 * i])
            if kind == 3:  # SHORT, left-justified in the value field
                value = struct.unpack(order + "H", body[offset + 10 + 12 * i:offset + 12 + 12 * i])[0]
            yield tag, kind, value

    def rational(offset):
        num, den = struct.unpack(order + "II", body[offset:offset + 8])
        return num / den

    found = {}
    for tag, kind, value in entries(struct.unpack(order + "I", body[4:8])[0]):
        if tag == 0x8769:
            found.update({t: v for t, _k, v in entries(value)})
        else:
            found[tag] = rational(value) if kind == 5 else value
    return found[0x011A], found[0x011B], found[0x0128], found[0xA002], found[0xA003]


class TestPngDensity:
    """RDKit PNGs carry the density metadata OpenEye writes (Task 57)."""

    @pytest.mark.parametrize("dpr", [1.0, 2.0])
    def test_density_is_144_dpi_before_the_image_data(self, dpr):
        """pHYs and eXIf say 144 dpi, the density OpenEye writes on macOS, ahead of IDAT."""
        rd_data = render_molecule(_mol("c1ccccc1O"), format="png", ctx=CNotebookContext(device_pixel_ratio=dpr))
        rd_chunks = _png_chunks(rd_data)
        rd_types = [kind for kind, _body in rd_chunks]
        # 144 dpi is 5669 pixels per metre, unit 1 (metre).
        assert dict(rd_chunks)["pHYs"] == struct.pack(">IIB", 5669, 5669, 1)
        assert rd_types.index("pHYs") < rd_types.index("IDAT")
        assert rd_types.index("eXIf") < rd_types.index("IDAT")
        rd_x, rd_y, rd_unit, rd_w, rd_h = _exif_density(dict(rd_chunks)["eXIf"])
        assert (rd_x, rd_y, rd_unit) == (144, 144, 2)  # ResolutionUnit 2 is inches
        assert (rd_w, rd_h) == Image.open(io.BytesIO(rd_data)).size

    @pytest.mark.parametrize("dpr", [1.0, 2.0])
    def test_density_matches_openeye(self, dpr):
        """pHYs and the eXIf resolution equal OpenEye's at the same device pixel ratio.

        OpenEye's Linux build writes no density of its own; the engine stamps the macOS
        values on, so both engines agree on every platform.
        """
        from cnotebook.core.render import render_molecule
        from tests.parity import shared_pair

        _openeye_engine()
        oemol, rdmol = shared_pair("c1ccccc1O")
        ctx = CNotebookContext(device_pixel_ratio=dpr)
        oe_chunks = dict(_png_chunks(render_molecule(oemol, format="png", ctx=ctx)))
        rd_chunks = dict(_png_chunks(render_molecule(rdmol, format="png", ctx=ctx)))
        assert rd_chunks["pHYs"] == oe_chunks["pHYs"]
        assert _exif_density(rd_chunks["eXIf"])[:3] == _exif_density(oe_chunks["eXIf"])[:3]

    def test_canvas_png_carries_density(self):
        """Composed PNGs (placeholders, grids) carry the same chunk as single displays."""
        disp, _ = _display()
        canvas = RDKitCanvas(120, 80, "png", scale=2.0)
        canvas.draw_display(disp, 0, 0, disp.width, disp.height)
        chunks = dict(_png_chunks(canvas.finish().data))
        single = dict(_png_chunks(disp.render("png", 2.0)))
        assert chunks["pHYs"] == single["pHYs"]
        assert _exif_density(chunks["eXIf"])[3:] == (240, 160)

    def test_image_is_unchanged(self):
        """Only metadata is added: the pixels decode as before, and readers see 144 dpi."""
        from cnotebook.engines.rdkit.display import add_png_density

        raw = io.BytesIO()
        Image.new("RGBA", (30, 20), (10, 20, 30, 255)).save(raw, format="PNG")
        data = add_png_density(raw.getvalue())
        assert Image.open(io.BytesIO(data)).tobytes() == Image.open(io.BytesIO(raw.getvalue())).tobytes()
        assert add_png_density(data) == data
        disp, _ = _display()
        image = Image.open(io.BytesIO(disp.render("png", 2.0)))
        assert image.size == (round(disp.width * 2), round(disp.height * 2))
        assert image.info.get("dpi") == pytest.approx((144, 144), abs=0.1)


def _chain(lengths):
    """A zigzag carbon chain whose consecutive bonds have the given coordinate lengths."""
    import math

    from rdkit.Geometry import Point3D

    mol = Chem.RWMol(Chem.MolFromSmiles("C" * (len(lengths) + 1)))
    conf = Chem.Conformer(mol.GetNumAtoms())
    conf.Set3D(False)
    x = y = 0.0
    conf.SetAtomPosition(0, Point3D(x, y, 0.0))
    for i, length in enumerate(lengths):
        angle = math.radians(30 if i % 2 == 0 else -30)
        x, y = x + length * math.cos(angle), y + length * math.sin(angle)
        conf.SetAtomPosition(i + 1, Point3D(x, y, 0.0))
    mol.AddConformer(conf)
    return mol.GetMol()


class TestCoordinateUnit:
    """Coordinates are scaled as OpenEye scales them (Task 57, quinine).

    OpenEye draws one coordinate unit as one bond length unless the mean bond length is
    outside 0.9 to 1.1 units; then the mean bond is drawn at the bond length.
    """

    def test_mean_outside_the_window_is_drawn_at_the_bond_length(self):
        """Median 1.0, mean 1.2: one unit is bond_px / 1.2 (RDKit used the median before)."""
        disp, _ = _display(_chain([1.0, 1.0, 1.0, 1.8]))
        assert disp.draw_options["fixedBondLength"] == pytest.approx(disp.bond_px / 1.2)

    def test_mean_inside_the_window_keeps_one_unit_per_bond_length(self):
        """Uniform 1.08-unit bonds stay 1.08 bond lengths long, as on OpenEye."""
        disp, ctx = _display(_chain([1.08] * 4), image_format="svg")
        assert disp.draw_options["fixedBondLength"] == pytest.approx(disp.bond_px)
        svg = ENGINE.render_display(disp, ctx).data.decode()
        match = re.search(r"<path class='bond-1 atom-1 atom-2' d='M ([\d.]+),([\d.]+) L ([\d.]+),([\d.]+)'", svg)
        assert match
        x1, y1, x2, y2 = map(float, match.groups())
        assert ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 == pytest.approx(1.08 * disp.bond_px, rel=0.01)

    def test_rdkit_coordinates_are_unchanged(self):
        """RDKit's own 1.5-unit layout is outside the window, so its bonds are still bond_px long."""
        from rdkit.Chem import rdDepictor

        mol = Chem.MolFromSmiles("CCCC")
        rdDepictor.Compute2DCoords(mol)
        disp, _ = _display(mol)
        assert disp.draw_options["fixedBondLength"] == pytest.approx(disp.bond_px / 1.5, rel=0.01)

    def test_quinine_matches_openeye(self):
        """Quinine's bridged layout has a mean bond of 1.106 units; both engines draw the same canvas."""
        from tests.parity import shared_pair

        oe_engine = _openeye_engine()
        smiles = "COc1ccc2nccc([C@@H](O)[C@@H]3C[C@@H]4CCN3C[C@@H]4C=C)c2c1"
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext()
        oe_w, oe_h = oe_engine.display_size(make_depiction(oemol, ctx=ctx).display)
        rd_w, rd_h = ENGINE.display_size(make_depiction(rdmol, ctx=ctx).display)
        assert rd_w == pytest.approx(oe_w, rel=0.05)
        assert rd_h == pytest.approx(oe_h, rel=0.05)


class TestLegacyOpenEyeNamesOnRDKit:
    """Entries 100 and 101."""

    @pytest.mark.parametrize("name", ["oemol_to_html", "oemol_to_image", "oemol_to_disp"])
    def test_wrapper_names_the_replacements(self, name):
        from cnotebook.core import render
        with pytest.raises(TypeError, match=r"molecule_to_html.*render_molecule"):
            getattr(render, name)(Chem.MolFromSmiles("CCO"), ctx=CNotebookContext())

    def test_design_unit_image_checks_the_kind_first(self):
        from cnotebook.core.render import design_unit_image
        with pytest.raises(TypeError, match="expected a design unit, got Mol"):
            design_unit_image(Chem.MolFromSmiles("CCO"), ctx=CNotebookContext())

    def test_placeholder_html_size_rule(self):
        from cnotebook.core.render import molecule_placeholder_html
        ctx = CNotebookContext()
        assert "height:auto" in molecule_placeholder_html(ENGINE, Chem.Mol(), ctx)
        assert "height:200px" in molecule_placeholder_html(ENGINE, Chem.Mol(), ctx, explicit_size=True)


def _rotate_quarter_turn(mol):
    from rdkit.Geometry import Point3D
    conf = mol.GetConformer()
    for i in range(mol.GetNumAtoms()):
        p = conf.GetAtomPosition(i)
        conf.SetAtomPosition(i, Point3D(-p.y, p.x, 0.0))


def _nan_ethane():
    from rdkit.Chem import rdDepictor
    from rdkit.Geometry import Point3D
    mol = Chem.MolFromSmiles("CC")
    rdDepictor.Compute2DCoords(mol)
    mol.GetConformer().SetAtomPosition(1, Point3D(float("nan"), 0.0, 0.0))
    return mol


class TestStageTwoE:
    """RDKit engine backlog entries 34, 35, 36, 42, 53, 69, 73, 84 and 103."""

    @pytest.mark.parametrize(("smiles", "width", "height"), [("CCO", 200, 200), ("CCN", 150, 100)])
    def test_both_sides_set_fills_the_binding_side(self, smiles, width, height):
        """Entry 34: the secant fit leaves under 0.5 px on the side that limits the structure."""
        from cnotebook.engines.rdkit import render as rd_render
        ctx = CNotebookContext(auto_scale=True)
        style = ctx.resolved_style
        mol = ENGINE.prepare_2d(Chem.MolFromSmiles(smiles), PrepareOptions())
        _w, _h, bond, extent, _sq = rd_render._layout(mol, style, ctx, bond_px=None, width=width, height=height,
                                                      has_title=False, margin=None)
        usable = 1 - 2 * rd_render.margin_fraction(style, None)
        fit_w, fit_h = extent(bond).fit
        slack = min(width * usable - fit_w, height * usable - fit_h)
        assert 0 <= slack < 0.5

    def test_text_layer_is_bytes_for_both_formats(self):
        """Entry 35."""
        for fmt in ("png", "svg"):
            canvas = RDKitCanvas(100, 50, fmt)
            canvas.draw_text(50, 25, "hi", size=12, color=Color(0, 0, 0))
            layer = canvas._text_layer(fmt, False)
            assert isinstance(layer, bytes)
            assert canvas._text_layer(fmt, True) is None

    def test_canvas_extra_px_is_read_once(self):
        """Entry 36."""
        from cnotebook.engines.rdkit.style import canvas_extra_px, draw_options_for
        ctx = CNotebookContext()
        style = ctx.resolved_style.derive("extra", engine_overrides={"rdkit": {"canvas_extra_px": 3}})
        assert canvas_extra_px(style) == 3.0
        assert canvas_extra_px(ctx.resolved_style) == 0.0
        assert "canvasExtraPx" not in draw_options_for(style, ctx, Chem.MolFromSmiles("CC"), bond_px=30.0)

    def test_relayout_keeps_what_a_callback_set(self):
        """Entry 53: width and a layout option edited after make_display survive a relayout."""
        disp, _ctx = _display(_mol("CCCCCCCCCC", title=""), width=300, height=100, auto_scale=True)
        disp.width = 123
        disp.draw_options["fixedFontSize"] = 30
        _rotate_quarter_turn(disp.mol)
        ENGINE.relayout_display(disp)
        assert disp.width == 123
        assert disp.draw_options["fixedFontSize"] == 30
        assert disp.height == 100

    def test_relayout_ignores_later_context_changes(self):
        """Entry 53: the layout closure holds a snapshot of the context."""
        disp, ctx = _display(_mol("CCCCCCCCCC", title=""), width=300, height=100)
        ctx.width = 400
        ENGINE.relayout_display(disp)
        assert disp.width == 300

    def test_relayout_with_scaled_stroke_keeps_the_measurement(self):
        """Entry 69: the stroke follows the new bond length, so measuredKey still matches."""
        from cnotebook.engines.rdkit.display import measured_key
        disp, _ctx = _display(_mol("CCCCCCCCCC", title=""), auto_scale=True, bond_width_scaling=True,
                              width=300, height=100)
        _rotate_quarter_turn(disp.mol)
        ENGINE.relayout_display(disp)
        assert disp.draw_options["measuredKey"] == measured_key(disp.mol, disp.draw_options, disp.font_file)

    @pytest.mark.parametrize("smarts", ["[#6]~[#7]", "[#6]@[#7]"])
    def test_query_display_logs_nothing(self, smarts, capfd):
        """Entry 103."""
        make_depiction(Chem.MolFromSmarts(smarts), ctx=CNotebookContext()).render()
        assert "unrecognized bond type" not in capfd.readouterr().err

    def test_hydrogen_atom_logs_nothing(self, capfd):
        """Entry 42."""
        mol = Chem.MolFromSmiles("[H]")
        capfd.readouterr()  # RDKit's SMILES parser logs the same warning itself, which is not ours
        ENGINE.prepare_2d(mol, PrepareOptions())
        assert "not removing hydrogen" not in capfd.readouterr().err

    def test_fixed_scale_with_both_sides_rejects_non_finite_coordinates(self):
        """Entry 73: the fixed-scale path with both sides set checks the coordinates like every other path.

        ``render_molecule`` cannot reach this: ``prepare_2d`` replaces non-finite
        coordinates, so the display is built from the unprepared molecule directly.
        """
        from types import SimpleNamespace

        from cnotebook.core.context import create_local_context
        from cnotebook.engines.rdkit.render import layout
        ctx = CNotebookContext()
        with pytest.raises(ValueError, match="non-finite coordinates; prepare it with prepare_2d"):
            layout(_nan_ethane(), ctx.resolved_style, ctx, bond_px=22.5, width=200, height=200, has_title=False)
        local = create_local_context(image_format="svg", width=200, height=200, auto_scale=False)
        with pytest.raises(ValueError, match="non-finite coordinates; prepare it with prepare_2d"):
            ENGINE.make_display(SimpleNamespace(mol=_nan_ethane()), local, None)

    def test_drawn_private_atom_props_are_all_listed(self):
        """Entry 84: every private atom property the installed RDKit's drawing code names and reads is in the list."""
        import glob
        import os

        import rdkit
        from rdkit.Chem.Draw import rdMolDraw2D

        from cnotebook.engines.rdkit.display import _DRAWN_PRIVATE_ATOM_PROPS

        site = os.path.dirname(os.path.dirname(rdkit.__file__))
        libs = (glob.glob(os.path.join(site, "rdkit", ".dylibs", "libRDKitMolDraw2D*"))
                + glob.glob(os.path.join(site, "rdkit.libs", "libRDKitMolDraw2D*")))
        if not libs:
            pytest.skip("this RDKit build has no separate drawing library to read property names from")
        names = set()
        private_name = re.compile(rb"(?<![\w])_[A-Za-z][A-Za-z0-9]{3,40}(?=\x00)")
        for path in libs:
            with open(path, "rb") as handle:
                names |= {m.decode() for m in private_name.findall(handle.read())}
        # RDKit 2025.09 reads these through RDKit::common_properties strings defined in another
        # library, so its drawing library holds only their mangled symbol names, never the text.
        if not {"_displayLabel", "_displayLabelW"} <= names:
            pytest.skip("this RDKit build's drawing library names atom properties only through symbols "
                        "imported from another library, so there are no property names to read")

        def svg(mol):
            drawer = rdMolDraw2D.MolDraw2DSVG(200, 200)
            drawer.DrawMolecule(mol)
            drawer.FinishDrawing()
            return drawer.GetDrawingText()

        base = Chem.MolFromSmiles("CCO")
        plain = svg(base)
        read = set()
        for name in sorted(names):
            mol = Chem.Mol(base)
            mol.GetAtomWithIdx(0).SetProp(name, "ZZ")
            try:
                if svg(mol) != plain:
                    read.add(name)
            except Exception:  # noqa: BLE001, S112 - a name that makes the drawing fail is not a label property
                continue
        assert {"_displayLabel", "_displayLabelW"} <= read  # the probe still finds what it is meant to find
        missing = sorted(read - set(_DRAWN_PRIVATE_ATOM_PROPS))
        assert read <= set(_DRAWN_PRIVATE_ATOM_PROPS), f"add to _DRAWN_PRIVATE_ATOM_PROPS: {missing}"
