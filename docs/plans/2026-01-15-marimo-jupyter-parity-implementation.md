# Marimo-Jupyter Feature Parity Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Achieve full feature parity between Marimo and Jupyter environments by moving `render_molecule_grid()` to a shared module and investigating SVG support.

**Architecture:** Move the `render_molecule_grid()` function from `ipython_ext.py` to `render.py` (shared module). Update imports for backward compatibility. Investigate and potentially enable SVG support in Marimo.

**Tech Stack:** Python, OpenEye Toolkits, pytest, Marimo, IPython

---

## Task 1: Add Tests for `render_molecule_grid` in `render.py`

**Files:**
- Create: `tests/test_render_molecule_grid.py`

**Step 1: Write the failing test for import from render.py**

```python
# tests/test_render_molecule_grid.py
import pytest
from openeye import oechem, oedepict


class TestRenderMoleculeGridInRender:
    """Test that render_molecule_grid is available from render.py"""

    def test_import_from_render_module(self):
        """Test render_molecule_grid can be imported from render.py"""
        from cnotebook.render import render_molecule_grid
        assert callable(render_molecule_grid)

    def test_basic_grid_rendering(self):
        """Test basic molecule grid rendering from render module"""
        from cnotebook.render import render_molecule_grid

        mol1 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol1, "CCO")
        mol2 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol2, "CCC")

        result = render_molecule_grid([mol1, mol2])

        assert isinstance(result, oedepict.OEImage)
        assert result.GetWidth() > 0
        assert result.GetHeight() > 0

    def test_grid_with_smarts_highlighting(self):
        """Test grid rendering with SMARTS highlighting"""
        from cnotebook.render import render_molecule_grid

        mol1 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol1, "CCO")

        result = render_molecule_grid([mol1], smarts="[OH]")

        assert isinstance(result, oedepict.OEImage)
        assert result.GetWidth() > 0

    def test_grid_with_alignment(self):
        """Test grid rendering with alignment"""
        from cnotebook.render import render_molecule_grid

        mol1 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol1, "c1ccccc1")
        mol2 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol2, "c1ccc(O)cc1")

        result = render_molecule_grid([mol1, mol2], align=True)

        assert isinstance(result, oedepict.OEImage)
        assert result.GetWidth() > 0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_render_molecule_grid.py -v`
Expected: FAIL with "cannot import name 'render_molecule_grid' from 'cnotebook.render'"

**Step 3: Commit the failing test**

```bash
git add tests/test_render_molecule_grid.py
git commit -m "test: add failing tests for render_molecule_grid in render.py"
```

---

## Task 2: Move `render_molecule_grid` to `render.py`

**Files:**
- Modify: `cnotebook/render.py`

**Step 1: Add required imports to render.py**

Add these imports at the top of `cnotebook/render.py` after line 4:

```python
from typing import Literal
from math import floor, ceil
from collections.abc import Iterable, Sequence
```

**Step 2: Add the render_molecule_grid function to render.py**

Add this function at the end of `cnotebook/render.py` (after `oeimage_to_html`):

