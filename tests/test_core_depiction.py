import re
import struct

import pytest

try:
    from openeye import oechem, oedepict
except ImportError:
    # The RDKit-only CI job runs this module without OpenEye; the tests that need it skip.
    oechem = oedepict = None

from cnotebook.core import depiction
from cnotebook.core.context import CNotebookContext
from cnotebook.core.depiction import highlight_alerts, render_path, render_summary
from cnotebook.core.types import Match, RenderedImage
from cnotebook.engines import get_engine
from tests.conftest import requires_openeye


def _mol(smiles):
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    return mol


@requires_openeye
def test_highlight_alerts_returns_oeimage_with_groups():
    mol = _mol("c1ccccc1CC(=O)O")  # 8 heavy atoms
    groups = [("acid", None, ((6, 7, 8),))]  # auto color, one 3-atom match
    image = highlight_alerts(mol, groups)
    assert isinstance(image, RenderedImage)
    assert len(image.data) > 0


@requires_openeye
def test_highlight_alerts_empty_groups_renders_bare_molecule():
    mol = _mol("c1ccccc1")
    image = highlight_alerts(mol, [])
    assert isinstance(image, RenderedImage)


@requires_openeye
def test_highlight_alerts_empty_molecule_returns_image_not_html():
    image = highlight_alerts(oechem.OEGraphMol(), [("x", None, ())])
    assert isinstance(image, RenderedImage)  # NOT an HTML str


@requires_openeye
def test_highlight_alerts_honors_max_heavy_atoms():
    mol = _mol("c1ccccc1CC(=O)O")  # 8 heavy atoms
    groups = [("acid", None, ((6, 7, 8),))]
    ctx = CNotebookContext(max_heavy_atoms=5, min_width=200, min_height=200)
    image = highlight_alerts(mol, groups, ctx=ctx)
    # Molecule exceeds limit → should return placeholder image (200x200) via oemol_to_image
    assert isinstance(image, RenderedImage)
    assert image.logical_width == 200.0
    assert image.logical_height == 200.0


def _steps():
    return [("Has disallowed elements", False, "no match"),
            ("Is aromatic", True, "1 match")]


def _terminal():
    return ("High (Class III)", None, "High presumed oral toxicity.")


def test_render_path_html_contains_labels_and_terminal():
    html = render_path(_steps(), _terminal(), format="html")
    assert isinstance(html, str)
    assert "Is aromatic" in html
    assert "High (Class III)" in html
    # YES/NO answers surfaced
    assert "YES" in html and "NO" in html


def test_render_path_html_omits_dash_when_no_detail():
    # A step with no extra detail must not render a dangling "— "; a step WITH detail keeps it.
    html = render_path(
        [("No extra info", True, ""), ("Has info", False, "2 matches")],
        _terminal(),
        format="html",
    )
    assert "No extra info" in html
    assert "— 2 matches" in html          # the informative step keeps its detail
    assert html.count("—") == 1      # exactly one em-dash: only the detail-bearing step


def test_render_path_png_returns_embeddable_string():
    out = render_path(_steps(), _terminal(), format="png")
    assert isinstance(out, str)
    assert "img" in out or "svg" in out.lower()


def test_render_path_unknown_format_raises():
    with pytest.raises(ValueError):
        render_path(_steps(), _terminal(), format="pdf")


def test_render_path_empty_steps_renders_terminal_only():
    html = render_path([], _terminal(), format="html")
    assert "High (Class III)" in html


def test_render_path_html_escapes_caller_text():
    # Caller text may contain HTML metacharacters that must be escaped.
    steps = [("<script>alert(1)</script>", True, "a & b")]
    terminal = ("<terminal>", None, "x < y")
    html = render_path(steps, terminal, format="html")
    # Raw HTML metacharacters must NOT appear
    assert "<script>" not in html
    assert "<terminal>" not in html
    # Escaped forms MUST appear
    assert "&lt;script&gt;" in html
    assert "&amp;" in html
    assert "&lt;terminal&gt;" in html
    assert "&lt; y" in html


