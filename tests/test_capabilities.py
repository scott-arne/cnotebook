"""One test per row of spec section 13, on each engine.

Rows whose behaviour is the same on both engines use the parametrised ``engine`` fixture; rows
where RDKit differs have one test per engine. The DataFrames row is in test_frames_contract.py
(Task 51), because it needs rdpandas and rdpolars.
"""

import base64
import struct
import warnings

import pytest

from cnotebook import engines
from cnotebook.core import errors
from cnotebook.core import io as cio
from cnotebook.core.align import OEMCSSearchAligner, create_aligner
from cnotebook.core.context import create_local_context
from cnotebook.core.convert import convert_map, convert_molecule
from cnotebook.core.errors import CNotebookWarning, EngineCapabilityError, EngineUnavailableError
from cnotebook.core.io import MoleculeParseError
from cnotebook.core.render import make_depiction, molecule_image, placeholder_image, render_molecule
from cnotebook.core.types import (
    LIGHT_BLUE,
    LIGHT_COLORS,
    BondColors,
    FingerprintSpec,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    ObjectKind,
    Orientation,
)
from cnotebook.engines.base import Capability, MCSOptions, PrepareOptions

ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
SALICYLIC = "OC(=O)c1ccccc1O"
TOLUENE = "Cc1ccccc1"


def _engine_or_skip(name):
    if name not in engines.available_engines():
        pytest.skip(f"{name} is not installed")
    try:
        return engines.get_engine(name)
    except EngineUnavailableError as exc:
        pytest.skip(str(exc))


@pytest.fixture(params=["openeye", "rdkit"])
def engine(request):
    return _engine_or_skip(request.param)


@pytest.fixture
def oe():
    return _engine_or_skip("openeye")


@pytest.fixture
def rd():
    return _engine_or_skip("rdkit")


@pytest.fixture
def fresh_warnings(monkeypatch):
    monkeypatch.setattr(errors, "_WARNED_KEYS", set())


def _png_width(data):
    return struct.unpack(">I", data[16:20])[0]


def _render(engine, mol, *rules, image_format="png"):
    ctx = create_local_context(image_format=image_format)
    return make_depiction(mol, ctx=ctx, rules=rules).render()


def _ring_matches(engine, mol):
    return tuple(engine.substructure_matches(mol, engine.from_smarts("c1ccccc1")))


class TestDepictionRow:
    """Molecule depiction, titles, placeholders, sizing, HiDPI, PNG/SVG: equivalent."""

    def test_formats_hidpi_and_placeholders(self, engine):
        mol = engine.from_smiles(TOLUENE)
        assert render_molecule(mol, format="png").startswith(b"\x89PNG")
        assert b"<svg" in render_molecule(mol, format="svg")
        one = molecule_image(mol, ctx=create_local_context(device_pixel_ratio=1.0))
        two = molecule_image(mol, ctx=create_local_context(device_pixel_ratio=2.0))
        assert two.logical_width == pytest.approx(one.logical_width)
        assert _png_width(two.data) == pytest.approx(2 * _png_width(one.data), rel=0.02)
        for kind in ("empty", "invalid", "exceeds"):
            assert placeholder_image(kind, ctx=create_local_context(), engine=engine).data

    def test_title_and_sizing(self, engine):
        mol = engine.from_smiles(TOLUENE)
        with_title = molecule_image(mol, ctx=create_local_context(title=True, image_format="svg"))
        without = molecule_image(mol, ctx=create_local_context(title=False, image_format="svg"))
        assert with_title.logical_height > without.logical_height          # 63 against 56
        sized = molecule_image(mol, ctx=create_local_context(width=300, height=200, image_format="svg"))
        assert (sized.logical_width, sized.logical_height) == (300, 200)


class TestHighlightRow:
    """SMARTS highlighting: stick, ball-and-stick, color, overlay ball-and-stick, lasso: equivalent."""

    @pytest.mark.parametrize("style", [HighlightStyle.STICK, HighlightStyle.BALL_AND_STICK,
                                       HighlightStyle.COLOR, HighlightStyle.LASSO])
    def test_single_colour_styles(self, engine, style):
        mol = engine.from_smiles(TOLUENE)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            assert _render(engine, mol, Highlight(_ring_matches(engine, mol), LIGHT_BLUE, style)).data

    def test_overlay(self, engine):
        mol = engine.from_smiles(TOLUENE)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            assert _render(engine, mol, HighlightOverlay(_ring_matches(engine, mol), LIGHT_COLORS)).data


