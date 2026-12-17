"""Render the golden corpus on OpenEye and RDKit side by side (spec C4).

Usage, from the repository root:

    venv/bin/python -c "import runpy; runpy.run_path('scripts/parity_gallery.py', run_name='__main__')" -- [--out DIR] [--report] [--png]

Writes DIR/index.html (default: $TMPDIR/cnotebook-parity; not written into docs/_static/parity,
which holds only the committed PNGs). With --report, prints the
median of each metric over the corpus and the engine_overrides["rdkit"] values that
would centre them. Below the corpus table the page compares every highlight style on a
few corpus molecules, in PNG and in SVG. With --png, also writes DIR/NN-<name>.png for
every corpus molecule: OpenEye and RDKit plain, then OpenEye and RDKit highlighted, left
to right (the images docs/parity_gallery.rst embeds).
"""

from __future__ import annotations

import argparse
import base64
import html
import os
import re
import statistics
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cnotebook import engines
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import make_depiction, render_display, render_molecule
from cnotebook.core.types import (
    LIGHT_BLUE,
    LIGHT_COLORS,
    EngineCapabilityError,
    Highlight,
    HighlightOverlay,
    HighlightStyle,
    RenderedImage,
)
from cnotebook.styles import OPENEYE
from tests.parity import drawing_unit_px, failures, measure_pair, parity_corpus, shared_pair

HIGHLIGHT_SMARTS = "[#7,#8,#16]"

# (corpus name, SMARTS, what the row exercises). Every match contains a bond, so the
# bond-drawn styles (stick, lasso) have something to show on every row.
HIGHLIGHT_ROWS = (
    ("paracetamol", "c1ccccc1", "one ring match"),
    ("aspirin", "[#6](=O)[#8]", "two separate matches on labelled oxygens"),
    ("caffeine", "[#7]~[#6]=[#8]", "three amide matches sharing N and C=O atoms"),
    ("celecoxib", "[#6]-[#9]", "three C-F matches sharing the CF3 carbon"),
    ("penicillin-g", "*1~*~*~*1", "beta-lactam ring with a labelled nitrogen"),
    ("gefitinib", "a1aaaaa1", "fused aza-rings sharing a bond, plus a separate ring"),
    ("coronene", "c1ccccc1", "seven overlapping ring matches"),
)
# (column label, style); None is the overlay rule.
HIGHLIGHT_STYLES = (
    ("stick", HighlightStyle.STICK),
    ("ball and stick", HighlightStyle.BALL_AND_STICK),
    ("color", HighlightStyle.COLOR),
    ("lasso", HighlightStyle.LASSO),
    ("cogwheel (RDKit: ball-and-stick fallback)", HighlightStyle.COGWHEEL),
    ("overlay (LIGHT_COLORS)", None),
)
HIGHLIGHT_ENGINES = (("openeye", "OpenEye"), ("rdkit", "RDKit"))


def _cell(data: bytes, fmt: str) -> str:
    if fmt == "svg":
        return f"<div class='img'>{data.decode('utf-8')}</div>"
    return f"<img class='img' src='data:image/png;base64,{base64.b64encode(data).decode()}'/>"


def _highlighted(mol, fmt: str, ctx: CNotebookContext) -> str:
    from cnotebook.core.helpers import highlight_smarts

    try:
        disp = highlight_smarts(mol, HIGHLIGHT_SMARTS)
    except EngineCapabilityError as exc:
        return f"<em>not available yet: {html.escape(str(exc))}</em>"
    return _cell(render_display(disp, format=fmt, ctx=ctx), fmt)


def _highlighted_png(mol, ctx: CNotebookContext) -> bytes | None:
    # Built through make_depiction so the image is drawn under *ctx*; highlight_smarts
    # uses the default context and would draw OpenEye at a different scale.
    engine = engines.find_molecule_engine(mol)
    try:
        matches = tuple(engine.substructure_matches(mol, engine.from_smarts(HIGHLIGHT_SMARTS), prepare=True))
        rule = Highlight(matches, LIGHT_BLUE, HighlightStyle.STICK)
        return make_depiction(mol, ctx=ctx, rules=[rule]).render().data
    except EngineCapabilityError:
        return None


def _writes_index(out: Path) -> bool:
    """Tell whether *out* may receive ``index.html``; the committed PNG directory may not."""
    return out.resolve() != (ROOT / "docs" / "_static" / "parity").resolve()


