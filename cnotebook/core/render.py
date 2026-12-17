"""Engine-neutral rendering: depictions, placeholders, HTML and image bytes (spec A6).

The 4.x OpenEye names (``oemol_to_image`` and the rest) stay as thin wrappers. Those that take
or return ``OEImage`` objects import their helpers from ``cnotebook.engines.openeye`` when
called, so importing this module imports no toolkit.
"""

from __future__ import annotations

import base64
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from cnotebook.core.context import (
    CNotebookContext,
    cnotebook_context,
    pass_cnotebook_context,
)
from cnotebook.core.errors import EngineCapabilityError
from cnotebook.core.types import DisplayRule, ObjectKind, RenderedImage
from cnotebook.core.vocabulary import IMAGE_FORMATS
from cnotebook.engines import default_engine, engine_for, get_engine, molecule_engine, toolkit_of

# A runtime import (not TYPE_CHECKING) so Sphinx autodoc can resolve the annotations that name these.
from cnotebook.engines.base import Canvas, Capability, Engine, PrepareOptions

log = logging.getLogger("cnotebook")

PlaceholderKind = Literal["empty", "invalid", "exceeds", "apo"]


def _resolve(ctx: CNotebookContext | None) -> CNotebookContext:
    """*ctx*, or a copy of the current global context, as ``pass_cnotebook_context`` gives."""
    return ctx if ctx is not None else cnotebook_context.get().copy()


def run_callbacks(engine: Engine, display: Any, ctx: CNotebookContext) -> None:
    """Apply the context callbacks registered for *engine*, or for every engine, to *display*.

    :param engine: Engine that owns *display*.
    :param display: Native display the callbacks receive.
    :param ctx: Context whose callback entries are applied, in registration order.
    """
    for entry in ctx.callback_entries:
        if entry.engine in (None, engine.name):
            entry.func(display)


@dataclass(eq=False)
class Depiction:
    """A depiction-ready molecule copy, its display rules and the display built from them.

    The display is built on first access to :attr:`display` and cached, so code that
    annotates ``depiction.display`` before rendering annotates the display that is drawn.
    Until then, each render draws a fresh target built from the rules alone
    (:meth:`Engine.render_target`) and runs the callbacks on it, so every render applies
    them exactly once to the display that is drawn.

    :param engine: Engine that owns ``mol``.
    :param mol: The prepared copy; never the caller's molecule.
    :param ctx: Context the display is built with.
    :param rules: Display rules applied in order after the display is built.
    :param apply_callbacks: Run the context's callbacks for this engine after the rules.
        ``False`` for sizing passes and for formatters that apply callbacks themselves.
    """

    engine: Engine
    mol: Any
    ctx: CNotebookContext
    rules: tuple[DisplayRule, ...] = ()
    apply_callbacks: bool = True
    _display: Any = field(default=None, init=False, repr=False)
    _ruled: Any = field(default=None, init=False, repr=False)

    @classmethod
    def from_display(cls, engine: Engine, mol: Any, display: Any, ctx: CNotebookContext) -> Depiction:
        """Wrap a display built elsewhere; no rules or callbacks are applied to it.

        :param engine: Engine that built *display*.
        :param mol: The molecule copy *display* shows; the display keeps it alive.
        :param display: Native display.
        :param ctx: Context used when rendering.
        """
        depiction = cls(engine, mol, ctx, apply_callbacks=False)
        display._cnotebook_owner = mol
        depiction._display = display
        return depiction

    def _build(self) -> Any:
        display = self.engine.make_display(self, self.ctx, self.ctx.resolved_style)
        for rule in self.rules:
            self.engine.apply_rule(display, rule)
        return display

    def _run_callbacks(self, display: Any) -> None:
        if self.apply_callbacks:
            run_callbacks(self.engine, display, self.ctx)

    @property
    def display(self) -> Any:
        """The native display, built once: rules first, then this engine's callbacks."""
        if self._display is None:
            display = self._build()
            self._run_callbacks(display)
            self._display = display
        return self._display

    def drawn_display(self, ctx: CNotebookContext | None = None) -> Any:
        """The display :meth:`render` draws for *ctx*, callbacks applied.

        Once :attr:`display` has been built, that display, as its holder left it; before
        that, a new render target of the rules-only display with the callbacks run on it.

        :param ctx: Render context; the depiction's own when ``None``.
        """
        if self._display is not None:
            return self._display
        if self._ruled is None:
            self._ruled = self._build()
        target = self.engine.render_target(self._ruled, self.ctx if ctx is None else ctx)
        self._run_callbacks(target)
        return target

    def render(self, ctx: CNotebookContext | None = None) -> RenderedImage:
        """Render the display; PNG is oversampled by the context's ``device_pixel_ratio``.

        :param ctx: Render context; the depiction's own when ``None``.
        """
        resolved = self.ctx if ctx is None else ctx
        return self.engine.render_display(self.drawn_display(resolved), resolved)

    render_image = render

    def to_html(self, ctx: CNotebookContext | None = None) -> str:
        """Render to an HTML image tag sized from the display's logical size.

        :param ctx: Render context; the depiction's own when ``None``.
        """
        resolved = self.ctx if ctx is None else ctx
        image = self.render(resolved)
        return image_to_html(image, ctx=resolved, logical_width=image.logical_width,
                             logical_height=image.logical_height)


