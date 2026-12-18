"""cnotebook's pandas methods on rdpandas columns and on frames that mix toolkits."""

import pytest

pd = pytest.importorskip("pandas")
rdpd = pytest.importorskip("rdpandas")
Chem = pytest.importorskip("rdkit.Chem")

import cnotebook  # noqa: F401 - installs the hooks
import cnotebook.pandas_ext as pe
from cnotebook.core.columnops import AlignmentReport
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.table import ColumnKind
from cnotebook.frames.providers import mixed_toolkit_error
from tests.svg_html import svg_count


def _rd_series(smiles=("c1ccccc1O", "CCO", "c1ccccc1N")):
    return pd.Series([Chem.MolFromSmiles(s) for s in smiles], dtype=rdpd.MoleculeDtype())


class TestClassify:
    """rdpandas dtypes are classified by their provider."""

    @pytest.mark.parametrize("attribute, kind", [("MoleculeDtype", ColumnKind.MOLECULE),
                                                 ("QueryDtype", ColumnKind.QUERY),
                                                 ("DisplayDtype", ColumnKind.DISPLAY),
                                                 ("FingerprintDtype", ColumnKind.OTHER)])
    def test_rd_dtypes(self, attribute, kind):
        """Each rd dtype renders as its kind; a fingerprint column renders as text."""
        assert pe.classify_dtype(getattr(rdpd, attribute)()) is kind

    def test_plain_dtype_is_other(self):
        """A dtype no provider owns is an ordinary column."""
        assert pe.classify_dtype(pd.Series([1]).dtype) is ColumnKind.OTHER


class TestRdkitColumns:
    """Every cnotebook accessor method works on an rdpandas molecule column."""

    def test_highlight_and_render(self):
        """A highlighted rd column renders depictions through the table writer."""
        df = pd.DataFrame({"mol": _rd_series()})
        df["mol"].chem.set_render_options(image_format="svg")
        df["mol"].chem.highlight("c1ccccc1")
        html = pe.render_dataframe(df, max_rows=0)
        assert svg_count(html) == 3

    def test_align_depictions_sets_the_report_property(self):
        """``alignment_report`` is a property on rd columns too."""
        series = _rd_series()
        report = series.chem.align_depictions("first")
        assert isinstance(report, AlignmentReport)
        assert series.chem.alignment_report is report

    def test_copy_molecules_gives_an_independent_context(self):
        """The copy keeps the rd dtype and its own render settings."""
        df = pd.DataFrame({"mol": _rd_series()})
        df["mol"].chem.set_render_options(width=150)
        df.chem.copy_molecules("mol", "copy")
        assert df["copy"].array.metadata["cnotebook"].width == 150
        assert isinstance(df["copy"].dtype, rdpd.MoleculeDtype)
        df["copy"].chem.set_render_options(width=300)
        assert df["mol"].array.metadata["cnotebook"].width == 150
        assert df["copy"].array.metadata["cnotebook"].width == 300
        assert df["copy"].iloc[0] is not df["mol"].iloc[0]

    def test_highlight_using_column_builds_an_rd_display_column(self):
        """Display columns from rd molecules hold RDKitDisplay objects in an rddisplay column."""
        df = pd.DataFrame({"mol": _rd_series(), "pattern": ["c1ccccc1", "CO", "N"]})
        df.index = ["a", "b", "c"]  # index= in the constructor would realign the series and null every row
        out = df.chem.highlight_using_column("mol", "pattern")
        assert isinstance(out["highlighted_substructures"].dtype, rdpd.DisplayDtype)
        assert type(out["highlighted_substructures"].iloc[0]).__name__ == "RDKitDisplay"
        assert list(out["highlighted_substructures"].index) == ["a", "b", "c"]
        assert len(out["highlighted_substructures"].array.metadata["cnotebook_depictions"]) == 3

    def test_fingerprint_similarity_on_rd_column(self):
        """Tanimoto values are floats and both display columns are rddisplay."""
        df = pd.DataFrame({"mol": _rd_series()})
        # Ethanol shares no path bits with phenol, so its row has no overlap to colour.
        with pytest.warns(CNotebookWarning, match="Fingerprint overlap was empty for 1 of 3 rows"):
            out = df.chem.fingerprint_similarity("mol")
        assert out["fingerprint_tanimoto"].iloc[0] == pytest.approx(1.0)
        assert isinstance(out["reference_similarity"].dtype, rdpd.DisplayDtype)
        assert isinstance(out["target_similarity"].dtype, rdpd.DisplayDtype)

    def test_non_molecule_column_is_rejected(self):
        """The error names both packages' molecule dtypes."""
        with pytest.raises(TypeError, match="molecule"):
            pd.Series(["CCO"]).chem.highlight("C")


