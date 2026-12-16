"""OpenEye implementation of the Canvas protocol."""

from __future__ import annotations

from typing import Any, Literal

from openeye import oedepict

from cnotebook.core.png_density import ensure_png_density
from cnotebook.core.types import Color, RenderedImage
from cnotebook.core.vocabulary import IMAGE_FORMATS
from cnotebook.engines.openeye.convert import alignment_int, oe_color

_MIME = {"png": "image/png", "svg": "image/svg+xml"}
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Placeholder text uses OpenEye's Arial family, as 4.x does; both engines draw placeholders
# in a sans family whatever the style says.
_FONT_FAMILY = oedepict.OEFontFamily_Arial


def encode_oeimage(image_format: str, image: Any) -> bytes:
    """Encode an ``OEImage``, giving a PNG the 144 dpi density OpenEye writes on macOS.

    OpenEye's Linux build writes PNGs without ``pHYs`` or ``eXIf``, so an image oversampled
    at device pixel ratio 2 would open at twice its size; a PNG that already has the
    density is returned byte for byte as OpenEye wrote it.

    :param image_format: ``"png"`` or ``"svg"``.
    :param image: The ``OEImage`` to encode.
    :returns: The encoded image.
    """
    data = bytes(oedepict.OEWriteImageToString(image_format, image))
    # Only real PNG bytes are stamped: anything else is handed back as OpenEye returned it
    # rather than failing a render over metadata.
    return ensure_png_density(data) if image_format == "png" and data.startswith(_PNG_SIGNATURE) else data


class OpenEyeCanvas:
    """An ``OEImage`` with logical coordinates; ``scale`` oversamples the raster.

    :param width: Logical width.
    :param height: Logical height.
    :param image_format: ``"png"`` or ``"svg"``.
    :param scale: Device pixels per logical pixel.
    """

    def __init__(self, width: float, height: float, image_format: str, *, scale: float = 1.0) -> None:
        if image_format not in IMAGE_FORMATS:
            raise ValueError(f"image_format must be one of {IMAGE_FORMATS} (got {image_format!r})")
        self.width = width
        self.height = height
        self.image_format = image_format
        self.scale = scale
        # At scale 1 the arguments go to OEImage unchanged, exactly as the 4.x placeholders
        # pass them; an oversampled canvas truncates like 4.x _render_display_image.
        self.image: Any = (oedepict.OEImage(width, height) if scale == 1.0 else
                           oedepict.OEImage(max(1, int(width * scale)), max(1, int(height * scale))))

    def draw_text(self, x: float, y: float, text: str, *, size: float, color: Color,
                  align: Literal["left", "center", "right"] = "center", bold: bool = False) -> None:
        """Draw *text* anchored at ``(x, y)`` in logical coordinates."""
        font = oedepict.OEFont(
            _FONT_FAMILY,
            oedepict.OEFontStyle_Bold if bold else oedepict.OEFontStyle_Normal,
            int(size * self.scale),
            alignment_int(align),
            oe_color(color),
        )
        self.image.DrawText(oedepict.OE2DPoint(x * self.scale, y * self.scale), text, font)

    def draw_display(self, display: Any, x: float, y: float, width: float, height: float) -> None:
        """Render an ``OE2DMolDisplay`` into the given logical rectangle."""
        if (x, y, width, height) == (0, 0, self.width, self.height):
            oedepict.OERenderMolecule(self.image, display)
            return
        frame = oedepict.OEImageFrame(self.image, width * self.scale, height * self.scale,
                                      oedepict.OE2DPoint(x * self.scale, y * self.scale))
        oedepict.OERenderMolecule(frame, display)

    def finish(self) -> RenderedImage:
        """Encode the image in the canvas's format."""
        data = encode_oeimage(self.image_format, self.image)
        return RenderedImage(data, _MIME[self.image_format], float(self.width), float(self.height))
