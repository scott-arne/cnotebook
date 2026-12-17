"""Backend-neutral column operations shared by the pandas and polars adapters.

The dataclasses report the outcome of an operation; the functions below are the
single implementation that every DataFrame accessor delegates to. Operations
never modify a caller's molecules: they work on copies and hand the replacements
back through :meth:`ColumnAdapter.replace_molecules`.
"""

from __future__ import annotations

import inspect
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from cnotebook.core.align import create_aligner
from cnotebook.core.context import DEFERRED, CNotebookContext, create_local_context
from cnotebook.core.errors import MixedToolkitError, warn
from cnotebook.core.helpers import (
    create_structure_highlighter,
    parse_highlight_color,
    parse_highlight_style,
)
from cnotebook.core.render import Depiction, make_depiction, prepare_depiction_copy
from cnotebook.core.types import (
    BondColors,
    Color,
    DisplayRule,
    FingerprintSpec,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    ObjectKind,
    Orientation,
    Palette,
    overlap_gradient,
)
from cnotebook.engines import Engine, default_engine, engine_for, find_molecule_engine
from cnotebook.engines.base import Capability, MCSOptions, PrepareOptions

# Cell values may hold several SMARTS patterns separated by pipes, newlines or tabs. Commas are
# not delimiters: they are valid SMARTS, as in the atom list [C,N].
SMARTS_DELIMITER_RE = re.compile(r"\s*[|\r\n\t]+\s*")

# 1 s is the shortest timeout RDKit honours (Decision 23); OpenEye ignores it.
_SIMILARITY_MCS = MCSOptions(timeout=1.0)

# Every context option a copy has to carry over, taken from the constructor so that an option
# added to CNotebookContext later cannot be dropped silently by _detached_context
_CONTEXT_OPTIONS = tuple(
    name for name in inspect.signature(CNotebookContext).parameters if name != "scope"
)


@dataclass
class AlignmentReport:
    """Outcome of aligning one column of molecules.

    :param total: Number of rows visited.
    :param aligned: Rows whose copy was aligned.
    :param skipped_none: Rows holding ``None``.
    :param skipped_invalid: Rows holding invalid molecules.
    :param failed: Row positions where the aligner returned ``False``.
    """

    total: int = 0
    aligned: int = 0
    skipped_none: int = 0
    skipped_invalid: int = 0
    failed: list[int] = field(default_factory=list)


@dataclass
class SimilarityResult:
    """Outcome of a fingerprint-similarity computation over one column.

    :param tanimotos: Tanimoto per row, ``None`` for skipped rows.
    :param reference: Reference depictions per row, ``None`` for skipped rows.
    :param target: Target depictions per row, ``None`` for skipped rows.
    """

    tanimotos: list[float | None]
    reference: list[Depiction | None]
    target: list[Depiction | None]


class ColumnAdapter(Protocol):
    """What the column operations need from a backend column."""

    name: str

    def molecules(self) -> list[Any]: ...
    def replace_molecules(self, mols: list[Any]) -> None: ...
    def get_context(self, *, create: bool) -> CNotebookContext | None: ...
    def set_context(self, ctx: CNotebookContext) -> None: ...
    def clear_context(self) -> None: ...
    def set_alignment_report(self, report: AlignmentReport) -> None: ...


def _column_context(col: ColumnAdapter) -> CNotebookContext:
    """The column's context, created on demand.

    :param col: Column adapter.
    :returns: The adapter's context, or a fresh local one when it declined to create it.
    """
    ctx = col.get_context(create=True)
    return ctx if ctx is not None else create_local_context()


def _detached_context(col: ColumnAdapter) -> CNotebookContext:
    """A copy of the column's context that the column does not see until it is committed.

    ``CNotebookContext.copy`` resolves deferred options, which would pin a column to whatever
    the global context happened to hold; options the column left deferred stay deferred here.
    Nothing is created on the column either, so an abandoned copy leaves no trace.

    :param col: Column adapter.
    :returns: A private context to mutate and then hand to ``set_context``.
    """
    ctx = col.get_context(create=False)
    if ctx is None:
        return create_local_context()
    values: dict[str, Any] = {}
    for name in _CONTEXT_OPTIONS:
        # Options that are not deferred values at all simply carry their resolved value over
        deferred = getattr(getattr(ctx, f"_{name}", None), "is_deferred", False)
        if deferred:
            values[name] = DEFERRED
        elif name == "callbacks":
            # Entries, not bare callables, so engine restrictions survive the copy
            values[name] = ctx.callback_entries
        else:
            values[name] = getattr(ctx, name)
    return CNotebookContext(scope=ctx.scope, **values)


