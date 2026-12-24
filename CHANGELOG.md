# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.3.0] - 2026-12-24

### Added
- `all_alt_locs=True` on `C3D.add_molecule`, `add_molecules`, `add_design_unit` and `add_design_units` shows every alternate location of an entry sent to the viewer as PDB (design units, and molecules with residue information for a protein); by default the viewer still shows only atoms with a blank or `A` location
- Docs: the capabilities page lists where the two engines draw differently, with the measured size of each difference and what to do about it

### Changed
- 3dmol-js-gui updated to 0.5.0 (`all_alt_locs` on initialization entries)
- `Style` is hashable (by name); a `Style` rejects unknown `placeholder_colors` keys and non-colour `placeholder_colors` or `atom_colors` values on construction
- Fractional RDKit highlight width multipliers and unknown `engine_overrides["rdkit"]` keys warn once
- `create_structure_highlighter` raises `ValueError` for a SMARTS string that neither available toolkit parses, where it used to fail in every cell; a SMARTS string that one toolkit compiles and the other rejects warns once and leaves that molecule unhighlighted
- `build_highlight_column` raises `MixedToolkitError` for a query object of the other toolkit, where it used to drop it silently
- `display_style` is optional for third-party engines: highlights without a colour use the configured style
- `from cnotebook.align import *` exports `atom_fp_typemap`, `bond_fp_typemap`, `get_atom_mask` and `get_bond_mask` again when the OpenEye engine can be used (installed and licensed); otherwise it exports the aligner names only. It no longer re-exports the other names it picked up from `cnotebook.core.align` (`FINGERPRINT_TYPES`, `AlignmentReference`, `FingerprintSpec`, `MCSOptions`, `MCSFunc`); import those explicitly
- `OEFingerprintAligner` fingerprints each molecule once and the reference once, not three and two times; MolGrid's SMARTS search compiles the pattern once per search on OpenEye instead of once per molecule
- `fingerprint_similarity` on RDKit limits the implicit MCS alignment to 1 s per coloured row, down from 2 s
- Docs: the OpenEye MolGrid pages and screenshots describe the current grid, the OpenEye C3D pages fill the docs frame, known errors in the OpenEye examples are corrected, and the installation licence heading is engine-neutral (the `#openeye-toolkits-license` anchor still works)
- Examples: the OpenEye cluster examples describe the current cluster buttons, the polars SMARTS example highlights one pattern per row, the RDKit highlight and MolGrid examples show their intended sizes, titles and search field, and no committed example or asset carries a home-directory path

### Fixed
- SVG depictions in Jupyter show in saved notebooks opened from disk: they are embedded as `<img>` data URIs, because JupyterLab removes inline `<svg>` from outputs it does not trust
- A MolGrid in a saved notebook opened from disk shows its first page of structures, with a note to run the cell or trust the notebook for the interactive grid, where it showed `<MolGridWidget object at ...>`: JupyterLab draws widgets only in trusted notebooks
- A C3D viewer in a saved notebook opened from disk shows a note naming its molecules and how to view them in 3D, where it showed `<C3DWidget object at ...>`
- Docs: the OpenEye depictions, DataFrame tables and table screenshots are generated from the current code, like the RDKit ones, so both engines' images show at the size a notebook shows them; the OpenEye images were older renders on fixed 200-300 px canvases (caffeine on the Basic Rendering page showed at 300x300 against 110x119)
- Objects from OpenEye FastROCS (`oefastrocs`, shipped in the Linux wheel) are recognised as OpenEye objects
- `Style.engine_overrides` is frozen at every level, so a nested list or mapping can no longer be changed after construction
- Reloading the config file removes the styles that the file no longer defines
- The path-summary placeholders follow the style's font size and colours
- The RDKit `title_height` warning no longer talks about OpenEye
- OpenEye's warning suppression is serialised across threads, so overlapping renders can no longer leave OpenEye's warnings turned off
- `substructure_matches(max_matches=0)` returns no matches and a negative limit raises `ValueError`, on both engines (it used to return one match)
- OpenEye `read` reports non-UTF-8 bytes as `MoleculeReadError` and no longer prints parse diagnostics for SMILES and InChI input
- `MolGrid` returns the first value of a repeated SD tag, as 4.x did, and draws `OESubSearch`/`OEMCSSearch` items as empty placeholders instead of raising
- `OESubSearchAligner.ss` can be assigned again
- `highlight_smarts` reports a bad `style` or `color` with its own value in the message
- `warn_once` records a key only after the warning was delivered, so under `-W error` every call raises, and it warns once when several threads reach it together
- `toolkit_of` no longer treats a module such as `oecd_utils` as OpenEye
- The "no engine" error says why each engine failed (an expired OpenEye licence, for one)
- `oemol_to_html`, `oemol_to_image` and `oemol_to_disp` raise a `TypeError` naming `molecule_to_html` and `render_molecule` for an RDKit molecule
- `design_unit_image` raises `TypeError` for any object that is not a design unit, whichever engine owns it
- `get_env().pandas_available` and `polars_available` are false when the provider package is too old to use
- The "lacks 3D coordinates" warning from `C3D.add_molecule` and `add_molecules` names the caller's file
- RDKit auto scale with both a width and a height set fits the structure to the side that limits it, to within a pixel; with one side set it stops a pixel short less often (ethanol)
- Aligning an RDKit display keeps the width, height and layout options a callback set, follows the context as it was when the display was built, and no longer refits the structure when bond width scaling is on
- RDKit no longer prints "not removing hydrogen atom without neighbors" for `[H]` or "unrecognized bond type" for some SMARTS query molecules
- Rendering a SMARTS query molecule no longer raises on RDKit 2025.09

