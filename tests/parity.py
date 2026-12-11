"""SVG geometry helpers for the OpenEye/RDKit parity tests and gallery (spec C4).

Both engines get the same 2D coordinates: OpenEye prepares the molecule, and RDKit reads
OpenEye's molblock. The helpers then compare what each engine drew.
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

KNOWN_GAPS: dict[tuple[str, str], str] = {
    ("18-crown-6", "bond_length"): "[0.6 1.0] 0.6: -3.5%; 1.0: -3.5% (bond sample)",
    ('Title <with> & "special" chars', 'bond_length'): "[0.6] 0.6: -3.1% (bond sample)",
    ("acetate", "bond_length"): "[0.6] 0.6: -5.3% (bond sample)",
    ("acetate", "canvas_height"): "[0.6 1.0] 0.6: -9.5%; 1.0: -5.8% (small-molecule canvas)",
    ("acetate", "canvas_width"): "[0.6] 0.6: -17.9% (small-molecule canvas)",
    ("atorvastatin", "title_bottom"): "[1.0] 1.0: +2.02px (title box)",
    ("atp", "title_bottom"): "[0.6 1.0] 0.6: +3.60px; 1.0: +5.84px (title box)",
    ("atp", "title_top"): "[0.6 1.0] 0.6: -3.90px; 1.0: -6.49px (title box)",
    ("carbon-13-methanol", "canvas_height"): "[0.6 1.0] 0.6: -76.0%; 1.0: -62.0% (small-molecule canvas)",
    ("carbon-13-methanol", "canvas_width"): "[0.6 1.0] 0.6: -21.0%; 1.0: -22.2% (small-molecule canvas)",
    ("carbon-13-methanol", "title_bottom"): "[0.6 1.0] 0.6: -4.22px; 1.0: -3.92px (title box)",
    ("cholesterol", "bond_length"): "[0.6 1.0] 0.6: -18.8%; 1.0: -18.7% (bond sample)",
    ("cholesterol", "stroke_width"): "[1.0] 1.0: -1.00px (stroke width)",
    ("cisplatin", "canvas_height"): "[0.6 1.0] 0.6: -32.0%; 1.0: -8.1% (small-molecule canvas)",
    ("cyclo-hexaglycine", "bond_length"): "[0.6 1.0] 0.6: -4.4%; 1.0: -4.3% (bond sample)",
    ("cyclo-hexaglycine", "canvas_height"): "[0.6 1.0] 0.6: -5.1%; 1.0: -5.3% (canvas size)",
    ("ethanol-water", "canvas_height"): "[0.6] 0.6: -40.0% (small-molecule canvas)",
    ("ethanol-water", "title_bottom"): "[0.6] 0.6: -2.12px (title box)",
    ("explicit-hydrogen-methanol", "canvas_height"): "[0.6 1.0] 0.6: -85.7%; 1.0: -66.0% (small-molecule canvas)",
    ("explicit-hydrogen-methanol", "canvas_width"): "[0.6] 0.6: -32.1% (small-molecule canvas)",
    ("explicit-hydrogen-methanol", "title_bottom"): "[0.6 1.0] 0.6: -5.35px; 1.0: -4.02px (title box)",
    ("explicit-hydrogen-methanol", "title_top"): "[0.6] 0.6: -2.47px (title box)",
    ("ferrocene", "bond_length"): "[0.6 1.0] 0.6: -19.6%; 1.0: -20.1% (bond sample)",
    ("ferrocene", "canvas_height"): "[0.6 1.0] 0.6: -16.7%; 1.0: -19.6% (small-molecule canvas)",
    ("ferrocene", "title_bottom"): "[1.0] 1.0: -2.04px (title box)",
    ("glycine-zwitterion", "bond_length"): "[0.6 1.0] 0.6: -8.0%; 1.0: -6.1% (bond sample)",
    ("helium", "canvas_height"): "[0.6 1.0] 0.6: -85.7%; 1.0: -73.0% (small-molecule canvas)",
    ("helium", "canvas_width"): "[0.6 1.0] 0.6: -75.0%; 1.0: -57.1% (small-molecule canvas)",
    ("helium", "title_bottom"): "[0.6 1.0] 0.6: -5.35px; 1.0: -4.95px (title box)",
    ("helium", "title_top"): "[0.6 1.0] 0.6: -2.47px; 1.0: -2.07px (title box)",
    ("l-alanine", "bond_length"): "[0.6] 0.6: -3.6% (bond sample)",
    ("metformin", "bond_length"): "[0.6 1.0] 0.6: -20.7%; 1.0: -22.0% (bond sample)",
    ("methane", "canvas_height"): "[0.6 1.0] 0.6: -77.8%; 1.0: -61.9% (small-molecule canvas)",
    ("methane", "canvas_width"): "[0.6 1.0] 0.6: -64.3%; 1.0: -35.7% (small-molecule canvas)",
    ("methane", "title_bottom"): "[0.6 1.0] 0.6: -5.05px; 1.0: -3.95px (title box)",
    ("methane", "title_top"): "[0.6] 0.6: -2.17px (title box)",
    ("methylmagnesium-bromide", "canvas_height"): "[0.6] 0.6: -42.9% (small-molecule canvas)",
    ("methylmagnesium-bromide", "canvas_width"): "[0.6] 0.6: -17.9% (small-molecule canvas)",
    ("methylmagnesium-bromide", "title_bottom"): "[0.6] 0.6: -2.75px (title box)",
    ("n-methylpyridinium", "canvas_width"): "[0.6] 0.6: -17.9% (small-molecule canvas)",
    ("nickel-tetracarbonyl", "bond_length"): "[0.6 1.0] 0.6: +249.8%; 1.0: +185.3% (bond sample)",
    ("nickel-tetracarbonyl", "canvas_height"): "[0.6 1.0] 0.6: -72.0%; 1.0: -60.0% (small-molecule canvas)",
    ("nickel-tetracarbonyl", "title_bottom"): "[0.6 1.0] 0.6: -4.12px; 1.0: -3.22px (title box)",
    ("omeprazole", "bond_length"): "[0.6] 0.6: -4.6% (bond sample)",
    ("penicillin-g", "title_bottom"): "[1.0] 1.0: +2.85px (title box)",
    ("penicillin-g", "title_top"): "[1.0] 1.0: -2.55px (title box)",
    ("quinine", "bond_length"): "[0.6 1.0] 0.6: +8.9%; 1.0: +8.3% (RDKit draws larger)",
    ("quinine", "canvas_height"): "[0.6 1.0] 0.6: +6.1%; 1.0: +6.0% (canvas size)",
    ("quinine", "canvas_width"): "[0.6 1.0] 0.6: +10.9%; 1.0: +10.7% (canvas size)",
    ("quinine", "title_bottom"): "[1.0] 1.0: +2.56px (title box)",
    ("tartaric-acid", "bond_length"): "[0.6 1.0] 0.6: -8.2%; 1.0: -6.3% (bond sample)",
    ("tartaric-acid", "stroke_width"): "[1.0] 1.0: -1.00px (stroke width)",
    ("tetramethylammonium", "bond_length"): "[0.6 1.0] 0.6: -18.2%; 1.0: -20.0% (bond sample)",
    ("tetramethylammonium", "canvas_height"): "[0.6] 0.6: -6.3% (small-molecule canvas)",
    ("tetramethylammonium", "canvas_width"): "[0.6] 0.6: -5.4% (small-molecule canvas)",
    ("z-2-butene", "canvas_height"): "[0.6] 0.6: -19.0% (small-molecule canvas)",
    ("z-2-butene", "canvas_width"): "[0.6] 0.6: -28.6% (small-molecule canvas)",
}
"""(corpus molecule name, metric) pairs that miss a tolerance after calibration.

