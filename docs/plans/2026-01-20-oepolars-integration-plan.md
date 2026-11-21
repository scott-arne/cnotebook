# OEPolars Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add OEPolars support to CNotebook with full feature parity to OEPandas, enabling molecule visualization in Jupyter and Marimo.

**Architecture:** Two-package approach - first add metadata support to OEPolars extension types, then implement CNotebook's polars_ext.py mirroring pandas_ext.py. Auto-detect available backends at runtime.

**Tech Stack:** Python 3.11+, Polars, OEPolars, OpenEye Toolkits, pytest

---

## Phase 1: OEPolars Metadata Support

### Task 1: Add Metadata to MoleculeType

**Files:**
- Modify: `/Users/johnss51/Development/python/oepolars/oepolars/types/molecule.py`
- Test: `/Users/johnss51/Development/python/oepolars/tests/test_molecule_metadata.py`

**Step 1: Write the failing test**

Create `/Users/johnss51/Development/python/oepolars/tests/test_molecule_metadata.py`:

```python
import pytest
import polars as pl
from openeye import oechem


class TestMoleculeMetadata:
    """Tests for molecule series metadata support."""

    def test_metadata_exists_on_molecule_series(self):
        """Molecule series should have a metadata dictionary."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")

        df = pl.DataFrame({"mol": [mol]})
        df = df.cast({"mol": pl.Object})

        # Access via chem accessor
        metadata = df["mol"].chem.metadata
        assert isinstance(metadata, dict)

    def test_metadata_can_store_values(self):
        """Metadata should store and retrieve values."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")

        df = pl.DataFrame({"mol": [mol]})
        df = df.cast({"mol": pl.Object})

        df["mol"].chem.metadata["test_key"] = "test_value"
        assert df["mol"].chem.metadata["test_key"] == "test_value"

    def test_deepcopy_preserves_metadata(self):
        """Deep copy should preserve metadata."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")

        df = pl.DataFrame({"mol": [mol]})
        df = df.cast({"mol": pl.Object})

        df["mol"].chem.metadata["key"] = "value"
        copied = df["mol"].chem.deepcopy()

        assert copied.chem.metadata.get("key") == "value"

    def test_deepcopy_creates_independent_molecules(self):
        """Deep copy should create independent molecule objects."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")
        mol.SetTitle("original")

        df = pl.DataFrame({"mol": [mol]})
        df = df.cast({"mol": pl.Object})

        copied = df["mol"].chem.deepcopy()

        # Modify original
        df["mol"][0].SetTitle("modified")

        # Copy should be unchanged
        assert copied[0].GetTitle() == "original"
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/johnss51/Development/python/oepolars && python -m pytest tests/test_molecule_metadata.py -v`

Expected: FAIL with AttributeError (metadata not defined)

**Step 3: Implement metadata support in series accessor**

Modify `/Users/johnss51/Development/python/oepolars/oepolars/namespaces/series.py`:

Add after class definition and `__init__`:

```python
@property
def metadata(self) -> dict:
    """Access metadata dictionary for this molecule/display series.

    Metadata is stored on the series and preserved during deepcopy operations.
    Used by CNotebook for storing rendering callbacks and context.
    """
    # Store metadata in a module-level WeakKeyDictionary keyed by series id
    # or attach to the series object
    if not hasattr(self._series, '_chem_metadata'):
        object.__setattr__(self._series, '_chem_metadata', {})
    return self._series._chem_metadata

def deepcopy(self) -> pl.Series:
    """Create a deep copy of molecules with preserved metadata.

    Returns:
        New Series with copied molecules and preserved metadata.
    """
    from openeye import oechem

    copied_mols = []
    for mol in self._series.to_list():
        if mol is not None and isinstance(mol, oechem.OEMolBase):
            copied_mols.append(mol.CreateCopy())
        else:
            copied_mols.append(mol)

    new_series = pl.Series(self._series.name, copied_mols, dtype=self._series.dtype)

    # Preserve metadata
    if hasattr(self._series, '_chem_metadata'):
        object.__setattr__(new_series, '_chem_metadata', self._series._chem_metadata.copy())

    return new_series
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/johnss51/Development/python/oepolars && python -m pytest tests/test_molecule_metadata.py -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/oepolars
git add oepolars/namespaces/series.py tests/test_molecule_metadata.py
git commit -m "feat: add metadata support to molecule series accessor"
```

---

### Task 2: Add Metadata to DisplayType