```python
@pass_cnotebook_context
def render_molecule_grid(
        mols: Sequence[oechem.OEMolBase],
        nrows: int | None = None,
        ncols: int | None = None,
        max_width: int = 1280,
        max_columns: int = 100,
        min_width: int | None = None,
        min_height: int | None = None,
        align: oechem.OEMolBase | Literal["first"] | None = None,
        smarts: str | Iterable[str] | oechem.OESubSearch | Iterable[oechem.OESubSearch] | None = None,
        color: oechem.OEColor = oechem.OEColor(oechem.OELightBlue),
        style: int = oedepict.OEHighlightStyle_Stick,
        scale: float = 1.0,
        *,
        ctx: CNotebookContext
) -> oedepict.OEImage:
    """
    Convenience function to render a molecule grid
    :param ctx: Current OpenEye rendering context
    :param mols: Iterable of OpenEye molecules
    :param nrows: Number of rows to display in the grid
    :param ncols: Number of columns to display in the grid
    :param max_width: Maximum width of the image
    :param max_columns: Maximum number of columns (if ncols is being automatically calculated)
    :param min_width: Minimum image width (prevents tiny images)
    :param min_height: Minimum image height (prevents tiny images)
    :param align: Alignment to the first molecule, or to a reference molecule
    :param smarts: SMARTS substructure highlighting
    :param color: SMARTS highlighting color
    :param style: SMARTS highlighting style
    :param scale: Image scale in the 2D grid
    :return: Image of the molecule grid
    """
    from .helpers import create_structure_highlighter

    # Re-scale the images
    ctx.display_options.SetScale(ctx.display_options.GetScale() * scale)

    # ---------------------------------------------------------------
    # Input validation
    # ---------------------------------------------------------------

    # Handle single molecules
    if isinstance(mols, oechem.OEMolBase):
        mols = [mols]

    # Make a copy of the molecules (so we do not modify them)
    # We can use OEGraphMol here because we don't care about conformers
    # Filter out None values first
    mols = [oechem.OEGraphMol(mol) for mol in mols if mol is not None]

    if len(mols) == 0:
        log.warning("No molecules or display objects to render into a grid")
        # Return a minimal 1x1 image instead of 0x0 to avoid OpenEye bug
        return oedepict.OEImage(1, 1)

    # Get the subset of molecules that will actually be displayed
    valid = []

    for idx, mol in enumerate(mols):
        if mol is not None:
            if isinstance(mol, oechem.OEMolBase):
                if mol.IsValid():
                    valid.append(mol)
                else:
                    log.warning(f'Molecule at index {idx} is not valid')

            else:
                log.warning(f'Object at index is not a molecule but type {type(mol).__name__}')

    if len(valid) == 0:
        log.warning("No valid molecules or display objects to render into a grid")
        # Return a minimal 1x1 image instead of 0x0 to avoid OpenEye bug
        return oedepict.OEImage(1, 1)

    # ---------------------------------------------------------------
    # For highlighting SMARTS
    # ---------------------------------------------------------------

    highlighers = None

    if smarts is not None:
        highlighers = []
        # Case: Single pattern
        if isinstance(smarts, (str, oechem.OESubSearch)):
            highlighers.append(
                create_structure_highlighter(
                    smarts,
                    color=color,
                    style=style
                )
            )

        else:
            for pattern in smarts:
                highlighers.append(
                    create_structure_highlighter(
                        pattern,
                        color=color,
                        style=style
                    )
                )

    # ---------------------------------------------------------------
    # For substructure alignment
    # ---------------------------------------------------------------

    align_mcss = None

    if align is not None:

        # If we are doing an alignment
        if isinstance(align, bool) and align:
            align_ref = mols[0]

        elif isinstance(align, oechem.OEMolBase):
            align_ref = align

        else:
            raise TypeError(f'Cannot initialize MCSS alignment reference from type {type(align).__name__}')

        # Set up the MCSS
        align_mcss = oechem.OEMCSSearch(oechem.OEMCSType_Approximate)
        align_mcss.Init(align_ref, oechem.OEExprOpts_DefaultAtoms, oechem.OEExprOpts_DefaultBonds)

    # ---------------------------------------------------------------
    # Create the display objects for each molecule
    # ---------------------------------------------------------------

    displays = []
    max_disp_width = float('-inf')
    max_disp_height = float('-inf')

    for mol in valid:
        if align_mcss is not None:
            oedepict.OEPrepareAlignedDepiction(mol, align_mcss)
        else:
            oedepict.OEPrepareDepiction(mol)

        # Create the display object
        disp = ctx.create_molecule_display(mol, min_width=min_width, min_height=min_height)

        # Highlight SMARTS patterns
        if highlighers is not None:
            for highlight in highlighers:
                highlight(disp)

        displays.append(disp)

        if disp.GetWidth() > max_disp_width:
            max_disp_width = disp.GetWidth()

        if disp.GetHeight() > max_disp_height:
            max_disp_height = disp.GetHeight()

    # ---------------------------------------------------------------
    # Figure out the geometry of the full image
    # ---------------------------------------------------------------
    # Case: We have one molecule
    if len(displays) == 1:
        ncols = 1
        nrows = 1

    # Case: We are computing based on max_width
    elif ncols is None and nrows is None:

        # Number of columns we can fit into max_width
        ncols = min(floor(max_width / max_disp_width), max_columns, len(displays))
        nrows = ceil(len(displays) / ncols)

    elif nrows is not None:
        ncols = ceil(len(displays) / nrows)

    elif ncols is not None:
        nrows = ceil(len(displays) / ncols)

    else:
        raise RuntimeError("Cannot determine number of rows and columns in molecule grid")

    # Image width and height
    width = max_disp_width * ncols
    height = max_disp_height * nrows

    image = oedepict.OEImage(width, height)
    grid = oedepict.OEImageGrid(image, nrows, ncols)

    # Render the molecules
    for disp, cell in zip(displays, grid.GetCells()):
        oedepict.OERenderMolecule(cell, disp)

    return image
```

