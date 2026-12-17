from __future__ import annotations

import contextlib
import re
import warnings

import pytest

try:
    from openeye import oechem, oedepict
except ImportError:
    # The RDKit-only CI job runs this module without OpenEye; the tests that need it skip.
    oechem = oedepict = None

from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.helpers import (
    CONFORMER_ID_REGEX,
    StructureHighlighter,
    create_structure_highlighter,
    escape_brackets,
    escape_html,
    highlight_smarts,
    remove_omega_conformer_id,
)
from cnotebook.core.types import (
    LIGHT_COLORS,
    Color,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
)
from cnotebook.engines import get_engine
from tests.conftest import requires_openeye


def _mol(smiles: str) -> oechem.OEGraphMol:
    mol = oechem.OEGraphMol()
    assert oechem.OESmilesToMol(mol, smiles)
    return mol


def _prepared_display(smiles: str):
    """A prepared molecule and a default display of it; the caller keeps the molecule alive."""
    mol = _mol(smiles)
    oedepict.OEPrepareDepiction(mol)
    return mol, oedepict.OE2DMolDisplay(mol, oedepict.OE2DMolDisplayOptions())


def _svg(display) -> bytes:
    image = oedepict.OEImage(display.GetWidth(), display.GetHeight())
    oedepict.OERenderMolecule(image, display)
    return oedepict.OEWriteImageToString("svg", image)


@pytest.fixture
def applied_rules(monkeypatch):
    """Record every rule the OpenEye engine applies while still applying it."""
    engine = get_engine("openeye")
    original = engine.apply_rule
    rules = []

    def spy(display, rule):
        rules.append(rule)
        original(display, rule)

    monkeypatch.setattr(engine, "apply_rule", spy)
    return rules


class TestEscapeHtml:
    """Test the escape_html function"""
    
    def test_escape_html_string(self):
        """Test escaping HTML characters in string"""
        result = escape_html("<div>Test</div>")
        assert result == "&lt;div&gt;Test&lt;/div&gt;"
    
    def test_escape_html_ampersand(self):
        """Test escaping ampersand"""
        result = escape_html("Tom & Jerry")
        assert result == "Tom &amp; Jerry"
    
    def test_escape_html_mixed(self):
        """Test escaping mixed HTML characters"""
        result = escape_html("<script>alert('test');</script>")
        assert result == "&lt;script&gt;alert('test');&lt;/script&gt;"
    
    def test_escape_html_non_string(self):
        """Test escape_html with non-string input"""
        result = escape_html(42)
        assert result == 42  # Returns the input unchanged
    
    def test_escape_html_empty_string(self):
        """Test escape_html with empty string"""
        result = escape_html("")
        assert result == ""
    
    def test_escape_html_already_escaped(self):
        """Test escape_html with already escaped content"""
        result = escape_html("&lt;div&gt;")
        assert result == "&amp;lt;div&amp;gt;"


class TestEscapeBrackets:
    """Test the escape_brackets function"""
    
    def test_escape_brackets_string(self):
        """Test escaping HTML brackets in string"""
        result = escape_brackets("Test <brackets> here")
        assert result == "Test &lt;brackets&gt; here"
    
    def test_escape_brackets_only_brackets(self):
        """Test escaping only HTML brackets"""
        result = escape_brackets("<>")
        assert result == "&lt;&gt;"
    
    def test_escape_brackets_non_string(self):
        """Test escape_brackets with non-string input"""
        result = escape_brackets(42)
        assert result == 42  # Returns the input unchanged
    
    def test_escape_brackets_empty_string(self):
        """Test escape_brackets with empty string"""
        result = escape_brackets("")
        assert result == ""


