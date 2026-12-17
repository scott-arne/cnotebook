"""Sizing and display construction for the RDKit engine."""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, NamedTuple

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D

from cnotebook.core.errors import warn_once
from cnotebook.engines.rdkit.display import RDKitDisplay, measured_key
from cnotebook.engines.rdkit.fonts import font_path
from cnotebook.engines.rdkit.molecules import title as mol_title
from cnotebook.engines.rdkit.style import (
    apply_draw_options,
    canvas_extra_px,
    draw_options_for,
    title_font_px,
    title_height_percent,
)
from cnotebook.styles import MARGIN_RANGE, Style

if TYPE_CHECKING:
    from cnotebook.core.context import CNotebookContext


_PATH = re.compile(r"<path\b([^>]*)>")
_PATH_DATA = re.compile(r"\bd='([^']*)'")
_STROKE_WIDTH = re.compile(r"stroke-width:\s*(\d+(?:\.\d+)?)px")
_PATH_POINT = re.compile(r"(-?\d+(?:\.\d+)?)[ ,](-?\d+(?:\.\d+)?)")
_MEASURE_CANVAS = 4000
"""Smallest side of the scratch canvas; fixed bond lengths are not drawn to scale on an auto-sized canvas."""
_FLAT_SPAN = 0.2
"""Path span in pixels below which an axis counts as flat.

RDKit treats a range under 1e-4 coordinate units as flat; the SVG gives coordinates to
0.1 px, so such an axis reads as 0.0 or 0.1 px wide.
"""
_MIN_STRUCTURE_PX = 50
"""Side of the structure area (inside the margins) of OpenEye's square minimum canvas."""
_MIN_CANVAS_PX = 50
"""OpenEye's minimum for a free canvas side of a decorated molecule, title band included."""
_GLYPH_CLASS = re.compile(r"\bclass='atom-(\d+)'")
_BOND_CLASS = re.compile(r"\bclass='bond-(\d+) atom-(\d+) atom-(\d+)'")
_MULTIPLE = (Chem.BondType.DOUBLE, Chem.BondType.TRIPLE)
_CHAR_EM = {char: width for width, chars in {
    0.2: "ilI", 0.33: "j", 0.36: "t", 0.4: "r-", 0.43: "f", 0.53: "sJ", 0.56: "bchknpuvx",
    0.6: "adgqyzL0123456789+", 0.63: "eoF", 0.66: "BEP", 0.7: "HKNSTUZ", 0.73: "D", 0.76: "CRXY",
    0.8: "AGV", 0.83: "MOQ", 0.86: "mw", 1.06: "W"}.items() for char in chars}
"""OpenEye's ``OEEstimateTextWidth`` per character, in font sizes (2026.1; additive, linear in the size)."""
_TEXT_BOX = 0.9
"""OpenEye sizes the box of a label's symbol, hydrogen and isotope text as its estimated width divided by 0.9."""
_LABEL_HALF_HEIGHT_EM = 5 / 6 / 2 / 0.9
"""Half the height of OpenEye's label box in font sizes: 5/6 of the font, divided by 0.9.

Measured as 0.9259 font sizes for every label without a subscript, at fonts 18 to 93.
"""
_SUBSCRIPT_DROP_EM = 0.103
"""How far a hydrogen-count subscript takes OpenEye's label box below the plain box (1.0287 - 0.9259 font sizes)."""
_HYDROGEN_ROW_EM = 0.8
"""OpenEye writes hydrogen text above or below the symbol 0.8 font sizes from its baseline."""
_SMALL_TEXT = 0.6
"""Isotope and charge text size relative to the label font; OpenEye's charge box uses this size too."""
_LEFT_HYDROGEN_GROUPS = frozenset({8, 16, 34, 52, 84, 9, 17, 35, 53, 85})
"""Elements OpenEye writes with the hydrogens first when they have no bonds (H2O, HCl; but NH3, CH4)."""
_INK_GUARD_PX = 1.0
"""Room, in pixels, the canvas keeps around RDKit's whole ink, side lines of multiple bonds included."""
_OVERHANG_EPS = 0.05
"""Overhang in pixels below which decorations count as inside the atom centres' span."""
_TRIPLE_TO_DOUBLE = 5.5 / 3.5
"""OpenEye draws a triple bond's outer lines 5.5 px from the axis where a double bond's are 3.5 px (at 37.5 px bonds)."""
_SQUARE_LIMIT_PX = 50.0
_SQUARE_LIMIT_SLOPE = 0.55
"""OpenEye keeps the square minimum canvas while the decorated extent stays below
``50 + 0.55 / usable`` pixels on both axes: 50.57, 50.64, 50.70 and 50.87 at margins of
2.5, 5, 10 and 20 percent (probed with He and CF, Task 57 fix round 2)."""


class _Extent(NamedTuple):
    """What :func:`_measure` reads from a scratch drawing.

    *width* and *height* are the extent OpenEye sizes its canvas by: the atom centres, the
    bond lines on their axes and OpenEye-sized label boxes, without RDKit's glyphs or the
    lines it draws beside a double or triple bond (:func:`_beside_bond`). *drawn* is all of
    RDKit's ink, which must stay on the canvas; *core* is the ink without those side lines.
    *fit* is the whole ink plus the label boxes, which AutoScale fills a set canvas side
    with (OpenEye's fit leaves more room than its canvas extent). *span* is the extent of
    the atom centres. *overhang* is how far the decorations OpenEye draws around the atoms
    (label boxes, and the outer lines of double and triple bonds outside rings, which
    OpenEye centres on the bond) reach past the atom centres, as (left, right, top, bottom).
    *ink_box* (all of RDKit's ink) and *label_box* (atom centres and label boxes) are
    (x0, x1, y0, y1) relative to the middle of the atom centres, for placing the structure.
    """

    width: float
    height: float
    drawn: tuple[float, float]
    labels: bool
    span: tuple[float, float] = (0.0, 0.0)
    overhang: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    core: tuple[float, float] = (0.0, 0.0)
    fit: tuple[float, float] = (1.0, 1.0)
    ink_box: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    label_box: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)