## [5.2.0] - 2026-12-16

### Added
- `CNotebookContext.set_style(name_or_style)` draws everything a context renders in one style; on the global context it applies to the whole session. The RDKit basics examples use it in place of deriving a style
- Built-in `rdkit` style: RDKit's default look (element colours, double bond spacing, label size and label gap, pink highlights, title at the bottom) on either engine
- Built-in `acs1996` style: ChemDraw's ACS Document 1996 style sheet, with black atoms and bonds, Arial labels and the ACS line width, bond spacing, label size and label margin in proportion to the bond length. The wedge width, hash spacing and caption size are each toolkit's own
- `atom_label_gap` style field: the white space between a bond's end and its atom label, as a fraction of the label font size
- Examples: `05-styles` notebooks and marimo apps for both engines draw the same molecules in every built-in style and show session styles, one-off styles and custom styles

### Changed
- Example notebooks and apps start with their engine (`openeye_pandas_jupyter.ipynb`, `rdkit_molgrid_marimo.py`), so a notebook open in Jupyter Lab shows which toolkit it uses

### Fixed
- OpenEye structures in PNG output were drawn at half size since 4.0: the image was doubled for HiDPI screens but OpenEye drew the structure at its original size in the top-left quarter. PNGs are now drawn from a display built at device size, so they are full size and sharp; a display edited outside cnotebook (a highlight added by hand) renders at its own size instead
- MolGrid's information button is round with its "i" centred; the grid's generic button padding used to push the "i" into the lower right corner and clip it
- RDKit structures no longer come out slightly rotated relative to OpenEye: aligning the principal axis turns a ring system only in 60-degree steps, which keeps bonds on the layout's 30-degree grid
- A style's `atom_label_font_size` had no effect on OpenEye, which ignores the label font's own size; it now scales OpenEye's labels as it does RDKit's
- Bottom titles on the RDKit engine lost their descenders ("g", "p", "y") off the bottom of the image; they now sit where OpenEye puts them
- MolGrid ignored a style set on the global context (`set_style`, `configure(style=...)`) and always drew in `openeye`; it now follows the global style like every other render
- Under the default style the RDKit engine now stops bonds as far from atom labels as OpenEye does; RDKit's own gap was about a quarter as wide

## [5.1.0] - 2026-12-16

### Added
- Docs: an engine dropdown on every page switches examples, prose and outputs between OpenEye Toolkits and RDKit and remembers the choice; every example has an RDKit version with its own output
- README: every example shown for both engines in collapsible blocks
- Examples: reorganized into `examples/openeye/` and `examples/rdkit/`; every example has an RDKit version

### Changed
- The `oepandas` and `oepolars` extras need `oepandas>=3.4.1` and `oepolars>=0.6.1`, the first releases that declare the scipy and tqdm they import; with 3.4.0 or 0.6.0 a clean install failed on import
- The `notebook` extra needs `marimo>=0.18.1`: older releases left the marimo table integration disabled, or showed depictions in columns with integer, tuple or duplicate labels as text
- The `test` extra includes jinja2, which the `.chem.style` tests need