**Files:**
- Modify: `/Users/johnss51/Development/python/oepolars/oepolars/namespaces/series.py` (if display uses same accessor)
- Test: `/Users/johnss51/Development/python/oepolars/tests/test_display_metadata.py`

**Step 1: Write the failing test**

Create `/Users/johnss51/Development/python/oepolars/tests/test_display_metadata.py`:

```python
import pytest
import polars as pl
from openeye import oechem, oedepict
import oepolars as oeplr


class TestDisplayMetadata:
    """Tests for display series metadata support."""

    def test_metadata_exists_on_display_series(self):
        """Display series should have a metadata dictionary."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")
        oedepict.OEPrepareDepiction(mol)

        opts = oedepict.OE2DMolDisplayOptions(200, 200, oedepict.OEScale_AutoScale)
        disp = oedepict.OE2DMolDisplay(mol, opts)

        s = pl.Series("disp", [disp], dtype=oeplr.DisplayType)

        metadata = s.chem.metadata
        assert isinstance(metadata, dict)

    def test_display_metadata_stores_values(self):
        """Display metadata should store and retrieve values."""
        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")
        oedepict.OEPrepareDepiction(mol)

        opts = oedepict.OE2DMolDisplayOptions(200, 200, oedepict.OEScale_AutoScale)
        disp = oedepict.OE2DMolDisplay(mol, opts)

        s = pl.Series("disp", [disp], dtype=oeplr.DisplayType)

        s.chem.metadata["callbacks"] = ["func1", "func2"]
        assert s.chem.metadata["callbacks"] == ["func1", "func2"]
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/johnss51/Development/python/oepolars && python -m pytest tests/test_display_metadata.py -v`

Expected: FAIL or PASS (if DisplayType uses same accessor with metadata already)

**Step 3: Verify display series uses same accessor**

The metadata implementation in Task 1 should work for DisplayType if it uses the same `OESeriesNamespace`. Verify this works.

**Step 4: Run test to verify it passes**

Run: `cd /Users/johnss51/Development/python/oepolars && python -m pytest tests/test_display_metadata.py -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/oepolars
git add tests/test_display_metadata.py
git commit -m "test: verify display series metadata support"
```

---

### Task 3: Bump OEPolars Version

**Files:**
- Modify: `/Users/johnss51/Development/python/oepolars/oepolars/__init__.py`

**Step 1: Update version**

Change `__version__` from `'0.1.0'` to `'0.2.0'`:

```python
__version__ = '0.2.0'
```

**Step 2: Commit**

```bash
cd /Users/johnss51/Development/python/oepolars
git add oepolars/__init__.py
git commit -m "chore: bump version to 0.2.0 for metadata support"
```

---

## Phase 2: CNotebook Polars Extension

### Task 4: Create polars_ext.py Scaffold

**Files:**
- Create: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write the failing test**

Create `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`:

```python
import pytest

# Check if polars/oepolars available
polars_available = False
try:
    import polars as pl
    import oepolars as oeplr
    polars_available = True
except ImportError:
    pass

pytestmark = pytest.mark.skipif(not polars_available, reason="polars/oepolars not available")


class TestPolarsExtImport:
    """Test that polars_ext module can be imported."""

    def test_import_polars_ext(self):
        """polars_ext should be importable when polars available."""
        from cnotebook import polars_ext
        assert polars_ext is not None

    def test_render_function_exists(self):
        """render_polars_dataframe function should exist."""
        from cnotebook.polars_ext import render_polars_dataframe
        assert callable(render_polars_dataframe)

    def test_register_function_exists(self):
        """register_polars_formatters function should exist."""
        from cnotebook.polars_ext import register_polars_formatters
        assert callable(register_polars_formatters)
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py -v`

Expected: FAIL with ImportError

**Step 3: Create polars_ext.py scaffold**

Create `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`:

