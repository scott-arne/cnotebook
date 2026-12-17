"""3D coordinates and conformers for RDKit molecules (spec D7)."""

from __future__ import annotations

from rdkit import Chem
from rdkit.Chem import rdDistGeom

from cnotebook.engines.rdkit.molecules import sanitized_copy, title

#: Fixed so the same molecule always embeds to the same coordinates
ETKDG_SEED = 42


def ensure_3d(mol: Chem.Mol, *, generate: bool) -> tuple[Chem.Mol, bool]:
    """*mol* with 3D coordinates, embedding a copy with ETKDGv3 when it has none.

    The copy is sanitized first, so a molecule read with sanitization off still embeds.

    :param mol: Molecule; it is never modified.
    :param generate: When ``False``, return *mol* as it is.
    :returns: ``(molecule, generated)``. The molecule is *mol* itself when nothing was
        generated, otherwise a new molecule with explicit hydrogens.
    :raises ValueError: When *mol* does not sanitize or embedding fails.
    """
    has_3d = mol.GetNumConformers() > 0 and mol.GetConformer().Is3D()
    if has_3d or not generate:
        return mol, False
    sanitized = sanitized_copy(mol)
    work = Chem.AddHs(sanitized) if sanitized is not None else None
    params = rdDistGeom.ETKDGv3()
    # rdkit-stubs types these property setters as (*args, **kwargs), so mypy rejects a plain assignment.
    params.randomSeed = ETKDG_SEED  # type: ignore[assignment]
    if work is None or rdDistGeom.EmbedMolecule(work, params) != 0:
        raise ValueError(f"Failed to generate 3D coordinates for molecule '{title(mol) or 'untitled'}'")
    return work, True


def conformers(mol: Chem.Mol) -> list[Chem.Mol]:
    """One single-conformer copy of *mol* per conformer, in conformer order, titles kept."""
    return [Chem.Mol(mol, confId=conf.GetId()) for conf in mol.GetConformers()]
