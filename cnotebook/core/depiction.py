"""Generic depiction primitives for classification results.

Domain-agnostic: these functions take only molecules of either engine and plain-data
tuples, never any consumer's domain types, so they are reusable across the whole
filtering/alerting surface and testable with hand-built tuples.
"""
from __future__ import annotations

import logging
from typing import Any

from cnotebook.core.context import CNotebookContext, cnotebook_context
from cnotebook.core.helpers import escape_html
from cnotebook.core.render import Depiction, create_img_tag, image_to_html, make_depiction, molecule_image
from cnotebook.core.types import (
    Color,
    Highlight,
    HighlightStyle,
    RenderedImage,
)
from cnotebook.engines import Engine, default_engine, find_molecule_engine
from cnotebook.styles import Style

log = logging.getLogger("cnotebook")

#: (label, colour-or-None, atom-index match tuples) for one highlightable alert. The colour
#: is anything :meth:`Color.parse` accepts, including an ``oechem.OEColor``.
AlertGroup = tuple[str, Any, tuple[tuple[int, ...], ...]]
#: (label, YES/NO answer, detail) for one decision step.
PathStep = tuple[str, bool, str]
#: (name, colour-or-None, description) for an outcome badge.
Terminal = tuple[str, Any, str]

# oechem.OEBlack and oechem.OEDarkBlue, the 4.x text colours
_BLACK = Color(0, 0, 0)


def _resolve_ctx(ctx: CNotebookContext | None) -> CNotebookContext:
    return ctx if ctx is not None else cnotebook_context.get()


def _require_engine(mol: Any) -> Engine:
    engine = find_molecule_engine(mol)
    if engine is None:
        raise TypeError(f"Expected a molecule, got {type(mol).__name__}")
    return engine


def _alert_rules(engine: Engine, mol: Any, groups: list[AlertGroup], style: HighlightStyle,
                 palette_from: Style) -> tuple[Highlight, ...]:
    """One highlight per alert group with matches.

    ``None`` colours take *palette_from*'s contrast palette in order, then its highlight colour.
    """
    colors = iter(palette_from.contrast_palette)
    rules = []
    for _label, color, matches in groups:
        if not matches:
            continue
        resolved = Color.parse(color) if color is not None else next(colors, palette_from.highlight_color)
        rules.append(Highlight(
            matches=tuple(engine.match_from_atoms(mol, match) for match in matches),
            color=resolved, style=style,
        ))
    return tuple(rules)


def _beyond_limit(engine: Engine, mol: Any, ctx: CNotebookContext) -> bool:
    return ctx.max_heavy_atoms is not None and engine.heavy_atom_count(mol) > ctx.max_heavy_atoms


def highlight_alerts(
    mol: Any,
    groups: list[AlertGroup],
    *,
    style: str = "ball_and_stick",
    ctx: CNotebookContext | None = None,
) -> RenderedImage:
    """Render a molecule with each alert group's atoms highlighted.

    Each group is highlighted in its own colour (taken in order from the style's
    ``contrast_palette`` when the group's colour is ``None``). Groups with no matches are skipped. This
    primitive returns a bare highlighted image; the colour-to-label legend is an HTML
    concern owned by :func:`render_summary`. When alert groups share atoms, later groups'
    highlights are drawn over earlier ones.

    :param mol: Molecule of either engine.
    :param groups: ``(label, color | None, match-tuples)`` per alert.
    :param style: ``"ball_and_stick"`` (default) or ``"stick"``.
    :param ctx: Render context; the global context is used when ``None``.
    :returns: The image at the display's own size (empty, invalid and over-limit molecules
        yield a placeholder image).
    """
    render_ctx = _resolve_ctx(ctx)
    engine = _require_engine(mol)
    if not engine.is_valid(mol) or engine.num_atoms(mol) == 0 or _beyond_limit(engine, mol, render_ctx):
        return molecule_image(mol, ctx=render_ctx)

    base = make_depiction(mol, ctx=render_ctx, apply_callbacks=False)
    rule_style = HighlightStyle.STICK if style == "stick" else HighlightStyle.BALL_AND_STICK
    depiction = Depiction(
        engine, base.mol, render_ctx,
        rules=_alert_rules(engine, base.mol, groups, rule_style, render_ctx.resolved_style),
        apply_callbacks=False,
    )
    # 4.x drew this image at the display's own size, without HiDPI oversampling
    flat = render_ctx.copy()
    flat.device_pixel_ratio = 1.0
    return depiction.render(flat)