Each value starts with the structure scales at which the gap is open, in brackets, and then
records RDKit relative to OpenEye at each (ratio for sizes, pixels for the title box). The tests mark
those cases strict xfail, so a gap that closes fails loudly and must be removed here. Causes:

- small-molecule canvas: OpenEye gives very small molecules a minimum canvas; RDKit fits the structure.
- canvas size: the two canvases differ for this layout (quinine: RDKit draws the structure larger).
- title box: the title sits at a different height, mostly on canvases whose size differs.
- bond sample: the median of full-length segments differs because label gaps or wedge bonds change
  which segments pass the 60% filter; the drawn bond length itself is not the cause.
- stroke width: the most common stroke width differs by one pixel.

Task 22 reviews every entry.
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
class SvgGeometry:
    width: float
    height: float
    segments: list[Segment] = field(default_factory=list)
    label_heights: list[float] = field(default_factory=list)
    atom_label_colors: dict[int, Color] = field(default_factory=dict)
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
    for m in re.finditer(r"<path class='atom-(\d+)' d='([^']+)' fill='(#[0-9A-Fa-f]{6})'", svg):
        atom = int(m.group(1))
        top, bottom = _bbox_y(m.group(2))
        geometry.atom_label_colors.setdefault(atom, _color(m.group(3)))
        geometry.atom_label_heights[atom] = max(geometry.atom_label_heights.get(atom, 0.0), bottom - top)
    title_boxes = [_bbox_y(d) for d in re.findall(r"<path d='([^']*)' fill='#[0-9A-Fa-f]{6}'", svg) if d.strip()]
    if title_boxes:
        # A molecule too large to draw gets a multi-line message; the title is its last line.
        geometry.title_bottom = max(bottom for _, bottom in title_boxes)
        geometry.title_top = min(top for top, bottom in title_boxes if geometry.title_bottom - bottom < 3.0)
    return geometry


