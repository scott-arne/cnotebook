"""RDKit fingerprints, Tanimoto, overlap attribution and fingerprint_similarity."""

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator

from cnotebook import engines
from cnotebook.core.columnops import fingerprint_similarity
from cnotebook.core.context import create_local_context
from cnotebook.core.errors import CNotebookWarning, EngineCapabilityError
from cnotebook.core.types import OVERLAP_GRADIENT_STOPS, BondColors, FingerprintSpec
from cnotebook.engines.rdkit import fingerprints as fpmod

TOLUENE = Chem.MolFromSmiles("Cc1ccccc1")
PHENOL = Chem.MolFromSmiles("Oc1ccccc1")
SPEC = FingerprintSpec(type="circular", num_bits=2048, max_distance=1)
ETHANOL, PROPANE = Chem.MolFromSmiles("CCO"), Chem.MolFromSmiles("CCC")


@pytest.fixture
def rd():
    return engines.get_engine("rdkit")


class TestFingerprintTypes:
    """path, circular and maccs; the OpenEye-only types raise."""

    def test_default_type_is_path(self, rd):
        """FingerprintSpec() with no type means path on RDKit."""
        assert rd.fingerprint(TOLUENE, FingerprintSpec()) == rd.fingerprint(TOLUENE, FingerprintSpec(type="path"))

    def test_path_matches_the_rdkit_generator(self, rd):
        """min_distance 0 becomes minPath 1; num_bits and max_distance pass through."""
        expected = rdFingerprintGenerator.GetRDKitFPGenerator(minPath=1, maxPath=4, fpSize=2048).GetFingerprint(TOLUENE)
        fp = rd.fingerprint(TOLUENE, FingerprintSpec(type="path", num_bits=2048))
        assert fp.GetNumBits() == 2048
        assert fp == expected

    def test_circular_uses_max_distance_as_radius(self, rd):
        """circular is Morgan with radius = max_distance."""
        expected = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096).GetFingerprint(TOLUENE)
        assert rd.fingerprint(TOLUENE, FingerprintSpec(type="circular", max_distance=2)) == expected

    def test_circular_min_distance_raises(self, rd):
        """RDKit Morgan fingerprints always include radius 0."""
        with pytest.raises(EngineCapabilityError):
            rd.fingerprint(TOLUENE, FingerprintSpec(type="circular", min_distance=1))

    def test_maccs_has_167_bits(self, rd):
        """RDKit's MACCS keys have 167 bits; OpenEye's have 166."""
        assert rd.fingerprint(TOLUENE, FingerprintSpec(type="maccs")).GetNumBits() == 167

    @pytest.mark.parametrize("fptype", ["tree", "lingo", "TREE"])
    def test_openeye_only_types_raise(self, rd, fptype):
        """tree and lingo raise EngineCapabilityError naming the type."""
        with pytest.raises(EngineCapabilityError) as info:
            rd.fingerprint(TOLUENE, FingerprintSpec(type=fptype))
        assert fptype.lower() in info.value.feature
        assert info.value.engine == "rdkit"

    def test_unknown_type_is_a_key_error(self, rd):
        """An unknown type name is a KeyError, as in 4.x."""
        with pytest.raises(KeyError):
            rd.fingerprint(TOLUENE, FingerprintSpec(type="spiral"))

    @pytest.mark.parametrize("atom_type,bond_type", [
        (1, None), ("Aromaticity|AtomicNumber", None), (None, "BondOrder"), (None, 3),
    ])
    def test_type_masks_raise(self, rd, atom_type, bond_type):
        """OpenEye atom and bond type masks have no RDKit equivalent."""
        with pytest.raises(EngineCapabilityError, match="type"):
            rd.fingerprint(TOLUENE, FingerprintSpec(type="path", atom_type=atom_type, bond_type=bond_type))

    @pytest.mark.parametrize("atom_type,bond_type", [
        ("DefaultPathAtom", "DefaultPathBond"), ("OEFPAtomType_DefaultPathAtom", None), ("default", "default"),
    ])
    def test_default_type_names_are_accepted(self, rd, atom_type, bond_type):
        """The OpenEye default names for the fingerprint's own type are accepted and ignored."""
        spec = FingerprintSpec(type="path", atom_type=atom_type, bond_type=bond_type)
        assert rd.fingerprint(TOLUENE, spec) == rd.fingerprint(TOLUENE, FingerprintSpec(type="path"))

    def test_options_pass_through_to_the_generator(self, rd):
        """FingerprintSpec.options reaches the RDKit generator unchanged."""
        expected = rdFingerprintGenerator.GetRDKitFPGenerator(
            minPath=1, maxPath=4, fpSize=4096, branchedPaths=False).GetFingerprint(TOLUENE)
        spec = FingerprintSpec(type="path", options={"branchedPaths": False})
        assert rd.fingerprint(TOLUENE, spec) == expected

    def test_circular_options_pass_through_to_the_generator(self, rd):
        """Generator arguments the spec does not map reach the Morgan generator unchanged."""
        mol = Chem.MolFromSmiles("C[C@H](N)O")
        expected = rdFingerprintGenerator.GetMorganGenerator(
            radius=4, fpSize=4096, includeChirality=True).GetFingerprint(mol)
        spec = FingerprintSpec(type="circular", options={"includeChirality": True})
        assert rd.fingerprint(mol, spec) == expected
        assert expected != rd.fingerprint(mol, FingerprintSpec(type="circular"))

    @pytest.mark.parametrize("fptype,key,field", [
        ("path", "fpSize", "num_bits"), ("path", "minPath", "min_distance"), ("path", "maxPath", "max_distance"),
        ("circular", "fpSize", "num_bits"), ("circular", "radius", "max_distance"),
    ])
    def test_options_cannot_override_mapped_arguments(self, rd, fptype, key, field):
        """An option the spec already maps is a ValueError naming the key and the spec field."""
        spec = FingerprintSpec(type=fptype, options={key: 2})
        with pytest.raises(ValueError, match=rf"{key}.*FingerprintSpec\.{field}"):
            rd.fingerprint(TOLUENE, spec)
        with pytest.raises(ValueError, match=key):
            rd.fingerprint_overlap(PHENOL, TOLUENE, spec)