class TestRemoveOmegaConformerId:
    """Test the remove_omega_conformer_id function"""
    
    def test_remove_conformer_id_with_suffix(self):
        """Test removing conformer ID suffix"""
        result = remove_omega_conformer_id("molecule_001")
        assert result == "molecule"
    
    def test_remove_conformer_id_multiple_numbers(self):
        """Test with multiple number groups"""
        result = remove_omega_conformer_id("test_123_456")
        assert result == "test_123"
    
    def test_remove_conformer_id_no_suffix(self):
        """Test string without conformer ID suffix"""
        result = remove_omega_conformer_id("simple_name")
        assert result == "simple_name"
    
    def test_remove_conformer_id_non_string(self):
        """Test with non-string input"""
        result = remove_omega_conformer_id(42)
        assert result == 42  # Returns the input unchanged
    
    def test_remove_conformer_id_empty_string(self):
        """Test with empty string"""
        result = remove_omega_conformer_id("")
        assert result == ""
    
    def test_remove_conformer_id_only_numbers(self):
        """Test string that is only numbers"""
        result = remove_omega_conformer_id("123")
        assert result == "123"
    
    def test_conformer_id_regex(self):
        """Test the regex pattern directly"""
        # Test pattern matches underscore followed by digits at end
        assert CONFORMER_ID_REGEX.search("test_123")
        assert CONFORMER_ID_REGEX.search("molecule_001")
        assert not CONFORMER_ID_REGEX.search("test_abc")
        assert not CONFORMER_ID_REGEX.search("test123")  # no underscore



