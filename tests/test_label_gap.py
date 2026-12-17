"""The atom_label_gap style field: white space between a bond's end and its label, on both engines."""

import io
import itertools
import warnings

import pytest

Image = pytest.importorskip("PIL.Image")

from cnotebook.core.render import render_molecule
from cnotebook.styles import OPENEYE

STRUCTURE_SCALE = 2.0
"""75 px bonds, so whole-pixel rounding stays small against the gap."""

FONT_PX = 16 * STRUCTURE_SCALE * 1.15
"""Label font size at STRUCTURE_SCALE with the default label font scale of 1.15."""


def _clearance_px(png):
    """Smallest white run beside a long ink run (the bond) in any row, in logical pixels."""
    image = Image.open(io.BytesIO(png)).convert("L")
    width, height = image.size
    pixels = image.load()
    long_run = width // 4
    gaps = []
    for y in range(height):
        runs, start = [], None
        for x in range(width + 1):
            ink = x < width and pixels[x, y] < 220
            if ink and start is None:
                start = x
            elif not ink and start is not None:
                runs.append((start, x - 1))
                start = None
        for (a0, a1), (b0, b1) in itertools.pairwise(runs):
            if a1 - a0 > long_run or b1 - b0 > long_run:
                gaps.append(b0 - a1 - 1)
    return min(gaps) / 2  # PNGs are drawn at device pixel ratio 2


def _molecule(engine):
    """Chloromethane, which both engines lay out as one horizontal bond into the Cl label."""
    if engine == "openeye":
        oechem = pytest.importorskip("openeye.oechem")
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCl")
        return mol
    Chem = pytest.importorskip("rdkit.Chem")
    return Chem.MolFromSmiles("CCl")


@pytest.mark.parametrize("engine", ["openeye", "rdkit"])
@pytest.mark.parametrize("gap", [0.16, 0.19, 0.30])
def test_clearance_follows_the_style(engine, gap):
    """The measured white space is atom_label_gap font sizes, within a pixel and a half.

    The calibration was measured on macOS. On Linux OpenEye draws the label with another
    font, and the gap measures about 1.1 px wider there.
    """
    style = OPENEYE if gap == OPENEYE.atom_label_gap else OPENEYE.derive("gap", atom_label_gap=gap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        png = render_molecule(_molecule(engine), format="png", structure_scale=STRUCTURE_SCALE, style=style)
    assert _clearance_px(png) == pytest.approx(gap * FONT_PX, abs=1.5)
