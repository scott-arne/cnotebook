"""Backward-compatible shim. Implementation moved to cnotebook.core.align."""

from typing import Any

from cnotebook import engines as _engines
from cnotebook.core.align import *
from cnotebook.core.align import (  # noqa: F401
    Aligner,
    OEFingerprintAligner,
    OEMCSSearchAligner,
    OESubSearchAligner,
    create_aligner,
    fingerprint_maker,
)
from cnotebook.core.errors import EngineUnavailableError as _EngineUnavailableError

_ALIGNER_NAMES = (
    "Aligner",
    "OEFingerprintAligner",
    "OEMCSSearchAligner",
    "OESubSearchAligner",
    "create_aligner",
    "fingerprint_maker",
)
_OPENEYE_HELPER_NAMES = ("atom_fp_typemap", "bond_fp_typemap", "get_atom_mask", "get_bond_mask")


def _star_exports() -> list[str]:
    """The names ``from cnotebook.align import *`` exports, decided when the star import runs.

    A star import resolves every name it exports, and the four OpenEye helpers resolve by
    importing the OpenEye engine package, which raises when OpenEye is missing or unlicensed.
    They are exported only when OpenEye is installed (checked first with ``available_engines()``,
    which uses ``find_spec`` and imports nothing) and its engine loads, licence checks included.
    Deciding here rather than in a static ``__all__`` keeps ``import cnotebook.align`` from
    importing OpenEye.
    """
    names = list(_ALIGNER_NAMES)
    if "openeye" in _engines.available_engines():
        try:
            _engines.get_engine("openeye")
        except _EngineUnavailableError:
            return names
        names += _OPENEYE_HELPER_NAMES
    return names


def __getattr__(name: str) -> Any:
    """Serve ``__all__`` on demand and forward the OpenEye-only helpers lazily.

    A star import reads ``__all__`` through this hook because the module defines no
    ``__all__`` attribute, so the export list reflects the engines usable at that moment.
    """
    if name == "__all__":
        return _star_exports()
    from cnotebook.core import align

    return getattr(align, name)
