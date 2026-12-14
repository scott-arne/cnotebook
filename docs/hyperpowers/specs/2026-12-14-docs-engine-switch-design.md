# Docs Engine Switch and Dual-Engine README: Design

**Status:** approved design, 2026-12-14

## Goal

Every page of the Sphinx docs carries an engine dropdown (OpenEye Toolkits or RDKit) at the top. The choice switches the page's code, prose and example outputs to that engine and is remembered across pages. README.md presents both engines for every example. The OpenEye documentation keeps all of its current detail; the RDKit documentation reaches the same depth.

## Background

cnotebook 5.0.0 renders, highlights, aligns and displays molecules with either engine (see `docs/engines.rst`, `docs/capabilities.rst`). The docs and README were written for OpenEye: `quickstart.rst`, `rendering.rst` and `c3d.rst` never mention RDKit, and the committed example outputs were rendered with OpenEye. Read the Docs builds the site from `docs/requirements.txt` alone, with neither toolkit installed, so every example output is a committed static file.

## Global Constraints

- Sphinx `>=7.0,<10`, theme `sphinx_rtd_theme`, existing extensions unchanged; no new docs dependency in `docs/requirements.txt` (the extension is local).
- CI's `sphinx-build -W -b html docs docs/_build/html` stays strict and green.
- OpenEye prose, code and outputs are kept word for word; converting a page only wraps OpenEye-specific passages in `openeye` blocks. No OpenEye text is shortened or reworded.
- Existing OpenEye output files are kept, not re-rendered.
- RDKit examples run against cnotebook 5.0.0 with RDKit 2025.09.2 or later, rdpandas 1.0.0 and rdpolars 1.0.0.
- No emojis anywhere; reStructuredText-style docstrings for Python.

## Part 1: The engine switch

### Authoring

A local extension `docs/_ext/engine_switch.py` (added to `sys.path` and `extensions` in `docs/conf.py`) registers one directive:

```rst
.. engine:: openeye

   OpenEye-specific content: prose, code blocks, images, raw HTML, iframes, admonitions.

.. engine:: rdkit

   RDKit-specific content.
```

- The argument is required and must be `openeye` or `rdkit`; anything else is a build error.
- An optional flag `:unpaired:` marks a block that deliberately has no counterpart (Part 2 names where). It changes nothing in the output; the docs tests read it.
- The directive parses its body as normal reStructuredText (nested directives and cross-references work) and wraps it in a container with the classes `engine-block` and `engine-<name>`, preceded by a small label ("OpenEye Toolkits" or "RDKit") with the class `engine-label`.
- Content outside `engine` blocks is shared by both engines.
- Non-HTML builders (for example `text`, `latex`) emit both blocks with their labels.

### Page chrome

`docs/_templates/layout.html` extends the RTD theme layout and inserts, above the breadcrumbs on every page (including `api/*`):

```
Engine: [OpenEye Toolkits | RDKit]   Examples and outputs on every page follow this choice.
```

The control is a `<select id="engine-select">` with a visible `<label>`. The bar carries the class `engine-bar` and is hidden unless the script has run (`html.engine-js .engine-bar` shows it).

### Script

`docs/_static/js/engine-switch.js`, no dependencies, loaded in the page head (`app.add_js_file(..., priority=...)` so it runs before the body renders, avoiding a flash of the hidden engine):

1. Selection order: the `engine` query parameter (`?engine=openeye|rdkit`), then `localStorage["cnotebook-docs-engine"]`, then `openeye`. An invalid value is ignored and falls through.
2. A valid query parameter is also saved to `localStorage`.
3. It sets `document.documentElement.dataset.engine` and adds the class `engine-js`; CSS (`docs/_static/css/engine-switch.css`) hides `.engine-block` whose engine differs: `html.engine-js[data-engine="openeye"] .engine-rdkit { display: none }` and the mirror rule. In switched mode the `.engine-label` elements are hidden too.
4. On `DOMContentLoaded` it sets the select's value; on `change` it updates `data-engine`, saves the choice and rewrites the address bar's `engine` parameter with `history.replaceState` (no reload).
5. On load and on `hashchange`, if the fragment's target element lies inside a hidden `.engine-block`, it switches to that block's engine (and saves it), then scrolls the target into view. Search results and cross-engine links therefore never land on hidden text.
6. Storage access is wrapped in `try`/`catch`; where `localStorage` is unavailable the page still switches, and the query parameter still works per page.

