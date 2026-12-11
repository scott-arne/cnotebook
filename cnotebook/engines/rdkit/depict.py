"""2D depiction preparation for the RDKit engine."""

from __future__ import annotations

import math
import statistics

import numpy as np
from rdkit import Chem
from rdkit.Chem import rdCoordGen, rdDepictor
from rdkit.Geometry import Point3D

from cnotebook.core.errors import warn_once
from cnotebook.core.types import Orientation
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.rdkit.molecules import is_query, is_valid

# RDKit's own 2D layout uses bonds of this length; it is also the fallback when a
# molecule has no bonds to measure.
RDKIT_BOND_LENGTH = 1.5


def median_bond_length(mol: Chem.Mol) -> float:
    """Median bond length in the first conformer's coordinate units."""
    if mol.GetNumConformers() == 0 or mol.GetNumBonds() == 0:
        return RDKIT_BOND_LENGTH
    conf = mol.GetConformer()
    lengths = [
        (conf.GetAtomPosition(b.GetBeginAtomIdx()) - conf.GetAtomPosition(b.GetEndAtomIdx())).Length()
        for b in mol.GetBonds()
    ]
    lengths = [length for length in lengths if length > 1e-6]
    return statistics.median(lengths) if lengths else RDKIT_BOND_LENGTH


UNIT_WINDOW = (0.9, 1.1)
"""Mean bond lengths, in coordinate units, that OpenEye draws at one unit per bond length."""


def bond_unit_length(mol: Chem.Mol) -> float:
    """Coordinate length drawn as one bond length, following OpenEye.

    OpenEye draws one coordinate unit as one bond length while the mean bond length is
    within :data:`UNIT_WINDOW`, and the mean bond at one bond length otherwise. Its own
    layout and CoordGen use 1-unit bonds and RDKit's own layout 1.5-unit bonds, so for
    those this is about the median. It differs for bridged layouts: OpenEye draws
    quinine (mean 1.106, median 1.008) about 10% smaller than the median would.
    Molecules without bonds use :data:`RDKIT_BOND_LENGTH`.
    """
    if mol.GetNumConformers() == 0 or mol.GetNumBonds() == 0:
        return RDKIT_BOND_LENGTH
    conf = mol.GetConformer()
    lengths = [
        (conf.GetAtomPosition(b.GetBeginAtomIdx()) - conf.GetAtomPosition(b.GetEndAtomIdx())).Length()
        for b in mol.GetBonds()
    ]
    lengths = [length for length in lengths if length > 1e-6]
    if not lengths:
        return RDKIT_BOND_LENGTH
    mean = statistics.fmean(lengths)
    low, high = UNIT_WINDOW
    return 1.0 if low <= mean <= high else mean


def _has_2d(mol: Chem.Mol) -> bool:
    return mol.GetNumConformers() > 0 and not mol.GetConformer().Is3D()


def _depiction_hydrogen_atoms(mol: Chem.Mol) -> tuple[int, ...]:
    # Stereocentres whose three heavy neighbours are all ring bonds (fused and bridged
    # ring junctions) need an explicit hydrogen to carry the wedge.
    return tuple(
        atom.GetIdx() for atom in mol.GetAtoms()
        if atom.GetChiralTag() != Chem.ChiralType.CHI_UNSPECIFIED
        and atom.GetTotalNumHs() == 1
        and atom.GetDegree() == 3
        and all(bond.IsInRing() for bond in atom.GetBonds())
    )


def _align_principal_axis(mol: Chem.Mol, *, vertical: bool) -> None:
    conf = mol.GetConformer()
    points = conf.GetPositions()[:, :2]
    if len(points) < 2:
        return
    centre = points.mean(axis=0)
    centred = points - centre
    eigenvalues, eigenvectors = np.linalg.eigh(np.cov(centred.T))
    major = eigenvectors[:, int(np.argmax(eigenvalues))]
    target = math.pi / 2 if vertical else 0.0
    angle = target - math.atan2(major[1], major[0])
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    for index, (x, y) in enumerate(centred):
        conf.SetAtomPosition(index, Point3D(x * cos_a - y * sin_a, x * sin_a + y * cos_a, 0.0))


