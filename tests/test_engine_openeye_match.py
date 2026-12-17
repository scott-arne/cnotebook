"""OpenEye matching, MCS, alignment and fingerprints through the engine (Task 6)."""

import pytest

oechem = pytest.importorskip("openeye.oechem")
from openeye import oegraphsim

from cnotebook.core.types import FingerprintSpec, Match
from cnotebook.engines import get_engine
from cnotebook.engines.base import FingerprintOverlap, MCSOptions


@pytest.fixture
def engine():
    return get_engine("openeye")


def _mol(smiles):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    return mol


def _key(bond):
    return (min(bond.GetBgnIdx(), bond.GetEndIdx()), max(bond.GetBgnIdx(), bond.GetEndIdx()))


class _NoSingleMatch:
    """Wraps a real search; SingleMatch is a Fatal stub in OpenEye 2026.1 and must never run."""

    def __init__(self, search):
        self._search = search

    def SingleMatch(self, mol):
        raise AssertionError("SingleMatch must not be called")

    def Match(self, mol, unique=True):
        return self._search.Match(mol, unique)


class TestSubstructureMatches:
    """Matches come back as neutral Match objects in OpenEye's order."""

    def test_smarts_matches_in_openeye_order(self, engine):
        mol = _mol("c1ccccc1CCO")
        expected = [tuple(pair.target.GetIdx() for pair in m.GetAtoms())
                    for m in oechem.OESubSearch("c1ccccc1").Match(mol, True)]
        assert [m.atoms for m in engine.substructure_matches(mol, "c1ccccc1")] == expected

    def test_bonds_are_the_match_bonds(self, engine):
        match = engine.substructure_matches(_mol("c1ccccc1CCO"), "c1ccccc1")[0]
        assert len(match.bonds) == 6
        assert all(a < b for a, b in match.bonds)

    def test_max_matches(self, engine):
        biphenyl = _mol("c1ccccc1-c1ccccc1")
        assert len(engine.substructure_matches(biphenyl, "c1ccccc1")) == 2
        assert len(engine.substructure_matches(biphenyl, "c1ccccc1", max_matches=1)) == 1

    def test_query_and_molecule_queries(self, engine):
        query = oechem.OEQMol()
        oechem.OEParseSmarts(query, "[#8]")
        assert [m.atoms for m in engine.substructure_matches(_mol("CCO"), query)] == [(2,)]
        assert engine.substructure_matches(_mol("CCO"), _mol("CO"))
        assert engine.substructure_matches(_mol("CCO"), oechem.OESubSearch("[#8]"))

    def test_query_target_has_no_matches(self, engine):
        target = oechem.OEQMol()
        oechem.OEParseSmarts(target, "c1ccccc1")
        assert engine.substructure_matches(target, "c1ccccc1") == []

    def test_prepare_leaves_target_alone(self, engine):
        mol = _mol("c1ccccc1O")
        before = oechem.OEMolToSmiles(mol)
        prepared = engine.substructure_matches(mol, "c1ccccc1", prepare=True)
        assert prepared == engine.substructure_matches(mol, "c1ccccc1")
        assert oechem.OEMolToSmiles(mol) == before

    def test_invalid_smarts_raises(self, engine):
        with pytest.raises(ValueError, match="SMARTS"):
            engine.substructure_matches(_mol("CCO"), "c1cc[")

    def test_is_valid_query(self, engine):
        query = oechem.OEQMol()
        oechem.OEParseSmarts(query, "c1ccccc1")
        assert engine.is_valid_query("c1ccccc1") is True
        assert engine.is_valid_query("c1cc[") is False
        assert engine.is_valid_query(query) is True
        assert engine.is_valid_query(oechem.OESubSearch("CO")) is True
        assert engine.is_valid_query(42) is False


