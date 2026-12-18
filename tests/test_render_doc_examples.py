"""Unit tests for ``scripts/render_doc_examples.py``, the doc output generator.

All but ``test_table_render_is_repeatable``, ``test_c3d_page_fills_its_frame`` and the
1JFF cache tests need no toolkit: they check the manifest rules, the entry selection, the
screenshot job contract, the ``--check`` comparison with synthetic entries, and the lifecycle
of the server a marimo app is captured from, using stub server commands.
``test_table_render_is_repeatable`` renders a real RDKit table twice to show ``--check`` is
usable, and ``test_c3d_page_fills_its_frame`` renders a real C3D page to check its sizing.
The 1JFF cache tests load ``scripts/doc_examples/readme.py`` and replace its download with
a stub, so they need RDKit but no network.
"""

import base64
import importlib.util
import io
import os
import re
import shutil
import struct
import sys
import zlib
from contextlib import contextmanager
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
    for directory in ("_static/rdkit/tables", "_static/tables"):
        (docs / directory).mkdir(parents=True)
        for name in ("a", "b"):
            (docs / directory / f"{name}.html").write_text("old", encoding="utf-8")
    monkeypatch.setattr(gen, "DOCS", docs)
    changed = {("a", "rdkit"), ("b", "openeye")}

    def fake_render(entry, docs_root=docs, engine="rdkit"):
        target = docs_root / (entry.rdkit if engine == "rdkit" else entry.openeye)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("new" if (entry.id, engine) in changed else "old", encoding="utf-8")
        return target

    monkeypatch.setattr(gen, "render_entry", fake_render)
    table_a = _entry("a", "table", rdkit="_static/rdkit/tables/a.html", source="x.py:a")
    table_b = _entry("b", "table", rdkit="_static/rdkit/tables/b.html", source="x.py:b",
                     openeye="_static/tables/b.html", openeye_source="x.py:b")
    assert gen.check_text_outputs([table_a, table_b]) == ["a", "b (openeye)"]


_PLAIN_TABLE_SOURCE = (
    '"""Example table."""\n\n\ndef frame():\n'
    '    """Return a frame without molecules."""\n'
    "    import pandas as pd\n\n    return pd.DataFrame({'Name': ['benzene']})\n"
)


def test_render_entry_writes_the_openeye_output_from_its_own_source(tmp_path):
    module = tmp_path / "tables.py"
    module.write_text(_PLAIN_TABLE_SOURCE, encoding="utf-8")
    entry = _entry("t", "table", rdkit="_static/rdkit/tables/t.html", source="missing.py:frame",
                   openeye="_static/tables/t.html", openeye_source=f"{module}:frame")
    written = gen.render_entry(entry, tmp_path / "docs", engine="openeye")
    assert written == tmp_path / "docs" / "_static" / "tables" / "t.html"
    assert "benzene" in written.read_text()
    assert not (tmp_path / "docs" / "_static" / "rdkit").exists()


def test_render_entry_without_an_openeye_source_fails(tmp_path):
    entry = _entry("t", "depiction", rdkit="_static/rdkit/t.png", source="x.py:f", openeye="_static/t.png")
    with pytest.raises(gen.RenderError, match="t: no openeye source"):
        gen.render_entry(entry, tmp_path / "docs", engine="openeye")


def _render_calls(monkeypatch, entries) -> list:
    calls = []
    monkeypatch.setattr(gen, "load_manifest", lambda: entries)

    def fake_render(entry, docs_root=gen.DOCS, engine="rdkit"):
        calls.append((entry.id, engine))
        return docs_root / "out"

    monkeypatch.setattr(gen, "render_entry", fake_render)
    return calls


def test_openeye_run_renders_only_entries_that_have_an_openeye_source(monkeypatch):
    entries = [
        _entry("both", "depiction", rdkit="_static/rdkit/b.png", source="x.py:b",
               openeye="_static/b.png", openeye_source="y.py:b"),
        _entry("rdkit-only", "depiction", rdkit="_static/rdkit/r.png", source="x.py:r", openeye="_static/r.png"),
    ]
    calls = _render_calls(monkeypatch, entries)
    assert gen.main(["--engine", "openeye"]) == 0
    assert calls == [("both", "openeye")]


