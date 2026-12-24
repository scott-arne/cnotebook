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
    :param frames: If True, the models in *data* are the frames of an animation.
    :param all_alt_locs: If True, the viewer loads every alternate location in *data*
        when it is PDB text, not only atoms with a blank or ``A`` location. SDF has no
        alternate locations, so the flag changes nothing there.
    """

    name: str
    data: str
    format: str
    source_type: str
    num_atoms: int = 0
    disabled: bool = False
    frames: bool = False
    all_alt_locs: bool = False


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
