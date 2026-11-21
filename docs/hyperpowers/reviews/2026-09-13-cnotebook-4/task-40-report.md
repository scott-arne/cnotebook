# Task 40 report: changelog, version 4.0.0, final verification

Worktree: `/Users/johnss51/Development/python/cnotebook/.claude/worktrees/release-4.0`, branch
`release/4.0`, starting HEAD `7dc5239`.

**Release commit: `5dd7829e201de21ea428f84a92d8e1957eaaf9e2`** (`chore: release 4.0.0`).
Working tree clean afterwards. Step 6 was not run.

---

## 1. Changelog cross-check

The brief's entry was inserted below the header with the heading `## [4.0.0] - 2026-09-13`
(today, ISO format, matching the existing entries). Every Added, Changed, Fixed (D01-D44) and
Removed line was checked against the branch. Three edits were made; everything else went in
verbatim.

### Corrections

**C1. `cnotebook.render_options()` -> `cnotebook.context.render_options()`** (Added, line 2).

The brief claims a top-level export that does not exist. Runtime probe from the worktree:

```
$ venv/bin/python -c "import cnotebook, cnotebook.context as c; ..."
file /Users/.../worktrees/release-4.0/cnotebook/__init__.py
top-level render_options: False
context.render_options: True
configure True get_config True
```

`render_options` is absent from `__all__` and from `_LAZY_EXPORTS` in `cnotebook/__init__.py`.
`docs/advanced_rendering.rst:47-49` states the same thing explicitly:

> ``render_options`` is exported from ``cnotebook.context`` (and from
> ``cnotebook.core.context``); it is not an attribute of the top-level ``cnotebook``
> package.

`cnotebook.configure()` and `get_config()` in the same line are correct (both in `__all__`).

### Additions (Changed section)

**C2. Dependency floors and the Python support window**, added per dispatch decision 1:

> - Dependency floors raised to `pandas>=2.2.2` (NumPy 2 compatibility with oepandas 3.3.0),
>   `polars>=1.44.1` and `oepolars>=0.4.0`; supported Python is 3.11-3.13 (3.10 dropped)

Evidence, `pyproject.toml` on the branch vs `master`:

| | master | release/4.0 |
|---|---|---|
| pandas extra | `pandas>=2.2.0`, `oepandas>=3.3.0` | `pandas>=2.2.2`, `oepandas>=3.3.0` |
| polars extra | `polars>=1.0.0`, `oepolars>=0.3.0` | `polars>=1.44.1`, `oepolars>=0.4.0` |
| classifiers | `3.10`, `3.11`, `3.12` | `3.11`, `3.12`, `3.13` |
| requires-python | `>=3.11` | `>=3.11` |

`tests/test_packaging.py:30` pins `_POLARS_EXTRA = {"polars": ">=1.44.1", "oepolars": ">=0.4.0"}`.

Deviation note: the dispatch named only the pandas floor and the Python window. The polars
floor moved in the same release (`1.0.0 -> 1.44.1`, and `oepolars 0.3.0 -> 0.4.0` which the
Added section and M09 already imply), so listing pandas while silently omitting polars would
misstate the upgrade requirements. It is folded into the same line rather than added as a
fourth bullet.

**C3. The two acceptance numbers**, added per dispatch decision 3, one short line each:

> - `import cnotebook` costs about 90 ms beyond the OpenEye toolkits
> - A 5000-row molecule frame renders only the pandas display window: 12 table rows, about 40 KB

### Lines verified unchanged

**Added.** `render_molecule`/`render_display`/`render_design_unit`/`save_image` all imported into
`cnotebook/__init__.py:20-24` from `.core.render`. `CNotebookContext.device_pixel_ratio` is a
validated property at `cnotebook/core/context.py:384-391`, default `2.0`. `display(static=...)`
and `save()` exist on both widgets (`cnotebook/c3d/c3d.py:1189,1232`;
`cnotebook/grid/grid.py:1320,1285`); the global display mode is `configure(display_mode=...)`.
Every named C3D member exists: `execute` (c3d.py:1273), `on_pick` (1284), `picked` (1294), `view`
(1302), `set_view` (1311), `save_view` (1328), `restore_view` (1341), `screenshot` (1362),
`save_png` (1382), `color_entry` (848), `label_residues` (917), `measure_distance` (948),
`add_conformers` (981), `animate` (1040). Every named MolGrid feature exists: `theme`/`sort_by`/
`badges` are constructor parameters (grid.py:272-274), `selection_frame()` (1423), `close()`
(1005); on-demand images are the `visible` -> `images` trait pair
(`cnotebook/grid/widget.py:47-48`); `cluster` accepts
`str | Sequence[Hashable] | Mapping[int, Hashable]` (grid.py:270). pandas `df.chem.style()` is
registered at `pandas_ext.py:944`, `color_column` at 724-751, `alignment_report` at 529-531 and
936. polars token state lives in `polars_ext.py:41-114` (`new_token`, `store_state`,
`state_for_token`). Post-import hooks are `cnotebook/_hooks.py` (with
`CNOTEBOOK_NO_IMPORT_HOOKS` at line 29); lazy exports are `_LAZY_EXPORTS` plus `__getattr__`
(`__init__.py:333-431`); `CNotebookWarning`/`CNotebookError` are
`cnotebook/core/errors.py:11,15`. The JavaScript suite is `tests/js/` (vitest), the headless
smoke check `scripts/headless_check.py`, CI `.github/workflows/ci.yml`.

