"""The RDKit implementation of the engine protocol."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager
from typing import TYPE_CHECKING, Any, Literal, NoReturn

from rdkit import Chem, rdBase

from cnotebook.core.types import (
    DisplayRule,
    EngineCapabilityError,
    FingerprintSpec,
    Match,
    ObjectKind,
    RenderedImage,
)
from cnotebook.engines.base import AlignmentReference, Capability, FingerprintOverlap, MCSOptions, PrepareOptions
from cnotebook.engines.rdkit import depict, molecules, render
from cnotebook.engines.rdkit import fingerprints as _fingerprints
from cnotebook.engines.rdkit import formats as _formats
from cnotebook.engines.rdkit import highlight as _highlight
from cnotebook.engines.rdkit import match as _match
from cnotebook.engines.rdkit import threed as _threed
from cnotebook.engines.rdkit.canvas import RDKitCanvas
from cnotebook.engines.rdkit.display import RDKitDisplay, measured_key

if TYPE_CHECKING:
    from cnotebook.styles import Style

_DEFAULT_PREPARE = PrepareOptions()
_DEFAULT_MCS = MCSOptions()


def _not_yet(feature: str) -> NoReturn:
    raise EngineCapabilityError(feature, "rdkit")


class _BlockLogs(AbstractContextManager[None]):
    """``with`` support for ``rdBase.BlockLogs``, which un-blocks when released."""

    def __enter__(self) -> None:
        self._block = rdBase.BlockLogs()

    def __exit__(self, *exc: object) -> None:
        del self._block


class RDKitEngine:
    """Draws and processes ``rdkit.Chem.Mol`` objects."""

    name = "rdkit"
    # Every Capability member names an OpenEye-only feature (spec section 13).
    capabilities: frozenset[Capability] = frozenset()

    # objects
    def kind(self, obj: Any) -> ObjectKind | None:
        return molecules.kind(obj)

    # molecules
    def copy(self, mol: Chem.Mol) -> Chem.Mol:
        return Chem.Mol(mol)

    def is_valid(self, mol: Chem.Mol | RDKitDisplay) -> bool:
        # Core code asks displays too, as OpenEye's OE2DMolDisplay answers IsValid().
        if isinstance(mol, RDKitDisplay):
            return molecules.is_valid(mol.mol)
        return molecules.is_valid(mol)

    def num_atoms(self, mol: Chem.Mol) -> int:
        return mol.GetNumAtoms()

    def heavy_atom_count(self, mol: Chem.Mol) -> int:
        return molecules.heavy_atom_count(mol)

    def title(self, mol: Chem.Mol) -> str:
        return molecules.title(mol)

    def sd_data(self, mol: Chem.Mol) -> dict[str, str]:
        return molecules.sd_data(mol)

    def to_smiles(self, mol: Chem.Mol) -> str:
        return molecules.to_smiles(mol)

    def from_smiles(self, text: str) -> Chem.Mol:
        return molecules.from_smiles(text)

    def from_smarts(self, text: str) -> Chem.Mol:
        return molecules.from_smarts(text)

    def induced_bonds(self, mol: Chem.Mol, atoms: Sequence[int]) -> tuple[tuple[int, int], ...]:
        return molecules.induced_bonds(mol, atoms)

    def match_from_atoms(self, mol: Chem.Mol, atoms: Sequence[int]) -> Match:
        return molecules.match_from_atoms(mol, atoms)

    def reference_kind(self, ref: Any) -> Literal["substructure", "mcs", "query", "molecule"] | None:
        return molecules.reference_kind(ref)

    # depiction
    def prepare_2d(self, mol: Chem.Mol, options: PrepareOptions = _DEFAULT_PREPARE) -> Chem.Mol:
        # RDKit logs warnings here that preparation handles ("not removing hydrogen atom
        # without neighbors" for [H], "unrecognized bond type" for some SMARTS queries).
        with self.quiet():
            return depict.prepare_2d(mol, options)

    def make_display(self, depiction: Any, ctx: Any, style: Any, *, width: float | None = None,
                     height: float | None = None, scale: float | None = None,
                     hide_title: bool = False, margin: float | None = None) -> RDKitDisplay:
        return render.make_display(depiction, ctx, style, width=width, height=height,
                                   scale=scale, hide_title=hide_title, margin=margin)

    def apply_rule(self, display: Any, rule: DisplayRule) -> None:
        """Record *rule* on an :class:`RDKitDisplay`; see :mod:`cnotebook.engines.rdkit.highlight`."""
        _highlight.apply_rule(display, rule)

    def display_molecule(self, display: RDKitDisplay) -> Chem.Mol:
        return display.mol

    def relayout_display(self, display: RDKitDisplay) -> None:
        render.relayout(display)

    def display_size(self, display: RDKitDisplay) -> tuple[float, float]:
        return display.width, display.height

    def display_scale(self, display: RDKitDisplay) -> float:
        """The bond length in pixels the structure is drawn at; see :meth:`RDKitDisplay.drawn_bond_px`."""
        return display.drawn_bond_px()

    def copy_display(self, display: RDKitDisplay) -> RDKitDisplay:
        return display.copy()

    def display_style(self, display: RDKitDisplay) -> Style | None:
        """The style :func:`~cnotebook.engines.rdkit.render.make_display` drew *display* with."""
        return display.style

    def render_target(self, display: RDKitDisplay, ctx: Any) -> RDKitDisplay:
        """A copy: RDKit oversamples any display when it renders it."""
        return display.copy()

    def render_display(self, display: RDKitDisplay, ctx: Any) -> RenderedImage:
        fmt = ctx.image_format
        oversample = ctx.device_pixel_ratio if fmt == "png" else 1.0
        mime = "image/png" if fmt == "png" else "image/svg+xml"
        return RenderedImage(display.render(fmt, oversample), mime, display.width, display.height)

    def canvas(self, width: float, height: float, image_format: str, *, scale: float = 1.0) -> RDKitCanvas:
        return RDKitCanvas(width, height, image_format, scale=scale)

    def scale_bond_widths(self, display: RDKitDisplay, factor: float) -> None:
        """See :meth:`Engine.scale_bond_widths`; scales from the display's original stroke width.

        ``bondLineWidth`` is part of the measurement fingerprint (:func:`measured_key`). A
        stroke no wider than the one ``make_display`` measured cannot grow the ink, so a
        measurement that still held is re-keyed and the display keeps drawing at its own
        scale; a wider stroke invalidates it and RDKit fits the drawing itself.
        """
        values = display.draw_options
        default = values.setdefault("defaultBondLineWidth", values["bondLineWidth"])
        was_measured = values.get("measuredKey") == measured_key(display.mol, values, display.font_file)
        values["bondLineWidth"] = max(1.0, float(default) * factor)
        if was_measured and values["bondLineWidth"] <= float(default):
            values["measuredKey"] = measured_key(display.mol, values, display.font_file)

    # matching and alignment
    def substructure_matches(self, mol: Any, query: Any, *, unique: bool = True,
                             max_matches: int | None = None, prepare: bool = False) -> list[Match]:
        return _match.substructure_matches(mol, query, unique=unique, max_matches=max_matches, prepare=prepare)

    def has_substructure(self, mol: Any, query: Any) -> bool:
        return _match.has_substructure(mol, query)

    def is_valid_query(self, query: Any) -> bool:
        return _match.is_valid_query(query)

    def mcs(self, ref: Any, mol: Any, options: MCSOptions = _DEFAULT_MCS) -> Match | None:
        return _match.mcs(ref, mol, options)

    def substructure_reference(self, ref: Any) -> AlignmentReference:
        return _match.substructure_reference(ref)

    def mcs_reference(self, ref: Any, options: MCSOptions = _DEFAULT_MCS) -> AlignmentReference:
        return _match.mcs_reference(ref, options)

    def align_to_substructure(self, mol: Any, query: Any) -> bool:
        return _match.align_to_substructure(mol, query)

    def align_to_mcs(self, mol: Any, ref: Any, options: MCSOptions = _DEFAULT_MCS) -> bool:
        return _match.align_to_mcs(mol, ref, options)

    def align_to_fingerprint(self, mol: Any, ref: Any, spec: FingerprintSpec, threshold: float, *,
                             ref_fp: Any = None, fp: Any = None) -> bool:
        _match.align_to_fingerprint(mol, ref, spec, threshold, ref_fp=ref_fp, fp=fp)

    # fingerprints
    def fingerprint(self, mol: Any, spec: FingerprintSpec) -> Any:
        return _fingerprints.make_fingerprint(mol, spec)

    def tanimoto(self, fp_a: Any, fp_b: Any) -> float:
        return _fingerprints.tanimoto(fp_a, fp_b)

    def fingerprint_overlap(self, ref: Any, mol: Any, spec: FingerprintSpec) -> dict[tuple[int, int], int] | None:
        return _fingerprints.fingerprint_overlap(ref, mol, spec)

    def fingerprint_overlap_detail(self, ref: Any, mol: Any, spec: FingerprintSpec) -> FingerprintOverlap | None:
        return _fingerprints.fingerprint_overlap_detail(ref, mol, spec)

    # 3D and I/O
    def ensure_3d(self, mol: Any, *, generate: bool) -> tuple[Any, bool]:
        return _threed.ensure_3d(mol, generate=generate)

    def conformers(self, mol: Any) -> list[Any]:
        return _threed.conformers(mol)

    def to_sdf(self, mol: Any) -> str:
        return _formats.to_sdf(mol)

    def to_pdb(self, mol: Any) -> str:
        return _formats.to_pdb(mol)

    def has_residue_info(self, mol: Any) -> bool:
        return _formats.has_residue_info(mol)

    def read(self, data: str | bytes, fmt: str, *, skip_invalid: bool = True) -> Iterator[Any]:
        return _formats.read(data, fmt, skip_invalid=skip_invalid)

    # OpenEye-only (spec section 13): permanent capability errors
    def read_design_unit(self, data: bytes) -> NoReturn:
        raise EngineCapabilityError("design units", self.name)

    def design_unit_to_pdb(self, du: Any) -> NoReturn:
        raise EngineCapabilityError("design units", self.name)

    def scalar_grid_to_ccp4(self, grid: Any) -> NoReturn:
        raise EngineCapabilityError("scalar grids", self.name)

    def quiet(self) -> AbstractContextManager[None]:
        """Silence RDKit's own log output for the enclosed block."""
        return _BlockLogs()
