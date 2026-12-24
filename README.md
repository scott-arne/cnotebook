# CNotebook

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![OpenEye Toolkits](https://img.shields.io/badge/OpenEye-2025.2.1+-green.svg)](https://www.eyesopen.com/toolkits)
[![RDKit](https://img.shields.io/badge/RDKit-2025.09.2+-green.svg)](https://www.rdkit.org)

**Author:** Scott Arne Johnson ([scott.arne.johnson@gmail.com](mailto:scott.arne.johnson@gmail.com))

**Documentation:** https://cnotebook.readthedocs.io/en/latest/

CNotebook provides chemistry visualization for Jupyter Notebooks and Marimo using the OpenEye Toolkits or RDKit.
Import the package and your molecular data will automatically render as chemical structures without additional
configuration.

Supports both Pandas and Polars DataFrames with automatic environment detection.

Each toolkit-specific example below has an OpenEye Toolkits version and an RDKit version; expand the one for the toolkit you use.

**Render molecules in Jupyter and Marimo with style**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/molecule_with_style.png" height="188">

</details>

<details>
<summary><b>RDKit</b></summary>

<img src="docs/_static/rdkit/molecule_with_style.png" height="200">

</details>

**Maintain Jupyter table formatting for Pandas and Polars**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/simple_pandas.png" height="256">

</details>

<details>
<summary><b>RDKit</b></summary>

<img src="docs/_static/rdkit/simple_pandas.png" height="250">

</details>

**Compatible with native Marimo tables**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/marimo_pandas_polars.png" height="381">

</details>

<details>
<summary><b>RDKit</b></summary>

<img src="docs/_static/rdkit/marimo_pandas_polars.png" height="320">

</details>

**Interactive molecule grids that support data**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/simple_molgrid.png" height="370">

</details>

<details>
<summary><b>RDKit</b></summary>

<img src="docs/_static/rdkit/simple_molgrid.png" height="370">

</details>

**Cluster exploration in a molecule grid**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/molgrid_cluster_view.png" height="675">

</details>

<details>
<summary><b>RDKit</b></summary>

<img src="docs/_static/rdkit/molgrid_cluster_view.png" height="675">

</details>

**Interactive 3D molecule viewing with C3D**
<br>
View proteins, ligands, and design units in an interactive 3Dmol.js-powered viewer with a built-in GUI, terminal, and sidebar.
Design units need the OpenEye Toolkits; with RDKit, a protein and its ligand are loaded as separate molecules.

**View molecules and design units in 3D**
<br>

<details>
<summary><b>OpenEye Toolkits</b></summary>

<img src="docs/_static/c3d-1jff.png" height="400">

</details>

<details>
<summary><b>RDKit</b></summary>

The 1JFF protein and its taxol ligand (residue TA1), read from the PDB file and added as two molecules.

<img src="docs/_static/rdkit/c3d-1jff.png" height="400">

</details>

## Table of Contents

- [Installation](#installation)
- [Getting Started](#getting-started)
- [Features](#features)
- [C3D Interactive 3D Viewer](#c3d-interactive-3d-viewer)
- [MolGrid Interactive Visualization](#molgrid-interactive-visualization)
- [DataFrame Integration](#dataframe-integration)
- [Example Notebooks](#example-notebooks)
- [Contributing](#contributing)
- [License](#license)
- [Support](#support)

## Installation

CNotebook installs no toolkit by itself. Install it with the toolkit you use:

```bash
pip install "cnotebook[openeye]"   # OpenEye Toolkits; needs a valid license (free for academia)
pip install "cnotebook[rdkit]"     # RDKit
```

Each molecule is drawn by its own toolkit; see [Choosing an Engine](docs/engines.rst) for how CNotebook picks one when it creates molecules itself.

**Optional extras:**
- Pandas support: `pip install "cnotebook[oepandas]"` (OpenEye) or `pip install "cnotebook[rdpandas]"` (RDKit)
- Polars support: `pip install "cnotebook[oepolars]"` (OpenEye) or `pip install "cnotebook[rdpolars]"` (RDKit)
- Live widgets in Jupyter and Marimo: `pip install "cnotebook[notebook]"`
- Everything: `pip install "cnotebook[all]"`

Neither DataFrame backend is required unless you work with DataFrames. Without the `notebook` extra, `display()` falls back to static HTML and warns once.

## Getting Started

The fastest way to learn CNotebook is through the example notebooks in the `examples/` directory:

<details>
<summary><b>OpenEye Toolkits</b></summary>

| Environment | Pandas                                                                 | Polars                                                                 | MolGrid                                                                  |
|-------------|------------------------------------------------------------------------|------------------------------------------------------------------------|--------------------------------------------------------------------------|
| **Jupyter** | [openeye_pandas_jupyter.ipynb](examples/openeye/01-basics/openeye_pandas_jupyter.ipynb) | [openeye_polars_jupyter.ipynb](examples/openeye/01-basics/openeye_polars_jupyter.ipynb) | [openeye_molgrid_jupyter.ipynb](examples/openeye/02-molgrid/openeye_molgrid_jupyter.ipynb) |
| **Marimo**  | [openeye_pandas_marimo.py](examples/openeye/01-basics/openeye_pandas_marimo.py)         | [openeye_polars_marimo.py](examples/openeye/01-basics/openeye_polars_marimo.py)         | [openeye_molgrid_marimo.py](examples/openeye/02-molgrid/openeye_molgrid_marimo.py)         |

</details>

<details>
<summary><b>RDKit</b></summary>

| Environment | Pandas                                                               | Polars                                                               | MolGrid                                                                |
|-------------|----------------------------------------------------------------------|----------------------------------------------------------------------|------------------------------------------------------------------------|
| **Jupyter** | [rdkit_pandas_jupyter.ipynb](examples/rdkit/01-basics/rdkit_pandas_jupyter.ipynb) | [rdkit_polars_jupyter.ipynb](examples/rdkit/01-basics/rdkit_polars_jupyter.ipynb) | [rdkit_molgrid_jupyter.ipynb](examples/rdkit/02-molgrid/rdkit_molgrid_jupyter.ipynb) |
| **Marimo**  | [rdkit_pandas_marimo.py](examples/rdkit/01-basics/rdkit_pandas_marimo.py)         | [rdkit_polars_marimo.py](examples/rdkit/01-basics/rdkit_polars_marimo.py)         | [rdkit_molgrid_marimo.py](examples/rdkit/02-molgrid/rdkit_molgrid_marimo.py)         |

</details>

Every example exists for both engines, with the same file names under `examples/openeye/` and `examples/rdkit/`.

### Basic Usage

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
import cnotebook
from openeye import oechem

# Create a molecule (supports titles in SMILES)
mol = oechem.OEGraphMol()
oechem.OESmilesToMol(mol, "c1ccccc1 Benzene")

# Display it - automatically renders as a chemical structure
mol
```
<img src="docs/_static/benzene.png" />

</details>

<details>
<summary><b>RDKit</b></summary>

```python
import cnotebook
from rdkit import Chem

# Create a molecule from SMILES; the title goes in the _Name property
mol = Chem.MolFromSmiles("c1ccccc1")
mol.SetProp("_Name", "Benzene")

# Display it - automatically renders as a chemical structure
mol
```
<img src="docs/_static/rdkit/benzene.png" />

</details>

CNotebook registers formatters so OpenEye and RDKit molecule objects display as chemical structures instead of text representations.

## Features

### Automatic Rendering
- Zero configuration required
- Supports Jupyter Notebooks and Marimo
- Automatic environment and backend detection

### Molecule Support
- Direct rendering of `oechem.OEMolBase` objects
- Direct rendering of RDKit `Chem.Mol` objects
- Query molecule rendering for OEPandas `QueryDtype` columns
- Query molecule rendering for RDKit query molecules (from SMARTS) and rdpandas `QueryDtype` columns
- Advanced rendering with `OE2DMolDisplay` options
- Advanced rendering with `RDKitDisplay` options
- `OEDesignUnit` rendering (protein-ligand complexes)
  - OpenEye only: RDKit has no design units
- Pandas integration via OEPandas
- Pandas integration via rdpandas
- Polars integration via OEPolars
- Polars integration via rdpolars

### Visualization Options
- PNG (default) or SVG output
- Configurable width, height, and scaling
- Substructure highlighting with SMARTS patterns
- Molecular alignment to reference structures

### C3D Interactive 3D Viewer
- Self-contained 3Dmol.js viewer with built-in GUI
- Builder-style API for adding molecules and design units
  - Design units are OpenEye only; with RDKit, add the protein and ligand as separate molecules
- View presets (`simple`, `sites`, `ball-and-stick`)
- Custom atom styles and selections
- String-based selection expressions (e.g., `"resi 502"`, `"chain A"`)
- Configurable sidebar, menubar, and terminal panels
- Enable/disable individual molecules at load time
- Works in both Jupyter and Marimo

### MolGrid Interactive Visualization
- Paginated grid display for browsing molecules
- Cluster viewing by cluster labels
- Text search across molecular properties
- SMARTS substructure filtering
- Selection tools with export to SMILES or CSV
- Information tooltips with molecular data
- DataFrame integration with automatic field detection

### DataFrame Integration
- Automatic molecule column detection and rendering
- Per-row substructure highlighting
- Molecular alignment within DataFrames
- Fingerprint similarity visualization
- Property calculations on molecule columns

## C3D Interactive 3D Viewer

C3D provides an interactive 3D molecule viewer powered by [3Dmol.js](https://3dmol.csb.pitt.edu/) with a built-in GUI. It renders self-contained HTML with no external network requests, making it suitable for offline use and secure environments.

### Basic Example

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
from cnotebook.c3d import C3D
from openeye import oechem

mol = oechem.OEMol()
oechem.OESmilesToMol(mol, "c1ccccc1")

viewer = C3D(width=800, height=600).add_molecule(mol, name="benzene")
viewer.display()
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
from cnotebook.c3d import C3D
from rdkit import Chem

mol = Chem.MolFromSmiles("c1ccccc1")

viewer = C3D(width=800, height=600).add_molecule(mol, name="benzene")
viewer.display()
```

A molecule from SMILES has no 3D coordinates, so C3D embeds one conformer with RDKit's ETKDGv3 and a fixed random seed, and warns that it did. The conformer is not the one OpenEye's Omega would generate; see [Capabilities](docs/capabilities.rst).

</details>

### Design Units

<details>
<summary><b>OpenEye Toolkits</b></summary>

Load protein-ligand complexes from OpenEye design units:

```python
from cnotebook.c3d import C3D
from openeye import oechem

du = oechem.OEDesignUnit()
oechem.OEReadDesignUnit("complex.oedu", du)

viewer = (
    C3D(width=800, height=800)
    .add_design_unit(du, name="complex")
    .set_preset("sites")
    .zoom_to("resi 502")
)
viewer.display()
```

</details>

<details>
<summary><b>RDKit</b></summary>

Not available with RDKit: design units are OpenEye only, so `add_design_unit` cannot be used on the RDKit engine. The nearest alternative is to load the protein and the ligand as separate molecules and add each with `add_molecule`. See [Capabilities](docs/capabilities.rst).

```python
from cnotebook.c3d import C3D
from rdkit import Chem

# The 9Q03 binding site: protein residues and the ligand, residue LIG
site = Chem.MolFromPDBFile("examples/assets/9Q03_site.pdb")

# Split it into the ligand and the protein
ligand = Chem.SplitMolByPDBResidues(site, whiteList=["LIG"])["LIG"]
protein = Chem.DeleteSubstructs(site, ligand)

viewer = (
    C3D(width=800, height=800)
    .add_molecule(protein, name="protein")
    .add_molecule(ligand, name="ligand")
    .set_preset("sites")
    .zoom_to("ligand")
)
viewer.display()
```

A molecule with PDB residue information on more than one standard amino-acid residue is written for 3Dmol.js as PDB, and any other molecule as SDF, so the presets draw the protein as a cartoon and the ligand as sticks. A bare entry name such as `"ligand"` selects that whole entry. The `sites` preset adds the residues near a ligand only when the ligand is in the same entry; to see them, add the whole complex as one molecule, `C3D().add_molecule(site, name="complex")`. The RDKit examples below use `site` and `protein` from this example, and `mol` from the basic example.

</details>

### View Presets

C3D includes compound view presets that combine multiple representations:

- **`simple`** - Element-coloured cartoon with per-chain carbons and sticks for ligands
- **`sites`** - Like `simple`, plus stick representation for residues within 5 angstroms of ligands
- **`ball-and-stick`** - Ball-and-stick for ligands only

### Builder API

All methods return `self` for chaining:

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
viewer = (
    C3D(width=1024, height=768)
    .add_molecule(mol, name="ligand")
    .add_design_unit(du, name="protein", disabled=True)
    .add_style("cartoon", {"chain": "A"}, color="blue")
    .set_preset("sites")
    .set_ui(sidebar=True, menubar=True, console=False)
    .set_background("#ffffff")
    .zoom_to({"chain": "A"})
)
viewer.display()
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
viewer = (
    C3D(width=1024, height=768)
    .add_molecule(mol, name="ligand")
    .add_molecule(protein, name="protein", disabled=True)
    .add_style("cartoon", {"chain": "A"}, color="blue")
    .set_preset("sites")
    .set_ui(sidebar=True, menubar=True, console=False)
    .set_background("#ffffff")
    .zoom_to({"chain": "A"})
)
viewer.display()
```

</details>

### Interactive use

`display()` shows a live widget by default. It *returns* a displayable object rather than publishing one, so it has to be the last expression of its cell; a statement after it discards the widget and nothing is rendered. Build and display in one cell, and interact from later ones:

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
# Cell 1: build the viewer, register callbacks, display it last
viewer = C3D().add_design_unit(du, name="complex").set_preset("sites")
viewer.on_pick(lambda pick: print(pick.atom["resn"], pick.atom["resi"]))
viewer.display()
```

```python
# Cell 2: run once the viewer above is on screen
await viewer.execute("zoom resi 502")    # any GUI terminal command
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
# Cell 1: build the viewer, register callbacks, display it last
viewer = C3D().add_molecule(site, name="complex").set_preset("sites")
viewer.on_pick(lambda pick: print(pick.atom["resn"], pick.atom["resi"]))
viewer.display()
```

```python
# Cell 2: run once the viewer above is on screen
await viewer.execute("zoom resn LIG")    # any GUI terminal command
```

</details>

```python
# Cell 3: run once the camera shows what you want to keep
viewer.save_view("site")
png = await viewer.screenshot()          # PNG bytes
```

`viewer.save("complex.html")` writes a standalone document at any point, with no kernel needed to open it.

Awaiting `execute()` tells you the command finished and gives you its terminal output; the camera is reported back separately and asynchronously, a moment after it stops moving. So `save_view()` captures the last camera the front end reported, not necessarily the one the command just produced: call it once the view you want is visible, not on the line after a command. On a viewer that has never reported a camera, `viewer.view` is `None` and `save_view()` raises `CNotebookError`.

Use `display(static=True)`, `to_html()` or `save()` for self-contained output, or set `[display] mode = "static"` in the configuration file.

### Disabled Molecules

Molecules can be loaded in a hidden state and toggled via the sidebar:

```python
viewer = (
    C3D()
    .add_molecule(mol1, name="active")
    .add_molecule(mol2, name="hidden", disabled=True)
)
viewer.display()
```

### Alternate Locations

By default the viewer shows only the atoms of a protein whose alternate location is blank or `A`. Pass `all_alt_locs=True` to show every location that the molecule or design unit holds:

```python
viewer = C3D().add_molecule(protein, name="protein", all_alt_locs=True)
viewer.display()
```

OpenEye and RDKit both drop the other locations when they read a PDB file with their default settings; [the C3D guide](docs/c3d.rst) shows how to keep them.

## MolGrid Interactive Visualization

MolGrid provides an interactive grid for browsing molecular datasets with search and selection capabilities.

### Basic Example

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
from cnotebook import MolGrid
from openeye import oechem

# Create molecules
molecules = []
for smi in ["CCO", "c1ccccc1", "CC(=O)O"]:
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smi)
    molecules.append(mol)

# Display interactive grid
grid = MolGrid(molecules)
grid.display()
```
<img src="docs/_static/simple_molgrid.png" height="370">

</details>

<details>
<summary><b>RDKit</b></summary>

```python
from cnotebook import MolGrid
from rdkit import Chem

# Create molecules
molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]

# Display interactive grid
grid = MolGrid(molecules)
grid.display()
```
<img src="docs/_static/rdkit/simple_molgrid.png" height="370">

RDKit computes its own 2D coordinates, so a structure can be laid out differently from the OpenEye depiction of the same molecule. See [Capabilities](docs/capabilities.rst).

</details>

### Search and Filter

MolGrid provides two search modes:
- **Properties mode:** Search by molecular titles and configurable text fields
- **SMARTS mode:** Filter by substructure patterns with match highlighting

### Selection

- Click molecules or checkboxes to select
- Use the "Select all", "Clear selection" and "Invert selection" toolbar buttons
- Export selections with the "Copy CSV", "Save SMILES" and "Save CSV" toolbar buttons

### Information Tooltips

- Hover over the information button to view molecular data
- Click to pin tooltips for comparing multiple molecules
- Configure displayed fields with the `data` parameter

### DataFrame Integration

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
import pandas as pd
from cnotebook import MolGrid
from openeye import oechem, oemolprop

# Create DataFrame
df = pd.DataFrame(
    {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
).chem.as_molecule("Molecule")

# Calculate some properties
df["MW"] = df.Molecule.apply(oechem.OECalculateMolecularWeight)
df["PSA"] = df.Molecule.apply(oemolprop.OEGet2dPSA)
df["HBA"] = df.Molecule.apply(oemolprop.OEGetHBondAcceptorCount)
df["HBD"] = df.Molecule.apply(oemolprop.OEGetHBondDonorCount)

# Display the grid (using the 'Molecule' column for structures)
grid = df.chem.molgrid("Molecule")
grid.display()
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
import pandas as pd
import rdpandas
from cnotebook import MolGrid
from rdkit.Chem import Descriptors

# Create DataFrame
df = pd.DataFrame(
    {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
).chem.as_molecule("Molecule")

# Calculate some properties
df["MW"] = df.Molecule.apply(Descriptors.MolWt)
df["PSA"] = df.Molecule.apply(Descriptors.TPSA)
df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)

# Display the grid (using the 'Molecule' column for structures)
grid = df.chem.molgrid("Molecule")
grid.display()
```

</details>

This will display the same grid as above, but with molecule data if you click the "i".

### Retrieving Selections

```python
# Get selected molecules
selected_mols = grid.get_selection()

# Get selected indices
indices = grid.get_selection_indices()
```

### Interactive grids

`display()` shows a live widget by default, and like C3D it returns the displayable object instead of publishing it, so it has to end its cell. Cards, sorting and the colour scheme are configured when the grid is built; a selection made in the browser is read back from a later cell:

```python
# Cell 1: build the grid and display it last
grid = df.chem.molgrid(
    "Molecule",
    badges=["MW", "HBD"],          # per-card chips
    sort_by=("MW", True),          # initial sort; True sorts descending
    theme="dark",                  # "auto", "light" or "dark"
)
grid.display()
```

```python
# Cell 2: run after ticking cards in the grid above
selected = grid.selection_frame()  # the selected rows of the source frame
```

`grid.save("grid.html")` writes a standalone document at any point. Use `display(static=True)`, `to_html()` or `save()` for self-contained output, or set `[display] mode = "static"` in the configuration file.

## DataFrame Integration

### Pandas DataFrames

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
import cnotebook
import oepandas as oepd

# Read the example unaligned molecules
df = oepd.read_sdf("examples/assets/rotations.sdf", no_title=True)

# Rename the "Molecule" column to "Original" so that we can
# see the original unaligned molecules
df = df.rename(columns={"Molecule": "Original"})

# Create a new molecule column called "Aligned" so that we can
# see the aligned molecules
df["Aligned"] = df.Original.chem.copy_molecules()

# Add substructure highlighting
df["Original"].chem.highlight("c1ccccc1")
df["Aligned"].chem.highlight("c1ccccc1")

# Align molecules to a reference
df["Aligned"].chem.align_depictions("first")

# Display the DataFrame
df
```

<img src="docs/_static/pandas_highlight_and_align_dataframe.png" height="249">

OEPandas query columns render through the same CNotebook depiction path as molecule columns:

```python
import pandas as pd
import oepandas as oepd

queries = pd.DataFrame({"Query": ["[#6]-[#8]", "[#7]"]})
queries.chem.as_query("Query", inplace=True)

queries["Query"].chem.set_render_options(image_format="svg", title=False)
queries
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
import cnotebook
import rdpandas as rdpd

# Read the example unaligned molecules
df = rdpd.read_sdf("examples/assets/rotations.sdf", no_title=True)

# Rename the "Molecule" column to "Original" so that we can
# see the original unaligned molecules
df = df.rename(columns={"Molecule": "Original"})

# Create a new molecule column called "Aligned" so that we can
# see the aligned molecules
df["Aligned"] = df.Original.chem.copy_molecules()

# Add substructure highlighting
df["Original"].chem.highlight("c1ccccc1")
df["Aligned"].chem.highlight("c1ccccc1")

# Align molecules to a reference
df["Aligned"].chem.align_depictions("first")

# Display the DataFrame
df
```

<img src="docs/_static/rdkit/pandas_highlight_and_align_dataframe.png" height="255">

RDKit computes its own 2D coordinates, and `align_depictions("first")` aligns each molecule to the first one on an RDKit maximum common substructure (OpenEye uses its fingerprint aligner by default), so the depictions can differ from the OpenEye ones. See [Capabilities](docs/capabilities.rst).

rdpandas query columns render through the same CNotebook depiction path as molecule columns:

```python
import pandas as pd
import rdpandas as rdpd

queries = pd.DataFrame({"Query": ["[#6]-[#8]", "[#7]"]})
queries.chem.as_query("Query", inplace=True)

queries["Query"].chem.set_render_options(image_format="svg", title=False)
queries
```

</details>

### Polars DataFrames

Same example as above using Polars instead of Pandas. The main difference is that some methods are called
from the DataFrame instead of the Series.

<details>
<summary><b>OpenEye Toolkits</b></summary>

```python
import cnotebook
import oepolars as oepl

# Read the example unaligned molecules
df = oepl.read_sdf("examples/assets/rotations.sdf", no_title=True)

# Rename the "Molecule" column to "Original" so that we can
# see the original unaligned molecules
df = df.rename({"Molecule": "Original"})

# Create a new molecule column called "Aligned" so that we can
# see the aligned molecules
df = df.chem.copy_molecules("Original", "Aligned")

# Add substructure highlighting; every polars accessor returns a new frame
df = df.chem.highlight("Original", "c1ccccc1")
df = df.chem.highlight("Aligned", "c1ccccc1")

# Align molecules to a reference
df = df.chem.align_depictions("Aligned", "first")

# Display the DataFrame
df
```

</details>

<details>
<summary><b>RDKit</b></summary>

```python
import cnotebook
import rdpolars as rdplr

# Read the example unaligned molecules
df = rdplr.read_sdf("examples/assets/rotations.sdf", no_title=True)

# Rename the "Molecule" column to "Original" so that we can
# see the original unaligned molecules
df = df.rename({"Molecule": "Original"})

# Create a new molecule column called "Aligned" so that we can
# see the aligned molecules
df = df.chem.copy_molecules("Original", "Aligned")

# Add substructure highlighting; every polars accessor returns a new frame
df = df.chem.highlight("Original", "c1ccccc1")
df = df.chem.highlight("Aligned", "c1ccccc1")

# Align molecules to a reference
df = df.chem.align_depictions("Aligned", "first")

# Display the DataFrame
df
```

</details>

This will display the exact same table as above.

## Example Notebooks

The `examples/` directory contains comprehensive tutorials for learning CNotebook:

Every example exists for both engines, with the same file names under `examples/openeye/` and `examples/rdkit/`.

<details>
<summary><b>OpenEye Toolkits</b></summary>

**Jupyter notebooks**

- **[01-basics/openeye_pandas_jupyter.ipynb](examples/openeye/01-basics/openeye_pandas_jupyter.ipynb)** - Complete Pandas integration tutorial covering molecule rendering, highlighting, alignment, and fingerprint similarity
- **[01-basics/openeye_polars_jupyter.ipynb](examples/openeye/01-basics/openeye_polars_jupyter.ipynb)** - Complete Polars integration tutorial with the same features adapted for Polars patterns
- **[01-basics/openeye_pandas_query_jupyter.ipynb](examples/openeye/01-basics/openeye_pandas_query_jupyter.ipynb)** - Query columns of SMIRKS reaction patterns rendered in a Pandas DataFrame
- **[01-basics/openeye_pandas_svg_jupyter.ipynb](examples/openeye/01-basics/openeye_pandas_svg_jupyter.ipynb)** - SVG vs PNG rendering comparison and quality considerations
- **[02-molgrid/openeye_molgrid_jupyter.ipynb](examples/openeye/02-molgrid/openeye_molgrid_jupyter.ipynb)** - Interactive molecule grid tutorial with search, selection, and export features
- **[03-clusters/openeye_pandas_clusters_jupyter.ipynb](examples/openeye/03-clusters/openeye_pandas_clusters_jupyter.ipynb)** - Viewing clustering results in molecule grids using Pandas; also needs scikit-learn (`pip install scikit-learn`)
- **[03-clusters/openeye_polars_clusters_jupyter.ipynb](examples/openeye/03-clusters/openeye_polars_clusters_jupyter.ipynb)** - Viewing clustering results in molecule grids using Polars; also needs scikit-learn (`pip install scikit-learn`)
- **[04-c3d/openeye_c3d_jupyter.ipynb](examples/openeye/04-c3d/openeye_c3d_jupyter.ipynb)** - The C3D examples from the documentation, including design units
- **[05-styles/openeye_style_jupyter.ipynb](examples/openeye/05-styles/openeye_style_jupyter.ipynb)** - The built-in styles (`openeye`, `rdkit`, `acs1996`) side by side, a session style with `set_style`, a one-off style, and a custom style from Python or the configuration file

**Marimo applications**

- **[01-basics/openeye_pandas_marimo.py](examples/openeye/01-basics/openeye_pandas_marimo.py)** - Pandas tutorial in reactive Marimo environment
- **[01-basics/openeye_polars_marimo.py](examples/openeye/01-basics/openeye_polars_marimo.py)** - Polars tutorial in reactive Marimo environment
- **[02-molgrid/openeye_molgrid_marimo.py](examples/openeye/02-molgrid/openeye_molgrid_marimo.py)** - MolGrid tutorial with reactive selection feedback
- **[03-clusters/openeye_pandas_clusters_marimo.py](examples/openeye/03-clusters/openeye_pandas_clusters_marimo.py)** - Cluster viewing with Pandas in reactive Marimo environment; also needs scikit-learn (`pip install scikit-learn`)
- **[03-clusters/openeye_polars_clusters_marimo.py](examples/openeye/03-clusters/openeye_polars_clusters_marimo.py)** - Cluster viewing with Polars in reactive Marimo environment; also needs scikit-learn (`pip install scikit-learn`)
- **[04-c3d/openeye_c3d_marimo.py](examples/openeye/04-c3d/openeye_c3d_marimo.py)** - Interactive C3D viewer of a design unit with atom picks, terminal commands, and a saved static copy
- **[05-styles/openeye_style_marimo.py](examples/openeye/05-styles/openeye_style_marimo.py)** - The built-in styles side by side, with a dropdown that sets the session style for a DataFrame and a MolGrid

</details>

<details>
<summary><b>RDKit</b></summary>

**Jupyter notebooks**

- **[01-basics/rdkit_pandas_jupyter.ipynb](examples/rdkit/01-basics/rdkit_pandas_jupyter.ipynb)** - Complete Pandas integration tutorial covering molecule rendering, highlighting, alignment, and fingerprint similarity
- **[01-basics/rdkit_polars_jupyter.ipynb](examples/rdkit/01-basics/rdkit_polars_jupyter.ipynb)** - Complete Polars integration tutorial with the same features adapted for Polars patterns
- **[01-basics/rdkit_pandas_query_jupyter.ipynb](examples/rdkit/01-basics/rdkit_pandas_query_jupyter.ipynb)** - SMARTS query columns in a Pandas DataFrame, plus the reaction SMIRKS drawn with RDKit's reaction tools
- **[01-basics/rdkit_pandas_svg_jupyter.ipynb](examples/rdkit/01-basics/rdkit_pandas_svg_jupyter.ipynb)** - SVG vs PNG rendering comparison and quality considerations
- **[02-molgrid/rdkit_molgrid_jupyter.ipynb](examples/rdkit/02-molgrid/rdkit_molgrid_jupyter.ipynb)** - Interactive molecule grid tutorial with search, selection, and export features; the DataFrame example shows a cLogP column in place of IUPAC names
- **[03-clusters/rdkit_pandas_clusters_jupyter.ipynb](examples/rdkit/03-clusters/rdkit_pandas_clusters_jupyter.ipynb)** - Viewing clustering results in molecule grids using Pandas; also needs scikit-learn (`pip install scikit-learn`)
- **[03-clusters/rdkit_polars_clusters_jupyter.ipynb](examples/rdkit/03-clusters/rdkit_polars_clusters_jupyter.ipynb)** - Viewing clustering results in molecule grids using Polars; also needs scikit-learn (`pip install scikit-learn`)
- **[04-c3d/rdkit_c3d_jupyter.ipynb](examples/rdkit/04-c3d/rdkit_c3d_jupyter.ipynb)** - The C3D examples from the documentation; design units are OpenEye only, so the protein and ligand are loaded separately
- **[05-styles/rdkit_style_jupyter.ipynb](examples/rdkit/05-styles/rdkit_style_jupyter.ipynb)** - The built-in styles (`openeye`, `rdkit`, `acs1996`) side by side, a session style with `set_style`, a one-off style, and a custom style from Python or the configuration file

**Marimo applications**

- **[01-basics/rdkit_pandas_marimo.py](examples/rdkit/01-basics/rdkit_pandas_marimo.py)** - Pandas tutorial in reactive Marimo environment
- **[01-basics/rdkit_polars_marimo.py](examples/rdkit/01-basics/rdkit_polars_marimo.py)** - Polars tutorial in reactive Marimo environment
- **[02-molgrid/rdkit_molgrid_marimo.py](examples/rdkit/02-molgrid/rdkit_molgrid_marimo.py)** - MolGrid tutorial with reactive selection feedback
- **[03-clusters/rdkit_pandas_clusters_marimo.py](examples/rdkit/03-clusters/rdkit_pandas_clusters_marimo.py)** - Cluster viewing with Pandas in reactive Marimo environment; also needs scikit-learn (`pip install scikit-learn`)
- **[03-clusters/rdkit_polars_clusters_marimo.py](examples/rdkit/03-clusters/rdkit_polars_clusters_marimo.py)** - Cluster viewing with Polars in reactive Marimo environment; also needs scikit-learn (`pip install scikit-learn`)
- **[04-c3d/rdkit_c3d_marimo.py](examples/rdkit/04-c3d/rdkit_c3d_marimo.py)** - Interactive C3D viewer with atom picks, terminal commands, and a saved static copy; design units are OpenEye only, so the protein and ligand are loaded separately
- **[05-styles/rdkit_style_marimo.py](examples/rdkit/05-styles/rdkit_style_marimo.py)** - The built-in styles side by side, with a dropdown that sets the session style for a DataFrame and a MolGrid

</details>

**Recommended starting point:** Begin with the MolGrid demo for your preferred environment, then explore the Pandas or Polars tutorials for DataFrame integration.

## Contributing

Contributions are welcome. Please ensure your code:
- Follows existing code style and conventions
- Includes appropriate tests
- Works with both Jupyter and Marimo environments
- Maintains compatibility with OpenEye Toolkits
- Maintains compatibility with RDKit
- Works with both Pandas and Polars when applicable

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Support

For bug reports, feature requests, or questions, please open an issue on GitHub or contact [scott.arne.johnson@gmail.com](mailto:scott.arne.johnson@gmail.com).
