"""OpenEye implementations of the engine's reading methods."""

from __future__ import annotations

from collections.abc import Iterator

from openeye import oechem

from cnotebook.core.errors import MoleculeReadError

_STREAM_FORMATS = {
    "sdf": oechem.OEFormat_SDF,
    "mol": oechem.OEFormat_MDL,
    "mol2": oechem.OEFormat_MOL2,
    "pdb": oechem.OEFormat_PDB,
    "oeb": oechem.OEFormat_OEB,
}


def read(data: str | bytes, fmt: str) -> Iterator[oechem.OEGraphMol]:
    """See :meth:`cnotebook.engines.base.Engine.read`."""
    if fmt == "smiles":
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        for number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            mol = oechem.OEGraphMol()
            if not oechem.OESmilesToMol(mol, line.strip()):
                raise MoleculeReadError(f"Could not parse SMILES on line {number}.")
            yield mol
        return
    if fmt == "inchi":
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        mol = oechem.OEGraphMol()
        if not oechem.OEInChIToMol(mol, text.strip()):
            raise MoleculeReadError("Could not parse InChI.")
        yield mol
        return
    ims = oechem.oemolistream()
    ims.SetFormat(_STREAM_FORMATS[fmt])
    raw = data if isinstance(data, bytes) else data.encode("utf-8")
    if not ims.openstring(raw):
        raise MoleculeReadError(f"Could not open {fmt} input stream.")
    for mol in ims.GetOEGraphMols():
        yield oechem.OEGraphMol(mol)


def read_design_unit(data: bytes) -> oechem.OEDesignUnit:
    """See :meth:`cnotebook.engines.base.Engine.read_design_unit`.

    ``oeistream`` has no ``openstring``, so the bytes go through an ``oeisstream`` and the
    three-argument ``OEReadDesignUnit`` overload.
    """
    du = oechem.OEDesignUnit()
    if not oechem.OEReadDesignUnit(oechem.oeisstream(data), du, oechem.OEDesignUnitFileType_OEDesignUnit):
        raise MoleculeReadError("Could not read design unit.")
    return du
