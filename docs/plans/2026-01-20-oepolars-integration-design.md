# OEPolars Integration Design

**Date:** 2026-01-20
**Status:** Approved
**Scope:** OEPolars + CNotebook integration with full OEPandas feature parity

---

## Overview

Add OEPolars support to CNotebook with full feature parity to OEPandas, enabling automatic molecule rendering, substructure highlighting, depiction alignment, and fingerprint similarity visualization for Polars DataFrames in both Jupyter and Marimo environments.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      CNotebook                          │
├─────────────────┬───────────────────┬──────────────────┤
│  pandas_ext.py  │   polars_ext.py   │  marimo_ext.py   │
│  (OEPandas)     │   (OEPolars)      │  (Both backends) │
├─────────────────┴───────────────────┴──────────────────┤
│                    render.py                            │
│              (Shared rendering logic)                   │
└─────────────────────────────────────────────────────────┘
         │                    │
         ▼                    ▼
┌─────────────────┐  ┌─────────────────┐
│    OEPandas     │  │    OEPolars     │
│  (with metadata)│  │ (with metadata) │
└─────────────────┘  └─────────────────┘
```

## Key Design Decisions

1. **Full feature parity** - All OEPandas features replicated for Polars
2. **Monkey-patch pattern** - Extend OEPolars accessors (consistent with OEPandas)
3. **Both environments** - Jupyter and Marimo support
4. **OEPolars metadata** - Mirror OEPandas `MoleculeArray.metadata` implementation
5. **Graceful detection** - Auto-detect available backends, zero configuration
6. **Minimal requirements** - Only `openeye-toolkits` required; everything else optional

---

## Part 1: OEPolars Metadata Implementation

### Changes to OEPolars Extension Types

**File: `oepolars/types/molecule.py`**

Add metadata support to the molecule storage mechanism:

```python
class MoleculeStore:
    """Storage container for molecule arrays with metadata support."""

    def __init__(self, molecules: list, metadata: dict | None = None):
        self._molecules = molecules
        self._metadata = metadata or {}

    @property
    def metadata(self) -> dict:
        return self._metadata

    def deepcopy(self) -> "MoleculeStore":
        """Deep copy molecules while preserving metadata."""
        copied_mols = [mol.CreateCopy() if mol is not None else None
                       for mol in self._molecules]
        return MoleculeStore(copied_mols, metadata=self._metadata.copy())
```

**File: `oepolars/types/display.py`**

Same pattern for DisplayType - metadata storage for rendering callbacks.

### Series Accessor Updates

**File: `oepolars/namespaces/series.py`**

Add methods to access metadata from the underlying store:

```python
@property
def metadata(self) -> dict:
    """Access metadata dictionary for this molecule series."""
    ...

def deepcopy(self) -> pl.Series:
    """Deep copy molecules with preserved metadata."""
    ...
```

### Key Considerations

- Metadata must survive Polars operations (filter, select, join)
- Need to verify how Polars handles Object dtype during operations
- May need to hook into Polars' copy/clone mechanisms

---

## Part 2: CNotebook polars_ext.py

### File Structure

```python
# 1. Imports & Setup
import polars as pl
import oepolars as oeplr
from oepolars.namespaces.series import OESeriesNamespace
from oepolars.namespaces.dataframe import OEDataFrameNamespace

# 2. Formatter Functions
def create_mol_formatter(*, ctx): ...
def create_disp_formatter(*, ctx): ...
def escape_formatter(obj): ...

# 3. DataFrame Rendering
def render_polars_dataframe(df, formatters=None, col_space=None, **kwargs): ...

# 4. Series Accessor Extensions
def _series_highlight(self, pattern, *, color, style, ref, method): ...
def _series_recalculate_depiction_coordinates(self, **opts): ...
def _series_reset_depictions(self): ...
def _series_align_depictions(self, ref, method, **kwargs): ...

