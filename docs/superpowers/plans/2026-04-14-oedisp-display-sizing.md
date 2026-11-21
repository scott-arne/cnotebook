# Fix `oedisp_to_html` and `oeimage_to_html` Display Sizing — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `oedisp_to_html` and `oeimage_to_html` respect `CNotebookContext.width`/`.height` for HTML display sizing, with proportional scaling for the mixed-axis case.

**Architecture:** Direct substitution in each affected function. When `ctx.width`/`ctx.height` are non-zero, use them for the `create_img_tag` display dimensions instead of intrinsic image dimensions. When only one axis is set, scale the other proportionally to preserve aspect ratio. Rendering resolution is unchanged.

**Tech Stack:** Python, OpenEye OEChem/OEDepict, pytest (with unittest.mock)

**Spec:** `docs/superpowers/specs/2026-04-14-oedisp-display-sizing-design.md`

---

## File Structure

- **Modify:** `cnotebook/render.py` — `oedisp_to_html` (function starting at line 54), `oeimage_to_html` (function starting at line 409)
- **Modify:** `tests/test_render.py` — add tests to `TestOedispToHtml` (class at line 92), `TestOeimageToHtml` (class at line 595)

No new files created.

---

### Task 1: Write failing tests for `oedisp_to_html` ctx dimension override

**Files:**
- Modify: `tests/test_render.py` (class `TestOedispToHtml`, starting at line 92)

- [ ] **Step 1: Add four test methods to `TestOedispToHtml`**

Add these tests after the existing `test_oedisp_to_html_basic` method (after line 123):

