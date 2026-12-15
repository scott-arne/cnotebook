"""RDKit examples for the README.md gallery and DataFrame example."""

import urllib.request
from pathlib import Path

import pandas as pd
import rdpandas as rdpd  # also registers the .chem accessor
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdFingerprintGenerator
from rdkit.ML.Cluster import Butina

from cnotebook import MolGrid
from cnotebook.c3d import C3D

PDB_1JFF_URL = "https://files.rcsb.org/download/1JFF.pdb"
PDB_1JFF_CACHE = Path.home() / ".cache" / "cnotebook-docs" / "1JFF.pdb"


def simple_pandas() -> pd.DataFrame:
    """Three molecules with their names and hydrogen bond counts, as a notebook table.

    :returns: The frame.
    """
    df = pd.DataFrame({
        "Molecule": ["CCO", "c1ccccc1", "CC(=O)O"],
        "IUPAC": ["ethanol", "benzene", "acetic acid"],
    }).chem.as_molecule("Molecule")

    df["HBA"] = df.Molecule.apply(Descriptors.NumHAcceptors)
    df["HBD"] = df.Molecule.apply(Descriptors.NumHDonors)
    return df


def molgrid_cluster_view() -> MolGrid:
    """The two example series, clustered, in a grid whose screenshot shows one cluster.

    The OpenEye screenshot clusters circular fingerprints with HDBSCAN. Butina clustering
    from RDKit itself avoids a scikit-learn dependency and, at a 0.7 Tanimoto distance
    cutoff, puts the same 13 cathepsin K inhibitors in cluster 1.

    :returns: The grid, with a ``Cluster`` column of integer labels.
    """
    df = rdpd.read_sdf("examples/assets/two_series.sdf")

    # Morgan fingerprints, radius 2 (ECFP4-like)
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fps = [generator.GetFingerprint(mol) for mol in df.Molecule]

    # Butina clustering on Tanimoto distances; clusters come back largest first
    distances: list[float] = []
    for i in range(1, len(fps)):
        similarities = DataStructs.BulkTanimotoSimilarity(fps[i], fps[:i])
        distances.extend(1 - s for s in similarities)
    clusters = Butina.ClusterData(distances, len(fps), 0.7, isDistData=True)

    labels = [0] * len(fps)
    for label, members in enumerate(clusters):
        for index in members:
            labels[index] = label
    df["Cluster"] = labels

    grid = df.chem.molgrid("Molecule", cluster="Cluster")
    return grid


def c3d_1jff() -> C3D:
    """Tubulin (PDB 1JFF) and its bound taxol, TA1, as two molecules with the full GUI.

    The OpenEye screenshot shows 1JFF as one entry. RDKit has no design units, so the
    protein and the ligand are read from the PDB file and added as separate molecules.
    The file is downloaded once into ``~/.cache/cnotebook-docs``.

    :returns: The viewer.
    """
    if not PDB_1JFF_CACHE.is_file():
        PDB_1JFF_CACHE.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(PDB_1JFF_URL, PDB_1JFF_CACHE)

    complex_ = Chem.MolFromPDBFile(str(PDB_1JFF_CACHE))

    # Split the complex into taxol (residue TA1) and everything else
    ligand = Chem.SplitMolByPDBResidues(complex_, whiteList=["TA1"])["TA1"]
    protein = Chem.DeleteSubstructs(complex_, ligand)

    viewer = (
        C3D(width=999, height=691)
        .add_molecule(protein, name="1JFF")
        .add_molecule(ligand, name="TA1")
        .set_preset("sites")
        .zoom_to("TA1")
        .set_ui(sidebar=True, menubar=True, console=True)
    )
    return viewer


def pandas_highlight_align() -> pd.DataFrame:
    """The README's pandas example: the rotated molecules, highlighted, beside aligned copies.

    The asset path is relative to the repository root, as in the README example.

    :returns: The frame, with ``Original`` and ``Aligned`` columns.
    """
    # Read the example unaligned molecules
    df = rdpd.read_sdf("examples/assets/rotations.sdf", no_title=True)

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
