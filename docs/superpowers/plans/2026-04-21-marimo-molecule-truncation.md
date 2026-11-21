# Marimo Molecule Image Truncation — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stop right-edge clipping of molecule images in marimo DataFrame tables, and make per-column `CNotebookContext` settings (sizing, `image_format`) actually take effect when marimo serializes those images.

**Architecture:** Two small, independent edits. (1) In `cnotebook/render.py::create_img_tag`, replace fixed-pixel `max-width:{w}px; max-height:{h}px` CSS with responsive `max-width:100%; height:auto` so images scale down inside narrow containers. (2) In `cnotebook/marimo_ext.py`, introduce a `_CtxBoundImage` wrapper that carries the per-column `CNotebookContext` with the rasterized `OEImage` through marimo's `_mime_` serialization, so `oeimage_to_html` sees the right ctx instead of the global `ContextVar`.

**Tech Stack:** Python 3.13, OpenEye (`oechem`, `oedepict`), pandas, polars, marimo, pytest. Test runner: `pytest` via `/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest`.

---

## File Structure

- Modify: `cnotebook/render.py` — change CSS emitted by `create_img_tag` (both SVG-wrapper `<div>` path and the `<img>` path). No other function signatures change.
- Modify: `cnotebook/marimo_ext.py` — add `_CtxBoundImage`; wrap returned `OEImage` in each of `_create_molecule_formatter`, `_create_display_formatter`, `_create_du_formatter`.
- Modify: `tests/test_render.py` — update three `TestCreateImgTag` assertions to match the new CSS, and update any downstream test whose assertion happens to compare against the old CSS substring.
- Modify: `tests/test_marimo_ext.py` — add tests that exercise `_CtxBoundImage` and verify per-column ctx actually drives the rendered HTML dimensions.

---

## Task 1: Update `create_img_tag` CSS to be responsive

**Files:**
- Modify: `cnotebook/render.py:14-52` (the `create_img_tag` function body)

- [ ] **Step 1: Update the failing tests first (TDD)**

Open `tests/test_render.py`. Replace the three `expected` strings in `TestCreateImgTag` so they match the new responsive CSS.

In `test_create_img_tag_svg_with_wrap` (around line 37-41), change:

```python
        expected = ('<div style=\'width:300px;max-width:300px;height:200px;max-height:200px\'>\n'
                   '\t<svg>test</svg>\n'
                   '</div>')
        assert result == expected
```

to:

```python
        expected = ('<div style=\'width:300px;max-width:100%;height:auto\'>\n'
                   '\t<svg>test</svg>\n'
                   '</div>')
        assert result == expected
```

In `test_create_img_tag_png` (around line 70-73), change:

```python
        expected = (f'<img src=\'data:image/png;base64,{expected_b64}\' '
                   'style=\'width:300px;max-width:300px;height:200px;max-height:200px\' />')
        assert result == expected
```

to:

```python
        expected = (f'<img src=\'data:image/png;base64,{expected_b64}\' '
                   'style=\'width:300px;max-width:100%;height:auto\' />')
        assert result == expected
```

In `test_create_img_tag_jpeg` (around line 86-89), change:

```python
        expected = (f'<img src=\'data:image/jpeg;base64,{expected_b64}\' '
                   'style=\'width:400px;max-width:400px;height:300px;max-height:300px\' />')
        assert result == expected
```

to:

```python
        expected = (f'<img src=\'data:image/jpeg;base64,{expected_b64}\' '
                   'style=\'width:400px;max-width:100%;height:auto\' />')
        assert result == expected
```

