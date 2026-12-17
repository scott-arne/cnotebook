"""Style presets shared by the OpenEye and RDKit engines.

A :class:`Style` holds every value that decides how a molecule looks. Both engines
draw from the same style, so a table that mixes OpenEye and RDKit molecules looks
the same throughout. The built-in presets cannot be replaced: ``openeye`` reproduces the
OpenEye Toolkits' own defaults, ``rdkit`` RDKit's default look, and ``acs1996`` ChemDraw's
ACS Document 1996 style sheet.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal

from cnotebook.core.types import Color, HighlightStyle, Palette

TITLE_LOCATIONS: tuple[str, ...] = ("top", "bottom", "hidden")
WEDGE_STYLES: tuple[str, ...] = ("standard", "fancy")
AROMATIC_STYLES: tuple[str, ...] = ("kekule", "circle")
# OpenEye OEHydrogenStyle_* bit values; a style names a combination with "+".
HYDROGEN_FLAGS: Mapping[str, int] = MappingProxyType({
    "hidden": 0,
    "implicit_hetero": 1,
    "implicit_terminal": 2,
    "implicit_all": 4,
    "explicit_hetero": 16,
    "explicit_terminal": 32,
    "explicit_all": 64,
})
# Margin percent both engines accept. The floor is OpenEye's SetMargins minimum; the 40 percent
# ceiling is below OpenEye's accepted 50 because OpenEye segfaults on some molecules at 45 and 50.
MARGIN_RANGE: tuple[float, float] = (2.5, 40.0)
# Title band percent OpenEye's SetTitleHeight accepts (probed to 0.1: 5.0 to 25.0); it silently
# ignores values outside this range, so both engines clamp to it.
TITLE_HEIGHT_RANGE: tuple[float, float] = (5.0, 25.0)
PLACEHOLDER_KEYS: tuple[str, ...] = ("empty", "invalid", "exceeds", "apo", "design_unit_label", "title")
BUILTIN_STYLES: frozenset[str] = frozenset({"openeye", "rdkit", "acs1996"})

_COLOR_FIELDS = frozenset({"default_atom_color", "bond_color", "title_color", "highlight_color"})
_PALETTE_FIELDS = frozenset({"highlight_palette", "contrast_palette"})
_POSITIVE_FIELDS = frozenset({"title_height", "atom_label_font_size", "bond_length", "bond_width",
                              "double_bond_offset", "placeholder_font_size"})
_NON_NEGATIVE_FIELDS = frozenset({"margin", "atom_label_gap"})
# Mapping fields that derive() and config tables merge into the base style's mapping
# rather than replace, so a table can recolour one element without restating 118.
_MERGED_FIELDS = frozenset({"atom_colors", "placeholder_colors", "engine_overrides"})


def hydrogen_flags(value: str) -> int:
    """Combine a ``+``-joined hydrogen style into OpenEye's bit value.

    :param value: For example ``"implicit_hetero+explicit_all"``.
    :returns: The OR of the named :data:`HYDROGEN_FLAGS`.
    :raises ValueError: If a name is unknown or *value* is not a string.
    """
    if not isinstance(value, str) or not value:
        raise ValueError(f"hydrogen_style must be a non-empty string (got {value!r})")
    total = 0
    for part in value.split("+"):
        if part not in HYDROGEN_FLAGS:
            raise ValueError(
                f"hydrogen_style has unknown flag {part!r}; known flags: {', '.join(HYDROGEN_FLAGS)}"
            )
        total |= HYDROGEN_FLAGS[part]
    return total


def _number(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number (got {value!r})")
    return float(value)


def _element_key(value: Any) -> int:
    # TOML table keys are strings, so "8" names oxygen.
    try:
        z = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"atom_colors keys must be atomic numbers (got {value!r})") from None
    if not 0 <= z <= 118:
        raise ValueError(f"atom_colors keys must be atomic numbers 0-118 (got {value!r})")
    return z


def coerce_field(name: str, value: Any) -> Any:
    """Convert a user-supplied value for Style field *name* to the field's type.

    Used by :meth:`Style.derive` and by ``[styles.<name>]`` config tables, which can
    only hold strings, numbers, booleans, arrays and tables.

    :param name: A :class:`Style` field name.
    :param value: The value to convert.
    :returns: The converted value.
    :raises ValueError: If the value cannot be converted.
    """
    try:
        if name in _COLOR_FIELDS:
            return Color.parse(value)
        if name == "background":
            return None if value is None or value == "none" else Color.parse(value)
        if name in _PALETTE_FIELDS:
            return Palette.parse(value)
        if name == "atom_colors":
            return {_element_key(k): Color.parse(v) for k, v in dict(value).items()}
        if name == "placeholder_colors":
            return {str(k): Color.parse(v) for k, v in dict(value).items()}
        if name == "highlight_style":
            return HighlightStyle.parse(value)
        if name == "font_family":
            if not isinstance(value, str) or not value:
                raise ValueError(f"font_family must be a non-empty string (got {value!r})")
            return value
        if name in _POSITIVE_FIELDS or name in _NON_NEGATIVE_FIELDS:
            return _number(name, value)
        if name == "engine_overrides":
            return {str(k): dict(v) for k, v in dict(value).items()}
    except ValueError as exc:
        if name in str(exc):
            raise
        raise ValueError(f"{name}: {exc}") from exc
    except TypeError as exc:
        raise ValueError(f"{name}: {exc}") from exc
    return value


@dataclass(frozen=True)
class Style:
    """Every value that decides how a molecule is drawn, shared by both engines.

    Mapping fields are stored read-only. Use :meth:`derive` to make a variant and
    :func:`register_style` to make it available by name.

    :param name: Registry name.
    :param description: One line shown by documentation and ``list_styles`` users.
    :param atom_colors: Element colour by atomic number (1-118).
    :param default_atom_color: Colour for atomic numbers not in ``atom_colors``.
    :param bond_color: Colour of bonds between atoms drawn in the carbon colour.
    :param background: Canvas colour, or ``None`` for transparent.
    :param font_family: ``"sans"`` (OpenEye Arial; RDKit bundled Liberation Sans),
        ``"serif"`` or ``"monospace"``.
    :param title_location: ``"top"``, ``"bottom"`` or ``"hidden"``.
    :param title_color: Title text colour.
    :param title_height: Title band height as a percentage of the image height
        (OpenEye ``SetTitleHeight`` semantics; 10.0 means 10%).
    :param atom_label_font_size: Atom label size in points at ``REFERENCE_BOND_LENGTH``.
    :param bond_length: Bond length in pixels at ``structure_scale`` 1.0.
    :param bond_width: Bond stroke width in pixels.
    :param bond_width_scaling: Scale stroke width with the structure scale.
    :param double_bond_offset: Distance between the two lines of a double bond as a
        fraction of ``bond_length``.
    :param wedge_style: Hashed wedge drawing, ``"standard"`` or ``"fancy"``.
    :param aromatic_style: ``"kekule"`` or ``"circle"``.
    :param hydrogen_style: ``+``-joined :data:`HYDROGEN_FLAGS` names.
    :param margin: Margin on each side of the structure, in percent of the canvas width
        (left and right) or height (top and bottom); OpenEye's ``SetMargins`` unit, which
        ignores values <= 0.
    :param highlight_color: Colour used when a highlight names no colour.
    :param highlight_palette: Palette cycled by overlay highlights.
    :param contrast_palette: High-contrast palette.
    :param highlight_style: Style used when a caller passes ``HighlightStyle.DEFAULT``.
    :param placeholder_font_size: Placeholder text size in pixels.
    :param placeholder_colors: Placeholder text colours by :data:`PLACEHOLDER_KEYS`.
    :param engine_overrides: Engine-specific calibration constants, keyed by engine name.
    :param atom_label_gap: White space between the end of a bond and the ink of the atom
        label it meets, as a fraction of the label font size. Measured on a bond running
        into a "Cl" label; both toolkits size this gap from the font, so it stays in
        proportion when ``atom_label_font_scale`` changes.
    """

    name: str
    description: str
    atom_colors: Mapping[int, Color]
    default_atom_color: Color
    bond_color: Color
    background: Color | None
    font_family: str
    title_location: Literal["top", "bottom", "hidden"]
    title_color: Color
    title_height: float
    atom_label_font_size: float
    bond_length: float
    bond_width: float
    bond_width_scaling: bool
    double_bond_offset: float
    wedge_style: Literal["standard", "fancy"]
    aromatic_style: Literal["kekule", "circle"]
    hydrogen_style: str
    margin: float
    highlight_color: Color
    highlight_palette: Palette
    contrast_palette: Palette
    highlight_style: HighlightStyle
    placeholder_font_size: float
    placeholder_colors: Mapping[str, Color]
    engine_overrides: Mapping[str, Mapping[str, Any]]
    # Defaulted, unlike the fields above, so a Style built field by field before this field
    # existed still constructs; the value is the openeye preset's.
    atom_label_gap: float = 0.19

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError(f"name must be a non-empty string (got {self.name!r})")
        if self.title_location not in TITLE_LOCATIONS:
            raise ValueError(f"title_location must be one of {TITLE_LOCATIONS} (got {self.title_location!r})")
        if self.wedge_style not in WEDGE_STYLES:
            raise ValueError(f"wedge_style must be one of {WEDGE_STYLES} (got {self.wedge_style!r})")
        if self.aromatic_style not in AROMATIC_STYLES:
            raise ValueError(f"aromatic_style must be one of {AROMATIC_STYLES} (got {self.aromatic_style!r})")
        if not isinstance(self.font_family, str) or not self.font_family:
            raise ValueError(f"font_family must be a non-empty string (got {self.font_family!r})")
        hydrogen_flags(self.hydrogen_style)
        if not isinstance(self.bond_width_scaling, bool):
            raise ValueError(f"bond_width_scaling must be a bool (got {self.bond_width_scaling!r})")  # noqa: TRY004
        if not isinstance(self.highlight_style, HighlightStyle):
            raise ValueError(f"highlight_style must be a HighlightStyle (got {self.highlight_style!r})")  # noqa: TRY004
        for name in _POSITIVE_FIELDS:
            if not _number(name, getattr(self, name)) > 0:
                raise ValueError(f"{name} must be > 0 (got {getattr(self, name)!r})")
        for name in _NON_NEGATIVE_FIELDS:
            if not _number(name, getattr(self, name)) >= 0:
                raise ValueError(f"{name} must be >= 0 (got {getattr(self, name)!r})")
        for name in _COLOR_FIELDS:
            if not isinstance(getattr(self, name), Color):
                raise ValueError(f"{name} must be a Color (got {getattr(self, name)!r})")  # noqa: TRY004
        if self.background is not None and not isinstance(self.background, Color):
            raise ValueError(f"background must be a Color or None (got {self.background!r})")
        missing = sorted(set(PLACEHOLDER_KEYS) - set(self.placeholder_colors))
        if missing:
            raise ValueError(f"placeholder_colors is missing {', '.join(missing)}")
        unknown = sorted(
            (k for k in self.placeholder_colors if k not in PLACEHOLDER_KEYS), key=repr
        )
        if unknown:
            raise ValueError(
                f"placeholder_colors has unknown key(s): {', '.join(map(repr, unknown))}; "
                f"known keys: {', '.join(PLACEHOLDER_KEYS)}"
            )
        for field_name in ("placeholder_colors", "atom_colors"):
            for key, value in getattr(self, field_name).items():
                if not isinstance(value, Color):
                    raise ValueError(f"{field_name} values must be Color (got {value!r} for {key!r})")  # noqa: TRY004
        # Frozen dataclasses only allow assignment through object.__setattr__.
        object.__setattr__(self, "atom_colors", MappingProxyType(dict(self.atom_colors)))
        object.__setattr__(self, "placeholder_colors", MappingProxyType(dict(self.placeholder_colors)))
        object.__setattr__(self, "engine_overrides", _freeze(self.engine_overrides))

    def __hash__(self) -> int:
        # Hash by name only: the mapping fields are not hashable, and equal styles share a name.
        return hash(self.name)

    def derive(self, name: str, **changes: Any) -> Style:
        """Return a copy named *name* with *changes* applied.

        Values are converted with :func:`coerce_field`. ``atom_colors``,
        ``placeholder_colors`` and ``engine_overrides`` are merged into this
        style's mapping; every other field is replaced.

        :param name: Name of the new style.
        :param changes: Field values to change.
        :returns: The new style (not registered).
        :raises TypeError: If a field name is unknown or ``name`` appears in *changes*.
        :raises ValueError: If a value is invalid.
        """
        if "name" in changes:
            raise TypeError("derive() takes the new name as its first argument; 'name' cannot be in changes")
        known = {f.name for f in dataclasses.fields(self)}
        unknown = sorted(set(changes) - known)
        if unknown:
            raise TypeError(f"Unknown Style field(s): {', '.join(unknown)}")
        values: dict[str, Any] = {}
        for key, value in changes.items():
            coerced = coerce_field(key, value)
            if key in _MERGED_FIELDS:
                merged = dict(getattr(self, key))
                if key == "engine_overrides":
                    for engine, overrides in coerced.items():
                        merged[engine] = {**merged.get(engine, {}), **overrides}
                else:
                    merged.update(coerced)
                coerced = merged
            values[key] = coerced
        return dataclasses.replace(self, name=name, **values)


def _freeze(value: Any) -> Any:
    """Copy *value* into read-only containers at every level."""
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(v) for v in value)
    return value


_REGISTRY: dict[str, Style] = {}


def register_style(style: Style, *, replace: bool = False) -> None:
    """Make *style* available by its name.

    :param style: The style to register.
    :param replace: Allow replacing an existing registration (never a built-in style).
    :raises TypeError: If *style* is not a :class:`Style`.
    :raises ValueError: If the name is taken and *replace* is false, or the name is a
        built-in style.
    """
    if not isinstance(style, Style):
        raise TypeError(f"register_style() needs a Style (got {type(style).__name__})")
    if style.name in BUILTIN_STYLES and style.name in _REGISTRY:
        raise ValueError(f"The built-in style {style.name!r} cannot be replaced")
    if style.name in _REGISTRY and not replace:
        raise ValueError(f"Style {style.name!r} is already registered; pass replace=True to replace it")
    _REGISTRY[style.name] = style


def _unregister_style(name: str) -> None:
    """Remove the style registered as *name*; an unknown name is ignored.

    :raises ValueError: If *name* is a built-in style.
    """
    if name in BUILTIN_STYLES:
        raise ValueError(f"The built-in style {name!r} cannot be unregistered")
    _REGISTRY.pop(name, None)


def get_style(name_or_style: str | Style) -> Style:
    """Look a style up by name, or return a :class:`Style` unchanged.

    :param name_or_style: A registered name or a style.
    :returns: The style.
    :raises ValueError: If the name is not registered.
    :raises TypeError: If the argument is neither a string nor a style.
    """
    if isinstance(name_or_style, Style):
        return name_or_style
    if not isinstance(name_or_style, str):
        raise TypeError(f"style must be a name or a Style (got {type(name_or_style).__name__})")
    try:
        return _REGISTRY[name_or_style]
    except KeyError:
        raise ValueError(
            f"Unknown style {name_or_style!r}; known styles: {', '.join(list_styles())}"
        ) from None


def list_styles() -> tuple[str, ...]:
    """Return the registered style names, sorted."""
    return tuple(sorted(_REGISTRY))


# The preset module needs Style, so it is imported after the class exists.
from cnotebook.styles.presets import ACS1996, OPENEYE, RDKIT

for _preset in (OPENEYE, RDKIT, ACS1996):
    _REGISTRY[_preset.name] = _preset

__all__ = [
    "ACS1996", "AROMATIC_STYLES", "BUILTIN_STYLES", "HYDROGEN_FLAGS", "OPENEYE", "PLACEHOLDER_KEYS", "RDKIT",
    "TITLE_LOCATIONS", "WEDGE_STYLES", "Style", "coerce_field", "get_style", "hydrogen_flags",
    "list_styles", "register_style",
]
