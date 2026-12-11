"""marimo display hooks for RDKit objects, installed when ``rdkit.Chem`` is imported."""

from __future__ import annotations

from typing import Any

from rdkit import Chem

from cnotebook.core.context import cnotebook_context
from cnotebook.engines.rdkit.display import RDKitDisplay


def _mol_mime(self: Any) -> tuple[str, str]:
    from cnotebook.core.render import molecule_to_html

    return "text/html", molecule_to_html(self, ctx=cnotebook_context.get().copy())


def _display_mime(self: Any) -> tuple[str, str]:
    from cnotebook.core.render import display_to_html

    return "text/html", display_to_html(self, ctx=cnotebook_context.get().copy())


def install_marimo_mime() -> None:
    """Give ``Chem.Mol`` and :class:`RDKitDisplay` a marimo ``_mime_`` method.

    Called by cnotebook's post-import hook once ``rdkit.Chem`` has finished importing,
    so a session that never imports RDKit never imports it here either.
    """
    Chem.Mol._mime_ = _mol_mime  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue]
    RDKitDisplay._mime_ = _display_mime  # type: ignore[attr-defined]
