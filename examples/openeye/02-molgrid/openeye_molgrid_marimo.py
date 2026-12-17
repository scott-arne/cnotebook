"""MolGrid Demo - Marimo Notebook

This notebook demonstrates the MolGrid interactive molecule grid visualization component.

MolGrid provides an interactive grid for browsing, searching, and selecting molecules
with features including:

- Pagination for large datasets
- Text search by molecular properties
- SMARTS substructure filtering
- Selection with export to SMILES/CSV
- Info tooltips with molecular data
- Full DataFrame integration

Run with: marimo run openeye_molgrid_marimo.py
"""

import marimo

__generated_with = "0.19.11"
app = marimo.App(width="medium")

with app.setup:
    """Import required packages."""
    import marimo as mo
    import cnotebook
    from cnotebook import MolGrid, molgrid
    from openeye import oechem
    import pandas as pd
    import oepandas as oepd


@app.cell
def intro():
    """Introduction."""
    mo.md(
        """
        # MolGrid Demo - Marimo

        This notebook demonstrates the MolGrid interactive molecule grid visualization
        component in a Marimo environment.

        **Features:**
        - Pagination for large datasets
        - Text search by molecular properties
        - SMARTS substructure filtering
        - Selection with export to SMILES/CSV
        - Info tooltips with molecular data
        - Full DataFrame integration
        """
    )
    return


@app.cell(hide_code=True)
def toc():
    """Table of Contents."""
    mo.md(
        """
        ## Table of Contents

        - [Basic Usage](#basic-usage)
        - [Customizing the Display](#customizing-the-display)
          - [Image Size and Format](#image-size-and-format)
          - [Badges, Sorting and Themes](#badges-sorting-and-themes)
        - [Search and Filtering](#search-and-filtering)
        - [Selection](#selection)
        - [Info Button and Tooltips](#info-button-and-tooltips)
        - [DataFrame Integration](#dataframe-integration)
        - [Complete Example](#complete-example)
        - [API Reference](#api-reference)
          - [MolGrid Parameters](#molgrid-parameters)
          - [MolGrid Methods](#molgrid-methods)
        """
    )
    return


