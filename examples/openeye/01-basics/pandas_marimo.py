import marimo

__generated_with = "0.19.11"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import cnotebook
    from cnotebook import molgrid
    from cnotebook.context import render_options
    import pandas as pd
    import oepandas as oepd
    from pathlib import Path
    from openeye import oechem, oedepict

    EXAMPLES_DIRECTORY = Path(__file__).parent.parent.parent
    return (
        EXAMPLES_DIRECTORY,
        cnotebook,
        mo,
        molgrid,
        oechem,
        oedepict,
        oepd,
        pd,
        render_options,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Table of Contents

    - [Basic Usage](#basic-usage)
      - [Displaying Grids of Molecules](#displaying-grids-of-molecules)
      - [Design Units](#design-units)
      - [Advanced: Changing the Rendering Options](#advanced-changing-the-rendering-options)
    - [Pandas Usage](#pandas-usage)
      - [Substructure Highlighting](#substructure-highlighting)
    - [Styling DataFrames](#styling-dataframes)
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

    Let's start with just viewing any object that derives from```oechem.OEMolBase``` (scroll further if you are looking for Pandas examples).
    """)
    return


@app.cell
def _(oechem):
    pyrimidine = oechem.OEGraphMol()
    oechem.OESmilesToMol(pyrimidine, "n1cnccc1")
    pyrimidine
    return (pyrimidine,)


@app.cell
def _(mo):
    mo.md(r"""
    How did this happen? When Marimo encounters the bare mol statement, it tries to display the molecule in any way it knows how. Usually this will just be an obscure string representation of a molecule that OpenEye provides: `oechem.OEGraphMol; proxy of ....` However, CNotebook has informed Marimo on how to display molecules, so we see an image rather than that obscure string representation.

    **Rendering OE2DMolDisplay Objects**

    The same works with OE2DMolDisplay objects, which can include advanced rendering. For example, adding atom indices to the depiction of the molecule that we just created:
    """)
    return


@app.cell
def _(oechem, oedepict, pyrimidine):
    # Prepare the molecule for depiction
    oedepict.OEPrepareDepiction(pyrimidine)

    # Set the depiction options
    _opts = oedepict.OE2DMolDisplayOptions(250, 250, oedepict.OEScale_AutoScale)
    _opts.SetAtomPropertyFunctor(oedepict.OEDisplayAtomIdx())
    _opts.SetAtomPropLabelFont(oedepict.OEFont(oechem.OEDarkGreen))

    # Create the display object
    _disp = oedepict.OE2DMolDisplay(pyrimidine, _opts)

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
def _(oechem, oedepict, pyrimidine):
    # Prepare the molecule for depiction
    oedepict.OEPrepareDepiction(pyrimidine)

    # Highlight the aromatic N-C-N in the molecule
    _subs = oechem.OESubSearch("ncn")

    _opts = oedepict.OE2DMolDisplayOptions(250, 250, oedepict.OEScale_AutoScale)
    _opts.SetAtomPropertyFunctor(oedepict.OEDisplayAtomIdx())
    _opts.SetAtomPropLabelFont(oedepict.OEFont(oechem.OEDarkGreen))
    _disp = oedepict.OE2DMolDisplay(pyrimidine, _opts)

    # Highlight all the matches in the molecule
    for _match in _subs.Match(pyrimidine, True):
        oedepict.OEAddHighlighting(
            _disp, 
            oechem.OEColor(oechem.OELightBlue),
            oedepict.OEHighlightStyle_Stick, 
            _match
        )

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
def _(molgrid, oechem):
    # Create some sample molecules
    example_mols = []
    for _i, _smi in enumerate(["n1cnccc1", "c1ccccc1", "CCO", "C(=O)O", "CCCC"]):
        _mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(_mol, _smi)

        # We can title them too!
        _mol.SetTitle(f'Molecule {_i+1}')

        example_mols.append(_mol)

    # Render into an interactive grid
    grid = molgrid(example_mols)
    grid.display()
    return (example_mols,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Design Units

    If you display a design unit, it will render the ligand or indicate that the design unit is apo.
    """)
    return


@app.cell
def _(EXAMPLES_DIRECTORY, oechem):
    # Read an example design unit
    du = oechem.OEDesignUnit()
    oechem.OEReadDesignUnit(str(EXAMPLES_DIRECTORY / "assets" / "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu"), du)

    # Display it
    du
    return (du,)


@app.cell
def _(du, oechem):
    # Modify the design unit by deleting the ligand
    apo_du = oechem.OEDesignUnit()
    oechem.OESubsetDesignUnit(
        apo_du,
        du,
        oechem.OEDesignUnitComponents_MacroMolComponents
    )
    apo_du
    return (apo_du,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Advanced: Changing the Rendering Options

    Basic rendering of molecules within Jupyter Notebooks is controlled by a global context. For simplicity, modifying the global context affects the display of molecules both in Marimo (i.e., when you display molecules as above) and in Pandas, which has not yet been introduced.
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
def _(ctx, oechem):
    # Create a very long molecule - by default this much too large to render in a normal cell
    _long_mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(_long_mol, "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC")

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
    Editing the global context affects everything that comes after it. To change the options for one block only, use the ```render_options``` context manager, which puts the previous values back when the block ends - even if the block raises.
    """)
    return


@app.cell
def _(example_mols, mo, render_options):
    # Render one molecule as SVG without disturbing the global context
    with render_options(image_format="svg", width=150, height=150):
        mo.output.append(example_mols[0])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Pandas Usage

    Similar to the simple examples above, the idea was to develop something that "just works" in a Notebook. Most of the
    time you just don't want to have to think about it.

    Let's create a sample DataFrame with no molecule objects:
    """)
    return


@app.cell
def _(pd):
    data = [
        {"Name": "Benzene", "Molecule": "c1ccccc1"},
        {"Name": "Pyridine", "Molecule": "c1cnccc1"},
        {"Name": "Pyrimidine", "Molecule": "n1cnccc1"}
    ]

    # Create the DataFrame
    df = pd.DataFrame(data)

    # Display it
    df
    return (df,)


@app.cell
def _(mo):
    mo.md(r"""
    Now let's convert the SMILES to molecules. This is easy with a transparent extension added to Pandas by the ```OEPandas``` package:
    """)
    return


@app.cell
def _(df):
    # Convert the Pandas series to molecules
    # This can also take a list of columns to convert to molecule as well
    df.chem.as_molecule("Molecule", inplace=True)

    # Display it
    df
    return


@app.cell
def _(mo):
    mo.md(r"""
    Take a look at the **dtypes** (datatypes) for the columns. You'll see that the ```Molecule``` column has dtype ```molecule```, which means that we can perform chemistry-aware operations on the column. Pretty snazzy.
    """)
    return


@app.cell
def _(df):
    print(df.dtypes)
    return


@app.cell
def _(df, oechem):
    # Count the number of heavy atoms
    df["Heavy Atom Count"] = df.Molecule.apply(lambda x: oechem.OECount(x, oechem.OEIsHeavy()))

    # Display it
    df
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Substructure Highlighting

    We can easily highlight substructures:
    """)
    return


@app.cell
def _(df):
    # Highlight aromatic N-C-N bonds
    df.Molecule.chem.highlight("ncn")

    # Display it
    df
    return


@app.cell
def _(df):
    # Remove the highlighting (also removes any other display callbacks)
    df.chem.reset_depictions()

    # Display it
    df
    return


@app.cell
def _(mo):
    mo.md(r"""
    You can also highlight based on another column. This is useful if you have different SMARTS patterns that you'd like to highlight in each molecule.
    """)
    return


@app.cell
def _(df, pd):
    # Add a SMARTS column with patterns
    df["SMARTS"] = pd.Series(["cc", "cnc", "ncn"], dtype=str)
    df.head()
    return


@app.cell
def _(mo):
    mo.md(r"""
    Let's highlight those patterns.
    """)
    return


@app.cell
def _(df):
    df.chem.highlight_using_column("Molecule", "SMARTS", inplace=True)
    df
    return


@app.cell
def _(mo):
    mo.md(r"""
    Note that ```highlight_using_column``` produces a different kind of output column where the elements are no longer molecules (they are in fact ```oedepict.OE2DMolDisplay``` objects). This is required to enable highlighting different substructures on a per-cell basis, versus highlighting the same substructure for an entire column. You can always check the datatypes:
    """)
    return


@app.cell
def _(df):
    print(df.dtypes)
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Styling DataFrames

    ```df.chem.style()``` hands back a Pandas ```Styler``` that renders the molecule columns and escapes everything else, so the usual Pandas styling can be layered on top of the structures. The Styler captures the frame and its render options when ```style()``` is called, so build it after the frame is the way you want it.
    """)
    return


@app.cell
def _(oechem, pd):
    styled_df = pd.DataFrame({
        "Name": ["Ethanol", "Benzene", "Acetaminophen"],
        "Molecule": ["CCO", "c1ccccc1", "CC(=O)Nc1ccc(O)cc1"]
    })
    styled_df.chem.as_molecule("Molecule", inplace=True)
    styled_df["MW"] = styled_df.Molecule.apply(oechem.OECalculateMolecularWeight)

    # Colour the MW column; the molecule column still renders as structures
    styled_df.chem.style().background_gradient(subset=["MW"])
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Empty Molecules

    Empty molecules render an image in blue text. By default the size is 200x200 px.
    """)
    return


@app.cell
def _(oechem):
    _empty_mol = oechem.OEGraphMol()
    _empty_mol
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Design Unit DataFrames

    You can also use design units in DataFrames in the same way as molecules.
    """)
    return


@app.cell
def _(apo_du, du, pd):
    # Create a DataFrame and indicate that "DesignUnit" is an OEDesignUnit column
    du_df = pd.DataFrame({
        "DesignUnit": [du, apo_du],
        "Ligand": ["BCL6-760", "Apo"],
        "PDB ID": ["9Q03", "9Q03"],
        "Notes": ["Spruce prepared PDB", "Manually deleted ligand"]
    }).chem.as_design_unit("DesignUnit")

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
def _(EXAMPLES_DIRECTORY, oepd):
    egfr_df = oepd.read_smi(EXAMPLES_DIRECTORY / "assets" / "egfr.smi")
    egfr_df = egfr_df.rename(columns={"Molecule": "Original"})
    egfr_df.head()
    return (egfr_df,)


@app.cell
def _(mo):
    mo.md(r"""
    Let's align based on the following template structure. This template was drawn in ChemDraw and saved as an MDL MOL file. We are going to read it in as an ```OEQMol```, which supports query features.
    """)
    return


@app.cell
def _(EXAMPLES_DIRECTORY, oechem):
    alignment_template = oechem.OEQMol()
    with oechem.oemolistream(str(EXAMPLES_DIRECTORY / "assets" / "egfr_template.mol")) as _ifs:
        oechem.OEReadMDLQueryFile(_ifs, alignment_template)

    # Show the template
    alignment_template
    return (alignment_template,)


@app.cell
def _(mo):
    mo.md(r"""
    Let's take a look at the ```align_depictions``` route, first. We're creating a new column called ```Aligned``` so that we can compare it to the original structure. Aligning replaces the molecules in that column with copies, which is why we align the copy and leave ```Original``` alone.
    """)
    return


@app.cell
def _(alignment_template, egfr_df):
    egfr_df["Aligned"] = egfr_df.Original.chem.copy_molecules()

    # Aligning reports what it aligned and what it skipped
    alignment_report = egfr_df.Aligned.chem.align_depictions(alignment_template)

    egfr_df.head()
    return (alignment_report,)


@app.cell
def _(alignment_report):
    alignment_report
    return


@app.cell
def _(mo):
    mo.md(r"""
    Now lets look at the highlight route. Note that we are providing the template to the ```highlight``` function twice, once for actually highlighting the structure and once for aligning the structure. This allows you to align and highlight using different templates if you wish.
    """)
    return


@app.cell
def _(alignment_template, egfr_df):
    egfr_df["Highlighted"] = egfr_df.Original.chem.copy_molecules()
    egfr_df.Highlighted.chem.highlight(alignment_template, ref=alignment_template)
    egfr_df.head()
    return


@app.cell
def _(mo):
    mo.md(r"""
    It should be noted that a column can only be aligned to a single reference (at the moment). Subsequent calls to functions that set an alignment reference will override previous references.

    # Fingerprint Similarity

    You can color the fingerprint similarity between two structures. By default, this uses OpenEye Tree fingerprints of size 4096 with default atom and bond definitions. Note that the resulting columns are ```display``` columns, so they cannot be manipulated as molecules any longer.

    Note that the second argument is optional. If this argument is omitted, then the first valid molecule in the DataFrame will be used as a reference.
    """)
    return


@app.cell
def _(EXAMPLES_DIRECTORY, oechem):
    # Read a reference molecule
    refmol = oechem.OEGraphMol()

    with oechem.oemolistream(str(EXAMPLES_DIRECTORY / "assets" / "egfr.smi")) as ifs:
        oechem.OEReadMolecule(ifs, refmol)
        refmol.SetTitle('')

    # Display it
    refmol
    return (refmol,)


@app.cell
def _(EXAMPLES_DIRECTORY, oepd, refmol):
    # Re-read the EGFR DataFrame
    egfr_fpsim_df = oepd.read_smi(str(EXAMPLES_DIRECTORY / "assets" / "egfr.smi"))

    # Calculate fingerprint similarity
    egfr_fpsim_df.chem.fingerprint_similarity("Molecule", refmol, inplace=True)
    egfr_fpsim_df.head()
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
