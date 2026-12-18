"""anywidget front end for MolGrid (traits only, whole-container reassignment)."""

from __future__ import annotations

from collections.abc import Callable
from html import escape
from pathlib import Path
from typing import Any

import anywidget
import traitlets

__all__ = ["MolGridWidget"]

_STATIC = Path(__file__).parent / "static"
# Read when this module is imported rather than per instance: anywidget re-reads a
# Path-valued _esm for every widget it creates, and a notebook that shows a dozen grids
# would read the same two files a dozen times.
_ESM = (_STATIC / "molgrid.js").read_text(encoding="utf-8")
_STYLESHEET = (_STATIC / "molgrid.css").read_text(encoding="utf-8")


def _fallback_html(items: list[dict[str, Any]], images: dict[str, str], config: dict[str, Any]) -> str:
    """Render the first page of a grid as static HTML for front ends that will not run the widget.

    JupyterLab draws widget outputs only in trusted notebooks, so a saved notebook opened
    from disk shows the widget's ``text/plain`` repr unless the bundle offers something
    safer. This markup uses inline styles and ``<img>`` depictions only, which survive
    JupyterLab's HTML sanitizer, and it shows the depictions the widget already holds,
    so building it renders nothing.

    :param items: The widget's ``items`` trait.
    :param images: The widget's ``images`` trait, image markup keyed by molecule index.
    :param config: The widget's ``config`` trait.
    :returns: An HTML fragment: a note on how to get the live grid, then one card per
        molecule on the first page.
    """
    page_size = int(config.get("page_size") or len(items))
    shown = items[:page_size]
    show_titles = bool(config.get("title", True))
    width = int(config.get("image_width") or 200)
    cards = []
    for item in shown:
        image = images.get(str(item.get("i")), "")
        title = item.get("title") if show_titles else None
        caption = (
            f'<div style="font-size:12px;margin-top:4px;overflow-wrap:anywhere">{escape(str(title))}</div>'
            if title else ""
        )
        cards.append(
            f'<div style="display:inline-block;vertical-align:top;margin:4px;padding:6px;'
            f'border:1px solid #ddd;border-radius:4px;text-align:center;min-width:{width}px">'
            f"{image}{caption}</div>"
        )
    note = (
        f"MolGrid: {len(shown)} of {len(items)} molecules shown. Run this cell, or trust the "
        "notebook (File &gt; Trust Notebook), for the interactive grid with search and selection."
    )
    return (
        f'<div class="cnotebook-molgrid-fallback">'
        f'<div style="font-size:12px;color:#666;margin-bottom:4px">{note}</div>'
        f'{"".join(cards)}</div>'
    )


class MolGridWidget(anywidget.AnyWidget):
    """Live molecule grid; the ES module renders the cards straight into the output cell.

    The traits below are the whole protocol between :class:`~cnotebook.grid.MolGrid` and
    the front end. Containers are always reassigned rather than mutated in place, because
    traitlets only notifies on a new value, and the grid holds no state of its own: it
    renders what ``items``, ``config`` and ``images`` say and publishes what the user does
    through ``visible``, ``selection`` and ``smarts_request``.

    ``items`` is written once at creation; ``images`` grows as the front end asks for the
    pages it is about to show, so a grid of thousands of molecules never renders more than
    the user looks at.
    """

    _esm = _ESM
    _css = _STYLESHEET

    items = traitlets.List(traitlets.Dict()).tag(sync=True)
    config = traitlets.Dict().tag(sync=True)
    revision = traitlets.Int(0).tag(sync=True)
    # ipywidgets echoes every browser-originated trait update straight back to the browser
    # (JUPYTER_WIDGETS_ECHO is on by default), which would return the window a view just
    # published, and the query it just typed, to the view that produced them. The traits
    # only the front end writes therefore opt out; ``selection`` keeps the echo because
    # Python writes it too and other views of the same widget have to follow it.
    visible = traitlets.List(traitlets.Int()).tag(sync=True, echo_update=False)
    images = traitlets.Dict().tag(sync=True)
    selection = traitlets.List(traitlets.Int()).tag(sync=True)
    smarts_request = traitlets.Dict().tag(sync=True, echo_update=False)
    smarts_result = traitlets.Dict().tag(sync=True)
    error = traitlets.Unicode("").tag(sync=True)

    def __init__(self, **kwargs: Any) -> None:
        """Create the widget.

        :param kwargs: Initial trait values.
        """
        super().__init__(**kwargs)
        # The grid's observers, as (trait, handler) pairs. They close over the grid,
        # which is deliberate -- a nameless grid has to outlive the expression that
        # created it -- so they are also the reference close() has to let go of.
        self._grid_observers: list[tuple[str, Callable[[dict[str, Any]], None]]] = []

    def _repr_mimebundle_(self, **kwargs: Any) -> tuple[dict[str, Any], dict[str, Any]] | None:
        """Offer the widget view plus a static first page for front ends that will not draw it.

        JupyterLab picks the widget view when the notebook is trusted and the static
        ``text/html`` otherwise, in place of the bare ``text/plain`` repr.

        :param kwargs: Passed through to anywidget.
        :returns: The mime bundle and its metadata, or ``None`` when anywidget offers none.
        """
        bundle = super()._repr_mimebundle_(**kwargs)
        if bundle is None:
            return None
        data, metadata = bundle
        return {**data, "text/html": _fallback_html(self.items, self.images, self.config)}, metadata

    def attach_observer(self, name: str, handler: Callable[[dict[str, Any]], None]) -> None:
        """Observe *name* with *handler* and remember the pair for :meth:`close`.

        :param name: Trait to observe.
        :param handler: Observer to register.
        """
        self.observe(handler, names=[name])
        self._grid_observers.append((name, handler))

    def close(self) -> None:
        """Release the front end, and the grid behind it.

        A closed widget is one nothing can display any more, so it stops answering for
        its grid as well: the observers are removed, which drops the widget's only
        reference to the grid and lets a grid the user no longer names be collected
        along with every molecule and depiction it holds. A later trait write from a
        view that has not noticed the close therefore renders nothing.
        """
        for name, handler in self._grid_observers:
            self.unobserve(handler, names=[name])
        self._grid_observers.clear()
        super().close()
