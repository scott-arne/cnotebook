"""Tests for the Style dataclass, the style registry and the openeye preset."""

import dataclasses
import math
import re

import pytest

from cnotebook.core.types import CONTRAST_COLORS, LIGHT_BLUE, LIGHT_COLORS, Color, HighlightStyle
from cnotebook.styles import (
    BUILTIN_STYLES,
    HYDROGEN_FLAGS,
    PLACEHOLDER_KEYS,
    Style,
    coerce_field,
    get_style,
    hydrogen_flags,
    list_styles,
    register_style,
)
from cnotebook.styles.presets import OPENEYE, REFERENCE_BOND_LENGTH


@pytest.fixture
def scratch_styles():
    """Remove any style a test registers, so tests cannot see each other's styles."""
    from cnotebook import styles

    before = dict(styles._REGISTRY)
    yield
    styles._REGISTRY.clear()
    styles._REGISTRY.update(before)


class TestStyleValidation:
    """Construction and derive() reject bad values with messages that name the field."""

    def test_openeye_is_a_style(self):
        """The preset is a Style named openeye."""
        assert isinstance(OPENEYE, Style)
        assert OPENEYE.name == "openeye"

    def test_frozen(self):
        """Fields cannot be reassigned."""
        with pytest.raises(dataclasses.FrozenInstanceError):
            OPENEYE.bond_width = 3.0  # type: ignore[misc]

    def test_mappings_are_read_only(self):
        """Mapping fields are wrapped so callers cannot mutate a registered preset."""
        with pytest.raises(TypeError):
            OPENEYE.atom_colors[6] = Color(1, 2, 3)  # type: ignore[index]
        with pytest.raises(TypeError):
            OPENEYE.placeholder_colors["empty"] = Color(1, 2, 3)  # type: ignore[index]

    def test_derive_changes_fields_and_name(self):
        """derive() returns a renamed copy with only the requested fields changed."""
        thick = OPENEYE.derive("thick", bond_width=3.0)
        assert thick.name == "thick"
        assert thick.bond_width == 3.0
        assert thick.bond_length == OPENEYE.bond_length
        assert OPENEYE.bond_width == 2.0

    def test_derive_parses_colour_strings(self):
        """Colour fields accept anything Color.parse accepts."""
        red_bonds = OPENEYE.derive("red-bonds", bond_color="#FF0000", background=None)
        assert red_bonds.bond_color == Color(255, 0, 0)
        assert red_bonds.background is None

    def test_derive_merges_atom_colors(self):
        """A partial atom_colors mapping overrides only the elements it names."""
        green_oxygen = OPENEYE.derive("green-oxygen", atom_colors={"8": "#00FF00"})
        assert green_oxygen.atom_colors[8] == Color(0, 255, 0)
        assert green_oxygen.atom_colors[7] == OPENEYE.atom_colors[7]

    def test_derive_rejects_unknown_field(self):
        """Unknown field names raise TypeError naming the field."""
        with pytest.raises(TypeError, match="bond_widht"):
            OPENEYE.derive("typo", bond_widht=3.0)

    def test_derive_rejects_name_in_changes(self):
        """The name is derive()'s first argument and cannot appear in **changes."""
        with pytest.raises(TypeError, match="name"):
            OPENEYE.derive("x", name="y")

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("title_location", "left"),
            ("wedge_style", "solid"),
            ("aromatic_style", "dashed"),
            ("hydrogen_style", "implicit_hetero+sometimes"),
            ("bond_length", 0.0),
            ("bond_width", -1.0),
            ("margin", -0.5),
            ("atom_label_gap", -0.1),
            ("title_height", math.inf),
            ("atom_label_font_size", True),
            ("bond_width_scaling", "yes"),
            ("highlight_style", "sparkles"),
        ],
    )
    def test_invalid_values_raise_value_error(self, field, value):
        """Each validated field rejects a bad value with its own name in the message."""
        with pytest.raises(ValueError, match=field):
            OPENEYE.derive("bad", **{field: value})

    def test_placeholder_colors_need_every_key(self):
        """A placeholder_colors mapping missing a key is rejected at construction."""
        kwargs = {f.name: getattr(OPENEYE, f.name) for f in dataclasses.fields(Style)}
        kwargs["name"] = "incomplete"
        kwargs["placeholder_colors"] = {"empty": Color(0, 0, 0)}
        with pytest.raises(ValueError, match="placeholder_colors"):
            Style(**kwargs)


