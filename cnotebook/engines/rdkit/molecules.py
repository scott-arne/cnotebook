"""Molecule helpers for the RDKit engine."""

from __future__ import annotations

import contextlib
from collections.abc import Sequence
from typing import Literal

from rdkit import Chem

from cnotebook.core.types import Match, ObjectKind


def is_query(mol: Chem.Mol) -> bool:
    """Whether any atom or bond of *mol* carries a query (a SMARTS-derived molecule)."""
    return any(atom.HasQuery() for atom in mol.GetAtoms()) or any(
        bond.HasQuery() for bond in mol.GetBonds()
    )


def kind(obj: object) -> ObjectKind | None:
    """Classify an RDKit object; ``None`` for anything this engine does not own."""
    if isinstance(obj, Chem.Mol):
        return ObjectKind.QUERY if is_query(obj) else ObjectKind.MOLECULE
    # Imported here because display imports style, which imports depict.
    from cnotebook.engines.rdkit.display import RDKitDisplay

    if isinstance(obj, RDKitDisplay):
        return ObjectKind.DISPLAY
    return None


def is_valid(mol: Chem.Mol) -> bool:
    """A molecule is valid when it has atoms and a copy of it sanitizes (spec C1).

    Query molecules are valid when they have atoms; RDKit cannot sanitize most of them.
    """
    if mol.GetNumAtoms() == 0:
        return False
    if is_query(mol):
        return True
    return sanitized_copy(mol) is not None


def sanitized_copy(mol: Chem.Mol) -> Chem.Mol | None:
    """A sanitized copy of *mol*, or ``None`` when it has no atoms or does not sanitize.

    Sanitization keeps the atom and bond numbering, so indices computed on the copy refer to
    *mol*, which is not modified.
    """
    if mol.GetNumAtoms() == 0:
        return None
    work = Chem.Mol(mol)
    try:
        Chem.SanitizeMol(work)
    except Exception:  # noqa: BLE001 - every sanitization failure means "invalid"
        return None
    return work


def from_smiles(text: str) -> Chem.Mol:
    """Parse SMILES; never returns ``None``.

    Unparsable text gives an empty molecule. Text that parses but does not sanitize
    gives the unsanitized molecule, which :func:`is_valid` reports as invalid, so the
    "Invalid Molecule" placeholder is drawn as on OpenEye.
    """
    mol = Chem.MolFromSmiles(text, sanitize=False)
    if mol is None:
        return Chem.Mol()
    # Keep the unsanitized molecule as the invalid result.
    with contextlib.suppress(Exception):
        Chem.SanitizeMol(mol)
    return mol


def from_smarts(text: str) -> Chem.Mol:
    """Parse SMARTS into a query molecule.

    :raises ValueError: If RDKit cannot parse *text*.
    """
    query = Chem.MolFromSmarts(text)
    if query is None:
        raise ValueError(f"Invalid SMARTS pattern {text!r}")
    return query


def title(mol: Chem.Mol) -> str:
    """The molecule's ``_Name`` property, or an empty string."""
    return mol.GetProp("_Name") if mol.HasProp("_Name") else ""


def sd_data(mol: Chem.Mol) -> dict[str, str]:
    """Every non-private property as a string, without RDKit's number conversion."""
    props = mol.GetPropsAsDict(includePrivate=False, includeComputed=False, autoConvertStrings=False)
    return {str(key): str(value) for key, value in props.items()}


def to_smiles(mol: Chem.Mol) -> str:
    """Canonical SMILES, or SMARTS for a query molecule."""
    return Chem.MolToSmarts(mol) if is_query(mol) else Chem.MolToSmiles(mol)


def heavy_atom_count(mol: Chem.Mol) -> int:
    """Number of atoms other than hydrogen."""
    return sum(1 for atom in mol.GetAtoms() if atom.GetAtomicNum() > 1)


def induced_bonds(mol: Chem.Mol, atoms: Sequence[int]) -> tuple[tuple[int, int], ...]:
    """Bonds of *mol* whose two atoms are both in *atoms*, as ``(begin, end)`` with ``begin < end``, in bond order."""
    wanted = set(atoms)
    pairs = []
    for bond in mol.GetBonds():
        begin, end = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        if begin in wanted and end in wanted:
            pairs.append((min(begin, end), max(begin, end)))
    return tuple(pairs)


def match_from_atoms(mol: Chem.Mol, atoms: Sequence[int]) -> Match:
    """The listed atoms present in *mol*, in molecule order, plus the bonds between them."""
    wanted = set(atoms)
    present = tuple(index for index in range(mol.GetNumAtoms()) if index in wanted)
    return Match(atoms=present, bonds=induced_bonds(mol, present))


def reference_kind(ref: object) -> Literal["query", "molecule"] | None:
    """What an alignment reference is; RDKit has no search objects, only query and plain molecules."""
    if not isinstance(ref, Chem.Mol):
        return None
    return "query" if is_query(ref) else "molecule"