# 5. DataFrame Accessor Extensions
def _dataframe_highlight_using_column(self, mol_col, pattern_col, **opts): ...
def _dataframe_fingerprint_similarity(self, mol_col, ref, **opts): ...
def _dataframe_reset_depictions(self, *, molecule_columns): ...
def _dataframe_recalculate_depiction_coordinates(self, **opts): ...

# 6. Registration (monkey-patch)
OESeriesNamespace.highlight = _series_highlight
OESeriesNamespace.align_depictions = _series_align_depictions
# ... etc

# 7. iPython formatter registration
def register_polars_formatters(): ...
```

### DataFrame Rendering Implementation

```python
def render_polars_dataframe(
    df: pl.DataFrame,
    formatters: dict | None = None,
    col_space: dict[str, float | int] | None = None,
    **kwargs
) -> str:
    """Render a Polars DataFrame with molecules."""

    formatters = formatters or {}
    col_space = col_space or {}

    # Detect molecule and display columns
    molecule_columns = set()
    display_columns = set()
    original_metadata = {}

    for col in df.columns:
        dtype = df[col].dtype
        if isinstance(dtype, oeplr.MoleculeType):
            molecule_columns.add(col)
            original_metadata[col] = df[col].chem.metadata.copy()
        elif isinstance(dtype, oeplr.DisplayType):
            display_columns.add(col)
            original_metadata[col] = df[col].chem.metadata.copy()

    # Deep copy molecule columns to avoid modifying originals
    df = df.clone()
    for col in molecule_columns:
        df = df.with_columns(df[col].chem.deepcopy().alias(col))
        df[col].chem.metadata.update(original_metadata.get(col, {}))

    # Build HTML table with formatters applied per-cell
    # (Polars doesn't have Pandas' to_html(formatters=...) pattern)
    ...
```

---

## Part 3: Marimo Integration

### Updates to marimo_ext.py

```python
import pandas as pd
import polars as pl

try:
    import oepandas as oepd
    oepandas_available = True
except ImportError:
    oepandas_available = False

try:
    import oepolars as oeplr
    oepolars_available = True
except ImportError:
    oepolars_available = False

def _get_dataframe_formatter(obj):
    """Return appropriate formatter based on DataFrame type."""

    # Check for Polars DataFrame with molecule columns
    if oepolars_available and isinstance(obj, pl.DataFrame):
        has_molecules = any(
            isinstance(obj[col].dtype, (oeplr.MoleculeType, oeplr.DisplayType))
            for col in obj.columns
        )
        if has_molecules:
            from .polars_ext import render_polars_dataframe
            return render_polars_dataframe(obj)

    # Check for Pandas DataFrame with molecule columns
    if oepandas_available and isinstance(obj, pd.DataFrame):
        has_molecules = any(
            isinstance(obj.dtypes[col], (oepd.MoleculeDtype, oepd.DisplayDtype))
            for col in obj.columns
        )
        if has_molecules:
            from .pandas_ext import render_dataframe
            return render_dataframe(obj)

    return None
```

---

## Part 4: Jupyter/iPython Integration

### Formatter Registration in polars_ext.py

```python
try:
    from IPython import get_ipython
    ipython_present = True
except ModuleNotFoundError:
    ipython_present = False

if ipython_present:
    def register_polars_formatters():
        ipython_instance = get_ipython()
        if ipython_instance is not None:
            html_formatter = ipython_instance.display_formatter.formatters['text/html']
            try:
                existing = html_formatter.lookup(pl.DataFrame)
                if existing is not render_polars_dataframe:
                    html_formatter.for_type(pl.DataFrame, render_polars_dataframe)
            except KeyError:
                html_formatter.for_type(pl.DataFrame, render_polars_dataframe)
else:
    def register_polars_formatters():
        pass
```

---

## Part 5: Graceful Detection & Dependencies

### Auto-Detection in __init__.py

```python
from openeye import oechem, oedepict  # Required

_pandas_available = False
_polars_available = False
_ipython_available = False
_marimo_available = False

