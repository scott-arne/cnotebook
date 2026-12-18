import base64

from tests.svg_html import inline_svgs, svg_count


def _img(svg: str, quote: str = "'") -> str:
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"<img src={quote}data:image/svg+xml;charset=utf-8;base64,{b64}{quote} style='width:10px' />"


def test_inline_svgs_round_trips_one_image():
    svg = "<svg><text>90°</text></svg>"
    assert inline_svgs(f"<div>{_img(svg)}</div>") == f"<div>{svg}</div>"


def test_inline_svgs_round_trips_two_images_and_double_quotes():
    a, b = "<svg>a</svg>", "<svg>b°</svg>"
    assert inline_svgs(_img(a) + "|" + _img(b, '"')) == a + "|" + b


def test_inline_svgs_leaves_png_and_plain_text_alone():
    text = "<img src='data:image/png;base64,iVBORw0KGgo=' style='width:1px' /> plain"
    assert inline_svgs(text) == text


def test_svg_count():
    png = "<img src='data:image/png;base64,iVBORw0KGgo=' />"
    assert svg_count("") == 0
    assert svg_count(png) == 0
    assert svg_count(_img("<svg/>") + png + _img("<svg/>")) == 2