### Fixed
- OpenEye PNGs carry 144 dpi density metadata on Linux too; OpenEye's Linux build writes none, so an image rendered at device pixel ratio 2 opened at twice its size in image viewers
- The RDKit display repr no longer prints the absolute font file path, so saved notebook outputs do not expose a local directory

## [5.0.0] - 2026-12-13

### Added
- RDKit as a second engine: RDKit `Chem.Mol` objects render, highlight, align and appear in MolGrid, C3D, IPython and marimo; each object is handled by its own toolkit
- Engine registry (`cnotebook.engines`) with `configure(engine=...)`, `CNOTEBOOK_ENGINE` and `[render] engine`
- Style presets (`cnotebook.styles`) with the `openeye` preset, `[styles.<name>]` configuration tables and the `style` context option
- `RenderedImage`, `Color`, `Palette`, `HighlightStyle`, `Orientation`, `Match` and `FingerprintSpec` neutral types
- `EngineCapabilityError`, `EngineUnavailableError` and `MixedToolkitError`
- `add_callback(func, engine=...)` and the `cnotebook_engine` callback attribute
- DataFrame support for rdpandas and rdpolars through the shared `.chem` registry; `get_env().frame_providers`
- Extras `openeye`, `rdkit`, `oepandas`, `oepolars`, `rdpandas`, `rdpolars` and `all`
- The RDKit engine requires RDKit 2025.09.2 or later, for the drawing options its highlights use
- Docs: engine selection, styles and presets, capability matrix, parity gallery, 5.0 migration guide
- CI jobs for OpenEye only, RDKit only and both toolkits; import-isolation tests

### Changed
- No toolkit is installed by default; OpenEye output under the default `openeye` style is byte-identical to 4.0.0
- cnotebook's pandas and polars methods register through the `.chem` registry and work on columns of either toolkit
- MolGrid classifies frame columns through the DataFrame providers instead of dtype names
- polars query columns render as depictions

### Removed
- The `pandas`, `polars` and `dataframes` extras

### Migration
- N01 Install `cnotebook[openeye]` or `cnotebook[rdkit]`; no toolkit is installed by default
- N02 Use the `oepandas`, `oepolars`, `rdpandas`, `rdpolars` or `all` extras
- N03 DataFrame support needs `oepandas>=3.4.0` / `oepolars>=0.6.0`
- N04 `import cnotebook` without a toolkit raises `ImportError`
- N05 `RenderedImage` replaces `OEImage` in `Depiction.render_image` and related helpers
- N06 `display_options` and `effective_scale` are OpenEye-only
- N07 Register OpenEye-API callbacks with `engine="openeye"`
- N08 `oemol_to_*`, `oedisp_to_*`, `oedu_to_*` accept OpenEye objects only
- N09 cnotebook methods are no longer attributes of the oepandas accessor classes
- N10 DataFrame calls spanning both toolkits raise `MixedToolkitError`
- N11 polars query columns render as depictions
- N12 `pandas_available` / `polars_available` count rdpandas / rdpolars
- N13 Build a `Depiction` with `make_depiction` or `Depiction(engine, mol, ctx)`; `Depiction.display` is read-only
- N14 `highlight_alerts` and `summary_image` return `RenderedImage`
- N15 `core.columnops.parse_color` returns `Color` / `Palette` instead of `OEColor` / `OEColorIter`
- N16 `core.columnops.ColorBondByOverlapScore` is removed
- N17 `OEFingerprintAligner.fptype` is a `FingerprintSpec`, not an `OEFPTypeBase`

## [4.0.0] - 2026-09-13

