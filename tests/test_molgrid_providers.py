"""MolGrid classifies frame columns through the providers, not by dtype names."""

import pytest

pd = pytest.importorskip("pandas")
rdpd = pytest.importorskip("rdpandas")
Chem = pytest.importorskip("rdkit.Chem")
pytest.importorskip("anywidget")

import cnotebook  # noqa: F401
from cnotebook.grid import MolGrid


class TestRdFrameFields:
    """rd columns are left out of search and tooltip fields; text columns are kept."""

    @pytest.fixture
    def grid(self):
        mols = [Chem.MolFromSmiles(s) for s in ("CCO", "c1ccccc1")]
        df = pd.DataFrame({
            "mol": pd.Series(mols, dtype=rdpd.MoleculeDtype()),
            "query": pd.Series([Chem.MolFromSmarts("C"), Chem.MolFromSmarts("c")], dtype=rdpd.QueryDtype()),
            "name": ["ethanol", "benzene"],
            "mw": [46.07, 78.11],
        })
        return MolGrid(list(df["mol"]), dataframe=df, mol_col="mol")

    def test_search_fields(self, grid):
        """Only the text column is searchable."""
        assert grid._auto_detect_search_fields() == ["name"]

    def test_info_fields(self, grid):
        """The query column has no text form, so it is not a tooltip field."""
        assert grid._auto_detect_info_fields() == ["name", "mw"]
