"""OpenEye examples for the README.md DataFrame screenshots."""

import oepandas as oepd  # also registers the .chem accessor
import pandas as pd
from openeye import oemolprop


def simple_pandas() -> pd.DataFrame:
    """Three molecules with their names and hydrogen bond counts, as a notebook table.

    :returns: The frame.
    """
    df = pd.DataFrame({
        "Molecule": ["CCO", "c1ccccc1", "CC(=O)O"],
        "IUPAC": ["ethanol", "benzene", "acetic acid"],
    }).chem.as_molecule("Molecule")

    df["HBA"] = df.Molecule.apply(oemolprop.OEGetHBondAcceptorCount)
    df["HBD"] = df.Molecule.apply(oemolprop.OEGetHBondDonorCount)
    return df


def pandas_highlight_align() -> pd.DataFrame:
    """The README's pandas example: the rotated molecules, highlighted, beside aligned copies.

    The asset path is relative to the repository root, as in the README example.

    :returns: The frame, with ``Original`` and ``Aligned`` columns.
    """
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
    return df
