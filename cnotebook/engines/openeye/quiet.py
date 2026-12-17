"""Serialised suppression of OpenEye's own warnings."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager

from openeye import oechem

# OEThrow's level is process-wide, so a thread-local copy cannot protect it: two overlapping
# blocks that each saved and restored it could restore a level that was already lowered and
# leave warnings off for good. One lock serialises the blocks, and only the outermost entry of
# a thread that nests them saves and restores the level.
_LOCK = threading.RLock()
_DEPTH = 0
_SAVED: int | None = None


@contextmanager
def quiet_toolkit() -> Iterator[None]:
    """Silence OpenEye's warnings for a block that reports its own problems.

    The block holds a process-wide re-entrant lock, so another thread entering it waits until
    this one leaves. Nested use in one thread is allowed. Keep the block short, and never hold
    it open across a generator's ``yield``: the lock would stay held while the consumer pauses.
    """
    global _DEPTH, _SAVED
    with _LOCK:
        if _DEPTH == 0:
            _SAVED = oechem.OEThrow.GetLevel()
            oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Error)
        _DEPTH += 1
        try:
            yield
        finally:
            _DEPTH -= 1
            if _DEPTH == 0:
                assert _SAVED is not None
                oechem.OEThrow.SetLevel(_SAVED)
                _SAVED = None
