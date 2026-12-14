"""RDKit examples for docs/dataframes.rst."""

import pandas as pd
import rdpandas  # noqa: F401  (registers the .chem accessor)


def molecule_frame() -> pd.DataFrame:
    """The pandas section's three molecules, with the SMILES column converted to RDKit molecules.

    :returns: The frame, with ``Name`` and ``Molecule`` columns.
    """
    df = pd.DataFrame({
        "Name": ["Benzene", "Pyridine", "Pyrimidine"],
        "Molecule": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
    })

    # Convert SMILES column to molecules (in place)
    df.chem.as_molecule("Molecule", inplace=True)
    return df


def pandas_molecules() -> pd.DataFrame:
    """The molecule frame as "Creating Molecule Columns" displays it.

    :returns: The frame.
    """
    df = molecule_frame()
    return df


def pandas_highlight_a() -> pd.DataFrame:
    """Benzene rings highlighted with the default overlay ball-and-stick style.

    :returns: The frame.
    """
    df = molecule_frame()

    # Highlight a single pattern using the DataFrame above
    df.Molecule.chem.highlight("c1ccccc1")  # Highlight benzene rings
    return df


def pandas_highlight_b() -> pd.DataFrame:
    """Benzene rings highlighted with light blue sticks.

    :returns: The frame.
    """
    df = molecule_frame()

    # Highlight using normal stick highlighting
    df.Molecule.chem.highlight("c1ccccc1", style="stick", color="#a0a0ff")  # Light blue
    return df


def pandas_highlight_c() -> pd.DataFrame:
    """Each row highlighted with the SMARTS pattern in its ``Pattern`` column.

    :returns: The frame, with the added ``highlighted_substructures`` display column.
    """
    df = molecule_frame()

    # Add a different pattern for each row
    df["Pattern"] = ["cc", "cnc", "ncn"]

    # Highlight using that pattern with a slightly different style
    df = df.chem.highlight_using_column("Molecule", "Pattern")
    return df
