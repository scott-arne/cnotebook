"""RDKit engine: object kinds, molecule helpers and 2D preparation (spec C1)."""

import warnings

import numpy as np
import pytest

Chem = pytest.importorskip("rdkit.Chem")
from rdkit.Chem import AllChem, rdDepictor

from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.types import ObjectKind, Orientation
from cnotebook.engines import engine_for, get_engine
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.rdkit import (
    ENGINE,
    depict,
)


def _extent(mol):
    pos = mol.GetConformer().GetPositions()
    return pos[:, 0].max() - pos[:, 0].min(), pos[:, 1].max() - pos[:, 1].min()


def _ring_bond_phases(mol):
    """Each ring bond's direction in degrees, modulo 60."""
    pos = mol.GetConformer().GetPositions()
    phases = []
    for bond in mol.GetBonds():
        if bond.IsInRing():
            dx, dy = pos[bond.GetEndAtomIdx(), :2] - pos[bond.GetBeginAtomIdx(), :2]
            phases.append(float(np.degrees(np.arctan2(dy, dx)) % 60.0))
    return phases


def _axis_offset(mol, target):
    """Angle in degrees between the coordinates' principal axis and *target* (0 is x, 90 is y)."""
    pos = mol.GetConformer().GetPositions()[:, :2]
    eigenvalues, eigenvectors = np.linalg.eigh(np.cov((pos - pos.mean(axis=0)).T))
    major = eigenvectors[:, int(np.argmax(eigenvalues))]
    offset = (np.degrees(np.arctan2(major[1], major[0])) - target) % 180.0
    return float(min(offset, 180.0 - offset))


class TestRegistry:
    """The registry hands RDKit objects to this engine."""

    def test_get_engine(self):
        """get_engine('rdkit') is the module's ENGINE."""
        assert get_engine("rdkit") is ENGINE
        assert ENGINE.name == "rdkit"
        assert ENGINE.capabilities == frozenset()

    def test_engine_for_molecule_and_query(self):
        """A Mol is a MOLECULE; a Mol with query atoms is a QUERY."""
        assert engine_for(Chem.MolFromSmiles("CCO")) == (ENGINE, ObjectKind.MOLECULE)
        assert engine_for(Chem.MolFromSmarts("[#6]~[#7,#8]")) == (ENGINE, ObjectKind.QUERY)

    def test_kind_of_other_objects(self):
        """Objects that are not RDKit molecules have no kind."""
        assert ENGINE.kind("CCO") is None
        assert ENGINE.kind(None) is None


