"""OpenEye 3D and I/O engine methods behind cnotebook.core.convert and cnotebook.core.io."""

import ast
from pathlib import Path

import pytest

oechem = pytest.importorskip("openeye.oechem")

from cnotebook.core import viewer3d
from cnotebook.core.errors import MoleculeReadError
from cnotebook.engines import get_engine


def _mol(smiles: str):
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    return mol


class TestRead:
    """Engine.read keeps the 4.x parsing rules and messages."""

    def test_smiles_skips_blank_lines_and_keeps_titles(self):
        """Blank lines are skipped; a title after the SMILES is kept."""
        mols = list(get_engine("openeye").read("CCO ethanol\n\nc1ccccc1\n", "smiles"))
        assert [m.GetTitle() for m in mols] == ["ethanol", ""]

    def test_smiles_error_names_the_line(self):
        """A bad record reports its 1-based line number."""
        with pytest.raises(MoleculeReadError, match="line 3"):
            list(get_engine("openeye").read("CCO\n\nC1CC\n", "smiles"))

    def test_smiles_is_lazy(self):
        """Taking the first record does not parse later broken lines."""
        first = next(iter(get_engine("openeye").read("CCO\nC1CC\n", "smiles")))
        assert first.NumAtoms() == 3

    def test_inchi_error(self):
        """Unparsable InChI raises the typed error."""
        with pytest.raises(MoleculeReadError, match="Could not parse InChI"):
            list(get_engine("openeye").read("garbage", "inchi"))


    @pytest.mark.parametrize("fmt", ["smiles", "inchi"])
    def test_non_utf8_bytes_raise_the_typed_error(self, fmt):
        with pytest.raises(MoleculeReadError, match="UTF-8"):
            list(get_engine("openeye").read(b"\xff\xfe", fmt))

    @pytest.mark.parametrize(("text", "fmt"), [("CC(\n", "smiles"), ("InChI=bogus", "inchi")])
    def test_parse_diagnostics_stay_off_stderr(self, capfd, text, fmt):
        with pytest.raises(MoleculeReadError):
            list(get_engine("openeye").read(text, fmt))
        assert capfd.readouterr().err == ""

    def test_malformed_stream_record_is_skipped_with_openeye_warning(self, capfd):
        """A bad SDF record is skipped, and OpenEye's warning is the only sign of it, so it stays."""
        engine = get_engine("openeye")
        good = engine.to_sdf(_mol("CCO"))
        bad = good.replace("  2  3  1  0  0  0  0", "  2  9  1  0  0  0  0")
        assert bad != good
        capfd.readouterr()
        mols = list(engine.read(good + bad + engine.to_sdf(_mol("CCN")), "sdf"))
        assert [engine.num_atoms(m) for m in mols] == [3, 3]
        assert "Error reading molecule" in capfd.readouterr().err

class TestConvert:
    """3D conversion methods."""

    def test_conformers_rejects_single_conformer_types(self):
        """An OEGraphMol holds no conformers at all."""
        with pytest.raises(TypeError, match="OEMCMolBase"):
            get_engine("openeye").conformers(_mol("CCO"))

    def test_ensure_3d_reports_generation_and_leaves_the_source(self):
        """A 0D molecule gets a generated 3D copy."""
        mol = _mol("CCO")
        work, generated = get_engine("openeye").ensure_3d(mol, generate=True)
        assert generated and work is not mol
        assert work.GetDimension() == 3 and mol.GetDimension() == 0

    def test_ensure_3d_without_generation_returns_the_input(self):
        """generate=False sends the coordinates as they are."""
        mol = _mol("CCO")
        assert get_engine("openeye").ensure_3d(mol, generate=False) == (mol, False)


    def test_scalar_grid_type_error_names_only_the_grid(self):
        with pytest.raises(TypeError, match=r"^Expected an oegrid\.OEScalarGrid, got object$"):
            get_engine("openeye").scalar_grid_to_ccp4(object())

class TestViewerIsToolkitFree:
    """The 3D viewer payload builder does not import conversion code."""

    def test_viewer3d_imports_moldata_not_convert(self):
        """viewer3d.py takes MoleculeData from cnotebook.core.moldata."""
        tree = ast.parse(Path(viewer3d.__file__).read_text(encoding="utf-8"))
        modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        assert "cnotebook.core.moldata" in modules
        assert "cnotebook.core.convert" not in modules

    def test_moldata_imports_nothing_from_cnotebook(self):
        """moldata.py depends on the standard library only."""
        from cnotebook.core import moldata

        tree = ast.parse(Path(moldata.__file__).read_text(encoding="utf-8"))
        imported = {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        imported |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        assert not any(name.split(".")[0] in ("cnotebook", "openeye", "rdkit") for name in imported)
