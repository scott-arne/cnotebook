"""RDKit fingerprints for cnotebook's ``FingerprintSpec`` (spec D3)."""

from __future__ import annotations

from collections import Counter
from typing import Any

from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors

from cnotebook.core.errors import EngineCapabilityError
from cnotebook.core.types import FingerprintSpec
from cnotebook.engines.base import FingerprintOverlap
from cnotebook.engines.rdkit.molecules import sanitized_copy

_RDKIT_TYPES = ("path", "circular", "maccs")
_OPENEYE_ONLY_TYPES = ("tree", "lingo")
# Generator arguments the spec's own fields set. Letting options override them would make
# the spec describe a different fingerprint from the one computed, so they are rejected.
_MAPPED_OPTIONS = {
    "path": {"fpSize": "num_bits", "minPath": "min_distance", "maxPath": "max_distance"},
    "circular": {"fpSize": "num_bits", "radius": "max_distance"},
}


def _check(spec: FingerprintSpec) -> str:
    """Validate *spec* for RDKit and return its lower-case type name.

    :raises EngineCapabilityError: For OpenEye-only types and type masks.
    :raises KeyError: For an unknown type name.
    :raises ValueError: When ``options`` sets a generator argument that a spec field maps.
    """
    kind = (spec.type or "").lower()
    if kind in _OPENEYE_ONLY_TYPES:
        raise EngineCapabilityError(f"{kind} fingerprint", "rdkit", hint="use 'path', 'circular' or 'maccs'")
    if kind not in _RDKIT_TYPES:
        raise KeyError(f"Unknown fingerprint type {spec.type} (valid: path / tree / circular / maccs / lingo)")
    for role, value, prefix in (("atom", spec.atom_type, "oefpatomtype_"), ("bond", spec.bond_type, "oefpbondtype_")):
        if value is None:
            continue
        name = value.strip().lower().removeprefix(prefix) if isinstance(value, str) else None
        if name not in ("default", f"default{kind}{role}"):
            raise EngineCapabilityError(
                f"fingerprint {role} type {value!r}", "rdkit",
                hint="pass RDKit generator arguments in FingerprintSpec.options",
            )
    if kind == "circular" and spec.min_distance > 0:
        raise EngineCapabilityError(
            "circular fingerprint min_distance above 0", "rdkit",
            hint="RDKit Morgan fingerprints always include radius 0",
        )
    for key, field_name in _MAPPED_OPTIONS.get(kind, {}).items():
        if key in spec.options:
            raise ValueError(
                f"FingerprintSpec.options cannot set {key!r}; use FingerprintSpec.{field_name} instead"
            )
    return kind


def _generator(spec: FingerprintSpec, kind: str) -> rdFingerprintGenerator.FingerprintGenerator64:
    options = dict(spec.options)
    if kind == "path":
        # OpenEye counts single atoms as paths of length 0; RDKit paths start at one bond
        min_path = max(1, spec.min_distance)
        return rdFingerprintGenerator.GetRDKitFPGenerator(
            minPath=min_path, maxPath=max(min_path, spec.max_distance), fpSize=spec.num_bits, **options
        )
    return rdFingerprintGenerator.GetMorganGenerator(radius=spec.max_distance, fpSize=spec.num_bits, **options)


def make_fingerprint(mol: Chem.Mol, spec: FingerprintSpec) -> DataStructs.ExplicitBitVect | None:
    """The fingerprint of *mol* described by *spec*.

    :param mol: Molecule; it is not modified. The fingerprint is taken from a sanitized copy,
        so a valid molecule that was never sanitized gives its sanitized form's fingerprint.
    :param spec: Fingerprint description; ``type=None`` means ``path``.
    :returns: A bit vector, or ``None`` for a molecule with no atoms or one that does not
        sanitize. A query molecule that cannot be sanitized (for example a SMARTS
        query with an impossible valence, such as ``[CH5]``) has no fingerprint and returns ``None``; it is not fingerprinted from its
        unsanitized form because those bits would not compare with the fingerprints of
        real molecules.
    :raises EngineCapabilityError: For ``tree``, ``lingo``, type masks and circular ``min_distance``.
    :raises ValueError: When ``spec.options`` sets ``fpSize``, ``radius``, ``minPath`` or
        ``maxPath``, which ``num_bits``, ``min_distance`` and ``max_distance`` map.
    """
    spec = spec.resolved("rdkit")
    kind = _check(spec)
    work = sanitized_copy(mol)
    if work is None:
        return None
    if kind == "maccs":
        return rdMolDescriptors.GetMACCSKeysFingerprint(work)
    return _generator(spec, kind).GetFingerprint(work)


