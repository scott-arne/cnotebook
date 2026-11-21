# C3D: 3D Molecule Viewer for cnotebook

## Overview

Add a `c3d` submodule to cnotebook that provides 3D molecule viewing using 3Dmol.js
and the 3dmol-js-gui project. The `C3D` class uses a builder pattern: configure molecules,
styles, and UI in Python, then call `display()` to render an interactive 3D viewer in
Jupyter or Marimo notebooks. All assets are bundled locally for offline use.

## Architecture

### Submodule Structure

```
cnotebook/c3d/
├── __init__.py          # Exports C3D class
├── c3d.py               # C3D class (builder + renderer)
├── convert.py           # OEMolBase/OEDesignUnit → PDB/SDF conversion
└── static/
    ├── 3Dmol-min.js     # Local copy of 3Dmol.js library
    ├── 3dmol-gui.js     # Built bundle from 3dmol-js-gui
    └── 3dmol-gui.css    # Built styles from 3dmol-js-gui
```

### Interaction Model

Python sets the initial state (molecules, styles, selections, UI config). Once
`display()` is called, the full 3dmol-js-gui takes over for interactive exploration.
No bidirectional state communication — this is a "set up the scene, then hand it off"
model.

## C3D Class API

### Constructor

```python
C3D(width: int = 800, height: int = 600)
```

### Adding Molecules

```python
viewer = C3D()

# OEMolBase → SDF internally
viewer.add_molecule(mol: OEMolBase, name: str = "molecule")

# OEDesignUnit → PDB internally
viewer.add_design_unit(du: OEDesignUnit, name: str = "complex")
```

Both methods return `self` for chaining.

### Styling (Method Chaining Builder)

```python
viewer.add_style(
    selection: dict,       # 3Dmol.js selection spec, e.g. {"chain": "A"}
    style: str | dict,     # Named preset or raw 3Dmol.js style dict
    color: str | None = None  # Optional color scheme or hex color
) -> C3D
```

**Named presets** map to 3Dmol.js style specs:
- `"cartoon"` → `{cartoon: {}}`
- `"stick"` → `{stick: {}}`
- `"sphere"` → `{sphere: {}}`
- `"line"` → `{line: {}}`
- `"cross"` → `{cross: {}}`
- `"surface"` → `{surface: {}}`

Raw dict passthrough for full control: `style={"stick": {"radius": 0.15}}`

### UI Configuration

```python
viewer.set_ui(
    sidebar: bool = True,
    menubar: bool = True,
    terminal: bool = True
) -> C3D
```

### View Configuration

```python
viewer.set_background(color: str) -> C3D
viewer.zoom_to(selection: dict | None = None) -> C3D
```

### Rendering

```python
viewer.display()           # Render in notebook (Jupyter/Marimo)
html = viewer.to_html()    # Get self-contained HTML string
```

### Full Example

```python
from cnotebook import C3D

viewer = (
    C3D(width=800, height=600)
    .add_design_unit(du, name="complex")
    .add_molecule(ligand, name="ligand")
    .add_style(selection={"chain": "A"}, style="cartoon", color="spectrum")
    .add_style(selection={"resn": "LIG"}, style="stick", color="#FF6600")
    .set_ui(sidebar=True, menubar=True, terminal=False)
    .set_background("#000000")
    .zoom_to(selection={"resn": "LIG"})
    .display()
)
```

## Molecule Conversion (convert.py)

### MoleculeData Dataclass

```python
@dataclass
class MoleculeData:
    name: str              # User-assigned name
    data: str              # PDB or SDF string content
    format: str            # "pdb" or "sdf"
    source_type: str       # "molecule" or "design_unit"
```

### Conversion Logic

- **OEMolBase → SDF**: Write to in-memory `oemolostream` in SDF format. If the molecule
  lacks 3D coordinates, attempt conformer generation via `oeomega` with a logged warning.
  Raise `ValueError` if conformer generation fails.

- **OEDesignUnit → PDB**: Extract the full complex using `OEDesignUnit` component access
  methods and write to PDB format via in-memory `oemolostream`.

## HTML Generation & Asset Embedding

### Initialization Payload

The Python side serializes scene configuration into a JSON object embedded in the HTML:

```javascript
window.__C3D_INIT__ = {
  molecules: [
    { name: "complex", data: "ATOM ...", format: "pdb" },
    { name: "ligand", data: "...", format: "sdf" }
  ],
  styles: [
    { selection: {chain: "A"}, style: {cartoon: {color: "spectrum"}} },
    { selection: {resn: "LIG"}, style: {stick: {}} }
  ],
  ui: { sidebar: true, menubar: true, terminal: false },
  background: "#000000",
  zoomTo: { resn: "LIG" }
};
```

### 3dmol-js-gui Modification

The GUI's `main.js` checks for `window.__C3D_INIT__` on startup. If present, it:

1. Loads molecules into the viewer
2. Applies styles
3. Configures UI component visibility
4. Sets background and camera

If absent, it behaves normally (empty viewer with full GUI). This is a minimal,
backwards-compatible change.

### Asset Embedding

All assets are read from `static/` and embedded inline in the generated HTML:

- **3Dmol-min.js** (~1.2MB minified): The 3Dmol.js library
- **3dmol-gui.js**: Built bundle from 3dmol-js-gui project
- **3dmol-gui.css**: Built styles from 3dmol-js-gui project

This keeps everything self-contained and offline-capable, matching how MolGrid embeds
List.js and its own CSS/JS.

### anywidget Integration

Like MolGrid, the HTML is rendered in an iframe via a `C3DWidget(anywidget.AnyWidget)`
class. The widget handles environment detection (Jupyter vs Marimo) and iframe sizing.

## Error Handling

- `add_molecule()`: Raises `TypeError` if argument is not an `OEMolBase` subclass
- `add_design_unit()`: Raises `TypeError` if argument is not an `OEDesignUnit`
- `add_style()`: Raises `ValueError` if style name is not a known preset or a dict
- Missing 3D coordinates: Logs warning, attempts conformer generation, raises `ValueError` on failure
- `display()` with no molecules: Raises `ValueError`

## Testing

- **convert.py**: Test OEMolBase→SDF and OEDesignUnit→PDB conversion, coordinate
  preservation, error cases (no 3D coords, None input, wrong types)
- **c3d.py**: Test builder API (chaining returns self), style preset mapping, JSON
  payload generation, `to_html()` produces valid HTML with expected embedded content
- **No browser-level testing**: 3dmol-js-gui handles its own JS testing; Python side
  verifies correct HTML/JSON output

## Scope Boundaries

- **In scope**: C3D class, convert module, asset bundling, anywidget widget, tests
- **Out of scope for now**: DataFrame integration (df.chem.view_3d()), bidirectional
  state communication, MolGrid↔C3D linking
