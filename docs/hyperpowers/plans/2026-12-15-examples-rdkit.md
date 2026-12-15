# Example Notebooks for Both Engines Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use hyperpowers:subagent-driven-development (recommended) or hyperpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. A correction added during execution that alters one of the spec's decisions names it: `Correction (<date>), decision <N> (<title>):`.

**Spec:** docs/hyperpowers/specs/2026-12-15-examples-rdkit-design.md

**Goal:** Move the 14 OpenEye examples into `examples/openeye/` and write a mirrored RDKit version of each under `examples/rdkit/`.

**Architecture:** Task 1 moves the OpenEye files with `git mv`, edits only their path lines, and adds `tests/test_examples_layout.py`, whose per-pair checks skip while an RDKit file is missing. Tasks 2-7 each write one group of RDKit examples, run them, and turn those skips into passes. Task 8 rewrites the README example sections, adds the changelog line and makes the layout test strict.

**Tech Stack:** Jupyter notebooks (nbformat 4, executed with nbclient 0.11 and ipykernel 7.4), marimo 0.26 apps, RDKit 2026.09, rdpandas 1.0, rdpolars 1.0, cnotebook, pytest.

## Global Constraints

- Layout (spec, Layout table): each of `examples/openeye/` and `examples/rdkit/` holds exactly these 14 relative paths: `01-basics/pandas_jupyter.ipynb`, `01-basics/pandas_marimo.py`, `01-basics/polars_jupyter.ipynb`, `01-basics/polars_marimo.py`, `01-basics/pandas_query_jupyter.ipynb`, `01-basics/pandas_svg_jupyter.ipynb`, `02-molgrid/molgrid_jupyter.ipynb`, `02-molgrid/molgrid_marimo.py`, `03-clusters/pandas_clusters_jupyter.ipynb`, `03-clusters/pandas_clusters_marimo.py`, `03-clusters/polars_clusters_jupyter.ipynb`, `03-clusters/polars_clusters_marimo.py`, `04-c3d/c3d_jupyter.ipynb`, `04-c3d/c3d_marimo.py`. `examples/assets/` does not change.
- Spec, verbatim: "Same sections, in the same order, with the same markdown headings. Same examples, on the same files from `examples/assets/`."
- Spec, verbatim: "Prose that names no toolkit is copied unchanged. Prose that names OpenEye objects or behaviour is rewritten for RDKit at the same depth".
- Spec, verbatim: "Where the docs (`docs/rendering.rst`, `docs/dataframes.rst`, `docs/molgrid.rst`, `docs/c3d.rst`) already have an RDKit block for the same example, the notebook code follows that block."
- Spec, verbatim: "No RDKit example imports `openeye`, `oepandas` or `oepolars`."
- Unavailable sections keep their heading. Design-unit sections say "Not available with RDKit: design units are OpenEye only" and load the protein (`examples/assets/9Q03_site.pdb`) and the ligand as separate molecules instead.
- An RDKit example that cannot be reproduced and is not covered by the spec's three listed exceptions (design units, IUPAC names, `update_docs`) or decision 9 (the query notebook) is reported as BLOCKED with the error. It is not given a note on the implementer's own judgment.
- Running an RDKit Jupyter notebook and saving its outputs (spec, Verification), from the repo root, inside the sandbox:
  `venv/bin/python -c "import sys,pathlib,nbformat,nbclient; p=pathlib.Path(sys.argv[1]); nb=nbformat.read(p,as_version=4); nbclient.NotebookClient(nb,kernel_name='python3',timeout=600,resources={'metadata':{'path':str(p.parent)}}).execute(); nbformat.write(nb,p)" <notebook>`
  A failing cell raises `nbclient.exceptions.CellExecutionError` and exits non-zero. `python3` resolves to `venv/share/jupyter/kernels/python3`, the venv interpreter.
- Running a marimo app: `venv/bin/python -m marimo export html <app> -o $TMPDIR/<name>.html -f`. Exit 0 means every cell ran; a failing cell prints "Export was successful, but some cells failed to execute" and exits 1.
- OpenEye execution checks need `OE_LICENSE`. Without it, report the check as not run, never as passed.
- The notebooks use `examples/` paths relative to their own directory: Jupyter notebooks through `Path("../..")`, marimo apps through `Path(__file__).parent.parent.parent`.
- Commits: no `Co-Authored-By` or other attribution line. Before each commit, `git diff --cached | python3 ~/.claude/scripts/realval-scan.py` prints `hits: 0`.
- **Merge-expected files:** `tests/test_examples_layout.py`

