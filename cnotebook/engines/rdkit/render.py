"""Sizing and display construction for the RDKit engine."""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D

from cnotebook.core.errors import warn_once
from cnotebook.engines.rdkit.display import RDKitDisplay
from cnotebook.engines.rdkit.fonts import font_path
from cnotebook.engines.rdkit.molecules import title as mol_title
from cnotebook.engines.rdkit.style import apply_draw_options, draw_options_for, title_font_px, title_height_percent
from cnotebook.styles import MARGIN_RANGE, Style

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext


_PATH = re.compile(r"<path\b([^>]*)>")
_PATH_DATA = re.compile(r"\bd='([^']*)'")
_STROKE_WIDTH = re.compile(r"stroke-width:\s*(\d+(?:\.\d+)?)px")
_PATH_POINT = re.compile(r"(-?\d+(?:\.\d+)?)[ ,](-?\d+(?:\.\d+)?)")
_MEASURE_CANVAS = 4000
"""Side of the scratch canvas; fixed bond lengths are not drawn to scale on an auto-sized canvas."""
_FLAT_SPAN = 0.2
"""Path span in pixels below which an axis counts as flat.

RDKit treats a range under 1e-4 coordinate units as flat; the SVG gives coordinates to
0.1 px, so such an axis reads as 0.0 or 0.1 px wide.
"""
_MIN_STRUCTURE_PX = 50
"""Side of the structure area (inside the margins) of OpenEye's square minimum canvas."""
_MIN_CANVAS_PX = 50
"""OpenEye's minimum for a free canvas side of a decorated molecule, title band included."""
_GLYPH_CLASS = re.compile(r"\bclass='atom-\d+'")
_MULTIPLE = (Chem.BondType.DOUBLE, Chem.BondType.TRIPLE)


def measure_structure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> tuple[float, float]:
    """Width and height of the drawn structure, labels included, without margins.

    See :func:`_measure`, which also reports whether atom labels were drawn.
    """
    width, height, _labels = _measure(mol, values, font_file)
    return width, height


