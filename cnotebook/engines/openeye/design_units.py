"""Design-unit depiction for the OpenEye engine, moved from 4.x ``core/render.py``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from openeye import oechem, oedepict

from cnotebook.core.types import RenderedImage
from cnotebook.engines.openeye.canvas import encode_oeimage
from cnotebook.engines.openeye.legacy import display_oeimage, placeholder_oeimage

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext
    from cnotebook.core.render import Depiction


def _draw_label(image: Any, scale: float = 1.0) -> None:
    """Draw the semi-transparent "OEDesignUnit" label in the lower right, in device pixels.

    :param image: Image to draw on.
    :param scale: Oversampling factor; padding and font size are multiplied by it.
    """
    padding = int(4 * scale)
    font = oedepict.OEFont(
        oedepict.OEFontFamily_Arial,
        oedepict.OEFontStyle_Bold,
        int(14 * scale),
        oedepict.OEAlignment_Right,
        oechem.OEColor(180, 180, 180, 128)
    )
    image.DrawText(
        oedepict.OE2DPoint(image.GetWidth() - padding, image.GetHeight() - padding),
        "OEDesignUnit",
        font
    )


def _ligand(du: Any) -> Any:
    lig = oechem.OEGraphMol()
    du.GetLigand(lig)
    return lig


def _over_limit(lig: Any, ctx: CNotebookContext) -> bool:
    return bool(lig.IsValid() and ctx.max_heavy_atoms is not None
                and oechem.OECount(lig, oechem.OEIsHeavy()) > ctx.max_heavy_atoms)


def ligand_depiction(du: Any, *, ctx: CNotebookContext, apply_callbacks: bool = True) -> Depiction | None:
    """The 4.x ``oedu_to_disp``: a depiction of the ligand, or ``None`` for apo or over-limit."""
    from cnotebook.core.render import _depiction_on, _openeye

    lig = _ligand(du)
    if lig.NumAtoms() == 0 or _over_limit(lig, ctx):
        return None
    return _depiction_on(_openeye(), lig, ctx, (), apply_callbacks)


def design_unit_oeimage(du: Any, *, ctx: CNotebookContext, dep: Depiction | None = None) -> Any:
    """The 4.x ``oedu_to_image``: labelled ligand, exceeds placeholder, or apo placeholder."""
    from cnotebook.core import render

    lig = _ligand(du)
    is_apo = lig.NumAtoms() == 0
    is_over_limit = not is_apo and _over_limit(lig, ctx)
    if dep is None:
        dep = render.oedu_to_disp(du, ctx=ctx)
    if dep is not None:
        image = display_oeimage(dep.drawn_display(ctx), ctx)
        # The image is oversampled only when the display could be drawn at device size.
        _draw_label(image, scale=image._cnotebook_scale)
        return image
    if is_over_limit:
        return placeholder_oeimage("exceeds", ctx=ctx, title=str(lig.GetTitle()))
    return placeholder_oeimage("apo", ctx=ctx)


def design_unit_image(du: Any, *, ctx: CNotebookContext) -> RenderedImage:
    """A design unit as a :class:`RenderedImage`; the ligand case keeps its logical size."""
    from cnotebook.core import render

    dep = render.oedu_to_disp(du, ctx=ctx)
    image = design_unit_oeimage(du, ctx=ctx, dep=dep)
    if dep is not None:
        width, height = image._cnotebook_logical_size
    else:
        width, height = image.GetWidth(), image.GetHeight()
    data = encode_oeimage(ctx.image_format, image)
    return RenderedImage(data, ctx.image_mime_type, width, height)
