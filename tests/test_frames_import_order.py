"""With all four molecule DataFrame packages installed, import order does not matter.

Import order is fixed per process, so each order runs in a child interpreter with this
checkout first on ``PYTHONPATH``.
"""

import importlib.util
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
_PACKAGES = ("pandas", "polars", "oepandas", "oepolars", "rdpandas", "rdpolars", "openeye", "rdkit")


def _installed(name: str) -> bool:
    """True when *name* is importable; a pytest plugin may preload openeye with ``__spec__`` unset."""
    try:
        return importlib.util.find_spec(name) is not None
    except ValueError:
        return True


pytestmark = pytest.mark.skipif(
    not all(_installed(name) for name in _PACKAGES),
    reason="needs pandas, polars, oepandas, oepolars, rdpandas, rdpolars, OpenEye and RDKit",
)

_BODY = textwrap.dedent("""
    import pandas as pd
    import polars as pl
    import oepandas, oepolars, rdpandas, rdpolars
    import cnotebook
    from openeye import oechem
    from rdkit import Chem

    from cnotebook.frames.providers import frame_providers, mixed_toolkit_error
    from cnotebook.pandas_ext import render_dataframe
    from cnotebook.polars_ext import render_polars_dataframe

    assert sorted(p.name for p in frame_providers("pandas")) == ["oepandas", "rdpandas"]
    assert sorted(p.name for p in frame_providers("polars")) == ["oepolars", "rdpolars"]

    oe_mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(oe_mol, "c1ccccc1O")
    rd_mol = Chem.MolFromSmiles("c1ccccc1O")

    df = pd.DataFrame({"oe": pd.Series([oe_mol], dtype=oepandas.MoleculeDtype()),
                       "rd": pd.Series([rd_mol], dtype=rdpandas.MoleculeDtype())})
    for column in ("oe", "rd"):
        df[column].chem.set_render_options(image_format="svg")
        df[column].chem.highlight("c1ccccc1")
    assert render_dataframe(df).count("<svg") == 2
    try:
        df.chem.reset_depictions()
    except mixed_toolkit_error("pandas") as exc:
        assert isinstance(exc, TypeError)
        assert type(exc) is pd.Series.chem.MixedToolkitError
    else:
        raise AssertionError("pandas: no MixedToolkitError")

    frame = pl.DataFrame([pl.Series("oe", [oe_mol], dtype=oepolars.MoleculeType()),
                          pl.Series("rd", [rd_mol], dtype=rdpolars.MoleculeType())])
    frame = frame.chem.highlight("oe", "c1ccccc1").chem.highlight("rd", "c1ccccc1")
    assert render_polars_dataframe(frame).count("<img") + render_polars_dataframe(frame).count("<svg") >= 2
    try:
        frame.chem.reset_depictions()
    except mixed_toolkit_error("polars") as exc:
        assert type(exc) is pl.Series.chem.MixedToolkitError
    else:
        raise AssertionError("polars: no MixedToolkitError")
    print("OK")
""")

_ORDERS = {
    "oe-first": "import oepandas, oepolars, rdpandas, rdpolars",
    "rd-first": "import rdpandas, rdpolars, oepandas, oepolars",
}


def _run(code: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(part for part in (_REPO_ROOT, env.get("PYTHONPATH")) if part)
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env,
                          cwd=_REPO_ROOT, check=False, timeout=600)


class TestImportOrder:
    """Each package order, with cnotebook imported before and after the packages."""

    @pytest.mark.parametrize("order", sorted(_ORDERS))
    @pytest.mark.parametrize("cnotebook_first", [True, False], ids=["cnotebook-first", "cnotebook-last"])
    def test_accessors_work_in_every_order(self, order, cnotebook_first):
        """Providers, cnotebook methods, rendering and the mixed-toolkit error all work."""
        prelude = ("import cnotebook\n" if cnotebook_first else "") + _ORDERS[order] + "\n"
        result = _run(prelude + _BODY)
        assert result.returncode == 0, result.stdout + result.stderr
        assert result.stdout.strip().splitlines()[-1] == "OK"