def measure_structure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> tuple[float, float]:
    """Width and height of the drawn structure, labels included, without margins.

    See :func:`_measure`, which also reports whether atom labels were drawn.
    """
    return _measure(mol, values, font_file).drawn


def _measure(mol: Chem.Mol, values: dict[str, Any], font_file: str) -> _Extent:
    """Extent of the drawn structure, whether any atom label was drawn, and OpenEye's decorations.

    RDKit ignores ``fixedBondLength`` when it sizes the canvas itself (width and height
    of -1), so the molecule is drawn on a large scratch canvas and the extent is read
    from the path coordinates, which include the label glyphs. Each stroked path is
    widened by half its drawn stroke width on every side, so the bonds' ink is inside
    the extent.

    The width and height are OpenEye's canvas extent (:class:`_Extent`): the box OpenEye
    sizes around each label (:func:`_label_boxes`) takes the place of RDKit's glyphs, and
    the lines RDKit draws beside multiple bonds are left out. RDKit's whole ink may reach
    into the margins, as OpenEye's text and lines do; layout keeps it on the canvas, and
    the display draws it at ``fixedBondLength`` as long as it fits.

    The measurement is not cached across renders (backlog decision 21): the scratch canvas
    already grows with the molecule (``_scratch_side``), and a cache would need
    invalidation for an unmeasured gain.

    An axis along which nothing extends (the bond of a horizontal ``CC``) measures
    2 coordinate units: RDKit gives such an axis that range when it fits the drawing to
    the panel, so a thinner panel would make it shrink the whole molecule.
    """
    side = _scratch_side(mol, values)
    drawer = rdMolDraw2D.MolDraw2DSVG(side, side)
    apply_draw_options(drawer.drawOptions(), values, scale=1.0, font_file=font_file)
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    # Per axis: (centre line, ink) coordinates, the ink widened by half the stroke.
    xs: tuple[list[float], list[float]] = ([], [])
    ys: tuple[list[float], list[float]] = ([], [])
    glyphs: dict[int, list[tuple[float, float]]] = {}
    # Ink x, ink y, centre-line x and centre-line y of the lines beside multiple bonds.
    side_lines: list[list[float]] = [[], [], [], []]
    glyph_ink: list[list[float]] = [[], []]
    for element in _PATH.findall(drawer.GetDrawingText()):
        data = _PATH_DATA.search(element)
        if data is None:
            continue
        points = [(float(x), float(y)) for x, y in _PATH_POINT.findall(data.group(1))]
        glyph = _GLYPH_CLASS.search(element)
        if glyph:
            glyphs.setdefault(int(glyph.group(1)), []).extend(points)
            glyph_ink[0].extend(x for x, _y in points)
            glyph_ink[1].extend(y for _x, y in points)
        # NaN coordinates would be skipped by _PATH_POINT and measure as an empty
        # drawing; prepare_2d should never let them through, so fail loudly instead.
        if re.search(r"nan|inf", data.group(1), re.IGNORECASE):
            raise ValueError("RDKit drew the molecule with non-finite coordinates; "
                             "prepare it with prepare_2d before rendering")
        # Read from the drawing, not the snapshot: with scaleBondWidth RDKit derives the
        # width from its drawing scale. Label glyphs are filled, not stroked.
        stroke = _STROKE_WIDTH.search(element)
        half = float(stroke.group(1)) / 2 if stroke and "stroke:none" not in element else 0.0
        bond = _BOND_CLASS.search(element)
        beside = (_beside_bond(mol, drawer, int(bond.group(1)), int(bond.group(2)), int(bond.group(3)), points,
                               float(values["multipleBondOffset"])) if bond else [False] * len(points))
        for (x, y), off_axis in zip(points, beside, strict=True):
            if off_axis:
                side_lines[0].extend((x - half, x + half))
                side_lines[1].extend((y - half, y + half))
                side_lines[2].append(x)
                side_lines[3].append(y)
                continue
            for axis, value in ((xs, x), (ys, y)):
                axis[0].append(value)
                if not glyph:
                    axis[1].extend((value - half, value + half))
    if not xs[0]:
        return _Extent(1.0, 1.0, (1.0, 1.0), bool(glyphs), core=(1.0, 1.0))
    # Flat axes are judged on every line, side lines included (a horizontal butyne is not flat).
    xs[0].extend(side_lines[2])
    ys[0].extend(side_lines[3])
    core = (_axis_extent(xs[0], xs[1] + glyph_ink[0], values), _axis_extent(ys[0], ys[1] + glyph_ink[1], values))
    drawn = (_axis_extent(xs[0], xs[1] + glyph_ink[0] + side_lines[0], values),
             _axis_extent(ys[0], ys[1] + glyph_ink[1] + side_lines[1], values))
    boxes = _label_boxes(mol, drawer, glyphs, values)
    box_x = [v for box in boxes.values() for v in box[:2]]
    box_y = [v for box in boxes.values() for v in box[2:]]
    fit = (_axis_extent(xs[0], xs[1] + glyph_ink[0] + side_lines[0] + box_x, values),
           _axis_extent(ys[0], ys[1] + glyph_ink[1] + side_lines[1] + box_y, values))
    atom_x = [drawer.GetDrawCoords(i).x for i in range(mol.GetNumAtoms())]
    atom_y = [drawer.GetDrawCoords(i).y for i in range(mol.GetNumAtoms())]
    # Placement boxes, relative to the middle of the atom centres (RDKitDisplay places them).
    mid_x, mid_y = (min(atom_x) + max(atom_x)) / 2, (min(atom_y) + max(atom_y)) / 2
    ink_x, ink_y = xs[1] + glyph_ink[0] + side_lines[0], ys[1] + glyph_ink[1] + side_lines[1]
    ink_box = (min(ink_x) - mid_x, max(ink_x) - mid_x, min(ink_y) - mid_y, max(ink_y) - mid_y)
    labelled_x, labelled_y = atom_x + box_x, atom_y + box_y
    label_box = (min(labelled_x) - mid_x, max(labelled_x) - mid_x, min(labelled_y) - mid_y, max(labelled_y) - mid_y)
    # OpenEye's canvas extent is the atom centres plus the label boxes.
    xs[1].extend(atom_x + box_x)
    ys[1].extend(atom_y + box_y)
    span, overhang = _decorations(mol, drawer, list(boxes.values()), glyphs, float(values["multipleBondOffset"]))
    # RDKit's glyphs and side lines only have to fit the canvas, not its structure area
    # (layout's natural()): OpenEye's own text and lines reach into the margins too.
    return _Extent(_axis_extent(*xs, values), _axis_extent(*ys, values), drawn, bool(glyphs), span, overhang, core,
                   fit, ink_box, label_box)