class TestCogwheelRow:
    """Cogwheel highlight: ball-and-stick with a warning on RDKit."""

    def test_rdkit_warns_once(self, rd, fresh_warnings):
        mol = rd.from_smiles(TOLUENE)
        rule = Highlight(_ring_matches(rd, mol), LIGHT_BLUE, HighlightStyle.COGWHEEL)
        with pytest.warns(CNotebookWarning, match="cogwheel"):
            _render(rd, mol, rule)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            _render(rd, mol, rule)
        assert Capability.COGWHEEL_HIGHLIGHT not in rd.capabilities
        cog = _render(rd, mol, rule, image_format="svg").data
        ball = _render(rd, mol, Highlight(_ring_matches(rd, mol), LIGHT_BLUE, HighlightStyle.BALL_AND_STICK),
                       image_format="svg").data
        assert cog == ball                                                     # the documented fallback

    def test_openeye_draws_cogwheel(self, oe, fresh_warnings):
        mol = oe.from_smiles(TOLUENE)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            _render(oe, mol, Highlight(_ring_matches(oe, mol), LIGHT_BLUE, HighlightStyle.COGWHEEL))
        assert Capability.COGWHEEL_HIGHLIGHT in oe.capabilities


class TestOverlapColouringRow:
    """Fingerprint-overlap bond colouring: path and circular on RDKit; maccs not attributable."""

    def test_rdkit(self, rd):
        ref, mol = rd.from_smiles(SALICYLIC), rd.from_smiles(ASPIRIN)
        assert rd.fingerprint_overlap(ref, mol, FingerprintSpec(type="path"))
        assert rd.fingerprint_overlap(ref, mol, FingerprintSpec(type="circular"))
        assert rd.fingerprint_overlap(ref, mol, FingerprintSpec(type="maccs")) is None

    def test_openeye(self, oe):
        ref, mol = oe.from_smiles(SALICYLIC), oe.from_smiles(ASPIRIN)
        assert oe.fingerprint_overlap(ref, mol, FingerprintSpec(type="path"))
        assert oe.fingerprint_overlap(ref, mol, FingerprintSpec(type="tree"))
        assert oe.fingerprint_overlap(ref, mol, FingerprintSpec(type="lingo")) is None

    def test_bond_colors_render(self, engine):
        mol = engine.from_smiles(SALICYLIC)
        overlap = engine.fingerprint_overlap(engine.from_smiles(ASPIRIN), mol, FingerprintSpec(type="path"))
        assert _render(engine, mol, BondColors({pair: LIGHT_BLUE for pair in overlap})).data


class TestAlignmentRow:
    """Substructure and MCS alignment: equivalent."""

    def test_substructure_and_mcs(self, engine):
        work = engine.copy(engine.from_smiles(SALICYLIC))
        assert engine.align_to_substructure(work, engine.from_smarts("c1ccccc1")) is True
        ref = engine.prepare_2d(engine.from_smiles(ASPIRIN))
        work = engine.copy(engine.from_smiles(SALICYLIC))
        assert engine.align_to_mcs(work, ref, MCSOptions()) is True


class TestApproximateMCSRow:
    """Approximate MCS: not available on RDKit; RDKit's search with the timeout rule is used."""

    def test_rdkit(self, rd):
        assert Capability.APPROXIMATE_MCS not in rd.capabilities
        assert MCSOptions().timeout == 2.0
        hit = rd.mcs(rd.from_smiles(ASPIRIN), rd.from_smiles(SALICYLIC), MCSOptions(timeout=1))
        assert hit is not None

    def test_openeye(self, oe):
        assert Capability.APPROXIMATE_MCS in oe.capabilities


class TestFingerprintAlignerRow:
    """Fingerprint aligner: EngineCapabilityError on RDKit when requested; MCS by default."""

    def test_rdkit(self, rd):
        with pytest.raises(EngineCapabilityError):
            create_aligner(rd.from_smiles(ASPIRIN), method="fingerprint")
        assert create_aligner(rd.from_smiles(ASPIRIN))(rd.from_smiles(SALICYLIC)) is True
        assert isinstance(create_aligner(rd.from_smiles(ASPIRIN)), OEMCSSearchAligner)
        assert create_aligner(rd.from_smiles(ASPIRIN), min_atoms=100)(rd.from_smiles(SALICYLIC)) is False   # options are honoured

    def test_openeye(self, oe):
        assert Capability.FINGERPRINT_ALIGNER in oe.capabilities
        assert create_aligner(oe.from_smiles(ASPIRIN), method="fingerprint")(oe.from_smiles(SALICYLIC)) is True


