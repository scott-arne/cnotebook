"""Alert highlighting and summary images on RDKit molecules (spec D9)."""

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem

from cnotebook.core.depiction import highlight_alerts, render_summary, summary_image
from cnotebook.core.types import RenderedImage
from tests.svg_html import inline_svgs

PHENOL = Chem.MolFromSmiles("c1ccccc1O")
GROUPS = [("phenol OH", "#FF0000", ((6,),)), ("ring", None, ((0, 1, 2, 3, 4, 5),))]
PATHS = [("tree A", [("has ring", True, "1 match")], ("flagged", "#C00000", "contains a phenol"))]


class TestSummaryImages:
    """highlight_alerts, summary_image and render_summary through Canvas."""

    def test_highlight_alerts_returns_an_image(self):
        """Overlapping groups render in ball-and-stick on RDKit."""
        image = highlight_alerts(PHENOL, GROUPS)
        assert isinstance(image, RenderedImage)
        assert image.data

    @pytest.mark.parametrize("fmt", ["png", "svg"])
    def test_summary_image(self, fmt):
        """The composed image has the molecule and the path text."""
        from cnotebook.core.context import create_local_context

        image = summary_image(PHENOL, GROUPS, PATHS, ctx=create_local_context(image_format=fmt))
        assert image.mime_type == ("image/png" if fmt == "png" else "image/svg+xml")

    @pytest.mark.parametrize("fmt,marker", [("html", "<"), ("png", "<img"), ("svg", "<svg")])
    def test_render_summary(self, fmt, marker):
        """Each output format renders for an RDKit molecule."""
        html = render_summary(PHENOL, GROUPS, PATHS, format=fmt)
        assert marker in (inline_svgs(html) if fmt == "svg" else html)

    def test_svg_summary_carries_the_group_and_path_colours(self):
        from cnotebook.core.context import create_local_context

        svg = summary_image(PHENOL, GROUPS, PATHS, ctx=create_local_context(image_format="svg")).data.decode().upper()
        assert "#FF0000" in svg and "#C00000" in svg      # the phenol OH highlight and the terminal's colour

    def test_html_summary_names_every_path_step_and_group(self):
        html = render_summary(PHENOL, GROUPS, PATHS, format="html")
        for text in ("tree A", "has ring", "1 match", "contains a phenol", "phenol OH"):
            assert text in html

    def test_input_molecule_is_not_modified(self):
        """Summary rendering works on a copy."""
        before = Chem.MolToMolBlock(PHENOL)
        render_summary(PHENOL, GROUPS, PATHS, format="png")
        assert Chem.MolToMolBlock(PHENOL) == before
