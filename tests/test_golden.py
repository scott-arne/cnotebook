"""Byte-for-byte comparison of OpenEye output with the 4.x goldens.

The goldens were captured from cnotebook 4.x before the engine refactor (spec A1). Tests
never regenerate them; ``invoke golden`` does, after a determinism check.
"""

import importlib.util
import json
from pathlib import Path

import pytest

pytest.importorskip("openeye")

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("cnotebook_golden", ROOT / "scripts" / "golden.py")
assert _SPEC is not None and _SPEC.loader is not None
golden = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(golden)

MANIFEST_PATH = golden.GOLDEN_DIR / "manifest.json"
MANIFEST = json.loads(MANIFEST_PATH.read_text()) if MANIFEST_PATH.exists() else {"artefacts": {}}


@pytest.fixture(scope="module")
def produced() -> dict[str, bytes]:
    """Render every artefact once for the whole module."""
    from openeye import oechem

    installed = oechem.OEToolkitsGetRelease()
    if installed != MANIFEST.get("openeye"):
        pytest.skip(f"goldens were captured with OpenEye {MANIFEST.get('openeye')}, found {installed}")
    return dict(golden.artefacts())


class TestGoldenImages:
    """OpenEye output must match the stored 4.x artefacts exactly."""

    def test_manifest_exists(self):
        """The capture has been run and committed."""
        assert MANIFEST_PATH.exists(), "run `invoke golden` on the 4.x code and commit the result"
        assert MANIFEST["openeye"] == golden.GOLDEN_OPENEYE_VERSION

    def test_artefact_names_unchanged(self, produced):
        """No artefact was added or dropped since the capture."""
        assert sorted(produced) == sorted(MANIFEST["artefacts"])

    @pytest.mark.parametrize("name", sorted(MANIFEST["artefacts"]))
    def test_artefact_bytes(self, produced, name):
        """Each artefact is byte-identical to its golden file."""
        expected = (golden.GOLDEN_DIR / name).read_bytes()
        assert produced[name] == expected, f"{name} differs from the 4.x golden"