class TestPathCircularRow:
    """Fingerprints path, circular: available; bits differ from OpenEye."""

    @pytest.mark.parametrize("fptype", ["path", "circular"])
    def test_available(self, engine, fptype):
        fp = engine.fingerprint(engine.from_smiles(ASPIRIN), FingerprintSpec(type=fptype))
        assert engine.tanimoto(fp, fp) == 1.0


class TestMACCSRow:
    """Fingerprint maccs: RDKit 167-bit keys."""

    def test_rdkit(self, rd):
        assert rd.fingerprint(rd.from_smiles(ASPIRIN), FingerprintSpec(type="maccs")).GetNumBits() == 167

    def test_openeye(self, oe):
        assert oe.fingerprint(oe.from_smiles(ASPIRIN), FingerprintSpec(type="maccs")).GetSize() == 166


class TestOpenEyeOnlyFingerprintsRow:
    """Fingerprints tree, lingo; OpenEye atom/bond type masks: EngineCapabilityError on RDKit."""

    @pytest.mark.parametrize("spec", [FingerprintSpec(type="tree"), FingerprintSpec(type="lingo"),
                                      FingerprintSpec(type="path", atom_type="Aromaticity|AtomicNumber"),
                                      FingerprintSpec(type="path", bond_type="BondOrder")])
    def test_rdkit(self, rd, spec):
        with pytest.raises(EngineCapabilityError):
            rd.fingerprint(rd.from_smiles(ASPIRIN), spec)

    @pytest.mark.parametrize("spec", [FingerprintSpec(type="tree"), FingerprintSpec(type="lingo"),
                                      FingerprintSpec(type="path", atom_type="Aromaticity|AtomicNumber"),
                                      FingerprintSpec(type="path", bond_type="BondOrder")])
    def test_openeye(self, oe, spec):
        assert oe.fingerprint(oe.from_smiles(ASPIRIN), spec) is not None


class TestSmartsSearchRow:
    """SMARTS search: available; RDKit aromaticity model, documented differences."""

    def test_search(self, engine):
        assert len(_ring_matches(engine, engine.from_smiles(ASPIRIN))) == 1

    def test_rdkit_ring_membership_difference(self, rd):
        """The documented [R2] difference (tests/test_rdkit_match.py holds the full table)."""
        assert len(rd.substructure_matches(rd.from_smiles("c1ccc2ccccc2c1"), rd.from_smarts("[R2]"))) == 2


class TestQueryMoleculesRow:
    """Query molecules: available (Mol with query atoms)."""

    def test_query_kind(self, engine):
        query = engine.from_smarts("[#6]~[#8]")
        assert engine.kind(query) is ObjectKind.QUERY
        assert engine.is_valid_query(query)


class TestOrientationRow:
    """Orientation horizontal, vertical: available (cnotebook rotation)."""

    @staticmethod
    def _extent(engine, mol):
        sdf = engine.to_sdf(mol).splitlines()
        natoms = int(sdf[3][:3])
        xs = [float(line[0:10]) for line in sdf[4:4 + natoms]]
        ys = [float(line[10:20]) for line in sdf[4:4 + natoms]]
        return max(xs) - min(xs), max(ys) - min(ys)

    @pytest.mark.parametrize("orientation,wide", [(Orientation.HORIZONTAL, True), (Orientation.VERTICAL, False)])
    def test_rotation(self, engine, orientation, wide):
        mol = engine.prepare_2d(engine.from_smiles("CCCCCCCCCCO"), PrepareOptions(orientation=orientation))
        width, height = self._extent(engine, mol)
        assert (width >= height) is wide

    def test_rdkit_square_warns(self, rd, fresh_warnings):
        assert Capability.SQUARE_ORIENTATION not in rd.capabilities
        with pytest.warns(CNotebookWarning, match="square"):
            rd.prepare_2d(rd.from_smiles(ASPIRIN), PrepareOptions(orientation=Orientation.SQUARE))


