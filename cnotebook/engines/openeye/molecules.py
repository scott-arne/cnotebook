"""Object classification and molecule helpers for the OpenEye engine."""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import AbstractContextManager
from typing import Any, Literal

from openeye import oechem, oedepict

from cnotebook.core.types import Match, ObjectKind
from cnotebook.engines.openeye.quiet import quiet_toolkit


class MoleculeMixin:
    """Engine methods that look at or create molecules; none modifies its argument."""

    def kind(self, obj: Any) -> ObjectKind | None:
        """What *obj* is to this engine, or ``None`` for objects it does not display."""
        if isinstance(obj, oechem.OEDesignUnit):
            return ObjectKind.DESIGN_UNIT
        if isinstance(obj, oedepict.OE2DMolDisplay):
            return ObjectKind.DISPLAY
        if isinstance(obj, oedepict.OEImageBase):
            return ObjectKind.IMAGE
        # Search objects are queries too: highlighters and column operations accept them as patterns
        if isinstance(obj, (oechem.OEQMolBase, oechem.OESubSearch, oechem.OEMCSSearch)):
            return ObjectKind.QUERY
        if isinstance(obj, oechem.OEMolBase):
            return ObjectKind.MOLECULE
        return None

    def reference_kind(self, ref: Any) -> Literal["substructure", "mcs", "query", "molecule"] | None:
        """What an alignment reference is."""
        if isinstance(ref, oechem.OESubSearch):
            return "substructure"
        if isinstance(ref, oechem.OEMCSSearch):
            return "mcs"
        if isinstance(ref, oechem.OEQMolBase):
            return "query"
        if isinstance(ref, oechem.OEMolBase):
            return "molecule"
        return None

    def copy(self, mol: Any) -> Any:
        """A copy through the molecule's own model, so conformer ensembles and queries survive."""
        return mol.CreateCopy()

    def is_valid(self, mol: Any) -> bool:
        return bool(mol.IsValid())

    def num_atoms(self, mol: Any) -> int:
        return int(mol.NumAtoms())

    def heavy_atom_count(self, mol: Any) -> int:
        return int(oechem.OECount(mol, oechem.OEIsHeavy()))

    def title(self, mol: Any) -> str:
        return str(mol.GetTitle())

    def sd_data(self, mol: Any) -> dict[str, str]:
        """SD tags and values; a repeated tag keeps its first value, as ``OEGetSDData`` does."""
        data: dict[str, str] = {}
        for pair in oechem.OEGetSDDataPairs(mol):
            data.setdefault(pair.GetTag(), pair.GetValue())
        return data

    def to_smiles(self, mol: Any) -> str:
        return str(oechem.OEMolToSmiles(mol))

    def from_smiles(self, text: str) -> Any:
        """Parse SMILES; an unparsable string gives an empty (invalid) molecule, never ``None``."""
        mol = oechem.OEGraphMol()
        with self.quiet():
            if not oechem.OESmilesToMol(mol, text):
                mol.Clear()
        return mol

    def from_smarts(self, text: str) -> Any:
        """Parse SMARTS into a query molecule.

        :raises ValueError: When the pattern does not parse.
        """
        query = oechem.OEQMol()
        with self.quiet():
            ok = oechem.OEParseSmarts(query, text)
        if not ok:
            raise ValueError(f"Invalid SMARTS pattern: {text}")
        return query

    def induced_bonds(self, mol: Any, atoms: Sequence[int]) -> tuple[tuple[int, int], ...]:
        """Bonds of *mol* whose two atoms are both in *atoms*, in the molecule's bond order."""
        wanted = set(atoms)
        return tuple(
            (min(b.GetBgnIdx(), b.GetEndIdx()), max(b.GetBgnIdx(), b.GetEndIdx()))
            for b in mol.GetBonds()
            if b.GetBgnIdx() in wanted and b.GetEndIdx() in wanted
        )

    def match_from_atoms(self, mol: Any, atoms: Sequence[int]) -> Match:
        """See :meth:`Engine.match_from_atoms`; mirrors 4.x ``_atom_bond_set``."""
        wanted = set(atoms)
        present = tuple(atom.GetIdx() for atom in mol.GetAtoms() if atom.GetIdx() in wanted)
        return Match(atoms=present, bonds=self.induced_bonds(mol, present))

    def quiet(self) -> AbstractContextManager[None]:
        """Silence OpenEye's own warnings for a block that reports its problems itself.

        See :func:`~cnotebook.engines.openeye.quiet.quiet_toolkit`: blocks in different
        threads run one at a time.
        """
        return quiet_toolkit()
