"""SVG geometry helpers for the OpenEye/RDKit parity tests and gallery (spec C4).

Both engines get the same 2D coordinates: OpenEye prepares the molecule, and RDKit reads
OpenEye's molblock. The helpers then compare what each engine drew.

The bond-length metric is the ratio of the two drawing scales (pixels per coordinate unit),
both read from the atom centres each engine drew: OpenEye's display atom positions, and the
centres RDKit's drawer reports after fitting the structure into its panel (RDKit shrinks the
structure below ``fixedBondLength`` when it does not fit the panel). Measuring drawn segments
instead counted label-shortened and inner double-bond lines as short bonds.
"""

from __future__ import annotations

import math
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from cnotebook.core.types import Color

CORPUS = Path(__file__).resolve().parent / "golden" / "corpus.smi"

ARIAL_CAP_HEIGHT = 0.716
"""Cap height of Arial (OpenEye's SVG font) as a fraction of the font size (1467/2048)."""

PARITY_TITLE = "MOL 1234"
LABEL_LETTERS = frozenset("NOSFPBI")

TOLERANCES: dict[str, float] = {
    "canvas_width": 0.05,
    "canvas_height": 0.05,
    "bond_length": 0.03,
    "stroke_width": 0.5,
    "label_height": 0.10,
    "title_top": 2.0,
    "title_bottom": 2.0,
}

PARITY_SCALES = (0.6, 1.0)
"""Structure scales at which every corpus molecule is compared."""


@dataclass(frozen=True)
class KnownGap:
    """A measured parity difference allowed at the listed structure scales."""

    scales: tuple[float, ...]
    note: str


KNOWN_GAPS: dict[tuple[str, str], KnownGap] = {
    ("atorvastatin", "title_bottom"): KnownGap((1.0,), "1.0: +2.82px (title box)"),
    ("atp", "title_bottom"): KnownGap((0.6, 1.0), "0.6: +3.80px; 1.0: +6.74px (title box)"),
    ("atp", "title_top"): KnownGap((0.6, 1.0), "0.6: -3.80px; 1.0: -6.39px (title box)"),
    ("capsaicin", "title_bottom"): KnownGap((1.0,), "1.0: +2.10px (title box)"),
    ("penicillin-g", "title_bottom"): KnownGap((1.0,), "1.0: +2.95px (title box)"),
    ("penicillin-g", "title_top"): KnownGap((1.0,), "1.0: -2.45px (title box)"),
    ("tartaric-acid", "stroke_width"): KnownGap((1.0,), "1.0: -1.00px (stroke width)"),
}
"""(corpus molecule name, metric) pairs that miss a tolerance.

Each entry lists the scales at which the gap is open and records RDKit relative to OpenEye
at each (ratio for sizes, pixels for the title box). The tests mark
those cases strict xfail, so a gap that closes fails loudly and must be removed here. Causes:

- title box: the title sits at a different height; accepted at the Task 22 checkpoint.
- stroke width: the most common stroke width differs by one pixel; accepted at Task 22.

Task 57 removed the small-molecule canvas gaps (minimum canvas), quinine (OpenEye divides
the scale by the mean bond length when that is outside 0.9 to 1.1 units) and the gaps the
old drawn-segment bond metric produced. Its fix round 2 (OpenEye-sized label boxes and
OpenEye's switch between its square and 50 px minimum canvas) removed N-methylpyridinium's
minimum canvas, the acetate and cisplatin canvas heights, ferrocene's title at 1.0, and the
bond-length gaps of cisplatin, explicit-hydrogen methanol and the special-character title
molecule (and of omeprazole and L-alanine at 1.0). The taller canvas it gives capsaicin at
1.0 moves its title from +2.00 px, on the tolerance, to +2.10 px. Fix round 3 removed the
remaining bond-length gaps: RDKit fits its own label boxes, which are larger than its glyphs,
into the panel and shrank the structure (glycine zwitterion by 4.9%), so the display now gives
RDKit a larger panel whenever the ink fits at ``fixedBondLength``. Modelling OpenEye's label
box from its text layout, hydrogens above or below the symbol included, removed the canvas
gaps of carbon-13 methanol (OpenEye writes H3 and the isotope left of the C, which RDKit
leaves out) and ferrocene (OpenEye writes the H of each CH- below the ring).
"""


