"""Each toolkit stays out of a process that only uses the other one (spec I3).

Every check runs in a child interpreter, because under pytest both toolkits are already
imported. A meta-path finder placed first on ``sys.meta_path`` makes a toolkit look
uninstalled; ``importlib.util.find_spec`` sees the same ``ModuleNotFoundError`` an import does.
"""

import importlib.util
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)


def _installed(name: str) -> bool:
    """True when *name* is importable; a pytest plugin may preload OpenEye with ``__spec__`` unset."""
    try:
        return importlib.util.find_spec(name) is not None
    except ValueError:
        return True


_HAS = {name: _installed(name) for name in ("openeye", "rdkit", "pandas", "polars",
                                            "oepandas", "rdpandas", "oepolars", "rdpolars")}

_BLOCKER = textwrap.dedent("""
    import sys

    class _Block:
        def __init__(self, names):
            self.names = set(names)

        def find_spec(self, name, path=None, target=None):
            if name.split(".")[0] in self.names:
                raise ModuleNotFoundError(f"No module named {{name!r}} (blocked for this test)", name=name)
            return None

    sys.meta_path.insert(0, _Block({blocked!r}))
""")


def _run(code: str, *, blocked: tuple[str, ...] = (), **env_overrides: str) -> subprocess.CompletedProcess:
    """Run *code* in a child with *blocked* top-level packages made unimportable.

    :param code: Python source run after the blocker is installed.
    :param blocked: Top-level package names to block.
    :param env_overrides: Extra environment variables for the child.
    :returns: The completed process.
    """
    env = {**os.environ, **env_overrides}
    # An inherited engine setting would change what the child resolves; only a test sets one.
    if "CNOTEBOOK_ENGINE" not in env_overrides:
        env.pop("CNOTEBOOK_ENGINE", None)
    env["PYTHONPATH"] = os.pathsep.join(part for part in (_REPO_ROOT, env.get("PYTHONPATH")) if part)
    source = _BLOCKER.format(blocked=sorted(blocked)) + textwrap.dedent(code)
    return subprocess.run([sys.executable, "-c", source], capture_output=True, text=True, env=env,
                          cwd=_REPO_ROOT, check=False, timeout=600)


def _last_line(result: subprocess.CompletedProcess) -> str:
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout.strip().splitlines()[-1]


_RDKIT_WORK = textwrap.dedent("""
    import sys
    from rdkit import Chem
    import cnotebook
    from cnotebook.core.align import create_aligner

    mol = Chem.MolFromSmiles("c1ccccc1O")
    ref = Chem.MolFromSmiles("c1ccccc1")
    cnotebook.render_molecule(mol, format="svg")
    cnotebook.render_molecule(mol, format="png")
    cnotebook.highlight_smarts(mol, "c1ccccc1")
    create_aligner(ref, method="mcss")(Chem.Mol(mol))
    cnotebook.display(mol)
""")

_OPENEYE_WORK = textwrap.dedent("""
    import sys
    from openeye import oechem
    import cnotebook
    from cnotebook.core.align import create_aligner

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    ref = oechem.OEGraphMol()
    oechem.OESmilesToMol(ref, "c1ccccc1")
    cnotebook.render_molecule(mol, format="svg")
    cnotebook.render_molecule(mol, format="png")
    cnotebook.highlight_smarts(mol, "c1ccccc1")
    create_aligner(ref, method="mcss")(oechem.OEGraphMol(mol))
    cnotebook.display(mol)
""")


@pytest.mark.skipif(not _HAS["rdkit"], reason="needs RDKit")
class TestRdkitOnly:
    """OpenEye blocked: everything an RDKit user does works."""

    def test_rdkit_workflow_with_openeye_blocked(self):
        """Render, highlight, align and display an RDKit molecule."""
        result = _run(_RDKIT_WORK + "\nprint('ok', 'openeye' in sys.modules)", blocked=("openeye", "oepandas", "oepolars"))
        assert _last_line(result) == "ok False"

    def test_available_engines_reports_rdkit_only(self):
        """The registry finds RDKit and not the blocked toolkit."""
        result = _run("import cnotebook.engines as e; print(e.available_engines())", blocked=("openeye",))
        assert _last_line(result) == "('rdkit',)"


@pytest.mark.skipif(not _HAS["openeye"], reason="needs OpenEye")
class TestOpenEyeOnly:
    """RDKit blocked: everything an OpenEye user does works."""

    def test_openeye_workflow_with_rdkit_blocked(self):
        """Render, highlight, align and display an OpenEye molecule."""
        result = _run(_OPENEYE_WORK + "\nprint('ok', 'rdkit' in sys.modules)", blocked=("rdkit", "rdpandas", "rdpolars"))
        assert _last_line(result) == "ok False"


