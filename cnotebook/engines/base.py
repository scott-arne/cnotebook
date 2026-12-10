"""The engine and canvas protocols every toolkit implementation satisfies (spec A3).

Nothing here imports a toolkit. Native objects (molecules, displays, fingerprints, search
objects) are typed ``Any``: only the engine that created them looks inside.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Literal, Protocol, runtime_checkable

from cnotebook.core.types import (
    Color,
    DisplayRule,
    FingerprintSpec,
    Match,
    ObjectKind,
    Orientation,
    RenderedImage,
)

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext
    from cnotebook.core.render import Depiction

MCSFunc = Literal["atoms", "bonds", "atoms_and_cycles", "bonds_and_cycles"]
MCS_FUNCS: tuple[str, ...] = ("atoms", "bonds", "atoms_and_cycles", "bonds_and_cycles")


class Capability(Enum):
    """Features one engine has and another may lack (spec section 13)."""

    DESIGN_UNITS = "design_units"
    SCALAR_GRIDS = "scalar_grids"
    OEB_FORMAT = "oeb_format"
    TREE_FINGERPRINT = "tree_fingerprint"
    LINGO_FINGERPRINT = "lingo_fingerprint"
    FINGERPRINT_TYPE_MASKS = "fingerprint_type_masks"
    FINGERPRINT_ALIGNER = "fingerprint_aligner"
    APPROXIMATE_MCS = "approximate_mcs"
    COGWHEEL_HIGHLIGHT = "cogwheel_highlight"
    IMAGES = "images"
    SQUARE_ORIENTATION = "square_orientation"


@dataclass(frozen=True)
class MCSOptions:
    """Maximum common substructure settings with their 4.x defaults.

    :param func: What the search maximises; ``*_and_cycles`` keeps rings whole.
    :param min_atoms: Smallest MCS accepted.
    :param timeout: Seconds; RDKit rounds it up to a whole second (minimum 1), OpenEye ignores it.
    """

    func: MCSFunc = "bonds_and_cycles"
    min_atoms: int = 1
    timeout: float = 2.0

    def __post_init__(self) -> None:
        if self.func not in MCS_FUNCS:
            raise ValueError(f"Unknown MCS evaluation function name: {self.func}")


@dataclass(frozen=True)
class PrepareOptions:
    """2D depiction preparation; the flag defaults are OpenEye's ``OEPrepareDepiction`` defaults.

    :param clear_coords: ``True`` recomputes coordinates, ``False`` keeps them, ``None`` keeps
        them only when the molecule already has 2D coordinates.
    :param preserve_type: Copy through the molecule's own model (OpenEye ``CreateCopy``) so a
        multi-conformer molecule stays one; by default the copy is a single-conformer
        depiction molecule, as 4.x ``prepare_depiction_copy`` makes.
    """

    clear_coords: bool | None = None
    orientation: Orientation = Orientation.DEFAULT
    add_depiction_hydrogens: bool = True
    perceive_bond_stereo: bool = True
    suppress_hydrogens: bool = True
    preserve_type: bool = False


@dataclass(frozen=True)
class AlignmentReference:
    """A reference prepared once for repeated alignment.

    :param native: The engine's search object (OpenEye ``OESubSearch``/``OEMCSSearch``,
        RDKit query molecule).
    :param refmol: The prepared reference molecule copy, when the reference was a molecule.
    :param usable: ``False`` when the reference cannot drive alignment (no 2D pattern).
    """

    native: Any
    refmol: Any | None
    usable: bool = True


@dataclass(frozen=True)
class FingerprintOverlap:
    """Per-bond fingerprint feature counts for a reference and a target.

    :param ref_bonds: ``(begin, end) -> count`` in the reference.
    :param mol_bonds: ``(begin, end) -> count`` in the target.
    :param count: Number of overlapping features found, including ones that reach no bond.
    """

    ref_bonds: Mapping[tuple[int, int], int]
    mol_bonds: Mapping[tuple[int, int], int]
    count: int


@runtime_checkable
class Canvas(Protocol):
    """A drawing surface for placeholders, labels and composed summary images."""

    width: float
    height: float

    def draw_text(self, x: float, y: float, text: str, *, size: float, color: Color,
                  align: Literal["left", "center", "right"] = "center", bold: bool = False) -> None: ...

    def draw_display(self, display: Any, x: float, y: float, width: float, height: float) -> None: ...

    def finish(self) -> RenderedImage: ...


@runtime_checkable
class Engine(Protocol):
    """Everything cnotebook asks of a chemistry toolkit."""

    name: str
    capabilities: frozenset[Capability]

    # objects
    def kind(self, obj: Any) -> ObjectKind | None: ...
    def reference_kind(self, ref: Any) -> Literal["substructure", "mcs", "query", "molecule"] | None: ...

    # molecules
    def copy(self, mol: Any) -> Any: ...
    def is_valid(self, mol: Any) -> bool: ...
    def num_atoms(self, mol: Any) -> int: ...
    def heavy_atom_count(self, mol: Any) -> int: ...
    def title(self, mol: Any) -> str: ...
    def sd_data(self, mol: Any) -> dict[str, str]: ...
    def to_smiles(self, mol: Any) -> str: ...
    def from_smiles(self, text: str) -> Any: ...
    def from_smarts(self, text: str) -> Any: ...
    def induced_bonds(self, mol: Any, atoms: Sequence[int]) -> tuple[tuple[int, int], ...]: ...
    def match_from_atoms(self, mol: Any, atoms: Sequence[int]) -> Match:
        """Build a match from atom indices, adding every bond between two listed atoms.

        :param mol: Molecule the indices refer to.
        :param atoms: Atom indices; indices not present in *mol* are skipped.
        :returns: The match, atoms and bonds in the molecule's own order.
        """
        ...

    # depiction
    def prepare_2d(self, mol: Any, options: PrepareOptions = PrepareOptions()) -> Any: ...
    def make_display(self, depiction: Depiction, ctx: CNotebookContext, style: Any, *,
                     width: float | None = None, height: float | None = None,
                     scale: float | None = None, hide_title: bool = False,
                     margin: float | None = None) -> Any: ...
    def apply_rule(self, display: Any, rule: DisplayRule) -> None: ...
    def display_molecule(self, display: Any) -> Any: ...
    def display_size(self, display: Any) -> tuple[float, float]: ...
    def display_scale(self, display: Any) -> float: ...
    def copy_display(self, display: Any) -> Any: ...
    def render_display(self, display: Any, ctx: CNotebookContext) -> RenderedImage: ...
    def canvas(self, width: float, height: float, image_format: str, *, scale: float = 1.0) -> Canvas: ...

    # matching and alignment
    def substructure_matches(self, mol: Any, query: Any, *, unique: bool = True,
                             max_matches: int | None = None, prepare: bool = False) -> list[Match]: ...
    def is_valid_query(self, query: Any) -> bool: ...
    def mcs(self, ref: Any, mol: Any, options: MCSOptions = MCSOptions()) -> Match | None: ...
    def substructure_reference(self, ref: Any) -> AlignmentReference: ...
    def mcs_reference(self, ref: Any, options: MCSOptions = MCSOptions()) -> AlignmentReference: ...
    def align_to_substructure(self, mol: Any, query: Any) -> bool: ...
    def align_to_mcs(self, mol: Any, ref: Any, options: MCSOptions = MCSOptions()) -> bool: ...
    def align_to_fingerprint(self, mol: Any, ref: Any, spec: FingerprintSpec, threshold: float) -> bool: ...

    # fingerprints
    def fingerprint(self, mol: Any, spec: FingerprintSpec) -> Any: ...
    def tanimoto(self, fp_a: Any, fp_b: Any) -> float: ...
    def fingerprint_overlap(self, ref: Any, mol: Any, spec: FingerprintSpec) -> dict[tuple[int, int], int] | None: ...
    def fingerprint_overlap_detail(self, ref: Any, mol: Any, spec: FingerprintSpec) -> FingerprintOverlap | None: ...

    # 3D and I/O
    def ensure_3d(self, mol: Any, *, generate: bool) -> tuple[Any, bool]: ...
    def conformers(self, mol: Any) -> list[Any]: ...
    def to_sdf(self, mol: Any) -> str: ...
    def to_pdb(self, mol: Any) -> str: ...
    def has_residue_info(self, mol: Any) -> bool: ...
    def read(self, data: str | bytes, fmt: str) -> Iterator[Any]: ...

    # diagnostics
    def quiet(self) -> AbstractContextManager[None]: ...
