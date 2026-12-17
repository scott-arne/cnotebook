"""2D depiction aligners and fingerprint helpers, engine-neutral (spec A7, D2).

The aligners keep their 4.x names, constructor signatures and attributes; the toolkit work
happens in the engine that owns the reference and the target. The OpenEye fingerprint mask
helpers live in ``cnotebook.engines.openeye.fingerprints`` and are served from here on first
use, so importing this module imports no toolkit.
"""

from __future__ import annotations

import logging
from abc import ABCMeta, abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Literal

from cnotebook.core.errors import EngineCapabilityError, MixedToolkitError, warn
from cnotebook.core.types import FingerprintSpec, ObjectKind
from cnotebook.engines import default_engine, engine_for, get_engine, molecule_engine, toolkit_of
from cnotebook.engines.base import AlignmentReference, Capability, MCSFunc, MCSOptions, PrepareOptions

if TYPE_CHECKING:
    from cnotebook.engines.base import Engine

log = logging.getLogger("cnotebook")

FINGERPRINT_TYPES: tuple[str, ...] = ("path", "circular", "tree", "maccs", "lingo")
_OPENEYE_FINGERPRINT_NAMES = ("atom_fp_typemap", "bond_fp_typemap", "get_atom_mask", "get_bond_mask")


def __getattr__(name: str) -> Any:
    """The OpenEye fingerprint mask helpers, imported from the OpenEye engine on first use."""
    if name in _OPENEYE_FINGERPRINT_NAMES:
        from cnotebook.engines.openeye import fingerprints

        return getattr(fingerprints, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


########################################################################################################################
# Fingerprint generation
########################################################################################################################

def fingerprint_maker(
        fptype: str,
        num_bits: int,
        min_distance: int,
        max_distance: int,
        atom_type: str | int | None = None,
        bond_type: str | int | None = None
) -> Callable[[Any], Any]:
    """
    Create a function that generates a fingerprint from a molecule of any installed engine.

    :param fptype: Fingerprint type: ``path``, ``circular``, ``tree``, ``maccs`` or ``lingo``.
    :param num_bits: Number of bits in the fingerprint.
    :param min_distance: Minimum distance/radius for path/circular/tree.
    :param max_distance: Maximum distance/radius for path/circular/tree.
    :param atom_type: Atom type string delimited by "|", an OpenEye int bitmask, or ``None``
        for the engine default.
    :param bond_type: Bond type string delimited by "|", an OpenEye int bitmask, or ``None``.
    :return: Function returning the molecule engine's native fingerprint, or ``None`` when the
        engine makes no valid fingerprint.
    :raises KeyError: For an unknown fingerprint type.
    """
    if fptype.lower() not in FINGERPRINT_TYPES:
        raise KeyError(f'Unknown fingerprint type {fptype} (valid: path / tree / circular / maccs / lingo)')
    spec = FingerprintSpec(fptype.lower(), num_bits, min_distance, max_distance, atom_type, bond_type)

    def _make_fp(mol: Any) -> Any:
        return molecule_engine(mol).fingerprint(mol, spec)

    return _make_fp


########################################################################################################################
# Small molecule 2D structure aligners
########################################################################################################################

def _same_engine(reference_engine: Engine, mol: Any) -> Engine:
    """*mol*'s engine, which must be the reference's.

    :raises MixedToolkitError: When *mol* belongs to the other toolkit.
    """
    engine = molecule_engine(mol)
    if engine.name != reference_engine.name:
        raise MixedToolkitError(
            f"cannot align a {engine.name} molecule to a {reference_engine.name} reference; "
            "convert one of them first"
        )
    return engine


class Aligner(metaclass=ABCMeta):
    """Abstract base class for 2D molecule aligners.

    Aligners transform molecule 2D coordinates to align with a reference
    structure or pattern. Subclasses must implement :meth:`validate` and
    :meth:`align` methods.

    The aligner is callable - calling it with a molecule or display object of any engine
    will validate and then align the molecule if validation passes.
    """

    def __call__(self, mol_or_disp: Any) -> bool:
        if mol_or_disp is None:
            return False
        found = engine_for(mol_or_disp)
        if found is None:
            log.debug("Aligner skipped an object of type %s", type(mol_or_disp).__name__)
            return False
        engine, kind = found
        if kind not in (ObjectKind.MOLECULE, ObjectKind.QUERY, ObjectKind.DISPLAY):
            log.debug("Aligner skipped a %s", kind.value)
            return False
        mol = engine.display_molecule(mol_or_disp) if kind is ObjectKind.DISPLAY else mol_or_disp
        if mol is None or not engine.is_valid(mol):
            log.debug("Aligner skipped a None or invalid molecule")
            return False

        if log.isEnabledFor(logging.DEBUG):
            try:
                log.debug("Aligner called for molecule: %s", engine.to_smiles(mol))
            except TypeError:
                log.debug("Aligner called for molecule: %s", mol)

        # If the molecule validates against the aligner
        if self.validate(mol):
            result = self.align(mol)
            log.debug("Alignment result: %s", result)
            if result and kind is ObjectKind.DISPLAY:
                engine.relayout_display(mol_or_disp)
            return result

        log.debug("Molecule failed validation, skipping alignment")
        return False

    @abstractmethod
    def align(self, mol: Any) -> bool:
        """Align the molecule to the reference.

        :param mol: Molecule to align (will be modified in place).
        :returns: True if alignment was successful.
        """
        raise NotImplementedError

    @abstractmethod
    def validate(self, mol: Any) -> bool:
        """Validate that the molecule can be aligned.

        :param mol: Molecule to validate.
        :returns: True if the molecule can be aligned.
        """
        raise NotImplementedError


class _ReferenceAligner(Aligner):
    """Prepares the reference once per engine.

    A SMARTS string is compiled eagerly with the default engine and lazily for any other
    engine whose molecules arrive; a molecule or search object belongs to one engine.
    """

    def __init__(self, ref: Any):
        self._source = ref
        if isinstance(ref, str):
            self._engine = default_engine()
        else:
            toolkit = toolkit_of(ref)
            if toolkit is None:
                raise TypeError(f'Unsupported alignment reference type: {type(ref)}.')
            self._engine = get_engine(toolkit)
        self._reference = self._prepare(self._engine)
        self._references: dict[str, AlignmentReference] = {self._engine.name: self._reference}

    @abstractmethod
    def _prepare(self, engine: Engine) -> AlignmentReference:
        raise NotImplementedError

    def _target(self, mol: Any) -> tuple[Engine, AlignmentReference]:
        """The engine for *mol* and the reference prepared for it."""
        if not isinstance(self._source, str):
            return _same_engine(self._engine, mol), self._reference
        engine = molecule_engine(mol)
        reference = self._references.get(engine.name)
        if reference is None:
            reference = self._prepare(engine)
            self._references[engine.name] = reference
        return engine, reference

    def _replace_native(self, native: Any) -> None:
        """Swap the default engine's search object, keeping the prepared reference molecule."""
        self._reference = AlignmentReference(native, self._reference.refmol, self._reference.usable)
        self._references[self._engine.name] = self._reference


class OESubSearchAligner(_ReferenceAligner):
    """Aligner using substructure search for 2D molecule alignment."""

    def __init__(self, ref: Any, **_kwargs: Any):
        """Create a substructure-based aligner.

        :param ref: Reference for alignment. Can be:

            - ``OESubSearch``: Pre-configured substructure search object.
            - ``OEQMolBase``: Query molecule (e.g. from MDL query file).
            - ``OEMolBase``: Molecule to use as substructure pattern.
            - ``str``: SMARTS pattern string.

        :param _kwargs: Additional keyword arguments (ignored, for API compatibility).
        """
        super().__init__(ref)
        # Reference molecule with 2D coordinates (None for search and query references)
        self.refmol = self._reference.refmol

    def _prepare(self, engine: Engine) -> AlignmentReference:
        return engine.substructure_reference(self._source)

    @property
    def ss(self) -> Any:
        """The search object prepared for the default engine (an ``OESubSearch`` on OpenEye)."""
        return self._reference.native

    @ss.setter
    def ss(self, value: Any) -> None:
        self._replace_native(value)

    def validate(self, mol: Any) -> bool:
        """
        Validate that the molecule has a match to this substructure search.

        :param mol: Molecule to search.
        :returns: True if there is a match to this substructure search.
        """
        engine, reference = self._target(mol)
        if not reference.usable:
            return False
        return bool(engine.substructure_matches(mol, reference.native, max_matches=1, prepare=True))

    def align(self, mol: Any) -> bool:
        """
        Align molecule to the substructure pattern.

        :param mol: Molecule to align.
        :returns: True if the alignment was successful.
        """
        engine, reference = self._target(mol)
        result = engine.align_to_substructure(mol, reference.native)
        log.debug("Aligned depiction (substructure) returned: %s", result)
        return result


class OEMCSSearchAligner(_ReferenceAligner):
    """Aligner using Maximum Common Substructure (MCS) search for 2D molecule alignment."""

    def __init__(
            self,
            ref: Any,
            *,
            func: MCSFunc = "bonds_and_cycles",
            min_atoms: int = 1,
            timeout: float = 2.0,
            **_kwargs: Any
    ):
        """Create an MCS-based aligner.

        :param ref: Reference for alignment. Can be:

            - ``OEMCSSearch``: Pre-configured MCS search object.
            - A molecule of any engine: reference molecule for MCS calculation.

        :param func: MCS evaluation function to use:

            - ``"atoms"``: Maximize atom count.
            - ``"bonds"``: Maximize bond count.
            - ``"atoms_and_cycles"``: Maximize atoms while preserving complete cycles.
            - ``"bonds_and_cycles"``: Maximize bonds while preserving complete cycles.

        :param min_atoms: Minimum number of atoms required in the MCS.
        :param timeout: Seconds per search; RDKit rounds up to a whole second, OpenEye ignores it.
        :param _kwargs: Additional keyword arguments (ignored, for API compatibility).
        :raises ValueError: For an unknown *func*.
        """
        self._options = MCSOptions(func=func, min_atoms=min_atoms, timeout=timeout)
        super().__init__(ref)
        self.refmol = self._reference.refmol

    def _prepare(self, engine: Engine) -> AlignmentReference:
        return engine.mcs_reference(self._source, self._options)

    @property
    def mcss(self) -> Any:
        """The MCS search object prepared for the default engine."""
        return self._reference.native

    @mcss.setter
    def mcss(self, value: Any) -> None:
        self._replace_native(value)

    def validate(self, mol: Any) -> bool:
        """
        Validate that a maximum common substructure exists in a query molecule.

        :param mol: Molecule to search.
        :returns: True if the molecule contains the maximum common substructure.
        """
        engine, reference = self._target(mol)
        return engine.mcs(reference.native, mol, self._options) is not None

    def align(self, mol: Any) -> bool:
        """
        Align molecule using the maximum common substructure.

        :param mol: Molecule to align.
        :returns: True if the alignment was successful.
        """
        engine, reference = self._target(mol)
        result = engine.align_to_mcs(mol, reference.native, self._options)
        log.debug("Aligned depiction (MCS) returned: %s", result)
        return result


class OEFingerprintAligner(Aligner):
    """Aligner using fingerprint similarity and overlap for 2D molecule alignment.

    This aligner uses molecular fingerprints to identify common structural
    features between molecules and aligns based on the fingerprint overlap.
    """

    # Class default: existing tests build the object with ``__new__``
    _validated: tuple[Any, Any] | None = None

    def __init__(
            self,
            refmol: Any,
            *,
            threshold: float = 0.4,
            fptype: str = "tree",
            num_bits: int = 4096,
            min_distance: int = 0,
            max_distance: int = 4,
            atom_type: str | int | None = None,
            bond_type: str | int | None = None
    ):
        """Create a fingerprint-based aligner.

        :param refmol: Reference molecule for alignment (any engine).
        :param threshold: Minimum Tanimoto similarity required to attempt alignment.
        :param fptype: Fingerprint type ("path", "circular", "tree", "maccs" or "lingo").
        :param num_bits: Number of bits in the fingerprint.
        :param min_distance: Minimum path/radius distance for fingerprint.
        :param max_distance: Maximum path/radius distance for fingerprint.
        :param atom_type: Atom type mask (OpenEye int or "|"-delimited names); ``None`` is
            ``DefaultTreeAtom`` on OpenEye.
        :param bond_type: Bond type mask, likewise; ``None`` is ``DefaultTreeBond`` on OpenEye.
        """
        # Similarity threshold to apply alignment
        self.threshold = threshold

        # Fingerprint maker (raises KeyError for an unknown fingerprint type)
        self.make_fp = fingerprint_maker(
            fptype=fptype,
            num_bits=num_bits,
            min_distance=min_distance,
            max_distance=max_distance,
            atom_type=atom_type,
            bond_type=bond_type
        )
        self._spec = FingerprintSpec(fptype.lower(), num_bits, min_distance, max_distance, atom_type, bond_type)
        self._engine = molecule_engine(refmol)

        # Reference molecule and fingerprint
        self.reffp: Any = None
        self.fptype: FingerprintSpec | None = None

        if self._engine.is_valid(refmol):
            # Ensure the reference molecule has proper 2D depiction coordinates (but retain existing coordinates)
            self.refmol = self._engine.prepare_2d(refmol, PrepareOptions(clear_coords=False))
            self.reffp = self._engine.fingerprint(self.refmol, self._spec)
            if self.reffp is not None:
                self.fptype = self._spec.resolved(self._engine.name)
        else:
            self.refmol = self._engine.copy(refmol)
            warn("Reference molecule for fingerprint-based alignment is not valid")

    def validate(self, mol: Any) -> bool:
        if self.reffp is None:
            return False

        engine = _same_engine(self._engine, mol)
        fp = engine.fingerprint(mol, self._spec)
        if fp is None:
            return False
        self._validated = (mol, fp)
        sim = engine.tanimoto(fp, self.reffp)
        log.debug("Fingerprint Tanimoto similarity: %.3f (threshold: %.3f)", sim, self.threshold)
        return sim >= self.threshold

    def align(self, mol: Any) -> bool:
        if self.fptype is None:
            return False

        engine = _same_engine(self._engine, mol)
        # validate() applied the threshold already; 0.0 lets the engine skip it here
        # Reuse validate()'s fingerprint when it was taken from this very molecule
        # Matched by identity: the cached fingerprint is reused only for the molecule validate() just checked.
        fp = self._validated[1] if self._validated is not None and self._validated[0] is mol else None
        self._validated = None
        result = engine.align_to_fingerprint(mol, self.refmol, self.fptype, 0.0, ref_fp=self.reffp, fp=fp)
        log.debug("Aligned depiction (fingerprint) returned: %s", result)
        return result


# Aligners registry
_ALIGNERS = {
    "substructure": OESubSearchAligner,
    "fingerprint": OEFingerprintAligner,
    "mcss": OEMCSSearchAligner
}


def _require_fingerprint_aligner(engine: Engine) -> None:
    """Raise when *engine* cannot honour an explicit fingerprint alignment request.

    :raises EngineCapabilityError: When the engine has no fingerprint aligner.
    """
    if Capability.FINGERPRINT_ALIGNER not in engine.capabilities:
        raise EngineCapabilityError(
            "fingerprint aligner", engine.name, hint="use method='mcss' or method='substructure'"
        )


def create_aligner(
        ref: Any,
        method: Literal["substructure", "ss", "mcss", "fp", "fingerprint"] | None = None,
        **kwargs: Any
) -> Aligner:
    """
    Create an aligner for the given reference.

    :param ref: Alignment reference: a molecule of any engine, a substructure or MCS search
        object, a query molecule, or a SMARTS string.
    :param method: Alignment method ("substructure"/"ss", "mcss", "fingerprint"/"fp").
        If None, the method is auto-detected: search objects and queries use their own method,
        and a molecule uses the fingerprint aligner when its engine has one, otherwise MCS.
    :param kwargs: Keyword arguments passed to the aligner constructor.
    :returns: Configured aligner instance.
    """
    # Normalize the method
    if method is not None:
        _method = method.lower()

        if _method in ("substructure", "ss"):
            method = "substructure"
        elif _method in ("fingerprint", "fp"):
            method = "fingerprint"
        elif _method == "mcss":
            method = "mcss"
        else:
            raise ValueError(
                f'Unknown depiction alignment method: {method}. Valid options: '
                '"substructure"/"ss", "mcss", "fingerprint"/"fp".'
            )

    if isinstance(ref, str):
        if method == "fingerprint":
            # The aligner compiles the string with the default engine, so that engine decides
            # whether the explicit request is supported
            _require_fingerprint_aligner(default_engine())
        log.debug("Using substructure aligner for SMARTS string alignment reference")
        return OESubSearchAligner(ref, **kwargs)

    toolkit = toolkit_of(ref)
    engine = get_engine(toolkit) if toolkit is not None else None
    kind = engine.reference_kind(ref) if engine is not None else None
    if engine is None or kind is None:
        raise TypeError(f'Unsupported alignment reference type: {type(ref)}.')

    # Section 13 policy 4: an explicit OpenEye-only request raises where it is made, before a
    # search object or query reference would quietly pick another aligner
    if method == "fingerprint":
        _require_fingerprint_aligner(engine)
    if kind in ("substructure", "query"):
        log.debug("Using substructure aligner for %s alignment reference", kind)
        return OESubSearchAligner(ref, **kwargs)
    if kind == "mcs":
        log.debug("Using MCS aligner for MCS search alignment reference")
        return OEMCSSearchAligner(ref, **kwargs)
    if method == "substructure":
        log.debug("Using substructure aligner for molecule alignment reference")
        return OESubSearchAligner(ref, **kwargs)
    if method == "mcss":
        log.debug("Using MCS aligner for molecule alignment reference")
        return OEMCSSearchAligner(ref, **kwargs)
    if method == "fingerprint" or Capability.FINGERPRINT_ALIGNER in engine.capabilities:
        log.debug("Using fingerprint aligner for molecule alignment reference")
        return OEFingerprintAligner(ref, **kwargs)
    log.debug("The %s engine has no fingerprint aligner; using MCS", engine.name)
    return OEMCSSearchAligner(ref, **kwargs)
