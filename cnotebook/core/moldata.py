"""Plain data the 3D viewer consumes; standard library only, so C3D imports without any toolkit."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MoleculeData:
    """Container for molecule data ready for 3Dmol.js consumption.

    :param name: Display name for the molecule.
    :param data: String content (SDF or PDB format).
    :param format: Format identifier (``"sdf"`` or ``"pdb"``).
    :param source_type: Origin type (``"molecule"`` or ``"design_unit"``).
    :param num_atoms: Number of atoms in the molecule.
    :param disabled: If True, the entry is hidden when the viewer starts.
    """

    name: str
    data: str
    format: str
    source_type: str
    num_atoms: int = 0
    disabled: bool = False
    frames: bool = False


@dataclass
class MapData:
    """Container for volumetric map data ready for 3Dmol.js consumption.

    :param name: Display name for the map.
    :param data: Embedded map content.
    :param format: Format identifier (``"ccp4"`` or ``"cube"``).
    :param encoding: Data encoding (``"base64"`` or ``"text"``).
    """

    name: str
    data: str
    format: str
    encoding: str
