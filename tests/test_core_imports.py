import ast
import subprocess
import sys
from pathlib import Path

import pytest


def test_core_context_exports_render_context():
    from cnotebook.core.context import CNotebookContext, RenderContext
    assert RenderContext is CNotebookContext


def test_old_context_path_still_works():
    # Back-compat: the pre-extraction import path must keep resolving.
    from cnotebook.context import CNotebookContext as Old
    from cnotebook.core.context import CNotebookContext as New
    assert Old is New


def test_core_render_exports():
    from cnotebook.core.render import oeimage_to_html, oemol_to_image
    assert callable(oemol_to_image)
    assert callable(oeimage_to_html)


def test_old_render_path_still_works():
    from cnotebook.core.render import oemol_to_image as new
    from cnotebook.render import oemol_to_image as old
    assert old is new


def test_core_helpers_align_exports():
    from cnotebook.core.align import create_aligner
    from cnotebook.core.helpers import highlight_smarts
    assert callable(highlight_smarts)
    assert callable(create_aligner)


def test_old_helpers_align_paths_still_work():
    from cnotebook.align import create_aligner as old_a
    from cnotebook.core.align import create_aligner as new_a
    from cnotebook.core.helpers import highlight_smarts as new_h
    from cnotebook.helpers import highlight_smarts as old_h
    assert old_h is new_h and old_a is new_a


def test_core_convert_exports():
    from cnotebook.core.convert import MoleculeData, convert_design_unit, convert_molecule
    assert callable(MoleculeData)
    assert callable(convert_molecule)
    assert callable(convert_design_unit)


def test_old_convert_path_still_works():
    from cnotebook.c3d.convert import convert_molecule as old
    from cnotebook.core.convert import convert_molecule as new
    assert old is new