_VALID_FORMATS = ("html", "png", "svg")


def _color_hex(color: Any, default: str = "#666666") -> str:
    if color is None:
        return default
    parsed = Color.parse(color)
    return f"#{parsed.r:02X}{parsed.g:02X}{parsed.b:02X}"


def _path_html(steps: list[PathStep], terminal: Terminal) -> str:
    rows = []
    for label, answer, detail in steps:
        chip_bg = "#2E7D32" if answer else "#9E9E9E"
        chip = "YES" if answer else "NO"
        # Only append the "— detail" suffix when there is detail text; otherwise a step
        # with no extra info would render a dangling em-dash after every line.
        detail_html = (
            f"<span style='color:#888;font-size:11px'> — {escape_html(detail)}</span>"
            if detail
            else ""
        )
        rows.append(
            f"<li style='margin:2px 0'>"
            f"<span style='display:inline-block;min-width:34px;padding:1px 6px;"
            f"border-radius:3px;color:#fff;background:{chip_bg};font-size:11px;"
            f"text-align:center'>{chip}</span> "
            f"<span>{escape_html(label)}</span>"
            f"{detail_html}</li>"
        )
    name, color, description = terminal
    badge = (
        f"<div style='margin-top:6px;padding:4px 10px;border-radius:4px;"
        f"display:inline-block;color:#fff;background:{_color_hex(color, '#B71C1C')};"
        f"font-weight:600'>{escape_html(name)}</div>"
        f"<div style='color:#666;font-size:11px;margin-top:2px'>{escape_html(description)}</div>"
    )
    return (
        "<div style='font-family:sans-serif;font-size:13px'>"
        f"<ol style='list-style:none;padding-left:0;margin:0'>{''.join(rows)}</ol>"
        f"{badge}</div>"
    )


def _path_image(steps: list[PathStep], terminal: Terminal, fmt: str, ctx: CNotebookContext) -> str:
    # A simple vertical breadcrumb drawn with canvas text; no molecule, so the default engine draws it
    row_h = 22
    width = int(ctx.width) if ctx.width and ctx.width > 0 else 360
    default_height = max(row_h * (len(steps) + 2), row_h * 2)
    height = int(ctx.height) if ctx.height and ctx.height > 0 else default_height
    canvas = default_engine().canvas(width, height, fmt)
    y = row_h
    for label, answer, _detail in steps:
        mark = "Y" if answer else "N"
        canvas.draw_text(8, y, f"[{mark}] {label}", size=12, color=_BLACK, align="left")
        y += row_h
    name, color, _description = terminal
    canvas.draw_text(
        8, y + 4, f"=> {name}", size=13, color=_BLACK if color is None else Color.parse(color),
        align="left", bold=True,
    )
    image = canvas.finish()
    return create_img_tag(width, height, image_mime_type=image.mime_type, image_bytes=image.data, wrap_svg=True)