```python
    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('openeye.oedepict.OERenderMolecule')
    @patch('openeye.oedepict.OEImage')
    @patch('cnotebook.render.create_img_tag')
    def test_oedisp_to_html_uses_ctx_dimensions(self, mock_create_img, mock_oeimage, mock_render, mock_write_image):
        """When both ctx.width and ctx.height are non-zero, they are used for display sizing."""
        mock_disp = MagicMock(spec=oedepict.OE2DMolDisplay)
        mock_disp.GetWidth.return_value = 612
        mock_disp.GetHeight.return_value = 337

        mock_image = MagicMock()
        mock_oeimage.return_value = mock_image
        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=150, height=150,
                               structure_scale=oedepict.OEScale_Default)

        oedisp_to_html(mock_disp, ctx=ctx)

        # Render image should still use intrinsic dimensions
        mock_oeimage.assert_called_once_with(612, 337)
        # But create_img_tag should use ctx dimensions
        call_args = mock_create_img.call_args
        assert call_args[0][0] == 150  # display width
        assert call_args[0][1] == 150  # display height

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('openeye.oedepict.OERenderMolecule')
    @patch('openeye.oedepict.OEImage')
    @patch('cnotebook.render.create_img_tag')
    def test_oedisp_to_html_width_only_scales_height(self, mock_create_img, mock_oeimage, mock_render, mock_write_image):
        """When only ctx.width is set, height is scaled proportionally."""
        mock_disp = MagicMock(spec=oedepict.OE2DMolDisplay)
        mock_disp.GetWidth.return_value = 600
        mock_disp.GetHeight.return_value = 300

        mock_oeimage.return_value = MagicMock()
        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=150, height=0,
                               structure_scale=oedepict.OEScale_Default)

        oedisp_to_html(mock_disp, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 150   # display width = ctx.width
        assert call_args[0][1] == 75.0  # display height = 300 * (150/600)

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('openeye.oedepict.OERenderMolecule')
    @patch('openeye.oedepict.OEImage')
    @patch('cnotebook.render.create_img_tag')
    def test_oedisp_to_html_height_only_scales_width(self, mock_create_img, mock_oeimage, mock_render, mock_write_image):
        """When only ctx.height is set, width is scaled proportionally."""
        mock_disp = MagicMock(spec=oedepict.OE2DMolDisplay)
        mock_disp.GetWidth.return_value = 600
        mock_disp.GetHeight.return_value = 300

        mock_oeimage.return_value = MagicMock()
        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=0, height=150,
                               structure_scale=oedepict.OEScale_Default)

        oedisp_to_html(mock_disp, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 300.0  # display width = 600 * (150/300)
        assert call_args[0][1] == 150    # display height = ctx.height

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('openeye.oedepict.OERenderMolecule')
    @patch('openeye.oedepict.OEImage')
    @patch('cnotebook.render.create_img_tag')
    def test_oedisp_to_html_default_uses_intrinsic(self, mock_create_img, mock_oeimage, mock_render, mock_write_image):
        """When both ctx dimensions are 0 (default), intrinsic dimensions are used."""
        mock_disp = MagicMock(spec=oedepict.OE2DMolDisplay)
        mock_disp.GetWidth.return_value = 612
        mock_disp.GetHeight.return_value = 337

        mock_oeimage.return_value = MagicMock()
        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=0, height=0,
                               structure_scale=oedepict.OEScale_Default)

        oedisp_to_html(mock_disp, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 612  # intrinsic width
        assert call_args[0][1] == 337  # intrinsic height
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `pytest tests/test_render.py::TestOedispToHtml -v`

Expected: `test_oedisp_to_html_uses_ctx_dimensions` FAIL, `test_oedisp_to_html_width_only_scales_height` FAIL, `test_oedisp_to_html_height_only_scales_width` FAIL. `test_oedisp_to_html_default_uses_intrinsic` should PASS (existing behavior).

---

### Task 2: Implement `oedisp_to_html` fix

**Files:**
- Modify: `cnotebook/render.py` — function `oedisp_to_html` (lines 54-76)

- [ ] **Step 1: Replace the dimension logic in `oedisp_to_html`**

Replace the body of `oedisp_to_html` (lines 65-76) with:

```python
    # Render at intrinsic resolution for image quality
    image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
    oedepict.OERenderMolecule(image, disp)
    image_bytes = oedepict.OEWriteImageToString(ctx.image_format, image)

    # Resolve display dimensions: prefer ctx when set, else intrinsic
    intrinsic_w, intrinsic_h = disp.GetWidth(), disp.GetHeight()
    if ctx.width > 0 and ctx.height > 0:
        display_width, display_height = ctx.width, ctx.height
    elif ctx.width > 0:
        display_width = ctx.width
        display_height = intrinsic_h * (ctx.width / intrinsic_w) if intrinsic_w > 0 else ctx.width
    elif ctx.height > 0:
        display_height = ctx.height
        display_width = intrinsic_w * (ctx.height / intrinsic_h) if intrinsic_h > 0 else ctx.height
    else:
        display_width, display_height = intrinsic_w, intrinsic_h

    return create_img_tag(
        display_width,
        display_height,
        image_mime_type=ctx.image_mime_type,
        image_bytes=image_bytes,
        wrap_svg=ctx.structure_scale != oedepict.OEScale_AutoScale
    )
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `pytest tests/test_render.py::TestOedispToHtml -v`

Expected: All 5 tests PASS.

- [ ] **Step 3: Commit**

```bash
git add cnotebook/render.py tests/test_render.py
git commit -m "fix: oedisp_to_html respects CNotebookContext width/height for display sizing"
```

---

### Task 3: Write failing tests for `oeimage_to_html` ctx dimension override

**Files:**
- Modify: `tests/test_render.py` (class `TestOeimageToHtml`, starting at line 595)

- [ ] **Step 1: Add four test methods to `TestOeimageToHtml`**

Add these tests after the existing `test_oeimage_to_html_basic` method (after line 620):

