"""Callback entries and the OpenEye-only accessors of CNotebookContext (spec A5)."""

import importlib.util

import pytest

from cnotebook.core.context import DEFERRED, CallbackEntry, CNotebookContext, cnotebook_context
from cnotebook.core.errors import EngineUnavailableError


def _openeye_installed() -> bool:
    """True when OpenEye is importable; a pytest plugin may preload it with ``__spec__`` unset."""
    try:
        return importlib.util.find_spec("openeye") is not None
    except ValueError:
        return True


HAS_OPENEYE = _openeye_installed()


def _noop(disp):
    pass


def _restricted(disp):
    pass


_restricted.cnotebook_engine = "openeye"


class TestCallbackEntries:
    """Each callback is stored with the engine it may run on."""

    def test_plain_callable_runs_everywhere(self):
        ctx = CNotebookContext()
        ctx.add_callback(_noop)
        assert ctx.callback_entries == (CallbackEntry(_noop, None),)
        assert ctx.callbacks == (_noop,)

    def test_explicit_engine(self):
        ctx = CNotebookContext()
        ctx.add_callback(_noop, engine="rdkit")
        assert ctx.callback_entries == (CallbackEntry(_noop, "rdkit"),)

    def test_unknown_engine_rejected(self):
        with pytest.raises(ValueError, match="engine"):
            CNotebookContext().add_callback(_noop, engine="chemaxon")

    def test_add_callback_reads_attribute(self):
        ctx = CNotebookContext()
        ctx.add_callback(_restricted)
        assert ctx.callback_entries == (CallbackEntry(_restricted, "openeye"),)

    def test_setter_keeps_attribute_restriction(self):
        ctx = CNotebookContext()
        ctx.callbacks = [_restricted, _noop]
        assert [entry.engine for entry in ctx.callback_entries] == ["openeye", None]
        assert ctx.callbacks == (_restricted, _noop)

    def test_setter_still_rejects_non_callables(self):
        with pytest.raises(TypeError, match="at index 1"):
            CNotebookContext().callbacks = [_noop, 3]

    def test_constructor_accepts_entries(self):
        ctx = CNotebookContext(callbacks=[CallbackEntry(_noop, "rdkit"), _restricted])
        assert ctx.callback_entries == (CallbackEntry(_noop, "rdkit"), CallbackEntry(_restricted, "openeye"))

    def test_copy_and_clone_keep_entries(self):
        ctx = CNotebookContext()
        ctx.add_callback(_noop, engine="rdkit")
        assert ctx.copy().callback_entries == ctx.callback_entries
        assert ctx.clone().callback_entries == ctx.callback_entries

    def test_deferred_entries_follow_global(self):
        local = CNotebookContext(callbacks=DEFERRED, scope="local")
        global_ctx = cnotebook_context.get()
        global_ctx.add_callback(_noop, engine="openeye")
        try:
            assert CallbackEntry(_noop, "openeye") in local.callback_entries
        finally:
            global_ctx.reset_callbacks()

    @pytest.mark.skipif(not HAS_OPENEYE, reason="needs the OpenEye Toolkits")
    def test_detached_column_context_keeps_entries(self):
        from cnotebook.core.columnops import _detached_context

        class _Column:
            def __init__(self, ctx):
                self._ctx = ctx

            def get_context(self, create=False):
                return self._ctx

        ctx = CNotebookContext(scope="local")
        ctx.add_callback(_noop, engine="openeye")
        assert _detached_context(_Column(ctx)).callback_entries == ctx.callback_entries


class TestOpenEyeAccessorsWithoutOpenEye:
    """display_options and effective_scale name OpenEye as the requirement."""

    def test_accessors_raise(self, monkeypatch):
        from cnotebook import engines

        def _missing(name):
            raise EngineUnavailableError(name, "not installed")

        monkeypatch.setattr(engines, "get_engine", _missing)
        with pytest.raises(EngineUnavailableError):
            _ = CNotebookContext().display_options
        with pytest.raises(EngineUnavailableError):
            _ = CNotebookContext().effective_scale


@pytest.mark.skipif(not HAS_OPENEYE, reason="needs the OpenEye Toolkits")
class TestOpenEyeAccessors:
    """The accessors delegate to the OpenEye engine and give the 4.x values."""

    def test_effective_scale(self):
        from openeye import oedepict

        assert CNotebookContext(auto_scale=True).effective_scale == oedepict.OEScale_AutoScale
        assert CNotebookContext(auto_scale=False, structure_scale=0.6).effective_scale == pytest.approx(
            0.6 * oedepict.OEScale_Default
        )

    def test_display_options(self):
        from cnotebook.engines.openeye.depict import display_options

        ctx = CNotebookContext(width=300, height=200, title=False)
        opts, reference = ctx.display_options, display_options(ctx)
        assert (opts.GetWidth(), opts.GetHeight(), opts.GetScale()) == (
            reference.GetWidth(), reference.GetHeight(), reference.GetScale()
        )
        assert opts.GetTitleLocation() == reference.GetTitleLocation()

    def test_create_molecule_display_delegates(self):
        from openeye import oechem, oedepict

        from cnotebook.engines.openeye.depict import create_display

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CC(=O)Oc1ccccc1C(=O)O")
        oedepict.OEPrepareDepiction(mol)
        ctx = CNotebookContext(auto_scale=True, min_width=320, min_height=280)
        mine, reference = ctx.create_molecule_display(mol, min_width=400), create_display(mol, ctx, min_width=400)
        assert (mine.GetWidth(), mine.GetHeight()) == (reference.GetWidth(), reference.GetHeight())

    def test_create_molecule_display_rejects_non_molecules(self):
        with pytest.raises(TypeError):
            CNotebookContext().create_molecule_display("CCO")


def test_run_callbacks_filters_by_engine():
    from cnotebook.core.render import run_callbacks
    seen = []
    ctx = CNotebookContext()
    ctx.add_callback(lambda d: seen.append("any"))
    ctx.add_callback(lambda d: seen.append("rdkit"), engine="rdkit")
    ctx.add_callback(lambda d: seen.append("openeye"), engine="openeye")
    run_callbacks(type("E", (), {"name": "rdkit"})(), object(), ctx)
    assert seen == ["any", "rdkit"]