class TestNeither:
    """With neither toolkit, the import error names both extras."""

    def test_import_names_the_extras(self):
        """``import cnotebook`` fails with an ImportError that tells the user what to install."""
        result = _run("import cnotebook", blocked=("openeye", "rdkit"))
        assert result.returncode != 0
        assert "ImportError" in result.stderr
        assert "cnotebook[openeye]" in result.stderr and "cnotebook[rdkit]" in result.stderr


@pytest.mark.skipif(not (_HAS["openeye"] and _HAS["rdkit"]), reason="needs OpenEye and RDKit")
class TestBothInstalled:
    """With both installed, using one toolkit never imports the other."""

    def test_import_imports_neither_toolkit(self):
        """``import cnotebook`` costs no toolkit."""
        result = _run("import sys, cnotebook; print(sorted(m for m in ('openeye', 'rdkit') if m in sys.modules))")
        assert _last_line(result) == "[]"

    def test_rdkit_work_leaves_openeye_out(self):
        """Display, render, highlight and align an RDKit molecule."""
        result = _run(_RDKIT_WORK + "\nprint('openeye' in sys.modules)")
        assert _last_line(result) == "False"

    def test_openeye_work_leaves_rdkit_out(self):
        """Display, render, highlight and align an OpenEye molecule."""
        result = _run(_OPENEYE_WORK + "\nprint('rdkit' in sys.modules)")
        assert _last_line(result) == "False"

    @pytest.mark.skipif(not (_HAS["pandas"] and _HAS["rdpandas"] and _HAS["polars"] and _HAS["rdpolars"]),
                        reason="needs pandas, polars, rdpandas and rdpolars")
    def test_rd_dataframes_leave_openeye_out(self):
        """rdpandas and rdpolars columns and their .chem calls do not import OpenEye."""
        code = """
            import sys
            import pandas as pd, polars as pl, rdpandas, rdpolars
            import cnotebook
            from rdkit import Chem
            from cnotebook.pandas_ext import render_dataframe
            mols = [Chem.MolFromSmiles("c1ccccc1O")]
            s = pd.Series(mols, dtype=rdpandas.MoleculeDtype())
            s.chem.highlight("c1ccccc1")
            render_dataframe(pd.DataFrame({"mol": s}))
            pl.DataFrame([pl.Series("mol", mols, dtype=rdpolars.MoleculeType())]).chem.highlight("mol", "c1ccccc1")
            print("openeye" in sys.modules)
        """
        assert _last_line(_run(code)) == "False"

    @pytest.mark.skipif(not (_HAS["pandas"] and _HAS["oepandas"] and _HAS["polars"] and _HAS["oepolars"]),
                        reason="needs pandas, polars, oepandas and oepolars")
    def test_oe_dataframes_leave_rdkit_out(self):
        """oepandas and oepolars columns and their .chem calls do not import RDKit."""
        code = """
            import sys
            import pandas as pd, polars as pl, oepandas, oepolars
            import cnotebook
            from openeye import oechem
            from cnotebook.pandas_ext import render_dataframe
            mol = oechem.OEGraphMol()
            oechem.OESmilesToMol(mol, "c1ccccc1O")
            s = pd.Series([mol], dtype=oepandas.MoleculeDtype())
            s.chem.highlight("c1ccccc1")
            render_dataframe(pd.DataFrame({"mol": s}))
            pl.DataFrame([pl.Series("mol", [mol], dtype=oepolars.MoleculeType())]).chem.highlight("mol", "c1ccccc1")
            print("rdkit" in sys.modules)
        """
        assert _last_line(_run(code)) == "False"

    def test_creating_from_text_under_auto_may_import_openeye_for_the_licence_check(self):
        """The one allowed path: ``auto`` checks the OpenEye licence when cnotebook makes a molecule."""
        code = """
            import sys
            import cnotebook
            from cnotebook.engines import default_engine
            engine = default_engine()
            engine.from_smiles("CCO")
            print(engine.name, "openeye" in sys.modules)
        """
        line = _last_line(_run(code))
        name, imported = line.split()
        assert imported == "True"
        assert name in ("openeye", "rdkit")

    def test_creating_from_text_under_rdkit_leaves_openeye_out(self):
        """An explicit engine never triggers the licence check."""
        code = """
            import sys
            import cnotebook
            from cnotebook.engines import default_engine
            default_engine().from_smiles("CCO")
            print("openeye" in sys.modules)
        """
        assert _last_line(_run(code, CNOTEBOOK_ENGINE="rdkit")) == "False"
