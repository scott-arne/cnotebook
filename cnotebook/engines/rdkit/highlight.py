"""Display rules applied to an :class:`RDKitDisplay`.

The OpenEye engine draws each highlight as it is added. RDKit draws a molecule and all its
highlights in one call, so rules here only record what to draw on the display, and
:func:`draw_structure` turns the record into that one call at render time.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from rdkit.Chem.Draw import rdMolDraw2D

from cnotebook.core.errors import warn_once
from cnotebook.core.types import (
    BondColors,
    Color,
    DisplayRule,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    Match,
    NativeCallback,
    Palette,
)
from cnotebook.engines.rdkit.display import RDKitDisplay
from cnotebook.styles import get_style

#: Highlight geometry chosen to approximate OpenEye's look. The ``openeye`` preset's
#: ``engine_overrides["rdkit"]`` replaces any of these after gallery calibration.
HIGHLIGHT_DEFAULTS: dict[str, float] = {
    "highlight_bond_width_multiplier": 8,   # stick and ball-and-stick halo, in bond line widths
    "highlight_atom_radius": 0.3,           # ball-and-stick disc, in bond lengths
    "stick_atom_radius": 0.15,              # stick joints, small enough to read as part of the halo
    "color_bond_width_multiplier": 2,
    "overlap_bond_width_multiplier": 6,
}


def _style_fields(display: RDKitDisplay) -> tuple[HighlightStyle, Mapping[str, Any]]:
    """The highlight style and RDKit overrides of the display's style.

    ``make_display`` records both in ``draw_options``; a display built without them falls
    back to the style registered under ``style_name``.
    """
    values = display.draw_options
    if "highlightStyle" in values:
        return values["highlightStyle"], values.get("rdkitOverrides", {})
    style = get_style(display.style_name)
    return style.highlight_style, style.engine_overrides.get("rdkit", {})


def _setting(display: RDKitDisplay, key: str) -> float:
    overrides = _style_fields(display)[1]
    return float(overrides.get(key, HIGHLIGHT_DEFAULTS[key]))


def _bond_pairs(display: RDKitDisplay, match: Match) -> Iterable[tuple[int, int]]:
    """The match's bonds, or every bond between its atoms when the match lists none."""
    if match.bonds:
        return match.bonds
    atoms = set(match.atoms)
    return [
        (bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())
        for bond in display.mol.GetBonds()
        if bond.GetBeginAtomIdx() in atoms and bond.GetEndAtomIdx() in atoms
    ]


def _bond_index(display: RDKitDisplay, pair: tuple[int, int]) -> int | None:
    bond = display.mol.GetBondBetweenAtoms(int(pair[0]), int(pair[1]))
    return None if bond is None else bond.GetIdx()


def resolve_style(display: RDKitDisplay, style: HighlightStyle) -> HighlightStyle:
    """Map DEFAULT to the display's style preset and COGWHEEL to its RDKit fallback.

    :param display: Display whose style preset supplies the default.
    :param style: Requested highlight style.
    :returns: A style this module can draw.
    """
    if style is HighlightStyle.DEFAULT:
        style = _style_fields(display)[0]
        # OpenEye's own default is the color style; a preset that also says "default" means that
        if style is HighlightStyle.DEFAULT:
            style = HighlightStyle.COLOR
    if style is HighlightStyle.COGWHEEL:
        warn_once(
            "rdkit-highlight-cogwheel",
            "RDKit has no cogwheel highlight style; drawing ball-and-stick instead",
        )
        style = HighlightStyle.BALL_AND_STICK
    return style


def _add_multi(display: RDKitDisplay, coloured: Iterable[tuple[Match, Color]]) -> None:
    atoms: dict[int, list[Color]] = {}
    bonds: dict[int, list[Color]] = {}
    for match, color in coloured:
        for idx in match.atoms:
            atoms.setdefault(idx, []).append(color)
        for pair in _bond_pairs(display, match):
            bond_idx = _bond_index(display, pair)
            if bond_idx is not None:
                bonds.setdefault(bond_idx, []).append(color)
    display.multi_highlights.append((atoms, bonds))


