"""Display rules applied to an :class:`RDKitDisplay`.

The OpenEye engine draws each highlight as it is added. RDKit draws a molecule and its
highlights in one call with one set of highlight options, so rules here only record what
to draw on the display, and :func:`draw_structure` turns the record into drawing calls at
render time: one call when the rules share their settings, otherwise one per group.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from typing import Any, NamedTuple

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
from cnotebook.engines.rdkit.display import HighlightLayer, RDKitDisplay
from cnotebook.engines.rdkit.style import HIGHLIGHT_OPTIONS, drawn_bond_line_width
from cnotebook.styles import get_style

#: Highlight geometry chosen to approximate OpenEye's look. The ``openeye`` preset's
#: ``engine_overrides["rdkit"]`` replaces any of these after gallery calibration.
HIGHLIGHT_DEFAULTS: dict[str, float] = {
    "highlight_bond_width_multiplier": 8,   # stick and ball-and-stick halo, in bond line widths
    "highlight_atom_radius": 0.3,           # ball-and-stick disc, in bond lengths
    "stick_atom_radius": 0.15,              # stick joints, small enough to read as part of the halo
    "color_bond_width_multiplier": 2,       # color lines, in eighths of the bond line width
    "overlap_bond_width_multiplier": 6,
    "lasso_width_multiplier": 1,            # lasso outline beside bonds, in RDKit's own outline widths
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


def _whole_multiplier(key: str, value: float) -> int:
    """Round a width multiplier to the whole number RDKit's binding accepts, warning once if it was fractional."""
    whole = round(value)
    if value != whole:
        warn_once(f"rdkit-whole-multiplier-{key}-{value}",
                  f"{key} {value} must be a whole number for RDKit's drawing; using {whole}")
    return whole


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


def _drawn_with_label(display: RDKitDisplay, idx: int) -> bool:
    """Whether RDKit draws atom *idx* with a label.

    Follows RDKit's rule as far as it matters here: every atom but carbon is labelled, and
    so is a carbon that is isolated, charged, isotopic, radical, mapped or given a label.
    An index outside the molecule counts as labelled, so it is passed on as before.
    """
    if not 0 <= idx < display.mol.GetNumAtoms():
        return True
    atom = display.mol.GetAtomWithIdx(idx)
    if atom.GetAtomicNum() != 6 or atom.GetDegree() == 0:
        return True
    return bool(atom.GetFormalCharge() or atom.GetIsotope() or atom.GetNumRadicalElectrons()
                or atom.GetAtomMapNum() or atom.HasProp("atomLabel") or atom.HasProp("_displayLabel")
                or idx in display.draw_options.get("atomLabels", {}))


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


_RDKIT_HIGHLIGHT_DEFAULTS: dict[str, Any] = {
    key: getattr(rdMolDraw2D.MolDrawOptions(), key) for key in HIGHLIGHT_OPTIONS
}
"""RDKit's own values of the single-colour highlight options, which multi-colour layers draw with."""


def _fields_key(display: RDKitDisplay) -> str:
    """Fingerprint of the combined highlight fields, which callbacks may change after the rules ran.

    Kept as a repr fingerprint: it is tested and no cost was measured. Revisit if a callback-edited display
    shows up in a profile, or if a failing case needs the layers kept after a callback edit.
    """
    return repr((display.highlight_atoms, display.highlight_bonds, display.atom_radii,
                 display.bond_width_multipliers, display.multi_highlights, display.lasso,
                 [display.draw_options.get(key) for key in HIGHLIGHT_OPTIONS]))


def _check_fields(display: RDKitDisplay) -> None:
    """Give up on the layers for good when a callback changed the combined fields since the last rule.

    The layers cannot hold a callback's change, and a later rule's fingerprint would
    otherwise make them look current again. Before the first rule the fields are expected
    to be empty.
    """
    values = display.draw_options
    if "highlightFieldsKey" in values:
        unchanged = values["highlightFieldsKey"] == _fields_key(display)
    else:
        unchanged = not (display.highlight_atoms or display.highlight_bonds or display.atom_radii
                         or display.bond_width_multipliers or display.multi_highlights or display.lasso)
    if not unchanged:
        values["highlightLayersStale"] = True


def _add_layer(display: RDKitDisplay, layer: HighlightLayer) -> None:
    display.highlight_layers.append(layer)
    display.draw_options["highlightFieldsKey"] = _fields_key(display)


