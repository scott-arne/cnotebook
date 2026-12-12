"""Wire-format loader: parse HTTP-supplied structure strings into molecules of the default engine.

This is the input boundary for the HTTP API. It keeps all chemistry parsing in
the core (not the web layer) and never lets raw toolkit errors escape: callers
get a typed MoleculeParseError instead.
"""

from __future__ import annotations

import base64
from typing import Any

from cnotebook.core.errors import MoleculeReadError
from cnotebook.core.vocabulary import BINARY_MOLECULE_FORMATS, MOLECULE_FORMATS
from cnotebook.engines import default_engine, get_engine
from cnotebook.engines.base import Engine


class MoleculeParseError(ValueError):
    """Raised when a wire-format input cannot be parsed.

    :param message: Human-readable reason.
    :param format: The declared input format that failed.
    """

    def __init__(self, message: str, fmt: str):
        super().__init__(message)
        self.format = fmt

    def __reduce__(self) -> tuple[type, tuple[str, str]]:
        # Default exception pickling replays ``self.args`` through ``__init__``,
        # but ``args`` holds only the message, so the required ``fmt`` would be
        # lost. Pin both fields so the error survives a process-pool boundary.
        return (self.__class__, (str(self), self.format))


def _decode(data: str, format: str, encoding: str) -> bytes | str:
    """Decode the raw input according to *encoding*, validating against *format*.

    :returns: ``bytes`` for binary formats, ``str`` for text formats.
    :raises MoleculeParseError: On encoding/format mismatch or bad base64.
    """
    is_binary = format in BINARY_MOLECULE_FORMATS
    if encoding == "base64":
        try:
            raw = base64.b64decode(data, validate=True)
        except (ValueError, TypeError) as exc:
            raise MoleculeParseError(f"Invalid base64 input: {exc}", format) from exc
        return raw if is_binary else raw.decode("utf-8", errors="replace")
    if encoding == "utf8":
        if is_binary:
            raise MoleculeParseError(
                f"Format '{format}' is binary and requires base64 encoding.", format
            )
        return data
    raise MoleculeParseError(f"Unknown encoding '{encoding}'.", format)


def _resolve_engine(engine: str | None) -> Engine:
    """The named engine, or the default engine when *engine* is ``None``."""
    return get_engine(engine) if engine is not None else default_engine()


def _check_format(format: str) -> None:
    if format not in MOLECULE_FORMATS or format == "oedu":
        raise MoleculeParseError(f"Unsupported molecule format '{format}'.", format)


def load_molecules(data: str, format: str, encoding: str = "utf8", *, engine: str | None = None) -> list[Any]:
    """Parse every record in *data* into molecules of the chosen engine.

    :param data: Structure text (or base64 for binary formats).
    :param format: One of :data:`cnotebook.core.vocabulary.MOLECULE_FORMATS` (not ``oedu``).
    :param encoding: ``"utf8"`` or ``"base64"``.
    :param engine: ``"openeye"`` or ``"rdkit"``; ``None`` uses the default engine.
    :returns: A list of parsed molecules (possibly length 1).
    :raises MoleculeParseError: On unknown format, decode failure, or unreadable input.
    :raises EngineCapabilityError: When the engine cannot read *format* (for example ``oeb`` on RDKit).
    """
    _check_format(format)
    decoded = _decode(data, format, encoding)
    try:
        mols = list(_resolve_engine(engine).read(decoded, format))
    except MoleculeReadError as exc:
        raise MoleculeParseError(str(exc), format) from exc
    if not mols:
        raise MoleculeParseError(f"No molecules found in {format} input.", format)
    return mols


def load_molecule(data: str, format: str, encoding: str = "utf8", *, engine: str | None = None) -> Any:
    """Parse the FIRST record from *data*; later records are not parsed.

    :param engine: ``"openeye"`` or ``"rdkit"``; ``None`` uses the default engine.
    :raises MoleculeParseError: As in :func:`load_molecules`, and on RDKit when the first
        record of a multi-record format does not parse (a later record never stands in for it).
    :raises EngineCapabilityError: When the engine cannot read *format* (for example ``oeb`` on RDKit).
    """
    _check_format(format)
    decoded = _decode(data, format, encoding)
    try:
        first = next(iter(_resolve_engine(engine).read(decoded, format, skip_invalid=False)), None)
    except MoleculeReadError as exc:
        raise MoleculeParseError(str(exc), format) from exc
    if first is None:
        raise MoleculeParseError(f"No molecules found in {format} input.", format)
    return first


def load_design_unit(data: str, encoding: str = "base64") -> Any:
    """Parse an OpenEye design unit from base64-encoded ``.oedu`` bytes.

    Design units exist only in the OpenEye Toolkits, so this always uses the OpenEye engine.

    :raises MoleculeParseError: On decode failure or unreadable design unit.
    :raises EngineUnavailableError: When the OpenEye Toolkits are not installed or licensed.
    """
    raw = _decode(data, "oedu", encoding)
    if not isinstance(raw, bytes):  # pragma: no cover - oedu is always binary
        raise MoleculeParseError("Design units require base64 encoding.", "oedu")
    try:
        return get_engine("openeye").read_design_unit(raw)
    except MoleculeReadError as exc:
        raise MoleculeParseError(str(exc), "oedu") from exc
