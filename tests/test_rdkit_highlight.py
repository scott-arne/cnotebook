"""RDKit display rules: highlight styles, overlays, bond colours and callbacks."""

import io
import math
import re
import warnings

import pytest

Chem = pytest.importorskip("rdkit.Chem")
from PIL import Image
from rdkit.Chem.Draw import rdMolDraw2D

from cnotebook.core import errors
from cnotebook.core.context import create_local_context
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import make_depiction
from cnotebook.core.types import (
    LIGHT_BLUE,
    BondColors,
    Color,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    Match,
    NativeCallback,
    Palette,
)
from cnotebook.engines.rdkit.highlight import HIGHLIGHT_DEFAULTS
from cnotebook.engines.rdkit.style import apply_draw_options
from cnotebook.styles import OPENEYE

RED = Color(255, 0, 0)
BLUE = Color(0, 0, 255)
GREEN = Color(0, 128, 0)

# Toluene: atom 0 is the methyl carbon, atoms 1-6 the ring; bond 0 joins atoms 0 and 1.
TOLUENE = "Cc1ccccc1"
METHYL_BOND = Match((0, 1), ((0, 1),))
RING = Match((1, 2, 3, 4, 5, 6), ((1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 6)))


@pytest.fixture
def fresh_warnings(monkeypatch):
    """Forget which once-per-session warnings have fired, so each test sees its own."""
    monkeypatch.setattr(errors, "_WARNED_KEYS", set())


def _depiction(*rules, image_format="png"):
    ctx = create_local_context(image_format=image_format)
    return make_depiction(Chem.MolFromSmiles(TOLUENE), ctx=ctx, rules=rules)


def _bond_idx(display, a, b):
    return display.mol.GetBondBetweenAtoms(a, b).GetIdx()


class TestSingleColourStyles:
    """Stick, ball-and-stick and color highlights fill the single-colour fields."""

    def test_stick_highlights_atoms_and_bonds(self):
        """Stick colours the matched atoms and bonds with a continuous halo."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.STICK)).display
        assert disp.highlight_atoms == {0: RED, 1: RED}
        assert disp.highlight_bonds == {_bond_idx(disp, 0, 1): RED}
        assert disp.draw_options["continuousHighlight"] is True
        assert disp.atom_radii[0] == HIGHLIGHT_DEFAULTS["stick_atom_radius"]

    def test_ball_and_stick_sets_atom_discs(self):
        """Ball-and-stick gives each matched atom the ball radius."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.BALL_AND_STICK)).display
        assert disp.atom_radii == {0: HIGHLIGHT_DEFAULTS["highlight_atom_radius"],
                                   1: HIGHLIGHT_DEFAULTS["highlight_atom_radius"]}
        assert disp.draw_options["fillHighlights"] is True

    def test_color_draws_lines_in_the_highlight_colour(self):
        """Color recolours bonds and labels instead of drawing a halo."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.COLOR)).display
        assert disp.draw_options["continuousHighlight"] is False
        assert disp.draw_options["highlightBondWidthMultiplier"] == int(
            OPENEYE.engine_overrides["rdkit"]["color_bond_width_multiplier"])

    def test_default_resolves_to_the_style_preset(self):
        """DEFAULT takes the openeye preset's highlight_style, which is color."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.DEFAULT)).display
        assert disp.draw_options["continuousHighlight"] is False

    def test_match_without_bonds_highlights_bonds_between_its_atoms(self):
        """An atoms-only match still highlights the bonds inside it."""
        disp = _depiction(Highlight((Match((0, 1)),), RED, HighlightStyle.STICK)).display
        assert disp.highlight_bonds == {_bond_idx(disp, 0, 1): RED}


def _style_display(style):
    ctx = create_local_context(image_format="svg", style=style)
    rule = Highlight((METHYL_BOND,), RED, HighlightStyle.COLOR)
    return make_depiction(Chem.MolFromSmiles(TOLUENE), ctx=ctx, rules=(rule,)).display


