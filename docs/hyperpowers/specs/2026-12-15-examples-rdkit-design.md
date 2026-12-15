# Example notebooks for both engines: design

## Goal

Reorganize `examples/` so that every example exists for both engines, the OpenEye Toolkits and RDKit, in two mirrored trees. The OpenEye examples move unchanged apart from their asset paths. Each new RDKit example follows its OpenEye original section by section, and says so where RDKit has no equivalent.

## Current state

`examples/` holds 14 examples, all using the OpenEye Toolkits, plus shared data:

| Current path | Kind |
|---|---|
| `examples/01-demo/pandas_jupyter_demo.ipynb` | Jupyter, run, outputs saved |
| `examples/01-demo/pandas_marimo_demo.py` | marimo |
| `examples/01-demo/polars_jupyter_demo.ipynb` | Jupyter |
| `examples/01-demo/polars_marimo_demo.py` | marimo |
| `examples/01-demo/pandas_jupyter_query_demo.ipynb` | Jupyter |
| `examples/01-demo/pandas_jupyter_svgs.ipynb` | Jupyter |
| `examples/01-demo/c3d_interactive_demo.py` | marimo |
| `examples/02-molgrid/molgrid_jupyter_demo.ipynb` | Jupyter |
| `examples/02-molgrid/molgrid_marimo_demo.py` | marimo |
| `examples/03-clusters/pandas_jupyter_cluster_viewing.ipynb` | Jupyter |
| `examples/03-clusters/pandas_marimo_cluster_viewing.py` | marimo |
| `examples/03-clusters/polars_jupyter_cluster_viewing.ipynb` | Jupyter |
| `examples/03-clusters/polars_marimo_cluster_viewing.py` | marimo |
| `examples/examples-from-docs/c3d.ipynb` | Jupyter; its `update_docs` flag rewrites `docs/_static/c3d-*.html` |

`examples/assets/` holds the data files. Tests (`tests/test_render.py`, `tests/test_core_formatters.py`, `tests/test_core_render_engine.py`, `tests/test_c3d_convert.py`), `docs/c3d.rst`, `docs/rendering.rst` and `README.md` read files from it by path. `README.md` links to 11 of the example files, in "Getting Started" and "Example Notebooks".

## Design

### Layout

`examples/assets/` stays where it is, unchanged. Two engine directories hold the same 14 relative paths:

| New path under `examples/openeye/` and `examples/rdkit/` | OpenEye source |
|---|---|
| `01-basics/pandas_jupyter.ipynb` | `01-demo/pandas_jupyter_demo.ipynb` |
| `01-basics/pandas_marimo.py` | `01-demo/pandas_marimo_demo.py` |
| `01-basics/polars_jupyter.ipynb` | `01-demo/polars_jupyter_demo.ipynb` |
| `01-basics/polars_marimo.py` | `01-demo/polars_marimo_demo.py` |
| `01-basics/pandas_query_jupyter.ipynb` | `01-demo/pandas_jupyter_query_demo.ipynb` |
| `01-basics/pandas_svg_jupyter.ipynb` | `01-demo/pandas_jupyter_svgs.ipynb` |
| `02-molgrid/molgrid_jupyter.ipynb` | `02-molgrid/molgrid_jupyter_demo.ipynb` |
| `02-molgrid/molgrid_marimo.py` | `02-molgrid/molgrid_marimo_demo.py` |
| `03-clusters/pandas_clusters_jupyter.ipynb` | `03-clusters/pandas_jupyter_cluster_viewing.ipynb` |
| `03-clusters/pandas_clusters_marimo.py` | `03-clusters/pandas_marimo_cluster_viewing.py` |
| `03-clusters/polars_clusters_jupyter.ipynb` | `03-clusters/polars_jupyter_cluster_viewing.ipynb` |
| `03-clusters/polars_clusters_marimo.py` | `03-clusters/polars_marimo_cluster_viewing.py` |
| `04-c3d/c3d_jupyter.ipynb` | `examples-from-docs/c3d.ipynb` |
| `04-c3d/c3d_marimo.py` | `01-demo/c3d_interactive_demo.py` |

After the change, `examples/` contains only `assets/`, `openeye/` and `rdkit/` (untracked caches such as `__pycache__` aside). The old directories `01-demo`, `02-molgrid`, `03-clusters` and `examples-from-docs` are gone. No `examples/README.md` is added; the main `README.md` is the index.

### Moving the OpenEye examples

Each OpenEye file moves with `git mv` to its new path under `examples/openeye/`, so history follows it. The files sit one directory deeper, so the lines that locate `examples/assets/` (and, in `c3d_jupyter.ipynb`, `docs/_static/`) gain one parent step: `Path("..")` becomes `Path("../..")` in the Jupyter notebooks, `Path(__file__).parent.parent` becomes `Path(__file__).parent.parent.parent` in the marimo apps, and the C3D notebook's `DOCS_STATIC_DIRECTORY = Path("../../docs/_static")` becomes `Path("../../../docs/_static")`. No other line changes: prose, code and the saved outputs of the Jupyter notebooks stay as they are, and the notebooks are not re-run for the commit. A path line is the only kind of change `git diff -M` may show for a moved OpenEye file.

