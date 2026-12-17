"""RDKit substructure search, MCS, alignment, and the SMARTS cases where RDKit and OpenEye differ."""

import io
import logging

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem
from rdkit.Chem import rdFMCS

from cnotebook import engines
from cnotebook.core.align import OESubSearchAligner, create_aligner
from cnotebook.core.errors import EngineCapabilityError, MixedToolkitError
from cnotebook.core.types import FingerprintSpec
from cnotebook.engines.base import MCSOptions
from cnotebook.engines.rdkit import match as rdmatch


@pytest.fixture
def rd():
    return engines.get_engine("rdkit")


#: (SMILES, SMARTS, RDKit unique match count, OpenEye count after OEPrepareSearch). Each row is a
#: case where the toolkits disagree; Task 55 lists them in the docs. OpenEye's counts were
#: measured with openeye-toolkits 2026.1.0.
SMARTS_DIFFERENCES = [
    ("c1ccc2ccccc2c1", "[R2]", 2, 8),             # naphthalene: ring-membership count
    ("c1ccc2[nH]ccc2c1", "[R2]", 2, 7),           # indole
    ("c1ccc2c(c1)ccc1ccccc12", "[R3]", 0, 4),     # phenanthrene
    ("C1CC2CCC1C2", "[R2]", 3, 5),                # norbornane
]

# Benzyl ester and benzyl amide; the MCS sizes per func were measured with rdkit 2026.09.3.
CYCLOHEXYL = "c1ccccc1CC1CCCCC1"
CYCLOPENTYL = "c1ccccc1CC1CCCC1"
ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
SALICYLIC = "OC(=O)c1ccccc1O"
# Aligning butylbenzene to naphthalene turns its wide layout into a tall one.
NAPHTHALENE = "c1ccc2ccccc2c1"
BUTYLBENZENE = "CCCCc1ccccc1"


def _bond_lengths(mol):
    conf = mol.GetConformer()
    return [(conf.GetAtomPosition(b.GetBeginAtomIdx()) - conf.GetAtomPosition(b.GetEndAtomIdx())).Length()
            for b in mol.GetBonds()]


def _drawn_bond_lengths(display):
    """Pixel length of every bond as the display draws it."""
    drawer = display._drawer("svg")
    lengths = []
    for bond in display.mol.GetBonds():
        p, q = drawer.GetDrawCoords(bond.GetBeginAtomIdx()), drawer.GetDrawCoords(bond.GetEndAtomIdx())
        lengths.append(((p.x - q.x) ** 2 + (p.y - q.y) ** 2) ** 0.5)
    return lengths


class _StopAfter(rdFMCS.MCSProgress):
    """Progress callback that cancels the MCS search after a few steps."""

    def __init__(self, steps):
        super().__init__()
        self.remaining = steps

    def __call__(self, stat, params):
        self.remaining -= 1
        return self.remaining > 0


@pytest.fixture
def cancelled_mcs(monkeypatch):
    """Make every RDKit MCS search in the engine stop early, as an expired timeout does."""
    original = rdFMCS.FindMCS

    def find(mols, params):
        params.ProgressCallback = _StopAfter(3)
        return original(mols, params)

    monkeypatch.setattr(rdmatch.rdFMCS, "FindMCS", find)


class TestSubstructure:
    """GetSubstructMatches through the engine."""

    def test_unique_ring_match_has_atoms_and_bonds(self, rd):
        """Toluene has one unique benzene match with six atoms and six bonds."""
        hits = rd.substructure_matches(Chem.MolFromSmiles("Cc1ccccc1"), Chem.MolFromSmarts("c1ccccc1"))
        assert len(hits) == 1
        assert len(hits[0].atoms) == 6
        assert len(hits[0].bonds) == 6
        assert all(a < b for a, b in hits[0].bonds)

    def test_non_unique_and_max_matches(self, rd):
        """unique=False returns every mapping; max_matches caps the list."""
        mol, query = Chem.MolFromSmiles("Cc1ccccc1"), Chem.MolFromSmarts("c1ccccc1")
        assert len(rd.substructure_matches(mol, query, unique=False)) == 12
        assert len(rd.substructure_matches(mol, query, unique=False, max_matches=1)) == 1

    def test_max_matches_zero_returns_nothing(self, rd):
        """A limit of zero returns no matches, as the OpenEye engine does."""
        mol, query = Chem.MolFromSmiles("Cc1ccccc1"), Chem.MolFromSmarts("c1ccccc1")
        assert rd.substructure_matches(mol, query, unique=False, max_matches=0) == []
        # Zero is answered before the pattern is parsed, so an invalid SMARTS is never read
        assert rd.substructure_matches(mol, "c1cc[", max_matches=0) == []

    def test_negative_max_matches_raises(self, rd):
        """A negative limit is an error on both engines."""
        mol, query = Chem.MolFromSmiles("Cc1ccccc1"), Chem.MolFromSmarts("c1ccccc1")
        with pytest.raises(ValueError, match="max_matches"):
            rd.substructure_matches(mol, query, max_matches=-1)

    def test_is_valid_query(self, rd):
        """A parsed pattern is valid; an empty molecule is not."""
        assert rd.is_valid_query(Chem.MolFromSmarts("[#6]"))
        assert not rd.is_valid_query(Chem.Mol())