def _is_valid_molecule(value: Any) -> bool:
    engine = find_molecule_engine(value)
    return engine is not None and engine.is_valid(value)


def _column_engine(mols: Iterable[Any]) -> Engine:
    """The engine of the column's first molecule, or the default engine for an empty column."""
    for mol in mols:
        engine = find_molecule_engine(mol)
        if engine is not None:
            return engine
    return default_engine()


def _is_pattern(value: Any) -> bool:
    if isinstance(value, str):
        return True
    found = engine_for(value)
    return found is not None and found[1] in (ObjectKind.QUERY, ObjectKind.MOLECULE)


def _highlight_query(pattern: Any, engine: Engine) -> tuple[Any, dict[str, Any] | None]:
    """Validate one highlight pattern before it can reach a column context.

    :param pattern: SMARTS string or a query object.
    :param engine: Engine of the column the pattern will highlight.
    :returns: The pattern itself, so strings stay strings and the highlighter compiles them per
        engine, and for a string the query compiled for *engine*, by engine name (else ``None``).
    :raises ValueError: If the pattern cannot be parsed, or is not a valid query.
    """
    if isinstance(pattern, str):
        # The toolkit only prints a parse diagnostic, so the ValueError below is the contract
        with engine.quiet():
            try:
                compiled = engine.from_smarts(pattern)
            except ValueError:
                raise ValueError(f"Invalid SMARTS pattern for highlighting: {pattern!r}") from None
        return pattern, {engine.name: compiled}
    owner = engine_for(pattern)
    if owner is None or not owner[0].is_valid_query(pattern):
        raise ValueError(f"Invalid {type(pattern).__name__} pattern for highlighting")
    return pattern, None


def parse_color(value: Any) -> Color | Palette:
    """Accept any colour or palette spelling (see :func:`~cnotebook.core.helpers.parse_highlight_color`).

    :param value: Colour to interpret.
    :returns: The colour or palette to highlight with.
    :raises ValueError: For strings that are not colours.
    :raises TypeError: For other types.
    """
    return parse_highlight_color(value)


def highlight(
    col: ColumnAdapter, pattern: Any, *, color: Any = None, style: Any = "overlay_default",
    ref: Any = None, method: str | None = None, **align_kwargs: Any,
) -> AlignmentReport | None:
    """Add highlight callbacks for *pattern* to the column context; optionally align.

    The highlights live on the column context, so the molecules keep their own
    coordinates and every render applies the callbacks exactly once.

    :param col: Column adapter.
    :param pattern: SMARTS, a query object, or an iterable of those.
    :param color: Highlight colour or palette; see :func:`parse_color`.
    :param style: Highlight style name or ``OEHighlightStyle`` constant.
    :param ref: Alignment reference forwarded to :func:`align_depictions` when given.
    :param method: Alignment method.
    :param align_kwargs: Extra aligner options.
    :returns: The alignment report when *ref* was given, else ``None``.
    :raises TypeError: For unsupported pattern or style types.
    :raises ValueError: For unparsable patterns and unknown style names.
    """
    if _is_pattern(pattern):
        patterns: list[Any] | None = [pattern]
    elif isinstance(pattern, Iterable):
        patterns = list(pattern)
    else:
        patterns = None
    if patterns is None or not all(_is_pattern(p) for p in patterns):
        raise TypeError(
            "highlight patterns must be SMARTS strings or query objects (OESubSearch, "
            "OEMCSSearch, OEQMol)"
        )

    # Everything that can fail happens before the column is touched, so a rejected pattern,
    # a rejected style or a failed alignment cannot leave half a highlight on the context
    engine = _column_engine(col.molecules())
    queries = [_highlight_query(item, engine) for item in patterns]
    parse_highlight_style(style)
    parsed_color = None if color is None else parse_color(color)
    # Passing the column engine's compiled query keeps creation from parsing the pattern with
    # the default engine, which would import the other toolkit for a single-toolkit column
    callbacks = [
        create_structure_highlighter(query=query, color=parsed_color, style=style, _compiled=compiled)
        for query, compiled in queries
    ]
    report = align_depictions(col, ref, method=method, **align_kwargs) if ref is not None else None

    ctx = _column_context(col)
    for callback in callbacks:
        ctx.add_callback(callback)
    col.set_context(ctx)
    return report


