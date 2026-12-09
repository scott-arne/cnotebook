"""Toolkit-neutral value types shared by every engine (spec A2).

Nothing here imports a chemistry toolkit. OpenEye values that 4.x public parameters accept
(``OEColor``, ``OEColorIter``, ``OEHighlightStyle_*`` and ``OEDepictOrientation_*`` ints)
are recognised by shape and value, so parsing them never imports OpenEye.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import astuple, dataclass, field, replace
from enum import Enum
from types import MappingProxyType
from typing import Any

from cnotebook.core._css_colors import CSS_COLORS
from cnotebook.core.errors import EngineCapabilityError, EngineUnavailableError, MixedToolkitError

__all__ = [
    "CONTRAST_COLORS", "LIGHT_BLUE", "LIGHT_COLORS", "OVERLAP_GRADIENT_STOPS", "BondColors",
    "Color", "ColorGradient", "DisplayRule", "EngineCapabilityError", "EngineUnavailableError",
    "FingerprintSpec", "Highlight", "HighlightOverlay", "HighlightStyle", "Match",
    "MixedToolkitError", "NativeCallback", "ObjectKind", "Orientation", "Palette",
    "RenderedImage", "overlap_gradient",
]

_HEX_RE = re.compile(r"#([0-9a-fA-F]{2})([0-9a-fA-F]{2})([0-9a-fA-F]{2})([0-9a-fA-F]{2})?")


class ObjectKind(Enum):
    """What an engine recognised an object as."""

    MOLECULE = "molecule"
    QUERY = "query"
    DISPLAY = "display"
    IMAGE = "image"
    DESIGN_UNIT = "design_unit"


def _channel(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 255:
        raise ValueError(f"colour channels must be ints in 0..255 (got {value!r})")
    return value


@dataclass(frozen=True)
class Color:
    """An sRGB colour with alpha, channels 0..255."""

    r: int
    g: int
    b: int
    a: int = 255

    def __post_init__(self) -> None:
        for value in astuple(self):
            _channel(value)

    @classmethod
    def parse(cls, value: Any) -> Color:
        """Interpret *value* as a colour.

        :param value: A :class:`Color`; ``"#RRGGBB"`` or ``"#RRGGBBAA"``; a CSS colour name
            (case-insensitive); an ``(r, g, b)`` or ``(r, g, b, a)`` tuple of ints; or an
            object with ``GetR``/``GetG``/``GetB``/``GetA`` methods such as ``oechem.OEColor``.
        :returns: The colour.
        :raises ValueError: For anything else.
        """
        if isinstance(value, Color):
            return value
        if isinstance(value, str):
            text = value.strip()
            named = CSS_COLORS.get(text.lower())
            if named is not None:
                text = named
            match = _HEX_RE.fullmatch(text)
            if match is None:
                raise ValueError(f"not a colour: {value!r} (use #RRGGBB, #RRGGBBAA or a CSS name)")
            parts = [int(p, 16) for p in match.groups() if p is not None]
            return cls(*parts)
        if isinstance(value, tuple) and len(value) in (3, 4):
            return cls(*(_channel(v) for v in value))
        if all(hasattr(value, name) for name in ("GetR", "GetG", "GetB", "GetA")):
            return cls(int(value.GetR()), int(value.GetG()), int(value.GetB()), int(value.GetA()))
        raise ValueError(f"not a colour: {value!r}")

    def hex(self) -> str:
        """``#rrggbb``, or ``#rrggbbaa`` when the colour is not fully opaque."""
        text = f"#{self.r:02x}{self.g:02x}{self.b:02x}"
        return text if self.a == 255 else f"{text}{self.a:02x}"

    def to_floats(self) -> tuple[float, float, float, float]:
        """Channels scaled to 0..1, as RDKit's drawing options expect."""
        return (self.r / 255, self.g / 255, self.b / 255, self.a / 255)


@dataclass(frozen=True)
class Palette:
    """An immutable, non-empty sequence of colours."""

    colors: tuple[Color, ...]

    def __post_init__(self) -> None:
        if not self.colors:
            raise ValueError("a palette needs at least one colour")

    @classmethod
    def parse(cls, value: Any) -> Palette:
        """Interpret *value* as a palette.

        :param value: A :class:`Palette`, or any iterable of colour values accepted by
            :meth:`Color.parse` (including an ``oechem.OEColorIter``, which is consumed).
        :returns: The palette.
        :raises ValueError: For an empty sequence or an element that is not a colour.
        """
        if isinstance(value, Palette):
            return value
        if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
            raise ValueError(f"not a palette: {value!r}")  # noqa: TRY004 - the contract is ValueError for every bad value
        return cls(tuple(Color.parse(item) for item in value))

    def __iter__(self) -> Iterator[Color]:
        return iter(self.colors)

    def __len__(self) -> int:
        return len(self.colors)

    def __getitem__(self, index: int) -> Color:
        return self.colors[index]

    def cycle(self) -> Iterator[Color]:
        """Repeat the palette indefinitely, as OpenEye's overlay highlighting does."""
        return itertools.cycle(self.colors)


