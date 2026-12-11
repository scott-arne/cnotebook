"""OpenEye and RDKit drawings of the same coordinates agree within the C4 tolerances."""

import pytest

pytest.importorskip("openeye.oedepict")
pytest.importorskip("rdkit.Chem")

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import make_depiction, render_molecule
from cnotebook.styles import OPENEYE
from tests.parity import TOLERANCES, drawing_unit_px, failures, known_gap, measure_pair, parity_corpus, shared_pair

_METRICS = (*TOLERANCES, "wrong_colours")
_CASES = [
    pytest.param(name, smiles, scale, metric, id=f"{name}-{scale}-{metric}",
                 marks=[pytest.mark.xfail(strict=True, reason=known_gap(name, metric, scale))]
                 if known_gap(name, metric, scale) else [])
    for name, smiles in parity_corpus()
    for scale in (0.6, 1.0)
    for metric in _METRICS
]
_cache: dict[tuple[str, float], dict[str, float]] = {}


def _metrics(name, smiles, scale):
    key = (name, scale)
    if key not in _cache:
        oemol, rdmol = shared_pair(smiles)
        ctx = CNotebookContext(image_format="svg", structure_scale=scale)
        oe_svg = render_molecule(oemol, format="svg", ctx=ctx).decode()
        rd_svg = render_molecule(rdmol, format="svg", ctx=ctx).decode()
        _cache[key] = measure_pair(oe_svg, rd_svg, rdmol, OPENEYE,
                                   oe_unit_px=drawing_unit_px(make_depiction(oemol, ctx=ctx).display),
                                   rd_unit_px=drawing_unit_px(make_depiction(rdmol, ctx=ctx).display))
    return _cache[key]


class TestParity:
    """One test per corpus molecule, structure scale and metric."""

    @pytest.mark.parametrize(("name", "smiles", "scale", "metric"), _CASES)
    def test_metric_within_tolerance(self, name, smiles, scale, metric):
        """The metric is within its C4 tolerance (or the molecule cannot exercise it)."""
        metrics = _metrics(name, smiles, scale)
        if metric not in metrics:
            pytest.skip(f"{name} has nothing to measure for {metric}")
        assert metric not in failures(metrics), f"{name} {metric} = {metrics[metric]:.4f}"