def _measure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> tuple[float, float, bool]:
    """Width and height of the drawn structure, and whether any atom label was drawn.

    RDKit ignores ``fixedBondLength`` when it sizes the canvas itself (width and height
    of -1), so the molecule is drawn on a large scratch canvas and the extent is read
    from the path coordinates, which include the label glyphs. Each stroked path is
    widened by half its drawn stroke width on every side, so the bonds' ink is inside
    the extent.

    An axis along which nothing extends (the bond of a horizontal ``CC``) measures
    2 coordinate units: RDKit gives such an axis that range when it fits the drawing to
    the panel, so a thinner panel would make it shrink the whole molecule.
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(_MEASURE_CANVAS, _MEASURE_CANVAS)
    apply_draw_options(drawer.drawOptions(), values, scale=1.0, font_file=font_file)
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    # Per axis: (centre line, ink) coordinates, the ink widened by half the stroke.
    xs: tuple[list[float], list[float]] = ([], [])
    ys: tuple[list[float], list[float]] = ([], [])
    labels = False
    for element in _PATH.findall(drawer.GetDrawingText()):
        data = _PATH_DATA.search(element)
        if data is None:
            continue
        labels = labels or bool(_GLYPH_CLASS.search(element))
        # NaN coordinates would be skipped by _PATH_POINT and measure as an empty
        # drawing; prepare_2d should never let them through, so fail loudly instead.
        if re.search(r"nan|inf", data.group(1), re.IGNORECASE):
            raise ValueError("RDKit drew the molecule with non-finite coordinates; "
                             "prepare it with prepare_2d before rendering")
        # Read from the drawing, not the snapshot: with scaleBondWidth RDKit derives the
        # width from its drawing scale. Label glyphs are filled, not stroked.
        stroke = _STROKE_WIDTH.search(element)
        half = float(stroke.group(1)) / 2 if stroke and "stroke:none" not in element else 0.0
        for x, y in _PATH_POINT.findall(data.group(1)):
            for axis, value in ((xs, float(x)), (ys, float(y))):
                axis[0].append(value)
                axis[1].extend((value - half, value + half))
    if not xs[0]:
        return 1.0, 1.0, labels
    return _axis_extent(*xs, values), _axis_extent(*ys, values), labels


def _axis_extent(centre: list[float], ink: list[float], values: dict[str, Any]) -> float:
    if max(centre) - min(centre) < _FLAT_SPAN:
        return float(math.ceil(max(2.0 * values["fixedBondLength"], max(ink) - min(ink), 1.0)))
    return float(math.ceil(max(ink) - min(ink)))


def _fill_side(extent: Callable[[float], float], reference: float, room: float) -> float:
    """The bond length at which the structure's *extent* along one axis fills *room* pixels.

    The extent is not proportional to the bond length (the stroke width is fixed and
    label fonts are whole pixels), so scaling the natural size by the requested side
    gives the wrong other side for small or labelled molecules. A few secant steps on the
    measured extent find the bond length instead; the result never overfills *room*.
    """
    b0, e0 = reference, extent(reference)
    b1 = reference * room / max(e0, 1.0)
    for _ in range(4):
        e1 = extent(b1)
        if abs(e1 - room) < 0.5 or e1 == e0:
            break
        b0, e0, b1 = b1, e1, max(1e-3, b1 + (room - e1) * (b1 - b0) / (e1 - e0))
    e1 = extent(b1)
    return b1 * room / e1 if e1 > room else b1


def _flat_axes(mol: Chem.Mol) -> tuple[bool, bool]:
    """Whether the atoms' x and y coordinates each span less than RDKit's 1e-4 unit threshold."""
    if mol.GetNumConformers() == 0 or mol.GetNumAtoms() == 0:
        return True, True
    positions = mol.GetConformer().GetPositions()
    spans = positions[:, :2].max(axis=0) - positions[:, :2].min(axis=0)
    return bool(spans[0] < 1e-4), bool(spans[1] < 1e-4)


def _has_chain_multiple_bond(mol: Chem.Mol) -> bool:
    """True when a double or triple bond lies outside every ring."""
    if not any(bond.GetBondType() in _MULTIPLE for bond in mol.GetBonds()):
        return False
    work = Chem.Mol(mol)
    Chem.FastFindRings(work)
    return any(bond.GetBondType() in _MULTIPLE and not bond.IsInRing() for bond in work.GetBonds())


def _minimum_canvas(natural_w: float, natural_h: float, natural_panel_h: float, *, free_w: bool,
                    free_h: bool, decorated: bool, usable: float, title_fraction: float) -> tuple[float, float]:
    """OpenEye's minimum canvas for a structure that measures *natural_w* by *natural_h*.

    Probed on OpenEye 2026.1 (Task 57). With both sides free, a small structure gets a
    square canvas whose structure area is :data:`_MIN_STRUCTURE_PX` (56 px at 5%
    margins), plus the title band. Otherwise a free side is at least
    :data:`_MIN_CANVAS_PX`, title band included, for a decorated molecule (atom labels,
    or a double or triple bond outside a ring), and at least the square's side for an
    undecorated one when both sides are free. With one side set, an undecorated
    molecule keeps its natural size.

    OpenEye switches a small decorated molecule from the square to the 50-pixel
    minimum as its scale grows, at a point that depends on its own label boxes, which
    RDKit cannot measure: at OpenEye's switch scales RDKit's label glyphs measure 19x11 px
    for HF, 41x24 for CH4 and 15x18 for U (Task 57 fix round 1). The rule here switches
    once the width reaches 50 pixels while the height is below 50, which matches the
    probe molecules and the parity corpus at the default size except n-methylpyridinium.

    :param natural_panel_h: The natural height without the title band.
    """
    square = math.ceil(_MIN_STRUCTURE_PX / usable)
    square_h = math.ceil(square / (1 - title_fraction)) if title_fraction else square
    if free_w and free_h:
        small = natural_w < square and natural_panel_h < square
        width_led = decorated and natural_w >= _MIN_CANVAS_PX and natural_panel_h < _MIN_CANVAS_PX
        if small and not width_led:
            return square, square_h
        if not decorated:
            return max(natural_w, square), max(natural_h, square_h)
    if not decorated:
        return natural_w, natural_h
    return (max(natural_w, _MIN_CANVAS_PX) if free_w else natural_w,
            max(natural_h, _MIN_CANVAS_PX) if free_h else natural_h)


def layout(mol: Chem.Mol, style: Style, ctx: CNotebookContext, *, bond_px: float | None,
           width: float, height: float, has_title: bool,
           margin: float | None = None) -> tuple[float, float, float]:
    """Canvas width, canvas height and bond length in pixels, following the 4.x rules.

    Fixed scale (*bond_px* given): the canvas fits the structure unless *width* or
    *height* is set. Auto scale (*bond_px* ``None``): the structure fills the canvas,
    and min/max sizes apply as in 4.x ``create_molecule_display``. A canvas side that
    nothing set gets OpenEye's minimum (:func:`_minimum_canvas`); the bond length stays
    and RDKit centres the structure in the larger panel. Under auto scale the min/max
    sizes are compared with that floored canvas, and a limit rebuilds the canvas with
    the limited side set, so a maximum below the floor is honoured and a minimum below
    it changes nothing, as on OpenEye.

    :param margin: Margin per side in percent of the canvas dimension; ``style.margin`` when
        ``None``. Clamped to :data:`~cnotebook.styles.MARGIN_RANGE`.
    """
    title_fraction = title_height_percent(style) / 100 if has_title else 0.0
    usable = 1 - 2 * margin_fraction(style, margin)
    font = font_path()
    extra = float(style.engine_overrides.get("rdkit", {}).get("canvas_extra_px", 0.0))
    extents: dict[float, tuple[float, float, bool]] = {}

    def extent(bpx: float) -> tuple[float, float, bool]:
        if bpx not in extents:
            extents[bpx] = _measure(mol, draw_options_for(style, ctx, mol, bond_px=bpx), font)
        return extents[bpx]

    def inner(w: float, h: float) -> tuple[float, float]:
        """The room a *w* by *h* canvas leaves for the structure's extent."""
        return max(1.0, w * usable - extra), max(1.0, h * (1 - title_fraction) * usable - extra)

    def natural(bpx: float, *, free_w: bool = True, free_h: bool = True) -> tuple[float, float]:
        """The canvas that fits the structure at *bpx*, raised to OpenEye's minimum on free sides."""
        extent_w, extent_h, labels = extent(bpx)
        canvas_w = math.ceil((extent_w + extra) / usable)
        panel_h = (extent_h + extra) / usable
        canvas_h = math.ceil(panel_h / (1 - title_fraction)) if title_fraction else math.ceil(panel_h)
        return _minimum_canvas(canvas_w, canvas_h, math.ceil(panel_h), free_w=free_w, free_h=free_h,
                               decorated=labels or _has_chain_multiple_bond(mol), usable=usable,
                               title_fraction=title_fraction)

    if bond_px is not None:
        if width and height:
            return width, height, bond_px
        w, h = natural(bond_px, free_w=not width, free_h=not height)
        return (width or w), (height or h), bond_px

    # OpenEye's AutoScale with no requested size draws at the style's bond length.
    reference = style.bond_length
    flat = _flat_axes(mol)

    def fit_extent(bpx: float, axis: int) -> float:
        # OpenEye fits an axis along which no atoms spread (ethane's height, methane's
        # width and height) as one bond length; RDKit fits an unlabelled one as two,
        # which the measured extent already holds.
        measured = extent(bpx)[axis]
        return max(measured, bpx) if flat[axis] else measured

    def autoscaled(set_w: float, set_h: float) -> tuple[float, float, float]:
        """Canvas and bond length of OpenEye's AutoScale display for the requested sides.

        Both sides set: the structure fills the canvas. One side set: the structure fills
        that side and the other side fits it, with OpenEye's minimum. Neither: the
        default bond length and OpenEye's minimum canvas, in which RDKit centres the
        structure.
        """
        if set_w and set_h:
            extent_w, extent_h, _labels = extent(reference)
            room_w, room_h = inner(set_w, set_h)
            return set_w, set_h, reference * min(room_w / max(extent_w, 1.0), room_h / max(extent_h, 1.0))
        if not set_w and not set_h:
            return (*natural(reference), reference)
        axis = 0 if set_w else 1
        bpx = _fill_side(lambda b: fit_extent(b, axis), reference, inner(set_w, set_h)[axis])
        w, h = natural(bpx, free_w=not set_w, free_h=not set_h)
        return (set_w or w), (set_h or h), bpx

    # 4.x create_molecule_display: the minimum and maximum compare against the display
    # OpenEye built, minimum canvas included, and a limit rebuilds it with that side set.
    w, h, bpx = autoscaled(width, height)
    needs_min_w = width == 0 and ctx.min_width is not None and w < ctx.min_width
    needs_min_h = height == 0 and ctx.min_height is not None and h < ctx.min_height
    if needs_min_w or needs_min_h:
        w, h, bpx = autoscaled((ctx.min_width or 0) if needs_min_w else width,
                               (ctx.min_height or 0) if needs_min_h else height)
    if ctx.max_width is not None and w > ctx.max_width:
        w, h, bpx = autoscaled(ctx.max_width, 0)
    elif ctx.max_height is not None and h > ctx.max_height:
        w, h, bpx = autoscaled(0, ctx.max_height)
    return w, h, bpx