def align_depictions(
    col: ColumnAdapter, ref: Any, method: str | None = None, **kwargs: Any
) -> AlignmentReport:
    """Align copies of the column's molecules to *ref* and commit them.

    :param col: Column adapter.
    :param ref: Molecule, SMARTS, search object, or ``"first"``.
    :param method: Alignment method.
    :param kwargs: Extra aligner options.
    :returns: The report (also stored through ``set_alignment_report``).
    :raises TypeError: If the column holds something other than molecules and ``None``.
    """
    mols = col.molecules()
    report = AlignmentReport(total=len(mols))

    if isinstance(ref, str) and ref == "first":
        first = next((m for m in mols if _is_valid_molecule(m)), None)
        if first is None:
            warn(f"No valid molecule found in column {col.name!r} for depiction alignment")
            col.set_alignment_report(report)
            return report
        first_engine = find_molecule_engine(first)
        assert first_engine is not None
        ref = first_engine.copy(first)

    engine = _column_engine(mols)
    # Alignment is chatty about molecules it cannot match; only real errors are useful here
    with engine.quiet():
        # create_aligner validates the method name itself and raises for anything unknown
        aligner = create_aligner(ref, method=method, **kwargs)  # type: ignore[arg-type]
        out: list[Any] = []
        for position, mol in enumerate(mols):
            if mol is None:
                report.skipped_none += 1
                out.append(None)
                continue
            mol_engine = find_molecule_engine(mol)
            if mol_engine is None:
                raise TypeError(
                    f"Column {col.name!r} holds a {type(mol).__name__} at position {position}, not a molecule"
                )
            # Skipped rows are copied too: the column never hands a caller's molecule back
            copy = mol_engine.copy(mol)
            if not mol_engine.is_valid(mol):
                report.skipped_invalid += 1
                out.append(copy)
                continue
            if aligner(copy):
                report.aligned += 1
            else:
                report.failed.append(position)
            out.append(copy)

    col.replace_molecules(out)
    col.set_alignment_report(report)
    if report.failed:
        warn(
            f"Depiction alignment failed for {len(report.failed)} of {report.total} rows in column "
            f"{col.name!r} (positions {report.failed[:10]})"
        )
    return report


def set_render_options(col: ColumnAdapter, **options: Any) -> None:
    """Apply context options to the column context, creating it if needed.

    :param col: Column adapter.
    :param options: ``CNotebookContext`` attribute names and values.
    :raises TypeError: If an option is not a writable context attribute.
    """
    for name in options:
        attribute = getattr(CNotebookContext, name, None)
        if not isinstance(attribute, property):
            raise TypeError(f"Unknown render option {name!r}")
        if attribute.fset is None:
            raise TypeError(f"Render option {name!r} is read-only")
    # Values are applied to a private copy, so a rejected one leaves the column neither
    # half-updated nor holding a context it did not have before
    ctx = _detached_context(col)
    for name, value in options.items():
        setattr(ctx, name, value)
    col.set_context(ctx)


def reset_depictions(col: ColumnAdapter) -> None:
    """Remove the column context entirely.

    :param col: Column adapter.
    """
    col.clear_context()


def clear_formatting_rules(col: ColumnAdapter) -> None:
    """Drop the column's callbacks, keeping other options.

    :param col: Column adapter.
    """
    ctx = col.get_context(create=False)
    if ctx is not None:
        ctx.reset_callbacks()
        col.set_context(ctx)