def prepare_depiction_copy(mol: Any, *, clear_coords: bool | None = None) -> Any:
    """Return a copy of *mol* with 2D depiction coordinates; *mol* is never modified.

    :param mol: Source molecule (concrete or query) of any installed engine.
    :param clear_coords: Recompute coordinates when ``True``; keep existing ones when
        ``False``; ``None`` keeps them only when the source already has 2D coordinates.
    :returns: The prepared copy.
    :raises TypeError: When *mol* is not a molecule.
    """
    return molecule_engine(mol).prepare_2d(mol, PrepareOptions(clear_coords=clear_coords))


def make_depiction(mol: Any, *, ctx: CNotebookContext, rules: Sequence[DisplayRule] = (),
                   apply_callbacks: bool = True) -> Depiction:
    """Prepare a copy of *mol* for depiction with *ctx*.

    :param mol: Source molecule of any installed engine.
    :param ctx: Render context.
    :param rules: Display rules, applied in order when the display is built.
    :param apply_callbacks: Whether the context's callbacks run on the display.
    :returns: The depiction; its display is built on first use.
    :raises TypeError: When *mol* is not a molecule.
    """
    return _depiction_on(molecule_engine(mol), mol, ctx, rules, apply_callbacks)


def _depiction_on(engine: Engine, mol: Any, ctx: CNotebookContext, rules: Sequence[DisplayRule],
                  apply_callbacks: bool) -> Depiction:
    """:func:`make_depiction` on a given engine; the 4.x ``oe*`` names pass the OpenEye engine."""
    return Depiction(engine, engine.prepare_2d(mol), ctx, tuple(rules), apply_callbacks)


def placeholder_size(ctx: CNotebookContext) -> tuple[int, int]:
    """Canvas size for placeholder images.

    :param ctx: Render context.
    :returns: ``(width, height)`` in pixels, each at least 1, defaulting to 200 when the
        context has no minimum.
    """
    width = int(ctx.min_width) if ctx.min_width else 200
    height = int(ctx.min_height) if ctx.min_height else 200
    return max(1, width), max(1, height)


def _draw_placeholder(canvas: Canvas, kind: str, ctx: CNotebookContext, title: str = "") -> None:
    """Draw the placeholder text for *kind* on *canvas*, sized and coloured by the context's style.

    :param canvas: Any engine's canvas.
    :param kind: ``"empty"``, ``"invalid"``, ``"exceeds"`` or ``"apo"``.
    :param ctx: Render context; ``ctx.title`` decides whether *title* is drawn.
    :param title: Molecule title for the ``"exceeds"`` placeholder.
    :raises ValueError: For an unknown kind.
    """
    style = ctx.resolved_style
    size = style.placeholder_font_size
    colors = style.placeholder_colors
    cx, cy = canvas.width / 2, canvas.height / 2
    if kind == "empty":
        canvas.draw_text(cx, cy, "Empty Molecule", size=size, color=colors["empty"])
    elif kind == "invalid":
        canvas.draw_text(cx, cy, "Invalid Molecule", size=size, color=colors["invalid"])
    elif kind == "exceeds":
        canvas.draw_text(cx, cy - 10, "Exceeds Max Heavy Atoms", size=size, color=colors["exceeds"])
        canvas.draw_text(cx, cy + 10, "for Rendering", size=size, color=colors["exceeds"])
        if ctx.title and title:
            canvas.draw_text(cx, cy + 35, title, size=size, color=colors["title"])
    elif kind == "apo":
        canvas.draw_text(canvas.width - 4, canvas.height - 4, "OEDesignUnit", size=size,
                         color=colors["design_unit_label"], align="right", bold=True)
        canvas.draw_text(cx, cy, "Apo DesignUnit", size=size, color=colors["apo"], bold=True)
    else:
        raise ValueError(f"unknown placeholder kind {kind!r} (valid: empty, invalid, exceeds, apo)")


