# C3D 3D Molecule Viewer Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a `c3d` submodule to cnotebook that enables 3D molecule viewing using 3Dmol.js and the 3dmol-js-gui project.

**Architecture:** The `C3D` class uses a builder pattern — add molecules, configure styles/UI, call `display()`. Internally it generates a self-contained HTML document with 3Dmol.js, the GUI bundle, and an initialization payload all embedded inline. The HTML is rendered in an iframe via anywidget, matching the MolGrid pattern.

**Tech Stack:** Python (OpenEye toolkit, anywidget), JavaScript (3Dmol.js, 3dmol-js-gui Vite build), Polars/Pandas (future), pytest

**Design doc:** `docs/plans/2026-02-17-c3d-3d-viewer-design.md`

---

### Task 1: Add `__C3D_INIT__` Support to 3dmol-js-gui

Add initialization payload handling to the 3dmol-js-gui project so that when
`window.__C3D_INIT__` is set before the app boots, it loads the molecules, applies
styles, configures UI visibility, and skips the quickstart overlay.

**Files:**
- Modify: `/Users/johnss51/Development/web/3dmol-js-gui/src/main.js:747-761`

**Step 1: Write the initialization handler function**

At the end of `main.js` (before the terminal command handler at line 763), replace the
quickstart section (lines 747-761) with initialization logic. The function should:

1. Check for `window.__C3D_INIT__`
2. If present:
   - Load each molecule from `init.molecules[]` using `loadModelData(data, format)` and
     register via `addObject(name, model, modelIndex)`
   - Apply each style from `init.styles[]` using `viewer.setStyle(sel, styleSpec)` /
     `viewer.addStyle(sel, styleSpec)`
   - Configure UI visibility from `init.ui` by toggling CSS classes:
     - `app.classList.toggle('sidebar-hidden', !init.ui.sidebar)`
     - `app.classList.toggle('terminal-hidden', !init.ui.terminal)`
     - If `init.ui.menubar === false`, hide the menubar: `document.getElementById('menubar-container').style.display = 'none'`
   - Set background from `init.background` using `viewer.setBackgroundColor()`
   - Apply `zoomTo` from `init.zoomTo` — if a selection spec, call `viewer.zoomTo(spec)`;
     if null/undefined, call `viewer.zoomTo()`
   - After all styles applied, call `viewer.render()`
   - Skip the quickstart overlay
   - Print "Loaded N molecule(s) from initialization" to terminal
3. If absent: show the quickstart overlay as before

```javascript
// --- Initialization from embedded payload or quickstart ---
let dismissQuickstart = null;

if (window.__C3D_INIT__) {
  const init = window.__C3D_INIT__;

  // Load molecules
  if (init.molecules && Array.isArray(init.molecules)) {
    for (const mol of init.molecules) {
      const model = loadModelData(mol.data, mol.format);
      const modelIndex = model.getID ? model.getID() : null;
      addObject(mol.name, model, modelIndex);
    }
  }

  // Clear default cartoon style applied by loadModelData, then apply configured styles
  if (init.styles && Array.isArray(init.styles)) {
    // First clear all styles
    const v = getViewer();
    v.setStyle({}, {});

    for (const entry of init.styles) {
      v.addStyle(entry.selection || {}, entry.style || {});
    }
  }

  // UI visibility
  if (init.ui) {
    if (init.ui.sidebar === false) {
      app.classList.add('sidebar-hidden');
    }
    if (init.ui.terminal === false) {
      app.classList.add('terminal-hidden');
    }
    if (init.ui.menubar === false) {
      document.getElementById('menubar-container').style.display = 'none';
    }
  }

  // Background color
  if (init.background) {
    getViewer().setBackgroundColor(init.background);
    const st = getState();
    st.settings.bgColor = init.background;
    st.settings.userSetBgColor = true;
    notifyStateChange();
  }

  // Camera
  if (init.zoomTo) {
    getViewer().zoomTo(init.zoomTo);
  } else {
    getViewer().zoomTo();
  }

  getViewer().render();

  const count = init.molecules ? init.molecules.length : 0;
  terminal.print(`Loaded ${count} molecule(s) from initialization`, 'info');
} else {
  // No init payload — show quickstart overlay
  terminal.print('3Dmol.js GUI ready. Type "help" for commands.', 'info');

  dismissQuickstart = showQuickstart({
    async onTry() {
      terminal.print('> fetch 1CRN', 'command');
      try {
        await registry.execute('fetch 1CRN', ctx);
      } catch (e) {
        terminal.print(e.message, 'error');
      }
    },
    onDismiss() {},
  });
}
```