### Writing the RDKit examples

Each file under `examples/rdkit/` mirrors the OpenEye file at the same relative path:

- Same sections, in the same order, with the same markdown headings. Same examples, on the same files from `examples/assets/`.
- Prose that names no toolkit is copied unchanged. Prose that names OpenEye objects or behaviour is rewritten for RDKit at the same depth; for example, the passage about OpenEye's `oechem.OEGraphMol; proxy of ...` string describes RDKit's default representation instead.
- Code uses RDKit and the RDKit DataFrame packages: `Chem.MolFromSmiles`, `Chem.MolFromMolFile` and `Chem.MolFromPDBFile` for molecules; `rdpandas` / `rdpolars` `read_smi` and `read_sdf` for frames; `as_query`, `create_fingerprints` and `create_numpy_fingerprints` from those packages; cnotebook's `chem` namespace for highlighting, alignment and `molgrid`; `RDKitDisplay` render callbacks for display customization such as atom-index labels and highlighting; `MolGrid` on `Chem.Mol` with data set through `SetProp`; RDKit descriptors in place of `OECalculateMolecularWeight`, `OEMolecularFormula` and the `oemolprop` hydrogen-bond counts. Where the docs (`docs/rendering.rst`, `docs/dataframes.rst`, `docs/molgrid.rst`, `docs/c3d.rst`) already have an RDKit block for the same example, the notebook code follows that block.
- No RDKit example imports `openeye`, `oepandas` or `oepolars`.
- Every RDKit Jupyter notebook is run top to bottom in the project venv and committed with its outputs.

Where RDKit has no equivalent, the section stays, with its heading:

- **Design units** (`.oedu`: the Design Units and Design Unit DataFrames sections of both basics notebooks and apps, the design-unit sections of both C3D files): the section says "Not available with RDKit: design units are OpenEye only", and shows the alternative the docs give, loading the protein (`examples/assets/9Q03_site.pdb`) and the ligand as separate molecules. The C3D Full Viewer and later examples that build on the design unit use those separate molecules.
- **IUPAC names** (`oeiupac` in the MolGrid notebook): the column is replaced with an RDKit-computed property, with one sentence saying RDKit has no IUPAC name generator.
- **`update_docs`** (the cells in `c3d_jupyter.ipynb` that rewrite `docs/_static/c3d-*.html`): kept only in the OpenEye copy. The RDKit copy leaves them out, because the RDKit docs outputs come from `scripts/render_doc_examples.py`. The flag and its cells are not headings, so the heading lists still match.

Assumption: every non-design-unit, non-IUPAC example in the 14 OpenEye files has a working RDKit equivalent through rdpandas, rdpolars and cnotebook's RDKit engine, validate via running each RDKit example during its implementation task. An example that cannot be reproduced is reported, not skipped silently, and gets the same "Not available with RDKit" treatment only with the user's agreement.

### README and changelog

- `README.md` "Getting Started": the examples table becomes a closed `<details>` pair in the README's existing form (`<summary><b>OpenEye Toolkits</b></summary>` first, then `<summary><b>RDKit</b></summary>`), each with the table for its engine's files. The sentence "The example notebooks use the OpenEye Toolkits. ..." is replaced with one saying every example exists for both engines.
- `README.md` "Example Notebooks": the lists link both engines' files in the same `<details>` pair form, and the sentence "These notebooks use the OpenEye Toolkits; ..." is replaced in the same way. Every example file appears in each engine's list, including the files the current list leaves out.
- `CHANGELOG.md`, under `## [Unreleased]` / `### Added`: "Examples: reorganized into `examples/openeye/` and `examples/rdkit/`; every example has an RDKit version".
- Paths into `examples/assets/` elsewhere (tests, docs, README code) do not change.

## Verification

A new test module, `tests/test_examples_layout.py`, runs in the normal suite with no kernel and no OpenEye license:

The checks below consider only example files: `.ipynb` and `.py` files under `examples/`, leaving out any path with a component that starts with `.` (such as `.ipynb_checkpoints`) or is `__pycache__`. Editors and Jupyter leave such ignored files behind, and they are not examples.