def _finite_coords(mol: Chem.Mol) -> bool:
    return bool(np.isfinite(mol.GetConformer().GetPositions()).all())


def _compute_coords(mol: Chem.Mol) -> None:
    rdCoordGen.AddCoords(mol)
    if mol.GetNumAtoms() == 0 or _finite_coords(mol):
        return
    # CoordGen lays out nothing without a heavy atom ([H][H], [H]) and leaves NaN.
    # RDKit's own layout handles these, unless the process-wide CoordGen preference
    # routes it back to CoordGen; that preference is the user's and is left alone, so
    # the last resort is a row of atoms at the standard bond length.
    rdDepictor.Compute2DCoords(mol)
    if _finite_coords(mol):
        return
    conf = mol.GetConformer()
    offset = (mol.GetNumAtoms() - 1) / 2
    for index in range(mol.GetNumAtoms()):
        conf.SetAtomPosition(index, Point3D((index - offset) * RDKIT_BOND_LENGTH, 0.0, 0.0))


def prepare_2d(mol: Chem.Mol, options: PrepareOptions) -> Chem.Mol:
    """Return a copy of *mol* ready for 2D depiction; *mol* is never modified.

    :param mol: Source molecule or query.
    :param options: Preparation options. ``clear_coords=True`` always recomputes the
        coordinates; ``False`` and ``None`` keep existing 2D coordinates and compute them
        when the molecule has none or only 3D ones (as OpenEye does). Only freshly computed
        coordinates get the default orientation. ``preserve_type`` changes nothing: RDKit
        has one molecule class.

    Molecules that fail sanitization (and empty ones) skip the steps that need a
    sanitized molecule (hydrogen suppression, depiction hydrogens, wedging) but still get
    coordinates and orientation, as in OpenEye. Coordinates come from
    ``rdCoordGen.AddCoords`` on the private copy, so the process-wide
    ``rdDepictor`` CoordGen preference is never changed. CoordGen gives NaN coordinates
    to molecules without heavy atoms (``[H][H]``); those fall back to
    ``rdDepictor.Compute2DCoords`` and, should that also give NaN, to a row along x, so
    the prepared copy always has finite coordinates.
    :returns: The prepared copy.
    """
    work = Chem.Mol(mol)
    query = is_query(work)
    # Hydrogen handling and wedging need valence information, which an unsanitized
    # molecule lacks; such a molecule must still be depicted rather than abort a column.
    chemistry = not query and is_valid(work)
    if options.suppress_hydrogens and chemistry:
        work = Chem.RemoveHs(work)
    if options.add_depiction_hydrogens and chemistry:
        atoms = _depiction_hydrogen_atoms(work)
        if atoms:
            work = Chem.AddHs(work, onlyOnAtoms=atoms, addCoords=_has_2d(work))
    # ``clear`` means the coordinates are computed here, so False cannot leave a molecule
    # without 2D coordinates (no conformer, 3D only, or non-finite).
    clear = options.clear_coords is True or not _has_2d(work) or not _finite_coords(work)
    if clear:
        _compute_coords(work)
    orientation = options.orientation
    if orientation is Orientation.SQUARE:
        warn_once("rdkit-orientation-square",
                  "RDKit has no square orientation; molecules are drawn in the default orientation")
        orientation = Orientation.DEFAULT
    if orientation is Orientation.HORIZONTAL or (orientation is Orientation.DEFAULT and clear):
        _align_principal_axis(work, vertical=False)
    elif orientation is Orientation.VERTICAL:
        _align_principal_axis(work, vertical=True)
    if options.perceive_bond_stereo and chemistry:
        Chem.WedgeMolBonds(work, work.GetConformer())
    return work
