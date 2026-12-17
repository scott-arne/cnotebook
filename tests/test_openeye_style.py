"""The OpenEye engine draws from the context's Style (spec B3)."""

import re
import subprocess
import sys
import warnings

import pytest

oechem = pytest.importorskip("openeye.oechem")
oedepict = pytest.importorskip("openeye.oedepict")

# The engine package raises at import time when OEChem is unlicensed, so skip before importing it.
if not oechem.OEChemIsLicensed():
    pytest.skip("OpenEye is not licensed", allow_module_level=True)

from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import render_molecule
from cnotebook.engines.openeye.style import apply_style, changed_fields
from cnotebook.styles import OPENEYE


def _mol(smiles="c1ccccc1CCO", title="test"):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    mol.SetTitle(title)
    return mol


def _svg(mol, style):
    ctx = CNotebookContext(image_format="svg", style=style)
    return render_molecule(mol, format="svg", ctx=ctx).decode()


class TestChangedFields:
    """changed_fields() compares against the openeye preset."""

    def test_openeye_changes_nothing(self):
        """The preset itself has no changed fields."""
        assert changed_fields(OPENEYE) == frozenset()

    def test_derived_style_reports_its_changes(self):
        """Only the fields passed to derive() are reported."""
        assert changed_fields(OPENEYE.derive("x", bond_width=3.0, margin=8.0)) == {"bond_width", "margin"}

    def test_openeye_leaves_options_at_toolkit_defaults(self):
        """apply_style(OPENEYE) leaves a default options object unchanged."""
        opts = oedepict.OE2DMolDisplayOptions()
        before = (opts.GetMargin(oedepict.OEMargin_Top), opts.GetTitleHeight(),
                  opts.GetDefaultBondPen().GetLineWidth(), opts.GetHydrogenStyle(),
                  opts.GetAtomStereoStyle(), opts.GetBondLineGapScale(),
                  opts.GetBondLineAtomLabelGapScale(), opts.GetAtomLabelFontScale())
        apply_style(opts, OPENEYE)
        after = (opts.GetMargin(oedepict.OEMargin_Top), opts.GetTitleHeight(),
                 opts.GetDefaultBondPen().GetLineWidth(), opts.GetHydrogenStyle(),
                 opts.GetAtomStereoStyle(), opts.GetBondLineGapScale(),
                 opts.GetBondLineAtomLabelGapScale(), opts.GetAtomLabelFontScale())
        assert before == after


