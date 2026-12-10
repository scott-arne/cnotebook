"""RDKit engine: object kinds, molecule helpers and 2D preparation (spec C1)."""

import warnings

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

    def test_stage5_methods_raise_capability_error(self):
        """Until Stage 5, matching and I/O report a capability error, not AttributeError."""
        from cnotebook.core.types import EngineCapabilityError

        with pytest.raises(EngineCapabilityError):
            ENGINE.substructure_matches(Chem.MolFromSmiles("CCO"), Chem.MolFromSmarts("O"))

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
    """prepare_2d works on a copy, keeps or computes coordinates, and restores CoordGen."""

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

    @pytest.mark.parametrize("previous", [False, True])
    def test_coordgen_used_and_restored(self, monkeypatch, previous):
        """CoordGen is on during the computation and the caller's setting is restored."""
        seen = []
        real = rdDepictor.Compute2DCoords

        def spy(mol, *args, **kwargs):
            seen.append(rdDepictor.GetPreferCoordGen())
            return real(mol, *args, **kwargs)

        monkeypatch.setattr(depict.rdDepictor, "Compute2DCoords", spy)
        rdDepictor.SetPreferCoordGen(previous)
        try:
            ENGINE.prepare_2d(Chem.MolFromSmiles("c1ccccc1O"), PrepareOptions(clear_coords=True))
            assert seen == [True]
            assert rdDepictor.GetPreferCoordGen() is previous
        finally:
            rdDepictor.SetPreferCoordGen(False)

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
    def test_coordgen_restored_after_exception(self, monkeypatch, previous):
        """The setting is restored when coordinate generation raises."""
        def boom(*args, **kwargs):
            raise RuntimeError("coordinate generation failed")

        monkeypatch.setattr(depict.rdDepictor, "Compute2DCoords", boom)
        rdDepictor.SetPreferCoordGen(previous)
        try:
            with pytest.raises(RuntimeError, match="coordinate generation failed"):
                ENGINE.prepare_2d(Chem.MolFromSmiles("CCO"), PrepareOptions(clear_coords=True))
            assert rdDepictor.GetPreferCoordGen() is previous
        finally:
            rdDepictor.SetPreferCoordGen(False)

    def test_coordgen_concurrent_preparations_restore_setting(self, monkeypatch):
        """Overlapping preparations in two threads never leave CoordGen on.

        The losing interleaving without the lock: thread 2 saves thread 1's temporary
        True, thread 1 restores False, then thread 2 restores True. The spy forces it:
        the first call blocks until thread 2 has had the chance to enter, and the second
        call blocks until thread 1 has finished. With the lock, thread 2 cannot enter the
        block before thread 1 leaves it, so its wait returns at once.
        """
        import threading

        real = rdDepictor.Compute2DCoords
        calls = []
        first_inside = threading.Event()
        second_inside = threading.Event()
        release_first = threading.Event()
        first_done = threading.Event()

        def spy(mol, *args, **kwargs):
            calls.append(1)
            if len(calls) == 1:
                first_inside.set()
                release_first.wait(timeout=5)
            else:
                second_inside.set()
                first_done.wait(timeout=5)
            return real(mol, *args, **kwargs)

        monkeypatch.setattr(depict.rdDepictor, "Compute2DCoords", spy)
        rdDepictor.SetPreferCoordGen(False)
        try:
            first = threading.Thread(target=ENGINE.prepare_2d,
                                     args=(Chem.MolFromSmiles("CCO"), PrepareOptions(clear_coords=True)))
            second = threading.Thread(target=ENGINE.prepare_2d,
                                      args=(Chem.MolFromSmiles("CCN"), PrepareOptions(clear_coords=True)))
            first.start()
            assert first_inside.wait(timeout=5)
            second.start()
            second_inside.wait(timeout=0.5)  # reached only without the lock
            release_first.set()
            first.join(timeout=10)
            first_done.set()
            second.join(timeout=10)
            assert len(calls) == 2
            assert rdDepictor.GetPreferCoordGen() is False
        finally:
            rdDepictor.SetPreferCoordGen(False)

    def test_horizontal_and_vertical(self):
        """The principal axis lies along x for horizontal and along y for vertical."""
        hexane = Chem.MolFromSmiles("CCCCCCCC")
        wide = ENGINE.prepare_2d(hexane, PrepareOptions(clear_coords=True, orientation=Orientation.HORIZONTAL))
        tall = ENGINE.prepare_2d(hexane, PrepareOptions(clear_coords=True, orientation=Orientation.VERTICAL))
        assert _extent(wide)[0] > _extent(wide)[1]
        assert _extent(tall)[1] > _extent(tall)[0]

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