class TestStyleSettings:
    """The display's style supplies DEFAULT and the geometry overrides."""

    def test_fractional_color_multiplier_warns_once_and_rounds(self, fresh_warnings):
        style = OPENEYE.derive("frac", engine_overrides={"rdkit": {"color_bond_width_multiplier": 1.5}})
        with pytest.warns(CNotebookWarning, match="color_bond_width_multiplier"):
            disp = _style_display(style)
        assert disp.draw_options["highlightBondWidthMultiplier"] == 2
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            _style_display(style)

    def test_unknown_rdkit_override_key_warns_once(self, fresh_warnings):
        style = OPENEYE.derive("typo", engine_overrides={"rdkit": {"lasso_width_multipler": 3}})
        with pytest.warns(CNotebookWarning, match="lasso_width_multipler"):
            _style_display(style)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            _style_display(style)

    def test_known_override_keys_cover_the_defaults_and_the_preset(self):
        from cnotebook.engines.rdkit.style import RDKIT_OVERRIDE_KEYS

        assert set(HIGHLIGHT_DEFAULTS) <= RDKIT_OVERRIDE_KEYS
        assert set(OPENEYE.engine_overrides["rdkit"]) <= RDKIT_OVERRIDE_KEYS
        assert {"label_font_factor", "title_baseline_shift", "canvas_extra_px",
                "multiple_bond_offset_factor"} <= RDKIT_OVERRIDE_KEYS

    def test_fractional_bond_width_multipliers_warn_and_round(self, fresh_warnings):
        from cnotebook.engines.rdkit.highlight import _whole_multiplier

        with pytest.warns(CNotebookWarning, match="bond_width_multipliers"):
            assert _whole_multiplier("bond_width_multipliers", 1.5) == 2
        assert _whole_multiplier("bond_width_multipliers", 3.0) == 3  # whole values stay silent

    def test_unregistered_style_object_supplies_default_and_overrides(self):
        """A Style passed as an object needs no registration; its highlight settings apply."""
        style = OPENEYE.derive(
            "unregistered-highlight-style",
            highlight_style=HighlightStyle.STICK,
            engine_overrides={"rdkit": {**OPENEYE.engine_overrides.get("rdkit", {}), "stick_atom_radius": 0.2}},
        )
        ctx = create_local_context(image_format="svg", style=style)
        rule = Highlight((METHYL_BOND,), RED, HighlightStyle.DEFAULT)
        disp = make_depiction(Chem.MolFromSmiles(TOLUENE), ctx=ctx, rules=(rule,)).display
        assert disp.draw_options["continuousHighlight"] is True
        assert disp.atom_radii[0] == 0.2

    def test_highlight_options_reach_rdkit(self):
        """apply_draw_options writes the rule's highlight options into MolDrawOptions."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.COLOR)).display
        opts = rdMolDraw2D.MolDraw2DSVG(100, 100).drawOptions()
        opts.continuousHighlight = opts.fillHighlights = True
        apply_draw_options(opts, disp.draw_options, scale=2.0, font_file=disp.font_file)
        assert opts.continuousHighlight is False
        assert opts.fillHighlights is False
        assert opts.highlightBondWidthMultiplier == int(
            OPENEYE.engine_overrides["rdkit"]["color_bond_width_multiplier"])


class TestMultiColourStyles:
    """Overlay and lasso highlights go through the multi-colour drawing."""

    def test_overlay_cycles_the_palette(self):
        """Each match takes the next palette colour; shared atoms keep both colours."""
        palette = Palette((RED, BLUE))
        disp = _depiction(HighlightOverlay((METHYL_BOND, RING), palette)).display
        atoms, bonds = disp.multi_highlights[0]
        assert atoms[0] == [RED]
        assert atoms[1] == [RED, BLUE]
        assert atoms[2] == [BLUE]
        assert bonds[_bond_idx(disp, 0, 1)] == [RED]
        assert disp.lasso is False

    def test_overlay_style_on_a_highlight_uses_the_rule_colour(self):
        """A Highlight with the overlay style draws its matches in its own colour."""
        disp = _depiction(Highlight((RING,), BLUE, HighlightStyle.OVERLAY_BALL_AND_STICK)).display
        atoms, _ = disp.multi_highlights[0]
        assert atoms[1] == [BLUE]

    def test_lasso_sets_the_lasso_flag(self):
        """Lasso uses RDKit's lasso multi-colour style."""
        disp = _depiction(Highlight((RING,), RED, HighlightStyle.LASSO)).display
        assert disp.lasso is True
        assert disp.multi_highlights


