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
from cnotebook.engines.rdkit.style import apply_draw_options, draw_options_for, title_font_px
from cnotebook.styles import Style

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext


_PATH_POINT = re.compile(r"(-?\d+(?:\.\d+)?)[ ,](-?\d+(?:\.\d+)?)")
_MEASURE_CANVAS = 4000
# OpenEye's SetMargins accepts 2.5 to 50 percent, so RDKit uses the same range. At 50 no
# drawing area is left (OpenEye itself crashes or builds absurd canvases from about 45), so
# the effective fraction is capped just below one half to keep the structure area positive.
_MIN_MARGIN = 2.5
_MAX_MARGIN = 50.0
_MAX_MARGIN_FRACTION = 0.49
# OpenEye's SetTitleHeight accepts at most 25 percent and ignores larger values; clamping to
# that ceiling keeps the structure area positive.
_MAX_TITLE_HEIGHT = 25.0
"""Side of the scratch canvas; fixed bond lengths are not drawn to scale on an auto-sized canvas."""


def measure_structure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> tuple[float, float]:
    """Width and height of the drawn structure, labels included, without margins.

    RDKit ignores ``fixedBondLength`` when it sizes the canvas itself (width and height
    of -1), so the molecule is drawn on a large scratch canvas and the extent is read
    from the path coordinates, which include the label glyphs.
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(_MEASURE_CANVAS, _MEASURE_CANVAS)
    apply_draw_options(drawer.drawOptions(), values, scale=1.0, font_file=font_file)
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    xs: list[float] = []
    ys: list[float] = []
    for path in re.findall(r"<path[^>]* d='([^']*)'", drawer.GetDrawingText()):
        for x, y in _PATH_POINT.findall(path):
            xs.append(float(x))
            ys.append(float(y))
    if not xs:
        return 1.0, 1.0
    return float(math.ceil(max(xs) - min(xs))), float(math.ceil(max(ys) - min(ys)))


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
        ``None``. Clamped to OpenEye's 2.5 to 50 percent range.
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
    """The per-side margin as a fraction, bounded as OpenEye bounds it.

    The percentage is clamped to 2.5 to 50 (warning once when it was outside) and the
    fraction is capped below one half so the structure keeps a positive area.
    """
    percent = style.margin if margin is None else margin
    bounded = min(max(percent, _MIN_MARGIN), _MAX_MARGIN)
    if bounded != percent:
        warn_once(
            f"rdkit-style-margin-{style.name}-{percent}",
            f"Style {style.name!r}: margin {percent} is outside the {_MIN_MARGIN} to "
            f"{_MAX_MARGIN} percent range supported; using {bounded}",
        )
    return min(bounded / 100, _MAX_MARGIN_FRACTION)


def title_height_percent(style: Style) -> float:
    """The title band height in percent, clamped to OpenEye's ceiling (warning once)."""
    if style.title_height > _MAX_TITLE_HEIGHT:
        warn_once(
            f"rdkit-style-title_height-{style.name}-{style.title_height}",
            f"Style {style.name!r}: title_height {style.title_height} is above the "
            f"{_MAX_TITLE_HEIGHT} percent OpenEye supports; using {_MAX_TITLE_HEIGHT}",
        )
        return _MAX_TITLE_HEIGHT
    return style.title_height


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