Without JavaScript the bar stays hidden and both versions of every block show with their labels.

## Part 2: Page content

### Conversion rules

- An engine-specific passage is any example, sentence or output that names toolkit objects, modules or options: `oechem`, `oedepict`, `oepandas`, `oepolars`, `OEColor`, `OEGetLightColors()`, OpenEye flavours, callbacks receiving `OE2DMolDisplay`, and so on. Each one is wrapped in `.. engine:: openeye` unchanged, and gets a `.. engine:: rdkit` counterpart of the same depth: idiomatic RDKit (`Chem.MolFromSmiles`, `rdpandas`/`rdpolars`, RDKit colours, callbacks receiving `RDKitDisplay`), the same narrative, and its own output.
- Blocks come in adjacent pairs: an `openeye` block is followed directly (blank lines aside) by its `rdkit` block. A block without a counterpart is allowed only with the directive flag `:unpaired:`, used solely in the places this spec names (the `migration-4` note and the RDKit DataFrames section of `dataframes.rst`).
- Where results differ by nature (2D coordinates, fingerprint bits, MCS results, ETKDG conformers, aromaticity model), the RDKit text says so and links to `capabilities`.
- OpenEye-only features (design units, `OEScalarGrid` maps, `tree` and `lingo` fingerprints and atom/bond type masks, OEB/OEDB/OEDU, the fingerprint aligner, approximate MCS, the cogwheel highlight style) keep their OpenEye text and outputs in an `openeye` block; the paired `rdkit` block holds a short `.. note::` "Not available with RDKit", naming the nearest alternative (from `capabilities.rst`) and linking there. These outputs are classed `unavailable` in the output manifest (Part 3) and get no RDKit render.
- Shared prose stays unmarked. Section headings stay outside engine blocks, so anchors and the table of contents are identical for both engines. A section whose whole body is engine-specific keeps its heading shared and its body in one block pair.
- Shared text may name the engines ("OpenEye", "RDKit") and compare them, but may not use one toolkit's API identifiers; the Testing section's leakage check enforces this.

### Page inventory

| Page | Treatment |
|---|---|
| `index.rst` | Gallery images and the raw HTML example get RDKit counterparts; intro names both engines. |
| `installation.rst` | Per-engine install instructions in engine blocks; shared requirements stay shared. |
| `quickstart.rst` | Full conversion (benzene, DataFrame table, marimo screenshot, small MolGrid, scaled benzene). |
| `rendering.rst` | Full conversion; `design_unit_image.png` and the `c3d-design-unit.html` iframe are `unavailable`. |
| `advanced_rendering.rst` | Convert every toolkit-specific passage (for example the import-hook text naming `oepandas`/`oepolars`); shared otherwise. |
| `configuration.rst` | Convert OpenEye-specific settings and examples; engine/style settings stay shared. |
| `dataframes.rst` | Full conversion of the pandas and polars sections, including the 11 raw HTML tables and `pandas_molgrid.png`. The existing "RDKit DataFrames" section (rdpandas/rdpolars columns, currently around lines 3744-3791) becomes one `:unpaired:` `rdkit` block under its shared heading: its content moves into the RDKit view, and the OpenEye view does not show it. The mixed-toolkit section that follows (one frame holding both kinds of columns, `MixedToolkitError`) stays shared because it concerns both engines; it is the only shared passage on the page allowed to name both toolkits' APIs, and the leakage check exempts it by heading. |
| `molgrid.rst` | Full conversion, including the 10 screenshots. |
| `c3d.rst` | Full conversion of molecule examples and the `c3d-benzene`, `c3d-two-mols` and `c3d-full-ui` iframes; design-unit sections and `c3d-design-unit.html` are `unavailable`. |
| `migration-5.rst` | Convert engine-specific examples; shared otherwise. |
| `migration-4.rst` | Not converted: the whole page stays shared and verbatim (4.x was OpenEye-only, so the guide is about OpenEye code by definition). One `:unpaired:` `rdkit` block directly under the title notes that the guide covers upgrading OpenEye code from 4.x and points RDKit users to `migration-5` and `engines`. The leakage check skips this page. |
| `parity_gallery.rst`, `capabilities.rst`, `engines.rst`, `styles.rst`, `api/*.rst` | No engine blocks (already engine-neutral or comparative); the bar still shows so the choice carries through. The leakage check skips these pages. |

