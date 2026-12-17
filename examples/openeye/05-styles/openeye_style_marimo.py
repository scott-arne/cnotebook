"""Molecule Styles - Marimo Notebook

Draws the same molecules in each built-in cnotebook style with the OpenEye engine, and shows
how to set a style for a session, for one render, and how to define your own.

Run with: marimo edit openeye_style_marimo.py
"""

import marimo

__generated_with = "0.19.11"
app = marimo.App(width="medium")

with app.setup:
    """Import required packages."""
    import marimo as mo
    import cnotebook
    from cnotebook.context import render_options
    from cnotebook.pandas_ext import render_dataframe
    from cnotebook.render import molecule_to_html
    from cnotebook.styles import get_style, list_styles, register_style
    import pandas as pd
    import oepandas  # adds the .chem accessor to DataFrames
    from openeye import oechem

    STYLES = ("openeye", "rdkit", "acs1996")


@app.function
def compare_styles(draw, styles=STYLES):
    """Call draw() once in each style and lay the pictures out in a row."""
    figures = []
    for name in styles:
        with render_options(style=name):
            figures.append(
                f"<figure style='margin:0'>{draw()}"
                f"<figcaption style='text-align:center'><code>{name}</code></figcaption></figure>"
            )
    row = "".join(figures)
    return mo.Html(f"<div style='display:flex;flex-wrap:wrap;gap:24px;align-items:flex-end'>{row}</div>")


@app.cell(hide_code=True)
def intro():
    """Introduction."""
    mo.md(
        r"""
        # Molecule Styles

        A style decides how cnotebook draws molecules: atom colours, line widths, label fonts, title
        placement and highlight colours. Three styles are built in, and you can define your own. This
        notebook draws the same molecules in each style with the OpenEye engine.
        """
    )
    return


@app.cell(hide_code=True)
def builtin_header():
    """Built-in styles header."""
    mo.md(
        r"""
        ## Built-in Styles

        `list_styles()` lists every registered style:

        - `openeye`, the default, is the OpenEye Toolkits' own look.
        - `rdkit` copies RDKit's default look: RDKit's element colours, narrower label gaps, RDKit's
          pink highlights and the title at the bottom.
        - `acs1996` follows ChemDraw's ACS Document 1996 style sheet, the usual style for journal
          figures: every atom and bond black, Arial labels and ACS proportions for line width, bond
          spacing and label size.
        """
    )
    return


@app.cell
def builtin_list():
    """List the registered styles."""
    list_styles()
    return


@app.cell(hide_code=True)
def one_molecule_header():
    """One molecule header."""
    mo.md(
        r"""
        ## One Molecule in Every Style

        `render_options(style=...)` changes the style inside a `with` block. marimo draws a cell's output after the cell has finished, when the block has already ended, so the helper `compare_styles` (defined with the imports) makes the HTML inside the block and puts one picture per style side by side.
        """
    )
    return


@app.cell
def one_molecule():
    """Draw clopidogrel in every style."""
    clopidogrel = oechem.OEGraphMol()
    oechem.OESmilesToMol(clopidogrel, "COC(=O)[C@H](c1ccccc1Cl)N1CCc2sccc2C1")
    clopidogrel.SetTitle("clopidogrel")

    compare_styles(lambda: molecule_to_html(clopidogrel))
    return (clopidogrel,)


@app.cell(hide_code=True)
def highlight_header():
    """Highlights header."""
    mo.md(
        r"""
        ## Highlights in Every Style

        A highlight that names no colour takes its colour from the style. Here the benzene rings are highlighted, and `render_dataframe` draws the same frame once in each style:
        """
    )
    return


