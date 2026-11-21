**CI js job submodule checkout** — ADDRESSED. `.github/workflows/ci.yml:25-27` now has `with: submodules: true` with the two-line comment explaining the GUI import dependency; other jobs unchanged.

**Licence exposure on release/** pushes** — ADDRESSED. `.github/workflows/ci.yml:57` adds `environment: openeye-licence` to the python job only. `CONTRIBUTING.md:66-88` documents the environment configuration requirement (secret scope, required reviewers, deployment-branch rule).

**Marimo attach tails warn under -W error** — ADDRESSED. `cnotebook/pandas_ext.py:955`, `cnotebook/polars_ext.py:1041`, `cnotebook/marimo_ext.py:474` all use `_report(...)` instead of `warn(...)`, with explanatory comments. Version guards at pandas_ext.py:927 and polars_ext.py:1011 correctly untouched. `tests/test_pandas_ext.py:2335` and `tests/test_polars_ext.py:1578` strengthened with `warnings.simplefilter("error", CNotebookWarning)` and `caplog.at_level(logging.WARNING)` assertions. Both tests pass.

**docs/c3d.rst execute-after-close claim and mirroring limitation** — ADDRESSED. `docs/c3d.rst:396-404` now states: (a) queued-before-display semantics, (b) execute() on closed viewer raises CNotebookError, (c) mirroring prunes command results globally so a view executing earlier async commands can miss later ones.

**autodoc members override** — ADDRESSED. `docs/conf.py:61-67` removed `"members": True,` from `autodoc_default_options`, replaced with comment explaining the override hazard. Fix report shows molgrid.html went from 18 to 11 rendered members (the 8 curated plus __init__, MolGrid class, molgrid function), all other API pages unchanged.

**display-block guard coverage** — ADDRESSED. `tests/test_docs.py:41-47` widened `_DISPLAY_BLOCK_SOURCES` to include `docs/dataframes.rst` and `docs/rendering.rst`.

**display-callback contract documentation** — ADDRESSED. `cnotebook/core/context.py:195-200` (constructor :param callbacks:), `cnotebook/core/context.py:421-429` (property docstring), and `docs/rendering.rst:500-509` (table cell and prose) all state the contract: callbacks receive a per-render display copy whose molecule is shared; annotate, never mutate.

**callbacks setter/constructor reject str/bytes** — ADDRESSED. `cnotebook/core/context.py:260-263` (setter) and `:222-226` (constructor) both reject str and bytes before the Iterable check, with TypeError messages. `tests/test_context.py:561-574` adds two tests, both passing.

**on_pick closed-viewer documentation** — ADDRESSED. `cnotebook/c3d/c3d.py:1257-1260` adds `:meth:`on_pick`` to close()'s enumeration; `:1291` adds `:raises CNotebookError: If the viewer has been closed.` to on_pick's docstring. `tests/test_c3d.py:2188` adds `on_pick` to the refused list.

### New Breakage in the Fix Diff

None. All changes are narrowly scoped to their findings. The str/bytes rejection in context.py correctly precedes the Iterable check in both entry points, so `isinstance(callbacks, (str, bytes))` fires before `isinstance(callbacks, Iterable)` would accept them. The marimo tail changes correctly preserve the version-guard warn() calls. The docs table update in rendering.rst maintains grid-table column widths. No file outside the authorised scope was touched.

### Out-of-Scope Observations

None.

### Verdict

**Fix round:** All findings addressed, no new Critical/Important breakage.