def margin_fraction(style: Style, margin: float | None) -> float:
    """The per-side margin as a fraction, clamped to :data:`~cnotebook.styles.MARGIN_RANGE`.

    Warns once when the percentage was outside the range.
    """
    percent = style.margin if margin is None else margin
    low, high = MARGIN_RANGE
    bounded = min(max(percent, low), high)
    if bounded != percent:
        warn_once(
            f"rdkit-style-margin-{style.name}-{percent}",
            f"Style {style.name!r}: margin {percent} is outside the {low} to "
            f"{high} percent range supported; using {bounded}",
        )
    return bounded / 100


def make_display(depiction: Any, ctx: CNotebookContext, style: Style | None, *,
                 width: float | None = None, height: float | None = None,
                 scale: float | None = None, hide_title: bool = False,
                 margin: float | None = None) -> RDKitDisplay:
    """Build the :class:`RDKitDisplay` for a depiction.

    :param depiction: The depiction; ``depiction.mol`` is the prepared copy.
    :param ctx: Render context.
    :param style: Style to draw with; the context's style when ``None``.
    :param width: Canvas width override; ``ctx.width`` when ``None``.
    :param height: Canvas height override; ``ctx.height`` when ``None``.
    :param scale: Bond length in pixels; overrides ``structure_scale`` and ``auto_scale``.
    :param hide_title: Draw no title regardless of the context.
    :param margin: Margin per side in percent of the canvas, replacing ``style.margin``.
    :returns: The display.
    """
    style = style if style is not None else ctx.resolved_style
    mol = depiction.mol
    title = mol_title(mol) if ctx.title and not hide_title and style.title_location != "hidden" else ""
    if scale is not None:
        bond_px: float | None = scale
    elif ctx.auto_scale:
        bond_px = None
    else:
        bond_px = style.bond_length * ctx.structure_scale
    w, h, used = layout(
        mol, style, ctx, bond_px=bond_px,
        width=ctx.width if width is None else width,
        height=ctx.height if height is None else height,
        has_title=bool(title), margin=margin,
    )
    values = draw_options_for(style, ctx, mol, bond_px=used)
    values["titleBand"] = h * title_height_percent(style) / 100 if title else 0.0
    fraction = margin_fraction(style, margin)
    values["marginX"] = w * fraction
    values["marginY"] = (h - values["titleBand"]) * fraction
    values["titleFontSize"] = title_font_px(style, ctx, h)
    return RDKitDisplay(
        mol=mol, width=w, height=h, draw_options=values, title=title,
        title_location=style.title_location if title else "hidden",
        style_name=style.name, font_file=font_path(), bond_px=used,
    )
