"""Fingerprints for the OpenEye engine, with the 4.x ``fingerprint_maker`` semantics."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from openeye import oegraphsim

from cnotebook.core.types import FingerprintSpec
from cnotebook.engines.base import FingerprintOverlap

# Dynamic creation of a typemap for OpenEye atom type fingerprints
atom_fp_typemap = {
    x.replace("OEFPAtomType_", "").lower(): getattr(oegraphsim, x)
    for x in list(filter(lambda x: x.startswith("OEFPAtomType_"), dir(oegraphsim)))
}

# Dynamic creation of a typemap for OpenEye bond type fingerprints
bond_fp_typemap = {
    x.replace("OEFPBondType_", "").lower(): getattr(oegraphsim, x)
    for x in list(filter(lambda x: x.startswith("OEFPBondType_"), dir(oegraphsim)))
}


def get_atom_mask(atom_type: str) -> int:
    """
    Get the OEFingerprint atom type masks from "|" delimited strings

    The atom_type string is composed of "|" delimted members from the OEFPAtomType_ namespace. These are
    case-insensitive and only optionally need to be prefixed by "OEFPAtomType_".

    :param atom_type: Delimited string of OEFPAtomTypes
    :return: Bitmask for OpenEye fingerprint atom types
    :rtype: int
    """
    atom_mask = oegraphsim.OEFPAtomType_None
    for m in atom_type.split("|"):
        mask = atom_fp_typemap.get(m.strip().lower().replace("oefpatomtype_", ""), None)
        if mask is None:
            raise KeyError(f'{m} is not a known OEAtomFPType')
        atom_mask |= mask
    # Check validity
    if atom_mask == oegraphsim.OEFPAtomType_None:
        raise ValueError("No atom fingerprint types configured")
    return atom_mask


def get_bond_mask(bond_type: str) -> int:
    """
    Get the OEFingerprint bond type masks from "|" delimited strings

    The bond_type string is composed of "|" delimted members from the OEFPBondType_ namespace. These are
    case-insensitive and only optionally need to be prefixed by "OEFPBondType_".

    :param bond_type: Delimited string of OEFPBondTypes
    :return: Bitmask for OpenEye fingerprint bond types
    :rtype: int
    """
    # Bond mask
    bond_mask = oegraphsim.OEFPBondType_None
    for m in bond_type.split("|"):
        mask = bond_fp_typemap.get(m.strip().lower().replace("oefpbondtype_", ""), None)
        if mask is None:
            raise KeyError(f'{m} is not a known OEBondFPType')
        bond_mask |= mask
    # Check validity
    if bond_mask == oegraphsim.OEFPBondType_None:
        raise ValueError("No bond fingerprint types configured")
    return bond_mask


def _mask(value: str | int | None, default: int, parse: Callable[[str], int]) -> int:
    if value is None:
        return default
    return parse(value) if isinstance(value, str) else int(value)


def _bond_key(bond: Any) -> tuple[int, int]:
    begin, end = bond.GetBgnIdx(), bond.GetEndIdx()
    return (min(begin, end), max(begin, end))


class FingerprintMixin:
    """Engine methods for fingerprints, Tanimoto similarity and per-bond overlap."""

    name: str

    def fingerprint(self, mol: Any, spec: FingerprintSpec) -> Any:
        """The ``OEFingerPrint`` for *mol*, or ``None`` when OpenEye makes no valid one.

        :raises KeyError: For an unknown fingerprint type or mask name.
        """
        spec = spec.resolved(self.name)
        atom_mask = _mask(spec.atom_type, oegraphsim.OEFPAtomType_DefaultTreeAtom, get_atom_mask)
        bond_mask = _mask(spec.bond_type, oegraphsim.OEFPBondType_DefaultTreeBond, get_bond_mask)
        fp = oegraphsim.OEFingerPrint()
        if spec.type == "path":
            oegraphsim.OEMakePathFP(fp, mol, spec.num_bits, spec.min_distance, spec.max_distance, atom_mask, bond_mask)
        elif spec.type == "circular":
            oegraphsim.OEMakeCircularFP(fp, mol, spec.num_bits, spec.min_distance, spec.max_distance, atom_mask,
                                        bond_mask)
        elif spec.type == "tree":
            oegraphsim.OEMakeTreeFP(fp, mol, spec.num_bits, spec.min_distance, spec.max_distance, atom_mask, bond_mask)
        elif spec.type == "maccs":
            oegraphsim.OEMakeMACCS166FP(fp, mol)
        elif spec.type == "lingo":
            oegraphsim.OEMakeLingoFP(fp, mol)
        else:
            raise KeyError(f'Unknown fingerprint type {spec.type} (valid: path / tree / circular / maccs / lingo)')
        return fp if fp.IsValid() else None

    def tanimoto(self, fp_a: Any, fp_b: Any) -> float:
        return float(oegraphsim.OETanimoto(fp_a, fp_b))

    def fingerprint_overlap_detail(self, ref: Any, mol: Any, spec: FingerprintSpec) -> FingerprintOverlap | None:
        """Per-bond overlap counts in *ref* and *mol*, as 4.x ``fingerprint_similarity`` counts them.

        :returns: ``None`` for ``lingo`` (no per-bond attribution) or an invalid reference
            fingerprint.
        """
        spec = spec.resolved(self.name)
        if spec.type == "lingo":
            return None
        ref_fp = self.fingerprint(ref, spec)
        if ref_fp is None:
            return None
        ref_bonds: dict[tuple[int, int], int] = {}
        mol_bonds: dict[tuple[int, int], int] = {}
        count = 0
        for match in oegraphsim.OEGetFPOverlap(ref, mol, ref_fp.GetFPTypeBase()):
            count += 1
            for bond in match.GetPatternBonds():
                key = _bond_key(bond)
                ref_bonds[key] = ref_bonds.get(key, 0) + 1
            for bond in match.GetTargetBonds():
                key = _bond_key(bond)
                mol_bonds[key] = mol_bonds.get(key, 0) + 1
        return FingerprintOverlap(ref_bonds, mol_bonds, count)

    def fingerprint_overlap(self, ref: Any, mol: Any, spec: FingerprintSpec) -> dict[tuple[int, int], int] | None:
        """Per-bond overlap counts in *mol*, or ``None`` when the type has no bond attribution."""
        detail = self.fingerprint_overlap_detail(ref, mol, spec)
        return None if detail is None else dict(detail.mol_bonds)
