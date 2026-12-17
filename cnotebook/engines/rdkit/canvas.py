"""Canvas for placeholders and composed images drawn by the RDKit engine."""

from __future__ import annotations

import io
import re
from typing import Literal

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point2D

from cnotebook.core.types import Color, RenderedImage
from cnotebook.engines.rdkit.display import RDKitDisplay, add_png_density
from cnotebook.engines.rdkit.fonts import font_path
from cnotebook.engines.rdkit.style import LIBERATION_CAP_HEIGHT

_ALIGN = {"center": 0, "left": 1, "right": 2}
_WHITE = Color(255, 255, 255)


def _nest_svg(svg: str, x: float, y: float, width: float, height: float) -> str:
    """Return *svg* as a nested ``<svg>`` element placed at (x, y) with the given size."""
    body = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg.strip())
    root = re.match(r"<svg\b[^>]*>", body)
    if root is None:
        raise ValueError("display SVG has no root element")
    tag = re.sub(r"\s(width|height|x|y)='[^']*'", "", root.group(0))
    tag = tag[:-1] + f" x='{x}' y='{y}' width='{width}' height='{height}'>"
    return tag + body[root.end():]


class RDKitCanvas:
    """Records text and displays, then draws them in :meth:`finish`.

    Text is drawn above displays. ``draw_text``'s *y* is the text baseline, as in
    OpenEye's ``OEImage.DrawText``.
    """

    def __init__(self, width: float, height: float, image_format: str, *, scale: float = 1.0) -> None:
        if image_format not in ("png", "svg"):
            raise ValueError(f"RDKitCanvas cannot write {image_format!r}; use 'png' or 'svg'")
        self.width = float(width)
        self.height = float(height)
        self._format = image_format
        self._scale = scale if image_format == "png" else 1.0
        self._texts: list[tuple[float, float, str, float, Color, str, bool]] = []
        self._displays: list[tuple[RDKitDisplay, float, float, float, float]] = []

    def draw_text(self, x: float, y: float, text: str, *, size: float, color: Color,
                  align: Literal["left", "center", "right"] = "center", bold: bool = False) -> None:
        self._texts.append((x, y, text, size, color, align, bold))

    def draw_display(self, display: object, x: float, y: float, width: float, height: float) -> None:
        if not isinstance(display, RDKitDisplay):
            raise TypeError(f"RDKitCanvas can only draw RDKitDisplay objects (got {type(display).__name__})")
        self._displays.append((display, x, y, width, height))

    def _text_layer(self, image_format: str, bold: bool) -> bytes | None:
        """The recorded regular or *bold* text drawn on a transparent full-canvas layer, or ``None`` without any."""
        texts = [t for t in self._texts if t[6] is bold]
        if not texts:
            return None
        s = self._scale
        width_px, height_px = max(1, round(self.width * s)), max(1, round(self.height * s))
        drawer_cls = rdMolDraw2D.MolDraw2DCairo if image_format == "png" else rdMolDraw2D.MolDraw2DSVG
        drawer = drawer_cls(width_px, height_px)
        opts = drawer.drawOptions()
        # rdkit-stubs types these property setters as (*args, **kwargs), so mypy rejects a plain assignment.
        opts.fontFile = font_path(bold=bold)  # type: ignore[assignment]
        opts.clearBackground = False  # type: ignore[assignment]
        opts.maxFontSize = 1000  # type: ignore[assignment]
        opts.minFontSize = 1  # type: ignore[assignment]
        # The font file is loaded by the next DrawMolecule call, so draw an empty molecule.
        drawer.DrawMolecule(Chem.Mol())
        for x, y, text, size, color, align, _bold in texts:
            drawer.SetFontSize(size * s)
            drawer.SetColour(color.to_floats())
            centre = y - LIBERATION_CAP_HEIGHT * size / 2
            drawer.DrawString(text, Point2D(x * s, centre * s), _ALIGN[align], rawCoords=True)
        drawer.FinishDrawing()
        text = drawer.GetDrawingText()
        # The Cairo drawer gives PNG bytes, the SVG drawer a str.
        return text.encode("utf-8") if isinstance(text, str) else text

    def _finish_svg(self) -> bytes:
        w, h = self.width, self.height
        parts = [
            "<?xml version='1.0' encoding='iso-8859-1'?>",
            (
                "<svg version='1.1' xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' "
                f"width='{round(w)}px' height='{round(h)}px' viewBox='0 0 {round(w)} {round(h)}'>"
            ),
            f"<rect x='0' y='0' width='{w}' height='{h}' style='fill:{_WHITE.hex()};stroke:none'/>",
        ]
        for display, x, y, dw, dh in self._displays:
            parts.append(_nest_svg(display.render("svg", 1.0).decode("utf-8"), x, y, dw, dh))
        for bold in (False, True):
            layer = self._text_layer("svg", bold)
            if layer is not None:
                parts.append(_nest_svg(layer.decode("utf-8"), 0, 0, w, h))
        parts.append("</svg>")
        return "\n".join(parts).encode("utf-8")

    def _finish_png(self) -> bytes:
        from PIL import Image  # Pillow is an RDKit dependency

        s = self._scale
        size = (max(1, round(self.width * s)), max(1, round(self.height * s)))
        image = Image.new("RGBA", size, (255, 255, 255, 255))
        for display, x, y, dw, dh in self._displays:
            tile = Image.open(io.BytesIO(display.render("png", s))).convert("RGBA")
            target = (max(1, round(dw * s)), max(1, round(dh * s)))
            if tile.size != target:
                tile = tile.resize(target)
            image.alpha_composite(tile, (round(x * s), round(y * s)))
        for bold in (False, True):
            layer = self._text_layer("png", bold)
            if layer is not None:
                image.alpha_composite(Image.open(io.BytesIO(layer)).convert("RGBA"))
        out = io.BytesIO()
        image.save(out, format="PNG")
        return add_png_density(out.getvalue())

    def finish(self) -> RenderedImage:
        """Draw everything recorded and return the image."""
        if self._format == "svg":
            return RenderedImage(self._finish_svg(), "image/svg+xml", self.width, self.height)
        return RenderedImage(self._finish_png(), "image/png", self.width, self.height)
