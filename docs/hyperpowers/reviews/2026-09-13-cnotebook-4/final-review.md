# Final whole-branch review — cnotebook 4.0 (`release/4.0`, `aec6c82..ac32e51`)

Reviewed read-only in `/Users/johnss51/Development/python/cnotebook/.claude/worktrees/release-4.0`.
Passes: (1) the prepared code-only diff and the branch stat/commit list; (2) the spec's binding
sections F1, A4, B1, C1, D1/E1, F3/F4/F5, G1/G2 against the shipped code; (3) cross-task
integration — hooks and lazy exports against the adapters and widgets, the shared table plan
across the three adapters, the shipped JS bundles against the Python traits, the docs against the
shipped API; (4) lifecycle and error handling in `c3d/`, `grid/` and `core/`; (5) packaging, CI,
changelog and migration guide; (6) the three ledgers, task by task.

Verification actually run (all from the worktree):

| Command | Result |
| --- | --- |
| `venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests` | 1529 passed |
| `npm test` | 107 passed |
| `ruff check` | clean |
| `venv/bin/python -m mypy cnotebook` | clean, 34 files |
| `venv/bin/python -m invoke smoke` | ok — `c3d ok version=0.4.0 members=execute,getView,setView,getState,getSelection,pngDataUrl,on objects=1`; `molgrid ok items=3 cards=3 images=3` |
| `sphinx-build -W -b html docs` (throwaway env, the CI docs recipe) | build succeeded, zero warnings |

Note on the suite: a background run reported `1 failed, 1528 passed`, the failure being
`tests/test_browser_smoke.py`. The kept artefact `c3d.stderr.log` shows
`FATAL:base/apple/mach_port_rendezvous_mac.cc:159 Check failed: kr == KERN_SUCCESS.
bootstrap_check_in ...: Permission denied (1100)` — the macOS sandbox denies the Chromium mach
port to detached background processes. The same test and the same script pass in the foreground
(`1 passed in 2.41s`). The effective result is 1529 passed; the failure is an environment
artefact, not a defect.

Three extra probes were run against the built code rather than inferred from it:

- Hostile-input escaping through all four render paths (pandas `render_dataframe`, polars
  `render_polars_dataframe`, `MolGrid.to_html`, `C3D.to_html`) with `</script><img src=x
  onerror=1>` in column labels, cell text and molecule titles, and `46" onmouseover="x` in cell
  text: every payload came back escaped, with the raw `"` appearing only in an HTML text node
  where it is inert. pandas' own writer does the escaping, as spec B1 requires.
- HiDPI in marimo table cells (the Task 4 BLOCKED gap): `core.formatters.molecule_cell_image`
  rasterises 78x63 at `device_pixel_ratio=1.0` and 156x126 at `2.0`.
- Autodoc member rendering: `docs/molgrid.rst` lists 8 members and the built page renders 18.

---

### Strengths

**The import-purity machinery is the best-engineered part of the branch.** `cnotebook/_hooks.py`
installs a single `MetaPathFinder` whose `find_spec` is a dict lookup answering `None` for
unwatched names, wraps only the watched module's `exec_module`, and drains a `_pending` list under
a lock so the wrapped loader and a late `register()` cannot both run a callback. `_run()` catches
every exception from a callback and routes it to `_report()`, and `tests/test_hooks.py:203` and
`:219` pin that guarantee *under `warnings.simplefilter("error", CNotebookWarning)` on both paths*
— the wrapped import and the already-imported one. That is exactly the failure mode that would
otherwise turn `import oepandas` into a traceback in a strict-warnings session, and it is tested
rather than asserted.

**`core/errors.py` is a real design decision, not boilerplate.** `_report()` exists because a
warning emitted from inside an import hook can itself raise, and it wraps `warn` in
`try/except Exception: log.warning(...)` so that one call site can be "a warning that cannot become
an exception". The docstring names the scenario. Most codebases discover this the hard way.

**Escaping is layered and verified, not hoped for.** The pandas path routes cells through pandas'
own `to_html`/`Styler` with per-column formatters rather than building markup; the polars path
carries nonce `CellTokens` through the writer; the C3D path has `escape_script_json` with a
JavaScript-side `escapeScriptJson` parity test. Task 14's history shows the reviewers finding the
subtle version of this bug (a column labelled `False` being read as a positional Styler mask) and
fixing it with a mask of the frame's full length.

**The widget contracts are consistent across the Python/JS seam.** Every one of the 13 C3D traits
and 9 MolGrid traits appears on the JavaScript side, and there is no JS name without a Python
trait. `payload` is read but never observed, which is correct: `_assert_mutable()` freezes the
builder the moment a widget exists, precisely so the three outputs (`widget`, `to_html`, `save`)
cannot disagree. Requests that can legitimately repeat (`view_request`, `screenshot_request`,
`smarts_request`) carry sequence numbers because traitlets drops an equal assignment, and the
`echo_update=False` tags are on exactly the traits the front end owns.

**Lifecycle is guarded systematically rather than ad hoc.** Task 28's AST sweep of C3D's 23 public
mutators, MolGrid's `_safe_observer` wrapper around all three observers (an exception in a
traitlets observer would otherwise abort the trait notification), the observer registry that
`close()` unwinds to break the widget/grid cycle, and `write_atomically()` (mkstemp + `os.replace`,
unlink on any `BaseException`) are the marks of someone who has been burned by half-written files
and zombie callbacks before.

**The tests verify behaviour, not implementation.** `tests/test_frames_contract.py` renders the
same molecules through pandas, polars and marimo and asserts cell-for-cell identity for both SVG
and PNG — the one test that would catch the three adapters drifting apart, which no per-task review
could have written. The per-task mutation testing recorded in `progress.md` (e.g. Task 22's
"guard removal fails 2, frame-stop removal fails 1, all-stops removal fails 4") is the kind of
evidence that makes a green suite mean something.

**The migration guide is complete and specific.** M01-M23 each name the old behaviour and the
replacement call, and the four genuinely surprising ones (M05 non-mutating display, M08 polars
copy-on-write, M21 DPR 2 rasters, M23 tokened frames cannot be concatenated) are stated plainly
rather than buried.

---

### Issues

#### Critical (Must Fix)

None. No bug causing data loss, corruption, a security hole or broken core functionality was found
in this pass. The two security-adjacent surfaces — HTML escaping and the CI licence secret — were
probed directly; the first is sound, the second is an Important below.

#### Important (Should Fix)

**1. `.github/workflows/ci.yml:22-30` — the `js` job never checks out the submodule, so `npm test`
cannot pass in CI. (NEW)**

The `js` job uses a bare `- uses: actions/checkout@v4`, whose default is `submodules: false`,
while `tests/js/gui_entry_names.test.js:2` imports
`"../../vendor/3dmol-js-gui/src/state.js"` and `vitest.config.js` includes
`tests/js/**/*.test.js`. `git ls-files vendor` shows `vendor/3dmol-js-gui` is a gitlink, so on a
fresh runner that path is an empty directory and vitest fails to collect the file. The `build` job
deliberately sets `submodules: false` (correct — the shipped bundles are committed under
`cnotebook/*/static`), which makes the omission in `js` read as an oversight rather than a choice.
Why it matters: the workflow has never been executed, and this job fails on the first push to
`release/**` or `master` — a red CI badge on the 4.0 release commit. Fix: add
`with:` / `submodules: true` to the `js` job's checkout step.

**2. `.github/workflows/ci.yml:4` and `:87` — the OpenEye licence secret is handed to any
`release/**` push. (LEDGERED — Task 37, `blocked-at-cap.md:539`)**

