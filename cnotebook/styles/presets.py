"""Built-in style presets.

The ``openeye`` preset is hard-coded from the OpenEye Toolkits 2026.1.0 defaults so
that importing it never imports OpenEye. ``tests/test_styles.py`` compares every
constant with the installed toolkit and fails when they drift apart.
"""

from cnotebook.core.types import CONTRAST_COLORS, LIGHT_BLUE, LIGHT_COLORS, Color, HighlightStyle, Palette
from cnotebook.styles import Style

REFERENCE_BOND_LENGTH: float = 37.5
"""OpenEye ``OEScale_Default``: the bond length (px) at which ``atom_label_font_size`` applies."""

_OPENEYE_ATOM_COLORS: dict[int, Color] = {
    1: Color(140, 140, 140),
    2: Color(235, 0, 108),
    3: Color(0, 195, 195),
    4: Color(95, 95, 190),
    5: Color(235, 0, 108),
    6: Color(0, 0, 0),
    7: Color(0, 0, 255),
    8: Color(255, 0, 0),
    9: Color(0, 205, 0),
    10: Color(235, 0, 108),
    11: Color(0, 195, 195),
    12: Color(95, 95, 190),
    13: Color(235, 0, 108),
    14: Color(235, 0, 108),
    15: Color(172, 0, 172),
    16: Color(235, 200, 10),
    17: Color(130, 215, 0),
    18: Color(235, 0, 108),
    19: Color(0, 195, 195),
    20: Color(95, 95, 190),
    21: Color(150, 20, 235),
    22: Color(150, 20, 235),
    23: Color(150, 20, 235),
    24: Color(150, 20, 235),
    25: Color(150, 20, 235),
    26: Color(150, 20, 235),
    27: Color(150, 20, 235),
    28: Color(150, 20, 235),
    29: Color(150, 20, 235),
    30: Color(150, 20, 235),
    31: Color(235, 0, 108),
    32: Color(235, 0, 108),
    33: Color(235, 0, 108),
    34: Color(235, 0, 108),
    35: Color(170, 0, 0),
    36: Color(235, 0, 108),
    37: Color(0, 195, 195),
    38: Color(95, 95, 190),
    39: Color(150, 20, 235),
    40: Color(150, 20, 235),
    41: Color(150, 20, 235),
    42: Color(150, 20, 235),
    43: Color(150, 20, 235),
    44: Color(150, 20, 235),
    45: Color(150, 20, 235),
    46: Color(150, 20, 235),
    47: Color(150, 20, 235),
    48: Color(150, 20, 235),
    49: Color(235, 0, 108),
    50: Color(235, 0, 108),
    51: Color(235, 0, 108),
    52: Color(235, 0, 108),
    53: Color(170, 85, 0),
    54: Color(235, 0, 108),
    55: Color(0, 195, 195),
    56: Color(95, 95, 190),
    57: Color(235, 0, 108),
    58: Color(235, 0, 108),
    59: Color(235, 0, 108),
    60: Color(235, 0, 108),
    61: Color(235, 0, 108),
    62: Color(235, 0, 108),
    63: Color(235, 0, 108),
    64: Color(235, 0, 108),
    65: Color(235, 0, 108),
    66: Color(235, 0, 108),
    67: Color(235, 0, 108),
    68: Color(235, 0, 108),
    69: Color(235, 0, 108),
    70: Color(235, 0, 108),
    71: Color(235, 0, 108),
    72: Color(150, 20, 235),
    73: Color(150, 20, 235),
    74: Color(150, 20, 235),
    75: Color(150, 20, 235),
    76: Color(150, 20, 235),
    77: Color(150, 20, 235),
    78: Color(150, 20, 235),
    79: Color(150, 20, 235),
    80: Color(150, 20, 235),
    81: Color(235, 0, 108),
    82: Color(235, 0, 108),
    83: Color(235, 0, 108),
    84: Color(235, 0, 108),
    85: Color(235, 0, 108),
    86: Color(235, 0, 108),
    87: Color(0, 195, 195),
    88: Color(95, 95, 190),
    89: Color(235, 0, 108),
    90: Color(235, 0, 108),
    91: Color(235, 0, 108),
    92: Color(235, 0, 108),
    93: Color(235, 0, 108),
    94: Color(235, 0, 108),
    95: Color(235, 0, 108),
    96: Color(235, 0, 108),
    97: Color(235, 0, 108),
    98: Color(235, 0, 108),
    99: Color(235, 0, 108),
    100: Color(235, 0, 108),
    101: Color(235, 0, 108),
    102: Color(235, 0, 108),
    103: Color(235, 0, 108),
    104: Color(150, 20, 235),
    105: Color(150, 20, 235),
    106: Color(150, 20, 235),
    107: Color(150, 20, 235),
    108: Color(150, 20, 235),
    109: Color(150, 20, 235),
    110: Color(150, 20, 235),
    111: Color(150, 20, 235),
    112: Color(235, 0, 108),
    113: Color(235, 0, 108),
    114: Color(235, 0, 108),
    115: Color(235, 0, 108),
    116: Color(235, 0, 108),
    117: Color(235, 0, 108),
    118: Color(235, 0, 108),
}