@dataclass
class Segment:
    x1: float
    y1: float
    x2: float
    y2: float
    color: Color
    width: float
    atoms: tuple[int, int] | None = None

    @property
    def length(self) -> float:
        return math.hypot(self.x2 - self.x1, self.y2 - self.y1)


@dataclass
class Wedge:
    points: list[tuple[float, float]]
    fill: Color
    stroke: Color
    atoms: tuple[int, int]


@dataclass
class SvgGeometry:
    width: float
    height: float
    segments: list[Segment] = field(default_factory=list)
    wedges: list[Wedge] = field(default_factory=list)
    label_heights: list[float] = field(default_factory=list)
    atom_label_colors: dict[int, list[Color]] = field(default_factory=dict)
    atom_label_heights: dict[int, float] = field(default_factory=dict)
    title_top: float | None = None
    title_bottom: float | None = None


def _color(value: str) -> Color:
    value = value.strip()
    if re.fullmatch(r"#[0-9A-Fa-f]{3}", value):  # OpenEye abbreviates some colours, e.g. "#a00"
        value = "#" + "".join(ch * 2 for ch in value[1:])
    return Color.parse(value)


def parse_openeye_svg(svg: str, title: str = PARITY_TITLE) -> SvgGeometry:
    """Read canvas size, bond lines, single-capital label heights and the title box."""
    view = re.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+) ([\d.]+)"', svg)
    assert view, "OpenEye SVG without a viewBox"
    geometry = SvgGeometry(float(view.group(1)), float(view.group(2)))
    for m in re.finditer(r'<line x1="([\d.-]+)" y1="([\d.-]+)" x2="([\d.-]+)" y2="([\d.-]+)" '
                         r'stroke="([^"]+)" stroke-width="([\d.]+)"', svg):
        x1, y1, x2, y2 = map(float, m.group(1, 2, 3, 4))
        geometry.segments.append(Segment(x1, y1, x2, y2, _color(m.group(5)), float(m.group(6))))
    for m in re.finditer(r'<text x="[\d.-]+" y="([\d.-]+)" fill="[^"]+" font-family="[^"]+" '
                         r'font-size="([\d.]+)"[^>]*>([^<]*)</text>', svg):
        baseline, size, text = float(m.group(1)), float(m.group(2)), m.group(3).strip()
        if text == title:
            geometry.title_top = baseline - ARIAL_CAP_HEIGHT * size
            geometry.title_bottom = baseline
        elif text in LABEL_LETTERS:
            geometry.label_heights.append(ARIAL_CAP_HEIGHT * size)
    return geometry