def _beside_bond(mol: Chem.Mol, drawer: Any, bond: int, begin: int, end: int, points: list[tuple[float, float]],
                 offset: float) -> list[bool]:
    """Which points of a double or triple bond's path lie beside the line through its atoms' centres.

    RDKit draws one line of a chain double bond on its axis and one beside it, or (CC=CC)
    each line from one atom, past the other atom's side. OpenEye centres such a bond, leaves
    multiple-bond lines out of its canvas extent, and only lets them reach into the margins
    (isobutene at the default bond length: OpenEye 63x73, RDKit 69x77 with the side line).
    Only double and triple bonds are looked at; a hashed wedge's strokes cross the axis.
    """
    if bond >= mol.GetNumBonds() or mol.GetBondWithIdx(bond).GetBondType() not in _MULTIPLE:
        return [False] * len(points)
    p, q = drawer.GetDrawCoords(begin), drawer.GetDrawCoords(end)
    length = math.hypot(q.x - p.x, q.y - p.y)
    if length < 1e-6:
        return [False] * len(points)
    limit = max(0.5, 0.3 * offset * length)
    return [abs((q.x - p.x) * (y - p.y) - (q.y - p.y) * (x - p.x)) / length > limit for x, y in points]


def _scratch_side(mol: Chem.Mol, values: dict[str, Any]) -> int:
    """Side of a scratch canvas on which RDKit draws *mol* at ``fixedBondLength`` without shrinking it.

    The coordinate span at the bond length, plus room for labels on every side. A canvas
    too small for the structure would make RDKit shrink it, and the measured extent would
    then be too small for the display, which draws at ``fixedBondLength`` when the
    measured ink fits (a 120-carbon chain at 1.5 is 5000 px wide).
    """
    if mol.GetNumConformers() == 0 or mol.GetNumAtoms() == 0:
        return _MEASURE_CANVAS
    positions = mol.GetConformer().GetPositions()[:, :2]
    span = float((positions.max(axis=0) - positions.min(axis=0)).max())
    room = span * float(values["fixedBondLength"]) + 40 * float(values["fixedFontSize"]) + 100
    # Non-finite coordinates are reported by _measure from the drawing.
    return max(_MEASURE_CANVAS, math.ceil(room)) if math.isfinite(room) else _MEASURE_CANVAS


def _label_boxes(mol: Chem.Mol, drawer: Any, glyphs: dict[int, list[tuple[float, float]]],
                 values: dict[str, Any]) -> dict[int, tuple[float, float, float, float]]:
    """The boxes (x0, x1, y0, y1) OpenEye sizes its canvas by, for each atom RDKit drew a label for.

    Each box comes from the label OpenEye writes for the atom (:func:`_openeye_label_box`),
    placed on the atom centre RDKit drew. The glyphs RDKit draws are not part of it, since
    RDKit sets its label text differently (it leaves out the hydrogens of charged and
    isotope-labelled carbons, and never writes hydrogens above or below a symbol).
    """
    font = float(values["fixedFontSize"])
    custom = values.get("atomLabels", {})
    boxes = {}
    for index in glyphs:
        if index >= mol.GetNumAtoms():
            continue
        atom = mol.GetAtomWithIdx(index)
        centre = drawer.GetDrawCoords(index)
        if index in custom:
            x0, x1, y0, y1 = _openeye_label_box(custom[index], 0, 0, 0, "E", font)
        else:
            x0, x1, y0, y1 = _openeye_label_box(atom.GetSymbol(), _hydrogen_count(atom), atom.GetFormalCharge(),
                                                atom.GetIsotope(), _hydrogen_side(mol, atom), font)
        boxes[index] = (centre.x + x0 * font, centre.x + x1 * font, centre.y + y0 * font, centre.y + y1 * font)
    return boxes


