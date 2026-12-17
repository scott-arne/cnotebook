"""Turn a :class:`~cnotebook.styles.Style` into RDKit ``MolDrawOptions`` values."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from rdkit import Chem

from cnotebook.core.errors import warn_once
from cnotebook.engines.rdkit.depict import bond_unit_length
from cnotebook.styles import TITLE_HEIGHT_RANGE, Style
from cnotebook.styles.presets import OPENEYE, REFERENCE_BOND_LENGTH

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext

LIBERATION_CAP_HEIGHT = 0.688
"""Cap height of Liberation Sans as a fraction of the font size (1409/2048 units)."""

TITLE_BASELINE_FACTOR = 0.585
"""OpenEye puts the title baseline this many font sizes below the middle of the title band."""

# Keys of engine_overrides["rdkit"]. highlight.py imports this module, so the highlight keys
# are written out here; a test keeps them in sync with HIGHLIGHT_DEFAULTS.
RDKIT_OVERRIDE_KEYS: frozenset[str] = frozenset({
    "label_font_factor", "title_baseline_shift", "canvas_extra_px", "multiple_bond_offset_factor",
    "highlight_bond_width_multiplier", "highlight_atom_radius", "stick_atom_radius",
    "color_bond_width_multiplier", "overlap_bond_width_multiplier", "lasso_width_multiplier",
})

_SANS_FAMILIES = frozenset({"sans", "arial", "helvetica"})

# RDKit leaves 0.054 label font sizes between a bond's end and a "Cl" label with no extra
# padding, and 2.04 more per unit of additionalAtomLabelPadding (measured on RDKit 2026.09
# with the bundled Liberation Sans, paddings 0 to 0.2).
_LABEL_GAP_UNPADDED = 0.054
_LABEL_GAP_PER_PADDING = 2.04

SCALED_PEN_BOND_PX = 25.0
"""Bond length in pixels at which OpenEye draws a pen at its own width under bond width scaling."""

HIGHLIGHT_OPTIONS = ("continuousHighlight", "fillHighlights", "highlightBondWidthMultiplier", "circleAtoms",
                     "scaleHighlightBondWidth")
"""``MolDrawOptions`` attributes that display rules (``highlight.py``) may set in ``draw_options``.

The width multiplier counts bond line widths, which are already oversampled, so none of
them is scaled here.
"""


def _overrides(style: Style) -> dict[str, Any]:
    return dict(style.engine_overrides.get("rdkit", {}))


def canvas_extra_px(style: Style) -> float:
    """Pixels the layout adds to the structure's extent on each axis (``engine_overrides["rdkit"]``, default 0)."""
    return float(_overrides(style).get("canvas_extra_px", 0.0))


def label_font_px(style: Style, ctx: CNotebookContext, bond_px: float) -> int:
    """Atom label font size in pixels.

    OpenEye rounds twice: ``floor(floor(16 * bond_px / 37.5) * label_font_scale)``, measured
    for bond lengths 15-75 px and font scales 0.6 to 2.3. Its 16 px base is the ``openeye``
    preset's 12 pt; a style's own size joins the font scale, as the OpenEye engine applies it.
    """
    base = math.floor(OPENEYE.atom_label_font_size * 4 / 3 * bond_px / REFERENCE_BOND_LENGTH)
    scale = ctx.atom_label_font_scale * style.atom_label_font_size / OPENEYE.atom_label_font_size
    size = math.floor(base * scale)
    return max(1, round(size * float(_overrides(style).get("label_font_factor", 1.0))))


def scaled_bond_width(width: float, bond_px: float) -> float:
    """OpenEye's bond stroke under bond width scaling: whole pixels, at least one.

    Probed on OpenEye 2026.1 for pen widths 1 to 3 and bond lengths 7.5 to 105 px: the
    stroke is ``floor(width * bond_px / 25)``, and never below 1 px. RDKit's own
    ``scaleBondWidth`` gives ``width * 0.02`` per pixel per coordinate unit instead, half
    as wide on 1-unit coordinates, and is not used.
    """
    return float(max(1, math.floor(width * bond_px / SCALED_PEN_BOND_PX)))


