"""The MolGrid guide's simple grid, live, for the SMARTS filter screenshot (docs/molgrid.rst).

A SMARTS search runs in the kernel, so a saved static grid cannot show one; this app
serves the grid as a live widget instead.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full")


@app.cell
def _():
    from rdkit import Chem

    from cnotebook import MolGrid

    return Chem, MolGrid


@app.cell
def _(Chem, MolGrid):
    # Create molecules
    molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]

    # Create and display grid
    grid = MolGrid(molecules)
    grid.display()
    return  # noqa: PLR1711


if __name__ == "__main__":
    app.run()