class TestStyledOutput:
    """Derived styles change the OpenEye drawing field by field."""

    def test_openeye_style_matches_default_context(self):
        """Rendering with style='openeye' equals rendering with no style set (golden path)."""
        mol = _mol()
        explicit = render_molecule(mol, format="png", ctx=CNotebookContext(style="openeye"))
        default = render_molecule(mol, format="png", ctx=CNotebookContext())
        assert explicit == default

    def test_bond_width(self):
        """bond_width sets the bond stroke width."""
        svg = _svg(_mol(), OPENEYE.derive("thick", bond_width=3.0))
        assert 'stroke-width="3"' in svg

    def test_bond_length(self):
        """bond_length scales the drawing through the structure scale."""
        small = _svg(_mol(), "openeye")
        big = _svg(_mol(), OPENEYE.derive("big", bond_length=75.0))
        width = lambda svg: float(re.search(r'viewBox="0.00 0.00 ([\d.]+)', svg).group(1))
        assert width(big) > 1.8 * width(small)

    @pytest.mark.parametrize(("size", "font_px"), [(12.0, "10"), (24.0, "20"), (6.0, "5"), (16.98, "14")])
    def test_atom_label_font_size(self, size, font_px):
        """atom_label_font_size scales the labels; OpenEye ignores the font's own size (22.5 px bonds, scale 1.15)."""
        svg = _svg(_mol("CC(=O)NCCl", ""), OPENEYE.derive("labels", atom_label_font_size=size))
        assert set(re.findall(r'font-size="([^"]+)"', svg)) == {font_px}

    @pytest.mark.parametrize(("gap", "scale"), [(0.19, 1.0), (0.19 + 0.611 * 0.25, 1.25), (0.0, 0.7)])
    def test_atom_label_gap_sets_the_gap_scale(self, gap, scale):
        """OpenEye's clearance is 0.611 font sizes per unit of gap scale above 0.689; 0.7 is the floor."""
        opts = oedepict.OE2DMolDisplayOptions()
        apply_style(opts, OPENEYE.derive("gap", atom_label_gap=gap))
        assert opts.GetBondLineAtomLabelGapScale() == pytest.approx(scale, abs=1e-3)

    def test_atom_colors(self):
        """atom_colors recolour element labels."""
        svg = _svg(_mol(), OPENEYE.derive("green-o", atom_colors={8: "#00FF00"}))
        assert re.search(r'<text[^>]*fill="(lime|#00ff00)"', svg, re.IGNORECASE)

    def test_title_location_bottom(self):
        """title_location='bottom' moves the title below the structure."""
        top = _svg(_mol(), "openeye")
        bottom = _svg(_mol(), OPENEYE.derive("bottom", title_location="bottom"))
        y = lambda svg: float(re.search(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>\s*test', svg).group(1))
        assert y(bottom) > y(top)

    def test_margin_and_background(self):
        """margin and background reach the display options."""
        svg = _svg(_mol(), OPENEYE.derive("roomy", margin=20.0, background="#EEEEEE"))
        assert re.search(r'<rect[^>]*fill="(#eee|#eeeeee)"', svg, re.IGNORECASE)

    def test_margin_reaches_set_margins(self):
        opts = oedepict.OE2DMolDisplayOptions()
        apply_style(opts, OPENEYE.derive("roomy", margin=20.0))
        sides = (oedepict.OEMargin_Top, oedepict.OEMargin_Bottom, oedepict.OEMargin_Left, oedepict.OEMargin_Right)
        assert [opts.GetMargin(side) for side in sides] == [20.0] * 4

    def test_sparse_atom_palette_uses_default_atom_color(self):
        """Elements missing from atom_colors take default_atom_color, not OpenEye's own colour."""
        import dataclasses

        style = dataclasses.replace(
            OPENEYE, name="sparse", atom_colors={6: OPENEYE.atom_colors[6]},
            default_atom_color=OPENEYE.default_atom_color.parse("#00FF00"),
        )
        svg = _svg(_mol("CCON", ""), style)
        assert re.search(r'fill="(lime|#00ff00)"', svg, re.IGNORECASE)
        opts = oedepict.OE2DMolDisplayOptions()
        apply_style(opts, style)
        green = oechem.OEColor(0, 255, 0)
        assert opts.GetAtomColor(7) == green
        assert opts.GetAtomColor(8) == green
        assert opts.GetAtomColor(6) != green

    @pytest.mark.parametrize(
        ("margin", "used"),
        [(0.0, 2.5), (1.0, 2.5), (2.4, 2.5), (2.5, 2.5), (8.0, 8.0), (40.0, 40.0), (45.0, 40.0), (50.0, 40.0), (100.0, 40.0)],
    )
    def test_unsupported_margin_clamps_with_warning(self, margin, used, capfd):
        """The engines accept margins of 2.5 to 40; the engine clamps to that range, warns, and stays quiet."""
        from cnotebook.core import errors

        errors._reset_warn_once()
        style = OPENEYE.derive("tight", margin=margin)
        opts = oedepict.OE2DMolDisplayOptions()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            apply_style(opts, style)
        for side in (oedepict.OEMargin_Top, oedepict.OEMargin_Left):
            assert opts.GetMargin(side) == used
        cn = [w for w in caught if issubclass(w.category, CNotebookWarning)]
        assert len(cn) == (1 if used != margin else 0)
        if cn:
            assert "tight" in str(cn[0].message) and str(margin) in str(cn[0].message)
            assert str(used) in str(cn[0].message)
        assert "invalid margin" not in capfd.readouterr().err

    @pytest.mark.parametrize(
        ("height", "used"), [(1.0, 5.0), (4.9, 5.0), (5.0, 5.0), (25.0, 25.0), (25.1, 25.0), (100.0, 25.0)]
    )
    def test_title_height_clamps_with_warning(self, height, used):
        """OpenEye ignores title heights outside 5 to 25; the engine clamps, warns once, and sets the bound."""
        from cnotebook.core import errors

        errors._reset_warn_once()
        style = OPENEYE.derive("band", title_height=height)
        opts = oedepict.OE2DMolDisplayOptions()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            apply_style(opts, style)
        assert opts.GetTitleHeight() == used
        cn = [w for w in caught if issubclass(w.category, CNotebookWarning)]
        assert len(cn) == (1 if used != height else 0)
        if cn:
            assert "band" in str(cn[0].message) and "title_height" in str(cn[0].message)

    @pytest.mark.parametrize("margin", [45.0, 50.0])
    def test_large_margin_renders_phenol_without_crashing(self, margin):
        """OpenEye segfaults on phenol at margins of 45 and 50; the clamp to 40 keeps the process alive."""
        code = (
            "import dataclasses\n"
            "from openeye import oechem\n"
            "from cnotebook.core.context import CNotebookContext\n"
            "from cnotebook.core.render import make_depiction\n"
            "from cnotebook.styles import OPENEYE\n"
            "def size(margin):\n"
            "    mol = oechem.OEGraphMol()\n"
            "    oechem.OESmilesToMol(mol, 'c1ccccc1O')\n"
            "    ctx = CNotebookContext(style=dataclasses.replace(OPENEYE, margin=margin))\n"
            "    disp = make_depiction(mol, ctx=ctx).display\n"
            "    return (disp.GetWidth(), disp.GetHeight())\n"
            f"print(size({margin}) == size(40.0))\n"
        )
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
        assert out.returncode == 0, (out.returncode, out.stderr)
        assert out.stdout.strip().endswith("True")

    def test_unknown_font_family_warns_once(self):
        """A font family OpenEye cannot draw falls back to Arial with one warning per session."""
        from cnotebook.core import errors

        errors._WARNED_KEYS.discard("openeye-style-font_family")
        style = OPENEYE.derive("fancy-font", font_family="Comic Sans")
        with pytest.warns(CNotebookWarning, match="font_family"):
            _svg(_mol(), style)
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            _svg(_mol(), style)

    def test_effective_scale_uses_style(self):
        """effective_scale is bond_length * structure_scale."""
        ctx = CNotebookContext(structure_scale=0.5, style=OPENEYE.derive("big", bond_length=50.0))
        assert ctx.effective_scale == 25.0
        assert CNotebookContext(structure_scale=0.6).effective_scale == pytest.approx(22.5)


def test_non_string_font_family_is_rejected():
    """font_family must be a string, so apply_style never sees another type."""
    with pytest.raises(ValueError, match="font_family"):
        OPENEYE.derive("bad", font_family=123)


def test_apply_style_masks_set_margins_through_the_shared_helper(monkeypatch):
    from contextlib import nullcontext

    from cnotebook.engines.openeye import style as oe_style
    calls = []
    monkeypatch.setattr(oe_style, "quiet_toolkit", lambda: calls.append(1) or nullcontext())
    apply_style(oedepict.OE2DMolDisplayOptions(), OPENEYE.derive("m", margin=20.0))
    assert calls == [1]