class TestRecalculateCoordinatesRow:
    """recalculate_depiction_coordinates options: available (prepare_2d, spec D5)."""

    @pytest.mark.parametrize("options", [
        PrepareOptions(clear_coords=True), PrepareOptions(add_depiction_hydrogens=True),
        PrepareOptions(perceive_bond_stereo=True), PrepareOptions(suppress_hydrogens=True),
    ])
    def test_options(self, engine, options):
        prepared = engine.prepare_2d(engine.from_smiles("C[C@H](N)C(=O)O"), options)
        assert engine.heavy_atom_count(prepared) == 6

    def test_clear_coords_recomputes_and_false_keeps(self, engine):
        prepared = engine.prepare_2d(engine.from_smiles("CCCO"))
        lines = engine.to_sdf(prepared).splitlines()
        lines[4] = f"{50.0:10.4f}" + lines[4][10:]
        moved = cio.load_molecules("\n".join(lines) + "\n", "sdf", engine=engine.name)[0]

        def widest_x(mol):
            sdf = engine.to_sdf(mol).splitlines()
            return max(float(line[0:10]) for line in sdf[4:4 + int(sdf[3][:3])])

        assert widest_x(engine.prepare_2d(moved, PrepareOptions(clear_coords=False))) == 50.0
        assert widest_x(engine.prepare_2d(moved, PrepareOptions(clear_coords=True))) < 10.0   # measured 2.5 and 1.3

    def test_suppress_hydrogens_flag_decides_the_atom_count(self, engine):
        mol = engine.from_smiles("[H]C([H])([H])C([H])([H])O")
        assert engine.num_atoms(engine.prepare_2d(mol, PrepareOptions(suppress_hydrogens=True))) == 3
        assert engine.num_atoms(engine.prepare_2d(mol, PrepareOptions(suppress_hydrogens=False))) == 8


class TestLoadingRow:
    """Loading SMILES, InChI, SDF, MOL, PDB: available."""

    def test_formats(self, engine):
        mol = engine.prepare_2d(engine.from_smiles("CCO"))
        sdf = engine.to_sdf(mol)
        sources = {
            "smiles": "CCO ethanol",
            "inchi": "InChI=1S/C2H6O/c1-2-3/h3H,2H2,1H3",
            "sdf": sdf,
            "mol": sdf.split("$$$$")[0],
            "pdb": engine.to_pdb(mol),
        }
        for fmt, data in sources.items():
            loaded = cio.load_molecules(data, fmt, engine=engine.name)
            assert loaded, fmt
            assert engines.engine_for(loaded[0])[0].name == engine.name
            assert engine.heavy_atom_count(loaded[0]) == 3, fmt


class TestMol2Row:
    """Loading MOL2: limited to what RDKit parses."""

    MOL2 = (
        "@<TRIPOS>MOLECULE\nethanol\n 3 2 0 0 0\nSMALL\nNO_CHARGES\n\n@<TRIPOS>ATOM\n"
        "      1 C1          0.0000    0.0000    0.0000 C.3       1 UNL1        0.0000\n"
        "      2 C2          1.5200    0.0000    0.0000 C.3       1 UNL1        0.0000\n"
        "      3 O1          2.0300    1.4300    0.0000 O.3       1 UNL1        0.0000\n"
        "@<TRIPOS>BOND\n     1     1     2    1\n     2     2     3    1\n"
    )

    def test_loads(self, engine):
        loaded = cio.load_molecules(self.MOL2, "mol2", engine=engine.name)
        assert engine.heavy_atom_count(loaded[0]) == 3

    def test_rdkit_rejects_an_element_it_cannot_parse(self, rd):
        bad = self.MOL2.replace("C.3       1 UNL1", "Zz.9      1 UNL1", 1)
        with pytest.raises(MoleculeParseError, match="No molecules found in mol2 input"):
            cio.load_molecules(bad, "mol2", engine="rdkit")


class TestOpenEyeFormatsRow:
    """Loading OEB; reading or writing OEDB, OEDU: EngineCapabilityError on RDKit."""

    def test_rdkit(self, rd):
        data = base64.b64encode(b"x").decode("ascii")
        with pytest.raises(EngineCapabilityError):
            cio.load_molecules(data, "oeb", encoding="base64", engine="rdkit")
        for fmt in ("oeb", "oedb", "oedu"):
            with pytest.raises(EngineCapabilityError):
                rd.read(b"", fmt)
        assert Capability.OEB_FORMAT not in rd.capabilities

    def test_openeye(self, oe):
        assert Capability.OEB_FORMAT in oe.capabilities


