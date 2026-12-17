"""The RDKit counterpart of OpenEye's ``OE2DMolDisplay``."""

from __future__ import annotations

import copy as _copy
import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from typing import TYPE_CHECKING, Any

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point2D

from cnotebook.core.png_density import add_png_density
from cnotebook.core.types import Color
from cnotebook.engines.rdkit.depict import bond_unit_length
from cnotebook.engines.rdkit.style import LIBERATION_CAP_HEIGHT, TITLE_BASELINE_FACTOR, apply_draw_options

if TYPE_CHECKING:
    from cnotebook.styles import Style

_INK_SLACK_PX = 0.5
"""Pixels by which the measured ink may exceed the panel and still count as fitting (rounding)."""
_MEASURED_OPTIONS = ("fixedBondLength", "scaleBondWidth", "bondLineWidth", "multipleBondOffset", "fixedFontSize",
                     "atomLabels")
"""Draw options the measured ink depends on (the geometry ``apply_draw_options`` sets)."""
_DRAWN_PRIVATE_ATOM_PROPS = ("_displayLabel", "_displayLabelW")
"""Private atom properties RDKit draws in place of the atom symbol (probed on RDKit 2026.09)."""


def measured_key(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> str:
    """Fingerprint of what ``make_display`` measures: the molecule, its coordinates and the drawing geometry.

    Callbacks run after the measurement and may change the molecule, its coordinates or
    its labels; ``RDKitDisplay`` uses the measured ink and placement only while this
    fingerprint still matches. Public molecule, atom and bond properties are included
    (``molNote``, atom and bond notes, map numbers); private and computed ones, which
    drawing may add, are not, except the private atom labels RDKit draws
    (``_displayLabel`` and ``_displayLabelW``).
    """
    pickle_options = (Chem.PropertyPickleOptions.MolProps | Chem.PropertyPickleOptions.AtomProps
                      | Chem.PropertyPickleOptions.BondProps)
    digest = hashlib.blake2b(mol.ToBinary(pickle_options), digest_size=16)
    digest.update(repr([(atom.GetIdx(), prop, atom.GetProp(prop)) for atom in mol.GetAtoms()
                        for prop in _DRAWN_PRIVATE_ATOM_PROPS if atom.HasProp(prop)]).encode())
    digest.update(repr([values.get(key) for key in _MEASURED_OPTIONS]).encode())
    digest.update(font_file.encode())
    return digest.hexdigest()


@dataclass
class HighlightLayer:
    """The highlights one display rule added, with the RDKit settings that rule draws them with.

    RDKit has one set of highlight options per drawing call, so rules whose settings
    differ are drawn by separate calls (see :func:`cnotebook.engines.rdkit.highlight.draw_structure`).

    :param multi: Whether the layer goes through ``DrawMoleculeWithHighlights``.
    :param options: ``MolDrawOptions`` values for the layer; a multi-colour layer holds
        ``multiColourHighlightStyle`` as ``"lasso"`` or ``"circle_and_line"``.
    :param atoms: Atom index to colours (one colour for a single-colour layer).
    :param bonds: RDKit bond index to colours.
    :param radii: Atom index to highlight radius.
    """

    multi: bool
    options: dict[str, Any]
    atoms: dict[int, list[Color]] = field(default_factory=dict)
    bonds: dict[int, list[Color]] = field(default_factory=dict)
    radii: dict[int, float] = field(default_factory=dict)


@dataclass(eq=False)
class RDKitDisplay:
    """A prepared molecule plus everything needed to draw it.

    Context callbacks registered for ``"rdkit"`` (or for every engine) receive the
    per-render copy and may change any field. ``mol``, ``width`` and ``height`` satisfy
    the rdpandas/rdpolars ``MolDisplay`` protocol. Displays compare and hash by identity,
    like OpenEye displays, so pandas can index them. ``highlight_layers`` keeps each display
    rule's highlights apart; the other highlight fields hold all of them together.
    ``layout`` builds a fresh display for a molecule with the settings this one was made
    with; :func:`cnotebook.engines.rdkit.render.relayout` uses it after an aligner moves the atoms.
    ``laid_out`` holds the size, bond length and layout draw options as the layout set
    them, so a relayout can tell which of them a callback changed since.
    """

    mol: Chem.Mol
    width: float
    height: float
    draw_options: dict[str, Any]
    title: str
    title_location: str
    highlight_atoms: dict[int, Color] = field(default_factory=dict)
    highlight_bonds: dict[int, Color] = field(default_factory=dict)
    atom_radii: dict[int, float] = field(default_factory=dict)
    bond_width_multipliers: dict[int, float] = field(default_factory=dict)
    multi_highlights: list[tuple[dict[int, list[Color]], dict[int, list[Color]]]] = field(default_factory=list)
    lasso: bool = False
    style_name: str = "openeye"
    font_file: str = field(default="", repr=False)
    bond_px: float = 0.0
    highlight_layers: list[HighlightLayer] = field(default_factory=list)
    layout: Callable[[Chem.Mol], RDKitDisplay] | None = field(default=None, repr=False, compare=False)
    style: Style | None = field(default=None, repr=False, compare=False)
    laid_out: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)
    _cache: dict[tuple[Any, ...], Any] = field(default_factory=dict, init=False, repr=False, compare=False)

    def _layout_key(self) -> tuple[Any, ...]:
        """Fingerprint of everything a drawing of this display depends on.

        Callbacks mutate fields in place (``draw_options``, the highlight dictionaries), so
        the key is built from the current values on every use and the cache needs no
        invalidation. The molecule is covered by :func:`measured_key` (coordinates and drawn
        properties); ``layout`` and ``style`` do not affect a drawing of this display.
        """
        skipped = {"mol", "layout", "style", "_cache"}
        return (measured_key(self.mol, self.draw_options, self.font_file),
                *(repr(getattr(self, f.name)) for f in fields(self) if f.name not in skipped))

    def copy(self) -> RDKitDisplay:
        """Deep copy, including the molecule, so a callback cannot reach the original."""
        return RDKitDisplay(
            mol=Chem.Mol(self.mol),
            width=self.width,
            height=self.height,
            draw_options=_copy.deepcopy(self.draw_options),
            title=self.title,
            title_location=self.title_location,
            highlight_atoms=_copy.deepcopy(self.highlight_atoms),
            highlight_bonds=_copy.deepcopy(self.highlight_bonds),
            atom_radii=dict(self.atom_radii),
            bond_width_multipliers=dict(self.bond_width_multipliers),
            multi_highlights=_copy.deepcopy(self.multi_highlights),
            lasso=self.lasso,
            style_name=self.style_name,
            font_file=self.font_file,
            bond_px=self.bond_px,
            highlight_layers=_copy.deepcopy(self.highlight_layers),
            layout=self.layout,
            style=self.style,
            laid_out=dict(self.laid_out),
        )

    def title_band(self) -> float:
        """Height of the title band in logical pixels (0 when the display reserves none).

        The band is kept for an empty title, as OpenEye keeps it for an untitled molecule.
        """
        if self.title_location not in ("top", "bottom"):
            return 0.0
        return float(self.draw_options.get("titleBand", 0.0))

    def render(self, image_format: str, scale: float = 1.0) -> bytes:
        """Draw the display.

        :param image_format: ``"png"`` or ``"svg"``.
        :param scale: Oversampling factor; the canvas is ``width * scale`` by ``height * scale``.
        :returns: Encoded image bytes; a PNG carries OpenEye's density metadata
            (:func:`add_png_density`). An SVG drawn in several highlight passes leaves out
            the invisible copies of the structure that the lower passes draw.
        :raises ValueError: If *image_format* is not supported.
        """
        if image_format not in ("png", "svg"):
            raise ValueError(f"RDKitDisplay cannot render {image_format!r}; use 'png' or 'svg'")
        from cnotebook.engines.rdkit.highlight import draws_hidden_passes, remove_hidden_elements

        data = self._drawer(image_format, scale).GetDrawingText()
        if image_format == "png":
            return add_png_density(data)
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        if draws_hidden_passes(self, scale):
            text = remove_hidden_elements(text)
        return text.encode("utf-8")

    def _drawer(self, image_format: str, scale: float = 1.0) -> Any:
        """The finished RDKit drawer; ``GetDrawCoords`` on it gives the drawn atom centres.

        With a placement the structure is drawn once to measure its ink and, when that ink
        needs moving, a second time at the shifted offset. The shift is cached per scale, so
        repeat draws of this display at that scale draw once. That is all the cache saves:
        the first draw still draws twice, and :meth:`Depiction.render` draws a fresh
        ``render_target`` copy whose cache is empty, so it draws twice on every call; only
        a held display drawn repeatedly saves. MolGrid draw counts are unchanged. The
        measuring pass stays because the shift is measured in device pixels, and a pass at
        another scale rounds differently.
        """
        values = self.draw_options
        margin_x = float(values["marginX"])
        margin_y = float(values["marginY"])
        band = self.title_band()
        width_px = max(1, round(self.width * scale))
        height_px = max(1, round(self.height * scale))
        panel_w = max(1, round((self.width - 2 * margin_x) * scale))
        panel_h = max(1, round((self.height - band - 2 * margin_y) * scale))
        top = margin_y + (band if self.title_location == "top" else 0.0)
        offset_x, offset_y = round(margin_x * scale), round(top * scale)
        full_scale = self._ink_fits(self.width, self.height - band)
        if full_scale:
            # RDKit fits its own label boxes, which are larger than the glyphs it draws,
            # into the panel and shrinks the structure below fixedBondLength when they do
            # not fit (glycine zwitterion by 5%). OpenEye draws at its scale whenever the
            # structure fits, so RDKit gets a panel three times as large with the same
            # centre: it then draws at fixedBondLength, centred where it was.
            offset_x, offset_y = offset_x - panel_w, offset_y - panel_h
            panel_w, panel_h = 3 * panel_w, 3 * panel_h
        drawer_cls = rdMolDraw2D.MolDraw2DCairo if image_format == "png" else rdMolDraw2D.MolDraw2DSVG
        from cnotebook.engines.rdkit.highlight import draw_structure  # display.py is imported by highlight.py

        def new_drawer() -> Any:
            drawer = drawer_cls(width_px, height_px, panel_w, panel_h)
            apply_draw_options(drawer.drawOptions(), values, scale=scale, font_file=self.font_file)
            return drawer

        def draw(offset: tuple[int, int]) -> Any:
            drawer = new_drawer()
            if values["background"] is not None:
                # RDKit clears only the panel, so the title band is filled here. Under
                # scaleBondWidth RDKit takes every line width from the scale of the molecule
                # being drawn, and fails before the first one (probed on RDKit 2026.09), so
                # the rectangle's edge, hidden in the fill colour, is drawn unscaled.
                opts = drawer.drawOptions()
                scaled = opts.scaleBondWidth
                opts.scaleBondWidth = False
                drawer.SetFillPolys(True)
                drawer.SetColour(values["background"])
                drawer.DrawRect(Point2D(0, 0), Point2D(width_px, height_px), rawCoords=True)
                opts.scaleBondWidth = scaled
            drawer.SetOffset(*offset)
            draw_structure(drawer, self, new_drawer)
            if band and self.title:
                self._draw_title(drawer, scale, band)
            drawer.FinishDrawing()
            return drawer

        if not (full_scale and "placement" in values):
            return draw((offset_x, offset_y))
        shift_key = ("shift", scale, self._layout_key())
        cached_shift = self._cache.get(shift_key)
        if cached_shift is not None:
            # A repeat render of an unchanged display skips the pre-pass that finds the shift.
            return draw((offset_x + cached_shift[0], offset_y + cached_shift[1]))
        drawer = draw((offset_x, offset_y))
        shift = self._placement_shift(drawer, scale, top, band)
        self._cache[shift_key] = shift
        if shift != (0, 0):
            drawer = draw((offset_x + shift[0], offset_y + shift[1]))
        return drawer

    def drawn_bond_px(self) -> float:
        """Bond length in pixels the structure is drawn at, as OpenEye's ``GetScale`` reports it.

        While the measured ink fits the canvas this is ``bond_px``. Otherwise RDKit fits the
        structure into the panel itself and draws it smaller (a fixed scale on a set canvas,
        a callback that invalidated the measurement, highlights); the scale is then read from
        the atom centres of an actual drawing, so it is the one RDKit draws at. RDKit never
        draws above ``fixedBondLength``, so the result is at most ``bond_px``.

        The measured scale is cached on this display, so one display draws once to read it,
        however often it is asked. A ``Depiction.render`` works on a fresh ``render_target``
        copy with an empty cache and does not benefit; the first read still costs a draw.
        """
        if self._ink_fits(self.width, self.height - self.title_band()):
            return self.bond_px
        conf = self.mol.GetConformer() if self.mol.GetNumConformers() else None
        if conf is None:
            return self.bond_px
        positions = conf.GetPositions()[:, :2]
        spans = positions.max(axis=0) - positions.min(axis=0)
        axis = int(spans.argmax())
        if spans[axis] < 1e-4:
            # One point (or atoms on top of each other): there is no drawn length to read.
            return self.bond_px
        scale_key = ("scale", self._layout_key())
        cached = self._cache.get(scale_key)
        if cached is not None:
            return float(cached)
        drawer = self._drawer("svg")
        drawn = [(p.x, p.y)[axis] for p in (drawer.GetDrawCoords(i) for i in range(self.mol.GetNumAtoms()))]
        px_per_unit = (max(drawn) - min(drawn)) / float(spans[axis])
        result = min(self.bond_px, px_per_unit * bond_unit_length(self.mol))
        self._cache[scale_key] = result
        return result

    def _placement_shift(self, drawer: Any, scale: float, top: float, band: float) -> tuple[int, int]:
        """Device pixels to move the structure by so it sits where OpenEye puts it.

        RDKit centres its own label boxes; OpenEye centres the point ``placement`` gives
        (relative to the middle of the atom centres; see ``render._anchor``). The move is
        limited so that RDKit's ink (``placement``'s box) stays on the canvas, half a pixel
        in from each edge so that rounding to whole device pixels cannot push it off.
        """
        anchor_x, anchor_y, ink_x0, ink_x1, ink_y0, ink_y1 = self.draw_options["placement"]
        points = [drawer.GetDrawCoords(i) for i in range(self.mol.GetNumAtoms())]
        if not points:
            return 0, 0
        mid_x = (min(p.x for p in points) + max(p.x for p in points)) / 2 / scale
        mid_y = (min(p.y for p in points) + max(p.y for p in points)) / 2 / scale
        area_x = self.width / 2
        area_y = top + (self.height - band - 2 * float(self.draw_options["marginY"])) / 2
        inset = _INK_SLACK_PX
        target_x = min(max(area_x - anchor_x, inset - ink_x0), self.width - inset - ink_x1)
        low = (band if self.title_location == "top" else 0.0) + inset
        high = self.height - (band if self.title_location == "bottom" else 0.0) - inset
        target_y = min(max(area_y - anchor_y, low - ink_y0), high - ink_y1)
        return round((target_x - mid_x) * scale), round((target_y - mid_y) * scale)

    def _ink_fits(self, width: float, height: float) -> bool:
        """Whether the drawn structure fits a *width* by *height* canvas area at ``fixedBondLength``.

        Reads ``inkExtent`` (bond length, width, height of the ink, set by ``make_display``).
        The ink may reach into the margins, as OpenEye's text and double-bond lines do; the
        layout keeps it on the canvas. False when the ink was measured at another bond length
        or for another molecule, coordinates or labels (a callback changed them; see
        :func:`measured_key`), when the canvas became too small for it, or when highlights
        are drawn, whose circles RDKit fits into the panel as well.
        """
        ink = self.draw_options.get("inkExtent")
        if ink is None or self.highlight_atoms or self.highlight_bonds or self.multi_highlights:
            return False
        bond, ink_w, ink_h = ink
        if bond != self.draw_options["fixedBondLength"] or ink_w > width + _INK_SLACK_PX \
                or ink_h > height + _INK_SLACK_PX:
            return False
        return self.draw_options.get("measuredKey") == measured_key(self.mol, self.draw_options, self.font_file)

    def _draw_title(self, drawer: Any, scale: float, band: float) -> None:
        values = self.draw_options
        size = float(values["titleFontSize"])
        drawer.SetOffset(0, 0)
        drawer.SetFontSize(size * scale)
        drawer.SetColour(values["titleColour"])
        # OpenEye puts a top title's baseline TITLE_BASELINE_FACTOR font sizes below the middle
        # of its band, and a bottom title's that far below the top of its band (measured for
        # image heights 80 to 300), so a bottom title's descenders stay on the canvas.
        band_top, band_offset = (0.0, band / 2) if self.title_location == "top" else (self.height - band, 0.0)
        baseline = band_top + band_offset + TITLE_BASELINE_FACTOR * size + float(values["titleBaselineShift"])
        # DrawString centres text vertically on the point; capitals span the cap height.
        centre = baseline - LIBERATION_CAP_HEIGHT * size / 2
        drawer.DrawString(self.title, Point2D(self.width / 2 * scale, centre * scale), 0, rawCoords=True)
