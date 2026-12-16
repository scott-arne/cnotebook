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
    mismatch = golden.environment_mismatch(MANIFEST)
    if mismatch is not None:
        pytest.skip(mismatch)
    from cnotebook import config

    # Mirror scripts/golden.py main(): the goldens come from an empty config and no engine or
    # display-mode override. The config is cached, so reload it under that environment and put
    # the previous one back afterwards for the other test modules.
    previous = config._CONFIG
    try:
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("CNOTEBOOK_CONFIG", str(golden.EMPTY_CONFIG))
            mp.delenv("CNOTEBOOK_ENGINE", raising=False)
            mp.delenv("CNOTEBOOK_DISPLAY_MODE", raising=False)
            config.load_config()
            return dict(golden.artefacts())
    finally:
        config._CONFIG = previous


class TestGoldenImages:
    """OpenEye output must match the stored 4.x artefacts exactly."""

    def test_manifest_exists(self):
        """The capture has been run and committed."""
        assert MANIFEST_PATH.exists(), "run `invoke golden` on the 4.x code and commit the result"
        assert MANIFEST["openeye"] == golden.GOLDEN_OPENEYE_VERSION

    def test_manifest_records_the_capture_environment(self):
        """The manifest says which machine and Python build its bytes are exact for."""
        assert set(MANIFEST["environment"]) == set(golden.capture_environment())

    def test_artefact_names_unchanged(self, produced):
        """No artefact was added or dropped since the capture."""
        assert sorted(produced) == sorted(MANIFEST["artefacts"])

    @pytest.mark.parametrize("name", sorted(MANIFEST["artefacts"]))
    def test_artefact_bytes(self, produced, name):
        """Each artefact is byte-identical to its golden file."""
        expected = (golden.GOLDEN_DIR / name).read_bytes()
        # Compared outside the assert so pytest reports sizes, not a diff of two binary blobs.
        identical = produced[name] == expected
        assert identical, f"{name} differs from the 4.x golden ({len(produced[name])} vs {len(expected)} bytes)"


class TestCaptureEnvironment:
    """The goldens are exact only where they were captured, and say so when skipped."""

    def test_names_the_system_machine_and_python_distribution(self):
        """The fingerprint covers what changed OpenEye's bytes in practice."""
        env = golden.capture_environment()
        assert set(env) == {"system", "machine", "python"}
        assert all(isinstance(value, str) and value for value in env.values())

    def test_a_matching_environment_has_no_mismatch(self):
        """A manifest captured here runs its byte checks here."""
        assert golden.environment_mismatch({"environment": golden.capture_environment()}) is None

    def test_a_different_python_build_is_named(self):
        """The skip reason names the field that differs, with both values."""
        captured = golden.capture_environment() | {"python": "elsewhere"}
        reason = golden.environment_mismatch({"environment": captured})
        here = golden.capture_environment()["python"]
        assert reason is not None and "python" in reason and "elsewhere" in reason and here in reason

    def test_a_manifest_without_an_environment_is_a_mismatch(self):
        """An older manifest cannot vouch for this machine."""
        reason = golden.environment_mismatch({})
        assert reason is not None and "environment" in reason
