"""The parts of the shared ``.chem`` protocol (v1) that cnotebook's adapters rely on.

Each installed DataFrame package carries its own copy of ``_chem_namespace.py``; these tests
check every copy, because cnotebook registers through whichever copy belongs to the first
registered provider.
"""

import importlib
import importlib.util
import inspect
import os
import subprocess
import sys
import textwrap

import pytest

_PACKAGES = [
    ("oepandas", "pandas"),
    ("rdpandas", "pandas"),
    ("oepolars", "polars"),
    ("rdpolars", "polars"),
]
_INSTALLED = [(pkg, lib) for pkg, lib in _PACKAGES if importlib.util.find_spec(pkg) is not None]


@pytest.fixture(params=_INSTALLED, ids=[pkg for pkg, _ in _INSTALLED])
def namespace(request):
    """The ``_chem_namespace`` module of one installed package, with its library name."""
    package, library = request.param
    importlib.import_module(package)
    return importlib.import_module(f"{package}._chem_namespace"), library, package


class TestProtocolSurface:
    """The functions and constants cnotebook calls exist with the agreed signatures."""

    def test_protocol_version_is_one(self, namespace):
        """cnotebook implements against protocol v1 only."""
        module, _, _ = namespace
        assert module.CHEM_PROTOCOL == 1

    @pytest.mark.parametrize("function", ["register_series_method", "register_dataframe_method"])
    def test_registration_takes_library_name_func_and_keyword_overwrite(self, namespace, function):
        """Registration names the library first, and ``overwrite`` is keyword-only."""
        module, _, _ = namespace
        parameters = inspect.signature(getattr(module, function)).parameters
        assert list(parameters)[:3] == ["library", "name", "func"]
        assert parameters["overwrite"].kind is inspect.Parameter.KEYWORD_ONLY

    def test_errors_are_the_active_accessors_classes(self, namespace):
        """``chem_namespace_errors`` returns the classes the active ``.chem`` accessor raises."""
        module, library, _ = namespace
        base, mixed = module.chem_namespace_errors(library)
        assert issubclass(mixed, base)
        assert issubclass(mixed, TypeError)
        if library == "pandas":
            import pandas as pd

            assert pd.Series.chem.MixedToolkitError is mixed
        else:
            import polars as pl

            assert pl.Series.chem.MixedToolkitError is mixed


def _run_child(code: str) -> None:
    """Run *code* in a fresh interpreter and fail with its stderr when it exits non-zero.

    Protocol v1 has no way to unregister a ``.chem`` method, and it refuses ``_``-prefixed
    names, so a probe method has to be public. Registering it in a child keeps the name off
    the accessor this test session uses.

    :param code: Python source to run with ``-c``.
    """
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)],
        env=os.environ.copy(), capture_output=True, text=True, timeout=300, check=False,
    )
    assert result.returncode == 0, f"child exited {result.returncode}:\n{result.stderr}"


def _packages_of(library: str) -> list[str]:
    return [pkg for pkg, lib in _PACKAGES if lib == library]


class TestThirdPartyMethods:
    """Methods cnotebook registers see the wrapped object, and properties stay properties."""

    @pytest.mark.parametrize("package", _packages_of("pandas"))
    def test_pandas_series_method_receives_the_accessor(self, package):
        """A registered pandas method gets the dispatching accessor, whose ``_obj`` is the Series."""
        pytest.importorskip("pandas")
        if (package, "pandas") not in _INSTALLED:
            pytest.skip(f"{package} is not installed")
        _run_child(f"""
            import importlib
            import pandas as pd

            module = importlib.import_module("{package}._chem_namespace")
            dtype = importlib.import_module("{package}").MoleculeDtype()
            module.register_series_method("pandas", "cnb_probe_obj", lambda self: self._obj, overwrite=True)
            module.register_series_method("pandas", "cnb_probe_prop", property(lambda self: 42), overwrite=True)
            series = pd.Series([None], dtype=dtype)
            assert series.chem.cnb_probe_obj() is series
            assert series.chem.cnb_probe_prop == 42
        """)

    @pytest.mark.parametrize("package", _packages_of("polars"))
    def test_polars_methods_receive_the_accessor(self, package):
        """Registered polars methods get the accessor, whose ``_series`` / ``_df`` is the wrapped object."""
        pytest.importorskip("polars")
        if (package, "polars") not in _INSTALLED:
            pytest.skip(f"{package} is not installed")
        _run_child(f"""
            import importlib
            import polars as pl

            module = importlib.import_module("{package}._chem_namespace")
            mol_type = importlib.import_module("{package}").MoleculeType
            module.register_series_method("polars", "cnb_probe_obj", lambda self: self._series, overwrite=True)
            module.register_dataframe_method("polars", "cnb_probe_obj", lambda self: self._df, overwrite=True)
            series = pl.Series("mol", [None], dtype=mol_type())
            frame = pl.DataFrame([series])
            assert series.chem.cnb_probe_obj().name == "mol"
            assert frame.chem.cnb_probe_obj().columns == ["mol"]
        """)