### Added
- `cnotebook.render_molecule`, `render_display`, `render_design_unit`, `save_image` headless rendering API
- `cnotebook.context.render_options()` context manager, `cnotebook.configure()`, `get_config()`, and a TOML configuration file
- `CNotebookContext.device_pixel_ratio` (HiDPI PNG output)
- Live anywidget outputs for C3D and MolGrid with `display(static=...)`, `save()`, and a global display mode
- C3D: `execute`, `on_pick`/`picked`, `view`/`set_view`/`save_view`/`restore_view`, `screenshot`/`save_png`, `color_entry`, `label_residues`, `measure_distance`, `add_conformers`, `animate`
- MolGrid: on-demand image loading, `badges`, `sort_by`, `theme`, `selection_frame()`, `close()`, cluster sequences and mappings
- pandas `df.chem.style()`, `color_column` for `highlight_using_column`, `alignment_report`
- polars token-based column settings that survive frame operations (requires oepolars 0.4.0)
- Post-import hooks, lazy exports, `CNotebookWarning`, `CNotebookError`
- API reference pages for the live widget types (`C3DWidget`, `CommandHandle`, `CommandResult`, `PickEvent`, `MolGridWidget`), `cnotebook.core.errors`, `BEST_FIT_ORIENTATION` and `DEFERRED`
- JavaScript test suite, headless smoke check, GitHub Actions CI

