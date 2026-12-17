import logging
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, TypeAlias

from cnotebook.core.context import DEFERRED, CNotebookContext, cnotebook_context
from cnotebook.core.errors import EngineUnavailableError, MixedToolkitError, warn, warn_once
from cnotebook.core.render import Depiction, make_depiction
from cnotebook.core.types import (
    LIGHT_BLUE,
    Color,
    DisplayRule,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    ObjectKind,
    Palette,
)
from cnotebook.engines import Engine, available_engines, default_engine, engine_for, find_molecule_engine, get_engine
from cnotebook.styles import Style

log = logging.getLogger("cnotebook")


def escape_html(val):
    """
    Perform the same HTML escaping done by Pandas for displaying in Notebooks
    :param val: Value to escape
    :return: Escaped value (if val was a string)
    """
    if isinstance(val, str):
        return val.replace("&", r"&amp;").replace("<", r"&lt;").replace(">", r"&gt;")
    return val


def escape_brackets(val):
    """
    Escapes only HTML brackets
    :param val: Value to escape
    :return: Escaped value (if string)
    """
    if isinstance(val, str):
        return val.replace("<", r"&lt;").replace(">", r"&gt;")
    return val


# Remove conformer identifier from compound ID
CONFORMER_ID_REGEX = re.compile(r'(.*?)_\d+$')


def remove_omega_conformer_id(val):
    """
    Remove the conformer ID from a compound identifier
    :param val: Value
    :return: Processed value
    """
    if isinstance(val, str):
        m = re.search(CONFORMER_ID_REGEX, val)
        if m is not None:
            return m.group(1)
    return val


# 4.x names kept for callers that annotate with them; OpenEye colour objects are parsed into these
HighlightColors: TypeAlias = Color | Palette


def parse_highlight_color(value: Any) -> Color | Palette:
    """Read a highlight colour or palette from any accepted spelling.

    :param value: A ``Color`` or ``Palette``, a colour string, an ``(r, g, b[, a])`` tuple, an
        OpenEye ``OEColor`` or ``OEColorIter``, or a sequence of colour values.
    :returns: A single colour or a palette.
    :raises ValueError: For a string or tuple that is not a colour.
    :raises TypeError: For any other type.
    """
    if isinstance(value, (Color, Palette)):
        return value
    if isinstance(value, str) or hasattr(value, "GetR"):
        return Color.parse(value)
    if isinstance(value, tuple) and value and all(
        isinstance(part, int) and not isinstance(part, bool) for part in value
    ):
        return Color.parse(value)
    if isinstance(value, Iterable):
        return Palette.parse(value)
    raise TypeError(f"Unsupported color type {type(value).__name__}")


def parse_highlight_style(style: Any) -> HighlightStyle:
    """Read a highlight style, keeping the 4.x error types.

    :param style: A ``HighlightStyle``, one of its names, ``"overlay_default"``, or an
        ``oedepict.OEHighlightStyle_`` constant.
    :returns: The style.
    :raises ValueError: For an unknown name or constant.
    :raises TypeError: For values that are neither a name nor a constant.
    """
    if isinstance(style, HighlightStyle):
        return style
    if isinstance(style, bool) or not isinstance(style, (str, int)):
        raise TypeError(
            "Highlight style must be a style name or an OEHighlightStyle constant "
            f"(got {type(style).__name__})"
        )
    try:
        return HighlightStyle.parse(style)
    except ValueError:
        names = ", ".join(member.value for member in HighlightStyle)
        raise ValueError(
            f"Unknown highlight style {style!r} (valid: {names}, overlay_default, or an "
            "oedepict.OEHighlightStyle_ constant)"
        ) from None