class TestMolecules:
    """Validity, parsing and metadata."""

    def test_validity(self):
        """Valid, empty and unsanitizable molecules (spec C1)."""
        assert ENGINE.is_valid(Chem.MolFromSmiles("CCO"))
        assert not ENGINE.is_valid(Chem.Mol())
        pentavalent = ENGINE.from_smiles("C(C)(C)(C)(C)C")
        assert pentavalent.GetNumAtoms() == 6
        assert not ENGINE.is_valid(pentavalent)
        assert ENGINE.is_valid(Chem.MolFromSmarts("[#6]~[#7]"))

    def test_from_smiles_never_returns_none(self):
        """Unparsable SMILES gives an empty molecule."""
        mol = ENGINE.from_smiles("this is not smiles")
        assert isinstance(mol, Chem.Mol)
        assert mol.GetNumAtoms() == 0

    def test_from_smarts(self):
        """Valid SMARTS gives a query; invalid SMARTS raises ValueError naming the pattern."""
        assert ENGINE.kind(ENGINE.from_smarts("c1ccccc1")) is ObjectKind.QUERY
        with pytest.raises(ValueError, match=r"\[C"):
            ENGINE.from_smarts("[C")

    def test_title_and_sd_data(self):
        """_Name is the title; SD data is every non-private property, kept as strings."""
        mol = Chem.MolFromSmiles("CCO")
        assert ENGINE.title(mol) == ""
        mol.SetProp("_Name", "ethanol")
        mol.SetProp("IC50", "0012")
        mol.SetProp("_private", "hidden")
        assert ENGINE.title(mol) == "ethanol"
        assert ENGINE.sd_data(mol) == {"IC50": "0012"}

    def test_smiles_and_counts(self):
        """Canonical SMILES, SMARTS for queries, heavy atoms, atoms."""
        mol = Chem.AddHs(Chem.MolFromSmiles("OCC"))
        assert ENGINE.to_smiles(Chem.MolFromSmiles("OCC")) == "CCO"
        assert ENGINE.heavy_atom_count(mol) == 3
        assert ENGINE.num_atoms(mol) == 9
        assert ENGINE.to_smiles(Chem.MolFromSmarts("[#6]-[#8]")) == "[#6]-[#8]"

    def test_copy_is_independent(self):
        """copy() returns a new molecule; changes do not reach the source."""
        mol = Chem.MolFromSmiles("CCO")
        dup = ENGINE.copy(mol)
        dup.SetProp("_Name", "changed")
        assert dup is not mol
        assert not mol.HasProp("_Name")

    def test_to_sdf_writes_one_record(self):
        """Stage 5 I/O is implemented: to_sdf writes one terminated SDF record."""
        assert ENGINE.to_sdf(Chem.MolFromSmiles("CCO")).count("$$$$") == 1

    def test_openeye_only_members_raise(self):
        """Design units and scalar grids are OpenEye-only for good, with a capability error."""
        from cnotebook.core.types import EngineCapabilityError

        for call in (lambda: ENGINE.read_design_unit(b""), lambda: ENGINE.design_unit_to_pdb(object()),
                     lambda: ENGINE.scalar_grid_to_ccp4(object())):
            with pytest.raises(EngineCapabilityError) as info:
                call()
            assert info.value.engine == "rdkit"

    def test_engine_satisfies_protocol(self):
        """Every Engine protocol member exists (Stage 5 members as stubs)."""
        from cnotebook.engines.base import Engine

        assert isinstance(ENGINE, Engine)

    def test_induced_bonds_and_match_from_atoms(self):
        """Bonds join listed atoms only; missing atoms are dropped; order follows the molecule."""
        mol = Chem.MolFromSmiles("CCO")
        assert ENGINE.induced_bonds(mol, (2, 1, 0)) == ((0, 1), (1, 2))
        assert ENGINE.induced_bonds(mol, (0, 2)) == ()
        match = ENGINE.match_from_atoms(mol, (1, 0, 7))
        assert (match.atoms, match.bonds) == ((0, 1), ((0, 1),))

    def test_reference_kind(self):
        """SMARTS-derived molecules are queries; RDKit has no search objects."""
        assert ENGINE.reference_kind(Chem.MolFromSmarts("c1ccccc1")) == "query"
        assert ENGINE.reference_kind(Chem.MolFromSmiles("CCO")) == "molecule"
        assert ENGINE.reference_kind("CCO") is None