## Review Focus

1. A reader opens an RDKit notebook on GitHub. They expect it to have been run, with saved outputs and no traceback. Check 5 of `tests/test_examples_layout.py` (Task 1) enforces what the spec defines for each RDKit notebook as it lands: every code cell with non-empty source has an `execution_count`, the notebook has at least one output, and no output is an error. Each RDKit task's reviewer also compares displaying cells against the OpenEye notebook.
2. A reader runs an RDKit example without the OpenEye Toolkits installed. They expect no `openeye` import anywhere. Check 3 (Task 1) enforces it per file. The cluster examples also need scikit-learn, as the OpenEye ones already do; no extra declares it, and Task 8's README descriptions say so.
3. A reader follows a README link to an example. They expect the file to exist. Check 6 (Task 1, made strict in Task 8) enforces it.
4. Jupyter leaves `.ipynb_checkpoints` copies under `examples/`. The layout checks must ignore them. `test_example_files_skips_checkpoints_and_caches` (Task 1) pins that.
5. A heading inside an f-string in a marimo app is still a heading for parity. `test_markdown_headings_reads_marimo_fstrings_in_source_order` (Task 1) pins that.

## Grounding

- Test module shape (module docstring, `_REPO_ROOT`, module-level constants, plain `test_*` functions): `tests/test_docs_engine_switch.py:1-40`.
- README `<details>` pair form, with summaries `<summary><b>OpenEye Toolkits</b></summary>` and `<summary><b>RDKit</b></summary>`: `README.md:22-34`, checked by `tests/test_docs_engine_switch.py:660` (`test_readme_details_come_in_pairs`).
- Dev extra and its pinned test entry: `pyproject.toml:98` and `tests/test_packaging.py:49`.
- RDKit display customization: `docs/rendering.rst:142-180` (`make_depiction` with a derived style), and the RDKit callback rows near `docs/rendering.rst:414`.
- RDKit query columns: `docs/dataframes.rst:209-226`.
- RDKit C3D examples, including the separate protein-and-ligand alternative to design units: the `.. engine:: rdkit` blocks in `docs/c3d.rst` (lines 34, 94, 127, 160, 209, 251).
- RDKit MolGrid examples: the `.. engine:: rdkit` blocks in `docs/molgrid.rst` (lines 26, 59, 119, 138).
- Notebook-execution helper: none. There is no existing pattern; the commands live in Global Constraints.

---

### Task 1: Move the OpenEye examples and add the layout test

**Risk tier:** standard — moves 14 files, edits packaging metadata and adds a test module others rely on

**Depends on:** none

**Files:**
- Move (`git mv`): the 14 OpenEye files to `examples/openeye/<path>`, per the spec's Layout table (for example `examples/01-demo/pandas_jupyter_demo.ipynb` to `examples/openeye/01-basics/pandas_jupyter.ipynb`, `examples/examples-from-docs/c3d.ipynb` to `examples/openeye/04-c3d/c3d_jupyter.ipynb`, `examples/01-demo/c3d_interactive_demo.py` to `examples/openeye/04-c3d/c3d_marimo.py`)
- Modify: the path lines in the moved files only
- Modify: `pyproject.toml:98` (dev extra), `tests/test_packaging.py:49`
- Modify: `README.md` link targets in "Getting Started" and "Example Notebooks", old paths to the new `examples/openeye/` paths (the restructure is Task 8)
- Create: `tests/test_examples_layout.py`