class StructureHighlighter:
    """Display callback that highlights a query's matches on either engine's displays.

    A SMARTS string is compiled once per engine and cached, so one highlighter serves a
    notebook that mixes toolkits. A toolkit query object only matches molecules of its own
    toolkit, so the highlighter records that engine in ``cnotebook_engine``, which
    ``CNotebookContext.add_callback`` and the ``callbacks`` setter read.

    :param query: SMARTS string or a query object of one toolkit.
    :param color: Single colour, or a palette (cycled by the overlay style); ``None`` takes
        the ``highlight_palette`` of the style the display was drawn with.
    :param style: Highlight style.
    :param _compiled: Internal. Queries a caller already compiled from the string *query*, by
        engine name; given, creation parses nothing, so a column that validated the pattern with
        its own engine does not import the default toolkit.
    :raises TypeError: If *query* is neither a string nor a query object.
    """

    def __init__(
            self,
            query: Any,
            color: Color | Palette | None,
            style: HighlightStyle,
            *,
            _compiled: Mapping[str, Any] | None = None,
    ) -> None:
        self.query = query
        self.color = color
        self.style = style
        self._compiled: dict[str, Any] = {}
        # Engines whose parse of the string pattern already failed, so a render does not retry it
        self._rejected: set[str] = set()
        self.cnotebook_engine: str | None = None
        if isinstance(query, str):
            if _compiled:
                self._compiled.update(_compiled)
            else:
                self._compile_at_creation(query)
        else:
            found = engine_for(query)
            if found is None or found[1] not in (ObjectKind.QUERY, ObjectKind.MOLECULE):
                raise TypeError(
                    f"Cannot create structure highlighter with object pattern of type {type(query).__name__}"
                )
            self.cnotebook_engine = found[0].name
            self._compiled[found[0].name] = query

    def _compile_at_creation(self, query: str) -> None:
        """Fail fast on a SMARTS string that no available engine parses.

        The default engine is tried first so a valid pattern imports only that toolkit. Another
        engine is tried only when the default rejects the pattern, because a column of the other
        toolkit's molecules may still use it. With no engine available, parsing waits for render time.
        """
        try:
            first = default_engine()
        except EngineUnavailableError:
            return
        default_error: ValueError | None = None
        names = [first.name, *(name for name in available_engines() if name != first.name)]
        for name in names:
            try:
                engine = first if name == first.name else get_engine(name)
            except EngineUnavailableError:
                continue
            try:
                with engine.quiet():
                    self._compiled[engine.name] = engine.from_smarts(query)
                break
            except ValueError as error:
                self._rejected.add(engine.name)
                if default_error is None:
                    default_error = error
        if default_error is not None and not self._compiled:
            raise default_error

    def _query_for(self, engine: Engine) -> Any | None:
        """The query compiled for *engine*, or ``None`` when it cannot compile a pattern another engine did."""
        compiled = self._compiled.get(engine.name)
        if compiled is None:
            if self.cnotebook_engine is not None:
                raise MixedToolkitError(
                    f"This highlighter's query belongs to {self.cnotebook_engine} and cannot "
                    f"match {engine.name} molecules"
                )
            if engine.name in self._rejected:
                self._warn_rejected(engine)
                return None
            try:
                with engine.quiet():
                    compiled = self._compiled[engine.name] = engine.from_smarts(self.query)
            except ValueError:
                if not self._compiled:
                    raise
                self._rejected.add(engine.name)
                self._warn_rejected(engine)
                return None
        return compiled

    def _warn_rejected(self, engine: Engine) -> None:
        """Warn once per engine and pattern that *engine* cannot parse the pattern."""
        warn_once(
            f"highlighter-smarts-{engine.name}-{self.query}",
            f"The pattern {self.query!r} does not parse with the {engine.name} engine "
            "and was not highlighted",
        )

    def rule_for(self, engine: Engine, mol: Any, style: Style | None = None) -> DisplayRule:
        """Build the display rule for *mol*'s matches.

        :param engine: Engine that owns *mol*.
        :param mol: Molecule shown by the display being highlighted.
        :param style: Style of that display, which supplies the colours when the highlighter
            has none; ``None`` uses the current context's style.
        :returns: A ``HighlightOverlay`` for the overlay style with a palette, otherwise a
            ``Highlight`` with one colour.
        """
        query = self._query_for(engine)
        matches = () if query is None else tuple(engine.substructure_matches(mol, query, unique=True))
        color = self.color
        if color is None:
            color = (style if style is not None else cnotebook_context.get().resolved_style).highlight_palette
        if isinstance(color, Palette):
            if self.style is HighlightStyle.OVERLAY_BALL_AND_STICK:
                return HighlightOverlay(matches=matches, palette=color)
            color = color[0] if len(color) else LIGHT_BLUE
        return Highlight(matches=matches, color=color, style=self.style)

    def __call__(self, display: Any) -> None:
        found = engine_for(display)
        if found is None:
            raise TypeError(f"Cannot highlight a {type(display).__name__}")
        engine = found[0]
        if self._query_for(engine) is None:
            return
        # Only a highlighter without its own colours needs the display's style, and
        # third-party engines may not provide one
        display_style = getattr(engine, "display_style", None)
        style = display_style(display) if self.color is None and display_style is not None else None
        engine.apply_rule(display, self.rule_for(engine, engine.display_molecule(display), style))