class TestCreateStructureHighlighter:
    """create_structure_highlighter builds engine-neutral display rules."""

    @requires_openeye
    def test_string_query_applies_one_highlight_rule(self, applied_rules):
        """A SMARTS string with a single colour becomes one Highlight rule."""
        _mol_ref, display = _prepared_display("c1ccccc1")
        highlighter = create_structure_highlighter(
            "c1ccccc1", color=oechem.OEColor(oechem.OELightBlue),
            style=oedepict.OEHighlightStyle_BallAndStick,
        )
        highlighter(display)
        [rule] = applied_rules
        assert isinstance(rule, Highlight)
        assert rule.style is HighlightStyle.BALL_AND_STICK
        assert rule.color == Color(160, 160, 255)
        assert sorted(rule.matches[0].atoms) == [0, 1, 2, 3, 4, 5]

    def test_string_query_runs_on_every_engine(self):
        """A string query carries no engine restriction."""
        highlighter = create_structure_highlighter("c1ccccc1")
        assert isinstance(highlighter, StructureHighlighter)
        assert highlighter.cnotebook_engine is None

    @requires_openeye
    def test_openeye_query_objects_restrict_the_highlighter(self):
        """An OpenEye query object can only match OpenEye molecules."""
        qmol = oechem.OEQMol()
        oechem.OEParseSmarts(qmol, "c1ccccc1")
        for query in (oechem.OESubSearch("c1ccccc1"), qmol):
            assert create_structure_highlighter(query).cnotebook_engine == "openeye"

    @requires_openeye
    def test_overlay_applies_one_overlay_rule(self, applied_rules):
        """The default overlay style cycles the light palette."""
        _mol_ref, display = _prepared_display("c1ccccc1")
        create_structure_highlighter(oechem.OESubSearch("c1ccccc1"), color=oechem.OEGetLightColors())(display)
        [rule] = applied_rules
        assert isinstance(rule, HighlightOverlay) and rule.palette == LIGHT_COLORS

    @requires_openeye
    def test_palette_with_a_plain_style_uses_its_first_colour(self, applied_rules):
        """Plain highlighting takes the first colour of a palette."""
        _mol_ref, display = _prepared_display("c1ccccc1")
        create_structure_highlighter(
            "c1ccccc1", color=oechem.OEGetLightColors(), style=oedepict.OEHighlightStyle_BallAndStick,
        )(display)
        assert applied_rules[0].color == LIGHT_COLORS[0]

    @requires_openeye
    def test_overlay_with_a_single_colour_falls_back(self, applied_rules):
        """Overlay needs a palette; a single colour warns and uses ball-and-stick."""
        _mol_ref, display = _prepared_display("c1ccccc1")
        with pytest.warns(CNotebookWarning, match="Overlay coloring"):
            highlighter = create_structure_highlighter(
                "c1ccccc1", color=oechem.OEColor(oechem.OELightBlue), style="overlay_default",
            )
        highlighter(display)
        assert applied_rules[0].style is HighlightStyle.BALL_AND_STICK

    def test_invalid_query_type(self):
        """Anything but a string or a query object is rejected."""
        with pytest.raises(TypeError, match="Cannot create structure highlighter"):
            create_structure_highlighter(123)

    @requires_openeye
    def test_overlay_output_matches_4x(self):
        """The highlighter draws the same bytes as the 4.x OpenEye overlay callback."""
        _mol_ref, display = _prepared_display("c1ccccc1Cc1ccccc1")
        create_structure_highlighter("c1ccccc1")(display)
        expected_mol, expected = _prepared_display("c1ccccc1Cc1ccccc1")
        oedepict.OEAddHighlightOverlay(
            expected, oedepict.OEHighlightOverlayByBallAndStick(oechem.OEGetLightColors()),
            oechem.OESubSearch("c1ccccc1").Match(expected_mol, True),
        )
        assert _svg(display) == _svg(expected)

    @requires_openeye
    def test_plain_output_matches_4x(self):
        """Plain highlighting draws the same bytes as the 4.x OpenEye callback."""
        _mol_ref, display = _prepared_display("Cc1ccccc1")
        create_structure_highlighter(
            "c1ccccc1", color=oechem.OEColor(oechem.OEPink), style=oedepict.OEHighlightStyle_Stick,
        )(display)
        expected_mol, expected = _prepared_display("Cc1ccccc1")
        for match in oechem.OESubSearch("c1ccccc1").Match(expected_mol, True):
            oedepict.OEAddHighlighting(expected, oechem.OEColor(oechem.OEPink), oedepict.OEHighlightStyle_Stick, match)
        assert _svg(display) == _svg(expected)

    def test_invalid_smarts_raises_at_creation(self):
        with pytest.raises(ValueError, match="Invalid SMARTS"):
            create_structure_highlighter("c1cc[")

    def test_creation_defers_when_no_engine_is_available(self, monkeypatch):
        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.errors import EngineUnavailableError

        def unavailable():
            raise EngineUnavailableError("auto", "none")

        monkeypatch.setattr(helpers_module, "default_engine", unavailable)
        assert create_structure_highlighter("c1cc[") is not None  # fails at render time, as now

    @requires_openeye
    def test_pattern_the_render_engine_cannot_compile_warns_once_and_skips(self, monkeypatch):
        Chem = pytest.importorskip("rdkit.Chem")
        from cnotebook.core import errors
        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.context import create_local_context
        from cnotebook.core.render import make_depiction

        monkeypatch.setattr(errors, "_WARNED_KEYS", set())
        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        highlighter = create_structure_highlighter("C/?C")  # OpenEye compiles it
        display = make_depiction(Chem.MolFromSmiles("C/C=C/C"), ctx=create_local_context(image_format="svg")).display
        with pytest.warns(CNotebookWarning, match=r"C/\?C"):
            highlighter(display)  # RDKit rejects it
        assert display.highlight_atoms == {} and not display.multi_highlights
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            highlighter(display)  # one warning per pattern

    @requires_openeye
    def test_valid_pattern_compiles_only_on_the_default_engine(self, monkeypatch):
        pytest.importorskip("rdkit.Chem")
        from cnotebook.core import helpers as helpers_module

        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        assert list(create_structure_highlighter("c1ccccc1")._compiled) == ["openeye"]

    @requires_openeye
    def test_other_engine_is_tried_only_after_the_default_rejects(self, monkeypatch):
        pytest.importorskip("rdkit.Chem")
        from cnotebook.core import helpers as helpers_module

        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        assert list(create_structure_highlighter("[C;z2]")._compiled) == ["rdkit"]

    @requires_openeye
    def test_rejected_pattern_is_parsed_once_and_stays_quiet(self, monkeypatch, capfd):
        Chem = pytest.importorskip("rdkit.Chem")
        from cnotebook.core import errors
        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.context import create_local_context
        from cnotebook.core.render import make_depiction

        monkeypatch.setattr(errors, "_WARNED_KEYS", set())
        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        highlighter = create_structure_highlighter("C/?C")
        rdkit_engine = get_engine("rdkit")
        calls = []
        original = rdkit_engine.from_smarts
        monkeypatch.setattr(rdkit_engine, "from_smarts", lambda q: calls.append(q) or original(q))
        display = make_depiction(Chem.MolFromSmiles("C/C=C/C"), ctx=create_local_context(image_format="svg")).display
        capfd.readouterr()
        with pytest.warns(CNotebookWarning):
            highlighter(display)
        highlighter(display)
        highlighter(display)
        assert len(calls) == 1
        assert capfd.readouterr().err == ""

    @requires_openeye
    def test_pattern_rejected_at_creation_by_the_render_engine_warns_once(self, monkeypatch):
        pytest.importorskip("rdkit.Chem")
        from cnotebook.core import errors
        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.context import create_local_context
        from cnotebook.core.render import make_depiction

        monkeypatch.setattr(errors, "_WARNED_KEYS", set())
        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        highlighter = create_structure_highlighter("[C;z2]")  # OpenEye rejects, RDKit parses
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "OCN")
        display = make_depiction(mol, ctx=create_local_context(image_format="svg")).display
        with pytest.warns(CNotebookWarning, match=re.escape("[C;z2]")) as caught:
            highlighter(display)
        assert len(caught) == 1
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            highlighter(display)

    def test_pattern_only_the_render_engine_parses_is_accepted_and_highlights(self, monkeypatch):
        # OpenEye is the default engine, the pattern is RDKit-only, and the molecule is RDKit.
        Chem = pytest.importorskip("rdkit.Chem")
        from cnotebook.core import errors
        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.context import create_local_context
        from cnotebook.core.render import make_depiction

        monkeypatch.setattr(errors, "_WARNED_KEYS", set())
        monkeypatch.setattr(helpers_module, "default_engine", lambda: get_engine("openeye"))
        highlighter = create_structure_highlighter("[C;z2]")  # OpenEye rejects, RDKit parses
        display = make_depiction(Chem.MolFromSmiles("OCN"), ctx=create_local_context(image_format="svg")).display
        with warnings.catch_warnings():
            warnings.simplefilter("error", CNotebookWarning)
            highlighter(display)
        assert 1 in display.highlight_atoms or display.multi_highlights

    def test_highlighter_works_with_an_engine_without_display_style(self, monkeypatch):
        from types import SimpleNamespace

        from cnotebook.core import helpers as helpers_module
        from cnotebook.core.types import ObjectKind

        applied = []
        stub = SimpleNamespace(
            name="stub", from_smarts=lambda text: text, quiet=contextlib.nullcontext,
            display_molecule=lambda display: "mol",
            substructure_matches=lambda mol, query, unique=True: (),
            apply_rule=lambda display, rule: applied.append(rule),
        )
        monkeypatch.setattr(helpers_module, "engine_for", lambda obj: (stub, ObjectKind.DISPLAY))
        create_structure_highlighter("c", style="stick")(object())  # colour None: needs display_style
        assert len(applied) == 1 and isinstance(applied[0], Highlight)


