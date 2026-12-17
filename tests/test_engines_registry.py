"""Engine registry: dispatch by object type, preference resolution, lazy defaults (spec A4)."""

import subprocess
import sys
import types
import warnings

import pytest

from cnotebook import engines
from cnotebook.core.errors import CNotebookWarning, EngineUnavailableError, MixedToolkitError, _reset_warn_once
from cnotebook.core.types import ObjectKind
from cnotebook.engines.base import Capability, Engine, MCSOptions, PrepareOptions


class _FakeEngine:
    """Minimal engine that recognises one marker class."""

    capabilities = frozenset()

    def __init__(self, name, marker):
        self.name = name
        self._marker = marker

    def kind(self, obj):
        return ObjectKind.MOLECULE if isinstance(obj, self._marker) else None


def _make_class(module):
    return type("Thing", (), {"__module__": module})


RDKitThing = _make_class("rdkit.Chem.rdchem")
OpenEyeThing = _make_class("oechem")
OpenEyePackageThing = _make_class("openeye.oedepict")
RDKitDisplayThing = _make_class("cnotebook.engines.rdkit.display")


class _UserSubclass(OpenEyeThing):
    """A user subclass defined outside the openeye package."""


@pytest.fixture(autouse=True)
def clean_registry(monkeypatch):
    monkeypatch.delenv("CNOTEBOOK_ENGINE", raising=False)
    engines._reset_for_tests()
    _reset_warn_once()
    yield
    engines._reset_for_tests()


class TestToolkitOf:
    """toolkit_of reads module names only."""

    def test_toolkits(self):
        assert engines.toolkit_of(RDKitThing()) == "rdkit"
        assert engines.toolkit_of(RDKitDisplayThing()) == "rdkit"
        assert engines.toolkit_of(OpenEyeThing()) == "openeye"
        assert engines.toolkit_of(OpenEyePackageThing()) == "openeye"
        assert engines.toolkit_of(_UserSubclass()) == "openeye"
        assert engines.toolkit_of(_make_class("cnotebook.core.render")()) is None
        assert engines.toolkit_of(object()) is None
        assert engines.toolkit_of("CCO") is None


class TestEngineFor:
    """engine_for dispatches on the object's toolkit and imports only that engine."""

    def test_dispatch_uses_only_the_matching_engine(self, monkeypatch):
        calls = []
        fake = _FakeEngine("rdkit", RDKitThing)

        def fake_get_engine(name):
            calls.append(name)
            return fake

        monkeypatch.setattr(engines, "get_engine", fake_get_engine)
        assert engines.engine_for(RDKitThing()) == (fake, ObjectKind.MOLECULE)
        assert calls == ["rdkit"]

    def test_unknown_objects(self):
        assert engines.engine_for(None) is None
        assert engines.engine_for(object()) is None

    def test_kind_none_means_not_handled(self, monkeypatch):
        monkeypatch.setattr(engines, "get_engine", lambda name: _FakeEngine(name, int))
        assert engines.engine_for(RDKitThing()) is None

    def test_molecule_engine(self, monkeypatch):
        fake = _FakeEngine("rdkit", RDKitThing)
        monkeypatch.setattr(engines, "get_engine", lambda name: fake)
        assert engines.molecule_engine(RDKitThing()) is fake
        with pytest.raises(TypeError, match="expected a molecule"):
            engines.molecule_engine(object())


class TestGetEngine:
    """get_engine validates names and reports missing engines."""

    def test_unknown_name(self):
        with pytest.raises(ValueError, match="unknown engine"):
            engines.get_engine("schrodinger")

    def test_missing_module_is_unavailable(self, monkeypatch):
        monkeypatch.setitem(engines._MODULES, "rdkit", "cnotebook.engines._does_not_exist")
        with pytest.raises(EngineUnavailableError) as info:
            engines.get_engine("rdkit")
        assert info.value.engine == "rdkit"

    def test_available_engines_does_not_import_rdkit(self):
        code = ("import sys; from cnotebook.engines import available_engines; "
                "available_engines(); print('rdkit' in sys.modules)")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
        assert out.stdout.strip() == "False"

    def test_find_spec_value_error_counts_a_preimported_toolkit(self, monkeypatch):
        """find_spec raises ValueError for a module imported with ``__spec__`` unset; it is still importable."""
        def boom(name, *args):
            raise ValueError(f"{name}.__spec__ is None")

        with monkeypatch.context() as patched:
            patched.setattr(engines.importlib.util, "find_spec", boom)
            patched.setitem(sys.modules, "rdkit", types.ModuleType("rdkit"))
            patched.delitem(sys.modules, "openeye", raising=False)
            assert engines.available_engines() == ("rdkit",)


