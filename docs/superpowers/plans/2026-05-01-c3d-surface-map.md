# C3D Surface, Map, and Isosurface Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add chainable C3D support for molecular/SASA surfaces, offline density/scalar maps, map-backed isosurfaces, and ordered deletion.

**Architecture:** Keep C3D as the Python builder and keep all scene-changing calls in the existing ordered `operations` stream. Python converts local map files and `oegrid.OEScalarGrid` objects into JSON-safe operation payloads; the vendored GUI decodes those payloads and dispatches them to its existing `surfaceService` and `mapService` during initialization.

**Tech Stack:** Python, OpenEye `oechem`/`oegrid`, base64 JSON payloads, Vitest, 3Dmol.js GUI services, Sphinx docs.

---

## File Structure

- Modify `cnotebook/c3d/convert.py`: add `MapData`, map-format validation, local file conversion, and `OEScalarGrid` conversion to embedded CCP4.
- Modify `cnotebook/c3d/c3d.py`: add chainable `add_surface`, `remove_surface`, `add_map`, `remove_map`, `add_isosurface`, and `remove_isosurface` methods that append ordered operations.
- Modify `tests/test_c3d.py`: add Python payload, validation, and conversion tests.
- Create `vendor/3dmol-js-gui/src/init-operations.js`: decode C3D map payloads and apply new scene operations through GUI services.
- Modify `vendor/3dmol-js-gui/src/main.js`: delegate new operation types to `init-operations.js` while preserving existing style/preset/color ordering.
- Modify `vendor/3dmol-js-gui/tests/static-offline-smoke.test.js`: add boot-time tests for surface, map, isosurface, and deletion ordering.
- Modify `cnotebook/c3d/static/3dmol-gui.js` and `cnotebook/c3d/static/3dmol-gui.css`: copied build artifacts after the GUI source change.
- Modify `docs/c3d.rst`: document `add_surface`, `add_map`, `add_isosurface`, and deletion methods.

## Task 1: Python Map Conversion Layer

**Files:**
- Modify: `cnotebook/c3d/convert.py`
- Test: `tests/test_c3d.py`

- [ ] **Step 1: Write failing tests for path map conversion**

Append these tests to `tests/test_c3d.py` near the existing C3D builder/payload tests:

```python
class TestC3DMapConversion:
    """Verify map conversion helpers used by C3D."""

    def test_convert_map_path_binary_ccp4(self, tmp_path):
        """Binary map paths should be base64 encoded."""
        from cnotebook.c3d.convert import convert_map

        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x01\x02\x03\x04")

        data = convert_map(path, name="2Fo-Fc")

        assert data.name == "2Fo-Fc"
        assert data.format == "ccp4"
        assert data.encoding == "base64"
        assert data.data == "AQIDBA=="

    def test_convert_map_path_text_cube(self, tmp_path):
        """Cube files should be embedded as text."""
        from cnotebook.c3d.convert import convert_map

        path = tmp_path / "density.cube"
        path.write_text("cube text\n", encoding="utf-8")

        data = convert_map(path)

        assert data.name == "density"
        assert data.format == "cube"
        assert data.encoding == "text"
        assert data.data == "cube text\n"

    def test_convert_map_missing_path_raises_file_not_found(self, tmp_path):
        """Missing map paths should fail before HTML generation."""
        from cnotebook.c3d.convert import convert_map

        with pytest.raises(FileNotFoundError):
            convert_map(tmp_path / "missing.ccp4")

    def test_convert_map_unsupported_extension_raises_value_error(self, tmp_path):
        """Unsupported map extensions should raise ValueError."""
        from cnotebook.c3d.convert import convert_map

        path = tmp_path / "density.dx"
        path.write_text("not supported", encoding="utf-8")

        with pytest.raises(ValueError, match="Unsupported map format"):
            convert_map(path)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DMapConversion -q
```

Expected: FAIL because `convert_map` and `MapData` do not exist.

- [ ] **Step 3: Add the conversion implementation**

Add these imports to `cnotebook/c3d/convert.py`:

```python
import base64
import tempfile
from pathlib import Path
from typing import Any
```

Add this dataclass after `MoleculeData`:

```python
@dataclass
class MapData:
    """Container for map data ready for 3Dmol.js consumption.

    :param name: Display name for the map.
    :param data: Text data or base64-encoded binary data.
    :param format: Map format identifier.
    :param encoding: ``"text"`` or ``"base64"``.
    """

    name: str
    data: str
    format: str
    encoding: str
```