def placeholder_image(kind: PlaceholderKind, *, ctx: CNotebookContext, engine: Engine | None = None,
                      title: str = "") -> RenderedImage:
    """A placeholder image at :func:`placeholder_size`, not oversampled.

    :param kind: ``"empty"``, ``"invalid"``, ``"exceeds"`` or ``"apo"``.
    :param ctx: Render context.
    :param engine: Engine that draws it; the default engine when ``None``.
    :param title: Molecule title for ``"exceeds"``.
    """
    engine = engine if engine is not None else default_engine()
    width, height = placeholder_size(ctx)
    canvas = engine.canvas(width, height, ctx.image_format)
    _draw_placeholder(canvas, kind, ctx, title)
    return canvas.finish()


def _exceeds(engine: Engine, mol: Any, ctx: CNotebookContext) -> bool:
    return ctx.max_heavy_atoms is not None and engine.heavy_atom_count(mol) > ctx.max_heavy_atoms


def molecule_image(mol: Any, *, ctx: CNotebookContext) -> RenderedImage:
    """Render a molecule, or the placeholder for an empty, invalid or over-limit one.

    :raises TypeError: When *mol* is not a molecule.
    """
    return _molecule_image_on(molecule_engine(mol), mol, ctx)


def _molecule_image_on(engine: Engine, mol: Any, ctx: CNotebookContext) -> RenderedImage:
    """:func:`molecule_image` on a given engine."""
    if not engine.is_valid(mol):
        return placeholder_image("empty" if engine.num_atoms(mol) == 0 else "invalid", ctx=ctx, engine=engine)
    if _exceeds(engine, mol, ctx):
        return placeholder_image("exceeds", ctx=ctx, engine=engine, title=engine.title(mol))
    return _depiction_on(engine, mol, ctx, (), True).render(ctx)


def design_unit_image(du: Any, *, ctx: CNotebookContext) -> RenderedImage:
    """Render a design unit's ligand with its label, or the apo or exceeds placeholder.

    :raises TypeError: When *du* is not a design unit.
    :raises EngineCapabilityError: When *du*'s engine has no design units.
    """
    found = engine_for(du)
    # The kind is checked first so that any non-design-unit gets the same TypeError,
    # whichever engine owns it.
    if found is None or found[1] is not ObjectKind.DESIGN_UNIT:
        raise TypeError(f"expected a design unit, got {type(du).__name__}")
    engine = found[0]
    if Capability.DESIGN_UNITS not in engine.capabilities:
        raise EngineCapabilityError("design units", engine.name)
    from cnotebook.engines.openeye.design_units import design_unit_image as _openeye_design_unit_image

    return _openeye_design_unit_image(du, ctx=ctx)


########################################################################################################################
# HTML
########################################################################################################################

