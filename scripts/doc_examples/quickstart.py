"""RDKit examples for docs/quickstart.rst."""

import pandas as pd
import rdpandas  # noqa: F401  (registers the .chem accessor)
from rdkit import Chem

import cnotebook
from cnotebook import MolGrid, molgrid


def benzene() -> Chem.Mol:
    """Benzene with its title, as displayed in a notebook cell.

    :returns: The molecule.
    """
    # Create a molecule from SMILES
    mol = Chem.MolFromSmiles("c1ccccc1")
    mol.SetProp("_Name", "Benzene")
    return mol


def benzene_scaled() -> Chem.Mol:
    """Benzene drawn after the quick start's global context changes.

    :returns: The molecule; the context changes stay in place while it is rendered.
    """
    # The page creates the molecule in an earlier section, before the context changes.
    mol = Chem.MolFromSmiles("c1ccccc1")
    mol.SetProp("_Name", "Benzene")

    # Access the rendering context
    ctx = cnotebook.cnotebook_context.get()

    ctx.width = 300
    ctx.height = 300
    ctx.title_font_scale = 0.25
    ctx.auto_scale = True  # size the structure to fill the 300x300 canvas
    return mol


def quickstart_table() -> pd.DataFrame:
    """The quick start's pandas DataFrame with an RDKit molecule column.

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


def small_molgrid() -> MolGrid:
    """A MolGrid of three RDKit molecules.

    :returns: The grid.
    """
    # Create molecules
    molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]

    # Display interactive grid
    grid = molgrid(molecules)
    return grid