class TestMixedFrames:
    """A frame with columns of both toolkits renders, but a call spanning both raises."""

    @pytest.fixture
    def mixed(self):
        oepd = pytest.importorskip("oepandas")
        oechem = pytest.importorskip("openeye.oechem")
        oe_mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(oe_mol, "c1ccccc1O")
        return pd.DataFrame({"oe": pd.Series([oe_mol], dtype=oepd.MoleculeDtype()),
                             "rd": pd.Series([Chem.MolFromSmiles("c1ccccc1O")], dtype=rdpd.MoleculeDtype())})

    def test_render_works(self, mixed):
        """Rendering is per cell, so mixing toolkits in one table is allowed."""
        mixed.chem.set_render_options(molecule_columns="oe", image_format="svg")
        mixed.chem.set_render_options(molecule_columns="rd", image_format="svg")
        assert svg_count(pe.render_dataframe(mixed)) == 2

    def test_call_over_all_columns_raises_the_namespace_error(self, mixed):
        """The error is the active accessor's class and a TypeError."""
        with pytest.raises(mixed_toolkit_error("pandas")) as raised:
            mixed.chem.set_render_options(image_format="svg")
        assert isinstance(raised.value, TypeError)
        assert raised.value.__class__ is pd.Series.chem.MixedToolkitError

    def test_explicit_names_spanning_toolkits_raise(self, mixed):
        with pytest.raises(mixed_toolkit_error("pandas")):
            mixed.chem.set_render_options(molecule_columns=["oe", "rd"], image_format="svg")

    def test_highlight_using_column_with_a_query_column_of_the_other_toolkit(self, mixed):
        """An rdquery pattern column cannot highlight OpenEye molecules."""
        mixed["q"] = pd.Series([Chem.MolFromSmarts("c1ccccc1")], dtype=rdpd.QueryDtype())
        with pytest.raises(mixed_toolkit_error("pandas")):
            mixed.chem.highlight_using_column("oe", "q")

    def test_highlight_on_a_label_spanning_two_toolkits_changes_nothing(self, mixed):
        """One label covering both toolkits raises before either column gains a callback."""
        both = pd.concat([mixed[["oe"]], mixed[["rd"]]], axis=1)
        both.columns = ["mol", "mol"]

        def callbacks(pos):
            ctx = both.iloc[:, pos].array.metadata.get("cnotebook")
            return None if ctx is None else list(ctx.callbacks)

        before = [callbacks(0), callbacks(1)]
        with pytest.raises(pd.Series.chem.MixedToolkitError):
            both.chem.highlight("mol", "c1ccccc1")
        assert [callbacks(0), callbacks(1)] == before

    def test_highlight_on_a_label_covering_a_non_molecule_column_changes_nothing(self):
        """A label covering a molecule column and an integer column raises before the molecule column changes."""
        df = pd.concat([pd.DataFrame({"mol": _rd_series()}), pd.DataFrame({"mol": [1, 2, 3]})], axis=1)

        def callbacks():
            ctx = df.iloc[:, 0].array.metadata.get("cnotebook")
            return None if ctx is None else list(ctx.callbacks)

        before = callbacks()
        with pytest.raises(TypeError, match="molecule"):
            df.chem.highlight("mol", "c1ccccc1")
        assert callbacks() == before


class TestAttach:
    """Registration through the shared namespace."""

    def test_attach_is_idempotent(self):
        """A second call changes nothing and raises nothing."""
        pe._attach()
        pe._attach()
        assert pe._ATTACHED

    def test_attach_waits_for_a_provider(self, monkeypatch):
        """Without a pandas provider there is no accessor to register on."""
        import cnotebook.frames.providers as fp

        monkeypatch.setattr(fp, "_PROVIDERS", {"pandas": {}, "polars": {}})
        monkeypatch.setattr(pe, "_ATTACHED", False)
        pe._attach()
        assert pe._ATTACHED is False

    def test_reattaching_registers_every_method_again(self, monkeypatch):
        real = pe.chem_namespace("pandas")
        names = []

        class Spy:
            @staticmethod
            def register_series_method(library, name, func, **kwargs):
                names.append(name)
                return real.register_series_method(library, name, func, **kwargs)

            @staticmethod
            def register_dataframe_method(library, name, func, **kwargs):
                names.append(name)
                return real.register_dataframe_method(library, name, func, **kwargs)

        monkeypatch.setattr(pe, "chem_namespace", lambda library: Spy)
        monkeypatch.setattr(pe, "_ATTACHED", False)
        pe._attach()
        assert pe._ATTACHED and {"highlight", "copy_molecules", "highlight_using_column"} <= set(names)

    def test_registration_failure_is_reported(self, monkeypatch):
        """A namespace that refuses the methods costs the integration, not the import."""

        class Broken:
            @staticmethod
            def register_series_method(*args, **kwargs):
                raise ImportError("protocol mismatch")

            register_dataframe_method = register_series_method

        # pandas_ext imports chem_namespace by name, so the patch goes on its module.
        monkeypatch.setattr(pe, "chem_namespace", lambda library: Broken)
        monkeypatch.setattr(pe, "_ATTACHED", False)
        with pytest.warns(CNotebookWarning, match="pandas integration disabled: protocol mismatch"):
            pe._attach()
        assert pe._ATTACHED is False