class TestHighlightSmarts:
    """highlight_smarts works on a copy and keeps the 4.x output."""

    @requires_openeye
    def test_does_not_modify_the_callers_molecule(self):
        """4.x prepared the caller's molecule in place; 5.0 prepares a copy."""
        mol = _mol("Nc1nc2ccccc2[nH]1")
        highlight_smarts(mol, "ncn")
        assert mol.GetDimension() == 0

    @requires_openeye
    def test_matches_4x_output(self):
        """Default options, per-pattern colours and the stick style draw the 4.x bytes."""
        mol = _mol("Nc1nc2ccccc2[nH]1")
        colours = [oechem.OEColor(oechem.OELightBlue), oechem.OEColor(oechem.OEPink)]
        display = highlight_smarts(mol, ["ncn", "c1ccccc1"], color=colours)
        work = oechem.OEGraphMol(mol)
        oedepict.OEPrepareDepiction(work)
        expected = oedepict.OE2DMolDisplay(work, oedepict.OE2DMolDisplayOptions())
        for pattern, colour in zip(["ncn", "c1ccccc1"], colours):
            for match in oechem.OESubSearch(pattern).Match(work, True):
                oedepict.OEAddHighlighting(expected, colour, oedepict.OEHighlightStyle_Stick, match)
        assert _svg(display) == _svg(expected)

    @requires_openeye
    def test_honours_openeye_display_options(self):
        """An OE2DMolDisplayOptions argument still sizes the display."""
        opts = oedepict.OE2DMolDisplayOptions(300, 200, oedepict.OEScale_AutoScale)
        display = highlight_smarts(_mol("CCO"), "O", opts=opts)
        assert (display.GetWidth(), display.GetHeight()) == (300, 200)

    @requires_openeye
    def test_colour_sequence_length_must_match(self):
        """A colour list shorter than the pattern list is rejected."""
        with pytest.raises(ValueError, match="Length of color sequence"):
            highlight_smarts(_mol("CCO"), ["C", "O"], color=[oechem.OEColor(oechem.OEPink)])

    @requires_openeye
    def test_style_sequence_length_must_match(self):
        """A style list shorter than the pattern list is rejected."""
        with pytest.raises(ValueError, match="Length of style sequence"):
            highlight_smarts(_mol("CCO"), ["C", "O"], style=[oedepict.OEHighlightStyle_Stick])

    @pytest.mark.parametrize(("kwargs", "message"), [
        ({"style": "bogus"}, r"Unknown highlight style 'bogus'"),
        ({"style": 99}, r"Unknown highlight style 99"),
        ({"color": "notacolor"}, r"not a colour: 'notacolor'"),
        ({"color": 99}, r"not a colour: 99"),
    ])
    @requires_openeye
    def test_a_bad_single_style_or_colour_keeps_its_own_message(self, kwargs, message):
        with pytest.raises(ValueError, match=message):
            highlight_smarts(_mol("CCO"), "C", **kwargs)

    @requires_openeye
    def test_uses_the_configured_style(self):
        """Without opts the display is drawn with the global context's style, not always ``openeye``."""
        from cnotebook.core.context import cnotebook_context
        from cnotebook.styles import OPENEYE

        global_ctx = cnotebook_context.get()
        previous = global_ctx.style
        try:
            global_ctx.style = OPENEYE.derive("configured", bond_width=4.0)
            display = highlight_smarts(_mol("c1ccccc1O"), "O")
        finally:
            global_ctx.style = previous
        assert get_engine("openeye").display_style(display).name == "configured"


class TestIntegration:
    """Integration tests for helper functions"""
    
    def test_html_escaping_workflow(self):
        """Test complete HTML escaping workflow"""
        raw_text = "<div>Tom & Jerry's adventure</div>"
        
        # First escape HTML
        html_escaped = escape_html(raw_text)
        assert "&lt;" in html_escaped
        assert "&gt;" in html_escaped
        assert "&amp;" in html_escaped
        
        # Then escape HTML brackets (note: escape_brackets only handles < >)
        bracket_escaped = escape_brackets(html_escaped)
        # escape_brackets doesn't change already-escaped content
        assert "&lt;" in bracket_escaped
        assert "&gt;" in bracket_escaped
    
    def test_conformer_id_removal_workflow(self):
        """Test conformer ID removal workflow"""
        names = ["molecule_001", "compound_123", "simple_name"]
        
        cleaned_names = [remove_omega_conformer_id(name) for name in names]
        
        assert cleaned_names[0] == "molecule"
        assert cleaned_names[1] == "compound"
        assert cleaned_names[2] == "simple_name"
    
    def test_function_availability(self):
        """Helper regex should remain a compiled conformer-id matcher."""
        assert isinstance(CONFORMER_ID_REGEX, re.Pattern)
