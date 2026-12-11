"""Render the golden corpus on OpenEye and RDKit side by side (spec C4).

Usage, from the repository root:

    venv/bin/python -c "import runpy; runpy.run_path('scripts/parity_gallery.py', run_name='__main__')" -- [--out DIR] [--report]

Writes DIR/index.html (default: $TMPDIR/cnotebook-parity). With --report, prints the
median of each metric over the corpus and the engine_overrides["rdkit"] values that
would centre them.
"""

from __future__ import annotations

import argparse
import base64
import html
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import make_depiction, render_display, render_molecule
from cnotebook.core.types import EngineCapabilityError
from cnotebook.styles import OPENEYE
from tests.parity import drawing_unit_px, failures, measure_pair, parity_corpus, shared_pair

HIGHLIGHT_SMARTS = "[#7,#8,#16]"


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "cnotebook-parity")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    rows, all_metrics = [], []
    for name, smiles in parity_corpus():
        oemol, rdmol = shared_pair(smiles)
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
            ".img{max-width:none}.metrics{font:11px monospace}</style>"
            f"<table>{header}{''.join(rows)}</table>")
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
