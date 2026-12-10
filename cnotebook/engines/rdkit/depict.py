"""2D depiction preparation for the RDKit engine."""

from __future__ import annotations

import math
import statistics
import threading
from collections.abc import Iterator
from contextlib import contextmanager

import numpy as np
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Geometry import Point3D

from cnotebook.core.errors import warn_once
from cnotebook.core.types import Orientation
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.rdkit.molecules import is_query

# RDKit's own 2D layout uses bonds of this length; it is also the fallback when a
# molecule has no bonds to measure.
RDKIT_BOND_LENGTH = 1.5


# Serialises the whole get/set/compute/restore region: two threads interleaving it could
# each save the other's temporary True and leave CoordGen switched on for the session.
_COORDGEN_LOCK = threading.RLock()


@contextmanager
def coordgen() -> Iterator[None]:
    """Prefer CoordGen for the enclosed block and restore the caller's setting afterwards.

    ``SetPreferCoordGen`` is process-wide, so leaving it changed would alter every
    later depiction in the user's session. The block holds ``_COORDGEN_LOCK``.
    """
    with _COORDGEN_LOCK:
        previous = rdDepictor.GetPreferCoordGen()
        rdDepictor.SetPreferCoordGen(True)
        try:
            yield
        finally:
            rdDepictor.SetPreferCoordGen(previous)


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


def prepare_2d(mol: Chem.Mol, options: PrepareOptions) -> Chem.Mol:
    """Return a copy of *mol* ready for 2D depiction; *mol* is never modified.

    :param mol: Source molecule or query.
    :param options: Preparation options. ``clear_coords=True`` always recomputes the
        coordinates; ``False`` and ``None`` keep existing 2D coordinates and compute them
        when the molecule has none or only 3D ones (as OpenEye does). Only freshly computed
        coordinates get the default orientation. ``preserve_type`` changes nothing: RDKit
        has one molecule class.
    :returns: The prepared copy.
    """
    work = Chem.Mol(mol)
    query = is_query(work)
    if options.suppress_hydrogens and not query:
        work = Chem.RemoveHs(work)
    if options.add_depiction_hydrogens and not query:
        atoms = _depiction_hydrogen_atoms(work)
        if atoms:
            work = Chem.AddHs(work, onlyOnAtoms=atoms, addCoords=_has_2d(work))
    # ``clear`` means the coordinates are computed here, so False cannot leave a molecule
    # without 2D coordinates (no conformer, or 3D only).
    clear = options.clear_coords is True or not _has_2d(work)
    if clear:
        with coordgen():
            rdDepictor.Compute2DCoords(work)
    orientation = options.orientation
    if orientation is Orientation.SQUARE:
        warn_once("rdkit-orientation-square",
                  "RDKit has no square orientation; molecules are drawn in the default orientation")
        orientation = Orientation.DEFAULT
    if orientation is Orientation.HORIZONTAL or (orientation is Orientation.DEFAULT and clear):
        _align_principal_axis(work, vertical=False)
    elif orientation is Orientation.VERTICAL:
        _align_principal_axis(work, vertical=True)
    if options.perceive_bond_stereo and not query:
        Chem.WedgeMolBonds(work, work.GetConformer())
    return work
