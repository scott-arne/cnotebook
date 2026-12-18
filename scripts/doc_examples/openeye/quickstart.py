"""OpenEye examples for docs/quickstart.rst."""

import oepandas  # noqa: F401  (registers the .chem accessor)
import pandas as pd
from openeye import oechem

import cnotebook


def benzene() -> oechem.OEGraphMol:
    """Benzene with its title, as displayed in a notebook cell.

    :returns: The molecule.
    """
    # Create a molecule from SMILES
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1")
    mol.SetTitle("Benzene")
    return mol


def benzene_scaled() -> oechem.OEGraphMol:
    """Benzene drawn after the quick start's global context changes.

    :returns: The molecule; the context changes stay in place while it is rendered.
    """
    # The page creates the molecule in an earlier section, before the context changes.
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1")
    mol.SetTitle("Benzene")

    # Access the rendering context
    ctx = cnotebook.cnotebook_context.get()

    ctx.width = 300
    ctx.height = 300
    ctx.title_font_scale = 0.25
    ctx.auto_scale = True  # size the structure to fill the 300x300 canvas
    return mol


def quickstart_table() -> pd.DataFrame:
    """The quick start's pandas DataFrame with an OpenEye molecule column.

    :returns: The frame.
    """
    # Create a DataFrame with SMILES
    df = pd.DataFrame({
        "Name": ["Benzene", "Pyridine", "Pyrimidine"],
        "SMILES": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
    })

    # Convert SMILES to molecules
    df.chem.as_molecule("SMILES", inplace=True)
    return df