def _apply_highlight(display: RDKitDisplay, rule: Highlight) -> None:
    style = resolve_style(display, rule.style)
    if style is HighlightStyle.LASSO:
        _add_multi(display, ((m, rule.color) for m in rule.matches))
        display.lasso = True
        return
    if style is HighlightStyle.OVERLAY_BALL_AND_STICK:
        _apply_overlay(display, HighlightOverlay(rule.matches, Palette((rule.color,))))
        return

    radius_key = "highlight_atom_radius" if style is HighlightStyle.BALL_AND_STICK else "stick_atom_radius"
    for match in rule.matches:
        for idx in match.atoms:
            display.highlight_atoms[idx] = rule.color
            display.atom_radii[idx] = _setting(display, radius_key)
        for pair in _bond_pairs(display, match):
            bond_idx = _bond_index(display, pair)
            if bond_idx is not None:
                display.highlight_bonds[bond_idx] = rule.color

    # RDKit has one set of highlight options per drawing, so the last rule's style decides them
    options = display.draw_options
    if style is HighlightStyle.COLOR:
        options["continuousHighlight"] = False
        options["fillHighlights"] = False
        options["highlightBondWidthMultiplier"] = int(_setting(display, "color_bond_width_multiplier"))
    else:
        options["continuousHighlight"] = True
        options["fillHighlights"] = True
        options["highlightBondWidthMultiplier"] = int(_setting(display, "highlight_bond_width_multiplier"))


def _apply_overlay(display: RDKitDisplay, rule: HighlightOverlay) -> None:
    colors = rule.palette.cycle()
    _add_multi(display, ((match, next(colors)) for match in rule.matches))


def _apply_bond_colors(display: RDKitDisplay, rule: BondColors) -> None:
    for pair, color in rule.colors.items():
        bond_idx = _bond_index(display, pair)
        if bond_idx is not None:
            display.highlight_bonds[bond_idx] = color
    display.draw_options["continuousHighlight"] = True
    display.draw_options["highlightBondWidthMultiplier"] = max(
        1, round(_setting(display, "overlap_bond_width_multiplier") * rule.width_scale)
    )


def apply_rule(display: RDKitDisplay, rule: DisplayRule) -> None:
    """Record one display rule on *display*.

    :param display: The display to change.
    :param rule: Any display rule from :mod:`cnotebook.core.types`.
    :raises TypeError: For an object that is not a display rule.
    """
    if isinstance(rule, Highlight):
        _apply_highlight(display, rule)
    elif isinstance(rule, HighlightOverlay):
        _apply_overlay(display, rule)
    elif isinstance(rule, BondColors):
        _apply_bond_colors(display, rule)
    elif isinstance(rule, NativeCallback):
        if rule.engine in (None, "rdkit"):
            rule.func(display)
    else:
        raise TypeError(f"Not a display rule: {type(rule).__name__}")


def draw_structure(drawer: rdMolDraw2D.MolDraw2D, display: RDKitDisplay) -> None:
    """Draw the display's molecule and every recorded highlight with one RDKit call.

    :param drawer: A drawer whose options and offset are already set.
    :param display: The display to draw.
    """
    mol = display.mol
    if display.multi_highlights:
        atom_map: dict[int, list[tuple[float, float, float, float]]] = {}
        bond_map: dict[int, list[tuple[float, float, float, float]]] = {}
        for atoms, bonds in display.multi_highlights:
            for idx, colors in atoms.items():
                atom_map.setdefault(idx, []).extend(c.to_floats() for c in colors)
            for idx, colors in bonds.items():
                bond_map.setdefault(idx, []).extend(c.to_floats() for c in colors)
        # Single-colour highlights join the multi-colour call so both survive one drawing
        for idx, color in display.highlight_atoms.items():
            atom_map.setdefault(idx, []).append(color.to_floats())
        for idx, color in display.highlight_bonds.items():
            bond_map.setdefault(idx, []).append(color.to_floats())
        multi_style = rdMolDraw2D.MultiColourHighlightStyle
        drawer.drawOptions().multiColourHighlightStyle = multi_style.Lasso if display.lasso \
            else multi_style.CircleAndLine
        # RDKit's binding accepts only integer line-width multipliers here (probed on 2026.09)
        widths = {idx: round(v) for idx, v in display.bond_width_multipliers.items()}
        drawer.DrawMoleculeWithHighlights(mol, "", atom_map, bond_map, dict(display.atom_radii), widths)
        return

    drawer.DrawMolecule(
        mol,
        highlightAtoms=list(display.highlight_atoms),
        highlightAtomColors={i: c.to_floats() for i, c in display.highlight_atoms.items()},
        highlightAtomRadii=dict(display.atom_radii),
        highlightBonds=list(display.highlight_bonds),
        highlightBondColors={i: c.to_floats() for i, c in display.highlight_bonds.items()},
    )
