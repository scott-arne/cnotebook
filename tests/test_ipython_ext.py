import logging
from unittest.mock import MagicMock, patch

import pytest

from cnotebook import ipython_ext
from cnotebook.core import render
from cnotebook.engines import available_engines
from cnotebook.ipython_ext import (
    register_dataframe_formatters_by_name,
    register_ipython_formatters,
)

EXPECTED_OPENEYE_NAMES = {
    ("oechem", "OEMolBase"): render.molecule_to_html,
    ("oedepict", "OE2DMolDisplay"): render.display_to_html,
    ("oechem", "OEDesignUnit"): render.oedu_to_html,
    ("oedepict", "OEImage"): render.oeimage_to_html,
}


def _make_mock_ipython():
    """Create a mock IPython instance with an HTML formatter.

    :returns: Tuple of (mock ipython instance, mock html_formatter).
    """
    mock_ipython = MagicMock()
    mock_html_formatter = MagicMock()
    mock_html_formatter.deferred_printers = {}
    mock_ipython.display_formatter.formatters.__getitem__.return_value = mock_html_formatter
    return mock_ipython, mock_html_formatter


class TestRegisterByName:
    """Bare toolkit objects are registered by type name for every available engine."""

    @pytest.mark.skipif("openeye" not in available_engines(), reason="OpenEye Toolkits not installed")
    @patch("cnotebook.ipython_ext._get_ipython")
    def test_registers_openeye_type_names(self, mock_get_ipython):
        """Every OpenEye class name is deferred to its neutral renderer; no type is imported."""
        shell = MagicMock()
        mock_get_ipython.return_value = shell
        html_formatter = shell.display_formatter.formatters["text/html"]
        html_formatter.deferred_printers = {}
        ipython_ext.register_ipython_formatters()
        registered = {call.args[:2]: call.args[2] for call in html_formatter.for_type_by_name.call_args_list}
        for key, func in EXPECTED_OPENEYE_NAMES.items():
            assert registered[key] is func
        html_formatter.for_type.assert_not_called()

    @patch("cnotebook.ipython_ext._get_ipython")
    def test_skips_names_already_claimed(self, mock_get_ipython):
        """A type name someone else registered is left alone."""
        shell = MagicMock()
        mock_get_ipython.return_value = shell
        html_formatter = shell.display_formatter.formatters["text/html"]
        html_formatter.deferred_printers = {("oechem", "OEMolBase"): object()}
        ipython_ext.register_ipython_formatters()
        registered = {call.args[:2] for call in html_formatter.for_type_by_name.call_args_list}
        assert ("oechem", "OEMolBase") not in registered

    @patch("cnotebook.ipython_ext._get_ipython")
    def test_looks_up_text_html_formatter(self, mock_get_ipython):
        """The html formatter is retrieved via the 'text/html' key."""
        mock_ipython, _ = _make_mock_ipython()
        mock_get_ipython.return_value = mock_ipython

        register_ipython_formatters()

        mock_ipython.display_formatter.formatters.__getitem__.assert_called_with("text/html")

    def test_names_match_the_installed_openeye_classes(self):
        """IPython matches on __module__ and __name__, so the names must be the real ones."""
        oechem = pytest.importorskip("openeye.oechem")
        from openeye import oedepict

        names = {(module, name) for module, name, _kind in ipython_ext._TOOLKIT_TYPE_NAMES["openeye"]}
        for cls in (oechem.OEMolBase, oedepict.OE2DMolDisplay, oechem.OEDesignUnit, oedepict.OEImage):
            assert (cls.__module__, cls.__name__) in names


class TestRegisterNoopWhenNoIpython:
    """Test register_ipython_formatters when IPython is not active."""

    @patch('cnotebook.ipython_ext._get_ipython')
    def test_register_noop_when_get_ipython_returns_none(self, mock_get_ipython, caplog):
        """register_ipython_formatters() should emit a debug log when get_ipython() returns None."""
        mock_get_ipython.return_value = None

        with caplog.at_level(logging.DEBUG, logger="cnotebook"):
            register_ipython_formatters()

        assert any("no IPython shell" in record.message for record in caplog.records)

    @patch('cnotebook.ipython_ext._get_ipython')
    def test_by_name_registration_noop_without_a_shell(self, mock_get_ipython):
        """Nothing to register against, and nothing raised either."""
        mock_get_ipython.return_value = None

        register_dataframe_formatters_by_name()

    @patch('cnotebook.ipython_ext._get_ipython')
    def test_registration_noop_when_the_shell_has_no_display_formatter(self, mock_get_ipython):
        """A shell that has no display formatter is treated as no shell at all.

        ``display_formatter`` is an optional trait, so a shell can answer ``None`` for it;
        reaching through that for ``formatters`` would raise instead of skipping.
        """
        mock_ipython, mock_html_formatter = _make_mock_ipython()
        mock_ipython.display_formatter = None
        mock_get_ipython.return_value = mock_ipython

        assert ipython_ext._html_formatter() is None

        register_ipython_formatters()
        register_dataframe_formatters_by_name()

        mock_html_formatter.for_type.assert_not_called()
        mock_html_formatter.for_type_by_name.assert_not_called()