def _kwargs(**changes):
    values = {f.name: getattr(OPENEYE, f.name) for f in dataclasses.fields(Style)}
    return {**values, "name": "direct", **changes}


class TestHashAndValidation:
    """Style hashing, deep freezing of engine_overrides and mapping validation."""

    def test_hash_is_the_name_hash(self):
        assert hash(OPENEYE) == hash("openeye")
        a, b = OPENEYE.derive("same", bond_width=3.0), OPENEYE.derive("same", bond_width=4.0)
        assert hash(a) == hash(b)
        assert a != b
        assert {OPENEYE: 1}[OPENEYE] == 1

    def test_engine_overrides_are_frozen_to_every_level(self):
        source = {"rdkit": {"tags": ["a"], "nested": {"k": 1}}}
        style = OPENEYE.derive("deep", engine_overrides=source)
        source["rdkit"]["tags"].append("b")
        source["rdkit"]["nested"]["k"] = 2
        assert style.engine_overrides["rdkit"]["tags"] == ("a",)
        assert style.engine_overrides["rdkit"]["nested"]["k"] == 1
        with pytest.raises(TypeError):
            style.engine_overrides["rdkit"]["nested"]["k"] = 3

    def test_unknown_placeholder_colors_key_is_rejected(self):
        colors = {**OPENEYE.placeholder_colors, "emtpy": Color(0, 0, 0)}
        with pytest.raises(ValueError, match="placeholder_colors.*emtpy"):
            Style(**_kwargs(placeholder_colors=colors))
        with pytest.raises(ValueError, match="emtpy"):
            OPENEYE.derive("x", placeholder_colors={"emtpy": "#000000"})

    @pytest.mark.parametrize("field", ["placeholder_colors", "atom_colors"])
    def test_mapping_values_must_be_colors(self, field):
        bad = dict(getattr(OPENEYE, field))
        bad[next(iter(bad))] = "#ff0000"
        with pytest.raises(ValueError, match=field):
            Style(**_kwargs(**{field: bad}))

    def test_font_family_stays_open(self):
        assert Style(**_kwargs(font_family="Comic Sans MS")).font_family == "Comic Sans MS"


class TestHelpers:
    """hydrogen_flags() and coerce_field()."""

    def test_hydrogen_flags_combines_names(self):
        """The openeye value is OEHydrogenStyle_Default (65)."""
        assert hydrogen_flags("implicit_hetero+explicit_all") == 65
        assert hydrogen_flags("hidden") == 0
        assert set(HYDROGEN_FLAGS) >= {"hidden", "implicit_hetero", "explicit_all"}

    def test_hydrogen_flags_rejects_unknown(self):
        """An unknown flag name is a ValueError naming hydrogen_style."""
        with pytest.raises(ValueError, match="hydrogen_style"):
            hydrogen_flags("implicit_hetero+bogus")

    def test_coerce_numbers_and_enums(self):
        """TOML integers become floats and strings become enum members."""
        assert coerce_field("bond_length", 40) == 40.0
        assert coerce_field("highlight_style", "stick") is HighlightStyle.STICK
        assert coerce_field("highlight_palette", ["#FF0000", (0, 255, 0)])[1] == Color(0, 255, 0)