@pytest.mark.parametrize(("codes", "expected"), [((0, 0), 0), ((1, 0), 1), ((0, 1), 1)])
def test_run_without_engine_runs_each_engine_in_its_own_process(monkeypatch, codes, expected):
    """rdpandas and oepandas both register the pandas .chem accessor, so the engines cannot share a process."""
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        return gen.subprocess.CompletedProcess(command, codes[len(commands) - 1])

    monkeypatch.setattr(gen.subprocess, "run", fake_run)
    monkeypatch.setattr(gen, "render_entry", lambda *a, **k: pytest.fail("rendered in the parent process"))
    assert gen.main(["--only", "a", "b", "--check"]) == expected
    script = str(_ROOT / "scripts" / "render_doc_examples.py")
    assert commands == [
        [sys.executable, script, "--only", "a", "b", "--check", "--engine", "rdkit"],
        [sys.executable, script, "--only", "a", "b", "--check", "--engine", "openeye"],
    ]


@pytest.mark.parametrize("engine", ["rdkit", "openeye"])
def test_main_engine_option_limits_the_run_to_one_engine(monkeypatch, engine):
    entries = [_entry("both", "depiction", rdkit="_static/rdkit/b.png", source="x.py:b",
                      openeye="_static/b.png", openeye_source="y.py:b")]
    calls = _render_calls(monkeypatch, entries)
    assert gen.main(["--engine", engine]) == 0
    assert calls == [("both", engine)]


def _depiction_toml(extra: str, kind: str = "depiction", openeye: str = "_static/benzene.png") -> str:
    return (
        f'[[output]]\nid = "d"\nkind = "{kind}"\nopeneye = "{openeye}"\n'
        'used_by = ["docs/quickstart.rst"]\n' + extra
    )


def test_openeye_source_is_only_allowed_for_generated_kinds(tmp_path):
    path = _write_manifest(tmp_path, _depiction_toml('openeye_source = "y.py:f"\n', kind="unavailable"))
    with pytest.raises(gen.ManifestError, match="d: openeye_source is not allowed for kind unavailable"):
        gen.load_manifest(path)


def test_generated_openeye_output_stays_out_of_the_rdkit_directory(tmp_path):
    path = _write_manifest(tmp_path, _depiction_toml(
        'rdkit = "_static/rdkit/benzene.png"\nsource = "x.py:f"\nopeneye_source = "y.py:f"\n',
        openeye="_static/rdkit/other.png",
    ))
    with pytest.raises(gen.ManifestError, match="d: a generated openeye path must not be under _static/rdkit/"):
        gen.load_manifest(path)


def test_table_openeye_path_needs_an_openeye_source(tmp_path):
    path = _write_manifest(tmp_path, _depiction_toml(
        'rdkit = "_static/rdkit/tables/d.html"\nsource = "x.py:f"\n', kind="table", openeye="_static/tables/d.html"
    ))
    with pytest.raises(gen.ManifestError, match="d: a table openeye path needs an openeye_source"):
        gen.load_manifest(path)


def test_table_openeye_path_follows_the_id(tmp_path):
    path = _write_manifest(tmp_path, _depiction_toml(
        'rdkit = "_static/rdkit/tables/d.html"\nsource = "x.py:f"\nopeneye_source = "y.py:f"\n',
        kind="table", openeye="_static/tables/other.html",
    ))
    with pytest.raises(gen.ManifestError, match="d: table openeye must be _static/tables/d.html"):
        gen.load_manifest(path)


def test_openeye_source_needs_an_openeye_path(tmp_path):
    path = _write_manifest(
        tmp_path,
        '[[output]]\nid = "d"\nkind = "table"\nrdkit = "_static/rdkit/tables/d.html"\n'
        'used_by = ["docs/quickstart.rst"]\nsource = "x.py:f"\nopeneye_source = "y.py:f"\n',
    )
    with pytest.raises(gen.ManifestError, match="d: openeye_source needs an openeye path"):
        gen.load_manifest(path)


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
    assert not list(cache.parent.glob("*.part"))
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
    assert not list(cache.parent.glob("*.part"))


# A valid screenshot entry without actions; tests append an ``actions`` line.
_SHOT = (
    '[[output]]\nid = "shot"\nkind = "screenshot"\nopeneye = "_static/small_molgrid.png"\n'
    'rdkit = "_static/rdkit/small_molgrid.png"\nused_by = ["docs/quickstart.rst"]\n'
    'source = "scripts/doc_examples/quickstart.py:grid"\nviewport = [900, 400]\nscale = 1.0\n'
)