- [ ] **Step 2: Run the three tests to verify they fail**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_render.py::TestCreateImgTag -v
```

Expected: `test_create_img_tag_svg_with_wrap`, `test_create_img_tag_png`, `test_create_img_tag_jpeg` all FAIL with assertion errors showing the old `max-width:{w}px;...max-height:{h}px` still being emitted.
`test_create_img_tag_svg_without_wrap` should still PASS (that path does not emit CSS).

- [ ] **Step 3: Update `create_img_tag` to emit responsive CSS**

Open `cnotebook/render.py`. Replace the SVG-wrapper branch and the `<img>` return statement.

Find:

```python
    if image_mime_type == "image/svg+xml":
        if wrap_svg:
            return '<div style=\'width:{}px;max-width:{}px;height:{}px;max-height:{}px\'>\n\t{}\n</div>'.format(
                int(width),
                int(width),
                int(height),
                int(height),
                image_bytes.decode("utf-8")
            )
        else:
            return image_bytes.decode("utf-8")

    return '<img src=\'data:{};base64,{}\' style=\'width:{}px;max-width:{}px;height:{}px;max-height:{}px\' />'.format(
        image_mime_type,
        base64.b64encode(image_bytes).decode("utf-8"),
        int(width),
        int(width),
        int(height),
        int(height)
    )
```

Replace with:

```python
    if image_mime_type == "image/svg+xml":
        if wrap_svg:
            return '<div style=\'width:{}px;max-width:100%;height:auto\'>\n\t{}\n</div>'.format(
                int(width),
                image_bytes.decode("utf-8")
            )
        else:
            return image_bytes.decode("utf-8")

    return '<img src=\'data:{};base64,{}\' style=\'width:{}px;max-width:100%;height:auto\' />'.format(
        image_mime_type,
        base64.b64encode(image_bytes).decode("utf-8"),
        int(width)
    )
```

Note: `height` is no longer used in either formatted string. The parameter is retained in the signature because callers still pass it (and callers are still free to compute and pass it), but `height:auto` + preserving aspect via the pre-rendered raster/SVG makes a fixed pixel height redundant.

- [ ] **Step 4: Run the three tests to verify they pass**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_render.py::TestCreateImgTag -v
```

Expected: all four `TestCreateImgTag` tests PASS.

