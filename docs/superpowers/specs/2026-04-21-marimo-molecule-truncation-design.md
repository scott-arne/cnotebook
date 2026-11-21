# Marimo Molecule Image Truncation — Design

## Problem

When a pandas or polars DataFrame containing molecules is rendered in a marimo
notebook, the 2D structure images are clipped on the right side when the table
column is narrower than the image's intrinsic rendered width (typically 200px
by default).

Two independent bugs combine to produce this:

1. **Responsive-CSS bug (default-case clipping).** `create_img_tag`
   (`cnotebook/render.py`) emits fixed-pixel `width:{w}px; max-width:{w}px;
   height:{h}px; max-height:{h}px` on every generated `<img>` / SVG wrapper
   `<div>`. When the containing element (marimo's table cell with
   `overflow:hidden`) is narrower than `{w}px`, the image is clipped rather
   than scaled down.

2. **Lost-context bug (per-column ctx dropped at the marimo boundary).**
   Marimo's DataFrame formatters in `cnotebook/marimo_ext.py` capture a
   per-column `CNotebookContext` from series metadata and use it to raster
   an `OEImage`. They then return that raw `OEImage` to marimo. Marimo
   serializes the image by calling the globally-patched `OEImage._mime_`
   (`marimo_ext.py::_display_image`), which does
   `cnotebook_context.get().copy()` — discarding the per-column ctx and
   falling back to the global `ContextVar`. As a result, per-column
   `width`/`height` (and `image_format`) settings are silently ignored when
   the HTML `<img>` tag is generated.

Because the global default ctx has `width=0, height=0, min_width=200`, the
minimum-size enforcement in `create_molecule_display` upscales the raster to
`200 × intrinsic_h`, and the fixed-pixel CSS locks the `<img>` at that size.
In marimo's narrower cells this clips the structure.

## Goals

- Molecules render without right-edge clipping in marimo tables by default.
- Per-column `CNotebookContext` settings (sizing, `image_format`) set via
  series metadata actually take effect in the HTML produced by marimo
  formatters.
- Explicit per-column or global `width`/`height` continues to express the
  preferred size, but the emitted image scales down rather than overflows
  when placed in a narrower container.
- No regressions in highlighting, MCS alignment, fingerprint similarity
  bond-coloring, or `max_heavy_atoms` placeholders — these all depend on
  per-column ctx reaching the formatter.

## Non-goals

- Changing how raster resolution is chosen (`create_molecule_display` and
  `oemol_to_disp` are untouched).
- Changing the pandas `render_dataframe` HTML export path (it already
  calls `oedisp_to_html` / `oemol_to_html` with the correct ctx).
- Introducing a new user-facing configuration surface.

## Design

### 1. Responsive CSS in `create_img_tag`

Change `cnotebook/render.py::create_img_tag` so the emitted CSS is
responsive-down:

- Before: `width:{w}px; max-width:{w}px; height:{h}px; max-height:{h}px`
- After:  `width:{w}px; max-width:100%; height:auto`

Both code paths (the `<img>` tag for raster formats and the SVG-wrapper
`<div>`) use the same new CSS.

**Effect.** The preferred width remains the intrinsic rendered width `{w}px`,
so in wide containers nothing changes. In a narrow container the image (or
SVG wrapper) shrinks to fit (`max-width:100%`) and preserves aspect ratio
(`height:auto`). This fixes the default marimo clipping without changing
raster quality.

**Trade-off.** A caller who sets an explicit `width` (e.g. 400) and displays
the output inside a container narrower than 400px now gets a smaller
rendering instead of an overflowing/clipped one. That is the correct
behavior for every consumer in this codebase; no code relies on the `<img>`
forcing its parent to widen.

### 2. Context-bound image wrapper in marimo formatters

Introduce a tiny wrapper in `cnotebook/marimo_ext.py`:

```python
class _CtxBoundImage:
    """OEImage + CNotebookContext pair that renders itself via _mime_.

    Marimo's DataFrame formatters return instances of this class instead of
    raw OEImage objects. Marimo invokes ``_mime_`` to serialize the cell,
    which routes through ``oeimage_to_html`` using the bound per-column ctx
    rather than the global ``cnotebook_context`` ContextVar.
    """
    def __init__(self, image: oedepict.OEImage, ctx: CNotebookContext):
        self._image = image
        self._ctx = ctx

    def _mime_(self):
        return "text/html", oeimage_to_html(self._image, ctx=self._ctx)
```