LIGHT_COLORS: Palette = Palette((
    Color(219, 156, 169), Color(229, 196, 155), Color(242, 239, 155), Color(218, 227, 135),
    Color(182, 217, 171), Color(161, 210, 182), Color(158, 214, 211), Color(188, 153, 185),
))
CONTRAST_COLORS: Palette = Palette((
    Color(227, 200, 95), Color(97, 47, 113), Color(201, 99, 57), Color(159, 199, 214),
    Color(167, 34, 56), Color(183, 182, 133), Color(118, 121, 118), Color(92, 157, 83),
    Color(199, 125, 160), Color(69, 110, 156), Color(206, 125, 101), Color(60, 52, 121),
    Color(212, 153, 75), Color(128, 43, 116), Color(226, 229, 115), Color(101, 28, 31),
    Color(137, 164, 79), Color(92, 49, 33), Color(189, 46, 48), Color(38, 49, 32),
))
LIGHT_BLUE: Color = Color(160, 160, 255)
OVERLAP_GRADIENT_STOPS: tuple[Color, Color, Color] = (
    Color(255, 171, 187), Color(255, 255, 0), Color(0, 128, 0),
)


@dataclass(frozen=True)
class ColorGradient:
    """Piecewise-linear colour gradient with OpenEye's interpolation rule.

    ``oechem.OELinearColorGradient`` interpolates every channel (alpha included) from the
    smaller endpoint value ``lo`` to the larger ``hi``, in double precision, and truncates:
    ``int(lo + (hi - lo) * u)`` where ``u = t`` for a rising channel and ``u = 1 - t`` for a
    falling one, with ``t = (value - x0) / (x1 - x0)``. When two stops share a position it
    takes the first segment that contains the value. The rule was found by probing OpenEye
    and reproduces it on every sampled channel; fingerprint-overlap colours must match it
    so OpenEye output stays byte-identical.
    """

    stops: tuple[tuple[float, Color], ...]

    def color_at(self, value: float) -> Color:
        """Colour at *value*.

        :param value: Position along the gradient.
        :returns: The interpolated colour.
        """
        stops = sorted(self.stops, key=lambda stop: stop[0])
        if value < stops[0][0]:
            return stops[0][1]
        for (x0, c0), (x1, c1) in itertools.pairwise(stops):
            if x0 <= value <= x1 and x1 > x0:
                t = (value - x0) / (x1 - x0)
                # Anchoring on the smaller endpoint (rather than on the first stop) is what
                # reproduces OpenEye's float rounding for falling channels.
                channels = (
                    int(p + (q - p) * t) if q >= p else int(q + (p - q) * (1 - t))
                    for p, q in zip(astuple(c0), astuple(c1))
                )
                return Color(*channels)
        return stops[-1][1]


def overlap_gradient(max_value: int) -> ColorGradient:
    """The 4.x fingerprint-overlap gradient: pink tint at 0, yellow at 1, dark green at *max_value*."""
    pink, yellow, green = OVERLAP_GRADIENT_STOPS
    return ColorGradient(((0.0, pink), (1.0, yellow), (float(max_value), green)))


_HIGHLIGHT_INTS = {1: "color", 2: "stick", 3: "ball_and_stick", 4: "cogwheel", 5: "lasso"}
_ORIENTATION_INTS = {1: "default", 2: "square", 3: "horizontal", 4: "vertical"}


