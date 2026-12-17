"""RDKit objects in IPython, marimo and display() (spec C5)."""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

Chem = pytest.importorskip("rdkit.Chem")
pytest.importorskip("IPython")

ROOT = Path(__file__).resolve().parent.parent


def _run(code: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)],
        cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


_FORMAT_WITH_REAL_FORMATTER = """
    from unittest.mock import MagicMock, patch
    from IPython.core.formatters import HTMLFormatter
    formatter = HTMLFormatter()
    shell = MagicMock()
    shell.display_formatter.formatters = {"text/html": formatter}
    {before}
    import cnotebook.ipython_ext as ext
    with patch.object(ext, "_get_ipython", return_value=shell):
        ext.register_ipython_formatters()
    {after}
    from rdkit import Chem
    mol = Chem.MolFromSmiles("CCO")
    html = formatter(mol)
    print("cnotebook" if html and "max-width:none" in html else "other")
"""


class TestIPython:
    """cnotebook's formatter wins over RDKit's IPythonConsole in both import orders."""

    def test_console_imported_before(self):
        """IPythonConsole imported before cnotebook registers."""
        code = _FORMAT_WITH_REAL_FORMATTER.replace(
            "{before}", "from rdkit.Chem.Draw import IPythonConsole").replace("{after}", "")
        assert _run(code) == "cnotebook"

    def test_console_imported_after(self):
        """IPythonConsole imported after cnotebook registers."""
        code = _FORMAT_WITH_REAL_FORMATTER.replace("{before}", "").replace(
            "{after}", "from rdkit.Chem.Draw import IPythonConsole")
        assert _run(code) == "cnotebook"

    def test_names_registered_without_importing_rdkit(self):
        """Registration is by name, so it does not import RDKit."""
        out = _run("""
            import sys
            from unittest.mock import MagicMock, patch
            import cnotebook.ipython_ext as ext
            shell = MagicMock()
            with patch.object(ext, "_get_ipython", return_value=shell):
                ext.register_ipython_formatters()
            fmt = shell.display_formatter.formatters.__getitem__.return_value
            names = {c.args[:2] for c in fmt.for_type_by_name.call_args_list}
            print(("rdkit.Chem.rdchem", "Mol") in names, "rdkit" in sys.modules)
        """)
        assert out == "True False"


class TestMarimo:
    """_mime_ is installed on Chem.Mol whenever rdkit.Chem is imported."""

    @pytest.mark.parametrize("order", ["cnotebook-first", "rdkit-first"])
    def test_mime_installed(self, order):
        """Both import orders end with Chem.Mol._mime_ returning cnotebook HTML."""
        first, second = ("import cnotebook", "from rdkit import Chem") if order == "cnotebook-first" \
            else ("from rdkit import Chem", "import cnotebook")
        out = _run(f"""
            {first}
            {second}
            from rdkit import Chem
            mime, html = Chem.MolFromSmiles("CCO")._mime_()
            import re
            print(mime, re.fullmatch(r"<img src='data:image/png;base64,[A-Za-z0-9+/=]+' style='width:\\d+px;height:\\d+px;max-width:none' />", html) is not None)
        """)
        assert out == "text/html True"

    def test_display_mime(self):
        """RDKitDisplay renders through _mime_ as well."""
        out = _run("""
            import cnotebook
            from rdkit import Chem
            from cnotebook.core.context import CNotebookContext
            from cnotebook.core.render import make_depiction
            disp = make_depiction(Chem.MolFromSmiles("CCO"), ctx=CNotebookContext()).display
            mime, html = disp._mime_()
            import re
            print(mime, re.fullmatch(r"<img src='data:image/png;base64,[A-Za-z0-9+/=]+' style='width:\\d+px;height:\\d+px;max-width:none' />", html) is not None)
        """)
        assert out == "text/html True"


class TestDisplayAndRenderApi:
    """display(), render_molecule and save_image accept RDKit molecules."""

    def test_display(self):
        """display() returns HTML for an RDKit molecule."""
        import cnotebook

        result = cnotebook.display(Chem.MolFromSmiles("c1ccccc1O"))
        text = getattr(result, "data", result)
        assert "max-width:none" in str(text)

    def test_render_molecule_and_save_image(self, tmp_path):
        """render_molecule returns bytes in both formats and save_image writes a file."""
        from cnotebook.core.render import render_molecule, save_image

        mol = Chem.MolFromSmiles("c1ccccc1O")
        assert render_molecule(mol, format="png")[:8] == b"\x89PNG\r\n\x1a\n"
        assert b"<svg" in render_molecule(mol, format="svg")
        path = save_image(mol, tmp_path / "phenol.svg")
        assert path.read_bytes().lstrip().startswith(b"<?xml")