1. The sets of example files under `examples/openeye/` and `examples/rdkit/`, as relative paths, are equal, and each set is exactly the 14 paths in the layout table.
2. No example file lies outside `examples/openeye/`, `examples/rdkit/` and `examples/assets/`.
3. No file under `examples/rdkit/` contains an import of `openeye`, `oepandas` or `oepolars`.
4. For each pair, the ordered lists of markdown headings are equal. A heading is a line starting with `#` in a Jupyter markdown cell, or in the text passed as the first argument to `mo.md(...)` in a marimo app, excluding lines inside fenced code blocks. Marimo text is read with `ast`: a plain string literal is used as is; an f-string (`ast.JoinedStr`) is rebuilt from its literal parts, with each formatted value replaced by the placeholder `{}`, so headings in f-strings (for example "### Selected Molecules" in the MolGrid app) are found; the text is then passed through `textwrap.dedent`, because marimo indents it. Order is source order: cells in notebook order, and `mo.md` calls sorted by line and column, since `ast.walk` does not visit in source order. Today the OpenEye marimo apps have between 5 and 16 headings each counting plain literals only; the check compares whatever each OpenEye file has.
5. In every RDKit Jupyter notebook, every code cell with non-empty source has an `execution_count`, the notebook has at least one output in total, and no output has type `error`.
6. Every relative link in `README.md` whose target starts with `examples/` points to an existing file, and the links in the README's "Example Notebooks" section cover all 28 example paths: the 14 under `examples/openeye/` and the 14 under `examples/rdkit/`.

Checks run during implementation, not in the suite:

- Prerequisites. The execution checks run in the project venv (`venv/bin/python`), which needs `nbclient` and `ipykernel` (the venv today has nbclient 0.11.0 and ipykernel 7.4.0). The `dev` extra in `pyproject.toml` gains `nbclient` and `ipykernel`, and the `dev` entry in `tests/test_packaging.py` is updated to match, so `pip install -e ".[dev,all]"` gives a venv that can run them. Notebooks are executed by `nbclient.NotebookClient` with `kernel_name="python3"`, started from `venv/bin/python` so the kernel is that interpreter, and with the working directory set to the notebook's own directory (`resources={"metadata": {"path": <dir>}}`). The OpenEye checks also need a valid OpenEye license (`OE_LICENSE`); if it is missing, that check is reported as not run, never as passed.
- Each RDKit Jupyter notebook is executed this way and saved with its outputs.
- Each moved OpenEye Jupyter notebook is executed from a temporary copy placed at the same depth (so its relative paths resolve), with no errors; the committed file keeps its old outputs.
- All 12 marimo apps, both engines, run with `marimo export html` from the project venv with no cell errors.
- The existing docs checks still pass: `tests/test_docs_engine_switch.py` (README `<details>` pairing included) and `tests/test_docs.py`.

## Decisions

1. **Engine directories at the top.** `examples/openeye/` and `examples/rdkit/` with identical relative paths. Rejected: topic directories with engine subdirectories (an RDKit-only reader opens `openeye/` in every topic) and the engine in each file name (twice the files per directory, long names). Chosen because a reader picks a toolkit once and a missing counterpart is visible.
2. **Keep and mirror the three outliers.** The query and SVG notebooks stay as separate `01-basics` notebooks, and the docs C3D notebook becomes `04-c3d/c3d_jupyter.ipynb`. Rejected: folding the small notebooks into the basics notebooks (larger notebooks, more output churn) and moving the docs notebook to `scripts/` (the C3D Jupyter tutorial would lose its mirror). Chosen because nothing is lost and the trees stay file for file.
3. **New, shorter names.** The `_demo` suffix is dropped and the cluster files become `*_clusters_*`. Rejected: keeping the old names, which would leave mismatched naming inside `04-c3d`.
4. **RDKit notebooks committed with outputs.** Rejected: committing them cleared (GitHub would show results for OpenEye only). Chosen to match the OpenEye notebooks; running them also proves they work.
5. **OpenEye files moved, not re-run.** Only the path lines change. Rejected: re-running them, which churns MB of outputs for no content change.
6. **Unavailable sections keep their heading and a note.** Rejected: dropping them from the RDKit files, which hides the alternative and breaks heading parity.
7. **Execution checks stay out of the suite.** A fast layout test enforces the structure; execution is checked during implementation. Rejected: a slow marked test that runs every RDKit example, which costs minutes and a kernel per run.
8. **No `examples/README.md`.** The main `README.md` already indexes the examples.
9. **RDKit query notebook uses SMARTS, plus a drawn-reactions cell.** rdpandas `as_query` cannot read reaction SMIRKS (all five reactions in the OpenEye query notebook come back as empty queries with "Could not convert query from 'smarts'"), and neither cnotebook nor rdpandas renders `rdChemReactions.ChemicalReaction` objects in a column. The RDKit `01-basics/pandas_query_jupyter.ipynb` keeps the OpenEye notebook's heading and steps, with a SMARTS query column for each reaction's reacting groups and one sentence saying rdpandas query columns hold SMARTS, not reaction SMIRKS; one further cell (no heading) parses the same five SMIRKS with `rdChemReactions.ReactionFromSmarts` and draws them with `rdMolDraw2D.MolDraw2DSVG.DrawReaction`. Chosen by the user ("Use SMARTS patterns", asking about rdChemReactions). Rejected: a note with no example, and adding reaction support to rdpandas and cnotebook first.