**Interfaces:**
- Produces, in `tests/test_examples_layout.py`:
  - `EXAMPLE_PATHS: tuple[str, ...]`: the 14 relative paths from Global Constraints.
  - `ENGINE_DIRS = {"openeye": EXAMPLES / "openeye", "rdkit": EXAMPLES / "rdkit"}`, where `EXAMPLES = _REPO_ROOT / "examples"`.
  - `example_files(root: Path) -> set[str]`: POSIX paths relative to `root` of every `.ipynb` and `.py` file under it. It skips any path with a component that starts with `.` or equals `__pycache__`.
  - `markdown_headings(path: Path) -> list[str]`: the spec's check-4 algorithm.
  - `readme_example_links(text: str) -> list[str]`: targets of Markdown links `](examples/...)` in order.
  - `openeye_imports(path: Path) -> list[str]`: lines matching `^\s*(import|from)\s+(openeye|oepandas|oepolars)\b`, read from the code cells of a notebook or from a `.py` file.

- [ ] **Step 1: Write the helper tests** in `tests/test_examples_layout.py`:

```python
def test_example_files_skips_checkpoints_and_caches(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "a" / "x.py").write_text("")
    (tmp_path / "a" / ".ipynb_checkpoints").mkdir()
    (tmp_path / "a" / ".ipynb_checkpoints" / "x-checkpoint.py").write_text("")
    (tmp_path / "__pycache__").mkdir(); (tmp_path / "__pycache__" / "y.py").write_text("")
    (tmp_path / "b.ipynb").write_text("{}"); (tmp_path / "c.sdf").write_text("")
    assert example_files(tmp_path) == {"a/x.py", "b.ipynb"}

def test_markdown_headings_reads_jupyter_markdown_and_skips_fences(tmp_path):
    # notebook: markdown "# A\n```\n# not a heading\n```\n## B", a code cell "# comment", markdown "### C"
    assert markdown_headings(nb_path) == ["# A", "## B", "### C"]

def test_markdown_headings_reads_marimo_fstrings_in_source_order(tmp_path):
    # app with, in this source order: mo.md(r"""\n    # Title\n    """), mo.md(f"""\n    ### Selected {n}\n    """),
    # a code comment "# not markdown", mo.md("## Last")
    assert markdown_headings(app_path) == ["# Title", "### Selected {}", "## Last"]

def test_openeye_imports_finds_toolkit_imports(tmp_path):
    # .py with "import oepandas as oepd", "from openeye import oechem", "import rdpandas", "# import openeye"
    assert openeye_imports(py_path) == ["import oepandas as oepd", "from openeye import oechem"]
```

- [ ] **Step 2: Write the repository tests:**

```python
def test_openeye_examples_are_the_fourteen_paths():
    assert example_files(ENGINE_DIRS["openeye"]) == set(EXAMPLE_PATHS)

def test_no_example_files_outside_engine_dirs():
    stray = {p for p in example_files(EXAMPLES) if p.split("/")[0] not in {"openeye", "rdkit", "assets"}}
    assert stray == set()

def test_readme_example_links_resolve():
    links = readme_example_links((_REPO_ROOT / "README.md").read_text())
    assert links and all((_REPO_ROOT / t).is_file() for t in links)

@pytest.mark.parametrize("rel", EXAMPLE_PATHS)
def test_rdkit_example_has_no_openeye_imports(rel):   # skips while examples/rdkit/<rel> is missing
    assert openeye_imports(ENGINE_DIRS["rdkit"] / rel) == []

@pytest.mark.parametrize("rel", EXAMPLE_PATHS)
def test_pair_headings_match(rel):                    # skips while examples/rdkit/<rel> is missing
    assert markdown_headings(ENGINE_DIRS["rdkit"] / rel) == markdown_headings(ENGINE_DIRS["openeye"] / rel)

@pytest.mark.parametrize("rel", [p for p in EXAMPLE_PATHS if p.endswith(".ipynb")])
def test_rdkit_notebook_is_executed(rel):             # skips while missing
    # every code cell with non-empty source has an execution_count; the notebook has >= 1 output in total;
    # no output has output_type == "error"
```

Each skip message names the missing path, as `pytest.skip(f"examples/rdkit/{rel} not written yet")`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest tests/test_examples_layout.py -q`
Expected: the helper tests fail (helpers not defined), and `test_openeye_examples_are_the_fourteen_paths` fails (the files have not moved).

- [ ] **Step 4: Implement the helpers.** `markdown_headings` follows spec check 4 exactly. Notebook headings come from markdown cells in cell order. In marimo files, the first argument of every `mo.md(...)` call is a `Constant` string used as is, or a `JoinedStr` rebuilt from its `Constant` parts with each `FormattedValue` as `{}`. Each text goes through `textwrap.dedent`, calls are sorted by `(lineno, col_offset)`, and fenced code is skipped.