- [ ] **Step 5: Run the full `test_render.py` to catch any other CSS-string assertions**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_render.py -v
```

Expected: all tests PASS. If any test fails because it happened to assert on the old CSS string, update that assertion to the new CSS in the same pattern, then re-run until green. (A targeted grep is already in the plan header: the three `TestCreateImgTag` tests are the only ones identified.)

- [ ] **Step 6: Commit**

```bash
git add cnotebook/render.py tests/test_render.py
git commit -m "fix(render): emit responsive CSS so molecule images scale down in narrow containers"
```

---

## Task 2: Add `_CtxBoundImage` wrapper and route marimo formatters through it

**Files:**
- Modify: `cnotebook/marimo_ext.py:86-171` (the three `_create_*_formatter` closures and imports)
- Modify: `tests/test_marimo_ext.py` (new test class added at end of file)

- [ ] **Step 1: Write the failing test for `_CtxBoundImage`**

Append to `tests/test_marimo_ext.py`:

```python
class TestCtxBoundImage:
    """Test that marimo DataFrame formatters carry per-column ctx through to HTML serialization."""

    def test_ctx_bound_image_mime_uses_bound_ctx(self):
        """_CtxBoundImage._mime_ must call oeimage_to_html with the bound ctx, not the global ContextVar."""
        from cnotebook.marimo_ext import _CtxBoundImage
        from cnotebook.context import CNotebookContext

        # Bound ctx with an explicit width that should survive through _mime_
        bound_ctx = CNotebookContext(width=123, height=77, image_format="png")

        mock_image = MagicMock(spec=oedepict.OEImage)
        mock_image.GetWidth.return_value = 400
        mock_image.GetHeight.return_value = 300

        wrapper = _CtxBoundImage(mock_image, bound_ctx)

        with patch('cnotebook.marimo_ext.oeimage_to_html') as mock_html:
            mock_html.return_value = '<img>bound</img>'
            mime_type, content = wrapper._mime_()

        assert mime_type == "text/html"
        assert content == '<img>bound</img>'
        # The critical assertion: the bound ctx — not cnotebook_context.get() — was passed through.
        mock_html.assert_called_once_with(mock_image, ctx=bound_ctx)

    def test_molecule_formatter_returns_ctx_bound_image(self):
        """_create_molecule_formatter wraps the OEImage in a _CtxBoundImage bound to the column ctx."""
        from cnotebook.marimo_ext import _create_molecule_formatter, _CtxBoundImage
        from cnotebook.context import CNotebookContext

        col_ctx = CNotebookContext(width=150, height=150, image_format="png")
        formatter = _create_molecule_formatter(col_ctx)

        mock_mol = MagicMock(spec=oechem.OEMolBase)
        mock_mol.IsValid.return_value = True
        mock_mol.NumAtoms.return_value = 5

        with patch('cnotebook.marimo_ext.oemol_to_image') as mock_to_image, \
             patch('cnotebook.marimo_ext.oechem.OECount', return_value=5):
            mock_image = MagicMock(spec=oedepict.OEImage)
            mock_to_image.return_value = mock_image
            # No callbacks path
            col_ctx._callbacks.set([])

            result = formatter(mock_mol)

        assert isinstance(result, _CtxBoundImage)
        assert result._image is mock_image
        assert result._ctx is col_ctx

    def test_display_formatter_returns_ctx_bound_image(self):
        """_create_display_formatter wraps its rendered OEImage in a _CtxBoundImage."""
        from cnotebook.marimo_ext import _create_display_formatter, _CtxBoundImage
        from cnotebook.context import CNotebookContext

        col_ctx = CNotebookContext(width=250, height=250, image_format="png")
        formatter = _create_display_formatter(col_ctx)

        mock_disp = MagicMock(spec=oedepict.OE2DMolDisplay)
        mock_disp.IsValid.return_value = True
        mock_disp.GetWidth.return_value = 300
        mock_disp.GetHeight.return_value = 300
        col_ctx._callbacks.set([])

        with patch('cnotebook.marimo_ext.oedepict.OE2DMolDisplay', return_value=mock_disp), \
             patch('cnotebook.marimo_ext.oedepict.OEImage') as mock_oeimage_cls, \
             patch('cnotebook.marimo_ext.oedepict.OERenderMolecule'):
            mock_image = MagicMock(spec=oedepict.OEImage)
            mock_oeimage_cls.return_value = mock_image

            result = formatter(mock_disp)

        assert isinstance(result, _CtxBoundImage)
        assert result._image is mock_image
        assert result._ctx is col_ctx

    def test_du_formatter_returns_ctx_bound_image(self):
        """_create_du_formatter wraps its rendered OEImage in a _CtxBoundImage."""
        from cnotebook.marimo_ext import _create_du_formatter, _CtxBoundImage
        from cnotebook.context import CNotebookContext

        col_ctx = CNotebookContext(width=200, height=200, image_format="png")
        formatter = _create_du_formatter(col_ctx)

        mock_du = MagicMock(spec=oechem.OEDesignUnit)

        with patch('cnotebook.marimo_ext.oedu_to_image') as mock_to_image:
            mock_image = MagicMock(spec=oedepict.OEImage)
            mock_to_image.return_value = mock_image

            result = formatter(mock_du)

        assert isinstance(result, _CtxBoundImage)
        assert result._image is mock_image
        assert result._ctx is col_ctx

    def test_per_column_width_survives_through_mime(self):
        """End-to-end: a per-column ctx.width propagates into the HTML <img> width attribute."""
        from cnotebook.marimo_ext import _CtxBoundImage
        from cnotebook.context import CNotebookContext

        # Build a real small image and a real ctx with explicit width/height.
        image = oedepict.OEImage(400, 400)
        col_ctx = CNotebookContext(width=150, height=150, image_format="png")

        wrapper = _CtxBoundImage(image, col_ctx)
        mime_type, content = wrapper._mime_()

        assert mime_type == "text/html"
        # ctx.width=150 should be reflected in the CSS preferred width.
        assert "width:150px" in content
        # Responsive CSS from Task 1 should also be present.
        assert "max-width:100%" in content
        assert "height:auto" in content
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_marimo_ext.py::TestCtxBoundImage -v
```

Expected: all five tests FAIL with `ImportError: cannot import name '_CtxBoundImage' from 'cnotebook.marimo_ext'`.

- [ ] **Step 3: Add the `_CtxBoundImage` class to `cnotebook/marimo_ext.py`**

Open `cnotebook/marimo_ext.py`. Directly above the `####...` block that introduces "Formatter factories for mo.ui.table format_mapping" (around line 86, just before `def _create_molecule_formatter(ctx):`), insert:

