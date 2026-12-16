"""PNG density metadata, written the way OpenEye writes it on macOS.

Both engines oversample PNGs by the device pixel ratio and rely on a 144 dpi density to
open them at their logical size in image viewers (``pHYs``) and browsers (``eXIf``).
RDKit writes no density at all and OpenEye's Linux build writes none either, so the
engines stamp it here. The module imports neither toolkit.
"""

from __future__ import annotations

import struct
import zlib

PNG_DPI = 144
"""Density OpenEye writes into every PNG on macOS, whatever the device pixel ratio."""
_PIXELS_PER_METRE = round(PNG_DPI / 0.0254)
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_DENSITY_CHUNKS = (b"pHYs", b"eXIf")


def _png_chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def _exif(width: int, height: int) -> bytes:
    """A big-endian Exif block laid out as OpenEye writes it.

    IFD0 holds XResolution and YResolution (144/1), ResolutionUnit (inch) and the Exif IFD
    pointer; the Exif IFD holds PixelXDimension and PixelYDimension, which Chromium needs
    before it uses the resolution for an image's intrinsic size.
    """
    def entry(tag: int, kind: int, value: bytes) -> bytes:
        return struct.pack(">HHI", tag, kind, 1) + value

    long_type, rational_type, short_type = 4, 5, 3
    x_res, y_res, exif_ifd = 62, 70, 78  # offsets after the header and the 4-entry IFD0
    ifd0 = (
        struct.pack(">H", 4)
        + entry(0x011A, rational_type, struct.pack(">I", x_res))
        + entry(0x011B, rational_type, struct.pack(">I", y_res))
        + entry(0x0128, short_type, struct.pack(">HH", 2, 0))
        + entry(0x8769, long_type, struct.pack(">I", exif_ifd))
        + struct.pack(">I", 0)
    )
    resolution = struct.pack(">II", PNG_DPI, 1)
    exif = (
        struct.pack(">H", 2)
        + entry(0xA002, long_type, struct.pack(">I", width))
        + entry(0xA003, long_type, struct.pack(">I", height))
        + struct.pack(">I", 0)
    )
    return b"MM\x00\x2a" + struct.pack(">I", 8) + ifd0 + resolution * 2 + exif


def add_png_density(data: bytes) -> bytes:
    """Return the PNG *data* with OpenEye's density metadata.

    OpenEye PNGs carry ``pHYs`` (read by image viewers) and ``eXIf`` (read by browsers)
    at :data:`PNG_DPI`; without them a PNG oversampled at device pixel ratio 2 opens at
    twice its size. Both chunks go before the first ``IDAT`` and the image data is not
    re-encoded. Existing ``pHYs`` and ``eXIf`` chunks are replaced.

    :raises ValueError: If *data* is not a PNG.
    """
    if not data.startswith(_PNG_SIGNATURE):
        raise ValueError("not PNG data")
    out, pos, inserted = [data[:8]], 8, False
    width = height = 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if kind == b"IHDR":
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
        if kind == b"IDAT" and not inserted:
            out.append(_png_chunk(b"eXIf", _exif(width, height)))
            out.append(_png_chunk(b"pHYs", struct.pack(">IIB", _PIXELS_PER_METRE, _PIXELS_PER_METRE, 1)))
            inserted = True
        if kind not in (b"pHYs", b"eXIf"):
            out.append(data[pos:end])
        pos = end
    return b"".join(out)


def ensure_png_density(data: bytes) -> bytes:
    """Return *data* with density metadata, stamping it only where it has none.

    A PNG that already carries ``pHYs`` or ``eXIf`` (OpenEye on macOS writes both) is
    returned unchanged, so its bytes stay identical; one with neither gets
    :func:`add_png_density`.

    :raises ValueError: If *data* is not a PNG.
    """
    if not data.startswith(_PNG_SIGNATURE):
        raise ValueError("not PNG data")
    pos = 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        if kind in _DENSITY_CHUNKS:
            return data
        if kind == b"IDAT":
            break
        pos += 12 + length
    return add_png_density(data)
