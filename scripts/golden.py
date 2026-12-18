"""Golden-image corpus for the OpenEye renderer (spec A1).

``capture`` writes every artefact to a directory, ``compare`` lists artefacts whose bytes
differ from a stored set, and ``determinism`` captures the corpus in two fresh processes and
compares them. Artefacts come only from public cnotebook entry points, so the same script
measures the 4.x code the goldens came from and the engine-based code that replaces it.

Usage::

    python scripts/golden.py capture --out tests/assets/golden/openeye --replace
    python scripts/golden.py compare
    python scripts/golden.py determinism
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
# A worktree's editable install points at the main checkout, so the script puts its own
# checkout first; the test imports this module with the worktree already first.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CORPUS = ROOT / "tests" / "golden" / "corpus.smi"
EMPTY_CONFIG = ROOT / "tests" / "golden" / "empty-config.toml"
GOLDEN_DIR = ROOT / "tests" / "assets" / "golden" / "openeye"
DESIGN_UNIT = ROOT / "examples" / "assets" / "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu"
GOLDEN_OPENEYE_VERSION = "2026.1.0"
PNG_SUBSET = 12
MATRIX_TITLES = ("aspirin", "imatinib", "cholesterol", "ferrocene")
HIGHLIGHT_TITLES = ("aspirin", "imatinib", "celecoxib")
ALIGN_TARGETS = ("aspirin", "paracetamol", "celecoxib", "imatinib")
CELL_TITLES = ("aspirin", "morphine", "ferrocene")
OPTION_MATRIX: dict[str, dict[str, Any]] = {
    "width300": {"width": 300},
    "height250": {"height": 250},
    "wh300x200": {"width": 300, "height": 200},
    "auto-min": {"auto_scale": True, "min_width": 320, "min_height": 280},
    "auto-max": {"auto_scale": True, "max_width": 150, "max_height": 120},
    "notitle": {"title": False},
    "scale1": {"structure_scale": 1.0},
    "dpr1": {"device_pixel_ratio": 1.0},
}


# OpenEye stamps every SVG with the wall-clock time it was written; nothing else in the
# output varies between runs. Both capture and comparison see the normalised bytes, so the
# byte-identical claim covers everything except this one comment.
_CREATION_DATE = re.compile(rb"<!-- Creation Date [^>]*?-->")
# HTML artefacts carry their SVG base64-encoded in <img> data URIs, out of reach of the
# pattern above, so each payload is normalised and re-encoded.
_SVG_DATA_URI = re.compile(rb"(data:image/svg\+xml;charset=utf-8;base64,)([A-Za-z0-9+/=]+)")


def normalise(data: bytes) -> bytes:
    """Replace OpenEye's per-run SVG creation-date comment with a fixed one, also inside SVG data URIs."""
    def payload(match: re.Match[bytes]) -> bytes:
        svg = _CREATION_DATE.sub(b"<!-- Creation Date -->", base64.b64decode(match.group(2)))
        return match.group(1) + base64.b64encode(svg)

    return _CREATION_DATE.sub(b"<!-- Creation Date -->", _SVG_DATA_URI.sub(payload, data))