- [ ] **Step 5: Move the files and fix their paths.** Run `git mv` for each of the 14 rows. In each moved file, edit only the lines that locate `examples/` or `docs/`:
  - `Path("..")` becomes `Path("../..")` in the notebooks;
  - `Path(__file__).parent.parent` becomes `Path(__file__).parent.parent.parent` in the apps;
  - `DOCS_STATIC_DIRECTORY = Path("../../docs/_static")` becomes `Path("../../../docs/_static")` in `c3d_jupyter.ipynb`.

  Edit notebooks as text: replace the exact path string inside its JSON source line, and leave the rest of the file alone. Rewriting through `nbformat` can reformat the JSON, so don't use it here. Then run `git diff -M --stat master` (each file shows as a rename) and `git diff -M master -- examples/openeye`. Every changed line must be a path line; report the count.

- [ ] **Step 6: Update the README links and the dev extra.**
  - Point every `examples/01-demo/...`, `examples/02-molgrid/...` and `examples/03-clusters/...` link target in `README.md` at its new `examples/openeye/...` path. Change nothing else in the README.
  - Change `dev` in `pyproject.toml` to `["invoke", "build", "twine", "pytest", "ruff~=0.16.6", "mypy~=2.3.1", "nbclient", "ipykernel"]`.
  - Add `"nbclient": "", "ipykernel": ""` to the `dev` entry in `tests/test_packaging.py:49`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `venv/bin/python -m pytest tests/test_examples_layout.py tests/test_packaging.py tests/test_docs_engine_switch.py -q`
Expected: PASS, with the parametrized RDKit cases skipped (36 skips: 14 + 14 + 8).

- [ ] **Step 8: Check that the moved OpenEye examples still run.**
  - Execute each of the 8 OpenEye notebooks in memory, with `NotebookClient(..., resources={'metadata': {'path': <its directory>}}).execute()` and no write-back, so the committed outputs stay as they are. This is the spec's temporary-copy check with no copy written.
  - Run all 6 OpenEye marimo apps with the export command from Global Constraints.
  - Expected: no errors. A failure that the path edit did not cause, such as an error the original location also gives, is reported with its traceback. It is not fixed, because the spec allows only path edits.
  - Run `git status --short examples/` afterwards to confirm no notebook was rewritten.

- [ ] **Step 9: Commit**

```bash
git add -A examples/openeye tests/test_examples_layout.py tests/test_packaging.py pyproject.toml README.md
git status --short   # the old example paths show as renames, nothing else unexpected
git commit -m "examples: move the OpenEye examples under examples/openeye and add the layout test"
```

### Task 2: RDKit pandas basics

**Risk tier:** low — documentation: example notebooks with no library code, run and reviewed

**Depends on:** Task 1

**Files:**
- Create: `examples/rdkit/01-basics/pandas_jupyter.ipynb`, `examples/rdkit/01-basics/pandas_marimo.py`
- Read: `examples/openeye/01-basics/pandas_jupyter.ipynb`, `examples/openeye/01-basics/pandas_marimo.py`, `docs/rendering.rst`, `docs/dataframes.rst`

**Interfaces:**
- Consumes: `tests/test_examples_layout.py` checks 3-5 (Task 1), which run for these two paths once they exist.

- [ ] **Step 1: Write the notebook.** It has the OpenEye notebook's headings, in order, with the same examples. The mapping:
  - SMILES parsing becomes `Chem.MolFromSmiles`.
  - The display-options example becomes `make_depiction` with a derived style, as in `docs/rendering.rst:142-180`. Atom-index labels use the RDKit callback route documented near `docs/rendering.rst:414`.
  - `OESubSearch` highlighting becomes the `chem.highlight` SMARTS route from `docs/dataframes.rst`.
  - Frames are read with `rdpandas.read_smi`.
  - `OECount(x, OEIsHeavy())` becomes `x.GetNumHeavyAtoms()`.
  - Alignment uses `Chem.MolFromMolFile(str(EXAMPLES_ROOT_DIRECTORY / "assets" / "egfr_template.mol"))` as the template, with `EXAMPLES_ROOT_DIRECTORY = Path("../..")` as in the OpenEye notebook, and follows the docs' RDKit alignment block. Every asset is read through that variable, never by bare file name.
  - Fingerprints use rdpandas `create_fingerprints`.
  - "Design Units" and "Design Unit DataFrames" keep their headings with the unavailable note and the separate-molecules alternative.
