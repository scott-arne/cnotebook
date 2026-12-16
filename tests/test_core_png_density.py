"""PNG density metadata shared by both engines (cnotebook.core.png_density)."""

import struct
import zlib

import pytest

from cnotebook.core.png_density import PNG_DPI, add_png_density, ensure_png_density


def _chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    """(type, body) for every chunk of *data*, checking each CRC."""
    chunks, pos = [], 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        assert struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0] == zlib.crc32(kind + body)
        chunks.append((kind, body))
        pos += 12 + length
    return chunks


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def _png(*extra: bytes, width: int = 30, height: int = 20) -> bytes:
    """A white RGB PNG built with the standard library, with *extra* chunks before IDAT.

    Pillow is not installed with the OpenEye-only extras, so the tests do not use it.
    """
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\x00" + b"\xff" * 3 * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + b"".join(extra)
            + _chunk(b"IDAT", zlib.compress(rows)) + _chunk(b"IEND", b""))


def _bare_png() -> bytes:
    """A PNG with no density chunks, as OpenEye's Linux build writes them."""
    return _png()


def test_density_is_144_dpi():
    assert PNG_DPI == 144


def test_add_png_density_writes_both_chunks_before_the_image_data():
    data = add_png_density(_bare_png())
    kinds = [kind for kind, _ in _chunks(data)]
    assert dict(_chunks(data))[b"pHYs"] == struct.pack(">IIB", 5669, 5669, 1)
    assert kinds.index(b"eXIf") < kinds.index(b"IDAT") and kinds.index(b"pHYs") < kinds.index(b"IDAT")


def test_ensure_png_density_stamps_a_png_without_density():
    bare = _bare_png()
    assert ensure_png_density(bare) == add_png_density(bare)


def test_ensure_png_density_leaves_a_png_with_density_byte_identical():
    """macOS OpenEye already writes both chunks; its bytes, and the goldens, must not change."""
    data = _png(_chunk(b"pHYs", struct.pack(">IIB", 2835, 2835, 1)))  # 72 dpi
    assert ensure_png_density(data) is data


def test_ensure_png_density_rejects_other_data():
    with pytest.raises(ValueError, match="not PNG data"):
        ensure_png_density(b"<svg/>")
