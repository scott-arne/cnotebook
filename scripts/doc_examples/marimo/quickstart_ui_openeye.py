"""The quick start's DataFrame in marimo's table UI, with OpenEye molecules (docs/quickstart.rst)."""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full")


@app.cell
def _():
    import oepandas  # noqa: F401  (registers the .chem accessor)
    import pandas as pd

    import cnotebook  # noqa: F401  (registers the molecule formatters)

    return (pd,)


@app.cell
def _(pd):
    # Create a DataFrame with SMILES
    df = pd.DataFrame({
        "Name": ["Benzene", "Pyridine", "Pyrimidine"],
        "SMILES": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
    })

    # Convert SMILES to molecules
    df.chem.as_molecule("SMILES", inplace=True)

    # Displayed as the cell's last expression, so cnotebook's formatter builds the table.
    df  # noqa: B018
    return  # noqa: PLR1711


if __name__ == "__main__":
    app.run()