class TestRegistry:
    """register_style, get_style and list_styles."""

    def test_openeye_is_registered(self):
        """The preset is registered and listed."""
        assert get_style("openeye") is OPENEYE
        assert "openeye" in list_styles()
        assert BUILTIN_STYLES == frozenset({"openeye", "rdkit", "acs1996"})

    def test_get_style_passes_styles_through(self):
        """A Style instance is returned unchanged."""
        assert get_style(OPENEYE) is OPENEYE

    def test_unknown_name_lists_known_styles(self):
        """An unknown name raises ValueError listing the registered names."""
        with pytest.raises(ValueError, match="openeye"):
            get_style("no-such-style")

    def test_wrong_type_raises_type_error(self):
        """Only a name or a Style is accepted."""
        with pytest.raises(TypeError):
            get_style(42)  # type: ignore[arg-type]

    def test_register_and_replace(self, scratch_styles):
        """A second registration needs replace=True."""
        first = OPENEYE.derive("scratch-a", bond_width=3.0)
        register_style(first)
        assert get_style("scratch-a") is first
        second = OPENEYE.derive("scratch-a", bond_width=4.0)
        with pytest.raises(ValueError, match="scratch-a"):
            register_style(second)
        register_style(second, replace=True)
        assert get_style("scratch-a") is second

    def test_openeye_cannot_be_replaced(self, scratch_styles):
        """The openeye preset is protected even with replace=True."""
        impostor = dataclasses.replace(OPENEYE, bond_width=3.0)
        with pytest.raises(ValueError, match="openeye"):
            register_style(impostor, replace=True)
        assert get_style("openeye") is OPENEYE

    def test_list_styles_is_sorted_tuple(self, scratch_styles):
        """list_styles() returns a sorted tuple."""
        register_style(OPENEYE.derive("aaa-first"))
        names = list_styles()
        assert isinstance(names, tuple)
        assert list(names) == sorted(names)