def create_img_tag(
        width: float,
        height: float,
        image_mime_type: str,
        image_bytes: bytes,
        wrap_svg: bool = True,
        explicit_height: bool = False

) -> str:
    """
    Create the <img> HTML tag for rendering image bytes. This could be either plain text (in the case of SVG) or base64
    encoded (in binary format cases).
    :param width: Image width
    :param height: Image height
    :param image_mime_type: Image MIME type
    :param image_bytes: Image bytes
    :param wrap_svg: Wrap SVG in a specifically sized <div> tag for maximum control of size
    :param explicit_height: Emit explicit height in CSS (for clamped output); otherwise use height:auto
    :return: Image tag
    """
    if image_mime_type == "image/svg+xml":
        # Keep wrapper when explicit dimensions are needed (clamping or explicit sizing)
        if wrap_svg or explicit_height:
            if explicit_height:
                return '<div style=\'width:{w}px;height:{h}px;max-width:none\'>\n\t{svg}\n</div>'.format(
                    w=int(width),
                    h=int(height),
                    svg=image_bytes.decode("utf-8")
                )
            else:
                return '<div style=\'width:{w}px;height:auto;max-width:none\'>\n\t{svg}\n</div>'.format(
                    w=int(width),
                    svg=image_bytes.decode("utf-8")
                )
        else:
            return image_bytes.decode("utf-8")

    if explicit_height:
        return '<img src=\'data:{mime};base64,{data}\' style=\'width:{w}px;height:{h}px;max-width:none\' />'.format(
            mime=image_mime_type,
            data=base64.b64encode(image_bytes).decode("utf-8"),
            w=int(width),
            h=int(height)
        )
    else:
        return '<img src=\'data:{mime};base64,{data}\' style=\'width:{w}px;height:auto;max-width:none\' />'.format(
            mime=image_mime_type,
            data=base64.b64encode(image_bytes).decode("utf-8"),
            w=int(width)
        )


def image_to_html(image: RenderedImage, *, ctx: CNotebookContext | None = None,
                  logical_width: float | None = None, logical_height: float | None = None) -> str:
    """HTML for a rendered image, sized by the 4.x rules.

    The CSS size starts from the logical size (*logical_width*/*logical_height* when given,
    otherwise the image's own), is replaced or scaled by the context's width and height, then
    clamped to ``max_width``/``max_height``. An explicit CSS height is emitted when both
    logical dimensions were passed or clamping changed the size, otherwise ``height:auto``.

    :param image: Encoded image.
    :param ctx: Render context; a copy of the global context when ``None``.
    :param logical_width: Logical width to size from.
    :param logical_height: Logical height to size from.
    """
    ctx = _resolve(ctx)
    intrinsic_w = logical_width or image.logical_width
    intrinsic_h = logical_height or image.logical_height
    if ctx.width > 0 and ctx.height > 0:
        display_width, display_height = ctx.width, ctx.height
    elif ctx.width > 0:
        display_width = ctx.width
        display_height = intrinsic_h * (ctx.width / intrinsic_w) if intrinsic_w > 0 else ctx.width
    elif ctx.height > 0:
        display_height = ctx.height
        display_width = intrinsic_w * (ctx.height / intrinsic_h) if intrinsic_h > 0 else ctx.height
    else:
        display_width, display_height = intrinsic_w, intrinsic_h

    unclamped_width, unclamped_height = display_width, display_height
    if ctx.max_width is not None and display_width > ctx.max_width:
        display_height = display_height * (ctx.max_width / display_width) if display_width else display_height
        display_width = ctx.max_width
    if ctx.max_height is not None and display_height > ctx.max_height:
        display_width = display_width * (ctx.max_height / display_height) if display_height else display_width
        display_height = ctx.max_height

    clamping_changed = (display_width != unclamped_width or display_height != unclamped_height)
    both_logical_dims = (logical_width is not None and logical_height is not None)
    return create_img_tag(
        display_width,
        display_height,
        image_mime_type=image.mime_type,
        image_bytes=image.data,
        wrap_svg=not ctx.auto_scale,
        explicit_height=clamping_changed or both_logical_dims
    )


def molecule_to_html(mol: Any, *, ctx: CNotebookContext | None = None) -> str:
    """HTML for a molecule of any installed engine; placeholders are not oversampled.

    :raises TypeError: When *mol* is not a molecule.
    """
    return _molecule_html_on(molecule_engine(mol), mol, _resolve(ctx))


def _molecule_html_on(engine: Engine, mol: Any, ctx: CNotebookContext) -> str:
    """:func:`molecule_to_html` on a given engine."""
    if engine.is_valid(mol) and not _exceeds(engine, mol, ctx):
        return _depiction_on(engine, mol, ctx, (), True).to_html(ctx)
    return molecule_placeholder_html(engine, mol, ctx)