- [ ] **Step 2: Run it** with the notebook command from Global Constraints. Expected: exit 0, outputs saved.
- [ ] **Step 3: Write the marimo app** from the OpenEye app the same way, with the same `mo.md` headings in the same order. Run it with the export command. Expected: exit 0.
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS, and the `01-basics/pandas_jupyter.ipynb` and `01-basics/pandas_marimo.py` cases now run instead of skipping.
- [ ] **Step 5: Commit** both files: `git commit -m "examples: add the RDKit pandas basics notebook and app"`.

### Task 3: RDKit polars basics

**Risk tier:** low — documentation: example notebooks with no library code, run and reviewed

**Depends on:** Task 2

**Files:**
- Create: `examples/rdkit/01-basics/polars_jupyter.ipynb`, `examples/rdkit/01-basics/polars_marimo.py`
- Read: `examples/openeye/01-basics/polars_jupyter.ipynb`, `examples/openeye/01-basics/polars_marimo.py`, `examples/rdkit/01-basics/pandas_jupyter.ipynb` and `examples/rdkit/01-basics/pandas_marimo.py` (for RDKit code that already works), `docs/dataframes.rst` (polars sections)

**Interfaces:**
- Consumes: the RDKit translations in `examples/rdkit/01-basics/pandas_jupyter.ipynb` and `pandas_marimo.py` (Task 2); layout checks 3-5 (Task 1).

- [ ] **Step 1: Write the notebook** from the OpenEye polars notebook. It keeps the same headings in order, uses `rdpolars` (`read_smi`, the polars `chem` namespace), and treats design units as in Global Constraints. Polars-specific code (expressions, `with_columns`) follows the OpenEye polars notebook.
- [ ] **Step 2: Run it** with the notebook command. Expected: exit 0, outputs saved.
- [ ] **Step 3: Write and run the marimo app** with the export command. Expected: exit 0.
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS, and the two new paths' cases run.
- [ ] **Step 5: Commit:** `git commit -m "examples: add the RDKit polars basics notebook and app"`.

### Task 4: RDKit query and SVG notebooks

**Risk tier:** low — documentation: two short example notebooks

**Depends on:** Task 1

**Files:**
- Create: `examples/rdkit/01-basics/pandas_query_jupyter.ipynb`, `examples/rdkit/01-basics/pandas_svg_jupyter.ipynb`
- Read: the two OpenEye notebooks at the same paths, `docs/dataframes.rst:209-226`

**Interfaces:**
- Consumes: layout checks 3-5 (Task 1).

- [ ] **Step 1: Write the query notebook** per spec decision 9.
  - It keeps the OpenEye notebook's one heading and its steps: build the frame, convert with `as_query`, set the render options with `structure_scale=1.5`, display.
  - The query column holds a SMARTS pattern for each of the five reactions' reacting groups (amide coupling, esterification, N-alkylation, Suzuki coupling, Boc deprotection), and one sentence says rdpandas query columns hold SMARTS, not reaction SMIRKS.
  - One further cell, with no heading, parses the OpenEye notebook's five SMIRKS with `rdChemReactions.ReactionFromSmarts` and draws each with `rdMolDraw2D.MolDraw2DSVG(...).DrawReaction(...)`, displayed as SVG.
- [ ] **Step 2: Write the SVG notebook.** It keeps the same two headings, sets `cnotebook.cnotebook_context.get().image_format = "svg"`, reads `egfr.smi` with `rdpandas.read_smi`, and shows `Chem.MolFromSmiles("n1cnccc1")`.
- [ ] **Step 3: Run both** with the notebook command. Expected: exit 0, outputs saved, and every query cell in the frame renders (no empty cell).
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS.
- [ ] **Step 5: Commit:** `git commit -m "examples: add the RDKit query and SVG notebooks"`.

