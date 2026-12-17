import logging
import threading
import time
import warnings

import pytest

from cnotebook.core import errors
from cnotebook.core.errors import CNotebookError, CNotebookWarning, _reset_warn_once, warn, warn_once


def test_warn_emits_cnotebook_warning():
    with pytest.warns(CNotebookWarning, match="hello"):
        warn("hello")


def test_error_and_warning_hierarchy():
    assert issubclass(CNotebookError, Exception)
    assert issubclass(CNotebookWarning, UserWarning)


def test_enable_debugging_is_idempotent():
    import cnotebook

    log = logging.getLogger("cnotebook")
    original_level = log.level

    try:
        cnotebook.enable_debugging()
        cnotebook.enable_debugging()
        debug_handlers = [h for h in log.handlers if getattr(h, "_cnotebook_debug", False)]
        assert len(debug_handlers) == 1
        assert log.level == logging.DEBUG
    finally:
        # Restore original state
        log.setLevel(original_level)
        for handler in log.handlers[:]:
            if getattr(handler, "_cnotebook_debug", False):
                log.removeHandler(handler)


def test_warn_once_raises_again_while_the_warning_is_an_error():
    """Decision 8: a raised warning is not recorded, so the next call raises too."""
    _reset_warn_once()
    with warnings.catch_warnings():
        warnings.simplefilter("error", CNotebookWarning)
        for _ in range(2):
            with pytest.raises(CNotebookWarning, match="boom"):
                warn_once("k-error", "boom")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        warn_once("k-error", "boom")
        warn_once("k-error", "boom")
    assert len(caught) == 1


def test_warn_once_warns_once_across_threads(monkeypatch):
    """A set whose membership test is slow makes the unlocked check-then-add race deterministic."""
    class SlowSet(set):
        def __contains__(self, key):
            found = super().__contains__(key)
            time.sleep(0.05)
            return found

    monkeypatch.setattr(errors, "_WARNED_KEYS", SlowSet())
    barrier = threading.Barrier(8)

    def call():
        barrier.wait()
        warn_once("k-threads", "once")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        threads = [threading.Thread(target=call) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    assert len([w for w in caught if issubclass(w.category, CNotebookWarning)]) == 1
