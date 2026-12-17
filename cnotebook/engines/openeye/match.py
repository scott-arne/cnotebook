"""Substructure search, MCS and 2D alignment for the OpenEye engine."""

from __future__ import annotations

from contextlib import AbstractContextManager
from typing import TYPE_CHECKING, Any

from openeye import oechem, oedepict, oegraphsim

from cnotebook.core.types import FingerprintSpec, Match
from cnotebook.engines.base import AlignmentReference, MCSOptions
from cnotebook.engines.openeye.convert import match_from_oe

_DEFAULT_MCS = MCSOptions()

# Looked up on oechem at call time (not stored as functions) so a patched oechem is honoured.
_MCS_FUNC_NAMES = {
    "atoms": "OEMCSMaxAtoms",
    "bonds": "OEMCSMaxBonds",
    "atoms_and_cycles": "OEMCSMaxAtomsCompleteCycles",
    "bonds_and_cycles": "OEMCSMaxBondsCompleteCycles",
}


class MatchMixin:
    """Engine methods for substructure search, MCS and depiction alignment."""

    name: str

    if TYPE_CHECKING:
        def quiet(self) -> AbstractContextManager[None]: ...
        def fingerprint(self, mol: Any, spec: FingerprintSpec) -> Any: ...
        def tanimoto(self, fp_a: Any, fp_b: Any) -> float: ...

    def _subsearch(self, query: Any) -> Any:
        """A search object for *query*; an existing search (or duck-typed one) is used as is."""
        if isinstance(query, str):
            with self.quiet():
                search = oechem.OESubSearch(query)
            if not search.IsValid():
                raise ValueError(f"Invalid SMARTS pattern: {query}")
            return search
        if isinstance(query, oechem.OEQMolBase):
            return oechem.OESubSearch(query)
        if isinstance(query, oechem.OEMolBase):
            return oechem.OESubSearch(query, oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        return query

    def compile_query(self, query: Any) -> Any:
        """A search object for *query*, built once so :meth:`has_substructure` reuses it per molecule."""
        return self._subsearch(query)

    def substructure_matches(self, mol: Any, query: Any, *, unique: bool = True,
                             max_matches: int | None = None, prepare: bool = False) -> list[Match]:
        """Matches of *query* in *mol*, in OpenEye's order, each with the match's own bonds.

        :param max_matches: Stop after this many matches; ``None`` returns all of them and ``0``
            returns none.
        :param prepare: Run ``OEPrepareSearch`` first, on a copy with the same atom numbering.
        :raises ValueError: For an unparsable SMARTS string or a negative *max_matches*.
        """
        if max_matches is not None and max_matches < 0:
            raise ValueError(f"max_matches must be None or a non-negative integer (got {max_matches})")
        if max_matches == 0 or isinstance(mol, oechem.OEQMolBase):
            return []
        search = self._subsearch(query)
        target = mol
        if prepare:
            target = mol.CreateCopy()
            oechem.OEPrepareSearch(target, search)
        matches: list[Match] = []
        for match in search.Match(target, unique):
            matches.append(match_from_oe(match))
            if max_matches is not None and len(matches) >= max_matches:
                break
        return matches

    def has_substructure(self, mol: oechem.OEMolBase, query: Any) -> bool:
        """See :meth:`Engine.has_substructure`.

        ``OEPrepareSearch`` rewrites perception on the molecule it is handed, so it runs on a
        copy of the same kind (query and multi-conformer molecules survive the round trip).
        """
        search = query if isinstance(query, oechem.OESubSearch) else oechem.OESubSearch(query)
        if isinstance(mol, oechem.OEQMolBase):
            probe: oechem.OEMolBase = oechem.OEQMol(mol)
        elif isinstance(mol, oechem.OEMCMolBase):
            probe = oechem.OEMol(mol)
        else:
            probe = oechem.OEGraphMol(mol)
        oechem.OEPrepareSearch(probe, search)
        return bool(search.SingleMatch(probe))

    def is_valid_query(self, query: Any) -> bool:
        """Whether *query* is a usable substructure query.

        Stricter than :meth:`substructure_matches`, which also accepts any object with a
        ``Match`` method.
        """
        if isinstance(query, str):
            with self.quiet():
                return bool(oechem.OESubSearch(query).IsValid())
        if isinstance(query, (oechem.OESubSearch, oechem.OEMCSSearch, oechem.OEMolBase)):
            return bool(query.IsValid())
        return False

    def _mcs_search(self, refmol: Any, options: MCSOptions) -> Any:
        """The 4.x approximate ``OEMCSSearch`` setup, in its call order."""
        search = oechem.OEMCSSearch(oechem.OEMCSType_Approximate)
        search.Init(refmol, oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        search.SetMCSFunc(getattr(oechem, _MCS_FUNC_NAMES[options.func])())
        search.SetMinAtoms(options.min_atoms)
        return search

    def mcs(self, ref: Any, mol: Any, options: MCSOptions = _DEFAULT_MCS) -> Match | None:
        """The first maximum common substructure match of *ref* in *mol*.

        :param ref: Molecule, or a prepared search object (whose own settings win over *options*).
        :param options: ``func`` and ``min_atoms`` for a molecule reference; ``timeout`` is
            ignored by OpenEye.
        """
        search = self._mcs_search(oechem.OEGraphMol(ref), options) if isinstance(ref, oechem.OEMolBase) else ref
        # SingleMatch is a Fatal stub in OpenEye 2026.1; the Match iterator is the only safe call
        match = next(iter(search.Match(mol, True)), None)
        return None if match is None else match_from_oe(match)

    def substructure_reference(self, ref: Any) -> AlignmentReference:
        """A substructure search with a 2D pattern for repeated alignment; *ref* is not modified."""
        refmol = None
        if isinstance(ref, (oechem.OESubSearch, oechem.OEQMolBase, str)):
            search = oechem.OESubSearch(ref)
            oedepict.OEPrepareDepiction(search.GetPattern())
        else:
            refmol = oechem.OEGraphMol(ref)
            # Ensure the reference molecule has proper 2D depiction coordinates
            oedepict.OEPrepareDepiction(refmol, False)
            search = oechem.OESubSearch(refmol, oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)
        return AlignmentReference(search, refmol, usable=search.GetPattern().GetDimension() == 2)

    def mcs_reference(self, ref: Any, options: MCSOptions = _DEFAULT_MCS) -> AlignmentReference:
        """An MCS search for repeated alignment; a prebuilt search is copied, never changed."""
        if isinstance(ref, oechem.OEMCSSearch):
            search = oechem.OEMCSSearch(ref)
            search.SetMinAtoms(options.min_atoms)
            return AlignmentReference(search, None)
        refmol = oechem.OEGraphMol(ref)
        # Ensure the reference molecule has proper 2D depiction coordinates
        oedepict.OEPrepareDepiction(refmol, False)
        return AlignmentReference(self._mcs_search(refmol, options), refmol)

    def align_to_substructure(self, mol: Any, query: Any) -> bool:
        """Lay *mol* out to match *query*'s 2D pattern; changes *mol*'s coordinates."""
        search = query if isinstance(query, oechem.OESubSearch) else self.substructure_reference(query).native
        oechem.OEPrepareSearch(mol, search)
        return bool(oedepict.OEPrepareAlignedDepiction(mol, search).IsValid())

    def align_to_mcs(self, mol: Any, ref: Any, options: MCSOptions = _DEFAULT_MCS) -> bool:
        """Lay *mol* out along its MCS with *ref*; changes *mol*'s coordinates."""
        search = self.mcs_reference(ref, options).native if isinstance(ref, oechem.OEMolBase) else ref
        return bool(oedepict.OEPrepareAlignedDepiction(mol, search).IsValid())

    def align_to_fingerprint(self, mol: Any, ref: Any, spec: FingerprintSpec, threshold: float, *,
                             ref_fp: Any = None, fp: Any = None) -> bool:
        """Lay *mol* out along its fingerprint overlap with *ref* when they are similar enough.

        :param ref: Prepared reference; its coordinates drive the layout.
        :param ref_fp: Fingerprint of *ref*, used as given; computed when ``None``.
        :param fp: Fingerprint of *mol*, likewise.
        :returns: ``False`` without touching *mol* when either fingerprint is invalid or the
            Tanimoto similarity is below *threshold*.
        """
        ref_fp = ref_fp if ref_fp is not None else self.fingerprint(ref, spec)
        fp = fp if fp is not None else self.fingerprint(mol, spec)
        if ref_fp is None or fp is None or self.tanimoto(fp, ref_fp) < threshold:
            return False
        overlaps = oegraphsim.OEGetFPOverlap(ref, mol, ref_fp.GetFPTypeBase())
        return bool(oedepict.OEPrepareMultiAlignedDepiction(mol, ref, overlaps))
