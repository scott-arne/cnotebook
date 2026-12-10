"""OpenEye implementations of the engine's 3D conversion methods."""

from __future__ import annotations

import tempfile
from pathlib import Path

from openeye import oechem


def ensure_3d(mol: oechem.OEMolBase, *, generate: bool) -> tuple[oechem.OEMolBase, bool]:
    """See :meth:`cnotebook.engines.base.Engine.ensure_3d`; Omega generates one conformer."""
    if mol.GetDimension() >= 3 or not generate:
        return mol, False

    from openeye import oeomega

    work_mol = oechem.OEMol(mol)
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    omega.SetStrictStereo(False)
    if not omega(work_mol):
        raise ValueError(f"Failed to generate 3D coordinates for molecule '{mol.GetTitle() or 'untitled'}'")
    return work_mol, True


def conformers(mol: oechem.OEMolBase) -> list[oechem.OEGraphMol]:
    """See :meth:`cnotebook.engines.base.Engine.conformers`.

    Each conformer is copied into a single-conformer molecule so that exactly one record is
    written for it, and a conformer carrying its own title keeps it.
    """
    if not isinstance(mol, oechem.OEMCMolBase):
        raise TypeError(f"Expected OEMCMolBase, got {type(mol).__name__}")
    return [oechem.OEGraphMol(conformer) for conformer in mol.GetConfs()]


def has_residue_info(mol: oechem.OEMolBase) -> bool:
    """True when the molecule holds more than one standard protein residue."""
    return oechem.OECount(mol, oechem.OEIsStandardAminoAcid()) > 1


def to_sdf(mol: oechem.OEMolBase) -> str:
    """Write *mol* (every conformer of an ``OEMol``) as SDF text."""
    oms = oechem.oemolostream()
    oms.openstring()
    oms.SetFormat(oechem.OEFormat_SDF)
    oechem.OEWriteMolecule(oms, mol)
    return oms.GetString().decode("utf-8")


def to_pdb(mol: oechem.OEMolBase) -> str:
    """Write *mol* as PDB text with bonds and bond orders."""
    oms = oechem.oemolostream()
    oms.openstring()
    oms.SetFormat(oechem.OEFormat_PDB)
    oms.SetFlavor(
        oechem.OEFormat_PDB,
        oechem.OEOFlavor_PDB_DEFAULT | oechem.OEOFlavor_PDB_BONDS | oechem.OEOFlavor_PDB_ORDERS,
    )
    oechem.OEWriteMolecule(oms, mol)
    text = oms.GetString().decode("utf-8")
    oms.close()
    return text


def design_unit_to_pdb(du: oechem.OEDesignUnit) -> tuple[str, int, str]:
    """See :meth:`cnotebook.engines.base.Engine.design_unit_to_pdb`."""
    complex_mol = oechem.OEGraphMol()
    du.GetComponents(
        complex_mol,
        oechem.OEDesignUnitComponents_TargetComplex | oechem.OEDesignUnitComponents_ListComponents,
    )
    # The ligand comes back without HETATM flags, so they are set before it is appended
    lig_mol = oechem.OEGraphMol()
    if du.GetLigand(lig_mol):
        for atom in lig_mol.GetAtoms():
            res = oechem.OEAtomGetResidue(atom)
            res.SetHetAtom(True)
            oechem.OEAtomSetResidue(atom, res)
        oechem.OEAddMols(complex_mol, lig_mol)
    return to_pdb(complex_mol), complex_mol.NumAtoms(), du.GetTitle()


def scalar_grid_to_ccp4(grid: object) -> tuple[bytes, str | None]:
    """See :meth:`cnotebook.engines.base.Engine.scalar_grid_to_ccp4`."""
    from openeye import oegrid

    if not isinstance(grid, oegrid.OEScalarGrid):
        raise TypeError(f"Expected a local map path or oegrid.OEScalarGrid, got {type(grid).__name__}")
    title = grid.GetTitle() if grid.IsTitleSet() else None
    with tempfile.NamedTemporaryFile(suffix=".ccp4") as temp_file:
        stream = oechem.oeofstream()
        if not stream.open(temp_file.name):
            raise ValueError("Failed to open temporary CCP4 stream for OEScalarGrid")
        try:
            if not oegrid.OEWriteGrid(stream, grid, oegrid.OEGridFileType_CCP4):
                raise ValueError("Failed to write OEScalarGrid as CCP4")
        finally:
            stream.close()
        data = Path(temp_file.name).read_bytes()
    return data, title