class TestTanimotoAndOverlap:
    """Similarity and per-bond attribution."""

    def test_tanimoto(self, rd):
        """Identical fingerprints score 1.0; the value matches DataStructs."""
        a = rd.fingerprint(TOLUENE, FingerprintSpec())
        b = rd.fingerprint(PHENOL, FingerprintSpec())
        assert rd.tanimoto(a, a) == 1.0
        assert rd.tanimoto(a, b) == pytest.approx(DataStructs.TanimotoSimilarity(a, b))

    @pytest.mark.parametrize("fptype", ["path", "circular"])
    def test_overlap_scores_ring_bonds(self, rd, fptype):
        """Shared ring features score every ring bond of the target."""
        overlap = rd.fingerprint_overlap(PHENOL, TOLUENE, FingerprintSpec(type=fptype))
        ring = {(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 6)}
        assert ring <= set(overlap)
        assert all(count > 0 for count in overlap.values())
        assert all(a < b for a, b in overlap)

    def test_overlap_attribution_matches_a_hand_count(self, rd):
        """Morgan radius 1 on CCO and CCC, counted by hand: only CH3, CH2 and CH3-CH2 are shared."""
        assert rd.fingerprint_overlap(ETHANOL, ETHANOL, SPEC) == {(0, 1): 2, (1, 2): 2}
        assert rd.fingerprint_overlap(ETHANOL, PROPANE, SPEC) == {(0, 1): 1, (1, 2): 1}

    def test_overlap_detail_attribution_matches_a_hand_count(self, rd):
        """The detail form carries the same hand count per side, plus the shared-feature total."""
        detail = rd.fingerprint_overlap_detail(ETHANOL, PROPANE, SPEC)
        assert detail.mol_bonds == {(0, 1): 1, (1, 2): 1}
        assert detail.ref_bonds == {(0, 1): 1}
        assert detail.count == 3
        same = rd.fingerprint_overlap_detail(ETHANOL, ETHANOL, SPEC)
        assert (same.ref_bonds, same.mol_bonds, same.count) == ({(0, 1): 2, (1, 2): 2}, {(0, 1): 2, (1, 2): 2}, 6)

    def test_maccs_overlap_is_not_attributable(self, rd):
        """MACCS keys cannot be traced to bonds."""
        assert rd.fingerprint_overlap(PHENOL, TOLUENE, FingerprintSpec(type="maccs")) is None

    def test_overlap_rejects_tree(self, rd):
        """The overlap call applies the same type rules as the fingerprint call."""
        with pytest.raises(EngineCapabilityError):
            rd.fingerprint_overlap(PHENOL, TOLUENE, FingerprintSpec(type="tree"))

    def test_overlap_detail_scores_both_molecules(self, rd):
        """The detail carries each side's bond counts; mol_bonds equals fingerprint_overlap."""
        spec = FingerprintSpec(type="path")
        detail = rd.fingerprint_overlap_detail(PHENOL, TOLUENE, spec)
        assert detail.mol_bonds == rd.fingerprint_overlap(PHENOL, TOLUENE, spec)
        assert detail.ref_bonds == rd.fingerprint_overlap(TOLUENE, PHENOL, spec)
        assert detail.count > 0
        assert rd.fingerprint_overlap_detail(PHENOL, TOLUENE, FingerprintSpec(type="maccs")) is None

    def test_empty_molecule_has_no_fingerprint(self, rd):
        """A molecule with no atoms gives None, the engine contract for an invalid fingerprint."""
        assert rd.fingerprint(Chem.Mol(), FingerprintSpec()) is None

    @pytest.mark.parametrize("call", ["fingerprint_overlap", "fingerprint_overlap_detail"])
    def test_each_fingerprint_is_generated_once_per_pair(self, rd, monkeypatch, call):
        calls = []
        make = fpmod._generator

        class Counting:
            def __init__(self, inner):
                self.inner = inner

            def GetFingerprint(self, mol, **kwargs):
                calls.append(mol.GetNumAtoms())
                return self.inner.GetFingerprint(mol, **kwargs)

        monkeypatch.setattr(fpmod, "_generator", lambda spec, kind: Counting(make(spec, kind)))
        getattr(fpmod, call)(TOLUENE, PHENOL, FingerprintSpec(type="circular"))
        assert len(calls) == 2   # was 6 for the detail call