try:
    import pandas as pd
    import oepandas as oepd
    _pandas_available = True
except ImportError:
    pass

try:
    import polars as pl
    import oepolars as oeplr
    _polars_available = True
except ImportError:
    pass

try:
    from IPython import get_ipython
    if get_ipython() is not None:
        _ipython_available = True
except ImportError:
    pass

try:
    import marimo
    _marimo_available = True
except ImportError:
    pass

# Register formatters based on availability
if _pandas_available and _ipython_available:
    from .pandas_ext import register_pandas_formatters
    register_pandas_formatters()

if _polars_available and _ipython_available:
    from .polars_ext import register_polars_formatters
    register_polars_formatters()

if _marimo_available:
    from .marimo_ext import register_marimo_formatters
    register_marimo_formatters()
```

### Supported Environment Matrix

| Pandas | Polars | iPython | Marimo | Result |
|--------|--------|---------|--------|--------|
| Yes | No | Yes | No | Pandas+Jupyter works |
| No | Yes | Yes | No | Polars+Jupyter works |
| Yes | No | No | Yes | Pandas+Marimo works |
| No | Yes | No | Yes | Polars+Marimo works |
| Yes | Yes | Yes | Yes | Everything works |
| No | No | No | No | Basic molecule rendering only |

### requirements.txt

```txt
# Only true requirement
openeye-toolkits>=2025.2.1
```

---

## Part 6: Testing Strategy

### Test Organization

```
tests/
├── test_pandas_ext.py      # Existing - Pandas+Jupyter tests
├── test_polars_ext.py      # New - Polars+Jupyter tests
├── test_marimo_ext.py      # Expanded - Both backends in Marimo
├── test_detection.py       # New - Environment detection tests
└── conftest.py             # Shared fixtures, skip decorators
```

### Skip Decorators

```python
# conftest.py
import pytest

pandas_available = False
polars_available = False

try:
    import pandas, oepandas
    pandas_available = True
except ImportError:
    pass

try:
    import polars, oepolars
    polars_available = True
except ImportError:
    pass

requires_pandas = pytest.mark.skipif(
    not pandas_available, reason="pandas/oepandas not available"
)
requires_polars = pytest.mark.skipif(
    not polars_available, reason="polars/oepolars not available"
)
```

---

## File Changes Summary

### OEPolars Package

| File | Change |
|------|--------|
| `oepolars/types/molecule.py` | Add metadata dict and deepcopy() |
| `oepolars/types/display.py` | Add metadata dict and deepcopy() |
| `oepolars/namespaces/series.py` | Add metadata property and deepcopy() method |
| `oepolars/__init__.py` | Bump version to 0.2.0 |

### CNotebook Package

| File | Change |
|------|--------|
| `cnotebook/__init__.py` | Refactor to auto-detect backends |
| `cnotebook/polars_ext.py` | New file - full implementation |
| `cnotebook/marimo_ext.py` | Add Polars DataFrame detection |
| `cnotebook/context.py` | Ensure compatibility with both backends |
| `requirements.txt` | Remove pandas/oepandas, keep openeye-toolkits only |
| `tests/test_polars_ext.py` | New - Polars tests |
| `tests/test_marimo_ext.py` | Expand for Polars |
| `tests/test_detection.py` | New - detection tests |
| `tests/conftest.py` | Add skip decorators |
| `README.md` | Document Polars support |
| `demos/polars_demo.ipynb` | New demo |
| `demos/polars_marimo_demo.py` | New Marimo demo |

---

## Success Criteria

- [ ] `import cnotebook` works with any combination of backends
- [ ] Polars DataFrames with molecules render automatically in Jupyter
- [ ] Polars DataFrames with molecules render automatically in Marimo
- [ ] `.highlight()`, `.align_depictions()`, `.fingerprint_similarity()` work on Polars
- [ ] Metadata persists across DataFrame operations
- [ ] Tests pass in all environment combinations
- [ ] Demo notebooks demonstrate all features