def test_manifest_accepts_numeric_wait_actions(tmp_path):
    path = _write_manifest(tmp_path, _SHOT + 'actions = [["wait", 500], ["click", ".a"]]\n')
    assert gen.load_manifest(path)[0].actions == (("wait", 500), ("click", ".a"))


@pytest.mark.parametrize("actions", [
    '[["hover", ".a"]]', '[["click"]]', '[["click", ".a", ".b"]]', '[["wait", -1]]', '[["wait", true]]',
    '[["click", ""]]', '[["press", 5]]'])
def test_manifest_rejects_actions_the_capture_script_would_reject(tmp_path, actions):
    with pytest.raises(gen.ManifestError, match="actions"):
        gen.load_manifest(_write_manifest(tmp_path, _SHOT + f"actions = {actions}\n"))


def test_verbs_match_the_capture_script():
    text = (_ROOT / "scripts" / "capture_doc_screens.mjs").read_text()
    block = text.split("const VERBS = {", 1)[1].split("};", 1)[0]
    parsed = {m[1]: tuple(re.findall(r'"(\w+)"', m[2])) for m in re.finditer(r"(\w+): \[([^\]]*)\]", block)}
    assert parsed == gen._VERBS


def test_server_that_exits_before_answering_is_reported_with_its_log(monkeypatch, tmp_path):
    started = _recording_popen(monkeypatch)
    command = [sys.executable, "-c", "print('boom'); raise SystemExit(3)"]
    with pytest.raises(RuntimeError, match="exited with 3 before") as info, gen._serve(
            command, f"http://127.0.0.1:{gen._free_port()}/", tmp_path / "s.log", timeout=30):
        pytest.fail("the server never answered")
    assert "boom" in str(info.value) and started[0].poll() is not None


def test_valid_1jff_cache_is_used_without_a_download(monkeypatch, tmp_path):
    readme = _readme_examples()
    cache = tmp_path / "1JFF.pdb"
    cache.write_bytes(_PDB_WITH_TA1)
    monkeypatch.setattr(readme, "PDB_1JFF_CACHE", cache)
    monkeypatch.setattr(readme.urllib.request, "urlopen", lambda *a, **k: pytest.fail("downloaded"))
    assert readme.c3d_1jff() is not None


def test_concurrent_cache_misses_do_not_share_a_part_file(monkeypatch, tmp_path):
    readme = _readme_examples()
    cache = tmp_path / "1JFF.pdb"
    # The partial download of another process that is fetching at the same time.
    other = cache.with_name(f"{cache.name}.{os.getpid() + 1}.part")
    other.write_bytes(b"another process")
    monkeypatch.setattr(readme, "PDB_1JFF_CACHE", cache)
    monkeypatch.setattr(readme.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(_PDB_WITH_TA1))
    readme.c3d_1jff()
    assert cache.read_bytes() == _PDB_WITH_TA1 and other.read_bytes() == b"another process"


@contextmanager
def _page_stub(obj, directory):
    yield "x"


def test_capture_that_hangs_times_out(monkeypatch, tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node is not installed")
    hang = tmp_path / "hang.mjs"
    hang.write_text("await new Promise((r) => setTimeout(r, 60000));\n")
    monkeypatch.setattr(gen, "CAPTURE_SCRIPT", hang)
    monkeypatch.setattr(gen, "CAPTURE_TIMEOUT", 1.0)
    monkeypatch.setattr(gen, "_screenshot_page", _page_stub)
    entry = _entry("slow", "screenshot", rdkit="_static/rdkit/slow.png", source="x.py:f", viewport=(900, 400), scale=1.0)
    with pytest.raises(RuntimeError, match="timed out after 1"):
        gen._capture(entry, object(), tmp_path / "slow.png")


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def _html_with_png_text(value: str) -> str:
    """Return an ``<img>`` holding a 1x1 PNG whose ``zTXt`` chunk carries *value*."""
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
        + _png_chunk(b"zTXt", b"Software\x00\x00" + zlib.compress(value.encode()))
        + _png_chunk(b"IDAT", zlib.compress(b"\x00\x00"))
        + _png_chunk(b"IEND", b"")
    )
    return f'<td><img src="data:image/png;base64,{base64.b64encode(png).decode()}"></td>'


def test_png_text_chunks_do_not_make_a_table_stale():
    a, b = _html_with_png_text("rdkit 2026.09.3"), _html_with_png_text("rdkit 2027.03.1")
    assert a != b and gen._without_png_text(a) == gen._without_png_text(b)
