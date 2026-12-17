"""Warning and error types shared across cnotebook."""

from __future__ import annotations

import logging
import threading
import warnings

log = logging.getLogger("cnotebook")


class CNotebookWarning(UserWarning):
    """Warning category for every user-facing cnotebook message."""


class CNotebookError(Exception):
    """Base class for errors raised by cnotebook."""


def warn(message: str, *, stacklevel: int = 2) -> None:
    """Emit *message* as a :class:`CNotebookWarning`.

    :param message: Text shown to the user.
    :param stacklevel: Frames to skip so the warning points at the caller's caller.
    """
    warnings.warn(message, CNotebookWarning, stacklevel=stacklevel + 1)


def _report(message: str, *, stacklevel: int = 2) -> None:
    """Emit *message* as a :class:`CNotebookWarning` that cannot become an exception.

    Some callers cannot let a warning filter decide whether they raise: a post-import
    hook runs inside somebody else's ``exec_module``, and a module ``__getattr__`` owes
    its caller an ``AttributeError``. Under ``warnings.simplefilter("error",
    CNotebookWarning)`` or ``-W error`` an ordinary :func:`warn` would surface there as a
    raised warning, aborting an import that had otherwise succeeded.

    The warning is emitted first, so with the default filters the message reaches the
    user exactly as :func:`warn` would deliver it. Only the promoted exception is
    swallowed, and the same text is then logged at WARNING so a session running with
    warnings as errors still learns what failed. ``KeyboardInterrupt`` and
    ``SystemExit`` are not :class:`Exception` subclasses, so they keep propagating.

    :param message: Text shown to the user.
    :param stacklevel: Frames to skip so the warning points at the caller's caller.
    """
    try:
        warn(message, stacklevel=stacklevel + 1)
    except Exception:  # noqa: BLE001 - a filter promoted the warning; the message still has to land
        log.warning("%s", message)


class EngineCapabilityError(CNotebookError, NotImplementedError):
    """An engine was asked for something it cannot do (spec section 13, policy 4).

    :param feature: What was requested, in words a user recognises.
    :param engine: Engine name (``"openeye"`` or ``"rdkit"``).
    :param hint: Optional advice on what to use instead.
    """

    def __init__(self, feature: str, engine: str, hint: str = "") -> None:
        message = f"{feature} is not available with the {engine} engine"
        super().__init__(f"{message}: {hint}" if hint else message)
        self.feature = feature
        self.engine = engine


class EngineUnavailableError(CNotebookError, ImportError):
    """A requested engine is not installed or (OpenEye) not licensed.

    :param engine: Engine name, or ``"auto"`` when no engine could be resolved.
    :param reason: Why the engine cannot be used.
    """

    def __init__(self, engine: str, reason: str) -> None:
        super().__init__(f"The {engine} engine is not available: {reason}")
        self.engine = engine
        self.reason = reason


class MixedToolkitError(CNotebookError, TypeError):
    """A cnotebook operation outside DataFrames would combine molecules of both toolkits."""


_WARNED_KEYS: set[str] = set()
# Re-entrant so a showwarning hook that itself calls warn_once cannot deadlock.
_WARN_LOCK = threading.RLock()


def warn_once(key: str, message: str, *, stacklevel: int = 2) -> None:
    """Emit *message* as a :class:`CNotebookWarning` the first time *key* is seen in this process.

    Rendering fallbacks warn once per option per session (spec section 13, policy 3).
    The key is recorded only after the warning was delivered, so a warning that a filter
    turns into an exception (``-W error``) is not recorded and the next call raises
    again. Concurrent first calls with one key warn once.

    :param key: Identity of the warning; later calls with the same key are silent.
    :param message: Text shown to the user.
    :param stacklevel: Frames to skip so the warning points at the caller's caller.
    """
    # ``with`` adds no frame, so stacklevel needs no adjustment for the lock.
    with _WARN_LOCK:
        if key in _WARNED_KEYS:
            return
        warn(message, stacklevel=stacklevel + 1)
        _WARNED_KEYS.add(key)


def _reset_warn_once() -> None:
    """Forget every key seen by :func:`warn_once` (tests only)."""
    _WARNED_KEYS.clear()


class MoleculeReadError(CNotebookError, ValueError):
    """An engine could not read a molecule or design unit from text or bytes.

    The message is the user-facing reason; ``cnotebook.core.io`` turns it into a
    ``MoleculeParseError`` that also names the input format.
    """