def _add_multi(display: RDKitDisplay, coloured: Iterable[tuple[Match, Color]], style: str) -> None:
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
    if style == "lasso":
        display.lasso = True
    options = {**_RDKIT_HIGHLIGHT_DEFAULTS, "multiColourHighlightStyle": style}
    _add_layer(display, HighlightLayer(
        True, options, {i: list(c) for i, c in atoms.items()}, {i: list(c) for i, c in bonds.items()}))


def _apply_highlight(display: RDKitDisplay, rule: Highlight) -> None:
    style = resolve_style(display, rule.style)
    if style is HighlightStyle.LASSO:
        _add_multi(display, ((m, rule.color) for m in rule.matches), "lasso")
        return
    if style is HighlightStyle.OVERLAY_BALL_AND_STICK:
        _apply_overlay(display, HighlightOverlay(rule.matches, Palette((rule.color,))))
        return

    if style is HighlightStyle.COLOR:
        # OpenEye's color style recolours the matched bonds and atom labels and draws no
        # shapes; RDKit does that with plain (non-continuous) highlighting and no atom circles.
        # OpenEye's lines keep their width at every scale, as a fixed bond stroke does, so
        # RDKit's follow the bond stroke rather than its drawing scale: an unfilled highlight
        # line is the multiplier over 8 bond strokes wide (probed on RDKit 2026.09).
        options: dict[str, Any] = {
            "continuousHighlight": False,
            "fillHighlights": False,
            "highlightBondWidthMultiplier": _whole_multiplier(
                "color_bond_width_multiplier", _setting(display, "color_bond_width_multiplier")),
            "circleAtoms": False,
            "scaleHighlightBondWidth": bool(display.draw_options.get("scaleBondWidth", False)),
        }
        radius = None
    else:
        options = {
            "continuousHighlight": True,
            "fillHighlights": True,
            "highlightBondWidthMultiplier": _whole_multiplier(
                "highlight_bond_width_multiplier", _setting(display, "highlight_bond_width_multiplier")),
            "circleAtoms": True,
            # RDKit's continuous halos come out misshapen unless their width follows its scale.
            "scaleHighlightBondWidth": True,
        }
        radius_key = "highlight_atom_radius" if style is HighlightStyle.BALL_AND_STICK else "stick_atom_radius"
        radius = _setting(display, radius_key)

    layer = HighlightLayer(False, options)
    for match in rule.matches:
        for idx in match.atoms:
            if style is HighlightStyle.COLOR and not _drawn_with_label(display, idx):
                # A highlighted atom also recolours the halves of its unmatched bonds; OpenEye
                # recolours only matched bonds, and a bare carbon has no label to recolour.
                continue
            display.highlight_atoms[idx] = rule.color
            layer.atoms[idx] = [rule.color]
            if radius is not None:
                display.atom_radii[idx] = layer.radii[idx] = radius
        for pair in _bond_pairs(display, match):
            bond_idx = _bond_index(display, pair)
            if bond_idx is not None:
                display.highlight_bonds[bond_idx] = rule.color
                layer.bonds[bond_idx] = [rule.color]
    # The combined fields carry the last rule's options; the layer keeps this rule's own.
    display.draw_options.update(options)
    _add_layer(display, layer)


def _apply_overlay(display: RDKitDisplay, rule: HighlightOverlay) -> None:
    colors = rule.palette.cycle()
    _add_multi(display, ((match, next(colors)) for match in rule.matches), "circle_and_line")


def _apply_bond_colors(display: RDKitDisplay, rule: BondColors) -> None:
    width = max(1, round(_setting(display, "overlap_bond_width_multiplier") * rule.width_scale))
    layer = HighlightLayer(False, {**_RDKIT_HIGHLIGHT_DEFAULTS, "highlightBondWidthMultiplier": width})
    for pair, color in rule.colors.items():
        bond_idx = _bond_index(display, pair)
        if bond_idx is not None:
            display.highlight_bonds[bond_idx] = color
            layer.bonds[bond_idx] = [color]
    display.draw_options["continuousHighlight"] = True
    display.draw_options["highlightBondWidthMultiplier"] = width
    display.draw_options["scaleHighlightBondWidth"] = True
    _add_layer(display, layer)


def apply_rule(display: RDKitDisplay, rule: DisplayRule) -> None:
    """Record one display rule on *display*.

    :param display: The display to change.
    :param rule: Any display rule from :mod:`cnotebook.core.types`.
    :raises TypeError: For an object that is not a display rule.
    """
    if isinstance(rule, (Highlight, HighlightOverlay, BondColors)):
        _check_fields(display)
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


