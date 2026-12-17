# 2026-12-13: Aligning an existing display changes the picture on RDKit only

Aligning an existing display changes the picture on RDKit (the display is re-laid out) but not on OpenEye (display atoms unchanged, 4.x behaviour). This known engine difference should be documented or settled.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 24

# 2026-12-13: Engines differ on an unreadable first SDF record

OpenEye load_molecule still returns a later record when the first SDF record is unreadable, whereas RDKit now raises (cnotebook/engines/openeye/__init__.py:46, documented in Engine.read).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 26

# 2026-12-13: RDKit halos ignore bond_width_scaling

With bond_width_scaling on, RDKit halos keep the unscaled width (up to about 20% off OpenEye) and the lasso band does not follow the stroke. Under auto_scale, strokes may differ by 1 px from RDKit's shorter drawn bond.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: Square-vs-50px floor switch is hand-fitted

The square-versus-50px floor switch is hand-fitted and mismatches near the switch at non-default scales (OCCO, CC(C)O; n-methylpyridinium at 0.6 is -10.7%) (cnotebook/engines/rdkit/render.py:393). Floor choice can differ near OpenEye's switch point at non-default sizes.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Title gaps widened as canvases grew

Capsaicin title_bottom went from +2.00 to +2.10 px (a new KNOWN_GAPS entry), and the atp, atorvastatin and penicillin-g title gaps widened as canvases grew toward OpenEye's (tests/parity.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: One or two sides set under auto scale changes the fitted bond length

With one or both sides set under auto scale, the boxed extent changes the fitted bond length, so "drawing unchanged" holds only on the default-scale path (it moves toward OpenEye) (cnotebook/engines/rdkit/render.py autoscaled, _fill_side). Recorded as an accepted difference in the spec Decisions.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Callback swapping in a larger labelled molecule can put ink past the canvas

A callback that swaps in a much larger labelled molecule can still put ink past the canvas through RDKit's own fit (fixed font, shrinking bonds), as the existing too-small-canvas fallback does (cnotebook/engines/rdkit/display.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Highlighting shrinks the RDKit structure 6-17%

Any highlight shrinks the RDKit structure by 6-17% where OpenEye keeps its scale (cnotebook/engines/rdkit/display.py:337; _ink_fits returns False whenever highlights exist). Either use the full-scale path and let halos reach the margins as OpenEye does, or record the difference in docs/capabilities.rst.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-15: Example layout test keeps its skip-until-written scaffolding

tests/test_examples_layout.py still describes (module docstring) and implements (_rdkit_counterpart) skipping RDKit checks while a counterpart file is missing. Every RDKit file now exists and test_rdkit_examples_are_the_fourteen_paths fails on a missing one, so the skip and its docstring sentence can go.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review

# 2026-12-15: OpenEye cluster examples describe a dropdown the grid no longer has

examples/openeye/03-clusters (both apps and both notebooks, Step 3) and the openeye block of docs/molgrid.rst "Viewing Clusters" describe a "Cluster" dropdown with pillboxes, but molgrid.js shows the same row of label buttons for both engines. The RDKit copies were corrected; fix the OpenEye examples and the docs block together.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review

# 2026-12-15: RDKit highlight example uses the default context

The single-molecule highlight cell of examples/rdkit/01-basics/rdkit_pandas_jupyter.ipynb (cell 7) calls highlight_smarts with the default context, so its image lacks the 250x250 size and atom-index labels the OpenEye cell inherits from its options.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 2

# 2026-12-15: Polars SMARTS example highlights all patterns on every row

The polars basics examples (both engines) build the SMARTS column with pl.lit(["cc", "cnc", "ncn"]), a list[str] column, so every molecule gets all three patterns highlighted instead of one pattern per row as the prose suggests.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 3

# 2026-12-15: Typo "in defined in SMIRKS" in the query notebooks

The query notebook prose in examples/openeye/01-basics/openeye_pandas_query_jupyter.ipynb and examples/rdkit/01-basics/rdkit_pandas_query_jupyter.ipynb reads "reaction schemes in defined in SMIRKS". The RDKit copy keeps it because toolkit-neutral prose is copied unchanged; fix both.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 4

# 2026-12-15: RDKit MolGrid DataFrame grids have no title or text search

In examples/rdkit/02-molgrid/rdkit_molgrid_jupyter.ipynb the IUPAC Name column became cLogP (spec rule), which left the DataFrame grids (cells 21, 25) with no string column, so no card title and no text-search field. Adding a common-name string column would restore both; it is a spec-level choice.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 5

# 2026-12-15: rdpandas/rdpolars read_sdf warns about a Title tag collision

Reading examples/assets/two_series.sdf with rdpandas or rdpolars read_sdf logs "SD tag 'Title' collides with the generated column 'Title'" and adds an empty "Title (SD tag)" column; both RDKit cluster notebooks carry the warning as stderr output. The behaviour is in rdpandas/rdpolars (pandas_extensions.py:572).

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 6

# 2026-12-15: Home-directory paths in committed example files

examples/openeye/04-c3d/openeye_c3d_jupyter.ipynb saves stderr with an absolute path to an old worktree's convert.py under the user's home directory, and examples/assets/5FQD_ligand.sdf:140 and 6XK9_ligand.sdf:144 also carry home paths. All predate this branch; scrub them in a separate commit.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review
