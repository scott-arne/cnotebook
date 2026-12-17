"""FrameProvider records: registration, dtype ownership, toolkit checks and default toolkit."""

import importlib
import importlib.util
import sys
import types

import pytest

from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.table import ColumnKind
from cnotebook.frames import PROVIDER_PACKAGES
from cnotebook.frames import providers as fp


def _stub(name, library, toolkit, owned=(), kinds=None):
    """A provider over plain string "dtypes", so registry logic is tested without any package."""
    kinds = kinds or {}
    return fp.FrameProvider(
        name=name,
        library=library,
        toolkit=toolkit,
        module=name,
        minimum_version="0",
        kind_of=lambda dtype: kinds.get(dtype, ColumnKind.OTHER),
        copy_molecules=lambda column: column,
        make_display_column=lambda label, displays, state: (label, displays, state),
        owns_dtype=lambda dtype: dtype in owned,
    )


@pytest.fixture
def isolated(monkeypatch):
    """An empty provider table for the duration of one test."""
    monkeypatch.setattr(fp, "_PROVIDERS", {"pandas": {}, "polars": {}})


class TestRegistry:
    """Providers are kept per library, one per name."""

    def test_registered_provider_is_listed_for_its_library_only(self, isolated):
        """A pandas provider is not a polars provider."""
        provider = _stub("a", "pandas", "openeye")
        fp.register_frame_provider(provider)
        assert fp.frame_providers("pandas") == (provider,)
        assert fp.frame_providers("polars") == ()

    def test_registering_the_same_name_replaces_the_record(self, isolated):
        """Re-running a hook does not produce a second record."""
        fp.register_frame_provider(_stub("a", "pandas", "openeye"))
        replacement = _stub("a", "pandas", "openeye")
        fp.register_frame_provider(replacement)
        assert fp.frame_providers("pandas") == (replacement,)

    def test_provider_for_dtype_uses_ownership_not_kind(self, isolated):
        """A fingerprint dtype is owned although it renders as an ordinary column."""
        provider = _stub("a", "pandas", "rdkit", owned=("mol", "fp"), kinds={"mol": ColumnKind.MOLECULE})
        fp.register_frame_provider(provider)
        assert fp.provider_for_dtype("pandas", "mol") is provider
        assert fp.provider_for_dtype("pandas", "fp") is provider
        assert fp.provider_for_dtype("pandas", "int64") is None

    def test_package_table_imports_nothing(self):
        """The package table is plain data, so ``cnotebook.__init__`` can read it for free."""
        assert PROVIDER_PACKAGES == {"pandas": ("oepandas", "rdpandas"), "polars": ("oepolars", "rdpolars")}


class TestSingleToolkit:
    """DataFrame calls may touch one toolkit's columns at a time."""

    @pytest.fixture
    def two_toolkits(self, isolated, monkeypatch):
        fp.register_frame_provider(_stub("oe", "pandas", "openeye", owned=("oemol",)))
        fp.register_frame_provider(_stub("rd", "pandas", "rdkit", owned=("rdmol",)))

        class Mixed(TypeError):
            pass

        monkeypatch.setattr(fp, "mixed_toolkit_error", lambda library: Mixed)
        return Mixed

    def test_one_toolkit_is_returned(self, two_toolkits):
        """Owned columns of one toolkit name that toolkit."""
        assert fp.ensure_single_toolkit("pandas", ["rdmol", "rdmol", "str"], "m") == "rdkit"

    def test_unowned_columns_contribute_nothing(self, two_toolkits):
        """Plain columns never make a call mixed."""
        assert fp.ensure_single_toolkit("pandas", ["str", "int64"], "m") is None

    def test_two_toolkits_raise_the_namespace_error(self, two_toolkits):
        """The message names the method and both toolkits."""
        with pytest.raises(two_toolkits, match=r"highlight .*openeye, rdkit"):
            fp.ensure_single_toolkit("pandas", ["oemol", "rdmol"], "highlight")