`LICENCE_RUN` is `secrets.OE_LICENSE != '' && github.event_name == 'push'`, and the trigger is
`push: branches: [master, release/**]`. The pull-request exclusion is well-reasoned and commented,
but it leaves every collaborator with write access able to push a `release/x` branch whose code
runs with a commercial licence file on disk. Why it matters: this is the one finding on the branch
with a real blast radius outside the repository. Fix (as recommended in the ledger): add
`environment: openeye-licence` to the `python` job and a CONTRIBUTING note telling the maintainer
to scope the `OE_LICENSE` secret to that environment with required reviewers and a
deployment-branch rule. The workflow change is one line; the protection comes from the environment
configuration, which only the repository owner can apply.

**3. The `vendor/3dmol-js-gui` gitlink points at an unpublished commit. (NEW)**

`git submodule status` reports `2bb887bb17d26eb51ec953c62d2c8c3fa159386d (v0.2.0-120-g2bb887b)`,
but `git ls-remote https://github.com/scott-arne/3dmol-js-gui.git` returns only
`master = e555cb9`, `refs/heads/entry_tree` and `refs/tags/v0.2.0`. The pinned commit is reachable
from nothing published, so `git clone --recursive` and `git submodule update --init` both fail
today. Why it matters: it is invisible in this worktree (the submodule is already checked out) and
becomes visible the moment anyone clones the release, including CI once issue 1 is fixed. This is
release-sequencing, not a code defect — Task 40 Step 6 already orders the pushes oepolars,
3dmol-js-gui, cnotebook — but it must be verified rather than assumed, and it means issue 1 cannot
be validated until the GUI is pushed.

**4. `cnotebook/pandas_ext.py:955`, `cnotebook/polars_ext.py:1041`, `cnotebook/marimo_ext.py:474` —
the marimo tails use `warn()`, which breaks their own stated invariant under `-W error`.
(LEDGERED — Task 34, `final-review-inputs.md:17`)**

`pandas_ext.py:948-950` comments "A marimo problem must not cost the caller pandas support, so the
tail cannot be allowed to escape before `_ATTACHED` is set", and then calls `warn()` in the
handler. Under `-W error` (or a test suite that promotes `CNotebookWarning`) that `warn` raises,
the exception propagates past `_ATTACHED = True`, and `_hooks._run` swallows it into a
`log.warning` on a logger carrying only a `NullHandler`. The accessors were already attached by
then, so pandas still works — but the module's completion flag is wrong and the diagnostic is
silent in exactly the configuration where the user asked for maximum noise. The polars tail is
identical; `marimo_ext.py:474` is the source of the escaping exception. Why it matters: the
invariant is stated in a comment, tested by
`test_polars_attach_survives_a_failing_marimo_tail` (`tests/test_polars_ext.py:1578`) and its
pandas twin (`tests/test_pandas_ext.py:2335`), and neither test sets
the strict filter, so the gap is invisible. Fix: use `_report()` at the three sites — all three
modules already import `warn` from `core.errors` (`pandas_ext.py:21`, `polars_ext.py:19`,
`marimo_ext.py:24`), so this adds one name to an existing import, and `_report` is exactly what
those sites want — and add `warnings.simplefilter("error", CNotebookWarning)` to the two tail tests.
Leave the two version-guard `warn()` calls (`pandas_ext.py:927`, `polars_ext.py:1011`) alone:
there, raising and returning leave the caller in the same state, and `pytest.warns` pins them.

**5. `cnotebook/_hooks.py:154-164` — `register()` checks `sys.modules` before installing the
finder, so a concurrent import can be missed permanently. (LEDGERED — Task 34,
`blocked-at-cap.md:496`)**

If another thread's import of `oepandas` has already walked `sys.meta_path` when `register()` runs,
installing the finder afterwards is too late and the callback stays in `_pending` forever. The
converse is also live: CPython inserts a module into `sys.modules` *before* `exec_module`, so the
`module_name in sys.modules` branch can fire `_run_now` against a half-initialised module, and
`from oepandas.pandas_extensions import ...` would then fail into the "integration disabled"
warning. Why it matters: the symptom is a silently unattached integration, which users report as
"the accessors are missing sometimes". Why it is *not* in the fix wave: see the triage. The
ledger's recommended fix depends on `importlib._bootstrap._get_module_lock`, a private CPython
API, inside the one module that sits in front of every import in the process; the obvious public
alternative (install the finder first, then re-check) narrows the window but does not close it and
opens the half-initialised-module path wider. That trade is the owner's call.

**6. `docs/_static/c3d-*.html` predate the 0.4.0 GUI bundle. (LEDGERED —
`deferred-minors.md:558`)**

The tracked demo documents were last regenerated at `db2e5f8` (3.1.0); `grep -c "window.c3d"`
returns 0, so they do not contain the host API the 4.0 docs describe. Why it matters: the
documentation site embeds a 3.1.0-era viewer in the pages that explain the 4.0 host API, which is
the flagship feature. Not in the fix wave because the remedy is to re-run
`examples/examples-from-docs/c3d.ipynb` with `update_docs = True`, commit regenerated multi-megabyte
assets and flip the flag back — work that interacts with the two open notebook decisions and
cannot be verified without a browser.

**7. `cnotebook/marimo_ext.py:249-273` and `:339` — a depiction column named `_marimo_row_id`
crashes the marimo table. (LEDGERED — Task 18, `blocked-at-cap.md:353`)**