```python
########################################################################################################################
# Context-bound image wrapper
#
# Marimo DataFrame formatters capture per-column CNotebookContext in a closure and rasterize an
# OEImage from it. When marimo serializes the cell, it invokes the image's ``_mime_`` method.
# The globally-registered ``OEImage._mime_`` hook reads ``cnotebook_context.get()`` — losing the
# per-column ctx. Wrapping the OEImage in _CtxBoundImage preserves the captured ctx across that
# boundary so ``oeimage_to_html`` sees per-column ``width``/``height``/``image_format``.
########################################################################################################################

class _CtxBoundImage:
    """Pair an ``OEImage`` with the ``CNotebookContext`` that should drive its HTML serialization.

    :param image: The rendered image.
    :param ctx: The per-column context captured from series/array metadata.
    """

    __slots__ = ("_image", "_ctx")

    def __init__(self, image: oedepict.OEImage, ctx):
        self._image = image
        self._ctx = ctx

    def _mime_(self):
        return "text/html", oeimage_to_html(self._image, ctx=self._ctx)

```

- [ ] **Step 4: Route `_create_molecule_formatter` through `_CtxBoundImage`**

Still in `cnotebook/marimo_ext.py`, find the `_create_molecule_formatter` body (around lines 86-120). The current end of the formatter closure is:

```python
        # Valid molecules with callbacks need the intermediate display step
        if mol.IsValid() and mol.NumAtoms() > 0 and ctx.callbacks:
            disp = oemol_to_disp(mol, ctx=ctx)
            for callback in ctx.callbacks:
                callback(disp)
            image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
            oedepict.OERenderMolecule(image, disp)
            return image

        # All other cases (valid without callbacks, empty, invalid)
        return oemol_to_image(mol, ctx=ctx)
```

And earlier in the same function:

```python
        # Check heavy atom count for valid molecules
        if (mol.IsValid()
                and ctx.max_heavy_atoms is not None
                and oechem.OECount(mol, oechem.OEIsHeavy()) > ctx.max_heavy_atoms):
            return oemol_to_image(mol, ctx=ctx)
```

Wrap each `return <OEImage>` in `_CtxBoundImage(..., ctx)`. Replace the three returns so the full closure ends as:

```python
        # Check heavy atom count for valid molecules
        if (mol.IsValid()
                and ctx.max_heavy_atoms is not None
                and oechem.OECount(mol, oechem.OEIsHeavy()) > ctx.max_heavy_atoms):
            return _CtxBoundImage(oemol_to_image(mol, ctx=ctx), ctx)

        # Valid molecules with callbacks need the intermediate display step
        if mol.IsValid() and mol.NumAtoms() > 0 and ctx.callbacks:
            disp = oemol_to_disp(mol, ctx=ctx)
            for callback in ctx.callbacks:
                callback(disp)
            image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
            oedepict.OERenderMolecule(image, disp)
            return _CtxBoundImage(image, ctx)

        # All other cases (valid without callbacks, empty, invalid)
        return _CtxBoundImage(oemol_to_image(mol, ctx=ctx), ctx)
```

- [ ] **Step 5: Route `_create_display_formatter` through `_CtxBoundImage`**

Find the `_create_display_formatter` closure. Its current final lines are:

```python
        # Render to OEImage for consistent return type
        image = oedepict.OEImage(disp_copy.GetWidth(), disp_copy.GetHeight())
        oedepict.OERenderMolecule(image, disp_copy)
        return image
```

Replace with:

```python
        # Render to OEImage for consistent return type
        image = oedepict.OEImage(disp_copy.GetWidth(), disp_copy.GetHeight())
        oedepict.OERenderMolecule(image, disp_copy)
        return _CtxBoundImage(image, ctx)
```

- [ ] **Step 6: Route `_create_du_formatter` through `_CtxBoundImage`**

Find the `_create_du_formatter` closure. Its current final line is:

```python
        return oedu_to_image(du, ctx=ctx)
```

Replace with:

```python
        return _CtxBoundImage(oedu_to_image(du, ctx=ctx), ctx)
```