OPENEYE: Style = Style(
    name="openeye",
    description="Current OpenEye Toolkits default look",
    atom_colors=_OPENEYE_ATOM_COLORS,
    default_atom_color=Color(235, 0, 108),
    bond_color=Color(0, 0, 0),
    background=Color(255, 255, 255),
    font_family="sans",
    title_location="top",
    title_color=Color(0, 0, 0),
    title_height=10.0,
    atom_label_font_size=12.0,
    bond_length=REFERENCE_BOND_LENGTH,
    bond_width=2.0,
    bond_width_scaling=False,
    # Measured: the lines of a terminal double bond are 7.0 px apart at 37.5 px bonds.
    double_bond_offset=0.1867,
    wedge_style="fancy",
    aromatic_style="kekule",
    hydrogen_style="implicit_hetero+explicit_all",
    margin=5.0,
    # Measured: OpenEye leaves 0.19 label font sizes between a bond's end and a "Cl" label.
    atom_label_gap=0.19,
    highlight_color=LIGHT_BLUE,
    highlight_palette=LIGHT_COLORS,
    contrast_palette=CONTRAST_COLORS,
    highlight_style=HighlightStyle.COLOR,
    placeholder_font_size=14.0,
    placeholder_colors={
        "empty": Color(0, 0, 128),
        "invalid": Color(255, 0, 0),
        "exceeds": Color(0, 0, 128),
        "apo": Color(0, 0, 128),
        "design_unit_label": Color(180, 180, 180, 128),
        "title": Color(0, 0, 0),
    },
    # Calibrated against the golden corpus by scripts/parity_gallery.py (spec C4).
    engine_overrides={
        "rdkit": {
            "label_font_factor": 1.0,
            "title_baseline_shift": 0.0,
            "canvas_extra_px": 0,
            "multiple_bond_offset_factor": 1.0,
            # Highlight geometry (cnotebook.engines.rdkit.highlight.HIGHLIGHT_DEFAULTS), tuned in
            # the highlight gallery review. Color lines 12/8 bond strokes wide match OpenEye's 3 px.
            "color_bond_width_multiplier": 12,
            # RDKit's lasso outline is 1.3 px at the default size; 2.25 of them make OpenEye's 3 px.
            "lasso_width_multiplier": 2.25,
        },
    },
)

# Context defaults the presets below are proportioned for. presets.py cannot import the
# context module (it imports this package); tests/test_style_presets.py checks both values.
_DEFAULT_STRUCTURE_SCALE = 0.6
_DEFAULT_LABEL_FONT_SCALE = 1.15


def _label_font_size(em_per_bond: float) -> float:
    """``atom_label_font_size`` that draws labels *em_per_bond* bond lengths tall at the default context."""
    return em_per_bond * REFERENCE_BOND_LENGTH * 3 / 4 / _DEFAULT_LABEL_FONT_SCALE


_BLACK = Color(0, 0, 0)

# RDKit 2026.09 MolDrawOptions default atom palette (floats times 255, rounded); every other
# element takes its fallback, black. tests/test_style_presets.py compares with the installed RDKit.
_RDKIT_PALETTE: dict[int, Color] = {
    7: Color(0, 0, 255),
    8: Color(255, 0, 0),
    9: Color(51, 204, 204),
    15: Color(255, 128, 0),
    16: Color(204, 204, 0),
    17: Color(0, 205, 0),
    35: Color(128, 77, 26),
    53: Color(161, 31, 240),
}

_RDKIT_HIGHLIGHT = Color(255, 128, 128)

RDKIT: Style = OPENEYE.derive(
    "rdkit",
    description="RDKit's default look: RDKit element colours, 15% double bond spacing, title at the bottom",
    # Every element is listed: derive() merges atom_colors, and OpenEye's colours must not show through.
    atom_colors={z: _RDKIT_PALETTE.get(z, _BLACK) for z in range(1, 119)},
    default_atom_color=_BLACK,
    double_bond_offset=0.15,
    # RDKit's label font is 0.6 drawing units over 1.5 unit bonds.
    atom_label_font_size=_label_font_size(0.4),
    # Measured: RDKit leaves 0.054 label font sizes between a bond's end and a "Cl" label.
    atom_label_gap=0.054,
    title_location="bottom",
    highlight_color=_RDKIT_HIGHLIGHT,
    # A highlight that names no colour takes the palette's first colour, so RDKit's pink goes first.
    highlight_palette=Palette((_RDKIT_HIGHLIGHT, *LIGHT_COLORS.colors[1:])),
)

# ChemDraw's ACS Document 1996 style sheet, in points: fixed bond length 14.4, line width
# 0.6, bond spacing 18% of the length, margin width 1.6, Arial 10 pt labels. The values are
# kept in proportion to cnotebook's default 22.5 px bond rather than drawn at 14.4 px.
_ACS_BOND_LENGTH_PT = 14.4

ACS1996: Style = OPENEYE.derive(
    "acs1996",
    description="ChemDraw ACS Document 1996: black atoms and bonds, Arial, ACS 1996 proportions",
    atom_colors={z: _BLACK for z in range(1, 119)},
    default_atom_color=_BLACK,
    bond_color=_BLACK,
    font_family="sans",
    title_location="bottom",
    bond_width=REFERENCE_BOND_LENGTH * _DEFAULT_STRUCTURE_SCALE * 0.6 / _ACS_BOND_LENGTH_PT,
    double_bond_offset=0.18,
    atom_label_font_size=_label_font_size(10 / _ACS_BOND_LENGTH_PT),
    atom_label_gap=1.6 / 10,
)
