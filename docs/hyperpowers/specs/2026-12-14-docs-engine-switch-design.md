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
- Where results differ by nature (2D coordinates, fingerprint bits, MCS results, ETKDG conformers, aromaticity model), the RDKit text says so and links to `capabilities`.
- OpenEye-only features (design units, `OEScalarGrid` maps, `tree` and `lingo` fingerprints and atom/bond type masks, OEB/OEDB/OEDU, the fingerprint aligner, approximate MCS, the cogwheel highlight style) keep their OpenEye text in an `openeye` block; the `rdkit` block holds a short `.. note::` "Not available with RDKit", naming the nearest alternative (from `capabilities.rst`) and linking there.
- Shared prose stays unmarked. Headings stay shared, so anchors and the table of contents are identical for both engines.

### Page inventory

| Page | Treatment |
|---|---|
| `index.rst` | Gallery images and the raw HTML example get RDKit counterparts; intro names both engines. |
| `installation.rst` | Per-engine install instructions in engine blocks; shared requirements stay shared. |
| `quickstart.rst` | Full conversion (benzene, DataFrame table, marimo screenshot, small MolGrid, scaled benzene). |
| `rendering.rst` | Full conversion; `design_unit_image.png` and the `c3d-design-unit.html` iframe get the RDKit note. |
| `advanced_rendering.rst` | Convert every toolkit-specific passage; shared otherwise. |
| `configuration.rst` | Convert OpenEye-specific settings and examples; engine/style settings stay shared. |
| `dataframes.rst` | Full conversion of the pandas and polars sections, including the 11 raw HTML tables and `pandas_molgrid.png`; the existing rdpandas/rdpolars and mixed-toolkit sections stay shared. |
| `molgrid.rst` | Full conversion, including the 10 screenshots. |
| `c3d.rst` | Full conversion of molecule examples and the `c3d-benzene`, `c3d-two-mols` and `c3d-full-ui` iframes; design-unit sections get the RDKit note. |
| `migration-5.rst` | Convert engine-specific examples; shared otherwise. |
| `migration-4.rst` | Unchanged OpenEye text; one RDKit block noting the guide covers upgrading OpenEye code from 4.x. |
| `parity_gallery.rst`, `capabilities.rst`, `engines.rst`, `styles.rst`, `api/*.rst` | No engine blocks (already engine-neutral or comparative); the bar still shows so the choice carries through. |

## Part 3: RDKit example outputs

- Every OpenEye output referenced by a converted page gets an RDKit render: depiction PNGs, the 13 raw HTML DataFrame tables (inline SVG), MolGrid screenshots, the C3D iframe pages, and the marimo screenshots (`marimo_ui_dataframe.png`, `marimo_pandas_polars.png`).
- RDKit files live under `docs/_static/rdkit/` with the same file names as their OpenEye counterparts (for example `docs/_static/rdkit/benzene.png`, `docs/_static/rdkit/c3d-benzene.html`). Raw HTML tables are inlined in the `rdkit` block like their OpenEye counterparts.
- `scripts/render_doc_examples.py` produces every RDKit output from the RDKit example code, run from the repo root with the cnotebook venv (the same `runpy` pattern as `scripts/parity_gallery.py`). It is not run in CI (no toolkits there) and is idempotent: rerunning it rewrites the same files. Each output records which docs page and example it belongs to in a table at the top of the script.
- Static depictions, tables and C3D pages are written directly by cnotebook's APIs. Screenshots of interactive states (MolGrid selection, search, pinned data, clusters; marimo UIs) are captured with a scripted headless browser.
- Assumption: interactive MolGrid states and the marimo UI can be captured locally by driving the pages with Playwright's Node API and the cached chromium headless shell (the recipe in `scripts/headless_check.py` covers static loads only), validate via a probe that captures one MolGrid selection screenshot and one `marimo export html` page.
- A missing image or iframe file fails the strict Sphinx build, which guards every reference.

## Part 4: README.md

- Opening: the gallery images and introduction say cnotebook works with either engine. The badges stay.
- Installation: both engines' commands shown openly (for example `pip install "cnotebook[openeye,oepandas]"` and `pip install "cnotebook[rdkit,rdpandas]"`, plus polars and `all` forms), matching `pyproject.toml` extras.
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

- `tests/test_docs.py` (or a new `tests/test_docs_engine_switch.py` beside it), reading the `.rst` sources:
  - every `.. engine::` argument is `openeye` or `rdkit`;
  - every page listed for conversion that has an `openeye` block also has an `rdkit` block;
  - on converted pages, no code line importing or calling `oechem`, `oedepict`, `oepandas` or `oepolars` sits outside an `openeye` block, and none importing `rdkit`, `rdpandas` or `rdpolars` sits outside an `rdkit` block (the shared rdpandas/rdpolars and mixed-toolkit sections of `dataframes.rst` are exempted by name);
  - every image, figure and iframe path inside an `rdkit` block exists under `docs/_static/rdkit/`;
  - README `<details>` blocks come in OpenEye/RDKit pairs, OpenEye first, with no `open` attribute.
- Extension test: build a two-page sample project with `sphinx.application.Sphinx` in a temporary directory (HTML and `text` builders) and assert the container classes, the labels, the bar on every page, and the build error for an invalid engine name. Skipped when Sphinx is not installed.
- JavaScript: `tests/js/engine-switch.test.js` with the existing vitest + happy-dom setup: precedence (query over storage over default), invalid values ignored, change saves and rewrites the URL without reload, a fragment inside a hidden block switches engines, and a throwing `localStorage` still switches.
- CI: the existing `docs` job (`sphinx-build -W`) and `js` job cover the build and the script.
- Local verification before finish: build the docs and load two pages in the headless browser; a choice made on the first page shows on the second, and `?engine=rdkit` overrides a saved `openeye`.

## Decisions

1. **One site filtered in the browser.** A local `engine` directive marks engine-specific content, a template adds the dropdown to every page, and a script stores the choice in `localStorage`. Rejected: mirrored `openeye/` and `rdkit/` page trees generated by a custom extension (rewriting navigation, cross-references and search is high upkeep), and two tagged builds published as separate Read the Docs sites (two build and deploy paths). Chosen because it keeps one build, stable URLs and one page per topic. Codex proposed the same approach independently.
2. **Code, prose and outputs all switch.** Rejected: switching only code and prose with shared OpenEye outputs, and RDKit outputs only where they differ. Chosen so readers see what their own engine produces.
3. **Dropdown in a bar above the breadcrumbs.** Rejected: the sidebar under the search box (hidden inside the collapsed menu on phones) and a compact control beside the breadcrumbs (easy to miss). Chosen because it is the first thing on every page at every width.
4. **OpenEye is the default when nothing is chosen.** Matches every release before 5.0.
5. **No JavaScript shows both engines, labelled.** Nothing is hidden from readers without scripts or from non-HTML builders.
6. **README keeps its full length with collapsed per-engine blocks, both closed.** Rejected: shortening the README to an overview, and OpenEye-only examples with RDKit notes. The user asked that OpenEye detail not decrease and that RDKit get similar quality. Both blocks start closed so neither engine reads as the primary one.
7. **OpenEye outputs are kept, RDKit outputs are generated by a committed script.** Rejected: re-rendering the OpenEye outputs too. Keeps the OpenEye pages unchanged and makes the RDKit outputs reproducible.