def molecule_placeholder_html(engine: Engine, mol: Any, ctx: CNotebookContext, *,
                              explicit_size: bool = False) -> str:
    """HTML for the placeholder of an empty, invalid or over-limit molecule.

    :param engine: Engine that owns *mol* and draws the placeholder.
    :param mol: The molecule the placeholder stands for.
    :param ctx: Render context.
    :param explicit_size: Size the tag from the placeholder's logical size, which gives
        it an explicit CSS height (table cells); otherwise the height is ``auto``.
    """
    image = _molecule_image_on(engine, mol, ctx)
    if explicit_size:
        return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)
    return image_to_html(image, ctx=ctx)


def display_to_html(disp: Any, *, ctx: CNotebookContext | None = None) -> str:
    """HTML for an existing native display, rendered as it is.

    :raises TypeError: When *disp* is not a display.
    """
    ctx = _resolve(ctx)
    found = engine_for(disp)
    if found is None or found[1] is not ObjectKind.DISPLAY:
        raise TypeError(f"expected a display, got {type(disp).__name__}")
    image = found[0].render_display(disp, ctx)
    return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)


########################################################################################################################
# 4.x OpenEye names
########################################################################################################################

def _openeye() -> Engine:
    return get_engine("openeye")


def _reject_rdkit_molecule(mol: Any, name: str) -> None:
    """Raise a helpful error when a 4.x OpenEye-only name is given an RDKit molecule.

    Only RDKit objects are rejected: duck-typed stand-ins of no known toolkit still reach
    the OpenEye engine, as they did in 4.x.

    :raises TypeError: When *mol* belongs to RDKit.
    """
    if toolkit_of(mol) == "rdkit":
        raise TypeError(
            f"{name}() takes an OpenEye molecule, got {type(mol).__name__}; "
            "use molecule_to_html() or render_molecule() for molecules of any engine"
        )


def _render_display_image(disp: Any, ctx: CNotebookContext) -> Any:
    """Rasterise an ``OE2DMolDisplay`` to an ``OEImage``, PNG oversampled (4.x helper)."""
    from cnotebook.engines.openeye.legacy import display_oeimage

    return display_oeimage(disp, ctx)


@pass_cnotebook_context
def oedisp_to_html(disp: Any, *, ctx: CNotebookContext) -> str:
    """Convert an OpenEye ``OE2DMolDisplay`` to HTML.

    :param disp: OpenEye display.
    :param ctx: Render context.
    :returns: HTML image tag.
    """
    image = _openeye().render_display(disp, ctx)
    return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)


def render_empty_molecule(*, ctx: CNotebookContext) -> str:
    """HTML for the OpenEye "Empty Molecule" placeholder.

    :param ctx: Render context.
    """
    image = placeholder_image("empty", ctx=ctx, engine=_openeye())
    return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)


def render_invalid_molecule(*, ctx: CNotebookContext) -> str:
    """HTML for the OpenEye "Invalid Molecule" placeholder.

    :param ctx: Render context.
    """
    image = placeholder_image("invalid", ctx=ctx, engine=_openeye())
    return image_to_html(image, ctx=ctx, logical_width=image.logical_width, logical_height=image.logical_height)


def _create_exceeds_heavy_atoms_image(mol: Any, *, ctx: CNotebookContext) -> Any:
    """The "Exceeds Max Heavy Atoms" placeholder as an ``OEImage`` (4.x helper).

    :param mol: OpenEye molecule (its title is drawn when ``ctx.title`` is set).
    :param ctx: Render context.
    """
    from cnotebook.engines.openeye.legacy import exceeds_oeimage

    return exceeds_oeimage(mol, ctx=ctx)


def render_exceeds_max_heavy_atoms(mol: Any, *, ctx: CNotebookContext) -> str:
    """HTML for the "Exceeds Max Heavy Atoms" placeholder of an OpenEye molecule.

    :param mol: Molecule (used to retrieve the title).
    :param ctx: Render context.
    """
    image = _create_exceeds_heavy_atoms_image(mol, ctx=ctx)
    return oeimage_to_html(image, ctx=ctx, logical_width=image.GetWidth(), logical_height=image.GetHeight())


def oemol_to_disp(mol: Any, *, ctx: CNotebookContext, apply_callbacks: bool = True) -> Any:
    """Build the display for a prepared copy of an OpenEye molecule; *mol* is not modified.

    :param mol: Molecule.
    :param ctx: Render context.
    :param apply_callbacks: Whether to apply context callbacks (``False`` for sizing passes).
    :returns: ``OE2DMolDisplay`` that keeps its molecule copy alive through ``_cnotebook_owner``.
    :raises TypeError: When *mol* is an RDKit molecule.
    """
    _reject_rdkit_molecule(mol, "oemol_to_disp")
    return _depiction_on(_openeye(), mol, ctx, (), apply_callbacks).display


