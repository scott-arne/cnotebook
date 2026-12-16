"""Cell formatters shared by the pandas, polars and marimo adapters.

Every function is pure with respect to its inputs: molecules are depicted on
copies, and displays are copied for safety. Callbacks are applied once per
render on the copy; stored displays are expected to be created without
pre-applied column callbacks.
"""

from __future__ import annotations

import html
from typing import Any

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import (
    design_unit_image,
    image_to_html,
    make_depiction,
    molecule_image,
    molecule_to_html,
    oedu_to_html,
)
from cnotebook.core.types import ObjectKind, RenderedImage
from cnotebook.engines import Engine, engine_for, find_molecule_engine


def _exceeds_limit(engine: Engine, mol: Any, ctx: CNotebookContext) -> bool:
    return ctx.max_heavy_atoms is not None and engine.heavy_atom_count(mol) > ctx.max_heavy_atoms


def _run_callbacks(engine: Engine, display: Any, ctx: CNotebookContext) -> None:
    """Apply the context callbacks registered for *engine*, or for every engine, to *display*."""
    for entry in ctx.callback_entries:
        if entry.engine is None or entry.engine == engine.name:
            entry.func(display)


def _valid_display(value: Any) -> tuple[Engine, Any] | None:
    found = engine_for(value)
    if found is None or found[1] is not ObjectKind.DISPLAY or not found[0].is_valid(value):
        return None
    return found[0], value


def molecule_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one molecule (or query molecule) cell.

    :param value: A molecule of either engine, ``None`` (empty cell) or any other object
        (escaped text).
    :param ctx: Column render context; its callbacks run once on the depiction copy.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    engine = find_molecule_engine(value)
    if engine is None:
        return html.escape(str(value))
    if not engine.is_valid(value) or _exceeds_limit(engine, value, ctx):
        # Cell placeholders carry their logical size so the table cells get an explicit CSS height
        image = molecule_image(value, ctx=ctx)
        return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)
    return molecule_to_html(value, ctx=ctx)


def display_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one display-object cell.

    Takes a render target of the display (a copy, built at device size where the engine
    needs that), applies the context callbacks for its engine once on it, then renders. Stored displays are expected to be
    created without pre-applied column callbacks.

    :param value: A native display of either engine, ``None`` or any other object.
    :param ctx: Column render context.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    valid = _valid_display(value)
    if valid is None:
        return html.escape(str(value))
    engine, display = valid
    target = engine.render_target(display, ctx)
    _run_callbacks(engine, target, ctx)
    width, height = engine.display_size(target)
    return image_to_html(engine.render_display(target, ctx), ctx=ctx, logical_width=width, logical_height=height)


def design_unit_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one design-unit cell.

    :param value: ``OEDesignUnit``, ``None`` or any other object.
    :param ctx: Column render context.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    found = engine_for(value)
    if found is None or found[1] is not ObjectKind.DESIGN_UNIT:
        return html.escape(str(value))
    return oedu_to_html(value, ctx=ctx)


def molecule_cell_image(value: Any, ctx: CNotebookContext) -> RenderedImage | None:
    """Image for one molecule cell (marimo path); ``None`` for ``None`` or non-molecules.

    :param value: A molecule of either engine, or anything else.
    :param ctx: Column render context.
    :returns: The image; placeholders are not oversampled, depictions are.
    """
    engine = find_molecule_engine(value)
    if engine is None:
        return None
    if not engine.is_valid(value) or _exceeds_limit(engine, value, ctx):
        return molecule_image(value, ctx=ctx)
    return make_depiction(value, ctx=ctx).render(ctx)


def display_cell_image(value: Any, ctx: CNotebookContext) -> RenderedImage | None:
    """Image for one display cell (marimo path).

    Takes a render target of the display, applies the context callbacks for its engine once
    on it, then renders. Stored displays are expected to be created without pre-applied column callbacks.

    :param value: A native display, or anything else.
    :param ctx: Column render context.
    :returns: The image, or ``None`` for anything that is not a valid display.
    """
    valid = _valid_display(value)
    if valid is None:
        return None
    engine, display = valid
    target = engine.render_target(display, ctx)
    _run_callbacks(engine, target, ctx)
    return engine.render_display(target, ctx)


def design_unit_cell_image(value: Any, ctx: CNotebookContext) -> RenderedImage | None:
    """Image for one design-unit cell (marimo path).

    :param value: ``OEDesignUnit`` or anything else.
    :param ctx: Column render context.
    :returns: The image, or ``None`` for anything that is not a design unit.
    """
    found = engine_for(value)
    if found is None or found[1] is not ObjectKind.DESIGN_UNIT:
        return None
    return design_unit_image(value, ctx=ctx)