def render_path(
    steps: list[PathStep],
    terminal: Terminal,
    *,
    format: str = "html",
    ctx: CNotebookContext | None = None,
) -> str:
    """Render a decision path as an HTML fragment or an embeddable image string.

    The HTML format is the richer one: it shows each step's ``detail`` text (e.g.
    a match count) alongside the label. The ``png``/``svg`` breadcrumb is a compact,
    portable rendering that intentionally omits the per-step ``detail`` to keep the
    fixed-width image legible; use ``format="html"`` when the detail text matters.

    :param steps: Ordered ``(label, answer, detail)`` steps.
    :param terminal: ``(name, color | None, description)`` outcome badge.
    :param format: ``"html"`` (default), ``"png"``, or ``"svg"``.
    :param ctx: Render context; the global context is used when ``None``.
    :returns: An HTML fragment (``format="html"``) or an embeddable ``<img>``/SVG
        fragment (``format`` in ``{"png","svg"}``).
    :raises ValueError: If ``format`` is not one of html/png/svg.
    """
    if format not in _VALID_FORMATS:
        raise ValueError(f"format must be one of {_VALID_FORMATS}, got {format!r}")
    if format == "html":
        return _path_html(steps, terminal)
    return _path_image(steps, terminal, format, _resolve_ctx(ctx))


def _legend_html(groups: list[AlertGroup], palette_from: Style) -> str:
    if not groups:
        return ""
    items = []
    # The same colours _alert_rules gives the highlights
    colors = iter(palette_from.contrast_palette)
    for label, color, matches in groups:
        if matches:
            swatch = _color_hex(color if color is not None else next(colors, palette_from.highlight_color))
            items.append(
                f"<li><span style='display:inline-block;width:10px;height:10px;"
                f"background:{swatch};margin-right:4px'></span>{escape_html(label)}</li>"
            )
        else:
            items.append(f"<li style='color:#888'>{escape_html(label)} (not structurally localizable)</li>")
    return ("<ul style='list-style:none;padding-left:0;margin:4px 0;font-size:11px;"
            f"font-family:sans-serif'>{''.join(items)}</ul>")


def _summary_html(mol_html, alert_groups, paths, render_ctx, legend) -> str:
    path_blocks = []
    for source_label, steps, terminal in paths:
        path_blocks.append(
            f"<div style='margin:4px 0'><div style='font-weight:600;font-size:12px;"
            f"font-family:sans-serif'>{escape_html(source_label)}</div>"
            f"{render_path(steps, terminal, format='html', ctx=render_ctx)}</div>"
        )
    legend_html = _legend_html(alert_groups, render_ctx.resolved_style) if legend else ""
    return (
        "<div style='display:flex;gap:16px;align-items:flex-start'>"
        f"<div>{mol_html}{legend_html}</div>"
        f"<div>{''.join(path_blocks)}</div>"
        "</div>"
    )