def create_structure_highlighter(
        query: Any,
        color: Any = None,
        style: Any = "overlay_default",
        *,
        _compiled: Mapping[str, Any] | None = None,
) -> StructureHighlighter:
    """Create a callback that highlights SMARTS or query matches on a native display.

    :param query: SMARTS string, or a query object (``oechem.OESubSearch``,
        ``oechem.OEMCSSearch``, ``oechem.OEQMol``); a query object restricts the callback
        to its toolkit.
    :param color: Highlight colour or palette, in any form :func:`parse_highlight_color`
        accepts. Defaults to the ``highlight_palette`` of the style each display is drawn with.
    :param style: Highlight style in any form :func:`parse_highlight_style` accepts.
        Defaults to ``"overlay_default"`` (overlay ball-and-stick).
    :returns: The highlighter, usable with ``ctx.add_callback`` or ``ctx.callbacks``.
    :raises TypeError: For an unsupported query, colour or style type.
    :raises ValueError: For a SMARTS string that no available engine parses.
    """
    # _compiled is internal: column highlighting passes the query it compiled with the column
    # engine (see StructureHighlighter)
    parsed_color = None if color is None else parse_highlight_color(color)
    parsed_style = parse_highlight_style(style)
    if parsed_style is HighlightStyle.OVERLAY_BALL_AND_STICK and isinstance(parsed_color, Color):
        warn("Overlay coloring is not compatible with a single color. Falling back to standard highlighting")
        parsed_style = HighlightStyle.BALL_AND_STICK
    return StructureHighlighter(query, parsed_color, parsed_style, _compiled=_compiled)


def _default_highlight_context() -> CNotebookContext:
    """Context equal to OpenEye's ``OE2DMolDisplayOptions()`` defaults.

    4.x built ``highlight_smarts`` displays from those defaults when no options were given;
    as a context, either engine can build them. The style is deferred, so the configured
    style applies.
    """
    return CNotebookContext(
        width=0, height=0, min_width=None, min_height=None, max_width=None, max_height=None,
        auto_scale=True, atom_label_font_scale=1.0, title_font_scale=1.0,
        bond_width_scaling=False, title=True, style=DEFERRED, scope="local",
    )


def _per_pattern(value: Any, count: int, parse: Callable[[Any], Any], what: str) -> list[Any]:
    """Expand a single value to *count* copies, or check a per-pattern sequence."""
    try:
        return [parse(value)] * count
    except (TypeError, ValueError):
        # Only an iterable can be a per-pattern sequence; anything else keeps its own error
        if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
            raise
    items = [parse(item) for item in value]
    if len(items) != count:
        raise ValueError(
            f"Length of {what} sequence ({len(items)}) must match length of smarts sequence ({count})"
        )
    return items


def highlight_smarts(
    mol: Any,
    smarts: str | Sequence[str],
    color: Any = LIGHT_BLUE,
    style: Any = HighlightStyle.STICK,
    opts: Any = None,
) -> Any:
    """Highlight SMARTS patterns on a depiction copy of *mol* and return its native display.

    *mol* is never modified (4.x prepared it in place).

    :param mol: Molecule of either engine.
    :param smarts: SMARTS pattern or sequence of patterns.
    :param color: Colour, or one colour per pattern.
    :param style: Highlight style, or one style per pattern.
    :param opts: OpenEye ``OE2DMolDisplayOptions`` for an OpenEye molecule; ``None`` uses
        OpenEye's default display options.
    :returns: The native display (``OE2DMolDisplay`` for OpenEye molecules).
    :raises TypeError: If *mol* is not a molecule.
    :raises ValueError: If a colour or style sequence does not match the pattern count.

    Example::

        disp = cnotebook.highlight_smarts(mol, ["ncn", "c1ccccc1"], color=["#a0a0ff", "#ff00ff"])
    """
    engine = find_molecule_engine(mol)
    if engine is None:
        raise TypeError(f"highlight_smarts needs a molecule, not {type(mol).__name__}")
    patterns = [smarts] if isinstance(smarts, str) else list(smarts)
    colors = _per_pattern(color, len(patterns), Color.parse, "color")
    styles = _per_pattern(style, len(patterns), parse_highlight_style, "style")

    ctx = _default_highlight_context()
    base = make_depiction(mol, ctx=ctx, apply_callbacks=False)
    rules: list[DisplayRule] = []
    for pattern, rule_color, rule_style in zip(patterns, colors, styles):
        with engine.quiet():
            try:
                query = engine.from_smarts(pattern)
            except ValueError:
                warn(f"Invalid SMARTS pattern {pattern!r} was not highlighted")
                continue
        matches = tuple(engine.substructure_matches(base.mol, query, unique=True))
        rules.append(Highlight(matches=matches, color=rule_color, style=rule_style))

    if opts is None:
        return Depiction(engine, base.mol, ctx, rules=tuple(rules), apply_callbacks=False).display
    # A native options object exists only for its own toolkit, so this branch is OpenEye's
    from cnotebook.engines.openeye.compat import display_from_options

    display = display_from_options(base.mol, opts)
    for rule in rules:
        engine.apply_rule(display, rule)
    return display