def title_height_percent(style: Style) -> float:
    """The title band height in percent, clamped to :data:`~cnotebook.styles.TITLE_HEIGHT_RANGE`.

    Warns once when the style's value was outside the range.
    """
    low, high = TITLE_HEIGHT_RANGE
    height = min(max(style.title_height, low), high)
    if height != style.title_height:
        warn_once(
            f"rdkit-style-title_height-{style.name}-{style.title_height}",
            f"Style {style.name!r}: title_height {style.title_height} is outside the {low} to "
            f"{high} percent range supported; using {height}",
        )
    return height


def title_font_px(style: Style, ctx: CNotebookContext, total_height: float) -> int:
    """Title font size in pixels: clamped ``title_height`` percent of the image height (OpenEye rule)."""
    return max(1, math.floor(total_height * title_height_percent(style) / 100 * ctx.title_font_scale))


def _warn_unexpressible(style: Style) -> None:
    # Only values that differ from the openeye preset warn; the preset itself is
    # calibrated for RDKit, so ordinary RDKit notebooks stay quiet (spec section 13, policy 3).
    for key in _overrides(style):
        if key not in RDKIT_OVERRIDE_KEYS:
            warn_once(f"rdkit-style-override-{style.name}-{key}",
                      f"Style {style.name!r}: engine_overrides['rdkit'] has unknown key {key!r}; it is ignored")
    if style.font_family.lower() not in _SANS_FAMILIES:
        warn_once("rdkit-style-font_family",
                  f"Style {style.name!r}: RDKit draws text with the bundled Liberation Sans; "
                  f"font_family {style.font_family!r} is ignored")
    if style.bond_color != style.atom_colors.get(6, style.default_atom_color):
        warn_once("rdkit-style-bond_color",
                  f"Style {style.name!r}: RDKit colours carbon bonds with the carbon atom colour; "
                  "bond_color is ignored")
    if style.wedge_style != OPENEYE.wedge_style:
        warn_once("rdkit-style-wedge_style",
                  f"Style {style.name!r}: RDKit has one hashed wedge style; wedge_style is ignored")
    if style.aromatic_style == "circle":
        warn_once("rdkit-style-aromatic_style",
                  f"Style {style.name!r}: RDKit draws Kekule structures; aromatic_style 'circle' is ignored")
    if style.hydrogen_style != OPENEYE.hydrogen_style:
        warn_once("rdkit-style-hydrogen_style",
                  f"Style {style.name!r}: RDKit uses its own hydrogen labelling; hydrogen_style is ignored")


def carbon_labels(mol: Chem.Mol) -> dict[int, str]:
    """Labels for carbons that OpenEye draws with a symbol and RDKit would leave bare.

    OpenEye labels both carbons of a molecule that is nothing but two bonded carbons
    (ethane, ethene, ethyne) with a plain "C", so the molecule is not drawn as a bare
    line; probed on OpenEye 2026.1 (Task 57). A carbon RDKit labels anyway (charge,
    isotope, radical, atom map) keeps RDKit's label.
    """
    if mol.GetNumAtoms() != 2 or mol.GetNumBonds() != 1:
        return {}
    if any(atom.GetAtomicNum() != 6 for atom in mol.GetAtoms()):
        return {}
    return {
        atom.GetIdx(): "C" for atom in mol.GetAtoms()
        if not (atom.GetFormalCharge() or atom.GetIsotope() or atom.GetNumRadicalElectrons()
                or atom.GetAtomMapNum())
    }


