# 2026-12-13: Golden tests do not isolate the environment

tests/test_golden.py produces fixture renders in-process without setting CNOTEBOOK_CONFIG or clearing CNOTEBOOK_ENGINE and the display mode variables, which scripts/golden.py (main() and _isolated_env) both do. The plan mandated it; whether to change it is the user's call.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 1

# 2026-12-13: overlay_default and overlay_ball_and_stick goldens are identical

The overlay_default and overlay_ball_and_stick golden files are byte-identical. This is accurate 4.x behaviour, but the two goldens then pin nothing distinct.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 1

# 2026-12-13: warn_once is order-dependent and not thread-safe

warn_once adds its key before calling warn(), so under -W error the first call raises and later calls stay silent (cnotebook/errors.py:127-129). The check-and-add is also unsynchronised, so two threads can both warn (errors.py:96). The plan mandated this code; changing it is the user's call.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 2

# 2026-12-13: toolkit_of treats any top-level module starting with oe as OpenEye

toolkit_of classifies any top-level module whose name starts with "oe" as OpenEye (for example a user package oecd_utils). The plan mandated the rule; changing it is the user's call.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 3

# 2026-12-13: test_invalid_engine_in_config_warns does not check the resulting preference

test_invalid_engine_in_config_warns asserts cfg.engine is None but not that the resulting engine preference is "auto".

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 3

# 2026-12-13: OpenEye quiet() is not thread-safe

The OpenEye quiet() context manager saves and restores the process-wide OEThrow level without a lock, so overlapping contexts can leave the level suppressed (cnotebook/engines/openeye/molecules.py:94).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 4

# 2026-12-13: available_engines find_spec ValueError fix has no regression test

The find_spec ValueError fix in available_engines (cnotebook/engines/__init__.py) has no direct regression test.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 5

# 2026-12-13: OEFingerprintAligner fingerprints molecules repeatedly

OEFingerprintAligner fingerprints each aligned molecule three times and the reference twice (cnotebook/engines/openeye/match.py:1124, cnotebook/core/align.py:642); 4.x built the reference fingerprint once. Efficiency only.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 6

# 2026-12-13: is_valid_query rejects duck-typed queries that substructure_matches accepts

is_valid_query rejects duck-typed objects that have a Match method, while substructure_matches accepts them (cnotebook/engines/openeye/match.py:1053). The asymmetry matches the brief.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 6

# 2026-12-13: OESubSearchAligner.ss is read-only

OESubSearchAligner.ss is now read-only (cnotebook/core/align.py:391); an external 4.x caller that assigns aligner.ss gets AttributeError.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 6

# 2026-12-13: substructure_matches with max_matches=0 or a negative limit returns one match

substructure_matches(max_matches=0) and negative limits still return one match (cnotebook/engines/openeye/match.py:49-63).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 6

# 2026-12-13: from cnotebook.align import * no longer exports four names

`from cnotebook.align import *` no longer exports atom_fp_typemap, bond_fp_typemap, get_atom_mask and get_bond_mask, because the shim now forwards them lazily. Explicit imports still work.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 6

# 2026-12-13: helpers._per_pattern swallows errors from a bad style or colour

helpers._per_pattern swallows ValueError/TypeError from a single bad style or colour and then iterates it, so highlight_smarts(style="bogus") names 'b' and style=99 says "'int' object is not iterable" (cnotebook/core/helpers.py:1092-1105). It still raises, but with a misleading message.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 7

# 2026-12-13: Sizing and callback logic duplicated in formatters.py

molecule_cell_html repeats molecule_to_html's invalid/over-limit placeholder branch with explicit logical sizes (cnotebook/core/formatters.py:591-594), so the sizing rule lives in two places. _run_callbacks also repeats Depiction.display's one-line engine filter (formatters.py:552 versus cnotebook/core/render.py:94).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 8

# 2026-12-13: core/io.py read_design_unit error path untested

The core/io.py read_design_unit path that turns MoleculeReadError into MoleculeParseError("Could not read design unit.") is untested; only the bad base64 case is covered.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 9

# 2026-12-13: convert_map engine TypeError names a local map path

The engine TypeError in cnotebook/engines/openeye/threed.py:87 says "local map path", which is a convert_map concept. The text is the brief's verbatim, so changing it needs the user's say.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 9

# 2026-12-13: OpenEye read() leaks UnicodeDecodeError and parse diagnostics

engines/openeye/io.py read() lets UnicodeDecodeError escape for non-UTF-8 bytes on smiles/inchi input, and OpenEye parse diagnostics reach stderr.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 9

# 2026-12-13: MolGrid reads the last value of a repeated SD tag

MolGrid _field_value reads engine.sd_data(mol).get(field). OpenEyeEngine.sd_data (cnotebook/engines/openeye/molecules.py:61) keeps the LAST value of a repeated SD tag where 4.x OEGetSDData returned the first, and it builds the full tag dict for every field.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 10