```python
    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('cnotebook.render.create_img_tag')
    def test_oeimage_to_html_uses_ctx_dimensions(self, mock_create_img, mock_write_image):
        """When both ctx.width and ctx.height are non-zero, they are used for display sizing."""
        mock_image = MagicMock(spec=oedepict.OEImage)
        mock_image.GetWidth.return_value = 500
        mock_image.GetHeight.return_value = 400

        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=200, height=200,
                               structure_scale=oedepict.OEScale_Default)

        oeimage_to_html(mock_image, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 200  # display width
        assert call_args[0][1] == 200  # display height

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('cnotebook.render.create_img_tag')
    def test_oeimage_to_html_width_only_scales_height(self, mock_create_img, mock_write_image):
        """When only ctx.width is set, height is scaled proportionally."""
        mock_image = MagicMock(spec=oedepict.OEImage)
        mock_image.GetWidth.return_value = 400
        mock_image.GetHeight.return_value = 200

        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=200, height=0,
                               structure_scale=oedepict.OEScale_Default)

        oeimage_to_html(mock_image, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 200    # display width = ctx.width
        assert call_args[0][1] == 100.0  # display height = 200 * (200/400)

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('cnotebook.render.create_img_tag')
    def test_oeimage_to_html_height_only_scales_width(self, mock_create_img, mock_write_image):
        """When only ctx.height is set, width is scaled proportionally."""
        mock_image = MagicMock(spec=oedepict.OEImage)
        mock_image.GetWidth.return_value = 400
        mock_image.GetHeight.return_value = 200

        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=0, height=100,
                               structure_scale=oedepict.OEScale_Default)

        oeimage_to_html(mock_image, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 200.0  # display width = 400 * (100/200)
        assert call_args[0][1] == 100    # display height = ctx.height

    @patch('openeye.oedepict.OEWriteImageToString')
    @patch('cnotebook.render.create_img_tag')
    def test_oeimage_to_html_default_uses_intrinsic(self, mock_create_img, mock_write_image):
        """When both ctx dimensions are 0 (default), intrinsic dimensions are used."""
        mock_image = MagicMock(spec=oedepict.OEImage)
        mock_image.GetWidth.return_value = 500
        mock_image.GetHeight.return_value = 400

        mock_write_image.return_value = b'fake_image_bytes'
        mock_create_img.return_value = '<img />'

        ctx = CNotebookContext(image_format="png", width=0, height=0,
                               structure_scale=oedepict.OEScale_Default)

        oeimage_to_html(mock_image, ctx=ctx)

        call_args = mock_create_img.call_args
        assert call_args[0][0] == 500  # intrinsic width
        assert call_args[0][1] == 400  # intrinsic height
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `pytest tests/test_render.py::TestOeimageToHtml -v`

Expected: `test_oeimage_to_html_uses_ctx_dimensions` FAIL, `test_oeimage_to_html_width_only_scales_height` FAIL, `test_oeimage_to_html_height_only_scales_width` FAIL. `test_oeimage_to_html_default_uses_intrinsic` should PASS (existing behavior).

---

### Task 4: Implement `oeimage_to_html` fix

**Files:**
- Modify: `cnotebook/render.py` — function `oeimage_to_html` (lines 409-425)

- [ ] **Step 1: Replace the dimension logic in `oeimage_to_html`**

Replace the body of `oeimage_to_html` (lines 417-425) with:

```python
    # Convert the image to an <img> tag
    image_bytes = oedepict.OEWriteImageToString(ctx.image_format, image)

    # Resolve display dimensions: prefer ctx when set, else intrinsic
    intrinsic_w, intrinsic_h = image.GetWidth(), image.GetHeight()
    if ctx.width > 0 and ctx.height > 0:
        display_width, display_height = ctx.width, ctx.height
    elif ctx.width > 0:
        display_width = ctx.width
        display_height = intrinsic_h * (ctx.width / intrinsic_w) if intrinsic_w > 0 else ctx.width
    elif ctx.height > 0:
        display_height = ctx.height
        display_width = intrinsic_w * (ctx.height / intrinsic_h) if intrinsic_h > 0 else ctx.height
    else:
        display_width, display_height = intrinsic_w, intrinsic_h

    return create_img_tag(
        display_width,
        display_height,
        image_mime_type=ctx.image_mime_type,
        image_bytes=image_bytes,
        wrap_svg=ctx.structure_scale != oedepict.OEScale_AutoScale
    )
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `pytest tests/test_render.py::TestOeimageToHtml -v`

Expected: All 5 tests PASS.

- [ ] **Step 3: Commit**

```bash
git add cnotebook/render.py tests/test_render.py
git commit -m "fix: oeimage_to_html respects CNotebookContext width/height for display sizing"
```

---

### Task 5: Run full test suite

- [ ] **Step 1: Run all render tests**

Run: `pytest tests/test_render.py -v`

Expected: All tests PASS. No regressions in existing tests.

- [ ] **Step 2: Run entire test suite**

Run: `pytest tests/ -v`

Expected: All tests PASS.