class TestPrepare2D:
    """prepare_2d works on a copy, keeps or computes coordinates, and leaves the CoordGen preference alone."""

    def test_never_modifies_the_source(self):
        """The caller's molecule keeps its atoms, conformers and coordinates."""
        mol = Chem.AddHs(Chem.MolFromSmiles("C[C@H](N)O"))
        AllChem.EmbedMolecule(mol, randomSeed=7)
        before = Chem.MolToMolBlock(mol)
        ENGINE.prepare_2d(mol, PrepareOptions())
        assert Chem.MolToMolBlock(mol) == before

    def test_keeps_existing_2d_coordinates(self):
        """clear_coords=None keeps 2D coordinates; True recomputes them."""
        mol = Chem.MolFromSmiles("c1ccccc1CCN")
        rdDepictor.Compute2DCoords(mol)
        conf = mol.GetConformer()
        conf.SetAtomPosition(0, (10.0, 10.0, 0.0))
        kept = ENGINE.prepare_2d(mol, PrepareOptions(suppress_hydrogens=False))
        assert tuple(kept.GetConformer().GetAtomPosition(0))[:2] == (10.0, 10.0)
        fresh = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=True, suppress_hydrogens=False))
        assert tuple(fresh.GetConformer().GetAtomPosition(0))[:2] != (10.0, 10.0)

    def test_3d_input_gets_2d_coordinates(self):
        """A 3D conformer is replaced by a 2D depiction."""
        mol = Chem.AddHs(Chem.MolFromSmiles("CCO"))
        AllChem.EmbedMolecule(mol, randomSeed=7)
        prepared = ENGINE.prepare_2d(mol, PrepareOptions())
        assert not prepared.GetConformer().Is3D()

    def test_clear_coords_false_computes_2d_for_coordinate_less_input(self):
        """clear_coords=False on a SMILES molecule computes 2D coordinates, as OpenEye does."""
        mol = Chem.MolFromSmiles("C[C@H](N)O")
        prepared = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=False))
        assert prepared.GetNumConformers() == 1
        assert not prepared.GetConformer().Is3D()
        assert mol.GetNumConformers() == 0

    def test_clear_coords_false_replaces_3d_coordinates(self):
        """clear_coords=False on an embedded 3D molecule returns a 2D depiction."""
        mol = Chem.AddHs(Chem.MolFromSmiles("CCO"))
        AllChem.EmbedMolecule(mol, randomSeed=7)
        prepared = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=False))
        assert not prepared.GetConformer().Is3D()
        assert mol.GetConformer().Is3D()

    def test_clear_coords_false_keeps_existing_2d_coordinates_exactly(self):
        """clear_coords=False keeps 2D coordinates, with no default-orientation rotation."""
        mol = Chem.MolFromSmiles("c1ccccc1CCN")
        rdDepictor.Compute2DCoords(mol)
        mol.GetConformer().SetAtomPosition(0, (10.0, 10.0, 0.0))
        before = mol.GetConformer().GetPositions()
        kept = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=False, suppress_hydrogens=False))
        assert (kept.GetConformer().GetPositions() == before).all()

    @pytest.mark.parametrize("previous", [False, True])
    def test_global_coordgen_preference_untouched(self, monkeypatch, previous):
        """prepare_2d neither sets nor changes the process-wide CoordGen preference."""
        calls = []
        original = rdDepictor.GetPreferCoordGen()
        rdDepictor.SetPreferCoordGen(previous)
        try:
            monkeypatch.setattr(rdDepictor, "SetPreferCoordGen", lambda value: calls.append(value))
            ENGINE.prepare_2d(Chem.MolFromSmiles("c1ccccc1O"), PrepareOptions(clear_coords=True))
            monkeypatch.undo()
            assert calls == []
            assert rdDepictor.GetPreferCoordGen() is previous
        finally:
            rdDepictor.SetPreferCoordGen(original)

    def test_coordinates_come_from_rdcoordgen(self, monkeypatch):
        """Coordinate generation goes through rdCoordGen.AddCoords on the private copy."""
        seen = []
        real = depict.rdCoordGen.AddCoords

        def spy(mol, *args, **kwargs):
            seen.append(mol)
            return real(mol, *args, **kwargs)

        monkeypatch.setattr(depict.rdCoordGen, "AddCoords", spy)
        source = Chem.MolFromSmiles("c1ccccc1O")
        prepared = ENGINE.prepare_2d(source, PrepareOptions(clear_coords=True))
        assert len(seen) == 1 and seen[0] is not source
        assert not prepared.GetConformer().Is3D()

    @pytest.mark.parametrize("smiles", ["[H][H]", "[H]", "[2H][H]"])
    @pytest.mark.parametrize("prefer_coordgen", [False, True])
    def test_hydrogen_only_molecules_get_finite_coordinates(self, smiles, prefer_coordgen):
        """CoordGen gives NaN without heavy atoms; preparation still yields finite 2D coordinates.

        RDKit's own layout also returns NaN while the process-wide CoordGen preference is
        set, so both settings are covered.
        """
        original = rdDepictor.GetPreferCoordGen()
        rdDepictor.SetPreferCoordGen(prefer_coordgen)
        try:
            prepared = ENGINE.prepare_2d(Chem.MolFromSmiles(smiles), PrepareOptions(clear_coords=True))
        finally:
            rdDepictor.SetPreferCoordGen(original)
        positions = prepared.GetConformer().GetPositions()
        assert np.isfinite(positions).all()
        assert not prepared.GetConformer().Is3D()
        if prepared.GetNumAtoms() == 2:
            assert np.linalg.norm(positions[0] - positions[1]) > 0.5

    @pytest.mark.parametrize("clear_coords", [None, False])
    def test_non_finite_2d_coordinates_are_recomputed(self, clear_coords):
        """Kept 2D coordinates holding NaN are replaced, not passed on to rendering."""
        mol = Chem.MolFromSmiles("CCO")
        rdDepictor.Compute2DCoords(mol)
        mol.GetConformer().SetAtomPosition(1, (float("nan"), 0.0, 0.0))
        prepared = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=clear_coords))
        assert np.isfinite(prepared.GetConformer().GetPositions()).all()

    @pytest.mark.parametrize(("smiles", "atoms"), [("C(C)(C)(C)(C)C", 6), ("C1CC(C)(C)(C)(C)C1", 8)])
    def test_unsanitizable_molecule_is_prepared(self, smiles, atoms):
        """A molecule that fails sanitization, ring or not, still gets 2D coordinates instead of raising."""
        mol = ENGINE.from_smiles(smiles)
        prepared = ENGINE.prepare_2d(mol, PrepareOptions())
        assert prepared.GetNumAtoms() == atoms
        assert prepared.GetNumConformers() == 1 and not prepared.GetConformer().Is3D()
        assert mol.GetNumConformers() == 0

    def test_empty_molecule_is_prepared(self):
        """An empty molecule is returned without raising."""
        assert ENGINE.prepare_2d(Chem.Mol(), PrepareOptions()).GetNumAtoms() == 0

    def test_horizontal_and_vertical(self):
        """The principal axis lies along x for horizontal and along y for vertical."""
        hexane = Chem.MolFromSmiles("CCCCCCCC")
        wide = ENGINE.prepare_2d(hexane, PrepareOptions(clear_coords=True, orientation=Orientation.HORIZONTAL))
        tall = ENGINE.prepare_2d(hexane, PrepareOptions(clear_coords=True, orientation=Orientation.VERTICAL))
        assert _extent(wide)[0] > _extent(wide)[1]
        assert _extent(tall)[1] > _extent(tall)[0]

    @pytest.mark.parametrize("smiles", [
        "n1cnccc1",
        "Cc1ccccc1",
        "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
        "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1",
    ])
    @pytest.mark.parametrize("orientation", [Orientation.DEFAULT, Orientation.HORIZONTAL, Orientation.VERTICAL])
    def test_orientation_keeps_ring_bonds_on_the_layout_grid(self, smiles, orientation):
        """Aligning the principal axis keeps the layout's 30-degree bond grid, as OpenEye draws it.

        CoordGen puts these bonds at 30 degrees modulo 60 (pointy-top hexagons); an exact
        principal-axis rotation used to leave pyrimidine at 37 and ibuprofen at 44.
        """
        prepared = ENGINE.prepare_2d(Chem.MolFromSmiles(smiles),
                                     PrepareOptions(clear_coords=True, orientation=orientation))
        assert _ring_bond_phases(prepared) == pytest.approx([30.0] * len(_ring_bond_phases(prepared)), abs=0.5)

    @pytest.mark.parametrize("smiles", ["CCCCCCCC", "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "CC#CC"])
    def test_snapped_orientation_stays_near_the_target_axis(self, smiles):
        """The principal axis ends within 30 degrees of x for horizontal and of y for vertical.

        Ring layouts turn in 60-degree steps, so 30 degrees is the most a snap can leave. How
        close a molecule gets depends on CoordGen's layout, which differs between platforms:
        ibuprofen ends 26.5 degrees off on Linux.
        """
        for orientation, target in ((Orientation.HORIZONTAL, 0.0), (Orientation.VERTICAL, 90.0)):
            prepared = ENGINE.prepare_2d(Chem.MolFromSmiles(smiles),
                                         PrepareOptions(clear_coords=True, orientation=orientation))
            assert _axis_offset(prepared, target) <= 30.0 + 1e-6

    def test_straight_chain_lies_along_the_axis(self):
        """A straight chain's axis is along a bond, so a 30-degree step makes it exactly horizontal."""
        prepared = ENGINE.prepare_2d(Chem.MolFromSmiles("CC#CC"),
                                     PrepareOptions(clear_coords=True, orientation=Orientation.HORIZONTAL))
        assert _axis_offset(prepared, 0.0) == pytest.approx(0.0, abs=0.5)

    def test_off_grid_coordinates_get_the_exact_rotation(self):
        """Kept coordinates with no common bond direction are rotated exactly onto the axis."""
        mol = Chem.MolFromSmiles("CCCCC")
        rdDepictor.Compute2DCoords(mol)
        rng = np.random.default_rng(3)
        conf = mol.GetConformer()
        for index in range(mol.GetNumAtoms()):
            conf.SetAtomPosition(index, (index * 1.2 + rng.uniform(-0.4, 0.4), index * 0.9 + rng.uniform(-0.4, 0.4), 0.0))
        prepared = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=False, orientation=Orientation.HORIZONTAL))
        assert _axis_offset(prepared, 0.0) == pytest.approx(0.0, abs=1e-6)

    def test_square_falls_back_with_one_warning(self):
        """RDKit has no square orientation: one CNotebookWarning per session, default coordinates."""
        from cnotebook.core import errors

        errors._WARNED_KEYS.discard("rdkit-orientation-square")
        mol = Chem.MolFromSmiles("CCCCCC")
        with pytest.warns(CNotebookWarning, match="square"):
            square = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=True, orientation=Orientation.SQUARE))
        default = ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=True))
        assert Chem.MolToMolBlock(square) == Chem.MolToMolBlock(default)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            ENGINE.prepare_2d(mol, PrepareOptions(clear_coords=True, orientation=Orientation.SQUARE))

    def test_hydrogen_options(self):
        """suppress_hydrogens removes explicit H; add_depiction_hydrogens adds H on fused stereocentres."""
        explicit = Chem.AddHs(Chem.MolFromSmiles("CCO"))
        assert ENGINE.prepare_2d(explicit, PrepareOptions(suppress_hydrogens=True)).GetNumAtoms() == 3
        assert ENGINE.prepare_2d(
            explicit, PrepareOptions(suppress_hydrogens=False, add_depiction_hydrogens=False)
        ).GetNumAtoms() == 9
        decalin = Chem.MolFromSmiles("C1CC[C@H]2CCCC[C@@H]2C1")
        with_h = ENGINE.prepare_2d(decalin, PrepareOptions(add_depiction_hydrogens=True))
        without = ENGINE.prepare_2d(decalin, PrepareOptions(add_depiction_hydrogens=False))
        assert with_h.GetNumAtoms() == without.GetNumAtoms() + 2

    def test_perceive_bond_stereo_wedges(self):
        """perceive_bond_stereo sets a wedge or hash on a stereocentre bond."""
        mol = Chem.MolFromSmiles("C[C@H](N)O")
        prepared = ENGINE.prepare_2d(mol, PrepareOptions(perceive_bond_stereo=True))
        dirs = {b.GetBondDir() for b in prepared.GetBonds()}
        assert dirs & {Chem.BondDir.BEGINWEDGE, Chem.BondDir.BEGINDASH}

    def test_query_molecule(self):
        """A query molecule is prepared without sanitization."""
        query = Chem.MolFromSmarts("[#6]1:[#6]:[#6]:[#6]:[#6]:[#6]:1")
        prepared = ENGINE.prepare_2d(query, PrepareOptions())
        assert prepared.GetNumConformers() == 1

    def test_median_bond_length(self):
        """RDKit's 2D layout uses 1.5-unit bonds; no bonds falls back to 1.5."""
        mol = Chem.MolFromSmiles("CCCC")
        rdDepictor.Compute2DCoords(mol)
        assert depict.median_bond_length(mol) == pytest.approx(1.5, abs=0.01)
        single = Chem.MolFromSmiles("C")
        rdDepictor.Compute2DCoords(single)
        assert depict.median_bond_length(single) == 1.5

    def test_bond_lengths_skip_zero_length_bonds(self):
        """Entry 71: one list of coordinate bond lengths, without zero-length bonds."""
        mol = Chem.MolFromSmiles("CC")
        rdDepictor.Compute2DCoords(mol)
        assert depict.bond_lengths(mol) == pytest.approx([1.5], abs=0.01)
        flat = Chem.MolFromSmiles("CC")
        rdDepictor.Compute2DCoords(flat)
        flat.GetConformer().SetAtomPosition(1, flat.GetConformer().GetAtomPosition(0))
        assert depict.bond_lengths(flat) == []
        assert depict.bond_unit_length(flat) == depict.RDKIT_BOND_LENGTH