def _hydrogen_count(atom: Chem.Atom) -> int:
    """The atom's hydrogens, counting none implicit when its valence was never computed.

    prepare_2d leaves a query molecule unsanitized, so its atoms have no property cache.
    RDKit 2025.09 then raises (and logs) in ``GetTotalNumHs``; 2026.09 counts only the
    explicit hydrogens of such query atoms. Reading the explicit count directly gives
    2026.09's result on both without computing a cache.
    """
    return atom.GetNumExplicitHs() if atom.NeedsUpdatePropertyCache() else atom.GetTotalNumHs()


def _text_em(text: str, size: float = 1.0) -> float:
    return size * sum(_CHAR_EM.get(char, 0.6) for char in text)


def _hydrogen_side(mol: Chem.Mol, atom: Chem.Atom) -> str:
    """Where OpenEye writes an atom's hydrogens: ``"E"``, ``"W"``, ``"N"`` (above) or ``"S"`` (below).

    Probed on OpenEye 2026.1 (Task 57 fix round 3) by turning the bonds of CN and CNC
    through every 15 and 30 degrees. With no bond, groups 16 and 17 put the hydrogens on
    the left. With one bond they go to the left when the bond points right at all, and to
    the right otherwise. With more bonds OpenEye takes the direction, of right, left, below
    and above in that order of preference, that keeps furthest from the nearest bond.
    """
    if mol.GetNumConformers() == 0:
        return "E"
    conf = mol.GetConformer()
    here = conf.GetAtomPosition(atom.GetIdx())
    vectors = [(conf.GetAtomPosition(n.GetIdx()).x - here.x, conf.GetAtomPosition(n.GetIdx()).y - here.y)
               for n in atom.GetNeighbors()]
    vectors = [(dx, dy) for dx, dy in vectors if math.hypot(dx, dy) > 1e-4]
    if not vectors:
        return "W" if atom.GetAtomicNum() in _LEFT_HYDROGEN_GROUPS else "E"
    if len(vectors) == 1:
        dx, dy = vectors[0]
        return "W" if dx > 1e-4 * math.hypot(dx, dy) else "E"
    angles = [math.atan2(dy, dx) for dx, dy in vectors]
    best, clearance = "E", -1.0
    for side, direction in (("E", 0.0), ("W", math.pi), ("S", -math.pi / 2), ("N", math.pi / 2)):
        nearest = min(abs(math.remainder(angle - direction, 2 * math.pi)) for angle in angles)
        if nearest > clearance + 1e-6:
            best, clearance = side, nearest
    return best


def _openeye_label_box(symbol: str, hydrogens: int, charge: int, isotope: int, side: str,
                       font: float) -> tuple[float, float, float, float]:
    """OpenEye's label box around an atom centre, as (x0, x1, y0, y1) in font sizes (y down).

    Reconstructed from OpenEye 2026.1 SVG text and canvas sizes (Task 57 fix round 3).
    The symbol is centred on the atom; hydrogen text follows on *side*, with its count as a
    subscript of half the font; an isotope stands left of the symbol and a charge right of
    the symbol (or of hydrogens on the right), both at :data:`_SMALL_TEXT` of the font. The
    symbol, hydrogen and isotope boxes are their estimated widths over :data:`_TEXT_BOX`,
    centred on the text; a subscript box starts at the text and a charge box is its width at
    the small size. Heights: :data:`_LABEL_HALF_HEIGHT_EM` around the atom, a subscript
    adds :data:`_SUBSCRIPT_DROP_EM` below, and hydrogens above or below add a row.
    Predicted widths are within 0.03 font sizes of OpenEye's for bare symbols, hydrogens,
    subscripts and isotopes, and within 0.06 for charges (Fe+2).
    """
    width = _text_em(symbol)
    sub_size = round(font / 2) / font
    small = round(font * _SMALL_TEXT) / font
    h_width = _text_em("H")
    sub = _text_em(str(hydrogens), sub_size) if hydrogens > 1 else 0.0
    iso = _text_em(str(isotope), small) if isotope else 0.0
    half = _LABEL_HALF_HEIGHT_EM
    xs = [-width / 2 / _TEXT_BOX, width / 2 / _TEXT_BOX]
    top, bottom = -half, half
    text_right = width / 2
    if iso:
        xs.append(-width / 2 - iso / 2 - iso / 2 / _TEXT_BOX)
    if hydrogens and side == "E":
        h_centre = width / 2 + h_width / 2
        xs += [h_centre + h_width / 2 / _TEXT_BOX, width / 2 + h_width + sub / _TEXT_BOX]
        text_right = width / 2 + h_width
    elif hydrogens and side == "W":
        # OpenEye draws the count under the isotope, but its box lays them side by side
        # ([13CH3]O reaches 2.15 font sizes left of the carbon).
        column = sub + iso
        xs.append(-width / 2 - column - h_width / 2 - h_width / 2 / _TEXT_BOX)
    elif hydrogens:
        xs += [-h_width / 2 / _TEXT_BOX, h_width / 2 + sub / _TEXT_BOX]
        if side == "S":
            bottom = _HYDROGEN_ROW_EM + half + (_SUBSCRIPT_DROP_EM if sub else 0.0)
        else:
            top = -_HYDROGEN_ROW_EM - half
    if sub and side in ("E", "W"):
        bottom += _SUBSCRIPT_DROP_EM
    if charge:
        sign = "+" if charge > 0 else "-"
        xs.append(text_right + _text_em(sign + (str(abs(charge)) if abs(charge) > 1 else ""), _SMALL_TEXT))
    return min(xs), max(xs), top, bottom