class _Pass(NamedTuple):
    """One RDKit drawing call: its kind, the options it sets and what it highlights."""

    multi: bool
    options: Mapping[str, Any]
    atoms: dict[int, list[Color]]
    bonds: dict[int, list[Color]]
    radii: dict[int, float]


def _layer_passes(display: RDKitDisplay) -> list[_Pass]:
    """One pass per group of layers with equal settings, in rule order; the color pass goes last.

    Empty when a callback changed the combined fields before, between or after the rules,
    so that the fields, not the layers, decide what is drawn.
    """
    values = display.draw_options
    if (not display.highlight_layers or values.get("highlightLayersStale")
            or values.get("highlightFieldsKey") != _fields_key(display)):
        return []
    groups: dict[tuple[bool, tuple[tuple[str, Any], ...]], _Pass] = {}
    for layer in display.highlight_layers:
        key = (layer.multi, tuple(sorted(layer.options.items())))
        group = groups.setdefault(key, _Pass(layer.multi, layer.options, {}, {}, {}))
        for target, source in ((group.atoms, layer.atoms), (group.bonds, layer.bonds)):
            for idx, colors in source.items():
                if layer.multi:
                    target.setdefault(idx, []).extend(colors)
                else:
                    target[idx] = list(colors)
        group.radii.update(layer.radii)
    # Color changes how the structure itself is drawn, so its pass draws the visible structure.
    return sorted(groups.values(), key=lambda p: not p.multi and p.options["continuousHighlight"] is False)


def _field_passes(display: RDKitDisplay) -> list[_Pass]:
    """Passes from the combined fields: the multi-colour highlights below the single-colour ones."""
    passes = []
    if display.multi_highlights:
        atoms: dict[int, list[Color]] = {}
        bonds: dict[int, list[Color]] = {}
        for multi_atoms, multi_bonds in display.multi_highlights:
            for idx, colors in multi_atoms.items():
                atoms.setdefault(idx, []).extend(colors)
            for idx, colors in multi_bonds.items():
                bonds.setdefault(idx, []).extend(colors)
        style = "lasso" if display.lasso else "circle_and_line"
        passes.append(_Pass(True, {"multiColourHighlightStyle": style}, atoms, bonds, dict(display.atom_radii)))
    if display.highlight_atoms or display.highlight_bonds or not passes:
        # The drawer already has draw_options' highlight options, so this pass sets none.
        passes.append(_Pass(
            False, {}, {i: [c] for i, c in display.highlight_atoms.items()},
            {i: [c] for i, c in display.highlight_bonds.items()}, dict(display.atom_radii)))
    return passes


_LASSO_OUTLINE = 0.06
"""Width of RDKit's lasso outline in coordinate units; it has no option (probed on RDKit 2026.09)."""
_LASSO_LINE_OFFSET = 0.75
"""RDKit puts a lasso's lines beside a bond this many atom radii from the bond (probed on RDKit 2026.09)."""
_RDKIT_HIGHLIGHT_RADIUS: float = rdMolDraw2D.MolDrawOptions().highlightRadius


def _lasso_copies(display: RDKitDisplay, drawing: _Pass) -> list[_Pass]:
    """A lasso pass as copies at slightly different radii, whose outlines merge into one wider band.

    RDKit's lasso outline has a fixed width, so a wider outline is drawn as several
    outlines, centred on RDKit's own and less than an outline apart, so that no gap shows.
    The band beside each bond is ``lasso_width_multiplier`` outlines wide; around the atoms
    it is a little wider, because the lines move by less than the radius.

    The several copies are kept on purpose: fewer passes or one wide stroke would change
    how the lasso looks (decision 22).
    """
    if not drawing.multi or drawing.options.get("multiColourHighlightStyle") != "lasso":
        return [drawing]
    spread = (_setting(display, "lasso_width_multiplier") - 1) * _LASSO_OUTLINE / _LASSO_LINE_OFFSET
    if spread <= 0:
        return [drawing]
    steps = math.ceil(spread / (_LASSO_OUTLINE / 2))
    copies = []
    for step in range(steps + 1):
        change = spread * (step / steps - 0.5)
        radii = {idx: drawing.radii.get(idx, _RDKIT_HIGHLIGHT_RADIUS) + change for idx in drawing.atoms}
        copies.append(drawing._replace(radii=radii))
    return copies


