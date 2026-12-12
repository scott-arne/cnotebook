"""Loading molecules with the RDKit engine (spec D6)."""

import base64

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem
from rdkit.Chem import AllChem

from cnotebook import engines
from cnotebook.core import io as cio
from cnotebook.core.errors import EngineCapabilityError, EngineUnavailableError

ETHANOL_INCHI = "InChI=1S/C2H6O/c1-2-3/h3H,2H2,1H3"
ETHANOL_MOL2 = """@<TRIPOS>MOLECULE
ethanol
 3 2 0 0 0
SMALL
NO_CHARGES

@<TRIPOS>ATOM
      1 C1          0.0000    0.0000    0.0000 C.3       1 UNL1        0.0000
      2 C2          1.5200    0.0000    0.0000 C.3       1 UNL1        0.0000
      3 O1          2.0300    1.4300    0.0000 O.3       1 UNL1        0.0000
@<TRIPOS>BOND
     1     1     2    1
     2     2     3    1
"""


def _sdf(*smiles):
    blocks = []
    for i, smi in enumerate(smiles):
        mol = Chem.MolFromSmiles(smi)
        mol.SetProp("_Name", f"mol{i}")
        AllChem.Compute2DCoords(mol)
        blocks.append(Chem.MolToMolBlock(mol) + "$$$$\n")
    return "".join(blocks)


def _is_rdkit(mol):
    found = engines.engine_for(mol)
    return found is not None and found[0].name == "rdkit"


class TestLoadMolecules:
    """load_molecules(..., engine="rdkit") for each text format RDKit reads."""

    def test_smiles(self):
        """One molecule per line, titles kept."""
        mols = cio.load_molecules("CCO ethanol\nc1ccccc1 benzene\n", "smiles", engine="rdkit")
        assert [m.GetNumAtoms() for m in mols] == [3, 6]
        assert all(_is_rdkit(m) for m in mols)

    def test_invalid_smiles_reports_the_line(self):
        """A bad record names its 1-based line, as in 4.x."""
        with pytest.raises(cio.MoleculeParseError, match="line 2"):
            cio.load_molecules("CCO\nC1CC\n", "smiles", engine="rdkit")

    def test_inchi(self):
        """InChI strings parse to molecules."""
        mol = cio.load_molecule(ETHANOL_INCHI, "inchi", engine="rdkit")
        assert Chem.MolToSmiles(mol) == "CCO"

    def test_sdf_keeps_every_record_and_title(self):
        """Each SDF record becomes one molecule with its title."""
        mols = cio.load_molecules(_sdf("CCO", "CCN"), "sdf", engine="rdkit")
        assert [m.GetProp("_Name") for m in mols] == ["mol0", "mol1"]

    def test_mol(self):
        """A single MOL block."""
        mol = cio.load_molecule(_sdf("CCO").replace("$$$$\n", ""), "mol", engine="rdkit")
        assert mol.GetNumAtoms() == 3

    def test_mol2_as_far_as_rdkit_parses(self):
        """MOL2 loads what MolFromMol2Block reads; a file without hydrogens keeps three heavy atoms."""
        mol = cio.load_molecule(ETHANOL_MOL2, "mol2", engine="rdkit")
        assert mol.GetNumHeavyAtoms() == 3
        assert mol.GetProp("_Name") == "ethanol"

    def test_pdb(self):
        """A PDB block keeps residue information."""
        block = Chem.MolToPDBBlock(Chem.MolFromSequence("GA"))
        mol = cio.load_molecule(block, "pdb", engine="rdkit")
        assert mol.GetAtomWithIdx(0).GetPDBResidueInfo().GetResidueName() == "GLY"

    def test_oeb_raises_capability_error(self):
        """OEB needs OpenEye; RDKit raises EngineCapabilityError, not a parse error."""
        data = base64.b64encode(b"not really oeb").decode("ascii")
        with pytest.raises(EngineCapabilityError, match="oeb"):
            cio.load_molecules(data, "oeb", encoding="base64", engine="rdkit")

    @pytest.mark.parametrize("fmt", ["oeb", "oedb", "oedu"])
    def test_engine_read_rejects_openeye_formats(self, fmt):
        """The engine refuses OpenEye's binary formats before reading anything."""
        with pytest.raises(EngineCapabilityError):
            engines.get_engine("rdkit").read(b"", fmt)

    def test_default_engine_preference(self):
        """engine=None uses the default engine."""
        engines.set_engine_preference("rdkit")
        try:
            assert _is_rdkit(cio.load_molecule("CCO", "smiles"))
        finally:
            engines.set_engine_preference(None)

    def test_load_design_unit_without_openeye(self, monkeypatch):
        """Design units exist only in OpenEye: EngineUnavailableError when it is missing."""
        def unavailable(name):
            raise EngineUnavailableError(name, "not installed")

        # Task 9's io.py binds get_engine by name, so patch it where it is looked up
        monkeypatch.setattr(cio, "get_engine", unavailable)
        with pytest.raises(EngineUnavailableError):
            cio.load_design_unit(base64.b64encode(b"x").decode("ascii"))


# A record whose counts line is not a counts line: RDKit cannot parse it
MALFORMED_SDF_RECORD = "broken\n\n\nnot a counts line\nM  END\n$$$$\n"
MALFORMED_MOL2_RECORD = "@<TRIPOS>MOLECULE\nbroken\n 3 2 0 0 0\nSMALL\nNO_CHARGES\n\n@<TRIPOS>ATOM\n garbage\n"


class TestMalformedFirstRecord:
    """load_molecule reports a first record that does not parse; load_molecules skips it."""

    @pytest.mark.parametrize(
        ("fmt", "data"),
        [
            ("sdf", MALFORMED_SDF_RECORD + _sdf("CCO")),
            ("mol2", MALFORMED_MOL2_RECORD + ETHANOL_MOL2),
        ],
    )
    def test_load_molecule_raises_instead_of_returning_the_second_record(self, fmt, data):
        """The first record is the one asked for, so a later record must not stand in for it."""
        with pytest.raises(cio.MoleculeParseError, match="record 1"):
            cio.load_molecule(data, fmt, engine="rdkit")

    @pytest.mark.parametrize(
        ("fmt", "data", "title"),
        [
            ("sdf", MALFORMED_SDF_RECORD + _sdf("CCO"), "mol0"),
            ("mol2", MALFORMED_MOL2_RECORD + ETHANOL_MOL2, "ethanol"),
        ],
    )
    def test_load_molecules_still_skips_the_bad_record(self, fmt, data, title):
        """Stream formats keep skipping records RDKit cannot parse."""
        mols = cio.load_molecules(data, fmt, engine="rdkit")
        assert [m.GetProp("_Name") for m in mols] == [title]

    def test_load_molecule_bad_first_smiles_line(self):
        """SMILES already raises for a bad line, so the second line is never returned."""
        with pytest.raises(cio.MoleculeParseError, match="line 1"):
            cio.load_molecule("C1CC bad\nCCO good\n", "smiles", engine="rdkit")
