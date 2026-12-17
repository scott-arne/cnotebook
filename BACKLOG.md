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

