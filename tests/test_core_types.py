"""Neutral value types shared by both engines (spec A2)."""

import importlib.util
import random
import warnings
from types import MappingProxyType

import pytest

from cnotebook.core.errors import (
    CNotebookError,
    CNotebookWarning,
    EngineCapabilityError,
    EngineUnavailableError,
    MixedToolkitError,
    _reset_warn_once,
    warn_once,
)
from cnotebook.core.types import (
    CONTRAST_COLORS,
    LIGHT_BLUE,
    LIGHT_COLORS,
    BondColors,
    Color,
    ColorGradient,
    FingerprintSpec,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    Match,
    NativeCallback,
    ObjectKind,
    Orientation,
    Palette,
    RenderedImage,
    overlap_gradient,
)


class _FakeOEColor:
    """Duck-typed stand-in for oechem.OEColor."""

    def __init__(self, r, g, b, a=255):
        self._rgba = (r, g, b, a)

    def GetR(self):
        return self._rgba[0]

    def GetG(self):
        return self._rgba[1]

    def GetB(self):
        return self._rgba[2]

    def GetA(self):
        return self._rgba[3]


class TestColor:
    """Color.parse accepts every 4.x colour form and rejects the rest."""

    @pytest.mark.parametrize("value, expected", [
        ("#a0a0ff", Color(160, 160, 255)),
        ("#A0A0FF80", Color(160, 160, 255, 128)),
        ("lightblue", Color(173, 216, 230)),
        ("RebeccaPurple", Color(102, 51, 153)),
        ((1, 2, 3), Color(1, 2, 3)),
        ((1, 2, 3, 4), Color(1, 2, 3, 4)),
        (Color(9, 9, 9), Color(9, 9, 9)),
    ])
    def test_parse_accepts(self, value, expected):
        """Hex strings, CSS names, int tuples and Color instances parse."""
        assert Color.parse(value) == expected

    def test_parse_duck_typed_oecolor(self):
        """Anything with GetR/GetG/GetB/GetA parses without importing OpenEye."""
        assert Color.parse(_FakeOEColor(1, 2, 3, 4)) == Color(1, 2, 3, 4)

    @pytest.mark.parametrize("value", ["#12345", "notacolour", (1, 2), (1.0, 2, 3), (256, 0, 0), None, 7, True])
    def test_parse_rejects(self, value):
        """Malformed values raise ValueError."""
        with pytest.raises(ValueError):
            Color.parse(value)

    def test_hex_and_floats(self):
        """hex() drops a fully opaque alpha; to_floats() scales to 0..1."""
        assert Color(160, 160, 255).hex() == "#a0a0ff"
        assert Color(160, 160, 255, 128).hex() == "#a0a0ff80"
        assert Color(255, 0, 0).to_floats() == (1.0, 0.0, 0.0, 1.0)


class TestPalette:
    """Palettes are immutable colour sequences."""

    def test_parse_sequence_and_iterator(self):
        """A list of colour values and a duck-typed OEColorIter both parse."""
        assert Palette.parse(["#ff0000", (0, 255, 0)]).colors == (Color(255, 0, 0), Color(0, 255, 0))
        assert len(Palette.parse(iter([_FakeOEColor(1, 2, 3)]))) == 1

    def test_cycle(self):
        """cycle() repeats the palette."""
        cycle = Palette.parse(["#000000", "#ffffff"]).cycle()
        assert [next(cycle) for _ in range(3)] == [Color(0, 0, 0), Color(255, 255, 255), Color(0, 0, 0)]

    def test_named_palettes(self):
        """The named palettes hold OpenEye's light and contrast colours."""
        assert len(LIGHT_COLORS) == 8 and LIGHT_COLORS[0] == Color(219, 156, 169)
        assert len(CONTRAST_COLORS) == 20 and CONTRAST_COLORS[0] == Color(227, 200, 95)
        assert LIGHT_BLUE == Color(160, 160, 255)

    def test_empty_palette_rejected(self):
        """An empty palette cannot drive highlighting."""
        with pytest.raises(ValueError):
            Palette.parse([])


