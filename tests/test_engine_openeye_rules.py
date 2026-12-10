"""OpenEye engine pieces that Task 7 relies on: query classification and find_molecule_engine."""

import pytest

oechem = pytest.importorskip("openeye.oechem")

from cnotebook.core.types import ObjectKind
from cnotebook.engines import engine_for, find_molecule_engine


def _mol(smiles: str) -> oechem.OEGraphMol:
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    return mol


class TestQueryClassification:
    """Highlighters and column operations recognise OpenEye query objects through the registry."""

    def test_openeye_search_objects_are_queries(self):
        """OESubSearch, OEMCSSearch and OEQMol are all classified as queries."""
        mcs = oechem.OEMCSSearch(oechem.OEMCSType_Approximate)
        mcs.Init(_mol("c1ccccc1"), oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        qmol = oechem.OEQMol()
        oechem.OEParseSmarts(qmol, "c1ccccc1")
        for query in (oechem.OESubSearch("c1ccccc1"), mcs, qmol):
            engine, kind = engine_for(query)
            assert engine.name == "openeye" and kind is ObjectKind.QUERY

    def test_molecule_engine_ignores_non_molecules(self):
        """find_molecule_engine answers only for molecules and query molecules."""
        assert find_molecule_engine(_mol("CCO")).name == "openeye"
        assert find_molecule_engine("CCO") is None
        assert find_molecule_engine(None) is None
