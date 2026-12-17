"""The parity gallery generator draws its pairs at one scale and spares the committed PNGs."""

import importlib.util
import io
import sys
from pathlib import Path

import pytest

pytest.importorskip("openeye.oedepict")
pytest.importorskip("rdkit.Chem")

from PIL import Image

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import render_molecule
from tests.parity import shared_pair

ROOT = Path(__file__).resolve().parents[1]
_SCRIPT = ROOT / "scripts" / "parity_gallery.py"


def _load_gallery():
    """Load the generator by path; ``scripts`` is not a package.

    :returns: The ``parity_gallery`` module.
    """
    spec = importlib.util.spec_from_file_location("parity_gallery", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["parity_gallery"] = module
    spec.loader.exec_module(module)
    return module


gallery = _load_gallery()


@pytest.mark.parametrize("which", [0, 1])  # 0 = OpenEye, 1 = RDKit
def test_highlighted_png_is_drawn_at_the_plain_pairs_scale(which):
    oemol, rdmol = shared_pair("CC(=O)Oc1ccccc1C(=O)O")
    mol = (oemol, rdmol)[which]
    pctx = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
    plain = Image.open(io.BytesIO(render_molecule(mol, format="png", ctx=pctx))).size
    highlighted = Image.open(io.BytesIO(gallery._highlighted_png(mol, pctx))).size

    assert highlighted == plain


def test_index_html_is_not_written_next_to_the_committed_pngs(tmp_path):
    assert gallery._writes_index(ROOT / "docs" / "_static" / "parity") is False
    assert gallery._writes_index(tmp_path) is True