### Task 5: RDKit MolGrid notebook and app

**Risk tier:** low — documentation: example notebooks with no library code, run and reviewed

**Depends on:** Task 1

**Files:**
- Create: `examples/rdkit/02-molgrid/molgrid_jupyter.ipynb`, `examples/rdkit/02-molgrid/molgrid_marimo.py`
- Read: the two OpenEye files at the same paths, `docs/molgrid.rst`

**Interfaces:**
- Consumes: layout checks 3-5 (Task 1).

- [ ] **Step 1: Write the notebook**, keeping the OpenEye notebook's headings in order. The mapping:
  - `OESetSDData(mol, "MW", ...)` and `"Formula"` become `mol.SetProp("MW", f"{Descriptors.MolWt(mol):.2f}")` and `mol.SetProp("Formula", rdMolDescriptors.CalcMolFormula(mol))`.
  - In the DataFrame section, `oeiupac.OECreateIUPACName` becomes a `"cLogP"` column from `Crippen.MolLogP`, with one sentence saying RDKit has no IUPAC name generator.
  - `OECalculateMolecularWeight` becomes `Descriptors.MolWt`.
  - `oemolprop` HBA/HBD become `rdMolDescriptors.CalcNumHBA` and `CalcNumHBD`.
  - Titles use `mol.SetProp("_Name", ...)`.
- [ ] **Step 2: Run it** with the notebook command. Expected: exit 0, outputs saved.
- [ ] **Step 3: Write and run the marimo app.** It keeps the OpenEye app's `mo.md` headings, including those in f-strings. The `get_selection()` row of its API table reads `List[Chem.Mol]`, and selected titles come from `mol.GetProp("_Name")`. Run it with the export command. Expected: exit 0.
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS.
- [ ] **Step 5: Commit:** `git commit -m "examples: add the RDKit MolGrid notebook and app"`.

### Task 6: RDKit cluster viewing

**Risk tier:** low — documentation: example notebooks with no library code, run and reviewed

**Depends on:** Task 1

**Files:**
- Create: `examples/rdkit/03-clusters/pandas_clusters_jupyter.ipynb`, `pandas_clusters_marimo.py`, `polars_clusters_jupyter.ipynb`, `polars_clusters_marimo.py`
- Read: the four OpenEye files at the same paths

**Interfaces:**
- Consumes: layout checks 3-5 (Task 1).

- [ ] **Step 1: Write the two notebooks.**
  - Read `two_series.sdf` with `rdpandas.read_sdf` / `rdpolars.read_sdf`.
  - Fingerprints come from `create_numpy_fingerprints`, whose keyword arguments follow the rdpandas/rdpolars signature. The OpenEye comment about `oegraphsim.OEFPAtomType_` values becomes the RDKit equivalent.
  - Clustering uses scikit-learn `HDBSCAN(copy=False)` on the fingerprint list, as in the OpenEye notebooks.
  - The grid comes from `df.chem.molgrid(...)` with the cluster column.
  - The prose saying `create_fingerprints` returns `OEFingerPrint` objects names the rdpandas fingerprint type instead.
- [ ] **Step 2: Run both** with the notebook command. Expected: exit 0, outputs saved.
- [ ] **Step 3: Write and run the two marimo apps** with the export command. Expected: exit 0 for each.
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS.
- [ ] **Step 5: Commit:** `git commit -m "examples: add the RDKit cluster viewing notebooks and apps"`.

### Task 7: RDKit C3D notebook and app

**Risk tier:** low — documentation: example notebooks with no library code, run and reviewed

**Depends on:** Task 1

**Files:**
- Create: `examples/rdkit/04-c3d/c3d_jupyter.ipynb`, `examples/rdkit/04-c3d/c3d_marimo.py`
- Read: the two OpenEye files at the same paths, and the `.. engine:: rdkit` blocks of `docs/c3d.rst`

**Interfaces:**
- Consumes: layout checks 3-5 (Task 1).