def test_core_never_imports_a_notebook_runtime():
    # cnotebook.core is the layer that knows only cnotebook.engines and the standard library;
    # a module that reaches for IPython or marimo -- including the private
    # display helpers, whose whole job is to look for them -- does not belong in it.
    import ast
    from pathlib import Path

    import cnotebook.core

    forbidden = {"IPython", "marimo", "cnotebook._display_support"}
    offenders = []
    for path in sorted(Path(cnotebook.core.__path__[0]).rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            # A lazy import inside a function is still a dependency of the layer, so the
            # whole tree is walked rather than just the module body.
            offenders += [f"{path.name}:{node.lineno} {name}" for name in names
                          if name.split(".")[0] in forbidden or name in forbidden]
    assert offenders == []


def test_core_imports_with_no_notebook_runtime_installed():
    # The static check above cannot see an import hidden behind a try/except, and
    # oefastapi installs neither notebook runtime, so prove the layer really loads.
    import subprocess
    import sys

    code = (
        "import builtins, pkgutil, sys\n"
        "real = builtins.__import__\n"
        "def guard(name, *args, **kwargs):\n"
        "    if name.split('.')[0] in ('IPython', 'marimo'): raise ImportError(name)\n"
        "    return real(name, *args, **kwargs)\n"
        "builtins.__import__ = guard\n"
        "import cnotebook.core\n"
        "for info in pkgutil.iter_modules(cnotebook.core.__path__):\n"
        "    __import__('cnotebook.core.' + info.name)\n"
        "print('IPython' in sys.modules, 'marimo' in sys.modules)\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("False False")


# Toolkit imports live only in the engine packages; every other module reaches toolkit
# behaviour through cnotebook.engines. A module that must import a toolkit for another reason
# is listed here with that reason as the value. The list is meant to stay empty.
_TOOLKIT_ROOTS = {"openeye", "rdkit"}
_ENGINE_PACKAGES = ("engines/openeye/", "engines/rdkit/")
_ALLOWED_TOOLKIT_IMPORTS: dict[str, str] = {}


def _toolkit_imports(path: Path) -> list[tuple[int, str]]:
    """Every absolute import of a toolkit in *path*, including lazy ones inside functions."""
    return _toolkit_imports_in(path.read_text(encoding="utf-8"))


def _toolkit_imports_in(source: str) -> list[tuple[int, str]]:
    """Toolkit imports in *source*: statements, plus literal ``__import__``/``import_module`` calls."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [node.module or ""]
        elif isinstance(node, ast.Call) and _is_dynamic_import(node.func) and node.args:
            first = node.args[0]
            names = [first.value] if isinstance(first, ast.Constant) and isinstance(first.value, str) else []
        else:
            continue
        found += [(node.lineno, name) for name in names if name.split(".")[0] in _TOOLKIT_ROOTS]
    return sorted(found)


def _is_dynamic_import(func: ast.expr) -> bool:
    """Whether *func* is ``__import__`` or an attribute named ``import_module``."""
    if isinstance(func, ast.Name):
        return func.id == "__import__"
    return isinstance(func, ast.Attribute) and func.attr == "import_module"


def _package_root() -> Path:
    import cnotebook

    return Path(cnotebook.__path__[0])


def test_toolkit_scan_sees_literal_dynamic_imports():
    source = ('import importlib\n'
              'def f():\n'
              '    importlib.import_module("openeye.oechem")\n'
              '    __import__("rdkit")\n'
              '    importlib.import_module(name)\n')
    assert _toolkit_imports_in(source) == [(3, "openeye.oechem"), (4, "rdkit")]


def test_docstring_examples_are_not_imports():
    """The git grep the brief used matches c3d.py's docstring; the AST scan does not."""
    assert _toolkit_imports(_package_root() / "c3d" / "c3d.py") == []


def test_only_the_engine_packages_import_a_toolkit():
    root = _package_root()
    offenders = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if relative.startswith(_ENGINE_PACKAGES) or relative in _ALLOWED_TOOLKIT_IMPORTS:
            continue
        offenders += [f"{relative}:{line} {name}" for line, name in _toolkit_imports(path)]
    assert offenders == []


def test_every_allowlisted_module_still_imports_a_toolkit():
    # An entry that no longer applies would hide a future toolkit import in that file
    root = _package_root()
    stale = [name for name in _ALLOWED_TOOLKIT_IMPORTS if not _toolkit_imports(root / name)]
    assert stale == []


def test_cnotebook_modules_import_with_both_toolkits_blocked():
    # The AST check cannot see an import made through importlib or hidden in a dependency, so
    # prove every module outside the engines loads without a toolkit. pandas_ext and polars_ext
    # are skipped because oepandas and oepolars import OpenEye; Stage 9 makes them generic.
    code = (
        "import builtins, pkgutil, sys\n"
        "real = builtins.__import__\n"
        "def guard(name, *args, **kwargs):\n"
        "    if name.split('.')[0] in ('openeye', 'rdkit'): raise ImportError(name)\n"
        "    return real(name, *args, **kwargs)\n"
        "builtins.__import__ = guard\n"
        "import cnotebook\n"
        "skip = ('cnotebook.engines.openeye', 'cnotebook.engines.rdkit', 'cnotebook.pandas_ext', 'cnotebook.polars_ext')\n"
        "for info in pkgutil.walk_packages(cnotebook.__path__, 'cnotebook.'):\n"
        "    if not info.name.startswith(skip):\n"
        "        __import__(info.name)\n"
        "print(sorted(m for m in sys.modules if m.split('.')[0] in ('openeye', 'rdkit')))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("[]")


def test_align_star_import_exports_the_mask_helpers():
    pytest.importorskip("openeye.oechem")
    namespace: dict = {}
    exec("from cnotebook.align import *", namespace)  # noqa: S102 - the statement under test
    for name in ("atom_fp_typemap", "bond_fp_typemap", "get_atom_mask", "get_bond_mask", "Aligner"):
        assert name in namespace


def test_align_star_import_works_without_openeye(monkeypatch):
    # Review Focus and the decision 10 correction: an RDKit-only install can star-import.
    # cnotebook.align computes __all__ at star-import time, so no reload is needed.
    from cnotebook import engines

    monkeypatch.setattr(engines, "available_engines", lambda: ("rdkit",))
    namespace: dict = {}
    exec("from cnotebook.align import *", namespace)  # noqa: S102 - the statement under test
    assert "Aligner" in namespace and "create_aligner" in namespace
    assert "get_atom_mask" not in namespace


def test_align_star_import_works_with_an_unlicensed_openeye():
    # OpenEye installed but unlicensed: the engine package raises EngineUnavailableError on
    # import, so the four helpers cannot be resolved and a star import must leave them out.
    # A child process keeps the patched licence check out of this session's engine registry.
    pytest.importorskip("openeye.oechem")
    code = (
        "import sys\n"
        "from openeye import oechem\n"
        "oechem.OEChemIsLicensed = lambda *args, **kwargs: False\n"
        "import cnotebook.align\n"
        "assert 'cnotebook.engines.openeye' not in sys.modules\n"
        "namespace = {}\n"
        "exec('from cnotebook.align import *', namespace)\n"
        "print(sorted(name for name in namespace if not name.startswith('__')))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().splitlines()[-1] == str(sorted([
        "Aligner", "OEFingerprintAligner", "OEMCSSearchAligner", "OESubSearchAligner",
        "create_aligner", "fingerprint_maker",
    ]))
