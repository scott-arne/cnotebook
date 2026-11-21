# Marimo-Jupyter Feature Parity Design

## Overview

Align all functionality between Marimo and Jupyter environments in the CNotebook package to achieve full feature parity.

## Current State

| Feature | Jupyter | Marimo |
|---------|---------|--------|
| Molecule Display | PNG/SVG | PNG only |
| DataFrame Display | Yes | Yes |
| Grid Rendering (`render_molecule_grid`) | Yes | No |
| Series Highlighting | Yes | Yes |
| Series Alignment | Yes | Yes |
| Context Management | Yes | Yes |
| SVG Format Support | Yes | No |
| Lines of Code | 255 | 34 |

The core rendering logic in `render.py`, `context.py`, `helpers.py`, `align.py`, and `pandas_ext.py` is fully shared. The gap is primarily in `marimo_ext.py` (34 lines) compared to `ipython_ext.py` (255 lines).

## Approach

**Approach 1: Extend `marimo_ext.py` Directly** was selected.

Add the missing functionality by relocating shared code and enabling features:
- Move `render_molecule_grid()` to shared `render.py` module
- Investigate and enable SVG support in Marimo (if supported)
- Add comprehensive parity tests

## Implementation Plan

### Phase 1: Move `render_molecule_grid()` to Shared Module

The `render_molecule_grid()` function in `ipython_ext.py` (lines 24-216) is self-contained and doesn't depend on IPython-specific code.

**Files to modify:**

| File | Change |
|------|--------|
| `cnotebook/render.py` | Add `render_molecule_grid()` function (copy from `ipython_ext.py`) |
| `cnotebook/ipython_ext.py` | Remove function, re-export from `render.py` |
| `cnotebook/__init__.py` | Update import path for `render_molecule_grid` |

**Backward Compatibility:**
```python
# In ipython_ext.py
from .render import render_molecule_grid  # re-export for existing imports
```

This approach means `render_molecule_grid()` works automatically in Marimo because it returns an `OEImage`, which already has a registered `_mime_` handler.

### Phase 2: SVG Support Investigation

Currently `marimo_ext.py` forces PNG format:

```python
# Current code in marimo_ext.py
ctx = cnotebook_context.get().copy()
ctx.image_format = "png"  # Forced
```

**Investigation tasks:**
1. Check Marimo documentation for current MIME type support for SVG
2. Test SVG rendering to see if Marimo renders inline SVG in `text/html`

**Implementation (based on investigation):**

If SVG is supported:
- Remove the forced PNG override
- Let context settings flow through naturally (matching Jupyter behavior)

If SVG is NOT supported:
- Keep PNG as default for Marimo
- Add documentation noting the limitation

### Phase 3: Update `marimo_ext.py`

| Change | Purpose |
|--------|---------|
| Remove `ctx.image_format = "png"` | Enable SVG (if supported) |
| Verify OEImage `_mime_` handler | Ensure grid output displays correctly |

### Phase 4: Add Tests

**New tests for `test_marimo_ext.py`:**

| Test Class | Purpose |
|------------|---------|
| `TestRenderMoleculeGridMarimo` | Verify grid rendering works via Marimo MIME system |
| `TestSVGSupportMarimo` | Test SVG format (if supported) or PNG fallback behavior |
| `TestGridWithHighlighting` | Grid + SMARTS highlighting in Marimo |
| `TestGridWithAlignment` | Grid + molecular alignment in Marimo |

**Test Matrix:**

| Feature | Jupyter Test | Marimo Test | Parity Check |
|---------|--------------|-------------|--------------|
| Single molecule | Exists | Exists | Add |
| DataFrame | Exists | Exists | Add |
| Grid (2x3) | Exists | Add | Add |
| Grid + highlight | Exists | Add | Add |
| Grid + align | Exists | Add | Add |
| SVG format | Exists | Add | Add |

### Phase 5: Validation

- Run full test suite in both environments
- Manual verification of grid rendering in Marimo
- Verify backward compatibility (existing imports still work)

## Success Criteria

1. `render_molecule_grid()` works identically in both Jupyter and Marimo
2. SVG support enabled in Marimo (or documented limitation if not possible)
3. All existing tests continue to pass
4. New parity tests added and passing
5. Backward compatibility maintained for existing imports
