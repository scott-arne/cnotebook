# 2026-12-17: OpenEye fingerprint aligner fails on most egfr rows

With the default fingerprint method, OpenEye `align_depictions` leaves 4 of the 5 egfr example rows unaligned. This also happens at master, so it predates the backlog branch. The docs now use `method="mcss"`. Decide whether the fingerprint aligner should do better on these molecules or whether the docs should say when to prefer MCSS.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 20

# 2026-12-17: rdpandas test_parity_names fails against oepandas 3.4.1

The rdpandas name-inventory parity test fails because oepandas 3.4.1 exports `FingerprintDtype`, which rdpandas has no counterpart for. The fix belongs in the rdpandas repository: add the counterpart or list the name as a known difference.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 21

# 2026-12-17: RDKit Depiction.render draws twice

The RDKit engine's `Depiction.render` still draws the molecule twice (once to measure, once to output). Task 9 narrowed the spec's removal of the double draw; the docstring states the limit. Removing it is a performance change only.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 9

# 2026-12-17: RDKit auto-scale fit can stop a pixel short

The secant fit for RDKit auto scale can still stop 1 px short of the room after four iterations, for example ethanol (CCO) in a 135 px room (150 px wide) or at 60x60.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 6

# 2026-12-17: Highlighter and warning edge cases

- `helpers.py` `_warn_rejected` adds a stack frame, so `warn_once(stacklevel=2)` points one frame shallower than intended.
- A configured but unavailable default engine makes `create_structure_highlighter` defer SMARTS validation even when another installed engine could validate it (helpers.py, mandated by the plan).
- The private `_compiled` keyword shows in the public `create_structure_highlighter` signature in `help()` and autodoc.
- `warn_once` re-entered from a `showwarning` hook under the "always" filter recurses until `RecursionError`, although the errors.py comment says hooks are supported.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Tasks 4 and 5

# 2026-12-17: Engine protocol and align module exports

- `display_style` is still a member of the runtime-checkable `Engine` protocol, so `isinstance(engine, Engine)` fails for an engine without it. cnotebook never calls `isinstance` on `Engine`.
- Reading `cnotebook.align.__all__` (help(), autodoc, IPython completion) calls `get_engine("openeye")`, which imports OpenEye when it is installed.
- `align.__all__` is no longer static, so pyright and jedi infer that the star import exports every public name.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Tasks 4 and 5

# 2026-12-17: Small code tidy-ups

- `core/depiction.py` around line 302: the local `placeholder` holds a Style, and `num_atoms` is called twice.
- `Style(...)` accepts a non-mapping per-engine `engine_overrides` value (`derive` still raises `ValueError`).
- `OEFingerprintAligner` keeps the last rejected molecule and fingerprint in `_validated` until the next validate.
- RDKit `fingerprint_overlap` (fingerprints.py around line 448) allocates an unused bit-info map for the reference.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Tasks 3, 8 and 9

# 2026-12-17: Test gaps and test robustness

- The "columns" part of old entry 66 (an RDKit design-unit column) has no test.
- The parity coverage invariant's OpenEye `"<line "` branch has no test.
- `tests/test_parity_gallery.py` needs OpenEye, so PR rows skip it, and it does not exercise the guarded `index.html` write in `main`, only `_writes_index`.
- `test_align.py` and `test_core_render_engine.py` assign `None` to guarded cnotebook imports on `ImportError`, so a real import break shows as a `NoneType` failure.
- `test_polars_ext.py` per-test marks after line 1231 are inert while the module-level oepolars `pytestmark` stays, so the RDKit-only CI job gains nothing there.
- `test_frames_providers.py` around line 405: the None-row check is a disjunction (`is None or isna`), and `importorskip` is repeated in the test and its helper.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Tasks 11, 12, 13, 14 and 16

# 2026-12-17: Docs screenshot and snippet tooling limits

- The capture manifest's numeric action check (`_is_action`) accepts `inf`, while the capture script requires `Number.isFinite`. Fix with `math.isfinite` and a `[["wait", inf]]` rejection test.
- The capture script writes straight to the committed PNG, so a timeout kill can leave it truncated. Capture to a temporary sibling and replace it atomically.
- The snippet comparator skips pages without RDKit-visible code rather than pages without any code block (only index.rst is skipped today), and it matches lines page-wide in order, so a function's lines can match across unrelated snippets.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 17

# 2026-12-17: Regenerated dataframes.rst tables differ in shape

The two OpenEye fingerprint similarity tables regenerated in docs/dataframes.rst use the current renderer's HTML (a polars dtype row, no pandas min-width), unlike the older inline outputs on the same page, and the doc code does not set `image_format="svg"`.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 20

# 2026-12-17: read_sdf keeps a partly present equal Title tag

In rdpandas and rdpolars, a `Title` SD tag that is present and equal to the title on some records but missing on others is not treated as redundant, so it is still renamed with a warning. This is conservative.

Source: [docs/hyperpowers/specs/2026-12-16-backlog-design.md](docs/hyperpowers/specs/2026-12-16-backlog-design.md), docs/hyperpowers/plans/2026-12-16-backlog.md, Task 21