def _decorations(mol: Chem.Mol, drawer: Any, boxes: list[tuple[float, float, float, float]],
                 glyphs: dict[int, list[tuple[float, float]]],
                 double_offset: float) -> tuple[tuple[float, float], tuple[float, float, float, float]]:
    """The atom centres' span and how far OpenEye's decorations reach past it.

    OpenEye draws a double bond outside a ring as two lines *double_offset* bond lengths
    apart (the style's ``double_bond_offset``), centred on the bond, and a triple bond's outer lines further out
    (:data:`_TRIPLE_TO_DOUBLE`); at a labelled atom the lines stop at the label, so only
    their ends at unlabelled atoms count.
    """
    points = [drawer.GetDrawCoords(i) for i in range(mol.GetNumAtoms())]
    if not points:
        return (0.0, 0.0), (0.0, 0.0, 0.0, 0.0)
    ax = [p.x for p in points]
    ay = [p.y for p in points]
    dx = [v for box in boxes for v in box[:2]]
    dy = [v for box in boxes for v in box[2:]]
    if any(bond.GetBondType() in _MULTIPLE for bond in mol.GetBonds()):
        work = Chem.Mol(mol)
        Chem.FastFindRings(work)
        for bond in work.GetBonds():
            if bond.GetBondType() not in _MULTIPLE or bond.IsInRing():
                continue
            begin, end = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
            p, q = points[begin], points[end]
            half = double_offset / 2 * (_TRIPLE_TO_DOUBLE if bond.GetBondType() == Chem.BondType.TRIPLE else 1.0)
            # The bond's normal, scaled to the distance of the outer lines from its axis.
            nx, ny = (p.y - q.y) * half, (q.x - p.x) * half
            for atom, end_point in ((begin, p), (end, q)):
                if atom not in glyphs:
                    dx.extend((end_point.x - nx, end_point.x + nx))
                    dy.extend((end_point.y - ny, end_point.y + ny))
    span = (max(ax) - min(ax), max(ay) - min(ay))
    if not dx:
        return span, (0.0, 0.0, 0.0, 0.0)
    return span, (max(0.0, min(ax) - min(dx)), max(0.0, max(dx) - max(ax)),
                  max(0.0, min(ay) - min(dy)), max(0.0, max(dy) - max(ay)))


def _axis_extent(centre: list[float], ink: list[float], values: dict[str, Any]) -> float:
    if max(centre) - min(centre) < _FLAT_SPAN:
        return float(math.ceil(max(2.0 * values["fixedBondLength"], max(ink) - min(ink), 1.0)))
    return float(math.ceil(max(ink) - min(ink)))


def _fill_side(extent: Callable[[float], float], reference: float, room: float) -> float:
    """The bond length at which the structure's *extent* along one axis fills *room* pixels.

    The extent is not proportional to the bond length (the stroke width is fixed and
    label fonts are whole pixels), so scaling the natural size by the requested side
    gives the wrong other side for small or labelled molecules. A few secant steps on the
    measured extent find the bond length instead; the result never overfills *room*.
    """
    b0, e0 = reference, extent(reference)
    b1 = reference * room / max(e0, 1.0)
    for _ in range(4):
        e1 = extent(b1)
        if abs(e1 - room) < 0.5:
            break
        if e1 == e0:
            # The extent is whole pixels, so two steps can land on one value and give the
            # secant no slope (ethanol at 179 px of 180); scale from here instead of stopping.
            b0, e0, b1 = b1, e1, b1 * room / max(e1, 1.0)
            continue
        b0, e0, b1 = b1, e1, max(1e-3, b1 + (room - e1) * (b1 - b0) / (e1 - e0))
    e1 = extent(b1)
    return b1 * room / e1 if e1 > room else b1


def _flat_axes(mol: Chem.Mol) -> tuple[bool, bool]:
    """Whether the atoms' x and y coordinates each span less than RDKit's 1e-4 unit threshold."""
    if mol.GetNumConformers() == 0 or mol.GetNumAtoms() == 0:
        return True, True
    positions = mol.GetConformer().GetPositions()
    spans = positions[:, :2].max(axis=0) - positions[:, :2].min(axis=0)
    return bool(spans[0] < 1e-4), bool(spans[1] < 1e-4)


def _has_chain_multiple_bond(mol: Chem.Mol) -> bool:
    """True when a double or triple bond lies outside every ring."""
    if not any(bond.GetBondType() in _MULTIPLE for bond in mol.GetBonds()):
        return False
    work = Chem.Mol(mol)
    Chem.FastFindRings(work)
    return any(bond.GetBondType() in _MULTIPLE and not bond.IsInRing() for bond in work.GetBonds())


def _reach(extent: _Extent, bond_px: float) -> tuple[float, float]:
    """The structure's width and height as OpenEye's minimum canvas sees them.

    OpenEye widens the atom centres' span symmetrically to hold the decorations: the span
    plus twice the larger overhang on that axis. An axis along which the atoms do not
    spread counts as half a bond length. For a single atom only the label's reach to the
    left and below counts: Na and Na+, Mg and Mg2+, Fe and Fe2+ switch canvases at the same
    scale, and methane switches when its subscript grows (Task 57 fix round 2).
    """
    left, right, top, bottom = extent.overhang
    if max(extent.span) < _FLAT_SPAN:
        return bond_px / 2 + 2 * left, bond_px / 2 + 2 * bottom
    width, height = (span if span >= _FLAT_SPAN else bond_px / 2 for span in extent.span)
    return width + 2 * max(left, right), height + 2 * max(top, bottom)