@app.cell
def make_frames():
    """Build the drug frame and a highlighted copy."""
    drugs = pd.DataFrame(
        [
            ("clopidogrel", "COC(=O)[C@H](c1ccccc1Cl)N1CCc2sccc2C1"),
            ("caffeine", "Cn1cnc2c1c(=O)n(C)c(=O)n2C"),
            ("ciprofloxacin", "O=C(O)c1cn(C2CC2)c2cc(N3CCNCC3)c(F)cc2c1=O"),
            ("omeprazole", "COc1ccc2[nH]c(S(=O)Cc3ncc(C)c(OC)c3C)nc2c1"),
            ("fosfomycin", "C[C@@H]1O[C@@H]1P(=O)(O)O"),
        ],
        columns=["Name", "Molecule"],
    )
    drugs.chem.as_molecule("Molecule", inplace=True)

    highlighted = drugs[drugs["Name"].isin(["clopidogrel", "ciprofloxacin", "omeprazole"])].reset_index(drop=True)
    highlighted.chem.highlight("Molecule", "c1ccccc1")
    return drugs, highlighted


@app.cell
def highlight_in_every_style(highlighted):
    """Show the highlighted frame in every style."""
    _sections = []
    for _name in STYLES:
        with render_options(style=_name):
            _sections.append(mo.md(f"#### `{_name}`"))
            _sections.append(mo.Html(render_dataframe(highlighted)))
    mo.vstack(_sections)
    return


@app.cell(hide_code=True)
def session_header():
    """Session style header."""
    mo.md(
        r"""
        ## Setting the Style for a Whole Session

        `set_style` on the global context changes every render that follows: molecules, DataFrames and MolGrid. Pick a style; the cell below sets it and the cells after it redraw.
        """
    )
    return


@app.cell
def style_picker():
    """Choose the session style."""
    picker = mo.ui.dropdown(options=list(list_styles()), value="openeye", label="Session style")
    picker
    return (picker,)


@app.cell
def set_session_style(picker):
    """Set the global style from the picker."""
    cnotebook.cnotebook_context.get().set_style(picker.value)
    style_name = picker.value
    return (style_name,)


@app.cell
def session_frame(drugs, style_name):
    """Show the frame in the session style."""
    mo.vstack([mo.md(f"Drawn in `{style_name}`:"), drugs])
    return


@app.cell
def session_grid(drugs, style_name):
    """Show a MolGrid in the session style."""
    _grid = drugs.chem.molgrid("Molecule")
    _grid.display()
    return


@app.cell(hide_code=True)
def one_render_header():
    """One render header."""
    mo.md(
        r"""
        ## Drawing One Render in a Different Style

        A copy of the global context with its own style draws in that style and leaves the session alone. Pass it to `molecule_to_html`:
        """
    )
    return


@app.cell
def copied_context(clopidogrel):
    """Draw with a copied context."""
    _acs = cnotebook.cnotebook_context.get().copy()
    _acs.set_style("acs1996")

    mo.Html(molecule_to_html(clopidogrel, ctx=_acs))
    return


@app.cell(hide_code=True)
def render_options_header():
    """render_options header."""
    mo.md(
        r"""
        `render_options` does the same inside its `with` block, as long as the HTML is made inside the block:
        """
    )
    return


@app.cell
def render_options_frame(drugs):
    """Draw a frame inside render_options."""
    with render_options(style="rdkit"):
        _html = render_dataframe(drugs)
    mo.Html(_html)
    return


@app.cell(hide_code=True)
def custom_header():
    """Custom style header."""
    mo.md(
        r"""
        ## Defining Your Own Style

        `derive` copies a style and changes the fields you name, and `register_style` makes it available by name. This style keeps ACS 1996 but draws thicker bonds and puts the title on top. `replace=True` lets the cell run again.
        """
    )
    return


@app.cell
def custom_style(clopidogrel):
    """Register and compare a custom style."""
    register_style(
        get_style("acs1996").derive("acs_bold", bond_width=1.5, title_location="top"),
        replace=True,
    )

    compare_styles(lambda: molecule_to_html(clopidogrel), styles=("acs1996", "acs_bold"))
    return


@app.cell(hide_code=True)
def toml_note():
    """Configuration file note."""
    mo.md(
        r"""
        A `[styles.<name>]` table in `~/.config/cnotebook/config.toml` defines the same style in every session, and `[render] style` makes it the default:

        ```toml
        [styles.acs_bold]
        base = "acs1996"
        bond_width = 1.5
        title_location = "top"

        [render]
        style = "acs_bold"
        ```
        """
    )
    return


if __name__ == "__main__":
    app.run()