Add these helpers before the internal molecule helpers:

```python
_BINARY_MAP_FORMATS = {"ccp4", "map", "mrc"}
_TEXT_MAP_FORMATS = {"cube"}
_SUPPORTED_MAP_FORMATS = _BINARY_MAP_FORMATS | _TEXT_MAP_FORMATS


def convert_map(
    map_input: str | Path | Any,
    name: str | None = None,
    format: str | None = None,
) -> MapData:
    """Convert a local map path or OpenEye scalar grid for C3D.

    :param map_input: Local path or ``oegrid.OEScalarGrid``.
    :param name: Optional display name.
    :param format: Optional map format override for path inputs.
    :returns: :class:`MapData` with JSON-safe data.
    :raises FileNotFoundError: If a map path does not exist.
    :raises TypeError: If *map_input* is not supported.
    :raises ValueError: If the format is unsupported or conversion fails.
    """
    if isinstance(map_input, (str, Path)):
        return _convert_map_path(Path(map_input), name=name, format=format)

    from openeye import oegrid

    if isinstance(map_input, oegrid.OEScalarGrid):
        return _convert_scalar_grid(map_input, name=name)

    raise TypeError(
        "Expected a local map path or oegrid.OEScalarGrid, "
        f"got {type(map_input).__name__}"
    )


def _normalize_map_format(raw_format: str | None, path: Path | None = None) -> str:
    value = (raw_format or (path.suffix[1:] if path is not None else "")).lower()
    if value not in _SUPPORTED_MAP_FORMATS:
        raise ValueError(
            f"Unsupported map format '{raw_format or value}'. "
            f"Choose from: {', '.join(sorted(_SUPPORTED_MAP_FORMATS))}"
        )
    return value


def _convert_map_path(
    path: Path,
    name: str | None = None,
    format: str | None = None,
) -> MapData:
    if not path.exists():
        raise FileNotFoundError(path)
    if not path.is_file():
        raise ValueError(f"Map path is not a file: {path}")

    fmt = _normalize_map_format(format, path)
    resolved_name = name or path.stem or "map"

    if fmt in _BINARY_MAP_FORMATS:
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return MapData(
            name=resolved_name,
            data=data,
            format=fmt,
            encoding="base64",
        )

    return MapData(
        name=resolved_name,
        data=path.read_text(encoding="utf-8"),
        format=fmt,
        encoding="text",
    )


def _convert_scalar_grid(grid: Any, name: str | None = None) -> MapData:
    from openeye import oechem, oegrid

    resolved_name = name
    if resolved_name is None and grid.IsTitleSet():
        resolved_name = grid.GetTitle()
    if not resolved_name:
        resolved_name = "map"

    with tempfile.NamedTemporaryFile(suffix=".ccp4") as tmp:
        ofs = oechem.oeofstream()
        if not ofs.open(tmp.name):
            raise ValueError("Failed to open temporary CCP4 grid file")
        try:
            ok = oegrid.OEWriteGrid(ofs, grid, oegrid.OEGridFileType_CCP4)
        finally:
            ofs.close()
        if not ok:
            raise ValueError("Failed to write OEScalarGrid as CCP4")
        data = base64.b64encode(Path(tmp.name).read_bytes()).decode("ascii")

    return MapData(
        name=resolved_name,
        data=data,
        format="ccp4",
        encoding="base64",
    )
```

- [ ] **Step 4: Run conversion tests**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DMapConversion -q
```

Expected: PASS for the path tests.

- [ ] **Step 5: Add and verify an OEScalarGrid conversion test**

Add this test to `TestC3DMapConversion`:

```python
    def test_convert_map_oescalar_grid_uses_title(self):
        """OEScalarGrid inputs should be written as embedded CCP4 data."""
        from cnotebook.c3d.convert import convert_map
        from openeye import oegrid

        grid = oegrid.OEScalarGrid()
        assert grid.SetDim(2, 2, 2)
        assert grid.SetMid(0.0, 0.0, 0.0)
        assert grid.SetSpacing(1.0)
        assert grid.SetTitle("grid-title")
        for ix in range(2):
            for iy in range(2):
                for iz in range(2):
                    grid.SetValue(ix, iy, iz, float(ix + iy + iz))

        data = convert_map(grid)

        assert data.name == "grid-title"
        assert data.format == "ccp4"
        assert data.encoding == "base64"
        assert len(data.data) > 0