class TestPreferredToolkit:
    """The callable cnotebook hands to ``set_default_toolkit``."""

    def test_single_toolkit_never_resolves_the_default_engine(self, isolated, monkeypatch):
        """With one toolkit's providers there is nothing to decide, so nothing is imported."""
        from cnotebook import engines

        def boom():
            raise AssertionError("default_engine must not be called")

        monkeypatch.setattr(engines, "default_engine", boom)
        fp.register_frame_provider(_stub("rd", "pandas", "rdkit"))
        assert fp._preferred_toolkit("pandas") == "rdkit"

    def test_explicit_preference_wins_when_both_are_registered(self, isolated, monkeypatch):
        """``configure(engine="rdkit")`` picks rdpandas for new molecule columns."""
        from cnotebook import engines

        monkeypatch.setattr(engines, "engine_preference", lambda: "rdkit")
        fp.register_frame_provider(_stub("oe", "pandas", "openeye"))
        fp.register_frame_provider(_stub("rd", "pandas", "rdkit"))
        assert fp._preferred_toolkit("pandas") == "rdkit"

    def test_auto_resolves_the_default_engine(self, isolated, monkeypatch):
        """``auto`` with both toolkits registered defers to the engine registry."""
        from cnotebook import engines

        monkeypatch.setattr(engines, "engine_preference", lambda: "auto")
        monkeypatch.setattr(engines, "default_engine", lambda: types.SimpleNamespace(name="openeye"))
        fp.register_frame_provider(_stub("oe", "pandas", "openeye"))
        fp.register_frame_provider(_stub("rd", "pandas", "rdkit"))
        assert fp._preferred_toolkit("pandas") == "openeye"


_REAL = [
    ("oepandas", "pandas", "openeye", {"MoleculeDtype": ColumnKind.MOLECULE, "QueryDtype": ColumnKind.QUERY,
                                       "DisplayDtype": ColumnKind.DISPLAY, "DesignUnitDtype": ColumnKind.DESIGN_UNIT,
                                       "FingerprintDtype": ColumnKind.OTHER}),
    ("rdpandas", "pandas", "rdkit", {"MoleculeDtype": ColumnKind.MOLECULE, "QueryDtype": ColumnKind.QUERY,
                                     "DisplayDtype": ColumnKind.DISPLAY, "FingerprintDtype": ColumnKind.OTHER}),
    ("oepolars", "polars", "openeye", {"MoleculeType": ColumnKind.MOLECULE, "QueryType": ColumnKind.QUERY,
                                       "DisplayType": ColumnKind.DISPLAY, "DesignUnitType": ColumnKind.DESIGN_UNIT,
                                       "FingerprintType": ColumnKind.OTHER}),
    ("rdpolars", "polars", "rdkit", {"MoleculeType": ColumnKind.MOLECULE, "QueryType": ColumnKind.QUERY,
                                     "DisplayType": ColumnKind.DISPLAY, "FingerprintType": ColumnKind.OTHER}),
]


@pytest.mark.parametrize("package, library, toolkit, kinds", _REAL, ids=[r[0] for r in _REAL])
class TestRealProviders:
    """Importing a package registers its record through the post-import hook."""

    def test_import_registers_the_provider(self, package, library, toolkit, kinds):
        """The record names the package, its library and its toolkit."""
        pytest.importorskip(package)
        import cnotebook  # noqa: F401 - installs the hooks

        provider = next(p for p in fp.frame_providers(library) if p.name == package)
        assert (provider.library, provider.toolkit, provider.module) == (library, toolkit, package)

    def test_kind_of_maps_every_dtype(self, package, library, toolkit, kinds):
        """Each dtype class of the package maps to the kind its cells render as."""
        module = pytest.importorskip(package)
        import cnotebook  # noqa: F401

        # oepandas 3.4.0 exports FingerprintDtype only from oepandas.arrays.
        arrays = importlib.import_module(f"{package}.arrays") if importlib.util.find_spec(f"{package}.arrays") else None
        for attribute, kind in kinds.items():
            cls = getattr(module, attribute, None)
            dtype = (cls if cls is not None else getattr(arrays, attribute))()
            provider = fp.provider_for_dtype(library, dtype)
            assert provider is not None and provider.name == package, attribute
            assert provider.kind_of(dtype) is kind, attribute


