"""RDKit examples for docs/molgrid.rst."""

import pandas as pd
import rdpandas  # noqa: F401  (registers the .chem accessor)
from rdkit import Chem
from rdkit.Chem import Descriptors

from cnotebook import MolGrid


def simple_molgrid() -> MolGrid:
    """A MolGrid of three RDKit molecules built from a plain list.

    :returns: The grid.
    """
    # Create molecules
    molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]

    # Create and display grid
    grid = MolGrid(molecules)
    return grid


def molgrid_selection() -> MolGrid:
    """The simple grid, in which the screenshot's actions select benzene.

    :returns: The grid.
    """
    molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]
    grid = MolGrid(molecules)
    return grid


def molgrid_no_info() -> MolGrid:
    """The simple grid without the per-card info button.

    :returns: The grid.
    """
    molecules = [Chem.MolFromSmiles(smi) for smi in ["CCO", "c1ccccc1", "CC(=O)O"]]
    grid = MolGrid(molecules, information=False)
    return grid


def molgrid_pin_data() -> MolGrid:
    """The DataFrame grid, in which the screenshot's actions pin two tooltips.

    :returns: The grid.
    """
    # Create DataFrame
    df = pd.DataFrame(
        {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
    ).chem.as_molecule("Molecule")

    # Calculate some properties
    df["MW"] = df.Molecule.apply(Descriptors.MolWt)
    df["PSA"] = df.Molecule.apply(Descriptors.TPSA)
    df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
    df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)

    # Display the grid (using the 'Molecule' column for structures)
    grid = df.chem.molgrid("Molecule")
    return grid


def molgrid_pin_data_subset() -> MolGrid:
    """The DataFrame grid with only MW and PSA in the tooltips.

    :returns: The grid.
    """
    # Create DataFrame
    df = pd.DataFrame(
        {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
    ).chem.as_molecule("Molecule")

    # Calculate some properties
    df["MW"] = df.Molecule.apply(Descriptors.MolWt)
    df["PSA"] = df.Molecule.apply(Descriptors.TPSA)
    df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
    df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)

    # Display the grid and only show MW and PSA
    grid = df.chem.molgrid("Molecule", data=["MW", "PSA"])
    return grid


def molgrid_dataframe_accessor() -> MolGrid:
    """The grid from the DataFrame-level accessor, which carries the frame's data.

    :returns: The grid.
    """
    # Create DataFrame
    df = pd.DataFrame(
        {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
    ).chem.as_molecule("Molecule")

    # Calculate some properties
    df["MW"] = df.Molecule.apply(Descriptors.MolWt)
    df["PSA"] = df.Molecule.apply(Descriptors.TPSA)
    df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
    df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)

    # Display the grid
    grid = df.chem.molgrid("Molecule")
    return grid


def molgrid_series_accessor() -> MolGrid:
    """The grid from the Series-level accessor, which carries the molecules only.

    :returns: The grid.
    """
    # Create DataFrame
    df = pd.DataFrame(
        {"Molecule": ["CCO", "c1ccccc1", "CC(=O)O"]}
    ).chem.as_molecule("Molecule")

    # Calculate some properties
    df["MW"] = df.Molecule.apply(Descriptors.MolWt)
    df["PSA"] = df.Molecule.apply(Descriptors.TPSA)
    df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
    df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)

    # Display the grid
    grid = df.Molecule.chem.molgrid()
    return grid


def molgrid_search_box() -> MolGrid:
    """The cluster example's grid as first displayed, with its cluster controls.

    :returns: The grid.
    """
    # Example data
    df = pd.DataFrame({
        "Molecule": ['CCO', 'CC(=O)O', 'c1ccccc1', 'CC(=O)Nc1ccc(O)cc1',
                     'CC(C)Cc1ccc(C(C)C(=O)O)cc1'],
        "Name": ['Ethanol', 'Acetic Acid', 'Benzene', 'Acetaminophen', 'Ibuprofen'],
        "Cluster": ['A', 'A', 'B', 'B', 'C']  # Can be any type
    }).chem.as_molecule("Molecule")

    # Create the grid specifying that "Cluster" contains cluster labels
    grid = df.chem.molgrid("Molecule", cluster="Cluster")
    return grid


def molgrid_cluster_b() -> MolGrid:
    """The cluster example's grid, in which the screenshot's actions choose cluster B.

    :returns: The grid.
    """
    # Example data
    df = pd.DataFrame({
        "Molecule": ['CCO', 'CC(=O)O', 'c1ccccc1', 'CC(=O)Nc1ccc(O)cc1',
                     'CC(C)Cc1ccc(C(C)C(=O)O)cc1'],
        "Name": ['Ethanol', 'Acetic Acid', 'Benzene', 'Acetaminophen', 'Ibuprofen'],
        "Cluster": ['A', 'A', 'B', 'B', 'C']  # Can be any type
    }).chem.as_molecule("Molecule")

    # Create the grid specifying that "Cluster" contains cluster labels
    grid = df.chem.molgrid("Molecule", cluster="Cluster")
    return grid