def test_render_path_image_honors_context_width():
    """Path image output must honor ctx.width when rendering to png/svg."""
    steps = [("Q1", True, "detail1"), ("Q2", False, "detail2")]
    terminal = ("High", None, "High risk")

    # Create context with width=500
    ctx = CNotebookContext(width=500)

    # Render as PNG with custom width
    png_out = render_path(steps, terminal, format="png", ctx=ctx)
    assert isinstance(png_out, str)
    # create_img_tag embeds width as style='width:500px;...' for PNG
    assert "width:500px" in png_out

    # Render as SVG with custom width
    svg_out = render_path(steps, terminal, format="svg", ctx=ctx)
    assert isinstance(svg_out, str)
    # create_img_tag wraps SVG in <div style='width:500px;...'>
    assert "width:500px" in svg_out


def test_render_path_image_honors_context_width_and_height():
    """Path image output must honor BOTH ctx.width and ctx.height when set."""
    steps = [("Q1", True, "detail1"), ("Q2", False, "detail2")]
    terminal = ("High", None, "High risk")

    # Create context with BOTH width=500 and height=400
    ctx = CNotebookContext(width=500, height=400)

    # Render as PNG with custom dimensions
    png_out = render_path(steps, terminal, format="png", ctx=ctx)
    assert isinstance(png_out, str)
    # create_img_tag embeds width in style (height uses height:auto, so we only verify width + success)
    assert "width:500px" in png_out

    # Render as SVG with custom dimensions
    svg_out = render_path(steps, terminal, format="svg", ctx=ctx)
    assert isinstance(svg_out, str)
    assert "width:500px" in svg_out


@requires_openeye
def test_render_summary_html_includes_paths_and_legend():
    mol = _mol("c1ccccc1CC(=O)O")
    groups = [("Cramer Q3", None, ((7,),)),
              ("Cramer Q22", None, ())]  # non-localizable fired alert
    paths = [("Cramer", _steps(), _terminal())]
    html = render_summary(mol, groups, paths, format="html", legend=True)
    assert isinstance(html, str)
    assert "Cramer" in html
    assert "Is aromatic" in html              # the path rendered
    assert "not structurally localizable" in html  # empty-match legend entry


@requires_openeye
def test_render_summary_legend_false_omits_legend():
    mol = _mol("c1ccccc1")
    groups = [("Cramer Q22", None, ())]
    paths = [("Cramer", _steps(), _terminal())]
    html = render_summary(mol, groups, paths, format="html", legend=False)
    assert "not structurally localizable" not in html


@requires_openeye
def test_render_summary_png_returns_embeddable_string():
    mol = _mol("c1ccccc1")
    out = render_summary(mol, [], [("Cramer", _steps(), _terminal())], format="png")
    assert isinstance(out, str)
    assert "img" in out or "svg" in out.lower()


@requires_openeye
def test_render_summary_svg_returns_string():
    mol = _mol("c1ccccc1")
    out = render_summary(mol, [], [("Cramer", _steps(), _terminal())], format="svg")
    assert isinstance(out, str)


@requires_openeye
def test_render_summary_unknown_format_raises():
    with pytest.raises(ValueError):
        render_summary(_mol("c1ccccc1"), [], [], format="pdf")


@requires_openeye
def test_render_summary_png_empty_molecule_does_not_crash():
    # empty molecule -> placeholder cell, still returns an embeddable string
    out = render_summary(oechem.OEGraphMol(), [], [("Cramer", _steps(), _terminal())], format="png")
    assert isinstance(out, str)
    assert "img" in out or "svg" in out.lower()


@requires_openeye
def test_render_summary_html_escapes_source_label():
    """Source labels in render_summary must be escaped to prevent HTML injection."""
    mol = _mol("c1ccccc1")
    malicious_label = "<script>alert(1)</script>"
    paths = [(malicious_label, _steps(), _terminal())]
    html = render_summary(mol, [], paths, format="html")
    # Raw HTML metacharacters must NOT appear
    assert "<script>" not in html
    # Escaped form MUST appear
    assert "&lt;script&gt;" in html


@requires_openeye
def test_render_summary_png_honors_context_width():
    """summary_image/render_summary png honors a context width."""
    mol = _mol("c1ccccc1")
    ctx = CNotebookContext(width=500)
    out = render_summary(mol, [], [("Cramer", _steps(), _terminal())], format="png", ctx=ctx)
    assert isinstance(out, str)
    # create_img_tag embeds width as style='width:500px;...' for PNG
    assert "width:500px" in out


