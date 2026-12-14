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


class TestDefaultHighlightStyle:
    """``HighlightStyle.DEFAULT`` takes the ``highlight_style`` of the display's style (spec B1)."""

    @staticmethod
    def _svg(style, highlight_style):
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import Depiction, make_depiction
        from cnotebook.core.types import Color, Highlight

        ctx = CNotebookContext(image_format="svg", style=style)
        base = make_depiction(_mol("c1ccccc1CO"), ctx=ctx, apply_callbacks=False)
        engine = base.engine
        matches = tuple(engine.substructure_matches(base.mol, engine.from_smarts("c1ccccc1")))
        rule = Highlight(matches=matches, color=Color(255, 0, 0), style=highlight_style)
        return Depiction(engine, base.mol, ctx, rules=(rule,), apply_callbacks=False).render(ctx).data

    def test_default_under_a_lasso_style_draws_a_lasso(self):
        from cnotebook.core.types import HighlightStyle
        from cnotebook.styles import OPENEYE

        lasso = OPENEYE.derive("lassodef", highlight_style="lasso")
        drawn = self._svg(lasso, HighlightStyle.DEFAULT)
        assert drawn == self._svg(lasso, HighlightStyle.LASSO)
        assert drawn != self._svg(lasso, HighlightStyle.COLOR)

    def test_default_under_openeye_is_the_color_style(self):
        from cnotebook.core.types import HighlightStyle

        assert self._svg("openeye", HighlightStyle.DEFAULT) == self._svg("openeye", HighlightStyle.COLOR)
