"""Sizing and display construction for the RDKit engine."""

from __future__ import annotations

import math
import re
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


def measure_structure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> tuple[float, float]:
    """Width and height of the drawn structure, labels included, without margins.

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
    for element in _PATH.findall(drawer.GetDrawingText()):
        data = _PATH_DATA.search(element)
        if data is None:
            continue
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
        return 1.0, 1.0
    return _axis_extent(*xs, values), _axis_extent(*ys, values)


def _axis_extent(centre: list[float], ink: list[float], values: dict[str, Any]) -> float:
    if max(centre) - min(centre) < _FLAT_SPAN:
        return float(math.ceil(max(2.0 * values["fixedBondLength"], max(ink) - min(ink), 1.0)))
    return float(math.ceil(max(ink) - min(ink)))


def _fit(natural_w: float, natural_h: float, width: float, height: float) -> tuple[float, float]:
    if width and height:
        return width, height
    if width:
        return width, width * natural_h / natural_w
    if height:
        return height * natural_w / natural_h, height
    return natural_w, natural_h


def layout(mol: Chem.Mol, style: Style, ctx: CNotebookContext, *, bond_px: float | None,
           width: float, height: float, has_title: bool,
           margin: float | None = None) -> tuple[float, float, float]:
    """Canvas width, canvas height and bond length in pixels, following the 4.x rules.

    Fixed scale (*bond_px* given): the canvas fits the structure unless *width* or
    *height* is set. Auto scale (*bond_px* ``None``): the structure fills the canvas,
    and min/max sizes apply as in 4.x ``create_molecule_display``.

    :param margin: Margin per side in percent of the canvas dimension; ``style.margin`` when
        ``None``. Clamped to :data:`~cnotebook.styles.MARGIN_RANGE`.
    """
    title_fraction = title_height_percent(style) / 100 if has_title else 0.0
    usable = 1 - 2 * margin_fraction(style, margin)
    font = font_path()
    extra = float(style.engine_overrides.get("rdkit", {}).get("canvas_extra_px", 0.0))

    def natural(bpx: float) -> tuple[float, float, float, float]:
        extent_w, extent_h = measure_structure(mol, draw_options_for(style, ctx, mol, bond_px=bpx), font)
        canvas_w = math.ceil((extent_w + extra) / usable)
        panel_h = (extent_h + extra) / usable
        canvas_h = math.ceil(panel_h / (1 - title_fraction)) if title_fraction else math.ceil(panel_h)
        return canvas_w, canvas_h, extent_w, extent_h

    if bond_px is not None:
        natural_w, natural_h, _, _ = natural(bond_px)
        return (width or natural_w), (height or natural_h), bond_px

    # Assumption: OpenEye's AutoScale with no requested size draws at the style's bond
    # length, validate via the Task 19 canvas metric under auto_scale.
    reference = style.bond_length
    natural_w, natural_h, extent_w, extent_h = natural(reference)
    w, h = _fit(natural_w, natural_h, width, height)
    needs_min_w = width == 0 and ctx.min_width is not None and w < ctx.min_width
    needs_min_h = height == 0 and ctx.min_height is not None and h < ctx.min_height
    if needs_min_w or needs_min_h:
        w, h = _fit(natural_w, natural_h,
                    (ctx.min_width or 0) if needs_min_w else width,
                    (ctx.min_height or 0) if needs_min_h else height)
    if ctx.max_width is not None and w > ctx.max_width:
        w, h = _fit(natural_w, natural_h, ctx.max_width, 0)
    elif ctx.max_height is not None and h > ctx.max_height:
        w, h = _fit(natural_w, natural_h, 0, ctx.max_height)
    inner_w = max(1.0, w * usable - extra)
    inner_h = max(1.0, h * (1 - title_fraction) * usable - extra)
    factor = min(inner_w / max(extent_w, 1.0), inner_h / max(extent_h, 1.0))
    return w, h, reference * factor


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
