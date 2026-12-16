"""Tests for the packaging metadata that CI and the release read out of ``pyproject.toml``.

CI installs the extras by name and builds its matrix from the classifiers, so the assertions here
are exact rather than existence checks: an entry that is dropped, added or re-floored has to fail
in this suite rather than in a job that only runs on a tag.
"""

import glob
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

_REPO_ROOT = Path(__file__).resolve().parent.parent

_REQUIRES_PYTHON = ">=3.11"

# Every ``Programming Language :: Python`` classifier the project claims, checked as a set so a
# version advertised on PyPI but absent from ``requires-python`` and the CI matrix cannot slip in.
_PYTHON_CLASSIFIERS = {
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3 :: Only",
}

_OPENEYE = {"openeye-toolkits": ">=2025.2.1"}
_RDKIT = {"rdkit": ">=2025.09.2"}
_PANDAS = {"pandas": ">=2.2.2"}
_POLARS = {"polars": ">=1.44.1"}
# 0.18.1 is the first marimo whose table formatter registry and column addressing the marimo
# integration works with; older releases leave it disabled or render depictions as text.
_NOTEBOOK = {"anywidget": ">=0.9.0", "ipython": ">=8.0.0", "marimo": ">=0.18.1"}

_EXTRAS = {
    "openeye": _OPENEYE,
    "rdkit": _RDKIT,
    # 3.4.1 and 0.6.1 are the first releases that declare the scipy and tqdm they import.
    "oepandas": _OPENEYE | _PANDAS | {"oepandas": ">=3.4.1"},
    "oepolars": _OPENEYE | _POLARS | {"oepolars": ">=0.6.1"},
    "rdpandas": _RDKIT | _PANDAS | {"rdpandas": ">=1.0.0"},
    "rdpolars": _RDKIT | _POLARS | {"rdpolars": ">=1.0.0"},
    "notebook": _NOTEBOOK,
    # The all extra is every other runtime extra merged, written out because no extra may
    # refer to another; a floor that drifts from its single-purpose extra is the failure to catch.
    "all": _OPENEYE | _RDKIT | _PANDAS | _POLARS | _NOTEBOOK
    | {"oepandas": ">=3.4.1", "oepolars": ">=0.6.1", "rdpandas": ">=1.0.0", "rdpolars": ">=1.0.0"},
    # jinja2 is pandas' optional dependency for DataFrame.style, which the .chem.style tests use.
    "test": {"pytest": "", "pytest-cov": "", "invoke": "", "jinja2": ""},
    "dev": {
        "invoke": "", "build": "", "twine": "", "pytest": "", "ruff": "~=0.16.6", "mypy": "~=2.3.1",
        "nbclient": "", "ipykernel": "",
    },
}

_PACKAGE_DATA = ["py.typed", "grid/static/*", "c3d/static/*", "core/static/*", "fonts/*"]


def _pyproject():
    """Parse the project's packaging metadata.

    :returns: The contents of ``pyproject.toml``, read from the repository root rather than from
        the working directory, so the suite gives the same answer wherever it is launched.
    """
    return tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text())


def _requirements(specifications):
    """Summarise one extra's dependency list.

    :param specifications: Requirement strings of a single extra.
    :returns: Canonical distribution name mapped to its version specifier, so the comparison sees
        the whole constraint -- an added ceiling, or one contradicting the floor -- rather than a
        prefix of the name.
    """
    return {canonicalize_name(req.name): str(req.specifier) for req in map(Requirement, specifications)}


def test_pyproject_metadata():
    """The interpreter floor and the advertised Python versions are the ones the release supports."""
    project = _pyproject()["project"]
    assert project["requires-python"] == _REQUIRES_PYTHON
    advertised = {c for c in project["classifiers"] if c.startswith("Programming Language :: Python ::")}
    assert advertised == _PYTHON_CLASSIFIERS


def test_optional_dependencies():
    """Each extra holds exactly the distributions, and the floors, that CI and the release install."""
    extras = _pyproject()["project"]["optional-dependencies"]
    assert set(extras) == set(_EXTRAS)
    for name, expected in _EXTRAS.items():
        assert _requirements(extras[name]) == expected, name


def test_package_data_ships_the_static_assets():
    """The declared package data is the expected list, and every entry still resolves to a file."""
    patterns = _pyproject()["tool"]["setuptools"]["package-data"]["cnotebook"]
    assert patterns == _PACKAGE_DATA
    for pattern in patterns:
        if "*" in pattern:
            assert glob.glob(str(_REPO_ROOT / "cnotebook" / pattern)), pattern
        else:
            assert (_REPO_ROOT / "cnotebook" / pattern).is_file(), pattern


def test_base_install_requires_no_toolkit():
    """requirements.txt lists no requirement at all: every toolkit comes from an extra."""
    lines = [line.strip() for line in (_REPO_ROOT / "requirements.txt").read_text().splitlines()]
    assert [line for line in lines if line and not line.startswith("#")] == []


def test_description_and_keywords_name_both_toolkits():
    """PyPI search finds the package under either toolkit."""
    project = _pyproject()["project"]
    assert "RDKit" in project["description"] and "OpenEye" in project["description"]
    assert {"openeye", "rdkit"} <= set(project["keywords"])


def test_built_metadata_carries_the_extras(tmp_path):
    """The METADATA setuptools builds has the same requirement sets as the table above."""
    import email.parser
    import subprocess
    import sys

    # Python 3.12+ environments do not ship setuptools unless something installs it.
    pytest.importorskip("setuptools")
    code = ("import sys; from setuptools import build_meta; "
            "print(build_meta.prepare_metadata_for_build_wheel(sys.argv[1]))")
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], cwd=_REPO_ROOT,
                            capture_output=True, text=True, check=False, timeout=300)
    assert result.returncode == 0, result.stderr
    dist_info = result.stdout.strip().splitlines()[-1]
    metadata = email.parser.Parser().parsestr((tmp_path / dist_info / "METADATA").read_text())
    by_extra: dict[str, dict[str, str]] = {}
    base = []
    for line in metadata.get_all("Requires-Dist") or []:
        req = Requirement(line)
        extra = next((m for m in _EXTRAS if req.marker is not None and req.marker.evaluate({"extra": m})), None)
        if extra is None:
            base.append(req.name)
            continue
        for name in _EXTRAS:
            if req.marker.evaluate({"extra": name}):
                by_extra.setdefault(name, {})[canonicalize_name(req.name)] = str(req.specifier)
    assert base == []
    assert set(metadata.get_all("Provides-Extra") or []) == set(_EXTRAS)
    for name, expected in _EXTRAS.items():
        assert by_extra.get(name, {}) == expected, name