def _write_png_strip(path: Path, plain: list[bytes], highlighted: list[bytes | None]) -> None:
    """Paste the plain pair and the highlighted pair left to right on one white strip."""
    from io import BytesIO

    from PIL import Image

    gap = 40
    pairs = [[Image.open(BytesIO(data)).convert("RGB") for data in pair if data is not None]
             for pair in (plain, highlighted)]
    tiles = [tile for pair in pairs for tile in pair]
    width = sum(tile.width for tile in tiles) + gap * (len([p for p in pairs if p]) - 1)
    strip = Image.new("RGB", (width, max(tile.height for tile in tiles)), "white")
    x = 0
    for pair in pairs:
        for tile in pair:
            strip.paste(tile, (x, 0))
            x += tile.width
        x += gap
    strip.save(path, optimize=True)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _image_cell(image: RenderedImage) -> str:
    # Show both formats at their logical size, as a notebook does: PNG is oversampled for
    # HiDPI, and OpenEye's SVG has only a viewBox, so inline it would shrink to the column.
    width, height = f"{image.logical_width:.0f}", f"{image.logical_height:.0f}"
    if image.mime_type == "image/svg+xml":
        return f"<div class='img' style='width:{width}px;height:{height}px'>{image.data.decode('utf-8')}</div>"
    return (f"<img class='img' width='{width}' height='{height}' "
            f"src='data:image/png;base64,{base64.b64encode(image.data).decode()}'/>")


def _highlight_cell(mol, style: HighlightStyle | None, matches: tuple, fmt: str) -> str:
    rule = HighlightOverlay(matches, LIGHT_COLORS) if style is None else Highlight(matches, LIGHT_BLUE, style)
    try:
        image = make_depiction(mol, ctx=CNotebookContext(image_format=fmt), rules=[rule]).render()
    except EngineCapabilityError as exc:
        return f"<em>not available: {html.escape(str(exc))}</em>"
    return _image_cell(image)