def oemol_to_image(mol: Any, *, ctx: CNotebookContext) -> Any:
    """Convert an OpenEye molecule to an ``OEImage`` (placeholders included, not oversampled).

    :param mol: Molecule.
    :param ctx: Render context.
    :raises TypeError: When *mol* is an RDKit molecule.
    """
    _reject_rdkit_molecule(mol, "oemol_to_image")
    from cnotebook.engines.openeye.legacy import molecule_oeimage

    return molecule_oeimage(mol, ctx=ctx)


def _draw_du_label(image: Any, scale: float = 1.0) -> None:
    """Draw the "OEDesignUnit" label on an ``OEImage`` (4.x helper)."""
    from cnotebook.engines.openeye.design_units import _draw_label

    _draw_label(image, scale=scale)


def oedu_to_disp(du: Any, *, ctx: CNotebookContext, apply_callbacks: bool = True) -> Depiction | None:
    """Depict the ligand of a design unit.

    :returns: A :class:`Depiction` of the ligand, or ``None`` for an apo design unit or an
        over-limit ligand.
    """
    from cnotebook.engines.openeye.design_units import ligand_depiction

    return ligand_depiction(du, ctx=ctx, apply_callbacks=apply_callbacks)


def oedu_to_image(du: Any, *, ctx: CNotebookContext, dep: Depiction | None = None) -> Any:
    """Convert an ``OEDesignUnit`` to an ``OEImage``.

    :param du: Design unit.
    :param ctx: Render context.
    :param dep: Pre-built ligand depiction to reuse (avoids running callbacks twice).
    """
    from cnotebook.engines.openeye.design_units import design_unit_oeimage

    return design_unit_oeimage(du, ctx=ctx, dep=dep)


@pass_cnotebook_context
def oemol_to_html(mol: Any, *, ctx: CNotebookContext) -> str:
    """Convert an OpenEye molecule to HTML.

    :param mol: Molecule.
    :param ctx: Render context.
    :raises TypeError: When *mol* is an RDKit molecule.
    """
    _reject_rdkit_molecule(mol, "oemol_to_html")
    return _molecule_html_on(_openeye(), mol, ctx)


@pass_cnotebook_context
def oedu_to_html(du: Any, *, ctx: CNotebookContext) -> str:
    """Convert an ``OEDesignUnit`` to HTML (ligand with label, or the apo placeholder).

    :param du: Design unit.
    :param ctx: Render context.
    """
    dep = oedu_to_disp(du, ctx=ctx)
    if dep is not None:
        # Ligand case: reuse the depiction to avoid duplicate callback invocations
        image = oedu_to_image(du, ctx=ctx, dep=dep)
        width, height = image._cnotebook_logical_size
        return oeimage_to_html(image, ctx=ctx, logical_width=width, logical_height=height)
    # Apo case: placeholder (not oversampled)
    return oeimage_to_html(oedu_to_image(du, ctx=ctx, dep=dep), ctx=ctx)


@pass_cnotebook_context
def oeimage_to_html(image: Any, *, ctx: CNotebookContext, logical_width: float | None = None,
                    logical_height: float | None = None) -> str:
    """Convert an ``OEImage`` to HTML.

    :param image: Image to encode in ``ctx.image_format``.
    :param ctx: Render context.
    :param logical_width: Logical width (pre-oversampling); defaults to an attached
        ``_cnotebook_logical_size``, then the image width.
    :param logical_height: Logical height, resolved the same way.
    """
    if logical_width is None and logical_height is None:
        attached_size = getattr(image, "_cnotebook_logical_size", None)
        if attached_size is not None:
            logical_width, logical_height = attached_size
    from cnotebook.engines.openeye.legacy import rendered_from_oeimage

    return image_to_html(rendered_from_oeimage(image, ctx), ctx=ctx,
                         logical_width=logical_width, logical_height=logical_height)


########################################################################################################################
# Bytes and files
########################################################################################################################