# 2026-12-13: MolGrid raises AttributeError for OESubSearch/OEMCSSearch items

An OESubSearch or OEMCSSearch item in MolGrid now raises AttributeError (title and num_atoms on a QUERY-kind search object) where 4.x rendered an empty placeholder (grid.py items, _prepare_molecule_for_rendering, _field_value).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 10

# 2026-12-13: OpenEye has_substructure builds one OESubSearch per molecule

OpenEye has_substructure builds an OESubSearch per molecule from an OEQMol (cnotebook/engines/openeye/match.py:110), about 3x slower than 4.x's single search (about 11 us per molecule). The brief mandated the code.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 10

# 2026-12-13: MolGrid depict_orientation docstring names oedepict constants

The grid.py depict_orientation docstring still names oedepict.OEDepictOrientation_* values.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 10

# 2026-12-13: marimo mock tests exercise the factory, not the installed methods

The marimo mock tests build oe_notebook._mime(renderer) per call, so they exercise the factory rather than the installed methods (tests/test_marimo_ext.py:1065-1079). The installed path has one in-process and one subprocess test.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 11

# 2026-12-13: Boundary test misses dynamic toolkit imports; grep step matches a docstring

The toolkit boundary test misses literal dynamic imports (importlib.import_module("rdkit") or __import__("openeye") inside functions); none exist today. The brief's Step 3 git grep also matches a docstring line (cnotebook/c3d/c3d.py:96) on some greps; the AST test is the authoritative check.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 12

# 2026-12-13: Frozen Style hash raises TypeError

The frozen Style gets a field-based __hash__ but holds mappings, so hash(style) raises TypeError (cnotebook/styles/__init__.py:137). No planned caller hashes a Style.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 13

# 2026-12-13: Style validation gaps

Style validation accepts unknown placeholder_colors keys silently, does not check font_family against sans/serif/monospace, and leaves mapping colour values untyped when a Style is built directly (cnotebook/styles/__init__.py:121,229-231).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 13

# 2026-12-13: Style.engine_overrides is frozen only one level deep

Nested dicts and lists in Style.engine_overrides stay shared with the caller and mutable, so a registered style can change (cnotebook/styles/__init__.py:217).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 13

# 2026-12-13: Placeholders ignore the resolved style

cnotebook/core/depiction.py:37,274,277 draw placeholders with a hard-coded size of 14 and _DARK_BLUE (including "Invalid Molecule" in dark blue), ignoring ctx.resolved_style. Pre-existing; decide whether spec A6/B1 covers every placeholder.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 14

# 2026-12-13: Config reload keeps styles removed from the file

A config reload never unregisters a style whose [styles.<name>] table was deleted (cnotebook/config.py:53-84), so a new table can derive from a stale base (config.py:141).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 14

# 2026-12-13: Margin test does not assert the margin reaches SetMargins

test_margin_and_background checks only the background; nothing asserts margin=20.0 reached SetMargins (tests/test_openeye_style.py:424-427, cnotebook/engines/openeye/style.py:329-330).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 15

# 2026-12-13: apply_style swaps the global OEThrow level

apply_style's _quiet_toolkit swaps the global OEThrow level around SetMargins, so another thread's diagnostics in that window are lost. OpenEye's maximum margin was not probed.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 15

# 2026-12-13: prepare_2d fails on an unsanitized molecule with suppress_hydrogens=False

prepare_2d with suppress_hydrogens=False raises RuntimeError on an unsanitized but valid molecule, because no ring or valence perception happens before _depiction_hydrogen_atoms (cnotebook/engines/rdkit/depict.py:93-107).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 17

# 2026-12-13: prepare_2d docstring breaks the reST field list

The prepare_2d docstring places the sanitization/AddCoords paragraph between the :param fields and :returns:, breaking the reST field list (cnotebook/engines/rdkit/depict.py:78-83). Fix is a 6-line move.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 17

# 2026-12-13: measure_structure uses a fixed 4000 px scratch canvas

measure_structure uses a fixed 4000 px scratch canvas, so very large structures at large scale may be shrunk and mis-measured, and every fixed-scale render draws twice (cnotebook/engines/rdkit/render.py:501-513).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: Auto-scale fit can differ by about 1 px from the final drawing

Auto-scale fits at the reference bond length, but the floored label font changes with the final bond_px, so the drawing can differ by about 1 px from the fitted margin box (cnotebook/engines/rdkit/render.py:569-572).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: canvas._text_layer return type and dead branch

canvas._text_layer returns bytes|str|None, has a dead latin-1 branch, and str(layer) would give "b'...'" for bytes; it also has a long single-quoted line (cnotebook/engines/rdkit/canvas.py:125,144).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: canvas_extra_px read twice

engine_overrides["rdkit"] canvas_extra_px is read twice, in layout and in draw_options_for (cnotebook/engines/rdkit/render.py:541, cnotebook/engines/rdkit/style.py:55-56).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: RDKit render tests are weak on highlights and PNG text

