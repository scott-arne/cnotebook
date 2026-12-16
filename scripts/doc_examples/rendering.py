"""RDKit examples for docs/rendering.rst."""

from rdkit import Chem

import cnotebook
from cnotebook import highlight_smarts
from cnotebook.engines.rdkit.display import RDKitDisplay
from cnotebook.render import make_depiction
from cnotebook.styles import get_style


def caffeine() -> Chem.Mol:
    """Caffeine, rendered with the global rendering context.

    :returns: The molecule.
    """
    mol = Chem.MolFromSmiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
    return mol


def qmol() -> Chem.Mol:
    """The EGFR template query: a pyrimidine with two ring-bonded heavy-atom substituents.

    :returns: The query molecule.
    """
    # [!#1] is any heavy atom (drawn as A) and ~@ is any ring bond
    qmol = Chem.MolFromSmarts("[!#1]~@[#6]1=[#6](~@[!#1])-[#6]=[#7]-[#6]=[#7]-1")
    qmol.SetProp("_Name", "egfr_template")
    return qmol


def caffeine_disp() -> RDKitDisplay:
    """Caffeine as a display object with customized display options.

    :returns: The display.
    """
    mol = Chem.MolFromSmiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

    # Customized display options: CPK colours on black, title at the bottom
    style = get_style("openeye").derive(
        "black_cpk",
        background="black",
        atom_colors={6: "#b4b4b4"},
        bond_color="#b4b4b4",
        title_location="bottom",
    )
    ctx = cnotebook.cnotebook_context.get().copy()
    ctx.width = 200
    ctx.height = 200
    ctx.auto_scale = True  # fill the 200x200 canvas
    ctx.set_style(style)

    # make_depiction calculates 2D coordinates on a copy of the molecule;
    # its display is the RDKitDisplay built with these options
    disp = make_depiction(mol, ctx=ctx).display
    return disp


def highlight_ocf3() -> RDKitDisplay:
    """Phenyl trifluoromethyl ether with its OCF3 group highlighted.

    :returns: The highlighted display.
    """
    mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")

    # Highlight the trifluoromethoxy group
    disp = highlight_smarts(mol, smarts="C(O)(F)(F)F")
    return disp


def global_context() -> Chem.Mol:
    """A titled molecule drawn after the global context changes of the rendering guide.

    :returns: The molecule; the context changes stay in place while it is rendered.
    """
    # Get the global context
    ctx = cnotebook.cnotebook_context.get()

    # structure_scale is a factor of the style's default bond length, so 2.0 doubles it
    ctx.structure_scale = 2.0
    ctx.bond_width_scaling = True
    ctx.title = False

    mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")
    mol.SetProp("_Name", "You won't see this!")
    return mol


def local_context() -> RDKitDisplay:
    """A molecule drawn with a local copy of the global context.

    :returns: The display ``cnotebook.display(mol, ctx=local_context)`` draws.
    """
    # Create the molecule
    mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")

    # Copy the global context
    local_context = cnotebook.cnotebook_context.get().copy()

    # Make the structure small
    local_context.structure_scale = 0.25

    return make_depiction(mol, ctx=local_context).display
