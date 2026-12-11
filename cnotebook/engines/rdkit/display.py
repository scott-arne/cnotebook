"""The RDKit counterpart of OpenEye's ``OE2DMolDisplay``."""

from __future__ import annotations

import copy as _copy
from dataclasses import dataclass, field
from typing import Any

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point2D

from cnotebook.core.types import Color
from cnotebook.engines.rdkit.style import LIBERATION_CAP_HEIGHT, TITLE_BASELINE_FACTOR, apply_draw_options


@dataclass
class RDKitDisplay:
    """A prepared molecule plus everything needed to draw it.

    Context callbacks registered for ``"rdkit"`` (or for every engine) receive the
    per-render copy and may change any field. ``mol``, ``width`` and ``height`` satisfy
    the rdpandas/rdpolars ``MolDisplay`` protocol.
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
    font_file: str = ""
    bond_px: float = 0.0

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
        )

    def title_band(self) -> float:
        """Height of the title band in logical pixels (0 when no title is drawn)."""
        if not self.title or self.title_location not in ("top", "bottom"):
            return 0.0
        return float(self.draw_options.get("titleBand", 0.0))

    def render(self, image_format: str, scale: float = 1.0) -> bytes:
        """Draw the display.

        :param image_format: ``"png"`` or ``"svg"``.
        :param scale: Oversampling factor; the canvas is ``width * scale`` by ``height * scale``.
        :returns: Encoded image bytes.
        :raises ValueError: If *image_format* is not supported.
        """
        if image_format not in ("png", "svg"):
            raise ValueError(f"RDKitDisplay cannot render {image_format!r}; use 'png' or 'svg'")
        values = self.draw_options
        margin_x = float(values["marginX"])
        margin_y = float(values["marginY"])
        band = self.title_band()
        width_px = max(1, round(self.width * scale))
        height_px = max(1, round(self.height * scale))
        panel_w = max(1, round((self.width - 2 * margin_x) * scale))
        panel_h = max(1, round((self.height - band - 2 * margin_y) * scale))
        drawer_cls = rdMolDraw2D.MolDraw2DCairo if image_format == "png" else rdMolDraw2D.MolDraw2DSVG
        drawer = drawer_cls(width_px, height_px, panel_w, panel_h)
        apply_draw_options(drawer.drawOptions(), values, scale=scale, font_file=self.font_file)
        if values["background"] is not None:
            # RDKit clears only the panel, so the title band is filled here.
            drawer.SetFillPolys(True)
            drawer.SetColour(values["background"])
            drawer.DrawRect(Point2D(0, 0), Point2D(width_px, height_px), rawCoords=True)
        top = margin_y + (band if self.title_location == "top" else 0.0)
        drawer.SetOffset(round(margin_x * scale), round(top * scale))
        self._draw_structure(drawer)
        if band:
            self._draw_title(drawer, scale, band)
        drawer.FinishDrawing()
        data = drawer.GetDrawingText()
        return data if isinstance(data, bytes) else data.encode("utf-8")

    def _draw_structure(self, drawer: Any) -> None:
        if self.multi_highlights:
            atom_map: dict[int, list[tuple[float, ...]]] = {}
            bond_map: dict[int, list[tuple[float, ...]]] = {}
            for atoms, bonds in self.multi_highlights:
                for index, colours in atoms.items():
                    atom_map.setdefault(index, []).extend(c.to_floats() for c in colours)
                for index, colours in bonds.items():
                    bond_map.setdefault(index, []).extend(c.to_floats() for c in colours)
            style = rdMolDraw2D.MultiColourHighlightStyle
            drawer.drawOptions().multiColourHighlightStyle = style.Lasso if self.lasso else style.CircleAndLine
            drawer.DrawMoleculeWithHighlights(
                self.mol, "", atom_map, bond_map, dict(self.atom_radii),
                {k: round(v) for k, v in self.bond_width_multipliers.items()},
            )
            return
        drawer.DrawMolecule(
            self.mol,
            highlightAtoms=list(self.highlight_atoms),
            highlightAtomColors={k: c.to_floats() for k, c in self.highlight_atoms.items()},
            highlightBonds=list(self.highlight_bonds),
            highlightBondColors={k: c.to_floats() for k, c in self.highlight_bonds.items()},
            highlightAtomRadii=dict(self.atom_radii),
        )

    def _draw_title(self, drawer: Any, scale: float, band: float) -> None:
        values = self.draw_options
        size = float(values["titleFontSize"])
        drawer.SetOffset(0, 0)
        drawer.SetFontSize(size * scale)
        drawer.SetColour(values["titleColour"])
        band_top = 0.0 if self.title_location == "top" else self.height - band
        baseline = band_top + band / 2 + TITLE_BASELINE_FACTOR * size + float(values["titleBaselineShift"])
        # DrawString centres text vertically on the point; capitals span the cap height.
        centre = baseline - LIBERATION_CAP_HEIGHT * size / 2
        drawer.DrawString(self.title, Point2D(self.width / 2 * scale, centre * scale), 0, rawCoords=True)