class TestEnums:
    """String enums parse names, 4.x aliases and OpenEye integer constants."""

    @pytest.mark.parametrize("value, expected", [
        ("stick", HighlightStyle.STICK), ("BALL_AND_STICK", HighlightStyle.BALL_AND_STICK),
        ("overlay_default", HighlightStyle.OVERLAY_BALL_AND_STICK), (1, HighlightStyle.COLOR),
        (2, HighlightStyle.STICK), (3, HighlightStyle.BALL_AND_STICK), (4, HighlightStyle.COGWHEEL),
        (5, HighlightStyle.LASSO), (HighlightStyle.LASSO, HighlightStyle.LASSO),
    ])
    def test_highlight_style(self, value, expected):
        assert HighlightStyle.parse(value) is expected

    def test_overlay_default_and_overlay_ball_and_stick_are_one_style(self):
        """The two names parse to the same style, so one golden pins both."""
        assert HighlightStyle.parse("overlay_default") is HighlightStyle.parse("overlay_ball_and_stick")
        assert HighlightStyle.parse("overlay_default") is HighlightStyle.OVERLAY_BALL_AND_STICK

    @pytest.mark.parametrize("value", [0, 6, "glow", True, None])
    def test_highlight_style_rejects(self, value):
        with pytest.raises(ValueError):
            HighlightStyle.parse(value)

    @pytest.mark.parametrize("value, expected", [
        ("default", Orientation.DEFAULT), ("original", Orientation.DEFAULT), (1, Orientation.DEFAULT),
        (2, Orientation.SQUARE), (3, Orientation.HORIZONTAL), (4, Orientation.VERTICAL),
        ("Vertical", Orientation.VERTICAL),
    ])
    def test_orientation(self, value, expected):
        assert Orientation.parse(value) is expected

    @pytest.mark.parametrize("value", [0, 5, "diagonal", False])
    def test_orientation_rejects(self, value):
        with pytest.raises(ValueError):
            Orientation.parse(value)

    def test_object_kind_values(self):
        assert {k.value for k in ObjectKind} == {"molecule", "query", "display", "image", "design_unit"}


class TestValueTypes:
    """Frozen dataclasses for matches, fingerprints, images and display rules."""

    def test_match_is_frozen_and_hashable(self):
        match = Match((0, 1), ((0, 1),))
        assert hash(match) == hash(Match((0, 1), ((0, 1),)))
        with pytest.raises(AttributeError):
            match.atoms = ()  # type: ignore[misc]

    def test_fingerprint_spec_resolves_engine_default(self):
        spec = FingerprintSpec()
        assert spec.resolved("openeye").type == "tree"
        assert spec.resolved("rdkit").type == "path"
        assert FingerprintSpec(type="Circular").resolved("rdkit").type == "circular"
        assert isinstance(spec.options, MappingProxyType)

    def test_rendered_image(self):
        image = RenderedImage(b"x", "image/png", 10.0, 20.0)
        assert image.logical_width == 10.0

    def test_display_rules(self):
        match = Match((0,))
        assert Highlight((match,), LIGHT_BLUE, HighlightStyle.STICK).style is HighlightStyle.STICK
        assert HighlightOverlay((match,), LIGHT_COLORS).palette is LIGHT_COLORS
        assert BondColors({(0, 1): LIGHT_BLUE}).width_scale == 1.0
        assert NativeCallback(print).engine is None


class TestColorGradient:
    """The overlap gradient used for fingerprint bond colouring."""

    def test_overlap_gradient_endpoints(self):
        gradient = overlap_gradient(4)
        assert gradient.color_at(0) == Color(255, 171, 187)
        assert gradient.color_at(1) == Color(255, 255, 0)
        assert gradient.color_at(4) == Color(0, 128, 0)

    def test_duplicate_stop_uses_first_segment(self):
        """With max 1 the yellow and green stops coincide; value 1 is yellow, as in OpenEye."""
        assert overlap_gradient(1).color_at(1) == Color(255, 255, 0)

    def test_truncating_interpolation(self):
        """Channels are truncated, not rounded."""
        assert overlap_gradient(6).color_at(5) == Color(50, 153, 0)

    def test_out_of_range(self):
        gradient = ColorGradient(((0.0, Color(0, 0, 0)), (1.0, Color(255, 255, 255))))
        assert gradient.color_at(-1) == Color(0, 0, 0)
        assert gradient.color_at(2) == Color(255, 255, 255)


def _openeye_installed() -> bool:
    """True when OpenEye is importable; a pytest plugin may preload it with ``__spec__`` unset."""
    try:
        return importlib.util.find_spec("openeye") is not None
    except ValueError:
        return True


