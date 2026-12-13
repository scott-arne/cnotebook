# CNotebook 5.0: OpenEye or RDKit as the Chemistry Engine

Date: 2026-12-09
Status: design approved in conversation (sections 1-6); pending spec review
Repositories:

| Repository | Path | Default branch | Role |
|---|---|---|---|
| cnotebook | `/Users/johnss51/Development/python/cnotebook` | `master` | engine layer, styles, RDKit engine, adapters, 5.0.0 release |
| oepandas | `/Users/johnss51/Development/python/oepandas` | existing | `.chem` provider registry (minor release) |
| oepolars | `/Users/johnss51/Development/python/oepolars` | existing | `.chem` provider registry (minor release) |
| rdpandas | `/Users/johnss51/Development/python/rdpandas` (new) | `main` | RDKit counterpart of oepandas |
| rdpolars | `/Users/johnss51/Development/python/rdpolars` (new) | `main` | RDKit counterpart of oepolars |

## 1. Purpose

cnotebook 4.0 can only draw and process molecules with the OpenEye Toolkits: `cnotebook/__init__.py` imports `openeye` unconditionally, every core module calls OpenEye directly, and the DataFrame layer depends on oepandas/oepolars dtypes, array metadata and accessor classes. The user asked for cnotebook to work with either the OpenEye Toolkits or RDKit, for a list of what RDKit cannot do yet, and for rendering that looks the same on both engines.

This spec is the binding design for that program. It is delivered as one plan whose stages follow the dependency graph in 1.2, released together as cnotebook 5.0.0, oepandas and oepolars minor releases, and rdpandas/rdpolars 1.0.

### 1.2 Dependency graph

| Part | Requires | May run concurrently with |
|---|---|---|
| A. Engine layer, OpenEye only | spec approval | E, F, G |
| B. Style presets | A | E, F, G |
| C. RDKit rendering | B | E, F, G |
| D. RDKit features | C | E, F, G |
| E. `.chem` registry in oepandas/oepolars | spec approval | A to D |
| F. rdpandas | E | A to D, G |
| G. rdpolars | E | A to D, F |
| H. cnotebook DataFrame adapters | D, F, G | none |
| I. Packaging, docs, release | H | none |

The plan lists the stages in the order A, B, C, D, E, F, G, H, I. A session may take E to G out of that order, alongside A to D, because nothing in A to D depends on them.

### 1.1 Out of scope

- A cnotebook-owned 2D depiction renderer (rejected in Decisions).
- Converting molecules between toolkits for display.
- RDKit counterparts of OpenEye design units, scalar grids, and OEB/OEDB/OEDU formats.
- Changing what OpenEye output looks like. Under the default `openeye` style, OpenEye output is byte-identical to 4.x.
- Changes to the JavaScript of MolGrid and C3D, beyond what the browser smoke tests need to run once per engine. Both front ends already receive toolkit-neutral data (HTML image fragments and SMILES for MolGrid; SDF/PDB text and map files for C3D).

## 2. Global constraints

- Python `>=3.11`; CI exercises 3.11, 3.12 and 3.13.
- OpenEye Toolkits `>=2025.2.1` when installed; the dev venv has 2026.1.0. `OEMCSSearch.SingleMatch` is a Fatal stub in 2026.1 and must never be called (carried over from the 4.0 spec).
- RDKit floor `>=2024.09.1`. Assumption: 2024.09.1 has every RDKit API this spec names (MolDraw2D lasso highlights, `rdFingerprintGenerator.AdditionalOutput` bit paths, `rdFMCS.MCSParameters.Timeout`, CoordGen), validate via the minimum-version CI job in I3. The dev venv has 2026.09.3.
- Optional dependency floors from 4.0 still apply: `pandas>=2.2.2`, `polars>=1.44.1`, `anywidget>=0.9.0`, `ipython>=8.0.0`, `marimo>=0.13.0`.
- Toolkit imports (`openeye`, `rdkit`) are allowed only under `cnotebook/engines/openeye/` and `cnotebook/engines/rdkit/`. Everything else in cnotebook imports neither.
- Displaying, rendering or processing a molecule from one toolkit never imports the other toolkit.
- cnotebook never modifies a molecule owned by the caller (4.0 spec section 3.1); this applies to both engines.
- Every user-facing warning is a `CNotebookWarning` emitted with `warnings.warn`.
- Docstrings use reStructuredText field lists. Code passes `ruff` and `mypy` scoped to the changed files (the 4.x tree has a dirty lint baseline).
- Versions are changed with `vrzn` only. Commit messages use the repo's conventional prefixes (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `build:`, `chore:`) and carry no attribution or co-author lines of any kind.
- Before each commit, the staged diff passes `git diff --cached | python3 ~/.claude/scripts/realval-scan.py` with `hits: 0`.
- Widget state rules from 4.0 are unchanged: traits only, whole-container reassignment, offline assets.
- The HTML trust boundary from 4.0 is unchanged: the only raw HTML inserted into a document is HTML produced by cnotebook's own depiction formatters, now from either engine.

## 3. Architecture overview

```
cnotebook/
  __init__.py            no toolkit import; lazy exports; registers formatters for each available toolkit
  config.py              adds [render] engine, [render] style, [styles.<name>] tables
  engines/
    __init__.py          registry: engine_for, get_engine, default_engine, available_engines
    base.py              Engine protocol, Canvas protocol, Capability enum
    openeye/             OpenEye engine (render, style application, match, align, fingerprints, convert, io)
    rdkit/               RDKit engine (same modules) and display.py (RDKitDisplay)
  styles/
    __init__.py          Style, register_style, get_style, list_styles
    presets.py           the "openeye" preset
  core/
    types.py             ObjectKind, Color, Palette, HighlightStyle, Orientation, Match, FingerprintSpec,
                         RenderedImage, display rules, EngineCapabilityError
    context.py           CNotebookContext without OpenEye types; style option; callback entries
    render.py            Depiction, make_depiction, sizing, HTML image tags, public render API
    formatters.py, table.py, columnops.py, align.py, helpers.py, depiction.py, convert.py, io.py,
    viewer3d.py          engine-neutral; call the engine through the registry
  frames/
    providers.py         FrameProvider records for oepandas, oepolars, rdpandas, rdpolars
  pandas_ext.py, polars_ext.py, marimo_ext.py, ipython_ext.py   provider-generic adapters
  c3d/, grid/            unchanged roles; no toolkit imports
  fonts/                 bundled Liberation Sans (SIL OFL 1.1) for RDKit text
```

Layering rule: `core`, `styles`, `frames`, `grid`, `c3d` and the adapters import neither toolkit. They reach toolkit behaviour only through `engines.engine_for(obj)` or `engines.default_engine()` and the neutral types in `core/types.py`.

## 4. Part A: engine layer, OpenEye only

Part A moves every OpenEye call in cnotebook behind the engine protocol with no behaviour change. No RDKit code is written in Part A.

### A1. Golden images (first task of the program)