```

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DMapConversion -q
```

Expected: PASS.

- [ ] **Step 6: Commit Task 1**

```bash
git add cnotebook/c3d/convert.py tests/test_c3d.py
git commit -m "feat: add C3D map conversion"
```

## Task 2: C3D Ordered Scene Operation Methods

**Files:**
- Modify: `cnotebook/c3d/c3d.py`
- Test: `tests/test_c3d.py`

- [ ] **Step 1: Write failing builder and payload tests**

Add these tests in `TestC3DBuilder`:

```python
    def test_add_surface_appends_ordered_operation(self):
        """add_surface should append a scene operation."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.add_surface(
            "complex",
            name="complex_surface",
            type="sasa",
            color="#111111",
            opacity=0.4,
            mode="wireframe",
        )

        assert result is viewer
        assert viewer._operations == [
            {
                "op": "add_surface",
                "selection": "complex",
                "name": "complex_surface",
                "type": "sasa",
                "color": "#111111",
                "opacity": 0.4,
                "mode": "wireframe",
            }
        ]

    def test_remove_surface_appends_ordered_operation(self):
        """remove_surface should append a delete operation."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.remove_surface("complex_surface")

        assert result is viewer
        assert viewer._operations == [
            {"op": "remove_surface", "name": "complex_surface"}
        ]

    def test_add_map_path_appends_ordered_operation(self, tmp_path):
        """add_map should convert path inputs into operation payloads."""
        from cnotebook.c3d import C3D

        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x01\x02\x03")

        viewer = C3D()
        result = viewer.add_map(path, name="density", color="#ABCDEF", opacity=0.5, show_box=True)

        assert result is viewer
        assert viewer._operations == [
            {
                "op": "add_map",
                "name": "density",
                "format": "ccp4",
                "encoding": "base64",
                "data": "AQID",
                "color": "#ABCDEF",
                "opacity": 0.5,
                "showBoundingBox": True,
            }
        ]

    def test_remove_map_appends_ordered_operation(self):
        """remove_map should append a delete operation."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.remove_map("density")

        assert result is viewer
        assert viewer._operations == [{"op": "remove_map", "name": "density"}]

    def test_add_isosurface_appends_ordered_operation(self, tmp_path):
        """add_isosurface should target a previously added map."""
        from cnotebook.c3d import C3D

        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x01\x02\x03")

        viewer = C3D()
        viewer.add_map(path, name="density")
        result = viewer.add_isosurface(
            "density",
            name="mesh",
            level=None,
            selection="ligand",
            buffer=2.0,
            carve=1.0,
            representation="surface",
            color="#123456",
            opacity=0.25,
        )

        assert result is viewer
        assert viewer._operations[-1] == {
            "op": "add_isosurface",
            "mapName": "density",
            "name": "mesh",
            "level": None,
            "selection": "ligand",
            "buffer": 2.0,
            "carve": 1.0,
            "representation": "surface",
            "color": "#123456",
            "opacity": 0.25,
        }

    def test_remove_isosurface_appends_ordered_operation(self):
        """remove_isosurface should append a delete operation."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.remove_isosurface("mesh")

        assert result is viewer
        assert viewer._operations == [{"op": "remove_isosurface", "name": "mesh"}]
```

Add these validation tests:

```python
    def test_add_surface_rejects_unknown_type(self):
        """add_surface should validate surface type."""
        from cnotebook.c3d import C3D

        with pytest.raises(ValueError, match="Unknown surface type"):
            C3D().add_surface("complex", type="mesh")

    def test_add_surface_rejects_unknown_mode(self):
        """add_surface should validate surface mode."""
        from cnotebook.c3d import C3D

        with pytest.raises(ValueError, match="Unknown surface mode"):
            C3D().add_surface("complex", mode="solid")

    def test_add_isosurface_rejects_unknown_map(self):
        """add_isosurface should validate active map names."""
        from cnotebook.c3d import C3D

        with pytest.raises(ValueError, match='Map "missing" has not been added'):
            C3D().add_isosurface("missing", name="mesh")

    def test_add_isosurface_rejects_unknown_representation(self, tmp_path):
        """add_isosurface should validate representation names."""
        from cnotebook.c3d import C3D

        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x01\x02\x03")

        viewer = C3D().add_map(path, name="density")
        with pytest.raises(ValueError, match="Unknown isosurface representation"):
            viewer.add_isosurface("density", name="mesh", representation="volume")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DBuilder -q
```