**Step 2: Rebuild the dist**

Run:
```bash
cd /Users/johnss51/Development/web/3dmol-js-gui && npm run build
```

Expected: Clean build with new `dist/assets/index-*.js` and `dist/assets/index-*.css`.

**Step 3: Test manually with a test HTML file**

Create a temporary `test-init.html` in the 3dmol-js-gui root that sets
`window.__C3D_INIT__` with a small PDB string and verifies the payload is consumed.
Open in browser, verify molecule loads and quickstart does NOT appear.

**Step 4: Commit**

```bash
cd /Users/johnss51/Development/web/3dmol-js-gui
git add src/main.js dist/
git commit -m "feat: add __C3D_INIT__ payload support for embedded initialization"
```

---

### Task 2: Download 3Dmol.js Library for Local Bundling

Download a local copy of the 3Dmol.js library for offline embedding.

**Files:**
- Create: `cnotebook/c3d/static/3Dmol-min.js`

**Step 1: Create the c3d submodule directory structure**

```bash
mkdir -p /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static
```

**Step 2: Download 3Dmol-min.js**

```bash
curl -x <corporate proxy URL> -o /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3Dmol-min.js https://3Dmol.org/build/3Dmol-min.js
```

**Step 3: Verify the download**

```bash
wc -c /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3Dmol-min.js
head -c 200 /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3Dmol-min.js
```

Expected: File should be ~1-2MB and start with JavaScript code.

**Step 4: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/c3d/static/3Dmol-min.js
git commit -m "feat(c3d): add local 3Dmol.js library for offline use"
```

---

### Task 3: Copy 3dmol-js-gui Built Assets

Copy the built GUI bundle from 3dmol-js-gui into the c3d static directory.

**Files:**
- Create: `cnotebook/c3d/static/3dmol-gui.js`
- Create: `cnotebook/c3d/static/3dmol-gui.css`

**Step 1: Copy the built assets**

```bash
cp /Users/johnss51/Development/web/3dmol-js-gui/dist/assets/index-*.js /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3dmol-gui.js
cp /Users/johnss51/Development/web/3dmol-js-gui/dist/assets/index-*.css /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3dmol-gui.css
```

**Step 2: Verify files were copied**

```bash
wc -c /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3dmol-gui.js
wc -c /Users/johnss51/Development/python/cnotebook/cnotebook/c3d/static/3dmol-gui.css
```

Expected: ~102KB for JS, ~12KB for CSS.

**Step 3: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/c3d/static/3dmol-gui.js cnotebook/c3d/static/3dmol-gui.css
git commit -m "feat(c3d): add 3dmol-js-gui built assets for offline embedding"
```

---

### Task 4: Implement convert.py (Molecule Conversion)

Create the conversion module that transforms OpenEye objects to PDB/SDF strings
that 3Dmol.js can consume.

**Files:**
- Create: `cnotebook/c3d/convert.py`
- Create: `tests/test_c3d_convert.py`

**Step 1: Write the failing tests**

Create `tests/test_c3d_convert.py`:

```python
"""Tests for C3D molecule conversion utilities."""

import pytest
from openeye import oechem


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def ethanol_3d():
    """Create a 3D ethanol molecule using Omega."""
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CCO")
    mol.SetTitle("Ethanol")
    from openeye import oeomega
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    omega.SetStrictStereo(False)
    omega(mol)
    return mol


@pytest.fixture
def ethanol_2d():
    """Create a 2D ethanol molecule (no 3D coordinates)."""
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    mol.SetTitle("Ethanol")
    return mol


@pytest.fixture
def design_unit(tmp_path):
    """Create a minimal OEDesignUnit for testing.

    Uses a real PDB fragment written to a temp file and processed
    by Spruce, or falls back to an asset file if available.
    """
    # Try loading from the test asset
    import os
    asset_path = os.path.join(
        os.path.dirname(__file__), "..", "examples", "assets",
        "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu"
    )
    if os.path.exists(asset_path):
        du = oechem.OEDesignUnit()
        ifs = oechem.oeifstream(asset_path)
        oechem.OEReadDesignUnit(ifs, du)
        ifs.close()
        return du
    pytest.skip("No design unit test asset available")


# ============================================================================
# MoleculeData Tests
# ============================================================================

class TestMoleculeData:

    def test_dataclass_fields(self):
        from cnotebook.c3d.convert import MoleculeData
        md = MoleculeData(
            name="test", data="ATOM...", format="pdb", source_type="design_unit"
        )
        assert md.name == "test"
        assert md.data == "ATOM..."
        assert md.format == "pdb"
        assert md.source_type == "design_unit"


# ============================================================================
# convert_molecule Tests
# ============================================================================

class TestConvertMolecule:

    def test_converts_3d_mol_to_sdf(self, ethanol_3d):
        from cnotebook.c3d.convert import convert_molecule
        result = convert_molecule(ethanol_3d, name="ethanol")
        assert result.name == "ethanol"
        assert result.format == "sdf"
        assert result.source_type == "molecule"
        # SDF should contain atom block and end marker
        assert "V2000" in result.data or "V3000" in result.data
        assert "$$$$" in result.data

    def test_converts_2d_mol_generates_coords(self, ethanol_2d):
        from cnotebook.c3d.convert import convert_molecule
        result = convert_molecule(ethanol_2d, name="ethanol_2d")
        assert result.format == "sdf"
        assert "$$$$" in result.data

    def test_preserves_molecule_title(self, ethanol_3d):
        from cnotebook.c3d.convert import convert_molecule
        result = convert_molecule(ethanol_3d, name="my_mol")
        assert result.name == "my_mol"

    def test_default_name(self, ethanol_3d):
        from cnotebook.c3d.convert import convert_molecule
        result = convert_molecule(ethanol_3d)
        assert result.name == "Ethanol"  # Uses mol title

    def test_raises_on_wrong_type(self):
        from cnotebook.c3d.convert import convert_molecule
        with pytest.raises(TypeError, match="OEMolBase"):
            convert_molecule("not a molecule")

    def test_raises_on_none(self):
        from cnotebook.c3d.convert import convert_molecule
        with pytest.raises(TypeError):
            convert_molecule(None)


# ============================================================================
# convert_design_unit Tests
# ============================================================================

class TestConvertDesignUnit:

    def test_converts_du_to_pdb(self, design_unit):
        from cnotebook.c3d.convert import convert_design_unit
        result = convert_design_unit(design_unit, name="complex")
        assert result.name == "complex"
        assert result.format == "pdb"
        assert result.source_type == "design_unit"
        # PDB should contain ATOM records
        assert "ATOM" in result.data

    def test_default_name_from_title(self, design_unit):
        from cnotebook.c3d.convert import convert_design_unit
        result = convert_design_unit(design_unit)
        # Should use the DU title or fall back to "design_unit"
        assert result.name != ""

    def test_raises_on_wrong_type(self):
        from cnotebook.c3d.convert import convert_design_unit
        with pytest.raises(TypeError, match="OEDesignUnit"):
            convert_design_unit("not a design unit")

    def test_raises_on_none(self):
        from cnotebook.c3d.convert import convert_design_unit
        with pytest.raises(TypeError):
            convert_design_unit(None)
```

**Step 2: Run tests to verify they fail**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d_convert.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'cnotebook.c3d'`

**Step 3: Implement convert.py**

Create `cnotebook/c3d/convert.py`:

```python
"""Conversion utilities for OpenEye objects to 3Dmol.js-compatible formats."""

import logging
from dataclasses import dataclass

from openeye import oechem

log = logging.getLogger("cnotebook.c3d")


@dataclass
class MoleculeData:
    """Container for converted molecule data ready for 3Dmol.js.

    :param name: User-assigned or auto-detected name.
    :param data: PDB or SDF string content.
    :param format: Format identifier ("pdb" or "sdf").
    :param source_type: Source object type ("molecule" or "design_unit").
    """
    name: str
    data: str
    format: str
    source_type: str


def _mol_to_sdf_string(mol: oechem.OEMolBase) -> str:
    """Write an OEMolBase to an SDF string.

    :param mol: The molecule to convert.
    :returns: SDF-formatted string.
    """
    oss = oechem.oemolostream()
    oss.SetFormat(oechem.OEFormat_SDF)
    oss.openstring()
    oechem.OEWriteMolecule(oss, mol)
    return oss.GetString().decode("utf-8")