class TestSmartsDifferences:
    """RDKit's answers for the SMARTS cases that differ from OpenEye (spec D4)."""

    @pytest.mark.parametrize("smiles,smarts,rdkit_count,openeye_count", SMARTS_DIFFERENCES)
    def test_rdkit_count(self, rd, smiles, smarts, rdkit_count, openeye_count):
        """RDKit's count is recorded so a change in RDKit shows up here."""
        hits = rd.substructure_matches(Chem.MolFromSmiles(smiles), Chem.MolFromSmarts(smarts))
        assert len(hits) == rdkit_count

    @pytest.mark.parametrize("smiles,smarts,rdkit_count,openeye_count", SMARTS_DIFFERENCES)
    def test_openeye_count(self, smiles, smarts, rdkit_count, openeye_count):
        """OpenEye's count, so the documented difference stays true."""
        oechem = pytest.importorskip("openeye.oechem")
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        query = oechem.OESubSearch(smarts)
        oechem.OEPrepareSearch(mol, query)
        assert sum(1 for _ in query.Match(mol, True)) == openeye_count


class TestMCS:
    """rdFMCS with the 4.x func values, min_atoms and the timeout rule."""

    @pytest.mark.parametrize("func,size", [
        ("atoms", 12), ("bonds", 12), ("atoms_and_cycles", 7), ("bonds_and_cycles", 7),
    ])
    def test_func_mapping(self, rd, func, size):
        """The *_and_cycles values keep rings whole, so the partial cycloalkyl drops out."""
        hit = rd.mcs(Chem.MolFromSmiles(CYCLOHEXYL), Chem.MolFromSmiles(CYCLOPENTYL), MCSOptions(func=func))
        assert hit is not None
        assert len(hit.atoms) == size

    def test_parameters(self):
        """Each func sets the documented RDKit parameters."""
        atoms = rdmatch.mcs_parameters(MCSOptions(func="atoms"))
        bonds = rdmatch.mcs_parameters(MCSOptions(func="bonds"))
        cycles = rdmatch.mcs_parameters(MCSOptions(func="bonds_and_cycles"))
        assert atoms.MaximizeBonds is False
        assert bonds.MaximizeBonds is True
        assert cycles.BondCompareParameters.CompleteRingsOnly is True
        assert cycles.BondCompareParameters.RingMatchesRingOnly is True
        assert cycles.AtomCompareParameters.RingMatchesRingOnly is True
        assert atoms.BondCompareParameters.CompleteRingsOnly is False

    def test_timeout_rounds_up_to_whole_seconds(self):
        """RDKit takes whole seconds, so 0.01 s becomes 1 s and 2.5 s becomes 3 s."""
        assert rdmatch.mcs_parameters(MCSOptions(timeout=0.01)).Timeout == 1
        assert rdmatch.mcs_parameters(MCSOptions(timeout=2.5)).Timeout == 3

    def test_unknown_func(self):
        """An unknown func name is a ValueError, as in 4.x."""
        with pytest.raises(ValueError, match="Unknown MCS evaluation function"):
            rdmatch.mcs_parameters(MCSOptions(func="nope"))  # type: ignore[arg-type]

    def test_min_atoms(self, rd):
        """An MCS smaller than min_atoms is no MCS."""
        options = MCSOptions(min_atoms=50)
        assert rd.mcs(Chem.MolFromSmiles(ASPIRIN), Chem.MolFromSmiles(SALICYLIC), options) is None

    def test_cancelled_search_uses_best_so_far(self, rd, cancelled_mcs, caplog):
        """A cancelled search returns its best MCS when it has min_atoms, and logs at DEBUG."""
        ref, mol = Chem.MolFromSmiles(ASPIRIN), Chem.MolFromSmiles(SALICYLIC)
        with caplog.at_level(logging.DEBUG, logger="cnotebook.engines.rdkit.match"):
            hit = rd.mcs(ref, mol, MCSOptions(min_atoms=1))
        assert hit is not None
        assert "stopped" in caplog.text
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    def test_cancelled_search_below_min_atoms_is_not_aligned(self, rd, cancelled_mcs, monkeypatch):
        """When the best-so-far MCS is below min_atoms the molecule is not aligned."""
        ref, mol = Chem.MolFromSmiles(ASPIRIN), Chem.MolFromSmiles(SALICYLIC)
        partial = len(rd.mcs(ref, mol, MCSOptions(min_atoms=1)).atoms)
        monkeypatch.undo()
        full = len(rd.mcs(ref, mol, MCSOptions(min_atoms=1)).atoms)
        assert partial < full
        monkeypatch.setattr(rdmatch.rdFMCS, "FindMCS", _cancelling(rdFMCS.FindMCS))
        work = Chem.Mol(mol)
        assert rd.align_to_mcs(work, ref, MCSOptions(min_atoms=partial + 1)) is False