Expected: FAIL because the new C3D methods do not exist.

- [ ] **Step 3: Add C3D scene operation methods**

Update imports in `cnotebook/c3d/c3d.py`:

```python
from cnotebook.c3d.convert import MapData, MoleculeData, convert_design_unit, convert_map, convert_molecule
```

Add constants near `_VIEW_PRESETS`:

```python
_SURFACE_TYPES = {"molecular", "sasa"}
_SURFACE_MODES = {"surface", "wireframe"}
_ISOSURFACE_REPRESENTATIONS = {"mesh", "surface"}
```

Initialize active map tracking in `C3D.__init__`:

```python
self._active_maps: set[str] = set()
```

Add these builder methods after `remove_style` or before color methods:

```python
def add_surface(
    self,
    selection: Union[str, Dict[str, Any], None],
    name: str | None = None,
    type: str = "molecular",
    color: str = "#FFFFFF",
    opacity: float = 0.75,
    mode: str = "surface",
) -> C3D:
    """Add a molecular or SASA surface.

    :param selection: Object name, selection expression, raw 3Dmol.js
        selection dict, or ``None`` for all atoms.
    :param name: Surface name. When omitted, the GUI will assign one.
    :param type: ``"molecular"`` or ``"sasa"``.
    :param color: CSS color string.
    :param opacity: Surface opacity.
    :param mode: ``"surface"`` or ``"wireframe"``.
    :returns: Self, for method chaining.
    :raises ValueError: If *type* or *mode* is unsupported.
    """
    surface_type = type.lower()
    if surface_type not in _SURFACE_TYPES:
        raise ValueError(
            f"Unknown surface type '{type}'. "
            f"Choose from: {', '.join(sorted(_SURFACE_TYPES))}"
        )
    surface_mode = mode.lower()
    if surface_mode not in _SURFACE_MODES:
        raise ValueError(
            f"Unknown surface mode '{mode}'. "
            f"Choose from: {', '.join(sorted(_SURFACE_MODES))}"
        )
    op: Dict[str, Any] = {
        "op": "add_surface",
        "selection": selection,
        "name": name,
        "type": surface_type,
        "color": color,
        "opacity": opacity,
        "mode": surface_mode,
    }
    self._operations.append(op)
    return self

def remove_surface(self, name: str) -> C3D:
    """Remove a named surface.

    :param name: Surface name.
    :returns: Self, for method chaining.
    """
    self._operations.append({"op": "remove_surface", "name": name})
    return self

def add_map(
    self,
    path_or_grid: Union[str, Path, Any],
    name: str | None = None,
    format: str | None = None,
    color: str = "#38BDF8",
    opacity: float = 1.0,
    show_box: bool = False,
) -> C3D:
    """Add a local density/scalar map.

    :param path_or_grid: Local map path or ``oegrid.OEScalarGrid``.
    :param name: Map display name.
    :param format: Optional format override for path inputs.
    :param color: Bounding-box color.
    :param opacity: Bounding-box opacity.
    :param show_box: Whether to show the map bounding box initially.
    :returns: Self, for method chaining.
    """
    map_data = convert_map(path_or_grid, name=name, format=format)
    if map_data.name in self._active_maps:
        raise ValueError(f'Map "{map_data.name}" has already been added')
    self._active_maps.add(map_data.name)
    self._operations.append(
        {
            "op": "add_map",
            "name": map_data.name,
            "format": map_data.format,
            "encoding": map_data.encoding,
            "data": map_data.data,
            "color": color,
            "opacity": opacity,
            "showBoundingBox": show_box,
        }
    )
    return self

def remove_map(self, name: str) -> C3D:
    """Remove a named map and any child isosurfaces.

    :param name: Map name.
    :returns: Self, for method chaining.
    """
    self._active_maps.discard(name)
    self._operations.append({"op": "remove_map", "name": name})
    return self

def add_isosurface(
    self,
    map_name: str,
    name: str | None = None,
    level: float | None = None,
    selection: Union[str, Dict[str, Any], None] = None,
    buffer: float | None = None,
    carve: float | None = None,
    representation: str = "mesh",
    color: str = "#0000FF",
    opacity: float = 0.75,
) -> C3D:
    """Add an isosurface from a previously added map.

    :param map_name: Name of a map added earlier in the chain.
    :param name: Isosurface name.
    :param level: Raw contour level. ``None`` lets the GUI choose one.
    :param selection: Optional atom selection for localized isosurfaces.
    :param buffer: Optional distance from the selection.
    :param carve: Optional carve distance metadata.
    :param representation: ``"mesh"`` or ``"surface"``.
    :param color: CSS color string.
    :param opacity: Isosurface opacity.
    :returns: Self, for method chaining.
    :raises ValueError: If *map_name* is not active or representation is invalid.
    """
    if map_name not in self._active_maps:
        raise ValueError(f'Map "{map_name}" has not been added')
    iso_representation = representation.lower()
    if iso_representation not in _ISOSURFACE_REPRESENTATIONS:
        raise ValueError(
            f"Unknown isosurface representation '{representation}'. "
            f"Choose from: {', '.join(sorted(_ISOSURFACE_REPRESENTATIONS))}"
        )
    self._operations.append(
        {
            "op": "add_isosurface",
            "mapName": map_name,
            "name": name,
            "level": level,
            "selection": selection,
            "buffer": buffer,
            "carve": carve,
            "representation": iso_representation,
            "color": color,
            "opacity": opacity,
        }
    )
    return self

def remove_isosurface(self, name: str) -> C3D:
    """Remove a named isosurface.

    :param name: Isosurface name.
    :returns: Self, for method chaining.
    """
    self._operations.append({"op": "remove_isosurface", "name": name})
    return self
```