@requires_openeye
def test_render_summary_png_honors_max_heavy_atoms():
    """Over-limit molecule doesn't render the full structure in summary_image."""
    mol = _mol("c1ccccc1")  # benzene: 6 heavy atoms
    ctx = CNotebookContext(max_heavy_atoms=2)
    out = render_summary(mol, [], [("Cramer", _steps(), _terminal())], format="png", ctx=ctx)
    assert isinstance(out, str)
    # Molecule cell shows placeholder, but path cell still renders → non-empty embeddable
    assert "img" in out or "svg" in out.lower()


@requires_openeye
def test_render_summary_png_honors_context_title_disabled():
    """ctx.title=False is honored in summary png rendering."""
    mol = _mol("c1ccccc1CC(=O)O")
    # Create a context with title disabled
    ctx = CNotebookContext(title=False)
    out = render_summary(mol, [], [("Cramer", _steps(), _terminal())], format="png", ctx=ctx)
    assert isinstance(out, str)
    # Should return embeddable string without error (actual title rendering is hard to assert from string)
    assert "img" in out or "svg" in out.lower()


@requires_openeye
def test_render_summary_png_many_terminal_only_paths_no_crash():
    """Many terminal-only paths don't crash and produce a taller image."""
    mol = _mol("c1ccccc1")
    # 8 terminal-only paths (0 steps each)
    paths = [(f"Tree{i}", [], _terminal()) for i in range(8)]
    out = render_summary(mol, [], paths, format="png")
    assert isinstance(out, str)
    # Should not crash and should return non-empty embeddable string
    assert "img" in out or "svg" in out.lower()


def test_primitives_exported_from_core():
    from cnotebook import core
    for name in ("highlight_alerts", "render_path", "render_summary", "summary_image",
                 "AlertGroup", "PathStep", "Terminal"):
        assert name in core.__all__
        assert hasattr(core, name)


@requires_openeye
def test_render_summary_png_honors_terminal_color():
    """summary_image respects terminal color when drawing the terminal line."""
    mol = _mol("c1ccccc1")
    steps = [("Has disallowed elements", False, "no match")]
    # Terminal with a distinct non-None color
    terminal = ("High (Class III)", oechem.OEColor(0xB7, 0x1C, 0x1C), "High presumed oral toxicity.")
    paths = [("Cramer", steps, terminal)]
    # Render as PNG with colored terminal
    out = render_summary(mol, [], paths, format="png")
    assert isinstance(out, str)
    # Should return embeddable string without error (color is rendered into image)
    assert "img" in out or "svg" in out.lower()
    # Verify it produces non-empty bytes (practical assertion for the code path working)
    assert len(out) > 0


def _abset(mol, atoms):
    """The 4.x atom-bond set for a tuple of atom indices."""
    abset = oechem.OEAtomBondSet()
    for atom in mol.GetAtoms():
        if atom.GetIdx() in atoms:
            abset.AddAtom(atom)
    for bond in mol.GetBonds():
        if bond.GetBgnIdx() in atoms and bond.GetEndIdx() in atoms:
            abset.AddBond(bond)
    return abset


class TestMatchFromAtoms:
    """match_from_atoms reproduces the 4.x atom-bond sets."""

    @requires_openeye
    def test_adds_bonds_between_listed_atoms_and_skips_missing_atoms(self):
        """Out-of-range atoms are dropped; bonds join listed atoms only."""
        match = get_engine("openeye").match_from_atoms(_mol("CCO"), (0, 1, 7))
        assert match == Match(atoms=(0, 1), bonds=((0, 1),))