**Step 3: Run tests to verify they pass**

Run: `pytest tests/test_render_molecule_grid.py -v`
Expected: PASS (all 4 tests)

**Step 4: Run full test suite to check for regressions**

Run: `pytest tests/ -v`
Expected: All tests pass

**Step 5: Commit the implementation**

```bash
git add cnotebook/render.py
git commit -m "feat: move render_molecule_grid to render.py for shared access"
```

---

## Task 3: Update `ipython_ext.py` for Backward Compatibility

**Files:**
- Modify: `cnotebook/ipython_ext.py`

**Step 1: Write test to verify backward compatibility**

Add to `tests/test_ipython_ext.py`:

```python
class TestBackwardCompatibility:
    """Test backward compatibility after moving render_molecule_grid"""

    def test_import_from_ipython_ext(self):
        """Test render_molecule_grid can still be imported from ipython_ext"""
        from cnotebook.ipython_ext import render_molecule_grid
        assert callable(render_molecule_grid)

    def test_import_from_render(self):
        """Test render_molecule_grid can be imported from render"""
        from cnotebook.render import render_molecule_grid
        assert callable(render_molecule_grid)

    def test_both_imports_same_function(self):
        """Test both imports reference the same function"""
        from cnotebook.ipython_ext import render_molecule_grid as rmg_ipython
        from cnotebook.render import render_molecule_grid as rmg_render
        assert rmg_ipython is rmg_render
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ipython_ext.py::TestBackwardCompatibility -v`
Expected: FAIL (imports still work but `rmg_ipython is rmg_render` fails)

**Step 3: Update ipython_ext.py imports**

Replace lines 1-14 in `cnotebook/ipython_ext.py` with:

```python
import logging
from openeye import oechem, oedepict
from .render import (
    CNotebookContext,
    pass_cnotebook_context,
    oemol_to_html,
    oedisp_to_html,
    oeimage_to_html,
    render_molecule_grid  # Re-export for backward compatibility
)

# Only register iPython formatters if that is present
try:
    # noinspection PyProtectedMember,PyPackageRequirements
    from IPython import get_ipython
    ipython_present = True
except ModuleNotFoundError:
    ipython_present = False

log = logging.getLogger("cnotebook")
```

**Step 4: Remove the render_molecule_grid function from ipython_ext.py**

Delete lines 26-216 (the entire `render_molecule_grid` function and its decorator).

**Step 5: Run tests to verify backward compatibility**

Run: `pytest tests/test_ipython_ext.py -v`
Expected: PASS

**Step 6: Commit the changes**

```bash
git add cnotebook/ipython_ext.py tests/test_ipython_ext.py
git commit -m "refactor: re-export render_molecule_grid from ipython_ext for backward compatibility"
```

---

## Task 4: Update `__init__.py` Import Path

**Files:**
- Modify: `cnotebook/__init__.py`

**Step 1: Write test for __init__.py import**

Add to `tests/test_init.py`:

```python
class TestRenderMoleculeGridImport:
    """Test render_molecule_grid import from package root"""

    def test_import_from_package(self):
        """Test render_molecule_grid can be imported from cnotebook"""
        from cnotebook import render_molecule_grid
        assert callable(render_molecule_grid)

    def test_import_comes_from_render(self):
        """Test the import comes from render module"""
        from cnotebook import render_molecule_grid as rmg_pkg
        from cnotebook.render import render_molecule_grid as rmg_render
        assert rmg_pkg is rmg_render
```

**Step 2: Run test (should already pass since ipython_ext re-exports)**

Run: `pytest tests/test_init.py::TestRenderMoleculeGridImport -v`
Expected: PASS (already works via ipython_ext re-export)

**Step 3: Update __init__.py to import from render.py directly**

Change line 4-7 in `cnotebook/__init__.py` from:

```python
from .ipython_ext import (
    register_ipython_formatters as _register_ipython_formatters,
    render_molecule_grid
)
```

To:

```python
from .ipython_ext import register_ipython_formatters as _register_ipython_formatters
from .render import render_molecule_grid
```

**Step 4: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests pass

**Step 5: Commit the changes**

```bash
git add cnotebook/__init__.py tests/test_init.py
git commit -m "refactor: import render_molecule_grid from render.py in __init__.py"
```

---

## Task 5: Add Tests for Grid Rendering in Marimo Context

**Files:**
- Modify: `tests/test_marimo_ext.py`

**Step 1: Write tests for grid rendering in Marimo**

Add to `tests/test_marimo_ext.py`:

```python
class TestRenderMoleculeGridMarimo:
    """Test render_molecule_grid works in Marimo context via OEImage._mime_"""

    def test_grid_returns_oeimage(self):
        """Test that render_molecule_grid returns OEImage which has _mime_ handler"""
        from cnotebook.render import render_molecule_grid
        from openeye import oedepict

        mol1 = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol1, "CCO")

        result = render_molecule_grid([mol1])

        # Result should be OEImage
        assert isinstance(result, oedepict.OEImage)
        # OEImage should have __mime__ attribute (set by marimo_ext)
        assert hasattr(oedepict.OEImage, '__mime__')

    @patch('cnotebook.marimo_ext.oeimage_to_html')
    @patch('cnotebook.marimo_ext.cnotebook_context')
    def test_oeimage_mime_renders_grid(self, mock_context_var, mock_oeimage_to_html):
        """Test that OEImage.__mime__ renders grid output correctly"""
        mock_ctx = MagicMock()
        mock_context_var.get.return_value = mock_ctx
        mock_ctx.copy.return_value = mock_ctx
        mock_oeimage_to_html.return_value = '<img>grid</img>'

        mock_image = MagicMock(spec=oedepict.OEImage)

        mime_type, html_content = cnotebook.marimo_ext._display_image(mock_image)

        assert mime_type == "text/html"
        assert html_content == '<img>grid</img>'
        assert mock_ctx.image_format == "png"

    def test_grid_with_multiple_molecules_for_marimo(self):
        """Test grid with multiple molecules returns valid OEImage for Marimo"""
        from cnotebook.render import render_molecule_grid
        from openeye import oedepict

        mols = []
        for smiles in ["CCO", "CCC", "CCCC", "c1ccccc1"]:
            mol = oechem.OEGraphMol()
            oechem.OESmilesToMol(mol, smiles)
            mols.append(mol)

        result = render_molecule_grid(mols, ncols=2)

        assert isinstance(result, oedepict.OEImage)
        assert result.GetWidth() > 0
        assert result.GetHeight() > 0
```

**Step 2: Run the new tests**

Run: `pytest tests/test_marimo_ext.py::TestRenderMoleculeGridMarimo -v`
Expected: PASS

**Step 3: Commit the tests**

```bash
git add tests/test_marimo_ext.py
git commit -m "test: add tests for render_molecule_grid in Marimo context"
```

---

## Task 6: Investigate SVG Support in Marimo

**Files:**
- Create: `tests/test_marimo_svg_support.py`

**Step 1: Write investigation tests for SVG support**

```python
# tests/test_marimo_svg_support.py
import pytest
from unittest.mock import MagicMock, patch
from openeye import oechem


class TestMarimoSVGSupport:
    """Tests to investigate SVG support in Marimo"""

    @patch('cnotebook.marimo_ext.oemol_to_html')
    @patch('cnotebook.marimo_ext.cnotebook_context')
    def test_current_behavior_forces_png(self, mock_context_var, mock_oemol_to_html):
        """Document current behavior: PNG is forced for Marimo"""
        from cnotebook.marimo_ext import _display_mol

        mock_ctx = MagicMock()
        mock_ctx.image_format = "svg"  # User wants SVG
        mock_context_var.get.return_value = mock_ctx
        mock_ctx.copy.return_value = mock_ctx
        mock_oemol_to_html.return_value = '<img>mol</img>'

        mock_mol = MagicMock(spec=oechem.OEMolBase)
        _display_mol(mock_mol)

        # Current behavior: format is changed to PNG
        assert mock_ctx.image_format == "png"

    def test_svg_mime_type_in_html(self):
        """Test that SVG can be embedded in text/html MIME type"""
        # This test documents that SVG embedded in HTML should work
        # Marimo accepts text/html which can contain inline SVG
        svg_content = '<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>'
        html_with_svg = f'<div>{svg_content}</div>'

        # The content is valid HTML with embedded SVG
        assert '<svg' in html_with_svg
        assert '</svg>' in html_with_svg
```

