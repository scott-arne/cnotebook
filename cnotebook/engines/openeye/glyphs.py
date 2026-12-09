"""Bond glyph that draws fingerprint-overlap colours under bonds."""

from __future__ import annotations

from collections.abc import Mapping

from openeye import oedepict, oegrapheme

from cnotebook.core.types import Color
from cnotebook.engines.openeye.convert import oe_color


class BondColorGlyph(oegrapheme.OEBondGlyphBase):
    """Draws a line in the bond's colour on the layer below the structure.

    The drawing calls are those of the 4.x ``ColorBondByOverlapScore`` glyph (pen width a
    third of the display scale), so OpenEye output is unchanged. Like that glyph it relies on
    the base class's ``CreateCopy``.
    """

    def __init__(self, colors: Mapping[tuple[int, int], Color], width_scale: float = 1.0):
        oegrapheme.OEBondGlyphBase.__init__(self)
        self._colors = dict(colors)
        self._width_scale = width_scale

    # OpenEye callback names are PascalCase by contract
    def RenderGlyph(self, disp, bond):
        bdisp = disp.GetBondDisplay(bond)
        if bdisp is None or not bdisp.IsVisible():
            return False
        key = (min(bond.GetBgnIdx(), bond.GetEndIdx()), max(bond.GetBgnIdx(), bond.GetEndIdx()))
        color = self._colors.get(key)
        if color is None:
            return False
        pen_color = oe_color(color)
        pen = oedepict.OEPen(pen_color, pen_color, oedepict.OEFill_Off, disp.GetScale() / 3.0 * self._width_scale)
        disp.GetLayer(oedepict.OELayerPosition_Below).DrawLine(
            disp.GetAtomDisplay(bond.GetBgn()).GetCoords(),
            disp.GetAtomDisplay(bond.GetEnd()).GetCoords(),
            pen,
        )
        return True