def _passes(display: RDKitDisplay) -> list[_Pass]:
    layered = _layer_passes(display)
    passes = layered if len(layered) > 1 else _field_passes(display)
    return [copy for drawing in passes for copy in _lasso_copies(display, drawing)]


def draws_hidden_passes(display: RDKitDisplay, scale: float = 1.0) -> bool:
    """Whether :func:`draw_structure` draws *display*, oversampled by *scale*, in more than one RDKit call."""
    passes = _passes(display)
    stroke = _highlight_stroke(display, drawn_bond_line_width(display.draw_options, scale))
    return len(passes) > 1 or (stroke is not None and _widens_with_stroke(passes[-1], display))


_CLEAR = (0.0, 0.0, 0.0, 0.0)
_STRUCTURE_COLOURS = ("Symbol", "Annotation", "AtomNote", "BondNote", "Query", "VariableAttachment", "Legend")
"""``MolDrawOptions`` colours (``get<Name>Colour``/``set<Name>Colour``) used for structure, not highlights.

Symbol is also the colour of highlighted heteroatom labels in continuous highlighting.
"""


@contextmanager
def _hidden_structure(opts: Any) -> Iterator[None]:
    """Draw the structure fully transparent, so that only the highlight shapes show."""
    palette = opts.getAtomPalette()
    colours = {name: getattr(opts, f"get{name}Colour")() for name in _STRUCTURE_COLOURS}
    opts.setAtomPalette({z: _CLEAR for z in range(-1, 119)})
    for name in _STRUCTURE_COLOURS:
        getattr(opts, f"set{name}Colour")(_CLEAR)
    try:
        yield
    finally:
        opts.setAtomPalette(palette)
        for name, colour in colours.items():
            getattr(opts, f"set{name}Colour")(colour)


def _widens_with_stroke(drawing: _Pass, display: RDKitDisplay) -> bool:
    """Whether RDKit derives this pass's highlight widths from both ``bondLineWidth`` and its scale.

    Single-colour highlights (halos, color lines) are ``bondLineWidth`` times the width
    multiplier, times RDKit's drawing scale under ``scaleHighlightBondWidth``. Lasso
    outlines and circle-and-line shapes depend on the drawing scale alone (probed on RDKit
    2026.09).
    """
    if drawing.multi or not (drawing.atoms or drawing.bonds):
        return False
    return bool(drawing.options.get("scaleHighlightBondWidth",
                                    display.draw_options.get("scaleHighlightBondWidth", True)))


def _highlight_stroke(display: RDKitDisplay, drawer_stroke: float) -> float | None:
    """The ``bondLineWidth`` to draw scale-following highlights from, when it is not the drawer's.

    Those are the highlights :func:`_widens_with_stroke` names (halos, bond colours). Their
    stroke is the logical one, which RDKit's drawing scale then oversamples, or under bond
    width scaling the style's own width (``unscaledBondLineWidth``).
    """
    values = display.draw_options
    logical = float(values.get("unscaledBondLineWidth", values.get("bondLineWidth", drawer_stroke)))
    return logical if drawer_stroke != logical else None


def _draw_pass(drawer: rdMolDraw2D.MolDraw2D, display: RDKitDisplay, drawing: _Pass, *,
               highlight_stroke: float | None = None, clear_highlights: bool = False) -> None:
    """Draw one pass.

    :param highlight_stroke: ``bondLineWidth`` to derive the pass's highlight widths from,
        when it differs from the structure's stroke.
    :param clear_highlights: Draw the highlights fully transparent: the pass then lays out
        and colours the structure as it would with them, and shows none of them.
    """
    opts = drawer.drawOptions()
    for key, value in drawing.options.items():
        if key == "multiColourHighlightStyle":
            multi_style = rdMolDraw2D.MultiColourHighlightStyle
            opts.multiColourHighlightStyle = multi_style.Lasso if value == "lasso" else multi_style.CircleAndLine
        else:
            setattr(opts, key, value)

    def paint(colors: list[Color]) -> tuple[float, ...]:
        return _CLEAR if clear_highlights else colors[-1].to_floats()

    if drawing.multi:
        # RDKit's binding accepts only integer line-width multipliers here (probed on 2026.09)
        widths = {idx: _whole_multiplier("bond_width_multipliers", v)
                  for idx, v in display.bond_width_multipliers.items()}
        drawer.DrawMoleculeWithHighlights(
            display.mol, "",
            {i: [_CLEAR if clear_highlights else c.to_floats() for c in colors] for i, colors in drawing.atoms.items()},
            {i: [_CLEAR if clear_highlights else c.to_floats() for c in colors] for i, colors in drawing.bonds.items()},
            dict(drawing.radii), widths)
        return
    stroke = opts.bondLineWidth
    if highlight_stroke is not None:
        # rdkit-stubs types these property setters as (*args, **kwargs), so mypy rejects a plain assignment.
        opts.bondLineWidth = highlight_stroke  # type: ignore[assignment]
    try:
        drawer.DrawMolecule(
            display.mol,
            highlightAtoms=list(drawing.atoms),
            highlightAtomColors={i: paint(colors) for i, colors in drawing.atoms.items()},
            highlightAtomRadii=dict(drawing.radii),
            highlightBonds=list(drawing.bonds),
            highlightBondColors={i: paint(colors) for i, colors in drawing.bonds.items()},
        )
    finally:
        opts.bondLineWidth = stroke