def recalculate_depiction_coordinates(
    col: ColumnAdapter, *, clear_coords: bool = True, add_depiction_hydrogens: bool = True,
    perceive_bond_stereo: bool = True, suppress_explicit_hydrogens: bool = True,
    orientation: Any = Orientation.DEFAULT,
) -> None:
    """Recompute 2D coordinates on copies and commit them.

    :param col: Column adapter.
    :param clear_coords: Discard existing 2D coordinates.
    :param add_depiction_hydrogens: Add explicit depiction hydrogens.
    :param perceive_bond_stereo: Perceive wedge/hash bond stereo.
    :param suppress_explicit_hydrogens: Suppress explicit hydrogens.
    :param orientation: Preferred 2D orientation: an ``Orientation``, its name, or an
        ``oedepict.OEDepictOrientation_`` constant.
    """
    options = PrepareOptions(
        clear_coords=clear_coords,
        orientation=Orientation.parse(orientation),
        add_depiction_hydrogens=add_depiction_hydrogens,
        perceive_bond_stereo=perceive_bond_stereo,
        suppress_hydrogens=suppress_explicit_hydrogens,
        # 4.x prepared multi-conformer molecules in place of their own type; keep that
        preserve_type=True,
    )
    out: list[Any] = []
    for mol in col.molecules():
        engine = find_molecule_engine(mol)
        out.append(engine.prepare_2d(mol, options) if engine is not None else mol)
    col.replace_molecules(out)


def _parse_patterns(value: Any, engine: Engine) -> list[Any]:
    """Turn a cell value into compiled queries for *engine* (invalid entries are dropped).

    :param value: Delimited SMARTS, a query object, an iterable of those, or ``None``.
    :param engine: Engine of the row's molecule.
    :returns: The usable queries.
    :raises MixedToolkitError: If *value* holds a query object of another toolkit.
    """
    if value is None:
        return []
    if isinstance(value, str):
        found: list[Any] = []
        with engine.quiet():
            for pattern in SMARTS_DELIMITER_RE.split(value):
                if not pattern:
                    continue
                try:
                    found.append(engine.from_smarts(pattern))
                except ValueError:
                    continue
        return found
    owner = engine_for(value)
    if owner is not None and owner[1] is ObjectKind.QUERY:
        if owner[0] is not engine:
            raise MixedToolkitError(f"A {owner[0].name} query cannot highlight {engine.name} molecules")
        return [value] if engine.is_valid_query(value) else []
    if isinstance(value, Iterable):
        collected: list[Any] = []
        for item in value:
            collected.extend(_parse_patterns(item, engine))
        return collected
    warn(f"Do not know how to highlight using: {type(value).__name__}")
    return []


def build_highlight_column(
    mols: list[Any], patterns: list[Any], *, colors: list[Any] | None = None,
    style: Any = "overlay_default", ctx: CNotebookContext,
) -> list[Depiction | None]:
    """Depict each molecule with its row's patterns highlighted.

    The depictions carry their highlights as display rules and are built without *ctx*'s
    callbacks: the formatters apply the display column's callbacks at render time.

    :param mols: Molecules (``None``/invalid rows yield ``None``).
    :param patterns: Per-row patterns (delimited SMARTS, query objects, iterables, or ``None``).
    :param colors: Optional per-row colours; ``None`` entries use the style's ``highlight_palette``.
    :param style: Highlight style.
    :param ctx: Render context for the displays.
    :returns: Depictions aligned with *mols*.
    :raises MixedToolkitError: If a pattern is a query object of another toolkit than its molecule.
    """
    parsed_style = parse_highlight_style(style)
    drawn_with = ctx.resolved_style
    result: list[Depiction | None] = []
    for position, mol in enumerate(mols):
        if not _is_valid_molecule(mol):
            result.append(None)
            continue

        base = make_depiction(mol, ctx=ctx, apply_callbacks=False)
        engine = base.engine
        color = (
            parse_color(colors[position])
            if colors is not None and colors[position] is not None
            else drawn_with.highlight_palette
        )
        rules: list[DisplayRule] = []
        for query in _parse_patterns(patterns[position], engine):
            matches = tuple(engine.substructure_matches(base.mol, query, unique=True))
            # A single colour cannot drive the overlay highlighter, so those rows fall back
            if parsed_style is HighlightStyle.OVERLAY_BALL_AND_STICK and isinstance(color, Palette):
                rules.append(HighlightOverlay(matches=matches, palette=color))
                continue
            single = color if isinstance(color, Color) else (color[0] if len(color) else drawn_with.highlight_color)
            rule_style = (
                HighlightStyle.BALL_AND_STICK
                if parsed_style is HighlightStyle.OVERLAY_BALL_AND_STICK
                else parsed_style
            )
            rules.append(Highlight(matches=matches, color=single, style=rule_style))
        result.append(Depiction(engine, base.mol, ctx, rules=tuple(rules), apply_callbacks=False))
    return result


