"""RDKit examples for docs/c3d.rst."""

from rdkit import Chem

from cnotebook.c3d import C3D


def c3d_benzene() -> C3D:
    """Benzene from SMILES, which C3D embeds in 3D with its fixed ETKDGv3 seed.

    :returns: The viewer.
    """
    mol = Chem.MolFromSmiles("c1ccccc1")
    mol.SetProp("_Name", "benzene")  # optional title

    viewer = C3D().add_molecule(mol)
    return viewer


def c3d_two_mols() -> C3D:
    """The two example ligands, read with their 3D coordinates and shown as sticks.

    :returns: The viewer.
    """
    # Read two molecules from the example notebooks, keeping their explicit hydrogens
    mol1 = Chem.MolFromMolFile("examples/assets/5FQD_ligand.sdf", removeHs=False)
    mol2 = Chem.MolFromMolFile("examples/assets/6XK9_ligand.sdf", removeHs=False)

    # View them both as sticks
    viewer = (
        C3D()
        .add_molecule(mol1)
        .add_molecule(mol2)
        .add_style("stick")
    )
    return viewer


def c3d_full_ui() -> C3D:
    """The 9Q03 binding site with the sidebar, menubar and console all shown.

    The OpenEye page shows the 9Q03 design unit, so this one shows the same complex's
    binding site, read from PDB as one molecule, with the same preset and orientation.

    :returns: The viewer.
    """
    site = Chem.MolFromPDBFile("examples/assets/9Q03_site.pdb")

    viewer = (
        C3D()
        .add_molecule(site, name="complex")
        .set_preset("sites")
        .orient("resn LIG")
        .set_ui(sidebar=True, menubar=True, console=True)
    )
    return viewer