def _cancelling(original):
    def find(mols, params):
        params.ProgressCallback = _StopAfter(3)
        return original(mols, params)
    return find


class TestAlignment:
    """2D alignment on copies the caller owns."""

    def test_align_to_substructure(self, rd):
        """A matching SMARTS aligns; a non-matching one does not."""
        work = Chem.MolFromSmiles("Cc1ccccc1O")
        assert rd.align_to_substructure(work, Chem.MolFromSmarts("c1ccccc1")) is True
        assert work.GetNumConformers() == 1
        assert rd.align_to_substructure(Chem.MolFromSmiles("CCCC"), Chem.MolFromSmarts("c1ccccc1")) is False

    def test_align_to_mcs_copies_reference_coordinates(self, rd):
        """Atoms in the MCS take the reference's 2D coordinates."""
        from cnotebook.engines.base import PrepareOptions
        from cnotebook.engines.rdkit.depict import prepare_2d

        ref = prepare_2d(Chem.MolFromSmiles(ASPIRIN), PrepareOptions())
        work = Chem.MolFromSmiles(SALICYLIC)
        assert rd.align_to_mcs(work, ref, MCSOptions()) is True
        query = rdmatch.mcs_query(ref, work, MCSOptions())
        ref_hit, mol_hit = ref.GetSubstructMatch(query), work.GetSubstructMatch(query)
        ref_conf, mol_conf = ref.GetConformer(), work.GetConformer()
        for r, m in zip(ref_hit, mol_hit):
            assert mol_conf.GetAtomPosition(m).x == pytest.approx(ref_conf.GetAtomPosition(r).x, abs=1e-3)
            assert mol_conf.GetAtomPosition(m).y == pytest.approx(ref_conf.GetAtomPosition(r).y, abs=1e-3)

    @pytest.mark.parametrize("method,ref", [("mcss", NAPHTHALENE), ("substructure", "c1ccccc1")])
    def test_aligned_atoms_keep_the_reference_bond_length(self, rd, method, ref):
        """Atoms outside the match are laid out at the reference's bond length, not rdDepictor's 1.5."""
        work = rd.prepare_2d(Chem.MolFromSmiles(BUTYLBENZENE))
        assert create_aligner(rd.prepare_2d(Chem.MolFromSmiles(ref)), method=method)(work) is True
        assert _bond_lengths(work) == pytest.approx([1.0] * work.GetNumBonds(), abs=1e-3)

    def test_fingerprint_alignment_is_not_available(self, rd):
        """The engine method raises EngineCapabilityError."""
        with pytest.raises(EngineCapabilityError) as info:
            rd.align_to_fingerprint(Chem.MolFromSmiles(SALICYLIC), Chem.MolFromSmiles(ASPIRIN),
                                    FingerprintSpec(), 0.4)
        assert info.value.engine == "rdkit"