- [ ] **Step 1: Write the notebook.** It keeps the OpenEye notebook's headings and examples. The code follows the RDKit blocks of `docs/c3d.rst`:
  - benzene comes from SMILES with 3D coordinates;
  - the two ligands come from `Chem.MolFromMolFile(..., removeHs=False)`;
  - the surfaces example uses `Chem.MolFromPDBFile(str(EXAMPLES_ASSETS_DIRECTORY / "9Q03_site.pdb"))`.

  Every asset is read through the notebook's `EXAMPLES_ASSETS_DIRECTORY` (`Path("../..") / "assets"`, as in the OpenEye notebook after Task 1), never by bare file name.

  "Adding Design Units" keeps its heading with the unavailable note, and adds the protein (`9Q03_site.pdb`) and a ligand as separate molecules. "Full Viewer" builds on those separate molecules. The `update_docs` flag cell and every "Replace the documentation snippet" cell are left out (spec), along with the intro sentence about generating docs HTML.
- [ ] **Step 2: Run it** with the notebook command. Expected: exit 0, outputs saved.
- [ ] **Step 3: Write and run the marimo app** from the OpenEye `c3d_marimo.py`. It keeps every `mo.md` heading of the OpenEye app in source order (six today, from "# Interactive 3D Viewer" and "## Table of Contents" to "Saving a Static Copy"); `test_pair_headings_match` is the authority. The scene uses the separate protein and ligand where the OpenEye app loads the design unit. Run it with the export command. Expected: exit 0.
- [ ] **Step 4: Run** `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: PASS.
- [ ] **Step 5: Commit:** `git commit -m "examples: add the RDKit C3D notebook and app"`.

### Task 8: README, changelog and the strict layout checks

**Risk tier:** low — documentation and test-only changes

**Depends on:** Task 2, Task 3, Task 4, Task 5, Task 6, Task 7

**Files:**
- Modify: `README.md` ("Getting Started" and "Example Notebooks"), `CHANGELOG.md`, `tests/test_examples_layout.py`

**Interfaces:**
- Consumes: `EXAMPLE_PATHS`, `ENGINE_DIRS`, `example_files`, `readme_example_links` (Task 1).

- [ ] **Step 1: Write the strict tests:**

```python
def test_rdkit_examples_are_the_fourteen_paths():
    assert example_files(ENGINE_DIRS["rdkit"]) == set(EXAMPLE_PATHS)

def test_readme_example_notebooks_section_links_every_example():
    # text of README.md from the "## Example Notebooks" heading to the next "## " heading
    expected = {f"examples/{engine}/{rel}" for engine in ("openeye", "rdkit") for rel in EXAMPLE_PATHS}
    assert set(readme_example_links(section)) == expected   # 28 paths
```

- [ ] **Step 2: Run it** with `venv/bin/python -m pytest tests/test_examples_layout.py -q`. Expected: `test_readme_example_notebooks_section_links_every_example` fails, because the README lists only the OpenEye files the old list had.
- [ ] **Step 3: Rewrite the two README sections** per the spec's "README and changelog" section.
  - "Getting Started": the table becomes a closed `<details>` pair in the form at `README.md:22-34`, OpenEye first, each with a blank line after `<summary>` and before `</details>`. Each block holds its engine's table of the same 6 entries (pandas, polars and MolGrid; Jupyter and marimo).
  - "Example Notebooks": the same pair form. Each block lists all 14 of its engine's files, each with a one-line description. The OpenEye descriptions keep the README's existing wording where a file already had one. The four cluster entries in each block say they also need scikit-learn (`pip install scikit-learn`).
  - The two sentences saying the notebooks use the OpenEye Toolkits are replaced with one saying every example exists for OpenEye and for RDKit.
- [ ] **Step 4: Add the changelog line** under `## [Unreleased]` / `### Added` in `CHANGELOG.md`: `- Examples: reorganized into \`examples/openeye/\` and \`examples/rdkit/\`; every example has an RDKit version`.
- [ ] **Step 5: Run the checks.**
  - `venv/bin/python -m pytest tests/test_examples_layout.py tests/test_docs_engine_switch.py tests/test_docs.py tests/test_packaging.py -q`. Expected: PASS with no skips in `test_examples_layout.py`.
  - `venv/bin/python -m pytest -q`. Expected: PASS.
  - `ruff check tests/test_examples_layout.py` is clean.
- [ ] **Step 6: Commit:** `git commit -m "docs: list both engines' examples in the README"`.