@app.cell
def create_molecules():
    """Create test molecules."""
    _smiles_data = [
        ("CCO", "Ethanol"),
        ("CC(=O)O", "Acetic Acid"),
        ("c1ccccc1", "Benzene"),
        ("CC(=O)Nc1ccc(O)cc1", "Acetaminophen"),
        ("CC(C)Cc1ccc(C(C)C(=O)O)cc1", "Ibuprofen"),
        ("CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "Caffeine"),
        ("CC(=O)OC1=CC=CC=C1C(=O)O", "Aspirin"),
        ("CN1CCC[C@H]1c2cccnc2", "Nicotine"),
        ("CC12CCC3C(C1CCC2O)CCC4=CC(=O)CCC34C", "Testosterone"),
        ("CC(=O)OCC(=O)[C@@]1(CC[C@@H]2[C@@]1(CC[C@H]3[C@H]2CCC4=CC(=O)CC[C@]34C)C)O", "Cortisone"),
        ("C1=CC=C(C=C1)C(C2=CC=CC=C2)N3C=CN=C3", "Clotrimazole"),
        ("CC1=C(C(=O)N(N1C)C2=CC=CC=C2)N(C)CS(=O)(=O)O", "Metamizole"),
    ]

    molecules = []
    for _smi, _name in _smiles_data:
        _mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(_mol, _smi)
        _mol.SetTitle(_name)
        oechem.OESetSDData(_mol, "MW", f"{oechem.OECalculateMolecularWeight(_mol):.2f}")
        oechem.OESetSDData(_mol, "Formula", oechem.OEMolecularFormula(_mol))
        molecules.append(_mol)
    return (molecules,)


@app.cell
def basic_usage_header():
    """Basic usage header."""
    mo.md(
        """
        ## Basic Usage

        The simplest way to use MolGrid is to pass a list of OpenEye molecule objects.
        """
    )
    return


@app.cell
def basic_grid(molecules):
    """Create a basic grid."""
    grid = MolGrid(molecules, n_items_per_page=6)
    return (grid,)


@app.cell
def display_basic_grid(grid):
    """Display the basic grid."""
    grid.display()
    return


@app.cell
def customization_header():
    """Customization header."""
    mo.md(
        """
        ## Customizing the Display

        ### Image Size and Format

        Customize molecule image dimensions and format using the width, height, and
        image_format parameters.
        """
    )
    return


@app.cell
def custom_grid(molecules):
    """Create a customized grid."""
    custom_grid = MolGrid(
        molecules,
        width=150,
        height=150,
        image_format="svg",
        n_items_per_page=8,
        title=True,
    )
    return (custom_grid,)


@app.cell
def display_custom_grid(custom_grid):
    """Display customized grid."""
    custom_grid.display()
    return


@app.cell
def badges_header():
    """Badges, sorting and themes header."""
    mo.md(
        """
        ### Badges, Sorting and Themes

        Badges put field values on the cards themselves, `sort_by` sets the order the
        cards start in, and `theme` picks the colour scheme ("auto" follows the notebook).

        Use `sort_by="MW"` to sort ascending, or `sort_by=("MW", True)` to sort
        descending. Fields whose values look numeric sort numerically.
        """
    )
    return


@app.cell
def badge_grid(molecules):
    """Create a grid with badges, an initial sort and an explicit theme."""
    badge_grid = MolGrid(
        molecules,
        data=["MW", "Formula"],
        badges=["MW"],
        sort_by=("MW", True),
        theme="auto",
        n_items_per_page=6,
    )
    return (badge_grid,)


@app.cell
def display_badge_grid(badge_grid):
    """Display the badge grid."""
    badge_grid.display()
    return


@app.cell
def search_header():
    """Search and filtering header."""
    mo.md(
        """
        ## Search and Filtering

        MolGrid provides two search modes:

        1. **Properties Mode**: Text search across molecule titles and properties
        2. **SMARTS Mode**: Substructure filtering using SMARTS patterns

        Use the toggle switch in the toolbar to switch between modes.

        **Try searching for:**
        - Properties mode: "acid" or "caffeine"
        - SMARTS mode: "c1ccccc1" (aromatic ring) or "[OH]" (hydroxyl group)
        """
    )
    return


@app.cell
def search_grid(molecules):
    """Create a grid for search demonstration."""
    search_grid = MolGrid(molecules, n_items_per_page=8)
    return (search_grid,)


@app.cell
def display_search_grid(search_grid):
    """Display search grid."""
    search_grid.display()
    return


@app.cell
def selection_header():
    """Selection header."""
    mo.md(
        """
        ## Selection

        Selection is enabled by default. Click on molecules or use the checkbox to select them.

        The "..." menu in the toolbar provides selection actions:
        - **Select All**: Select all visible (filtered) molecules
        - **Clear Selection**: Deselect all molecules
        - **Invert Selection**: Toggle selection state
        - **Copy to Clipboard**: Copy selected molecules as CSV
        - **Save to SMILES**: Download as .smi file
        - **Save to CSV**: Download as .csv file
        """
    )
    return


@app.cell
def selection_grid(molecules):
    """Create a grid for selection demonstration."""
    selection_grid = MolGrid(molecules, select=True, name="selection-demo")
    return (selection_grid,)


@app.cell
def display_selection_grid(selection_grid):
    """Display selection grid."""
    # Bind the element display() returns to a global: marimo only reruns dependents
    # for a named UI element, so discarding it would leave the cell below frozen
    selection_grid_ui = selection_grid.display()
    selection_grid_ui
    return (selection_grid_ui,)


@app.cell
def get_selection(selection_grid, selection_grid_ui):
    """Display selected molecules."""
    # Reading the element's value is what subscribes this cell to card clicks; the
    # widget's observer has already written the same indices onto the grid
    indices = selection_grid_ui.value["selection"]
    selected_mols = selection_grid.get_selection()

    if selected_mols:
        _names = [_mol.GetTitle() for _mol in selected_mols]
        mo.output.append(
            mo.md(
                f"""
                ### Selected Molecules

                **Count:** {len(selected_mols)}

                **Names:** {', '.join(_names)}

                **Indices:** {indices}
                """
            )
        )
    else:
        mo.output.append(
            mo.md("*No molecules selected. Click on molecules in the grid above to select them.*")
        )
    return


@app.cell
def info_button_header():
    """Info button header."""
    mo.md(
        """
        ## Info Button and Tooltips

        Each molecule cell has an info button ("i") in the top-right corner.

        - **Hover** over the "i" to see the tooltip
        - **Click** the "i" to pin the tooltip open (useful for comparing molecules)
        - **Click again** to unpin

        The info button shows:
        - Index (always)
        - Title (if available)
        - Any columns specified via the `data` parameter
        """
    )
    return


@app.cell
def info_grid(molecules):
    """Create a grid with info fields."""
    info_grid = MolGrid(
        molecules,
        data=["MW", "Formula"],
        n_items_per_page=6,
    )
    return (info_grid,)


@app.cell
def display_info_grid(info_grid):
    """Display info grid."""
    info_grid.display()
    return


@app.cell
def dataframe_header():
    """DataFrame integration header."""
    mo.md(
        """
        ## DataFrame Integration

        MolGrid integrates seamlessly with Pandas DataFrames containing molecule columns.
        When using a DataFrame, MolGrid automatically detects:
        - String columns for text search
        - All simple type columns for info tooltips
        """
    )
    return


@app.cell
def create_dataframe():
    """Create a DataFrame with molecules."""
    df = pd.DataFrame(
        {
            "Name": [
                "Ethanol",
                "Benzene",
                "Acetaminophen",
                "Ibuprofen",
                "Caffeine",
                "Aspirin",
            ],
            "SMILES": [
                "CCO",
                "c1ccccc1",
                "CC(=O)Nc1ccc(O)cc1",
                "CC(C)Cc1ccc(C(C)C(=O)O)cc1",
                "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
                "CC(=O)OC1=CC=CC=C1C(=O)O",
            ],
            "Category": ["Alcohol", "Aromatic", "Analgesic", "NSAID", "Stimulant", "NSAID"],
            "MW": [46.07, 78.11, 151.16, 206.28, 194.19, 180.16],
        }
    )

    # Convert SMILES to molecules
    _mols = []
    for _, row in df.iterrows():
        _mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(_mol, row["SMILES"])
        _mol.SetTitle(row["Name"])
        _mols.append(_mol)

    df["Molecule"] = _mols
    df["Molecule"] = df["Molecule"].astype(oepd.MoleculeDtype())
    return (df,)


@app.cell
def show_dataframe():
    """Display the DataFrame."""
    mo.md("### Sample DataFrame")
    return


@app.cell
def display_df(df):
    """Show DataFrame."""
    df
    return


@app.cell
def df_grid(df):
    """Create a grid from DataFrame."""
    df_grid = MolGrid(
        df["Molecule"].tolist(),
        dataframe=df,
        mol_col="Molecule",
        data=["Category", "MW"],
        n_items_per_page=6,
    )
    return (df_grid,)


@app.cell
def display_df_grid(df_grid):
    """Display DataFrame grid."""
    df_grid.display()
    return


@app.cell
def auto_detection(df_grid):
    """Show auto-detected fields."""
    mo.md(
        f"""
        ### Auto-Detected Fields

        **Search Fields:** {df_grid.search_fields}

        **Info Fields:** {df_grid.information_fields}
        """
    )
    return


@app.cell
def complete_example_header():
    """Complete example header."""
    mo.md(
        """
        ## Complete Example

        Here is a comprehensive example combining multiple features.
        """
    )
    return


@app.cell
def complete_grid(df):
    """Create a comprehensive grid."""
    complete_grid = MolGrid(
        df["Molecule"].tolist(),
        dataframe=df,
        mol_col="Molecule",
        title="Name",
        tooltip_fields=["SMILES"],
        data=["Category", "MW"],
        badges=["Category"],
        sort_by=("MW", True),
        n_items_per_page=6,
        width=180,
        height=180,
        image_format="svg",
        select=True,
        information=True,
        name="complete-demo",
    )
    return (complete_grid,)


@app.cell
def display_complete_grid(complete_grid):
    """Display comprehensive grid."""
    complete_grid_ui = complete_grid.display()
    complete_grid_ui
    return (complete_grid_ui,)


@app.cell
def selection_frame_header():
    """Selection frame header."""
    mo.md(
        """
        ### Selected Rows

        A grid built from a DataFrame can hand back the selected rows as a frame of the
        same kind with `selection_frame()`. On a grid built from a plain list of
        molecules it raises `CNotebookError`; use `get_selection()` there instead.
        """
    )
    return


@app.cell
def selected_rows(complete_grid, complete_grid_ui):
    """Show the selected rows of the source DataFrame."""
    # The element's value carries the selection trait, so this cell reruns on every
    # card click; selection_frame() then reads the indices the observer stored
    if complete_grid_ui.value["selection"]:
        mo.output.append(complete_grid.selection_frame())
    else:
        mo.output.append(
            mo.md("*No molecules selected. Select molecules in the grid above to see their rows.*")
        )
    return


@app.cell
def api_reference():
    """API Reference."""
    mo.md(
        """
        ## API Reference

        ### MolGrid Parameters

        | Parameter | Type | Default | Description |
        |-----------|------|---------|-------------|
        | `mols` | Iterable | (required) | OpenEye molecule objects |
        | `dataframe` | DataFrame | None | Optional DataFrame with molecule data |
        | `mol_col` | str | None | Column name containing molecules |
        | `title` | bool/str | True | True uses mol title, string for field name, None/False hides |
        | `tooltip_fields` | List[str] | None | Fields for hover tooltip |
        | `n_items_per_page` | int | 24 | Molecules per page; the configured `molgrid.n_items_per_page` |
        | `width` | int | 260 | Image width in pixels; the configured `molgrid.width` |
        | `height` | int | 240 | Image height in pixels; the configured `molgrid.height` |
        | `atom_label_font_scale` | float | 1.15 | Scale factor for atom labels |
        | `image_format` | str | "svg" | Image format ("svg" or "png"); the configured `molgrid.image_format` |
        | `select` | bool | True | Enable selection checkboxes |
        | `information` | bool | True | Enable info button |
        | `data` | str/List[str] | None | Columns for info tooltip |
        | `search_fields` | List[str] | None | Fields for text search |
        | `name` | str | None | Grid identifier |
        | `badges` | Sequence[str] | None | Fields shown as chips on each card |
        | `sort_by` | str/tuple | None | Initial sort field, or `(field, descending)` |
        | `theme` | str | "auto" | Colour scheme: "auto", "light" or "dark"; the configured `molgrid.theme` |
        | `cluster` | str/Sequence/Mapping | None | Cluster labels for grouping cards |
        | `static_max_items` | int | 2000 | `to_html()` warns above this many molecules |

        ### MolGrid Methods

        | Method | Returns | Description |
        |--------|---------|-------------|
        | `display(static=None)` | widget/HTML | Show the grid; the live widget by default, the self-contained document with `static=True` |
        | `to_html()` | str | Self-contained HTML document with every image embedded |
        | `save(path)` | Path | Write the self-contained document to a file |
        | `get_selection()` | List[OEMol] | Get selected molecule objects |
        | `get_selection_indices()` | List[int] | Get indices of selected molecules |
        | `selection_frame()` | DataFrame | Selected rows of the source DataFrame |
        """
    )
    return


if __name__ == "__main__":
    app.run()
