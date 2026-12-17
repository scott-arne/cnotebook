"""Helpers shared by the test modules."""

import importlib.util

import pytest


def installed(name: str) -> bool:
    """True when *name* is importable; a pytest plugin may preload OpenEye with ``__spec__`` unset."""
    try:
        return importlib.util.find_spec(name) is not None
    except ValueError:
        return True


requires_openeye = pytest.mark.skipif(not installed("openeye"), reason="OpenEye Toolkits not installed")
