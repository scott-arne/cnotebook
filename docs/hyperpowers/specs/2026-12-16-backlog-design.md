# Backlog cleanup: design

## Goal

Resolve every entry in `BACKLOG.md` (123 entries, written 2026-12-13 to 2026-12-15). Each one is fixed, tested, documented, or closed by a decision recorded below. Each task deletes the entries it resolves, so the file is empty once the plan is done.

## Current state

A read-only triage on 2026-12-16, against master at 193785d, checked every entry against the code:

| Verdict | Count | Meaning |
|---|---|---|
| FIXED or OBSOLETE | 15 | Already true in the code; delete the entry |
| PARTLY | 20 | Some of it fixed; the remainder is the work |
| OPEN | 88 | Still true as written |

Entries are numbered by their order in `BACKLOG.md` (entry *n*'s heading is on line 1 + 6(*n* - 1) as of 193785d). Each entry is named here by number and title. A task finds the entry by its exact title, not its line, because the line numbers shift as entries are deleted.

Assumption: each triage verdict is correct. Validate by re-reading the entry and the code it names at the start of the task that owns it. An entry that turns out already fixed is deleted with a one-line note in the commit message. An entry that turns out bigger than its stage allows goes to the user before the task continues.

## Global rules

- Each task deletes, in its own commit, the `BACKLOG.md` entries it resolves (the `# <date>: <title>` heading and its body). A PARTLY entry is deleted only once its remainder is done.
- Every behaviour change gets a failing test first (TDD). Test-only and docs-only entries need no new code test.
- User-visible changes get a line under a new `## [Unreleased]` heading in `CHANGELOG.md`, in the existing Added, Changed and Fixed subsections.
- The tree must pass CI's pinned linters before each commit: `ruff~=0.16.6` with `ruff check cnotebook tests`, and `mypy~=2.3.1` with `mypy cnotebook`. Run both from a temporary venv. The local ruff hook misses rules that CI's version flags.
- The full suite is green at the end of each stage: `venv/bin/python -m pytest -q -p no:cacheprovider` and `npm test`. A task that changes JavaScript also runs `npm test`. A task that changes browser-facing output (MolGrid, C3D or the docs engine switch) also runs the browser smoke suite, `venv/bin/python -m pytest -m browser tests/test_browser_smoke.py`, outside the sandbox, because headless Chromium cannot start inside it.
- Example notebooks that change are re-executed with `venv/bin/jupyter execute --inplace --timeout=600 <nb>`. RDKit docs outputs are regenerated with `scripts/render_doc_examples.py`; its screenshots need headless Chromium outside the sandbox.
- No release, tag or push is part of this work. A cnotebook release, and the rdpandas and rdpolars patch releases in Stage 6, each need the user's approval at the time.

## Stage 1: Bookkeeping

Re-check the 15 FIXED or OBSOLETE entries and delete them:

1 Golden tests do not isolate the environment; 31 prepare_2d fails on an unsanitized molecule with suppress_hydrogens=False; 41 Linear and tiny molecules get RDKit canvases unlike OpenEye's; 43 NaN coordinates now raise ValueError in measure_structure; 45 Parity gallery renders highlighted output only as SVG; 48 Highlighted RDKit highlights use COLOR style differently from OpenEye; 49 RDKit highlight options are drawing-wide; 73 Fixed scale with width and height skips the non-finite check; 76 Ferrocene and cisplatin canvas gaps not investigated; 77 Structures with large label boxes draw 2-8% smaller on RDKit; 78 CCN at scale 0.6 regressed from the uniform label pad; 82 Parity gallery not regenerated since fix round 1; 102 Docs pages show only OpenEye; 106 OpenEye HiDPI PNG draws the molecule at 1x in the top-left quarter; 117 Derived style in the RDKit display-options example has no visible effect.

Entry 106's fix left a stale comment in `scripts/parity_gallery.py` about oversampled OpenEye PNGs (about line 194). Correct it in the same commit.

## Stage 2: Correctness bugs

Five tasks, grouped by the code they touch.

**2a. OpenEye engine.**
- 6 OpenEye quiet() is not thread-safe
- 30 apply_style swaps the global OEThrow level
- 9 is_valid_query rejects duck-typed queries that substructure_matches accepts
- 10 OESubSearchAligner.ss is read-only
- 11 substructure_matches with max_matches=0 or a negative limit returns one match
- 16 convert_map engine TypeError names a local map path
- 17 OpenEye read() leaks UnicodeDecodeError and parse diagnostics
- 18 MolGrid reads the last value of a repeated SD tag
- 19 MolGrid raises AttributeError for OESubSearch/OEMCSSearch items

`quiet()` (`cnotebook/engines/openeye/molecules.py`) and `_quiet_toolkit` (`cnotebook/engines/openeye/style.py`) become one shared helper. It holds a module-level re-entrant lock and keeps a nesting count, so only the outermost entry saves and restores the OEThrow level.

**2b. Styles and configuration.**
- 24 Frozen Style hash raises TypeError
- 25 Style validation gaps
- 26 Style.engine_overrides is frozen only one level deep
- 27 Placeholders ignore the resolved style
- 28 Config reload keeps styles removed from the file
- 38 bond_width_multipliers rounded to int
- 39 RDKit margin and style validation differs from OpenEye
- 68 engine_overrides["rdkit"] keys not validated

Entry 27's remainder is the path-summary placeholders in `cnotebook/core/depiction.py`. Entry 39's remainder is the title_height warning text in `cnotebook/engines/rdkit/style.py`, which names OpenEye.

**2c. Highlighting and columns.**
- 13 helpers._per_pattern swallows errors from a bad style or colour
- 99 create_structure_highlighter never validates a SMARTS string at creation
- 104 build_highlight_column silently drops a query of the other toolkit
- 107 Engine.display_style required of third-party engines

**2d. Engine registry, warnings and the public API.**
- 3 warn_once is order-dependent and not thread-safe
- 4 toolkit_of treats any top-level module starting with oe as OpenEye
- 12 from cnotebook.align import * no longer exports four names
- 14 Sizing and callback logic duplicated in formatters.py
- 97 Engine auto loses the licence cause
- 101 design_unit_image checks capability before object kind
- 100 4.x oe* wrappers fail unhelpfully on RDKit molecules
- 105 pandas_available true when a provider was disabled as too old
- 122 warn() stacklevel in convert.py points into library code

Entry 14's remainder: `molecule_cell_html` in `cnotebook/core/formatters.py` gets its invalid and over-limit placeholder from the same helper `molecule_to_html` uses, and `_run_callbacks` calls the engine filter `Depiction.display` uses (`cnotebook/core/render.py`). The existing formatter and render tests must pass unchanged, which shows both callers keep their behaviour.

Entry 122's test asserts that the warning's filename is the caller's file, for a direct `C3D().add_molecule(mol)` call. The workaround in `examples/rdkit/04-c3d/rdkit_c3d_jupyter.ipynb` (a `warnings.formatwarning` override) is removed in Stage 6c.

**2e. RDKit engine.**
- 34 Auto-scale fit can differ by about 1 px from the final drawing
- 35 canvas._text_layer return type and dead branch
- 36 canvas_extra_px read twice
- 42 RDKit logs a hydrogen warning for [H]
- 51 RDKit highlight fields-key and fallback fragility
- 53 RDKit relayout overwrites callback draw options; layout closure holds ctx
- 59 RDKit writers suppress RDKit logging process-wide
- 69 Relayout with bond_width_scaling and auto_scale refits
- 71 bond_unit_length duplicates median_bond_length
- 84 Drawn private atom properties list is version-specific
- 103 RDKit logs unrecognized bond type for some SMARTS query molecules

Entries 42 and 103 wrap the RDKit calls that log in the engine's existing `quiet()` (`cnotebook/engines/rdkit/engine.py`). Entry 34's remainder is the both-sides-set auto-scale case. It gets the same secant fit at the real bond length that the one-side case already uses (`_fill_side`). Entry 84 adds a test that draws a molecule on the installed RDKit and fails when the drawing reads a private atom property missing from the list in `cnotebook/engines/rdkit/display.py`.

## Stage 3: Performance

- 8 OEFingerprintAligner fingerprints molecules repeatedly
- 20 OpenEye has_substructure builds one OESubSearch per molecule
- 33 measure_structure uses a fixed 4000 px scratch canvas
- 54 fingerprint_similarity on RDKit runs one FMCS per coloured row
- 55 fingerprint_overlap_detail computes each fingerprint three times per pair
- 63 display_scale draws once per call for non-fitting ink
- 67 RDKit lasso SVG is large
- 81 AutoScale and fixed-scale placement is unasserted and off by a few px

Each performance fix carries a test that counts the expensive calls (fingerprint generation, `OESubSearch` construction, drawer creation) through a spy, and asserts the reduced count. Entry 54 is the exception: it keeps one FMCS per coloured row (Decision 23), and its test asserts that `align_to_mcs` receives an `MCSOptions` with a 1 s timeout. Entry 20 compiles the MolGrid SMARTS filter once per search, in `cnotebook/grid/grid.py`. Entry 81 removes the double draw when `_placement_shift` is nonzero, and adds the missing AutoScale placement assertions. Entries 33 and 67 close by decision (see Decisions).

## Stage 4: Test hardening

**4a. Rendering, highlighting and notebook tests.**
- 2 overlay_default and overlay_ball_and_stick goldens are identical
- 22 marimo mock tests exercise the factory, not the installed methods
- 23 Boundary test misses dynamic toolkit imports; grep step matches a docstring
- 29 Margin test does not assert the margin reaches SetMargins
- 37 RDKit render tests are weak on highlights and PNG text
- 40 Phenol margin subprocess test skips only when OpenEye is missing
- 47 marimo _mime_ test asserts only max-width:none
- 50 RDKit highlight style tests are shallow
- 58 Test imports engines inside the body
- 61 TestScaleBondWidths coverage gaps
- 64 Summary-image tests are shallow
- 65 Capability tests are smoke checks
- 66 Capability table has partial row coverage
- 74 Lexicographic tuple comparison in a render test

**4b. Parity and fingerprint oracles.**
- 44 KNOWN_GAPS table in tests/parity.py is loosely validated
- 46 Parity SVG parser gaps
- 56 Overlap tests have no independent oracle for bond-to-count attribution
- 72 Parity bond_length metric cancels the median

Entry 46's coverage invariant: `measure_pair` fails when either side parsed no segments for a molecule that has bonds. Entry 56's oracle is a molecule small enough to count by hand (for example ethanol, with a Morgan radius 1 fingerprint). The expected bond counts are written into the test as literals.

**4c. Frames, packaging and import tests.**
- 5 test_invalid_engine_in_config_warns does not check the resulting preference
- 7 available_engines find_spec ValueError fix has no regression test
- 15 core/io.py read_design_unit error path untested
- 86 No test that import cnotebook leaves DataFrame packages unimported
- 87 No real-provider tests of copy_molecules and make_display_column
- 88 pandas adapter tests are weak
- 89 Mixed-toolkit highlight_using_column guard untested
- 90 Contract-test helper duplication and untested fallbacks
- 91 Packaging test computes extra only for an is-None check

Entry 90 moves the three copies of `_installed` into a new `tests/conftest.py`, and fixes the 13 warnings `TestBounds` emits.

**4d. Tests that skip whole modules without OpenEye.**
- 94 Whole test modules skip without OpenEye

The module-level `pytest.importorskip("openeye.oechem")` in each affected module becomes a per-test or per-class requirement. Tests that need no OpenEye then run in the `python-rdkit` CI job. Success measure: the RDKit-only reproduction venv runs more tests after the change than before. The task records both counts in its commit message.

## Stage 5: Typing and tooling

**5a. Typing and small tooling fixes.**
- 92 CI leak detection and browser rows
- 93 Playwright shell discovery ignores some environment settings
- 95 Parity gallery plain and highlighted pairs drawn at different scales
- 98 mypy reports 11 errors in cnotebook/engines/rdkit with rdkit-stubs

Entry 98 makes `mypy --python-executable venv/bin/python cnotebook` pass. The venv's rdkit 2026.09.3 wheel ships `rdkit-stubs` inside it, which is why mypy reports these errors there and not in CI, whose mypy job installs no rdkit. Fixes go in the code where the stubs are right. Where a stub is wrong, a narrow `# type: ignore[<code>]` names the stub gap in a comment. Entry 95's remainders: build the `highlight_smarts` display under the plain pair's context, so both members of a pair are drawn at one scale; and stop `scripts/parity_gallery.py` writing `index.html` next to the committed PNGs when `--out` is `docs/_static/parity`.

**5b. Docs engine switch: test and tooling gaps.**
- 112 Docs engine switch: test and tooling gaps

This entry holds about 20 sub-items. The task re-checks each against `tests/js/engine-switch.test.js`, `docs/_static/js/engine-switch.js` and the docs build tests. It resolves each sub-item, or lists it as already done in the commit message.

## Stage 6: Docs and examples

**6a. Docstrings and small text.**
- 21 MolGrid depict_orientation docstring names oedepict constants
- 32 prepare_2d docstring breaks the reST field list
- 57 SMARTS query molecules fingerprint to None
- 62 _coerce_item docstring lacks :param: and :returns:
- 85 Spec section 14 note on rdpolars write_molecule_csv

**6b. OpenEye docs pass.**
- 108 Refresh the OpenEye MolGrid docs against the current MolGrid UI
- 109 Fix errors in OpenEye docs text kept verbatim by the engine switch
- 110 OpenEye C3D docs pages crop in the docs frame
- 111 Docs engine switch: page and output polish
- 113 Docs engine switch: back-forward restore polish

`scripts/render_doc_examples.py` renders only RDKit outputs, so the OpenEye outputs are produced this way:

- C3D pages: execute a temporary copy of `examples/openeye/04-c3d/openeye_c3d_jupyter.ipynb` with `update_docs = False` changed to `True`; the copy is never committed. That rewrites `docs/_static/c3d-benzene.html`, `c3d-design-unit.html`, `c3d-full-ui.html` and `c3d-two-mols.html`. Then apply `_fill_frame` from `scripts/render_doc_examples.py` (loaded with `runpy`) to each page. Check by screenshot in headless Chromium that each viewer fills a docs-sized frame.
- MolGrid screenshots: a throwaway script runs each `docs/molgrid.rst` code block whose screenshot changes, with the OpenEye engine, and saves the HTML. Each page is captured with `chrome-headless-shell --screenshot` at the logical size and the device scale factor (2) of the PNG it replaces. The docs build must stay free of warnings for the pages touched.

**6c. Examples.**
- 114 Example layout test keeps its skip-until-written scaffolding
- 115 OpenEye cluster examples describe a dropdown the grid no longer has
- 116 RDKit highlight example uses the default context
- 118 Polars SMARTS example highlights all patterns on every row
- 119 Typo "in defined in SMIRKS" in the query notebooks
- 120 RDKit MolGrid DataFrame grids have no title or text search
- 121 rdpandas/rdpolars read_sdf warns about a Title tag collision
- 123 Home-directory paths in committed example files

Entry 121 is fixed in the rdpandas and rdpolars repositories (`/Users/johnss51/Development/python/rdpandas` and `/Users/johnss51/Development/python/rdpolars`, each on `main`), each with its own test and a patch version bump through `vrzn`. Neither release is part of this work. In cnotebook, entry 121 closes when the patched packages' fix is committed. The cnotebook dependency floor is not raised until those releases exist. Before the RDKit notebooks are re-executed, both patched repositories are installed into cnotebook's `venv` with `uv pip install -p venv/bin/python -e <repo>`, so the regenerated outputs show the fix. The task records the versions it installed in its commit message. Entry 115 also fixes the same text in `docs/molgrid.rst`. Entry 123 also removes the absolute path from the saved warning output, by re-executing the notebook after entry 122's fix.

**6d. Engine differences in the capabilities page.**
- 52 Aligning an existing display changes the picture on RDKit only
- 60 Engines differ on an unreadable first SDF record
- 70 RDKit halos ignore bond_width_scaling
- 75 Square-vs-50px floor switch is hand-fitted
- 79 Title gaps widened as canvases grew
- 80 One or two sides set under auto scale changes the fitted bond length
- 83 Callback swapping in a larger labelled molecule can put ink past the canvas
- 96 Highlighting shrinks the RDKit structure 6-17%

`docs/capabilities.rst` gets a section listing where the two engines draw differently, one paragraph per entry. Each paragraph says what differs, by how much where that was measured, and what a user can do about it. The engine-switch rules for docs text apply: the section is shared text, so it names neither engine as ``rdkit`` in literal markup.

## Decisions

1. **Close the calibration entries by documenting them.** Entries 52, 60, 70, 75, 79, 80, 83 and 96 become paragraphs in `docs/capabilities.rst` (Stage 6d), with no new measurement or rendering work. Rejected: investigating and fixing each one. Their payoff is uncertain, and each could take as long as a whole stage.
2. **A repeated SD tag returns its first value** (entry 18), as cnotebook 4.x did. Rejected: the last value. That is what the current dict-building code gives by accident.
3. **`max_matches=0` returns no matches; a negative value raises `ValueError`** (entry 11). Rejected: treating 0 as "no limit". The other callers in the code already use `None` to mean no limit.
4. **MolGrid draws a query item as an empty placeholder** (entry 19), as 4.x did. Rejected: raising up front, which would break 4.x grids that mixed queries into the list.
5. **`OESubSearchAligner.ss` gets a setter** (entry 10), for 4.x compatibility. Rejected: accepting the break.
6. **`is_valid_query` keeps its strict type list** (entry 9). Its docstring states that `substructure_matches` is more lenient. Rejected: widening it. The original brief asked for the strict list.
7. **The OEThrow level is saved and restored under one locked, nesting-counted helper** (entries 6 and 30). Rejected: a thread-local level. OEThrow's level is process-wide, so a per-thread copy cannot protect it.
8. **`warn_once` warns first, then records the key, under a lock** (entry 3). Under `-W error` a raised warning is not recorded, so the next call raises again. Rejected: keeping the record-then-warn order, which silences every later call after one raise.
9. **`toolkit_of` matches an explicit set of module names** (entry 4): `openeye`, plus the bare SWIG module names that OpenEye's classes report (`oechem`, `oedepict` and the other toolkit modules shipped in the `openeye` package). A test lists the `oe*` modules in the installed `openeye` package and fails if one is missing from the set. Rejected: the `oe` prefix rule, which claims any module whose name starts with "oe".
10. **`cnotebook.align` gets a static `__all__`** naming the four forwarded names and `Aligner` (entry 12). A star import then imports them eagerly, which is what a star import asks for. Rejected: documenting the gap.
11. **`Style` hashes on its name** (entry 24). Two styles with one name but different fields hash alike and compare unequal, which the hash contract allows. Rejected: making `Style` unhashable on purpose. Style names are natural dictionary keys.
12. **Style validation rejects unknown `placeholder_colors` keys and non-colour mapping values on direct construction, and keeps accepting any non-empty `font_family`** (entry 25). Each engine already warns once about a family it cannot draw. Rejected: a fixed font list, which would reject fonts one engine can draw.
13. **Unknown `engine_overrides["rdkit"]` keys warn once; a fractional `bond_width_multipliers` or colour-bond multiplier warns once and is rounded** (entries 38 and 68). RDKit's binding takes integers only. Rejected: raising, which would break styles that work today.
14. **Config reload unregisters the styles the previous file defined and the new file does not**, through a private unregister helper (entry 28). Built-in styles and styles registered from Python are never removed. Rejected: a public `unregister_style`. Nothing outside the config needs it.
15. **Path-summary placeholders follow the resolved style** (entry 27), as every other placeholder now does. Rejected: keeping the hard-coded size 14 and dark blue.
16. **`create_structure_highlighter` compiles a SMARTS string with the default engine at creation and raises `ValueError` if it does not parse** (entry 99). With no engine available it defers to render time, as now. Rejected: warn-and-skip. A typo in a pattern should fail where it was typed.
17. **A query from the other toolkit raises `MixedToolkitError`** in `build_highlight_column` (entry 104). Rejected: a warning and an empty highlight, which is the silent failure the entry reports.
18. **`display_style` becomes optional for third-party engines** (entry 107). `cnotebook/core/helpers.py` reads it with `getattr(engine, "display_style", None)`, and `Engine` documents it as optional. Rejected: documenting it as required, which breaks third-party engines written against the 5.0 protocol.
19. **RDKit's process-wide log block around `to_sdf` and `to_pdb` stays** (entry 59). It lasts only for the write, and it hides a known-noise kekulize message. The entry is deleted with a code comment saying why. Rejected: removing it.
20. **`_fields_key` and the highlight-layer fallback stay as they are** (entry 51). They are tested and work, and no cost was measured. The entry is deleted with a comment at `_fields_key` saying when to revisit. Rejected: a refactor with no failing case behind it.
21. **Measurement results are not cached across renders** (entry 33). The scratch canvas already grows with the molecule. Rejected: a cache keyed on molecule and bond length, which adds invalidation for an unmeasured gain.
22. **The RDKit lasso keeps its multi-pass drawing** (entry 67). Fewer passes or one wide stroke would change how the lasso looks. Rejected: a size optimisation with a visible change.
23. **The implicit alignment in `fingerprint_similarity` on RDKit uses an MCS timeout of 1 s** (entry 54), the shortest RDKit honours. Rejected: keeping 2 s per coloured row.
24. **Leak detection stays on the push-only licence rows** (entry 92). Only those rows have the OpenEye licence secret. The stale "see git history" comment in `.github/workflows/ci.yml` is replaced with the reason. Rejected: a licence-free leak check, which cannot exercise OpenEye.
25. **The finished RDKit engine spec is not edited** (entry 85). Specs record what was decided at the time. The rdpolars `write_molecule_csv` behaviour is noted in the rdpolars docstring instead, if it is not there already. Rejected: rewriting a finished spec.
26. **The rdpandas/rdpolars "Title" warning is fixed upstream** (entry 121), in both packages, with patch bumps. Releasing them is the user's call. Rejected: stripping the tag from the example asset, which hides a warning every rdpandas user meets.
27. **The overlay_ball_and_stick golden case is dropped from `scripts/golden.py`** (entry 2), and a unit test asserts that the two style names parse to the same highlight style. Rejected: keeping two byte-identical goldens.
28. **The OpenEye docs heading "OpenEye Toolkits License" becomes engine-neutral, with an explicit label that keeps the `#openeye-toolkits-license` anchor working** (entry 113). Rejected: keeping the OpenEye heading, which is what the back-forward restore lands on for RDKit readers.
29. **The `scalar_grid_to_ccp4` TypeError names only what that function accepts** (entry 16): "Expected an oegrid.OEScalarGrid, got <type>". Rejected: keeping "local map path", a `convert_map` concept that does not apply here.
30. **`make_fingerprint` documents its `None` result** (entry 57): its docstring says that a query molecule which cannot be sanitized has no fingerprint and returns `None`. Rejected: fingerprinting unsanitized queries, which gives fingerprints that do not compare with those of real molecules.
31. **The RDKit MolGrid example gets a common-name string column** (entry 120), such as "Aspirin", so its DataFrame grids show a card title and a text-search field again. The cLogP column stays. Rejected: leaving the grids without a string column.
32. **A pattern the default engine compiled, which the rendering engine cannot compile, warns once per pattern and renders that molecule unhighlighted** (entry 99), as 4.x did. A two-engine test covers it: a SMARTS that OpenEye parses and RDKit rejects, highlighted on an RDKit molecule. Rejected: raising at render time, which fails every cell of a column for a toolkit difference the user cannot fix.

## Testing

Each stage ends with the full suite green, plus CI's pinned ruff and mypy. Stage 4d also runs the RDKit-only reproduction venv (`/private/tmp/claude-502/ci-repro/rdmin`, or a fresh uv venv with the `python-rdkit` job's pins) and records its test count before and after. Stage 6 rebuilds the Sphinx docs and checks that the touched pages build without warnings. After the last stage, a push to CI is the user's call, and so is a release.