class TestCogwheelFallback:
    """Cogwheel has no RDKit equivalent and falls back with one warning."""

    def test_cogwheel_draws_ball_and_stick_and_warns_once(self, fresh_warnings):
        """The first cogwheel request warns; the second is silent."""
        with pytest.warns(CNotebookWarning, match="cogwheel"):
            disp = _depiction(Highlight((RING,), RED, HighlightStyle.COGWHEEL)).display
        assert disp.atom_radii[1] == HIGHLIGHT_DEFAULTS["highlight_atom_radius"]
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            assert _depiction(Highlight((RING,), RED, HighlightStyle.COGWHEEL)).display is not None


class TestBondColorsAndCallbacks:
    """Fingerprint-overlap colouring and native callbacks."""

    def test_bond_colors_highlight_the_listed_bonds(self):
        """Each (begin, end) pair becomes a coloured bond highlight."""
        disp = _depiction(BondColors({(0, 1): GREEN, (1, 2): RED})).display
        assert disp.highlight_bonds == {_bond_idx(disp, 0, 1): GREEN, _bond_idx(disp, 1, 2): RED}
        assert disp.highlight_atoms == {}

    def test_bond_colors_width_scale_widens_the_halo(self):
        """width_scale multiplies the overlap halo width."""
        disp = _depiction(BondColors({(0, 1): GREEN}, width_scale=2.0)).display
        assert disp.draw_options["highlightBondWidthMultiplier"] == round(
            HIGHLIGHT_DEFAULTS["overlap_bond_width_multiplier"] * 2.0)

    def test_native_callback_runs_for_rdkit_and_any_engine(self):
        """Callbacks restricted to rdkit or to no engine receive the RDKitDisplay."""
        seen = []
        assert _depiction(NativeCallback(seen.append, None), NativeCallback(seen.append, "rdkit")).display is not None
        assert len(seen) == 2
        assert type(seen[0]).__name__ == "RDKitDisplay"

    def test_native_callback_for_openeye_is_skipped(self):
        """A callback restricted to openeye never sees an RDKitDisplay."""
        seen = []
        assert _depiction(NativeCallback(seen.append, "openeye")).display is not None
        assert seen == []


class TestRendering:
    """Every style renders to PNG and SVG."""

    @pytest.mark.parametrize("style", [s for s in HighlightStyle if s is not HighlightStyle.COGWHEEL])
    def test_each_style_draws_its_colour_in_png(self, style):
        image = _depiction(Highlight((RING,), RED, style)).render()
        assert image.data.startswith(b"\x89PNG")
        pixels = Image.open(io.BytesIO(image.data)).convert("RGB")
        red = sum(1 for p in pixels.get_flattened_data() if p[0] > 200 and p[1] < 80 and p[2] < 80)
        assert red > 500                                                   # measured 2079 to 3454

    def test_no_highlight_draws_no_red(self):
        pixels = Image.open(io.BytesIO(_depiction().render().data)).convert("RGB")
        assert not any(p[0] > 200 and p[1] < 80 and p[2] < 80 for p in pixels.get_flattened_data())

    @pytest.mark.parametrize("style", [s for s in HighlightStyle if s is not HighlightStyle.COGWHEEL])
    def test_each_style_carries_its_colour_in_svg(self, style):
        image = _depiction(Highlight((RING,), RED, style), image_format="svg").render()
        assert "#FF0000" in image.data.decode("utf-8").upper()

    def test_lasso_and_single_colour_rules_combine(self):
        """A lasso and a stick rule on one display both reach the drawing."""
        image = _depiction(
            Highlight((RING,), RED, HighlightStyle.LASSO),
            Highlight((METHYL_BOND,), BLUE, HighlightStyle.STICK),
            image_format="svg",
        ).render()
        svg = image.data.decode("utf-8").upper()
        assert "#FF0000" in svg and "#0000FF" in svg


# 2-Methylphenol: atom 0 is the methyl carbon, atoms 1-6 the ring and atom 7 the oxygen.
PHENOL = "Cc1ccccc1O"
ORANGE = Color(255, 128, 0)
PHENOL_METHYL = Match((0, 1), ((0, 1),))
HYDROXY = Match((6, 7), ((6, 7),))
PHENOL_RING = Match((1, 2, 3, 4, 5, 6), ((1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 6)))

