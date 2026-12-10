"""Marimo MIME methods for bare OpenEye objects."""

from collections.abc import Callable
from typing import Any

from openeye import oechem, oedepict

from cnotebook.core.context import cnotebook_context
from cnotebook.core.render import display_to_html, molecule_to_html, oedu_to_html, oeimage_to_html


def _mime(render: Callable[..., str]) -> Callable[[Any], tuple[str, str]]:
    def method(self: Any) -> tuple[str, str]:
        # A copy of the ambient context, so a later change cannot alter an output already shown
        return "text/html", render(self, ctx=cnotebook_context.get().copy())

    return method


def attach_marimo() -> None:
    """Give OpenEye molecules, displays, design units and images a marimo ``_mime_`` method."""
    oechem.OEMolBase._mime_ = _mime(molecule_to_html)  # pyright: ignore
    oedepict.OE2DMolDisplay._mime_ = _mime(display_to_html)  # pyright: ignore
    oechem.OEDesignUnit._mime_ = _mime(oedu_to_html)  # pyright: ignore
    oedepict.OEImage._mime_ = _mime(oeimage_to_html)  # pyright: ignore