- [ ] **Step 7: Run the new tests to verify they pass**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_marimo_ext.py::TestCtxBoundImage -v
```

Expected: all five `TestCtxBoundImage` tests PASS.

- [ ] **Step 8: Run the full marimo test module to check for regressions**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/test_marimo_ext.py -v
```

Expected: all tests PASS. The existing `TestDisplayMol` / `TestDisplayImage` / `TestDisplayDu` tests are unaffected because `_display_mol`, `_display_image`, and `_display_du` (standalone `_mime_` hooks) were not changed.

- [ ] **Step 9: Commit**

```bash
git add cnotebook/marimo_ext.py tests/test_marimo_ext.py
git commit -m "fix(marimo): preserve per-column CNotebookContext through marimo table cell rendering"
```

---

## Task 3: Final verification — run the full test suite

**Files:** (no modifications; verification only)

- [ ] **Step 1: Run the full pytest suite**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/pytest tests/ -v
```

Expected: all tests PASS. If any test outside `test_render.py` / `test_marimo_ext.py` fails because it happened to assert on the old `max-width:{w}px; max-height:{h}px` CSS substring, update that assertion to the new `max-width:100%; height:auto` pattern and re-run until green. (No such tests were identified by pre-implementation grep, so this is defensive.)

- [ ] **Step 2: Manually verify the default-case rendering with a one-off script**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python - <<'EOF'
from openeye import oechem
import cnotebook
from cnotebook.context import cnotebook_context
from cnotebook.render import oemol_to_html

mol = oechem.OEGraphMol()
oechem.OESmilesToMol(mol, "CC(=O)Nc1ccc(S(=O)(=O)Nc2nc(C)cc(OC)n2)cc1")
mol.SetTitle("TestMol")

html = oemol_to_html(mol, ctx=cnotebook_context.get().copy())
assert "max-width:100%" in html, "expected responsive max-width, got: " + html[:300]
assert "max-width:200px" not in html, "old fixed max-width still present: " + html[:300]
assert "height:auto" in html, "expected height:auto, got: " + html[:300]
print("OK: default-case CSS is responsive")
EOF
```

Expected: prints `OK: default-case CSS is responsive`.

- [ ] **Step 3: Manually verify per-column ctx survives through a `_CtxBoundImage`**

Run:
```bash
/Users/johnss51/Applications/miniforge3/envs/main/bin/python - <<'EOF'
from openeye import oedepict
from cnotebook.context import CNotebookContext
from cnotebook.marimo_ext import _CtxBoundImage

image = oedepict.OEImage(400, 400)
col_ctx = CNotebookContext(width=150, height=150, image_format="png")
mime_type, html = _CtxBoundImage(image, col_ctx)._mime_()

assert mime_type == "text/html"
assert "width:150px" in html, "expected ctx.width=150 to appear, got: " + html[:300]
assert "max-width:100%" in html
print("OK: per-column ctx reaches HTML serialization")
EOF
```

Expected: prints `OK: per-column ctx reaches HTML serialization`.

- [ ] **Step 4: No commit needed**

Verification only; no file changes.

---

## Notes on intentional non-changes

- **`oedisp_to_html` / `oeimage_to_html` dimension-resolution block** (`render.py:67-79`, `render.py:438-447`) is unchanged. It already does the right thing when passed the correct ctx. Task 2 is precisely what delivers the correct ctx to `oeimage_to_html` in the marimo path.
- **Global `OEImage._mime_` / `OEMolBase._mime_` / `OEDesignUnit._mime_` / `OE2DMolDisplay._mime_` hooks** remain pointed at the global `cnotebook_context`. That is correct behavior for standalone display of OE objects outside a DataFrame, where no per-column ctx exists.
- **Pandas `render_dataframe` path** (`cnotebook/pandas_ext.py`) already calls `oedisp_to_html`/`oemol_to_html` with the correct per-column `series_ctx`. No change needed.
- **`create_molecule_display` raster-sizing logic** (`cnotebook/context.py:267-310`) is unchanged; the image is still rasterized at `min_width × intrinsic_h` by default. The fix deliberately addresses display sizing, not raster sizing — lowering the raster would reduce image sharpness.