```python
"""
CNotebook Polars Extension

Provides molecule visualization for Polars DataFrames, mirroring pandas_ext.py functionality.
"""
import re
import logging
import typing

# Conditional imports - this module only loads if polars/oepolars available
import polars as pl
import oepolars as oeplr
from openeye import oechem, oedepict, oegraphsim, oegrapheme
from copy import copy as shallow_copy
from .context import pass_cnotebook_context, get_series_context
from .helpers import escape_brackets, create_structure_highlighter
from .align import create_aligner, fingerprint_maker
from .render import (
    CNotebookContext,
    oemol_to_disp,
    oedisp_to_html,
    render_invalid_molecule,
    render_empty_molecule
)

# Only register iPython formatters if present
try:
    from IPython import get_ipython
    ipython_present = True
except ModuleNotFoundError:
    ipython_present = False

if typing.TYPE_CHECKING:
    from .context import CNotebookContext

log = logging.getLogger("cnotebook")


def render_polars_dataframe(
        df: pl.DataFrame,
        formatters: dict | None = None,
        col_space: dict[str, float | int] | None = None,
        **kwargs
) -> str:
    """
    Render a Polars DataFrame with molecules.

    :param df: DataFrame to render
    :param formatters: Custom formatters for displaying columns
    :param col_space: Custom column spacing
    :param kwargs: Additional keyword arguments
    :return: HTML of rendered DataFrame
    """
    # TODO: Implement full rendering
    return df.to_pandas().to_html()


if ipython_present:
    def register_polars_formatters():
        """Register Polars DataFrame HTML formatter with iPython."""
        ipython_instance = get_ipython()

        if ipython_instance is not None:
            html_formatter = ipython_instance.display_formatter.formatters['text/html']
            try:
                formatter = html_formatter.lookup(pl.DataFrame)
                if formatter is not render_polars_dataframe:
                    html_formatter.for_type(pl.DataFrame, render_polars_dataframe)
            except KeyError:
                html_formatter.for_type(pl.DataFrame, render_polars_dataframe)
        else:
            log.debug("[cnotebook] iPython installed but not in use - cannot register polars extension")
else:
    def register_polars_formatters():
        pass
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: add polars_ext.py scaffold"
```

---

### Task 5: Implement DataFrame Rendering

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write the failing test**

Add to `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`:

```python
from openeye import oechem


class TestPolarsDataFrameRendering:
    """Test DataFrame rendering with molecule columns."""

    def test_render_dataframe_with_molecules(self):
        """DataFrame with molecule column should render as HTML with images."""
        from cnotebook.polars_ext import render_polars_dataframe

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")

        df = pl.DataFrame({
            "name": ["ethanol"],
            "mol": [mol]
        }).cast({"mol": oeplr.MoleculeType})

        html = render_polars_dataframe(df)

        assert isinstance(html, str)
        assert "<table" in html
        assert "ethanol" in html
        # Should contain SVG or PNG image data
        assert "<svg" in html or "data:image/png" in html

    def test_render_empty_dataframe(self):
        """Empty DataFrame should render without error."""
        from cnotebook.polars_ext import render_polars_dataframe

        df = pl.DataFrame({"name": [], "mol": []}).cast({"mol": oeplr.MoleculeType})

        html = render_polars_dataframe(df)
        assert isinstance(html, str)
        assert "<table" in html

    def test_render_preserves_original_dataframe(self):
        """Rendering should not modify the original DataFrame."""
        from cnotebook.polars_ext import render_polars_dataframe

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CCO")
        mol.SetTitle("original")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})

        _ = render_polars_dataframe(df)

        # Original should be unchanged
        assert df["mol"][0].GetTitle() == "original"
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsDataFrameRendering -v`

Expected: FAIL (render returns basic HTML, not molecule images)

**Step 3: Implement molecule column rendering**

Update `render_polars_dataframe` in `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`:

```python
def create_mol_formatter(*, ctx: CNotebookContext) -> typing.Callable[[oechem.OEMolBase], str]:
    """Closure that creates a function that renders an OEMol to HTML."""
    def _oemol_to_html(mol: oechem.OEMolBase):
        if isinstance(mol, oechem.OEMolBase):
            if mol.IsValid():
                disp = oemol_to_disp(mol, ctx=ctx)
                if ctx.callbacks is not None:
                    for callback in ctx.callbacks:
                        callback(disp)
                return oedisp_to_html(disp)
            elif mol.NumAtoms() == 0:
                return render_empty_molecule(ctx=ctx)
            else:
                return render_invalid_molecule(ctx=ctx)
        return str(mol)
    return _oemol_to_html


@pass_cnotebook_context
def create_disp_formatter(
        *,
        callbacks: list[typing.Callable[[oedepict.OE2DMolDisplay], None]] | None = None,
        ctx: CNotebookContext
) -> typing.Callable[[oedepict.OE2DMolDisplay], str]:
    """Closure that creates a function that renders an OE2DMolDisplay to HTML."""
    def _oedisp_to_html(disp: oedepict.OE2DMolDisplay) -> str:
        if isinstance(disp, oedepict.OE2DMolDisplay) and disp.IsValid():
            disp_to_render = oedepict.OE2DMolDisplay(disp)
            if callbacks is not None:
                for callback in callbacks:
                    callback(disp_to_render)
            return oedisp_to_html(disp_to_render, ctx=ctx)
        return str(disp)
    return _oedisp_to_html


def escape_formatter(obj: typing.Any) -> str:
    return escape_brackets(str(obj))


def render_polars_dataframe(
        df: pl.DataFrame,
        formatters: dict | None = None,
        col_space: dict[str, float | int] | None = None,
        **kwargs
) -> str:
    """Render a Polars DataFrame with molecules."""
    formatters = formatters or {}
    col_space = col_space or {}

    # Detect molecule and display columns, capture metadata
    molecule_columns = set()
    display_columns = set()
    original_metadata = {}

    for col in df.columns:
        dtype = df.schema[col]
        if dtype == oeplr.MoleculeType:
            molecule_columns.add(col)
            if hasattr(df[col], 'chem') and hasattr(df[col].chem, 'metadata'):
                original_metadata[col] = df[col].chem.metadata.copy()
        elif dtype == oeplr.DisplayType:
            display_columns.add(col)
            if hasattr(df[col], 'chem') and hasattr(df[col].chem, 'metadata'):
                original_metadata[col] = df[col].chem.metadata.copy()

    # Deep copy molecule columns
    if molecule_columns:
        for col in molecule_columns:
            if hasattr(df[col], 'chem') and hasattr(df[col].chem, 'deepcopy'):
                new_col = df[col].chem.deepcopy()
                df = df.with_columns(new_col.alias(col))
                if col in original_metadata:
                    df[col].chem.metadata.update(original_metadata[col])

    # Build formatters for molecule columns
    for col in molecule_columns:
        if col not in formatters:
            ctx = get_series_context(
                df[col].chem.metadata if hasattr(df[col], 'chem') else {}
            )
            formatters[col] = create_mol_formatter(ctx=ctx)
            col_space[col] = float(ctx.width)

    # Build formatters for display columns
    for col in display_columns:
        if col not in formatters:
            ctx = get_series_context(
                df[col].chem.metadata if hasattr(df[col], 'chem') else {}
            )
            formatters[col] = create_disp_formatter(ctx=ctx)
            # Get width from first display if available
            col_data = df[col].to_list()
            if col_data:
                widths = [d.GetWidth() for d in col_data if isinstance(d, oedepict.OE2DMolDisplay)]
                col_space[col] = max(widths) if widths else 0

    # Escape other columns
    for col in df.columns:
        if col not in molecule_columns and col not in display_columns:
            if col not in formatters:
                formatters[col] = escape_formatter

    # Build HTML table manually
    html_parts = ['<table border="1" class="dataframe">']

    # Header
    html_parts.append('<thead><tr>')
    for col in df.columns:
        width_style = f' style="min-width: {col_space.get(col, 0)}px"' if col in col_space else ''
        html_parts.append(f'<th{width_style}>{col}</th>')
    html_parts.append('</tr></thead>')

    # Body
    html_parts.append('<tbody>')
    for row_idx in range(len(df)):
        html_parts.append('<tr>')
        for col in df.columns:
            val = df[col][row_idx]
            formatter = formatters.get(col, str)
            formatted_val = formatter(val)
            html_parts.append(f'<td>{formatted_val}</td>')
        html_parts.append('</tr>')
    html_parts.append('</tbody>')

    html_parts.append('</table>')

    return ''.join(html_parts)
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsDataFrameRendering -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: implement Polars DataFrame molecule rendering"
```

---

### Task 6: Implement Series Highlight Method

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write the failing test**

Add to `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`:

```python
class TestPolarsSeriesHighlight:
    """Test Series highlight method."""

    def test_highlight_adds_callback(self):
        """highlight() should add callback to series metadata."""
        import cnotebook.polars_ext  # Ensure monkey-patching happens

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})

        df["mol"].chem.highlight("c1ccccc1")

        ctx = df["mol"].chem.metadata.get("cnotebook")
        assert ctx is not None
        assert len(ctx.callbacks) > 0

    def test_highlight_with_color(self):
        """highlight() should accept color parameter."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})

        # Should not raise
        df["mol"].chem.highlight("c1ccccc1", color=oechem.OEColor(oechem.OERed))

        ctx = df["mol"].chem.metadata.get("cnotebook")
        assert ctx is not None
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsSeriesHighlight -v`

