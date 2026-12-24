"""Molecule conversion utilities for the C3D 3D viewer.

Converts molecules of either engine and OpenEye design units into string representations
(SDF or PDB) that 3Dmol.js can consume.
"""

from __future__ import annotations

import base64
import logging
from pathlib import Path
from typing import Any

from cnotebook.core.errors import warn
from cnotebook.core.moldata import MapData, MoleculeData
from cnotebook.core.types import ObjectKind
from cnotebook.core.vocabulary import BINARY_MAP_FORMATS as _BINARY_MAP_FORMATS
from cnotebook.core.vocabulary import TEXT_MAP_FORMATS as _TEXT_MAP_FORMATS
from cnotebook.engines import engine_for, find_molecule_engine, get_engine, toolkit_of

log = logging.getLogger("cnotebook")

__all__ = ["MapData", "MoleculeData", "convert_conformers", "convert_design_unit", "convert_map", "convert_molecule"]

_SUPPORTED_MAP_FORMATS = _BINARY_MAP_FORMATS | _TEXT_MAP_FORMATS

#: Conformer generator named in the warning when cnotebook generates 3D coordinates
CONFORMER_GENERATORS: dict[str, str] = {"openeye": "OEOmega", "rdkit": "ETKDGv3"}
#: What to call for several conformers, named in the convert_conformers error
CONFORMER_HINTS: dict[str, str] = {"openeye": "OEOmega", "rdkit": "AllChem.EmbedMultipleConfs"}


def convert_molecule(
    mol: Any,
    name: str | None = None,
    disabled: bool = False,
    *,
    generate_3d: bool = True,
    all_alt_locs: bool = False,
    stacklevel: int = 2,
) -> MoleculeData:
    """Convert a molecule to SDF (or PDB, for proteins) string data for 3Dmol.js.

    A molecule without 3D coordinates gets one generated conformer, with a warning.

    :param mol: Molecule of either engine.
    :param name: Optional display name. Falls back to the molecule title, then ``"molecule"``.
    :param disabled: If True, the entry is hidden when the viewer starts.
    :param generate_3d: Generate 3D coordinates when the molecule has fewer than three
        dimensions; pass False to send the coordinates as they are.
    :param all_alt_locs: If True, the viewer loads every alternate location of an entry sent
        as PDB; otherwise only atoms with a blank or ``A`` location. No effect on SDF.
    :param stacklevel: Passed to :func:`~cnotebook.core.errors.warn` for the "lacks 3D
        coordinates" warning; wrappers raise it so the warning names their caller.
    :returns: :class:`MoleculeData` with ``source_type="molecule"``.
    :raises TypeError: If *mol* is not a molecule.
    :raises ValueError: If conformer generation fails.
    """
    engine = find_molecule_engine(mol)
    if engine is None:
        raise TypeError(f"Expected OEMolBase or RDKit Mol, got {type(mol).__name__}")

    work, generated = engine.ensure_3d(mol, generate=generate_3d)
    if generated:
        generator = CONFORMER_GENERATORS.get(engine.name, engine.name)
        warn(
            f"Molecule '{engine.title(mol) or 'untitled'}' lacks 3D coordinates; generating with {generator}.",
            stacklevel=stacklevel,
        )

    if engine.has_residue_info(work):
        data, fmt = engine.to_pdb(work), "pdb"
    else:
        data, fmt = engine.to_sdf(work), "sdf"
    return MoleculeData(
        name=name or engine.title(work) or "molecule",
        data=data,
        format=fmt,
        source_type="molecule",
        num_atoms=engine.num_atoms(work),
        disabled=disabled,
        all_alt_locs=all_alt_locs,
    )


def convert_conformers(mol: Any, name: str | None = None, disabled: bool = False) -> MoleculeData:
    """Write every conformer of *mol* to one SDF string and mark the entry as frames.

    :param mol: Multi-conformer molecule; it is read, never modified.
    :param name: Optional display name. Falls back to the molecule title, then ``"conformers"``.
    :param disabled: If True, the entry is hidden when the viewer starts.
    :returns: :class:`MoleculeData` with ``format="sdf"`` and ``frames=True``.
    :raises TypeError: If *mol* cannot hold conformers.
    :raises ValueError: If *mol* holds fewer than two conformers.
    """
    engine = find_molecule_engine(mol)
    if engine is None:
        raise TypeError(f"Expected OEMCMolBase or RDKit Mol, got {type(mol).__name__}")
    confs = engine.conformers(mol)
    # A single model has nothing to step through, and the viewer refuses both `animate`
    # and `frame` on such an entry, so the mistake is reported on the call that made it
    if len(confs) < 2:
        raise ValueError(
            f"A frames entry needs more than one conformer; this molecule has {len(confs)}. "
            f"Generate conformers with {CONFORMER_HINTS.get(engine.name, 'a conformer generator')}, "
            "or add the molecule with add_molecule() instead."
        )
    return MoleculeData(
        name=name or engine.title(mol) or "conformers",
        data="".join(engine.to_sdf(conformer) for conformer in confs),
        format="sdf",
        source_type="molecule",
        num_atoms=engine.num_atoms(mol),
        disabled=disabled,
        frames=True,
    )