def draw_options_for(style: Style, ctx: CNotebookContext, mol: Chem.Mol, *, bond_px: float) -> dict[str, Any]:
    """Snapshot of the drawing values for *style* at *bond_px*, in logical pixels.

    ``titleBand`` and ``titleFontSize`` depend on the final canvas height and are added
    by :func:`cnotebook.engines.rdkit.render.make_display`.
    """
    _warn_unexpressible(style)
    overrides = _overrides(style)
    default = style.default_atom_color.to_floats()[:3]
    # updateAtomPalette merges into RDKit's per-element colours, so every element must be
    # set explicitly for unlisted ones to fall back to default_atom_color.
    palette = {z: style.atom_colors.get(z, style.default_atom_color).to_floats()[:3] for z in range(1, 119)}
    palette[0] = default
    palette[-1] = default
    scaled: dict[str, Any] = {}
    if ctx.bond_width_scaling or style.bond_width_scaling:
        # The stroke is OpenEye's scaled pen for this bond length, drawn as a fixed stroke.
        # Halos keep deriving their width from the style's own (see highlight.draw_structure),
        # as OpenEye's stay about as wide with scaling on as off.
        scaled = {"bondLineWidth": scaled_bond_width(style.bond_width, bond_px),
                  "unscaledBondLineWidth": style.bond_width}
    return {
        "fixedBondLength": bond_px / bond_unit_length(mol),
        "bondLineWidth": style.bond_width,
        "scaleBondWidth": False,
        **scaled,
        "multipleBondOffset": style.double_bond_offset * float(overrides.get("multiple_bond_offset_factor", 1.0)),
        "additionalAtomLabelPadding": max(0.0, (style.atom_label_gap - _LABEL_GAP_UNPADDED) / _LABEL_GAP_PER_PADDING),
        "fixedFontSize": label_font_px(style, ctx, bond_px),
        "atomPalette": palette,
        "background": None if style.background is None else style.background.to_floats(),
        "highlightColour": style.highlight_color.to_floats(),
        "titleColour": style.title_color.to_floats(),
        "titleBaselineShift": float(overrides.get("title_baseline_shift", 0.0)),
        "atomLabels": carbon_labels(mol),
        # Display rules read these instead of looking the style up by name, because a style
        # passed as an object need not be registered (cnotebook.engines.rdkit.highlight).
        "highlightStyle": style.highlight_style,
        "rdkitOverrides": overrides,
    }


def drawn_bond_line_width(values: dict[str, Any], scale: float) -> float:
    """The ``bondLineWidth`` :func:`apply_draw_options` gives a drawer oversampled by *scale*."""
    # A fixed (unscaled) stroke is in canvas pixels, so it must grow with the oversampling.
    return float(values["bondLineWidth"]) * (1.0 if values["scaleBondWidth"] else scale)


def apply_draw_options(opts: Any, values: dict[str, Any], *, scale: float, font_file: str) -> None:
    """Write a snapshot into an RDKit ``MolDrawOptions``, oversampled by *scale*.

    The font file takes effect at the next ``DrawMolecule`` call, so callers that only
    draw text must call ``DrawMolecule(Chem.Mol())`` first.
    """
    opts.fixedBondLength = values["fixedBondLength"] * scale
    opts.scaleBondWidth = values["scaleBondWidth"]
    opts.bondLineWidth = drawn_bond_line_width(values, scale)
    opts.multipleBondOffset = values["multipleBondOffset"]
    opts.additionalAtomLabelPadding = values.get("additionalAtomLabelPadding", 0.0)
    font_size = max(1, round(values["fixedFontSize"] * scale))
    opts.minFontSize = 1
    opts.maxFontSize = max(1000, font_size)
    opts.fixedFontSize = font_size
    opts.padding = 0.0
    opts.fontFile = font_file
    opts.addStereoAnnotation = False
    opts.prepareMolsBeforeDrawing = True
    opts.clearBackground = False
    for index, label in values.get("atomLabels", {}).items():
        opts.atomLabels[index] = label
    opts.updateAtomPalette(values["atomPalette"])
    opts.setHighlightColour(values["highlightColour"][:3])
    for key in HIGHLIGHT_OPTIONS:
        if key in values:
            setattr(opts, key, values[key])
