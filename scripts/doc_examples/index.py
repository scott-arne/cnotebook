"""RDKit examples for docs/index.rst."""

import pandas as pd
import rdpandas  # noqa: F401  (registers the .chem accessor)
from rdkit import Chem
from rdkit.Chem import Descriptors

from cnotebook import MolGrid, highlight_smarts
from cnotebook.engines.rdkit.display import RDKitDisplay

# The 49 molecules of the home page's tables and grid, as (SMILES, name). The first twelve
# are the ones the OpenEye screenshots show, in the same order; the rest keep every
# molecular weight between ethanol's and chlorpromazine's, as in the OpenEye table.
MOLECULES: tuple[tuple[str, str], ...] = (
    ("c1ccccc1", "benzene"),
    ("CC(=O)Oc1ccccc1C(=O)O", "2-acetoxybenzoic acid"),
    ("CC(C)Cc1ccc(cc1)C(C)C(=O)O", "2-(4-isobutylphenyl)propanoic acid"),
    ("Cn1cnc2c1c(=O)n(C)c(=O)n2C", "1,3,7-trimethylpurine-2,6-dione"),
    ("CC(=O)Nc1ccc(O)cc1", "N-(4-hydroxyphenyl)acetamide"),
    ("CCO", "ethanol"),
    ("CCCC", "butane"),
    ("c1ccc2ccccc2c1", "naphthalene"),
    ("c1ccc2ccccc2c1", "naphthalene"),
    ("CC(C)NCC(O)c1ccc(O)c(O)c1", "4-[1-hydroxy-2-(isopropylamino)ethyl]benzene-1,2-diol"),
    ("CN(C)CCCN1c2ccccc2Sc2ccc(Cl)cc21", "3-(2-chlorophenothiazin-10-yl)-N,N-dimethyl-propan-1-amine"),
    ("CC(CS)C(=O)N1CCCC1C(=O)O", "1-(2-methyl-3-sulfanyl-propanoyl)pyrrolidine-2-carboxylic acid"),
    ("Cc1ccccc1", "toluene"),
    ("Oc1ccccc1", "phenol"),
    ("c1ccncc1", "pyridine"),
    ("CC(=O)O", "acetic acid"),
    ("CC(C)=O", "acetone"),
    ("C1CCCCC1", "cyclohexane"),
    ("c1ccc2[nH]ccc2c1", "indole"),
    ("c1ccc2ncccc2c1", "quinoline"),
    ("CN1CCCC1c1cccnc1", "3-(1-methylpyrrolidin-2-yl)pyridine"),
    ("NCCc1c[nH]c2ccc(O)cc12", "3-(2-aminoethyl)-1H-indol-5-ol"),
    ("NCCc1ccc(O)c(O)c1", "4-(2-aminoethyl)benzene-1,2-diol"),
    ("CNCC(O)c1ccc(O)c(O)c1", "4-[1-hydroxy-2-(methylamino)ethyl]benzene-1,2-diol"),
    ("NCCc1c[nH]cn1", "2-(1H-imidazol-4-yl)ethanamine"),
    ("O=C(O)c1ccccc1O", "2-hydroxybenzoic acid"),
    ("O=C(O)c1ccccc1", "benzoic acid"),
    ("CCN(CC)CC(=O)Nc1c(C)cccc1C", "2-(diethylamino)-N-(2,6-dimethylphenyl)acetamide"),
    ("CCN(CC)CCOC(=O)c1ccc(N)cc1", "2-(diethylamino)ethyl 4-aminobenzoate"),
    ("CCC1(c2ccccc2)C(=O)NC(=O)NC1=O", "5-ethyl-5-phenyl-hexahydropyrimidine-2,4,6-trione"),
    ("Cn1c(=O)c2[nH]cnc2n(C)c1=O", "1,3-dimethyl-7H-purine-2,6-dione"),
    ("Cn1cnc2c1c(=O)[nH]c(=O)n2C", "3,7-dimethylpurine-2,6-dione"),
    ("COc1ccc2cc(C(C)C(=O)O)ccc2c1", "2-(6-methoxy-2-naphthyl)propanoic acid"),
    ("CN(C)CCOC(c1ccccc1)c1ccccc1", "2-benzhydryloxy-N,N-dimethyl-ethanamine"),
    ("CC(C)NCC(O)COc1cccc2ccccc12", "1-(isopropylamino)-3-(1-naphthyloxy)propan-2-ol"),
    ("COCCc1ccc(OCC(O)CNC(C)C)cc1", "1-(isopropylamino)-3-[4-(2-methoxyethyl)phenoxy]propan-2-ol"),
    ("CC(C)NCC(O)COc1ccc(CC(N)=O)cc1", "2-[4-[2-hydroxy-3-(isopropylamino)propoxy]phenyl]acetamide"),
    ("COc1cc(CCN)cc(OC)c1OC", "2-(3,4,5-trimethoxyphenyl)ethanamine"),
    ("CC(N)Cc1ccccc1", "1-phenylpropan-2-amine"),
    ("CNC(C)C(O)c1ccccc1", "2-(methylamino)-1-phenyl-propan-1-ol"),
    ("NCC(=O)O", "2-aminoacetic acid"),
    ("CC(N)C(=O)O", "2-aminopropanoic acid"),
    ("NC(N)=O", "urea"),
    ("OCC1OC(O)C(O)C(O)C1O", "6-(hydroxymethyl)tetrahydropyran-2,3,4,5-tetrol"),
    ("COc1cc(C=O)ccc1O", "4-hydroxy-3-methoxy-benzaldehyde"),
    ("O=c1ccc2ccccc2o1", "chromen-2-one"),
    ("CC(C)C1CCC(C)CC1O", "2-isopropyl-5-methyl-cyclohexanol"),
    ("CC1(C)C2CCC1(C)C(=O)C2", "1,7,7-trimethylnorbornan-2-one"),
    ("NC(=O)N1c2ccccc2C=Cc2ccccc21", "benzo[b][1]benzazepine-11-carboxamide"),
)


