"""OpenEye helpers behind the 4.x names that take or return ``OEImage`` objects.

``cnotebook.core.render`` imports this module only when one of those names is called, so
importing ``cnotebook.core.render`` imports no toolkit. The functions here keep the 4.x call
sequence; ``cnotebook.core.render`` names they call are looked up on that module at call time,
which is where the existing tests patch them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

from openeye import oechem, oedepict

from cnotebook.core.types import RenderedImage
from cnotebook.engines.openeye.canvas import OpenEyeCanvas
from cnotebook.engines.openeye.depict import render_oeimage

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext

PlaceholderKind = Literal["empty", "invalid", "exceeds", "apo"]


def rendered_from_oeimage(image: Any, ctx: CNotebookContext) -> RenderedImage:
    """Encode an ``OEImage`` in the context's format; the logical size is the image size."""
    data = bytes(oedepict.OEWriteImageToString(ctx.image_format, image))
    return RenderedImage(data, ctx.image_mime_type, image.GetWidth(), image.GetHeight())


def display_oeimage(display: Any, ctx: CNotebookContext) -> Any:
    """The 4.x ``_render_display_image``: PNG oversampled by ``device_pixel_ratio``.

    The logical size is attached as ``_cnotebook_logical_size`` for callers that hand the
    image to ``oeimage_to_html`` without passing it.
    """
    scale = ctx.device_pixel_ratio if ctx.image_format == "png" else 1.0
    image = render_oeimage(display, scale)
    image._cnotebook_logical_size = (display.GetWidth(), display.GetHeight())
    return image


def placeholder_oeimage(kind: PlaceholderKind, *, ctx: CNotebookContext, title: str = "") -> Any:
    """A placeholder drawn through :class:`OpenEyeCanvas`, returned as its ``OEImage``."""
    from cnotebook.core.render import _draw_placeholder, placeholder_size

    width, height = placeholder_size(ctx)
    canvas = OpenEyeCanvas(width, height, ctx.image_format)
    _draw_placeholder(canvas, kind, ctx, title)
    return canvas.image


def exceeds_oeimage(mol: Any, *, ctx: CNotebookContext) -> Any:
    """The 4.x ``_create_exceeds_heavy_atoms_image``."""
    return placeholder_oeimage("exceeds", ctx=ctx, title=str(mol.GetTitle()))


def molecule_oeimage(mol: Any, *, ctx: CNotebookContext) -> Any:
    """The 4.x ``oemol_to_image``: placeholders, or the display rendered at its own size."""
    from cnotebook.core import render

    if mol.IsValid():
        if ctx.max_heavy_atoms is not None and oechem.OECount(mol, oechem.OEIsHeavy()) > ctx.max_heavy_atoms:
            return render._create_exceeds_heavy_atoms_image(mol, ctx=ctx)
        return render_oeimage(render.oemol_to_disp(mol, ctx=ctx), None)
    return placeholder_oeimage("empty" if mol.NumAtoms() == 0 else "invalid", ctx=ctx)
