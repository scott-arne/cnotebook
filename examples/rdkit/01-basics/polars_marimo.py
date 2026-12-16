import marimo

__generated_with = "0.19.11"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import cnotebook
    from cnotebook import highlight_smarts, molgrid
    from cnotebook.render import make_depiction
    from cnotebook.styles import get_style
    import polars as pl
    import rdpolars as rdplr
    from pathlib import Path
    from rdkit import Chem

    EXAMPLES_DIRECTORY = Path(__file__).parent.parent.parent
    return (
        Chem,
        EXAMPLES_DIRECTORY,
        cnotebook,
        get_style,
        highlight_smarts,
        make_depiction,
        mo,
        molgrid,
        pl,
        rdplr,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Table of Contents

    - [Basic Usage](#basic-usage)
      - [Displaying Grids of Molecules](#displaying-grids-of-molecules)
      - [Design Units](#design-units)
      - [Advanced: Changing the Rendering Options](#advanced-changing-the-rendering-options)
    - [Polars Usage](#polars-usage)
      - [Substructure Highlighting](#substructure-highlighting)
    - [Empty Molecules](#empty-molecules)
    - [Design Unit DataFrames](#design-unit-dataframes)
    - [Aligned Molecule Depictions](#aligned-molecule-depictions)
    - [Fingerprint Similarity](#fingerprint-similarity)
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Basic Usage

    **Rendering Basic Molecules**

    Let's start with just viewing any RDKit ```Chem.Mol``` object (scroll further if you are looking for Polars examples).
    """)
    return


@app.cell
def _(Chem):
    pyrimidine = Chem.MolFromSmiles("n1cnccc1")
    pyrimidine
    return (pyrimidine,)


@app.cell
def _(mo):
    mo.md(r"""
    How did this happen? When Marimo encounters the bare mol statement, it tries to display the molecule in any way it knows how. Usually this will just be an obscure string representation of a molecule that RDKit provides: `<rdkit.Chem.rdchem.Mol object at 0x...>`. However, CNotebook has informed Marimo on how to display molecules, so we see an image rather than that obscure string representation.

    **Rendering RDKitDisplay Objects**

    The same works with RDKitDisplay objects, which can include advanced rendering. For example, adding atom indices to the depiction of the molecule that we just created:
    """)
    return


@app.cell
def _(cnotebook, get_style, make_depiction, pyrimidine):
    # Label each atom with its index. Callbacks receive a per-render copy of the RDKitDisplay,
    # so the note never reaches the molecule we created above.
    def _label_atom_indices(disp):
        for _atom in disp.mol.GetAtoms():
            _atom.SetProp("atomNote", str(_atom.GetIdx()))

    # Drawing options (colours, fonts, title position) live in a style; derive one from the default
    _style = get_style("openeye").derive("atom_indices")

    # Set the depiction options: a 250x250 canvas the structure fills, drawn with that style
    _opts = cnotebook.cnotebook_context.get().copy()
    _opts.width = 250
    _opts.height = 250
    _opts.auto_scale = True
    _opts.style = _style
    _opts.add_callback(_label_atom_indices, engine="rdkit")

    # Create the display object (make_depiction calculates 2D coordinates on a copy of the molecule)
    _disp = make_depiction(pyrimidine, ctx=_opts).display

    # Display the molecule
    _disp
    return


@app.cell
def _(mo):
    mo.md(r"""
    Another popular example is to add SMARTS substructure highlighting.
    """)
    return


@app.cell
def _(highlight_smarts, pyrimidine):
    # Highlight the aromatic N-C-N in the molecule, with light blue stick highlighting
    # on every match; highlight_smarts works on a depiction copy of the molecule
    _disp = highlight_smarts(pyrimidine, smarts="ncn", style="stick", color="#a0a0ff")

    # Display the molecule
    _disp
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Displaying Grids of Molecules

    Sometimes you want to see several molecules in an interactive grid. Use `molgrid` for this:

    ```python
    from cnotebook import molgrid

    grid = molgrid(molecules)
    grid.display()

    # Later, retrieve selected molecules
    selected = grid.get_selection()
    ```

    MolGrid provides an interactive grid with:
    * Pagination for large datasets
    * Row selection
    * Search/filtering
    * Export functionality
    """)
    return


@app.cell
def _(Chem, molgrid):
    # Create some sample molecules
    example_mols = []
    for _i, _smi in enumerate(["n1cnccc1", "c1ccccc1", "CCO", "C(=O)O", "CCCC"]):
        _mol = Chem.MolFromSmiles(_smi)

        # We can title them too!
        _mol.SetProp("_Name", f'Molecule {_i+1}')

        example_mols.append(_mol)

    # Render into an interactive grid
    grid = molgrid(example_mols)
    grid.display()
    return (example_mols,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Design Units

    Not available with RDKit: design units are OpenEye only. The nearest alternative is to load the protein and the ligand as separate molecules and display the ligand like any other molecule. The 9Q03 binding site file holds the protein residues and the ligand (residue ```LIG```), so we read it once and split it.
    """)
    return


@app.cell
def _(Chem, EXAMPLES_DIRECTORY):
    # Read the 9Q03 binding site: protein residues and the ligand, residue LIG
    _site = Chem.MolFromPDBFile(str(EXAMPLES_DIRECTORY / "assets" / "9Q03_site.pdb"))

    # Split it into the ligand and the protein
    ligand = Chem.SplitMolByPDBResidues(_site, whiteList=["LIG"])["LIG"]
    protein = Chem.DeleteSubstructs(_site, ligand)

    # Display the ligand
    ligand
    return ligand, protein


@app.cell
def _(protein):
    # The protein without its ligand; it is larger than the context's max_heavy_atoms,
    # so it renders as a placeholder rather than a structure
    protein
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Advanced: Changing the Rendering Options

    Basic rendering of molecules within Jupyter Notebooks is controlled by a global context. For simplicity, modifying the global context affects the display of molecules both in Marimo (i.e., when you display molecules as above) and in Polars, which has not yet been introduced.
    """)
    return


@app.cell
def _(cnotebook, example_mols):
    ctx = cnotebook.cnotebook_context.get()
    ctx.height = 50
    ctx.width = 50

    # Display the original molecule again (but tiny)
    example_mols[0]
    return (ctx,)


@app.cell
def _(ctx, example_mols):
    # Restore the settings
    ctx.reset()

    # Show the molecule again to prove the settings have been restored
    example_mols[0]
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    By default, molecules scale with their size, meaning a really big molecule could take up the entire page. If you set a maximum height or width, you can prevent this (and the atom sizes / bond widths will scale with your molecule).
    """)
    return


@app.cell
def _(Chem, ctx):
    # Create a very long molecule - by default this much too large to render in a normal cell
    _long_mol = Chem.MolFromSmiles("CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC")

    # Change the max_width so that it fits comfortably in this notebook
    ctx.max_width = 400

    _long_mol
    return


@app.cell
def _(ctx):
    # Reset our context so we don't affect the rest of the notebook
    ctx.reset()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Polars Usage

    Similar to the simple examples above, the idea was to develop something that "just works" in a Notebook. Most of the
    time you just don't want to have to think about it.

    **Key Difference from Pandas**: Polars DataFrames are immutable. Operations that modify the DataFrame return a new
    DataFrame rather than modifying the original in place. This is a fundamental difference from Pandas.

    Let's create a sample DataFrame with no molecule objects:
    """)
    return


@app.cell
def _(pl):
    df = pl.DataFrame({
        "Name": ["Benzene", "Pyridine", "Pyrimidine"],
        "Molecule": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
    })

    # Display it
    df
    return (df,)


@app.cell
def _(mo):
    mo.md(r"""
    Now let's convert the SMILES to molecules. This is easy with a transparent extension added to Polars by the ```rdpolars``` package.

    **Note**: Unlike Pandas, Polars returns a new DataFrame instead of modifying in place:
    """)
    return


@app.cell
def _(df):
    # Convert the Polars series to molecules
    # This returns a new DataFrame (Polars is immutable)
    df_mol = df.chem.as_molecule("Molecule")

    # Display it
    df_mol
    return (df_mol,)


@app.cell
def _(mo):
    mo.md(r"""
    Take a look at the **dtypes** (datatypes) for the columns. You'll see that the ```Molecule``` column has dtype ```rdmolecule```, which means that we can perform chemistry-aware operations on the column. Pretty snazzy.
    """)
    return


@app.cell
def _(df_mol):
    print(df_mol.dtypes)
    return


@app.cell
def _(df_mol, pl):
    # Count the number of heavy atoms
    df_with_count = df_mol.with_columns(
        pl.col("Molecule").map_elements(
            lambda x: x.GetNumHeavyAtoms(),
            return_dtype=pl.Int64
        ).alias("Heavy Atom Count")
    )

    # Display it
    df_with_count
    return (df_with_count,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Substructure Highlighting

    We can easily highlight substructures. With Polars, highlighting is applied at the DataFrame level, and the accessor returns a **new** DataFrame: keep the return value, because the frame you called it on is left untouched.
    """)
    return


@app.cell
def _(df_with_count):
    # Highlight aromatic N-C-N bonds; the highlighted frame is the return value
    df_highlighted_ncn = df_with_count.chem.highlight("Molecule", "ncn")

    # Display it
    df_highlighted_ncn
    return (df_highlighted_ncn,)


@app.cell
def _(df_highlighted_ncn):
    # Remove the highlighting (also removes any other display callbacks)
    df_plain = df_highlighted_ncn.chem.reset_depictions("Molecule")

    # Display it
    df_plain
    return


@app.cell
def _(mo):
    mo.md(r"""
    You can also highlight based on another column. This is useful if you have different SMARTS patterns that you'd like to highlight in each molecule.
    """)
    return


@app.cell
def _(df_with_count, pl):
    # Add a SMARTS column with patterns
    df_with_smarts = df_with_count.with_columns(
        pl.lit(["cc", "cnc", "ncn"]).alias("SMARTS")
    )
    df_with_smarts.head()
    return (df_with_smarts,)


@app.cell
def _(mo):
    mo.md(r"""
    Let's highlight those patterns. Note that ```highlight_using_column``` returns a new DataFrame with the highlighted column:
    """)
    return


@app.cell
def _(df_with_smarts):
    df_highlighted = df_with_smarts.chem.highlight_using_column("Molecule", "SMARTS")
    df_highlighted
    return (df_highlighted,)


@app.cell
def _(mo):
    mo.md(r"""
    Note that ```highlight_using_column``` produces a different kind of output column where the elements are no longer molecules (they are in fact ```RDKitDisplay``` objects, in a column of dtype ```rddisplay```). This is required to enable highlighting different substructures on a per-cell basis, versus highlighting the same substructure for an entire column. You can always check the datatypes:
    """)
    return


@app.cell
def _(df_highlighted):
    print(df_highlighted.dtypes)
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Empty Molecules

    Empty molecules render an image in blue text. By default the size is 200x200 px.
    """)
    return


@app.cell
def _(Chem):
    _empty_mol = Chem.Mol()
    _empty_mol
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Design Unit DataFrames

    Not available with RDKit: design units are OpenEye only. Instead, put the ligand and the protein that we loaded above into a molecule column as separate molecules.
    """)
    return


@app.cell
def _(ligand, pl, protein):
    # Create a DataFrame and indicate that "Molecule" is a molecule column
    du_df = pl.DataFrame({
        "Molecule": [ligand, protein],
        "Component": ["BCL6-760", "Protein"],
        "PDB ID": ["9Q03", "9Q03"],
        "Notes": ["Ligand from the binding site file", "Binding site without the ligand"]
    }).chem.as_molecule("Molecule")

    # Display it
    du_df.head()
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Aligned Molecule Depictions

    Sometimes you may have multiple molecules in a DataFrame that you may want to have aligned. There are two options:

    1. Use ```align_depictions``` and you will regenerate the 2D coordinates of the molecules in a column based on a reference.
    2. Use ```highlight``` with a reference, and it will both align and highlight the molecule.

    Let's first take a look at our DataFrame. See how the bicyclic pyrimidine is not always in the same orientation?
    """)
    return


@app.cell
def _(EXAMPLES_DIRECTORY, rdplr):
    egfr_df = rdplr.read_smi(EXAMPLES_DIRECTORY / "assets" / "egfr.smi")
    egfr_df = egfr_df.rename({"Molecule": "Original"})
    egfr_df.head()
    return (egfr_df,)


@app.cell
def _(mo):
    mo.md(r"""
    Let's align based on the following template structure. This template was drawn in ChemDraw and saved as an MDL MOL file. We are going to read it in with ```Chem.MolFromMolFile```, which keeps the query features of the file (here, the two ring substituents that match any heavy atom).
    """)
    return


@app.cell
def _(Chem, EXAMPLES_DIRECTORY):
    alignment_template = Chem.MolFromMolFile(str(EXAMPLES_DIRECTORY / "assets" / "egfr_template.mol"))

    # Show the template
    alignment_template
    return (alignment_template,)


@app.cell
def _(mo):
    mo.md(r"""
    Let's take a look at the ```align_depictions``` route, first. We're creating a new column called ```Aligned``` so that we can compare it to the original structure.

    **Note**: With Polars, ```copy_molecules``` makes the copy and ```align_depictions``` aligns it; both hand back a new DataFrame, so each step is an assignment:
    """)
    return


@app.cell
def _(alignment_template, egfr_df):
    # Copy the Original column into a new column, then align the copy
    egfr_df_aligned = egfr_df.chem.copy_molecules("Original", "Aligned")
    egfr_df_aligned = egfr_df_aligned.chem.align_depictions("Aligned", alignment_template)

    egfr_df_aligned.head()
    return (egfr_df_aligned,)


@app.cell
def _(mo):
    mo.md(r"""
    Now lets look at the highlight route. Passing ```ref``` to ```highlight``` aligns the depictions and highlights the template substructure in one call, so you can align and highlight using different templates if you wish.
    """)
    return


@app.cell
def _(alignment_template, egfr_df_aligned):
    # Copy the Original column again, for the highlighted version
    egfr_df_full = egfr_df_aligned.chem.copy_molecules("Original", "Highlighted")

    # Align to the template and highlight it, in one call
    egfr_df_full = egfr_df_full.chem.highlight("Highlighted", alignment_template, ref=alignment_template)

    egfr_df_full.head()
    return


@app.cell
def _(mo):
    mo.md(r"""
    It should be noted that a column can only be aligned to a single reference (at the moment). Subsequent calls to functions that set an alignment reference will override previous references.

    # Fingerprint Similarity

    You can color the fingerprint similarity between two structures. By default, this uses RDKit path fingerprints of size 4096 (paths of up to 4 bonds). Note that the resulting columns are ```rddisplay``` columns, so they cannot be manipulated as molecules any longer.

    Note that the second argument is optional. If this argument is omitted, then the first valid molecule in the DataFrame will be used as a reference.
    """)
    return


@app.cell
def _(Chem, EXAMPLES_DIRECTORY):
    # Read a reference molecule: the first structure in the file
    # (egfr.smi has no title column, so the supplier's numeric name is cleared)
    refmol = Chem.SmilesMolSupplier(
        str(EXAMPLES_DIRECTORY / "assets" / "egfr.smi"), titleLine=False, nameColumn=-1
    )[0]
    refmol.ClearProp("_Name")

    # Display it
    refmol
    return (refmol,)


@app.cell
def _(EXAMPLES_DIRECTORY, rdplr, refmol):
    # Re-read the EGFR DataFrame
    egfr_fpsim_df = rdplr.read_smi(str(EXAMPLES_DIRECTORY / "assets" / "egfr.smi"))

    # Calculate fingerprint similarity (returns a new DataFrame)
    egfr_fpsim_df = egfr_fpsim_df.chem.fingerprint_similarity("Molecule", refmol)
    egfr_fpsim_df.head()
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