Expected: FAIL (highlight method doesn't exist)

**Step 3: Implement highlight method**

Add to `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`:

```python
from typing import Iterable, Literal

SMARTS_DELIMITER_RE = re.compile(r'\s*[|\r\n\t]+\s*')


def _series_highlight(
        self,
        pattern: Iterable[str] | str | oechem.OESubSearch | Iterable[oechem.OESubSearch],
        *,
        color: oechem.OEColor = oechem.OEColor(oechem.OELightBlue),
        style: int = oedepict.OEHighlightStyle_Stick,
        ref: oechem.OESubSearch | oechem.OEMCSSearch | oechem.OEQMol | Literal["first"] | oechem.OEMolBase | None = None,
        method: Literal["ss", "substructure", "mcss", "fp", "fingerprint"] | None = None
) -> None:
    """
    Highlight chemical features in a structure.

    :param pattern: Pattern(s) to highlight (SMARTS string or OESubSearch)
    :param color: Highlight color
    :param style: Highlight style
    :param ref: Optional reference for alignment
    :param method: Optional alignment method
    """
    if self._series.dtype != oeplr.MoleculeType:
        raise TypeError(
            "highlight only works on molecule columns (oepolars.MoleculeType). If this column has "
            "molecules, convert to a molecule column first."
        )

    # Get/create series context
    ctx = get_series_context(self.metadata, save=True)

    # Handle different pattern types
    if isinstance(pattern, (str, oechem.OESubSearch, oechem.OEMCSSearch, oechem.OEQMol)):
        ctx.add_callback(
            create_structure_highlighter(query=pattern, color=color, style=style)
        )
    elif isinstance(pattern, Iterable):
        for element in pattern:
            if isinstance(element, (str, oechem.OESubSearch, oechem.OEMCSSearch, oechem.OEQMol)):
                ctx.add_callback(
                    create_structure_highlighter(query=element, color=color, style=style)
                )
            else:
                raise TypeError(f'Do not know how to add molecule highlight for type {type(element).__name__}')
    else:
        raise TypeError(f'Do not know how to add molecule highlight for type {type(pattern).__name__}')

    # Handle alignment
    if ref is not None:
        self.align_depictions(ref=ref, method=method)


# At end of file, monkey-patch onto OEPolars accessor
from oepolars.namespaces.series import OESeriesNamespace
OESeriesNamespace.highlight = _series_highlight
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsSeriesHighlight -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: implement Series.chem.highlight() for Polars"
```

---

### Task 7: Implement Remaining Series Methods

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write failing tests**

Add to test file:

```python
class TestPolarsSeriesMethods:
    """Test remaining Series accessor methods."""

    def test_reset_depictions(self):
        """reset_depictions() should clear callbacks."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})
        df["mol"].chem.highlight("c1ccccc1")
        df["mol"].chem.reset_depictions()

        ctx = df["mol"].chem.metadata.get("cnotebook")
        assert ctx is None or len(getattr(ctx, 'callbacks', [])) == 0

    def test_align_depictions(self):
        """align_depictions() should not raise."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})

        # Should not raise
        df["mol"].chem.align_depictions("first")

    def test_recalculate_depiction_coordinates(self):
        """recalculate_depiction_coordinates() should not raise."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})

        # Should not raise
        df["mol"].chem.recalculate_depiction_coordinates()
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsSeriesMethods -v`

Expected: FAIL

**Step 3: Implement methods**

Add to `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`:

```python
def _series_reset_depictions(self) -> None:
    """Reset depiction callbacks for a molecule series."""
    if hasattr(self, 'metadata'):
        _ = self.metadata.pop("cnotebook", None)


def _series_recalculate_depiction_coordinates(
        self,
        *,
        clear_coords: bool = True,
        add_depiction_hydrogens: bool = True,
        perceive_bond_stereo: bool = True,
        suppress_explicit_hydrogens: bool = True,
        orientation: int = oedepict.OEDepictOrientation_Default
) -> None:
    """Recalculate the depictions for a molecule series."""
    if self._series.dtype != oeplr.MoleculeType:
        raise TypeError(
            "recalculate_depiction_coordinates only works on molecule columns."
        )

    opts = oedepict.OEPrepareDepictionOptions()
    opts.SetClearCoords(clear_coords)
    opts.SetAddDepictionHydrogens(add_depiction_hydrogens)

    for mol in self._series.to_list():
        if isinstance(mol, oechem.OEMolBase):
            oedepict.OEPrepareDepiction(mol, opts)


def _series_align_depictions(
        self,
        ref: oechem.OESubSearch | oechem.OEMCSSearch | oechem.OEMolBase | oechem.OEQMol | Literal["first"],
        method: Literal["substructure", "ss", "mcss", "fp", "fingerprint"] | None = None,
        **kwargs
) -> None:
    """Align the 2D coordinates of molecules."""
    if self._series.dtype != oeplr.MoleculeType:
        raise TypeError(
            "align_depictions only works on molecule columns."
        )

    mols = self._series.to_list()

    if isinstance(ref, str) and ref == "first":
        for mol in mols:
            if mol is not None and mol.IsValid():
                ref = mol.CreateCopy()
                break
        else:
            log.warning("No valid molecule found in series for depiction alignment")
            return

    # Suppress alignment warnings
    level = oechem.OEThrow.GetLevel()
    oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Error)

    try:
        aligner = create_aligner(ref=ref, method=method)
        for mol in mols:
            _ = aligner(mol)
    except Exception:
        pass
    finally:
        oechem.OEThrow.SetLevel(level)


# Monkey-patch
OESeriesNamespace.reset_depictions = _series_reset_depictions
OESeriesNamespace.recalculate_depiction_coordinates = _series_recalculate_depiction_coordinates
OESeriesNamespace.align_depictions = _series_align_depictions
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsSeriesMethods -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: implement Series reset/align/recalculate methods for Polars"
```

---

### Task 8: Implement DataFrame Accessor Methods

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write failing tests**

Add to test file:

```python
class TestPolarsDataFrameMethods:
    """Test DataFrame accessor methods."""

    def test_highlight_using_column(self):
        """highlight_using_column() should create display column."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({
            "mol": [mol],
            "pattern": ["c1ccccc1"]
        }).cast({"mol": oeplr.MoleculeType})

        result = df.chem.highlight_using_column("mol", "pattern")

        assert "highlighted_substructures" in result.columns
        assert result.schema["highlighted_substructures"] == oeplr.DisplayType

    def test_reset_depictions_dataframe(self):
        """DataFrame reset_depictions() should reset all molecule columns."""
        import cnotebook.polars_ext

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1")

        df = pl.DataFrame({"mol": [mol]}).cast({"mol": oeplr.MoleculeType})
        df["mol"].chem.highlight("c1ccccc1")

        df.chem.reset_depictions()

        ctx = df["mol"].chem.metadata.get("cnotebook")
        assert ctx is None or len(getattr(ctx, 'callbacks', [])) == 0
```

**Step 2: Run tests**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsDataFrameMethods -v`

Expected: FAIL

**Step 3: Implement DataFrame methods**

Add to `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`:

```python
def _dataframe_reset_depictions(self, *, molecule_columns: str | Iterable[str] | None = None) -> None:
    """Reset depiction callbacks for one or more columns."""
    columns = set()
    if molecule_columns is None:
        columns.update(self._df.columns)
    elif isinstance(molecule_columns, str):
        columns.add(molecule_columns)
    else:
        columns.update(molecule_columns)

    for col in columns:
        if col in self._df.columns and self._df.schema[col] == oeplr.MoleculeType:
            self._df[col].chem.reset_depictions()


def _dataframe_recalculate_depiction_coordinates(
        self,
        *,
        molecule_columns: str | Iterable[str] | None = None,
        clear_coords: bool = True,
        add_depiction_hydrogens: bool = True,
        perceive_bond_stereo: bool = True,
        suppress_explicit_hydrogens: bool = True,
        orientation: int = oedepict.OEDepictOrientation_Default
) -> None:
    """Recalculate depictions for molecule columns."""
    if molecule_columns is None:
        molecule_columns = {col for col in self._df.columns
                          if self._df.schema[col] == oeplr.MoleculeType}
    elif isinstance(molecule_columns, str):
        molecule_columns = {molecule_columns}
    else:
        molecule_columns = set(molecule_columns)

    for col in molecule_columns:
        if col in self._df.columns and self._df.schema[col] == oeplr.MoleculeType:
            self._df[col].chem.recalculate_depiction_coordinates(
                clear_coords=clear_coords,
                add_depiction_hydrogens=add_depiction_hydrogens,
                perceive_bond_stereo=perceive_bond_stereo,
                suppress_explicit_hydrogens=suppress_explicit_hydrogens,
                orientation=orientation
            )


def _dataframe_highlight_using_column(
        self,
        molecule_column: str,
        pattern_column: str,
        *,
        highlighted_column: str = "highlighted_substructures",
        ref: oechem.OESubSearch | oechem.OEMCSSearch | oechem.OEMolBase | None = None,
        inplace: bool = False
) -> pl.DataFrame:
    """Highlight molecules based on patterns in another column."""
    df = self._df if inplace else self._df.clone()

    if molecule_column not in df.columns:
        raise KeyError(f'{molecule_column} not found in DataFrame')

    if df.schema[molecule_column] != oeplr.MoleculeType:
        raise TypeError(f'{molecule_column} is not a MoleculeType column')

    if pattern_column not in df.columns:
        raise KeyError(f'{pattern_column} not found in DataFrame')

    ctx = get_series_context(
        df[molecule_column].chem.metadata if hasattr(df[molecule_column], 'chem') else {}
    )

    displays = []
    for row_idx in range(len(df)):
        mol = df[molecule_column][row_idx]
        patterns = df[pattern_column][row_idx]

        if isinstance(mol, oechem.OEMolBase):
            disp = oemol_to_disp(mol, ctx=ctx)

            # Parse patterns
            substructures = []
            if isinstance(patterns, str):
                for pattern in re.split(SMARTS_DELIMITER_RE, patterns):
                    ss = oechem.OESubSearch(pattern)
                    if ss.IsValid():
                        substructures.append(ss)

            # Apply highlights
            highlight = oedepict.OEHighlightOverlayByBallAndStick(oechem.OEGetLightColors())
            for ss in substructures:
                oedepict.OEAddHighlightOverlay(disp, highlight, ss.Match(mol, True))

            displays.append(disp)
        else:
            displays.append(None)

    # Add display column
    df = df.with_columns(
        pl.Series(highlighted_column, displays, dtype=oeplr.DisplayType)
    )

    return df


# Monkey-patch DataFrame accessor
from oepolars.namespaces.dataframe import OEDataFrameNamespace
OEDataFrameNamespace.reset_depictions = _dataframe_reset_depictions
OEDataFrameNamespace.recalculate_depiction_coordinates = _dataframe_recalculate_depiction_coordinates
OEDataFrameNamespace.highlight_using_column = _dataframe_highlight_using_column
```

**Step 4: Run tests**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsDataFrameMethods -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: implement DataFrame accessor methods for Polars"
```

---

### Task 9: Implement Fingerprint Similarity

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/polars_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_polars_ext.py`

**Step 1: Write failing test**

```python
class TestPolarsFingerprintSimilarity:
    """Test fingerprint similarity visualization."""

    def test_fingerprint_similarity_creates_columns(self):
        """fingerprint_similarity() should create tanimoto and display columns."""
        import cnotebook.polars_ext

        mol1 = oechem.OEMol()
        oechem.OESmilesToMol(mol1, "c1ccccc1")
        mol2 = oechem.OEMol()
        oechem.OESmilesToMol(mol2, "c1ccc(O)cc1")

        df = pl.DataFrame({"mol": [mol1, mol2]}).cast({"mol": oeplr.MoleculeType})

        result = df.chem.fingerprint_similarity("mol", mol1)

        assert "fingerprint_tanimoto" in result.columns
        assert "reference_similarity" in result.columns
        assert "target_similarity" in result.columns
```

**Step 2: Run test**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_polars_ext.py::TestPolarsFingerprintSimilarity -v`

Expected: FAIL

**Step 3: Implement fingerprint_similarity**

Copy and adapt the `_dataframe_fingerprint_similarity` function from pandas_ext.py, adjusting for Polars API. The implementation is similar but uses Polars DataFrame operations.

**Step 4: Run test**

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/polars_ext.py tests/test_polars_ext.py
git commit -m "feat: implement fingerprint_similarity for Polars"
```

---

## Phase 3: CNotebook Integration

### Task 10: Refactor __init__.py for Auto-Detection

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/__init__.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_detection.py`

**Step 1: Write failing test**

Create `/Users/johnss51/Development/python/cnotebook/tests/test_detection.py`:

```python
import pytest


class TestBackendDetection:
    """Test auto-detection of available backends."""

    def test_import_cnotebook_never_fails(self):
        """Importing cnotebook should never fail regardless of backends."""
        import cnotebook
        assert cnotebook is not None

    def test_pandas_available_flag(self):
        """_pandas_available flag should reflect pandas availability."""
        import cnotebook

        try:
            import pandas
            import oepandas
            assert cnotebook._pandas_available is True
        except ImportError:
            assert cnotebook._pandas_available is False

    def test_polars_available_flag(self):
        """_polars_available flag should reflect polars availability."""
        import cnotebook

        try:
            import polars
            import oepolars
            assert cnotebook._polars_available is True
        except ImportError:
            assert cnotebook._polars_available is False
```

**Step 2: Run test**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_detection.py -v`

Expected: FAIL

**Step 3: Refactor __init__.py**

Update `/Users/johnss51/Development/python/cnotebook/cnotebook/__init__.py`:

```python
"""
CNotebook - Ergonomic chemistry visualization in notebooks.

Auto-detects available backends (Pandas/Polars) and environments (Jupyter/Marimo).
Only requires openeye-toolkits; all other dependencies are optional.
"""
import logging
from openeye import oechem, oedepict  # Required

from .render import render_molecule_grid
from .context import cnotebook_context

__version__ = '2.0.0'

log = logging.getLogger("cnotebook")

# Detection flags
_pandas_available = False
_polars_available = False
_ipython_available = False
_marimo_available = False

# Detect pandas/oepandas
try:
    import pandas as pd
    import oepandas as oepd
    _pandas_available = True
except ImportError:
    pass

# Detect polars/oepolars
try:
    import polars as pl
    import oepolars as oeplr
    _polars_available = True
except ImportError:
    pass

# Detect iPython
try:
    from IPython import get_ipython
    if get_ipython() is not None:
        _ipython_available = True
except ImportError:
    pass

# Detect Marimo
try:
    import marimo
    _marimo_available = True
except ImportError:
    pass

# Register formatters based on availability
if _pandas_available and _ipython_available:
    try:
        from .pandas_ext import register_pandas_formatters
        register_pandas_formatters()
        log.debug("[cnotebook] Registered Pandas formatters for iPython")
    except Exception as e:
        log.warning(f"[cnotebook] Failed to register Pandas formatters: {e}")

if _polars_available and _ipython_available:
    try:
        from .polars_ext import register_polars_formatters
        register_polars_formatters()
        log.debug("[cnotebook] Registered Polars formatters for iPython")
    except Exception as e:
        log.warning(f"[cnotebook] Failed to register Polars formatters: {e}")

if _marimo_available:
    try:
        from .marimo_ext import register_marimo_formatters
        register_marimo_formatters()
        log.debug("[cnotebook] Registered Marimo formatters")
    except Exception as e:
        log.warning(f"[cnotebook] Failed to register Marimo formatters: {e}")

# Public API
__all__ = [
    'render_molecule_grid',
    'cnotebook_context',
    '__version__',
    '_pandas_available',
    '_polars_available',
    '_ipython_available',
    '_marimo_available',
]
```

**Step 4: Run test**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_detection.py -v`

Expected: PASS

**Step 5: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/__init__.py tests/test_detection.py
git commit -m "refactor: auto-detect backends in __init__.py"
```

---

### Task 11: Update marimo_ext.py for Polars

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/cnotebook/marimo_ext.py`
- Test: `/Users/johnss51/Development/python/cnotebook/tests/test_marimo_ext.py`

**Step 1: Write failing test**

Add test for Polars DataFrame detection in Marimo.

**Step 2: Implement Polars detection in marimo_ext.py**

Update the formatter registration to handle both Pandas and Polars DataFrames.

**Step 3: Run test**

**Step 4: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/marimo_ext.py tests/test_marimo_ext.py
git commit -m "feat: add Polars DataFrame support to Marimo"
```

---

### Task 12: Update requirements.txt

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/requirements.txt`

**Step 1: Update requirements**

```txt
# Only true requirement
openeye-toolkits>=2025.2.1
```

**Step 2: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add requirements.txt
git commit -m "refactor: make pandas/polars optional dependencies"
```

---

### Task 13: Update README.md

**Files:**
- Modify: `/Users/johnss51/Development/python/cnotebook/README.md`

Document Polars support, installation options, and usage examples.

**Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add README.md
git commit -m "docs: add Polars support documentation"
```

---

### Task 14: Create Demo Notebooks

**Files:**
- Create: `/Users/johnss51/Development/python/cnotebook/demos/polars_jupyter_demo.ipynb`
- Create: `/Users/johnss51/Development/python/cnotebook/demos/polars_marimo_demo.py`

Create demo notebooks showing Polars usage with all features.

**Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add demos/polars_jupyter_demo.ipynb demos/polars_marimo_demo.py
git commit -m "docs: add Polars demo notebooks"
```

---

## Summary

| Phase | Tasks | Description |
|-------|-------|-------------|
| 1 | 1-3 | OEPolars metadata support |
| 2 | 4-9 | CNotebook polars_ext.py implementation |
| 3 | 10-14 | Integration, docs, demos |

**Total Tasks:** 14
**Estimated Steps:** ~70 individual steps (5 per task average)
