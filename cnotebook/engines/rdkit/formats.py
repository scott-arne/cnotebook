"""Reading and writing molecule text formats with RDKit (spec D6, D7)."""

from __future__ import annotations

import io
from collections.abc import Iterable, Iterator

from rdkit import Chem, rdBase

from cnotebook.core.errors import EngineCapabilityError, MoleculeReadError

_TEXT_FORMATS = ("smiles", "inchi", "sdf", "mol", "mol2", "pdb")
_OPENEYE_ONLY_FORMATS = ("oeb", "oedb", "oedu")
_MOL2_RECORD = "@<TRIPOS>MOLECULE"
_AMINO_ACIDS = frozenset((
    "ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE",
    "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL",
))


def _smiles_record(line: str, number: int) -> Chem.Mol:
    # Any whitespace separates the title, as SMILES files use spaces or tabs
    smiles, *rest = line.split(maxsplit=1)
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        # Task 9's Engine.read contract: the 1-based line in a MoleculeReadError
        raise MoleculeReadError(f"Could not parse SMILES on line {number}.")
    if rest and rest[0].strip():
        mol.SetProp("_Name", rest[0].strip())
    return mol


def _parsed(mols: Iterable[Chem.Mol | None], fmt: str, *, skip_invalid: bool) -> Iterator[Chem.Mol]:
    """The molecules RDKit parsed, skipping or reporting the records it could not."""
    for number, mol in enumerate(mols, start=1):
        if mol is not None:
            yield mol
        elif not skip_invalid:
            raise MoleculeReadError(f"Could not parse {fmt.upper()} record {number}.")


def _records(text: str, fmt: str, *, skip_invalid: bool) -> Iterator[Chem.Mol]:
    if fmt == "smiles":
        for number, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                yield _smiles_record(line, number)
    elif fmt == "inchi":
        mol = Chem.MolFromInchi(text.strip()) if text.strip() else None
        if mol is None:
            raise MoleculeReadError("Could not parse InChI.")
        yield mol
    elif fmt == "sdf":
        supplier = Chem.ForwardSDMolSupplier(io.BytesIO(text.encode("utf-8")))
        yield from _parsed(supplier, fmt, skip_invalid=skip_invalid)
    elif fmt == "mol":
        mol = Chem.MolFromMolBlock(text)
        if mol is not None:
            yield mol
    elif fmt == "mol2":
        blocks = (Chem.MolFromMol2Block(_MOL2_RECORD + chunk) for chunk in text.split(_MOL2_RECORD)[1:])
        yield from _parsed(blocks, fmt, skip_invalid=skip_invalid)
    else:
        mol = Chem.MolFromPDBBlock(text)
        if mol is not None:
            yield mol


def read(data: str | bytes, fmt: str, *, skip_invalid: bool = True) -> Iterator[Chem.Mol]:
    """Molecules parsed from *data* in format *fmt*.

    The format is checked when this function is called, before anything is read, so an
    OpenEye-only format fails at once rather than on the first iteration.

    :param data: Text, or UTF-8 bytes.
    :param fmt: One of ``smiles``, ``inchi``, ``sdf``, ``mol``, ``mol2``, ``pdb``.
    :param skip_invalid: When ``False``, an ``sdf`` or ``mol2`` record that does not parse
        raises instead of being skipped, so a caller reading the first record never gets a
        later one in its place.
    :returns: An iterator over molecules. Stream formats skip records that do not parse
        unless *skip_invalid* is ``False``.
    :raises MoleculeReadError: While iterating, for an unparsable SMILES line (naming its
        1-based number) or InChI, as Task 9's ``Engine.read`` contract requires, and for an
        unparsable ``sdf`` or ``mol2`` record (naming its 1-based number) when
        *skip_invalid* is ``False``.
    :raises EngineCapabilityError: For ``oeb``, ``oedb`` and ``oedu``.
    :raises ValueError: For any other unknown format.
    """
    name = fmt.lower()
    if name in _OPENEYE_ONLY_FORMATS:
        raise EngineCapabilityError(f"{name} format", "rdkit", hint="OEB, OEDB and OEDU need OpenEye")
    if name not in _TEXT_FORMATS:
        raise ValueError(f"Unsupported molecule format '{fmt}'.")
    text = data.decode("utf-8") if isinstance(data, bytes) else data
    return _records(text, name, skip_invalid=skip_invalid)


def _without_aromatic_flags(mol: Chem.Mol) -> Chem.Mol:
    """A copy of *mol* with aromatic atoms and bonds made plain, aromatic bonds single."""
    work = Chem.RWMol(mol)
    for atom in work.GetAtoms():
        atom.SetIsAromatic(False)
    for bond in work.GetBonds():
        if bond.GetBondType() == Chem.BondType.AROMATIC:
            bond.SetBondType(Chem.BondType.SINGLE)
        bond.SetIsAromatic(False)
    return work.GetMol()


def _sdf_record(mol: Chem.Mol, *, kekulize: bool) -> str:
    buffer = io.StringIO()
    writer = Chem.SDWriter(buffer)
    writer.SetKekulize(kekulize)
    writer.write(mol)
    writer.close()
    return buffer.getvalue()


def to_sdf(mol: Chem.Mol) -> str:
    """One SDF record for *mol*, including the ``$$$$`` terminator and SD properties.

    A molecule whose aromatic flags cannot be kekulized (one read without sanitization, or
    that fails it) is written with aromatic bond order 4 rather than raising.
    """
    try:
        # BlockLogs is process-wide, but it is held only for the write; it hides RDKit's
        # known-noise kekulize log line (decision 19).
        with rdBase.BlockLogs():
            return _sdf_record(mol, kekulize=True)
    except Chem.KekulizeException:
        return _sdf_record(mol, kekulize=False)


def to_pdb(mol: Chem.Mol) -> str:
    """*mol* as a PDB block.

    PDB cannot express aromaticity, so a molecule that cannot be kekulized is written with
    its aromatic bonds as single bonds rather than raising.
    """
    try:
        # BlockLogs is process-wide, but it is held only for the write; it hides RDKit's
        # known-noise kekulize log line (decision 19).
        with rdBase.BlockLogs():
            return Chem.MolToPDBBlock(mol)
    except Chem.KekulizeException:
        return Chem.MolToPDBBlock(_without_aromatic_flags(mol))


def has_residue_info(mol: Chem.Mol) -> bool:
    """Whether *mol* has residue information on more than one standard amino-acid residue."""
    residues = set()
    for atom in mol.GetAtoms():
        info = atom.GetPDBResidueInfo()
        if info is not None and info.GetResidueName().strip() in _AMINO_ACIDS:
            residues.add((info.GetChainId(), info.GetResidueNumber(), info.GetInsertionCode()))
    return len(residues) > 1
