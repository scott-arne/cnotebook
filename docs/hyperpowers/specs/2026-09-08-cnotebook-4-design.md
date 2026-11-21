# CNotebook 4.0 Design

Date: 2026-09-08
Status: design approved in conversation (sections 1-5); Codex spec gate approved after 4 rounds; pending user review
Repositories: `cnotebook` (this repo), `3dmol-js-gui` (vendored at `vendor/3dmol-js-gui`, dev checkout `/Users/johnss51/Development/web/3dmol-js-gui`), `oepolars` (`/Users/johnss51/Development/python/oepolars`)

## 1. Purpose

A full-package review of cnotebook 3.1.3 found the correctness defects enumerated in Appendix A (the authoritative list for this program; the review pass's headline tally of 49 also counted lint and docstring convention items, which Part F's baseline clean-up absorbs), structural fragility (three drifting DataFrame implementations, import-time side effects, monkey-patched private internals, an untestable grid front end, no CI), performance problems (full-table DataFrame output, per-viewer 0.75 MB outputs, slow import), and a list of expansion and UX opportunities. The user asked for a single program of work that addresses every point. This spec is the binding design for that program. It is delivered as one multi-part implementation plan whose parts are independently shippable but released together as cnotebook 4.0.0.

### 1.1 Decisions already made

| Decision | Choice |
|---|---|
| Repositories in scope | cnotebook, 3dmol-js-gui, oepolars (oepandas: no API changes, only tolerated attribute attachment behind a version guard) |
| Default notebook output for C3D and MolGrid | Widget-first via anywidget; static self-contained HTML retained via `to_html()`, `save()`, `display(static=True)`, and a global display mode setting |
| Versioning | cnotebook 4.0.0 with a `### Migration` section in the changelog; existing import shims (`cnotebook.context`, `cnotebook.render`, `cnotebook.align`, `cnotebook.helpers`, `cnotebook.c3d.convert`) stay |
| Architecture | Approach 1 with amendments: one backend-neutral table render plan in `cnotebook.core` with thin pandas/polars/marimo adapters; C3D and MolGrid as independent anywidgets; one iframe per 3D viewer with a small window API added upstream (no multi-instance GUI refactor); an opaque token in the oepolars dtype metadata (not JSON) |
| Widget protocol | Traits only. No anywidget custom messages, for marimo compatibility. Every trait update assigns a new container object; in-place mutation of a List or Dict trait is never used because traitlets does not detect it |

### 1.2 Out of scope

- Refactoring 3dmol-js-gui into a multi-instance mount/dispose factory.
- A shared per-page asset-host widget.
- New public APIs in oepandas.
- Reaction depiction, 3D thumbnails inside DataFrame cells, server extensions for asset serving.

## 2. Global constraints

- Python `>=3.11` (pyproject `requires-python`); classifiers list 3.11, 3.12, 3.13 only; CI exercises all three.
- OpenEye Toolkits `>=2025.2.1` remains the only required dependency; runtime in the dev venv is 2026.1.0. `OEMCSSearch.SingleMatch` is a Fatal stub in 2026.1 and must never be called.
- `cnotebook.core` imports only the OpenEye toolkits and the Python standard library.
- Optional dependency floors: `pandas>=2.2.2` (2.2.2 is the first pandas release built against NumPy 2; 2.2.0 and 2.2.1 declare `numpy<2` while `oepandas>=3.3.0` declares `numpy>=2.0.0`, so no environment can hold both halves of the pandas extra with an older pandas), `oepandas>=3.3.0`, `polars>=1.44.1` (the tested floor for registered extension dtypes), `oepolars>=0.4.0`, `anywidget>=0.9.0`, `ipython>=8.0.0`, `marimo>=0.13.0`.
- C3D and MolGrid must work offline with no external network requests, in both live and static modes.
- Widget state crosses the kernel boundary as traitlets traits only, with whole-container reassignment.
- Every user-facing warning is a `CNotebookWarning` emitted with `warnings.warn`; the package logger never gets a stream handler at import.
- Versions are managed with `vrzn` (`vrzn -y set 4.0.0` for the release); never hand-edit version strings.
- Docstrings use reStructuredText field lists (`:param:`, `:returns:`, `:raises:`).
- Commit messages use the repo's conventional prefixes (`feat:`, `fix:`, `build:`, `docs:`, `chore:`, `refactor:`, `test:`); no attribution lines of any kind.
- Plan and spec documents under `docs/hyperpowers/` are never committed.
- Node.js 22+ and npm are required for the JavaScript test suites and the GUI rebuild.
- Trust boundary for HTML: the only raw HTML ever inserted into a document is HTML produced by cnotebook's own depiction formatters. Every other string (titles, field values, column labels, index labels, dtype names, error messages, SD data, payload JSON) is escaped by the component that inserts it, per the rules in B1, D2 and E2.

## 3. Architecture overview

```
cnotebook/
  __init__.py            lazy exports, formatter registration by name, post-import hooks, display()
  _hooks.py              post-import hook (MetaPathFinder) with dotted-name thunks; IPython name-based registration helpers
  config.py              UNSET sentinel, TOML config discovery/loading, configure(), get_config(), resolve()
  core/
    errors.py            CNotebookWarning, CNotebookError
    context.py           CNotebookContext (+ device_pixel_ratio, validation), render_options(), create_local_context()
    render.py            Depiction handle, non-mutating renderers, HiDPI raster, render_molecule/render_display/save_image
    formatters.py        shared cell formatters for molecule/query/display/design-unit cells (HTML and OEImage)
    table.py             table render plan (FrameAdapter, RowWindow, CellTokens, render_table) and the pandas token path
    columnops.py         single implementation of the accessor operations over a ColumnAdapter protocol
    align.py             safe aligners
    convert.py, io.py, depiction.py, helpers.py, vocabulary.py, viewer3d.py   (fixed, same roles)
  pandas_ext.py          PandasFrameAdapter/PandasColumnAdapter, render_dataframe, _attach(), Styler helper
  polars_ext.py          PolarsFrameAdapter/PolarsColumnAdapter, token registry (ColumnState), render_polars_dataframe, _attach()
  marimo_ext.py          marimo table formatters over core.formatters, idempotent _attach() with fallback
  ipython_ext.py         bare OpenEye type formatters
  c3d/
    c3d.py               builder API (+ interactive API)
    widget.py            C3DWidget (anywidget) and CommandHandle/PickEvent
    static/c3d_widget.js ESM module template (iframe host + trait bridge + escapeScriptJson)
  grid/
    grid.py              MolGrid (Python data model, render cache, API); importable without anywidget
    widget.py            MolGridWidget (anywidget); imported lazily by MolGrid.display()
    static/molgrid.js, molgrid.css   direct-DOM grid module (live and static modes)
tests/js/                vitest suites for molgrid.js and c3d_widget.js
package.json             vitest + happy-dom dev dependencies (root)
.github/workflows/ci.yml
```

Layering rule: `core` knows nothing about pandas, polars, marimo, anywidget or IPython. Adapters know their backend and `core`. Widgets know anywidget and `core`. Nothing outside the three adapter modules and the two widget modules imports a third-party notebook or DataFrame library. `grid/grid.py` and `c3d/c3d.py` import anywidget only inside `display()` (through their `widget.py` modules), so the static APIs work without anywidget installed.

### 3.1 Molecule ownership and mutation model