class HighlightStyle(str, Enum):
    """How highlighted atoms and bonds are drawn."""

    DEFAULT = "default"
    STICK = "stick"
    BALL_AND_STICK = "ball_and_stick"
    COLOR = "color"
    COGWHEEL = "cogwheel"
    LASSO = "lasso"
    OVERLAY_BALL_AND_STICK = "overlay_ball_and_stick"

    @classmethod
    def parse(cls, value: Any) -> HighlightStyle:
        """Interpret a style name, the 4.x ``"overlay_default"`` alias, or an ``OEHighlightStyle_*`` int.

        ``OEHighlightStyle_Default`` and ``OEHighlightStyle_Color`` are both 1, so 1 parses to
        :attr:`COLOR`, which is what OpenEye draws for either.

        :raises ValueError: For anything else.
        """
        if isinstance(value, HighlightStyle):
            return value
        if isinstance(value, bool):
            raise ValueError(f"not a highlight style: {value!r}")  # noqa: TRY004 - the contract is ValueError for every bad value
        if isinstance(value, int):
            if value not in _HIGHLIGHT_INTS:
                raise ValueError(f"not an OEHighlightStyle constant: {value!r}")
            return cls(_HIGHLIGHT_INTS[value])
        if isinstance(value, str):
            key = value.strip().lower()
            if key == "overlay_default":
                return cls.OVERLAY_BALL_AND_STICK
            try:
                return cls(key)
            except ValueError:
                pass
        raise ValueError(f"not a highlight style: {value!r} (valid: {[s.value for s in cls]})")


class Orientation(str, Enum):
    """Preferred 2D orientation of a depiction."""

    DEFAULT = "default"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    SQUARE = "square"

    @classmethod
    def parse(cls, value: Any) -> Orientation:
        """Interpret an orientation name, ``"original"``, or an ``OEDepictOrientation_*`` int.

        :raises ValueError: For anything else.
        """
        if isinstance(value, Orientation):
            return value
        if isinstance(value, bool):
            raise ValueError(f"not an orientation: {value!r}")  # noqa: TRY004 - the contract is ValueError for every bad value
        if isinstance(value, int):
            if value not in _ORIENTATION_INTS:
                raise ValueError(f"not an OEDepictOrientation constant: {value!r}")
            return cls(_ORIENTATION_INTS[value])
        if isinstance(value, str):
            key = value.strip().lower()
            if key == "original":
                return cls.DEFAULT
            try:
                return cls(key)
            except ValueError:
                pass
        raise ValueError(f"not an orientation: {value!r} (valid: {[o.value for o in cls]})")


@dataclass(frozen=True)
class Match:
    """Atoms and bonds of one match, in the target molecule's own atom numbering.

    ``bonds`` holds ``(begin, end)`` atom-index pairs with ``begin < end``. Engines use the
    bonds exactly as listed; a caller that wants every bond between matched atoms asks the
    engine for ``induced_bonds``.
    """

    atoms: tuple[int, ...]
    bonds: tuple[tuple[int, int], ...] = ()


_FINGERPRINT_DEFAULTS = {"openeye": "tree", "rdkit": "path"}


@dataclass(frozen=True)
class FingerprintSpec:
    """Fingerprint settings in 4.x terms; ``type=None`` means the engine's default type."""

    type: str | None = None
    num_bits: int = 4096
    min_distance: int = 0
    max_distance: int = 4
    atom_type: str | int | None = None
    bond_type: str | int | None = None
    options: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def resolved(self, engine_name: str) -> FingerprintSpec:
        """A copy with ``type`` lower-cased and ``None`` replaced by *engine_name*'s default.

        :param engine_name: ``"openeye"`` (default ``tree``) or ``"rdkit"`` (default ``path``).
        """
        kind = self.type.lower() if self.type is not None else _FINGERPRINT_DEFAULTS[engine_name]
        return replace(self, type=kind)


@dataclass(frozen=True)
class RenderedImage:
    """Encoded image bytes plus the logical (CSS pixel) size they represent."""

    data: bytes
    mime_type: str
    logical_width: float
    logical_height: float


@dataclass(frozen=True)
class Highlight:
    """Highlight every match in one colour and style."""

    matches: tuple[Match, ...]
    color: Color
    style: HighlightStyle


@dataclass(frozen=True)
class HighlightOverlay:
    """Highlight matches with overlapping colours, cycling *palette* (OpenEye overlay ball-and-stick)."""

    matches: tuple[Match, ...]
    palette: Palette


@dataclass(frozen=True)
class BondColors:
    """Draw a coloured line under each listed bond; used for fingerprint-overlap colouring."""

    colors: Mapping[tuple[int, int], Color]
    width_scale: float = 1.0


@dataclass(frozen=True)
class NativeCallback:
    """Call *func* with the native display; *engine* restricts it to one engine."""

    func: Callable[[Any], None]
    engine: str | None = None


DisplayRule = Highlight | HighlightOverlay | BondColors | NativeCallback