def _ensure_3d_coords(mol: oechem.OEMol) -> oechem.OEMol:
    """Ensure molecule has 3D coordinates, generating them if needed.

    :param mol: The molecule to check/generate coords for.
    :returns: Molecule with 3D coordinates.
    :raises ValueError: If conformer generation fails.
    """
    # Check if molecule already has 3D coordinates
    if mol.GetDimension() == 3:
        return mol

    log.warning(
        "Molecule '%s' lacks 3D coordinates. Generating conformer with Omega.",
        mol.GetTitle()
    )

    from openeye import oeomega
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    omega.SetStrictStereo(False)

    result = oechem.OEMol(mol)
    if not omega(result):
        raise ValueError(
            f"Failed to generate 3D coordinates for molecule '{mol.GetTitle()}'. "
            "Provide a molecule with 3D coordinates."
        )
    return result


def convert_molecule(mol, name: str | None = None) -> MoleculeData:
    """Convert an OEMolBase to SDF format for 3Dmol.js.

    :param mol: OpenEye molecule object.
    :param name: Name for this molecule. Defaults to the molecule's title.
    :returns: MoleculeData with SDF content.
    :raises TypeError: If mol is not an OEMolBase subclass.
    :raises ValueError: If 3D coordinate generation fails.
    """
    if not isinstance(mol, oechem.OEMolBase):
        raise TypeError(
            f"Expected an OEMolBase subclass, got {type(mol).__name__}"
        )

    work_mol = oechem.OEMol(mol)
    work_mol = _ensure_3d_coords(work_mol)

    if name is None:
        name = work_mol.GetTitle() or "molecule"

    sdf_str = _mol_to_sdf_string(work_mol)

    return MoleculeData(
        name=name,
        data=sdf_str,
        format="sdf",
        source_type="molecule",
    )


def _du_to_pdb_string(du: oechem.OEDesignUnit) -> str:
    """Write an OEDesignUnit to a PDB string.

    Extracts the full complex (all components) and writes to PDB format.

    :param du: The design unit to convert.
    :returns: PDB-formatted string.
    """
    mol = oechem.OEGraphMol()
    du.GetComponents(mol)

    oss = oechem.oemolostream()
    oss.SetFormat(oechem.OEFormat_PDB)
    oss.openstring()
    oechem.OEWriteMolecule(oss, mol)
    return oss.GetString().decode("utf-8")


def convert_design_unit(du, name: str | None = None) -> MoleculeData:
    """Convert an OEDesignUnit to PDB format for 3Dmol.js.

    :param du: OpenEye design unit object.
    :param name: Name for this molecule. Defaults to the design unit's title.
    :returns: MoleculeData with PDB content.
    :raises TypeError: If du is not an OEDesignUnit.
    """
    if not isinstance(du, oechem.OEDesignUnit):
        raise TypeError(
            f"Expected an OEDesignUnit, got {type(du).__name__}"
        )

    if name is None:
        name = du.GetTitle() or "design_unit"

    pdb_str = _du_to_pdb_string(du)

    return MoleculeData(
        name=name,
        data=pdb_str,
        format="pdb",
        source_type="design_unit",
    )
```

**Step 4: Create `cnotebook/c3d/__init__.py`**

```python
"""C3D: 3D molecule viewer for Jupyter and Marimo notebooks."""
```

(Minimal for now; will export C3D class in Task 5.)

**Step 5: Run the tests**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d_convert.py -v`
Expected: All tests PASS

**Step 6: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/c3d/__init__.py cnotebook/c3d/convert.py tests/test_c3d_convert.py
git commit -m "feat(c3d): add molecule conversion module for OE to PDB/SDF"
```

---

### Task 5: Implement C3D Class (Builder + HTML Generation)

Create the main `C3D` class with the builder API and HTML generation.

**Files:**
- Create: `cnotebook/c3d/c3d.py`
- Modify: `cnotebook/c3d/__init__.py`
- Create: `tests/test_c3d.py`

**Step 1: Write the failing tests**

Create `tests/test_c3d.py`:

```python
"""Tests for C3D 3D molecule viewer."""

