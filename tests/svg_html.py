"""Helpers that let tests inspect SVG depictions embedded as img data URIs."""

import base64
import re

SVG_DATA_URI = re.compile(r"data:image/svg\+xml;charset=utf-8;base64,([A-Za-z0-9+/=]+)")

_SVG_IMG_TAG = re.compile(
    r"<img\b[^>]*?\bsrc=(['\"])data:image/svg\+xml;charset=utf-8;base64,([A-Za-z0-9+/=]+)\1[^>]*?/?>"
)


def inline_svgs(html: str) -> str:
    """Replace embedded SVG img tags with the decoded SVG text.

    Lets tests inspect SVG depictions that cnotebook embeds as img data URIs.

    :param html: HTML that may contain SVG data URI images.
    :returns: The HTML with each such img tag replaced by its decoded SVG.
    """
    return _SVG_IMG_TAG.sub(lambda m: base64.b64decode(m.group(2)).decode("utf-8"), html)


def svg_count(html: str) -> int:
    """Count the SVG data URIs embedded in *html*."""
    return len(SVG_DATA_URI.findall(html))