_SVG_ELEMENT = re.compile(r"<(?:path|ellipse)\b[^>]*>", re.DOTALL)
_TRANSPARENT = re.compile(r"#[0-9A-F]{6}00\b", re.IGNORECASE)


def _svg(*rules, **options):
    ctx = create_local_context(image_format="svg", **options)
    return make_depiction(Chem.MolFromSmiles(PHENOL), ctx=ctx, rules=rules).render().data.decode()


def _shapes(svg, color):
    """Counts of the SVG elements drawn in *color*, by the kind of shape RDKit uses for each style."""
    paint = color.hex().upper()
    elements = [e for e in _SVG_ELEMENT.findall(svg) if paint in e.upper()]
    paths = [e for e in elements if e.startswith("<path")]
    return {
        "discs": sum(e.startswith("<ellipse") for e in elements),
        "halos": sum(f"FILL:{paint}" in e.upper() for e in paths),
        "lasso_outlines": sum(bool(re.match(r"<path class='atom-\d+' d=", e)) and "fill:none" in e for e in paths),
        "label_glyphs": sum(f"FILL='{paint}'" in e.upper() for e in paths),
    }


def _disc_radius(svg, color, atom):
    found = re.search(rf"<ellipse cx='[\d.]+' cy='[\d.]+' rx='([\d.]+)' ry='[\d.]+' class='atom-{atom}'  "
                      rf"style='fill:{color.hex().upper()}", svg)
    assert found, f"no {color.hex()} disc on atom {atom}"
    return float(found.group(1))


def _halo_width(svg, color):
    """Width of the first filled bond halo in *color*: the shorter of its first two sides."""
    found = re.search(rf"<path class='bond-\d+ atom-\d+ atom-\d+' d='([^']*)' style='fill:{color.hex().upper()}", svg)
    assert found, f"no {color.hex()} halo"
    points = [tuple(map(float, xy)) for xy in re.findall(r"([\d.]+),([\d.]+)", found.group(1))]
    return min(math.dist(points[0], points[1]), math.dist(points[1], points[2]))


def _bond_length(svg):
    """Drawn length of the unhighlighted ring bond between atoms 3 and 4 (its outer line)."""
    lines = re.findall(r"<path class='bond-3 atom-3 atom-4' d='M ([\d.]+),([\d.]+) L ([\d.]+),([\d.]+)' "
                       r"style='fill:none;fill-rule:evenodd;stroke:#000000", svg)
    assert lines, "no ring bond 3-4"
    return max(math.hypot(float(x1) - float(x0), float(y1) - float(y0)) for x0, y0, x1, y1 in lines)