**Step 2: Run investigation tests**

Run: `pytest tests/test_marimo_svg_support.py -v`
Expected: PASS (documenting current behavior)

**Step 3: Commit investigation tests**

```bash
git add tests/test_marimo_svg_support.py
git commit -m "test: add SVG support investigation tests for Marimo"
```

---

## Task 7: Enable SVG Support in Marimo (Optional - Based on Investigation)

**Files:**
- Modify: `cnotebook/marimo_ext.py`

**Note:** This task should only be done if manual testing confirms SVG works in Marimo. If SVG doesn't work, skip this task and document the limitation.

**Step 1: Write test for SVG support**

Add to `tests/test_marimo_svg_support.py`:

```python
class TestMarimoSVGEnabled:
    """Tests for when SVG is enabled in Marimo"""

    @patch('cnotebook.marimo_ext.oemol_to_html')
    @patch('cnotebook.marimo_ext.cnotebook_context')
    def test_svg_format_preserved(self, mock_context_var, mock_oemol_to_html):
        """Test that SVG format is preserved when user requests it"""
        from cnotebook.marimo_ext import _display_mol

        mock_ctx = MagicMock()
        mock_ctx.image_format = "svg"
        mock_context_var.get.return_value = mock_ctx
        mock_ctx.copy.return_value = mock_ctx
        mock_oemol_to_html.return_value = '<svg>mol</svg>'

        mock_mol = MagicMock(spec=oechem.OEMolBase)
        mime_type, content = _display_mol(mock_mol)

        assert mime_type == "text/html"
        # Format should NOT be changed to PNG
        assert mock_ctx.image_format == "svg"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_marimo_svg_support.py::TestMarimoSVGEnabled -v`
Expected: FAIL (currently forces PNG)

**Step 3: Update marimo_ext.py to allow SVG**

Replace the content of `cnotebook/marimo_ext.py` with:

```python
import pandas as pd
from openeye import oechem, oedepict
from .context import cnotebook_context
from .render import oemol_to_html, oedisp_to_html, oeimage_to_html
from .pandas_ext import render_dataframe


def _display_mol(self: oechem.OEMolBase):
    ctx = cnotebook_context.get().copy()
    # Allow user's image_format preference (SVG or PNG)
    return "text/html", oemol_to_html(self, ctx=ctx)

oechem.OEMolBase._mime_ = _display_mol


def _display_display(self: oedepict.OE2DMolDisplay):
    ctx = cnotebook_context.get().copy()
    # Allow user's image_format preference (SVG or PNG)
    return "text/html", oedisp_to_html(self, ctx=ctx)

oedepict.OE2DMolDisplay.__mime__ = _display_display


def _display_image(self: oedepict.OEImage):
    ctx = cnotebook_context.get().copy()
    # Allow user's image_format preference (SVG or PNG)
    return "text/html", oeimage_to_html(self, ctx=ctx)

oedepict.OEImage.__mime__ = _display_image


def display_dataframe(self: pd.DataFrame):
    ctx = cnotebook_context.get().copy()
    return render_dataframe(df=self, formatters=None, col_space=None)

pd.DataFrame.__mime__ = display_dataframe
```

**Step 4: Run tests**

Run: `pytest tests/test_marimo_svg_support.py -v`
Expected: PASS

**Step 5: Update existing tests that expect PNG forcing**

Update `tests/test_marimo_ext.py` - remove or modify tests that assert PNG is forced.

**Step 6: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests pass

**Step 7: Commit the changes**

```bash
git add cnotebook/marimo_ext.py tests/test_marimo_ext.py tests/test_marimo_svg_support.py
git commit -m "feat: enable SVG support in Marimo by respecting user's image_format preference"
```

---

## Task 8: Add Parity Tests

**Files:**
- Create: `tests/test_parity.py`

**Step 1: Write parity tests**