import json
import pytest
from openeye import oechem


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def ethanol_3d():
    """Create a 3D ethanol molecule."""
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CCO")
    mol.SetTitle("Ethanol")
    from openeye import oeomega
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    omega.SetStrictStereo(False)
    omega(mol)
    return mol


@pytest.fixture
def benzene_3d():
    """Create a 3D benzene molecule."""
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "c1ccccc1")
    mol.SetTitle("Benzene")
    from openeye import oeomega
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    omega.SetStrictStereo(False)
    omega(mol)
    return mol


# ============================================================================
# Import Tests
# ============================================================================

class TestC3DImport:

    def test_import_from_submodule(self):
        from cnotebook.c3d import C3D
        assert C3D is not None

    def test_import_from_top_level(self):
        from cnotebook import C3D
        assert C3D is not None


# ============================================================================
# Constructor Tests
# ============================================================================

class TestC3DConstructor:

    def test_default_dimensions(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        assert viewer._width == 800
        assert viewer._height == 600

    def test_custom_dimensions(self):
        from cnotebook.c3d import C3D
        viewer = C3D(width=1024, height=768)
        assert viewer._width == 1024
        assert viewer._height == 768


# ============================================================================
# Builder API Tests
# ============================================================================

class TestC3DBuilder:

    def test_add_molecule_returns_self(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D()
        result = viewer.add_molecule(ethanol_3d, name="eth")
        assert result is viewer

    def test_add_molecule_stores_data(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D()
        viewer.add_molecule(ethanol_3d, name="eth")
        assert len(viewer._molecules) == 1
        assert viewer._molecules[0].name == "eth"
        assert viewer._molecules[0].format == "sdf"

    def test_add_molecule_raises_on_wrong_type(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        with pytest.raises(TypeError, match="OEMolBase"):
            viewer.add_molecule("not a mol")

    def test_add_design_unit_raises_on_wrong_type(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        with pytest.raises(TypeError, match="OEDesignUnit"):
            viewer.add_design_unit("not a du")

    def test_add_style_returns_self(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D()
        result = viewer.add_style(selection={}, style="cartoon")
        assert result is viewer

    def test_add_style_preset_mapping(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        viewer.add_style(selection={"chain": "A"}, style="cartoon")
        assert len(viewer._styles) == 1
        assert viewer._styles[0]["style"] == {"cartoon": {}}

    def test_add_style_preset_with_color(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        viewer.add_style(
            selection={"chain": "A"}, style="cartoon", color="spectrum"
        )
        assert viewer._styles[0]["style"] == {"cartoon": {"color": "spectrum"}}

    def test_add_style_dict_passthrough(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        custom = {"stick": {"radius": 0.15}}
        viewer.add_style(selection={}, style=custom)
        assert viewer._styles[0]["style"] == custom

    def test_add_style_invalid_preset_raises(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        with pytest.raises(ValueError, match="Unknown style"):
            viewer.add_style(selection={}, style="invalid_style_name")

    def test_set_ui_returns_self(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        result = viewer.set_ui(sidebar=True, menubar=True, terminal=False)
        assert result is viewer

    def test_set_ui_stores_config(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        viewer.set_ui(sidebar=False, menubar=True, terminal=False)
        assert viewer._ui == {"sidebar": False, "menubar": True, "terminal": False}

    def test_set_background_returns_self(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        result = viewer.set_background("#FFFFFF")
        assert result is viewer

    def test_zoom_to_returns_self(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        result = viewer.zoom_to(selection={"resn": "LIG"})
        assert result is viewer

    def test_method_chaining(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = (
            C3D()
            .add_molecule(ethanol_3d, name="eth")
            .add_style(selection={}, style="stick")
            .set_ui(terminal=False)
            .set_background("#000000")
            .zoom_to()
        )
        assert len(viewer._molecules) == 1
        assert len(viewer._styles) == 1


# ============================================================================
# Initialization Payload Tests
# ============================================================================

class TestC3DPayload:

    def test_build_init_payload_structure(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = (
            C3D()
            .add_molecule(ethanol_3d, name="eth")
            .add_style(selection={"elem": "C"}, style="stick")
            .set_background("#112233")
            .zoom_to(selection={"elem": "O"})
        )
        payload = viewer._build_init_payload()

        assert "molecules" in payload
        assert len(payload["molecules"]) == 1
        assert payload["molecules"][0]["name"] == "eth"
        assert payload["molecules"][0]["format"] == "sdf"
        assert "$$$$" in payload["molecules"][0]["data"]

        assert "styles" in payload
        assert len(payload["styles"]) == 1
        assert payload["styles"][0]["selection"] == {"elem": "C"}

        assert payload["background"] == "#112233"
        assert payload["zoomTo"] == {"elem": "O"}

    def test_payload_ui_defaults(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        payload = viewer._build_init_payload()
        assert payload["ui"] == {
            "sidebar": True, "menubar": True, "terminal": True
        }

    def test_payload_serializes_to_json(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        payload = viewer._build_init_payload()
        # Must be JSON-serializable
        json_str = json.dumps(payload)
        assert isinstance(json_str, str)


# ============================================================================
# HTML Generation Tests
# ============================================================================

class TestC3DToHtml:

    def test_to_html_contains_3dmol_library(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        html = viewer.to_html()
        # Should contain the 3Dmol.js library inline
        assert "$3Dmol" in html

    def test_to_html_contains_gui_js(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        html = viewer.to_html()
        # Should contain the GUI bundle
        assert "viewer-container" in html

    def test_to_html_contains_gui_css(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        html = viewer.to_html()
        # Should contain the GUI stylesheet
        assert "<style>" in html

    def test_to_html_contains_init_payload(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        html = viewer.to_html()
        assert "__C3D_INIT__" in html

    def test_to_html_raises_with_no_molecules(self):
        from cnotebook.c3d import C3D
        viewer = C3D()
        with pytest.raises(ValueError, match="No molecules"):
            viewer.to_html()

    def test_to_html_is_self_contained(self, ethanol_3d):
        from cnotebook.c3d import C3D
        viewer = C3D().add_molecule(ethanol_3d, name="eth")
        html = viewer.to_html()
        # Should NOT reference external URLs
        assert 'src="http' not in html
        assert "src='http" not in html
        assert 'href="http' not in html
```

**Step 2: Run tests to verify they fail**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py -v`
Expected: FAIL with `ImportError`

**Step 3: Implement C3D class**

Create `cnotebook/c3d/c3d.py`:

```python
"""C3D: 3D molecule viewer for Jupyter and Marimo notebooks."""

import json
import sys
from html import escape
from pathlib import Path
from typing import Any

import anywidget
import traitlets
from openeye import oechem

from cnotebook.c3d.convert import MoleculeData, convert_design_unit, convert_molecule

try:
    from IPython.display import HTML, display
except ModuleNotFoundError:
    pass

# Load static assets from local files
_STATIC_DIR = Path(__file__).parent / "static"
_3DMOL_JS = (_STATIC_DIR / "3Dmol-min.js").read_text()
_GUI_JS = (_STATIC_DIR / "3dmol-gui.js").read_text()
_GUI_CSS = (_STATIC_DIR / "3dmol-gui.css").read_text()

# Valid style presets
_STYLE_PRESETS = {
    "cartoon": "cartoon",
    "stick": "stick",
    "sphere": "sphere",
    "line": "line",
    "cross": "cross",
    "surface": "surface",
}


def _is_marimo() -> bool:
    """Check if running in marimo environment."""
    if "marimo" not in sys.modules:
        return False
    try:
        import marimo as mo
        return mo.running_in_notebook()
    except (ImportError, AttributeError):
        return False


class C3DWidget(anywidget.AnyWidget):
    """Jupyter widget for C3D viewer iframe communication."""

    _esm = """
    function render({ model, el }) {
        // Widget placeholder - the iframe handles all rendering
        el.style.display = 'none';
    }
    export default { render };
    """

    viewer_id = traitlets.Unicode("").tag(sync=True)


class C3D:
    """3D molecule viewer using 3Dmol.js with interactive GUI controls.

    Uses a builder pattern: add molecules, configure styles and UI,
    then call ``display()`` to render.

    :param width: Viewer width in pixels.
    :param height: Viewer height in pixels.

    Example::

        from cnotebook import C3D

        viewer = (
            C3D(width=800, height=600)
            .add_design_unit(du, name="complex")
            .add_style(selection={"chain": "A"}, style="cartoon", color="spectrum")
            .add_style(selection={"resn": "LIG"}, style="stick", color="#FF6600")
            .set_ui(sidebar=True, menubar=True, terminal=False)
            .set_background("#000000")
            .zoom_to(selection={"resn": "LIG"})
            .display()
        )
    """

    def __init__(self, width: int = 800, height: int = 600) -> None:
        self._width = width
        self._height = height
        self._molecules: list[MoleculeData] = []
        self._styles: list[dict[str, Any]] = []
        self._ui: dict[str, bool] = {
            "sidebar": True,
            "menubar": True,
            "terminal": True,
        }
        self._background: str | None = None
        self._zoom_to: dict | None = None

    def add_molecule(self, mol, name: str | None = None) -> "C3D":
        """Add an OEMolBase molecule to the viewer.

        :param mol: OpenEye molecule object.
        :param name: Display name. Defaults to molecule title.
        :returns: Self for method chaining.
        :raises TypeError: If mol is not an OEMolBase subclass.
        """
        mol_data = convert_molecule(mol, name=name)
        self._molecules.append(mol_data)
        return self

    def add_design_unit(self, du, name: str | None = None) -> "C3D":
        """Add an OEDesignUnit to the viewer.

        :param du: OpenEye design unit object.
        :param name: Display name. Defaults to design unit title.
        :returns: Self for method chaining.
        :raises TypeError: If du is not an OEDesignUnit.
        """
        du_data = convert_design_unit(du, name=name)
        self._molecules.append(du_data)
        return self

    def add_style(
        self,
        selection: dict,
        style: str | dict,
        color: str | None = None,
    ) -> "C3D":
        """Add a style layer to the viewer.

        :param selection: 3Dmol.js selection spec (e.g. ``{"chain": "A"}``).
        :param style: Style preset name or raw 3Dmol.js style dict.
        :param color: Optional color to apply (hex string or scheme name).
        :returns: Self for method chaining.
        :raises ValueError: If style is an unrecognized preset name.
        """
        if isinstance(style, str):
            if style not in _STYLE_PRESETS:
                raise ValueError(
                    f"Unknown style preset '{style}'. "
                    f"Valid presets: {', '.join(sorted(_STYLE_PRESETS))}. "
                    "Or pass a dict for custom 3Dmol.js styles."
                )
            style_spec = {_STYLE_PRESETS[style]: {}}
            if color is not None:
                rep_name = _STYLE_PRESETS[style]
                style_spec[rep_name]["color"] = color
        elif isinstance(style, dict):
            style_spec = style
        else:
            raise ValueError(
                "style must be a preset name (str) or a 3Dmol.js style dict"
            )

        self._styles.append({
            "selection": selection,
            "style": style_spec,
        })
        return self

    def set_ui(
        self,
        sidebar: bool = True,
        menubar: bool = True,
        terminal: bool = True,
    ) -> "C3D":
        """Configure which GUI components are visible.

        :param sidebar: Show the object/selection sidebar.
        :param menubar: Show the menu bar.
        :param terminal: Show the command terminal.
        :returns: Self for method chaining.
        """
        self._ui = {
            "sidebar": sidebar,
            "menubar": menubar,
            "terminal": terminal,
        }
        return self

    def set_background(self, color: str) -> "C3D":
        """Set the viewer background color.

        :param color: CSS color string (e.g. ``"#000000"``).
        :returns: Self for method chaining.
        """
        self._background = color
        return self

    def zoom_to(self, selection: dict | None = None) -> "C3D":
        """Set the initial camera to zoom to a selection.

        :param selection: 3Dmol.js selection spec, or None to zoom to all.
        :returns: Self for method chaining.
        """
        self._zoom_to = selection
        return self

    def _build_init_payload(self) -> dict:
        """Build the initialization payload for the JavaScript side.

        :returns: Dict ready for JSON serialization.
        """
        return {
            "molecules": [
                {
                    "name": m.name,
                    "data": m.data,
                    "format": m.format,
                }
                for m in self._molecules
            ],
            "styles": self._styles,
            "ui": self._ui,
            "background": self._background,
            "zoomTo": self._zoom_to,
        }

    def to_html(self) -> str:
        """Generate a self-contained HTML document for the 3D viewer.

        :returns: Complete HTML string with all assets embedded inline.
        :raises ValueError: If no molecules have been added.
        """
        if not self._molecules:
            raise ValueError(
                "No molecules added. Use add_molecule() or "
                "add_design_unit() before calling to_html()."
            )

        payload = self._build_init_payload()
        payload_json = json.dumps(payload)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
{_GUI_CSS}
</style>
<script>
{_3DMOL_JS}
</script>
</head>
<body>
<div id="app">
  <div id="menubar-container" class="menubar"></div>
  <div id="viewer-container" class="viewer-container"></div>
  <div id="sidebar-container" class="sidebar"></div>
  <div id="terminal-container" class="terminal"></div>
</div>
<script>
window.__C3D_INIT__ = {payload_json};
</script>
<script type="module">
{_GUI_JS}
</script>
</body>
</html>"""

        return html

    def display(self):
        """Display the 3D viewer in the notebook.

        Automatically detects Jupyter vs Marimo environment.

        :returns: Displayable HTML object.
        :raises ValueError: If no molecules have been added.
        """
        html_content = self.to_html()

        iframe_html = f'''<iframe
            style="width: 100%; border: none; height: {self._height}px;"
            srcdoc="{escape(html_content)}"
        ></iframe>'''

        if _is_marimo():
            import marimo as mo
            return mo.Html(iframe_html)
        else:
            return HTML(iframe_html)
```

**Step 4: Update `cnotebook/c3d/__init__.py`**

```python
"""C3D: 3D molecule viewer for Jupyter and Marimo notebooks."""

from cnotebook.c3d.c3d import C3D

__all__ = ["C3D"]
```

**Step 5: Run tests**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py -v`
Expected: All tests PASS

**Step 6: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/c3d/c3d.py cnotebook/c3d/__init__.py tests/test_c3d.py
git commit -m "feat(c3d): add C3D builder class with HTML generation"
```

---

### Task 6: Register C3D in Top-Level Package

Export C3D from the top-level `cnotebook` package, following the same pattern as
MolGrid.

**Files:**
- Modify: `cnotebook/__init__.py:185-190` and `cnotebook/__init__.py:302-304`

**Step 1: Add C3D detection to environment info**

In `cnotebook/__init__.py`, after the molgrid detection block (around line 190), add:

```python
    # Detect C3D (requires anywidget)
    c3d_available = False
    try:
        from cnotebook.c3d import C3D
        c3d_available = True
    except ImportError:
        pass
```

**Step 2: Add C3D export**

After the molgrid export block (around line 304), add:

```python
# Export C3D at top level if available
if _env_info.c3d_available:
    from .c3d import C3D
```

**Step 3: Add `c3d_available` attribute to `CNotebookEnvInfo`**

In the `CNotebookEnvInfo` class (around line 70), add `c3d_available = False` to the
class attributes.

**Step 4: Run the import test**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DImport -v`
Expected: Both import tests PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/__init__.py
git commit -m "feat(c3d): register C3D in top-level package exports"
```

---

### Task 7: Run Full Test Suite

Verify nothing is broken across the entire project.

**Step 1: Run all tests**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/ -v`
Expected: All tests PASS (existing + new c3d tests)

**Step 2: Quick smoke test in Python**

```python
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -c "
from cnotebook import C3D
from openeye import oechem, oeomega

# Create a test molecule
mol = oechem.OEMol()
oechem.OESmilesToMol(mol, 'c1ccc(CC(=O)O)cc1')
mol.SetTitle('Phenylacetic acid')
omega = oeomega.OEOmega()
omega.SetMaxConfs(1)
omega.SetStrictStereo(False)
omega(mol)

# Build a viewer
viewer = (
    C3D()
    .add_molecule(mol, name='ligand')
    .add_style(selection={}, style='stick')
    .set_background('#000000')
    .zoom_to()
)

html = viewer.to_html()
print(f'HTML length: {len(html):,} characters')
print('Contains 3Dmol.js:', '\$3Dmol' in html)
print('Contains init payload:', '__C3D_INIT__' in html)
print('Contains GUI CSS:', '<style>' in html)
print('Success!')
"
```

Expected: All assertions print True, HTML is a reasonable size (~1.3MB+).

**Step 3: Fix any failures, then commit if needed**

If all tests pass and smoke test succeeds, no commit needed for this task.