def _minimum_canvas(natural_w: float, natural_h: float, extent: _Extent, bond_px: float, *, free_w: bool,
                    free_h: bool, decorated: bool, usable: float, title_fraction: float) -> tuple[float, float]:
    """OpenEye's minimum canvas for a structure whose natural canvas is *natural_w* by *natural_h*.

    Probed on OpenEye 2026.1 (Task 57). With both sides free, OpenEye compares the
    structure's reach (:func:`_reach`) on each axis with :data:`_SQUARE_LIMIT_PX` (plus
    :data:`_SQUARE_LIMIT_SLOPE` over the usable fraction). Below it on both axes, the
    structure gets a square canvas whose structure area is :data:`_MIN_STRUCTURE_PX` (56 px
    at 5% margins), plus the title band; the switch for CC, CO, CF, CCl, CCO, OO, NN,
    formic acid and acetonitrile sits where the reach is 50.4 to 50.65 px. Otherwise a
    side keeps its natural size but is at least :data:`_MIN_CANVAS_PX` (title band
    included) when its own reach is past the limit or the decorations reach past the atoms
    along the other axis, and at least the square's side otherwise: ethanol is 51x50,
    while butane, dimethyl ether, butyne and N-methylpyridinium (on its narrow side) get
    56, until a growing reach takes dimethyl ether and butene to 50.

    With one side set, the free side is at least :data:`_MIN_CANVAS_PX` for a decorated
    molecule (atom labels, or a double or triple bond outside a ring) and natural otherwise.
    """
    square = math.ceil(_MIN_STRUCTURE_PX / usable)
    square_h = math.ceil(square / (1 - title_fraction)) if title_fraction else square
    if free_w and free_h:
        limit = _SQUARE_LIMIT_PX + _SQUARE_LIMIT_SLOPE / usable
        reach_w, reach_h = _reach(extent, bond_px)
        if reach_w < limit and reach_h < limit:
            return max(natural_w, square), max(natural_h, square_h)
        left, right, top, bottom = (value > _OVERHANG_EPS for value in extent.overhang)
        low_w = reach_w >= limit or top or bottom
        low_h = reach_h >= limit or left or right
        return (max(natural_w, _MIN_CANVAS_PX if low_w else square),
                max(natural_h, _MIN_CANVAS_PX if low_h else square_h))
    if not decorated:
        return natural_w, natural_h
    return (max(natural_w, _MIN_CANVAS_PX) if free_w else natural_w,
            max(natural_h, _MIN_CANVAS_PX) if free_h else natural_h)


def layout(mol: Chem.Mol, style: Style, ctx: CNotebookContext, *, bond_px: float | None,
           width: float, height: float, has_title: bool,
           margin: float | None = None) -> tuple[float, float, float]:
    """Canvas width, canvas height and bond length in pixels, following the 4.x rules.

    Fixed scale (*bond_px* given): the canvas fits the structure unless *width* or
    *height* is set. Auto scale (*bond_px* ``None``): the structure fills the canvas,
    and min/max sizes apply as in 4.x ``create_molecule_display``. A canvas side that
    nothing set gets OpenEye's minimum (:func:`_minimum_canvas`); the bond length stays
    and RDKit centres the structure in the larger panel. Under auto scale the min/max
    sizes are compared with that floored canvas, and a limit rebuilds the canvas with
    the limited side set, so a maximum below the floor is honoured and a minimum below
    it changes nothing, as on OpenEye.

    :param margin: Margin per side in percent of the canvas dimension; ``style.margin`` when
        ``None``. Clamped to :data:`~cnotebook.styles.MARGIN_RANGE`.
    """
    return _layout(mol, style, ctx, bond_px=bond_px, width=width, height=height, has_title=has_title,
                   margin=margin)[:3]


