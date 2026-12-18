"""Highlights that name no colour take the colours of the style they are drawn with (spec B1)."""

import re

import pytest

from cnotebook.core import columnops
from cnotebook.core.context import CNotebookContext
from cnotebook.core.depiction import highlight_alerts, render_summary
from cnotebook.core.helpers import create_structure_highlighter
from cnotebook.core.render import make_depiction
from cnotebook.core.types import CONTRAST_COLORS, LIGHT_BLUE, LIGHT_COLORS
from cnotebook.styles import OPENEYE

CUSTOM = OPENEYE.derive(
    "custom-highlight-colors",
    highlight_color="#cc3300",
    highlight_palette=["#00aa55", "#aa00aa"],
    contrast_palette=["#3355ff", "#ffaa00"],
)

# OpenEye stamps each SVG with its creation time to the second, so two renders compared
# byte for byte differ whenever the clock ticks between them.
_CREATION_DATE = re.compile(rb"<!-- Creation Date [^>]*?-->")


def _undated(data):
    if isinstance(data, str):
        return _CREATION_DATE.sub(b"", data.encode()).decode()
    return _CREATION_DATE.sub(b"", data)


def _openeye_mol(smiles):
    oechem = pytest.importorskip("openeye.oechem")
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    return mol


def _rdkit_mol(smiles):
    chem = pytest.importorskip("rdkit.Chem")
    return chem.MolFromSmiles(smiles)


@pytest.fixture(params=["openeye", "rdkit"])
def make_mol(request):
    return _openeye_mol if request.param == "openeye" else _rdkit_mol


def _ctx(style=CUSTOM):
    return CNotebookContext(image_format="svg", style=style)


def _column_svg(mol, colors):
    ctx = _ctx()
    [depiction] = columnops.build_highlight_column([mol], ["c1ccccc1"], colors=colors, ctx=ctx)
    return _undated(depiction.render(ctx).data)


def test_highlight_column_uses_the_style_palette(make_mol):
    mol = make_mol("c1ccccc1CO")
    drawn = _column_svg(mol, None)
    assert drawn == _column_svg(mol, [CUSTOM.highlight_palette])
    assert drawn != _column_svg(mol, [LIGHT_COLORS])


def _alert_svg(mol, colors):
    groups = [(f"g{i}", color, ((i, i + 1),)) for i, color in enumerate(colors)]
    return _undated(highlight_alerts(mol, groups, ctx=_ctx()).data)


def test_alerts_use_the_contrast_palette_then_the_highlight_color(make_mol):
    """Two groups take the contrast palette; the third, beyond it, takes highlight_color."""
    mol = make_mol("c1ccccc1CCO")
    drawn = _alert_svg(mol, [None, None, None])
    expected = [*CUSTOM.contrast_palette, CUSTOM.highlight_color]
    assert drawn == _alert_svg(mol, expected)
    assert drawn != _alert_svg(mol, [*list(CONTRAST_COLORS)[:2], CUSTOM.highlight_color])


def test_summary_legend_uses_the_contrast_palette(make_mol):
    html = render_summary(make_mol("c1ccccc1CCO"), [("acid", None, ((0, 1),))], [], ctx=_ctx())
    first = CUSTOM.contrast_palette[0]
    assert f"#{first.r:02X}{first.g:02X}{first.b:02X}" in html


def _highlighter_svg(mol, color, style="overlay_default"):
    ctx = _ctx()
    depiction = make_depiction(mol, ctx=ctx, apply_callbacks=False)
    display = depiction.engine.copy_display(depiction.display)
    create_structure_highlighter("c1ccccc1", color=color, style=style)(display)
    return _undated(depiction.engine.render_display(display, ctx).data)


@pytest.mark.parametrize("style", ["overlay_default", "ball_and_stick"])
def test_structure_highlighter_without_color_uses_the_display_style(make_mol, style):
    mol = make_mol("c1ccccc1CO")
    drawn = _highlighter_svg(mol, None, style)
    assert drawn == _highlighter_svg(mol, CUSTOM.highlight_palette, style)
    assert drawn != _highlighter_svg(mol, LIGHT_COLORS, style)


def test_openeye_preset_values_match_the_4x_constants():
    """Under ``openeye`` the style colours are the 4.x defaults, so 4.x output is unchanged."""
    assert OPENEYE.highlight_palette == LIGHT_COLORS
    assert OPENEYE.contrast_palette == CONTRAST_COLORS
    assert OPENEYE.highlight_color == LIGHT_BLUE
