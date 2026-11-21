# Fix `oedisp_to_html` and `oeimage_to_html` display sizing

**Date:** 2026-04-14
**Package:** cnotebook
**Affected functions:** `cnotebook.render.oedisp_to_html`, `cnotebook.render.oeimage_to_html`

## Problem

`oedisp_to_html` and `oeimage_to_html` use intrinsic image/display dimensions for the
HTML `<img>` tag's inline style, ignoring `ctx.width` and `ctx.height` from the
`CNotebookContext`. This makes it impossible to control the rendered display size through
the context when using pre-built display objects or images.

For example, a degrader molecule rendered via `highlight_smarts` and `oedisp_to_html`
produces a 612x337px display even when the context requests 150x150.

## Approach: Direct substitution (Approach A)

In each affected function, resolve display dimensions by preferring `ctx.width`/`ctx.height`
when explicitly set (non-zero), falling back to intrinsic dimensions otherwise. No new
helpers, no API signature changes.

### Mixed width/height edge case

When only one of `ctx.width` or `ctx.height` is non-zero, the other axis must be scaled
proportionally to preserve the intrinsic aspect ratio. Otherwise the HTML display would
stretch the image (e.g., `ctx.width=150, ctx.height=0` with intrinsic 612x337 would produce
a 150x337 display).

Dimension resolution rules:
- **Both non-zero:** use `ctx.width` and `ctx.height` directly.
- **Only width non-zero:** use `ctx.width`; scale height proportionally from intrinsic ratio.
- **Only height non-zero:** use `ctx.height`; scale width proportionally from intrinsic ratio.
- **Both zero (default):** use intrinsic dimensions (existing behavior).

## Changes

### `oedisp_to_html` in `render.py`

Render at intrinsic resolution (unchanged for image quality), but resolve display dimensions
for the `create_img_tag` call:

```python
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
```

Pass `display_width`/`display_height` to `create_img_tag` instead of
`disp.GetWidth()`/`disp.GetHeight()`.

### `oeimage_to_html` in `render.py`

Same pattern, substituting `image.GetWidth()`/`image.GetHeight()` for the intrinsic
dimensions.

### Tests (test_render.py)

Add test cases to `TestOedispToHtml` and `TestOeimageToHtml` verifying:

1. When both `ctx.width` and `ctx.height` are non-zero, they are passed to `create_img_tag`.
2. When only `ctx.width` is non-zero, height is scaled proportionally.
3. When only `ctx.height` is non-zero, width is scaled proportionally.
4. When both are 0 (default), intrinsic dimensions are used (existing behavior preserved).

## What doesn't change

- `create_img_tag` signature and behavior.
- Render resolution: images are still rendered at intrinsic dimensions for quality.
- `oemol_to_html` / `oedu_to_html`: these already constrain dimensions upstream via
  `create_molecule_display`, so the fix is a no-op for their typical path.

## Files modified

- `cnotebook/render.py` — `oedisp_to_html`, `oeimage_to_html`
- `tests/test_render.py` — new test cases in `TestOedispToHtml`, `TestOeimageToHtml`
