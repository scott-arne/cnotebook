"""OpenEye examples for docs/rendering.rst."""

from openeye import oechem, oedepict

import cnotebook
from cnotebook import highlight_smarts
from cnotebook.render import make_depiction

# Molecules whose displays the examples return. An OE2DMolDisplay refers to its molecule
# without owning it, so the molecule must outlive the function; in a notebook the cell's
# own variable keeps it.
_KEPT: list[oechem.OEMolBase] = []


def _keep_molecule(disp: oedepict.OE2DMolDisplay, mol: oechem.OEMolBase) -> oedepict.OE2DMolDisplay:
    """Return *disp*, keeping *mol* alive for as long as the module is loaded."""
    _KEPT.append(mol)
    return disp


def caffeine() -> oechem.OEMol:
    """Caffeine, rendered with the global rendering context.

    :returns: The molecule.
    """
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
    return mol


def qmol() -> oechem.OEQMol:
    """The EGFR template query read from its MDL query file.

    The asset path is relative to the repository root, as in the docs example.

    :returns: The query molecule.
    """
    qmol = oechem.OEQMol()

    with oechem.oemolistream("examples/assets/egfr_template.mol") as ifs:
        oechem.OEReadMDLQueryFile(ifs, qmol)
    return qmol


def caffeine_disp() -> oedepict.OE2DMolDisplay:
    """Caffeine as a display object with customized display options.

    :returns: The display.
    """
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

    # Calculate 2D coordinates (since we're using a display object)
    oedepict.OEPrepareDepiction(mol)

    # Customized display options
    opts = oedepict.OE2DMolDisplayOptions(200, 200, oedepict.OEScale_AutoScale)
    opts.SetAromaticStyle(oedepict.OEAromaticStyle_Circle)
    opts.SetAtomColorStyle(oedepict.OEAtomColorStyle_BlackCPK)
    opts.SetTitleLocation(oedepict.OETitleLocation_Bottom)

    disp = oedepict.OE2DMolDisplay(mol, opts)
    return _keep_molecule(disp, mol)


def highlight_ocf3() -> oedepict.OE2DMolDisplay:
    """Phenyl trifluoromethyl ether with its OCF3 group highlighted.

    :returns: The highlighted display.
    """
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")

    # Highlight the trifluoromethoxy group
    disp = highlight_smarts(mol, smarts="C(O)(F)(F)F")
    return disp


def global_context() -> oechem.OEGraphMol:
    """A titled molecule drawn after the global context changes of the rendering guide.

    :returns: The molecule; the context changes stay in place while it is rendered.
    """
    # Get the global context
    ctx = cnotebook.cnotebook_context.get()

    # structure_scale is a factor of OpenEye's default scale, so 2.0 doubles it
    ctx.structure_scale = 2.0
    ctx.bond_width_scaling = True
    ctx.title = False

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")
    mol.SetTitle("You won't see this!")
    return mol


def local_context() -> oedepict.OE2DMolDisplay:
    """A molecule drawn with a local copy of the global context.

    :returns: The display ``cnotebook.display(mol, ctx=local_context)`` draws.
    """
    # Create the molecule
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")

    # Copy the global context
    local_context = cnotebook.cnotebook_context.get().copy()

    # Make the structure small
    local_context.structure_scale = 0.25

    return make_depiction(mol, ctx=local_context).display
