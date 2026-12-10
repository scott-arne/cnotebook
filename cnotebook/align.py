"""Backward-compatible shim. Implementation moved to cnotebook.core.align."""

from typing import Any

from cnotebook.core.align import *
from cnotebook.core.align import (  # noqa: F401
    Aligner,
    OEFingerprintAligner,
    OEMCSSearchAligner,
    OESubSearchAligner,
    create_aligner,
    fingerprint_maker,
)


def __getattr__(name: str) -> Any:
    """Forward the OpenEye-only helpers lazily so this module imports without a toolkit."""
    from cnotebook.core import align

    return getattr(align, name)