@pytest.mark.skipif(not _openeye_installed(), reason="OpenEye Toolkits not installed")
class TestOpenEyeAgreement:
    """Constants and the gradient agree with the installed OpenEye Toolkits."""

    def test_named_palettes_match_openeye(self):
        from openeye import oechem

        light = [Color.parse(c) for c in oechem.OEGetLightColors()]
        contrast = [Color.parse(c) for c in oechem.OEGetContrastColors()]
        assert tuple(light) == LIGHT_COLORS.colors
        assert tuple(contrast) == CONTRAST_COLORS.colors
        assert Color.parse(oechem.OELightBlue) == LIGHT_BLUE

    def test_gradient_matches_openeye(self):
        from openeye import oechem

        for max_value in range(1, 41):
            native = oechem.OELinearColorGradient()
            native.AddStop(oechem.OEColorStop(0.0, oechem.OEPinkTint))
            native.AddStop(oechem.OEColorStop(1.0, oechem.OEYellow))
            native.AddStop(oechem.OEColorStop(max_value, oechem.OEDarkGreen))
            ours = overlap_gradient(max_value)
            for value in range(max_value + 1):
                assert ours.color_at(value) == Color.parse(native.GetColorAt(value)), (max_value, value)

    @staticmethod
    def _native_gradient(stops):
        from openeye import oechem

        native = oechem.OELinearColorGradient(oechem.OEColorStop(stops[0][0], oechem.OEColor(*stops[0][1])))
        for position, rgba in stops[1:]:
            native.AddStop(oechem.OEColorStop(position, oechem.OEColor(*rgba)))
        return native

    @pytest.mark.parametrize(
        ("alpha0", "alpha1", "position", "expected"),
        [(1, 2, 0.5, 1), (0, 255, 0.5, 127), (255, 255, 0.3, 255)],
    )
    def test_alpha_truncates_like_openeye(self, alpha0, alpha1, position, expected):
        stops = [(0.0, (10, 20, 30, alpha0)), (1.0, (10, 20, 30, alpha1))]
        native = self._native_gradient(stops)
        ours = ColorGradient(tuple((x, Color(*rgba)) for x, rgba in stops))
        assert Color.parse(native.GetColorAt(position)).a == expected
        assert ours.color_at(position).a == expected

    def test_random_gradients_match_openeye(self):
        """Non-opaque stops, interior positions, and positions on stops agree on every channel."""
        rng = random.Random(1)
        for _ in range(60):
            positions = sorted(rng.sample(range(40), rng.randint(2, 4)))
            stops = [
                (float(x), (rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255),
                            rng.choice([255, rng.randint(0, 255)])))
                for x in positions
            ]
            native = self._native_gradient(stops)
            ours = ColorGradient(tuple((x, Color(*rgba)) for x, rgba in stops))
            for i in range(400):
                value = i / 10
                assert ours.color_at(value) == Color.parse(native.GetColorAt(value)), (stops, value)

    def test_enum_ints_match_openeye(self):
        from openeye import oedepict

        assert HighlightStyle.parse(oedepict.OEHighlightStyle_Default) is HighlightStyle.COLOR
        assert HighlightStyle.parse(oedepict.OEHighlightStyle_Cogwheel) is HighlightStyle.COGWHEEL
        assert Orientation.parse(oedepict.OEDepictOrientation_Square) is Orientation.SQUARE


class TestErrors:
    """Engine errors carry structured fields and keep their builtin bases."""

    def test_capability_error(self):
        err = EngineCapabilityError("tree fingerprints", "rdkit", "use fptype='path'")
        assert isinstance(err, CNotebookError) and isinstance(err, NotImplementedError)
        assert (err.feature, err.engine) == ("tree fingerprints", "rdkit")
        assert "use fptype='path'" in str(err)

    def test_unavailable_error(self):
        err = EngineUnavailableError("openeye", "not licensed")
        assert isinstance(err, ImportError) and err.reason == "not licensed"

    def test_mixed_toolkit_error(self):
        assert issubclass(MixedToolkitError, TypeError)

    def test_warn_once(self):
        _reset_warn_once()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            warn_once("k", "first")
            warn_once("k", "second")
        assert [str(w.message) for w in caught if issubclass(w.category, CNotebookWarning)] == ["first"]