- Before any refactoring, render a fixed corpus from the current 4.x code into `tests/assets/golden/openeye/`. The corpus is about 50 molecules covering drug-like molecules, charged species, stereocentres and stereo bonds, macrocycles, organometallics, and molecules above `max_heavy_atoms`, plus an empty and an invalid molecule and one apo and one holo design unit.
- The options matrix covers: PNG and SVG; default sizing; explicit width, height, and both; `auto_scale` with min and max limits; `title` on and off; `structure_scale` 0.6 and 1.0; `device_pixel_ratio` 1 and 2; SMARTS highlighting in each `OEHighlightStyle`; overlay ball-and-stick; `highlight_using_column`; `fingerprint_similarity`; aligned depictions (substructure, MCS, fingerprint); each placeholder; `render_summary` in png and svg; MolGrid item HTML; and the HTML strings produced by `oemol_to_html` and the DataFrame cell formatters.
- Assumption: OpenEye PNG and SVG output is deterministic across runs and processes, validate by rendering the corpus twice in separate processes and comparing bytes before committing the goldens. If it is not deterministic, the affected artefacts are compared after normalising the varying parts (and the spec's byte-identical claim is narrowed to those artefacts in the plan).
- An invoke task `invoke golden` regenerates the goldens; tests never regenerate them. CI pins `openeye-toolkits==2026.1.0` for the golden tests.

### A2. Neutral types (`core/types.py`)

- `ObjectKind`: `MOLECULE`, `QUERY`, `DISPLAY`, `IMAGE`, `DESIGN_UNIT`.
- `Color`: frozen dataclass `(r, g, b, a=255)`. `Color.parse(value)` accepts a `Color`, `#RRGGBB` or `#RRGGBBAA`, a CSS colour name, an `(r, g, b)` or `(r, g, b, a)` tuple of ints, and, when OpenEye is installed, an `oechem.OEColor`. Anything else raises `ValueError`.
- `Palette`: an immutable sequence of `Color`. `Palette.parse` accepts a `Palette`, a sequence of colour values, and, when OpenEye is installed, an `oechem.OEColorIter`. Named palettes `LIGHT_COLORS` and `CONTRAST_COLORS` hold the colours of `oechem.OEGetLightColors()` and `oechem.OEGetContrastColors()` as constants, so both engines use the same colours.
- `HighlightStyle` (string enum): `default`, `stick`, `ball_and_stick`, `color`, `cogwheel`, `lasso`, `overlay_ball_and_stick`. `HighlightStyle.parse` accepts these strings and the OpenEye `OEHighlightStyle_*` ints, plus the 4.x strings `overlay_default` (maps to `overlay_ball_and_stick`).
- `Orientation` (string enum): `default`, `horizontal`, `vertical`, `square`. `Orientation.parse` accepts these strings and the OpenEye `OEDepictOrientation_*` ints (`Original` is an alias of `Default`). RDKit treats `square` as `default` with one `CNotebookWarning` per session (section 13, policy 3). `BEST_FIT_ORIENTATION` keeps its 4.x meaning in MolGrid.
- `Match`: frozen dataclass `(atoms: tuple[int, ...], bonds: tuple[tuple[int, int], ...])`, atom indices in the molecule's own numbering.
- `FingerprintSpec`: frozen dataclass `(type: str, num_bits: int, min_distance: int, max_distance: int, atom_type: str | None, bond_type: str | None, options: Mapping[str, Any])`. `type` is one of `path`, `circular`, `tree`, `maccs`, `lingo`, or `None` for the engine default (`tree` on OpenEye, `path` on RDKit). `atom_type`/`bond_type` take the 4.x OpenEye names (`"DefaultTreeAtom"`, `"|"`-delimited masks). `options` passes engine-specific arguments through unchanged.
- `RenderedImage`: frozen dataclass `(data: bytes, mime_type: str, logical_width: float, logical_height: float)`. It replaces the `OEImage` plus `_cnotebook_logical_size` attribute that 4.x passes around.
- Display rules (frozen dataclasses, the ordered contents of a `Depiction`):
  - `Highlight(matches: tuple[Match, ...], color: Color, style: HighlightStyle)`
  - `HighlightOverlay(matches: tuple[Match, ...], palette: Palette)`
  - `BondColors(colors: Mapping[tuple[int, int], Color], width_scale: float = 1.0)` for fingerprint-overlap colouring
  - `NativeCallback(func: Callable[[Any], None], engine: str | None)`
- Errors: `EngineCapabilityError(CNotebookError, NotImplementedError)` with attributes `feature` and `engine`; `EngineUnavailableError(CNotebookError, ImportError)` for a requested engine that is not installed or not licensed; `MixedToolkitError(CNotebookError, TypeError)` for cnotebook operations outside DataFrames that would combine molecules of both toolkits (for example aligning an RDKit molecule to an OpenEye reference). Mixed-toolkit errors from `.chem` DataFrame calls are the namespace's own class (E1), which is also a `TypeError`.

### A3. Engine protocol (`engines/base.py`)

`Engine` is a `typing.Protocol` with a `name` (`"openeye"` or `"rdkit"`) and a `capabilities: frozenset[Capability]`. Its methods, grouped:

- Objects: `kind(obj) -> ObjectKind | None`.
- Molecules: `copy(mol)`, `is_valid(mol)`, `num_atoms(mol)`, `heavy_atom_count(mol)`, `title(mol)`, `sd_data(mol) -> dict[str, str]`, `to_smiles(mol)`, `from_smiles(text)`, `from_smarts(text)`.
- Depiction: `prepare_2d(mol, *, clear_coords: bool | None, orientation: Orientation = DEFAULT, add_depiction_hydrogens: bool = True, perceive_bond_stereo: bool = True, suppress_hydrogens: bool = True)` returning a prepared copy (the `True` defaults are those of `OEPrepareDepiction(mol, clearcoords)`, which 4.x uses); `make_display(depiction, ctx, style, *, width=None, height=None)` returning the native display; `apply_rule(display, rule)` applying one display rule to a native display; `display_size(display) -> tuple[float, float]`; `copy_display(display)`; `render_display(display, ctx) -> RenderedImage`; `canvas(width, height, image_format, *, scale=1.0) -> Canvas`.
- Matching and alignment: `substructure_matches(mol, query, *, unique=True, max_matches=None) -> list[Match]`; `is_valid_query(query)`; `mcs(ref, mol, *, func, min_atoms, timeout) -> Match | None`; `align_to_substructure(mol, query) -> bool`; `align_to_mcs(mol, ref, mcs_options) -> bool`; `align_to_fingerprint(mol, ref, spec, threshold) -> bool`.
- Fingerprints: `fingerprint(mol, spec)`; `tanimoto(fp_a, fp_b) -> float`; `fingerprint_overlap(ref, mol, spec) -> dict[tuple[int, int], int] | None` (per-bond feature counts in `mol`, or `None` when the type cannot be attributed to bonds).
- 3D and I/O: `ensure_3d(mol, *, generate) -> tuple[mol, bool]` (copy and whether coordinates were generated); `conformers(mol) -> list[mol]`; `to_sdf(mol)`, `to_pdb(mol)`, `has_residue_info(mol)`; `read(text_or_bytes, fmt) -> Iterator[mol]`.
- Engines raise `EngineCapabilityError` for operations outside their capabilities.

`Canvas` protocol: `draw_text(x, y, text, *, size, color, align, bold=False)`, `draw_display(display, x, y, width, height)`, `width`, `height`, `finish() -> RenderedImage`. It covers the placeholders, the design-unit label, `summary_image` and the decision-path images.

### A4. Registry (`engines/__init__.py`)

- `engine_for(obj) -> tuple[Engine, ObjectKind] | None`. It first checks `type(obj).__module__` (OpenEye classes report the bare SWIG module names `oechem`, `oedepict`, `oegrid` and so on, so the OpenEye test is the first dotted component starting with `oe` or the prefix `openeye`; RDKit classes report `rdkit.*`; `cnotebook.engines.rdkit` marks `RDKitDisplay`) and only then imports the matching engine module, so an object of one toolkit never imports the other.
- `get_engine(name) -> Engine` raises `EngineUnavailableError` when that toolkit is missing or (OpenEye) unlicensed.
- `available_engines() -> tuple[str, ...]` probes with `importlib.util.find_spec` and does not import the toolkits.
- `engine_preference() -> str` returns the `engine` setting without importing anything: `configure(engine=...)`, then `CNOTEBOOK_ENGINE`, then `[render] engine` in the config file, then `"auto"`. Valid values: `"auto"`, `"openeye"`, `"rdkit"`; an invalid value produces one `CNotebookWarning` and `"auto"` (same handling as other config keys).
- `default_engine() -> Engine` resolves the preference lazily, on the first call that actually needs a default engine (never at import). `"auto"` picks OpenEye when it is importable and `oechem.OEChemIsLicensed()` and `oedepict.OEDepictIsLicensed()` are true, otherwise RDKit, otherwise raises `EngineUnavailableError`. Resolving `"auto"` may import OpenEye to check the licence; this happens only when cnotebook creates a molecule from text, never when it displays or processes an existing molecule.
- The default engine is used only where cnotebook creates molecules: SMILES strings passed to MolGrid, `load_molecules`, `load_molecule`, SMARTS strings compiled before a target molecule is known.
- `import cnotebook` with neither toolkit importable raises `ImportError` whose message names `cnotebook[openeye]` and `cnotebook[rdkit]`.

### A5. Context (`core/context.py`)

- `CNotebookContext` loses its OpenEye imports. Existing options keep their names, defaults, validation and deferral.
- Part A adds no `style` option; the OpenEye engine renders with the constants 4.x uses. The `style` option arrives in Part B (B2).
- `structure_scale` keeps its 4.x meaning: a multiple of the reference bond length, `oedepict.OEScale_Default` (37.5 px). From Part B on, the reference is the style's `bond_length`, which is 37.5 px in the `openeye` preset.
- Callbacks: each entry is `(func, engine)`. `add_callback(func, engine=None)` adds one; `engine=None` takes the callable's `cnotebook_engine` attribute when it has one, otherwise the callback runs on every engine; `"openeye"` or `"rdkit"` restricts it. A 4.x callback that calls OpenEye APIs on the display fails when it meets an `RDKitDisplay`; the migration notes tell users to register such callbacks with `engine="openeye"`. The `callbacks` property and setter keep their 4.x types (a tuple of callables); the setter stores each callable with its `cnotebook_engine` attribute, or `None` when it has none, so an engine restriction carried by the callable survives the legacy setter. Each callback receives the per-render native display (4.x contract unchanged for OpenEye).
- `display_options` and `effective_scale` stay as OpenEye-specific accessors, delegate to the OpenEye engine, and raise `EngineUnavailableError` when OpenEye is not installed. Their docstrings say so.

### A6. Rendering (`core/render.py`)

- `Depiction(engine, mol, ctx, rules, apply_callbacks=True)`: `mol` is the prepared copy, `ctx` the context it was made for, `rules` a tuple of display rules. The `Depiction.display` property builds the native display once and caches it, applying rules in order, then (when `apply_callbacks`) the context's callback entries for that engine. `Depiction.render(ctx=None) -> RenderedImage` and `Depiction.to_html(ctx=None) -> str`; a context passed there overrides rendering options only.
- `make_depiction(mol, *, ctx, rules=(), apply_callbacks=True)` replaces the 4.x function of the same name and accepts either engine's molecules.
- Public API accepts objects from either engine: `render_molecule`, `render_display`, `render_design_unit` (OpenEye only by nature), `save_image`, and `display`.
- New neutral names: `molecule_to_html(mol, *, ctx)`, `display_to_html(disp, *, ctx)`, `image_to_html(image: RenderedImage, *, ctx)`. The 4.x names `oemol_to_html`, `oedisp_to_html`, `oemol_to_disp`, `oedu_to_html`, `oedu_to_disp`, `oeimage_to_html` remain, accept OpenEye objects only, and are implemented through the neutral functions.
- HTML sizing (`create_img_tag`, width/height/max clamping, HiDPI `device_pixel_ratio`) is computed once from `RenderedImage` logical sizes, so both engines follow identical rules.
- Placeholders ("Empty Molecule", "Invalid Molecule", "Exceeds Max Heavy Atoms" with the optional title line, "Apo DesignUnit") are drawn through `Canvas` by the engine that owns the molecule, using the 4.x font size and colours in Part A and the style's placeholder fields from Part B on; for a `None` or non-molecule cell, the default engine draws them.

### A7. The rest of core

- `formatters.py`, `columnops.py`, `align.py`, `helpers.py`, `depiction.py`, `convert.py`, `io.py` call the engine through the registry and produce display rules instead of OpenEye callbacks. Public signatures keep accepting the OpenEye values they take in 4.x (colours, highlight style ints, orientation ints, `OESubSearch`/`OEMCSSearch`/`OEQMol` queries, fingerprint type mask names) by parsing them into the neutral types.
- `create_structure_highlighter(query, color, style)` returns a `StructureHighlighter`: a callable that takes a native display of either engine, finds the query's matches in the display's molecule through that engine, and applies a `Highlight` or `HighlightOverlay` rule with `engine.apply_rule`. Existing code that passes its result to `ctx.add_callback` or `ctx.callbacks` keeps working, now on both engines. A string query is compiled once per engine and cached on the object; an OpenEye query object (`OESubSearch`, `OEMCSSearch`, `OEQMol`) restricts the highlighter to OpenEye: the object's `cnotebook_engine` attribute is `"openeye"`, so both `add_callback` and the `callbacks` setter store it with that restriction. `columnops.highlight` stores `StructureHighlighter` entries on the column context as 4.x stores callbacks.
- `highlight_smarts(mol, smarts, ...)` works on a copy (fixes the 4.x in-place `OEPrepareDepiction`) and returns the engine's native display.
- `core/viewer3d.py` no longer imports `core/convert.py` (it imports `MoleculeData` from a toolkit-free module), so C3D imports without either toolkit's conversion code.
- OpenEye output for every golden artefact is byte-identical to A1.

### A8. Part A acceptance

- All 4.x tests pass with OpenEye installed (tests that patch OpenEye internals are updated to the engine boundary).
- The golden comparison passes.
- The import-boundary test passes: no `openeye` import outside `cnotebook/engines/openeye/`.

## 5. Part B: style presets

### B1. `Style` (`styles/__init__.py`)

Frozen dataclass. Fields and their `openeye` preset values:

| Field | Type | `openeye` value |
|---|---|---|
| `name` | `str` | `"openeye"` |
| `description` | `str` | "Current OpenEye Toolkits default look" |
| `atom_colors` | `Mapping[int, Color]` | `oedepict.OEGetDefaultAtomColor(z)` for z in 1..118 |
| `default_atom_color` | `Color` | OpenEye default for unknown elements |
| `bond_color` | `Color` | black |
| `background` | `Color \| None` | OpenEye default image background |
| `font_family` | `str` | `"sans"` (OpenEye Arial; RDKit bundled Liberation Sans) |
| `title_location` | `"top" \| "bottom" \| "hidden"` | `"top"` |
| `title_color` | `Color` | black |
| `title_height` | `float` | `OE2DMolDisplayOptions().GetTitleHeight()` (10.0) |
| `atom_label_font_size` | `float` | `OE2DMolDisplayOptions().GetAtomLabelFont().GetSize()` (12) |
| `bond_length` | `float` | `oedepict.OEScale_Default` (37.5 px) |
| `bond_width` | `float` | default bond pen width (2.0) |
| `bond_width_scaling` | `bool` | `False` |
| `double_bond_offset` | `float` | measured from OpenEye SVG output when the preset is written, as a fraction of `bond_length` |
| `wedge_style` | `"standard" \| "fancy"` (OpenEye's hashed-wedge drawing style, `OEAtomStereoStyle_HashWedgeStyle_*`) | OpenEye default (`fancy`) |
| `aromatic_style` | `"kekule" \| "circle"` | OpenEye default (`GetAromaticStyle()`) |
| `hydrogen_style` | `str`, a `+`-joined set of hydrogen flag names | OpenEye default (`GetHydrogenStyle()`, `"implicit_hetero+explicit_all"`) |
| `margin` | `float` | `OE2DMolDisplayOptions` default margin (5.0 px) |
| `highlight_color` | `Color` | `OELightBlue` |
| `highlight_palette` | `Palette` | `LIGHT_COLORS` |
| `contrast_palette` | `Palette` | `CONTRAST_COLORS` |
| `highlight_style` | `HighlightStyle` | `color` (the style `OEHighlightStyle_Default` denotes; both constants are 1) |
| `placeholder_font_size` | `float` | 14 |
| `placeholder_colors` | `Mapping[str, Color]` | empty and exceeds: `OEDarkBlue`; invalid: `OERed`; design-unit label: `(180, 180, 180, 128)` |
| `engine_overrides` | `Mapping[str, Mapping[str, Any]]` | `{"rdkit": {...}}` with the calibration constants from C3 |

`Style.derive(name, **changes) -> Style` returns a copy with a new name and changed fields; unknown field names raise `TypeError`, and `name` cannot appear in `changes`.

`highlight_style` is used only when a caller passes `HighlightStyle.DEFAULT` (or `OEHighlightStyle_Default`). Function-level defaults stay as in 4.x and do not read the style: `highlight_smarts` defaults to `stick`; the accessor `highlight`, `highlight_using_column` and `create_structure_highlighter` default to `overlay_ball_and_stick` (4.x `"overlay_default"`).

### B2. Registry and presets

- `register_style(style, *, replace=False)`; registering an existing name without `replace=True` raises `ValueError`; `"openeye"` cannot be replaced.
- `get_style(name_or_style) -> Style`; unknown name raises `ValueError` listing known names.
- `list_styles() -> tuple[str, ...]`.
- `CNotebookContext` gains the deferred option `style: str | Style`, default `"openeye"`, validated by `get_style` (unknown name raises `ValueError`). `copy()`, `clone()`, `reset()` and `create_local_context()` handle it like every other option.
- Config file: `[styles.<name>]` tables with a required `base` key (an already-defined style name) and any `Style` field except `name` as overrides; the table name is the style's name. Colours are strings parsed by `Color.parse`. Tables are applied in file order after built-ins. Errors (unknown base, unknown field, invalid value) produce one `CNotebookWarning` naming the table and the style is skipped.
- `configure(style=...)`, `render_options(style=...)`, per-column `set_render_options(style=...)` and `[render] style` set the context option.
- `styles/presets.py` defines `openeye` with hard-coded constants. A test compares each OpenEye-derived constant with the installed OpenEye at runtime and fails on a difference.

### B3. OpenEye application

- The OpenEye engine turns a style into `OE2DMolDisplayOptions` and per-atom colours. Under the `openeye` style every golden artefact stays byte-identical.
- Under any other style the OpenEye engine applies every field it can express; fields it cannot express (none expected for presets derived from `openeye`, but possible for future presets) produce one `CNotebookWarning` per field per session.

## 6. Part C: RDKit rendering

### C1. RDKit engine basics (`engines/rdkit/`)

- Kinds: a `Chem.Mol` is `QUERY` when any atom or bond has a query (`HasQuery()`), otherwise `MOLECULE`. `RDKitDisplay` is `DISPLAY`. RDKit has no `IMAGE` or `DESIGN_UNIT` kind.
- Validity: a `Chem.Mol` with atoms that sanitizes on a copy is valid; zero atoms is empty; a sanitization failure is invalid. `None` cells keep their 4.x handling.
- Title: `_Name` property; SD data: all string properties except private ones.
- 2D preparation: on a copy; `rdDepictor.SetPreferCoordGen(True)` for the call only, saving the caller's previous setting (`GetPreferCoordGen()`) and restoring it in a `finally` block (a test checks restoration after both success and an exception); keep existing 2D coordinates when `clear_coords is None` and the molecule has a 2D conformer; orientation `horizontal`/`vertical` rotates the coordinates so the principal axis lies along x or y; `add_depiction_hydrogens` adds explicit hydrogens on stereocentres that need them for wedging; `perceive_bond_stereo` runs `WedgeMolBonds`; `suppress_hydrogens` runs `RemoveHs`. Assumption: CoordGen plus a principal-axis rotation for `default` approximates OpenEye's default orientation, validate via the C4 gallery.

### C2. `RDKitDisplay` (`engines/rdkit/display.py`)

- Fields: `mol` (prepared copy), `width`, `height`, `draw_options` (a snapshot of the `MolDrawOptions` values the style produced, as a dict), `title`, `highlight_atoms`, `highlight_bonds`, `atom_colors`, `bond_colors`, `atom_radii`, `multi_highlights` (for overlay and lasso), `style_name`.
- Methods: `copy()`, `render(image_format, scale) -> bytes`. Properties `mol`, `width`, `height` satisfy the rdpandas/rdpolars `MolDisplay` protocol (F2). Context callbacks with `engine in (None, "rdkit")` receive it and may change its fields.
- Rendering: `MolDraw2DCairo` (PNG) or `MolDraw2DSVG` (SVG) at `width * scale` by `height * scale`; title drawn by cnotebook in a band of the style's `title_height` above (or below) the structure using the bundled font; structure drawn in the remaining panel with `SetOffset`; background cleared over the whole canvas.

### C3. Style application on RDKit

- `MolDrawOptions` mapping: `updateAtomPalette(atom_colors)`; `fixedBondLength = bond_length * structure_scale` (unless `auto_scale`); `bondLineWidth = bond_width`; `scaleBondWidth = bond_width_scaling`; `multipleBondOffset` from `double_bond_offset`; `padding` from `margin`; `setBackgroundColour` or transparent; `addStereoAnnotation = False`; `fontFile` = bundled Liberation Sans; `minFontSize`/`maxFontSize`/`fixedFontSize` from `atom_label_font_size * atom_label_font_scale`; aromatic and hydrogen style mapped where RDKit supports them (`prepareMolsBeforeDrawing`, `kekulize`).
- Canvas sizing follows the same rules as `CNotebookContext.create_molecule_display`: fixed scale sizes the canvas from coordinate extents times the scaled bond length plus margins and title band; `auto_scale` fills the requested canvas and applies min/max width/height as 4.x does.
- Calibration constants that only RDKit needs (for example font size correction, offset tweaks) live in the `openeye` preset's `engine_overrides["rdkit"]` and are set during C4.

### C4. Parity measurement

- `scripts/parity_gallery.py` renders the A1 corpus on both engines and writes a side-by-side HTML gallery (PNG and SVG, with and without highlights). The user reviews the unhighlighted gallery before Part C is accepted; RDKit highlighting is built in Part D, so the user reviews the highlighted gallery before Part D is accepted (D10).
- Automated tests give both engines the same 2D coordinates (OpenEye's prepared coordinates transferred through a molblock) and assert, per corpus molecule under the `openeye` style:
  - canvas logical size within 5%
  - mean drawn bond length within 3%
  - bond stroke width within 0.5 px
  - atom label glyph height within 10%
  - every element colour in the drawing is the style's colour for that element
  - title band position and height within 2 px
- Measurement uses SVG output parsed for path and text geometry; the test helper lives in `tests/parity.py`.

#### C4 checkpoint outcome (Task 22, 2026-12-10)

The user reviewed the unhighlighted gallery and the 57 `KNOWN_GAPS` entries left after calibration (all four `engine_overrides["rdkit"]` values stayed neutral). Drug-sized molecules are close enough, including double-bond spacing, wedges and hashes, and charge and isotope labels; no override tuning follows. One task (Task 57) runs before Stage 5:

- **Minimum canvas.** OpenEye gives very small molecules a minimum canvas (about 56x63 px at the default size), and RDKit had none, so methane, helium, ethane, H2, metal complexes and salts drew 20-86% smaller on RDKit and their title bands were misplaced. Task 57 probes OpenEye's rule (structure scale, title on and off, `auto_scale` and fixed scale) and applies the same rule in the RDKit layout.
- **PNG density.** OpenEye PNGs carry 144-dpi density metadata at device pixel ratio 2 and RDKit PNGs carried none, so a saved RDKit PNG opened at double size in viewers that honour the metadata. RDKit PNGs get the same metadata.
- **Bond-length metric.** The parity bond length is measured from atom coordinates times the drawing scale instead of drawn segments, so label-shortened and inner double-bond lines no longer produce false gaps.
- **Quinine.** RDKit drew quinine about 11% wider with 9% longer bonds; Task 57 finds the cause and fixes it if it is a renderer defect, otherwise documents it.
- **Accepted differences.** Title-box offsets that remain after the minimum-canvas fix (up to about 6 px on large molecules), the two 1 px stroke-width gaps and the orientation of freshly computed coordinates (CoordGen with the long axis horizontal; aspirin from SMILES is portrait on OpenEye and landscape on RDKit) stay documented in `KNOWN_GAPS` or as known differences. The C4 tolerances are not relaxed.

### C5. Notebook integration for RDKit

- IPython: `for_type_by_name("rdkit.Chem.rdchem", "Mol", ...)` and the same for `RDKitDisplay`, registered only when RDKit is importable. cnotebook's formatter takes precedence over RDKit's `IPythonConsole` `_repr_*_` patches because IPython checks type printers first; a test covers a session where `rdkit.Chem.Draw.IPythonConsole` was imported before and after cnotebook.
- marimo: `_mime_` on `Chem.Mol` and `RDKitDisplay`.
- `display(obj)` dispatches through `engine_for`.

### C6. Part C acceptance

- C4 metric tests pass; the user has reviewed the gallery.
- `render_molecule`, `save_image`, `display`, IPython and marimo formatters work in an environment with only RDKit installed.

## 7. Part D: RDKit features

### D1. Highlighting

- `stick`, `ball_and_stick` and `color` map to `highlightAtoms`/`highlightBonds` with colour and radius settings chosen to match OpenEye's look (calibrated in the gallery).
- `overlay_ball_and_stick` maps to multi-colour highlighting (`DrawMoleculeWithHighlights`), cycling the palette like OpenEye.
- `lasso` maps to RDKit's lasso multi-colour highlight style.
- `cogwheel` falls back to `ball_and_stick` with one `CNotebookWarning` per session.
- `default` resolves to the style's `highlight_style`.

### D2. Alignment (`core/align.py`)

- Substructure aligner: `GenerateDepictionMatching2DStructure` with the query's 2D coordinates.
- MCS aligner: `rdFMCS.FindMCS` with `MCSParameters.Timeout` (default 2 s, overridable through `create_aligner(..., timeout=)`); the 4.x `func` parameter keeps its values and its default (`"bonds_and_cycles"`): `atoms` uses RDKit's default atom maximisation, `bonds` sets `MaximizeBonds`, and `atoms_and_cycles` / `bonds_and_cycles` add `CompleteRingsOnly` and `RingMatchesRingOnly`; `min_atoms` is honoured; the MCS is then used as a substructure template. When the timeout expires, RDKit returns the best MCS found so far with `canceled=True`; the aligner uses it if it has at least `min_atoms` atoms and otherwise treats the molecule as not aligned (`False`, counted in `AlignmentReport.failed`). A canceled search logs one DEBUG message and emits no warning. A test forces cancellation with a very small timeout.
- Fingerprint aligner: raises `EngineCapabilityError` on RDKit when requested explicitly (`method="fingerprint"`). For a molecule reference with `method=None`, RDKit uses the MCS aligner.
- `AlignmentReport` semantics are unchanged.

### D3. Fingerprints

- `path` maps to the RDKit topological fingerprint generator (`minPath`, `maxPath`, `fpSize`); `circular` maps to Morgan (`radius = max_distance`, `fpSize`); `maccs` maps to RDKit MACCS keys (167 bits; definitions differ from OpenEye's 166).
- `tree` and `lingo` raise `EngineCapabilityError`. A non-default `atom_type` or `bond_type` raises `EngineCapabilityError`; RDKit generator arguments go in `FingerprintSpec.options`.
- `fingerprint_overlap` for `path` uses `AdditionalOutput` bit paths; for `circular` it uses the bit info map and counts each bond inside a shared environment. `maccs` returns `None` (not attributable), as `lingo` does on OpenEye today.
- `fingerprint_similarity` colours bonds through a `BondColors` rule with the 4.x gradient (pink tint, yellow, dark green), drawn as bond highlights under the structure.
- The polars `fptype` Literal and the pandas signature accept exactly the names above plus `None`.

### D4. SMARTS search and queries

- `substructure_matches` uses `GetSubstructMatches` on the molecule as sanitized by RDKit. No `OEPrepareSearch` equivalent exists; the docs list the known cases where OpenEye and RDKit disagree, each backed by a test that records the RDKit behaviour.
- MolGrid's `search_smarts` uses the same call. Query molecules as targets are skipped as in 4.x.

### D5. `recalculate_depiction_coordinates`

- Maps to `prepare_2d` options in C1 on both engines.

### D6. Loading (`core/io.py`)

- `load_molecules(..., engine=None)` and `load_molecule(..., engine=None)` gain an `engine` argument; `None` means the default engine.
- RDKit formats: `smiles` (line by line, 1-based error line numbers as in 4.x), `inchi`, `sdf`, `mol`, `mol2` (as far as `MolFromMol2Block` parses), `pdb`. `oeb` raises `EngineCapabilityError`.
- `load_design_unit` requires OpenEye and raises `EngineUnavailableError` without it. The two errors differ by cause: `EngineUnavailableError` means the only engine that can do the job is not installed or not licensed (design units exist only in OpenEye); `EngineCapabilityError` means the engine handling the object or request is present but lacks the feature (for example `fptype="tree"` on an RDKit molecule, or `load_molecules(..., format="oeb", engine="rdkit")`).

### D7. C3D conversion (`core/convert.py`)

- `ensure_3d` on RDKit: `AddHs`, `EmbedMolecule` with ETKDGv3 and a fixed seed, on a copy; the warning text names ETKDG instead of Omega.
- PDB when the molecule has residue information (`PDBResidueInfo` on more than one standard amino-acid residue), otherwise SDF, matching 4.x's choice.
- `add_conformers` accepts an RDKit Mol with two or more conformers and writes one SDF record per conformer.
- `add_design_unit` and `OEScalarGrid` maps remain OpenEye-only; path-based maps work on both.

### D8. MolGrid

- Item rendering, best-fit orientation, scale fitting and bond-width scaling go through the engine (`prepare_2d` with orientation, `make_display` with the grid's width and height and the style's margin). The 3% grid margin and the best-fit rule (choose the orientation with the larger fitted scale) are unchanged.
- Item metadata uses `to_smiles`, `title` and `sd_data`.
- Input lists may mix toolkits; each item renders with its own engine. SMILES strings are parsed by the default engine.

### D9. Summary images (`core/depiction.py`)

- `highlight_alerts`, `render_path`, `summary_image` and `render_summary` work through `Depiction` rules and `Canvas`. `AlertGroup` and `Terminal` colours accept any `Color.parse` input.

### D10. Part D acceptance

- Every engine-neutral feature test passes on both engines.
- Every row of the capability table in section 13 has a test asserting the documented behaviour on RDKit.
- The user has reviewed the highlighted half of the C4 gallery.

## 8. Part E: `.chem` provider registry in oepandas and oepolars

### E1. `_chem_namespace.py` (protocol v1)

One module, identical byte for byte in oepandas, oepolars, rdpandas and rdpolars (the pandas and polars flavours live in the same file behind lazy imports of whichever DataFrame library the package uses). It defines:

- `CHEM_PROTOCOL = 1`.
- `register_provider(library, provider)` where `library` is `"pandas"` or `"polars"` and `provider` declares: a name (`"oepandas"`, `"rdpandas"`, ...), the toolkit (`"openeye"` or `"rdkit"`), `owns_dtype(dtype) -> bool`, and the provider's Series and DataFrame (and, for polars, LazyFrame) namespace classes.
- On first registration for a library it registers a dispatching `.chem` accessor (pandas `register_series_accessor`/`register_dataframe_accessor`; polars `register_series_namespace`/`register_dataframe_namespace`/`register_lazyframe_namespace`) whose class carries `__chem_protocol__ = 1` and the provider table. Later registrations find the existing accessor through that attribute and add to its table.
- Toolkit resolution for columns no provider owns (plain strings, bytes, objects): an explicit `toolkit=` keyword wins; otherwise the library's preferred toolkit from `set_default_toolkit(library, preference)`, where `preference` is a toolkit name or a zero-argument callable returning one, called only when a call needs it; otherwise the first registered provider. With a single provider registered, `toolkit=` is optional and everything behaves as in the oe packages today. The dispatcher strips `toolkit=` before calling the provider, so provider methods never see it. cnotebook registers a callable that resolves its own engine preference lazily (A4), so importing cnotebook imports no toolkit.
- Series dispatch: the provider whose `owns_dtype` accepts the Series dtype handles the call; a Series no provider owns goes to the provider chosen by toolkit resolution.
- DataFrame dispatch: for a method that names columns, each owned column contributes its provider's toolkit and unowned columns contribute nothing; if the owned columns span more than one toolkit, `MixedToolkitError`; if they share one toolkit, that provider handles the call (an explicit `toolkit=` that disagrees raises `MixedToolkitError`); if no named column is owned (for example `df.chem.as_molecule("smiles")`), toolkit resolution chooses. A method that scans all molecule columns (`detect_molecule_columns`, `filter_valid`, writers) applies the same rule to every owned column in the frame; `detect_molecule_columns` on a frame with no owned columns uses toolkit resolution.
- Errors: the module defines `ChemNamespaceError(Exception)` and `MixedToolkitError(ChemNamespaceError, TypeError)`. Because every dispatch runs in the copy of the module that registered the accessor, raised errors are always that copy's classes. The accessor class exposes them as `chem.ChemNamespaceError` and `chem.MixedToolkitError` (for example `pd.Series.chem.MixedToolkitError`), and each package exports `chem_namespace_errors(library)`, which returns the classes of the active accessor, so callers catch the right class whichever package registered first. Catching `TypeError` also works.
- `register_series_method(name, func)` and `register_dataframe_method(name, func)` (and LazyFrame for polars): toolkit-independent methods that third parties (cnotebook) add to `.chem`; they take precedence over provider methods of the same name only if registered with `overwrite=True`.
- If `.chem` is already registered by a class without `__chem_protocol__`, registration raises `ImportError` asking for the minimum oepandas/oepolars version that implements protocol v1.

### E2. Conformance suite

`tests/test_chem_namespace_conformance.py`, identical in all four packages, exercises the module with stub providers: first and second registration in both orders, dispatch by dtype, toolkit resolution for unowned Series and DataFrame columns (explicit keyword, string preference, callable preference called lazily, first-provider fallback), named-column calls mixing owned and unowned columns, mixed-toolkit rejection, the error classes reached through `chem_namespace_errors`, third-party methods, protocol mismatch. A test in each package checks that its copy of `_chem_namespace.py` hashes to the value recorded in the suite.

### E3. oepandas and oepolars changes

- Register their existing accessor classes as providers instead of registering `.chem` directly. Behaviour for an OpenEye-only user is unchanged; the full existing test suites pass.
- `oepolars.extensions.register_series_method`/`register_dataframe_method` stay as thin wrappers over the protocol functions.
- Released as oepandas 3.4.0 and oepolars 0.6.0 (minor bumps with vrzn).

## 9. Part F: rdpandas

### F1. Package

New repository `/Users/johnss51/Development/python/rdpandas`, branch `main`, layout and tooling copied from oepandas (setuptools, `vrzn.toml`, `tasks.py`, ruff, mypy, pytest, CI). Requirements: `pandas>=2.2.2`, `numpy>=2.0.0`, `rdkit>=2024.09.1`, `more-itertools`. Version starts at 0.1.0.

### F2. Types

- `MoleculeDtype` (registered name `rdmolecule`), `MoleculeArray` of `Chem.Mol`; `QueryDtype` (`rdquery`), `QueryArray`; `DisplayDtype` (`rddisplay`), `DisplayArray`; `FingerprintDtype` (`rdfingerprint`), `FingerprintArray` of `ExplicitBitVect`. No design-unit dtype.
- Arrays carry a `.metadata` dict with the same semantics as oepandas (copied on copy, preserved through take/slice/concat as oepandas does).
- `MolDisplay` protocol (`typing.Protocol`, runtime-checkable): properties `mol` (a `Chem.Mol`), `width`, `height`, and `copy()`. `DisplayArray` accepts any object satisfying it and `None`.
- Copy semantics: `Chem.Mol(mol)` copies molecules including conformers and properties.

### F3. Parity table

Every public oepandas 3.3.2 name has the rdpandas behaviour below. "Same" means the same name, parameter names and positions, and semantics, with RDKit objects; every OpenEye-specific parameter behaves as F4 specifies.

| oepandas | rdpandas |
|---|---|
| `MoleculeDtype`, `MoleculeArray`, `MoleculeType` | same |
| `QueryDtype`, `QueryArray`, `QueryFormat` | same; query formats are SMARTS and query molblocks |
| `DisplayDtype`, `DisplayArray` | same, holding `MolDisplay` objects |
| fingerprint dtype and array | same, `ExplicitBitVect` |
| `DesignUnitDtype`, `DesignUnitArray` | none (OpenEye only) |
| `read_sdf`, `read_smi`, `read_molecule_csv` | same |
| `read_oeb`, `read_oedb`, `read_oedu` | none |
| `FileError`, `UnsupportedFileFormat`, `util` | same names; `util` holds RDKit format helpers |
| Series `.chem`: `metadata`, `copy_molecules`, `is_valid`, `as_molecule`, `as_query`, `to_molecule`, `to_molecule_bytes`, `to_molecule_strings`, `to_smiles`, `substructure_search`, `substructure_filter`, `create_fingerprints`, `create_numpy_fingerprints` | same; `to_molecule_bytes` uses `Mol.ToBinary()`; fingerprint types per D3 |
| Series `.chem`: `copy_design_units`, `get_ligands`, `get_proteins`, `get_components`, `as_design_unit` | none |
| DataFrame `.chem`: `as_molecule`, `as_query`, `filter_valid`, `substructure_search`, `substructure_filter`, `detect_molecule_columns`, `to_sdf`, `to_smi`, `to_molecule_csv` | same |
| DataFrame `.chem`: `to_oedb`, `to_oeb`, `as_design_unit` | none |
| `Dataset` helper (`add`, `keys`, `pop`, `to_series_dict`, `is_mol_col`, `resolve_primary_mol_column`) | same |

The plan's first rdpandas task checks this table and F4 against the oepandas source at that time; any public name or parameter added to oepandas since 3.3.2 gets a row before implementation starts.

### F4. Parameter compatibility (rdpandas and rdpolars)

General rules:

1. Each RDKit package mirrors its own counterpart (rdpandas mirrors oepandas, rdpolars mirrors oepolars), including the places where the two oe packages differ from each other (keyword-only versus positional parameters, `''` versus null for a missing SMILES, oepolars choosing the file format from the extension), except where this section says otherwise.
2. Parameter names and positions are kept. A parameter whose OpenEye meaning has an RDKit equivalent is mapped. A parameter without one keeps its name, accepts only its neutral value (listed below), and raises `UnsupportedOptionError(ValueError)` for anything else; the message names the parameter and, when one exists, the RDKit option to use instead. `UnsupportedOptionError` lives in `rdpandas.exception` and `rdpolars.exceptions`.
3. Integers that stood for OpenEye constants (formats, flavours, SMILES flags, fingerprint masks, design-unit masks) are never accepted.
4. RDKit-specific settings travel in keyword-only dict parameters appended to the signatures that need them: `reader_options` (readers: passed to `SDMolSupplier`, `SmilesMolSupplier` or `SmilesParserParams`), `writer_options` (writers: passed to `SDWriter`, `SmilesWriter`, `MolToMolBlock`), `smiles_options` (`to_smiles`, `add_smiles`, `write_molecule_csv`: passed to `MolToSmiles`), and `fingerprint_options` (fingerprint functions: passed to the fingerprint generator). Appending keyword-only parameters keeps every oe-style call working that uses no OpenEye-specific value.

| Parameter (functions) | rdpandas / rdpolars behaviour |
|---|---|
| `molecule_format` and other format arguments (`as_molecule`, `to_molecule`, `to_molecule_bytes`, `to_molecule_strings`, `to_molecule_csv`, `to_smi`, `secondary_molecules_as`, `read_molecule_csv` dict values, `util.get_format`) | Format names: `smiles` (aliases `smi`, `ism`, `can`), `cxsmiles`, `sdf` (aliases `sd`, `mol`), `mol2` (read only), `pdb`, `inchi`, and `rdkit` (binary `Mol.ToBinary()` with all properties, base64-encoded in string outputs; it takes the place of `oeb`/`oez`). File extensions resolve to these names. `None` means `smiles`. `oeb`, `oez`, `oedb`, `oedu` and integers raise `UnsupportedOptionError`. In `read_molecule_csv`, dict values are used as the per-column format (oepandas ignores them). `util.get_oeformat` becomes `util.get_format`, returning a `FileFormat` with a format name. |
| `flavor` on readers and writers (`read_smi`, `read_sdf`, `to_smi`, `to_sdf` `secondary_molecule_flavor`, `to_molecule_*`, `write_sdf`, `write_smi`) | `None` only; use `reader_options` / `writer_options`. The rdpandas `read_sdf` default is `None` (oepandas: `OEIFlavor_SDF_Default`). |
| `flavor` on `to_smiles`, `smiles_flavor` on `write_molecule_csv` | Default `None`, meaning canonical isomeric SMILES; other values raise; use `smiles_options`. |
| `cx` (`read_smi`) | Supported through `SmilesParserParams.allowCXSMILES`. |
| `add_smiles`, `add_inchi_key` | RDKit canonical isomeric SMILES and `MolToInchiKey`. Strings differ from OpenEye's; documented. |
| `conformer_test` (`read_sdf`) | Follows what oepandas 3.3.2 does (probed with OpenEye 2026.1 on three ethanol records titled `eth`, `eth`, `other`: `default` gives 3 molecules, `absolute` [2, 1], `absolute_canonical` [3], `isomeric` [2, 1], `omega` [2, 1]). Consecutive records merge into one multi-conformer `Chem.Mol` when they match: `default`, never; `absolute`, same title and the same atoms and bonds in the same order (element, formal charge, isotope, bond order); `absolute_canonical`, the same canonical non-isomeric SMILES, title ignored; `isomeric`, as `absolute` and the same canonical isomeric SMILES; `omega`, as `isomeric` after removing an Omega `_N` title suffix. The first record's properties are kept. |
| `read_sd_data`, `sd_data`, `usecols` | SD tags become molecule properties and columns; same filtering. |
| `title_column`, `no_title` | The `_Name` property; `no_title` clears `_Name` (RDKit conformers carry no titles). |
| `molecule_type`, `MoleculeType`, `MoleculeTypeKind` | `DEFAULT`, `"mol"` (`Chem.Mol`), `"rwmol"` (`Chem.RWMol`), or the class. OpenEye names (`"oemol"`, `"oegraphmol"`, `"oeqmol"`) raise. |
| `query_format`, `QueryFormat` | `SMARTS` (`MolFromSmarts`). `SMIRKS` raises `UnsupportedOptionError` (RDKit parses SMIRKS as reactions, not query molecules). |
| `pattern` (`substructure_search`, `substructure_filter`) | A SMARTS string or a `Chem.Mol`; OpenEye objects raise `TypeError`. Matching uses `HasSubstructMatch` with RDKit defaults. `None` and invalid rows give `False` (oepandas currently fails on them). |
| `adjustH` | `False` only; `True` raises. |
| `fptype`, `num_bits`, `min_distance`, `max_distance` | As cnotebook D3. `maccs` ignores `num_bits` and the distances, as oepandas does. |
| `atom_type`, `bond_type` | Optional, default `None` (RDKit defaults). OpenEye names and masks raise; RDKit atom and bond invariants go in `fingerprint_options`. |
| `desalt` | `rdMolStandardize.LargestFragmentChooser` on a copy. Stored molecules are never modified (both oe packages modify them in place). `None` rows give `None`. |
| `metric` (`pdist`, `fpdist`) and comparison helpers | `tanimoto`, `dice`, `cosine` from RDKit `DataStructs`; `euclidean` and `manhattan` from bit counts using the formulas OpenEye documents for `OEEuclid` and `OEManhattan`; `jaccard` as `1 - tanimoto`. Similarities and distances are classified as in oepolars. A test compares every metric with OpenEye on a fixed fingerprint set when both toolkits are installed. |
| Hex strings (`to_hex_strings`, fingerprint `from_sequence_of_strings`) | RDKit FPS hex (`BitVectToFPSText`, `CreateFromFPSText`); not interchangeable with OpenEye hex. `get_openeye_fp_info` has no counterpart. |
| `generic_data`, `read_generic_data`, `write_generic_data`, `combine_tags`, `sd_prefix`, `generic_prefix`, design-unit `mask` | Belong only to OEB, OEDB, OEDU and design-unit functions, which have no counterpart. |
| Parquet (rdpolars `read_parquet`, `scan_parquet`, `write_parquet`) | Molecule columns hold `Mol.ToBinary()` with all properties pickled. Files are not readable by oepolars and the reverse. |
| `detect_molecule_columns` | Object columns whose sampled values are mostly `Chem.Mol`; rdpolars also detects SMILES string columns with `MolFromSmiles`, as oepolars does with OpenEye. |
| `from_pandas` (rdpolars) | Converts rdpandas columns by dtype class, fingerprint columns included. |

Defects in the oe packages that the RDKit packages do not copy: `substructure_search` failing on `None` rows (oepandas), `desalt` modifying stored molecules (both), and parameters accepted but ignored (`read_molecule_csv` dict values, a string `secondary_molecule_flavor`).

### F5. Tests

The oepandas test suite is the template: each oepandas test for a supported feature has an rdpandas counterpart. Plus the E2 conformance suite, tests for the `MolDisplay` protocol, and one test per F4 row asserting the mapped behaviour or the `UnsupportedOptionError`. G4 applies the same rule to rdpolars.

## 10. Part G: rdpolars

### G1. Package

New repository `/Users/johnss51/Development/python/rdpolars`, branch `main`, layout and tooling copied from oepolars. Requirements: `polars>=1.44.1`, `rdkit>=2024.09.1`. Version starts at 0.1.0.

### G2. Types

- `MoleculeType` (extension name `rdmolecule`), `QueryType` (`rdquery`), `DisplayType` (`rddisplay`), `FingerprintType` (`rdfingerprint`), each `pl.BaseExtension` over `pl.Object` with the oepolars token mechanism (`token` property, `type(dtype)(token)`, `df.chem.with_token`).
- `MoleculeTypeKind` and display handling follow oepolars, with the `MolDisplay` protocol from F2 (defined in rdpolars too; rdpolars does not depend on rdpandas).

### G3. Parity table

| oepolars 0.5.0 | rdpolars |
|---|---|
| `MoleculeType`, `MoleculeTypeKind`, `QueryType`, `DisplayType`, `FingerprintType` | same |
| `DesignUnitType` | none |
| `read_sdf`, `read_smi`, `read_molecule_csv`, `read_parquet`; `scan_sdf`, `scan_smi`, `scan_molecule_csv`, `scan_parquet` | same; Parquet stores `Mol.ToBinary()` with all properties pickled |
| `read_oeb`, `read_oedb`, `read_oedu`; `scan_oeb`, `scan_oedb`, `scan_oedu` | none |
| `from_pandas` | same, converting rdpandas columns |
| `fingerprint` module (`make_fingerprints`, `make_numpy_fingerprints`, `to_numpy_fp`, `iterable_to_numpy_fps`, `fpdist`, comparison metrics) | same with RDKit fingerprints per D3; `get_openeye_fp_info`, `get_atom_mask`, `get_bond_mask` have no counterpart |
| `util` (`is_gz`, `mol_to_bytes`, `bytes_to_mol`, format helpers) | same with RDKit |
| Series `.chem`: `metadata`, `token`, `deepcopy`, `as_molecule`, `as_query`, `is_valid`, `to_smiles`, `substructure_search`, `substructure_filter`, `copy_molecules`, `create_fingerprints`, `create_numpy_fingerprints`, `copy_fingerprints`, `fp_num_bits`, `to_hex_strings`, `fp_to_numpy`, `tanimoto`, `jaccard`, `pdist` | same |
| Series `.chem`: `copy_design_units`, `get_ligands`, `get_proteins`, `get_components` | none |
| DataFrame `.chem`: `with_token`, `as_molecule`, `as_query`, `filter_valid`, `substructure_search`, `substructure_filter`, `detect_molecule_columns`, `write_sdf`, `write_smi`, `write_molecule_csv`, `write_parquet` | same |
| DataFrame `.chem`: `as_design_unit`, `write_oeb`, `write_oedb`, `write_oedu` | none |
| LazyFrame `.chem`: `has_molecule_columns`, `molecule_columns`, `to_smiles`, `substructure_search`, `substructure_filter`, `filter_valid`, `as_molecule`, `as_query`, `detect_molecule_columns` | same |
| `extensions.register_series_method`, `register_dataframe_method` | same, over protocol v1 |

As in F3, the first rdpolars task checks this table and F4 against the oepolars source; every OpenEye-specific rdpolars parameter follows F4.

### G4. Tests

The oepolars suite is the template, plus E2 and Parquet round trips that keep titles and SD properties.

## 11. Part H: cnotebook DataFrame adapters

### H1. Providers (`frames/providers.py`)

`FrameProvider` record per DataFrame package:

- `name`, `library` (`"pandas"` or `"polars"`), `toolkit`, `module` name.
- `kind_of(dtype) -> ColumnKind` for MOLECULE, QUERY, DISPLAY, DESIGN_UNIT (oe only), OTHER.
- Column state: pandas providers read and write `array.metadata`; polars providers read the dtype token and rebuild dtypes with a token (`type(dtype)(token)`, `df.chem.with_token`).
- `copy_molecules(column)`, `make_display_column(displays, metadata_or_token)`, `minimum_version`.

Providers are registered for whichever of oepandas, oepolars, rdpandas and rdpolars are importable, through the post-import hook mechanism in `_hooks.py`.

### H2. Adapter changes

- `pandas_ext.classify_dtype` and `polars_ext.classify_dtype` ask every registered provider. The `ColumnAdapter` and `FrameAdapter` protocols in `core/` are unchanged.
- Display columns built by `highlight_using_column` and `fingerprint_similarity` use the source column's provider: OpenEye columns produce `OE2DMolDisplay` displays as in 4.x; RDKit columns produce `RDKitDisplay` objects in an `rddisplay` column.
- cnotebook's accessor methods are registered through `register_series_method`/`register_dataframe_method` from E1 instead of `setattr` on oepandas/oepolars classes. Each method works on columns of either toolkit; a DataFrame-level call spanning both raises the namespace's `MixedToolkitError` (E1), obtained through `chem_namespace_errors`.
- cnotebook calls `set_default_toolkit(library, preference)` for each registered library at import with a callable that returns its resolved engine name (A4); the callable runs only when a `.chem` call needs toolkit resolution.
- MolGrid replaces its dtype-name matching (`"molecule" in str(dtype)`) with provider classification.
- `get_env()` reports `pandas_available`/`polars_available` when pandas/polars and at least one provider for it are importable, and lists the providers. marimo registration and `__all__` follow the same rule.

### H3. Part H acceptance

- `tests/test_frames_contract.py` runs against every available provider.
- With all four DataFrame packages installed, the accessor tests pass in both import orders (oe first, rd first).

## 12. Part I: packaging, docs and release

### I1. Packaging (cnotebook)

- `requirements.txt` lists no toolkit.
- Extras, each written out as plain PEP 508 requirements (no extra refers to another extra):

  ```toml
  openeye  = ["openeye-toolkits>=2025.2.1"]
  rdkit    = ["rdkit>=2024.09.1"]
  oepandas = ["openeye-toolkits>=2025.2.1", "pandas>=2.2.2", "oepandas>=3.4.0"]
  oepolars = ["openeye-toolkits>=2025.2.1", "polars>=1.44.1", "oepolars>=0.6.0"]
  rdpandas = ["rdkit>=2024.09.1", "pandas>=2.2.2", "rdpandas>=1.0.0"]
  rdpolars = ["rdkit>=2024.09.1", "polars>=1.44.1", "rdpolars>=1.0.0"]
  notebook = ["anywidget>=0.9.0", "ipython>=8.0.0", "marimo>=0.13.0"]
  all      = ["openeye-toolkits>=2025.2.1", "rdkit>=2024.09.1", "pandas>=2.2.2", "polars>=1.44.1",
              "oepandas>=3.4.0", "oepolars>=0.6.0", "rdpandas>=1.0.0", "rdpolars>=1.0.0",
              "anywidget>=0.9.0", "ipython>=8.0.0", "marimo>=0.13.0"]
  ```

  `dev` and `test` keep their 4.x contents. The 4.x `pandas`, `polars` and `dataframes` extras are removed. A packaging test reads the built metadata and checks these exact requirement sets.
- Package data adds `cnotebook/fonts/*` with the Liberation Sans licence file.
- pyproject description and keywords mention RDKit.

### I2. Docs

- New pages: engine selection, styles and presets, capability matrix (section 13 as a table with links), parity gallery (generated by `scripts/parity_gallery.py`), `migration-5.rst`.
- Existing pages: examples become engine-neutral where possible; where they differ, both toolkits are shown.
- `CHANGELOG.md` 5.0.0 entry with a `### Migration` section covering: extras, OpenEye-only names, `add_callback(engine=)`, `RenderedImage` replacing `OEImage` in internal-but-documented helpers, removed extras, and the new errors.

### I3. CI

- cnotebook: Python 3.11, 3.12, 3.13 against three environments (OpenEye only, RDKit only, both); the OpenEye jobs keep the existing licence environment; the RDKit-only job runs on forks. One job installs `rdkit==2024.09.1`. Golden tests run only where `openeye-toolkits==2026.1.0` is installed. The JS suites run once; the browser smoke tests run per engine.
- Subprocess import-isolation tests: RDKit only (OpenEye blocked by a meta-path finder), OpenEye only, neither (`ImportError` naming the extras). With both installed: `import cnotebook` imports neither toolkit; displaying, rendering, highlighting or aligning one toolkit's molecule (and importing the DataFrame packages of that toolkit and calling `.chem` on its columns) leaves the other toolkit out of `sys.modules`. Creating a molecule from text under `engine="auto"` is the one path allowed to import OpenEye for the licence check (A4), and it has its own test.
- rdpandas and rdpolars get CI copied from oepandas and oepolars without the licence step.

### I4. Release order

1. oepandas 3.4.0 and oepolars 0.6.0.
2. rdpandas 1.0.0 and rdpolars 1.0.0. Both packages carry version 0.1.0 from repository creation until this step and are not published before it; once F (or G) and H acceptance pass, `vrzn -y set 1.0.0` sets the release version. Assumption: the names `rdpandas` and `rdpolars` are free on PyPI, validate with a name lookup before the first rd release.
3. cnotebook 5.0.0 (`vrzn -y set 5.0.0`).

## 13. Capabilities on RDKit at 5.0

Policy:

1. Same feature, results differ by nature (2D coordinates, fingerprint bits, MCS results, 3D conformers): runs without a warning; listed in the capability matrix.
2. A default that names an OpenEye-only choice adapts per engine as documented (`fptype=None`: `tree` on OpenEye, `path` on RDKit; fingerprint aligner as the default for a molecule reference becomes MCS on RDKit).
3. A rendering option with no exact RDKit equivalent falls back to the nearest look with one `CNotebookWarning` per option per session.
4. An explicit request for an OpenEye-only computation, format or type raises `EngineCapabilityError` when it reaches the RDKit engine, and `EngineUnavailableError` when only OpenEye could serve it and OpenEye is not installed (D6).

| Capability | RDKit at 5.0 |
|---|---|
| Molecule depiction, titles, placeholders, sizing, HiDPI, PNG/SVG | equivalent under the `openeye` style (C4 tolerances) |
| SMARTS highlighting: stick, ball-and-stick, color, overlay ball-and-stick, lasso | equivalent |
| Cogwheel highlight | ball-and-stick with a warning (policy 3) |
| Fingerprint-overlap bond colouring | `path` and `circular`; `maccs` not attributable |
| Substructure and MCS alignment | equivalent; MCS is RDKit's search with a 2 s default timeout, using the best result found if the timeout expires (D2) |
| Approximate MCS | not available; RDKit's search with the timeout rule above is used |
| Fingerprint aligner | `EngineCapabilityError` when requested; MCS is the default for a molecule reference |
| Fingerprints `path`, `circular` | available; bits differ from OpenEye |
| Fingerprint `maccs` | available; RDKit 167-bit keys |
| Fingerprints `tree`, `lingo`; OpenEye atom/bond type masks | `EngineCapabilityError` |
| SMARTS search | available; RDKit aromaticity model, documented differences |
| Query molecules | available (Mol with query atoms) |
| Orientation `horizontal`, `vertical` | available (cnotebook rotation) |
| `recalculate_depiction_coordinates` options | available |
| Loading SMILES, InChI, SDF, MOL, PDB | available |
| Loading MOL2 | limited to what RDKit parses |
| Loading OEB; reading or writing OEDB, OEDU | `EngineCapabilityError` |
| Design units (display, columns, C3D, `load_design_unit`) | OpenEye only |
| C3D molecules and conformers | available; ETKDGv3 replaces Omega |
| C3D `OEScalarGrid` maps | OpenEye only; file-path maps work on both |
| MolGrid (render, search, selection, export, clusters) | available |
| DataFrames (pandas, polars) | available through rdpandas/rdpolars |
| Display callbacks | available; receive `RDKitDisplay` |

## 14. Decisions

- **Engine chosen by object type.** OpenEye objects render with OpenEye and RDKit Mols with RDKit; a default engine applies only when cnotebook creates molecules. Rejected: one global engine per session (cannot display the other toolkit's molecules) and a global engine that converts foreign molecules (loses SD data, conformers and query features, and costs time per render).
- **No toolkit in the base install; cnotebook 5.0.0.** Extras select the toolkit. Rejected: keeping OpenEye required in 4.x (RDKit users download the OpenEye wheel) and a 4.x minor release with optional toolkits (a minor upgrade would stop installing OpenEye).
- **RDKit DataFrame support through new rdpandas and rdpolars at full parity.** Rejected: object columns handled inside cnotebook (column state lost through pandas operations, no Parquet for polars Object columns), and deferring DataFrames (RDKit users get no tables in 5.0).
- **Style presets with an `openeye` preset that reproduces current OpenEye output on both engines.** Rejected: a new house style (changes OpenEye output for existing users) and native look per engine (mixed tables look inconsistent).
- **Engine protocol over native molecules.** Rejected: a cnotebook-owned renderer (a full depiction engine to maintain, and OpenEye output would change) and parallel per-toolkit backend slices (every feature orchestrated twice and drifting).
- **Shared `.chem` that dispatches by dtype, via an identical `_chem_namespace.py` copied into four packages.** Rejected: a separate `.rdchem` namespace (the same code would not run on both toolkits), refusing to load when both are installed (contradicts per-object dispatch), and a sixth shared package (a new dependency for every DataFrame package).
- **Registered dtype names `rdmolecule`, `rdquery`, `rddisplay`, `rdfingerprint`.** pandas and polars look extension types up by name and oepandas/oepolars already hold the unprefixed names. Rejected: renaming the OpenEye dtypes (breaks existing code and files).
- **OpenEye-specific values still accepted in public parameters.** Rejected: neutral types only (5.0 would break notebooks that pass OpenEye constants).
- **RDKit display objects through a `MolDisplay` protocol.** `RDKitDisplay` lives in cnotebook; rdpandas/rdpolars accept any object satisfying the protocol. Rejected: defining the display class in rdpandas (rdpolars and cnotebook would depend on it).
- **Gap policy.** Silent for differences by nature, adaptive defaults, warn on rendering fallbacks, raise on explicit OpenEye-only requests. Rejected: warning on every difference by nature (noise in ordinary RDKit notebooks).
- **Byte-identical OpenEye goldens from 4.x as the refactor's acceptance check.** Rejected: tolerance-based image comparison for OpenEye (would let small regressions through).
- **RDKit matches OpenEye's minimum canvas and PNG density metadata (Task 22 checkpoint).** Tiny molecules then draw at the same size on both engines and saved PNGs open at the same size. Rejected: accepting smaller RDKit canvases as a documented difference.
- **Parity bond length from atom coordinates; quinine investigated (Task 22 checkpoint).** Rejected: relaxing the title and stroke tolerances, and accepting every remaining gap without investigation.
- **CoordGen layout with the long axis horizontal stays the RDKit orientation for fresh coordinates (Task 22 checkpoint).** The toolkits' layouts differ anyway, so matching orientation alone would not make fresh layouts identical. Rejected: probing and imitating OpenEye's default orientation rule.
- **Style margins capped at 40% and title heights clamped to 5-25% on both engines (Task 18).** OpenEye segfaults at margins 45 and 50 and ignores title heights outside 5-25; both engines clamp with a one-time warning. Rejected: keeping OpenEye's 50% margin limit, and imitating OpenEye's silent fallback for out-of-range title heights.
- **One-side AutoScale fit room is an accepted difference (Task 57, 2026-12-11).** With one side set under `auto_scale`, OpenEye fits each molecule into more room than its label boxes or glyphs need (CCO fits 1.20 bond lengths high and draws 1.09), and three fix rounds could not model it. The nine cases this leaves outside 5% (CCO at three one-side settings +5.6% to +6.2%, propene +15.3%, [He] and [H][H] with no minimum size, methane at `min_height` 70 +5.9%) stay asserted with their measured sizes in `tests/test_rdkit_render.py`. Placement under `auto_scale` is not asserted. Every other C4 tolerance still holds. Rejected: a fourth fix round on the fit room.
- **Highlighted gallery accepted after tuning RDKit COLOR and LASSO (Task 28, 2026-12-11).** Reviewed in SVG. Stick, ball and stick, the cogwheel fallback (ball and stick with a warning) and the overlay were close enough as drawn. RDKit COLOR lines were about 0.2 px and are now 3 px like OpenEye's (`color_bond_width_multiplier` 12 in `engine_overrides["rdkit"]`). The RDKit lasso outline was 1.3 px and is now about 2.9 px (`lasso_width_multiplier` 2.25, drawn as five radius copies); RDKit outlines each atom where OpenEye outlines each match, and that shape difference is accepted. RDKit PNG highlights at a device pixel ratio above 1 are drawn from the 1x stroke so they scale with the drawing. OpenEye PNG at a device pixel ratio above 1 draws at 1x in the top-left of the canvas; this predates 5.0, is left unchanged so OpenEye output stays byte-identical, and is recorded in BACKLOG.md. Rejected: accepting the pale COLOR and thin lasso as documented differences, and replacing LASSO with a ball-and-stick fallback on RDKit.
- **Correction (2026-12-11), section C3 `MolDrawOptions` mapping: `bond_width_scaling` does not map to RDKit's `scaleBondWidth` (Task 28).** RDKit's own scaling drew strokes about half OpenEye's width with no rounding or 1 px minimum, and crashed when a background rectangle was drawn before the molecule. `scaleBondWidth` is always off; with `bond_width_scaling` on, cnotebook sets `bondLineWidth` to OpenEye's scaled stroke `max(1, floor(bond_width * bond_px / 25))` and keeps the style width in `unscaledBondLineWidth` for highlight halos. Rejected: RDKit's `scaleBondWidth`.
- **Correction (2026-12-12), section E1 toolkit resolution: a method only one provider defines goes to that provider (Task 30).** When no owned column is involved and no `toolkit=` is given, and exactly one registered provider defines the method on the namespace in question (looked up at call time, so methods attached later with `setattr`, such as cnotebook 4.x's, count), that provider handles the call; otherwise the preference, then the first registered provider. Owned columns and an explicit `toolkit=` decide as before. Codex found cnotebook 4.x methods attached to the oepandas accessor (`mol_col`, `source_column` or no column parameter) and OpenEye-only methods such as `as_design_unit` reaching rdpandas when it was registered first or preferred, and failing there. Rejected: keeping pure toolkit resolution and requiring `toolkit="openeye"` for those methods whenever rdpandas is installed.
- **Correction (2026-12-12), section E1 scan-all methods: `filter_valid` routes by its `columns` argument when one is given (Task 30).** It scans every owned column only when `columns` is omitted (`SCAN_ALL_BY_DEFAULT_METHODS`); `detect_molecule_columns`, the other scan-all names and writers (`to_*`, `write_*`) still consider every owned column, because a writer writes every column and a mixed frame cannot be written by one toolkit. Rejected: routing writers by their primary, title and selected columns, and keeping `filter_valid` scan-all.
- **The legacy-package guard in `_chem_namespace.py` (Task 29).** On first registration of `.chem`, the module locates an installed oepandas (pandas) or oepolars (polars) without importing it and raises the upgrade `ImportError` if that package has no `_chem_namespace.py`, so a pre-protocol package can no longer replace the dispatcher by being imported later. Rejected: protecting only the order in which the legacy accessor is registered first.
- **Correction (2026-12-12), section F2 array metadata through concat (Task 36).** oepandas drops all metadata on concat, so "as oepandas does" in F2 meant an empty dict. rdpandas and rdpolars instead keep each metadata entry that every non-empty input carries with an equal value and drop conflicting or partial entries, so concatenated fingerprint arrays keep their generation parameters (`fptype`, `num_bits`). Rejected: dropping all metadata as oepandas does.
- **rdpandas and rdpolars fingerprint index lookups need the stored object (Task 36).** RDKit's `ExplicitBitVect` compares by value but hashes by identity. Fingerprint arrays count, group and deduplicate by value, but a label lookup in a resulting index (`value_counts()[fp]`, `get_loc`, `.loc`) finds only the stored fingerprint object, not an equal copy; `isin` and boolean masks work with any equal fingerprint. The limit is documented. Rejected: a value-hashing `Fingerprint` subclass (plain RDKit keys still fail), and patching `ExplicitBitVect.__hash__` process-wide.
- **Correction (2026-12-12), section F4 `pattern` row: `None` and invalid rows give `False` in `substructure_search` only (Task 38).** `substructure_filter` is the exact inverse of `substructure_search`, as in oepandas, so it gives `True` for `None` and invalid rows, and the DataFrame `substructure_filter` keeps them; row counts match oepandas on columns with missing molecules. The same holds for rdpolars. Rejected: `False` for those rows in both methods, which would drop them when filtering.

## 15. Risks

| Risk | Mitigation |
|---|---|
| OpenEye output not deterministic, so byte comparison is flaky | A1 renders twice in separate processes before capture; non-deterministic artefacts are normalised and named in the plan |
| RDKit font metrics or highlight geometry cannot reach the C4 tolerances | `engine_overrides["rdkit"]` calibration; the gallery review decides whether a tolerance is relaxed, recorded in the spec |
| CoordGen orientation differs visibly from OpenEye's default | Principal-axis rotation; gallery review |
| `.chem` registry behaviour diverges across the four copies | Byte-identical module checked by hash in each package's conformance suite |
| RDKit `IPythonConsole` overrides cnotebook's formatter | Test both import orders (C5) |
| rdpandas/rdpolars scope (about 10,000 lines mirrored) delays cnotebook 5.0 | E, F, G can run in a separate session in parallel with C and D; H waits for both |
| Liberation Sans licence | SIL OFL 1.1 permits bundling; the licence file ships with the font |
| PyPI names taken | Name lookup before the first rd release (I4) |