class TestMCS:
    """MCS uses the 4.x approximate search and never calls SingleMatch."""

    def test_molecule_reference(self, engine):
        match = engine.mcs(_mol("c1ccccc1O"), _mol("c1ccccc1OC"))
        assert isinstance(match, Match)
        assert len(match.atoms) == 7

    def test_min_atoms(self, engine):
        assert engine.mcs(_mol("c1ccccc1O"), _mol("CC"), MCSOptions(min_atoms=6)) is None

    def test_search_object_reference_never_single_match(self, engine):
        search = engine.mcs_reference(_mol("c1ccccc1O"), MCSOptions(min_atoms=6)).native
        wrapped = _NoSingleMatch(search)
        assert engine.mcs(wrapped, _mol("CC")) is None
        assert engine.mcs(wrapped, _mol("c1ccccc1OC")) is not None

    def test_mcs_reference_copies_prebuilt_search(self, engine):
        ref = _mol("c1ccccc1O")
        search = oechem.OEMCSSearch(oechem.OEMCSType_Approximate)
        search.Init(ref, oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        before = search.GetMinAtoms()
        reference = engine.mcs_reference(search, MCSOptions(min_atoms=4))
        assert reference.native is not search
        assert reference.native.GetMinAtoms() == 4
        assert search.GetMinAtoms() == before
        assert reference.refmol is None

    def test_mcs_reference_molecule(self, engine):
        ref = _mol("c1ccccc1O")
        reference = engine.mcs_reference(ref)
        assert reference.refmol is not ref
        assert reference.refmol.GetDimension() == 2
        assert ref.GetDimension() == 0


class TestIsValidQuery:
    def test_initialized_mcs_search_is_valid(self, engine):
        search = oechem.OEMCSSearch(oechem.OEMCSType_Approximate)
        search.Init(_mol("c1ccccc1O"), oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        assert engine.is_valid_query(search) is True

    def test_uninitialized_mcs_search_is_invalid(self, engine):
        assert engine.is_valid_query(oechem.OEMCSSearch(oechem.OEMCSType_Approximate)) is False


class TestSubstructureReference:
    """The 4.x OESubSearchAligner setup, moved into the engine."""

    def test_smarts(self, engine):
        reference = engine.substructure_reference("c1ccccc1")
        assert isinstance(reference.native, oechem.OESubSearch)
        assert reference.native.GetPattern().GetDimension() == 2
        assert reference.refmol is None
        assert reference.usable is True

    def test_molecule_is_copied(self, engine):
        ref = _mol("c1ccccc1")
        reference = engine.substructure_reference(ref)
        assert reference.refmol is not ref
        assert reference.refmol.GetDimension() == 2
        assert ref.GetDimension() == 0

    def test_search_object_is_copied(self, engine):
        search = oechem.OESubSearch("c1ccccc1")
        before = search.GetPattern().GetDimension()
        reference = engine.substructure_reference(search)
        assert reference.native is not search
        assert search.GetPattern().GetDimension() == before


class TestAlignment:
    """Alignment changes the target's coordinates in place."""

    def test_align_to_substructure(self, engine):
        target = _mol("c1ccccc1CCO")
        assert engine.align_to_substructure(target, "c1ccccc1") is True
        assert target.GetDimension() == 2

    def test_align_to_mcs(self, engine):
        target = _mol("c1ccccc1OC")
        assert engine.align_to_mcs(target, _mol("c1ccccc1O")) is True
        assert target.GetDimension() == 2

    def test_align_to_fingerprint(self, engine):
        ref = engine.prepare_2d(_mol("c1ccccc1O"))
        target = _mol("c1ccccc1OC")
        assert engine.align_to_fingerprint(target, ref, FingerprintSpec(), 0.1) is True
        assert target.GetDimension() == 2

    def test_align_to_fingerprint_below_threshold(self, engine):
        ref = engine.prepare_2d(_mol("c1ccccc1O"))
        target = _mol("CCCCCC")
        assert engine.align_to_fingerprint(target, ref, FingerprintSpec(), 0.9) is False
        assert target.GetDimension() == 0


class TestFingerprints:
    """Fingerprints keep the 4.x fingerprint_maker semantics."""

    def _tree(self, mol):
        fp = oegraphsim.OEFingerPrint()
        oegraphsim.OEMakeTreeFP(fp, mol, 4096, 0, 4, oegraphsim.OEFPAtomType_DefaultTreeAtom,
                                oegraphsim.OEFPBondType_DefaultTreeBond)
        return fp

    def test_default_spec_is_4x_tree(self, engine):
        mol = _mol("c1ccccc1O")
        fp, expected = engine.fingerprint(mol, FingerprintSpec()), self._tree(mol)
        assert fp.GetFPTypeBase().GetFPTypeString() == expected.GetFPTypeBase().GetFPTypeString()
        assert oegraphsim.OETanimoto(fp, expected) == 1.0

    def test_string_and_int_masks_agree(self, engine):
        mol = _mol("c1ccccc1O")
        by_name = engine.fingerprint(mol, FingerprintSpec("path", 1024, 0, 5, "DefaultPathAtom", "defaultpathbond"))
        by_int = engine.fingerprint(mol, FingerprintSpec("path", 1024, 0, 5, oegraphsim.OEFPAtomType_DefaultPathAtom,
                                                          oegraphsim.OEFPBondType_DefaultPathBond))
        assert by_name.GetFPTypeBase().GetFPTypeString() == by_int.GetFPTypeBase().GetFPTypeString()

    @pytest.mark.parametrize("fptype", ["maccs", "lingo", "circular", "TREE"])
    def test_other_types(self, engine, fptype):
        assert engine.fingerprint(_mol("CCO"), FingerprintSpec(fptype)).IsValid()

    def test_unknown_mask_and_type(self, engine):
        with pytest.raises(KeyError):
            engine.fingerprint(_mol("CCO"), FingerprintSpec("path", atom_type="NoSuchAtom"))
        with pytest.raises(KeyError, match="Unknown fingerprint type ecfp"):
            engine.fingerprint(_mol("CCO"), FingerprintSpec("ecfp"))

    def test_empty_molecule_gives_none(self, engine):
        assert engine.fingerprint(oechem.OEGraphMol(), FingerprintSpec()) is None

    def test_tanimoto(self, engine):
        a, b = _mol("c1ccccc1O"), _mol("c1ccccc1OC")
        assert engine.tanimoto(engine.fingerprint(a, FingerprintSpec()), engine.fingerprint(b, FingerprintSpec())) == (
            pytest.approx(oegraphsim.OETanimoto(self._tree(a), self._tree(b))))

    def test_overlap_detail_matches_4x_counting(self, engine):
        ref, mol = _mol("c1ccccc1O"), _mol("c1ccccc1OC")
        ref_bonds, mol_bonds, count = {}, {}, 0
        for match in oegraphsim.OEGetFPOverlap(ref, mol, self._tree(ref).GetFPTypeBase()):
            count += 1
            for bond in match.GetPatternBonds():
                ref_bonds[_key(bond)] = ref_bonds.get(_key(bond), 0) + 1
            for bond in match.GetTargetBonds():
                mol_bonds[_key(bond)] = mol_bonds.get(_key(bond), 0) + 1
        detail = engine.fingerprint_overlap_detail(ref, mol, FingerprintSpec())
        assert detail == FingerprintOverlap(ref_bonds, mol_bonds, count)
        assert engine.fingerprint_overlap(ref, mol, FingerprintSpec()) == mol_bonds

    def test_overlap_none_for_lingo(self, engine):
        spec = FingerprintSpec("lingo")
        assert engine.fingerprint_overlap_detail(_mol("CCO"), _mol("CCN"), spec) is None
        assert engine.fingerprint_overlap(_mol("CCO"), _mol("CCN"), spec) is None


def test_max_matches_zero_returns_nothing(engine):
    assert engine.substructure_matches(_mol("c1ccccc1"), "c", max_matches=0) == []
    # Zero is answered before the pattern is parsed, so an invalid SMARTS is never read
    assert engine.substructure_matches(_mol("c1ccccc1"), "c1cc[", max_matches=0) == []


def test_negative_max_matches_raises(engine):
    with pytest.raises(ValueError, match="max_matches"):
        engine.substructure_matches(_mol("c1ccccc1"), "c", max_matches=-1)


def test_is_valid_query_stays_strict_for_duck_typed_queries(engine):
    class Duck:
        def Match(self, *args):
            return []
    assert engine.is_valid_query(Duck()) is False          # Decision 6: strict list kept
    assert engine.substructure_matches(_mol("CC"), Duck()) == []   # while matching accepts it