### Changed
- One table plan renders pandas (through pandas' own writer), polars and marimo frames with shared cell formatters
- 3dmol-js-gui updated to 0.4.0 (host API, distance measurements, frame animation, label templates)
- Import no longer imports pandas, polars, marimo or anywidget
- `import cnotebook` costs about 90 ms beyond the OpenEye toolkits
- A 5000-row molecule frame renders only the pandas display window: 12 table rows, about 40 KB
- Dependency floors raised to `pandas>=2.2.2` (NumPy 2 compatibility with oepandas 3.3.0), `polars>=1.44.1` and `oepolars>=0.4.0`; supported Python is 3.11-3.13 (3.10 dropped)

### Fixed
- D01 MCS alignment no longer aborts the kernel
- D02 Displaying a molecule no longer destroys its 3D coordinates or hydrogens
- D03 Display columns keep their molecules alive; rendering after the source frame is dropped no longer hangs
- D04 MolGrid no longer allows script or attribute injection from data
- D05 SMARTS alignment aligns instead of silently failing
- D06 `cnotebook.display(df)` honours per-column settings
- D07 pandas column render options apply in Jupyter tables
- D08 Local contexts defer `title` and `atom_label_font_scale`
- D09 polars highlights render in marimo
- D10 The dict form of MolGrid `cluster` works
- D11 2D molecules receive 3D coordinates before 3D display
- D12 Multi-record SMILES input parses every record
- D13 DataFrame `recalculate_depiction_coordinates` works (misspelled keyword removed)
- D14 `None` molecules render as placeholders in MolGrid; SMARTS search reports errors
- D15 `fingerprint_similarity` tolerates `None` and invalid rows
- D16 `align_depictions` skips `None` rows and forwards keyword arguments
- D17 polars alignment accepts SMARTS references without mutating them
- D18 Bare OpenEye objects render without oepandas installed
- D19 `hasattr(cnotebook, "MolGrid")` works
- D20 Non-clustered grids no longer raise a JavaScript ReferenceError
- D21 Placeholder images tolerate missing minimum sizes
- D22 `structure_scale <= 0` is rejected with guidance
- D23 `series.chem.molgrid` works on pandas 3 (`frame=` argument)
- D24 MolGrid instances are released after `close()`
- D25 Repeated SMARTS queries are re-evaluated
- D26 Non-string column labels work in MolGrid
- D27 polars fingerprint similarity prepares depictions before alignment
- D28 polars similarity displays keep their molecules alive
- D29 `render_dataframe` never mutates caller dictionaries
- D30 All-`None` display columns render
- D31 `cnotebook.grid` imports without pandas
- D32 IPython formatter registration uses `lookup_by_type`
- D33 HTML wrappers respect `max_width`/`max_height`
- D34 Constructing a MolGrid has no display side effect
- D35 Invalid SMARTS patterns produce a visible message
- D36 User-facing warnings use the `warnings` module
- D37 No logging handler is attached at import
- D38 DataFrame output truncates like pandas and polars
- D39 Only displayed rows are copied and depicted
- D40 Packaging metadata corrected (extras, classifiers)
- D41 Optional libraries are no longer imported at import time
- D42 Ordinary cells escape ampersands
- D43 Documentation examples use the correct `add_style` argument order
- D44 ruff and mypy baselines are clean

### Removed
- `pd.DataFrame._mime_` and polars `_mime_` monkey-patches
- The id-keyed polars column store
- List.js and the inline grid JavaScript

### Migration
- M01 MolGrid constructor no longer displays; call `display()`
- M02 Widget output is the default; use `display(static=True)`, `to_html()`, `save()`, or `configure(display_mode="static")`
- M03 `cnotebook.display(df)` honours column settings; pass `ctx=` to override
- M04 DataFrame output truncates; `render_dataframe(df, max_rows=0)` for all rows
- M05 Displaying molecules never mutates them
- M06 pandas alignment and recalculation replace column molecules with copies
- M07 pandas `series.chem.align_depictions` returns an `AlignmentReport`
- M08 polars accessor methods return new frames
- M09 polars requires `oepolars>=0.4.0`
- M10 `series.chem.molgrid(frame=df)`
- M11 `structure_scale <= 0` raises; use `auto_scale=True`
- M12 Context option validation raises `ValueError`
- M13 Warnings are `CNotebookWarning`
- M14 Call `enable_debugging()` for console logging
- M15 `oedu_to_disp` returns a `Depiction`
- M16 `render_dataframe` ignores `escape=`
- M17 Keyword spelled `add_depiction_hydrogens`
- M18 Post-import hooks attach integrations; `CNOTEBOOK_NO_IMPORT_HOOKS=1` opts out
- M19 `get_env()` is computed per call
- M20 Unavailable exports raise `AttributeError`
- M21 PNG rasterised at device pixel ratio 2
- M22 Live outputs are widget instances
- M23 Differently tokened polars frames cannot be concatenated; `reset_depictions()` first

## [3.1.3] - 2026-09-05

### Changed
- C3D: updated bundled 3dmol-js-gui to 0.3.4
  - Zoom, orient, and the initial fit keep the whole selection inside the frame with a margin instead of placing its edge flush against the viewport
  - UI panel visibility, theme, and background are applied before molecules load, so the viewer no longer flashes the default chrome and dark theme while structures load
  - Sidebar entries show type glyphs and a unified chevron

## [3.1.1] - 2026-07-05

### Fixed
- Importing `molgrid`/`MolGrid` or `C3D` from `cnotebook` now raises a clear, actionable error when the optional module is unavailable (e.g. `molgrid` when `anywidget` is not installed) instead of a cryptic `cannot import name` error.

## [3.1.0] - 2026-07-04

### Added
- `invoke update-gui` task to build and copy 3dmol-js-gui assets from the vendor submodule
- 3dmol-js-gui added as a git submodule at `vendor/3dmol-js-gui`
- `CNotebookContext.auto_scale` (and matching MolGrid / DataFrame render options) to size structures to fill the image canvas instead of using a fixed scale
- `CNotebookContext.effective_scale` read-only property exposing the resolved OpenEye display scale

### Changed
- **Breaking:** `structure_scale` is now a factor multiplied by `oedepict.OEScale_Default` (default `0.6`) rather than an absolute OpenEye scale. Autoscaling is now controlled by the new `auto_scale` flag instead of setting `structure_scale = oedepict.OEScale_AutoScale`. The default rendered size is unchanged.

## [2.2.9] - 2026-03-18

### Fixed
- C3D: ligand atoms from design units now have HETATM flag set, fixing preset ligand detection (e.g., `sites` preset showing ligands as sticks)
- C3D: updated 3dmol-js-gui to 0.2.1, fixing empty viewer caused by demo code in the production bundle

## [2.2.8] - 2026-03-17

### Added
- C3D: auto theme detection with `theme` constructor parameter (`"light"`, `"dark"`, `"auto"`)
- C3D: batch `add_molecules` and `add_design_units` methods

## [2.2.7] - 2026-03-11

### Fixed
- Design units are now sent to C3D using the correct component flags (`OEDesignUnitComponents_TargetComplex | OEDesignUnitComponents_ListComponents`)

## [2.2.6] - 2026-03-11

### Fixed
- Two bugs related to exporting clustered and filtered rows in MolGrid

## [2.2.5] - 2026-03-09

### Fixed
- `OEQMol` was not being treated as a substructure for molecular alignment

## [2.2.4] - 2026-03-09

### Added
- C3D: `set_color` method for custom atom/bond coloring
- C3D: hydrogen atoms are now retained in 3D structures

### Fixed
- C3D: view presets corrected

## [2.2.3] - 2026-03-08

### Fixed
- C3D static files were missing from the package distribution

## [2.2.2] - 2026-02-19

### Fixed
- Skip rendering molecules that exceed `CNotebookContext.max_heavy_atoms` instead of failing

## [2.2.1] - 2026-02-18

### Fixed
- Updated bundled 3dmol-js-gui assets and improved C3D documentation

## [2.2.0] - 2026-02-18

### Added
- **C3D interactive 3D viewer** powered by 3Dmol.js with built-in GUI, terminal, and sidebar
- Builder-style API for adding molecules and design units
- View presets (`simple`, `sites`, `ball-and-stick`)
- Custom atom styles and string-based selection expressions
- `OEDesignUnit` rendering with consistent OEImage-based Marimo formatters

## [2.1.3] - 2026-02-06

### Added
- MolGrid: cluster viewing with dropdown navigation and cluster pills
- MolGrid: `cluster` and `cluster_counts` parameters

## [2.1.2] - 2026-02-03

### Fixed
- MolGrid JavaScript assets were missing from `pyproject.toml` package data

## [2.1.1] - 2026-02-02

### Changed
- Simplified MolGrid `title` parameter API

## [2.1.0] - 2026-02-02

### Added
- **MolGrid interactive molecule grid** with pagination, search, SMARTS filtering, and selection
- Actions dropdown with export to SMILES and CSV
- Information tooltips with click-to-pin and configurable data fields
- Pandas and Polars DataFrame accessors for MolGrid (`df.chem.molgrid()`)
- Atom label font scaling (default 1.5)
- Sphinx documentation

### Changed
- Renamed `molgrid` module to `grid`
- Improved DataFrame-level API consistency across Pandas and Polars

## [2.0.0] - 2026-01-20

### Added
- **Polars DataFrame support** with full feature parity via OEPolars

### Changed
- Minimum Python version updated to 3.11

## [1.2.0] - 2026-01-16

### Changed
- Updated example notebooks and aligned requirements for Python >= 3.11

## [1.1.0] - 2026-01-15

### Added
- Full Marimo/Jupyter feature parity for molecule and DataFrame rendering
- SVG support in Marimo respecting user's `image_format` preference
- `render_molecule_grid` shared across Jupyter and Marimo

## [1.0.1] - 2026-01-10

### Added
- Basic Marimo support for Pandas DataFrame visualization

## [1.0.0] - 2025-11-28

### Added
- **First public release under MIT License**
- Enhanced Marimo support with OE2DMolDisplay and OEImage rendering
- Comprehensive test suite with 215 tests
- Support for both Jupyter Notebooks and Marimo environments
- Zero-configuration automatic molecule rendering
- Pandas DataFrame integration with custom accessors
- SMARTS-based substructure highlighting
- Molecular alignment using MCSS
- Fingerprint similarity visualization with Tanimoto coefficients
- PNG and SVG output format support
- Molecule grid layouts with customizable parameters
- Context-based configuration system
- Comprehensive demo notebooks (Small_Molecules.ipynb, SVGs.ipynb)
- Marimo demo example (marimo_demo.py)

### Changed
- Migrated from unittest to pytest for testing framework
- Updated version from 0.8.0 to 1.0.0 for public release
- Updated package metadata for open source distribution
- Improved tasks.py with pytest integration and PyPI upload support

### Technical Details
- Python 3.10+ required
- Dependencies: pandas, oepandas>=1.3.0, openeye-toolkits
- MIT License
- Comprehensive documentation and examples included

---

## Pre-1.0.0 Development History

Prior to v1.0.0, this project was developed internally with the following major milestones:

### [0.8.0] - 2025-01-31
- SVG rendering support and optimization
- Bug fixes and performance improvements

### [0.7.0] - 2024-09-13
- Initial Marimo notebook support
- Multiple bug fixes and optimizations
- Spelling corrections in documentation

### [0.6.0] - 2024-11-12
- Improved DataFrame slicing and indexing
- Fixed molecule copying issues during rendering
- Enhanced depiction handling

### Early Development
- Core rendering engine implementation
- IPython/Jupyter integration
- Pandas DataFrame visualization
- OpenEye Toolkits integration
- Molecular alignment and fingerprinting
- SMARTS pattern highlighting
