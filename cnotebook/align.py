"""Backward-compatible shim. Implementation moved to cnotebook.core.align."""

from typing import Any

from cnotebook.core.align import *
from cnotebook.core.align import (
    Aligner,
    OEFingerprintAligner,
    OEMCSSearchAligner,
    OESubSearchAligner,
    create_aligner,
    fingerprint_maker,
)
from cnotebook.engines import available_engines as _available_engines

__all__ = [
    "Aligner",
    "OEFingerprintAligner",
    "OEMCSSearchAligner",
    "OESubSearchAligner",
    "create_aligner",
    "fingerprint_maker",
]

# A star import resolves every name in __all__ eagerly, through __getattr__ below, and these
# four need OpenEye. List them only where OpenEye can be imported, so that
# ``from cnotebook.align import *`` still works on an RDKit-only install.
# _available_engines() probes with find_spec and does not import OpenEye.
if "openeye" in _available_engines():
    __all__ += ["atom_fp_typemap", "bond_fp_typemap", "get_atom_mask", "get_bond_mask"]


def __getattr__(name: str) -> Any:
    """Forward the OpenEye-only helpers lazily so this module imports without a toolkit."""
    from cnotebook.core import align

    return getattr(align, name)