class TestDrawnGeometry:
    """The SVG carries each style's own shapes, alone and when rules of different styles are mixed."""

    @pytest.mark.parametrize(("style", "expected"), [
        (HighlightStyle.COLOR, {"discs": 0, "halos": 0, "lasso_outlines": 0, "label_glyphs": 2}),
        (HighlightStyle.DEFAULT, {"discs": 0, "halos": 0, "lasso_outlines": 0, "label_glyphs": 2}),
        (HighlightStyle.STICK, {"discs": 2, "halos": 1, "lasso_outlines": 0, "label_glyphs": 0}),
        (HighlightStyle.BALL_AND_STICK, {"discs": 2, "halos": 1, "lasso_outlines": 0, "label_glyphs": 0}),
        # Two atoms, each outlined at five radii that merge into the wider lasso band.
        (HighlightStyle.LASSO, {"discs": 0, "halos": 0, "lasso_outlines": 10, "label_glyphs": 0}),
        (HighlightStyle.OVERLAY_BALL_AND_STICK, {"discs": 2, "halos": 1, "lasso_outlines": 0, "label_glyphs": 0}),
    ])
    def test_single_rule_shapes(self, style, expected):
        """Color recolours the hydroxyl's bond and O-H label with no discs; the others draw their shapes."""
        assert _shapes(_svg(Highlight((HYDROXY,), ORANGE, style)), ORANGE) == expected

    def test_color_on_bare_carbons_recolours_only_the_matched_bonds(self):
        """OpenEye leaves the neighbouring bonds of a matched carbon alone; so does RDKit here."""
        svg = _svg(Highlight((PHENOL_METHYL,), ORANGE, HighlightStyle.COLOR))
        recoloured = re.findall(r"<path class='(bond-\d+) atom-\d+ atom-\d+' d='[^']*' style='[^']*stroke:#FF8000", svg)
        assert recoloured and set(recoloured) == {"bond-0"}
        assert _shapes(svg, ORANGE)["discs"] == 0

    @pytest.mark.parametrize("structure_scale", [None, 0.5, 2.0])
    def test_color_lines_are_as_wide_as_openeye_draws_them(self, structure_scale):
        """Color lines are 1.5 bond strokes wide (3 px), at every structure scale.

        OpenEye 2026.1 draws its color highlight with 3 px lines next to 2 px bonds at
        structure scales 0.5, 1 and 2 and at the default.
        """
        options = {} if structure_scale is None else {"structure_scale": structure_scale}
        svg = _svg(Highlight((PHENOL_RING,), ORANGE, HighlightStyle.COLOR), **options)
        widths = {float(w) for w in re.findall(r"stroke:#FF8000;stroke-width:([\d.]+)px", svg)}
        assert widths == {1.5 * OPENEYE.bond_width}

    def test_lasso_outline_is_as_thick_as_openeye_draws_it(self):
        """Along a bond, the lasso outline is a band about 3 px wide, the stroke OpenEye uses at the default size.

        RDKit draws a 1.3 px outline here; the band is that outline drawn at several
        radii. The band is read from the outline's segments beside the hydroxyl bond.
        """
        svg = _svg(Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO))
        segments = re.findall(r"<path class='bond-6 atom-6 atom-7' d='M ([\d.]+),([\d.]+) L ([\d.]+),([\d.]+)' "
                              r"style='[^']*stroke:#FF8000;stroke-width:([\d.]+)px", svg)
        assert segments
        x0, y0, x1, y1 = map(float, segments[0][:4])
        length = math.hypot(x1 - x0, y1 - y0)
        normal = ((y0 - y1) / length, (x1 - x0) / length)
        offsets = [float(x) * normal[0] + float(y) * normal[1] for x, y, *_ in segments]
        middle = (min(offsets) + max(offsets)) / 2
        stroke = max(float(s[4]) for s in segments)
        for side in ([o for o in offsets if o < middle], [o for o in offsets if o > middle]):
            assert max(side) - min(side) + stroke == pytest.approx(3.0, rel=0.15)

    def test_ball_and_stick_discs_are_larger_than_stick_joints(self):
        """Ball-and-stick and stick differ by their disc radius."""
        stick = _disc_radius(_svg(Highlight((HYDROXY,), ORANGE, HighlightStyle.STICK)), ORANGE, 6)
        ball = _disc_radius(_svg(Highlight((HYDROXY,), ORANGE, HighlightStyle.BALL_AND_STICK)), ORANGE, 6)
        assert ball > 1.5 * stick

    @pytest.mark.parametrize(("first", "second"), [
        (HighlightStyle.COLOR, HighlightStyle.STICK),
        (HighlightStyle.STICK, HighlightStyle.COLOR),
        (HighlightStyle.LASSO, HighlightStyle.STICK),
        (HighlightStyle.STICK, HighlightStyle.LASSO),
        (HighlightStyle.LASSO, HighlightStyle.OVERLAY_BALL_AND_STICK),
        (HighlightStyle.OVERLAY_BALL_AND_STICK, HighlightStyle.LASSO),
        (HighlightStyle.COLOR, HighlightStyle.LASSO),
        (HighlightStyle.LASSO, HighlightStyle.COLOR),
        (HighlightStyle.BALL_AND_STICK, HighlightStyle.OVERLAY_BALL_AND_STICK),
        (HighlightStyle.OVERLAY_BALL_AND_STICK, HighlightStyle.COLOR),
    ])
    def test_mixed_rules_keep_their_own_shapes(self, first, second):
        """Each rule draws the shapes it draws alone, whichever order the rules come in."""
        rule_a = Highlight((HYDROXY,), ORANGE, first)
        rule_b = Highlight((PHENOL_METHYL,), BLUE, second)
        mixed = _svg(rule_a, rule_b)
        assert _shapes(mixed, ORANGE) == _shapes(_svg(rule_a), ORANGE)
        assert _shapes(mixed, BLUE) == _shapes(_svg(rule_b), BLUE)

    def test_bond_colors_keep_their_width_next_to_a_stick_rule(self):
        """Bond colours and a stick rule use different halo widths; each keeps its own."""
        stick = Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)
        bonds = BondColors({(6, 7): GREEN}, width_scale=0.5)
        # A large canvas, so that SVG coordinates rounded to 0.1 px barely change the measured widths
        size = {"width": 400, "height": 300}
        mixed = _svg(bonds, stick, **size)
        assert _shapes(mixed, GREEN) == _shapes(_svg(bonds), GREEN)
        assert _shapes(mixed, BLUE) == _shapes(_svg(stick), BLUE)
        for color, solo in ((GREEN, bonds), (BLUE, stick)):
            # Scales differ between drawings, so the halo widths are compared in bond lengths
            alone = _svg(solo, **size)
            assert _halo_width(mixed, color) / _bond_length(mixed) == pytest.approx(
                _halo_width(alone, color) / _bond_length(alone), rel=0.01)
        assert _halo_width(mixed, GREEN) < _halo_width(mixed, BLUE)

    @pytest.mark.parametrize("rules", [
        (Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK),
         Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO),
         Highlight((PHENOL_RING,), GREEN, HighlightStyle.COLOR)),
        # The stick pass, drawn below the color pass, highlights the labelled oxygen.
        (Highlight((HYDROXY,), BLUE, HighlightStyle.STICK),
         Highlight((PHENOL_RING,), GREEN, HighlightStyle.COLOR)),
    ], ids=["stick-lasso-color", "hidden-stick-on-oxygen"])
    def test_mixed_rules_draw_the_structure_once(self, rules):
        """Extra drawing passes leave no hidden copy of the bonds or labels in the SVG."""
        plain = _svg()
        mixed = _svg(*rules)
        assert not _TRANSPARENT.search(mixed)
        for bond in range(8):
            pattern = rf"<path class='bond-{bond} atom-\d+ atom-\d+' d='[^']*' style='fill:none;fill-rule:evenodd;stroke:#(?!FF8000)"
            assert len(re.findall(pattern, mixed)) == len(re.findall(pattern, plain)), bond
        glyphs = r"<path class='atom-7' d='[^']*' fill='"
        assert len(re.findall(glyphs, mixed)) == len(re.findall(glyphs, plain)) == 2

    @pytest.mark.parametrize("stick_first", [True, False])
    def test_mixed_geometry_lines_up_with_the_structure(self, stick_first):
        """A pass drawn below the structure uses the structure's placement."""
        stick = Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)
        lasso = Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO)
        svg = _svg(*((stick, lasso) if stick_first else (lasso, stick)))
        disc = re.search(r"<ellipse cx='([\d.]+)' cy='([\d.]+)' rx='[\d.]+' ry='[\d.]+' class='atom-0'  "
                         r"style='fill:#0000FF", svg)
        bond = re.search(r"<path class='bond-0 atom-0 atom-1' d='M ([\d.]+),([\d.]+) L ([\d.]+),([\d.]+)' "
                         r"style='fill:none;fill-rule:evenodd;stroke:#000000", svg)
        assert disc and bond
        centre = (float(disc.group(1)), float(disc.group(2)))
        ends = [(float(bond.group(1)), float(bond.group(2))), (float(bond.group(3)), float(bond.group(4)))]
        assert min(abs(centre[0] - x) + abs(centre[1] - y) for x, y in ends) < 0.2

    @pytest.mark.parametrize("rules", [
        (Highlight((PHENOL_RING,), ORANGE, HighlightStyle.LASSO), Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)),
        (Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.OVERLAY_BALL_AND_STICK),
         Highlight((PHENOL_RING,), ORANGE, HighlightStyle.LASSO)),
    ], ids=["lasso-stick", "overlay-lasso"])
    def test_mixed_highlights_fit_the_canvas(self, rules):
        """On the default, tightly fitted canvas the highlights of every pass stay inside the image."""
        svg = _svg(*rules)
        width, height = map(float, re.search(r"viewBox='0 0 ([\d.]+) ([\d.]+)'", svg).groups())
        points = []
        for element in _SVG_ELEMENT.findall(svg):
            if "#0000FF" not in element and "#FF8000" not in element:
                continue
            ellipse = re.search(r"cx='([\d.-]+)' cy='([\d.-]+)' rx='([\d.]+)' ry='([\d.]+)'", element)
            if ellipse:
                cx, cy, rx, ry = map(float, ellipse.groups())
                points += [(cx - rx, cy - ry), (cx + rx, cy + ry)]
            else:
                points += [tuple(map(float, xy)) for xy in re.findall(r"(-?[\d.]+),(-?[\d.]+)", element)]
        assert points
        assert all(-0.5 <= x <= width + 0.5 and -0.5 <= y <= height + 0.5 for x, y in points)

    def test_fields_changed_after_the_rules_are_drawn_as_changed(self):
        """A callback that clears the highlight fields of a mixed display clears the drawing too."""
        def clear(display):
            display.highlight_atoms, display.highlight_bonds, display.atom_radii = {}, {}, {}
            display.multi_highlights, display.lasso = [], False

        svg = _svg(
            Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK),
            Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO),
            NativeCallback(clear),
        )
        assert "#0000FF" not in svg.upper() and "#FF8000" not in svg.upper()

    @pytest.mark.parametrize("stick_first", [True, False])
    def test_highlights_cleared_between_rules_stay_cleared(self, stick_first):
        """A later rule of another style does not bring back what a callback before it cleared."""
        def clear(display):
            display.highlight_atoms, display.highlight_bonds, display.atom_radii = {}, {}, {}
            display.multi_highlights, display.lasso = [], False

        stick = Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)
        lasso = Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO)
        first, second = (stick, lasso) if stick_first else (lasso, stick)
        svg = _svg(first, NativeCallback(clear), second)
        assert first.color.hex().upper() not in svg.upper()
        assert _shapes(svg, second.color) == _shapes(_svg(second), second.color)

    @pytest.mark.parametrize("position", [0, 1])
    @pytest.mark.parametrize("stick_first", [True, False])
    def test_highlights_added_before_later_rules_are_drawn(self, stick_first, position):
        """A highlight a callback adds before or between two differently styled rules is drawn with both."""
        def add(display):
            display.highlight_atoms[3] = GREEN

        stick = Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)
        lasso = Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO)
        rules = [stick, lasso] if stick_first else [lasso, stick]
        rules.insert(position, NativeCallback(add))
        svg = _svg(*rules)
        assert re.search(r"<ellipse [^>]*class='atom-3'  style='fill:#008000", svg)
        assert _shapes(svg, BLUE) == _shapes(_svg(stick), BLUE)
        assert _shapes(svg, ORANGE) == _shapes(_svg(lasso), ORANGE)

    def test_callback_that_changes_nothing_keeps_each_rule_style(self):
        """A callback between rules that leaves the highlights alone does not merge the rules' styles."""
        color = Highlight((HYDROXY,), ORANGE, HighlightStyle.COLOR)
        stick = Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK)
        svg = _svg(color, NativeCallback(lambda display: None), stick)
        assert _shapes(svg, ORANGE) == _shapes(_svg(color), ORANGE)
        assert _shapes(svg, BLUE) == _shapes(_svg(stick), BLUE)

    @pytest.mark.parametrize("rules", [
        (Highlight((RING,), LIGHT_BLUE, HighlightStyle.STICK),),
        (Highlight((RING,), LIGHT_BLUE, HighlightStyle.BALL_AND_STICK),),
        (Highlight((RING,), LIGHT_BLUE, HighlightStyle.LASSO),),
        (Highlight((RING,), LIGHT_BLUE, HighlightStyle.COLOR),),
        (HighlightOverlay((RING,), Palette((LIGHT_BLUE,))),),
        (BondColors({pair: LIGHT_BLUE for pair in RING.bonds}),),
        (Highlight((RING,), LIGHT_BLUE, HighlightStyle.STICK), Highlight((RING,), LIGHT_BLUE, HighlightStyle.LASSO)),
    ], ids=["stick", "ball-and-stick", "lasso", "color", "overlay", "bond-colors", "stick-lasso"])
    @pytest.mark.parametrize("device_pixel_ratio", [2.0, 3.0])
    @pytest.mark.parametrize("bond_width_scaling", [False, True], ids=["fixed-stroke", "scaled-stroke"])
    def test_hidpi_png_highlights_scale_with_the_drawing(self, rules, device_pixel_ratio, bond_width_scaling):
        """An oversampled PNG covers the same fraction of the image with highlight colour as at ratio 1.

        The tint is area-weighted, so antialiased edges count by how much colour they
        carry; lasso and overlay, whose widths RDKit never derived from the stroke, stay
        within 3% this way. Ball-and-stick comes out about 6% lower at ratio 3, because RDKit
        outlines each disc with a fixed one-device-pixel stroke. Halos that grew with the square of
        the ratio came out 45% (ball-and-stick) to 116% (bond colours) higher at ratio 2.
        The same holds with bond width scaling on.
        """
        def tint(ratio):
            ctx = create_local_context(image_format="png", device_pixel_ratio=ratio,
                                       bond_width_scaling=bond_width_scaling)
            data = make_depiction(Chem.MolFromSmiles(TOLUENE), ctx=ctx, rules=rules).render().data
            pixels = Image.open(io.BytesIO(data)).convert("RGB").tobytes()
            # Toluene has no coloured labels, so blue over red measures the light-blue tint.
            light_blue_tint = sum(min(1.0, max(0.0, (b - r) / (LIGHT_BLUE.b - LIGHT_BLUE.r)))
                                  for r, b in zip(pixels[0::3], pixels[2::3]))
            return light_blue_tint / (len(pixels) // 3)

        assert tint(device_pixel_ratio) == pytest.approx(tint(1.0), rel=0.07)

    @pytest.mark.parametrize("rules", [
        (Highlight((HYDROXY,), ORANGE, HighlightStyle.STICK),),
        (Highlight((HYDROXY,), ORANGE, HighlightStyle.BALL_AND_STICK),),
        (Highlight((HYDROXY,), ORANGE, HighlightStyle.COLOR),),
        (Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO),),
        (HighlightOverlay((HYDROXY,), Palette((ORANGE,))),),
        (Highlight((HYDROXY,), ORANGE, HighlightStyle.STICK), Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.LASSO)),
    ], ids=["stick", "ball-and-stick", "color", "lasso", "overlay", "stick-lasso"])
    @pytest.mark.parametrize("structure_scale", [0.6, 1.5])
    def test_bond_width_scaling_keeps_each_style_shapes(self, rules, structure_scale):
        """With the stroke scaled (1 px at 0.6, 4 px at 1.5), each style draws the shapes it draws unscaled.

        The SVG keeps no hidden copy of the structure, and halos keep their width in bond
        lengths, as OpenEye's stay within a fifth of their unscaled width.
        """
        size = {"structure_scale": structure_scale, "width": 400, "height": 300}
        scaled, fixed = _svg(*rules, bond_width_scaling=True, **size), _svg(*rules, **size)
        assert not _TRANSPARENT.search(scaled)
        for color in (ORANGE, BLUE):
            assert _shapes(scaled, color) == _shapes(fixed, color)
        if _shapes(fixed, ORANGE)["halos"]:
            assert _halo_width(scaled, ORANGE) / _bond_length(scaled) == pytest.approx(
                _halo_width(fixed, ORANGE) / _bond_length(fixed), rel=0.02)

    @pytest.mark.parametrize(("structure_scale", "stroke"), [(0.6, 1.0), (1.0, 3.0), (1.5, 4.0), (2.0, 6.0)])
    def test_color_lines_follow_the_scaled_stroke(self, structure_scale, stroke):
        """Under bond width scaling, color lines are 1.5 scaled strokes wide.

        OpenEye 2026.1 draws them ``floor(1.5 * stroke)`` wide: 1, 4, 6 and 9 px here.
        """
        svg = _svg(Highlight((PHENOL_RING,), ORANGE, HighlightStyle.COLOR), structure_scale=structure_scale,
                   bond_width_scaling=True)
        widths = {float(w) for w in re.findall(r"stroke:#FF8000;stroke-width:([\d.]+)px", svg)}
        assert widths == {1.5 * stroke}

    @pytest.mark.parametrize("image_format", ["png", "svg"])
    def test_three_style_mixture_renders(self, image_format):
        """A stick, a lasso and a color rule render together in both formats."""
        ctx = create_local_context(image_format=image_format)
        image = make_depiction(Chem.MolFromSmiles(PHENOL), ctx=ctx, rules=(
            Highlight((PHENOL_METHYL,), BLUE, HighlightStyle.STICK),
            Highlight((HYDROXY,), ORANGE, HighlightStyle.LASSO),
            Highlight((PHENOL_RING,), GREEN, HighlightStyle.COLOR),
        )).render()
        assert image.data
