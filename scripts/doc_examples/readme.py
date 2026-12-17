"""RDKit examples for the README.md gallery and DataFrame example."""

import os
import shutil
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
DOWNLOAD_TIMEOUT = 60  # seconds without data before the download is abandoned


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
    complex_ = _load_1jff()

    # Split the complex into taxol (residue TA1) and everything else
    ligand = Chem.SplitMolByPDBResidues(complex_, whiteList=["TA1"])["TA1"]
    protein = Chem.DeleteSubstructs(complex_, ligand)

    viewer = (
        C3D(width=999, height=691)
        .add_molecule(protein, name="1JFF")
        .add_molecule(ligand, name="TA1")
        .set_preset("sites")
        # The OpenEye scene hides every stick but taxol's ("hide sticks, not resn TA1")
        .hide_style("stick", "1JFF")
        .zoom_to("TA1")
        .set_ui(sidebar=True, menubar=True, console=True)
    )
    return viewer


def _read_1jff(path: Path) -> Chem.Mol | None:
    """Parse a 1JFF PDB file, rejecting one that is incomplete.

    :param path: The PDB file.
    :returns: The complex, or ``None`` when the file does not end with an ``END`` record,
        RDKit cannot parse it, or it has no TA1.
    """
    # TA1 comes near the end of the file, so a cut-off transfer can hold a partial TA1
    # that RDKit still parses; only a complete file ends with an END record.
    if path.read_bytes().rstrip().rpartition(b"\n")[2].strip() != b"END":
        return None
    complex_ = Chem.MolFromPDBFile(str(path))
    if complex_ is None or "TA1" not in Chem.SplitMolByPDBResidues(complex_, whiteList=["TA1"]):
        return None
    return complex_


def _load_1jff() -> Chem.Mol:
    """Read the cached 1JFF complex, downloading it when the cache is missing or invalid.

    The download goes to a per-process ``.part`` sibling and replaces the cache only once it is complete,
    parses and holds TA1, so an interrupted transfer cannot leave a cache file that later
    runs trust.

    :returns: The complex.
    :raises RuntimeError: When the download fails or the downloaded file is invalid.
    """
    if PDB_1JFF_CACHE.is_file():
        cached = _read_1jff(PDB_1JFF_CACHE)
        if cached is not None:
            return cached

    PDB_1JFF_CACHE.parent.mkdir(parents=True, exist_ok=True)
    # One partial file per process, so concurrent renders never share or delete it.
    part = PDB_1JFF_CACHE.with_name(f"{PDB_1JFF_CACHE.name}.{os.getpid()}.part")
    try:
        try:
            with urllib.request.urlopen(PDB_1JFF_URL, timeout=DOWNLOAD_TIMEOUT) as response, part.open("wb") as out:
                shutil.copyfileobj(response, out)
        except OSError as exc:
            raise RuntimeError(f"Could not download 1JFF from {PDB_1JFF_URL}: {exc}") from exc
        complex_ = _read_1jff(part)
        if complex_ is None:
            raise RuntimeError(f"The 1JFF file from {PDB_1JFF_URL} is incomplete or has no residue TA1")
        part.replace(PDB_1JFF_CACHE)
    except BaseException:
        # BaseException so that Ctrl-C during the transfer also removes the partial file
        part.unlink(missing_ok=True)
        raise
    return complex_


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
