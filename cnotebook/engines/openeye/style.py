"""Turn a :class:`~cnotebook.styles.Style` into OpenEye display options."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from openeye import oechem, oedepict

from cnotebook.core.errors import warn_once
from cnotebook.engines.openeye.convert import oe_color
from cnotebook.styles import MARGIN_RANGE, TITLE_HEIGHT_RANGE, Style, hydrogen_flags
from cnotebook.styles.presets import OPENEYE

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext

__all__ = ["apply_style", "changed_fields", "oe_color", "structure_scale_px"]

_MAX_ATOMIC_NUMBER = 118
_FONT_FAMILIES = {
    "sans": oedepict.OEFontFamily_Arial,
    "arial": oedepict.OEFontFamily_Arial,
    "helvetica": oedepict.OEFontFamily_Helvetica,
    "serif": oedepict.OEFontFamily_Times,
    "times": oedepict.OEFontFamily_Times,
    "monospace": oedepict.OEFontFamily_Courier,
    "courier": oedepict.OEFontFamily_Courier,
}
_TITLE_LOCATIONS = {
    "top": oedepict.OETitleLocation_Top,
    "bottom": oedepict.OETitleLocation_Bottom,
    "hidden": oedepict.OETitleLocation_Hidden,
}
_WEDGE_STYLES = {
    "standard": oedepict.OEAtomStereoStyle_HashWedgeStyle_Standard,
    "fancy": oedepict.OEAtomStereoStyle_HashWedgeStyle_Fancy,
}
_AROMATIC_STYLES = {"kekule": oedepict.OEAromaticStyle_Kekule, "circle": oedepict.OEAromaticStyle_Circle}
# OpenEye's label clearance grows by 0.611 label font sizes per unit of bond line atom label
# gap scale (measured on OpenEye 2026.1 for scales 0.75 to 1.4 and label font scales 0.8 and
# 1.15). Below 0.7 OpenEye stops following the scale, so 0.7 is the smallest scale used.
_LABEL_GAP_PER_SCALE = 0.611
_MIN_LABEL_GAP_SCALE = 0.7
# Fields that are not display options; other code reads them from the style directly.
_NOT_DISPLAY_OPTIONS = frozenset({
    "name", "description", "bond_length", "bond_width_scaling", "highlight_color", "highlight_palette",
    "contrast_palette", "highlight_style", "placeholder_font_size", "placeholder_colors", "engine_overrides",
})


@contextmanager
def _quiet_toolkit() -> Iterator[None]:
    """Silence OpenEye's own warnings for a call whose problems this module reports itself."""
    level = oechem.OEThrow.GetLevel()
    oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Error)
    try:
        yield
    finally:
        oechem.OEThrow.SetLevel(level)


def changed_fields(style: Style) -> frozenset[str]:
    """Return the names of fields whose value differs from the ``openeye`` preset.

    :param style: Style to compare.
    :returns: Field names, excluding ``name`` and ``description``.
    """
    if style is OPENEYE:
        return frozenset()
    return frozenset(
        f.name for f in dataclasses.fields(Style)
        if f.name not in ("name", "description") and getattr(style, f.name) != getattr(OPENEYE, f.name)
    )


def structure_scale_px(style: Style, ctx: CNotebookContext) -> float:
    """Bond length in pixels for fixed-scale rendering."""
    return style.bond_length * ctx.structure_scale


def apply_style(opts: oedepict.OE2DMolDisplayOptions, style: Style) -> None:
    """Apply every display-option field of *style* that differs from ``openeye``.

    Leaving unchanged fields alone is what keeps output under the ``openeye`` style
    byte-identical to the 4.x goldens.

    :param opts: Options to modify in place.
    :param style: Style to apply.
    """
    changed = changed_fields(style) - _NOT_DISPLAY_OPTIONS
    if not changed:
        return
    if changed & {"atom_colors", "default_atom_color"}:
        # SetAtomColor(0, ...) does not override OpenEye's per-element defaults, so an
        # element missing from a sparse palette must be set to the fallback explicitly.
        for z in range(_MAX_ATOMIC_NUMBER + 1):
            opts.SetAtomColor(z, oe_color(style.atom_colors.get(z, style.default_atom_color)))
    if changed & {"bond_color", "bond_width"}:
        pen = opts.GetDefaultBondPen()
        pen.SetForeColor(oe_color(style.bond_color))
        pen.SetLineWidth(style.bond_width)
        opts.SetDefaultBondPen(pen)
    if "background" in changed:
        opts.SetBackgroundColor(
            oechem.OETransparentColor if style.background is None else oe_color(style.background)
        )
    if "font_family" in changed:
        family = _FONT_FAMILIES.get(style.font_family.lower())
        if family is None:
            warn_once(
                "openeye-style-font_family",
                f"Style {style.name!r}: font_family {style.font_family!r} is not available to OpenEye; "
                f"using Arial. Known families: {', '.join(sorted(_FONT_FAMILIES))}",
            )
        else:
            for getter, setter in ((opts.GetAtomLabelFont, opts.SetAtomLabelFont),
                                   (opts.GetTitleFont, opts.SetTitleFont)):
                font = getter()
                font.SetFamily(family)
                setter(font)
    if "title_location" in changed:
        opts.SetTitleLocation(_TITLE_LOCATIONS[style.title_location])
    if "title_color" in changed:
        font = opts.GetTitleFont()
        font.SetColor(oe_color(style.title_color))
        opts.SetTitleFont(font)
    if "title_height" in changed:
        low, high = TITLE_HEIGHT_RANGE
        height = min(max(style.title_height, low), high)
        if height != style.title_height:
            warn_once(
                f"openeye-style-title_height-{style.name}-{style.title_height}",
                f"Style {style.name!r}: title_height {style.title_height} is outside the {low} to "
                f"{high} percent range OpenEye supports; using {height}",
            )
        opts.SetTitleHeight(height)
    if "atom_label_font_size" in changed:
        # OpenEye sizes labels from the scale and the label font scale alone and ignores the
        # font's own size, so the style's size joins the scale the context already set.
        opts.SetAtomLabelFontScale(
            opts.GetAtomLabelFontScale() * style.atom_label_font_size / OPENEYE.atom_label_font_size
        )
    if "double_bond_offset" in changed:
        # OpenEye expresses the line gap as a multiple of its own default gap.
        opts.SetBondLineGapScale(style.double_bond_offset / OPENEYE.double_bond_offset)
    if "atom_label_gap" in changed:
        scale = 1.0 + (style.atom_label_gap - OPENEYE.atom_label_gap) / _LABEL_GAP_PER_SCALE
        opts.SetBondLineAtomLabelGapScale(max(_MIN_LABEL_GAP_SCALE, scale))
    if "wedge_style" in changed:
        stereo = opts.GetAtomStereoStyle() & ~oedepict.OEAtomStereoStyle_HashWedgeStyleMask
        opts.SetAtomStereoStyle(stereo | _WEDGE_STYLES[style.wedge_style])
    if "aromatic_style" in changed:
        opts.SetAromaticStyle(_AROMATIC_STYLES[style.aromatic_style])
    if "hydrogen_style" in changed:
        opts.SetHydrogenStyle(hydrogen_flags(style.hydrogen_style))
    if "margin" in changed:
        low, high = MARGIN_RANGE
        margin = min(max(style.margin, low), high)
        if margin != style.margin:
            warn_once(
                f"openeye-style-margin-{style.name}-{style.margin}",
                f"Style {style.name!r}: margin {style.margin} is outside the {low} to "
                f"{high} percent range supported; using {margin}",
            )
        with _quiet_toolkit():
            opts.SetMargins(margin)