def _highlight_section() -> str:
    """Tables of every highlight style on both engines, one per image format.

    The cogwheel fallback warning that RDKit emits is expected and collected; any other
    warning is echoed to stderr.
    """
    corpus = dict(parity_corpus())
    prepared = []
    for name, smarts, purpose in HIGHLIGHT_ROWS:
        mols = dict(zip([key for key, _ in HIGHLIGHT_ENGINES], shared_pair(corpus[name]), strict=True))
        matches = {}
        for key, mol in mols.items():
            engine = engines.get_engine(key)
            matches[key] = tuple(engine.substructure_matches(mol, engine.from_smarts(smarts), prepare=True))
        prepared.append((name, smarts, purpose, mols, matches))
    style_head = "".join(f"<th colspan='2' class='style'>{html.escape(label)}</th>" for label, _ in HIGHLIGHT_STYLES)
    engine_head = "".join(f"<th class='{key}'>{label}</th>" for _ in HIGHLIGHT_STYLES for key, label in HIGHLIGHT_ENGINES)
    sections = [("<h2>Highlight styles</h2><p>Same molecule and same matches on both engines; "
                 f"single-colour styles use LIGHT_BLUE ({LIGHT_BLUE.hex()}).</p>")]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for fmt in ("png", "svg"):
            rows = []
            for name, smarts, purpose, mols, matches in prepared:
                counts = ", ".join(f"{label} {len(matches[key])}" for key, label in HIGHLIGHT_ENGINES)
                cells = [(f"<td><b>{html.escape(name)}</b><br><code>{html.escape(smarts)}</code><br>"
                          f"{html.escape(purpose)}<br>matches: {counts}</td>")]
                for label, style in HIGHLIGHT_STYLES:
                    for key, _ in HIGHLIGHT_ENGINES:
                        cell = _highlight_cell(mols[key], style, matches[key], fmt)
                        cells.append(f"<td class='{key}' data-style='{html.escape(label)}' data-engine='{key}' "
                                     f"data-format='{fmt}'>{cell}</td>")
                rows.append("<tr>" + "".join(cells) + "</tr>")
            sections.append(f"<h3>{fmt.upper()}</h3><table class='hl'>"
                            f"<tr><th rowspan='2'>molecule</th>{style_head}</tr><tr>{engine_head}</tr>"
                            f"{''.join(rows)}</table>")
    expected = [w for w in caught if issubclass(w.category, CNotebookWarning) and "cogwheel" in str(w.message)]
    for w in caught:
        if w not in expected:
            print(f"warning: {w.category.__name__}: {w.message}", file=sys.stderr)
    print(f"highlight section: {len(expected)} expected cogwheel fallback warning(s) collected", file=sys.stderr)
    return "".join(sections)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "cnotebook-parity")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--png", action="store_true")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    rows, all_metrics = [], []
    for number, (name, smiles) in enumerate(parity_corpus(), start=1):
        oemol, rdmol = shared_pair(smiles)
        if args.png:
            # Entry 106 is fixed (OpenEye PNGs are drawn full size), so this is not a
            # workaround: the strips show both engines at logical size, as a notebook does.
            pctx = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
            _write_png_strip(args.out / f"{number:02d}-{_slug(name)}.png",
                             [render_molecule(mol, format="png", ctx=pctx) for mol in (oemol, rdmol)],
                             [_highlighted_png(mol, pctx) for mol in (oemol, rdmol)])
        ctx = CNotebookContext(image_format="svg")
        oe_svg = render_molecule(oemol, format="svg", ctx=ctx)
        rd_svg = render_molecule(rdmol, format="svg", ctx=ctx)
        metrics = measure_pair(oe_svg.decode(), rd_svg.decode(), rdmol, OPENEYE,
                               oe_unit_px=drawing_unit_px(make_depiction(oemol, ctx=ctx).display),
                               rd_unit_px=drawing_unit_px(make_depiction(rdmol, ctx=ctx).display))
        all_metrics.append(metrics)
        cells = [f"<td><b>{html.escape(name)}</b><br><code>{html.escape(smiles)}</code></td>"]
        for fmt in ("png", "svg"):
            fctx = CNotebookContext(image_format=fmt)
            cells.append(f"<td>{_cell(render_molecule(oemol, format=fmt, ctx=fctx), fmt)}</td>")
            cells.append(f"<td>{_cell(render_molecule(rdmol, format=fmt, ctx=fctx), fmt)}</td>")
        cells.append(f"<td>{_highlighted(oemol, 'svg', ctx)}</td><td>{_highlighted(rdmol, 'svg', ctx)}</td>")
        failed = failures(metrics)
        summary = "<br>".join(f"{'<b>' if k in failed else ''}{k}: {v:+.3f}{'</b>' if k in failed else ''}"
                              for k, v in sorted(metrics.items()))
        cells.append(f"<td class='metrics'>{summary}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    header = ("<tr><th>molecule</th><th>OpenEye PNG</th><th>RDKit PNG</th><th>OpenEye SVG</th>"
              "<th>RDKit SVG</th><th>OpenEye highlight</th><th>RDKit highlight</th><th>metrics</th></tr>")
    page = ("<!doctype html><meta charset='utf-8'><title>cnotebook parity gallery</title>"
            "<style>td{vertical-align:top;border-bottom:1px solid #ccc;padding:4px}"
            ".img{max-width:none}.metrics{font:11px monospace}"
            ".hl td.rdkit,.hl th.rdkit,.hl th.style{border-right:2px solid #888}</style>"
            f"<table>{header}{''.join(rows)}</table>{_highlight_section()}")
    if _writes_index(args.out):
        (args.out / "index.html").write_text(page, encoding="utf-8")
        print(args.out / "index.html")
    if args.report:
        keys = sorted({k for m in all_metrics for k in m})
        for key in keys:
            values = [m[key] for m in all_metrics if key in m]
            print(f"{key:15s} median {statistics.median(values):+.4f}  worst {max(values, key=abs):+.4f}  n={len(values)}")
        label = [m["label_height"] for m in all_metrics if "label_height" in m]
        title = [m["title_bottom"] for m in all_metrics if "title_bottom" in m]
        width = [m["canvas_width"] for m in all_metrics]
        current = dict(OPENEYE.engine_overrides.get("rdkit", {}))
        print("suggested engine_overrides['rdkit']:")
        print(f"  label_font_factor    = {current.get('label_font_factor', 1.0) / (1 + statistics.median(label)):.3f}" if label else "  label_font_factor    = (no labels)")
        print(f"  title_baseline_shift = {current.get('title_baseline_shift', 0.0) - statistics.median(title):.2f}" if title else "  title_baseline_shift = (no titles)")
        print(f"  canvas_extra_px      = (current {current.get('canvas_extra_px', 0.0)}; median width error {statistics.median(width):+.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] if len(sys.argv) > 1 and sys.argv[1] != "--" else sys.argv[2:]))