class TestRegisterDataFrameFormattersByName:
    """Test the DataFrame registration that does not import pandas or polars."""

    @patch('cnotebook.ipython_ext._get_ipython')
    def test_registers_both_libraries_by_name(self, mock_get_ipython):
        """Every supported type name is deferred to the matching renderer."""
        mock_ipython, mock_html_formatter = _make_mock_ipython()
        mock_get_ipython.return_value = mock_ipython

        register_dataframe_formatters_by_name()

        expected = [((module, name, ipython_ext._render_pandas))
                    for module, name in ipython_ext._PANDAS_DATAFRAME_NAMES]
        expected += [((module, name, ipython_ext._render_polars))
                     for module, name in ipython_ext._POLARS_DATAFRAME_NAMES]
        assert [call.args for call in mock_html_formatter.for_type_by_name.call_args_list] == expected

    def test_registered_names_match_the_installed_dataframe_classes(self):
        """A name that no installed release reports would silently never match.

        IPython matches a deferred printer on the class's ``__module__``/``__name__``, and
        both libraries have moved theirs (pandas 3 reports ``pandas``, pandas 2 reported
        ``pandas.core.frame``), so the registered names are checked against the real ones.
        """
        pd = pytest.importorskip("pandas")
        pl = pytest.importorskip("polars")

        assert (pd.DataFrame.__module__, pd.DataFrame.__name__) in ipython_ext._PANDAS_DATAFRAME_NAMES
        assert (pl.DataFrame.__module__, pl.DataFrame.__name__) in ipython_ext._POLARS_DATAFRAME_NAMES

    def test_renderers_use_the_cnotebook_adapters(self):
        """The deferred callables render through cnotebook, not through the library's own HTML."""
        pd = pytest.importorskip("pandas")
        pl = pytest.importorskip("polars")
        from cnotebook.pandas_ext import render_dataframe
        from cnotebook.polars_ext import render_polars_dataframe

        frame = pd.DataFrame({"a": [1]})
        with patch("cnotebook.pandas_ext.render_dataframe", wraps=render_dataframe) as rendered:
            assert "<table" in ipython_ext._render_pandas(frame)
        rendered.assert_called_once_with(frame)

        frame = pl.DataFrame({"a": [1]})
        with patch("cnotebook.polars_ext.render_polars_dataframe", wraps=render_polars_dataframe) as rendered:
            assert "<table" in ipython_ext._render_polars(frame)
        rendered.assert_called_once_with(frame)

    def test_renderers_fall_back_to_the_library_when_the_adapter_is_missing(self):
        """An adapter that cannot import must cost the styling, not the output."""
        class Frame:
            def _repr_html_(self):
                return "<table>plain</table>"

        real_import = __import__

        def guard(name, *args, **kwargs):
            if name in ("cnotebook.pandas_ext", "cnotebook.polars_ext"):
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=guard):
            assert ipython_ext._render_pandas(Frame()) == "<table>plain</table>"
            assert ipython_ext._render_polars(Frame()) == "<table>plain</table>"


def test_frames_render_through_their_library_without_a_provider(monkeypatch):
    """A plain frame in a session with no molecule package keeps pandas' and polars' own HTML."""
    import pandas as pd

    import cnotebook.frames.providers as fp
    from cnotebook import ipython_ext

    monkeypatch.setattr(fp, "_PROVIDERS", {"pandas": {}, "polars": {}})
    df = pd.DataFrame({"a": [1, 2]})
    assert ipython_ext._render_pandas(df) == df._repr_html_()


def test_polars_frames_render_through_polars_without_a_provider(monkeypatch):
    import polars as pl

    import cnotebook.frames.providers as fp
    from cnotebook import ipython_ext

    monkeypatch.setattr(fp, "_PROVIDERS", {"pandas": {}, "polars": {}})
    df = pl.DataFrame({"a": [1, 2]})
    assert ipython_ext._render_polars(df) == df._repr_html_()
