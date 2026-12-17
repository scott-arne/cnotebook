"""import cnotebook and the notebook integrations never import a toolkit themselves."""

import subprocess
import sys

_LIST_TOOLKITS = "print(sorted(m for m in sys.modules if m.split('.')[0] in ('openeye', 'rdkit', 'oechem')))\n"


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)


class TestToolkitImports:
    """Toolkits are imported only when the user's own objects need them."""

    def test_import_cnotebook_imports_no_toolkit(self):
        """A bare import loads neither OpenEye nor RDKit."""
        out = _run("import sys, cnotebook\n" + _LIST_TOOLKITS)
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip() == "[]"

    def test_import_cnotebook_imports_no_dataframe_package(self):
        """A bare import leaves pandas, polars and the molecule frame packages alone."""
        names = ("pandas", "polars", "oepandas", "oepolars", "rdpandas", "rdpolars")
        out = _run(f"import sys, cnotebook\nprint([m for m in {names!r} if m in sys.modules])\n")
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip() == "[]"

    def test_ipython_registration_imports_no_toolkit(self):
        """Registering the IPython formatters goes by type name."""
        code = (
            "import sys\n"
            "from IPython.core.interactiveshell import InteractiveShell\n"
            "InteractiveShell.instance()\n"
            "import cnotebook\n" + _LIST_TOOLKITS
        )
        out = _run(code)
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip() == "[]"

    def test_marimo_integration_imports_no_toolkit(self):
        """The marimo integration waits for the toolkit instead of importing it."""
        out = _run("import sys, marimo, cnotebook, cnotebook.marimo_ext\n" + _LIST_TOOLKITS)
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip() == "[]"

    def test_import_without_any_toolkit_names_both_extras(self):
        """With neither toolkit installed the error says how to install one."""
        code = (
            "import importlib.util\n"
            "real = importlib.util.find_spec\n"
            "def hidden(name, *args, **kwargs):\n"
            "    return None if name.split('.')[0] in ('openeye', 'rdkit') else real(name, *args, **kwargs)\n"
            "importlib.util.find_spec = hidden\n"
            "try:\n"
            "    import cnotebook\n"
            "except ImportError as exc:\n"
            "    print(exc)\n"
        )
        out = _run(code)
        assert "cnotebook[openeye]" in out.stdout and "cnotebook[rdkit]" in out.stdout