test_highlight_fields_render accepts either colour and skips the red atom highlight; test_png_with_display checks only size, so PNG text-layer compositing is untested (tests/test_rdkit_render.py:1121,1170).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: bond_width_multipliers rounded to int

bond_width_multipliers are rounded to int for DrawMoleculeWithHighlights, so 1.5 silently becomes 2 (cnotebook/engines/rdkit/display.py:272-275).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: RDKit margin and style validation differs from OpenEye

RDKit margins are not clamped to OpenEye's 2.5..50 range (Task 15 clamps there with a warning), so margin 1 or 60 renders differently between engines. The RDKit engine does not validate style.font_family as str, which OpenEye does. The RDKit title_height warning says "range OpenEye supports", which is odd wording for RDKit users, and TITLE_HEIGHT_RANGE/MARGIN_RANGE are not applied by Style validation (cnotebook/engines/rdkit/style.py:42-53, cnotebook/styles/__init__.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: Phenol margin subprocess test skips only when OpenEye is missing

The subprocess phenol margin test (tests/test_openeye_style.py test_large_margin_renders_phenol_without_crashing) skips only when OpenEye is missing, not when it is unlicensed.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: Linear and tiny molecules get RDKit canvases unlike OpenEye's

Perfectly linear molecules get a tall thin RDKit canvas from RDKit's 2-unit flat-axis fit: CC at fixed scale is 28x50 versus OpenEye 56x63, and auto_scale width=300 gives 300x560 versus 300x77. H2 is 32x8 on RDKit versus 56x63 on OpenEye. A near-flat axis (span under 0.2 px, non-zero) reserves two bond lengths, and non-degenerate canvases grow 1-3 px with auto_scale bonds about 1.5% shorter from stroke padding (cnotebook/engines/rdkit/render.py measure_structure, :76-90). Check against the Task 57 canvas calibration.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: RDKit logs a hydrogen warning for [H]

RDKit logs "not removing hydrogen atom without neighbors" to stderr for [H] under hydrogen suppression; the RDKit logger output is visible in notebooks (cnotebook/engines/rdkit/depict.py prepare_2d).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: NaN coordinates now raise ValueError in measure_structure

A molecule reaching measure_structure with NaN coordinates now raises ValueError instead of rendering blank; per-cell reporting of that error was not checked (cnotebook/engines/rdkit/render.py measure_structure).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 18

# 2026-12-13: KNOWN_GAPS table in tests/parity.py is loosely validated

The KNOWN_GAPS scale list is a bracketed prefix parsed by regex, and no test checks that gap names exist in parity_corpus() (all 50 corpus entries parse today). The tuples also mix quoting styles (tests/parity.py:188-245,438-445).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 19

# 2026-12-13: Parity gallery renders highlighted output only as SVG

The parity gallery renders highlighted output only as SVG, not PNG, while spec C4 asks for both (scripts/parity_gallery.py:65). Check before the highlighted-gallery review.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 19

# 2026-12-13: Parity SVG parser gaps

In tests/parity.py: wrong_colours keeps only the first glyph path per atom label, so a wrong later glyph passes (line 181); the RDKit parser takes only two-point bond paths, so wedge polygons are not colour-checked (penicillin-g has 54 bond paths and 52 parse; line 175); and colour, bond and label parity pass vacuously if the SVG parser captures nothing, with no coverage invariants (line 170).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 19

# 2026-12-13: marimo _mime_ test asserts only max-width:none

The marimo _mime_ test asserts only "max-width:none" (tests/test_rdkit_notebook.py:208-217).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 20

# 2026-12-13: Highlighted RDKit highlights use COLOR style differently from OpenEye

The COLOR style (DEFAULT under the openeye preset) still sets highlight_atoms and atom_radii, so RDKit draws filled discs where OpenEye only recolours (cnotebook/engines/rdkit/highlight.py:303-311). COLOR-recoloured bonds are also about 0.2 px at default size against OpenEye's 1.5x normal width (brief multiplier 2; HIGHLIGHT_DEFAULTS). Calibrate against the parity gallery.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 23

# 2026-12-13: RDKit highlight options are drawing-wide

The last rule's style sets drawing-wide highlight options, and any lasso rule lassos every highlight because RDKit draws them in a single call (cnotebook/engines/rdkit/highlight.py:302). Document this in the highlighting guide.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 23

# 2026-12-13: RDKit highlight style tests are shallow