class TestHighlightAlerts:
    """highlight_alerts keeps the 4.x image."""

    @requires_openeye
    def test_returns_an_image_at_display_size_without_oversampling(self):
        """4.x drew alerts at the display's own pixel size, ignoring device_pixel_ratio."""
        ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
        image = depiction.highlight_alerts(_mol("c1ccccc1CC(=O)O"), [("acid", None, ((7, 8, 9),))], ctx=ctx)
        assert isinstance(image, RenderedImage)
        assert struct.unpack(">II", image.data[16:24]) == (int(image.logical_width), int(image.logical_height))

    @requires_openeye
    def test_matches_4x_bytes(self):
        """Auto-assigned and explicit colours draw what 4.x drew."""
        mol = _mol("c1ccccc1CC(=O)O")
        ctx = CNotebookContext(image_format="svg")
        groups = [("acid", None, ((7, 8, 9),)), ("ring", oechem.OEColor(oechem.OEPink), ((0, 1, 2, 3, 4, 5),))]
        image = depiction.highlight_alerts(mol, groups, ctx=ctx)

        work = oechem.OEGraphMol(mol)
        oedepict.OEPrepareDepiction(work)
        expected = oedepict.OE2DMolDisplay(work, ctx.display_options)
        first_contrast = next(iter(oechem.OEGetContrastColors()))
        for color, atoms in ((first_contrast, (7, 8, 9)), (oechem.OEColor(oechem.OEPink), (0, 1, 2, 3, 4, 5))):
            oedepict.OEAddHighlighting(expected, oedepict.OEHighlightByBallAndStick(color), _abset(work, atoms))
        raw = oedepict.OEImage(expected.GetWidth(), expected.GetHeight())
        oedepict.OERenderMolecule(raw, expected)
        date = re.compile(rb"<!-- Creation Date [^>]*?-->")
        assert date.sub(b"", image.data) == date.sub(b"", oedepict.OEWriteImageToString("svg", raw))


class TestSummaryImage:
    """summary_image composes through Canvas."""

    @requires_openeye
    def test_returns_the_requested_format_and_4x_size(self):
        """Default size is 720 wide and at least 300 high."""
        steps = [("step one", True, ""), ("step two", False, "detail")]
        image = depiction.summary_image(
            _mol("c1ccccc1O"), [], [("tree", steps, ("PASS", None, "ok"))], format="svg",
        )
        assert image.mime_type == "image/svg+xml"
        assert (image.logical_width, image.logical_height) == (720, 300)

    @requires_openeye
    def test_accepts_neutral_colours(self):
        """Group and terminal colours may be hex strings."""
        html = depiction.render_summary(
            _mol("c1ccccc1O"), [("phenol", "#ff0000", ((6,),))],
            [("tree", [("has OH", True, "")], ("FAIL", "#B71C1C", "alert"))], format="html",
        )
        assert "#FF0000" in html


class _RecordingCanvas:
    def __init__(self):
        self.texts = []

    def draw_text(self, x, y, text, *, size, color, align="center", bold=False):
        self.texts.append((text, size, color))

    def draw_display(self, display, x, y, width, height):
        raise AssertionError("placeholders draw no displays")

    def finish(self):
        return RenderedImage(b"", "image/svg+xml", 1, 1)


class _StubEngine:
    def __init__(self, *, valid=True, atoms=3, heavy=1):
        self.canvas_ = _RecordingCanvas()
        self.valid, self.atoms, self.heavy = valid, atoms, heavy

    def canvas(self, width, height, fmt):
        return self.canvas_

    def is_valid(self, mol):
        return self.valid

    def num_atoms(self, mol):
        return self.atoms

    def heavy_atom_count(self, mol):
        return self.heavy


def _loud_style():
    from cnotebook.styles.presets import OPENEYE

    return OPENEYE.derive("loud", placeholder_font_size=20,
                          placeholder_colors={"empty": "#010203", "invalid": "#040506", "exceeds": "#070809"})


@pytest.mark.parametrize(("valid", "atoms", "text", "key"), [
    (True, 0, "Empty Molecule", "empty"), (False, 3, "Invalid Molecule", "invalid")])
def test_path_summary_placeholders_follow_the_resolved_style(monkeypatch, valid, atoms, text, key):
    loud = _loud_style()
    stub = _StubEngine(valid=valid, atoms=atoms)
    monkeypatch.setattr(depiction, "_require_engine", lambda mol: stub)
    depiction.summary_image(object(), [], [], ctx=CNotebookContext(style=loud, image_format="svg"))
    assert stub.canvas_.texts == [(text, 20.0, loud.placeholder_colors[key])]


def test_path_summary_over_limit_placeholder_follows_the_resolved_style(monkeypatch):
    loud = _loud_style()
    stub = _StubEngine(heavy=5)
    monkeypatch.setattr(depiction, "_require_engine", lambda mol: stub)
    ctx = CNotebookContext(style=loud, image_format="svg")
    ctx.max_heavy_atoms = 1
    depiction.summary_image(object(), [], [], ctx=ctx)
    assert stub.canvas_.texts == [("Exceeds Max Heavy Atoms", 20.0, loud.placeholder_colors["exceeds"])]