**Changed.** The shared table plan is `cnotebook/core/table.py` + `cnotebook/core/formatters.py`
with `tests/test_core_table.py`, `tests/test_core_formatters.py` and `tests/test_frames_contract.py`;
pandas goes through its own writer (`pandas_ext.py` forwards to `DataFrame.to_html`, lines
275-355). 3dmol-js-gui 0.4.0 is confirmed twice: the bundled
`cnotebook/core/static/3dmol-gui.js` contains `"0.4.0"`, and `scripts/headless_check.py:65` pins
`_HOST_API_VERSION = "0.4.0"` (the live smoke run reported `version=0.4.0`). "Import no longer
imports pandas, polars, marimo or anywidget" was confirmed by measurement (section 3).

**Fixed.** The tests carry no defect identifiers, so D01-D44 have no per-line test mapping to
quote; the suite result in section 2 is their collective evidence. The lines making a precise,
checkable API claim were each checked individually and all were accurate: D13 (the keyword is
spelled `add_depiction_hydrogens`, `pandas_ext.py:554-566`), D16 (`align_depictions(col, ref,
method=None, **kwargs)`, `core/columnops.py:245-247`), D19 (`__getattr__` raises `AttributeError`
on a failed optional import, `__init__.py:428`, so `hasattr` holds), D22 (`structure_scale > 0`
with the `auto_scale=True` guidance, `core/context.py:44-52`), D23
(`_series_molgrid(self, frame=None, ...)`, `pandas_ext.py:801`), D29
(`caller_formatters = dict(formatters or {})`, `pandas_ext.py:361`), D31 (`cnotebook/grid/grid.py`
has no module-level pandas import), D32 (`lookup_by_type`, `ipython_ext.py:53-54`), D33
(`max_width`/`max_height` validated, `core/context.py:64,181-182`), D37 (only a `NullHandler` is
attached, `__init__.py`), D40 (extras, 3.11-3.13 classifiers and `[tool.setuptools.package-data]`
in `pyproject.toml`), D42 (`html.escape` on every ordinary cell, `core/table.py:125,167,193,205`),
D43 (`docs/c3d.rst:154` uses `add_style("cartoon", {"chain": "A"}, color="blue")`), D44 (ruff and
mypy clean in section 2).

**Removed.** `pd.DataFrame._mime_` existed on master (`git show master:cnotebook/marimo_ext.py`
line 506) with the polars equivalent at 509; neither exists on the branch (`grep -rn
"DataFrame._mime_" cnotebook` is empty). The remaining `_mime_` assignments in `marimo_ext.py`
are on OpenEye types, not DataFrames, which is what the line claims. The id-keyed polars store
was master's `polars_ext.py:44` (`{id(DataFrame): (weakref(DataFrame), {column_name: ...})}`),
replaced by the token-keyed `_STATES` OrderedDict. `cnotebook/grid/static/list.min.js` existed on
master and is gone; the directory now holds `molgrid.css` and `molgrid.js` in place of
`widget.css`/`widget.js`.

**Migration.** Not in the dispatch's verification list, but cross-checked mechanically against
`docs/migration-4.rst`: all 23 identifiers M01-M23 are present there and each changelog line
matches the substance of its documented entry. No edits.

---

## 2. Verification command tails

All three were run from the worktree after the version bump.

### `venv/bin/python -m invoke check` - exit 0

```
All checks passed!
Success: no issues found in 34 source files
npm notice run test
npm notice run vitest run

 RUN  v3.2.4 /Users/.../worktrees/release-4.0

 ✓ tests/js/molgrid.test.js (44 tests) 85ms
 ✓ tests/js/gui_entry_names.test.js (3 tests) 2ms
 ✓ tests/js/c3d_widget.test.js (60 tests) 102ms

 Test Files  3 passed (3)
      Tests  107 passed (107)
```