def _unsanitized(smiles):
    return Chem.MolFromSmiles(smiles, sanitize=False)


class TestUnsanitizedMolecules:
    """Valid molecules that were never sanitized are fingerprinted from a sanitized copy."""

    @pytest.mark.parametrize("fptype", ["path", "circular", "maccs"])
    def test_fingerprint_matches_the_sanitized_molecule(self, rd, fptype):
        """An unsanitized but valid molecule gives the sanitized molecule's fingerprint."""
        raw = _unsanitized("Oc1ccccc1")
        assert rd.is_valid(raw)
        spec = FingerprintSpec(type=fptype)
        assert rd.fingerprint(raw, spec) == rd.fingerprint(PHENOL, spec)

    @pytest.mark.parametrize("fptype", ["path", "circular"])
    def test_overlap_matches_the_sanitized_molecules(self, rd, fptype):
        """Overlap keys refer to the caller's atom numbering, which sanitization keeps."""
        spec = FingerprintSpec(type=fptype)
        raw_ref, raw_mol = _unsanitized("Oc1ccccc1"), _unsanitized("Cc1ccccc1")
        assert rd.fingerprint_overlap(raw_ref, raw_mol, spec) == rd.fingerprint_overlap(PHENOL, TOLUENE, spec)
        assert rd.fingerprint_overlap_detail(raw_ref, raw_mol, spec) == rd.fingerprint_overlap_detail(
            PHENOL, TOLUENE, spec)

    @pytest.mark.parametrize("fptype", ["path", "circular", "maccs"])
    def test_caller_molecule_is_not_sanitized(self, rd, fptype):
        """The sanitization happens on a copy; the caller's molecule keeps its stale state."""
        raw_ref, raw_mol = _unsanitized("Oc1ccccc1"), _unsanitized("Cc1ccccc1")
        spec = FingerprintSpec(type=fptype)
        rd.fingerprint(raw_mol, spec)
        rd.fingerprint_overlap_detail(raw_ref, raw_mol, spec)
        for mol in (raw_ref, raw_mol):
            # SanitizeMol computes every atom's valence, which clears this flag
            assert all(atom.NeedsUpdatePropertyCache() for atom in mol.GetAtoms())

    @pytest.mark.parametrize("fptype", ["path", "circular", "maccs"])
    def test_molecule_that_fails_sanitization_has_no_fingerprint(self, rd, fptype):
        """A molecule whose copy does not sanitize is invalid, so its fingerprint is None."""
        bad = _unsanitized("C(C)(C)(C)(C)C")
        assert not rd.is_valid(bad)
        spec = FingerprintSpec(type=fptype)
        assert rd.fingerprint(bad, spec) is None
        assert rd.fingerprint_overlap(PHENOL, bad, spec) is None
        assert rd.fingerprint_overlap_detail(bad, PHENOL, spec) is None

    @pytest.mark.parametrize("fptype", ["path", "circular"])
    def test_fingerprint_similarity_on_unsanitized_molecules(self, fptype):
        """The column operation scores and colours unsanitized molecules as their sanitized forms."""
        ctx = create_local_context()
        raw = fingerprint_similarity([_unsanitized("Oc1ccccc1")], _unsanitized("Cc1ccccc1"), fptype=fptype, ctx=ctx)
        sanitized = fingerprint_similarity([PHENOL], TOLUENE, fptype=fptype, ctx=ctx)
        assert raw.tanimotos == sanitized.tanimotos
        for raw_depiction, depiction in ((raw.target[0], sanitized.target[0]),
                                         (raw.reference[0], sanitized.reference[0])):
            raw_rules = [r for r in raw_depiction.rules if isinstance(r, BondColors)]
            assert raw_rules == [r for r in depiction.rules if isinstance(r, BondColors)]
            assert raw_rules


