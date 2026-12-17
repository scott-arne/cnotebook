"""Substructure search, maximum common substructure and 2D alignment on RDKit molecules."""

from __future__ import annotations

import logging
import math
from typing import Any, NoReturn

from rdkit import Chem
from rdkit.Chem import rdDepictor, rdFMCS
from rdkit.Geometry import Point3D

from cnotebook.core.errors import EngineCapabilityError
from cnotebook.core.types import FingerprintSpec, Match
from cnotebook.engines.base import AlignmentReference, MCSOptions, PrepareOptions
from cnotebook.engines.rdkit.molecules import is_query

log = logging.getLogger(__name__)

# OpenEye returns every match; RDKit stops at 1000 unless told otherwise
_ALL_MATCHES = 2**31 - 1
_MCS_FUNCS = ("atoms", "bonds", "atoms_and_cycles", "bonds_and_cycles")


def _match_bonds(mol: Chem.Mol, query: Chem.Mol, atoms: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    pairs = []
    for qbond in query.GetBonds():
        a, b = atoms[qbond.GetBeginAtomIdx()], atoms[qbond.GetEndAtomIdx()]
        if mol.GetBondBetweenAtoms(a, b) is not None:
            pairs.append((min(a, b), max(a, b)))
    return tuple(pairs)


def _as_query(query: Chem.Mol | str) -> Chem.Mol:
    """A query molecule; a SMARTS string is parsed, raising ``ValueError`` when it cannot be."""
    if isinstance(query, str):
        parsed = Chem.MolFromSmarts(query)
        if parsed is None:
            raise ValueError(f"Invalid SMARTS pattern: {query}")
        return parsed
    return query


def substructure_matches(mol: Chem.Mol, query: Chem.Mol | str, *, unique: bool = True,
                         max_matches: int | None = None, prepare: bool = False) -> list[Match]:
    """Every match of *query* in *mol*, as sanitized by RDKit.

    :param mol: Target molecule; it is not modified.
    :param query: Query molecule, usually from :func:`Chem.MolFromSmarts`, or a SMARTS string.
    :param unique: Drop matches that cover the same atoms.
    :param max_matches: Stop after this many matches; ``None`` returns all of them and ``0``
        returns none, as the OpenEye engine does.
    :param prepare: Accepted for the protocol and ignored: OpenEye re-perceives the target for
        the query (``OEPrepareSearch``), while RDKit perceives once, when the molecule is sanitized.
    :returns: Matches in *mol*'s atom numbering.
    :raises ValueError: For an unparsable SMARTS string or a negative *max_matches*.
    """
    if max_matches is not None and max_matches < 0:
        raise ValueError(f"max_matches must be None or a non-negative integer (got {max_matches})")
    # RDKit reads maxMatches=0 as "no limit", so zero is answered here, before the query is
    # parsed, as the OpenEye engine does
    if max_matches == 0:
        return []
    query = _as_query(query)
    limit = _ALL_MATCHES if max_matches is None else max_matches
    hits = mol.GetSubstructMatches(query, uniquify=unique, maxMatches=limit)
    return [Match(tuple(hit), _match_bonds(mol, query, tuple(hit))) for hit in hits]


def has_substructure(mol: Chem.Mol, query: Chem.Mol | str) -> bool:
    """Whether *query* matches *mol* (MolGrid search); *mol* is not modified."""
    return bool(mol.HasSubstructMatch(_as_query(query)))


def is_valid_query(query: Any) -> bool:
    """Whether *query* is an RDKit molecule with at least one atom."""
    return isinstance(query, Chem.Mol) and query.GetNumAtoms() > 0


def mcs_parameters(options: MCSOptions) -> rdFMCS.MCSParameters:
    """RDKit MCS parameters for the 4.x ``func`` values (spec D2).

    :param options: MCS options.
    :returns: Parameters for :func:`rdFMCS.FindMCS`.
    :raises ValueError: For an unknown ``func``.
    """
    if options.func not in _MCS_FUNCS:
        raise ValueError(f"Unknown MCS evaluation function name: {options.func}")
    params = rdFMCS.MCSParameters()
    # rdkit-stubs types these property setters as (*args, **kwargs), so mypy rejects a plain assignment.
    # RDKit's timeout is whole seconds, so a sub-second request rounds up to one second
    params.Timeout = max(1, math.ceil(options.timeout))  # type: ignore[assignment]
    params.MaximizeBonds = options.func in ("bonds", "bonds_and_cycles")  # type: ignore[assignment]
    if options.func.endswith("_and_cycles"):
        for compare in (params.AtomCompareParameters, params.BondCompareParameters):
            compare.CompleteRingsOnly = True
            compare.RingMatchesRingOnly = True
    return params


def mcs_query(ref: Chem.Mol, mol: Chem.Mol, options: MCSOptions) -> Chem.Mol | None:
    """The MCS of *ref* and *mol* as a query molecule, or ``None`` below ``min_atoms``.

    A search that reaches the timeout returns RDKit's best MCS so far, which is used when it
    has at least ``min_atoms`` atoms.
    """
    result = rdFMCS.FindMCS([ref, mol], mcs_parameters(options))
    if result.canceled:
        log.debug("RDKit MCS search stopped at the time limit with %d atoms", result.numAtoms)
    if result.numAtoms == 0 or result.numAtoms < options.min_atoms:
        return None
    return result.queryMol


def mcs(ref: Chem.Mol, mol: Chem.Mol, options: MCSOptions) -> Match | None:
    """The MCS of *ref* and *mol*, in *mol*'s atom numbering."""
    query = mcs_query(ref, mol, options)
    if query is None:
        return None
    hit = mol.GetSubstructMatch(query)
    if not hit:
        return None
    return Match(tuple(hit), _match_bonds(mol, query, tuple(hit)))


def _template(ref: Chem.Mol) -> Chem.Mol:
    """A copy of *ref* with 2D coordinates, keeping the ones it already has."""
    from cnotebook.engines.rdkit.depict import prepare_2d

    if ref.GetNumConformers() and not ref.GetConformer().Is3D():
        return Chem.Mol(ref)
    if is_query(ref):
        # Query molecules from SMARTS have no layout of their own; RDKit lays them out directly
        template = Chem.Mol(ref)
        rdDepictor.Compute2DCoords(template)
        return template
    return prepare_2d(ref, PrepareOptions(clear_coords=True))


def substructure_reference(ref: Chem.Mol | str) -> AlignmentReference:
    """A substructure reference for repeated alignment; *ref* is not modified.

    The native object is a copy of the pattern with 2D coordinates, which
    :func:`align_to_substructure` uses as its layout template. A plain molecule is also the
    reference molecule; a SMARTS string or query molecule has none.
    """
    pattern = _as_query(ref)
    template = _template(pattern)
    refmol = None if isinstance(ref, str) or is_query(ref) else template
    usable = template.GetNumConformers() > 0 and not template.GetConformer().Is3D()
    return AlignmentReference(template, refmol, usable=usable)


def mcs_reference(ref: Chem.Mol, options: MCSOptions) -> AlignmentReference:
    """An MCS reference for repeated alignment: a 2D copy of *ref*, used as molecule and template.

    *options* are applied per search by :func:`mcs` and :func:`align_to_mcs`; RDKit has no
    search object to configure ahead of time.
    """
    template = _template(ref)
    return AlignmentReference(template, template)


def _scale_coords(mol: Chem.Mol, factor: float) -> None:
    conf = mol.GetConformer()
    for index, (x, y, z) in enumerate(conf.GetPositions()):
        conf.SetAtomPosition(index, Point3D(x * factor, y * factor, z * factor))


def _depict_matching(mol: Chem.Mol, template: Chem.Mol, query: Chem.Mol | None = None) -> None:
    """``GenerateDepictionMatching2DStructure`` at the template's bond length.

    rdDepictor builds the atoms outside the match with 1.5-unit bonds whatever the template
    uses, while ``prepare_2d`` gives 1-unit bonds, so the template is scaled to 1.5 for the
    call and the result scaled back: the matched atoms still get the template's coordinates
    and every bond has the template's length.

    :raises ValueError: When RDKit cannot apply the template.
    """
    from cnotebook.engines.rdkit.depict import RDKIT_BOND_LENGTH, median_bond_length

    factor = RDKIT_BOND_LENGTH / median_bond_length(template)
    scaled = Chem.Mol(template)
    _scale_coords(scaled, factor)
    if query is None:
        rdDepictor.GenerateDepictionMatching2DStructure(mol, scaled)
    else:
        rdDepictor.GenerateDepictionMatching2DStructure(mol, scaled, refPatt=query)
    _scale_coords(mol, 1 / factor)


def align_to_substructure(mol: Chem.Mol, query: Chem.Mol) -> bool:
    """Lay out *mol* so its match of *query* takes the query's 2D coordinates.

    :param mol: A copy owned by the caller; its coordinates are replaced.
    :returns: Whether *mol* matched and was aligned.
    """
    query = _as_query(query)
    if not mol.HasSubstructMatch(query):
        return False
    try:
        _depict_matching(mol, _template(query))
    except ValueError:
        log.debug("RDKit substructure alignment failed", exc_info=True)
        return False
    return True


def align_to_mcs(mol: Chem.Mol, ref: Chem.Mol, options: MCSOptions) -> bool:
    """Lay out *mol* so its MCS with *ref* takes *ref*'s 2D coordinates.

    :param mol: A copy owned by the caller; its coordinates are replaced.
    :returns: Whether an MCS of at least ``min_atoms`` was found and applied.
    """
    template = _template(ref)
    query = mcs_query(template, mol, options)
    if query is None:
        return False
    try:
        _depict_matching(mol, template, query)
    except ValueError:
        log.debug("RDKit MCS alignment failed", exc_info=True)
        return False
    return True


def align_to_fingerprint(mol: Chem.Mol, ref: Chem.Mol, spec: FingerprintSpec, threshold: float, *,
                         ref_fp: Any = None, fp: Any = None) -> NoReturn:
    """RDKit has no fingerprint-overlap alignment.

    :raises EngineCapabilityError: Always.
    """
    raise EngineCapabilityError(
        "fingerprint aligner", "rdkit", hint="use method='mcss' or method='substructure'"
    )