class TestReferences:
    """Alignment references and the MolGrid search used by Task 6's aligners and Task 10's grid."""

    def test_prepare_is_accepted(self, rd):
        """prepare=True gives the same matches; RDKit has nothing to re-perceive."""
        mol, query = Chem.MolFromSmiles("Cc1ccccc1"), Chem.MolFromSmarts("c1ccccc1")
        assert rd.substructure_matches(mol, query, prepare=True) == rd.substructure_matches(mol, query)

    def test_has_substructure(self, rd):
        """has_substructure answers without modifying the molecule."""
        mol = Chem.MolFromSmiles("Cc1ccccc1")
        before = Chem.MolToMolBlock(mol)
        assert rd.has_substructure(mol, Chem.MolFromSmarts("c1ccccc1")) is True
        assert rd.has_substructure(mol, "[N]") is False
        assert Chem.MolToMolBlock(mol) == before

    def test_substructure_reference_from_smarts(self, rd):
        """A SMARTS reference gets a 2D template and no reference molecule."""
        reference = rd.substructure_reference("c1ccccc1")
        assert reference.refmol is None and reference.usable is True
        assert reference.native.GetNumConformers() == 1
        with pytest.raises(ValueError):
            rd.substructure_reference("c1ccc(")

    def test_substructure_reference_from_molecule(self, rd):
        """A molecule reference is copied, never modified, and is its own reference molecule."""
        ref = Chem.MolFromSmiles("c1ccccc1O")
        reference = rd.substructure_reference(ref)
        assert reference.refmol is reference.native and reference.native is not ref
        assert ref.GetNumConformers() == 0

    def test_mcs_reference(self, rd):
        """The MCS reference is a 2D copy used as both molecule and template."""
        ref = Chem.MolFromSmiles(ASPIRIN)
        reference = rd.mcs_reference(ref, MCSOptions())
        assert reference.native is reference.refmol and reference.native is not ref
        assert not reference.native.GetConformer().Is3D()
        assert ref.GetNumConformers() == 0


class TestCreateAligner:
    """create_aligner picks MCS for an RDKit molecule reference."""

    def test_default_method_for_rdkit_molecule_is_mcs(self, rd):
        """With method=None an RDKit reference aligns by MCS."""
        aligner = create_aligner(Chem.MolFromSmiles(ASPIRIN))
        assert aligner(Chem.MolFromSmiles(SALICYLIC)) is True

    @pytest.mark.parametrize("method", ["fingerprint", "fp"])
    def test_explicit_fingerprint_method_raises(self, rd, method):
        """Asking for the fingerprint aligner on RDKit raises at creation."""
        with pytest.raises(EngineCapabilityError, match="fingerprint aligner"):
            create_aligner(Chem.MolFromSmiles(ASPIRIN), method=method)

    @pytest.mark.parametrize("method", ["fingerprint", "fp"])
    def test_explicit_fingerprint_method_raises_for_a_query_reference(self, rd, method):
        """A query reference does not turn an explicit fingerprint request into a substructure aligner."""
        with pytest.raises(EngineCapabilityError, match="fingerprint aligner"):
            create_aligner(Chem.MolFromSmarts("c1ccccc1"), method=method)

    @pytest.mark.parametrize("method", ["fingerprint", "fp"])
    def test_explicit_fingerprint_method_raises_for_smarts_on_rdkit_default(self, monkeypatch, method):
        """A SMARTS string compiled by the RDKit default engine cannot take a fingerprint request."""
        monkeypatch.setenv("CNOTEBOOK_ENGINE", "rdkit")
        with pytest.raises(EngineCapabilityError, match="fingerprint aligner"):
            create_aligner("c1ccccc1", method=method)

    @pytest.mark.parametrize("method", [None, "substructure"])
    def test_smarts_on_rdkit_default_uses_substructure(self, monkeypatch, method):
        monkeypatch.setenv("CNOTEBOOK_ENGINE", "rdkit")
        aligner = create_aligner("c1ccccc1", method=method)
        assert isinstance(aligner, OESubSearchAligner)
        assert aligner(Chem.MolFromSmiles("c1ccccc1CC")) is True

    @pytest.mark.parametrize("method", ["fingerprint", "fp"])
    def test_smarts_fingerprint_request_on_openeye_default_is_unchanged(self, monkeypatch, method):
        """OpenEye has a fingerprint aligner, so a SMARTS string still gets the substructure aligner."""
        pytest.importorskip("openeye.oechem")
        monkeypatch.setenv("CNOTEBOOK_ENGINE", "openeye")
        assert isinstance(create_aligner("c1ccccc1", method=method), OESubSearchAligner)


