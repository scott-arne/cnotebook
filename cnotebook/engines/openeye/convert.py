"""Conversions between cnotebook's neutral types and OpenEye objects and constants."""

from __future__ import annotations

from typing import Any

from openeye import oechem, oedepict

from cnotebook.core.types import Color, HighlightStyle, Match, Orientation, Palette

_HIGHLIGHT_STYLES: dict[HighlightStyle, int] = {
    # Displays built by make_display resolve DEFAULT from their style before converting (apply_rule);
    # any other display gets OpenEye's own default (== Color == 1).
    HighlightStyle.DEFAULT: oedepict.OEHighlightStyle_Default,
    HighlightStyle.COLOR: oedepict.OEHighlightStyle_Color,
    HighlightStyle.STICK: oedepict.OEHighlightStyle_Stick,
    HighlightStyle.BALL_AND_STICK: oedepict.OEHighlightStyle_BallAndStick,
    HighlightStyle.COGWHEEL: oedepict.OEHighlightStyle_Cogwheel,
    HighlightStyle.LASSO: oedepict.OEHighlightStyle_Lasso,
    # A single-colour highlight cannot overlay; 4.x falls back to ball-and-stick.
    HighlightStyle.OVERLAY_BALL_AND_STICK: oedepict.OEHighlightStyle_BallAndStick,
}
_ORIENTATIONS: dict[Orientation, int] = {
    Orientation.DEFAULT: oedepict.OEDepictOrientation_Default,
    Orientation.SQUARE: oedepict.OEDepictOrientation_Square,
    Orientation.HORIZONTAL: oedepict.OEDepictOrientation_Horizontal,
    Orientation.VERTICAL: oedepict.OEDepictOrientation_Vertical,
}
_ALIGNMENTS: dict[str, int] = {
    "left": oedepict.OEAlignment_Left,
    "center": oedepict.OEAlignment_Center,
    "right": oedepict.OEAlignment_Right,
}


def oe_color(color: Color) -> oechem.OEColor:
    """The ``OEColor`` with the same channels."""
    return oechem.OEColor(color.r, color.g, color.b, color.a)


def oe_color_iter(palette: Palette) -> oechem.OEColorIter:
    """An ``OEColorIter`` over *palette*; draws identically to ``OEGetLightColors()`` for that palette."""
    vector = oechem.OEColorVec()
    for color in palette:
        vector.append(oe_color(color))
    return oechem.OEGetColors(vector)


def highlight_style_int(style: HighlightStyle) -> int:
    """The ``OEHighlightStyle_*`` constant for *style*."""
    return _HIGHLIGHT_STYLES[style]


def orientation_int(orientation: Orientation) -> int:
    """The ``OEDepictOrientation_*`` constant for *orientation*."""
    return _ORIENTATIONS[orientation]


def alignment_int(align: str) -> int:
    """The ``OEAlignment_*`` constant for ``"left"``, ``"center"`` or ``"right"``."""
    return _ALIGNMENTS[align]


def atom_bond_set(mol: oechem.OEMolBase, match: Match) -> oechem.OEAtomBondSet:
    """An ``OEAtomBondSet`` holding *match*'s atoms and bonds of *mol*, in the order listed.

    Indices that do not exist in *mol* are skipped, as 4.x alert highlighting does.
    """
    atoms = {atom.GetIdx(): atom for atom in mol.GetAtoms()}
    result = oechem.OEAtomBondSet()
    for index in match.atoms:
        atom = atoms.get(index)
        if atom is not None:
            result.AddAtom(atom)
    for begin, end in match.bonds:
        a, b = atoms.get(begin), atoms.get(end)
        bond = mol.GetBond(a, b) if a is not None and b is not None else None
        if bond is not None:
            result.AddBond(bond)
    return result


def match_from_oe(match: Any) -> Match:
    """A neutral :class:`Match` from an ``OEMatchBase``, in the match's own iteration order."""
    atoms = tuple(pair.target.GetIdx() for pair in match.GetAtoms())
    bonds = tuple(
        (min(pair.target.GetBgnIdx(), pair.target.GetEndIdx()), max(pair.target.GetBgnIdx(), pair.target.GetEndIdx()))
        for pair in match.GetBonds()
    )
    return Match(atoms, bonds)