`_presentation_names()` never reserves marimo's `INDEX_COLUMN_NAME`, and the polars formatter
retitles with `lambda _names: df`, discarding presentation names entirely (the comment at
`marimo_ext.py:337-338` explains why: polars already guarantees unique names). A user column with
that exact label reaches marimo's own index handling and raises `TypeError: Cannot compare
equality of MoleculeArray and int64` (pandas) or `NarwhalsError` (polars). Why it matters: it is a
crash rather than a degraded render. Why it is a residual: the trigger is a caller naming a
molecule column with marimo's private sentinel, the failure is loud and immediate, and the real
fix is not "reserve a name" — the polars path would have to start honouring presentation names,
which is a behaviour change to a gate-closed module days before a release.

**8. `cnotebook/core/context.py:217` and `:415` — the display-callback contract is undocumented.
(LEDGERED — Task 9, `blocked-at-cap.md:180`)**

`core/formatters.py:76-79` copies the display and applies callbacks to the copy, so the stored
display is never mutated — Task 5's concern is genuinely closed. But `OE2DMolDisplay(value)`
shares the underlying molecule, so a callback that mutates `copy.GetMolecule()` reaches the
caller's molecule. `docs/rendering.rst:215` documents `callbacks` only as "Callbacks to apply to
OE2DMolDisplay before render". Why it matters: M05 promises "displaying molecules never mutates
them", and this is the one documented extension point that can break that promise. Fix: state the
contract (callbacks receive a per-render display copy whose molecule is shared with the caller's;
annotate the display, do not mutate the molecule) in the `:param callbacks:` docstring, the
`callbacks` property docstring, and the `docs/rendering.rst` option table.

#### Minor (Nice to Have)

**9. `docs/c3d.rst:398-399` — wrong statement about `execute()` after `close()`. (LEDGERED)**
"a command submitted after ``close()`` comes back already failed rather than queued" describes
`C3DWidget.submit()` (`widget.py:360-379`), not the facade. `C3D.execute()` (`c3d.py:1282`) is
`return self.widget.submit(command)`, and the `widget` property raises `CNotebookError("viewer
closed; ...")` at `c3d.py:1160`. The method's own docstring gets it right (`:raises
CNotebookError: If the viewer has been closed.`), so the prose contradicts the API reference.

**10. `docs/conf.py:62` — `autodoc_default_options["members"] = True` overrides every explicit
`:members:` list. (LEDGERED)** Verified against the built HTML: `docs/molgrid.rst:516` curates 8
members and the page renders 18, including `widget_config`, `render_item`, `render_indices`,
`items`, `search_smarts` and `get_marimo_selection`. The whole docs tree contains exactly two
autodoc directives (`docs/molgrid.rst:515` and `:522`), so removing the default cannot affect
anything else.

**11. `tests/test_docs.py:41` — the display-block guard covers three sources of five. (LEDGERED)**
`_DISPLAY_BLOCK_SOURCES = ("README.md", "docs/c3d.rst", "docs/molgrid.rst")` leaves the two
`.display(` blocks in `docs/dataframes.rst` and the one in `docs/rendering.rst` unguarded. All
three are currently compliant, so widening the tuple is free.

**12. `cnotebook/c3d/c3d.py:1249-1267` and `:1284-1291` — `on_pick` is missing from the closed-viewer
documentation. (LEDGERED — Task 28)** `close()`'s docstring enumerates what raises afterwards
(`widget`, `display` in widget mode, `execute`, `set_view`, `restore_view`, `screenshot`,
`save_png`) and omits `on_pick`, which also goes through `self.widget`; `on_pick`'s own `:raises:`
list names only `ImportError`.

**13. `cnotebook/core/context.py:420-423` — the `callbacks` setter accepts a string. (LEDGERED —
Task 2)** `isinstance(value, Iterable)` is true for `str`, so `ctx.callbacks = "foo"` stores
`['f','o','o']` and fails later with `TypeError: 'str' object is not callable` from inside a
render, far from the mistake.

**14. `cnotebook/grid/widget.py` and `cnotebook/c3d/widget.py` — no `__repr__`. (LEDGERED)**
Neither class defines `__repr__` or `_repr_*`, so the `text/plain` fallback in a terminal or a
non-widget frontend is `<cnotebook.grid.widget.MolGridWidget object at 0x...>`.

**15. `cnotebook/c3d/c3d.py:725-742` — `set_ui(terminal=...)` is a documented deprecated alias with
no `DeprecationWarning`. (LEDGERED)** Nothing tells a 3.x caller to move to `ui=`, and the alias is
not listed in the migration guide either (reasonably, since it still works).

**16. `pyproject.toml:170` — `line-length = 120` is configured but unenforced. (LEDGERED)** There is
no `[tool.ruff.lint] select`, so ruff runs its default `E4,E7,E9,F` set and E501 is absent;
`ruff check --select E501 --line-length 120 cnotebook tests` reports 34 violations (22 in the
package). Either select E501 and fix them, or drop the setting so it stops implying a limit that
is not checked.

**17. `pyproject.toml:174-176` — the `examples/**` per-file-ignores are dead. (LEDGERED)** `[tool.ruff]
exclude` now contains `"examples"`, so the two `[tool.ruff.lint.per-file-ignores]` entries for
`examples/**/*.ipynb` and `examples/**/*.py` can never match.

**18. `cnotebook/pandas_ext.py:425-451` and `cnotebook/polars_ext.py:1054-1082` — dead legacy
registrars reach `display_formatter.formatters` unguarded. (LEDGERED)** `register_pandas_formatters`
and `register_polars_formatters` have no production caller, are absent from `__all__`, the docs and
the changelog, and `polars_ext.py:1069` carries a bare `# pyright: ignore`. The ledgered fix is to
add the `None` guard; deleting them is the better answer, since they are 4.0 dead weight that still
has to be maintained.

**19. `cnotebook/__init__.py:252` vs `cnotebook/_display_support.py` — two different Jupyter
detections. (LEDGERED)** `__init__.py` uses `shell.__class__.__name__ == 'ZMQInteractiveShell'`
while `has_display_frontend()` walks the MRO (`any(cls.__name__ == "ZMQInteractiveShell" for cls in
type(shell).__mro__)`), which is the one that copes with Colab's subclass. The two can disagree in
the same session.

**20. `pyrightconfig.json` — `venvPath`/`venv` point at the micromamba `main` environment.
(LEDGERED)** A contributor without that exact layout gets a wall of unresolved-import errors; the
project's own `venv/` is the natural target.

**21. `tasks.py:21-26` — `invoke check` runs the `PATH` mypy. (LEDGERED)** It runs
`{sys.executable} -m pytest` for the suite but bare `mypy cnotebook`, so the type check can be
measured against a different interpreter and a different `mypy` than the one pinned in the `dev`
extra.

**22. Task 33 residuals (`deferred-minors.md:481`). (LEDGERED)** The headless check's console
signature is a bare `\berrors?\b`, multi-line console messages are judged on their first line only,
and the C3D object count counts entries rather than atoms. All three make the smoke check slightly
less discriminating; none makes it wrong, and the check caught a real regression during Task 33.

---

### Triage of the ledgered items

| Item | Source | Disposition | Reason |
| --- | --- | --- | --- |
| Task 4 — marimo table cells render PNGs at 1x | `blocked-at-cap.md:86` | ACCEPT AS RESIDUAL (already closed) | Probed at HEAD: `molecule_cell_image` gives 78x63 at DPR 1.0 and 156x126 at 2.0; Task 18 rebuilt the cells on `core.formatters` as the deferral planned. No decision left. |
| Task 5 — marimo display path reapplies callbacks to stored displays | `blocked-at-cap.md:106` | ACCEPT AS RESIDUAL (already closed) | `core/formatters.py:76-79` copies the display before running callbacks, so the caller's stored display is never touched; only the molecule-aliasing residual survives, tracked as Task 9. |
| Task 8 — round-2 fixes Claude-verified, not Codex-re-reviewed | `blocked-at-cap.md:163` | ACCEPT AS RESIDUAL | The final gate runs Codex over `aec6c82..HEAD`, which contains those commits; an extra per-task round re-reads the same code with less context. |
| Task 9 — callbacks run on a display copy whose molecule aliases the caller's | `blocked-at-cap.md:180` | FIX BEFORE MERGE (documentation only) | Option (a), the recommended one: the behaviour stays, the contract gets written down where the option is documented. Changing the semantics this late is the worse trade. |
| Task 11 — round-2 fix Claude-verified, not Codex-re-reviewed | `blocked-at-cap.md:214` | ACCEPT AS RESIDUAL | Same as Task 8: inside the final gate's range. |
| Task 13 — duplicate-destination fix Claude-verified only | `blocked-at-cap.md:243,245` | ACCEPT AS RESIDUAL | Same as Task 8; the fix is a pre-mutation label check with frame-unchanged tests, which the opus re-review reproduced. |
| Task 14 — boolean-label Styler mask fix Claude-verified only | `blocked-at-cap.md:266,268` | ACCEPT AS RESIDUAL | Same as Task 8; the re-review traced the mask through `non_reducing_slice`/`is_bool_indexer` and the hostile-payload probe is in the suite. |
| Task 14 — docstring "resolves its subset by label" | `blocked-at-cap.md:268` | ACCEPT AS RESIDUAL | Wording only; the contract it describes is correct. |
| Task 18 — `_marimo_row_id` depiction column crashes the table | `blocked-at-cap.md:353` | ACCEPT AS RESIDUAL | Overrides the ledger's "grant one fix round": the trigger is a column named with marimo's private sentinel, the failure is a loud exception, and the real fix makes the polars path honour presentation names — a behaviour change to a gate-closed module. Record it in the release notes' known limitations. |
| Task 21 — label-wipe fix Claude-verified only | `blocked-at-cap.md:346,350` | ACCEPT AS RESIDUAL | Same as Task 8; the GUI commits are in the final gate's range and `npm test` covers the rebuild paths. |
| Task 27 — mirroring prunes commands globally | `blocked-at-cap.md:421` | ACCEPT AS RESIDUAL, with a documentation fix | Spec D2 was amended to record the limitation, so the code matches the binding text; but the amendment never reached the docs, and `docs/c3d.rst` still implies a command reaches every view. One sentence closes that. |
| Task 30 — collision-mapping fix Claude-verified only | `blocked-at-cap.md:451,453` | ACCEPT AS RESIDUAL | Same as Task 8. |
| Task 30 — `mol_col` should be `Hashable`; `self._mol_col` write-only; `None`-labelled column leaks as field `nan`; dead `OEQMolBase` branch | `blocked-at-cap.md:453` | ACCEPT AS RESIDUAL | Annotation polish and two pre-existing 3.x edge cases; none is reachable from a documented API. |
| Task 34 — `register()` races a concurrent import | `blocked-at-cap.md:496` | USER DECISION | Overrides the controller's "take it in the fix wave": the only known-correct fix imports `importlib._bootstrap._get_module_lock`, a private CPython API, into the module that sits in front of every import in the process. Accepting a private-API dependency is an owner's call, and the public reordering does not close the window. Recommendation: accept as residual for 4.0. |
| Task 34 — the three adapter tails raise under `-W error` | `final-review-inputs.md:17` | FIX BEFORE MERGE | One word at three sites, restores a stated invariant, and the two covering tests already exist and only need the strict filter. |
| Task 34 — `_WrappedLoader.__init__` docstring overstates the change; `hookcircular` test comment assumes the finder is installed | `final-review-inputs.md:17` | ACCEPT AS RESIDUAL | Comment accuracy inside a module the next maintainer will read with the ledger open. |
| Task 37 — licence exposure on `release/**` pushes | `blocked-at-cap.md:539` | FIX BEFORE MERGE | The highest-consequence finding on the branch; the workflow side is one line and the environment configuration is a documented follow-up for the owner. |
| Docs — `docs/c3d.rst:398-399` `execute()`-after-`close()` claim | `final-review-inputs.md:19` | FIX BEFORE MERGE | The prose contradicts the method's own `:raises:` and the tested behaviour. |
| Docs — `docs/_static/c3d-*.html` predate the 0.4.0 bundle | `deferred-minors.md:558` | USER DECISION | Requires re-running a notebook with `update_docs = True` and committing multi-megabyte regenerated assets; interacts with the two notebook decisions. |
| Docs — `autodoc_default_options["members"]` overrides explicit lists | `final-review-inputs.md:19` | FIX BEFORE MERGE | Verified in the built HTML (18 rendered vs 8 curated); exactly two autodoc directives exist, so the change is contained. |
| Docs — `tests/test_docs.py` guard misses `dataframes.rst`/`rendering.rst` | `final-review-inputs.md:19` | FIX BEFORE MERGE | Both files already comply, so widening the tuple costs nothing and closes the gap. |
| Widgets — no `__repr__` on `MolGridWidget`/`C3DWidget` | `final-review-inputs.md:20` | ACCEPT AS RESIDUAL | Cosmetic, and only visible in frontends that cannot render the widget anyway. |
| Widgets — `set_ui(terminal=...)` without a `DeprecationWarning` | `final-review-inputs.md:20` | ACCEPT AS RESIDUAL | Adding a warning to a documented alias during a major release adds noise for callers who have not migrated yet; do it in 4.1 with a removal target. |
| Widgets — unguarded `display_formatter.formatters` in the two registrars | `final-review-inputs.md:20` | ACCEPT AS RESIDUAL | Both functions are dead: no production caller, absent from `__all__`, the docs and the changelog. Delete them in 4.1 rather than hardening them. |
| Lint/type — E501 unenforced; `invoke check` uses the `PATH` mypy; `pyrightconfig.json` points at micromamba; dead `examples/**` ignores; two polars registration tests do not discriminate; shims lack `__all__` | `final-review-inputs.md:21` | ACCEPT AS RESIDUAL | Developer-experience polish with no user-visible effect; batch them into a single housekeeping commit after the release. |
| Task 33 — bare `\berrors?\b` signature; first-line-only console judgement; object count counts entries | `final-review-inputs.md:22` | ACCEPT AS RESIDUAL | The check is less discriminating than it could be, never wrong; it caught a real regression during Task 33. |
| Tasks 1-17 assorted deferred minors (logger leakage in `tests/test_init.py`, `highlight_smarts` in-place `OEPrepareDepiction`, blank-line and import-order nits, `CellTokens` `int()` raising `ValueError`, `window()` ceil split, `_escape_attribute_options` `type(classes)(...)`, `_MAX_COLWIDTH_LOCK` should be `RLock`, `alignment_report()` hands out the live object, columnops warning stacklevel, CSV formula defuser and negative numbers, uncaptured suite warnings) | `deferred-minors.md` passim | ACCEPT AS RESIDUAL | Each was reviewed in its task, none is reachable as a user-visible defect, and the aggregate is a 4.1 cleanup list. Two are worth carrying forward explicitly: `core/helpers.py` `highlight_smarts()` calling `OEPrepareDepiction` on the caller's molecule in place (`deferred-minors.md:64`) is the one residual that contradicts M05's non-mutation promise, and `_MAX_COLWIDTH_LOCK` should be an `RLock` before anything re-enters it. |
| `callbacks` setter splits a string into characters | `deferred-minors.md:51` | FIX BEFORE MERGE | One line, one test, and the current failure surfaces as `'str' object is not callable` from inside a render. |

Decisions carried to the human unchanged from `final-review-inputs.md:26-29`: the notebooks'
`display(static=True)` question, the 6.57 MB of stored widget state in
`examples/examples-from-docs/c3d.ipynb`, and the Task 40 Step 6 release command sequence. On the
third listed decision ("which BLOCKED-at-cap fixes to authorise"), my recommendation is: authorise
Task 37's, decline Task 34's, and note that Tasks 4 and 5 need no decision at all because their
deferrals landed.

---

### The fix wave

Ordered; each item is independent, so a failure in one does not block the next. Run the whole-suite
command once at the end rather than after each item.

**1. Check out the submodule in the CI `js` job.**
File: `.github/workflows/ci.yml`, the `js` job (line 25).
Change: replace `      - uses: actions/checkout@v4` in the `js` job with

```yaml
      - uses: actions/checkout@v4
        with:
          # tests/js/gui_entry_names.test.js imports the GUI's own state.js, so this job
          # needs the gitlink populated; the build job deliberately does not.
          submodules: true
```

Leave the `lint`, `build`, `docs` and `python` jobs' checkout steps unchanged.
Covering test: `npm test` (107 passed) — this only proves the tests still pass locally; the CI
behaviour cannot be verified until `vendor/3dmol-js-gui` is pushed. Also confirm the file still
parses: `venv/bin/python -c "import yaml,pathlib; yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text())"`.

**2. Put the licence-bearing job behind a GitHub environment.**
File: `.github/workflows/ci.yml`, the `python` job (line 56-57).
Change: insert `    environment: openeye-licence` immediately after `    runs-on: ubuntu-latest`
in the `python` job only.
File: `CONTRIBUTING.md`.
Change: add a short subsection under the existing licence discussion stating that the `OE_LICENSE`
secret must be configured on the `openeye-licence` GitHub environment rather than at repository
scope, that the environment must carry required reviewers and a deployment-branch rule limited to
`master` and `release/*`, and that until that is configured the `python` job will queue for
approval rather than run. Do not restate the workflow YAML.
Covering test: same YAML parse as item 1; no test asserts workflow content.

**3. Make the marimo attach tails report instead of warn.**
Files: `cnotebook/pandas_ext.py:955`, `cnotebook/polars_ext.py:1041`, `cnotebook/marimo_ext.py:474`.
Change: replace `warn(...)` with `_report(...)` at those three call sites only, importing `_report`
from `cnotebook.core.errors` alongside the existing `warn` import in each module. Do **not** touch
`pandas_ext.py:927` or `polars_ext.py:1011` (the version guards): there, raising and returning
leave the caller in the same state and `pytest.warns` pins the current behaviour.
Then strengthen the two existing tests so they fail against the current code:
`tests/test_pandas_ext.py:2335::test_attach_survives_a_failing_marimo_tail` and
`tests/test_polars_ext.py:1578::test_polars_attach_survives_a_failing_marimo_tail`. Wrap each in
`warnings.catch_warnings()` with `warnings.simplefilter("error", CNotebookWarning)`, replace the
`pytest.warns(...)` assertion with a `caplog.at_level(logging.WARNING, logger="cnotebook")`
assertion on the same message text, and keep the existing `assert pe._ATTACHED`.
Covering test:
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_pandas_ext.py tests/test_polars_ext.py tests/test_marimo_ext.py tests/test_hooks.py`

**4. Correct the `execute()`-after-`close()` sentence and record the mirroring limitation.**
File: `docs/c3d.rst:398-399`.
Change: replace

```
A command submitted before the widget is on screen is queued and runs when it connects; a
command submitted after ``close()`` comes back already failed rather than queued.
```

with text that states (a) a command submitted before the widget is on screen is queued and runs
when it connects, (b) `execute()` on a closed viewer raises ``CNotebookError`` — matching
`C3D.execute`'s own `:raises:` — and (c) when the same viewer is displayed in more than one cell
the views mirror each other, but command results are pruned once the first view reports them, so a
view still executing an earlier asynchronous command can miss later ones; treat the first view as
authoritative. Keep the paragraph's existing voice and the surrounding sentences.
Covering test:
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py`

**5. Stop autodoc from overriding explicit member lists.**
File: `docs/conf.py:61-67`.
Change: delete the `"members": True,` entry from `autodoc_default_options`. Leave
`member-order`, `special-members`, `undoc-members` and `exclude-members` as they are.
Covering test: rebuild the docs exactly as CI does and confirm the curated list is honoured —

```
uv venv /tmp/cnb_fix/docs-venv
uv pip install --python /tmp/cnb_fix/docs-venv/bin/python -r docs/requirements.txt
/tmp/cnb_fix/docs-venv/bin/sphinx-build -W -b html docs /tmp/cnb_fix/docs-build
grep -o 'MolGrid\.[a-z_]*' /tmp/cnb_fix/docs-build/molgrid.html | sort -u
```

The last command must list only `__init__` plus the eight members named at `docs/molgrid.rst:516`
(it currently lists 18). Remove `/tmp/cnb_fix` afterwards.

**6. Widen the documentation display guard.**
File: `tests/test_docs.py:41`.
Change: `_DISPLAY_BLOCK_SOURCES = ("README.md", "docs/c3d.rst", "docs/molgrid.rst",
"docs/dataframes.rst", "docs/rendering.rst")`. Both new files already comply, so no documentation
edit is needed; if the guard fails, fix the block rather than narrowing the tuple back.
Covering test:
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py`

**7. Write down the display-callback contract.**
Files: `cnotebook/core/context.py:217` (`:param callbacks:`), `cnotebook/core/context.py:415-417`
(the `callbacks` property docstring), and `docs/rendering.rst:215` (the option table row, plus a
sentence in the prose that follows the table).
Change: state that each callback receives a per-render copy of the display, that the copy shares
the caller's underlying molecule, and that a callback must therefore annotate the display (labels,
highlights, colours) and must not mutate the molecule — mutating it would break the non-mutation
guarantee in M05. Keep the table cell short; put the explanation in the prose.
Covering test:
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py tests/test_context.py`
plus the docs rebuild from item 5.

**8. Reject a string as the callbacks value.**
File: `cnotebook/core/context.py:419-423`.
Change: in the `callbacks` setter, reject `str` (and `bytes`) explicitly before the `Iterable`
check, raising `TypeError` with the same wording style as the existing message, so
`ctx.callbacks = "foo"` fails at assignment instead of producing three single-character
"callbacks". Apply the same guard to the constructor branch at `cnotebook/core/context.py:257` so
`CNotebookContext(callbacks="foo")` behaves identically.
Covering test: add one test per entry point to `tests/test_context.py`, then
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_context.py tests/test_config.py`

**9. Add `on_pick` to the closed-viewer documentation.**
Files: `cnotebook/c3d/c3d.py:1249-1267` (the `close()` docstring enumeration) and
`cnotebook/c3d/c3d.py:1284-1291` (`on_pick`'s `:raises:` list).
Change: add `:meth:`on_pick`` to the list of members that raise after `close()`, and add
`:raises CNotebookError: If the viewer has been closed.` to `on_pick`'s docstring. If
`tests/test_c3d.py` has a parametrised closed-viewer table, add `on_pick` to it.
Covering test:
`venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_c3d.py`

**Final gate for the whole wave** (run once, in this order):

```
ruff check cnotebook tests
venv/bin/python -m mypy cnotebook
npm test
venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests
venv/bin/python -m invoke smoke
```

Expected: ruff clean; mypy clean over 34 files; 107 JS tests passing; 1529 Python tests passing
(if `tests/test_browser_smoke.py` fails, re-run it in the foreground before believing it); smoke
reporting `c3d ok version=0.4.0 ... objects=1` and `molgrid ok items=3 cards=3 images=3`.

Not in the fix wave, deliberately: the `_hooks.register()` race (private-API dependency — owner's
call), the stale `docs/_static/c3d-*.html` (notebook regeneration, coupled to the notebook
decisions), the `_marimo_row_id` crash (needs a behaviour change in the polars presentation path),
and every item dispositioned ACCEPT AS RESIDUAL above.

---

### Recommendations

**Publish in the order Task 40 Step 6 already specifies, and verify the middle step.** The
`vendor/3dmol-js-gui` gitlink is the one piece of this release that is broken for everyone except
this machine. After pushing the GUI, run `git ls-remote https://github.com/scott-arne/3dmol-js-gui.git`
and confirm `2bb887bb17d26eb51ec953c62d2c8c3fa159386d` is reachable, then clone cnotebook fresh
with `--recurse-submodules` into a scratch directory and run `npm test` there. That single
end-to-end check validates fix-wave item 1 and the submodule pin together, and it is the only way
to prove the CI `js` job will be green.

**Configure the `openeye-licence` environment before the first push to `release/4.0`.** Fix-wave
item 2 adds the `environment:` key, but the key alone changes nothing until the secret is moved
from repository scope to the environment and the environment gets required reviewers and a
deployment-branch rule. Until then the `python` job will simply queue. That is the safe failure
mode, but it should be a deliberate one.

**Open a 4.1 housekeeping issue with the residual list.** The ACCEPT AS RESIDUAL rows are
individually trivial and collectively a real maintenance signal: delete
`register_pandas_formatters`/`register_polars_formatters`, make `_MAX_COLWIDTH_LOCK` an `RLock`,
fix `highlight_smarts()`'s in-place `OEPrepareDepiction` (the one residual that contradicts M05),
unify the two Jupyter detections on the MRO check, add `__repr__` to both widgets, add the
`set_ui(terminal=)` `DeprecationWarning` with a removal target, point `pyrightconfig.json` at the
project venv, and either enforce E501 or drop `line-length`.

**Record the known limitations in the release notes rather than the reference docs.** Three
behaviours are correct-as-designed but surprising: a depiction column named `_marimo_row_id`
crashes the marimo table; a `C3D` mirrored across cells prunes command results globally (spec D2 as
amended); and the first registration of an import hook can, under a concurrent import in another
thread, miss its target. None belongs in the API reference; all three belong in a "Known
limitations" block in the 4.0.0 release announcement so that a user hitting one can recognise it.

**Decide the notebook questions together.** `display(static=True)` in the committed notebooks and
the 6.57 MB of stored widget state in `c3d.ipynb` pull in opposite directions — static output makes
GitHub render something, stored widget state makes the file enormous. The coherent answer is
probably static output for the display cells *and* stripped widget state, which fixes both the
blank-on-GitHub problem and the repository size. Regenerating `docs/_static/c3d-*.html` is the same
piece of work and should be sequenced with it.

**Keep the `-W error` discipline.** `tests/test_hooks.py` proves the hook layer holds under strict
warnings; fix-wave item 3 extends that to the adapter tails. Consider adding
`"error::cnotebook.core.errors.CNotebookWarning"` to `pyproject.toml`'s `filterwarnings` after the
release, so the property is enforced by default rather than by the tests that remember to ask.

---

### Assessment

**Ready to merge?** With fixes

**Reasoning:** The branch is in genuinely good shape — 1529 Python tests, 107 JavaScript tests,
ruff, mypy, the headless smoke check and the CI docs build all pass, hostile-input escaping holds
through every render path, and the cross-task seams that no per-task review could see (the
Python/JS trait contracts, the three-adapter table plan, the hook layer under strict warnings) check
out on inspection and on probe. Nothing Critical was found. The nine fix-wave items are small and
mechanical, but two of them are not optional before a public release: the `js` CI job cannot pass
without `submodules: true`, and the OpenEye licence should not be reachable from any `release/**`
push. The remaining blocker is not a code defect at all — the pinned `vendor/3dmol-js-gui` commit
is unpublished, so a fresh recursive clone of the tag would fail until Task 40 Step 6 pushes the
GUI.

---

## Fix wave report

All nine items applied in the worktree `/Users/johnss51/Development/python/cnotebook/.claude/worktrees/release-4.0`
on `release/4.0`, from `ac32e51`, as eight commits. No file outside the authorised list was touched.

| Commit | Subject | Items |
| --- | --- | --- |
| `ea6e7a7` | `ci: check out the submodule for the js job and gate the licence behind an environment` | 1, 2 |
| `7abe51c` | `fix: report instead of warn from the marimo attach tails` | 3 |
| `d2d5b6c` | `docs: correct the closed-viewer claim and record the mirroring limitation` | 4 |
| `deddf06` | `docs: let autodoc directives choose their own members` | 5 |
| `5a82ead` | `test: guard the display blocks in dataframes.rst and rendering.rst` | 6 |
| `84082eb` | `docs: write down the display-callback contract` | 7 |
| `30116fa` | `fix: reject a string as the display callbacks value` | 8 |
| `d87ae4d` | `docs: list on_pick among what a closed viewer refuses` | 9 |

Items 7 and 8 both edit `cnotebook/core/context.py`; they were committed separately by staging one
item's hunks at a time, so each commit's tree is self-consistent (the intermediate commit carries
the documentation change with the pre-fix tests, which pass against it).

### 1. CI `js` job checks out the submodule

`.github/workflows/ci.yml`: the `js` job's `- uses: actions/checkout@v4` gained
`with: submodules: true` and the two-line comment explaining that
`tests/js/gui_entry_names.test.js` imports the GUI's own `state.js` while the `build` job
deliberately does not need the gitlink. The `lint`, `build`, `docs` and `python` checkout steps
are unchanged. This only proves the tests still pass locally; the CI behaviour cannot be validated
until `vendor/3dmol-js-gui` is pushed.

```
$ npm test
 Test Files  3 passed (3)
      Tests  107 passed (107)
$ venv/bin/python -c "import yaml,pathlib; yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text()); print('yaml ok')"
yaml ok
```

### 2. Licence-bearing job behind a GitHub environment

`.github/workflows/ci.yml`: `    environment: openeye-licence` inserted immediately after
`    runs-on: ubuntu-latest` in the `python` job only. `CONTRIBUTING.md`: a new
`### OpenEye Licence in CI` subsection under the existing `### OpenEye Toolkits Setup` states that
the `OE_LICENSE` secret must live on the `openeye-licence` environment rather than at repository
scope (a repository secret is readable by every run, including one from a branch any collaborator
with write access can push), that the environment must carry required reviewers and a
deployment-branch rule limited to `master` and `release/*`, and that until it is configured the
licence-bearing job queues for approval instead of running. No workflow YAML is restated there.
The subsection is `###`-level, so the `##`-only table of contents did not need updating.

Covering command: the same YAML parse as item 1 — `yaml ok`.

### 3. The marimo attach tails report instead of warn

`_report` replaces `warn` at `cnotebook/pandas_ext.py:955`, `cnotebook/polars_ext.py:1041` and
`cnotebook/marimo_ext.py:474` (each verified as the marimo-tail site before editing), with a
one-sentence comment at each explaining why. The version guards at `pandas_ext.py:927` and
`polars_ext.py:1011` are untouched. `pandas_ext` and `polars_ext` now import `_report` alongside
`warn`; in `marimo_ext` that site was `warn`'s only use, so the import is
`from cnotebook.core.errors import _report` and ruff stays clean.

`tests/test_pandas_ext.py::test_attach_survives_a_failing_marimo_tail` and
`tests/test_polars_ext.py::test_polars_attach_survives_a_failing_marimo_tail` now take `caplog`,
run the attach inside `warnings.catch_warnings()` with
`warnings.simplefilter("error", CNotebookWarning)`, assert the message text through
`caplog.at_level(logging.WARNING, logger="cnotebook")` in place of `pytest.warns(...)`, and keep
the `_ATTACHED` assertion.

**Pre-fix failing evidence.** The strengthened tests were run once against the unfixed source
before the three-site change:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider \
    tests/test_pandas_ext.py::test_attach_survives_a_failing_marimo_tail \
    tests/test_polars_ext.py::test_polars_attach_survives_a_failing_marimo_tail
...
cnotebook/polars_ext.py:1041: in _attach
    warn(f"cnotebook marimo table integration disabled: {exc}")
...
E       cnotebook.core.errors.CNotebookWarning: cnotebook marimo table integration disabled: marimo exploded
cnotebook/core/errors.py:25: CNotebookWarning
=========================== short test summary info ============================
FAILED tests/test_pandas_ext.py::test_attach_survives_a_failing_marimo_tail
FAILED tests/test_polars_ext.py::test_polars_attach_survives_a_failing_marimo_tail
2 failed in 10.88s
```

The failure is the promoted `CNotebookWarning` escaping `_attach()` before `_ATTACHED = True`,
exactly the invariant the comment above the handler claims. After the source fix:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_pandas_ext.py tests/test_polars_ext.py tests/test_marimo_ext.py tests/test_hooks.py
407 passed in 14.88s
```

### 4. `docs/c3d.rst` closed-viewer sentence and the mirroring limitation

The two-sentence paragraph at `docs/c3d.rst:398-399` now says that a command submitted before the
widget is on screen is queued and runs when it connects, that `execute()` on a closed viewer raises
``CNotebookError`` rather than returning a handle (matching `C3D.execute`'s own `:raises:`), and
that when the same viewer is displayed in more than one cell the views mirror each other but a
command result is pruned once the first view reports it, so a view still working through an earlier
asynchronous command can miss later ones — treat the first view as authoritative. The paragraph's
voice and its neighbouring sentences are unchanged.

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py
6 passed in 0.11s
```

### 5. `docs/conf.py` no longer overrides explicit member lists

**The pre-check the controller asked for.** `grep -rnE "^\s*\.\. auto[a-z]+::" docs --include="*.rst"`
finds 14 autodoc directives, not the two the Issues section reports: `docs/api/c3d.rst:11,19`,
`docs/api/cnotebook.rst:4`, `docs/api/context.rst:4`, `docs/api/core.rst:16,27,37,49`,
`docs/api/molgrid.rst:4`, `docs/api/pandas_ext.rst:4`, `docs/api/polars_ext.rst:4`,
`docs/api/render.rst:4`, `docs/molgrid.rst:515` and `docs/molgrid.rst:522`. Thirteen of the
fourteen already carry their own `:members:`; the fourteenth is an `autofunction`, which has no
members. **No `:members:` option had to be added anywhere**, so the commit deletes the
`"members": True,` entry only (replaced by a comment saying why there is no default) and leaves
`member-order`, `special-members`, `undoc-members` and `exclude-members` alone.

**Docs-count evidence.** Both builds ran in the throwaway environment at `/tmp/cnb_fix/docs-venv`
(`uv venv`, `uv pip install --python /tmp/cnb_fix/docs-venv/bin/python -r docs/requirements.txt`,
`/tmp/cnb_fix/docs-venv/bin/python -m sphinx -W -b html docs <out>`), both reporting
`build succeeded.` with zero warnings under `-W`.

| Page | Task 38 baseline | Build before the change | Build after the change |
| --- | --- | --- | --- |
| `api/core.html` | 83 | 83 | 83 |
| `api/cnotebook.html` | 63 | 63 | 63 |
| `api/c3d.html` | 45 | 45 | 45 |
| `api/polars_ext.html` | 42 | 42 | 42 |
| `api/context.html` | 40 | 40 | 40 |
| `api/pandas_ext.html` | 36 | 36 | 36 |
| `api/render.html` | 25 | 25 | 25 |
| `api/molgrid.html` | 20 | 20 | 20 |

Not one count fell, so the default was load-bearing for no page and nothing needed an explicit
option added.

On `molgrid.html` the curated list is now honoured. Note that the review's suggested check,
`grep -o 'MolGrid\.[a-z_]*' ... | sort -u`, still prints 18 names after the fix, because it also
matches the prose cross-references on that narrative page — `MolGrid.render_item`, for instance,
now appears only as `href="api/molgrid.html#cnotebook.grid.MolGrid.render_item"`, a link to the API
page, not as a definition. The check that distinguishes them is the rendered signature list:

```
$ grep -o 'class="py [a-z]*"' /tmp/cnb_fix/docs-build-baseline/molgrid.html | sort | uniq -c
   1 class="py class"
   1 class="py function"
  16 class="py method"
   2 class="py property"
$ grep -o 'class="py [a-z]*"' /tmp/cnb_fix/docs-build/molgrid.html | sort | uniq -c
   1 class="py class"
   1 class="py function"
   9 class="py method"
```

The page went from 20 documented objects to 11, and the names rendered are exactly the eight
curated at `docs/molgrid.rst:516` (`display`, `to_html`, `save`, `get_selection`,
`get_selection_indices`, `selection_frame`, `set_render_options`, `close`) plus `__init__`, the
`MolGrid` class itself and the module-level `molgrid` function. The nine that disappeared —
`cluster_labels`, `get_marimo_selection`, `items`, `render_indices`, `render_item`,
`search_smarts`, `selection`, `widget`, `widget_config` — are the ones the default was forcing in.
`/tmp/cnb_fix` was removed afterwards.

### 6. The documentation display guard covers all five sources

`tests/test_docs.py:41`: `_DISPLAY_BLOCK_SOURCES` is now
`("README.md", "docs/c3d.rst", "docs/molgrid.rst", "docs/dataframes.rst", "docs/rendering.rst")`,
written across five lines for readability. The guard passed immediately, so no documentation block
needed fixing and the tuple was not narrowed.

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py
6 passed in 0.06s
```

### 7. The display-callback contract is written down

`cnotebook/core/context.py`: the `:param callbacks:` entry in the constructor docstring and a new
docstring on the `callbacks` property (it had none) both state that each callback receives a
per-render copy of the display, that the copy shares the caller's underlying molecule, and that a
callback must therefore annotate the display (labels, highlights, colours) and must not mutate the
molecule, because mutating it breaks the M05 guarantee. `docs/rendering.rst`: the `callbacks` option
row now reads "Callbacks applied to a per-render copy of the OE2DMolDisplay; annotate, never
mutate." across two grid-table lines, and a short paragraph after the table carries the
explanation. The grid table's column widths were preserved exactly; the `-W` Sphinx build in item 5
confirms the table still parses.

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py tests/test_context.py
90 passed in 0.08s
```

### 8. A string is rejected as the callbacks value

`cnotebook/core/context.py`: the `callbacks` setter rejects `str` and `bytes` before the `Iterable`
check with `TypeError("callbacks must be an iterable of callables (got str)")`, in the existing
message style; the constructor gains a matching branch before its own `Iterable` branch, raising
the constructor's existing `Invalid type for display callbacks: str` wording. Each entry point has
a new test in `tests/test_context.py` — `test_constructor_rejects_a_string_of_callbacks` and
`test_setter_rejects_a_string_of_callbacks`, the latter also asserting the context is left
untouched.

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_context.py tests/test_config.py
114 passed in 1.50s
```

### 9. `on_pick` in the closed-viewer documentation

`cnotebook/c3d/c3d.py`: `close()`'s enumeration of what raises afterwards now includes
:meth:`on_pick` (the paragraph was reflowed, not rewritten), and `on_pick`'s docstring gains
`:raises CNotebookError: If the viewer has been closed.`. `tests/test_c3d.py` has a closed-viewer
table — the `refused` list of callables in
`test_a_closed_viewer_refuses_what_needs_the_front_end` — and `on_pick` was added to it, so the
documented behaviour is now exercised.

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_c3d.py
184 passed in 8.58s
```

### Whole-wave gate

Run once at the end, on the final tree, in this order:

```
$ ruff check cnotebook tests
All checks passed!

$ mypy cnotebook
Success: no issues found in 34 source files

$ npm test
 Test Files  3 passed (3)
      Tests  107 passed (107)

$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests
1531 passed in 45.50s

$ venv/bin/python -m invoke smoke
CNOTEBOOK_SMOKE c3d ok version=0.4.0 members=execute,getView,setView,getState,getSelection,pngDataUrl,on objects=1
CNOTEBOOK_SMOKE molgrid ok items=3 cards=3 images=3

$ venv/bin/python -c "import yaml,pathlib; yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text()); print('yaml ok')"
yaml ok
```

1531 = the expected 1529 plus the two new `tests/test_context.py` cases; the two strengthened
marimo-tail tests replaced existing ones, so they add no count. `tests/test_browser_smoke.py`
passed in this foreground run, so the background-only Chromium mach-port failure recorded above did
not recur. The docs build is item 5's, run twice under `-W` with zero warnings.

### Not done, deliberately

Everything dispositioned ACCEPT AS RESIDUAL or USER DECISION above is untouched, including the
`_hooks.register()` race, the stale `docs/_static/c3d-*.html`, the `_marimo_row_id` crash and the
unpublished `vendor/3dmol-js-gui` gitlink. The `openeye-licence` environment itself still has to be
created and the `OE_LICENSE` secret moved onto it by the repository owner; item 2 adds the
workflow key and the instructions, not the protection.

## Codex-gate fix wave report

Round-1 findings of the Codex gate's whole-branch review, fixed on `release/4.0` from `d87ae4d`.
Two commits, each staging only its own files:

- `d332a64` fix: validate configured callbacks once and require callables
- `49e1266` docs: regenerate the embedded C3D viewer documents from the 0.4.0 bundle

### 1. `configure()` consumed a generator of callbacks and admitted non-callables

`cnotebook/config.py`: `configure()` validates each render option by assigning it to a probe
`CNotebookContext`, but it then applied the *original* object to the real context. A generator is
spent by the probe's assignment, so `configure(callbacks=(x for x in [fn]))` reported success and
installed nothing. The probe's own reading of the option is now what gets applied
(`validated_render[key] = getattr(probe, key)`), and the `getattr` moved out of the `try` so a
failing read is not reported as a failed assignment.

Checked every other render option for the same distinction: with a probe context,
`getattr(probe, key) is value` holds for `width`, `height`, `min_width`, `min_height`,
`max_width`, `max_height`, `structure_scale`, `auto_scale`, `atom_label_font_scale`,
`title_font_scale`, `image_format`, `bond_width_scaling`, `title`, `max_heavy_atoms` and
`device_pixel_ratio` — each setter stores the object it is handed. `callbacks` is the only option
whose round trip changes anything (any iterable becomes a materialised tuple), so it is the only
one the old code could get wrong. `_render_section()` (the TOML path) still keeps the raw value; it
rejects `render.callbacks` outright and TOML cannot express a one-shot iterable, so the
distinction cannot arise there.

`cnotebook/core/context.py`: the `callbacks` setter materialises the iterable once and rejects any
element that is not callable with `TypeError`, after the existing `str`/`bytes` guard
(`callbacks must be an iterable of callables (got NoneType at index 0)`). The constructor does not
delegate to the setter — it builds the `DeferredValue` directly, and delegating would change what
`reset()` restores — so it carries the same per-element guard in its own message style
(`Invalid type for display callback at index 0: NoneType`).

Tests: `tests/test_config.py` gains `test_configure_materialises_a_generator_of_callbacks` (a
generator of one function ends up on the global context and in `cfg.render`) and
`test_configure_rejects_non_callable_callbacks` (`configure(callbacks=[None])` raises `ValueError`
and leaves the global context's callbacks untouched); both use the existing `fresh_config` fixture,
which snapshots and restores the global config and every render option.
`tests/test_context.py` gains `test_setter_rejects_non_callable_callbacks`,
`test_constructor_rejects_non_callable_callbacks` (both `[None]` and `[1, fn]`) and
`test_setter_materialises_a_generator_of_callbacks`.

Pre-fix evidence, the four new cases run against the unfixed tree:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_config.py tests/test_context.py
FAILED tests/test_config.py::test_configure_materialises_a_generator_of_callbacks
FAILED tests/test_config.py::test_configure_rejects_non_callable_callbacks
FAILED tests/test_context.py::TestCNotebookContextEdgeCases::test_setter_rejects_non_callable_callbacks
FAILED tests/test_context.py::TestCNotebookContextEdgeCases::test_constructor_rejects_non_callable_callbacks
4 failed, 115 passed in 1.39s
```

with `assert () == (<function ...dummy_callback>,)` for the generator case and
`Failed: DID NOT RAISE` for the other three. `test_setter_materialises_a_generator_of_callbacks`
passed before the fix — the setter already called `list()` — and is kept as a regression guard.

### 2. The 4.0 documentation embedded pre-4.0 viewer documents

`docs/_static/c3d-benzene.html`, `c3d-two-mols.html`, `c3d-design-unit.html` and `c3d-full-ui.html`
were last generated at 3.1.0 and carried a GUI bundle with no `window.c3d` host API, so
`docs/c3d.rst` and `docs/rendering.rst` demonstrated a viewer this release does not install.

They were regenerated by executing a scratch copy of `examples/examples-from-docs/c3d.ipynb` with
`update_docs = True`. The committed notebook was not modified: its JSON was copied to
`/tmp/cnb_fix2/c3d_regen.ipynb`, the flag flipped in the copy, and the copy executed with nbclient
through a temporary kernelspec at `/tmp/cnb_fix2/jupyter/kernels/cnb-release/kernel.json` whose
`argv` runs the worktree's `venv/bin/python -m ipykernel_launcher` and whose `env` sets
`PYTHONPATH` to the worktree (`JUPYTER_PATH` set in `os.environ` before importing jupyter). The
client was given `resources={"metadata": {"path": "<worktree>/examples/examples-from-docs"}}`, so
the notebook's relative `../../docs/_static` resolved into the worktree. A probe cell confirmed the
kernel imported the worktree package:
`CNOTEBOOK /Users/johnss51/.../worktrees/release-4.0/cnotebook/__init__.py`. The executed copy was
discarded and `/tmp/cnb_fix2` removed.

`git status --short` after the run showed exactly the four `docs/_static/c3d-*.html` files as
modified (the notebook and everything else untouched). Each regenerated file contains `window.c3d`
and the bundle's version string (`kf="0.4.0"`, one occurrence per file).

| file | before | after |
| --- | --- | --- |
| `docs/_static/c3d-benzene.html` | 742,237 | 756,681 |
| `docs/_static/c3d-two-mols.html` | 755,256 | 769,701 |
| `docs/_static/c3d-design-unit.html` | 1,755,390 | 1,769,949 |
| `docs/_static/c3d-full-ui.html` | 1,755,387 | 1,769,946 |

Guard test: `tests/test_docs.py::test_embedded_c3d_documents_ship_the_current_viewer` reads the
version out of `cnotebook/core/static/3dmol-gui.js` and asserts every `docs/_static/c3d-*.html`
embeds that exact version and the `window.c3d` host API. The version is not hard-coded: the helper
first looks for a literal `version: "x.y.z"`, and falls back to resolving the identifier the
minified host API object points at (`{version:kf}` then `kf="0.4.0"`), so a rebuilt or renamed
bundle still resolves.

Pre-fix evidence, the guard run against the old artifacts before regenerating:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py
E           AssertionError: c3d-benzene.html: no window.c3d host API
FAILED tests/test_docs.py::test_embedded_c3d_documents_ship_the_current_viewer
1 failed, 6 passed in 0.14s
```

### Covering commands

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_config.py tests/test_context.py
119 passed in 1.77s

$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py
7 passed in 0.06s
```

### Whole-wave gate

Run once, in this order, on the final tree:

```
$ ruff check cnotebook tests
All checks passed!

$ mypy cnotebook
Success: no issues found in 34 source files

$ npm test
 Test Files  3 passed (3)
      Tests  107 passed (107)

$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests
1537 passed in 41.75s

$ venv/bin/python -m invoke smoke
CNOTEBOOK_SMOKE c3d ok version=0.4.0 members=execute,getView,setView,getState,getSelection,pngDataUrl,on objects=1
CNOTEBOOK_SMOKE molgrid ok items=3 cards=3 images=3
removed temporary artifacts: /var/folders/dk/nb_vhq1s6xggs22mtl34dc2m0000gp/T/cnotebook-smoke-6ezeeomw
```

1537 = the expected 1531 plus the six new cases (two in `tests/test_config.py`, three in
`tests/test_context.py`, one in `tests/test_docs.py`).