def _layout(mol: Chem.Mol, style: Style, ctx: CNotebookContext, *, bond_px: float | None,
            width: float, height: float, has_title: bool,
            margin: float | None) -> tuple[float, float, float, Callable[[float], _Extent], tuple[bool, bool]]:
    """:func:`layout`, plus the cached measurement at a given bond length and which sides the square minimum raised."""
    title_fraction = title_height_percent(style) / 100 if has_title else 0.0
    usable = 1 - 2 * margin_fraction(style, margin)
    font = font_path()
    extra = canvas_extra_px(style)
    extents: dict[float, _Extent] = {}
    square = [(False, False)]

    def extent(bpx: float) -> _Extent:
        if bpx not in extents:
            extents[bpx] = _measure(mol, draw_options_for(style, ctx, mol, bond_px=bpx), font)
        return extents[bpx]

    def inner(w: float, h: float) -> tuple[float, float]:
        """The room a *w* by *h* canvas leaves for the structure's extent."""
        return max(1.0, w * usable - extra), max(1.0, h * (1 - title_fraction) * usable - extra)

    def natural(bpx: float, *, free_w: bool = True, free_h: bool = True,
                boxes: bool = True) -> tuple[float, float]:
        """The canvas that fits the structure at *bpx*, raised to OpenEye's minimum on free sides.

        With *boxes* the extent holds OpenEye-sized label boxes; without, only RDKit's ink.
        """
        measured = extent(bpx)
        extent_w, extent_h = (measured.width, measured.height) if boxes else measured.core
        # Lines beside a bond may reach into the margins, as OpenEye's do, but stay on the canvas.
        canvas_w = max(math.ceil((extent_w + extra) / usable), math.ceil(measured.drawn[0] + _INK_GUARD_PX))
        panel_h = max((extent_h + extra) / usable, measured.drawn[1] + _INK_GUARD_PX)
        canvas_h = math.ceil(panel_h / (1 - title_fraction)) if title_fraction else math.ceil(panel_h)
        w, h = _minimum_canvas(canvas_w, canvas_h, measured, bpx, free_w=free_w, free_h=free_h,
                               decorated=measured.labels or _has_chain_multiple_bond(mol), usable=usable,
                               title_fraction=title_fraction)
        # Sides raised to the square's side, where OpenEye places as in its square canvas (render._anchor).
        side = math.ceil(_MIN_STRUCTURE_PX / usable)
        side_h = math.ceil(side / (1 - title_fraction)) if title_fraction else side
        both = free_w and free_h
        square[0] = (both and w == side > canvas_w, both and h == side_h > canvas_h)
        return w, h

    if bond_px is not None:
        if width and height:
            # Nothing here needs the measurement, but measuring runs _measure's non-finite
            # coordinate check, as every other path does; make_display reuses the cached extent.
            extent(bond_px)
            return width, height, bond_px, extent, (False, False)
        w, h = natural(bond_px, free_w=not width, free_h=not height)
        return (width or w), (height or h), bond_px, extent, square[0]

    # OpenEye's AutoScale with no requested size draws at the style's bond length.
    reference = style.bond_length
    flat = _flat_axes(mol)

    def fit_extent(bpx: float, axis: int) -> float:
        # OpenEye fits an axis along which no atoms spread (ethane's height, methane's
        # width and height) as one bond length; RDKit fits an unlabelled one as two,
        # which the measured extent already holds.
        measured = extent(bpx).fit[axis]
        return max(measured, bpx) if flat[axis] else measured

    def autoscaled(set_w: float, set_h: float) -> tuple[float, float, float]:
        """Canvas and bond length of OpenEye's AutoScale display for the requested sides.

        Both sides set: the structure fills the canvas. One side set: the structure fills
        that side and the other side fits it, with OpenEye's minimum. Neither: the
        default bond length and OpenEye's minimum canvas, in which RDKit centres the
        structure.
        """
        square[0] = (False, False)
        if set_w and set_h:
            # Each side is fitted to its own room and the smaller bond length kept, so
            # neither side overfills and the binding one is filled to the pixel.
            room_w, room_h = inner(set_w, set_h)
            bpx = min(_fill_side(lambda b: fit_extent(b, 0), reference, room_w),
                      _fill_side(lambda b: fit_extent(b, 1), reference, room_h))
            return set_w, set_h, bpx
        if not set_w and not set_h:
            return (*natural(reference), reference)
        axis = 0 if set_w else 1
        bpx = _fill_side(lambda b: fit_extent(b, axis), reference, inner(set_w, set_h)[axis])
        # The free side keeps RDKit's drawn extent: OpenEye's AutoScale picks a smaller bond
        # length than its own label boxes need (ethane in a 150 px width: 68 px where its
        # boxes would allow 96), so OpenEye-sized boxes at RDKit's fitted bond length would
        # overshoot its free side (methane 94 px against 87).
        w, h = natural(bpx, free_w=not set_w, free_h=not set_h, boxes=False)
        return (set_w or w), (set_h or h), bpx

    # 4.x create_molecule_display: the minimum and maximum compare against the display
    # OpenEye built, minimum canvas included, and a limit rebuilds it with that side set.
    w, h, bpx = autoscaled(width, height)
    needs_min_w = width == 0 and ctx.min_width is not None and w < ctx.min_width
    needs_min_h = height == 0 and ctx.min_height is not None and h < ctx.min_height
    if needs_min_w or needs_min_h:
        w, h, bpx = autoscaled((ctx.min_width or 0) if needs_min_w else width,
                               (ctx.min_height or 0) if needs_min_h else height)
    if ctx.max_width is not None and w > ctx.max_width:
        w, h, bpx = autoscaled(ctx.max_width, 0)
    elif ctx.max_height is not None and h > ctx.max_height:
        w, h, bpx = autoscaled(0, ctx.max_height)
    return w, h, bpx, extent, square[0]


def _anchor(mol: Chem.Mol, measured: _Extent, bond_px: float,
            square: tuple[bool, bool]) -> tuple[float, float]:
    """The point OpenEye centres in the structure area, relative to the middle of the atom centres.

    Probed on OpenEye 2026.1 (Task 57 fix round 3). On a side its minimum canvas raises to
    the square's side, OpenEye centres the atom centres alone, and an axis along which they
    do not spread counts as half a bond length to the right and upwards: methane, helium,
    sodium and water sit a quarter bond length left of and below the middle (5.6 px at
    0.6), as does butyne in its 56 px height from 0.6 to 1.5. Otherwise it centres the atom
    centres together with its label boxes (ethanol at 0.6 to 1.5; butyne at 2.0, once its
    height is no longer raised).
    """
    flat = _flat_axes(mol)
    x0, x1, y0, y1 = measured.label_box
    anchor_x = (bond_px / 4 if flat[0] else 0.0) if square[0] else (x0 + x1) / 2
    anchor_y = (-bond_px / 4 if flat[1] else 0.0) if square[1] else (y0 + y1) / 2
    return anchor_x, anchor_y