_LASSO_STEP = 0.15
"""Coordinate units by which each further lasso colour on an atom widens its ring (probed on RDKit 2026.09)."""


def _is_color(drawing: _Pass, display: RDKitDisplay) -> bool:
    if drawing.multi:
        return False
    return drawing.options.get("continuousHighlight", display.draw_options.get("continuousHighlight")) is False


def _fit_highlights(drawer: rdMolDraw2D.MolDraw2D, display: RDKitDisplay, passes: list[_Pass],
                    scratch: Callable[[], rdMolDraw2D.MolDraw2D], highlight_stroke: float | None = None) -> None:
    """Scale and place the structure so that every pass's highlights fit the panel.

    The passes leave highlights out of RDKit's fit, so that all of them place the structure
    alike. A trial drawing gives the scale and place one drawing would use; the passes then
    draw at that bond length, moved by whole pixels to that place. For several passes the
    trial draws all highlight shapes together, as circles and lines in one call. A single
    pass, split only because its highlights take another stroke, is its own trial, so it
    lands where RDKit puts it when drawn in one call.

    :param highlight_stroke: The ``bondLineWidth`` the passes derive their highlight widths
        from, when it is not the drawer's.
    """
    opts = drawer.drawOptions()
    default_radius = opts.highlightRadius
    radii: dict[int, float] = {}
    widths: dict[int, int] = {}
    for drawing in passes if len(passes) > 1 else []:
        if _is_color(drawing, display):
            continue  # color draws within the structure's own outline
        lasso = drawing.multi and drawing.options.get("multiColourHighlightStyle") == "lasso"
        for idx, colors in drawing.atoms.items():
            reach = drawing.radii.get(idx, default_radius)
            if lasso:
                reach += _LASSO_STEP * (len(colors) - 1)
            radii[idx] = max(radii.get(idx, 0.0), reach)
        width = int(drawing.options.get("highlightBondWidthMultiplier", opts.highlightBondWidthMultiplier))
        for idx in drawing.bonds:
            widths[idx] = max(widths.get(idx, 1), width)
    mol = display.mol
    conf = mol.GetConformer() if mol.GetNumConformers() else None
    if conf is None or not (radii or widths or len(passes) == 1) or mol.GetNumAtoms() < 2:
        return
    positions = [conf.GetAtomPosition(i) for i in range(mol.GetNumAtoms())]
    far = max(range(1, len(positions)), key=lambda i: (positions[i] - positions[0]).Length())
    span = (positions[far] - positions[0]).Length()
    if span < 1e-6:
        return

    trial = scratch()
    if len(passes) == 1:
        _draw_pass(trial, display, passes[0], highlight_stroke=highlight_stroke)
    else:
        trial.drawOptions().multiColourHighlightStyle = rdMolDraw2D.MultiColourHighlightStyle.CircleAndLine
        if highlight_stroke is not None:
            # rdkit-stubs types these property setters as (*args, **kwargs), so mypy rejects a plain assignment.
            trial.drawOptions().bondLineWidth = highlight_stroke  # type: ignore[assignment]
        black = (0.0, 0.0, 0.0, 1.0)
        trial.DrawMoleculeWithHighlights(
            mol, "", {i: [black] for i in radii}, {i: [black] for i in widths}, radii, widths)
    fitted = [trial.GetDrawCoords(i) for i in range(mol.GetNumAtoms())]
    bond_length = (fitted[far] - fitted[0]).Length() / span

    plain = scratch()
    plain.drawOptions().fixedBondLength = min(plain.drawOptions().fixedBondLength, bond_length)
    plain.DrawMolecule(mol)
    placed = [plain.GetDrawCoords(i) for i in range(mol.GetNumAtoms())]
    shift_x = round(sum(f.x - q.x for f, q in zip(fitted, placed)) / len(fitted))
    shift_y = round(sum(f.y - q.y for f, q in zip(fitted, placed)) / len(fitted))

    opts.fixedBondLength = plain.drawOptions().fixedBondLength
    offset = drawer.Offset()
    drawer.SetOffset(round(offset.x) + shift_x, round(offset.y) + shift_y)


