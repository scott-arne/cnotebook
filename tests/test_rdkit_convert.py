"""C3D conversion of RDKit molecules (spec D7)."""

import warnings

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem
from rdkit.Chem import AllChem

from cnotebook.core.convert import convert_conformers, convert_map, convert_molecule
from cnotebook.core.errors import CNotebookWarning


def _z_values(sdf):
    lines = sdf.splitlines()
    counts = lines[3]
    natoms = int(counts[:3])
    return [float(line[20:30]) for line in lines[4:4 + natoms]]


class TestConvertMolecule:
    """ETKDGv3 replaces Omega; PDB for residues, otherwise SDF."""

    def test_2d_molecule_gets_3d_coordinates(self):
        """A molecule without 3D coordinates is embedded on a copy, with a warning naming ETKDG."""
        mol = Chem.MolFromSmiles("c1ccccc1O")
        mol.SetProp("_Name", "phenol")
        with pytest.warns(CNotebookWarning, match="ETKDG"):
            data = convert_molecule(mol)
        assert data.format == "sdf"
        assert data.name == "phenol"
        assert any(abs(z) > 1e-3 for z in _z_values(data.data))
        assert mol.GetNumConformers() == 0
        assert mol.GetNumAtoms() == 7

    def test_embedding_is_reproducible(self):
        """The fixed seed gives the same coordinates on every call."""
        mol = Chem.MolFromSmiles("CCCCO")
        with pytest.warns(CNotebookWarning):
            first = convert_molecule(mol).data
        with pytest.warns(CNotebookWarning):
            second = convert_molecule(mol).data
        assert first == second

    def test_generate_3d_false_sends_coordinates_as_they_are(self):
        """No embedding and no warning when generation is off."""
        mol = Chem.MolFromSmiles("CCO")
        AllChem.Compute2DCoords(mol)
        data = convert_molecule(mol, generate_3d=False)
        assert all(z == 0.0 for z in _z_values(data.data))

    def test_peptide_is_written_as_pdb(self):
        """More than one standard amino-acid residue means PDB."""
        data = convert_molecule(Chem.MolFromSequence("GAV"), generate_3d=False)
        assert data.format == "pdb"
        assert "GLY" in data.data

    def test_single_residue_is_written_as_sdf(self):
        """One residue is not enough for PDB."""
        assert convert_molecule(Chem.MolFromSequence("G"), generate_3d=False).format == "sdf"


class TestConvertConformers:
    """Multi-conformer RDKit molecules become frames."""

    def test_one_record_per_conformer(self):
        """Three conformers give three SDF records."""
        mol = Chem.AddHs(Chem.MolFromSmiles("CCCCO"))
        AllChem.EmbedMultipleConfs(mol, 3, randomSeed=42)
        data = convert_conformers(mol, name="confs")
        assert data.frames is True
        assert data.data.count("$$$$") == 3

    def test_single_conformer_is_refused_with_an_rdkit_hint(self):
        """The error suggests RDKit's conformer generator."""
        mol = Chem.AddHs(Chem.MolFromSmiles("CCO"))
        AllChem.EmbedMolecule(mol, randomSeed=42)
        with pytest.raises(ValueError, match="EmbedMultipleConfs"):
            convert_conformers(mol)

    def test_c3d_add_conformers_accepts_rdkit(self):
        """C3D.add_conformers takes an RDKit molecule with several conformers."""
        pytest.importorskip("anywidget")
        from cnotebook.c3d import C3D

        mol = Chem.AddHs(Chem.MolFromSmiles("CCCCO"))
        AllChem.EmbedMultipleConfs(mol, 2, randomSeed=42)
        viewer = C3D()
        assert viewer.add_conformers(mol, name="butanol") is viewer


class TestUnsanitizedMolecules:
    """Molecules read without sanitization, or that fail it, convert or fail cleanly."""

    def test_unsanitized_molecule_is_embedded(self):
        """A valid molecule parsed with sanitization off still gets 3D coordinates."""
        mol = Chem.MolFromSmiles("c1ccccc1O", sanitize=False)
        with pytest.warns(CNotebookWarning, match="ETKDG"):
            data = convert_molecule(mol)
        assert any(abs(z) > 1e-3 for z in _z_values(data.data))
        assert mol.GetNumConformers() == 0

    def test_unsanitizable_molecule_fails_with_a_value_error(self):
        """Embedding a molecule that does not sanitize raises the protocol's ValueError."""
        mol = Chem.MolFromSmiles("c1cccc1", sanitize=False)
        mol.SetProp("_Name", "broken")
        with pytest.raises(ValueError, match="Failed to generate 3D coordinates for molecule 'broken'"):
            convert_molecule(mol)

    def test_unkekulizable_molecule_is_written_without_embedding(self):
        """SDF and PDB writing do not fail on aromatic flags that cannot be kekulized."""
        from cnotebook import engines

        engine = engines.get_engine("rdkit")
        mol = Chem.MolFromSmiles("c1cccc1", sanitize=False)
        data = convert_molecule(mol, generate_3d=False)
        assert data.format == "sdf"
        assert data.data.endswith("$$$$\n")
        assert engine.to_pdb(mol).count("HETATM") == 5


class TestMapsWithoutOpenEye:
    """File-path maps need no toolkit."""

    def test_path_map(self, tmp_path):
        """A CCP4 path is embedded as base64 whatever engine is installed."""
        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x00" * 16)
        data = convert_map(path)
        assert data.format == "ccp4"
        assert data.encoding == "base64"


def test_lacks_3d_warning_points_at_the_callers_file():
    from cnotebook import C3D
    mol = Chem.MolFromSmiles("CCO")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        C3D().add_molecule(mol)
        C3D().add_molecules([mol])
    lacking = [w for w in caught if "lacks 3D coordinates" in str(w.message)]
    assert len(lacking) == 2
    assert {w.filename for w in lacking} == {__file__}