def slug(title: str) -> str:
    """File-name-safe form of a corpus title."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def corpus() -> list[tuple[str, Any]]:
    """Read the corpus as ``(title, OEGraphMol)`` pairs; a SMILES that fails to parse is an error."""
    from openeye import oechem

    entries = []
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        smiles, title = line.split("\t", 1)
        mol = oechem.OEGraphMol()
        if not oechem.OESmilesToMol(mol, smiles):
            raise ValueError(f"corpus SMILES for {title!r} does not parse")
        mol.SetTitle(title)
        entries.append((title, mol))
    return entries


def _image_bytes(image: Any, fmt: str) -> bytes:
    """Bytes of an ``OEImage`` (4.x) or a ``RenderedImage`` (5.0)."""
    if hasattr(image, "data") and hasattr(image, "mime_type"):
        return bytes(image.data)
    from openeye import oedepict

    return bytes(oedepict.OEWriteImageToString(fmt, image))


def _special_molecules() -> dict[str, Any]:
    """The empty, invalid, query and design-unit inputs."""
    from openeye import oechem

    invalid = oechem.OEMol()
    invalid.NewAtom(6)
    # An OEMol whose conformers are gone keeps its atoms but reports IsValid() == False.
    invalid.DeleteConfs()
    query = oechem.OEQMol()
    if not oechem.OEParseSmarts(query, "c1ccccc1[#7,#8]"):
        raise ValueError("query SMARTS does not parse")
    holo = oechem.OEDesignUnit()
    if not oechem.OEReadDesignUnit(str(DESIGN_UNIT), holo):
        raise ValueError(f"cannot read {DESIGN_UNIT}")
    return {"empty": oechem.OEGraphMol(), "invalid": invalid, "query": query,
            "apo": oechem.OEDesignUnit(), "holo": holo}


def artefacts() -> Iterator[tuple[str, bytes]]:
    """Yield ``(relative path, normalised bytes)`` for every golden artefact, in a fixed order."""
    for name, data in _raw_artefacts():
        yield name, normalise(data)


def _raw_artefacts() -> Iterator[tuple[str, bytes]]:
    """Yield ``(relative path, bytes)`` straight from the cnotebook calls."""
    from openeye import oechem

    from cnotebook.core.align import create_aligner
    from cnotebook.core.columnops import build_highlight_column, fingerprint_similarity
    from cnotebook.core.context import CNotebookContext
    from cnotebook.core.depiction import render_summary
    from cnotebook.core.formatters import (
        design_unit_cell_html,
        display_cell_html,
        molecule_cell_html,
        molecule_cell_image,
    )
    from cnotebook.core.helpers import create_structure_highlighter, highlight_smarts
    from cnotebook.core.render import (
        oedu_to_html,
        oemol_to_disp,
        oemol_to_html,
        render_design_unit,
        render_display,
        render_empty_molecule,
        render_exceeds_max_heavy_atoms,
        render_invalid_molecule,
        render_molecule,
    )
    from cnotebook.grid import MolGrid

    entries = corpus()
    by_title = dict(entries)
    special = _special_molecules()

    def ctx(**options: Any) -> CNotebookContext:
        return CNotebookContext(**options)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        # 1. Every corpus molecule in SVG with default options; the first entries also in PNG.
        for index, (title, mol) in enumerate(entries):
            name = f"{index:02d}-{slug(title)}"
            yield f"mol/{name}.svg", render_molecule(mol, format="svg", ctx=ctx())
            if index < PNG_SUBSET:
                yield f"mol/{name}.png", render_molecule(mol, format="png", ctx=ctx())

        # 2. Option matrix.
        for title in MATRIX_TITLES:
            for label, options in OPTION_MATRIX.items():
                for fmt in ("svg", "png"):
                    data = render_molecule(by_title[title], format=fmt, ctx=ctx(), **options)
                    yield f"matrix/{slug(title)}-{label}.{fmt}", data

        # 3. HTML strings from oemol_to_html.
        for title in MATRIX_TITLES:
            for fmt in ("svg", "png"):
                for label, options in (("default", {}), ("width300", {"width": 300}),
                                       ("auto-max", OPTION_MATRIX["auto-max"])):
                    html = oemol_to_html(by_title[title], ctx=ctx(image_format=fmt, **options))
                    yield f"html/{slug(title)}-{label}-{fmt}.html", html.encode()

        # 4. SMARTS highlighting in each OEHighlightStyle, overlay, and highlight_smarts.
        light_blue = oechem.OEColor(oechem.OELightBlue)
        for title in HIGHLIGHT_TITLES:
            mol = by_title[title]
            for style in (1, 2, 3, 4, 5):
                highlight_ctx = ctx()
                highlight_ctx.add_callback(create_structure_highlighter("c1ccccc1", light_blue, style))
                for fmt in ("svg", "png"):
                    yield (f"highlight/{slug(title)}-style{style}.{fmt}",
                           render_molecule(mol, format=fmt, ctx=highlight_ctx))
            for overlay in ("overlay_default",):
                highlight_ctx = ctx()
                highlight_ctx.add_callback(create_structure_highlighter("[#6]~[#8]", None, overlay))
                for fmt in ("svg", "png"):
                    yield (f"highlight/{slug(title)}-{overlay}.{fmt}",
                           render_molecule(mol, format=fmt, ctx=highlight_ctx))
            # 4.x highlight_smarts prepares its argument in place (spec A7 fixes that), so it gets
            # a copy: the corpus molecule must stay pristine for the sections that follow. The
            # display only borrows the molecule, so the copy must outlive the render.
            smarts_copy = mol.CreateCopy()
            disp = highlight_smarts(smarts_copy, "C(=O)O")
            yield f"highlight/{slug(title)}-highlight-smarts.svg", render_display(disp, format="svg", ctx=ctx())

        # 5. highlight_using_column (build_highlight_column), overlay and plain styles.
        column_mols = [by_title[t] for t in ("aspirin", "imatinib", "celecoxib", "caffeine")]
        column_patterns = ["c1ccccc1", "c1ccccc1|[#7]", ["C(=O)N", "S(=O)(=O)"], None]
        column_colors = [None, "#ff0000", None, None]
        for label, column_style in (("overlay", "overlay_default"), ("stick", 2)):
            deps = build_highlight_column(column_mols, column_patterns, colors=column_colors,
                                          style=column_style, ctx=ctx(image_format="svg"))
            for position, dep in enumerate(deps):
                if dep is not None:
                    yield (f"column-highlight/{label}-{position}.html",
                           dep.to_html(ctx(image_format="svg")).encode())

        # 6. fingerprint_similarity.
        similarity_mols = [mol for _, mol in entries[:6]]
        for fptype in ("tree", "path", "lingo"):
            result = fingerprint_similarity(similarity_mols, by_title["aspirin"], fptype=fptype,
                                            ctx=ctx(image_format="svg"))
            yield (f"similarity/{fptype}-tanimoto.json",
                   json.dumps([None if t is None else round(t, 6) for t in result.tanimotos]).encode())
            for position, (ref_dep, target_dep) in enumerate(zip(result.reference, result.target)):
                if ref_dep is not None:
                    yield (f"similarity/{fptype}-{position}-ref.html",
                           ref_dep.to_html(ctx(image_format="svg")).encode())
                if target_dep is not None:
                    yield (f"similarity/{fptype}-{position}-target.html",
                           target_dep.to_html(ctx(image_format="svg")).encode())

        # 7. Aligned depictions: substructure, MCS, fingerprint.
        aligners: dict[str, Callable[[], Any]] = {
            "substructure": lambda: create_aligner("c1ccccc1"),
            "mcss": lambda: create_aligner(by_title["paracetamol"], method="mcss"),
            "fingerprint": lambda: create_aligner(by_title["paracetamol"]),
        }
        for method, make in aligners.items():
            aligner = make()
            for title in ALIGN_TARGETS:
                copy = by_title[title].CreateCopy()
                aligned = aligner(copy)
                yield (f"aligned/{method}-{slug(title)}.svg",
                       render_molecule(copy, format="svg", ctx=ctx()))
                yield f"aligned/{method}-{slug(title)}.result", str(bool(aligned)).encode()

        # 8. Placeholders, query molecule and design units.
        exceeds = by_title["alkane-c120"]
        for fmt in ("svg", "png"):
            yield f"placeholder/empty.{fmt}", render_molecule(special["empty"], format=fmt, ctx=ctx())
            yield f"placeholder/invalid.{fmt}", render_molecule(special["invalid"], format=fmt, ctx=ctx())
            yield f"placeholder/exceeds-title.{fmt}", render_molecule(exceeds, format=fmt, ctx=ctx())
            yield (f"placeholder/exceeds-notitle.{fmt}",
                   render_molecule(exceeds, format=fmt, ctx=ctx(title=False)))
            yield f"placeholder/query.{fmt}", render_molecule(special["query"], format=fmt, ctx=ctx())
            yield f"design-unit/apo.{fmt}", render_design_unit(special["apo"], format=fmt, ctx=ctx())
            yield f"design-unit/holo.{fmt}", render_design_unit(special["holo"], format=fmt, ctx=ctx())
            html_ctx = ctx(image_format=fmt)
            yield f"placeholder/empty-{fmt}.html", render_empty_molecule(ctx=html_ctx).encode()
            yield f"placeholder/invalid-{fmt}.html", render_invalid_molecule(ctx=html_ctx).encode()
            yield (f"placeholder/exceeds-{fmt}.html",
                   render_exceeds_max_heavy_atoms(exceeds, ctx=html_ctx).encode())
            yield f"placeholder/oemol-empty-{fmt}.html", oemol_to_html(special["empty"], ctx=html_ctx).encode()
            yield f"placeholder/oemol-invalid-{fmt}.html", oemol_to_html(special["invalid"], ctx=html_ctx).encode()
            yield f"design-unit/apo-{fmt}.html", oedu_to_html(special["apo"], ctx=html_ctx).encode()
            yield f"design-unit/holo-{fmt}.html", oedu_to_html(special["holo"], ctx=html_ctx).encode()

        # 9. render_summary in html, png and svg.
        alert_groups: list[Any] = [("acid", None, ((10, 11, 12),)),
                                   ("ring", oechem.OEColor(69, 110, 156), ((4, 5, 6, 7, 8, 9),))]
        paths = [("tree", [("Has acid?", True, "carboxylic acid"), ("Is large?", False, "13 atoms")],
                  ("Flag", oechem.OEColor(189, 46, 48), "flagged"))]
        for fmt in ("html", "png", "svg"):
            summary = render_summary(by_title["aspirin"], alert_groups, paths, format=fmt,
                                     ctx=ctx(image_format="svg" if fmt == "html" else fmt))
            yield f"summary/aspirin.{fmt}.html", summary.encode()

        # 10. MolGrid item HTML.
        grid_mols = [mol for _, mol in entries[:6]] + [special["empty"], special["invalid"]]
        grid = MolGrid(grid_mols, width=260, height=240, image_format="svg", theme="light",
                       n_items_per_page=24)
        for index in range(len(grid_mols)):
            yield f"molgrid/item-{index}.html", grid.render_item(index).encode()

        # 11. DataFrame cell formatters.
        for fmt in ("svg", "png"):
            cell_ctx = ctx(image_format=fmt)
            for title in CELL_TITLES:
                mol = by_title[title]
                yield f"cells/molecule-{slug(title)}-{fmt}.html", molecule_cell_html(mol, cell_ctx).encode()
                disp = oemol_to_disp(mol, ctx=cell_ctx, apply_callbacks=False)
                yield f"cells/display-{slug(title)}-{fmt}.html", display_cell_html(disp, cell_ctx).encode()
                image = molecule_cell_image(mol, cell_ctx)
                yield f"cells/image-{slug(title)}.{fmt}", _image_bytes(image, fmt)
            for key in ("empty", "invalid"):
                yield f"cells/molecule-{key}-{fmt}.html", molecule_cell_html(special[key], cell_ctx).encode()
            yield f"cells/molecule-exceeds-{fmt}.html", molecule_cell_html(exceeds, cell_ctx).encode()
            for key in ("apo", "holo"):
                yield f"cells/design-unit-{key}-{fmt}.html", design_unit_cell_html(special[key], cell_ctx).encode()


def capture_environment() -> dict[str, str]:
    """Describe the machine and Python build whose OpenEye output the goldens record.

    The same OpenEye wheel writes different bytes on another operating system, and on the
    same Mac under a conda Python and under any other build (the C++ runtime the process
    loads changes some 2D layouts), so the goldens are exact only where these match.

    :returns: Operating system, CPU architecture, and ``"conda"`` or the Python
        implementation name for a Python from anywhere else.
    """
    conda = (Path(sys.base_prefix) / "conda-meta").is_dir()
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": "conda" if conda else platform.python_implementation().lower(),
    }


def environment_mismatch(manifest: dict[str, Any]) -> str | None:
    """Explain why the goldens in *manifest* cannot be compared byte for byte here.

    :param manifest: Parsed ``manifest.json``.
    :returns: A reason naming every field that differs, with the captured and the current
        value, or ``None`` when this environment matches the capture.
    """
    captured = manifest.get("environment")
    if not captured:
        return "the golden manifest records no capture environment"
    here = capture_environment()
    differing = [f"{key} {captured.get(key)!r} (captured) vs {value!r} (here)"
                 for key, value in here.items() if captured.get(key) != value]
    return "goldens are exact only where captured: " + ", ".join(differing) if differing else None


def capture(out: Path, *, replace: bool = False) -> dict[str, str]:
    """Write every artefact under *out* plus ``manifest.json``.

    :param out: Destination directory.
    :param replace: Delete an existing non-empty *out* first; without it a non-empty
        directory is an error, so a mistyped path never loses files.
    :returns: Mapping of artefact name to SHA-256.
    :raises FileExistsError: When *out* is not empty and *replace* is false.
    """
    from openeye import oechem

    if out.exists() and any(out.iterdir()):
        if not replace:
            raise FileExistsError(f"{out} is not empty; pass --replace to overwrite it")
        shutil.rmtree(out)
    hashes: dict[str, str] = {}
    for name, data in artefacts():
        if name in hashes:
            raise ValueError(f"duplicate artefact name {name}")
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    manifest = {"openeye": oechem.OEToolkitsGetRelease(), "environment": capture_environment(),
                "artefacts": hashes}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return hashes


def compare(golden: Path = GOLDEN_DIR) -> list[str]:
    """Names of artefacts that are missing, extra, or differ from the files under *golden*."""
    manifest = json.loads((golden / "manifest.json").read_text())
    produced = dict(artefacts())
    problems = [f"missing: {name}" for name in sorted(set(manifest["artefacts"]) - set(produced))]
    problems += [f"extra: {name}" for name in sorted(set(produced) - set(manifest["artefacts"]))]
    for name in sorted(set(produced) & set(manifest["artefacts"])):
        if produced[name] != (golden / name).read_bytes():
            problems.append(f"differs: {name}")
    return problems


def _isolated_env() -> dict[str, str]:
    env = dict(os.environ)
    env["CNOTEBOOK_CONFIG"] = str(EMPTY_CONFIG)
    env.pop("CNOTEBOOK_DISPLAY_MODE", None)
    env.pop("CNOTEBOOK_ENGINE", None)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    return env


def determinism() -> list[str]:
    """Capture twice in separate processes and list artefacts whose bytes differ."""
    with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
        for out in (first, second):
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "capture", "--out", out,
                            "--replace"], check=True, env=_isolated_env())
        a, b = json.loads((Path(first) / "manifest.json").read_text()), json.loads(
            (Path(second) / "manifest.json").read_text())
        names = sorted(set(a["artefacts"]) | set(b["artefacts"]))
        return [n for n in names if a["artefacts"].get(n) != b["artefacts"].get(n)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("--out", type=Path, default=GOLDEN_DIR)
    cap.add_argument("--replace", action="store_true")
    sub.add_parser("compare")
    sub.add_parser("determinism")
    args = parser.parse_args(argv)
    os.environ["CNOTEBOOK_CONFIG"] = str(EMPTY_CONFIG)
    os.environ.pop("CNOTEBOOK_DISPLAY_MODE", None)
    os.environ.pop("CNOTEBOOK_ENGINE", None)
    if args.command == "capture":
        hashes = capture(args.out, replace=args.replace)
        print(f"captured {len(hashes)} artefacts into {args.out}")
        return 0
    if args.command == "compare":
        problems = compare()
        print("\n".join(problems) or "all artefacts match")
        return 1 if problems else 0
    differing = determinism()
    print("\n".join(f"nondeterministic: {name}" for name in differing) or "deterministic")
    return 1 if differing else 0


if __name__ == "__main__":
    raise SystemExit(main())