def _ink_box(image):
    from PIL import Image, ImageOps

    pixels = Image.open(io.BytesIO(image.data)).convert("L")
    return pixels.size, ImageOps.invert(pixels).point(lambda v: 255 if v > 64 else 0).getbbox()


class TestAlignedDisplay:
    """Aligning an existing RDKit display redoes its layout for the new coordinates."""

    @staticmethod
    def _aligned(rd, ctx):
        from cnotebook.core.render import make_depiction

        depiction = make_depiction(rd.prepare_2d(Chem.MolFromSmiles(BUTYLBENZENE)), ctx=ctx)
        before = rd.display_size(depiction.display)
        assert create_aligner(Chem.MolFromSmiles(NAPHTHALENE), method="mcss")(depiction.display) is True
        return depiction, before

    def test_display_keeps_its_bond_length_and_gets_the_fresh_canvas(self, rd):
        """The aligned display draws at its bond length on the canvas make_display gives the aligned molecule."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction
        from cnotebook.engines.rdkit.display import measured_key

        ctx = CNotebookContext(image_format="png", title=False)
        depiction, before = self._aligned(rd, ctx)
        display = depiction.display
        fresh = make_depiction(rd.copy(display.mol), ctx=ctx).display
        assert rd.display_size(display) == rd.display_size(fresh) != before
        assert display.draw_options["measuredKey"] == measured_key(display.mol, display.draw_options,
                                                                   display.font_file)
        assert _drawn_bond_lengths(display) == pytest.approx([display.bond_px] * display.mol.GetNumBonds(),
                                                             rel=0.01)
        image = depiction.render()
        assert (image.logical_width, image.logical_height) == rd.display_size(display)
        (width, height), (left, top, right, bottom) = _ink_box(image)
        assert left > 0 and top > 0 and right < width and bottom < height

    def test_requested_canvas_size_is_kept(self, rd):
        """With width and height set in the context, the aligned display keeps that canvas."""
        from cnotebook.core.context import CNotebookContext

        ctx = CNotebookContext(image_format="png", title=False, width=300, height=120)
        depiction, before = self._aligned(rd, ctx)
        assert before == rd.display_size(depiction.display) == (300, 120)
        (width, height), (left, top, right, bottom) = _ink_box(depiction.render())
        assert left > 0 and top > 0 and right < width and bottom < height

    def test_rules_survive_the_new_layout(self, rd):
        """Highlights recorded before the alignment are still drawn."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.core.render import make_depiction
        from cnotebook.core.types import Color, Highlight, HighlightStyle

        ctx = CNotebookContext(image_format="png", title=False)
        mol = rd.prepare_2d(Chem.MolFromSmiles(BUTYLBENZENE))
        rule = Highlight(tuple(rd.substructure_matches(mol, "c1ccccc1")), Color(255, 0, 0), HighlightStyle.STICK)
        depiction = make_depiction(mol, ctx=ctx, rules=[rule])
        display = depiction.display
        recorded = (dict(display.highlight_atoms), dict(display.highlight_bonds), len(display.highlight_layers),
                    display.draw_options["continuousHighlight"])
        assert recorded[0]
        assert create_aligner(Chem.MolFromSmiles(NAPHTHALENE), method="mcss")(display) is True
        assert (display.highlight_atoms, display.highlight_bonds, len(display.highlight_layers),
                display.draw_options["continuousHighlight"]) == recorded

    def test_timeout_keyword_is_accepted(self, rd):
        """The MCS aligner takes a timeout in seconds."""
        aligner = create_aligner(Chem.MolFromSmiles(ASPIRIN), method="mcss", timeout=1)
        assert aligner(Chem.MolFromSmiles(SALICYLIC)) is True

    def test_smarts_reference_aligns_rdkit_molecules(self, rd):
        """A SMARTS string reference compiles for the target's engine."""
        assert create_aligner("c1ccccc1")(Chem.MolFromSmiles("Cc1ccccc1")) is True

    def test_mixed_toolkits_raise(self, rd):
        """Aligning an OpenEye molecule to an RDKit reference is a MixedToolkitError."""
        if "openeye" not in engines.available_engines():
            pytest.skip("needs both toolkits")
        oe = engines.get_engine("openeye")
        aligner = create_aligner(Chem.MolFromSmiles(ASPIRIN), method="mcss")
        with pytest.raises(MixedToolkitError):
            aligner(oe.from_smiles(SALICYLIC))