- [ ] **Step 4: Run builder tests**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DBuilder -q
```

Expected: PASS.

- [ ] **Step 5: Add payload serialization coverage**

Add this test in `TestC3DPayload`:

```python
    def test_scene_operations_are_json_serializable(self, ethanol_3d, tmp_path):
        """Surface, map, and isosurface operations should serialize cleanly."""
        from cnotebook.c3d import C3D

        path = tmp_path / "density.ccp4"
        path.write_bytes(b"\x01\x02\x03")

        viewer = (
            C3D()
            .add_molecule(ethanol_3d, name="ligand")
            .add_surface("ligand", name="ligand_surface")
            .add_map(path, name="density")
            .add_isosurface("density", name="mesh", level=None)
            .remove_surface("ligand_surface")
        )

        payload = viewer._build_init_payload()
        serialized = json.dumps(payload)
        deserialized = json.loads(serialized)

        assert deserialized["operations"][-4:] == [
            {
                "op": "add_surface",
                "selection": "ligand",
                "name": "ligand_surface",
                "type": "molecular",
                "color": "#FFFFFF",
                "opacity": 0.75,
                "mode": "surface",
            },
            {
                "op": "add_map",
                "name": "density",
                "format": "ccp4",
                "encoding": "base64",
                "data": "AQID",
                "color": "#38BDF8",
                "opacity": 1.0,
                "showBoundingBox": False,
            },
            {
                "op": "add_isosurface",
                "mapName": "density",
                "name": "mesh",
                "level": None,
                "selection": None,
                "buffer": None,
                "carve": None,
                "representation": "mesh",
                "color": "#0000FF",
                "opacity": 0.75,
            },
            {"op": "remove_surface", "name": "ligand_surface"},
        ]
```

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py::TestC3DPayload::test_scene_operations_are_json_serializable -q
```

Expected: PASS.

- [ ] **Step 6: Commit Task 2**

```bash
git add cnotebook/c3d/c3d.py tests/test_c3d.py
git commit -m "feat: add C3D scene operations"
```

## Task 3: GUI Init Operation Dispatcher

**Files:**
- Create: `vendor/3dmol-js-gui/src/init-operations.js`
- Modify: `vendor/3dmol-js-gui/src/main.js`
- Test: `vendor/3dmol-js-gui/tests/static-offline-smoke.test.js`

- [ ] **Step 1: Write failing GUI smoke tests**

Add these helpers to `vendor/3dmol-js-gui/tests/static-offline-smoke.test.js` after `makeBounds()`:

```js
function installMockVolumeData(volumeData = createVolumeData()) {
  globalThis.$3Dmol.VolumeData = vi.fn(() => volumeData);
  return volumeData;
}

function createVolumeData() {
  return {
    size: { x: 2, y: 2, z: 2 },
    matrix: {
      elements: [
        1, 0, 0, 0,
        0, 1, 0, 0,
        0, 0, 1, 0,
        0, 0, 0, 1,
      ],
    },
    data: new Float32Array([0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]),
  };
}
```