def tanimoto(fp_a: DataStructs.ExplicitBitVect, fp_b: DataStructs.ExplicitBitVect) -> float:
    """Tanimoto similarity of two RDKit bit vectors."""
    return float(DataStructs.TanimotoSimilarity(fp_a, fp_b))


def _pair(mol: Chem.Mol, bond_idx: int) -> tuple[int, int]:
    bond = mol.GetBondWithIdx(bond_idx)
    a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
    return (a, b) if a < b else (b, a)


def _fingerprint_with_output(generator: rdFingerprintGenerator.FingerprintGenerator64, kind: str,
                             mol: Chem.Mol) -> tuple[DataStructs.ExplicitBitVect, Any]:
    """*mol*'s fingerprint and the bit-to-bond tracing the generator filled in during the same call."""
    output = rdFingerprintGenerator.AdditionalOutput()
    if kind == "path":
        output.AllocateBitPaths()
    else:
        output.AllocateBitInfoMap()
    return generator.GetFingerprint(mol, additionalOutput=output), output


def _bond_counts(kind: str, mol: Chem.Mol, output: Any, shared: set[int]) -> dict[tuple[int, int], int]:
    """Per-bond counts of *mol*'s features in the *shared* bits; *mol* must be sanitized."""
    counts: Counter[tuple[int, int]] = Counter()
    if kind == "path":
        for bit, paths in output.GetBitPaths().items():
            if bit in shared:
                for path in paths:
                    for bond_idx in path:
                        counts[_pair(mol, bond_idx)] += 1
    else:
        for bit, environments in output.GetBitInfoMap().items():
            if bit in shared:
                for center, radius in environments:
                    if radius == 0:
                        continue
                    for bond_idx in Chem.FindAtomEnvironmentOfRadiusN(mol, radius, center):
                        counts[_pair(mol, bond_idx)] += 1
    return dict(counts)


def _sanitized_pair(ref: Chem.Mol, mol: Chem.Mol) -> tuple[Chem.Mol, Chem.Mol] | None:
    """Sanitized copies of *ref* and *mol*, or ``None`` when either is invalid."""
    ref_work, mol_work = sanitized_copy(ref), sanitized_copy(mol)
    if ref_work is None or mol_work is None:
        return None
    return ref_work, mol_work


def fingerprint_overlap(ref: Chem.Mol, mol: Chem.Mol, spec: FingerprintSpec) -> dict[tuple[int, int], int] | None:
    """How many shared fingerprint features each bond of *mol* takes part in.

    ``path`` uses the generator's bit paths; ``circular`` counts every bond inside each shared
    atom environment. ``maccs`` keys cannot be traced to bonds. Both molecules are scored on
    sanitized copies, which keep the atom numbering, so the keys refer to *mol*.

    :param ref: Reference molecule; it is not modified.
    :param mol: Molecule whose bonds are scored; it is not modified.
    :param spec: Fingerprint description.
    :returns: ``{(begin_atom, end_atom): count}`` with ``begin_atom < end_atom`` for bonds with a
        count above zero, or ``None`` for ``maccs`` or when either molecule is invalid.
    """
    spec = spec.resolved("rdkit")
    kind = _check(spec)
    if kind == "maccs":
        return None
    pair = _sanitized_pair(ref, mol)
    if pair is None:
        return None
    ref_work, mol_work = pair
    generator = _generator(spec, kind)
    ref_fp, _ = _fingerprint_with_output(generator, kind, ref_work)
    mol_fp, mol_output = _fingerprint_with_output(generator, kind, mol_work)
    shared = set(ref_fp.GetOnBits()) & set(mol_fp.GetOnBits())
    return _bond_counts(kind, mol_work, mol_output, shared)


def fingerprint_overlap_detail(ref: Chem.Mol, mol: Chem.Mol, spec: FingerprintSpec) -> FingerprintOverlap | None:
    """Per-bond overlap counts on both molecules, and the number of shared on-bits.

    :returns: ``None`` when the type cannot be traced to bonds (``maccs``) or either molecule
        is invalid.
    """
    spec = spec.resolved("rdkit")
    kind = _check(spec)
    if kind == "maccs":
        return None
    pair = _sanitized_pair(ref, mol)
    if pair is None:
        return None
    ref_work, mol_work = pair
    generator = _generator(spec, kind)
    ref_fp, ref_output = _fingerprint_with_output(generator, kind, ref_work)
    mol_fp, mol_output = _fingerprint_with_output(generator, kind, mol_work)
    shared = set(ref_fp.GetOnBits()) & set(mol_fp.GetOnBits())
    return FingerprintOverlap(
        ref_bonds=_bond_counts(kind, ref_work, ref_output, shared),
        mol_bonds=_bond_counts(kind, mol_work, mol_output, shared),
        count=len(shared),
    )
