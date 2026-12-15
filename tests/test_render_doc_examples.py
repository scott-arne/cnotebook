"""Unit tests for ``scripts/render_doc_examples.py``, the RDKit doc output generator.

All but ``test_table_render_is_repeatable``, ``test_c3d_page_fills_its_frame`` and the
1JFF cache tests need no toolkit: they check the manifest rules, the entry selection, the
screenshot job contract, the ``--check`` comparison with synthetic entries, and the lifecycle
of the server a marimo app is captured from, using stub server commands.
``test_table_render_is_repeatable`` renders a real RDKit table twice to show ``--check`` is
usable, and ``test_c3d_page_fills_its_frame`` renders a real C3D page to check its sizing.
The 1JFF cache tests load ``scripts/doc_examples/readme.py`` and replace its download with
a stub, so they need RDKit but no network.
"""

import importlib.util
import io
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

_ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path) -> ModuleType:
    """Load a module that lives outside the package, by path.

    :param name: Name to give the module.
    :param path: File to load.
    :returns: The loaded module.
    """
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Registered before execution: @dataclass resolves the defining module through
    # sys.modules while the class body is being processed.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gen = _load("render_doc_examples", _ROOT / "scripts" / "render_doc_examples.py")


def _write_manifest(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "engine_outputs.toml"
    path.write_text(body, encoding="utf-8")
    return path


def _entry(entry_id: str, kind: str, **fields) -> object:
    return gen.OutputEntry(id=entry_id, kind=kind, used_by=("docs/quickstart.rst",), **fields)


def test_committed_manifest_loads():
    entries = gen.load_manifest()
    assert len({e.id for e in entries}) == len(entries) >= 1


def test_unknown_kind_is_rejected(tmp_path):
    path = _write_manifest(
        tmp_path, '[[output]]\nid = "p"\nkind = "picture"\nopeneye = "_static/x.png"\nused_by = ["docs/quickstart.rst"]\n'
    )
    with pytest.raises(gen.ManifestError, match="picture"):
        gen.load_manifest(path)


def test_generated_kind_needs_an_rdkit_path(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "no-rdkit"\nkind = "depiction"\nopeneye = "_static/benzene.png"\n'
        'used_by = ["docs/quickstart.rst"]\nsource = "scripts/doc_examples/quickstart.py:benzene"\n',
    )
    with pytest.raises(gen.ManifestError, match="no-rdkit"):
        gen.load_manifest(path)


def test_table_path_follows_the_id(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "t"\nkind = "table"\nrdkit = "_static/rdkit/tables/other.html"\n'
        'used_by = ["docs/quickstart.rst"]\nsource = "scripts/doc_examples/quickstart.py:table"\n',
    )
    with pytest.raises(gen.ManifestError, match="t: table rdkit must be"):
        gen.load_manifest(path)


def test_screenshot_needs_viewport_and_scale(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "shot"\nkind = "screenshot"\nopeneye = "_static/small_molgrid.png"\n'
        'rdkit = "_static/rdkit/small_molgrid.png"\nused_by = ["docs/quickstart.rst"]\n'
        'source = "scripts/doc_examples/quickstart.py:grid"\nviewport = [900, 400]\n',
    )
    with pytest.raises(gen.ManifestError, match="scale"):
        gen.load_manifest(path)


def test_duplicate_ids_are_rejected(tmp_path):
    entry = '[[output]]\nid = "twice"\nkind = "unavailable"\nopeneye = "_static/x.png"\nused_by = ["docs/quickstart.rst"]\n'
    path = _write_manifest(tmp_path, entry + "\n" + entry)
    with pytest.raises(gen.ManifestError, match="twice"):
        gen.load_manifest(path)


def test_rdkit_path_with_parent_components_is_rejected(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "escape"\nkind = "depiction"\nopeneye = "_static/benzene.png"\n'
        'rdkit = "_static/rdkit/../../../README.md"\nused_by = ["docs/quickstart.rst"]\n'
        'source = "scripts/doc_examples/quickstart.py:benzene"\n',
    )
    with pytest.raises(gen.ManifestError, match=r"escape: rdkit must be a relative path without '\.\.'"):
        gen.load_manifest(path)


def test_absolute_paths_are_rejected(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "abs"\nkind = "depiction"\nopeneye = "/tmp/benzene.png"\n'
        'rdkit = "/tmp/benzene.png"\nused_by = ["docs/quickstart.rst"]\n'
        'source = "scripts/doc_examples/quickstart.py:benzene"\n',
    )
    with pytest.raises(gen.ManifestError) as excinfo:
        gen.load_manifest(path)
    assert "abs: openeye must be a relative path without '..'" in str(excinfo.value)
    assert "abs: rdkit must be a relative path without '..'" in str(excinfo.value)


def test_render_entry_refuses_a_path_outside_docs_root(tmp_path):
    docs_root = tmp_path / "docs"
    docs_root.mkdir()
    entry = _entry(
        "escape", "depiction", rdkit="_static/rdkit/../../../outside.png", source="scripts/doc_examples/quickstart.py:x"
    )
    with pytest.raises(gen.RenderError, match="escape: rdkit path .* is outside"):
        gen.render_entry(entry, docs_root)
    assert sorted(p.name for p in tmp_path.rglob("*")) == ["docs"]


def test_select_skips_unavailable_and_shared():
    entries = [
        _entry(kind, kind)
        for kind in ("depiction", "table", "c3d-page", "screenshot", "unavailable", "shared")
    ]
    assert [e.kind for e in gen.select_entries(entries, None)] == list(gen.GENERATED_KINDS)


def test_only_with_an_unknown_id_fails():
    entries = [_entry("a", "depiction"), _entry("b", "shared")]
    with pytest.raises(gen.ManifestError, match="nope"):
        gen.select_entries(entries, ["nope"])


def test_screenshot_job_matches_the_capture_contract(tmp_path):
    entry = gen.OutputEntry(id="s", kind="screenshot", used_by=("docs/molgrid.rst",), rdkit="_static/rdkit/s.png",
                            source="scripts/doc_examples/molgrid.py:f", viewport=(900, 400), scale=1.0,
                            capture=".molgrid", actions=(("click", ".card"),), wait_for=".card")
    job = gen.build_screenshot_job(entry, "/tmp/page.html", tmp_path / "s.png")
    assert set(job) == {"id", "page", "viewport", "scale", "actions", "wait_for", "capture", "output"}
    assert job["actions"] == [["click", ".card"]] and job["viewport"] == [900, 400]
    assert job["output"] == str(tmp_path / "s.png")


def test_screenshot_job_keeps_numeric_action_arguments(tmp_path):
    # The capture script rejects a wait given as a string, so a TOML integer must reach
    # the job file as a JSON number.
    entry = _entry("w", "screenshot", rdkit="_static/rdkit/w.png", source="scripts/doc_examples/molgrid.py:f",
                   viewport=(900, 400), scale=1.0, actions=(("wait", 3000),))
    job = gen.build_screenshot_job(entry, "/tmp/page.html", tmp_path / "w.png")
    assert job["actions"] == [["wait", 3000]]
    assert type(job["actions"][0][1]) is int


def test_check_lists_changed_text_outputs(monkeypatch, tmp_path):
    docs = tmp_path / "docs"
    tables = docs / "_static" / "rdkit" / "tables"
    tables.mkdir(parents=True)
    for name in ("a", "b"):
        (tables / f"{name}.html").write_text("old", encoding="utf-8")
    monkeypatch.setattr(gen, "DOCS", docs)

    def fake_render(entry, docs_root=docs):
        target = docs_root / entry.rdkit
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("new" if entry.id == "a" else "old", encoding="utf-8")
        return target

    monkeypatch.setattr(gen, "render_entry", fake_render)
    table_a = _entry("a", "table", rdkit="_static/rdkit/tables/a.html", source="x.py:a")
    table_b = _entry("b", "table", rdkit="_static/rdkit/tables/b.html", source="x.py:b")
    assert gen.check_text_outputs([table_a, table_b]) == ["a"]


def test_table_render_is_repeatable(tmp_path):
    pytest.importorskip("rdkit")
    pytest.importorskip("rdpandas")
    module = tmp_path / "tables.py"
    module.write_text(
        '"""Example table."""\n\n\ndef frame():\n'
        '    """Return benzene and pyridine in an rdpandas frame."""\n'
        "    import pandas as pd\n    import rdpandas\n    from rdkit import Chem\n\n"
        "    mols = [Chem.MolFromSmiles('c1ccccc1'), Chem.MolFromSmiles('c1ccncc1')]\n"
        "    return pd.DataFrame({'Name': ['benzene', 'pyridine'],\n"
        "                         'Molecule': pd.Series(mols, dtype=rdpandas.MoleculeDtype())})\n",
        encoding="utf-8",
    )
    entry = _entry("rep", "table", rdkit="_static/rdkit/tables/rep.html", source=f"{module}:frame")
    first = gen.render_entry(entry, tmp_path / "one")
    second = gen.render_entry(entry, tmp_path / "two")
    assert first.read_text() == second.read_text()
    assert first.read_text().startswith('<div class="lm-Widget jp-RenderedHTMLCommon')


def test_c3d_page_fills_its_frame(tmp_path):
    pytest.importorskip("rdkit")
    module = tmp_path / "viewers.py"
    module.write_text(
        '"""Example viewer."""\n\n\ndef viewer():\n'
        '    """Return a C3D holding ethanol."""\n'
        "    from rdkit import Chem\n    from rdkit.Chem import AllChem\n\n"
        "    from cnotebook import C3D\n\n"
        "    mol = Chem.AddHs(Chem.MolFromSmiles('CCO'))\n"
        "    AllChem.EmbedMolecule(mol, randomSeed=42)\n"
        "    return C3D().add_molecule(mol, name='ethanol')\n",
        encoding="utf-8",
    )
    entry = _entry("page", "c3d-page", rdkit="_static/rdkit/c3d-page.html", source=f"{module}:viewer")
    html = gen.render_entry(entry, tmp_path / "docs").read_text()
    assert "#app" in html
    assert not re.search(r"#app\s*\{[^}]*(width|height):\s*\d+px", html)


def _recording_popen(monkeypatch) -> list:
    """Record every process the generator starts, so a test can check it was stopped."""
    started = []
    real_popen = gen.subprocess.Popen

    def popen(*args, **kwargs):
        process = real_popen(*args, **kwargs)
        started.append(process)
        return process

    monkeypatch.setattr(gen.subprocess, "Popen", popen)
    return started


def test_server_is_stopped_when_capture_raises(monkeypatch, tmp_path):
    started = _recording_popen(monkeypatch)
    port = gen._free_port()
    command = [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(tmp_path)]
    url = f"http://127.0.0.1:{port}/"
    with (
        pytest.raises(RuntimeError, match="capture broke"),
        gen._serve(command, url, tmp_path / "server.log", timeout=30) as page,
    ):
        assert page == url
        raise RuntimeError("capture broke")
    assert len(started) == 1
    assert started[0].poll() is not None


def test_server_that_never_answers_is_reported_and_stopped(monkeypatch, tmp_path):
    started = _recording_popen(monkeypatch)
    command = [sys.executable, "-c", "import time; time.sleep(60)"]
    url = f"http://127.0.0.1:{gen._free_port()}/"
    with (
        pytest.raises(RuntimeError, match="did not answer"),
        gen._serve(command, url, tmp_path / "server.log", timeout=0.5),
    ):
        pytest.fail("the page never answered, so the body must not run")
    assert started[0].poll() is not None


def test_marimo_app_that_never_answers_names_the_id(monkeypatch, tmp_path):
    started = _recording_popen(monkeypatch)
    monkeypatch.setattr(gen, "_marimo_run_command", lambda app, port: [sys.executable, "-c", "import time; time.sleep(60)"])
    monkeypatch.setattr(gen, "MARIMO_START_TIMEOUT", 0.5)
    entry = _entry("live", "screenshot", rdkit="_static/rdkit/live.png",
                   source="scripts/doc_examples/marimo/quickstart_ui.py", viewport=(900, 400), scale=1.0)
    with pytest.raises(gen.RenderError, match="^live: .*did not answer"):
        gen.render_entry(entry, tmp_path / "docs")
    assert started[0].poll() is not None


def _pdb_line(record: str, serial: int, name: str, resn: str, chain: str, resi: int,
              xyz: tuple[float, float, float], elem: str) -> str:
    x, y, z = xyz
    return (f"{record:<6}{serial:5d}  {name:<3} {resn:>3} {chain}{resi:4d}    "
            f"{x:8.3f}{y:8.3f}{z:8.3f}  1.00  0.00          {elem:>2}")


# A two-residue stand-in for 1JFF: one alanine fragment and a TA1 ligand. The coordinates
# are not planar, so C3D does not treat the molecules as 2D and warn.
_PDB_WITH_TA1 = ("\n".join([
    _pdb_line("ATOM", 1, "N", "ALA", "A", 1, (0.0, 0.0, 0.0), "N"),
    _pdb_line("ATOM", 2, "CA", "ALA", "A", 1, (1.5, 0.0, 0.0), "C"),
    _pdb_line("HETATM", 3, "C1", "TA1", "B", 601, (5.0, 1.0, 0.5), "C"),
    _pdb_line("HETATM", 4, "O1", "TA1", "B", 601, (6.4, 1.2, 1.0), "O"),
    "END",
]) + "\n").encode()


def _readme_examples() -> ModuleType:
    pytest.importorskip("rdkit")
    pytest.importorskip("rdpandas")
    return _load("doc_examples_readme", _ROOT / "scripts" / "doc_examples" / "readme.py")


class _InterruptedResponse(io.BytesIO):
    """A response whose transfer stops with a timeout after the first chunk."""

    def read(self, size: int | None = -1) -> bytes:
        if self.tell() == 0:
            return super().read(10)
        raise TimeoutError("timed out")


def test_corrupt_1jff_cache_is_downloaded_again(monkeypatch, tmp_path):
    readme = _readme_examples()
    cache = tmp_path / "1JFF.pdb"
    cache.write_bytes(_PDB_WITH_TA1[:40])
    timeouts = []

    def urlopen(url, timeout=None):
        timeouts.append(timeout)
        return io.BytesIO(_PDB_WITH_TA1)

    monkeypatch.setattr(readme, "PDB_1JFF_CACHE", cache)
    monkeypatch.setattr(readme.urllib.request, "urlopen", urlopen)
    viewer = readme.c3d_1jff()
    assert viewer is not None
    assert cache.read_bytes() == _PDB_WITH_TA1
    assert not cache.with_name("1JFF.pdb.part").exists()
    assert len(timeouts) == 1 and timeouts[0] is not None and timeouts[0] > 0


@pytest.mark.parametrize(
    "response",
    [lambda: _InterruptedResponse(_PDB_WITH_TA1), lambda: io.BytesIO(_PDB_WITH_TA1[:200])],
    ids=["interrupted", "truncated"],
)
def test_failed_1jff_download_leaves_no_file(monkeypatch, tmp_path, response):
    readme = _readme_examples()
    cache = tmp_path / "cache" / "1JFF.pdb"
    monkeypatch.setattr(readme, "PDB_1JFF_CACHE", cache)
    monkeypatch.setattr(readme.urllib.request, "urlopen", lambda url, timeout=None: response())
    with pytest.raises(RuntimeError, match="1JFF"):
        readme.c3d_1jff()
    assert not cache.exists()
    assert not cache.with_name("1JFF.pdb.part").exists()