class TestPreference:
    """configure() override, then CNOTEBOOK_ENGINE, then the config file, then auto."""

    def test_default_is_auto(self, monkeypatch):
        monkeypatch.setattr(engines, "_config_engine", lambda: None)
        assert engines.engine_preference() == "auto"

    def test_precedence(self, monkeypatch):
        monkeypatch.setattr(engines, "_config_engine", lambda: "openeye")
        assert engines.engine_preference() == "openeye"
        monkeypatch.setenv("CNOTEBOOK_ENGINE", "rdkit")
        assert engines.engine_preference() == "rdkit"
        engines.set_engine_preference("openeye")
        assert engines.engine_preference() == "openeye"
        engines.set_engine_preference(None)
        assert engines.engine_preference() == "rdkit"

    def test_invalid_env_warns_once_and_uses_auto(self, monkeypatch):
        monkeypatch.setenv("CNOTEBOOK_ENGINE", "chemaxon")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            assert engines.engine_preference() == "auto"
            assert engines.engine_preference() == "auto"
        assert len([w for w in caught if issubclass(w.category, CNotebookWarning)]) == 1

    def test_set_rejects_unknown(self):
        with pytest.raises(ValueError):
            engines.set_engine_preference("chemaxon")


class TestDefaultEngine:
    """default_engine resolves lazily and never at import."""

    def test_auto_prefers_openeye(self, monkeypatch):
        monkeypatch.setattr(engines, "_config_engine", lambda: None)
        monkeypatch.setattr(engines, "available_engines", lambda: ("openeye", "rdkit"))
        monkeypatch.setattr(engines, "get_engine", lambda name: _FakeEngine(name, int))
        assert engines.default_engine().name == "openeye"

    def test_auto_falls_back_to_rdkit(self, monkeypatch):
        def get(name):
            if name == "openeye":
                raise EngineUnavailableError("openeye", "not licensed")
            return _FakeEngine(name, int)

        monkeypatch.setattr(engines, "_config_engine", lambda: None)
        monkeypatch.setattr(engines, "available_engines", lambda: ("openeye", "rdkit"))
        monkeypatch.setattr(engines, "get_engine", get)
        assert engines.default_engine().name == "rdkit"

    def test_auto_with_nothing_raises(self, monkeypatch):
        monkeypatch.setattr(engines, "_config_engine", lambda: None)
        monkeypatch.setattr(engines, "available_engines", lambda: ())
        with pytest.raises(EngineUnavailableError, match=r"cnotebook\[rdkit\]"):
            engines.default_engine()

    def test_explicit_preference(self, monkeypatch):
        monkeypatch.setattr(engines, "get_engine", lambda name: _FakeEngine(name, int))
        engines.set_engine_preference("rdkit")
        assert engines.default_engine().name == "rdkit"

    def test_auto_error_names_the_licence_cause(self, monkeypatch):
        def get(name):
            raise EngineUnavailableError(name, "the OpenEye licence has expired")
        monkeypatch.setattr(engines, "_config_engine", lambda: None)
        monkeypatch.setattr(engines, "available_engines", lambda: ("openeye",))
        monkeypatch.setattr(engines, "get_engine", get)
        with pytest.raises(EngineUnavailableError, match=r"openeye: the OpenEye licence has expired.*cnotebook\[rdkit\]") as info:
            engines.default_engine()
        assert "rdkit: rdkit is not installed" in str(info.value)


class TestToolkitOfModules:
    def test_unrelated_oe_prefix_is_not_openeye(self):
        assert engines.toolkit_of(_make_class("oecd_utils")()) is None
        assert engines.toolkit_of(_make_class("oechem")()) == "openeye"

    def test_module_set_covers_the_installed_package(self):
        """Decision 9: fails when the openeye package ships an oe* module the set lacks."""
        import pkgutil

        openeye = pytest.importorskip("openeye")
        shipped = {m.name for m in pkgutil.iter_modules(openeye.__path__) if m.name.startswith("oe")}
        assert shipped
        assert shipped <= engines._OPENEYE_MODULES
        assert "openeye" in engines._OPENEYE_MODULES


class TestRequireSameEngine:
    """Mixing toolkits outside DataFrames raises MixedToolkitError."""

    def test_mixed(self, monkeypatch):
        fakes = {"rdkit": _FakeEngine("rdkit", RDKitThing), "openeye": _FakeEngine("openeye", OpenEyeThing)}
        monkeypatch.setattr(engines, "get_engine", fakes.__getitem__)
        assert engines.require_same_engine(RDKitThing(), None, "c1ccccc1").name == "rdkit"
        with pytest.raises(MixedToolkitError):
            engines.require_same_engine(RDKitThing(), OpenEyeThing())

    def test_mixed_raises_before_any_engine_is_imported(self, monkeypatch):
        def unavailable(name):
            raise EngineUnavailableError(name, "not installed")

        monkeypatch.setattr(engines, "get_engine", unavailable)
        with pytest.raises(MixedToolkitError):
            engines.require_same_engine(RDKitThing(), OpenEyeThing())


class TestBaseTypes:
    """Protocol helpers and defaults."""

    def test_defaults(self):
        assert MCSOptions() == MCSOptions("bonds_and_cycles", 1, 2.0)
        options = PrepareOptions()
        assert options.clear_coords is None
        assert options.add_depiction_hydrogens and options.perceive_bond_stereo and options.suppress_hydrogens

    def test_capability_values(self):
        assert Capability.TREE_FINGERPRINT.value == "tree_fingerprint"

    def test_engine_is_runtime_checkable(self):
        assert not isinstance(object(), Engine)