def draw_structure(drawer: rdMolDraw2D.MolDraw2D, display: RDKitDisplay,
                   scratch: Callable[[], rdMolDraw2D.MolDraw2D] | None = None) -> None:
    """Draw the display's molecule and every recorded highlight.

    RDKit has one set of highlight options per call, so rules whose settings differ are
    drawn by separate calls into the same drawer: color, stick and ball-and-stick (which
    share one call), bond colours of each width, overlay, and lasso. Every call but the last
    draws the structure fully transparent, so only its highlight shapes show; the last call
    draws the visible structure on top. The color group draws last, because it recolours
    the structure itself. Every style keeps its own look in a mixture.

    The calls leave highlights out of RDKit's fit, so that all of them place the structure
    alike. With *scratch*, the structure is then scaled and placed so that the highlights of
    all calls fit, close to (within a pixel of) where one call would put it.

    An oversampled drawing (a PNG at a device pixel ratio above 1 with a fixed stroke)
    draws halos and color lines from the logical stroke, below the visible structure, so
    that they grow with the oversampling as the rest of the drawing does. Under bond width
    scaling, halos are drawn from the style's own bond width in the same way, so that they
    keep the width they have with scaling off, close to OpenEye's.

    When a callback changes the combined highlight fields (``highlight_atoms`` and the
    others) before, between or after the rules, the display is drawn from those fields
    instead, so that the callback's change stays and later rules add to it: the
    multi-colour highlights (all lasso when any rule was a lasso) below the single-colour
    ones, which take the options of the last single-colour rule.

    :param drawer: A drawer whose options and offset are already set.
    :param display: The display to draw.
    :param scratch: Makes a fresh drawer like *drawer* (same size, panel and options, no
        offset) for trial drawings.
    """
    passes = _passes(display)
    opts = drawer.drawOptions()
    # An oversampled PNG widens a fixed stroke by the oversampling, and RDKit's drawing scale
    # grows by it too; highlight widths derived from both would grow by its square. Those
    # highlights are drawn from the logical stroke instead, which RDKit's scale then widens
    # exactly as much as the rest of the drawing. Bond width scaling already narrows or
    # widens the stroke with the scale, so they are drawn from the style's width then.
    highlight_stroke = _highlight_stroke(display, opts.bondLineWidth)
    # The last pass draws the visible structure. When its highlights need the logical stroke,
    # they are drawn in a pass below it, and the pass itself draws them transparent.
    split = highlight_stroke is not None and _widens_with_stroke(passes[-1], display)
    if len(passes) > 1 or split:
        opts.drawingExtentsInclude = rdMolDraw2D.DrawElement(int(rdMolDraw2D.ALL) & ~int(rdMolDraw2D.HIGHLIGHTS))
        if scratch is not None:
            _fit_highlights(drawer, display, passes, scratch, highlight_stroke)
        with _hidden_structure(opts):
            for drawing in passes if split else passes[:-1]:
                _draw_pass(drawer, display, drawing,
                           highlight_stroke=highlight_stroke if _widens_with_stroke(drawing, display) else None)
    _draw_pass(drawer, display, passes[-1], clear_highlights=split)


_SVG_ELEMENT = re.compile(r"<(?:path|ellipse|polygon|polyline|line|circle|rect)\b[^>]*/>\n?|<text\b[^>]*>[^<]*</text>\n?")
_SVG_PAINT = re.compile(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?\b")


def remove_hidden_elements(svg: str) -> str:
    """Remove the SVG elements whose every colour is fully transparent.

    These are the copies of the structure that :func:`draw_structure` draws below the
    visible one; they show nothing, and leaving them in would put every bond and label in
    the SVG more than once.

    :param svg: SVG text written by RDKit.
    :returns: The SVG without those elements.
    """
    def keep(element: re.Match[str]) -> str:
        paints = _SVG_PAINT.findall(element.group(0))
        if paints and all(len(paint) == 9 and paint.endswith("00") for paint in paints):
            return ""
        return element.group(0)

    return _SVG_ELEMENT.sub(keep, svg)