## Part 3: RDKit example outputs

### Output manifest

`docs/engine_outputs.toml` is the authoritative list of every example output used by the docs pages and the README, one `[[output]]` table each:

```toml
[[output]]
id = "quickstart-benzene"            # stable identifier
openeye = "_static/benzene.png"      # existing OpenEye file, relative to docs/
rdkit = "_static/rdkit/benzene.png"  # omitted for kind "unavailable" and "shared"
kind = "depiction"                   # depiction | table | c3d-page | screenshot | unavailable | shared
used_by = ["docs/quickstart.rst", "README.md"]
source = "scripts/doc_examples/quickstart.py:benzene"  # the RDKit example code that produces it
```

Kinds:

- `depiction`: a PNG written by cnotebook's rendering API.
- `table`: a rendered DataFrame HTML table, written to `docs/_static/rdkit/tables/<id>.html` and included in the `rdkit` block with `.. raw:: html` and `:file:` (the OpenEye tables stay inline and verbatim).
- `c3d-page`: a standalone C3D HTML page written by the C3D API, shown with `.. iframe::`.
- `screenshot`: a PNG captured from a page in the headless browser (MolGrid states, marimo UIs, C3D screenshots).
- `unavailable`: an OpenEye-only output; the `rdkit` block carries the "Not available with RDKit" note instead.
- `shared`: one file used by both engines (the parity gallery images).

The initial classification:

| OpenEye output | Used by | Kind |
|---|---|---|
| `benzene.png`, `benzene_scaled.png`, `caffeine.png`, `caffeine_disp.png`, `qmol.png`, `highlight_OCF3.png`, `global_context_example.png`, `local_context_example.png`, `molecule_with_style.png` | quickstart, rendering, index, README | depiction |
| the raw HTML table in `index.rst`, the one in `quickstart.rst`, the 11 in `dataframes.rst` | index, quickstart, dataframes | table |
| `c3d-benzene.html`, `c3d-two-mols.html`, `c3d-full-ui.html` | c3d | c3d-page |
| `small_molgrid.png`, `simple_molgrid.png`, `molgrid_example.png`, `molgrid_selection.png`, `molgrid_smarts_filter.png`, `molgrid_pin_data.png`, `molgrid_pin_data_subset.png`, `molgrid_no_info.png`, `molgrid_dataframe_accessor.png`, `molgrid_series_accessor.png`, `molgrid_search_box.png`, `molgrid_cluster_B.png`, `molgrid_cluster_view.png`, `pandas_molgrid.png`, `marimo_ui_dataframe.png`, `marimo_pandas_polars.png`, `simple_pandas.png`, `pandas_highlight_and_align_dataframe.png` | quickstart, index, molgrid, dataframes, README | screenshot |
| `c3d-1jff.png` (README) | README | screenshot: C3D showing the 1JFF protein and ligand loaded from the PDB file rather than a design unit |
| `design_unit_image.png`, `c3d-design-unit.html` | rendering, c3d | unavailable |
| `parity/*.png` | parity_gallery | shared |

### Generation

- `scripts/render_doc_examples.py` reads the manifest and produces every RDKit output. Run from the repo root with the cnotebook venv, which must have the `rdkit`, `rdpandas`, `rdpolars` and `notebook` extras installed:

  ```bash
  venv/bin/python -c "import runpy; runpy.run_path('scripts/render_doc_examples.py', run_name='__main__')" -- [--only ID ...] [--check]
  ```

  `--only` limits the run to the given ids. `--check` regenerates the text outputs (`table`, `c3d-page`) into a temporary directory and exits non-zero listing any that differ from the committed files; binary PNGs are not compared. It is not run in CI (no toolkits there).
