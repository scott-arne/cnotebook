# Docs Engine Switch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use hyperpowers:subagent-driven-development (recommended) or hyperpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. A correction added during execution that alters one of the spec's decisions names it: `Correction (<date>), decision <N> (<title>):`.

**Spec:** docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md

**Goal:** Give every Sphinx page an OpenEye/RDKit engine dropdown that switches code, prose and outputs and is remembered across pages, give every engine-specific passage of the docs and README an RDKit counterpart of equal depth, and generate the RDKit outputs from committed example code.

**Architecture:** A local Sphinx directive (`.. engine:: openeye|rdkit`) wraps engine-specific content in labelled containers. A template adds the dropdown bar above the breadcrumbs, and a head script plus CSS hide the other engine's blocks. The script stores the choice in `localStorage` and accepts an `?engine=` override. `docs/engine_outputs.toml` lists every example output. `scripts/render_doc_examples.py` produces the RDKit outputs from `scripts/doc_examples/`, taking screenshots through a Playwright Node script. Source-reading pytest checks enforce pairing, leakage and manifest coverage.

**Tech Stack:** Sphinx 7-9 with sphinx_rtd_theme and docutils directives, vanilla JavaScript with vitest + happy-dom, Python 3.11+ (`tomllib`), Playwright Node API with the chromium headless shell, RDKit 2025.09.2+, rdpandas 1.0.0, rdpolars 1.0.0, marimo.

## Global Constraints

These are copied from the spec:

- Sphinx `>=7.0,<10`, theme `sphinx_rtd_theme`, existing extensions unchanged; no new docs dependency in `docs/requirements.txt` (the extension is local).
- CI's `sphinx-build -W -b html docs docs/_build/html` stays strict and green.
- OpenEye prose, code and outputs are kept word for word; converting a page only wraps OpenEye-specific passages in `openeye` blocks. No OpenEye text is shortened or reworded.
- Existing OpenEye output files are kept, not re-rendered.
- RDKit examples run against cnotebook 5.0.0 with RDKit 2025.09.2 or later, rdpandas 1.0.0 and rdpolars 1.0.0.
- No emojis anywhere; reStructuredText-style docstrings for Python.

Repository rules:

- Work on branch `feat/docs-engine-switch` in `/Users/johnss51/Development/python/cnotebook` (base `master`). Never push.
- Commit messages carry no `Co-Authored-By` or other attribution line. Before every commit, run `git diff --cached | python3 ~/.claude/scripts/realval-scan.py` and expect `hits: 0`.
- Python runs through the project venv: `venv/bin/python`. Packages go into that venv only (`uv pip install --python venv/bin/python ...`), never into a micromamba environment.
- The venv lacks `sphinx-iframes`, and holds rdpandas 0.1.0 and rdpolars 0.1.0. Task 1, Step 1 installs the `rdkit`, `rdpandas`, `rdpolars` and `notebook` extras and `docs/requirements.txt` into it, and checks the versions. Every later task builds the docs with `venv/bin/python -m sphinx -W -b html docs docs/_build/html`.

Merge-expected files (several tasks edit them, each after the one before):

- **Merge-expected files:** `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`

Plan-level decisions that fill in what the spec leaves open:

- **Bar template.** The spec names `docs/_templates/layout.html`, but the RTD theme includes `breadcrumbs.html` from inside its `content` block. The bar is therefore added in `docs/_templates/breadcrumbs.html`, which renders the bar and then `{% include "!breadcrumbs.html" %}`. This was verified with Sphinx 9.2 and sphinx_rtd_theme on 2026-12-14: the bar lands directly above `<ul class="wy-breadcrumbs">`. No `layout.html` is added.
- **Manifest entries without a generated file.** `table` entries have no `openeye` key, because the OpenEye table is inline in the page. The single `shared` entry `parity-gallery` uses the glob `_static/parity/*.png` as its `openeye` value.
- **The mixed-toolkit section.** In `dataframes.rst` the heading "RDKit columns (rdpandas and rdpolars)" stays as it is, because two existing `RDKit columns (rdpandas and rdpolars)`_ references (lines 21 and 2028) link to it by title. Its rdpandas/rdpolars body becomes one `:unpaired:` `rdkit` block, and the mixed-toolkit paragraph after it stays shared. The leakage check exempts this section by its title, including the heading lines themselves.
- **What the leakage check ignores.** It ignores identifiers inside URLs (`https?://\S+`) and the quoted engine names `"rdkit"`/`'rdkit'`, so shared engine-selection code such as `configure(engine="rdkit")` is allowed.
- **Network access.** Network commands (`uv pip install`, `npm install`, `npx playwright install`, the 1JFF download) inherit the session's proxy settings. Do not add proxy variables to any command.
- **Pages the tests treat as converted.** The page-level source checks apply to the paths listed in `CONVERTED_PAGES` in `tests/test_docs_engine_switch.py`. Each conversion task appends its page, and Task 18 asserts the list is complete.

### Conversion procedure (Tasks 6 to 17)

Every conversion task follows these steps for the page it owns. Its own text lists the outputs and anything particular to the page.