- cnotebook never modifies a molecule object owned by the caller. Every depiction, alignment, coordinate recalculation, highlight and similarity computation works on a copy.
- Operations that change a column's molecules (alignment, coordinate recalculation) commit their copies back through `ColumnAdapter.replace_molecules()`. For pandas this writes the copies into the existing array positions (the frame is updated in place; the caller's original molecule objects are untouched). For polars this produces a new frame that the accessor returns.
- Every stored `OE2DMolDisplay` keeps its molecule copy alive: `Depiction` objects are stored where the code owns the container, and every display proxy handed to a third-party container (a pandas `DisplayArray`, a polars `DisplayType` series, a legacy `oemol_to_disp` caller) carries its owning copy in the proxy attribute `_cnotebook_owner` (OpenEye's SWIG proxies accept instance attributes and weak references; verified on 2026.1). A test renders such a column after `gc.collect()` with every other reference dropped.

## 4. Part A: core layer

### A1. Non-mutating rendering (`core/render.py`)

- `prepare_depiction_copy(mol, *, clear_coords=None) -> oechem.OEGraphMol`: returns a copy with 2D depiction coordinates. `clear_coords=None` means keep existing 2D coordinates when `mol.GetDimension() == 2`, otherwise recompute. Query molecules (`OEQMolBase`) are copied with `OEQMol(mol)`.
- `class Depiction`: dataclass holding `mol` (the prepared copy) and `display` (`OE2DMolDisplay` built from it); the constructor also sets `display._cnotebook_owner = mol`. `Depiction.render_image(ctx) -> OEImage` and `Depiction.to_html(ctx) -> str`.
- `make_depiction(mol, *, ctx) -> Depiction` replaces `oemol_to_disp`; `oemol_to_disp(mol, *, ctx)` stays as a thin wrapper returning `make_depiction(mol, ctx=ctx).display` (owner attached). `oedu_to_disp(du, *, ctx) -> Depiction | None` returns a `Depiction` for the ligand (return type change, listed in Appendix B).
- Placeholder renderers (`render_empty_molecule`, `render_invalid_molecule`, `render_exceeds_max_heavy_atoms`, apo design unit) take their canvas from `placeholder_size(ctx) -> tuple[int, int]`, which returns `(int(ctx.min_width or 200), int(ctx.min_height or 200))` clamped to at least 1. No `assert` on context values anywhere.
- HiDPI: `CNotebookContext.device_pixel_ratio` (float, default `2.0`, must be `>= 1.0`). PNG rasterisation renders into an `OEImage` whose pixel size is the display size multiplied by the ratio (`OERenderMolecule` scales the display into the target image) and emits an `<img>` sized to the logical width via CSS. SVG output ignores the ratio.
- Sizing under `auto_scale`: the HTML wrapper never sets a CSS width larger than `max_width` or a height larger than `max_height` when those are set.
- Public headless API (all in `core/render.py`, re-exported from `cnotebook.core` and `cnotebook`):
  - `render_molecule(mol, *, format="png", ctx=None, **options) -> bytes` (options are context attributes applied on a copy of `ctx` or the global context).
  - `render_display(disp, *, format="png", ctx=None) -> bytes`.
  - `render_design_unit(du, *, format="png", ctx=None, **options) -> bytes`.
  - `save_image(obj, path, *, format=None, ctx=None, **options) -> pathlib.Path` where `obj` is a molecule, display or design unit and `format` defaults from the file suffix (`.png`/`.svg`).
  - `format` must be in `vocabulary.IMAGE_FORMATS`; otherwise `ValueError`.

### A2. Safe aligners (`core/align.py`)

- `OEMCSSearchAligner.validate` uses `next(iter(self.mcss.Match(mol, True)), None) is not None`; `SingleMatch` is never called on an `OEMCSSearch`.
- `OESubSearchAligner.__init__` gives every pattern 2D coordinates: for `str`/`OESubSearch`/`OEQMolBase` references it calls `oedepict.OEPrepareDepiction(self.ss.GetPattern())` on the search's pattern molecule; for `OEMolBase` references it prepares a copy. `validate()` returns `False` when the pattern has no coordinates after preparation.
- All aligners copy their reference on construction and never call `OEPrepareDepiction` on a caller-owned object.
- `Aligner.__call__(mol) -> bool` returns `False` for `None` and for invalid molecules without raising. Aligners modify the molecule they are given; callers pass copies (3.1).
- `create_aligner(ref, method=None, **kwargs)` forwards `**kwargs` to every aligner class.
- `AlignmentReport` dataclass (in `core/columnops.py`): `total: int`, `aligned: int`, `skipped_none: int`, `skipped_invalid: int`, `failed: list[int]` (row positions where the aligner returned `False`). Callers emit one `CNotebookWarning` per call when `failed` is non-empty, listing up to 10 row positions and the total count.

### A3. Loading and conversion (`core/io.py`, `core/convert.py`)

- `load_molecules(..., format="smiles")` parses every line of the input; blank lines are skipped; a line that fails to parse raises `MoleculeParseError` naming the 1-based line number.
- `_ensure_3d_coords(mol, *, generate_3d=True)`: when `mol.GetDimension() < 3` and `generate_3d` is true, generate coordinates with Omega on a copy and emit a `CNotebookWarning`; when `generate_3d` is false, return the molecule as-is. `convert_molecule(mol, name=None, disabled=False, *, generate_3d=True)` and `C3D.add_molecule(mol, name=None, disabled=False, *, generate_3d=True)` expose the flag.
- `MoleculeData` gains `frames: bool = False` (see C2/D3).

### A4. Contexts and configuration (`core/context.py`, `config.py`)

- `create_local_context()` accepts and defers every option that `CNotebookContext.__init__` accepts, including `title`, `atom_label_font_scale`, `device_pixel_ratio` and `max_heavy_atoms`.
- Validation in setters and `__init__` (raising `ValueError` with a message that names the option and the rule):
  - `structure_scale > 0`; the message for `structure_scale <= 0` adds "To size structures to the canvas use auto_scale=True (OEScale_AutoScale is no longer a valid structure_scale)".
  - `image_format in vocabulary.IMAGE_FORMATS`.
  - `width >= 0`, `height >= 0`; `min_width`, `min_height`, `max_width`, `max_height` are `None` or `> 0`.
  - `device_pixel_ratio >= 1.0`; `atom_label_font_scale > 0`; `title_font_scale > 0`; `max_heavy_atoms` is `None` or `>= 1`.
- `render_options(**options)` context manager: copies the current global context, applies `options`, sets it as the `ContextVar` value for the block, restores the previous value on exit, and yields the temporary context. Nested use composes.
- `config.py`:
  - `UNSET`: a module-level sentinel object. Every C3D and MolGrid constructor parameter that has a configurable default declares `UNSET` as its default and resolves it through `config.resolve(section, key, explicit)`: an explicit argument wins; otherwise the value set by `configure()` or loaded from the file; otherwise the built-in class default. C3D and MolGrid also snapshot the display mode at construction (`config.resolve("display", "mode", UNSET)`) and use that snapshot whenever `display(static=None)` is called. Configurable keys: `[c3d] width (int, default 800), height (int | None, default None), theme ("auto"|"light"|"dark", default "auto")`; `[molgrid] n_items_per_page (int, default 24), image_format ("svg"|"png", default "svg"), theme (default "auto"), width (int, default 260), height (int, default 240)`; `[display] mode ("widget"|"static", default "widget")`; `[render]` keys are `CNotebookContext` option names applied to the global context at import.
  - Discovery: `CNOTEBOOK_CONFIG` names a TOML file; otherwise `$XDG_CONFIG_HOME/cnotebook/config.toml`, otherwise `~/.config/cnotebook/config.toml`. Missing file: defaults. Malformed file: one `CNotebookWarning` naming the file and the parse error, then defaults. Unknown keys: one `CNotebookWarning`, ignored. Invalid values for known keys (wrong type or outside the allowed set): one `CNotebookWarning` naming key and value, the key falls back to its default. `CNOTEBOOK_DISPLAY_MODE` overrides `[display] mode`; an invalid value produces the same warning and `"widget"`.
  - `configure(*, display_mode=None, c3d=None, molgrid=None, **render_options) -> None` applies the same validation at runtime. Changes affect objects created afterwards only; existing C3D and MolGrid instances keep the values they resolved at construction, including their display mode (tests reconfigure after construction and assert the existing object's mode is unchanged). `get_config() -> Config` returns the effective dataclass (`render: dict`, `display_mode: str`, `c3d: dict`, `molgrid: dict`).
- `cnotebook.display(obj, ctx=None, *, static=None)`: for molecules, displays, images and design units the explicit `ctx` or the global context is used; for pandas and polars frames `ctx` is forwarded unchanged (`None` means "honour per-column contexts"); `static` is forwarded to C3D and MolGrid objects.

### A5. Warnings, errors, optional exports

- `core/errors.py` defines `CNotebookWarning(UserWarning)` and `CNotebookError(Exception)`. All `log.warning` calls that address the user become `warnings.warn(..., CNotebookWarning, stacklevel=2)`; developer diagnostics stay on the logger at DEBUG.
- `cnotebook/__init__.py` attaches `logging.NullHandler()` only; `enable_debugging()` attaches a stream handler with the existing level-specific formatter and sets DEBUG.
- Module `__getattr__` raises `AttributeError(message)` for unavailable optional exports (same message text as today) and emits the message once per name as a `CNotebookWarning`.

## 5. Part B: DataFrame layer

### B1. Table plan (`core/table.py`)

Two rendering paths share the same formatters, contexts and window rules:

- pandas frames are rendered by pandas' own HTML writer. The adapter calls `DataFrame.to_html(escape=True, formatters=..., col_space=..., max_rows=...)` with one formatter per molecule-kind column; the formatter renders the cell through `core.formatters`, stores the HTML in a per-render `CellTokens` registry and returns a token. After `to_html` returns, `CellTokens.substitute(html)` swaps tokens for cell HTML. pandas therefore formats, escapes and truncates every other cell, header and index itself (precision, float_format, MultiIndex, duplicate labels, ellipsis row), and formatters run only for displayed rows (verified on pandas 3.0.5).
- polars frames (and any adapter without a native HTML writer) are rendered by `render_table(adapter)`, which builds pandas-style markup itself and escapes every string it inserts.

Tokens: `CellTokens()` draws a nonce with `secrets.token_hex(8)` at construction; `token_for(html)` returns `@@CN-<nonce>-<n>@@` with `n` counting from 1. `substitute(document)` replaces each registered token and raises `CNotebookError` if any token occurs zero or more than one times in `document` (a collision with user data can only happen if the data contains the unpredictable nonce). Tests feed ordinary cells, an index and a header containing `@@CN-0000000000000000-1@@`-style text and assert they render as escaped text.

```python
class ColumnKind(Enum): MOLECULE, QUERY, DISPLAY, DESIGN_UNIT, OTHER

class CellTokens:
    def __init__(self) -> None: ...                  # nonce = secrets.token_hex(8)
    def token_for(self, html: str) -> str: ...       # "@@CN-<nonce>-<n>@@"
    def substitute(self, document: str) -> str: ...  # exactly-once check, raises CNotebookError

@dataclass
class RowWindow:
    head: list[int]      # row positions rendered before the ellipsis
    tail: list[int]      # row positions rendered after it (empty when not truncated)
    total: int
    @property
    def truncated(self) -> bool: ...

class FrameAdapter(Protocol):
    def columns(self) -> list[Hashable]: ...                      # labels, positional order
    def kind(self, pos: int) -> ColumnKind: ...
    def nrows(self) -> int: ...
    def context(self, pos: int) -> CNotebookContext: ...         # resolved per-column context
    def window(self, max_rows: int | None) -> RowWindow: ...     # backend's truncation rule (table below)
    def cell(self, row: int, pos: int) -> Any: ...               # raw object for MOLECULE/QUERY/DISPLAY/DESIGN_UNIT
    def other_cell_text(self, row: int, pos: int) -> str: ...    # backend-formatted plain text (unescaped)
    def index_text(self, row: int) -> str | None: ...            # None when the backend has no index column
    def header_extra_rows(self) -> list[list[str]]: ...          # e.g. polars dtype row; plain text cells

def render_table(adapter: FrameAdapter, *, ctx: CNotebookContext | None = None, max_rows: int | None = None) -> str
def cell_html(kind: ColumnKind, value: Any, ctx: CNotebookContext) -> str   # dispatches to core.formatters
```

- Columns are addressed by position everywhere inside the adapters, so duplicate and non-string labels work. Two molecule-kind columns with the same label share one context in pandas (array metadata is per column object, so they only collide when the caller created them from one array); this is documented.
- `render_table` output is `<table border="1" class="dataframe">` with `<thead>` (labels escaped with `html.escape(str(label), quote=True)`, `min-width` style for molecule-kind columns from the column context width) and `<tbody>`; a truncated window renders one `<tr>` of `...` cells between head and tail. `other_cell_text`, `index_text` and `header_extra_rows` content is escaped by `render_table`; only `cell_html` output is inserted raw.
- `ctx` non-`None` overrides every column context (explicit request); `None` uses the adapter's per-column context. The same rule applies to the pandas path.
- Only displayed rows are depicted, on copies, so no adapter deep-copies whole columns.

Row-limit decision table. `N = len(frame)`. For pandas, `M = pandas.get_option("display.max_rows")` and `m = pandas.get_option("display.min_rows")`; for polars, `v = pl.Config.state(if_set=True).get("POLARS_FMT_MAX_ROWS")` and `P = int(v)` when `v` is not `None`, else `P = 10` (polars reports the key with value `None` when unset, so a presence check is not enough). Tests cover the setting unset, set to a positive value, and set to a negative value.

| `max_rows` argument | pandas result | polars result |
|---|---|---|
| positive integer `k` | `to_html(max_rows=k)`: all rows when `N <= k`, otherwise pandas' own head/tail split of `k` rows with an ellipsis row | all rows when `N <= k`, otherwise head `ceil(k/2)` + ellipsis + tail `floor(k/2)` |
| `0` or negative | all rows (`to_html(max_rows=None)`) | all rows |
| `None` (default) | `M is None` or `N <= M`: all rows. Otherwise `to_html(max_rows=m if m is not None else M)` | `P < 0`: all rows. `N <= P`: all rows. Otherwise head `ceil(P/2)` + ellipsis + tail `floor(P/2)` |

### B2. Cell formatters (`core/formatters.py`)

- `molecule_cell_html(mol, ctx) -> str`: handles `None` (empty string), non-molecules (`html.escape(str(value))`), invalid, empty, over-limit and valid molecules; valid molecules go through `make_depiction`, then `ctx.callbacks`, then HTML via `Depiction.to_html(ctx)`. Query molecules follow the same path.
- `display_cell_html(disp, ctx) -> str`: copies the display (`OE2DMolDisplay(disp)`), keeps the original's `_cnotebook_owner` referenced during rendering, applies callbacks, renders.
- `design_unit_cell_html(du, ctx) -> str`.
- `molecule_cell_image(mol, ctx) -> OEImage | None`, `display_cell_image`, `design_unit_cell_image`: the same logic returning images for marimo's context-bound image type.
- All functions are pure with respect to their inputs.

### B3. Column operations (`core/columnops.py`)

```python
class ColumnAdapter(Protocol):
    name: str
    def molecules(self) -> list[oechem.OEMolBase | None]: ...
    def replace_molecules(self, mols: list[oechem.OEMolBase | None]) -> None: ...   # commit copies (3.1)
    def get_context(self, *, create: bool) -> CNotebookContext | None: ...
    def set_context(self, ctx: CNotebookContext) -> None: ...
    def clear_context(self) -> None: ...
    def set_alignment_report(self, report: AlignmentReport) -> None: ...
```

Internal operations (implemented once; adapters expose them as accessor methods with the public return types in B4 and B6):

| Operation | Semantics |
|---|---|
| `highlight(col, pattern, *, color=None, style="overlay_default", ref=None, method=None, **align_kwargs) -> AlignmentReport | None` | Adds one highlighter callback per pattern to the column context; `pattern` may be a SMARTS, `OESubSearch`, `OEMCSSearch`, `OEQMol`, or an iterable of those; when `ref` is given, runs `align_depictions` and returns its report |
| `align_depictions(col, ref, method=None, **kwargs) -> AlignmentReport` | `ref="first"` uses the first valid molecule (copied); copies every molecule, aligns the copies, commits through `replace_molecules`; `None` rows count as `skipped_none`, invalid rows as `skipped_invalid`, aligner `False` results as `failed`; never aborts the loop; one warning per call; stores the report through `set_alignment_report` |
| `set_render_options(col, **options)` | Validates through the context setters; creates the column context if absent |
| `reset_depictions(col)` | Removes the column context entirely |
| `clear_formatting_rules(col)` | Resets callbacks only |
| `recalculate_depiction_coordinates(col, *, clear_coords=True, add_depiction_hydrogens=True, perceive_bond_stereo=True, suppress_explicit_hydrogens=True, orientation=OEDepictOrientation_Default)` | Copies, recalculates on the copies, commits through `replace_molecules` |
| `build_highlight_column(mols, patterns, *, colors=None, style, ctx) -> list[Depiction | None]` | `patterns[i]` is a string (delimited SMARTS), search object, iterable, or `None`; `colors[i]` optional per-row `OEColor`/`OEColorIter`/`"#RRGGBB"` string; every returned display carries its owner |
| `fingerprint_similarity(mols, ref, **fp_options) -> SimilarityResult` | `tanimotos: list[float | None]` aligned with `mols` (`None` for `None`/invalid rows and invalid fingerprints); `reference: list[Depiction | None]`; `target: list[Depiction | None]`; prepares depictions on copies before alignment; `ref=None` picks the first valid molecule |

`SimilarityResult` and `AlignmentReport` are dataclasses in `columnops.py`.

### B4. pandas adapter (`pandas_ext.py`)

- `PandasFrameAdapter(df)`: classifies dtypes (`MoleculeDtype`/`QueryDtype` -> MOLECULE/QUERY, `DisplayDtype` -> DISPLAY, `DesignUnitDtype` -> DESIGN_UNIT) and resolves contexts from `df.iloc[:, pos].array.metadata["cnotebook"]` (falling back to a local context). Rendering uses the pandas token path from B1: one formatter per molecule-kind column, `escape=True`, `col_space` from the column context width, and `max_rows` per the B1 table.
- `render_dataframe(df, formatters=None, col_space=None, ctx=None, max_rows=None, **kwargs) -> str`: keeps the public name; caller-supplied `formatters` and `col_space` are copied, merged (molecule-kind columns always win, with a `CNotebookWarning` on conflict) and passed to `to_html` together with `kwargs`; the caller's dictionaries are never mutated; an `escape` key in `kwargs` is removed with a `CNotebookWarning` (escaping is always on).
- `PandasColumnAdapter(series)` implements `ColumnAdapter` over `series.array`; `replace_molecules` assigns into the existing array positions (`series.array[i] = mol`), preserving `metadata`; `set_alignment_report` stores under `metadata["cnotebook_alignment_report"]`.
- Accessor methods attached in `_attach()` (see F2) with public return types: Series: `highlight(...) -> None`, `align_depictions(...) -> AlignmentReport`, `alignment_report -> AlignmentReport | None` (property), `set_render_options(...) -> None`, `reset_depictions() -> None`, `clear_formatting_rules() -> None`, `recalculate_depiction_coordinates(...) -> None`, `molgrid(frame=None, ...) -> MolGrid`; DataFrame: `set_render_options(molecule_columns=None, **options) -> None`, `recalculate_depiction_coordinates(molecule_columns=None, ...) -> None`, `reset_depictions(molecule_columns=None) -> None`, `clear_formatting_rules(molecule_columns=None) -> None`, `highlight(molecule_column, pattern, ...) -> None`, `copy_molecules(src, dst) -> pd.DataFrame`, `highlight_using_column(molecule_column, pattern_column, *, highlighted_column="highlighted_substructures", color=None, color_column=None, style="overlay_default", inplace=False) -> pd.DataFrame`, `fingerprint_similarity(...) -> pd.DataFrame`, `molgrid(mol_col, ...) -> MolGrid`, `style() -> Styler`.
- `highlight_using_column(inplace=False)` operates on `df.copy()` and builds its display column from molecule copies through `build_highlight_column`, so the source frame's molecules are never touched; the new column is a `DisplayArray` whose `metadata["cnotebook_depictions"]` holds the `Depiction` list and whose display proxies carry owners.
- `fingerprint_similarity` output columns: `tanimoto_column` (float64 with `NaN` for skipped rows), `reference_similarity_column` and `target_similarity_column` (`DisplayDtype`, `None` for skipped rows, `Depiction` lists in `metadata["cnotebook_depictions"]`).
- `df.chem.style() -> pandas.io.formats.style.Styler`: starts from `df.style`, applies `styler.format(escape="html", subset=<all non-molecule-kind columns>)`, `styler.format_index(escape="html", axis=0)` and `styler.format_index(escape="html", axis=1)` so every ordinary value and both label axes are escaped, then for each molecule-kind column separately `styler.format(formatter_for(pos), subset=[label], escape=None)` where the formatter is `molecule_cell_html` bound to that column's own context (the only raw HTML, per the trust boundary in section 2). Tested with two molecule columns using different image formats, and with malicious ordinary values, row labels and column labels that must render escaped while depiction HTML stays raw.
- `series.chem.molgrid(frame=None, **kwargs)`: `frame` is the DataFrame to supply tooltip/search/export data; when `None` only molecules are shown (the pandas 3 internal `_cacher` is not used).

### B5. oepolars 0.4.0 (upstream)

- `MoleculeType(token: str | None = None)`, `DisplayType(token=None)`, `DesignUnitType(token=None)`: pass `token` as the extension metadata; expose `.token` property; `FingerprintType` unchanged. Registration with `pl.register_extension_type` is unchanged, so `schema[col]` returns the subclass with the token.
- `DataFrameChemNamespace.with_token(column: str, token: str | None) -> pl.DataFrame`: rebuilds `column` as `pl.Series(column, values, dtype=type(dtype)(token))` and returns the new frame.
- `SeriesChemNamespace.token -> str | None`.
- `oepolars.extensions.register_series_method(name, func, *, overwrite=False)` and `register_dataframe_method(name, func, *, overwrite=False)`: set the callable on `SeriesChemNamespace`/`DataFrameChemNamespace`, raising `ValueError` if the name exists and `overwrite` is false.
- Every dtype comparison in oepolars uses `isinstance(dtype, MoleculeType)` (etc.), never `==` against a fresh instance (a grep of the current tree finds no `==` comparisons against these types; the rule is added to oepolars' tests).
- `series.chem.metadata` (id-keyed) remains for compatibility but cnotebook no longer uses it.
- Tests for token survival across `filter`, `select`, `with_columns`, `sort`, `head`, `concat`, `join`, and `get_column`; release 0.4.0; cnotebook floor `oepolars>=0.4.0`.

### B6. polars adapter (`polars_ext.py`)

- Token registry: `_STATES: OrderedDict[str, ColumnState]` where `ColumnState` is a dataclass `(context: CNotebookContext, alignment_report: AlignmentReport | None)`; tokens are `uuid4().hex`; the registry is process-local and holds at most 10,000 entries (oldest evicted); `clear_column_contexts()` empties it. An unknown token resolves to a fresh local context (no error).
- Copy-on-write: every context-changing accessor (`highlight`, `set_render_options`, `clear_formatting_rules`, `align_depictions`, `recalculate_depiction_coordinates`, `copy_molecules`, `highlight_using_column`, `fingerprint_similarity`) mints a new token whose `ColumnState` is a copy of the source state (context copied with `CNotebookContext.clone()`, which keeps deferred options deferred and the scope unchanged) plus the change, and returns a new frame carrying that token. Ordinary polars transformations preserve tokens, so two derived frames never share mutable settings. `reset_depictions` returns a frame with the token cleared.
- `PolarsColumnAdapter(df, column)`: `frame` property exposes the current frame; `replace_molecules` rebuilds the column as a new series with the same dtype token; `get_context(create=True)` mints a token when absent.
- Accessor methods and public return types: `df.chem.highlight(molecule_column, pattern, ...) -> pl.DataFrame`, `df.chem.set_render_options(molecule_columns=None, **options) -> pl.DataFrame`, `df.chem.reset_depictions(molecule_columns=None) -> pl.DataFrame`, `df.chem.clear_formatting_rules(molecule_columns=None) -> pl.DataFrame`, `df.chem.align_depictions(molecule_column, ref, method=None, **kwargs) -> pl.DataFrame`, `df.chem.alignment_report(molecule_column) -> AlignmentReport | None`, `df.chem.copy_molecules(src, dst) -> pl.DataFrame`, `df.chem.highlight_using_column(...) -> pl.DataFrame` (same parameters as pandas including `color_column`), `df.chem.fingerprint_similarity(...) -> pl.DataFrame` (columns: `tanimoto_column` Float64 with nulls, `reference_similarity_column` and `target_similarity_column` as `DisplayType` series whose display proxies carry owners), `df.chem.molgrid(mol_col, ...) -> MolGrid`, `df.chem.recalculate_depiction_coordinates(molecule_columns=None, ...) -> pl.DataFrame`. Series-level: `series.chem.align_depictions(ref, ...) -> pl.Series` (new series with token) and `series.chem.molgrid(...) -> MolGrid`.
- `render_polars_dataframe(df, formatters=None, col_space=None, ctx=None, max_rows=None) -> str` over `PolarsFrameAdapter`, which classifies by `isinstance(dtype, oeplr.MoleculeType | DisplayType | DesignUnitType)`, resolves contexts by token, and renders a polars-style dtype header row through `header_extra_rows`.
- `_dataframe_column_contexts` and its helpers are deleted.
- Concatenation limit (verified on polars 1.44.1): `pl.concat` and `vstack` reject frames whose molecule columns carry different tokens (or one token and none) with a `SchemaError`, because the dtype metadata differs; `join` is unaffected. `df.chem.reset_depictions()` on both frames removes the tokens; this is documented in the migration guide (M23) and in the polars section of `docs/dataframes.rst`.

### B7. marimo adapter (`marimo_ext.py`)

- Pandas and polars table formatters build their `format_mapping` from `core.formatters` image functions wrapped in `_CtxBoundImage`, resolving contexts through `PandasFrameAdapter.context()` / `PolarsFrameAdapter.context()` (token-aware). Column widths use `make_depiction` on the first 200 rows only.
- `_attach()` is idempotent and re-runnable: it installs the `OPINIONATED_FORMATTERS` entry for `pandas.DataFrame` when pandas and oepandas are importable and already imported, and for `polars.DataFrame` when polars and oepolars are; it is invoked when marimo is imported and again whenever `pandas_ext._attach()` or `polars_ext._attach()` runs while marimo is present, so every import order (marimo first or last, pandas before or after polars) ends with the same registrations. Tests cover all six orders.
- Guarded by `marimo >= 0.13` and `hasattr` checks; if the private API is missing, it registers nothing for tables and emits one `CNotebookWarning`; frames then display through marimo's default path.
- The `pd.DataFrame._mime_` and polars `_mime_` monkey-patches are removed; bare OpenEye `_mime_` hooks stay.

### B8. Contract tests

`tests/test_frames_contract.py` builds the same molecule column (valid, invalid, `None`, over-limit, highlighted, aligned, custom image format) in pandas and polars, renders through the pandas token path, `render_table` and the marimo formatter path, and asserts identical per-cell image bytes and identical placeholder HTML.

## 6. Part C: 3dmol-js-gui 0.4.0 (upstream)

### C1. Host API (`src/api.js`)

Installed as `window.c3d` at the end of `main.js` start-up:

```ts
interface AtomInfo { serial: number; atom: string; resn: string; resi: number; chain: string; elem: string; x: number; y: number; z: number; entry: string }
window.c3d = {
  version: string,
  ready: Promise<void>,                                  // resolves after init payload applied and first render
  execute(command: string): { ok: boolean, output: string[] },   // runs a terminal command, captures printed lines
  getView(): number[],                                   // 3Dmol getView array
  setView(view: number[]): void,
  getState(): { objects: string[], selections: string[], surfaces: string[], maps: string[], isosurfaces: string[] },
  getSelection(name: string): AtomInfo[],
  pngDataUrl(): string,
  on(event: "ready" | "pick" | "view" | "selection", handler: (payload) => void): () => void  // returns unsubscribe
}
```

- `pick` payload: `{ atom: AtomInfo, modifiers: { shift, ctrl, alt, meta } }`, emitted from the existing click handler after the GUI's own handling.
- `view` payload: the view array, debounced 150 ms after the last user interaction and after `setView`/orient/zoom commands.
- `selection` payload: `{ name: string, count: number }` when a named selection is created, changed, or removed.
- `execute` returns synchronously; commands that are asynchronous internally still return `ok` immediately and report through the terminal.

### C2. New and extended commands

- `distance <selection A>, <selection B> [, <name>]`: draws a dashed cylinder between the centroids of the two selections with a label showing the distance in ångströms (2 decimals); appears in the sidebar under a "Measurements" node; `remove <name>` deletes it. Empty selections produce a terminal error and no drawing.
- Init payload entries accept `frames: true`; such an entry's data (multi-record SDF or multi-MODEL PDB) is loaded with `addModelsAsFrames` as one entry. `animate <entry> [interval_ms] [forward|backward|backAndForth]` starts animation (defaults 100 ms, forward); `animate stop` stops; `frame <entry> <n>` shows frame `n`, 0-based; an out-of-range `n` or a non-frames entry produces a terminal error and leaves the state unchanged.
- `label <selection>, <template>`: when the second argument contains `{` it is a template whose placeholders are the existing label properties (`{name} {atom} {resn} {resi} {chain} {elem} {index}`); an unknown placeholder is a terminal error; plain property names keep working.
- Init payload `operations` accept `{"op": "label", "selection", "template"}`, `{"op": "distance", "a", "b", "name"}`, `{"op": "animate", "entry", "interval", "loop"}`.

### C3. Delivery

- vitest tests: `api.js` (every method and event, using the static-offline fixture and mock viewer), `distance` (draw, name, remove, empty selection), `frames` loading, `animate` (start, stop, loop modes), `frame` (valid, out of range, non-frames entry), `label` templates (each placeholder, unknown placeholder), and the three payload operations. README section "Host API".
- Release 0.4.0; cnotebook runs `invoke update-gui --ref v0.4.0`, commits the submodule pointer and rebuilt assets.

## 7. Part D: C3D widget

### D1. `C3DWidget(anywidget.AnyWidget)` traits

| Trait | Type | Direction | Meaning |
|---|---|---|---|
| `payload` | Unicode (JSON) | Python -> JS, set before display | the `__C3D_INIT__` payload |
| `width`, `height` | Int | Python -> JS | iframe size |
| `status` | Unicode | JS -> Python | `"loading"`, `"ready"`, `"error"` |
| `status_message` | Unicode | JS -> Python | error text |
| `commands` | List(Dict) | Python -> JS | `[{"id": int, "command": str}]`; Python assigns a new list containing all unacknowledged commands |
| `command_results` | List(Dict) | JS -> Python | `[{"id": int, "ok": bool, "output": [str]}]`; JS assigns a new list |
| `view` | List(Float) | both | last view array |
| `view_origin` | Unicode | both | `"js"` or `"python"`; JS ignores changes it originated, Python ignores its own |
| `view_request` | Int | Python -> JS | counter incremented by `C3DWidget.set_view` after it validates the vector and writes `view`/`view_origin`; the front end applies Python-originated views on this trait, not on `view`, because traitlets suppresses an assignment equal to the current value while the host debounces camera events, so restoring the previously stored vector must still reach `setView` |
| `picked` | Dict | JS -> Python | `{"seq": int, "atom": AtomInfo, "modifiers": {...}}` |
| `screenshot_request` | Int | Python -> JS | counter |
| `screenshot` | Dict | JS -> Python | `{"seq": int, "png_base64": str}` on success, where `png_base64` is bare standard base64 (the `data:image/png;base64,` prefix of `pngDataUrl()` stripped, no line wrapping or trailing newline: Python decodes with `validate=True`); `{"seq": int, "error": str}` when the capture failed, which rejects every pending Python future at or below `seq` with `CNotebookError` once (an empty or invalid `png_base64` counts as a failure) |

Command protocol: every command has a monotonically increasing `id`. JS keeps `lastProcessedId`; on every `commands` change and once after `ready` (initial drain of commands queued before display) it executes every entry with `id > lastProcessedId` in order and publishes a new `command_results` list. Python removes entries from `commands` once their result arrives, so the list stays short. Tests cover commands queued before display and bursts of ten commands. The same after-`ready` drain answers a `screenshot_request` raised before the frame connected; JS remembers the last answered sequence number (seeded from the `screenshot` trait) so a re-rendered view never answers a request twice. Screenshot requests coalesce: JS answers the highest outstanding sequence with the current frame, and Python resolves every pending future whose sequence is at or below the acknowledged one with those bytes, so no request waits on a capture that never comes. Tests cover a request issued before the connection resolves and two Python requests issued before display.

### D2. JS module (`c3d/static/c3d_widget.js`)

- The Python side builds `_esm` by replacing the quoted sentinel `{"__cnotebook_assets__": null}` (exactly one occurrence, outside comments) with a JSON object `{ "threeDmol": str, "gui": str, "css": str }` read from `core/static` at class creation.
- `render({ model, el })`: creates an `<iframe>` sized from `width`/`height` (not sandboxed, because the bridge needs same-origin access to `contentWindow.c3d`), assembles the srcdoc with the same document structure as `viewer3d.render_html`, inserting the payload with `escapeScriptJson(payloadJson)`, which applies exactly the escaping of Python's `viewer3d._script_safe_json` (`<`, `>`, `&`, U+2028, U+2029 to `\uXXXX`). A shared test vector file (`tests/js/fixtures/script_json_vectors.json`) is asserted by both the Python and the vitest suites. The assets are trusted package files; the payload is the only user-derived input in the document.
- Waits for `load`, then `await iframe.contentWindow.c3d.ready`, sets `status`; boot errors set `status = "error"` and `status_message`.
- Subscribes to `c3d.on("pick")` and `on("view")`; forwards to traits with new objects. Processes `commands` per D1. Answers every unanswered `screenshot_request` with the bare base64 body of `pngDataUrl()` (prefix stripped), including one raised before the frame connected (D1), and publishes `{"seq", "error"}` when the capture throws or yields no data so Python fails fast instead of waiting for its timeout. Every JS-to-Python trait carries a `seq` (`picked`, `screenshot`) or an `id` (`command_results`), and the front end must always increment it: traitlets suppresses a notification whose value equals the previous one, so two identical successive picks or results without a new sequence number would be lost. Applies Python-originated views when `view_request` changes, reading the current `view` (the `view` trait alone is never a trigger, because an equal-valued restore does not change it).
- Every rendered view of a widget is an independent viewer document, and anywidget and marimo hand each view a fresh model proxy, so controllers cannot share state through the model object. The semantics are mirroring: every view executes every command it sees, with a per-view last processed id seeded from the highest id in `command_results` so a re-render does not repeat an answered command. Known limitation (open at the end of Task 27): because the kernel prunes a command after the first result, a slower view still executing an earlier asynchronous command can miss commands issued meanwhile, so two live views of one widget are not guaranteed identical state; the first view to answer is authoritative for the kernel, and a per-view acknowledgement protocol or single-active-view ownership would be needed to close the gap; the kernel settles a `CommandHandle` on the first result and ignores later duplicates; every view answers a `screenshot_request` and the kernel takes the first answer; pick sequences are reconciled against the current `picked.seq` immediately before each publication so they increase globally. The embedded document fills the iframe viewport so `width`/`height` changes on the iframe resize the viewer.
- Tested with vitest/happy-dom using a fake `contentWindow.c3d`, including `connectDefault` through an iframe `load` and the default `render` export's cleanup.

### D3. Python API (`c3d/c3d.py`, `c3d/widget.py`)

- `C3D(width=UNSET, height=UNSET, theme=UNSET)` resolves through `config.resolve("c3d", ...)` (A4).
- `C3D.display(static: bool | None = None)`: `None` uses the display mode snapshotted at construction (A4); widget mode returns the widget in Jupyter and `mo.ui.anywidget(widget)` in marimo; static mode returns today's iframe wrapper. When anywidget is not importable, widget mode falls back to static with one `CNotebookWarning`.
- `C3D.widget` property creates the widget lazily; `C3D.save(path) -> Path` writes `to_html()`.
- `C3D.execute(command: str) -> CommandHandle`; `CommandHandle` is awaitable (`await handle` returns `CommandResult(ok, output)`), has `.done`, `.result`, and `.add_done_callback(fn)`; results arrive through the `command_results` trait observer.
- `C3D.on_pick(callback)`, `C3D.picked -> PickEvent | None` (dataclass: `atom: dict`, `modifiers: dict`, `seq: int`).
- `C3D.view -> list[float] | None`; `C3D.set_view(view)`; `C3D.save_view(name)`, `C3D.restore_view(name)`, `C3D.views -> dict[str, list[float]]`.
- `async C3D.screenshot() -> bytes`; `async C3D.save_png(path) -> Path`; both time out after 30 s with `CNotebookError`.
- Convenience builders (each appends init operations; usable before display):
  - `color_entry(name, color, hets=True)` -> `set_color(name, color, hets)`.
  - `label_residues(selection, template="{resn}{resi}")` -> `{"op": "label"}`.
  - `measure_distance(selection_a, selection_b, name=None)` -> `{"op": "distance"}`.
  - `add_conformers(mol: oechem.OEMCMolBase, name=None, disabled=False)` -> one `MoleculeData` with `frames=True` whose data is every conformer written to one SDF string.
  - `animate(entry, interval_ms=100, loop="forward")` -> `{"op": "animate"}`; `loop` in `("forward", "backward", "backAndForth")`.
  - Contracts decided at Task 29's gate: `label_residues` and `measure_distance` take non-blank string selections only (the GUI's initialization operations reject other types, and a dict would fail only at display time); `add_conformers` requires a name unique among the viewer's loadable entries under the GUI's trimmed comparison (explicit, title-derived or the default `conformers`) and raises `ValueError` on a collision, because the GUI renames a duplicate object to `<name>_2` and a later `animate` would target the wrong entry; `animate(entry)` raises `ValueError` unless `entry` names a conformer entry added through `add_conformers`; `interval_ms` is a whole number of milliseconds within 1..2147483647.
- In marimo, `picked` and `view` are also readable through the anywidget wrapper's `.value`.
- Lifecycle (decided at Task 28's gate): a viewer is frozen once its widget exists; builder methods that change the payload inputs (molecule, design-unit, surface, map and isosurface adders, operation builders, theme, background, ui, camera defaults) raise `CNotebookError` after `C3D.widget` was created, because the widget snapshots the payload at creation and live changes go through `execute()`; static display, `to_html`, `save`, `execute`, views, picks and screenshots stay available. `C3D.close()` is terminal: it closes the widget and afterwards `widget`, widget display, `execute`, `on_pick`, `set_view`, `restore_view`, `screenshot` and `save_png` raise `CNotebookError("viewer closed")`, while `to_html`, `save`, `display(static=True)`, `view`, `views` and `picked` keep working; `close()` is idempotent. `C3DWidget.close()` sets a closed flag first, settles pending command handles with `CommandResult(ok=False, output=["widget closed"])`, rejects pending screenshot futures, clears `commands`, and afterwards `submit()` returns an already-settled `ok=False` handle and `request_screenshot()` an already-rejected future, so callbacks that fire during close cannot strand work.
- The default display gate treats a session as widget-capable only when the environment detector reports a Jupyter kernel shell or a marimo notebook; a terminal IPython session gets the static fallback. Camera vectors accept any `numbers.Real` except `bool` (NumPy scalars included) and are stored as floats.

## 8. Part E: MolGrid

### E1. `MolGridWidget` traits

| Trait | Type | Direction | Meaning |
|---|---|---|---|
| `items` | List(Dict) | Python -> JS, once | `{"i": int, "title": str | None, "smiles": str, "fields": {name: str}, "badges": [str], "cluster": str | None}` |
| `config` | Dict | Python -> JS | `{"page_size", "sort_by": {"field", "descending"} | None, "badges": [name], "search_fields": [name], "tooltip_fields": [name], "info_fields": [name], "export_columns": [name], "cluster_labels": [str] | None, "cluster_counts": bool, "theme", "static": bool, "select": bool, "information": bool, "title": bool, "image_width", "image_height"}`; the card hover renders `tooltip_fields` |
| `revision` | Int | Python -> JS | render revision; incremented by `set_render_options()`; JS drops its images and republishes `visible` when the indices changed; because the widget model suppresses a deep-equal `visible`, Python's revision push also re-renders the last known `visible` window itself and republishes `config` |
| `visible` | List(Int) | JS -> Python | indices whose images are needed now (current page and the next) |
| `images` | Dict | Python -> JS | `{"<i>": html}`; Python assigns a new dict that is the previous dict plus new keys; on a revision change Python assigns `{}` first |
| `selection` | List(Int) | both | selected indices |
| `smarts_request` | Dict | JS -> Python | `{"seq": int, "query": str, "view": str}`; `view` is a per-controller random token generated when the view mounts, and the controller seeds `seq` from the maximum of the current `smarts_request` and `smarts_result` sequences so a recreated view never repeats one |
| `smarts_result` | Dict | Python -> JS | `{"seq": int, "view": str, "matches": [int], "error": str | None}`; Python echoes `view` verbatim and a controller applies a result only when `view` is its own token and `seq` is its outstanding request, so two views of one widget never take each other's matches |
| `error` | Unicode | Python -> JS | rendering error shown in the grid |

### E2. JS module (`grid/static/molgrid.js`, `molgrid.css`)

- Renders into `el` under a root `div.cn-molgrid[data-theme=light|dark]`; `theme: "auto"` resolves from `--jp-layout-color1` luminance when present, else `prefers-color-scheme`. All colours are CSS variables on the root.
- State: query, mode (properties/SMARTS), sort, selected clusters, page, selection, images, revision. Filtering and sorting run over `items` in memory; numeric-looking field values sort numerically.
- After every state change the module renders the current page's cards (title, badges, info button + tooltip rows, checkbox, image slot) and publishes `visible` (current page plus the next page). Image slots without an image show a spinner until `images` arrives.
- All data reaches the DOM through `textContent` and `setAttribute`; image HTML is inserted with `innerHTML` only into the image slot.
- Actions menu: select all/clear/invert (matching items), copy CSV, save SMILES, save CSV; export rows come from `items` fields plus SMILES.
- Static mode (`config.static === true`): `images` is prefilled with every image; the SMARTS toggle is disabled with the tooltip "SMARTS search needs a live kernel".
- Exported as an ES module with `export default { render }` for anywidget and also self-mounts when loaded in the static document (`window.__CNOTEBOOK_MOLGRID_STATIC__` present). The static document embeds `items`, `config` and `images` with Python's `_script_safe_json`.

### E3. Python API (`grid/grid.py`)

- Constructor keeps today's parameters (configurable ones default to `UNSET` and resolve through `config.resolve("molgrid", ...)`: `n_items_per_page`, `image_format`, `theme`, `width`, `height`) and adds `theme`, `sort_by: str | tuple[str, bool] | None = None`, `badges: Sequence[str] | None = None`, `static_max_items: int = 2000`. `cluster` accepts `str | Sequence[Hashable] | Mapping[int, Hashable] | None` (sequence aligned with molecules; mapping from molecule index to label; missing entries are "Uncategorized"). Construction has no display side effect and does not import anywidget.
- `display(static=None)` (`None` uses the display mode snapshotted at construction, A4; widget mode falls back to static with a `CNotebookWarning` when anywidget is missing); `to_html()` (warns above `static_max_items`); `save(path)`; `get_selection()`, `get_selection_indices()`, `selection_frame()` (pandas: `df.iloc[indices]`; polars: `df[indices]`; raises `CNotebookError` without a source frame); `set_render_options(...)` (applies the options, clears the render cache, increments `revision`, and re-renders the currently visible indices when a widget exists); `close()`; `selection` property.
- Image rendering: `_render_item(i) -> str` uses `prepare_depiction_copy` and the existing best-fit orientation and bond-width logic on the copy; an ordered dict cache keyed by index (max 5000 entries, oldest evicted) that is cleared on every revision; page 1 and the next page are pre-rendered before display.
- `None` and invalid entries produce placeholder images and empty SMILES; `_search_smarts` validates the pattern and returns `error` for invalid SMARTS instead of an empty match list.
- Selection state lives on the instance; observers use a `weakref` to the grid so a discarded grid can be collected once its widget is closed.

### E4. Tests

- vitest: paging, sorting (numeric and string), text filtering, cluster filtering, SMARTS request/result sequencing (including repeated identical queries), selection actions, theme resolution, escaping of titles/fields, static mode, revision handling (images dropped and `visible` republished), boot without errors for non-clustered grids.
- pytest: items index, cache behaviour and invalidation on `set_render_options`, `selection_frame` for pandas and polars, `None` handling, static HTML injection regression (the payload contains `</script>` and a quoted attribute value), `to_html` size warning, constructor has no display side effect, grid module imports without pandas or anywidget.

## 9. Part F: import, coupling isolation, quality infrastructure

### F1. Import sequence (`cnotebook/__init__.py`, `_hooks.py`)

1. Configure logging (null handler), load config, apply `[render]` defaults.
2. Register IPython formatters for `OEMolBase`, `OE2DMolDisplay`, `OEDesignUnit`, `OEImage` when an IPython shell exists (`lookup_by_type` guard).
3. Register DataFrame HTML formatters by name with `html_formatter.for_type_by_name("pandas.core.frame", "DataFrame", _render_pandas)` and `("polars.dataframe.frame", "DataFrame", _render_polars)`; the callables import the adapter lazily.
4. `_hooks.on_import("oepandas", "cnotebook.pandas_ext:_attach")`, `on_import("oepolars", "cnotebook.polars_ext:_attach")`, `on_import("marimo", "cnotebook.marimo_ext:_attach")`: callbacks are dotted names resolved (and their adapter modules imported) only when the target module has finished importing, so `import cnotebook` imports none of pandas, polars, oepandas, oepolars, marimo or anywidget. The finder is a `MetaPathFinder` that, for the named modules, finds the real spec via the remaining finders and wraps `loader.exec_module` to run the callback after execution; if the module is already in `sys.modules` the callback runs immediately. `CNOTEBOOK_NO_IMPORT_HOOKS=1` disables the finder (callbacks still run for already-imported modules). `pandas_ext._attach()` and `polars_ext._attach()` end by calling `marimo_ext._attach()` when `"marimo" in sys.modules`.
5. Lazy exports through module `__getattr__`: `MolGrid`, `molgrid`, `BEST_FIT_ORIENTATION` (import `cnotebook.grid` on first access; the static grid API needs no anywidget), `C3D`, `render_dataframe`, `render_polars_dataframe`.
6. `get_env()` returns a `CNotebookEnvInfo` computed on call from `sys.modules` and installed-spec checks; `is_marimo_notebook` is `"marimo" in sys.modules and marimo.running_in_notebook()`.

Acceptance: `python -X importtime -c "import cnotebook"` shows cnotebook's cumulative time under 300 ms above `import openeye.oechem, openeye.oedepict` on the dev machine, and a test asserts that after `import cnotebook` none of `pandas`, `polars`, `oepandas`, `oepolars`, `marimo`, `anywidget` is in `sys.modules` (run in a subprocess).

### F2. Attach functions and version guards

- `pandas_ext._attach()`: idempotent; checks `oepandas.__version__ >= 3.3.0`, imports `OESeriesAccessor`/`OEDataFrameAccessor` from `oepandas.pandas_extensions`, sets the methods; any `ImportError`/`AttributeError` -> one `CNotebookWarning` "cnotebook pandas integration disabled: <reason>" and return.
- `polars_ext._attach()`: idempotent; checks `oepolars.__version__ >= 0.4.0` and uses `oepolars.extensions.register_series_method`/`register_dataframe_method` with `overwrite=True`; same warning policy.
- `marimo_ext._attach()`: as in B7.
- No other module imports those private paths.

### F3. Tests

- One regression test per Appendix A row, named as listed there, added before the fix (TDD) and asserting the corrected behaviour.
- `tests/test_core_depiction.py::test_version_bumped` is replaced by `tests/test_init.py::test_changelog_lists_current_version` (asserts `CHANGELOG.md` contains `## [<__version__>]`).
- JavaScript: root `package.json` with `vitest` and `happy-dom` dev dependencies, `npm test` running `tests/js/**/*.test.js`; `node_modules/` gitignored; `package-lock.json` committed.
- `tasks.py`: `invoke test` runs pytest then `npm test`; `invoke check` runs `ruff check`, `mypy cnotebook`, `npm test`, pytest; `invoke smoke` renders the static MolGrid and C3D documents and loads them in the Playwright headless shell (`~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell` or `$CNOTEBOOK_HEADLESS_SHELL`) asserting no `CONSOLE` error lines; skipped with a message when the shell is absent. The same smoke check is a pytest marked `browser`, deselected by default.
- Lint: ruff autofix then manual fixes to zero findings; mypy zero errors (remove the duplicate `get_ipython` definitions); both enforced in CI.
- `tests/test_packaging.py`: pyproject metadata (extras, classifiers, package-data globs match existing directories).

### F4. CI (`.github/workflows/ci.yml`)

- `lint` job: Python 3.12, `pip install ruff mypy`, run both.
- `js` job: Node 22, `npm ci`, `npm test`.
- `build` job: `python -m build` (sdist and wheel) and `twine check dist/*`.
- `docs` job: install docs requirements, `sphinx-build -W -b html docs docs/_build/html` with `autodoc_mock_imports` covering OpenEye modules (as today) so it needs no licence.
- `python` job: matrix `python: [3.11, 3.12, 3.13]` x `deps: [latest, minimum]`; job-level `env: OE_LICENSE_PRESENT: ${{ secrets.OE_LICENSE != '' }}`; steps that write the licence to `$RUNNER_TEMP/oe_license.txt`, export `OE_LICENSE`, install `.[test,dataframes,notebook]` (with `--extra-index-url https://pypi.anaconda.org/openeye/simple`; the `minimum` variant pins every floor from section 2, with `openeye-toolkits==2025.2.1` attached to each Python through the matrix `include` list rather than a matrix axis; 2025.2.1 publishes a manylinux_2_28 wheel tagged py310 through py313, so no per-Python exception exists, and any future exception is a change to the section 2 floor before it is a workflow edit; one such exception is recorded here for pandas: the section 2 floor is `pandas>=2.2.2` (2.2.0 and 2.2.1 declare `numpy<2`, which `oepandas==3.3.0`'s `numpy>=2.0.0` makes unsatisfiable), and 2.2.2 publishes Linux wheels for cp39 through cp312 only, so the `minimum` variant installs `pandas==2.2.2` on 3.11 and 3.12 and `pandas==2.2.3`, the first release with cp313 wheels, on Python 3.13, through a `pandas_min` key beside `openeye_min` in the same `include` list) and run `pytest -m "not browser"` carry `if: env.OE_LICENSE_PRESENT == 'true'`; a final step with `if: env.OE_LICENSE_PRESENT != 'true'` prints "Python tests skipped: no OE_LICENSE secret configured". The licence-bearing steps additionally require `github.event_name == 'push'`: same-repository pull-request runs do receive repository secrets, and the licence must not be exposed to code that has not yet been reviewed, so pull requests run only the non-secret jobs and the notice names that reason too. (`secrets` cannot appear in a job-level `if`; job-level `env` and step-level `if` on `env` are valid.)

### F5. Packaging

- `pyproject.toml`: drop `jinja2` from the `notebook` extra; classifiers 3.11/3.12/3.13; package-data `core/static/*`, `grid/static/*`, `c3d/static/*`; floors from section 2; `dev` extra adds `ruff`, `mypy`, `invoke`, `build`, `twine`, `pytest`.
- `.gitignore`: `node_modules/`.

## 10. Part G: documentation, examples, release

### G1. Documentation changes

- README and `docs/c3d.rst`: fix `add_style` argument order in the builder examples; add interactive C3D and MolGrid sections; document display modes and the configuration file.
- `docs/molgrid.rst`: replace the hand-written class signature with `autoclass:: cnotebook.grid.MolGrid` plus `autofunction:: cnotebook.grid.molgrid`; document `badges`, `sort_by`, `theme`, `selection_frame`, cluster forms, static export.
- `docs/rendering.rst`: correct defaults (atom_label_font_scale 1.15, device_pixel_ratio 2.0), document `render_options()`, `configure()`, warnings.
- `docs/advanced_rendering.rst`: configuration file schema, context manager, HiDPI, headless API (`render_molecule`, `save_image`), display modes, import hooks and `CNOTEBOOK_NO_IMPORT_HOOKS`.
- New `docs/configuration.rst`, `docs/migration-4.rst` (generated from Appendix B, one entry per row with before/after snippets), `docs/api/*` entries for new modules.
- `docs/dataframes.rst`: polars methods return frames; `series.chem.molgrid(frame=...)`; Styler helper; `color_column`.
- Examples: update the three marimo demos for the new APIs; re-execute the Jupyter notebooks with `jupyter nbconvert --execute --inplace` as the final task.

### G2. Changelog and release

- `CHANGELOG.md` gets `## [4.0.0] - <release date>` with `### Added`, `### Changed`, `### Fixed` (one line per Appendix A row), `### Removed`, and `### Migration` (one line per Appendix B row).
- Release order: 3dmol-js-gui 0.4.0 tag and npm version; oepolars 0.4.0 release; cnotebook 4.0.0 (`vrzn -y set 4.0.0`, changelog heading, `chore: release 4.0.0`).

## 11. Acceptance criteria

| Area | Criterion |
|---|---|
| Correctness | Every Appendix A regression test passes; the full pytest suite, vitest suites, ruff and mypy pass |
| DataFrame output | A 5000-row plain or molecule frame renders per the B1 decision table in Jupyter; polars respects its configured limit |
| Column settings | pandas: per-column image format/size honoured in Jupyter tables and in `df.chem.style()` with two differently configured columns; polars: highlight survives `filter`/`select`/`sort` and does not leak to sibling frames; marimo: polars highlights visible |
| Non-mutation | A 3D molecule keeps `GetDimension() == 3` and its atom count after being displayed, after `highlight_using_column`, and after `align_depictions` (pandas replaces column contents with copies; the caller's object is unchanged) |
| Ownership | A display column renders after `gc.collect()` with the source frame and molecules dropped (pandas and polars) |
| Security | MolGrid static HTML and C3D HTML for inputs containing `</script><img src=x onerror=1>` and `46" onmouseover="x` contain neither sequence unescaped; `render_table` escapes labels, index and dtype rows; `df.chem.style()` escapes ordinary values and both label axes |
| Notebook size | A C3D widget cell's saved output (without widget state) is under 20 KB; a 200-molecule MolGrid initial state carries only the first two pages of images |
| Import | cnotebook adds under 300 ms to `import openeye` on the dev machine and imports none of the optional libraries |
| Interactivity | Atom pick, view sync, `execute` (including commands queued before display), and `screenshot` work in JupyterLab; pick and view are reactive in marimo (manual check with the demos) |
| Compatibility | CI green on Python 3.11/3.12/3.13 with latest and minimum dependency sets when the licence secret is present; build and docs jobs green without it |
| Docs | Sphinx builds with `-W`; examples re-executed |

## 12. Risks and mitigations

- marimo trait synchronisation for Python-initiated updates (images, command results): relied upon already by the current SMARTS round trip; verified manually with the marimo demos before Part D/E are declared done; static mode is the documented fallback.
- JupyterLab "save widget state" re-inflates notebooks: documented in the migration guide with the setting to keep off.
- OpenEye API drift (fatal stubs): aligner code paths use `Match` only, and tests exercise real molecules for MCS and SMARTS alignment.
- Post-import hook interference with other import hooks: the finder only handles three module names and delegates to the remaining finders; disable switch documented.
- CI without a licence: Python job skips its test steps with a visible notice; lint, JS, build and docs jobs still gate.
- Per-viewer module transfer (0.75 MB): accepted; measured and documented.

## Appendix A. Defect ledger

Every row is fixed by the named requirement and guarded by the named regression test (JS tests live in `tests/js/`).

| ID | Location (3.1.3) | Defect | Fixed by | Regression test |
|---|---|---|---|---|
| D01 | `core/align.py:297` | MCS aligner calls the Fatal `SingleMatch` stub; kernel dies | A2 | `tests/test_align.py::test_mcss_aligner_aligns_real_molecules_without_single_match` |
| D02 | `core/render.py:256` | Displaying a molecule prepares depiction in place, destroying 3D coordinates and hydrogens | A1, 3.1 | `tests/test_render.py::test_oemol_to_html_does_not_mutate_input` |
| D03 | `pandas_ext.py:1082` | highlight_using_column stores displays without owners; rendering later hangs | 3.1, B3, B4 | `tests/test_pandas_ext.py::test_highlight_using_column_renders_after_source_dropped` |
| D04 | `grid/grid.py:1690`, `:1600` | MolGrid script and attribute injection from data | E2, E4 | `tests/test_molgrid.py::test_static_html_escapes_script_and_attribute_payloads` |
| D05 | `core/align.py:202` | SMARTS/OESubSearch aligner pattern has no 2D coordinates; alignment silently fails | A2 | `tests/test_align.py::test_smarts_aligner_aligns` |
| D06 | `__init__.py:447` | `display(df)` overrides per-column contexts | A4 | `tests/test_init.py::test_display_honours_column_contexts` |
| D07 | `pandas_ext.py:135` | pandas cell formatter drops the column context | B2, B4 | `tests/test_pandas_ext.py::test_column_render_options_affect_html` |
| D08 | `core/context.py:560` | local contexts pin `title` and `atom_label_font_scale` | A4 | `tests/test_context.py::test_local_context_defers_title_and_label_scale` |
| D09 | `marimo_ext.py:426` | polars highlights invisible in marimo; reset split | B6, B7 | `tests/test_marimo_ext.py::test_polars_highlight_visible_in_marimo_formatter` |
| D10 | `grid/grid.py:1469` | dict form of `cluster` ignored | E3 | `tests/test_molgrid.py::test_cluster_mapping_and_sequence_forms` |
| D11 | `core/convert.py:334` | 2D molecules shipped flat to 3D | A3 | `tests/test_c3d_convert.py::test_2d_molecule_gets_3d_coordinates` |
| D12 | `core/io.py:85` | multi-record SMILES parses one record | A3 | `tests/test_core_io.py::test_load_molecules_smiles_multi_record` |
| D13 | `pandas_ext.py:788`, `:799` | misspelled keyword; set mutated during iteration | B3, B4 | `tests/test_pandas_ext.py::test_dataframe_recalculate_depiction_coordinates_works` |
| D14 | `grid/grid.py:1427`, `:1105` | `None` molecule crashes MolGrid; SMARTS search swallows errors | E3 | `tests/test_molgrid.py::test_none_molecule_renders_placeholder` |
| D15 | `pandas_ext.py:1309`, `:1188` | fingerprint_similarity length mismatch and `None` dereference | B3 | `tests/test_pandas_ext.py::test_fingerprint_similarity_with_none_rows` |
| D16 | `pandas_ext.py:645`, `:642` | align_depictions aborts on `None` and drops kwargs | B3 | `tests/test_pandas_ext.py::test_align_depictions_skips_none_and_forwards_kwargs` |
| D17 | `polars_ext.py:530` | polars align prepares the reference outside the try and mutates it | B3, B6 | `tests/test_polars_ext.py::test_align_depictions_accepts_smarts_ref_without_mutation` |
| D18 | `__init__.py:288`, `marimo_ext.py:12,44` | bare-object formatters gated on oepandas; marimo hard-imports pandas | F1, B7 | `tests/test_init.py::test_bare_formatters_registered_without_oepandas` |
| D19 | `__init__.py:377` | `__getattr__` raises ImportError; `hasattr` raises | A5 | `tests/test_init.py::test_hasattr_optional_export` |
| D20 | `grid/grid.py:2236` | ReferenceError in every non-clustered grid | E2 | `tests/js/molgrid.test.js: "non-clustered grid boots without errors"` |
| D21 | `core/render.py:94` et al. | placeholders assert on `min_width None`, abort on 0 | A1 | `tests/test_render.py::test_placeholders_with_none_or_zero_min_sizes` |
| D22 | `core/context.py:254`, `grid/grid.py:1225` | `structure_scale <= 0` accepted | A4 | `tests/test_context.py::test_structure_scale_validation` |
| D23 | `pandas_ext.py:1385` | pandas 3 removed `Series._cacher` | B4 | `tests/test_pandas_ext.py::test_series_molgrid_frame_argument` |
| D24 | `grid/grid.py:824,966,972` | MolGrid instances retained forever | E3 | `tests/test_molgrid.py::test_grid_is_collectable_after_close` |
| D25 | `grid/grid.py:1820` | stale SMARTS query suppresses repeats | E1, E2 | `tests/js/molgrid.test.js: "repeated SMARTS query re-requests"` |
| D26 | `grid/grid.py:1591` | non-string column labels crash `to_html` | E3 | `tests/test_molgrid.py::test_non_string_column_labels` |
| D27 | `polars_ext.py:1128` | polars fingerprint path skips depiction preparation | B3 | `tests/test_frames_contract.py::test_fingerprint_similarity_parity` |
| D28 | `polars_ext.py:1159` | molecule copies leaked through id-keyed metadata | 3.1, B6 | `tests/test_polars_ext.py::test_fingerprint_similarity_displays_keep_molecules` |
| D29 | `pandas_ext.py:217` | caller's `formatters` dict mutated | B4 | `tests/test_pandas_ext.py::test_render_dataframe_does_not_mutate_caller_dicts` |
| D30 | `pandas_ext.py:303` | all-`None` display column fails on empty `max()` | B1, B4 | `tests/test_pandas_ext.py::test_all_none_display_column_renders` |
| D31 | `grid/grid.py:11` | grid hard-imports pandas | E3, F1 | `tests/test_molgrid.py::test_grid_module_imports_without_pandas` |
| D32 | `ipython_ext.py:45` | `lookup(type)` dead guard | F1 | `tests/test_ipython_ext.py::test_registration_uses_lookup_by_type` |
| D33 | `core/render.py:463` | wrapper upscales past `max_width`/`max_height` under auto_scale | A1 | `tests/test_render.py::test_html_wrapper_respects_max_dimensions` |
| D34 | `grid/grid.py:980` | constructor displays a widget (prints repr outside notebooks) | E3 | `tests/test_molgrid.py::test_constructor_has_no_display_side_effect` |
| D35 | `grid/grid.py:1096` | invalid SMARTS shows zero results silently | E3 | `tests/test_molgrid.py::test_invalid_smarts_reports_error` |
| D36 | package-wide | user warnings via `log.warning` | A5 | `tests/test_init.py::test_user_warnings_are_cnotebook_warnings` |
| D37 | `__init__.py:48` | stream handler attached at import | A5 | `tests/test_init.py::test_no_stream_handler_at_import` |
| D38 | `pandas_ext.py:338`, `polars_ext.py:321` | full-table dump for every DataFrame | B1 | `tests/test_pandas_ext.py::test_render_dataframe_truncates_like_pandas`, `tests/test_polars_ext.py::test_render_polars_truncates` |
| D39 | `pandas_ext.py:245`, `polars_ext.py:300` | whole-column deep copy per repr | B1 | `tests/test_pandas_ext.py::test_render_dataframe_copies_only_window` |
| D40 | `pyproject.toml` | unused jinja2 extra, 3.10 classifier, stale package-data | F5 | `tests/test_packaging.py::test_pyproject_metadata` |
| D41 | `__init__.py:181-262` | eager import of marimo, grid, oepandas at detection | F1 | `tests/test_init.py::test_import_does_not_import_optional_libraries` |
| D42 | `pandas_ext.py:196` | other cells leave `&` unescaped | B1 | `tests/test_pandas_ext.py::test_other_cells_escaped` |
| D43 | `README.md:201`, `docs/c3d.rst:291` | `add_style` argument order wrong in docs | G1 | `tests/test_docs.py::test_add_style_examples_use_style_then_selection` |
| D44 | `pandas_ext.py:29`, `polars_ext.py:31` | mypy `no-redef`; ruff baseline of 178 findings | F3 | CI lint job |

## Appendix B. Breaking-change ledger (source for `### Migration` and `docs/migration-4.rst`)

| ID | Change | Before | After |
|---|---|---|---|
| M01 | MolGrid constructor no longer displays | `MolGrid(mols)` showed a widget immediately | call `grid.display()` |
| M02 | Default display mode is widget | C3D/MolGrid output was static HTML | `display(static=True)`, `to_html()`, `save()`, or `configure(display_mode="static")` |
| M03 | `cnotebook.display(df)` honours column settings | global context overrode columns | pass `ctx=` explicitly to override |
| M04 | DataFrame output truncates | every row rendered | `render_dataframe(df, max_rows=0)` for all rows |
| M05 | Displaying a molecule never mutates it | 3D coordinates were replaced by 2D | none required; depictions use copies |
| M06 | pandas `align_depictions` and `recalculate_depiction_coordinates` replace column molecules with copies | caller's objects were modified in place | keep your own references if you relied on in-place mutation |
| M07 | pandas `series.chem.align_depictions` returns `AlignmentReport` | returned `None` | return value can be ignored |
| M08 | polars accessor methods return new frames | `df.chem.highlight(...)` mutated hidden state and returned `None` | `df = df.chem.highlight(...)` |
| M09 | polars requires `oepolars>=0.4.0` | 0.3.x | upgrade oepolars |
| M10 | `series.chem.molgrid` no longer discovers its DataFrame | used a pandas internal | `series.chem.molgrid(frame=df)` |
| M11 | `structure_scale <= 0` raises | accepted silently | use `auto_scale=True` |
| M12 | context option validation raises `ValueError` | invalid values accepted | fix the value |
| M13 | warnings are `CNotebookWarning` | logger messages | filter with the `warnings` module |
| M14 | no stream handler on the package logger | messages printed | call `cnotebook.enable_debugging()` |
| M15 | `oedu_to_disp` returns `Depiction | None` | returned `(display, ligand)` tuple or `None` | use `.display` and `.mol` |
| M16 | `render_dataframe` ignores `escape=` and merges caller formatters | `escape` forwarded | remove the argument |
| M17 | `recalculate_depiction_coordinates` keyword is `add_depiction_hydrogens` | DataFrame method spelled it `add_depction_hydrogens` (and always failed) | use the correct spelling |
| M18 | post-import hooks attach accessors | eager imports at `import cnotebook` | import order no longer matters; set `CNOTEBOOK_NO_IMPORT_HOOKS=1` to opt out |
| M19 | `get_env()` reports current state lazily | snapshot at import | call it when needed |
| M20 | `__getattr__` raises `AttributeError` for unavailable exports | `ImportError` | `hasattr` works |
| M21 | PNG rendered at device pixel ratio 2 | 1x raster | set `device_pixel_ratio=1.0` to restore |
| M22 | `MolGridWidget`/`C3DWidget` are the live outputs | iframe srcdoc outputs | none required unless you post-processed output HTML |
| M23 | polars frames with differently tokened molecule columns cannot be concatenated | no per-column tokens existed | call `reset_depictions()` on both frames before `pl.concat`/`vstack`, or apply settings after concatenating |