- The RDKit example code lives in `scripts/doc_examples/*.py`, one module per docs page, one function per manifest `source`. Each function builds its molecules and returns the object to render (a molecule, a frame, a MolGrid, a C3D viewer); the code shown in the docs' `rdkit` blocks is the body of that function. The marimo screenshots come from marimo apps in `scripts/doc_examples/marimo/` (RDKit counterparts of the apps the OpenEye screenshots were taken from), served with `marimo run` on a local port and captured from the live page (Decision 12).
- Screenshots are captured by `scripts/capture_doc_screens.mjs`, a Node script using Playwright's Node API with the chromium headless shell. `playwright` is added to `package.json` devDependencies at an exact version and to `package-lock.json`; `npx playwright install chromium-headless-shell` installs the browser. The Python script writes a JSON job file (page path or URL, viewport width and height, device scale factor, an ordered list of actions such as `click <selector>` and `type <selector> <text>`, a wait condition, and the output path) and runs `node scripts/capture_doc_screens.mjs <job.json>`. A failed capture exits non-zero with the job id; the Python script stops and reports it.
- Each screenshot's viewport and scale are recorded in its manifest entry and chosen to match the OpenEye counterpart's pixel size where the content allows, so reruns give the same dimensions.
- Assumption: Playwright's Node API drives the MolGrid widget (selection, search, pinned data, cluster view) and a `marimo export html` page in the chromium headless shell on this machine, and C3D with RDKit loads 1JFF from a PDB file, validate via a probe that captures one MolGrid selection screenshot, one exported marimo page and the 1JFF C3D page, before any screenshot output is produced. A failed probe is a plan conflict to raise with the user, not something to work around.
- A missing image, iframe or included table file fails the strict Sphinx build, which guards every reference.

## Part 4: README.md

- Opening: the gallery images and introduction say cnotebook works with either engine. Each gallery image gets an RDKit counterpart from the manifest, shown in the same per-engine `<details>` pattern below. The badges stay.
- Installation: both engines' commands shown openly (for example `pip install "cnotebook[openeye,oepandas]"` and `pip install "cnotebook[rdkit,rdpandas]"`, plus polars and `all` forms), matching `pyproject.toml` extras.
- Every toolkit-specific statement, not only examples, is either rewritten as shared prose that covers both engines while keeping every OpenEye fact, or given a paired RDKit counterpart. The "Molecule Support" feature list, for instance, keeps each OpenEye item (`oechem.OEMolBase`, `QueryDtype`, `OE2DMolDisplay`, `OEDesignUnit`, OEPandas, OEPolars) and gains the RDKit items (`Chem.Mol`, query molecules, `RDKitDisplay`, rdpandas, rdpolars), with design units marked OpenEye only.
- Every example section keeps its shared explanation and is followed by two collapsed blocks, OpenEye first:

  ```html
  <details>
  <summary><b>OpenEye Toolkits</b></summary>

  ...existing OpenEye example, verbatim...

  </details>

  <details>
  <summary><b>RDKit</b></summary>

  ...RDKit example of the same depth, with its own image from docs/_static/rdkit/ where the README shows one...

  </details>
  ```

- Both blocks start closed (no `open` attribute). PyPI does not support `<details>` and shows both versions in sequence.
- OpenEye-only sections (C3D design units) get an RDKit block with the "Not available with RDKit" note and the nearest alternative.
- No README content is removed or shortened.

## Testing

- `tests/test_docs_engine_switch.py`, reading the sources (no Sphinx needed):
  - every `.. engine::` argument is `openeye` or `rdkit`;
  - pairing: on every page in the inventory marked for conversion, each `openeye` block is followed by an `rdkit` block and each `rdkit` block follows an `openeye` block, except blocks flagged `:unpaired:`, which appear only on `migration-4.rst` and in the RDKit DataFrames section of `dataframes.rst`;
  - per-page minimums: each converted page has at least as many block pairs as it has manifest outputs of kinds other than `shared` (each output sits in a pair);
  - leakage: on converted pages, outside engine blocks, no line (prose or code) contains an OpenEye API identifier (`oechem`, `oedepict`, `oegraphsim`, `oepandas`, `oepolars`, `OE` followed by a capital letter, as in `OEGraphMol` or `OEColor`) or an RDKit API identifier (`rdkit`, `Chem.`, `rdMolDraw2D`, `rdpandas`, `rdpolars`, `RDKitDisplay`); the mixed-toolkit section of `dataframes.rst` is exempt by heading, and `migration-4.rst` and the neutral pages are skipped;
  - manifest: every manifest `openeye` and `rdkit` path exists; every image, figure, iframe and `raw :file:` path inside an `rdkit` block is a manifest `rdkit` path; every OpenEye output referenced by a converted page has a manifest entry; `unavailable` entries sit in pairs whose `rdkit` block contains the "Not available with RDKit" note;
  - README: `<details>` blocks come in OpenEye/RDKit pairs, OpenEye first, with no `open` attribute; every README image has a manifest entry.