@pytest.mark.parametrize("package, library, toolkit, kinds", _REAL, ids=[r[0] for r in _REAL])
class TestProviderMembers:
    """copy_molecules and make_display_column of each real provider."""

    @staticmethod
    def _provider_and_column(package, library, toolkit):
        import cnotebook  # noqa: F401 - installs the hooks
        from cnotebook.engines import get_engine

        module = pytest.importorskip(package)
        engine = get_engine(toolkit)
        mols = [engine.from_smiles("CCO"), None, engine.from_smiles("c1ccccc1")]
        provider = next(p for p in fp.frame_providers(library) if p.name == package)
        if library == "pandas":
            import pandas as pd
            return provider, pd.Series(mols, index=["a", "b", "c"], dtype=module.MoleculeDtype(), name="m"), mols
        import polars as pl
        return provider, pl.Series("m", mols, dtype=module.MoleculeType()), mols

    def test_copy_is_independent_and_keeps_none_rows(self, package, library, toolkit, kinds):
        provider, column, mols = self._provider_and_column(package, library, toolkit)
        copy = provider.copy_molecules(column)
        values = list(copy) if library == "pandas" else copy.to_list()
        assert values[1] is None
        assert values[0] is not mols[0] and values[2] is not mols[2]
        assert type(copy.dtype) is type(column.dtype) and len(copy) == 3
        if library == "polars":
            # The pandas providers return a bare series; the caller restores the frame's index and label.
            assert copy.name == "m"

    def test_display_column_carries_name_rows_and_state(self, package, library, toolkit, kinds):
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction

        module = pytest.importorskip(package)
        provider, column, mols = self._provider_and_column(package, library, toolkit)
        depictions = [None if m is None else make_depiction(m, ctx=CNotebookContext()) for m in mols]
        if library == "pandas":
            out = provider.make_display_column("lbl", depictions, column.index)
            assert (out.name, list(out.index), type(out.dtype)) == ("lbl", ["a", "b", "c"], module.DisplayDtype)
            assert out.array.metadata["cnotebook_depictions"] is depictions
            assert out.iloc[1] is None or out.isna().iloc[1]
        else:
            from cnotebook.polars_ext import new_token

            token = new_token()
            out = provider.make_display_column("lbl", depictions, token)
            assert out.name == "lbl" and out.dtype == module.DisplayType(token)
            assert out.null_count() == 1 and len(out) == 3


class TestVersionGuard:
    """A package older than its protocol-v1 release is reported and left out."""

    def test_old_oepandas_is_skipped_with_a_warning(self, isolated, monkeypatch):
        """oepandas 3.3.x has no ``.chem`` registry, so cnotebook cannot attach to it."""
        module = pytest.importorskip("oepandas")
        monkeypatch.setattr(module, "__version__", "3.3.2")
        with pytest.warns(CNotebookWarning, match=r"pandas integration disabled for oepandas: oepandas 3.3.2 is older than 3.4.0"):
            fp._attach_package("oepandas")
        assert fp.frame_providers("pandas") == ()

    @pytest.mark.parametrize("version, attaches", [("3.4.0.dev1", False), ("3.4.0+corp", True)])
    def test_dev_versions_are_older_and_local_versions_are_not(self, isolated, monkeypatch, version, attaches):
        """PEP 440 order: a dev release precedes 3.4.0, a local build of 3.4.0 is 3.4.0."""
        module = pytest.importorskip("oepandas")
        monkeypatch.setattr(module, "__version__", version)
        if attaches:
            fp._attach_package("oepandas")
        else:
            with pytest.warns(CNotebookWarning, match="pandas integration disabled for oepandas"):
                fp._attach_package("oepandas")
        assert bool(fp.frame_providers("pandas")) is attaches

    def test_old_oepolars_is_skipped_with_a_warning(self, isolated, monkeypatch):
        """oepolars 0.5.x has no ``.chem`` registry."""
        module = pytest.importorskip("oepolars")
        monkeypatch.setattr(module, "__version__", "0.5.0")
        with pytest.warns(CNotebookWarning, match=r"polars integration disabled for oepolars: oepolars 0.5.0 is older than 0.6.0"):
            fp._attach_package("oepolars")
        assert fp.frame_providers("polars") == ()


class TestDefaultToolkitBehaviour:
    """With both pandas providers installed, new molecule columns follow cnotebook's engine setting."""

    @pytest.mark.parametrize("engine, package", [("rdkit", "rdpandas"), ("openeye", "oepandas")])
    def test_as_molecule_on_a_string_column_follows_the_engine(self, engine, package):
        """A string Series has no owner, so the preference cnotebook registered decides."""
        pd = pytest.importorskip("pandas")
        pytest.importorskip("oepandas")
        pytest.importorskip("rdpandas")
        import cnotebook  # noqa: F401
        from cnotebook import engines

        engines.set_engine_preference(engine)
        try:
            result = pd.Series(["CCO"]).chem.as_molecule()
        finally:
            engines.set_engine_preference(None)
        assert isinstance(result.dtype, sys.modules[package].MoleculeDtype)
