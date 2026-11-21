# C3D Batch Add Methods Design

## Summary

Add `add_molecules()` and `add_design_units()` methods to the `C3D` class that accept
an iterable of molecules or design units and provide batch-level controls for naming
(via `prefix`) and visibility (via `enable`).

## Motivation

Currently, adding multiple molecules requires repeated `add_molecule()` calls with
manual name and disabled management. A batch API reduces boilerplate and makes common
patterns (e.g., "load a series, show only the first") ergonomic.

## API

### Signatures

```python
from collections.abc import Iterable, Sequence

def add_molecules(
    self,
    mols: Iterable,
    prefix: str | None = None,
    enable: str | Sequence[bool] = "first",
) -> C3D:

def add_design_units(
    self,
    dus: Iterable,
    prefix: str | None = None,
    enable: str | Sequence[bool] = "first",
) -> C3D:
```

Both methods return `self` for method chaining.

### Parameters

**`mols` / `dus`** — An iterable of OpenEye molecules (`OEMolBase`) or design units
(`OEDesignUnit`). Materialized to a list internally since length is needed.

**`prefix: str | None = None`** — When provided, prepended to every entry's name via
`f"{prefix}{base_name}"`. This gives the user full control over the separator (e.g.,
`"Series A - "` or `"A_"`).

**`enable: str | Sequence[bool] = "first"`** — Controls which entries are visible on load:
- `"all"` — all entries enabled (`disabled=False`)
- `"first"` — first entry enabled, rest disabled
- `Sequence[bool]` — `enable[i]` if `i < len(enable)`, else `False`. `True` means
  enabled (visible), `False` means disabled (hidden). Polarity is inverted when passed
  to the underlying `disabled` parameter. Extra elements beyond `len(mols)` are silently
  ignored.

### Name Resolution

For each item at index `i` (0-based):

| Has prefix? | Has title? | Result                    |
|-------------|------------|---------------------------|
| No          | —          | `None` (delegate default) |
| Yes         | Yes        | `f"{prefix}{title}"`      |
| Yes         | No         | `f"{prefix}{i + 1}"`      |

When `prefix` is `None`, `name=None` is always passed to the single-entry method,
which applies its own fallback (title → `"molecule"` / `"design_unit"`). This avoids
duplicating the title-reading logic from `convert_molecule` / `convert_design_unit`.

When `prefix` is set, the batch method reads the title to construct the prefixed name.
The 1-based index fallback (`i + 1`) is used for untitled items so user-facing names
start at 1 rather than 0.

### Delegation

Each batch method loops over the materialized list and calls `self.add_molecule()` or
`self.add_design_unit()` with computed `name` and `disabled` values. This reuses all
existing conversion and validation logic.

### Validation

- `enable` is a string not in `{"all", "first"}` → `ValueError`
- `enable` is not a string and not `Sequence` → `TypeError`

### Getting Titles

- Molecules: `mol.GetTitle()` (available on `OEMolBase`)
- Design units: `du.GetTitle()` (available on `OEDesignUnit`)

## Files Changed

- `cnotebook/c3d/c3d.py` — Add `collections.abc` imports, add both methods after
  `add_design_unit()`
- `tests/test_c3d.py` — Add test classes for both methods

## Testing

- Prefix with titled molecules
- Prefix with untitled molecules (index fallback)
- No prefix with titled molecules
- No prefix with untitled molecules (delegate default)
- `enable="all"` — all enabled
- `enable="first"` — first enabled, rest disabled
- `enable` as `Sized` (list of bools) — correct mapping
- `enable` as `Sized` shorter than input — remaining entries disabled
- Invalid `enable` string → `ValueError`
- Invalid `enable` type → `TypeError`
- Return type is `self` (method chaining)
- Empty iterable — no-op, returns `self`
- Single-element iterable with `enable="first"` — sole element enabled
- Interaction with UI smart defaults — batch-added molecules count toward threshold
- Composition with single-entry methods — e.g., `add_molecule(...).add_molecules([...])`