class TestFingerprintSimilarity:
    """The column operation on RDKit molecules."""

    def test_implicit_alignment_uses_a_one_second_mcs_timeout(self, rd, monkeypatch):
        from cnotebook.engines.base import MCSOptions

        seen = []
        real = rd.align_to_mcs

        def spy(mol, ref, options=MCSOptions()):
            seen.append(options)
            return real(mol, ref, options)

        monkeypatch.setattr(rd, "align_to_mcs", spy)
        fingerprint_similarity([PHENOL, TOLUENE], TOLUENE, ctx=create_local_context())
        assert seen and all(o.timeout == 1.0 for o in seen)

    def test_default_fptype_adapts_to_rdkit(self):
        """fptype=None uses path on RDKit and colours bonds by overlap."""
        result = fingerprint_similarity([TOLUENE, PHENOL, None], TOLUENE, fptype=None, ctx=create_local_context())
        assert result.tanimotos[0] == 1.0
        assert 0.0 < result.tanimotos[1] < 1.0
        assert result.tanimotos[2] is None
        assert any(isinstance(rule, BondColors) for rule in result.target[1].rules)
        assert any(isinstance(rule, BondColors) for rule in result.reference[1].rules)

    def test_maccs_similarity_has_no_bond_colours(self):
        """maccs scores but does not colour, with the 4.x warning."""
        with pytest.warns(CNotebookWarning, match="per-bond attribution"):
            result = fingerprint_similarity([PHENOL], TOLUENE, fptype="maccs", ctx=create_local_context())
        assert result.tanimotos[0] is not None
        assert not any(isinstance(rule, BondColors) for rule in result.target[0].rules)

    def test_tree_raises_on_rdkit(self):
        """An explicit OpenEye-only type is an EngineCapabilityError."""
        with pytest.raises(EngineCapabilityError):
            fingerprint_similarity([PHENOL], TOLUENE, fptype="tree", ctx=create_local_context())

    def test_input_molecules_are_not_modified(self):
        """The column operation works on copies."""
        before = Chem.MolToMolBlock(PHENOL)
        fingerprint_similarity([PHENOL], TOLUENE, fptype="path", ctx=create_local_context())
        assert Chem.MolToMolBlock(PHENOL) == before

    def test_rendered_depictions_show_the_overlap_colours(self):
        """Each bond colour from the overlap rule is drawn in the RDKit SVG of both molecules."""
        result = fingerprint_similarity([PHENOL], TOLUENE, fptype="path", ctx=create_local_context(image_format="svg"))
        pink, _, _ = OVERLAP_GRADIENT_STOPS
        for depiction in (result.target[0], result.reference[0]):
            (rule,) = [r for r in depiction.rules if isinstance(r, BondColors)]
            colors = set(rule.colors.values())
            # Toluene's methyl bond and phenol's C-O bond take part in no shared path
            assert pink in colors and len(colors) > 1
            svg = depiction.render().data.decode().upper()
            for color in colors:
                assert color.hex().upper() in svg, f"{color.hex()} missing from {Chem.MolToSmiles(depiction.mol)}"