```python
# tests/test_parity.py
"""
Tests to verify feature parity between Jupyter and Marimo environments.
"""
import pytest
from unittest.mock import MagicMock, patch
from openeye import oechem, oedepict


class TestFeatureParity:
    """Tests verifying identical functionality in both environments"""

    def test_render_molecule_grid_available_both_envs(self):
        """Test render_molecule_grid is available for both environments"""
        # Can import from shared render module
        from cnotebook.render import render_molecule_grid
        assert callable(render_molecule_grid)

        # Can import from ipython_ext (backward compatibility)
        from cnotebook.ipython_ext import render_molecule_grid
        assert callable(render_molecule_grid)

        # Can import from package root
        from cnotebook import render_molecule_grid
        assert callable(render_molecule_grid)

    def test_oeimage_has_mime_handler(self):
        """Test OEImage has MIME handler for Marimo after import"""
        import cnotebook.marimo_ext
        assert hasattr(oedepict.OEImage, '__mime__')

    def test_oemolbase_has_mime_handler(self):
        """Test OEMolBase has MIME handler for Marimo after import"""
        import cnotebook.marimo_ext
        assert hasattr(oechem.OEMolBase, '_mime_')

    def test_display_has_mime_handler(self):
        """Test OE2DMolDisplay has MIME handler for Marimo after import"""
        import cnotebook.marimo_ext
        assert hasattr(oedepict.OE2DMolDisplay, '__mime__')

    def test_grid_output_compatible_with_both(self):
        """Test grid output (OEImage) works in both environments"""
        from cnotebook.render import render_molecule_grid

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCO")

        result = render_molecule_grid([mol])

        # Returns OEImage - which has formatters in both environments
        assert isinstance(result, oedepict.OEImage)

        # Jupyter: uses registered HTML formatter
        # Marimo: uses __mime__ attribute
        # Both should work with OEImage


class TestSharedCodeUsage:
    """Tests verifying both environments use the same core rendering code"""

    def test_both_use_render_module(self):
        """Test both environments use functions from render.py"""
        from cnotebook.render import oemol_to_html, oedisp_to_html, oeimage_to_html

        # These are the core functions used by both environments
        assert callable(oemol_to_html)
        assert callable(oedisp_to_html)
        assert callable(oeimage_to_html)

    def test_context_shared(self):
        """Test both environments use the same context system"""
        from cnotebook.context import cnotebook_context, CNotebookContext

        ctx = cnotebook_context.get()
        assert isinstance(ctx, CNotebookContext)

    def test_helpers_shared(self):
        """Test both environments use the same helper functions"""
        from cnotebook.helpers import create_structure_highlighter

        highlighter = create_structure_highlighter("[OH]")
        assert callable(highlighter)
```

**Step 2: Run parity tests**

Run: `pytest tests/test_parity.py -v`
Expected: PASS

**Step 3: Commit parity tests**

```bash
git add tests/test_parity.py
git commit -m "test: add parity tests verifying Jupyter/Marimo feature alignment"
```

---

## Task 9: Final Validation

**Step 1: Run full test suite**

Run: `pytest tests/ -v --tb=short`
Expected: All tests pass

**Step 2: Run test coverage**

Run: `pytest tests/ --cov=cnotebook --cov-report=term-missing`
Expected: Coverage should be maintained or improved

**Step 3: Verify imports work correctly**

Run: `/Users/johnss51/Applications/miniforge3/envs/main/bin/python -c "from cnotebook import render_molecule_grid; print('Import successful')"`
Expected: "Import successful"

**Step 4: Create final commit**

```bash
git add -A
git commit -m "feat: complete Marimo-Jupyter feature parity implementation"
```

---

## Summary of Changes

| File | Change |
|------|--------|
| `cnotebook/render.py` | Added `render_molecule_grid()` function |
| `cnotebook/ipython_ext.py` | Removed function, re-exports from `render.py` |
| `cnotebook/__init__.py` | Updated import to use `render.py` directly |
| `cnotebook/marimo_ext.py` | Removed PNG forcing - respects user's image_format preference |
| `tests/test_render_molecule_grid.py` | New tests for grid in render module |
| `tests/test_marimo_ext.py` | Added grid rendering tests for Marimo, updated format tests |
| `tests/test_parity.py` | Parity verification tests |
| `tests/test_ipython_ext.py` | Backward compatibility tests |
| `tests/test_init.py` | Import path tests |