```
================ 1528 passed, 1 deselected in 125.19s (0:02:05) ================
```

(1529 collected, 1 deselected; the run is on Python 3.14.7 / pytest 9.1.1.)

### `venv/bin/python -m invoke smoke` - exit 0

```
artifacts: /var/folders/.../T/cnotebook-smoke-h6uqqzn9
CNOTEBOOK_SMOKE c3d ok version=0.4.0 members=execute,getView,setView,getState,getSelection,pngDataUrl,on objects=1
CNOTEBOOK_SMOKE molgrid ok items=3 cards=3 images=3
removed temporary artifacts: /var/folders/.../T/cnotebook-smoke-h6uqqzn9
```

Not a skip: the headless shell was present and both probes ran. The one warning emitted
(`CNotebookWarning: Molecule 'c1ccccc1O' lacks 3D coordinates; generating with OEOmega.`) is the
check's own fixture path, not a failure.

### `venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider -m browser tests/test_browser_smoke.py` - exit 0

```
.                                                                        [100%]
1 passed in 3.66s
```

### Changelog test

`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_init.py -k changelog`
-> `1 passed, 100 deselected in 12.49s`, run against the new `## [4.0.0]` heading and
`__version__ = '4.0.0'`. It also runs inside `invoke check` above.

---

## 3. Acceptance numbers

### Import-time delta: about 90 ms over the OpenEye toolkits

The brief's method (`-X importtime` for `cnotebook`, minus a separately measured `openeye` run)
is unusable on this machine: the two child processes see different cache and scheduler states
and the difference swung from +1116 ms to -16 ms across repeats. Sample runs of the Task 34
script, unmodified:

```
openeye cumulative 707 ms;  cnotebook cumulative 1603 ms; delta 896 ms
openeye cumulative 164 ms;  cnotebook cumulative 1280 ms; delta 1116 ms
openeye  min 121.5 ms (7 runs); cnotebook min 105.8 ms (7 runs); delta -15.7 ms
```

`openeye` is a direct child of `cnotebook` inside a single `-X importtime` tree, so both figures
can be read from one process under identical conditions. Over 9 runs
(`/tmp/cnb_t40/importtime_tree.py`):

```
cnotebook cumulative ms: [214, 293, 127, 134, 142, 253, 135, 167, 398]
openeye   cumulative ms: [ 42,  28,  32,  37,  40,  31,  45,  79, 108]
cnotebook own cost ms  : [172, 265,  95,  97, 102, 222,  90,  88, 290]
minimum own cost: 88.4 ms   median: 102.2 ms
```

**cnotebook's own import cost is 88-102 ms**, well inside the brief's 300 ms budget. (The high
samples track machine load; the minimum is the least contaminated estimate.) Every run confirmed
the worktree package was the one imported:
`/Users/.../worktrees/release-4.0/cnotebook/__init__.py`.

The same probe records which optional backends the import pulled in:

```
optional backends in sys.modules after import: []
```

checked for `pandas`, `polars`, `marimo`, `anywidget` and `IPython`. This is the direct evidence
for the Changed line "Import no longer imports pandas, polars, marimo or anywidget".

### 5000-row `render_dataframe`: 12 rows, 39.5 KB

`/tmp/cnb_t40/render_rows.py`, the brief's snippet run through runpy from the worktree:

```
cnotebook: /Users/.../worktrees/release-4.0/cnotebook/__init__.py
display.min_rows: 10
display.max_rows: 60
rows emitted: 12 bytes: 40481
kb: 39.5
```

Both expectations hold: rows emitted (12) equals `display.min_rows` (10) + 2 for the header and
the ellipsis row, and 39.5 KB is under the 200 KB ceiling.

---

## 4. Left for the user

Step 4 of the brief, the manual interactivity checklist, needs a human at a browser and was not
performed. It is not claimed in the release commit. Verbatim from the brief:

> In JupyterLab (`venv/bin/python -m jupyter lab`), open `examples/examples-from-docs/c3d.ipynb`
> and a scratch notebook:
> 1. `viewer.display()` shows the live viewer; clicking an atom populates `viewer.picked` and
>    fires an `on_pick` callback.
> 2. Rotating the view updates `viewer.view`; `viewer.set_view(...)` moves the camera;
>    `viewer.execute("zoom resn 502")` returns a done handle.
> 3. `await viewer.screenshot()` returns PNG bytes; `viewer.save_png("shot.png")` writes a file.
> 4. A `MolGrid` of 200 molecules shows page 1 immediately, loads images when paging, filters by
>    SMARTS, and `grid.selection_frame()` reflects clicks.
> 5. With `configure(display_mode="static")`, both objects render as iframes and the notebook
>    file grows by the expected sizes.
>
> In marimo (`venv/bin/python -m marimo edit examples/01-demo/c3d_interactive_demo.py`): picks
> and views appear as reactive values, and the MolGrid selection cell updates on clicks.