- `tests/test_docs_engine_switch_build.py`: builds a two-page sample project with `sphinx.application.Sphinx` in a temporary directory (HTML and `text` builders) and asserts the container classes, the labels, the bar on every page, the `:unpaired:` flag, and the build error for an invalid engine name. It skips when Sphinx is not installed, unless `CNOTEBOOK_REQUIRE_SPHINX=1` is set, in which case a missing Sphinx fails it. It does not import cnotebook.
- CI: the `docs` job installs `pytest` alongside `docs/requirements.txt` and runs `CNOTEBOOK_REQUIRE_SPHINX=1 python -m pytest tests/test_docs_engine_switch_build.py` before `sphinx-build -W`. The source-reading tests run in every existing pytest job. The `js` job runs the script's vitest tests (the job's submodule checkout problem predates this work).
- JavaScript: `tests/js/engine-switch.test.js` with the existing vitest + happy-dom setup: precedence (query over storage over default), invalid values ignored, change saves and rewrites the URL without reload, a fragment inside a hidden block switches engines, and a throwing `localStorage` still switches.
- Equal depth is a review check, not a mechanical one: each conversion task's reviewer compares every block pair for matching narrative, options covered and output, and confirms the OpenEye text is unchanged (`git diff` shows only added directive lines and indentation around it).
- Local verification before finish: build the docs and load two pages in the headless browser; a choice made on the first page shows on the second, and `?engine=rdkit` overrides a saved `openeye`.

## Decisions

1. **One site filtered in the browser.** A local `engine` directive marks engine-specific content, a template adds the dropdown to every page, and a script stores the choice in `localStorage`. Rejected: mirrored `openeye/` and `rdkit/` page trees generated by a custom extension (rewriting navigation, cross-references and search is high upkeep), and two tagged builds published as separate Read the Docs sites (two build and deploy paths). Chosen because it keeps one build, stable URLs and one page per topic. Codex proposed the same approach independently.
2. **Code, prose and outputs all switch.** Rejected: switching only code and prose with shared OpenEye outputs, and RDKit outputs only where they differ. Chosen so readers see what their own engine produces.
3. **Dropdown in a bar above the breadcrumbs.** Rejected: the sidebar under the search box (hidden inside the collapsed menu on phones) and a compact control beside the breadcrumbs (easy to miss). Chosen because it is the first thing on every page at every width.
4. **OpenEye is the default when nothing is chosen.** Matches every release before 5.0.
5. **No JavaScript shows both engines, labelled.** Nothing is hidden from readers without scripts or from non-HTML builders.
6. **README keeps its full length with collapsed per-engine blocks, both closed.** Rejected: shortening the README to an overview, and OpenEye-only examples with RDKit notes. The user asked that OpenEye detail not decrease and that RDKit get similar quality. Both blocks start closed so neither engine reads as the primary one.
7. **OpenEye outputs are kept, RDKit outputs are generated by a committed script.** Rejected: re-rendering the OpenEye outputs too. Keeps the OpenEye pages unchanged and makes the RDKit outputs reproducible.
8. **An output manifest drives generation and tests.** `docs/engine_outputs.toml` classifies every output (`depiction`, `table`, `c3d-page`, `screenshot`, `unavailable`, `shared`); the generator and the tests read it, so the artifact set has one definition.
9. **RDKit tables are included files; OpenEye tables stay inline.** Generated tables live in `docs/_static/rdkit/tables/` and are included with `raw :file:`, so regeneration never edits `.rst` sources and the OpenEye pages stay verbatim.
10. **Screenshots use Playwright's Node API, pinned in `package.json`.** The existing headless-shell recipe loads pages but cannot click or type; Playwright is already the source of the CI browser. A probe validates it before any screenshot work.
11. **The migration-4 guide stays shared.** It documents OpenEye-only 4.x code, so it is not split into blocks; RDKit readers get one note pointing to the 5.0 guide.
12. **marimo screenshots are captured from a live `marimo run` server.** Added 2026-12-14 during execution, approved by the user. A static `marimo export html` page drops the live table's search, pagination and Download controls, which the OpenEye screenshots show and the shared prose promises. Rejected: keeping the static export (fewer controls than the OpenEye image beside the same sentence).
