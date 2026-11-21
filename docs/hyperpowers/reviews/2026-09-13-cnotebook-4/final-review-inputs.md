# Final whole-branch review inputs (cnotebook 4.0, branch release/4.0)

Merge base: `aec6c821336d23fc0d500ad9d4da982af4712547` (`git merge-base master HEAD`); 111 commits on the branch before Task 40's release commit. HEAD: `49e1266`: the Task 40 release commit 5dd7829, the D40 correction ac32e51, the final-review fix wave ea6e7a7..d87ae4d (eight commits) and the Codex-gate fix wave d332a64..49e1266 (two commits).

Plan: `/Users/johnss51/Development/python/cnotebook/docs/hyperpowers/plans/2026-09-09-cnotebook-4-implementation.md` (gitignored, main checkout). Spec: `/Users/johnss51/Development/python/cnotebook/docs/hyperpowers/specs/2026-09-08-cnotebook-4-design.md` (amended during execution: pandas floor 2.2.2, F4 pandas exception and push-only licence gating). Global constraints: `global-constraints.md` in this directory (pandas floor amended 2026-09-12).

Branch review package: `review-aec6c82..49e1266.diff` (25 MB, 113 commits, mostly notebook JSON) with the code-only companion `review-aec6c82..49e1266.code.diff` (1.4 MB; no notebooks, static bundles, vendor, package-lock or docs/_static), `final-branch-commits.txt` and `final-branch-stat-no-notebooks.txt`; the readable companion for the examples is `review-a1381ed..7722f07.cells.diff`.

Ledgers for the reviewer: `progress.md` (the whole run), `deferred-minors.md` (every deferred/residual line, 89 entries with line numbers into `progress.md`), `blocked-at-cap.md` (the 17 BLOCKED-at-cap lines). No task skipped its per-task Codex gate, so there is no `tier-skips.md`.

## Open items the final review must triage

BLOCKED at cap (user decisions outstanding; each has a recorded recommended fix): Tasks 4, 5, 8, 9, 11, 34, 37, plus the round-2 residue recorded for Tasks 13, 14, 18, 21, 27, 30 (see `blocked-at-cap.md` and the task gate ledgers under `/Users/johnss51/.cache/hyperpowers/codex-review/80421c20e69dd8a71aac6d0ccc2beed863b7f122/`).

Candidate fix-wave items already identified by the per-task reviews (one fix subagent carries the complete list after the final reviewer has triaged):

- Task 34 (`cnotebook/_hooks.py`): `register()` checks `sys.modules` before installing the finder, so a concurrent import whose meta-path walk began first is never wrapped; hold `importlib._bootstrap._get_module_lock(name)` around install plus re-check, with the deterministic parked-import regression; also the adapter-tail `warn()` calls (`pandas_ext.py:958`, `polars_ext.py:1043`, `marimo_ext.py:474`) that still raise under `-W error` and leave `_ATTACHED` False; the `_WrappedLoader.__init__` docstring overstating what changed; the `hookcircular` test comment assuming the finder is installed.
- Task 37 (`.github/workflows/ci.yml`): put the `python` job behind a GitHub environment (`environment: openeye-licence`) and add a CONTRIBUTING note on scoping `OE_LICENSE` to that environment with required reviewers and a deployment-branch rule; `oepolars 0.4.0` must be published before the matrix can run (Task 40 Step 6 order).
- Docs: `docs/c3d.rst:398-399` wrongly says `execute()` after `close()` returns a failed handle (it raises `CNotebookError`); the tracked `docs/_static/c3d-*.html` predate the 0.4.0 GUI bundle (regenerate with `update_docs = True` in `examples/examples-from-docs/c3d.ipynb`, then flip it back); `autodoc_default_options["members"] = True` overrides explicit `:members:` lists (molgrid.rst renders all 18 members); the display guard in `tests/test_docs.py` does not cover `docs/dataframes.rst` and `docs/rendering.rst`.
- Widgets: the `text/plain` fallback of `MolGridWidget`/`C3DWidget` is a memory-address repr (add a `__repr__`); `set_ui(terminal=...)` is aliased without a `DeprecationWarning`; `pandas_ext.py:436` and `polars_ext.py:1069` reach `display_formatter.formatters` without the `None` guard (`polars_ext.py:1069` also carries a bare pyright ignore).
- Lint/type: E501 is not in ruff's default set so `line-length = 120` is not enforced (15 lines exceed it); `invoke check` runs the PATH mypy rather than the project interpreter's; `pyrightconfig.json` points at the micromamba `main` env; the `examples/**` per-file-ignores are dead configuration; two polars registration tests do not discriminate; the shims lack `__all__`.
- Task 33 residuals: the bare `\berrors?\b` console signature; multi-line console messages judged on the first line; the C3D object count witnesses entries not atoms.

## User decisions outstanding (not for the fix wave)

1. Whether the committed example notebooks should switch selected display cells to `display(static=True)` so static renderers show content (today the MolGrid and C3D notebooks are nearly blank on GitHub).
2. Whether `examples/examples-from-docs/c3d.ipynb` should keep its 6.57 MB of stored widget state.
3. Which BLOCKED-at-cap fixes to authorise (recommended: take Task 34's race and Task 37's environment in the final fix wave).
4. Task 40 Step 6: each merge, tag, push and publish command, one by one, in the order oepolars, 3dmol-js-gui, cnotebook.

## Final Codex gate mechanics

`review-dossier --gate final --out <GATE_DIR> --doc <spec> --doc <plan> --adjudications <spec-gate ledger run-QPUx2BNX> --adjudications <this file> --adjudications deferred-minors.md --adjudications blocked-at-cap.md --test-evidence <task-40-report.md> --base aec6c82 --head <HEAD> <worktree>`; lens prompt per `recipe-code.md` "Final whole-branch code" (branch review package, plan, minor findings ledger, no tier-skip file); `gate-round <GATE_DIR> --ceiling 3 --gate final` (the final gate has its own ceiling: code-gate backstop 3 rounds). After any Codex-triggered final fix, re-run the final code-reviewer before re-running the gate. Then `hyperpowers:finishing-a-development-branch`, delete this workspace, remove the stray `.venv/` from the worktree.