test_each_style_renders_png checks only the PNG magic, and the SVG colour tests cover STICK and LASSO only (tests/test_rdkit_highlight.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 23

# 2026-12-13: RDKit highlight fields-key and fallback fragility

_fields_key detects callback edits through repr of the combined fields (fragile, though tested); _drawn_with_label approximates RDKit's labelling rule; mixed displays cost about 3x drawing work. Once a callback changes the highlight fields, the whole display (rules before it too) uses the combined-fields fallback, and the before-first-rule check ignores highlight draw options (cnotebook/engines/rdkit/highlight.py, _check_fields).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 23

# 2026-12-13: Aligning an existing display changes the picture on RDKit only

Aligning an existing display changes the picture on RDKit (the display is re-laid out) but not on OpenEye (display atoms unchanged, 4.x behaviour). This known engine difference should be documented or settled.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 24

# 2026-12-13: RDKit relayout overwrites callback draw options; layout closure holds ctx

relayout_display overwrites the width, height and layout draw options a callback set earlier. The RDKitDisplay layout closure also captures the original ctx by reference, so later context changes affect a re-layout (cnotebook/engines/rdkit/render.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 24

# 2026-12-13: fingerprint_similarity on RDKit runs one FMCS per coloured row

fingerprint_similarity on RDKit runs one FMCS per coloured row with default MCSOptions (2 s timeout); consider a shorter timeout (cnotebook/core/columnops.py:56-59).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 25

# 2026-12-13: fingerprint_overlap_detail computes each fingerprint three times per pair

fingerprint_overlap_detail computes each fingerprint three times per pair (brief code) (cnotebook/engines/rdkit/fingerprints.py:273-280).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 25

# 2026-12-13: Overlap tests have no independent oracle for bond-to-count attribution

The overlap tests do not prove exact bond-to-count attribution because there is no independent oracle (tests/test_rdkit_fingerprints.py:100).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 25

# 2026-12-13: SMARTS query molecules fingerprint to None

SMARTS query molecules now fingerprint to None unless a copy sanitizes; this affects only a direct engine call (cnotebook/engines/rdkit/fingerprints.py:84).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 25

# 2026-12-13: Test imports engines inside the body

test_unkekulizable_molecule_is_written_without_embedding imports engines inside the test body (tests/test_rdkit_convert.py:572).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 26

# 2026-12-13: RDKit writers suppress RDKit logging process-wide

RDKit writers enter rdBase.BlockLogs on every call, suppressing RDKit logging process-wide while they run (cnotebook/engines/rdkit/formats.py:112).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 26

# 2026-12-13: Engines differ on an unreadable first SDF record

OpenEye load_molecule still returns a later record when the first SDF record is unreadable, whereas RDKit now raises (cnotebook/engines/openeye/__init__.py:46, documented in Engine.read).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 26

# 2026-12-13: TestScaleBondWidths coverage gaps

TestScaleBondWidths lacks thinning-after-widening and default-below-1.0 cases (tests/test_rdkit_molgrid.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 27

# 2026-12-13: _coerce_item docstring lacks :param: and :returns:

The _coerce_item docstring has no :param: or :returns: fields (cnotebook/grid/grid.py:206).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 27

# 2026-12-13: display_scale draws once per call for non-fitting ink

display_scale costs one SVG draw per call for a display whose ink does not fit, including each best-fit candidate (cnotebook/engines/rdkit/display.py:270).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 27

# 2026-12-13: Summary-image tests are shallow

The summary-image tests assert only non-empty bytes, MIME types and generic markup, not highlights or path text (tests/test_rdkit_summary.py:20).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 27

# 2026-12-13: Capability tests are smoke checks

In tests/test_capabilities.py the fingerprint-aligner default (MCS) and recalculate-options tests check only success, not the strategy or effect, and cannot detect ignored options (line 274). The rendering capability rows are smoke checks (truthy data); cogwheel fallback, titles and sizing are not asserted, and the golden and parity suites carry the evidence.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: Capability table has partial row coverage

tests/test_capabilities.py lacks rows for design-unit display, columns and C3D on RDKit, OEB/OEDB/OEDU writing, the bond_type mask, MOL2 limits, convert_conformers, an RDKit scalar grid raising, and MolGrid selection.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: RDKit lasso SVG is large

A lasso SVG is about 5x larger than other styles (five radius copies; 151 paths and 41 KB for a 6-atom ring), and each lasso rule makes several drawing calls (cnotebook/engines/rdkit/highlight.py _lasso_copies).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: engine_overrides["rdkit"] keys not validated

engine_overrides["rdkit"] keys are not validated, and color_bond_width_multiplier is truncated by int() if fractional (cnotebook/styles/presets.py, cnotebook/engines/rdkit/highlight.py _setting).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: Relayout with bond_width_scaling and auto_scale refits

With bond_width_scaling on and auto_scale, relayout (alignment) keeps the pre-relayout stroke and invalidates measuredKey, so RDKit refits (cnotebook/engines/rdkit/render.py relayout, _LAYOUT_OPTIONS).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: RDKit halos ignore bond_width_scaling

With bond_width_scaling on, RDKit halos keep the unscaled width (up to about 20% off OpenEye) and the lasso band does not follow the stroke. Under auto_scale, strokes may differ by 1 px from RDKit's shorter drawn bond.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 28

# 2026-12-13: bond_unit_length duplicates median_bond_length

bond_unit_length repeats median_bond_length's list comprehension and filter, median_bond_length is now unused in production, and a third copy exists in tests/parity.py (cnotebook/engines/rdkit/depict.py:94-101, tests/parity.py:756-761).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Parity bond_length metric cancels the median

The parity bond_length metric multiplies both sides by the same median, so the median cancels and the metric is weaker than it looks (tests/parity.py:860-861).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Fixed scale with width and height skips the non-finite check

With a fixed scale and both width and height set, rendering returns before _measure, so the non-finite-coordinate ValueError no longer fires from layout on that path (cnotebook/engines/rdkit/render.py:197-199).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Lexicographic tuple comparison in a render test

`(w, h) > (50, 50)` is a lexicographic tuple comparison and passes on width alone (tests/test_rdkit_render.py:1089).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Square-vs-50px floor switch is hand-fitted

The square-versus-50px floor switch is hand-fitted and mismatches near the switch at non-default scales (OCCO, CC(C)O; n-methylpyridinium at 0.6 is -10.7%) (cnotebook/engines/rdkit/render.py:393). Floor choice can differ near OpenEye's switch point at non-default sizes.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Ferrocene and cisplatin canvas gaps not investigated

Ferrocene canvas gaps (-16.7% and -19.6%) and cisplatin (-8.1%) are attributed only to "(label placement)" in KNOWN_GAPS; the cause was not investigated (tests/parity.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Structures with large label boxes draw 2-8% smaller on RDKit

RDKit draws structures with large label boxes 2-8% smaller in the fitted panel (glycine-zwitterion, tartaric-acid, omeprazole); these are recorded as "label boxes" gaps. Fixing them needs an explicit RDKit scale.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: CCN at scale 0.6 regressed from the uniform label pad

CCN at 0.6 regressed from +3.8% to +5.7% after the uniform 0.1 em label pad (the NH2 glyph already reaches past OpenEye's box) (tests/test_rdkit_render.py _RULE_DOCUMENTED).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Title gaps widened as canvases grew

Capsaicin title_bottom went from +2.00 to +2.10 px (a new KNOWN_GAPS entry), and the atp, atorvastatin and penicillin-g title gaps widened as canvases grew toward OpenEye's (tests/parity.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: One or two sides set under auto scale changes the fitted bond length

With one or both sides set under auto scale, the boxed extent changes the fitted bond length, so "drawing unchanged" holds only on the default-scale path (it moves toward OpenEye) (cnotebook/engines/rdkit/render.py autoscaled, _fill_side). Recorded as an accepted difference in the spec Decisions.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: AutoScale and fixed-scale placement is unasserted and off by a few px

AutoScale placement is unasserted and up to 23 px off for single atoms and flat molecules, and five AutoScale cases moved 2-4 px further from OpenEye (CO auto, nickel-tetracarbonyl, cisplatin, cholesterol 1.5). Fixed-scale placement at 1.5 is off by up to 4.1 px (morphine, testosterone, cholesterol, Na+), with no assertion beyond the 18 placement cases. RDKitDisplay._drawer also draws twice when _placement_shift is nonzero (performance only) (cnotebook/engines/rdkit/display.py _placement_shift, render.py _anchor).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Parity gallery not regenerated since fix round 1

The parity gallery has not been regenerated since fix round 1; regenerate it before reviewing the highlighted gallery.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Callback swapping in a larger labelled molecule can put ink past the canvas

A callback that swaps in a much larger labelled molecule can still put ink past the canvas through RDKit's own fit (fixed font, shrinking bonds), as the existing too-small-canvas fallback does (cnotebook/engines/rdkit/display.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Drawn private atom properties list is version-specific

_DRAWN_PRIVATE_ATOM_PROPS (_displayLabel, _displayLabelW) was probed on RDKit 2026.09; a later RDKit drawing another private atom property would need it added (cnotebook/engines/rdkit/display.py).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 57

# 2026-12-13: Spec section 14 note on rdpolars write_molecule_csv

Record in spec section 14 that rdpolars write_molecule_csv with smiles_column == molecule_column keeps the SMILES, which fixes an oepolars defect not in F4's list.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 46

# 2026-12-13: No test that import cnotebook leaves DataFrame packages unimported

No cnotebook test asserts that import cnotebook leaves the DataFrame packages unimported (a reviewer probe confirms it today).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 48

# 2026-12-13: No real-provider tests of copy_molecules and make_display_column

There are no real-provider tests of FrameProvider.copy_molecules and make_display_column (copy independence, index, token, metadata, None rows). The Task 49-50 adapters exercise them; check coverage.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 48

# 2026-12-13: pandas adapter tests are weak

test_attach_is_idempotent returns early on _ATTACHED and never re-registers; the rd display-column tests do not check index or cnotebook_depictions metadata; the copy test does not check that the copy took over the source settings.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 49

# 2026-12-13: Mixed-toolkit highlight_using_column guard untested

The highlight_using_column toolkit check and the explicit-names branch of _columns have no mixed-frame test; polars QueryType rendering is classified but never rendered in a test; and the old no-_dataframe_column_contexts assertion was dropped with the deleted attach test.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 50

# 2026-12-13: Contract-test helper duplication and untested fallbacks

The _installed ValueError helper is copied in three test files (conftest candidate), the _render_polars provider-less fallback is untested, and the full suite shows 13 pre-existing test_rdkit_render.py TestBounds warnings.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 51

# 2026-12-13: Packaging test computes extra only for an is-None check

test_built_metadata_carries_the_extras computes `extra` only for an is-None check and then re-evaluates each marker; it also uses local imports.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 53

# 2026-12-13: CI leak detection and browser rows

With the other toolkit blocked, the sys.modules half of the RDKit-only and OpenEye-only assertions cannot be True, so leak detection lives only in TestBothInstalled (push-only rows). The [openeye] browser case runs on both toolkit rows, and the 4.x CI rationale comments were shortened to "see git history".

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 54

# 2026-12-13: Playwright shell discovery ignores some environment settings

discover_shell ignores XDG_CACHE_HOME and PLAYWRIGHT_BROWSERS_PATH=0 (node_modules/.local-browsers), and discovery picks by build number across platforms instead of the host's OS and architecture.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 54

# 2026-12-13: Whole test modules skip without OpenEye

test_c3d_convert, test_pandas_ext, test_marimo_ext, test_polars_ext (and 5 others) skip whole without OpenEye, losing their engine-neutral tests in the RDKit-only CI job.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 54

# 2026-12-13: Parity gallery plain and highlighted pairs drawn at different scales

The parity gallery plain pair is drawn at a different scale from the highlighted pair (highlight_smarts is called without pctx options, scripts/parity_gallery.py:198-201). Regenerating also writes a multi-MB index.html into docs/_static/parity that the page does not say to delete.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md Task 55

# 2026-12-13: Highlighting shrinks the RDKit structure 6-17%

Any highlight shrinks the RDKit structure by 6-17% where OpenEye keeps its scale (cnotebook/engines/rdkit/display.py:337; _ink_fits returns False whenever highlights exist). Either use the full-scale path and let halos reach the margins as OpenEye does, or record the difference in docs/capabilities.rst.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: Engine auto loses the licence cause

With OpenEye installed but unlicensed and no RDKit, default_engine() says to install cnotebook[openeye] or [rdkit] (cnotebook/engines/__init__.py:201-207). Add the collected EngineUnavailableError reasons to the message.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: mypy reports 11 errors in cnotebook/engines/rdkit with rdkit-stubs

mypy reports 11 errors in cnotebook/engines/rdkit (canvas.py:68-71, match.py:85-86, highlight.py:449,519, threed.py:30,32, fingerprints.py:88) when rdkit-stubs are installed; the stubs are inaccurate. Add a [[tool.mypy.overrides]] or narrow ignores.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: create_structure_highlighter never validates a SMARTS string at creation

create_structure_highlighter does not validate a SMARTS string at creation (cnotebook/core/helpers.py:145-154, 181-203). An invalid or one-toolkit-only pattern raises ValueError from every cell render, where 4.x rendered the cell unhighlighted. Compile with the default engine at creation; warn once and skip on an engine that cannot compile it.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: 4.x oe* wrappers fail unhelpfully on RDKit molecules

The 4.x oe* wrappers (oemol_to_html, oemol_to_image, oemol_to_disp in cnotebook/core/render.py:440-458, 503-510) fail with AttributeError or a SWIG TypeError on RDKit molecules, and with ModuleNotFoundError on an RDKit-only install. Raise a TypeError naming molecule_to_html and render_molecule.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: design_unit_image checks capability before object kind

design_unit_image checks the capability before the object kind (cnotebook/core/render.py:226-233), so an RDKit molecule gets EngineCapabilityError and an OpenEye molecule gets TypeError. Check the kind first.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: Docs pages show only OpenEye

docs quickstart.rst, rendering.rst, molgrid.rst and c3d.rst are unchanged and show only OpenEye; add RDKit examples (spec I2 existing-pages rule).

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: RDKit logs unrecognized bond type for some SMARTS query molecules

RDKit logs "unrecognized bond type" to stderr when rendering some SMARTS query molecules (for example `[#6]-[#7,#8]`). Silence or redirect RDKit's logger around query display.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: build_highlight_column silently drops a query of the other toolkit

build_highlight_column silently drops a query object of the other toolkit (cnotebook/core/columnops.py:397-398); raise or warn instead.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: pandas_available true when a provider was disabled as too old

get_env().pandas_available is true when a provider package is installed but cnotebook disabled it as too old.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: OpenEye HiDPI PNG draws the molecule at 1x in the top-left quarter

OpenEye 2026.1 PNG output at the default device_pixel_ratio 2.0 draws the molecule at 1x in the top-left quarter of the image (reviewer probe: canvas 156x126, drawing bbox 2,10,73,61). Pre-existing in 4.x and on master; not fixed on this branch so that OpenEye output stays byte-identical.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), docs/hyperpowers/plans/2026-12-09-rdkit-engine.md final review

# 2026-12-13: Engine.display_style required of third-party engines

`StructureHighlighter.__call__` calls `engine.display_style(display)` when the highlighter has no colour of its own, so an Engine implementation from outside cnotebook that predates the protocol method fails there. Either give the protocol a default (return None and fall back to the configured style) or document the method as required.

Source: [docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md](docs/hyperpowers/specs/2026-12-09-rdkit-engine-design.md), final review fix wave re-review

# 2026-12-14: Refresh the OpenEye MolGrid docs against the current MolGrid UI

docs/molgrid.rst and README.md describe an older MolGrid: a "..." Actions menu, a searchable cluster dropdown, a SMARTS "toggle", and cluster labels read from SD or OpenEye generic data. The current grid has toolbar buttons, a row of cluster label buttons, and reads cluster labels only from a DataFrame (cnotebook/grid/grid.py:425-427). The OpenEye screenshots (molgrid_search_box.png and others) predate the current UI. The RDKit view already describes the current UI; the user chose to keep the OpenEye text verbatim on the engine-switch branch and refresh it later.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md Task 15

# 2026-12-14: Fix errors in OpenEye docs text kept verbatim by the engine switch

The engine-switch plan kept every OpenEye passage word for word, so these known errors remain: dataframes.rst says colour names such as "red" are rejected (Color.parse accepts CSS names); "Styling a Frame" uses subset=["MW"] but no earlier example creates MW; the OpenEye fingerprint example's align_depictions(gefitinib) fails for 4 of 5 rows and mentions an OEPrepareDepiction call it never makes; "Reading Molecule Files" reassigns df, so running the page in order breaks the later examples; the polars MolGrid sentence says "swap out oepolars for oepandas" (reversed) and its commented line reads "# df = ..."; the shared mixed-toolkit paragraph lists only pandas catch routes and omits cnotebook.core.errors.MixedToolkitError for cross-toolkit references; c3d.rst and the C3D.zoom_to docstring select the ligand with resn 502 (it is resi 502, residue A1C), plus a stray quote in the OEOmega warning and "it's principal components"; README Basic Usage parses "c1cnccc1 Benzene", which is pyridine; the shared Concatenating Frames sentence links the OpenEye 4.x migration guide.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md Tasks 10-17

# 2026-12-14: OpenEye C3D docs pages crop in the docs frame

The committed OpenEye docs/_static/c3d-*.html pages pin #app to a fixed pixel size (800x300 to 800x800), so they crop on the right inside the ~652 px sphinx_iframes frame. The RDKit pages are post-processed by scripts/render_doc_examples.py (_fill_frame) to fill the frame; the OpenEye pages need the same treatment or a re-render, which the engine-switch plan did not allow.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md Task 16

# 2026-12-14: Docs engine switch: page and output polish

Without JavaScript (and in text builders), installation.rst shows the OpenEye lead-in, then the RDKit block, then the OpenEye commands; move the lead-in into the second OpenEye block. Moved bullets in index.rst (Design Unit) and molgrid.rst (Generic and SD Data) render as a second one-item list with a gap. The RDKit c3d-1jff screenshot shows extra sticks the OpenEye scene hid with "hide sticks, not resn TA1". The c3d-full-ui RDKit scene is built by code the page does not show (as on OpenEye). The rendering options table is duplicated in both blocks with no test that the two copies agree. The cnotebook RDKit engine logs "unrecognized bond type" twice when drawing a SMARTS with ~ bonds.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md Tasks 7, 8, 9, 15, 16, 17

# 2026-12-14: Docs engine switch: test and tooling gaps

Tests: the index count check could pass on repeated class strings; vitest leaves hashchange listeners attached across tests and prints a Node ExperimentalWarning; leakage_errors rebuilds the heading map per line; README details with a non-standard summary skip the pairing test, and the source checks skip .md files; the RDKit query-column example, numeric manifest actions, capture-script validation cases, the marimo early-exit branch, 1JFF cache reuse and concurrent cache misses have no tests; page snippets are not compared with the generator function bodies. Tooling: the manifest validator is duplicated between scripts/render_doc_examples.py and the tests and is looser than the capture script's per-verb contract; marimo and node subprocesses have no timeout; capture_doc_screens.mjs mishandles a symlinked argv path, a non-string verb, a failing browser.close() and an empty job list; generated table HTML embeds the RDKit version in PNG metadata, so --check reports stale under another RDKit release; a fragment-driven switch leaves a stale ?engine= in the URL; the CI docs job tests only the newest Sphinx.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md Tasks 1-7, 10, 12, 17

# 2026-12-14: Docs engine switch: back-forward restore polish

On a back-forward restore, engine-switch.js applies the stored engine and then reveals the fragment target, so a page that ends on the same engine can still jump from the restored scroll position to the anchor; computing the winning engine first and scrolling only when the visible engine changes would avoid that. No vitest test covers a restore where storage already matches the current engine but the fragment target sits in the hidden block. The installation.rst heading "OpenEye Toolkits License" now sits above an RDKit block saying no license is needed; a neutral heading would read better, at the cost of the #openeye-toolkits-license anchor.

Source: [docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md](docs/hyperpowers/specs/2026-12-14-docs-engine-switch-design.md), docs/hyperpowers/plans/2026-12-14-docs-engine-switch.md, late-fix review of 8188d63

# 2026-12-15: Example layout test keeps its skip-until-written scaffolding

tests/test_examples_layout.py still describes (module docstring) and implements (_rdkit_counterpart) skipping RDKit checks while a counterpart file is missing. Every RDKit file now exists and test_rdkit_examples_are_the_fourteen_paths fails on a missing one, so the skip and its docstring sentence can go.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review

# 2026-12-15: OpenEye cluster examples describe a dropdown the grid no longer has

examples/openeye/03-clusters (both apps and both notebooks, Step 3) and the openeye block of docs/molgrid.rst "Viewing Clusters" describe a "Cluster" dropdown with pillboxes, but molgrid.js shows the same row of label buttons for both engines. The RDKit copies were corrected; fix the OpenEye examples and the docs block together.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review

# 2026-12-15: RDKit highlight example uses the default context

The single-molecule highlight cell of examples/rdkit/01-basics/pandas_jupyter.ipynb (cell 7) calls highlight_smarts with the default context, so its image lacks the 250x250 size and atom-index labels the OpenEye cell inherits from its options.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 2

# 2026-12-15: Derived style in the RDKit display-options example has no visible effect

examples/rdkit/01-basics/pandas_jupyter.ipynb cell 5 derives a style from get_style("openeye") as the brief asked, but RDKit atom notes cannot be coloured through a style, so nothing changes visibly and the cell comment overstates what the style does.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 2

# 2026-12-15: Polars SMARTS example highlights all patterns on every row

The polars basics examples (both engines) build the SMARTS column with pl.lit(["cc", "cnc", "ncn"]), a list[str] column, so every molecule gets all three patterns highlighted instead of one pattern per row as the prose suggests.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 3

# 2026-12-15: Typo "in defined in SMIRKS" in the query notebooks

The query notebook prose in examples/openeye and examples/rdkit 01-basics/pandas_query_jupyter.ipynb reads "reaction schemes in defined in SMIRKS". The RDKit copy keeps it because toolkit-neutral prose is copied unchanged; fix both.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 4

# 2026-12-15: RDKit MolGrid DataFrame grids have no title or text search

In examples/rdkit/02-molgrid/molgrid_jupyter.ipynb the IUPAC Name column became cLogP (spec rule), which left the DataFrame grids (cells 21, 25) with no string column, so no card title and no text-search field. Adding a common-name string column would restore both; it is a spec-level choice.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 5

# 2026-12-15: rdpandas/rdpolars read_sdf warns about a Title tag collision

Reading examples/assets/two_series.sdf with rdpandas or rdpolars read_sdf logs "SD tag 'Title' collides with the generated column 'Title'" and adds an empty "Title (SD tag)" column; both RDKit cluster notebooks carry the warning as stderr output. The behaviour is in rdpandas/rdpolars (pandas_extensions.py:572).

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 6

# 2026-12-15: warn() stacklevel in convert.py points into library code

cnotebook/core/convert.py:54 warns "lacks 3D coordinates" with a stacklevel that attributes the warning to library frames, so saved notebook output shows a library file path. examples/rdkit/04-c3d/c3d_jupyter.ipynb works around it with a process-wide warnings.formatwarning override in its first cell; fix the stacklevel, then remove the override.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, Task 7

# 2026-12-15: Home-directory paths in committed example files

examples/openeye/04-c3d/c3d_jupyter.ipynb saves stderr with an absolute path to an old worktree's convert.py under the user's home directory, and examples/assets/5FQD_ligand.sdf:140 and 6XK9_ligand.sdf:144 also carry home paths. All predate this branch; scrub them in a separate commit.

Source: [docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md](docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md), docs/hyperpowers/plans/2026-12-15-examples-rdkit.md, final review

# 2026-12-16: OpenEye PNGs on Linux carry no density metadata

On the Linux CI runners, OpenEye 2025.2.1 and 2026.1.0 write PNGs with neither the pHYs nor the eXIf density chunk they write on macOS (TestPngDensity::test_density_matches_openeye skips there), so an OpenEye PNG rendered at device pixel ratio 2 on a Linux server opens in image viewers, and in browsers outside cnotebook's sized HTML, at twice its intended size. RDKit PNGs always get 144 dpi through add_png_density() in cnotebook/engines/rdkit/display.py; applying the same stamp to OpenEye PNGs would fix it, but changes OpenEye output bytes.

Source: CI run 49888597919, python (both) jobs, tests/test_rdkit_render.py::TestPngDensity