def _append_skipped_row(result: SimilarityResult) -> None:
    """Pad every list of *result* with a ``None`` for a row that has no similarity."""
    result.tanimotos.append(None)
    result.reference.append(None)
    result.target.append(None)


def _bond_colors(
    counts: Mapping[tuple[int, int], int], maxvalue: int, all_bonds: Iterable[tuple[int, int]],
) -> BondColors:
    """Colour every bond of a molecule by its overlap count.

    The engines report only bonds that take part in a shared feature, but 4.x drew every bond,
    scoring the rest as zero (the "no overlap" colour), so the zeros are filled in here.
    """
    # overlap_gradient reproduces OELinearColorGradient exactly, so OpenEye output is unchanged
    gradient = overlap_gradient(maxvalue)
    full = {key: 0 for key in all_bonds}
    full.update(counts)
    return BondColors(colors={key: gradient.color_at(count) for key, count in full.items()})


def _all_bonds(engine: Engine, mol: Any) -> tuple[tuple[int, int], ...]:
    return engine.induced_bonds(mol, range(engine.num_atoms(mol)))


def fingerprint_similarity(
    mols: list[Any], ref: Any, *, fptype: str | None = None, num_bits: int = 4096,
    min_distance: int = 0, max_distance: int = 4, atom_type: str | int | None = None,
    bond_type: str | int | None = None, ctx: CNotebookContext,
) -> SimilarityResult:
    """Tanimoto and overlap-coloured depictions of each molecule against *ref*.

    Overlap colouring needs a fingerprint whose bits can be traced back to bonds. Some types
    cannot (``lingo`` on OpenEye), an atom-only configuration (``max_distance=0``) scores no
    bond, and rows whose overlap is empty have nothing to colour: each of those rows still
    gets its Tanimoto and a plain depiction, and each case is reported once as a warning.

    :param mols: Molecules; ``None``/invalid rows produce ``None`` entries.
    :param ref: Reference molecule; the first valid molecule when ``None``.
    :param fptype: Fingerprint type ("path", "tree", "circular", "maccs" or "lingo"), or
        ``None`` for the engine default (``tree`` on OpenEye, ``path`` on RDKit).
    :param num_bits: Number of bits in the fingerprint.
    :param min_distance: Minimum distance/radius for path/circular/tree fingerprints.
    :param max_distance: Maximum distance/radius for path/circular/tree fingerprints.
    :param atom_type: Fingerprint atom types (``OEFPAtomType_`` bitmask or delimited names);
        ``None`` for the engine default.
    :param bond_type: Fingerprint bond types (``OEFPBondType_`` bitmask or delimited names);
        ``None`` for the engine default.
    :param ctx: Render context for the displays.
    :returns: :class:`SimilarityResult` aligned with *mols*.
    :raises TypeError: If *ref* is not a molecule.
    :raises MixedToolkitError: If a row's molecule belongs to another toolkit than *ref*.
    """
    empty = SimilarityResult([None] * len(mols), [None] * len(mols), [None] * len(mols))
    if ref is None:
        ref = next((m for m in mols if _is_valid_molecule(m)), None)
        if ref is None:
            warn("No valid reference molecule available for fingerprint similarity")
            return empty
    engine = find_molecule_engine(ref)
    if engine is None:
        raise TypeError(f"The fingerprint reference must be a molecule, not {type(ref).__name__}")
    if not engine.is_valid(ref):
        warn("Reference molecule is not valid")
        return empty

    spec = FingerprintSpec(
        type=fptype, num_bits=num_bits, min_distance=min_distance, max_distance=max_distance,
        atom_type=atom_type, bond_type=bond_type,
    ).resolved(engine.name)
    ref_fp = engine.fingerprint(ref, spec)
    if ref_fp is None:
        warn("Fingerprint from reference molecule is invalid")
        return empty

    # Colouring a bond from a fingerprint that cannot be attributed to bonds would invent a
    # picture the score does not support, so those depictions are left plain
    attributable = engine.fingerprint_overlap_detail(ref, ref, spec) is not None
    if not attributable:
        warn(
            f"Fingerprint type {spec.type!r} has no per-bond attribution, so the similarity "
            "depictions are neither aligned nor overlap-coloured"
        )

    result = SimilarityResult([], [], [])
    without_overlap = 0
    without_bond_scores = 0
    for mol in mols:
        if not _is_valid_molecule(mol):
            _append_skipped_row(result)
            continue
        mol_engine = find_molecule_engine(mol)
        if mol_engine is not engine:
            assert mol_engine is not None
            raise MixedToolkitError(
                f"fingerprint_similarity cannot compare a reference molecule from {engine.name} with "
                f"molecules from {mol_engine.name}"
            )

        # Both molecules are copied: they are prepared and then owned by their depictions
        target_mol = engine.copy(mol)
        ref_mol = engine.copy(ref)
        target_fp = engine.fingerprint(target_mol, spec)
        if target_fp is None:
            _append_skipped_row(result)
            continue
        tanimoto = engine.tanimoto(ref_fp, target_fp)
        result.tanimotos.append(tanimoto)

        target_rule: BondColors | None = None
        ref_rule: BondColors | None = None
        if attributable:
            detail = engine.fingerprint_overlap_detail(ref_mol, target_mol, spec)
            target_counts = dict(detail.mol_bonds) if detail is not None else {}
            ref_counts = dict(detail.ref_bonds) if detail is not None else {}
            maxvalue = max([*target_counts.values(), *ref_counts.values()], default=0)
            if maxvalue == 0:
                # An all-zero score would draw every bond as "no overlap". A pair sharing no
                # bit has no overlap at all; a pair that shares bits but scores no bond only
                # overlaps on atoms. Both are counted and reported once below.
                if tanimoto == 0.0:
                    without_overlap += 1
                else:
                    without_bond_scores += 1
            else:
                target_rule = _bond_colors(target_counts, maxvalue, _all_bonds(engine, target_mol))
                ref_rule = _bond_colors(ref_counts, maxvalue, _all_bonds(engine, ref_mol))

        ref_prepared = prepare_depiction_copy(ref_mol, clear_coords=False)
        target_prepared = prepare_depiction_copy(target_mol, clear_coords=False)
        if target_rule is not None:
            # The alignment is implicit here, so an engine without a fingerprint aligner falls
            # back to MCS, as create_aligner does for a molecule reference
            if Capability.FINGERPRINT_ALIGNER in engine.capabilities:
                engine.align_to_fingerprint(target_prepared, ref_prepared, spec, 0.0)
            else:
                engine.align_to_mcs(target_prepared, ref_prepared, _SIMILARITY_MCS)

        # Depictions are built without context callbacks; the formatters apply those per render
        result.reference.append(Depiction(
            engine, ref_prepared, ctx, rules=(ref_rule,) if ref_rule else (), apply_callbacks=False,
        ))
        result.target.append(Depiction(
            engine, target_prepared, ctx, rules=(target_rule,) if target_rule else (), apply_callbacks=False,
        ))

    if without_overlap:
        warn(
            f"Fingerprint overlap was empty for {without_overlap} of {len(mols)} rows, so those "
            "depictions are neither aligned nor overlap-coloured"
        )
    if without_bond_scores:
        warn(
            f"Fingerprint type {spec.type!r} produced no per-bond attribution for "
            f"{without_bond_scores} of {len(mols)} rows, so those depictions are neither aligned "
            "nor overlap-coloured"
        )
    return result
