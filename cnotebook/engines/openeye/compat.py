"""Helpers for the OpenEye-only parameters that 4.x public functions accept."""

from openeye import oechem, oedepict


def display_from_options(mol: oechem.OEMolBase, opts: oedepict.OE2DMolDisplayOptions) -> oedepict.OE2DMolDisplay:
    """Build a display from caller-supplied OpenEye display options.

    :param mol: Prepared molecule; the display keeps it alive through ``_cnotebook_owner``.
    :param opts: OpenEye display options.
    :returns: The display.
    """
    display = oedepict.OE2DMolDisplay(mol, opts)
    display._cnotebook_owner = mol  # type: ignore[attr-defined]
    return display