Each of `_create_molecule_formatter`, `_create_display_formatter`, and
`_create_du_formatter` wraps its returned `OEImage` in `_CtxBoundImage(image,
ctx)` (the `ctx` captured by the closure).

The top-level `_display_image`, `_display_mol`, `_display_du`, and
`_display_display` hooks — used for standalone display of OpenEye objects
outside a DataFrame — are unchanged. They correctly fall back to the global
ctx, because there is no per-column ctx in that scenario.

**Effect.** Per-column `width`, `height`, and `image_format` now reach
`oeimage_to_html`, which already contains the dimension-resolution block at
`render.py:438-447` that honors `ctx.width`/`ctx.height`. Highlighting,
`max_heavy_atoms`, and the design-unit label flow through unchanged because
the `OEImage` is already rendered with the per-column ctx applied by the
formatter body.

### 3. Tests

Update and add tests only where behavior changes.

- Update `tests/test_render.py::TestCreateImgTag` expectations to match the
  new CSS (`max-width:100%; height:auto`).
- Update other `test_render.py` assertions that compare against the
  old fixed-pixel `max-width:{w}px; max-height:{h}px` output string.
- Add `tests/test_marimo_ext.py` cases:
  - Formatter output is a `_CtxBoundImage` with bound ctx, and its `_mime_`
    produces HTML sized from the bound ctx's `width`/`height`, not from
    the global ContextVar.
  - Default ctx (no width/height set) produces responsive CSS in the
    rendered HTML (absence of `max-width:{w}px`).

## Components and data flow

```
DataFrame with molecule column
          │
          ▼
marimo_ext.marimo_pandas_formatter / marimo_polars_formatter
          │  (reads per-column ctx from array/series metadata)
          ▼
_create_molecule_formatter(ctx) / _create_display_formatter(ctx) /
_create_du_formatter(ctx)
          │  (returns _CtxBoundImage(OEImage, ctx) per cell)
          ▼
marimo table cell serialization
          │  (calls _CtxBoundImage._mime_)
          ▼
oeimage_to_html(image, ctx=bound_ctx)
          │  (existing dimension-resolution block picks correct display size)
          ▼
create_img_tag(..., responsive CSS)
          │
          ▼
<img ... style='width:{w}px; max-width:100%; height:auto'>
          │  (or <div> wrapper around SVG with same CSS)
          ▼
rendered in marimo cell — scales down if cell is narrower than {w}px
```

## Error handling

No new failure modes. `_CtxBoundImage` is a plain data holder; `_mime_`
delegates to the same `oeimage_to_html` already used elsewhere.

## Impact and risk

- **Risk: snapshot / string-comparison tests.** Any test that compares a
  generated HTML string against a fixed `max-width:{w}px; max-height:{h}px`
  literal will need updating. The plan enumerates these.
- **Risk: users depending on fixed-width clipping.** Unlikely; the existing
  clipping behavior is the bug being fixed.
- **Forward compatibility.** `_mime_` is already an ad-hoc marimo protocol
  used elsewhere in this module (`OEMolBase._mime_`, etc.). Using it on a
  custom wrapper is consistent with existing patterns.

## Alternatives considered

- **Pre-render HTML in the marimo formatter (return `mo.Html(html)`).**
  Depends on marimo's table honoring `mo.Html` inside `format_mapping`;
  loses marimo's lazy-serialization path; duplicates rendering logic
  across mol/display/du formatters.
- **Stash ctx in a `WeakValueDictionary` keyed by `id(image)` and look it
  up from `_display_image`.** Adds hidden global state, GC-timing risk,
  and cross-DataFrame leaks. Rejected.
- **Remove per-column ctx entirely.** Breaks `df.chem.highlight`,
  `df.chem.fingerprint_similarity`, `df.chem.highlight_using_column`, and
  per-column `max_heavy_atoms` in marimo tables. Rejected.
- **Only make `create_img_tag` responsive when the caller opts in
  (`enforced: bool` flag).** Two CSS modes to reason about, no real
  benefit; users who set explicit width still want responsive-down
  behavior. Rejected.