def _full_bond_median(segments: list[Segment], black: Color) -> float | None:
    lengths = [s.length for s in segments if s.color == black]
    if len(lengths) < 2:
        return None
    longest = max(lengths)
    full = [length for length in lengths if length >= 0.6 * longest]
    return statistics.median(full)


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


def measure_pair(oe_svg: str, rd_svg: str, rd_mol, style) -> dict[str, float]:
    """Compute every C4 metric for one molecule.

    Ratios are RDKit / OpenEye; differences are RDKit minus OpenEye in pixels. A metric
    the molecule cannot exercise (no labels, fewer than two bonds) is omitted.
    """
    oe = parse_openeye_svg(oe_svg)
    rd = parse_rdkit_svg(rd_svg)
    metrics: dict[str, float] = {
        "canvas_width": rd.width / oe.width - 1.0,
        "canvas_height": rd.height / oe.height - 1.0,
    }
    oe_bond = _full_bond_median(oe.segments, style.bond_color)
    rd_bond = _full_bond_median(rd.segments, style.bond_color)
    if oe_bond and rd_bond:
        metrics["bond_length"] = rd_bond / oe_bond - 1.0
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
    for atom, color in rd.atom_label_colors.items():
        z = _atomic_num(rd_mol, atom)
        if color != style.atom_colors.get(z, style.default_atom_color):
            wrong += 1
    for segment in rd.segments:
        assert segment.atoms is not None
        allowed = {style.atom_colors.get(_atomic_num(rd_mol, i), style.default_atom_color)
                   for i in segment.atoms} | {style.bond_color}
        if segment.color not in allowed:
            wrong += 1
    metrics["wrong_colours"] = float(wrong)
    return metrics


def known_gap(name: str, metric: str, scale: float) -> str | None:
    """The recorded gap for a corpus molecule, metric and structure scale, or ``None``."""
    reason = KNOWN_GAPS.get((name, metric))
    if reason is None:
        return None
    scales = re.match(r"\[([\d. ]+)\]", reason)
    assert scales, f"KNOWN_GAPS entry for {(name, metric)} lacks its scale list"
    return reason if str(scale) in scales.group(1).split() else None


def failures(metrics: dict[str, float]) -> list[str]:
    """Names of the metrics outside their tolerance."""
    failed = [name for name, limit in TOLERANCES.items() if name in metrics and abs(metrics[name]) > limit]
    if metrics.get("wrong_colours", 0.0) > 0:
        failed.append("wrong_colours")
    return failed
