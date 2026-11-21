### Finding Verdicts

**1. `configure()` consumed a generator of callbacks and admitted non-callables — ADDRESSED**

The probe's own reading of the option is now what gets applied, and the read sits outside the
`try` so a failing getter is not misreported as a failed assignment
(`cnotebook/config.py:226-233`, `validated_render[key] = getattr(probe, key)`). The per-element
guard exists on both write paths: the setter materialises once and rejects non-callables
(`cnotebook/core/context.py:451-460`), and the constructor carries the same guard in its own
message style rather than delegating (`cnotebook/core/context.py:266-276`) — correctly, because
`DeferredValue.__init__` captures `_initial_value` (`cnotebook/core/context.py:114-116`), so
delegating to the setter would change what `reset()` restores.

Tests, run once as instructed from the worktree:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_config.py tests/test_context.py
119 passed in 3.21s
```

My own probes (one process, from the worktree cwd; `cnotebook.__file__` confirmed as
`.../worktrees/release-4.0/cnotebook/__init__.py`):

- `configure(callbacks=(c for c in [cb]))` → `cnotebook_context.get().callbacks == (cb,)` and
  `get_config().render["callbacks"] == (cb,)`. A following `apply_render_defaults()` — the only
  consumer of `cfg.render` (`cnotebook/config.py:181-185`) — re-applies it and the global context
  still holds `(cb,)`.
- `configure(callbacks=[None])` → `ValueError: Cannot set render option 'callbacks' to [None]:
  callbacks must be an iterable of callables (got NoneType at index 0)`; the global context's
  callbacks and `cfg.render` are both unchanged. `configure(callbacks=[cb, None])` reports
  `at index 1`.
- Atomicity holds: `configure(width=321.0, callbacks=[None])` raises, leaves `ctx.width`
  untouched and never writes `"width"` into `cfg.render`.
- `CNotebookContext(callbacks=[None])` and `create_local_context(callbacks=[None])` both raise
  `TypeError: Invalid type for display callback at index 0: NoneType`.
- A generator through the constructor and through the setter reads back `(cb,)` on every access.
- The global configuration was restored afterwards (`ctx.callbacks` back to `()`,
  `cfg.render` restored to its original mapping, both asserted); `git status --short` is empty and
  HEAD is still `49e1266`.

Two collateral checks the fix depends on. First, the `getattr` swap is a no-op for everything but
`callbacks`: setting a sample on a probe and reading it back gives `read is value` for all fifteen
other render options, and `list -> tuple` only for `callbacks`. Second, the constructor's new
branch cannot shadow the deferral branch — `isinstance(DEFERRED, Iterable)` is `False`, and
`create_local_context()` still defers (it follows a callback added to the global context and
returns to `()` after `reset_callbacks()`).

Regression coverage is real and non-leaking: the new cases live at `tests/test_config.py:339,357`
and `tests/test_context.py:534,548,559`, and the `fresh_config` fixture
(`tests/test_config.py:18-38`) snapshots every render option — keeping a list copy for
`callbacks` — and restores them after the test.

**2. The four `docs/_static/c3d-*.html` documents predated the 0.4.0 GUI bundle — ADDRESSED**

Scope is exactly as claimed. `git diff --stat d87ae4d 49e1266` touches nine files, and restricted
to the documentation trees (`git diff --stat d87ae4d 49e1266 -- examples/ docs/`) it is the four
viewer documents and nothing else (44 insertions, 44 deletions). `docs/_static` holds exactly four
`c3d-*.html` files, so none was missed. The committed notebook is byte-identical: the blob for
`examples/examples-from-docs/c3d.ipynb` is `3bcfbcbe4830f00c7b7f7da4dd34a3062474a23e` at both
`d87ae4d` and `49e1266`. Each commit staged only its own files (`d332a64`: the two modules plus
`tests/test_config.py` and `tests/test_context.py`; `49e1266`: the four documents plus
`tests/test_docs.py`).

`git show 49e1266:docs/_static/c3d-benzene.html | grep -c "window.c3d"` is `1`, and each of the
four documents contains exactly one `window.c3d` and exactly one `0.4.0`. The version match is not
coincidental: the sole occurrence sits inside the bundle's own constant,
`const kf="0.4.0",Lf={version:kf}` — the very identifier the guard test's fallback resolves. The
bundle resolves to `0.4.0` through that indirect path (no literal `version: "x.y.z"` exists in the
minified file, and its only two `version:` sites are `Lf={version:kf}` and `H={version:Lf.version`).

Stronger than the brief asked: I split each document into its parts and compared them with the
shipped assets. In all four, the `<style>` body equals `cnotebook/core/static/3dmol-gui.css`, the
first script equals `cnotebook/core/static/3Dmol-min.js`, and the module script equals
`cnotebook/core/static/3dmol-gui.js`, byte-for-byte. The documents therefore embed the exact assets
this release installs. The changed lines per file are 7 (the CSS), 24 (the `window.__C3D_INIT__`
payload) and 27-37 (the GUI module); line 13 (the 3Dmol library) and the body markup are untouched,
and the per-document `#app` sizing rule is unchanged (800x300, 800x600, 800x800, 800x500), so the
`.. iframe::` framing at `docs/c3d.rst:30,74,101,268` and `docs/rendering.rst:129` still fits.

The regeneration preserved the demos: comparing the parsed payloads at `d87ae4d` and `49e1266`,
`background`, `operations`, `orient`, `theme`, `ui` and `zoomTo` are identical in all four files,
and the molecules keep their names, formats and data sizes. The only payload differences are a new
per-molecule `frames` key, compact JSON separators, a fresh OEChem timestamp, and the design-unit
PDB now leading with `HEADER` instead of `COMPND` — all consequences of running the current code,
not content loss.

The guard test bites on the old artifacts (`git show d87ae4d:docs/_static/c3d-benzene.html` has
zero `window.c3d` and zero `0.4.0`) and passes on the new ones:

```
$ venv/bin/python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_docs.py
7 passed in 0.57s
```

### New Breakage in the Fix Diff

No Critical. No Important. Three Minors, none blocking:

- **Minor** `cnotebook/config.py:233` — `cfg.render["callbacks"]` now holds a tuple (the probe
  getter's type) instead of the object the caller passed. `Config.render` is a public dataclass
  field, so a caller reading it back gets an immutable sequence where a list used to arrive. I
  verified the only in-tree consumer (`apply_render_defaults`, `cnotebook/config.py:181-185`)
  round-trips a tuple correctly, and the new test asserts through `tuple(...)`, so nothing breaks
  today; it is a deliberate normalisation worth knowing about.
- **Minor** `cnotebook/core/context.py:266-276` — the constructor gains a new `TypeError` path, but
  its docstring (`cnotebook/core/context.py:195-229`) still carries no `:raises:` entry at all.
  Consistent with the pre-existing, equally undocumented `str`/`bytes` guard, so this is a
  documentation gap the commit widened rather than one it created.
- **Minor** `tests/test_docs.py:117-149` — the guard leans on two heuristics. Its first regex
  scans the whole minified bundle for any `version: "x.y.z"`, so a future bundle that inlines a
  third-party version literal ahead of the host API's would resolve the wrong string; and the
  document assertion is a bare substring test over a 750 KB file, so a version that also appeared
  elsewhere in the payload could let a stale document pass. Neither is true of the current bundle
  (exactly one `0.4.0` per document, inside the bundle constant), and a tighter assertion would
  anchor on `{version:<ident>}` plus the identifier's assignment.

### Out-of-Scope Observations

- The invariant this wave establishes — every element of `_callbacks` is callable — still has one
  door open. `CNotebookContext.add_callback` (`cnotebook/core/context.py:504-513`) appends without
  a `callable()` check: with the fix in place, `ctx.callbacks = [None]` raises but
  `ctx.add_callback(None)` succeeds and leaves `ctx.callbacks == (None,)`, which is exactly the
  late "`'NoneType' object is not callable`" failure inside a render that Codex's finding named.
  It matters because two user-facing paths funnel caller-supplied callbacks through it one element
  at a time: `cnotebook/pandas_ext.py:246-249` and `cnotebook/polars_ext.py:310-313`
  (`cnotebook/core/columnops.py:239-240` only forwards internally built highlighters, so it is
  safe). This is outside `d87ae4d..49e1266` and outside the Codex finding as written, so it does
  not change the ADDRESSED verdict above; a one-line guard in `add_callback` would close it.
- The regenerated documents are not byte-reproducible: the embedded molecule data carries an
  OEChem timestamp (`-OEChem-09132617053D`), so any future regeneration rewrites ~58 KB across the
  four tracked artifacts even when the bundle has not changed. A pre-existing property of the
  generator, not of this wave.
- No changelog work is owed. `CHANGELOG.md` already records "3dmol-js-gui updated to 0.4.0" under
  4.0.0's Changed section, and `configure()` is itself new in 4.0, so both fixes are corrections to
  unreleased behaviour.

### Verdict

Both Codex findings are fixed at the level they were raised, with regression tests that fail on the
pre-fix tree, and the fix diff introduces no Critical or Important defect. The documentation
artifacts are now provably the ones this release installs, which is a stronger guarantee than the
finding asked for. Nothing I found here touches the earlier whole-branch assessment.

**Whole-branch verdict after the Codex-gate wave:** unchanged: Ready to merge with the user's Step 6 preconditions
