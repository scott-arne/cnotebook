"""RDKit examples for docs/dataframes.rst."""

# The polars .chem namespace is registered at runtime, so mypy cannot see it.
# The suppression is module-wide on purpose: the docs copy these function
# bodies verbatim, so per-line ignore comments would appear on the page.
# mypy: disable-error-code="attr-defined"

import pandas as pd
import polars as pl
import rdpandas as rdpd  # also registers the .chem accessor
import rdpolars as rdplr  # also registers the polars .chem namespace
from rdkit import Chem

from cnotebook import MolGrid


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


def pandas_align() -> pd.DataFrame:
    """The rotated example molecules, beside copies aligned to the first one.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The first rows of the frame, with ``Original`` and ``Aligned`` columns.
    """
    # Read the example unaligned molecules
    df = rdpd.read_sdf("examples/assets/rotations.sdf", no_title=True)

    # Rename the "Molecule" column to "Original" so that we can
    # see the original unaligned molecules
    df = df.rename(columns={"Molecule": "Original"})

    # Create a new molecule column called "Aligned" so that we can
    # see the aligned molecules
    df["Aligned"] = df.Original.chem.copy_molecules()

    # Align the depictions based on the first molecule
    # With a molecule reference this does an MCS-based alignment
    df.Aligned.chem.align_depictions("first")

    # Show the structures
    return df.head()


def pandas_fingerprint() -> pd.DataFrame:
    """The EGFR example molecules, aligned to Gefitinib and coloured by fingerprint overlap with it.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The two similarity display columns.
    """
    # Read the example EGFR molecule file
    df = rdpd.read_smi("examples/assets/egfr.smi")

    # Use Gefitinib as a reference
    gefitinib = Chem.MolFromSmiles("COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")

    # Align all molecules to Gefitinib
    df.Molecule.chem.align_depictions(gefitinib)

    # Show similarity to Gefitinib (path fingerprints, the RDKit default)
    df.chem.fingerprint_similarity("Molecule", gefitinib, inplace=True)

    # Show just the fingerprint similarity
    return df[["reference_similarity", "target_similarity"]]


def polars_molecules() -> pl.DataFrame:
    """The polars section's three molecules, with the ``smiles`` column converted to RDKit molecules.

    :returns: The frame, with ``Name`` and ``smiles`` columns.
    """
    df = pl.DataFrame({
        "Name": ["Benzene", "Pyridine", "Pyrimidine"],
        "smiles": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
    }).chem.as_molecule("smiles")
    return df


def polars_highlight_a() -> pl.DataFrame:
    """Benzene rings highlighted with the default overlay ball-and-stick style.

    :returns: The frame.
    """
    df = polars_molecules()

    # Highlight a single pattern using the DataFrame above
    df = df.chem.highlight("smiles", "c1ccccc1")  # Highlight benzene rings
    return df


def polars_highlight_b() -> pl.DataFrame:
    """Each row highlighted with the SMARTS pattern in its ``Pattern`` column.

    Starts from the highlighted frame and clears it first, as the docs sequence does.

    :returns: The frame, with the added ``Pattern`` and ``highlighted_substructures`` columns.
    """
    df = polars_highlight_a()

    # Remove the highlighting added above
    df = df.chem.clear_formatting_rules()

    # Add a column with patterns to highlight
    df = df.with_columns(
        pl.Series("Pattern", ["cc", "cnc", "ncn"])
    )

    # Highlight each row using the Pattern column
    df = df.chem.highlight_using_column("smiles", "Pattern")
    return df


def polars_align() -> pl.DataFrame:
    """The rotated example molecules, beside copies aligned to the first one, in polars.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The first rows of the frame, with ``Original`` and ``Aligned`` columns.
    """
    # Read the example unaligned molecules
    df = rdplr.read_sdf("examples/assets/rotations.sdf", no_title=True)

    # Rename the "Molecule" column to "Original" so that we can
    # see the original unaligned molecules
    df = df.rename({"Molecule": "Original"})

    # Create a new molecule column called "Aligned" so that we can
    # see the aligned molecules
    df = df.chem.copy_molecules("Original", "Aligned")

    # Align the depictions based on the first molecule
    # With a molecule reference this does an MCS-based alignment
    df = df.chem.align_depictions("Aligned", "first")

    # Show the structures
    return df.head()


def polars_fingerprint() -> pl.DataFrame:
    """The EGFR example molecules in polars, aligned to Gefitinib and coloured by fingerprint overlap with it.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The two similarity display columns.
    """
    # Read the example EGFR molecule file
    df = rdplr.read_smi("examples/assets/egfr.smi")

    # Use Gefitinib as a reference
    gefitinib = Chem.MolFromSmiles("COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")

    # Align all molecules to Gefitinib
    df = df.chem.align_depictions("Molecule", gefitinib)

    # Show similarity to Gefitinib (path fingerprints, the RDKit default)
    df = df.chem.fingerprint_similarity("Molecule", gefitinib)

    # Show just the fingerprint similarity
    return df[["reference_similarity", "target_similarity"]]


def pandas_molgrid() -> MolGrid:
    """A MolGrid of the EGFR example molecules, built from an rdpandas frame with all its data.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The grid.
    """
    # Read the example EGFR molecule file
    df = rdpd.read_smi("examples/assets/egfr.smi")

    # 1. Create a molecule grid with all data
    grid = df.chem.molgrid("Molecule")

    # 2. Create a molecule grid with only the molecule series (no data)
    # grid = df["Molecule"].chem.molgrid()

    return grid
