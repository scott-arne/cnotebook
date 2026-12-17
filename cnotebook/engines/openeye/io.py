"""OpenEye implementations of the engine's reading methods."""

from __future__ import annotations

from collections.abc import Iterator

from openeye import oechem

from cnotebook.core.errors import MoleculeReadError
from cnotebook.engines.openeye.quiet import quiet_toolkit

_STREAM_FORMATS = {
    "sdf": oechem.OEFormat_SDF,
    "mol": oechem.OEFormat_MDL,
    "mol2": oechem.OEFormat_MOL2,
    "pdb": oechem.OEFormat_PDB,
    "oeb": oechem.OEFormat_OEB,
}


def _text(data: str | bytes) -> str:
    """*data* as text; bytes must be UTF-8."""
    if isinstance(data, str):
        return data
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise MoleculeReadError("Input is not valid UTF-8.") from None


def read(data: str | bytes, fmt: str) -> Iterator[oechem.OEGraphMol]:
    """See :meth:`cnotebook.engines.base.Engine.read`.

    SMILES and InChI parsing and opening the stream run inside :func:`quiet_toolkit`, since
    the errors raised here replace OpenEye's diagnostics for them. Stream records are read
    without it: OpenEye skips a malformed record, and its warning is the only report of that.
    No ``yield`` runs inside the helper, because the generator can stay suspended for as long
    as its consumer pauses, and the helper's lock must not be held meanwhile.
    """
    if fmt == "smiles":
        text = _text(data)
        for number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            mol = oechem.OEGraphMol()
            with quiet_toolkit():
                ok = oechem.OESmilesToMol(mol, line.strip())
            if not ok:
                raise MoleculeReadError(f"Could not parse SMILES on line {number}.")
            yield mol
        return
    if fmt == "inchi":
        text = _text(data)
        mol = oechem.OEGraphMol()
        with quiet_toolkit():
            ok = oechem.OEInChIToMol(mol, text.strip())
        if not ok:
            raise MoleculeReadError("Could not parse InChI.")
        yield mol
        return
    ims = oechem.oemolistream()
    ims.SetFormat(_STREAM_FORMATS[fmt])
    raw = data if isinstance(data, bytes) else data.encode("utf-8")
    with quiet_toolkit():
        opened = ims.openstring(raw)
    if not opened:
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
