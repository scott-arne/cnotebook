"""RDKit display rules: highlight styles, overlays, bond colours and callbacks."""

import warnings

import pytest

Chem = pytest.importorskip("rdkit.Chem")
from rdkit.Chem.Draw import rdMolDraw2D

from cnotebook.core import errors
from cnotebook.core.context import create_local_context
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import make_depiction
from cnotebook.core.types import (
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
            HIGHLIGHT_DEFAULTS["color_bond_width_multiplier"])

    def test_default_resolves_to_the_style_preset(self):
        """DEFAULT takes the openeye preset's highlight_style, which is color."""
        disp = _depiction(Highlight((METHYL_BOND,), RED, HighlightStyle.DEFAULT)).display
        assert disp.draw_options["continuousHighlight"] is False

    def test_match_without_bonds_highlights_bonds_between_its_atoms(self):
        """An atoms-only match still highlights the bonds inside it."""
        disp = _depiction(Highlight((Match((0, 1)),), RED, HighlightStyle.STICK)).display
        assert disp.highlight_bonds == {_bond_idx(disp, 0, 1): RED}


class TestStyleSettings:
    """The display's style supplies DEFAULT and the geometry overrides."""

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
        assert opts.highlightBondWidthMultiplier == int(HIGHLIGHT_DEFAULTS["color_bond_width_multiplier"])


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
    def test_each_style_renders_png(self, style):
        """PNG output for every style that needs no fallback."""
        image = _depiction(Highlight((RING,), RED, style)).render()
        assert image.data.startswith(b"\x89PNG")

    def test_stick_svg_contains_the_highlight_colour(self):
        """The SVG carries the highlight colour."""
        image = _depiction(Highlight((RING,), RED, HighlightStyle.STICK), image_format="svg").render()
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
