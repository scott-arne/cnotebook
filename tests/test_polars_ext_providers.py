"""cnotebook's polars methods on rdpolars columns and on frames that mix toolkits."""

import pytest

pl = pytest.importorskip("polars")
rdpl = pytest.importorskip("rdpolars")
Chem = pytest.importorskip("rdkit.Chem")

import cnotebook  # noqa: F401 - installs the hooks
import cnotebook.polars_ext as pe
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.table import ColumnKind
from cnotebook.frames.providers import mixed_toolkit_error
from tests.svg_html import svg_count


def _rd_series(name="mol", smiles=("c1ccccc1O", "CCO", "c1ccccc1N")):
    return pl.Series(name, [Chem.MolFromSmiles(s) for s in smiles], dtype=rdpl.MoleculeType())


class TestClassify:
    """rdpolars types are classified by their provider."""

    @pytest.mark.parametrize("attribute, kind", [("MoleculeType", ColumnKind.MOLECULE),
                                                 ("QueryType", ColumnKind.QUERY),
                                                 ("DisplayType", ColumnKind.DISPLAY),
                                                 ("FingerprintType", ColumnKind.OTHER)])
    def test_rd_types(self, attribute, kind):
        """Each rd type renders as its kind."""
        assert pe.classify_dtype(getattr(rdpl, attribute)()) is kind

    def test_dtype_name_uses_the_extension_name(self):
        """The table header shows ``ext[rdmolecule]``, not the registry token."""
        assert pe._dtype_name(rdpl.MoleculeType()) == "ext[rdmolecule]"


class TestRdkitColumns:
    """Every cnotebook accessor method works on an rdpolars molecule column."""

    def test_highlight_and_render(self):
        """A highlighted rd column renders depictions."""
        df = pl.DataFrame([_rd_series()])
        df = df.chem.set_render_options("mol", image_format="svg").chem.highlight("mol", "c1ccccc1")
        assert svg_count(pe.render_polars_dataframe(df, max_rows=0)) == 3

    def test_align_and_report(self):
        """The DataFrame report accessor works on rd columns."""
        df = pl.DataFrame([_rd_series()]).chem.align_depictions("mol", "first")
        assert df.chem.alignment_report("mol") is not None

    def test_query_column_renders(self):
        df = pl.DataFrame([pl.Series("q", [Chem.MolFromSmarts("c1ccccc1O")], dtype=rdpl.QueryType())])
        assert pe.render_polars_dataframe(df).count("<img") == 1

    def test_copy_molecules_keeps_the_type_and_copies(self):
        """The copy is an rd molecule column holding new Mol objects."""
        df = pl.DataFrame([_rd_series()]).chem.copy_molecules("mol", "copy")
        assert isinstance(df.schema["copy"], rdpl.MoleculeType)
        assert df.get_column("copy").to_list()[0] is not df.get_column("mol").to_list()[0]

    def test_highlight_using_column_builds_an_rd_display_column(self):
        """Display columns from rd molecules are rddisplay columns of RDKitDisplay objects."""
        df = pl.DataFrame([_rd_series(), pl.Series("pattern", ["c1ccccc1", "CO", "N"])])
        out = df.chem.highlight_using_column("mol", "pattern")
        assert isinstance(out.schema["highlighted_substructures"], rdpl.DisplayType)
        assert type(out.get_column("highlighted_substructures").to_list()[0]).__name__ == "RDKitDisplay"

    def test_fingerprint_similarity_on_rd_column(self):
        """Both display columns are rddisplay columns."""
        # Ethanol shares no path bits with phenol, so its row has no overlap to colour.
        with pytest.warns(CNotebookWarning, match="Fingerprint overlap was empty for 1 of 3 rows"):
            out = pl.DataFrame([_rd_series()]).chem.fingerprint_similarity("mol")
        assert out.get_column("fingerprint_tanimoto").to_list()[0] == pytest.approx(1.0)
        assert isinstance(out.schema["target_similarity"], rdpl.DisplayType)

    def test_series_methods(self):
        """The Series methods keep the Series name and type."""
        series = _rd_series().chem.recalculate_depiction_coordinates()
        assert series.name == "mol" and isinstance(series.dtype, rdpl.MoleculeType)


class TestMixedFrames:
    """A frame with columns of both toolkits renders, but a call spanning both raises."""

    @pytest.fixture
    def mixed(self):
        oepl = pytest.importorskip("oepolars")
        oechem = pytest.importorskip("openeye.oechem")
        oe_mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(oe_mol, "c1ccccc1O")
        return pl.DataFrame([pl.Series("oe", [oe_mol], dtype=oepl.MoleculeType()), _rd_series("rd", ("c1ccccc1O",))])

    def test_render_works(self, mixed):
        """Rendering is per cell."""
        frame = mixed.chem.set_render_options("oe", image_format="svg").chem.set_render_options("rd", image_format="svg")
        assert svg_count(pe.render_polars_dataframe(frame)) == 2

    def test_call_over_all_columns_raises_the_namespace_error(self, mixed):
        """The error is the active accessor's class and a TypeError."""
        with pytest.raises(mixed_toolkit_error("polars")) as raised:
            mixed.chem.set_render_options(image_format="svg")
        assert isinstance(raised.value, TypeError)
        assert raised.value.__class__ is pl.Series.chem.MixedToolkitError

    def test_explicit_names_spanning_toolkits_raise(self, mixed):
        with pytest.raises(mixed_toolkit_error("polars")):
            mixed.chem.set_render_options(["oe", "rd"], image_format="svg")

    def test_highlight_using_column_with_a_query_column_of_the_other_toolkit(self, mixed):
        frame = mixed.with_columns(pl.Series("q", [Chem.MolFromSmarts("c1ccccc1")], dtype=rdpl.QueryType()))
        with pytest.raises(mixed_toolkit_error("polars")):
            frame.chem.highlight_using_column("oe", "q")


class TestAttach:
    """Registration through the shared namespace."""

    def test_attach_is_idempotent(self):
        """A second call changes nothing and raises nothing."""
        pe._attach()
        pe._attach()
        assert pe._ATTACHED

    def test_registration_failure_is_reported(self, monkeypatch):
        """A namespace that refuses the methods costs the integration, not the import."""

        class Broken:
            @staticmethod
            def register_series_method(*args, **kwargs):
                raise ImportError("protocol mismatch")

            register_dataframe_method = register_series_method

        # polars_ext imports chem_namespace by name, so the patch goes on its module.
        monkeypatch.setattr(pe, "chem_namespace", lambda library: Broken)
        monkeypatch.setattr(pe, "_ATTACHED", False)
        with pytest.warns(CNotebookWarning, match="polars integration disabled: protocol mismatch"):
            pe._attach()
        assert pe._ATTACHED is False