Add these tests to the same `describe` block:

```js
  it('applies initialization surface add and remove operations in order', async () => {
    const html = readFileSync(fixturePath, 'utf8');
    const mockViewer = createMockViewer();

    installFixtureDom(html);
    window.__C3D_INIT__.molecules = [
      {
        name: 'complex',
        format: 'pdb',
        data: 'HETATM    1  C   LIG A   1       0.000   0.000   0.000  1.00  0.00           C',
      },
    ];
    window.__C3D_INIT__.operations = [
      {
        op: 'add_surface',
        selection: 'complex',
        name: 'complex_surface',
        type: 'molecular',
        color: '#FFFFFF',
        opacity: 0.75,
        mode: 'surface',
      },
      { op: 'remove_surface', name: 'complex_surface' },
    ];
    installMock3Dmol(mockViewer);

    const { getState } = await import('../src/state.js');
    await import('../src/main.js');

    expect(mockViewer.addSurface).toHaveBeenCalled();
    expect(mockViewer.removeSurface).toHaveBeenCalled();
    expect(getState().surfaces.has('complex_surface')).toBe(false);
  });

  it('applies initialization map, isosurface, and map removal operations in order', async () => {
    const html = readFileSync(fixturePath, 'utf8');
    const mockViewer = createMockViewer();
    const isoHandle = { id: 'iso' };
    mockViewer.addIsosurface.mockReturnValue(isoHandle);

    installFixtureDom(html);
    window.__C3D_INIT__.operations = [
      {
        op: 'add_map',
        name: 'density',
        format: 'ccp4',
        encoding: 'base64',
        data: 'AQIDBA==',
        color: '#38BDF8',
        opacity: 1,
        showBoundingBox: true,
      },
      {
        op: 'add_isosurface',
        name: 'mesh',
        mapName: 'density',
        level: null,
        representation: 'mesh',
        color: '#0000FF',
        opacity: 0.75,
      },
      { op: 'remove_map', name: 'density' },
    ];
    installMock3Dmol(mockViewer);
    installMockVolumeData();

    const { getState } = await import('../src/state.js');
    await import('../src/main.js');

    expect(globalThis.$3Dmol.VolumeData).toHaveBeenCalledWith(expect.any(ArrayBuffer), 'ccp4');
    expect(mockViewer.addIsosurface).toHaveBeenCalledWith(
      expect.any(Object),
      expect.objectContaining({ color: '#0000FF', wireframe: true }),
    );
    expect(mockViewer.removeShape).toHaveBeenCalled();
    expect(getState().maps.has('density')).toBe(false);
    expect(getState().isosurfaces.has('mesh')).toBe(false);
  });
```

- [ ] **Step 2: Run GUI tests to verify they fail**

Run:

```bash
cd vendor/3dmol-js-gui && npm test -- tests/static-offline-smoke.test.js
```

Expected: FAIL because init operations do not handle `add_surface`, `add_map`, `add_isosurface`, or `remove_map`.

- [ ] **Step 3: Create the init operation module**

Create `vendor/3dmol-js-gui/src/init-operations.js`:

```js
import { getState } from './state.js';
import { getSelSpec, resolveSelection } from './commands/resolve-selection.js';

function decodeBase64ToArrayBuffer(value) {
  const binary = globalThis.atob(value);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

export function decodeInitMapData(op) {
  if (op.encoding === 'base64') {
    return decodeBase64ToArrayBuffer(op.data || '');
  }
  return op.data || '';
}

export function resolveInitSceneSelection(selection) {
  if (typeof selection === 'string') {
    return getSelSpec(resolveSelection(selection));
  }
  return selection || {};
}

function requireService(service, label) {
  if (!service) {
    throw new Error(`${label} service is unavailable`);
  }
  return service;
}

function getSurfaceName(op, selection) {
  if (op.name) return op.name;
  if (typeof op.selection === 'string' && getState().objects.has(op.selection)) {
    return `${op.selection}_surface`;
  }
  return 'surface';
}

export async function applyInitSceneOperation(op, ctx) {
  switch (op.op) {
    case 'add_surface': {
      const surfaceService = requireService(ctx.surfaceService, 'Surface');
      const selection = resolveInitSceneSelection(op.selection);
      const parentName = surfaceService.findSingleSurfaceParent(selection) || null;
      await surfaceService.createSurface({
        name: getSurfaceName(op, selection),
        selection,
        type: op.type || 'molecular',
        parentName,
        color: op.color || '#FFFFFF',
        opacity: op.opacity ?? 0.75,
        mode: op.mode || 'surface',
      });
      return true;
    }
    case 'remove_surface': {
      requireService(ctx.surfaceService, 'Surface').removeSurface(op.name);
      return true;
    }
    case 'add_map': {
      requireService(ctx.mapService, 'Map').createMap({
        name: op.name,
        data: decodeInitMapData(op),
        format: op.format,
        color: op.color || '#38BDF8',
        opacity: op.opacity ?? 1,
        showBoundingBox: op.showBoundingBox === true,
      });
      return true;
    }
    case 'remove_map': {
      requireService(ctx.mapService, 'Map').removeMap(op.name);
      return true;
    }
    case 'add_isosurface': {
      const selection = op.selection == null
        ? null
        : resolveInitSceneSelection(op.selection);
      requireService(ctx.mapService, 'Map').createIsosurface({
        name: op.name,
        mapName: op.mapName,
        level: op.level,
        selection,
        buffer: op.buffer,
        carve: op.carve,
        representation: op.representation || 'mesh',
        color: op.color || '#0000FF',
        opacity: op.opacity ?? 0.75,
      });
      return true;
    }
    case 'remove_isosurface': {
      requireService(ctx.mapService, 'Map').removeIsosurface(op.name);
      return true;
    }
    default:
      return false;
  }
}
```

- [ ] **Step 4: Wire the dispatcher into `main.js`**

Add the import near other imports in `vendor/3dmol-js-gui/src/main.js`:

```js
import { applyInitSceneOperation } from './init-operations.js';
```

Inside the existing `for (const op of ops)` loop, after the existing `color` branch, add this final branch:

```js
      } else {
        try {
          await applyInitSceneOperation(op, { surfaceService, mapService });
        } catch (e) {
          terminal.print(`Initialization operation "${op.op}" failed: ${e.message}`, 'error');
        }
      }
```

Keep the existing `scheduleRender();` after the operations loop.

- [ ] **Step 5: Run GUI smoke tests**

Run:

```bash
cd vendor/3dmol-js-gui && npm test -- tests/static-offline-smoke.test.js
```

Expected: PASS.

- [ ] **Step 6: Add direct unit tests for base64 decoding**

Create `vendor/3dmol-js-gui/tests/init-operations.test.js`:

```js
import { describe, expect, it } from 'vitest';
import { decodeInitMapData } from '../src/init-operations.js';

describe('init operation helpers', () => {
  it('decodes base64 map payloads into ArrayBuffer values', () => {
    const decoded = decodeInitMapData({
      encoding: 'base64',
      data: 'AQIDBA==',
    });

    expect(decoded).toBeInstanceOf(ArrayBuffer);
    expect([...new Uint8Array(decoded)]).toEqual([1, 2, 3, 4]);
  });

  it('passes text map payloads through unchanged', () => {
    expect(decodeInitMapData({
      encoding: 'text',
      data: 'cube text',
    })).toBe('cube text');
  });
});
```

Run:

```bash
cd vendor/3dmol-js-gui && npm test -- tests/init-operations.test.js
```

Expected: PASS.

- [ ] **Step 7: Commit Task 3**

```bash
git -C vendor/3dmol-js-gui add src/main.js src/init-operations.js tests/static-offline-smoke.test.js tests/init-operations.test.js
git -C vendor/3dmol-js-gui commit -m "feat: initialize C3D surface and map operations"
```

## Task 4: Documentation

**Files:**
- Modify: `docs/c3d.rst`

- [ ] **Step 1: Add C3D surface and map docs**

Insert this section after the "Custom Styles" section in `docs/c3d.rst`:

```rst
Surfaces, Maps, and Isosurfaces
-------------------------------

Molecular and solvent-accessible surfaces can be added to molecules, design
units, or selections. The surface operations are applied in chain order, like
style operations.

.. code-block:: python

    viewer = (
        C3D()
        .add_design_unit(du, name="complex")
        .set_preset("sites")
        .add_surface("complex", name="complex_surface", type="molecular")
    )
    viewer.display()

Density maps can be embedded from local CCP4/MRC/MAP/CUBE files. The generated
HTML remains self-contained.

.. code-block:: python

    viewer = (
        C3D()
        .add_design_unit(du, name="complex")
        .add_map("density.ccp4", name="2Fo-Fc", show_box=True)
        .add_isosurface("2Fo-Fc", name="density_mesh", level=None)
    )
    viewer.display()

``level=None`` lets the GUI choose a suggested contour level from the map data.
OpenEye ``OEScalarGrid`` objects can also be passed directly to ``add_map``.

.. code-block:: python

    viewer = (
        C3D()
        .add_molecule(mol, name="ligand")
        .add_map(grid, name="site_grid")
        .add_isosurface("site_grid", name="site_surface", representation="surface")
    )

Maps, surfaces, and isosurfaces can be removed in the same ordered chain:

.. code-block:: python

    viewer = (
        C3D()
        .add_design_unit(du, name="complex")
        .add_surface("complex", name="temporary_surface")
        .remove_surface("temporary_surface")
    )
```

- [ ] **Step 2: Build docs**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m sphinx -b html docs docs/_build/html
```

Expected: PASS with no new errors from `docs/c3d.rst`.

- [ ] **Step 3: Commit Task 4**

```bash
git add docs/c3d.rst
git commit -m "docs: document C3D surface and map APIs"
```

## Task 5: Rebuild GUI Assets and Run Verification

**Files:**
- Modify: `cnotebook/c3d/static/3dmol-gui.js`
- Modify: `cnotebook/c3d/static/3dmol-gui.css`

- [ ] **Step 1: Run targeted Python tests**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py -q
```

Expected: PASS.

- [ ] **Step 2: Run full Python tests**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/ -q
```

Expected: PASS.

- [ ] **Step 3: Run GUI tests**

Run:

```bash
cd vendor/3dmol-js-gui && npm test
```

Expected: PASS.

- [ ] **Step 4: Build vendored GUI**

Run:

```bash
cd vendor/3dmol-js-gui && npm run build
```

Expected: PASS and produce one JavaScript and one CSS asset under `vendor/3dmol-js-gui/dist/assets/`.

- [ ] **Step 5: Copy GUI assets into C3D static assets**

Run:

```bash
cp vendor/3dmol-js-gui/dist/assets/index-*.js cnotebook/c3d/static/3dmol-gui.js
cp vendor/3dmol-js-gui/dist/assets/index-*.css cnotebook/c3d/static/3dmol-gui.css
```

Expected: PASS and update `cnotebook/c3d/static/3dmol-gui.js` plus `cnotebook/c3d/static/3dmol-gui.css`.

- [ ] **Step 6: Re-run targeted C3D tests after asset copy**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py -q
```

Expected: PASS.

- [ ] **Step 7: Run Pyright**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pyright
```

Expected: 0 errors.

- [ ] **Step 8: Check diffs**

Run:

```bash
git status --short
git diff --check
git -C vendor/3dmol-js-gui status --short
git -C vendor/3dmol-js-gui diff --check
```

Expected: only intentional source, docs, tests, static asset, and submodule pointer changes; no whitespace errors.

- [ ] **Step 9: Commit Task 5**

```bash
git add cnotebook/c3d/static/3dmol-gui.js cnotebook/c3d/static/3dmol-gui.css vendor/3dmol-js-gui
git commit -m "build: update C3D GUI assets"
```

## Task 6: Final Integration Commit

**Files:**
- Verify all modified files from Tasks 1-5.

- [ ] **Step 1: Inspect final status**

Run:

```bash
git status --short --branch
git log --oneline --decorate -5
```

Expected: branch is `feat/surface`; previous task commits are visible; no unexpected unrelated files are staged.

- [ ] **Step 2: Run final verification gate**

Run:

```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/test_c3d.py -q
/Users/johnss51/Applications/miniforge3/envs/main/bin/python -m pytest tests/ -q
cd vendor/3dmol-js-gui && npm test
cd vendor/3dmol-js-gui && npm run build
/Users/johnss51/Applications/miniforge3/envs/main/bin/pyright
```

Expected: all commands pass.

- [ ] **Step 3: Report completion**

Summarize:

- The public C3D methods added.
- The map input formats supported.
- The ordered deletion behavior.
- The verification commands and results.
