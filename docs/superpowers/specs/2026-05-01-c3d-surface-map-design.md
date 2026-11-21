# C3D Surface, Map, and Isosurface Support Design

## Overview

C3D should expose the surface, density map, and isosurface capabilities that now
exist in the vendored `3dmol-js-gui`. The Python API should remain a small,
chainable builder for self-contained notebook output. The viewer should not
require network access for maps added through C3D.

The feature adds first-class C3D methods for:

- Molecular and SASA surfaces.
- Density/scalar maps from local files and OpenEye `OEScalarGrid` objects.
- Map-backed isosurfaces.
- Ordered deletion of maps, surfaces, and isosurfaces.

## Goals

- Preserve C3D's current self-contained/offline HTML output.
- Preserve ordered execution of C3D builder calls.
- Keep the public API compact and domain-oriented.
- Reuse the GUI's existing `surfaceService` and `mapService` behavior.
- Fail early in Python for obvious invalid inputs such as missing files,
  unsupported formats, or references to maps that have not been added.

## Non-Goals

- Do not add public raw string or bytes map input yet.
- Do not add remote URL/source loading through C3D in the first version.
- Do not create a separate `add_scalar_grid` API.
- Do not duplicate the GUI's surface/map rendering logic in Python.

## Public API

The API uses one canonical map method, `add_map`, for both local map files and
OpenEye scalar grids:

```python
viewer.add_map("density.ccp4", name="2Fo-Fc")
viewer.add_map(Path("density.map"), name="2Fo-Fc")
viewer.add_map(grid, name="site_density")
```

The scene API is:

```python
viewer.add_surface(
    selection,
    name=None,
    type="molecular",
    color="#FFFFFF",
    opacity=0.75,
    mode="surface",
)

viewer.remove_surface(name)

viewer.add_map(
    path_or_grid,
    name=None,
    format=None,
    color="#38BDF8",
    opacity=1.0,
    show_box=False,
)

viewer.remove_map(name)

viewer.add_isosurface(
    map_name,
    name=None,
    level=None,
    selection=None,
    buffer=None,
    carve=None,
    representation="mesh",
    color="#0000FF",
    opacity=0.75,
)

viewer.remove_isosurface(name)
```

Supported surface types are `"molecular"` and `"sasa"`. Supported surface modes
are `"surface"` and `"wireframe"`. Supported isosurface representations are
`"mesh"` and `"surface"`.

## Ordered Execution

C3D keeps the existing ordered operation stream. Molecules and design units are
still loaded as base initialization entries. Scene changes are appended to
`operations` and applied sequentially by the GUI after the base entries load.

Example:

```python
viewer = (
    C3D()
    .add_design_unit(du, name="complex")
    .add_surface("complex", name="complex_surface")
    .add_map("density.ccp4", name="2Fo-Fc")
    .add_isosurface("2Fo-Fc", name="density_mesh", level=None)
    .remove_surface("complex_surface")
)
```

The GUI init path must await asynchronous scene operations before applying the
next operation. This keeps chained deletes and replacements faithful to the
Python call order.

## Payload Shape

Scene operations use explicit operation records:

```json
{"op": "add_surface", "name": "complex_surface", "selection": "complex", "type": "molecular"}
{"op": "remove_surface", "name": "complex_surface"}
{"op": "add_map", "name": "2Fo-Fc", "format": "ccp4", "encoding": "base64", "data": "..."}
{"op": "remove_map", "name": "2Fo-Fc"}
{"op": "add_isosurface", "name": "density_mesh", "mapName": "2Fo-Fc", "level": null}
{"op": "remove_isosurface", "name": "density_mesh"}
```

Map data is embedded directly in the `add_map` operation. Binary map data uses
base64. Text map data uses plain text. The payload remains JSON serializable.

## Map Inputs And Conversion

For local file paths:

- Infer `format` from the file extension unless `format=` is provided.
- Support `ccp4`, `map`, `mrc`, and `cube`.
- Read `ccp4`, `map`, and `mrc` as binary.
- Read `cube` as text.

For `oegrid.OEScalarGrid`:

- Validate the object as an OpenEye scalar grid.
- Convert it internally through `oegrid.OEWriteGrid`.
- Use CCP4 as the embedded format if OpenEye can write it cleanly.
- Resolve the display name from explicit `name`, then available OpenEye
  metadata if present, then `"map"`.

The GUI decodes base64 payloads to `ArrayBuffer` before calling
`mapService.createMap`. Text payloads are passed through as strings.

## Validation And Errors

Python validation should catch common mistakes before HTML generation:

- Missing map files raise `FileNotFoundError`.
- Unsupported formats raise `ValueError`.
- Invalid surface types, surface modes, and isosurface representations raise
  `ValueError`.
- `add_isosurface(map_name=...)` raises `ValueError` when no prior `add_map`
  operation has introduced that map name.
- `remove_*` methods append ordered operations even if the target is not known
  statically; this preserves dynamic call-order semantics.

Runtime GUI errors should be printed through the terminal as the current init
loader does for molecule-loading failures.

## Deletion Semantics

- `remove_surface(name)` removes only that surface.
- `remove_isosurface(name)` removes only that isosurface.
- `remove_map(name)` uses the GUI's existing map deletion behavior, which also
  removes child isosurfaces for that map.

Because deletion is represented as ordered operations, add/remove chains produce
the same final state a user would expect from the Python call sequence.

## Documentation

Add a concise C3D docs section showing:

- Creating a molecular surface for a design unit or molecule.
- Loading a local CCP4/MRC map.
- Creating an isosurface with `level=None` so the GUI chooses the suggested
  contour.
- Removing a map or surface through the chainable API.

The docs should continue to present C3D as self-contained and offline by
default.

## Testing

Python tests should cover:

- `add_surface`, `remove_surface`, `add_map`, `remove_map`,
  `add_isosurface`, and `remove_isosurface` returning `self`.
- Operation payloads and JSON serialization.
- File-path map conversion, including binary base64 encoding.
- Unsupported format and missing-file errors.
- `OEScalarGrid` conversion if a small scalar grid can be constructed cheaply.
- Early validation for `add_isosurface` against unknown maps.

GUI tests should cover:

- Init operation handling for `add_surface`.
- Init operation handling for `add_map`.
- Init operation handling for `add_isosurface`.
- Ordered delete behavior, especially `remove_map` cascading to child
  isosurfaces.

Recommended verification:

- Targeted `pytest tests/test_c3d.py`.
- Full Python tests after targeted tests pass.
- Vendored GUI tests after JavaScript changes.
- GUI build plus asset copy when source GUI files change.
- Pyright if the Python type surface changes enough to warrant it.