class TestDesignUnitsRow:
    """Design units: OpenEye only."""

    def test_rdkit(self, rd, monkeypatch):
        assert Capability.DESIGN_UNITS not in rd.capabilities

        def unavailable(name):
            raise EngineUnavailableError(name, "not installed")

        monkeypatch.setattr(cio, "get_engine", unavailable)
        with pytest.raises(EngineUnavailableError):
            cio.load_design_unit(base64.b64encode(b"x").decode("ascii"))
        with pytest.raises(EngineCapabilityError):
            rd.read_design_unit(b"x")

    def test_rdkit_display_and_c3d(self, rd, monkeypatch):
        from cnotebook.core import render
        from cnotebook.core.convert import convert_design_unit

        monkeypatch.setattr(render, "engine_for", lambda obj: (rd, ObjectKind.DESIGN_UNIT))
        with pytest.raises(EngineCapabilityError):
            render.design_unit_image(object(), ctx=create_local_context())
        with pytest.raises(EngineCapabilityError):
            rd.design_unit_to_pdb(object())
        with pytest.raises(TypeError):
            convert_design_unit(object())

    def test_openeye(self, oe):
        assert Capability.DESIGN_UNITS in oe.capabilities


class TestC3DMoleculesRow:
    """C3D molecules and conformers: available; ETKDGv3 replaces Omega."""

    def test_rdkit(self, rd):
        with pytest.warns(CNotebookWarning, match="ETKDG"):
            assert convert_molecule(rd.from_smiles(SALICYLIC)).format == "sdf"

    def test_rdkit_conformers_become_frames(self, rd):
        from rdkit import Chem
        from rdkit.Chem import AllChem

        from cnotebook.core.convert import convert_conformers

        mol = Chem.AddHs(Chem.MolFromSmiles("CCCC"))
        AllChem.EmbedMultipleConfs(mol, 3, randomSeed=7)
        data = convert_conformers(mol)
        assert data.frames is True and data.data.count("$$$$") == 3
        with pytest.raises(ValueError, match="more than one conformer"):
            convert_conformers(Chem.MolFromSmiles("CC"))

    def test_openeye(self, oe):
        with pytest.warns(CNotebookWarning, match="OEOmega"):
            assert convert_molecule(oe.from_smiles(SALICYLIC)).format == "sdf"


class TestC3DMapsRow:
    """C3D OEScalarGrid maps: OpenEye only; file-path maps work on both."""

    def test_path_maps(self, engine, tmp_path):
        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x00" * 16)
        assert convert_map(path).format == "ccp4"

    def test_scalar_grid_capability(self, engine):
        assert (Capability.SCALAR_GRIDS in engine.capabilities) is (engine.name == "openeye")

    def test_rdkit_scalar_grid_raises(self, rd):
        with pytest.raises(EngineCapabilityError):
            rd.scalar_grid_to_ccp4(object())


class TestMolGridRow:
    """MolGrid (render, search, selection, export, clusters): available."""

    def test_grid(self, engine):
        pytest.importorskip("anywidget")
        from cnotebook.grid import MolGrid

        grid = MolGrid([engine.from_smiles(SALICYLIC), engine.from_smiles("CCO")], cluster=["a", "b"], select=True)
        assert grid.render_item(0)
        assert grid.search_smarts("c1ccccc1") == ([0], None)
        assert grid._prepare_export_data()[1]["smiles"] == "CCO"
        assert grid.cluster_labels is not None
        grid.selection = [1]
        assert grid.get_selection_indices() == [1]
        assert len(grid.get_selection()) == 1


class TestCallbacksRow:
    """Display callbacks: available; receive RDKitDisplay."""

    def test_callbacks(self, engine):
        ctx = create_local_context()
        seen, openeye_only = [], []
        ctx.add_callback(seen.append)
        ctx.add_callback(openeye_only.append, engine="openeye")
        molecule_image(engine.from_smiles(TOLUENE), ctx=ctx)
        expected = "RDKitDisplay" if engine.name == "rdkit" else "OE2DMolDisplay"
        assert type(seen[0]).__name__ == expected
        assert bool(openeye_only) is (engine.name == "openeye")