class TestOpenEyePresetMatchesToolkit:
    """Every OpenEye-derived constant in the openeye preset equals the installed toolkit's value."""

    @pytest.fixture(autouse=True)
    def _toolkit(self):
        self.oechem = pytest.importorskip("openeye.oechem")
        self.oedepict = pytest.importorskip("openeye.oedepict")
        self.opts = self.oedepict.OE2DMolDisplayOptions()

    def _color(self, oe_color):
        return Color(oe_color.GetR(), oe_color.GetG(), oe_color.GetB(), oe_color.GetA())

    def test_atom_colors(self):
        """Elements 1-118 use OEGetDefaultAtomColor; unknown elements use element 0's colour."""
        for z in range(1, 119):
            assert OPENEYE.atom_colors[z] == self._color(self.oedepict.OEGetDefaultAtomColor(z)), z
        assert OPENEYE.default_atom_color == self._color(self.oedepict.OEGetDefaultAtomColor(0))

    def test_bond_pen(self):
        """Bond colour and width come from the default bond pen."""
        pen = self.opts.GetDefaultBondPen()
        assert OPENEYE.bond_color == self._color(pen.GetForeColor())
        assert OPENEYE.bond_width == pen.GetLineWidth()

    def test_scalar_options(self):
        """Title height, label font, margin, background, scale and the style enums."""
        assert OPENEYE.title_height == self.opts.GetTitleHeight()
        assert OPENEYE.atom_label_font_size == self.opts.GetAtomLabelFont().GetSize()
        assert OPENEYE.title_color == self._color(self.opts.GetTitleFont().GetColor())
        for side in (self.oedepict.OEMargin_Top, self.oedepict.OEMargin_Bottom,
                     self.oedepict.OEMargin_Left, self.oedepict.OEMargin_Right):
            assert OPENEYE.margin == self.opts.GetMargin(side)
        assert OPENEYE.background == self._color(self.opts.GetBackgroundColor())
        assert OPENEYE.bond_length == self.oedepict.OEScale_Default == REFERENCE_BOND_LENGTH
        assert OPENEYE.bond_width_scaling is self.opts.GetBondWidthScaling()
        assert self.opts.GetAromaticStyle() == self.oedepict.OEAromaticStyle_Kekule
        assert OPENEYE.aromatic_style == "kekule"
        assert hydrogen_flags(OPENEYE.hydrogen_style) == self.opts.GetHydrogenStyle()
        mask = self.oedepict.OEAtomStereoStyle_HashWedgeStyleMask
        assert self.opts.GetAtomStereoStyle() & mask == self.oedepict.OEAtomStereoStyle_HashWedgeStyle_Fancy
        assert OPENEYE.wedge_style == "fancy"
        assert self.opts.GetTitleLocation() == self.oedepict.OETitleLocation_Top
        assert OPENEYE.title_location == "top"

    def test_highlight_defaults(self):
        """Highlight colour, palettes and the default highlight style."""
        assert OPENEYE.highlight_color == self._color(self.oechem.OELightBlue) == LIGHT_BLUE
        assert list(OPENEYE.highlight_palette) == [self._color(c) for c in self.oechem.OEGetLightColors()]
        assert list(OPENEYE.contrast_palette) == [self._color(c) for c in self.oechem.OEGetContrastColors()]
        assert OPENEYE.highlight_palette == LIGHT_COLORS
        assert OPENEYE.contrast_palette == CONTRAST_COLORS
        assert self.oedepict.OEHighlightStyle_Default == self.oedepict.OEHighlightStyle_Color
        assert OPENEYE.highlight_style is HighlightStyle.COLOR

    def test_placeholder_colors(self):
        """Placeholder colours are the 4.x constants (cnotebook/core/render.py 4.x)."""
        assert set(OPENEYE.placeholder_colors) == set(PLACEHOLDER_KEYS)
        assert OPENEYE.placeholder_colors["empty"] == self._color(self.oechem.OEDarkBlue)
        assert OPENEYE.placeholder_colors["exceeds"] == self._color(self.oechem.OEDarkBlue)
        assert OPENEYE.placeholder_colors["apo"] == self._color(self.oechem.OEDarkBlue)
        assert OPENEYE.placeholder_colors["invalid"] == self._color(self.oechem.OERed)
        assert OPENEYE.placeholder_colors["title"] == self._color(self.oechem.OEBlack)
        assert OPENEYE.placeholder_colors["design_unit_label"] == Color(180, 180, 180, 128)
        assert OPENEYE.placeholder_font_size == 14.0

    def test_double_bond_offset_matches_svg(self):
        """The two lines of a terminal double bond are double_bond_offset * bond_length apart."""
        mol = self.oechem.OEGraphMol()
        self.oechem.OESmilesToMol(mol, "CC(C)=C")
        self.oedepict.OEPrepareDepiction(mol, True)
        opts = self.oedepict.OE2DMolDisplayOptions()
        opts.SetScale(self.oedepict.OEScale_Default)
        opts.SetTitleLocation(self.oedepict.OETitleLocation_Hidden)
        disp = self.oedepict.OE2DMolDisplay(mol, opts)
        image = self.oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
        self.oedepict.OERenderMolecule(image, disp)
        svg = self.oedepict.OEWriteImageToString("svg", image).decode()
        lines = [tuple(map(float, m)) for m in re.findall(
            r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"', svg)]
        separations = []
        for i, (ax1, ay1, ax2, ay2) in enumerate(lines):
            for bx1, by1, bx2, by2 in lines[i + 1:]:
                da = (ax2 - ax1, ay2 - ay1)
                db = (bx2 - bx1, by2 - by1)
                cross = da[0] * db[1] - da[1] * db[0]
                length = math.hypot(*da)
                if abs(cross) / (length * math.hypot(*db)) < 0.01:
                    # Perpendicular distance from b's start to line a.
                    separations.append(abs((bx1 - ax1) * da[1] - (by1 - ay1) * da[0]) / length)
        assert separations, svg
        measured = min(separations) / self.oedepict.OEScale_Default
        assert measured == pytest.approx(OPENEYE.double_bond_offset, abs=0.005)


def test_non_string_unknown_placeholder_key_is_value_error():
    colors = {**OPENEYE.placeholder_colors, 7: Color(0, 0, 0)}
    with pytest.raises(ValueError, match="placeholder_colors"):
        Style(**_kwargs(placeholder_colors=colors))