def _check_format(fmt: str) -> None:
    if fmt not in IMAGE_FORMATS:
        raise ValueError(f"format must be one of {IMAGE_FORMATS} (got {fmt!r})")


def _options_context(ctx: CNotebookContext | None, fmt: str, options: dict[str, Any]) -> CNotebookContext:
    """Copy *ctx* (or the global context), apply *options* and *fmt*."""
    resolved = (ctx if ctx is not None else cnotebook_context.get()).copy()
    for name, value in options.items():
        if not isinstance(getattr(CNotebookContext, name, None), property):
            raise TypeError(f"Unknown render option {name!r}")
        setattr(resolved, name, value)
    resolved.image_format = fmt
    return resolved


def render_molecule(mol: Any, *, format: str = "png", ctx: CNotebookContext | None = None, **options: Any) -> bytes:
    """Render a molecule of any installed engine to image bytes.

    :param mol: Molecule (not modified).
    :param format: ``"png"`` or ``"svg"``.
    :param ctx: Base render context; the global context when ``None``.
    :param options: Context attributes applied on a copy of the base context.
    :raises ValueError: If *format* is not supported.
    :raises TypeError: If an option name is not a context attribute, or *mol* is not a molecule.
    """
    _check_format(format)
    return molecule_image(mol, ctx=_options_context(ctx, format, options)).data


def render_display(disp: Any, *, format: str = "png", ctx: CNotebookContext | None = None) -> bytes:
    """Render an existing native display to image bytes.

    :raises TypeError: When *disp* is not a display.
    """
    _check_format(format)
    resolved = _options_context(ctx, format, {})
    found = engine_for(disp)
    if found is None or found[1] is not ObjectKind.DISPLAY:
        raise TypeError(f"expected a display, got {type(disp).__name__}")
    return found[0].render_display(disp, resolved).data


def render_design_unit(du: Any, *, format: str = "png", ctx: CNotebookContext | None = None,
                       **options: Any) -> bytes:
    """Render a design unit's ligand (or the apo placeholder) to image bytes (OpenEye only)."""
    _check_format(format)
    return design_unit_image(du, ctx=_options_context(ctx, format, options)).data


def save_image(
    obj: Any, path: str | os.PathLike[str], *, format: str | None = None,
    ctx: CNotebookContext | None = None, **options: Any,
) -> Path:
    """Write a molecule, display or design unit image to *path*.

    :param obj: Molecule, native display or ``OEDesignUnit``.
    :param path: Destination; the suffix selects the format when *format* is ``None``.
    :param format: Explicit image format.
    :param ctx: Base render context.
    :param options: Context attributes applied on a copy for molecules and design units; a
        display carries its own settings and ignores them.
    :returns: The written path.
    :raises ValueError: If the format cannot be determined or is unsupported.
    :raises TypeError: If *obj* is not a renderable type.
    """
    import tempfile

    target = Path(path)
    # Only use suffix when format is None (not when it's an empty string)
    fmt = target.suffix.lstrip(".").lower() if format is None else format
    _check_format(fmt)
    found = engine_for(obj)
    kind = found[1] if found is not None else None
    if kind is ObjectKind.DISPLAY:
        data = render_display(obj, format=fmt, ctx=ctx)
    elif kind is ObjectKind.DESIGN_UNIT:
        data = render_design_unit(obj, format=fmt, ctx=ctx, **options)
    elif kind in (ObjectKind.MOLECULE, ObjectKind.QUERY):
        data = render_molecule(obj, format=fmt, ctx=ctx, **options)
    else:
        raise TypeError(f"Cannot render object of type {type(obj).__name__}")
    # Write to temp file in same directory, then atomically replace
    target_dir = target.parent
    temp_fd, temp_path = tempfile.mkstemp(dir=target_dir, suffix=".tmp")
    temp_file = Path(temp_path)
    try:
        # Write through a context-managed file object to ensure all bytes are written
        with os.fdopen(temp_fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        # Atomic replacement (only after write block completed)
        os.replace(temp_path, target)
        return target
    except BaseException:
        # Clean up temp file on failure; log but don't mask original error
        try:
            temp_file.unlink(missing_ok=True)
        except OSError:
            # Cleanup failed, but original error is more important
            log.debug(f"Failed to clean up temporary file {temp_path}")
        raise