---

## 5. Step 6 commands, not run

Each needs the user's explicit confirmation. Verbatim from the brief, in order. Note the
sequencing fact from the dispatch: oepolars 0.4.0 is not yet on PyPI (0.3.0 is served), so
oepolars must be published before cnotebook or the CI `python` matrix cannot install.

1. 3dmol-js-gui:

```
git -C /Users/johnss51/Development/web/3dmol-js-gui checkout master && git -C /Users/johnss51/Development/web/3dmol-js-gui merge --ff-only feat/host-api && git -C /Users/johnss51/Development/web/3dmol-js-gui tag v0.4.0 && git -C /Users/johnss51/Development/web/3dmol-js-gui push origin master v0.4.0
```

2. oepolars:

```
git -C /Users/johnss51/Development/python/oepolars checkout master && git -C /Users/johnss51/Development/python/oepolars merge --ff-only feat/dtype-tokens && git -C /Users/johnss51/Development/python/oepolars tag v0.4.0 && git -C /Users/johnss51/Development/python/oepolars push origin master v0.4.0
```

then publish 0.4.0 to the package index used for oepolars (the repo's existing `publish` task).

3. cnotebook:

```
git checkout master && git merge --ff-only release/4.0 && git tag v4.0.0 && git push origin master v4.0.0
```

then `venv/bin/python -m invoke publish` when the user confirms publication.

After the 3dmol-js-gui push, re-run `venv/bin/python -m invoke update-gui --ref v0.4.0` to
confirm the submodule pointer matches the published tag (it will be a no-op rebuild). For
reference, the submodule currently sits at `2bb887bb17d26eb51ec953c62d2c8c3fa159386d`
(`git describe` reports `v0.2.0-120-g2bb887b`, because v0.4.0 is not tagged yet).

---

## 6. Deviations from the brief

1. **`cnotebook.render_options()` corrected to `cnotebook.context.render_options()`.** The
   top-level attribute does not exist; `docs/advanced_rendering.rst` says so explicitly. Evidence
   in section 1, C1. This is the kind of correction dispatch decision 1 asks for.
2. **A dependency-floor line added under Changed**, per dispatch decision 1, and it names the
   polars floor as well as the pandas floor and the Python window. `polars>=1.44.1` moved in this
   release too; listing one floor and hiding the other would misstate what an upgrade requires.
3. **The import-time delta is measured inside one import tree, not by subtracting two runs.** The
   brief's method returned 896 ms, 1116 ms and -16 ms on three attempts; a negative delta is
   proof the method is measuring scheduler noise. The in-tree subtraction is self-consistent and
   gives 88-102 ms. Section 3 shows both.
4. **The brief's heredoc snippets were run as files through runpy**, as the dispatch instructs,
   because the shell wrapper refuses heredocs and a bare `venv/bin/python script.py` in this
   worktree imports the main checkout through the editable install. Each script prints
   `cnotebook.__file__` and every run confirmed the worktree package.
5. **Step 4 not performed, Step 6 not run.** Per dispatch decisions 4 and 6.
6. **`-p no:cacheprovider` added to the ad-hoc pytest invocations**, per the dispatch's worktree
   rules, to keep a `.pytest_cache` out of the worktree. `invoke check` was run as the brief
   writes it.

---

## 7. Release commit

```
5dd7829e201de21ea428f84a92d8e1957eaaf9e2  chore: release 4.0.0
```

Staged content, exactly two files:

```
 CHANGELOG.md          | 98 +++++++++++++++++++++++++++++++++++++++++++++++++++
 cnotebook/__init__.py |  2 +-
 2 files changed, 99 insertions(+), 1 deletion(-)
```

`cnotebook/__init__.py` changed only through
`/Users/johnss51/Applications/micromamba/envs/main/bin/vrzn -y set 4.0.0`, which reported
`cnotebook/__init__.py  python-dunder  3.1.3 -> 4.0.0  updated`. The commit body records the
Step 2 and Step 3 results and states that the manual checklist has not been run. No pushes,
tags, merges or publishes were performed, and nothing outside the worktree was touched.

Status: DONE