def convert_map(map_input: str | Path | Any, name: str | None = None, format: str | None = None) -> MapData:
    """Convert a local map path or an OpenEye scalar grid for 3Dmol.js.

    :param map_input: Local map path or ``oegrid.OEScalarGrid``.
    :param name: Optional display name (path stem, or the grid title, then ``"map"``).
    :param format: Optional map format for path inputs.
    :returns: :class:`MapData` with embedded map content.
    :raises FileNotFoundError: If a path input does not exist.
    :raises ValueError: If a path input is not a file, the format is unsupported, or grid writing fails.
    :raises TypeError: If *map_input* is not a supported map input.
    """
    if isinstance(map_input, (str, Path)):
        return _convert_map_path(Path(map_input), name=name, format=format)
    # MRO-aware so subclasses defined in user code count; the engine validates the grid type
    if toolkit_of(map_input) == "openeye":
        data, title = get_engine("openeye").scalar_grid_to_ccp4(map_input)
        return MapData(
            name=name or title or "map", data=base64.b64encode(data).decode("ascii"),
            format="ccp4", encoding="base64",
        )
    raise TypeError(f"Expected a local map path or oegrid.OEScalarGrid, got {type(map_input).__name__}")


def convert_design_unit(
    du: Any, name: str | None = None, disabled: bool = False, *, all_alt_locs: bool = False
) -> MoleculeData:
    """Convert an OpenEye design unit to PDB string data for 3Dmol.js.

    :param du: Design unit.
    :param name: Optional display name. Falls back to the design unit title, then ``"design_unit"``.
    :param disabled: If True, the entry is hidden when the viewer starts.
    :param all_alt_locs: If True, the viewer loads every alternate location; otherwise only
        atoms with a blank or ``A`` location.
    :returns: :class:`MoleculeData` with ``format="pdb"`` and ``source_type="design_unit"``.
    :raises TypeError: If *du* is not a design unit.
    """
    found = engine_for(du)
    if found is None or found[1] is not ObjectKind.DESIGN_UNIT:
        raise TypeError(f"Expected OEDesignUnit, got {type(du).__name__}")
    pdb_string, num_atoms, title = found[0].design_unit_to_pdb(du)
    return MoleculeData(
        name=name or title or "design_unit",
        data=pdb_string,
        format="pdb",
        source_type="design_unit",
        num_atoms=num_atoms,
        disabled=disabled,
        all_alt_locs=all_alt_locs,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _normalize_map_format(raw_format: str | None, path: Path | None = None) -> str:
    """Normalize and validate a map format string.

    :param raw_format: Explicit format name, with or without a leading dot.
    :param path: Optional path used for extension inference.
    :returns: Lowercase map format.
    :raises ValueError: If no supported format can be resolved.
    """
    fmt = raw_format
    if fmt is None and path is not None:
        fmt = path.suffix

    fmt = (fmt or "").lower().lstrip(".")
    if fmt not in _SUPPORTED_MAP_FORMATS:
        raise ValueError(f"Unsupported map format: {fmt or '<unknown>'}")

    return fmt


def _convert_map_path(path: Path, name: str | None = None, format: str | None = None) -> MapData:
    """Convert a filesystem map path to embedded map data.

    :param path: Local map file path.
    :param name: Optional display name. Defaults to the path stem.
    :param format: Optional format override.
    :returns: :class:`MapData` with embedded content.
    :raises FileNotFoundError: If *path* does not exist.
    :raises ValueError: If *path* is not a file or has an unsupported format.
    """
    if not path.exists():
        raise FileNotFoundError(path)
    if not path.is_file():
        raise ValueError(f"Expected map path to be a file: {path}")

    fmt = _normalize_map_format(format, path=path)
    resolved_name = name or path.stem

    if fmt in _BINARY_MAP_FORMATS:
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return MapData(name=resolved_name, data=data, format=fmt, encoding="base64")

    data = path.read_text(encoding="utf-8")
    return MapData(name=resolved_name, data=data, format=fmt, encoding="text")