def _bbox_y(path_data: str) -> tuple[float, float]:
    ys = [float(y) for _x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", path_data)]
    return min(ys), max(ys)


def parse_rdkit_svg(svg: str) -> SvgGeometry:
    """Read canvas size, bond paths, per-atom label colours and heights, and the title box."""
    size = re.search(r"width='([\d.]+)px' height='([\d.]+)px'", svg)
    assert size, "RDKit SVG without a size"
    geometry = SvgGeometry(float(size.group(1)), float(size.group(2)))
    for m in re.finditer(r"<path class='bond-\d+ atom-(\d+) atom-(\d+)' d='M ([\d.-]+),([\d.-]+) "
                         r"L ([\d.-]+),([\d.-]+)' style='[^']*stroke:(#[0-9A-Fa-f]{6});"
                         r"stroke-width:([\d.]+)px", svg):
        a, b = int(m.group(1)), int(m.group(2))
        x1, y1, x2, y2 = map(float, m.group(3, 4, 5, 6))
        geometry.segments.append(Segment(x1, y1, x2, y2, _color(m.group(7)), float(m.group(8)), (a, b)))
    for m in re.finditer(r"<path class='bond-\d+ atom-(\d+) atom-(\d+)' d='(M [^']*Z)' "
                         r"style='fill:(#[0-9A-Fa-f]{6});[^']*?stroke:(#[0-9A-Fa-f]{6});", svg):
        points = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", m.group(3))]
        geometry.wedges.append(Wedge(points, _color(m.group(4)), _color(m.group(5)),
                                     (int(m.group(1)), int(m.group(2)))))
    for m in re.finditer(r"<path class='atom-(\d+)' d='([^']+)' fill='(#[0-9A-Fa-f]{6})'", svg):
        atom = int(m.group(1))
        top, bottom = _bbox_y(m.group(2))
        geometry.atom_label_colors.setdefault(atom, []).append(_color(m.group(3)))
        geometry.atom_label_heights[atom] = max(geometry.atom_label_heights.get(atom, 0.0), bottom - top)
    title_boxes = [_bbox_y(d) for d in re.findall(r"<path d='([^']*)' fill='#[0-9A-Fa-f]{6}'", svg) if d.strip()]
    if title_boxes:
        # A molecule too large to draw gets a multi-line message; the title is its last line.
        geometry.title_bottom = max(bottom for _, bottom in title_boxes)
        geometry.title_top = min(top for top, bottom in title_boxes if geometry.title_bottom - bottom < 3.0)
    return geometry


def drawing_unit_px(display) -> float | None:
    """Pixels per coordinate unit with which an engine's display draws its molecule.

    The median ratio of drawn to coordinate distance between bonded atoms, from the atom
    centres the engine drew. OpenEye: the display's atom positions (``GetScale`` is the
    nominal bond length, which OpenEye divides by the mean bond length when that is
    outside 0.9 to 1.1 units). RDKit: the drawer's atom centres after it fitted the
    structure into the panel (``fixedBondLength`` is only the largest scale RDKit may
    use). ``None`` for a molecule without bonds.
    """
    if hasattr(display, "GetAtomDisplay"):
        mol = display.GetMolecule()
        pairs = []
        for bond in mol.GetBonds():
            p, q = display.GetAtomDisplay(bond.GetBgn()).GetCoords(), display.GetAtomDisplay(bond.GetEnd()).GetCoords()
            pairs.append(((p.GetX(), p.GetY()), (q.GetX(), q.GetY()),
                          mol.GetCoords(bond.GetBgn())[:2], mol.GetCoords(bond.GetEnd())[:2]))
    else:
        drawer = display._drawer("svg")
        conf = display.mol.GetConformer()
        pairs = []
        for bond in display.mol.GetBonds():
            a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
            p, q = drawer.GetDrawCoords(a), drawer.GetDrawCoords(b)
            c1, c2 = conf.GetAtomPosition(a), conf.GetAtomPosition(b)
            pairs.append(((p.x, p.y), (q.x, q.y), (c1.x, c1.y), (c2.x, c2.y)))
    ratios = []
    for p, q, c1, c2 in pairs:
        length = math.dist(c1, c2)
        if length > 1e-6:
            ratios.append(math.dist(p, q) / length)
    return statistics.median(ratios) if ratios else None


def parity_corpus() -> list[tuple[str, str]]:
    """(name, SMILES) for every corpus molecule both toolkits parse."""
    from openeye import oechem
    from rdkit import Chem

    entries = []
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        smiles, name = line.split("\t", 1)
        oemol = oechem.OEGraphMol()
        if oechem.OESmilesToMol(oemol, smiles) and Chem.MolFromSmiles(smiles) is not None:
            entries.append((name, smiles))
    return entries


def shared_pair(smiles: str):
    """An OpenEye molecule prepared for depiction and an RDKit copy with identical coordinates."""
    from openeye import oechem, oedepict
    from rdkit import Chem

    oemol = oechem.OEGraphMol()
    oechem.OESmilesToMol(oemol, smiles)
    oemol.SetTitle(PARITY_TITLE)
    oedepict.OEPrepareDepiction(oemol, True)
    ofs = oechem.oemolostream()
    ofs.SetFormat(oechem.OEFormat_MDL)
    ofs.openstring()
    oechem.OEWriteMolecule(ofs, oemol)
    rdmol = Chem.MolFromMolBlock(ofs.GetString().decode(), removeHs=False)
    # The RDKit renderer suppresses hydrogens before drawing and numbers its SVG atoms
    # on that molecule, so suppressing them here keeps SVG atom indices valid for rdmol.
    rdmol = Chem.RemoveHs(rdmol)
    rdmol.SetProp("_Name", PARITY_TITLE)
    return oemol, rdmol


def _atomic_num(rd_mol, index: int) -> int:
    """Atomic number of an SVG atom index; indices past the molecule are RDKit's added hydrogens."""
    return rd_mol.GetAtomWithIdx(index).GetAtomicNum() if index < rd_mol.GetNumAtoms() else 1


def measure_pair(oe_svg: str, rd_svg: str, rd_mol, style, *, oe_unit_px: float | None = None,
                 rd_unit_px: float | None = None) -> dict[str, float]:
    """Compute every C4 metric for one molecule.

    Ratios are RDKit / OpenEye; differences are RDKit minus OpenEye in pixels. A metric
    the molecule cannot exercise (no labels, no bonds) is omitted.

    :param oe_unit_px: OpenEye's pixels per coordinate unit (:func:`drawing_unit_px`).
    :param rd_unit_px: RDKit's pixels per coordinate unit (:func:`drawing_unit_px`).
        ``bond_length`` is omitted unless both are given.
    """
    oe = parse_openeye_svg(oe_svg)
    rd = parse_rdkit_svg(rd_svg)
    metrics: dict[str, float] = {
        "canvas_width": rd.width / oe.width - 1.0,
        "canvas_height": rd.height / oe.height - 1.0,
    }
    # Placeholders (molecules over the size limit) draw no bonds, so they pass only when
    # neither SVG contains a bond element.
    if rd_mol.GetNumBonds() and (not oe.segments or not rd.segments) and (
            "<line " in oe_svg or "class='bond-" in rd_svg):
        raise AssertionError(f"parsed no bond segments (OpenEye {len(oe.segments)}, "
                             f"RDKit {len(rd.segments)}); the parser or the drawing is broken")
    if oe.segments and rd.segments and oe_unit_px and rd_unit_px:
        metrics["bond_length"] = rd_unit_px / oe_unit_px - 1.0
    if oe.segments and rd.segments:
        metrics["stroke_width"] = (statistics.mode(s.width for s in rd.segments)
                                   - statistics.mode(s.width for s in oe.segments))
    rd_labels = [h for atom, h in rd.atom_label_heights.items()
                 if atom < rd_mol.GetNumAtoms() and rd_mol.GetAtomWithIdx(atom).GetSymbol() in LABEL_LETTERS]
    if oe.label_heights and rd_labels:
        metrics["label_height"] = statistics.median(rd_labels) / statistics.median(oe.label_heights) - 1.0
    if oe.title_top is not None and rd.title_top is not None:
        metrics["title_top"] = rd.title_top - oe.title_top
        metrics["title_bottom"] = (rd.title_bottom or 0.0) - (oe.title_bottom or 0.0)
    wrong = 0
    for atom, colors in rd.atom_label_colors.items():
        z = _atomic_num(rd_mol, atom)
        expected = style.atom_colors.get(z, style.default_atom_color)
        wrong += sum(color != expected for color in colors)
    for segment in rd.segments:
        assert segment.atoms is not None
        allowed = {style.atom_colors.get(_atomic_num(rd_mol, i), style.default_atom_color)
                   for i in segment.atoms} | {style.bond_color}
        if segment.color not in allowed:
            wrong += 1
    for wedge in rd.wedges:
        allowed = {style.atom_colors.get(_atomic_num(rd_mol, i), style.default_atom_color)
                   for i in wedge.atoms} | {style.bond_color}
        wrong += (wedge.fill not in allowed) + (wedge.stroke not in allowed)
    metrics["wrong_colours"] = float(wrong)
    return metrics


def known_gap(name: str, metric: str, scale: float) -> str | None:
    """The recorded gap for a corpus molecule, metric and structure scale, or ``None``."""
    gap = KNOWN_GAPS.get((name, metric))
    return gap.note if gap is not None and scale in gap.scales else None


def failures(metrics: dict[str, float]) -> list[str]:
    """Names of the metrics outside their tolerance."""
    failed = [name for name, limit in TOLERANCES.items() if name in metrics and abs(metrics[name]) > limit]
    if metrics.get("wrong_colours", 0.0) > 0:
        failed.append("wrong_colours")
    return failed
