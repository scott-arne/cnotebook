"""2D preparation, display construction, display rules and rendering for the OpenEye engine."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from openeye import oechem, oedepict, oegrapheme

from cnotebook.core.types import (
    BondColors,
    DisplayRule,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    NativeCallback,
    RenderedImage,
)
from cnotebook.engines.base import PrepareOptions
from cnotebook.engines.openeye.canvas import OpenEyeCanvas, encode_oeimage
from cnotebook.engines.openeye.convert import (
    atom_bond_set,
    highlight_style_int,
    oe_color,
    oe_color_iter,
    orientation_int,
)
from cnotebook.engines.openeye.glyphs import BondColorGlyph
from cnotebook.engines.openeye.style import apply_style, structure_scale_px

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext
    from cnotebook.styles import Style

_DEFAULT_PREPARE = PrepareOptions()

log = logging.getLogger("cnotebook")

# The edits cnotebook made to a display (rules, bond widths), as ``(display, ratio)`` callables
# that repeat them on a copy. Context callbacks are not among them: they run on the display
# that is drawn (render_target), so every render applies them exactly once.
_EDITS_ATTR = "_cnotebook_edits"

# Set on a device-size copy: device pixels per logical pixel, and the logical size.
_RATIO_ATTR = "_cnotebook_ratio"
_LOGICAL_SIZE_ATTR = "_cnotebook_logical_size"

# Attributes a copy of a display needs to behave like the original.
_INHERITED_ATTRS = ("_cnotebook_owner", "_cnotebook_style")


def effective_scale(ctx: CNotebookContext) -> float:
    """``OEScale_AutoScale`` under ``auto_scale``, otherwise ``structure_scale * style.bond_length``."""
    if ctx.auto_scale:
        return float(oedepict.OEScale_AutoScale)
    return structure_scale_px(ctx.resolved_style, ctx)


def display_options(ctx: CNotebookContext, *, width: float | None = None, height: float | None = None,
                    style: Style | None = None) -> oedepict.OE2DMolDisplayOptions:
    """The ``OE2DMolDisplayOptions`` for *ctx* drawn with *style* (default: the context's style)."""
    style = style if style is not None else ctx.resolved_style
    opts = oedepict.OE2DMolDisplayOptions()
    opts.SetHeight(ctx.height if height is None else height)
    opts.SetWidth(ctx.width if width is None else width)
    if ctx.auto_scale:
        opts.SetScale(oedepict.OEScale_AutoScale)
    else:
        opts.SetScale(structure_scale_px(style, ctx))
    opts.SetTitleFontScale(ctx.title_font_scale)
    opts.SetBondWidthScaling(ctx.bond_width_scaling or style.bond_width_scaling)
    opts.SetAtomLabelFontScale(ctx.atom_label_font_scale)
    apply_style(opts, style)
    if not ctx.title:
        opts.SetTitleLocation(oedepict.OETitleLocation_Hidden)
    return opts


def create_display(mol: Any, ctx: CNotebookContext, *, min_width: float | None = None,
                   min_height: float | None = None, style: Style | None = None) -> oedepict.OE2DMolDisplay:
    """Build a display with the 4.x sizing rules.

    Min/max width/height are only enforced under ``auto_scale``: in that mode the canvas
    decides the scale, so clamping the canvas is meaningful. In fixed-scale mode the
    structure decides the canvas, and clamping would only pad or crop.
    """
    style = style if style is not None else ctx.resolved_style
    disp = oedepict.OE2DMolDisplay(mol, display_options(ctx, style=style))
    if not ctx.auto_scale:
        return disp

    context_min_width = ctx.min_width
    context_min_height = ctx.min_height
    needs_min_width = ctx.width == 0.0 and context_min_width is not None and disp.GetWidth() < context_min_width
    needs_min_height = ctx.height == 0.0 and context_min_height is not None and disp.GetHeight() < context_min_height
    if needs_min_width or needs_min_height:
        min_height = min_height or context_min_height
        min_width = min_width or context_min_width
        new_ctx = ctx.copy()
        if needs_min_width and min_width is not None:
            new_ctx.width = min_width
        if needs_min_height and min_height is not None:
            new_ctx.height = min_height
        disp = oedepict.OE2DMolDisplay(mol, display_options(new_ctx, style=style))

    if ((ctx.max_width is not None and disp.GetWidth() > ctx.max_width) or
            (ctx.max_height is not None and disp.GetHeight() > ctx.max_height)):
        new_ctx = ctx.copy()
        if ctx.max_width is not None and disp.GetWidth() > ctx.max_width:
            new_ctx.width = ctx.max_width
            new_ctx.height = 0
        elif ctx.max_height is not None and disp.GetHeight() > ctx.max_height:
            new_ctx.width = 0
            new_ctx.height = ctx.max_height
        disp = oedepict.OE2DMolDisplay(mol, display_options(new_ctx, style=style))
    return disp


def record_edit(display: Any, edit: Callable[[Any, float], None]) -> None:
    """Remember an edit cnotebook made to *display*, so a device-size copy can repeat it.

    :param display: The display the edit was just made to.
    :param edit: Repeats the edit on ``(copy, ratio)``; *ratio* is device pixels per
        logical pixel, for edits that set absolute pixel sizes.
    """
    edits = getattr(display, _EDITS_ATTR, None)
    if edits is None:
        edits = []
        setattr(display, _EDITS_ATTR, edits)
    edits.append(edit)


def _svg(display: Any) -> bytes:
    image = oedepict.OEImage(display.GetWidth(), display.GetHeight())
    oedepict.OERenderMolecule(image, display)
    return bytes(oedepict.OEWriteImageToString("svg", image))


def _rebuild(display: Any, options: oedepict.OE2DMolDisplayOptions, ratio: float) -> oedepict.OE2DMolDisplay:
    """A new display of *display*'s molecule with *options*, with the recorded edits repeated."""
    copy = oedepict.OE2DMolDisplay(display.GetMolecule(), options)
    for name in _INHERITED_ATTRS:
        if hasattr(display, name):
            setattr(copy, name, getattr(display, name))
    for edit in getattr(display, _EDITS_ATTR, ()):
        edit(copy, ratio)
    return copy


def _device_options(display: Any, ratio: float) -> oedepict.OE2DMolDisplayOptions:
    """*display*'s options with every pixel size multiplied by *ratio*.

    Fonts, the title and highlights follow the scale; the bond pen is a pixel width unless
    bond width scaling is on. A fixed canvas keeps OpenEye's auto-scale so it fits the
    larger canvas as it fitted the smaller one. A side OpenEye sizes from the molecule is
    left to it: OpenEye reserves about 10% more margin on a side of fixed size, so fixing
    it at twice the logical size would draw the molecule smaller. OpenEye rounds sizes, so
    such a side can come out a few pixels off twice the logical size.
    """
    original = display.GetOptions()
    options = oedepict.OE2DMolDisplayOptions(original)
    width, height = original.GetWidth(), original.GetHeight()
    fixed_canvas = width > 0 and height > 0
    if not (fixed_canvas and original.GetScale() == oedepict.OEScale_AutoScale):
        options.SetScale(display.GetScale() * ratio)
    if not original.GetBondWidthScaling():
        pen = options.GetDefaultBondPen()
        pen.SetLineWidth(pen.GetLineWidth() * ratio)
        options.SetDefaultBondPen(pen)
    options.SetWidth(width * ratio)
    options.SetHeight(height * ratio)
    return options


def _draw_centred(image: Any, display: Any) -> None:
    """Draw *display* centred in *image*; a few pixels it overhangs come off its blank margin."""
    dx = (image.GetWidth() - display.GetWidth()) / 2
    dy = (image.GetHeight() - display.GetHeight()) / 2
    if dx <= 0 and dy <= 0:
        oedepict.OERenderMolecule(image, display)
        return
    frame = oedepict.OEImageFrame(image, display.GetWidth(), display.GetHeight(),
                                  oedepict.OE2DPoint(max(0.0, dx), max(0.0, dy)))
    oedepict.OERenderMolecule(frame, display)


def device_display(display: Any, ratio: float) -> oedepict.OE2DMolDisplay | None:
    """A copy of *display* built at *ratio* times its size, or ``None`` when that is unsafe.

    OpenEye draws a display at its own size whatever the image size, so oversampling needs
    a display built at device size. The copy is built from the display's options and the
    edits cnotebook recorded on it (rules, callbacks, bond widths). An edit made some other
    way (a highlight added by hand) would be lost, so the copy is used only when the same
    rebuild at ratio 1 draws exactly what *display* draws.
    """
    try:
        replica = _rebuild(display, oedepict.OE2DMolDisplayOptions(display.GetOptions()), 1.0)
        if _svg(replica) != _svg(display):
            return None
        return _rebuild(display, _device_options(display, ratio), ratio)
    except Exception:  # a recorded callback can raise anything; the logical display still draws
        log.debug("[cnotebook] could not rebuild an OpenEye display at device size", exc_info=True)
        return None


def logical_size(display: Any) -> tuple[float, float]:
    """The size *display* stands for: a device-size copy reports the original's size."""
    return getattr(display, _LOGICAL_SIZE_ATTR, None) or (display.GetWidth(), display.GetHeight())


def _mark_device_copy(device: Any, display: Any, ratio: float) -> Any:
    setattr(device, _RATIO_ATTR, ratio)
    setattr(device, _LOGICAL_SIZE_ATTR, logical_size(display))
    return device


def render_oeimage(display: Any, scale: float | None) -> oedepict.OEImage:
    """Render *display* into a new ``OEImage``.

    :param scale: ``None`` renders at ``OEImage(display.GetWidth(), display.GetHeight())``
        (4.x ``oemol_to_image``). A number oversamples into an image of the logical size
        times *scale*, truncated to integers (4.x ``_render_display_image``), by drawing
        :func:`device_display`. When no device copy can be built, *display* is drawn at its
        own size into an image that size, so it is never drawn into a quarter of the image.
    """
    if scale is None:
        image = oedepict.OEImage(display.GetWidth(), display.GetHeight())
        oedepict.OERenderMolecule(image, display)
        return image
    ratio = getattr(display, _RATIO_ATTR, None)
    if ratio is not None:
        # Already a device-size copy (render_target): draw it as it is.
        device, scale = display, ratio
    else:
        device = device_display(display, scale) if scale != 1.0 else None
        if device is None:
            scale = 1.0
    width, height = logical_size(display)
    image = oedepict.OEImage(max(1, int(width * scale)), max(1, int(height * scale)))
    if device is None:
        oedepict.OERenderMolecule(image, display)
    else:
        _draw_centred(image, device)
    # The oversampling actually used, for labels drawn on top (design units).
    image._cnotebook_scale = scale
    return image


class DepictMixin:
    """Engine methods that prepare, display and render molecules."""

    name: str

    def prepare_2d(self, mol: Any, options: PrepareOptions = _DEFAULT_PREPARE) -> Any:
        """A depiction-ready copy of *mol*; *mol* is never modified."""
        if options.preserve_type:
            work = mol.CreateCopy()
        else:
            work = oechem.OEQMol(mol) if isinstance(mol, oechem.OEQMolBase) else oechem.OEGraphMol(mol)
        clear = options.clear_coords if options.clear_coords is not None else work.GetDimension() != 2
        if replace(options, clear_coords=None, preserve_type=False) == _DEFAULT_PREPARE:
            # The 4.x call, so default depictions stay byte-identical.
            oedepict.OEPrepareDepiction(work, clear)
        else:
            opts = oedepict.OEPrepareDepictionOptions()
            opts.SetClearCoords(clear)
            opts.SetAddDepictionHydrogens(options.add_depiction_hydrogens)
            opts.SetPerceiveBondStereo(options.perceive_bond_stereo)
            opts.SetSuppressHydrogens(options.suppress_hydrogens)
            opts.SetDepictOrientation(orientation_int(options.orientation))
            oedepict.OEPrepareDepiction(work, opts)
        return work

    def make_display(self, depiction: Any, ctx: CNotebookContext, style: Style | None, *,
                     width: float | None = None, height: float | None = None,
                     scale: float | None = None, hide_title: bool = False,
                     margin: float | None = None) -> Any:
        """Build the native display for ``depiction.mol``.

        With no keyword overrides the 4.x sizing rules apply (:func:`create_display`); any
        override builds the display directly from the context's options plus the overrides.

        :param style: Style to draw with; ``None`` uses the context's resolved style.
        :param scale: Absolute OpenEye scale (bond length in pixels) replacing the context's.
        :param margin: Depiction margin in percent of the canvas (``OE2DMolDisplayOptions.SetMargins``; OpenEye ignores values <= 0).
        """
        mol = depiction.mol
        style = style if style is not None else ctx.resolved_style
        if width is None and height is None and scale is None and not hide_title and margin is None:
            disp = create_display(mol, ctx, style=style)
        else:
            opts = display_options(ctx, width=width, height=height, style=style)
            if scale is not None:
                opts.SetScale(scale)
            if hide_title:
                opts.SetTitleLocation(oedepict.OETitleLocation_Hidden)
            if margin is not None:
                opts.SetMargins(margin)
            disp = oedepict.OE2DMolDisplay(mol, opts)
        # The display does not own its molecule; this reference keeps the copy alive.
        disp._cnotebook_owner = mol
        # Highlights that name no colour or style read them from this (display_style).
        disp._cnotebook_style = style
        setattr(disp, _EDITS_ATTR, [])
        return disp

    def apply_rule(self, display: Any, rule: DisplayRule) -> None:
        """Apply one display rule with the OpenEye calls 4.x used for it, and record it."""
        self._apply_rule(display, rule)
        record_edit(display, lambda copy, _ratio: self._apply_rule(copy, rule))

    def _apply_rule(self, display: Any, rule: DisplayRule) -> None:
        mol = display.GetMolecule()
        if isinstance(rule, Highlight):
            color = oe_color(rule.color)
            rule_style = rule.style
            drawn_with = self.display_style(display)
            if rule_style is HighlightStyle.DEFAULT and drawn_with is not None:
                rule_style = drawn_with.highlight_style
            style = highlight_style_int(rule_style)
            for match in rule.matches:
                oedepict.OEAddHighlighting(display, color, style, atom_bond_set(mol, match))
        elif isinstance(rule, HighlightOverlay):
            highlight = oedepict.OEHighlightOverlayByBallAndStick(oe_color_iter(rule.palette))
            oedepict.OEAddHighlightOverlay(display, highlight, [atom_bond_set(mol, m) for m in rule.matches])
        elif isinstance(rule, BondColors):
            oegrapheme.OEAddGlyph(display, BondColorGlyph(rule.colors, rule.width_scale), oechem.IsTrueBond())
        elif isinstance(rule, NativeCallback):
            if rule.engine in (None, self.name):
                rule.func(display)
        else:
            raise TypeError(f"unknown display rule {type(rule).__name__}")

    def display_molecule(self, display: Any) -> Any:
        return display.GetMolecule()

    def relayout_display(self, display: Any) -> None:
        """Nothing: an ``OE2DMolDisplay`` keeps the atom positions it was built with, as in 4.x."""

    def display_size(self, display: Any) -> tuple[float, float]:
        return logical_size(display)

    def display_scale(self, display: Any) -> float:
        return float(display.GetScale()) / getattr(display, _RATIO_ATTR, 1.0)

    def copy_display(self, display: Any) -> Any:
        """A copy that keeps the original's molecule owner alive."""
        copy = oedepict.OE2DMolDisplay(display)
        copy._cnotebook_owner = getattr(display, "_cnotebook_owner", None)
        copy._cnotebook_style = getattr(display, "_cnotebook_style", None)
        # The copy's own edits must not reach the original.
        setattr(copy, _EDITS_ATTR, list(getattr(display, _EDITS_ATTR, ())))
        for name in (_RATIO_ATTR, _LOGICAL_SIZE_ATTR):
            if hasattr(display, name):
                setattr(copy, name, getattr(display, name))
        return copy

    def render_target(self, display: Any, ctx: CNotebookContext) -> Any:
        """A device-size copy for an oversampled PNG (:func:`device_display`), otherwise a copy.

        A display that cannot be rebuilt gets a plain copy, which renders at its own size.
        """
        if ctx.image_format == "png" and ctx.device_pixel_ratio != 1.0 and getattr(display, _RATIO_ATTR, None) is None:
            device = device_display(display, ctx.device_pixel_ratio)
            if device is not None:
                return _mark_device_copy(device, display, ctx.device_pixel_ratio)
        return self.copy_display(display)

    def display_style(self, display: Any) -> Style | None:
        """The style :meth:`make_display` recorded on *display*; ``None`` for other displays."""
        return getattr(display, "_cnotebook_style", None)

    def render_display(self, display: Any, ctx: CNotebookContext) -> RenderedImage:
        """Render with PNG oversampled by ``ctx.device_pixel_ratio``; SVG at logical size."""
        scale = ctx.device_pixel_ratio if ctx.image_format == "png" else 1.0
        image = render_oeimage(display, scale)
        data = encode_oeimage(ctx.image_format, image)
        return RenderedImage(data, ctx.image_mime_type, *logical_size(display))

    def scale_bond_widths(self, display: oedepict.OE2DMolDisplay, factor: float) -> None:
        """See :meth:`Engine.scale_bond_widths`; both pens of every bond keep their other settings."""
        self._set_bond_widths(display, factor, 1.0)
        record_edit(display, lambda copy, ratio: self._set_bond_widths(copy, factor, ratio))

    def _set_bond_widths(self, display: Any, factor: float, ratio: float) -> None:
        default_width = oedepict.OE2DMolDisplayOptions().GetDefaultBondPen().GetLineWidth()
        line_width = max(1.0, default_width * factor) * ratio
        for bond_display in display.GetBondDisplays():
            for get_pen, set_pen in (
                (bond_display.GetBgnPen, bond_display.SetBgnPen),
                (bond_display.GetEndPen, bond_display.SetEndPen),
            ):
                pen = oedepict.OEPen(get_pen())
                pen.SetLineWidth(line_width)
                set_pen(pen)

    def canvas(self, width: float, height: float, image_format: str, *, scale: float = 1.0) -> OpenEyeCanvas:
        return OpenEyeCanvas(width, height, image_format, scale=scale)