1. **Write the example code.** For each output of kind `depiction`, `table`, `c3d-page` or `screenshot` that the task owns, add one function to `scripts/doc_examples/<module>.py`. The exception is a marimo screenshot, which instead gets an app at `scripts/doc_examples/marimo/<app>.py`. `unavailable` and `shared` entries get no code. Each function has a docstring, builds its own molecules, and returns the object the generator renders. The supported return types are listed in Task 5's Interfaces. The module gets a one-line module docstring. RDKit code shown in a docs `rdkit` block is that function's body, plus imports.
2. **Fill in the manifest entries.** Add the task's entries to `docs/engine_outputs.toml`, using exactly the ids, paths, kinds and `used_by` values in the manifest table below. For generated entries, add `source`: either `"scripts/doc_examples/<module>.py:<function>"`, or the app path for a marimo screenshot, with no `:function`. `unavailable` and `shared` entries have no `source`. For screenshots, also add `viewport`, `scale`, `capture`, `actions` and `wait_for`. Choose viewport and scale so the PNG has the OpenEye counterpart's pixel size where the content allows. `file docs/_static/<name>.png` prints that size.
3. **Render.** Run `venv/bin/python -c "import runpy; runpy.run_path('scripts/render_doc_examples.py', run_name='__main__')" -- --only <id> [<id> ...]`. Then Read every PNG it wrote next to its OpenEye counterpart, to confirm the RDKit image shows the same scene. A blank, cropped or wrong image is a failure to fix before going on.
4. **Wrap the OpenEye text.** Put every engine-specific passage (as defined in the spec's Conversion rules) under `.. engine:: openeye`. Indent its lines by exactly 4 spaces and change nothing else inside them. Headings stay outside blocks. A section whose whole body is engine-specific keeps its heading shared, with the body in one block pair.
5. **Write the RDKit counterpart.** Directly after each `openeye` block (blank lines aside), add a `.. engine:: rdkit` block at the same indentation. It gets the same narrative, the same options covered, RDKit code (`Chem.MolFromSmiles`, `rdpandas`/`rdpolars`, RDKit colours, callbacks receiving `RDKitDisplay`), and its own output: `.. image:: _static/rdkit/...`, `.. iframe:: _static/rdkit/...`, or for tables `.. raw:: html` with `:file: _static/rdkit/tables/<id>.html`. Where results differ by nature (2D coordinates, fingerprint bits, MCS, conformers, aromaticity), say so and link `:doc:`capabilities``. For an OpenEye-only feature, the `rdkit` block is a `.. note::` that starts with "Not available with RDKit", names the nearest alternative from `docs/capabilities.rst`, and links `:doc:`capabilities``.
6. **Register the page.** Append the page path (for example `"docs/quickstart.rst"`) to `CONVERTED_PAGES`.
7. **Verify.** Run all four checks:
   - `venv/bin/python -m pytest tests/test_docs_engine_switch.py tests/test_docs.py -q` passes.
   - `venv/bin/python -m sphinx -W -b html docs docs/_build/html` exits 0.
   - `git diff -w master -- docs/<page>.rst | grep -E '^-[^-]'` prints nothing. The whitespace-blind diff shows only added lines, so no OpenEye line changed. 
   - `ruff check` passes on every new or modified Python file.
8. **Commit** the page, the example module, the manifest, the test list and the generated files under `docs/_static/rdkit/`.

**Review check for every conversion task.** The task reviewer compares every block pair for matching narrative, options covered and output. The reviewer also confirms the OpenEye text is unchanged: the step 7 `git diff -w` output shows only added directive lines, RDKit text and indentation.

### Output manifest table

Paths are relative to `docs/`. The `rdkit` path of a `table` entry is always `_static/rdkit/tables/<id>.html`. Every other generated `rdkit` path is `_static/rdkit/` plus the OpenEye file name. The owner is the task that renders the output and creates the entry.

| id | openeye | kind | used_by | owner |
|---|---|---|---|---|
| quickstart-benzene | `_static/benzene.png` | depiction | docs/quickstart.rst, README.md | Task 6 |
| quickstart-benzene-scaled | `_static/benzene_scaled.png` | depiction | docs/quickstart.rst | Task 6 |
| quickstart-table | (inline) | table | docs/quickstart.rst | Task 6 |
| quickstart-marimo-ui | `_static/marimo_ui_dataframe.png` | screenshot | docs/quickstart.rst | Task 6 |
| quickstart-small-molgrid | `_static/small_molgrid.png` | screenshot | docs/quickstart.rst | Task 6 |
| rendering-caffeine | `_static/caffeine.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-qmol | `_static/qmol.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-caffeine-disp | `_static/caffeine_disp.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-highlight-ocf3 | `_static/highlight_OCF3.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-global-context | `_static/global_context_example.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-local-context | `_static/local_context_example.png` | depiction | docs/rendering.rst | Task 7 |
| rendering-design-unit | `_static/design_unit_image.png` | unavailable | docs/rendering.rst | Task 7 |
| rendering-c3d-design-unit | `_static/c3d-design-unit.html` | unavailable | docs/rendering.rst, docs/c3d.rst | Task 7 |
| index-molecule-with-style | `_static/molecule_with_style.png` | depiction | docs/index.rst, README.md | Task 8 |
| index-marimo-pandas-polars | `_static/marimo_pandas_polars.png` | screenshot | docs/index.rst, README.md | Task 8 |
| index-table | (inline) | table | docs/index.rst | Task 8 |
| index-molgrid-example | `_static/molgrid_example.png` | screenshot | docs/index.rst | Task 8 |
| dataframes-pandas-molecules | (inline, line 48) | table | docs/dataframes.rst | Task 10 |
| dataframes-pandas-highlight-a | (inline, line 185) | table | docs/dataframes.rst | Task 10 |
| dataframes-pandas-highlight-b | (inline, line 306) | table | docs/dataframes.rst | Task 10 |
| dataframes-pandas-highlight-c | (inline, line 420) | table | docs/dataframes.rst | Task 10 |
| dataframes-pandas-align | (inline, line 689) | table | docs/dataframes.rst | Task 11 |
| dataframes-pandas-fingerprint | (inline, line 961) | table | docs/dataframes.rst | Task 11 |
| dataframes-polars-molecules | (inline, line 2052) | table | docs/dataframes.rst | Task 12 |
| dataframes-polars-highlight-a | (inline, line 2154) | table | docs/dataframes.rst | Task 12 |
| dataframes-polars-highlight-b | (inline, line 2255) | table | docs/dataframes.rst | Task 12 |
| dataframes-polars-align | (inline, line 2467) | table | docs/dataframes.rst | Task 13 |
| dataframes-polars-fingerprint | (inline, line 2711) | table | docs/dataframes.rst | Task 13 |
| dataframes-pandas-molgrid | `_static/pandas_molgrid.png` | screenshot | docs/dataframes.rst | Task 14 |
| molgrid-simple | `_static/simple_molgrid.png` | screenshot | docs/molgrid.rst, README.md | Task 15 |
| molgrid-selection | `_static/molgrid_selection.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-smarts-filter | `_static/molgrid_smarts_filter.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-pin-data | `_static/molgrid_pin_data.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-pin-data-subset | `_static/molgrid_pin_data_subset.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-no-info | `_static/molgrid_no_info.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-dataframe-accessor | `_static/molgrid_dataframe_accessor.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-series-accessor | `_static/molgrid_series_accessor.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-search-box | `_static/molgrid_search_box.png` | screenshot | docs/molgrid.rst | Task 15 |
| molgrid-cluster-b | `_static/molgrid_cluster_B.png` | screenshot | docs/molgrid.rst | Task 15 |
| c3d-benzene | `_static/c3d-benzene.html` | c3d-page | docs/c3d.rst | Task 16 |
| c3d-two-mols | `_static/c3d-two-mols.html` | c3d-page | docs/c3d.rst | Task 16 |
| c3d-full-ui | `_static/c3d-full-ui.html` | c3d-page | docs/c3d.rst | Task 16 |
| readme-simple-pandas | `_static/simple_pandas.png` | screenshot | README.md | Task 17 |
| readme-molgrid-cluster-view | `_static/molgrid_cluster_view.png` | screenshot | README.md | Task 17 |
| readme-c3d-1jff | `_static/c3d-1jff.png` | screenshot | README.md | Task 17 |
| readme-pandas-highlight-align | `_static/pandas_highlight_and_align_dataframe.png` | screenshot | README.md | Task 17 |
| parity-gallery | `_static/parity/*.png` | shared | docs/parity_gallery.rst | Task 3 |

The line numbers point at the `.. raw:: html` directives as of commit 01d0bca, in order of appearance. Each table id matches its section: molecules is "Creating Molecule Columns", highlight-a/b/c are the three tables of "Substructure Highlighting", align is "Molecular Alignment", fingerprint is "Fingerprint Similarity".

## Review Focus

- **Hidden-block fragments.** A search result or cross-page link whose `#fragment` points into the other engine's hidden block should switch engines and scroll to the target, never land on invisible text. Task 2's `fragment in a hidden block` and `hashchange` tests cover this.
- **Storage disabled.** Private windows, or `file://` pages where `localStorage` throws, should still switch on the dropdown and on `?engine=`. Task 2's throwing-storage test covers this.
- **Readers without JavaScript and the text builder.** Both engines should show, labelled, with the bar hidden. Task 1's text-builder and no-script CSS tests cover this.
- **Shared prose naming one toolkit.** An RDKit reader should never meet `oechem` or `OEGraphMol` in shared text, and an OpenEye reader should never meet `Chem.` in shared text. Task 3's leakage tests cover this, with the exemptions named above.
- **Generated outputs going stale or missing.** A missing RDKit image or table should fail the build or the tests, and a table that changed after an API change should be caught. The strict Sphinx build, Task 3's manifest-path tests and Task 5's `--check` cover this.

## Grounding

- Docs source tests: `tests/test_docs.py:1-7`, a module-level `_REPO_ROOT` and plain `read_text()` assertions with path-qualified messages; `tests/test_docs.py:65-86`, an indentation-aware RST directive body scanner (the pattern for the `.. engine::` parser).
- Loading a script by path in tests: `tests/test_headless_check.py:22-40` (`_load` via `importlib.util.spec_from_file_location`).
- Script layout and argv handling for `runpy`: `scripts/parity_gallery.py:1-31` (module docstring with usage, `ROOT`, `sys.path` insert) and `scripts/parity_gallery.py:185-246` (`main(argv) -> int`, dropping a leading `--`).
- JS tests: `tests/js/molgrid.test.js:1-12` (vitest imports, file paths resolved from `fileURLToPath(import.meta.url)`), `vitest.config.js:1-8` (happy-dom, `tests/js/**/*.test.js`).
- Sphinx config: `docs/conf.py:40-51` (`extensions`, `templates_path`), `docs/conf.py:120-121` (`setup(app)` adding `css/custom.css`).
- CI docs job: `.github/workflows/ci.yml:50-58`.
- Static exports the generator saves: `cnotebook/grid/grid.py:1269` (`MolGrid.save(path) -> Path`), `cnotebook/c3d/c3d.py:1232` (`C3D.save(path) -> Path`), `cnotebook/core/render.py:593-596` (`save_image(obj, path, *, format=None, ctx=None, **options) -> Path`), `cnotebook/pandas_ext.py:278` (`render_dataframe(df, ...) -> str`), `cnotebook/polars_ext.py:331` (`render_polars_dataframe(df, ...) -> str`), `cnotebook/core/context.py:614` (`CNotebookContext.reset()`), `cnotebook/core/context.py:707` (`cnotebook_context`).
- Inline OpenEye table wrapper the RDKit tables copy: `docs/dataframes.rst:48-50` (`<div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html">`).
- Error handling in scripts: `scripts/parity_gallery.py:185-246` returns an exit status from `main`. There is no existing custom exception for manifests; `ManifestError` is new.
- Sphinx directive or template code: none; no existing pattern in this repository.
- Playwright Node scripts: none; no existing pattern (the headless shell is driven from Python in `scripts/headless_check.py`).

---

## Stage 1: The engine switch

### Task 1: Sphinx `engine` directive, bar template and CSS

**Risk tier:** standard — new Sphinx extension, template and CI change across several files

**Depends on:** none

**Files:**
- Create: `docs/_ext/engine_switch.py`
- Create: `docs/_templates/breadcrumbs.html`
- Create: `docs/_static/css/engine-switch.css`
- Modify: `docs/conf.py:9-10` (add `_ext` to `sys.path`), `docs/conf.py:40-48` (append `"engine_switch"` to `extensions`)
- Modify: `.github/workflows/ci.yml:50-58`
- Test: `tests/test_docs_engine_switch_build.py`

**Interfaces:**
- Produces: `.. engine:: <openeye|rdkit>` with the optional flag `:unpaired:`. Its HTML output is `<div class="engine-block engine-<name> docutils container">` holding a first child `<p class="engine-label">OpenEye Toolkits</p>` (or `RDKit`) and then the parsed body.
- Produces: `setup(app) -> dict` in `docs/_ext/engine_switch.py`. It registers the directive, `css/engine-switch.css` and `js/engine-switch.js` (no `defer`/`async`; the JS file itself is Task 2's), and returns `{"parallel_read_safe": True, "parallel_write_safe": True}`.
- Produces: the bar markup on every HTML page: `<div class="engine-bar"><label for="engine-select">Engine:</label> <select id="engine-select"><option value="openeye">OpenEye Toolkits</option><option value="rdkit">RDKit</option></select> <span class="engine-bar-note">Examples and outputs on every page follow this choice.</span></div>`.
- Produces: the CSS contract that Task 2 relies on: `.engine-bar { display: none }` and `html.engine-js .engine-bar { display: flex }` (or block); `html.engine-js[data-engine="openeye"] .engine-rdkit { display: none }` and `html.engine-js[data-engine="rdkit"] .engine-openeye { display: none }`; `html.engine-js .engine-label { display: none }`.

- [ ] **Step 1: Bring the venv up to the required versions**

Run: `uv pip install --python venv/bin/python -e ".[rdkit,rdpandas,rdpolars,notebook]" -r docs/requirements.txt`
Then run: `venv/bin/python -c "import importlib.metadata as m; [print(n, m.version(n)) for n in ('cnotebook', 'rdkit', 'rdpandas', 'rdpolars', 'marimo', 'sphinx', 'sphinx-iframes')]"`
Expected: cnotebook 5.0.0, rdkit 2025.9.2 or later, rdpandas 1.0.0 or later, rdpolars 1.0.0 or later, and marimo, sphinx and sphinx-iframes present. Before this step the venv held rdpandas 0.1.0 and rdpolars 0.1.0, and no sphinx-iframes. A version below its floor stops the task with a report.

Then run `venv/bin/python -m sphinx -W -b html docs docs/_build/html` on the unchanged tree. It exits 0, which is the baseline.

- [ ] **Step 2: Write the failing build tests**

`tests/test_docs_engine_switch_build.py` must not import cnotebook. At module level it imports Sphinx inside `try`. On `ImportError` it re-raises when `os.environ.get("CNOTEBOOK_REQUIRE_SPHINX") == "1"`, and otherwise calls `pytest.skip(..., allow_module_level=True)`. `sphinx_rtd_theme` is handled the same way.

A module-scoped fixture builds a sample project in `tmp_path_factory` with `sphinx.application.Sphinx(src, src, out, doctrees, buildername, warningiserror=True, status=None)`, once for `html` and once for `text`. Its `conf.py`:

```python
import sys
sys.path.insert(0, "<repo>/docs/_ext")
extensions = ["engine_switch"]
html_theme = "sphinx_rtd_theme"
templates_path = ["<repo>/docs/_templates"]
```

The `<repo>` paths are filled in as absolute paths. `index.rst` has a toctree naming `page2`, then:

```rst
.. engine:: openeye

   Body for OpenEye.

.. engine:: rdkit

   Body for RDKit.

.. engine:: rdkit
   :unpaired:

   Unpaired note.
```

`page2.rst` is a title and one shared paragraph. Tests:

```python
def test_blocks_carry_engine_classes(html_build):
    index = (html_build / "index.html").read_text()
    assert re.search(r'class="[^"]*\bengine-block\b[^"]*\bengine-openeye\b', index)
    assert re.search(r'class="[^"]*\bengine-block\b[^"]*\bengine-rdkit\b', index)
    assert index.count("engine-rdkit") >= 2  # the paired and the unpaired block

def test_blocks_start_with_their_label(html_build):
    index = (html_build / "index.html").read_text()
    assert '<p class="engine-label">OpenEye Toolkits</p>' in index
    assert '<p class="engine-label">RDKit</p>' in index

def test_bar_is_on_every_page_above_the_breadcrumbs(html_build):
    for name in ("index.html", "page2.html"):
        page = (html_build / name).read_text()
        assert 'class="engine-bar"' in page, name
        assert '<label for="engine-select">Engine:</label>' in page, name
        assert '<option value="openeye">OpenEye Toolkits</option>' in page, name
        assert '<option value="rdkit">RDKit</option>' in page, name
        assert page.index('class="engine-bar"') < page.index('class="wy-breadcrumbs"'), name

def test_script_and_stylesheet_load_in_the_head(html_build):
    page = (html_build / "page2.html").read_text()
    head = page[: page.index("</head>")]
    assert re.search(r'<script src="[^"]*_static/js/engine-switch\.js[^"]*"></script>', head)
    assert "_static/css/engine-switch.css" in head

def test_text_builder_keeps_both_engines_labelled(text_build):
    text = (text_build / "index.txt").read_text()
    for expected in ("OpenEye Toolkits", "Body for OpenEye.", "RDKit", "Body for RDKit.", "Unpaired note."):
        assert expected in text

def test_unknown_engine_fails_the_build(tmp_path):
    # sample project whose index.rst holds ".. engine:: chemaxon" and one body line
    with pytest.raises(Exception, match="chemaxon"):
        build(tmp_path, "html")

def test_css_hides_the_other_engine_only_when_scripted():
    css = (DOCS / "_static/css/engine-switch.css").read_text()
    assert re.search(r'html\.engine-js\[data-engine="openeye"\]\s+\.engine-rdkit\s*\{\s*display:\s*none', css)
    assert re.search(r'html\.engine-js\[data-engine="rdkit"\]\s+\.engine-openeye\s*\{\s*display:\s*none', css)
    assert re.search(r'(^|\})\s*\.engine-bar\s*\{[^}]*display:\s*none', css)
    assert re.search(r'html\.engine-js\s+\.engine-label\s*\{\s*display:\s*none', css)
```

`build(path, buildername)` is the module's helper that writes the sample project and runs Sphinx.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `CNOTEBOOK_REQUIRE_SPHINX=1 venv/bin/python -m pytest tests/test_docs_engine_switch_build.py -q`
Expected: FAIL. The build cannot load the extension `engine_switch`.

- [ ] **Step 4: Implement the directive, template and CSS**

In `docs/_ext/engine_switch.py`, `class EngineDirective(SphinxDirective)` has `required_arguments = 1`, `has_content = True` and `option_spec = {"unpaired": directives.flag}`. `run()` raises `self.error(...)` naming the bad value when the argument is not in `ENGINES = {"openeye": "OpenEye Toolkits", "rdkit": "RDKit"}`. It returns one `nodes.container(classes=["engine-block", f"engine-{name}"])` whose first child is `nodes.paragraph(text=label, classes=["engine-label"])`, followed by the body parsed into the container with `self.state.nested_parse(self.content, self.content_offset, container)`. Do not use `parse_content_to_nodes()`, which needs Sphinx 7.4; `nested_parse` works on every Sphinx the requirements allow (7.0 to 9.x).

`docs/_templates/breadcrumbs.html` is the bar markup from Interfaces followed by `{% include "!breadcrumbs.html" %}`. The stylesheet implements the CSS contract and lays the bar out as one row with a light background, a bottom margin and a readable select.

In `docs/conf.py`, add `sys.path.insert(0, os.path.abspath("_ext"))` and append `"engine_switch"` to `extensions`.

- [ ] **Step 5: Run the tests and the real build**

Run: `CNOTEBOOK_REQUIRE_SPHINX=1 venv/bin/python -m pytest tests/test_docs_engine_switch_build.py -q`
Expected: PASS (7 tests). Then `ruff check docs/_ext/engine_switch.py tests/test_docs_engine_switch_build.py` and `mypy --python-executable venv/bin/python --ignore-missing-imports docs/_ext/engine_switch.py`: both clean.

Run: `venv/bin/python -m sphinx -W -b html docs docs/_build/html`
Expected: exit 0, and the bar appears in `docs/_build/html/quickstart.html` and in a page under `docs/_build/html/api/`. Sphinx does not check that an `add_js_file` target exists, so the missing `js/engine-switch.js` (Task 2) raises no warning.

- [ ] **Step 6: Run the build test from the CI docs job**

Edit `.github/workflows/ci.yml` so the `docs` job runs:

```yaml
      - run: pip install -r docs/requirements.txt pytest
      - run: python -m pytest tests/test_docs_engine_switch_build.py
        env:
          CNOTEBOOK_REQUIRE_SPHINX: "1"
      - run: sphinx-build -W -b html docs docs/_build/html
```

Run: `venv/bin/python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/ci.yml'))"` (or `ruby -ryaml -e 'YAML.load_file(".github/workflows/ci.yml")'` if PyYAML is absent)
Expected: no error.

- [ ] **Step 7: Commit**

```bash
git add docs/_ext/engine_switch.py docs/_templates/breadcrumbs.html docs/_static/css/engine-switch.css docs/conf.py .github/workflows/ci.yml tests/test_docs_engine_switch_build.py
git commit -m "docs: add the engine directive and the engine bar to every page"
```

### Task 2: `engine-switch.js` and its vitest tests

**Risk tier:** standard — new browser script with storage, history and fragment handling

**Depends on:** Task 1

**Files:**
- Create: `docs/_static/js/engine-switch.js` 
- Test: `tests/js/engine-switch.test.js`

**Interfaces:**
- Consumes: Task 1's CSS contract and bar markup (`#engine-select`, `.engine-block`, `.engine-openeye`, `.engine-rdkit`).
- Produces: a classic script (an IIFE, no exports, no dependencies) that sets `document.documentElement.dataset.engine` to `"openeye"` or `"rdkit"`, adds the class `engine-js` to `<html>`, and uses the storage key `cnotebook-docs-engine`.

**Mirror:** `tests/js/molgrid.test.js:1-12` for imports and file paths.

- [ ] **Step 1: Write the failing tests**

The test loads the script text with `readFileSync` and runs it with `new Function(source)()` after setting the URL with `history.replaceState(null, "", url)`, storage, and `document.body.innerHTML`. `beforeEach` clears `localStorage`, removes the `engine-js` class and `data-engine`, resets the URL to `/page.html`, and restores spies. `Element.prototype.scrollIntoView` is stubbed with `vi.fn()`. The fixture DOM:

```html
<select id="engine-select"><option value="openeye"></option><option value="rdkit"></option></select>
<div class="engine-block engine-openeye"><p id="oe-target">oe</p></div>
<div class="engine-block engine-rdkit"><p id="rd-target">rd</p></div>
```

Tests, each asserting on `document.documentElement.dataset.engine`:

```js
it("prefers the query parameter over storage and saves it", ...)  // url "/page.html?engine=rdkit", storage "openeye" -> "rdkit"; localStorage.getItem("cnotebook-docs-engine") === "rdkit"
it("uses storage without a query parameter", ...)                 // storage "rdkit" -> "rdkit"
it("defaults to openeye", ...)                                     // nothing set -> "openeye"
it("ignores invalid values", ...)                                  // url "?engine=chemaxon", storage "bogus" -> "openeye"
it("marks the document as scripted", ...)                          // classList.contains("engine-js")
it("sets the select to the active engine", ...)                    // storage "rdkit" -> select.value === "rdkit"
it("switches, saves and rewrites the URL on change", ...)          // url "/page.html?a=1#sec"; spy history.replaceState; select.value = "rdkit"; dispatch "change" -> engine "rdkit", storage "rdkit", location.search contains "a=1" and "engine=rdkit", location.hash === "#sec", replaceState called
it("switches to the engine of a hidden fragment target", ...)      // storage "openeye", url "/page.html#rd-target" -> "rdkit", storage "rdkit", scrollIntoView called on #rd-target
it("keeps the engine when the fragment target is visible", ...)    // storage "openeye", url "#oe-target" -> "openeye"
it("follows hashchange into a hidden block", ...)                  // run with "openeye", then location.hash = "#rd-target", dispatch HashChangeEvent -> "rdkit"
it("still switches when storage throws", ...)                      // vi.spyOn(Storage.prototype, "getItem"/"setItem").mockImplementation(() => { throw new Error("denied") }); url "?engine=rdkit" -> "rdkit"; then change to "openeye" -> "openeye"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm ci && npx vitest run tests/js/engine-switch.test.js`
Expected: FAIL, because the script file does not exist.

- [ ] **Step 3: Implement `docs/_static/js/engine-switch.js`**

These rules hold:

- **Selection order.** Valid query value, then valid stored value, then `"openeye"`. Valid means `"openeye"` or `"rdkit"`. A valid query value is saved.
- **Storage.** Every `localStorage` access sits in `try`/`catch`.
- **Before the body exists.** The script sets the class and `data-engine` immediately, while it runs in the head.
- **DOM-dependent setup.** Setting the select's value, attaching the `change` listener and checking the fragment run on `DOMContentLoaded`, or immediately when `document.readyState !== "loading"`.
- **Change.** Saves the choice and calls `history.replaceState` with `engine` set in a `URLSearchParams` copy of `location.search`. Other parameters and the hash are kept, and the page never reloads.
- **Fragment.** On load and on `hashchange`, the script looks up `decodeURIComponent(location.hash.slice(1))` with `getElementById`. If `target.closest(".engine-block")` has the class of the inactive engine, it switches to that engine (saving it and syncing the select), then calls `target.scrollIntoView()`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `npx vitest run tests/js/engine-switch.test.js`
Expected: PASS (11 tests). Then `npm test`: the other suites behave as before, except `tests/js/gui_entry_names.test.js`, which needs the submodule.

- [ ] **Step 5: Commit**

```bash
git add docs/_static/js/engine-switch.js tests/js/engine-switch.test.js
git commit -m "docs: switch engine blocks in the browser and remember the choice"
```

### Task 3: Source checks and the output manifest

**Risk tier:** standard — new test machinery and data file that every conversion task is checked against

**Depends on:** Task 1

**Files:**
- Create: `docs/engine_outputs.toml` (initially only the `parity-gallery` entry)
- Test: `tests/test_docs_engine_switch.py`

**Interfaces:**
- Consumes: the directive syntax from Task 1.
- Produces, in `tests/test_docs_engine_switch.py`:
  - `CONVERTED_PAGES: tuple[str, ...] = ()`, repo-relative paths, appended by Tasks 6 to 17;
  - `@dataclass(frozen=True) class EngineBlock: engine: str; unpaired: bool; start: int; end: int; indent: int` (0-based line indexes; `end` is exclusive, after the last body line);
  - `parse_engine_blocks(text: str) -> list[EngineBlock]`;
  - `section_title(lines: list[str], index: int) -> str | None`, the nearest heading above `index` (a text line followed by an underline of one repeated character from `=-~^"`, at least as long as the text; overlined titles count too);
  - `pairing_errors(path: str, text: str) -> list[str]`;
  - `leakage_errors(path: str, text: str) -> list[str]`;
  - `load_manifest() -> list[dict]`.
- Produces: the manifest schema in `docs/engine_outputs.toml`. Each `[[output]]` table has these keys:
  - `id`: unique.
  - `kind`: one of `depiction`, `table`, `c3d-page`, `screenshot`, `unavailable`, `shared`.
  - `used_by`: a list of repo-relative paths.
  - `openeye`: required except for `table`.
  - `rdkit`: required for `depiction`, `table`, `c3d-page` and `screenshot`, and absent otherwise. It always starts `_static/rdkit/`.
  - `source`: required where `rdkit` is.
  - `viewport` (`[w, h]`), `scale` (number), `capture` (CSS selector or absent), `actions` (array of string arrays such as `["click", ".sel"]` and `["type", "input", "text"]`) and `wait_for` (CSS selector or absent): screenshot only. `viewport` and `scale` are required.

**Mirror:** `tests/test_docs.py:65-86` for the indentation-aware block scan.

- [ ] **Step 1: Write the failing unit tests of the helpers**

The tests use inline strings:

```python
def test_parser_finds_flagged_and_nested_blocks():
    text = "Intro\n\n.. engine:: openeye\n\n    a\n\n.. engine:: rdkit\n   :unpaired:\n\n    b\n\n- item\n\n  .. engine:: openeye\n\n      c\n"
    blocks = parse_engine_blocks(text)
    assert [(b.engine, b.unpaired, b.indent) for b in blocks] == [("openeye", False, 0), ("rdkit", True, 0), ("openeye", False, 2)]

def test_pairing_accepts_an_adjacent_pair():
    assert pairing_errors("docs/quickstart.rst", PAIR) == []

def test_pairing_rejects_a_lone_openeye_block():
    assert pairing_errors("docs/quickstart.rst", ".. engine:: openeye\n\n    a\n\nshared\n")

def test_pairing_rejects_rdkit_first():
    assert pairing_errors("docs/quickstart.rst", ".. engine:: rdkit\n\n    b\n\n.. engine:: openeye\n\n    a\n")

def test_unpaired_is_allowed_only_in_the_named_places():
    lone = ".. engine:: rdkit\n   :unpaired:\n\n    note\n"
    assert pairing_errors("docs/migration-4.rst", "Title\n=====\n\n" + lone) == []
    assert pairing_errors("docs/dataframes.rst", "RDKit columns (rdpandas and rdpolars)\n-------------------------------------\n\n" + lone) == []
    assert pairing_errors("docs/dataframes.rst", "Polars Integration\n------------------\n\n" + lone)
    assert pairing_errors("docs/quickstart.rst", lone)

def test_leakage_flags_toolkit_identifiers_in_shared_text():
    assert leakage_errors("docs/quickstart.rst", "Use ``oechem.OEGraphMol`` here.\n")
    assert leakage_errors("docs/quickstart.rst", "Call ``Chem.MolFromSmiles``.\n")
    assert leakage_errors("docs/quickstart.rst", "    import rdpandas\n")

def test_leakage_allows_engine_names_urls_and_quoted_engine_values():
    text = 'OpenEye and RDKit both work.\n\n    cnotebook.configure(engine="rdkit")\n\nSee https://www.rdkit.org/docs.\n'
    assert leakage_errors("docs/quickstart.rst", text) == []

def test_leakage_ignores_engine_blocks_and_the_exempt_section():
    assert leakage_errors("docs/quickstart.rst", PAIR_WITH_IDENTIFIERS) == []
    exempt = "RDKit columns (rdpandas and rdpolars)\n-------------------------------------\n\nCatch it from oepandas or rdpandas.\n"
    assert leakage_errors("docs/dataframes.rst", exempt) == []
```

`PAIR` and `PAIR_WITH_IDENTIFIERS` are module constants: a well-formed openeye/rdkit pair, the second holding `oechem` and `Chem.` inside the blocks. The leakage patterns are `\b(oechem|oedepict|oegraphsim|oepandas|oepolars)\b`, `\bOE[A-Z]\w*` and `(?<!["'])\brdkit\b(?!["'])`, plus `\bChem\.`, `\brdMolDraw2D\b`, `\brdpandas\b`, `\brdpolars\b` and `\bRDKitDisplay\b`, all applied after removing `https?://\S+`.

- [ ] **Step 2: Write the failing page and manifest tests**

```python
NEUTRAL_PAGES = {"docs/parity_gallery.rst", "docs/capabilities.rst", "docs/engines.rst", "docs/styles.rst", "docs/migration-4.rst"}

def test_engine_arguments_are_valid():           # every docs/**/*.rst: each ".. engine::" argument in {"openeye", "rdkit"}
def test_blocks_pair_on_every_page():             # every docs/**/*.rst: pairing_errors == []
def test_converted_pages_have_no_leakage():       # each .rst in CONVERTED_PAGES (none in NEUTRAL_PAGES): leakage_errors == []
def test_converted_pages_have_a_pair_per_output():# per CONVERTED_PAGES .rst: count of openeye blocks directly followed by rdkit >= count of manifest entries with that page in used_by and kind != "shared"
def test_manifest_entries_are_well_formed():      # schema above; ids unique; table rdkit == f"_static/rdkit/tables/{id}.html"; screenshot has viewport [int, int] and scale > 0
def test_manifest_paths_exist():                  # docs/<openeye> exists (shared: glob matches >= 1 file); docs/<rdkit> exists
def test_rdkit_block_outputs_are_manifest_paths():# every docs/**/*.rst and README.md: each image/figure/iframe target and raw ":file:" inside an rdkit block (README: <img src> inside an RDKit <details>) is a manifest rdkit path
def test_manifest_outputs_appear_on_their_pages():# per entry, per used_by path in CONVERTED_PAGES: openeye path (non-table) appears outside rdkit blocks; rdkit path appears inside an rdkit block (README: inside an RDKit <details>)
def test_converted_page_outputs_have_entries():   # per CONVERTED_PAGES path: every "_static/..." image/figure/iframe target outside rdkit blocks (README: every <img src="docs/_static/..."> outside RDKit <details>) is a manifest openeye path, or matches the shared glob
def test_unavailable_outputs_carry_the_note():    # per unavailable entry, per converted used_by page: the openeye block referencing it is followed by an rdkit block containing "Not available with RDKit"
def test_readme_details_come_in_pairs():          # README.md: every <details> without " open"; <summary><b>OpenEye Toolkits</b></summary> blocks each followed directly by a <summary><b>RDKit</b></summary> block; no RDKit block without an OpenEye one before it
```

In README.md, image paths carry a leading `docs/`, which is stripped before comparing with the manifest. Write the manifest with the single `parity-gallery` entry: `kind = "shared"`, `openeye = "_static/parity/*.png"`, `used_by = ["docs/parity_gallery.rst"]`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest tests/test_docs_engine_switch.py -q`
Expected: FAIL, with the helpers undefined.

- [ ] **Step 4: Implement the helpers**

Implement `parse_engine_blocks`, `section_title`, `pairing_errors`, `leakage_errors` and `load_manifest` (`tomllib`) in the test module. A block's body is every following line that is blank or indented more than the directive line, with trailing blank lines excluded from `end`. Pairing compares the next non-blank line after an `openeye` block's `end`, which must be `.. engine:: rdkit` at the same indent. An `:unpaired:` block is accepted when the path is `docs/migration-4.rst`, or the path is `docs/dataframes.rst` and `section_title` is `RDKit columns (rdpandas and rdpolars)`. The leakage check skips every line whose `section_title` is that title on `docs/dataframes.rst`; a heading's own text and underline lines belong to the section they open.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `venv/bin/python -m pytest tests/test_docs_engine_switch.py tests/test_docs.py -q`
Expected: PASS. With `CONVERTED_PAGES` empty, the page tests pass on the current tree because no page has blocks yet. The README pairs test passes because the README has no `<details>`. `ruff check tests/test_docs_engine_switch.py` is clean.

- [ ] **Step 6: Commit**

```bash
git add docs/engine_outputs.toml tests/test_docs_engine_switch.py
git commit -m "test: check engine block pairing, shared-text leakage and the output manifest"
```

## Stage 2: RDKit output generation

### Task 4: Playwright capture script and the screenshot probe

**Risk tier:** standard — new Node script, new pinned devDependency, and the probe the spec requires before any screenshot output

**Depends on:** Task 1

**Files:**
- Create: `scripts/capture_doc_screens.mjs`
- Modify: `package.json`, `package-lock.json`
- Test: `tests/js/capture_doc_screens.test.js`

**Interfaces:**
- Produces: the job file contract `{"jobs": [job, ...]}`. Each `job` is `{"id": str, "page": str, "viewport": [int, int], "scale": number, "actions": [[verb, ...args]], "wait_for": str | null, "capture": str | null, "output": str}`:
  - `page`: an absolute file path or an `http(s)`/`file` URL.
  - Verbs: `["click", selector]`, `["type", selector, text]`, `["select", selector, value]`, `["press", key]` and `["wait", milliseconds]`.
  - `capture`: the element screenshot selector, or `null` for the viewport.
  - `output`: an absolute PNG path.
- Produces: `node scripts/capture_doc_screens.mjs <job.json>` exits 0 when every job wrote its PNG. On the first failure it prints `capture failed: <id>: <reason>` and exits 1.
- Produces: `export function validateJobs(data: unknown): Job[]`, which throws `Error` naming the job id and the bad field. `main` runs only when `import.meta.url === pathToFileURL(process.argv[1]).href`. `playwright` is imported dynamically inside `main`, so importing the module for tests does not load it.
- Produces: the browser launch: `chromium.launch({ headless: true, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] })`, which gives WebGL for C3D. Each job gets a new context with `viewport` and `deviceScaleFactor: scale`. The script waits for `load`, then for `wait_for` when it is given, then runs the actions, then takes the screenshot.

- [ ] **Step 1: Pin Playwright**

Run: `npm install --save-dev --save-exact playwright@latest`, then `npx playwright install chromium-headless-shell`
Expected: `package.json` devDependencies gain `"playwright": "<exact version>"`, and `package-lock.json` is updated.

- [ ] **Step 2: Write the failing validation tests**

```js
import { validateJobs } from "../../scripts/capture_doc_screens.mjs";
const job = { id: "j", page: "/tmp/p.html", viewport: [800, 600], scale: 2, actions: [["click", ".a"]], wait_for: null, capture: null, output: "/tmp/o.png" };
it("accepts a valid job file", () => expect(validateJobs({ jobs: [job] })).toHaveLength(1));
it("rejects a missing id", () => expect(() => validateJobs({ jobs: [{ ...job, id: undefined }] })).toThrow(/id/));
it("rejects a bad viewport", () => expect(() => validateJobs({ jobs: [{ ...job, viewport: [800] }] })).toThrow(/j.*viewport/));
it("rejects an unknown verb", () => expect(() => validateJobs({ jobs: [{ ...job, actions: [["hover", ".a"]] }] })).toThrow(/j.*hover/));
it("rejects a relative output path", () => expect(() => validateJobs({ jobs: [{ ...job, output: "o.png" }] })).toThrow(/j.*output/));
```

Run: `npx vitest run tests/js/capture_doc_screens.test.js`
Expected: FAIL, because the module does not exist.

- [ ] **Step 3: Implement `scripts/capture_doc_screens.mjs`**

Follow the Interfaces contract. The file opens with a header comment giving usage and the job contract.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `npx vitest run tests/js/capture_doc_screens.test.js`
Expected: PASS (5 tests).

- [ ] **Step 5: Run the probe (validates the spec's assumption, before Task 6)**

Assumption: Playwright's Node API can drive the MolGrid widget and a `marimo export html` page in the chromium headless shell on this machine, and C3D with RDKit can load 1JFF from a PDB file. Validate it via this probe before Task 6.

Write a throwaway probe under `$TMPDIR/docs-probe/` (not committed). It covers three cases:

1. **MolGrid selection.** An RDKit `MolGrid` of 6 molecules from `Chem.MolFromSmiles`, saved with `MolGrid.save()`. One job clicks the first card's selection control and captures the grid.
2. **marimo export.** A marimo app holding an rdpandas frame of 3 molecules shown as the cell's last expression (as the docs show frames), exported with `venv/bin/python -m marimo export html app.py -o app.html`, captured after the table renders.
3. **1JFF in C3D.** Download `https://files.rcsb.org/download/1JFF.pdb` to `~/.cache/cnotebook-docs/1JFF.pdb`. Load the protein with `Chem.MolFromPDBFile(path, removeHs=False)`, and the TA1 ligand split from it by residue name (`Chem.SplitMolByPDBResidues`, or the residue-selection helper RDKit offers). Build `C3D().add_molecule(protein, name="1JFF").add_molecule(ligand, name="TA1").set_preset("sites")` (the preset every C3D example in the docs uses), save it with `C3D.save()`, and capture it after a 3000 ms wait.

Run `node scripts/capture_doc_screens.mjs $TMPDIR/docs-probe/jobs.json`. Read the three PNGs.

Pass means all three exist and show, respectively: a grid with one visibly selected card; a rendered marimo table with molecule images; and the tubulin cartoon with the ligand.

Correction (2026-12-14): the first probe run wrapped the frame in `mo.ui.table(df)`, which bypasses cnotebook's marimo formatter for both engines and showed Mol repr text, and drew C3D with no preset, which gives all-atom lines. The user approved changing cases 2 and 3 to the forms the docs use, shown above.

If any probe fails (an error, a blank canvas, an unselectable card or an empty export), stop and report BLOCKED with the failing case and its output. This is a plan conflict for the user, per the spec.

Record in the task report the selectors that worked (MolGrid card selection, search box, info toggle, cluster control) and the C3D wait that sufficed. Later screenshot tasks reuse them.

- [ ] **Step 6: Commit**

```bash
git add scripts/capture_doc_screens.mjs package.json package-lock.json tests/js/capture_doc_screens.test.js
git commit -m "docs: add the Playwright screenshot script for the RDKit doc outputs"
```

### Task 5: `scripts/render_doc_examples.py`

**Risk tier:** standard — new generator script driving rendering, export and capture

**Depends on:** Task 3, Task 4

**Files:**
- Create: `scripts/render_doc_examples.py`
- Create: `scripts/doc_examples/__init__.py` (empty, with a module docstring)
- Test: `tests/test_render_doc_examples.py`

**Interfaces:**
- Consumes: the manifest schema (Task 3) and the job contract plus `node scripts/capture_doc_screens.mjs <job.json>` (Task 4).
- Produces, in `scripts/render_doc_examples.py`:
  - `ROOT: Path`, `DOCS: Path`, `MANIFEST: Path = DOCS / "engine_outputs.toml"`;
  - `GENERATED_KINDS = ("depiction", "table", "c3d-page", "screenshot")`, `TEXT_KINDS = ("table", "c3d-page")`;
  - `class ManifestError(Exception)`;
  - `@dataclass(frozen=True) class OutputEntry` with fields `id: str`, `kind: str`, `used_by: tuple[str, ...]`, `openeye: str | None = None`, `rdkit: str | None = None`, `source: str | None = None`, `viewport: tuple[int, int] | None = None`, `scale: float | None = None`, `capture: str | None = None`, `actions: tuple[tuple[str, ...], ...] = ()`, `wait_for: str | None = None`;
  - `load_manifest(path: Path = MANIFEST) -> list[OutputEntry]`, which raises `ManifestError` on the rules of Task 3's schema test, naming the id;
  - `select_entries(entries: Sequence[OutputEntry], only: Sequence[str] | None) -> list[OutputEntry]`, which keeps `GENERATED_KINDS` only and raises `ManifestError` for an `only` id that is unknown or not generated;
  - `load_source(source: str) -> Callable[[], Any] | Path`. For `"scripts/doc_examples/<m>.py:<func>"` it loads the module by path and returns the function. For `"scripts/doc_examples/marimo/<app>.py"` it returns the app path;
  - `build_screenshot_job(entry: OutputEntry, page: str, output: Path) -> dict`, which returns exactly the Task 4 job keys, with `actions` as lists;
  - `render_entry(entry: OutputEntry, docs_root: Path = DOCS) -> Path`, which writes `docs_root / entry.rdkit` and returns it;
  - `check_text_outputs(entries: Sequence[OutputEntry]) -> list[str]`, which renders the `TEXT_KINDS` entries under a temporary `docs_root` and returns the ids whose text differs from the committed file under `DOCS`;
  - `main(argv: Sequence[str] | None = None) -> int`, with `--only ID [ID ...]` and `--check`. It exits 1 and lists the ids on a `--check` difference, and exits 1 naming the id on a render or capture failure.
- Produces: what a source function may return, by kind.
  - `depiction`: a molecule or a display, written with `cnotebook.save_image(obj, path)` under the global context.
  - `table`: a pandas frame (`cnotebook.render_dataframe`) or a polars frame (`cnotebook.render_polars_dataframe`). The HTML is wrapped in `<div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html">` and `</div>`, with a trailing newline.
  - `c3d-page`: a `C3D`, written with `.save(path)`.
  - `screenshot`: a `MolGrid` or `C3D`, saved to a temporary page; a pandas or polars frame, written into a minimal HTML page that links `docs/_static/css/custom.css` around the same wrapper div; or a marimo app path, exported with `sys.executable -m marimo export html <app> -o <tmp>.html`.
  - Correction (2026-12-14), spec Decision 12: a marimo app is served with `sys.executable -m marimo run <app> --headless --port <free port>` and captured from `http://localhost:<port>` once the page answers; the server is stopped after the capture, on success or failure. The static export dropped the live table controls.
- Invariant: before calling each source function, `render_entry` calls `cnotebook.cnotebook_context.get().reset()`, and it resets again afterwards, so an example that changes the global context cannot leak into the next.

**Mirror:** `scripts/parity_gallery.py:1-31` and `:185-246` for the layout and argv; `tests/test_headless_check.py:22-40` for loading the script in tests.

- [ ] **Step 1: Write the failing tests**

All but the last test run without toolkits:

```python
def test_committed_manifest_loads():
    entries = gen.load_manifest()
    assert len({e.id for e in entries}) == len(entries) >= 1

def test_unknown_kind_is_rejected(tmp_path):                 # kind = "picture" -> ManifestError matching "picture"
def test_generated_kind_needs_an_rdkit_path(tmp_path):       # depiction without rdkit -> ManifestError matching the id
def test_table_path_follows_the_id(tmp_path):                # id "t", rdkit "_static/rdkit/tables/other.html" -> ManifestError matching "t"
def test_screenshot_needs_viewport_and_scale(tmp_path):      # screenshot without scale -> ManifestError
def test_duplicate_ids_are_rejected(tmp_path):
def test_select_skips_unavailable_and_shared():              # entries of all six kinds -> only the four generated kinds kept
def test_only_with_an_unknown_id_fails():                    # only=["nope"] -> ManifestError matching "nope"

def test_screenshot_job_matches_the_capture_contract(tmp_path):
    entry = gen.OutputEntry(id="s", kind="screenshot", used_by=("docs/molgrid.rst",), rdkit="_static/rdkit/s.png",
                            source="scripts/doc_examples/molgrid.py:f", viewport=(900, 400), scale=1.0,
                            capture=".molgrid", actions=(("click", ".card"),), wait_for=".card")
    job = gen.build_screenshot_job(entry, "/tmp/page.html", tmp_path / "s.png")
    assert set(job) == {"id", "page", "viewport", "scale", "actions", "wait_for", "capture", "output"}
    assert job["actions"] == [["click", ".card"]] and job["viewport"] == [900, 400]
    assert job["output"] == str(tmp_path / "s.png")

def test_check_lists_changed_text_outputs(monkeypatch, tmp_path):
    # point gen.DOCS at tmp_path holding a committed table "old"; monkeypatch render_entry to write "new" for id "a" and "old" for id "b"
    assert gen.check_text_outputs([table_a, table_b]) == ["a"]

def test_table_render_is_repeatable(tmp_path):
    pytest.importorskip("rdkit"); pytest.importorskip("rdpandas")
    # source module in tmp_path returning an rdpandas frame of benzene and pyridine; render twice into two docs roots
    assert first.read_text() == second.read_text()
    assert first.read_text().startswith('<div class="lm-Widget jp-RenderedHTMLCommon')
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest tests/test_render_doc_examples.py -q`
Expected: FAIL, because the module file does not exist.

- [ ] **Step 3: Implement the script**

Follow the Interfaces. If `test_table_render_is_repeatable` fails because the rendered HTML carries a per-render token, fix it by stripping the token in the generator only when the token is not part of the visible output. Otherwise report the finding: a non-repeatable table makes `--check` useless.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `venv/bin/python -m pytest tests/test_render_doc_examples.py -q`
Expected: PASS (11 tests). Also run `ruff check scripts/render_doc_examples.py tests/test_render_doc_examples.py` and `mypy --python-executable venv/bin/python --ignore-missing-imports scripts/render_doc_examples.py`: both clean.

- [ ] **Step 5: Commit**

```bash
git add scripts/render_doc_examples.py scripts/doc_examples/__init__.py tests/test_render_doc_examples.py
git commit -m "docs: add the generator for the RDKit doc outputs"
```

## Stage 3: Page conversions

Each task in this stage follows the Conversion procedure in Global Constraints.

### Task 6: Convert `quickstart.rst`

**Risk tier:** standard — new example module, generated outputs and a full page conversion

**Depends on:** Task 1, Task 3, Task 5

**Files:**
- Modify: `docs/quickstart.rst`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`
- Create: `scripts/doc_examples/quickstart.py`, `scripts/doc_examples/marimo/quickstart_ui.py`
- Create (generated): `docs/_static/rdkit/benzene.png`, `docs/_static/rdkit/benzene_scaled.png`, `docs/_static/rdkit/tables/quickstart-table.html`, `docs/_static/rdkit/marimo_ui_dataframe.png`, `docs/_static/rdkit/small_molgrid.png`

**Interfaces:**
- Consumes: the generator CLI (Task 5); `CONVERTED_PAGES` and the manifest schema (Task 3); the selectors recorded in Task 4's report.
- Produces: the manifest entries `quickstart-benzene`, `quickstart-benzene-scaled`, `quickstart-table`, `quickstart-marimo-ui` and `quickstart-small-molgrid`, with `used_by` as in the manifest table.

- [ ] **Step 1: Write the example functions and the marimo app.** `scripts/doc_examples/quickstart.py` gets one function per output. `scripts/doc_examples/marimo/quickstart_ui.py` is the RDKit counterpart of the marimo UI the OpenEye screenshot shows; compare `examples/01-demo/pandas_marimo_demo.py` with `docs/_static/marimo_ui_dataframe.png` to find it. The `benzene-scaled` page code is shared context code (`ctx.width = 300` and so on), so that output's pair holds only the two images.
- [ ] **Step 2: Add the manifest entries and render** with `--only quickstart-benzene quickstart-benzene-scaled quickstart-table quickstart-marimo-ui quickstart-small-molgrid`. Read every PNG beside its OpenEye counterpart.
- [ ] **Step 3: Convert the page** (procedure steps 4-5). This covers the import lines, the DataFrame example, the marimo section and the MolGrid example. The prose naming `oepandas`/`oepolars` goes into blocks.
- [ ] **Step 4: Add `"docs/quickstart.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify** (procedure step 7). Expected: pytest PASS, sphinx exit 0, `git diff -w` prints no removed lines, ruff clean.
- [ ] **Step 6: Commit**

```bash
git add docs/quickstart.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/quickstart.py scripts/doc_examples/marimo/quickstart_ui.py docs/_static/rdkit
git commit -m "docs: give the quick start an RDKit version"
```

### Task 7: Convert `rendering.rst`

**Risk tier:** standard — new example module, generated outputs and a full page conversion

**Depends on:** Task 1, Task 3, Task 5

**Files:**
- Modify: `docs/rendering.rst`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`
- Create: `scripts/doc_examples/rendering.py`
- Create (generated): `docs/_static/rdkit/caffeine.png`, `qmol.png`, `caffeine_disp.png`, `highlight_OCF3.png`, `global_context_example.png`, `local_context_example.png`

**Interfaces:**
- Consumes: as Task 6.
- Produces: the manifest entries `rendering-caffeine`, `rendering-qmol`, `rendering-caffeine-disp`, `rendering-highlight-ocf3`, `rendering-global-context` and `rendering-local-context`, plus the `unavailable` entries `rendering-design-unit` and `rendering-c3d-design-unit`. The latter's `used_by` includes `docs/c3d.rst`, which Task 16 relies on.

- [ ] **Step 1: Write the example functions.**
  - `caffeine-disp`: returns an `RDKitDisplay` built the way the OpenEye text builds its `OE2DMolDisplay`.
  - `qmol`: a query molecule from SMARTS (`Chem.MolFromSmarts`).
  - `highlight-ocf3`: the same SMARTS and colours the OpenEye example uses, with RDKit colour values.
  - `local-context`: a local context, as the OpenEye example does.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the six generated ids. Read every PNG beside its OpenEye counterpart.
- [ ] **Step 3: Convert the page.**
  - The design-unit image section and the `c3d-design-unit.html` iframe keep their OpenEye text in an `openeye` block. Each is paired with an `rdkit` "Not available with RDKit" note naming the alternative from `capabilities.rst` (loading the protein and ligand as separate molecules).
  - The rendering options table stays shared if it names no toolkit API. Otherwise its OpenEye-specific rows move into a block pair.
  - `test_rendering_docs_defaults_match_code` in `tests/test_docs.py` must still pass.
- [ ] **Step 4: Add `"docs/rendering.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify** (procedure step 7). Expected: as Task 6.
- [ ] **Step 6: Commit**

```bash
git add docs/rendering.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/rendering.py docs/_static/rdkit
git commit -m "docs: give the rendering guide an RDKit version"
```

### Task 8: Convert `index.rst`

**Risk tier:** standard — new example module, a marimo app, generated outputs and a page conversion

**Depends on:** Task 1, Task 3, Task 5

**Files:**
- Modify: `docs/index.rst`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`
- Create: `scripts/doc_examples/index.py`, `scripts/doc_examples/marimo/index_pandas_polars.py`
- Create (generated): `docs/_static/rdkit/molecule_with_style.png`, `marimo_pandas_polars.png`, `molgrid_example.png`, `tables/index-table.html`

**Interfaces:**
- Consumes: as Task 6.
- Produces: the manifest entries `index-molecule-with-style`, `index-marimo-pandas-polars`, `index-table` and `index-molgrid-example`. Task 17 reuses the first two in the README.

- [ ] **Step 1: Write the example functions and the marimo app.** The marimo app is the RDKit counterpart of the pandas-and-polars app that `marimo_pandas_polars.png` shows; compare it with `examples/01-demo/*_marimo_demo.py`. The `index-table` frame has the OpenEye table's columns (`Molecule`, `Name`, `MolWt`), with `MolWt` from `rdkit.Chem.Descriptors.MolWt`.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the four ids. Read every PNG beside its OpenEye counterpart.
- [ ] **Step 3: Convert the page.**
  - The "Native Object Support" sentence naming `OEMol`, `OEGraphMol`, `OE2DMolDisplay`, `OEDesignUnit` and `Chem.Mol` becomes a block pair. The OpenEye text stays verbatim, and the RDKit text names `Chem.Mol`, query molecules and `RDKitDisplay`.
  - The "Design Unit Support" bullet naming `OEDesignUnit` goes into an `openeye` block. Its `rdkit` counterpart is a bullet-sized "Not available with RDKit" note linking `capabilities`. If a block in a bullet list breaks the list, move the bullet to the end of the list first; that moves a line without rewording it.
- [ ] **Step 4: Add `"docs/index.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify** (procedure step 7). Expected: as Task 6. If a bullet moved, the `git diff -w` check shows that one line as removed and re-added verbatim; that is allowed. Say so in the report.
- [ ] **Step 6: Commit**

```bash
git add docs/index.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/index.py scripts/doc_examples/marimo/index_pandas_polars.py docs/_static/rdkit
git commit -m "docs: give the docs home page an RDKit version"
```

### Task 9: Convert the text-only pages and add the migration-4 note

**Risk tier:** low — documentation-only edits to pages with no example outputs, plus appending to the converted-pages list

**Depends on:** Task 1, Task 3

**Files:**
- Modify: `docs/installation.rst`, `docs/configuration.rst`, `docs/advanced_rendering.rst`, `docs/migration-5.rst`, `docs/migration-4.rst`, `tests/test_docs_engine_switch.py`

**Interfaces:**
- Consumes: `CONVERTED_PAGES` (Task 3).

- [ ] **Step 1: `installation.rst`.** The shared requirements stay shared. Each engine's install commands (`cnotebook[openeye]` with oepandas/oepolars, `cnotebook[rdkit]` with rdpandas/rdpolars, and the source-install line) go into a block pair. `cnotebook[all]` and `cnotebook[notebook]` stay shared if no toolkit API is named beside them. `test_installation_names_every_extra` must still pass.
- [ ] **Step 2: `configuration.rst`.** The engine and style settings stay shared. Every OpenEye-specific setting or example (for example colour values given as `OEColor`, or flavour options) goes into a block pair with its RDKit equivalent, or with a "Not available with RDKit" note where `capabilities.rst` lists none.
- [ ] **Step 3: `advanced_rendering.rst`.** The import-hook text naming `oepandas`/`oepolars` becomes a block pair; the RDKit text names `rdpandas`/`rdpolars`. Callback examples receiving `OE2DMolDisplay` get counterparts receiving `RDKitDisplay`.
- [ ] **Step 4: `migration-5.rst`.** Engine-specific examples become block pairs. `test_migration_5_guide_covers_every_breaking_change` must still pass.
- [ ] **Step 5: `migration-4.rst`.** Directly under the title, add one `.. engine:: rdkit` block with `:unpaired:`. It says the guide covers upgrading OpenEye code from 4.x, and points to `:doc:`migration-5`` and `:doc:`engines``. Nothing else on the page changes.
- [ ] **Step 6: Add** `"docs/installation.rst"`, `"docs/configuration.rst"`, `"docs/advanced_rendering.rst"` and `"docs/migration-5.rst"` to `CONVERTED_PAGES` (not `migration-4`).
- [ ] **Step 7: Verify** (procedure step 7, for each of the five pages). Expected: pytest PASS, sphinx exit 0, no removed lines in `git diff -w`.
- [ ] **Step 8: Commit**

```bash
git add docs/installation.rst docs/configuration.rst docs/advanced_rendering.rst docs/migration-5.rst docs/migration-4.rst tests/test_docs_engine_switch.py
git commit -m "docs: give the installation, configuration and migration pages RDKit versions"
```

### Task 10: Convert `dataframes.rst`, pandas part 1 (molecule columns to highlighting)

**Risk tier:** standard — new example module, four generated tables and the conversion of about 650 lines

**Depends on:** Task 1, Task 3, Task 5

**Files:**
- Modify: `docs/dataframes.rst`, from the "Pandas Integration" heading up to the first "Molecular Alignment" heading (lines 10-658 as of 01d0bca): "Prerequisites", "Creating Molecule Columns", "Creating Query Columns", "Substructure Highlighting"
- Modify: `docs/engine_outputs.toml`
- Create: `scripts/doc_examples/dataframes.py`
- Create (generated): `docs/_static/rdkit/tables/dataframes-pandas-{molecules,highlight-a,highlight-b,highlight-c}.html`

**Interfaces:**
- Consumes: as Task 6.
- Produces: the entries `dataframes-pandas-molecules`, `dataframes-pandas-highlight-a`, `dataframes-pandas-highlight-b` and `dataframes-pandas-highlight-c`, and `scripts/doc_examples/dataframes.py`, which Tasks 11 to 14 extend.

- [ ] **Step 1: Write one function per table.** Each mirrors the OpenEye example's data and operations on rdpandas columns: the same molecules, and the same SMARTS and colour choices with RDKit colour values.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the four ids. View each table by wrapping it in a page that links `docs/_static/css/custom.css` and capturing that page with `scripts/capture_doc_screens.mjs`. Read the PNG beside the OpenEye table as rendered in `docs/_build/html/dataframes.html`.
- [ ] **Step 3: Convert the four subsections** (procedure steps 4-5).
  - Every OpenEye inline table (`.. raw:: html` and its body) goes into its `openeye` block, re-indented by 4 spaces and otherwise unchanged. Its `rdkit` block uses `.. raw:: html` with `:file: _static/rdkit/tables/<id>.html`.
  - The "Prerequisites" sentence "The examples in this section use OpenEye molecules; see `RDKit columns (rdpandas and rdpolars)`_ for RDKit." goes into an `openeye` block unchanged. Its `rdkit` counterpart says the examples use RDKit molecules held in rdpandas columns.
  - The install lines naming `cnotebook[oepandas]` and `cnotebook[rdpandas]` become one line per engine block.
- [ ] **Step 4: Verify.** The page is not added to `CONVERTED_PAGES` until Task 14.
  - `venv/bin/python -m pytest tests/test_docs_engine_switch.py tests/test_docs.py -q` passes. Pairing runs on every page.
  - The sphinx build exits 0.
  - `git diff -w master -- docs/dataframes.rst | grep -E '^-[^-]'` prints nothing.
  - `ruff check scripts/doc_examples/dataframes.py` is clean.
  - Run the section leakage check:

    `venv/bin/python -c "import sys; from pathlib import Path; from tests.test_docs_engine_switch import leakage_errors; t = Path('docs/dataframes.rst').read_text(); a = t.index(sys.argv[1]); s = t.index(sys.argv[2], a); e = t.index(sys.argv[3], s + 1); print(leakage_errors('docs/dataframes.rst', t[s:e]))" "Pandas Integration" "Pandas Integration" "Molecular Alignment"`

    Expected: `[]`.
- [ ] **Step 5: Commit**

```bash
git add docs/dataframes.rst docs/engine_outputs.toml scripts/doc_examples/dataframes.py docs/_static/rdkit/tables
git commit -m "docs: give the pandas molecule-column and highlighting guide an RDKit version"
```

### Task 11: Convert `dataframes.rst`, pandas part 2 (alignment, fingerprints, styling)

**Risk tier:** standard — two generated tables and the conversion of about 1,350 lines, most of it one fingerprint table

**Depends on:** Task 10

**Files:**
- Modify: `docs/dataframes.rst`, from the first "Molecular Alignment" heading up to "Polars Integration" (lines 659-2016 as of 01d0bca): "Molecular Alignment", "Fingerprint Similarity", "Styling a Frame"
- Modify: `docs/engine_outputs.toml`, `scripts/doc_examples/dataframes.py`
- Create (generated): `docs/_static/rdkit/tables/dataframes-pandas-align.html`, `docs/_static/rdkit/tables/dataframes-pandas-fingerprint.html`

**Interfaces:**
- Consumes: `scripts/doc_examples/dataframes.py` (Task 10); as Task 6.
- Produces: the entries `dataframes-pandas-align` and `dataframes-pandas-fingerprint`.

- [ ] **Step 1: Write the two functions.** One aligns to the same reference as the OpenEye example. The other computes fingerprints with the RDKit fingerprint types that `capabilities.rst` lists as the nearest equivalents. Fingerprint values and alignments are expected to differ; the RDKit text says so and links `capabilities`.
- [ ] **Step 2: Add the manifest entries and render** with `--only dataframes-pandas-align dataframes-pandas-fingerprint`. View each table as in Task 10, Step 2.
- [ ] **Step 3: Convert the three subsections** (procedure steps 4-5). Wrap the tables as in Task 10, Step 3. "Styling a Frame" stays shared if it names no toolkit API.
- [ ] **Step 4: Verify** as in Task 10, Step 4, with the leakage check arguments `"Pandas Integration" "Molecular Alignment" "Polars Integration"`. Expected: as Task 10.
- [ ] **Step 5: Commit**

```bash
git add docs/dataframes.rst docs/engine_outputs.toml scripts/doc_examples/dataframes.py docs/_static/rdkit/tables
git commit -m "docs: give the pandas alignment and fingerprint guide an RDKit version"
```

### Task 12: Convert `dataframes.rst`, polars part 1 (molecule columns to highlighting)

**Risk tier:** standard — three generated tables and the conversion of about 420 lines

**Depends on:** Task 11

**Files:**
- Modify: `docs/dataframes.rst`, from "Polars Integration" up to the second "Molecular Alignment" heading (lines 2017-2436 as of 01d0bca): "Prerequisites", "Creating Molecule Columns", "Reading Molecule Files", "Substructure Highlighting"
- Modify: `docs/engine_outputs.toml`, `scripts/doc_examples/dataframes.py`
- Create (generated): `docs/_static/rdkit/tables/dataframes-polars-{molecules,highlight-a,highlight-b}.html`

**Interfaces:**
- Consumes: as Task 11.
- Produces: the entries `dataframes-polars-molecules`, `dataframes-polars-highlight-a` and `dataframes-polars-highlight-b`.

- [ ] **Step 1: Write the three functions** on rdpolars columns, mirroring the OpenEye examples. "Reading Molecule Files" gets an RDKit counterpart reading the same file with rdpolars, as its OpenEye text reads it with oepolars.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the three ids. View each table as in Task 10, Step 2.
- [ ] **Step 3: Convert the four subsections** (procedure steps 4-5). The "Prerequisites" sentence and install lines get the treatment described in Task 10, Step 3, with rdpolars in the RDKit text.
- [ ] **Step 4: Verify** as in Task 10, Step 4, with the leakage check arguments `"Polars Integration" "Polars Integration" "Molecular Alignment"`. Expected: as Task 10.
- [ ] **Step 5: Commit**

```bash
git add docs/dataframes.rst docs/engine_outputs.toml scripts/doc_examples/dataframes.py docs/_static/rdkit/tables
git commit -m "docs: give the polars molecule-column and highlighting guide an RDKit version"
```

### Task 13: Convert `dataframes.rst`, polars part 2 (alignment, fingerprints, concatenation)

**Risk tier:** standard — two generated tables and the conversion of about 1,300 lines, most of it one fingerprint table

**Depends on:** Task 12

**Files:**
- Modify: `docs/dataframes.rst`, from the second "Molecular Alignment" heading up to "RDKit columns (rdpandas and rdpolars)" (lines 2437-3743 as of 01d0bca): "Molecular Alignment", "Fingerprint Similarity", "Concatenating Frames"
- Modify: `docs/engine_outputs.toml`, `scripts/doc_examples/dataframes.py`
- Create (generated): `docs/_static/rdkit/tables/dataframes-polars-align.html`, `docs/_static/rdkit/tables/dataframes-polars-fingerprint.html`

**Interfaces:**
- Consumes: as Task 11.
- Produces: the entries `dataframes-polars-align` and `dataframes-polars-fingerprint`.

- [ ] **Step 1: Write the two functions** as in Task 11, Step 1, on rdpolars columns.
- [ ] **Step 2: Add the manifest entries and render** with `--only dataframes-polars-align dataframes-polars-fingerprint`. View each table as in Task 10, Step 2.
- [ ] **Step 3: Convert the three subsections** (procedure steps 4-5). "Concatenating Frames" concerns render-option tokens and the `MixedToolkitError` rules. Its OpenEye examples get rdpandas/rdpolars counterparts. Shared statements about concatenation stay shared.
- [ ] **Step 4: Verify** as in Task 10, Step 4, with the leakage check arguments `"Polars Integration" "Molecular Alignment" "RDKit columns (rdpandas and rdpolars)"`. Expected: as Task 10.
- [ ] **Step 5: Commit**

```bash
git add docs/dataframes.rst docs/engine_outputs.toml scripts/doc_examples/dataframes.py docs/_static/rdkit/tables
git commit -m "docs: give the polars alignment, fingerprint and concatenation guide an RDKit version"
```

### Task 14: Finish `dataframes.rst` (intro, RDKit columns section, MolGrid and the rest)

**Risk tier:** standard — one screenshot, the unpaired section, the leakage exemption and page registration

**Depends on:** Task 13

**Files:**
- Modify: `docs/dataframes.rst`: the page intro (lines 1-9 as of 01d0bca) and everything from "RDKit columns (rdpandas and rdpolars)" to the end (lines 3744-3899): "MolGrid from DataFrames", "Series accessors and the source frame", "Row Limits", "Best Practices"
- Modify: `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`, `scripts/doc_examples/dataframes.py`
- Create (generated): `docs/_static/rdkit/pandas_molgrid.png`

**Interfaces:**
- Consumes: as Task 11; `CONVERTED_PAGES` and the exempt section title `RDKit columns (rdpandas and rdpolars)` (Task 3).
- Produces: the entry `dataframes-pandas-molgrid`. Also the explicit target `rdkit-dataframe-columns` inside the unpaired block, which Task 18's browser check opens as `/dataframes.html#rdkit-dataframe-columns`.

- [ ] **Step 1: Write the function** building a MolGrid from an rdpandas frame, mirroring the OpenEye example for `pandas_molgrid.png`.
- [ ] **Step 2: Add the manifest entry and render** with `--only dataframes-pandas-molgrid`. Read the PNG beside `docs/_static/pandas_molgrid.png`.
- [ ] **Step 3: Convert the intro, "MolGrid from DataFrames", "Series accessors and the source frame", "Row Limits" and "Best Practices"** (procedure steps 4-5).
- [ ] **Step 4: Wrap the RDKit columns section.**
  - The heading "RDKit columns (rdpandas and rdpolars)" stays as it is. Two existing `RDKit columns (rdpandas and rdpolars)`_ references point at it.
  - Its first paragraph and the **Pandas:** and **Polars:** examples go into one `.. engine:: rdkit` block with `:unpaired:`, unchanged apart from indentation. The block's first body line is the label `.. _rdkit-dataframe-columns:`, followed by a blank line.
  - The closing paragraph ("One frame can hold OpenEye and RDKit molecule columns...") stays shared, after the block.
- [ ] **Step 5: Add `"docs/dataframes.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 6: Verify** (procedure step 7). Expected: pytest PASS (pairing, leakage over the whole page and the 12-output minimum for this page), sphinx exit 0 with both title references resolving, and `git diff -w` printing no removed lines.
- [ ] **Step 7: Commit**

```bash
git add docs/dataframes.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/dataframes.py docs/_static/rdkit
git commit -m "docs: finish the RDKit version of the DataFrame guide"
```

### Task 15: Convert `molgrid.rst`

**Risk tier:** standard — new example module, ten scripted screenshots and a page conversion

**Depends on:** Task 1, Task 3, Task 5

**Files:**
- Modify: `docs/molgrid.rst`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`
- Create: `scripts/doc_examples/molgrid.py`
- Create (generated): `docs/_static/rdkit/simple_molgrid.png`, `molgrid_selection.png`, `molgrid_smarts_filter.png`, `molgrid_pin_data.png`, `molgrid_pin_data_subset.png`, `molgrid_no_info.png`, `molgrid_dataframe_accessor.png`, `molgrid_series_accessor.png`, `molgrid_search_box.png`, `molgrid_cluster_B.png`

**Interfaces:**
- Consumes: as Task 6, and the MolGrid selectors recorded in Task 4's report.
- Produces: the ten `molgrid-*` entries. Task 17 reuses `molgrid-simple` in the README.

- [ ] **Step 1: Write one function per screenshot.** Each builds the RDKit `MolGrid` the OpenEye example builds: the same molecules, data fields, pinned fields, SMARTS filter text, search text and cluster column. Each screenshot's interaction (selecting cards, typing a SMARTS filter, typing in the search box, choosing cluster B, hiding the info panel) is the entry's `actions`. Its final state must match the OpenEye image.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the ten ids. Read every PNG beside its OpenEye counterpart. The visible grid state (which cards are selected, the filter text, the cluster shown) must match.
- [ ] **Step 3: Convert the page.** The autodoc directive (`.. autoclass:: cnotebook.grid.MolGrid`) stays shared and unchanged; `test_molgrid_docs_use_autodoc` must still pass.
- [ ] **Step 4: Add `"docs/molgrid.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify** (procedure step 7). Expected: as Task 6.
- [ ] **Step 6: Commit**

```bash
git add docs/molgrid.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/molgrid.py docs/_static/rdkit
git commit -m "docs: give the MolGrid guide an RDKit version"
```

### Task 16: Convert `c3d.rst`

**Risk tier:** standard — new example module, three generated viewer pages and a page conversion

**Depends on:** Task 6, Task 7

**Files:**
- Modify: `docs/c3d.rst`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`, `tests/test_docs.py:137-150` (the C3D document glob)
- Create: `scripts/doc_examples/c3d.py`
- Create (generated): `docs/_static/rdkit/c3d-benzene.html`, `c3d-two-mols.html`, `c3d-full-ui.html`

**Interfaces:**
- Consumes: as Task 6; the `rendering-c3d-design-unit` unavailable entry (Task 7), whose `used_by` already names `docs/c3d.rst`.
- Produces: the entries `c3d-benzene`, `c3d-two-mols` and `c3d-full-ui`.

- [ ] **Step 1: Write the example functions.** Each builds the RDKit `C3D` the OpenEye example builds. 3D molecules come from `Chem.AddHs` plus `AllChem.EmbedMolecule` with a fixed `randomSeed`, so reruns give the same coordinates. Where the OpenEye example reads a file, read the same file with RDKit.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the three ids. Capture each page once with `scripts/capture_doc_screens.mjs` (3000 ms wait) and Read the PNG to confirm the viewer shows the molecules. Do not commit those captures. `test_embedded_c3d_documents_ship_the_current_viewer` globs `docs/_static/c3d-*.html` only, so it does not cover `docs/_static/rdkit/`. Extend that test's glob to `docs/_static/**/c3d-*.html`, so the RDKit pages are held to the same bundle-version check.
- [ ] **Step 3: Convert the page.** The design-unit sections (including the `c3d-design-unit.html` iframe) keep their OpenEye text in `openeye` blocks. Each pairs with an `rdkit` "Not available with RDKit" note showing the alternative: the protein and ligand as separate molecules, with a short code example. The `add_style` examples must keep passing `test_add_style_examples_use_style_then_selection`.
- [ ] **Step 4: Add `"docs/c3d.rst"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify** (procedure step 7), plus `venv/bin/python -m pytest tests/test_docs.py -q`. Expected: as Task 6.
- [ ] **Step 6: Commit**

```bash
git add docs/c3d.rst docs/engine_outputs.toml tests/test_docs_engine_switch.py tests/test_docs.py scripts/doc_examples/c3d.py docs/_static/rdkit
git commit -m "docs: give the C3D guide an RDKit version"
```

### Task 17: Convert `README.md`

**Risk tier:** standard — four new screenshots and the README restructure into per-engine blocks

**Depends on:** Task 6, Task 7, Task 8, Task 15

**Files:**
- Modify: `README.md`, `docs/engine_outputs.toml`, `tests/test_docs_engine_switch.py`
- Create: `scripts/doc_examples/readme.py`
- Create (generated): `docs/_static/rdkit/simple_pandas.png`, `molgrid_cluster_view.png`, `c3d-1jff.png`, `pandas_highlight_and_align_dataframe.png`

**Interfaces:**
- Consumes: the entries `quickstart-benzene`, `index-molecule-with-style`, `index-marimo-pandas-polars` and `molgrid-simple`, whose `used_by` already includes `README.md`; the 1JFF loading from Task 4's probe; `CONVERTED_PAGES`.
- Produces: the four `readme-*` entries.

- [ ] **Step 1: Write the example functions.**
  - `readme-c3d-1jff`: the probe's approach. It downloads `https://files.rcsb.org/download/1JFF.pdb` to `~/.cache/cnotebook-docs/1JFF.pdb` when the file is absent, then shows protein and ligand as separate molecules in the view the OpenEye image shows.
  - `readme-pandas-highlight-align`: the README's pandas example (highlight and align) on rdpandas.
  - `readme-simple-pandas`: the simple pandas frame.
  - `readme-molgrid-cluster-view`: a clustered MolGrid with the cluster view open.
- [ ] **Step 2: Add the manifest entries and render** with `--only` the four ids. Read every PNG beside its OpenEye counterpart.
- [ ] **Step 3: Restructure the README.**
  - Every example section and every gallery image gets two `<details>` blocks after its shared explanation, OpenEye first and both closed, in the spec's exact form. Leave a blank line after the `<summary>` line and before `</details>`, so GitHub renders the Markdown inside.
  - The OpenEye content moves inside its block unchanged.
  - The RDKit block is the same depth, with its image from `docs/_static/rdkit/`.
  - The Installation section shows both engines' commands openly (no `<details>`). Use the `pyproject.toml` extras: `openeye`, `oepandas`, `oepolars`, `rdkit`, `rdpandas`, `rdpolars`, `notebook`, `all`.
  - The "Molecule Support" list keeps every OpenEye item and adds `Chem.Mol`, query molecules, `RDKitDisplay`, rdpandas and rdpolars. Design units are marked OpenEye only.
  - The C3D "Design Units" section gets an RDKit block with the "Not available with RDKit" note and the separate-molecules alternative.
  - Nothing is removed or shortened. Badges stay.
- [ ] **Step 4: Add `"README.md"` to `CONVERTED_PAGES`.**
- [ ] **Step 5: Verify.** Run `venv/bin/python -m pytest tests/test_docs_engine_switch.py tests/test_docs.py -q`: PASS, which includes `test_display_is_the_last_statement_of_its_example` over the new README blocks. Run `git diff -w master -- README.md | grep -E '^-[^-]'`. It may list only lines that moved verbatim into a `<details>` block; confirm each listed line reappears unchanged among the added lines, and report the count.
- [ ] **Step 6: Commit**

```bash
git add README.md docs/engine_outputs.toml tests/test_docs_engine_switch.py scripts/doc_examples/readme.py docs/_static/rdkit
git commit -m "docs: show RDKit beside OpenEye for every README example"
```

## Stage 4: Completion

### Task 18: Completeness checks, changelog and the browser check

**Risk tier:** low — test-only additions, a changelog line and a throwaway browser verification

**Depends on:** Task 2, Task 9, Task 14, Task 16, Task 17

**Files:**
- Modify: `tests/test_docs_engine_switch.py`, `CHANGELOG.md`

**Interfaces:**
- Consumes: `CONVERTED_PAGES`, `load_manifest()` (Task 3); the built site; `scripts/capture_doc_screens.mjs`'s Playwright install (Task 4).

- [ ] **Step 1: Add the completeness tests**

```python
FULL_INVENTORY = {
    "docs/index.rst", "docs/installation.rst", "docs/quickstart.rst", "docs/rendering.rst",
    "docs/advanced_rendering.rst", "docs/configuration.rst", "docs/dataframes.rst",
    "docs/molgrid.rst", "docs/c3d.rst", "docs/migration-5.rst", "README.md",
}

def test_every_inventory_page_is_converted():
    assert set(CONVERTED_PAGES) == FULL_INVENTORY

def test_every_static_output_has_an_entry():
    # every file directly under docs/_static/ ending .png or .html, and every file under docs/_static/parity/
    # is a manifest openeye path or matches the shared glob; every file under docs/_static/rdkit/ is a manifest rdkit path
```

Run: `venv/bin/python -m pytest tests/test_docs_engine_switch.py -q`
Expected: PASS. A failure names a missing page or an orphan file. Fix the manifest or report the gap; do not delete the file.

- [ ] **Step 2: Run `--check` on the text outputs**

Run: `venv/bin/python -c "import runpy; runpy.run_path('scripts/render_doc_examples.py', run_name='__main__')" -- --check`
Expected: exit 0, with no ids listed.

- [ ] **Step 3: Check the switch in a real browser**

Build the site with `venv/bin/python -m sphinx -W -b html docs docs/_build/html`. Write a throwaway Node script under `$TMPDIR` that serves `docs/_build/html` with `node:http` on an ephemeral port and uses `playwright`'s chromium. It asserts:

1. On `/quickstart.html`, after choosing `rdkit` in `#engine-select`, `/rendering.html` opens with `html[data-engine="rdkit"]`, its first `.engine-rdkit` block is visible, and its first `.engine-openeye` block is hidden.
2. With storage set to `openeye`, `/rendering.html?engine=rdkit` shows `data-engine="rdkit"`.
3. Opening `/dataframes.html#rdkit-dataframe-columns` with storage `openeye` switches to `rdkit`.
4. With JavaScript disabled (`javaScriptEnabled: false`), `/quickstart.html` shows both blocks and the `.engine-label` elements, and hides the bar.

Expected: all four pass. Report the script's output. The script is not committed.

- [ ] **Step 4: Add the changelog entry**

Add `## [Unreleased]` above `## [5.0.0]` in `CHANGELOG.md`, with:

```markdown
### Added
- Docs: an engine dropdown on every page switches examples, prose and outputs between OpenEye Toolkits and RDKit and remembers the choice; every example has an RDKit version with its own output
- README: every example shown for both engines in collapsible blocks
```

- [ ] **Step 5: Run the full checks**

Run: `venv/bin/python -m pytest -q` (the suite, `-m "not browser"` by default), `npm test`, the sphinx build, `ruff check docs/_ext scripts tests`, and `mypy --python-executable venv/bin/python --ignore-missing-imports docs/_ext/engine_switch.py scripts/render_doc_examples.py`.
Expected: pytest PASS; npm PASS except `tests/js/gui_entry_names.test.js` if the submodule is unpopulated, the known pre-existing failure; sphinx exit 0; ruff and mypy clean.

- [ ] **Step 6: Commit**

```bash
git add tests/test_docs_engine_switch.py CHANGELOG.md
git commit -m "docs: check that every page and output has its RDKit counterpart"
```