def summary_image(
    mol: Any,
    alert_groups: list[AlertGroup],
    paths: list[tuple[str, list[PathStep], Terminal]],
    *,
    ctx: CNotebookContext | None = None,
    format: str | None = None,
) -> RenderedImage:
    """Compose the highlighted molecule and per-tree path breadcrumbs into one image.

    The molecule (with all alert groups highlighted) fills the left half of the canvas;
    each path's steps and terminal are drawn as text in the right half.

    :param mol: Molecule of either engine.
    :param alert_groups: Combined ``(label, color | None, matches)`` groups.
    :param paths: ``(source_label, steps, terminal)`` per tree.
    :param ctx: Render context; controls canvas size and heavy-atom limit.
    :param format: ``"png"`` or ``"svg"``; the context's image format when ``None``.
    :returns: The composed image.
    """
    render_ctx = _resolve_ctx(ctx)
    fmt = format or render_ctx.image_format
    # Default height matches the y-advance the drawing code below uses
    path_text_height = 20
    for _src, steps, _term in paths:
        path_text_height += 22 + 22 * len(steps) + 28
    path_text_height += 12
    width = int(render_ctx.width) if render_ctx.width and render_ctx.width > 0 else 720
    height = int(render_ctx.height) if render_ctx.height and render_ctx.height > 0 else max(300, path_text_height)

    engine = _require_engine(mol)
    canvas = engine.canvas(width, height, fmt)
    cell_width, cell_height = width / 2, height
    placeholder = render_ctx.resolved_style
    if not engine.is_valid(mol) or engine.num_atoms(mol) == 0:
        # Empty/invalid: draw a placeholder label rather than a display on 0 atoms
        label = "Empty Molecule" if engine.num_atoms(mol) == 0 else "Invalid Molecule"
        key = "empty" if engine.num_atoms(mol) == 0 else "invalid"
        canvas.draw_text(cell_width / 2, cell_height / 2, label, size=placeholder.placeholder_font_size,
                         color=placeholder.placeholder_colors[key], align="center")
    elif _beyond_limit(engine, mol, render_ctx):
        canvas.draw_text(
            cell_width / 2, cell_height / 2, "Exceeds Max Heavy Atoms", size=placeholder.placeholder_font_size,
            color=placeholder.placeholder_colors["exceeds"], align="center",
        )
    else:
        # The molecule is fitted to its half of the canvas with the context's title and font settings
        cell_ctx = render_ctx.copy()
        cell_ctx.width = cell_width
        cell_ctx.height = cell_height
        cell_ctx.auto_scale = True
        cell_ctx.min_width = None
        cell_ctx.min_height = None
        cell_ctx.max_width = None
        cell_ctx.max_height = None
        base = make_depiction(mol, ctx=cell_ctx, apply_callbacks=False)
        depiction = Depiction(
            engine, base.mol, cell_ctx,
            rules=_alert_rules(engine, base.mol, alert_groups, HighlightStyle.BALL_AND_STICK, cell_ctx.resolved_style),
            apply_callbacks=False,
        )
        canvas.draw_display(depiction.display, 0, 0, cell_width, cell_height)

    x = width / 2 + 8
    y = 20
    for source_label, steps, terminal in paths:
        canvas.draw_text(x, y, source_label, size=12, color=_BLACK, align="left")
        y += 22
        for label, answer, _detail in steps:
            mark = "Y" if answer else "N"
            canvas.draw_text(x, y, f"[{mark}] {label}", size=12, color=_BLACK, align="left")
            y += 22
        terminal_color = Color.parse(terminal[1]) if terminal[1] is not None else _BLACK
        canvas.draw_text(x, y, f"=> {terminal[0]}", size=13, color=terminal_color, align="left", bold=True)
        y += 28
    return canvas.finish()


def render_summary(
    mol: Any,
    alert_groups: list[AlertGroup],
    paths: list[tuple[str, list[PathStep], Terminal]],
    *,
    format: str = "html",
    legend: bool = True,
    ctx: CNotebookContext | None = None,
) -> str:
    """Render one molecule's combined alerts plus per-tree decision paths.

    :param mol: Molecule of either engine (depicted once with all alert groups highlighted).
    :param alert_groups: Combined, source-qualified groups across all trees.
    :param paths: ``(source_label, steps, terminal)`` per tree.
    :param format: ``"html"`` (default), ``"png"``, or ``"svg"``.
    :param legend: Whether to include the shared colour-to-label legend (HTML only).
    :param ctx: Render context; the global context is used when ``None``.
    :returns: An HTML fragment (``format="html"``) or an embeddable ``<img>``/SVG fragment.
    :raises ValueError: If ``format`` is not one of html/png/svg.
    """
    if format not in _VALID_FORMATS:
        raise ValueError(f"format must be one of {_VALID_FORMATS}, got {format!r}")
    render_ctx = _resolve_ctx(ctx)
    if format == "html":
        image = highlight_alerts(mol, alert_groups, ctx=render_ctx)
        mol_html = image_to_html(image, ctx=render_ctx)
        return _summary_html(mol_html, alert_groups, paths, render_ctx, legend)
    composed = summary_image(mol, alert_groups, paths, ctx=render_ctx, format=format)
    return create_img_tag(
        composed.logical_width, composed.logical_height,
        image_mime_type=composed.mime_type, image_bytes=composed.data, wrap_svg=True,
    )