def molecule_with_style() -> RDKitDisplay:
    """Apixaban with its benzene rings and its bicyclic core highlighted in two styles.

    :returns: The highlighted display.
    """
    mol = Chem.MolFromSmiles("COc1ccc(cc1)n1nc(C(N)=O)c2CCN(C(=O)c12)c1ccc(cc1)N1CCCCC1=O")

    # Light blue sticks on the benzene rings, an orange lasso around the bicyclic core
    disp = highlight_smarts(
        mol,
        ["c1ccccc1", "c12nncc1CCNC2=O"],
        color=["#a0a0ff", "#ff8000"],
        style=["stick", "lasso"],
    )
    return disp


def molecule_frame() -> pd.DataFrame:
    """The 49 molecules as a pandas DataFrame with ``Molecule``, ``Name`` and ``MolWt`` columns.

    :returns: The frame.
    """
    df = pd.DataFrame(MOLECULES, columns=["Molecule", "Name"])

    # Convert SMILES to molecules
    df.chem.as_molecule("Molecule", inplace=True)

    # Molecular weight from RDKit
    df["MolWt"] = [round(Descriptors.MolWt(mol), 3) for mol in df["Molecule"]]
    return df


def index_table() -> pd.DataFrame:
    """The first five rows of the molecule frame, as a Jupyter notebook shows ``df.head()``.

    :returns: The frame.
    """
    df = molecule_frame()
    return df.head()


def molgrid_example() -> MolGrid:
    """A MolGrid of the molecule frame, with the name and weight as searchable data.

    :returns: The grid.
    """
    df = molecule_frame()

    # Three rows of four on the page, as in the OpenEye screenshot: twelve per page,
    # with images small enough for four cards across
    grid = df.chem.molgrid("Molecule", n_items_per_page=12, width=220, height=200)
    return grid
