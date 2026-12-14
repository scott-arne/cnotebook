"""2D preparation, display construction, display rules and rendering for the OpenEye engine."""

from __future__ import annotations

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
from cnotebook.engines.openeye.canvas import OpenEyeCanvas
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


def render_oeimage(display: Any, scale: float | None) -> oedepict.OEImage:
    """Render *display* into a new ``OEImage``.

    :param scale: ``None`` renders at ``OEImage(display.GetWidth(), display.GetHeight())``
        (4.x ``oemol_to_image``); a number oversamples with truncated integer sizes (4.x
        ``_render_display_image``). The two differ for fractional display sizes, so both stay.
    """
    if scale is None:
        image = oedepict.OEImage(display.GetWidth(), display.GetHeight())
    else:
        image = oedepict.OEImage(max(1, int(display.GetWidth() * scale)),
                                 max(1, int(display.GetHeight() * scale)))
    oedepict.OERenderMolecule(image, display)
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
        return disp

    def apply_rule(self, display: Any, rule: DisplayRule) -> None:
        """Apply one display rule with the OpenEye calls 4.x used for it."""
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
        return (display.GetWidth(), display.GetHeight())

    def display_scale(self, display: Any) -> float:
        return float(display.GetScale())

    def copy_display(self, display: Any) -> Any:
        """A copy that keeps the original's molecule owner alive."""
        copy = oedepict.OE2DMolDisplay(display)
        copy._cnotebook_owner = getattr(display, "_cnotebook_owner", None)
        copy._cnotebook_style = getattr(display, "_cnotebook_style", None)
        return copy

    def display_style(self, display: Any) -> Style | None:
        """The style :meth:`make_display` recorded on *display*; ``None`` for other displays."""
        return getattr(display, "_cnotebook_style", None)

    def render_display(self, display: Any, ctx: CNotebookContext) -> RenderedImage:
        """Render with PNG oversampled by ``ctx.device_pixel_ratio``; SVG at logical size."""
        scale = ctx.device_pixel_ratio if ctx.image_format == "png" else 1.0
        image = render_oeimage(display, scale)
        data = bytes(oedepict.OEWriteImageToString(ctx.image_format, image))
        return RenderedImage(data, ctx.image_mime_type, display.GetWidth(), display.GetHeight())

    def scale_bond_widths(self, display: oedepict.OE2DMolDisplay, factor: float) -> None:
        """See :meth:`Engine.scale_bond_widths`; both pens of every bond keep their other settings."""
        default_width = oedepict.OE2DMolDisplayOptions().GetDefaultBondPen().GetLineWidth()
        line_width = max(1.0, default_width * factor)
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