def margin_fraction(style: Style, margin: float | None) -> float:
    """The per-side margin as a fraction, clamped to :data:`~cnotebook.styles.MARGIN_RANGE`.

    Warns once when the percentage was outside the range.
    """
    percent = style.margin if margin is None else margin
    low, high = MARGIN_RANGE
    bounded = min(max(percent, low), high)
    if bounded != percent:
        warn_once(
            f"rdkit-style-margin-{style.name}-{percent}",
            f"Style {style.name!r}: margin {percent} is outside the {low} to "
            f"{high} percent range supported; using {bounded}",
        )
    return bounded / 100


def make_display(depiction: Any, ctx: CNotebookContext, style: Style | None, *,
                 width: float | None = None, height: float | None = None,
                 scale: float | None = None, hide_title: bool = False,
                 margin: float | None = None) -> RDKitDisplay:
    """Build the :class:`RDKitDisplay` for a depiction.

    :param depiction: The depiction; ``depiction.mol`` is the prepared copy.
    :param ctx: Render context.
    :param style: Style to draw with; the context's style when ``None``.
    :param width: Canvas width override; ``ctx.width`` when ``None``.
    :param height: Canvas height override; ``ctx.height`` when ``None``.
    :param scale: Bond length in pixels; overrides ``structure_scale`` and ``auto_scale``.
    :param hide_title: Draw no title regardless of the context.
    :param margin: Margin per side in percent of the canvas, replacing ``style.margin``.
    :returns: The display.
    """
    style = style if style is not None else ctx.resolved_style
    mol = depiction.mol
    # OpenEye keeps the title band for an untitled molecule, so the canvas does not depend on the title.
    band = bool(ctx.title) and not hide_title and style.title_location != "hidden"
    title = mol_title(mol) if band else ""
    if scale is not None:
        bond_px: float | None = scale
    elif ctx.auto_scale:
        bond_px = None
    else:
        bond_px = style.bond_length * ctx.structure_scale
    w, h, used, extent, square = _layout(
        mol, style, ctx, bond_px=bond_px,
        width=ctx.width if width is None else width,
        height=ctx.height if height is None else height,
        has_title=band, margin=margin,
    )
    values = draw_options_for(style, ctx, mol, bond_px=used)
    measured = extent(used)
    # The display draws at fixedBondLength whenever this ink fits its canvas (RDKitDisplay._ink_fits).
    values["inkExtent"] = (values["fixedBondLength"], *measured.drawn)
    values["placement"] = (*_anchor(mol, measured, used, square), *measured.ink_box)
    # Both hold only for this molecule; a callback that changes it gets RDKit's own fit.
    values["measuredKey"] = measured_key(mol, values, font_path())
    values["titleBand"] = h * title_height_percent(style) / 100 if band else 0.0
    fraction = margin_fraction(style, margin)
    values["marginX"] = w * fraction
    values["marginY"] = (h - values["titleBand"]) * fraction
    values["titleFontSize"] = title_font_px(style, ctx, h)
    laid_out = {"width": w, "height": h, "bond_px": used,
                **{key: values[key] for key in _LAYOUT_OPTIONS + _STROKE_OPTIONS if key in values}}
    # A snapshot, so a relayout follows the context as it was when the display was built.
    frozen = ctx.copy()

    def layout_for(moved: Chem.Mol) -> RDKitDisplay:
        return make_display(SimpleNamespace(mol=moved), frozen, style, width=width, height=height, scale=scale,
                            hide_title=hide_title, margin=margin)

    return RDKitDisplay(
        mol=mol, width=w, height=h, draw_options=values, title=title,
        title_location=style.title_location if band else "hidden",
        style_name=style.name, font_file=font_path(), bond_px=used, layout=layout_for, style=style,
        laid_out=laid_out,
    )


_LAYOUT_OPTIONS = ("fixedBondLength", "fixedFontSize", "inkExtent", "placement", "measuredKey", "titleBand",
                   "marginX", "marginY", "titleFontSize")
"""The draw options :func:`make_display` derives from the molecule's coordinates and the canvas."""

_STROKE_OPTIONS = ("bondLineWidth", "unscaledBondLineWidth")
"""The stroke draw options, which follow the bond length under bond width scaling."""

_LAID_OUT_ATTRIBUTES = ("width", "height", "bond_px")
"""The :attr:`RDKitDisplay.laid_out` keys that are display attributes; the others are draw options."""


def relayout(display: RDKitDisplay) -> None:
    """Redo *display*'s layout after its molecule's coordinates changed in place.

    An aligner moves the atoms of the display's own molecule, which can change its shape
    completely (a chain turned upright), so the canvas and measurement made for the old
    coordinates would make RDKit shrink the structure to fit. The canvas, bond length,
    stroke and measured values become those :func:`make_display` gives the moved molecule
    with the display's original settings and context, so a width or height requested
    through them stays set. A value a callback changed since the layout set it
    (:attr:`RDKitDisplay.laid_out`) is kept instead. Highlights and the other draw
    options are kept. A display not built by :func:`make_display` is left as it is.
    """
    if display.layout is None:
        return
    fresh = display.layout(display.mol)
    for key, value in fresh.laid_out.items():
        attribute = key in _LAID_OUT_ATTRIBUTES
        current = getattr(display, key) if attribute else display.draw_options.get(key)
        if key in display.laid_out and current != display.laid_out[key]:
            continue
        if attribute:
            setattr(display, key, value)
        else:
            display.draw_options[key] = value
    display.laid_out = fresh.laid_out
