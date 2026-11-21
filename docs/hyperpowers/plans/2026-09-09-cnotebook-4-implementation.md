# CNotebook 4.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use hyperpowers:subagent-driven-development (recommended) or hyperpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Spec:** `docs/hyperpowers/specs/2026-09-08-cnotebook-4-design.md`

**Goal:** Ship cnotebook 4.0.0: fix every defect in the spec's Appendix A, replace the three DataFrame implementations with one core table plan plus thin adapters, move C3D and MolGrid to anywidget-first output with static fallbacks, add the interactive and convenience features, and put lazy imports, tests, CI, packaging and docs in place, together with the upstream releases 3dmol-js-gui 0.4.0 and oepolars 0.4.0.

**Architecture:** `cnotebook.core` (OpenEye plus stdlib only) owns depiction copies (`Depiction`), the cell formatters, the table plan and the column operations; `pandas_ext`, `polars_ext` and `marimo_ext` shrink to adapters; `c3d/widget.py` and `grid/widget.py` are anywidgets that exchange state through traits only (whole-container reassignment); upstream, 3dmol-js-gui exposes `window.c3d` inside each viewer iframe and oepolars carries a per-column token in its extension dtype metadata.

**Tech Stack:** Python 3.11+, OpenEye Toolkits 2026.1, pandas 3 / oepandas 3.3, polars 1.44 / oepolars 0.4, anywidget 0.11, traitlets, IPython 9, marimo 0.24, vitest 3 with happy-dom, Vite 6 (GUI build), GitHub Actions, Sphinx.

## Global Constraints

- Python `>=3.11` (pyproject `requires-python`); classifiers list 3.11, 3.12, 3.13 only; CI exercises all three.
- OpenEye Toolkits `>=2025.2.1` remains the only required dependency; runtime in the dev venv is 2026.1.0. `OEMCSSearch.SingleMatch` is a Fatal stub in 2026.1 and must never be called.
- `cnotebook.core` imports only the OpenEye toolkits and the Python standard library.
- Optional dependency floors: `pandas>=2.2.2`, `oepandas>=3.3.0`, `polars>=1.44.1`, `oepolars>=0.4.0`, `anywidget>=0.9.0`, `ipython>=8.0.0`, `marimo>=0.13.0`.
- C3D and MolGrid must work offline with no external network requests, in both live and static modes.
- Widget state crosses the kernel boundary as traitlets traits only, with whole-container reassignment (never in-place mutation of a List or Dict trait).
- Every user-facing warning is a `CNotebookWarning` emitted with `warnings.warn`; the package logger never gets a stream handler at import.
- Versions are managed with `vrzn` (`vrzn -y set 4.0.0` for the release); never hand-edit version strings.
- Docstrings use reStructuredText field lists (`:param:`, `:returns:`, `:raises:`).
- Commit messages use the repo's conventional prefixes (`feat:`, `fix:`, `build:`, `docs:`, `chore:`, `refactor:`, `test:`); no attribution lines of any kind.
- Plan and spec documents under `docs/hyperpowers/` are never committed.
- Node.js 22+ and npm are required for the JavaScript test suites and the GUI rebuild.
- Trust boundary for HTML: the only raw HTML ever inserted into a document is HTML produced by cnotebook's own depiction formatters; every other string is escaped by the component that inserts it.

## Working conventions for every task

- cnotebook work happens on branch `release/4.0`, created from `master` in Task 1; every task commits on that branch. Never push; pushes and tags are collected in Task 40 as user-confirmed steps.
- Python tests: `venv/bin/python -m pytest -q -o addopts="" <target>` from the repo root (`-o addopts=""` drops the repo's verbose defaults). Lint: `ruff check <files>`. Types: `mypy <files>`.
- JavaScript tests in cnotebook: `npm test -- <file>` from the repo root, available from Task 25 onward.
- oepolars: repo `/Users/johnss51/Development/python/oepolars`, branch `feat/dtype-tokens`; run its tests with `/Users/johnss51/Development/python/cnotebook/venv/bin/python -m pytest -q tests` from that repo (cnotebook's venv has oepolars installed in editable mode from that checkout).
- 3dmol-js-gui: repo `/Users/johnss51/Development/web/3dmol-js-gui`, branch `feat/host-api`; `npm test -- <file>` and `npm run build` from that repo.
- Commit messages: conventional prefix, no attribution lines. Do not commit anything under `docs/hyperpowers/`.
- Docstrings: reStructuredText field lists.
- When a task changes a public contract, the existing tests that pin the old behaviour are updated in the same task; each task lists them.
- The OpenEye design unit fixture used by several tests is `examples/assets/spruce_9Q03_ABC__DU__A1CM7_C-502.oedu`; tests skip when it is absent.

---

## Part A: core layer

### Task 1: Warning infrastructure and logging

**Risk tier:** standard — changes package import behaviour and the warning path of every module.

**Files:**
- Create: `cnotebook/core/errors.py`
- Modify: `cnotebook/__init__.py:18-57`, `cnotebook/core/context.py:196,207,226,237,590`, `cnotebook/core/helpers.py:87-88`, `cnotebook/core/align.py:370`, `cnotebook/core/convert.py:337-340`
- Test: `tests/test_errors.py` (new), `tests/test_init.py` (class `TestLogging`, plus `test_user_warnings_are_cnotebook_warnings` and `test_no_stream_handler_at_import`), `tests/test_context.py::test_width_max_warning`, `tests/test_context.py::test_height_max_warning`

**Interfaces:**
- Produces: `cnotebook.core.errors.CNotebookWarning(UserWarning)`, `CNotebookError(Exception)`, `warn(message: str, *, stacklevel: int = 2) -> None`. Every later task imports `warn` for user-facing warnings.

- [ ] **Step 1: Create the release branch**

```bash
git checkout master && git pull --ff-only && git checkout -b release/4.0
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_errors.py`:

```python
import logging
import subprocess
import sys

import pytest
from openeye import oechem

from cnotebook.core.errors import CNotebookError, CNotebookWarning, warn


def test_warn_emits_cnotebook_warning():
    with pytest.warns(CNotebookWarning, match="hello"):
        warn("hello")


def test_error_and_warning_hierarchy():
    assert issubclass(CNotebookError, Exception)
    assert issubclass(CNotebookWarning, UserWarning)


def test_enable_debugging_is_idempotent():
    import cnotebook

    log = logging.getLogger("cnotebook")
    cnotebook.enable_debugging()
    cnotebook.enable_debugging()
    debug_handlers = [h for h in log.handlers if getattr(h, "_cnotebook_debug", False)]
    assert len(debug_handlers) == 1
    assert log.level == logging.DEBUG
```

Append to `tests/test_init.py` (Appendix A rows D36 and D37 name this file):

```python
import subprocess
import sys

from cnotebook.core.errors import CNotebookWarning


def test_user_warnings_are_cnotebook_warnings():
    from cnotebook.core.helpers import create_structure_highlighter

    with pytest.warns(CNotebookWarning, match="Overlay coloring"):
        create_structure_highlighter("c1ccccc1", color=oechem.OEColor(oechem.OERed), style="overlay_default")


def test_no_stream_handler_at_import():
    code = (
        "import logging, cnotebook; "
        "hs = logging.getLogger('cnotebook').handlers; "
        "print(any(isinstance(h, logging.StreamHandler) and not isinstance(h, logging.NullHandler) for h in hs))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip().endswith("False")
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_errors.py tests/test_init.py -k "errors or cnotebook_warnings or stream_handler"`
Expected: FAIL with `ModuleNotFoundError: No module named 'cnotebook.core.errors'`

- [ ] **Step 4: Create `cnotebook/core/errors.py`**

```python
"""Warning and error types shared across cnotebook."""

from __future__ import annotations

import warnings


class CNotebookWarning(UserWarning):
    """Warning category for every user-facing cnotebook message."""


class CNotebookError(Exception):
    """Base class for errors raised by cnotebook."""


def warn(message: str, *, stacklevel: int = 2) -> None:
    """Emit *message* as a :class:`CNotebookWarning`.

    :param message: Text shown to the user.
    :param stacklevel: Frames to skip so the warning points at the caller's caller.
    """
    warnings.warn(message, CNotebookWarning, stacklevel=stacklevel + 1)
```

- [ ] **Step 5: Replace the import-time handler in `cnotebook/__init__.py`**

Replace lines 47-57 (the `_handler` block, `log.setLevel(logging.INFO)` and `enable_debugging`) with:

```python
# The library never installs an output handler; applications configure logging.
log.addHandler(logging.NullHandler())


def enable_debugging() -> None:
    """Attach a stream handler with the level-specific formatter and enable DEBUG logging.

    Calling this more than once attaches a single handler.
    """
    if not any(getattr(h, "_cnotebook_debug", False) for h in log.handlers):
        handler = logging.StreamHandler()
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(LevelSpecificFormatter())
        handler._cnotebook_debug = True  # type: ignore[attr-defined]
        log.addHandler(handler)
    log.setLevel(logging.DEBUG)
```

- [ ] **Step 6: Convert user-facing `log.warning` calls in the surviving core modules**

In each file add `from cnotebook.core.errors import warn` and replace:

- `cnotebook/core/context.py` lines 196, 207, 226, 237: `log.warning(f'...')` -> `warn(f'...')` (same text). Line 590-593: `log.warning("Replacing unexpected object of type %s ...", type(ctx).__name__)` -> `warn(f"Replacing unexpected object of type {type(ctx).__name__} for metadata key 'cnotebook' with a local context")`.
- `cnotebook/core/helpers.py:87`: `log.warning("Overlay coloring is not compatible ...")` -> `warn("Overlay coloring is not compatible with a single oechem.OEColor. Falling back to standard highlighting")`.
- `cnotebook/core/align.py:370`: `log.warning("Reference molecule for fingerprint-based alignment is not valid")` -> `warn(...)` same text.
- `cnotebook/core/convert.py:337`: `log.warning("Molecule '%s' lacks 3D coordinates; generating with OEOmega.", ...)` -> `warn(f"Molecule '{mol.GetTitle() or 'untitled'}' lacks 3D coordinates; generating with OEOmega.")`.

- [ ] **Step 7: Update the tests that pinned the old logging behaviour**

In `tests/test_init.py`, class `TestLogging`:
- `test_log_level`: assert `cnotebook.log.level == logging.NOTSET`.
- `test_log_has_handler`: assert `any(isinstance(h, logging.NullHandler) for h in cnotebook.log.handlers)`.
- `test_log_handler_formatter`: call `cnotebook.enable_debugging()` first, then assert the handler flagged `_cnotebook_debug` has a `LevelSpecificFormatter`.

In `tests/test_context.py`, `test_width_max_warning` and `test_height_max_warning`: replace the `caplog` assertions with `with pytest.warns(CNotebookWarning, match="exceeds max_width")` / `match="exceeds max_height"` (import `CNotebookWarning` from `cnotebook.core.errors`).

Search `tests/` for `caplog` assertions on the four converted messages ("lacks 3D coordinates", "Overlay coloring", "Reference molecule for fingerprint", "Replacing unexpected object") and convert each to `pytest.warns(CNotebookWarning)`.

- [ ] **Step 8: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_errors.py tests/test_init.py tests/test_context.py tests/test_helpers.py tests/test_align.py tests/test_c3d_convert.py`
Expected: PASS

- [ ] **Step 9: Commit**

```bash
git add cnotebook/core/errors.py cnotebook/__init__.py cnotebook/core/context.py cnotebook/core/helpers.py cnotebook/core/align.py cnotebook/core/convert.py tests/test_errors.py tests/test_init.py tests/test_context.py tests/test_helpers.py tests/test_align.py tests/test_c3d_convert.py
git commit -m "feat: add CNotebookWarning and stop configuring logging at import"
```

### Task 2: Context validation, full deferral, render_options, hasattr-safe exports

**Risk tier:** standard — changes validation behaviour of the global context used by every renderer.

**Files:**
- Modify: `cnotebook/core/context.py` (`CNotebookContext.__init__`, setters, `copy`, `reset`, `create_local_context`; add `render_options`), `cnotebook/__init__.py:347-379` (`__getattr__`)
- Test: `tests/test_context.py`, `tests/test_init.py`

**Interfaces:**
- Produces: `CNotebookContext.device_pixel_ratio: float` (default 2.0); `cnotebook.core.context.render_options(**options)` context manager yielding the temporary context; `create_local_context(width=DEFERRED, height=DEFERRED, min_width=DEFERRED, min_height=DEFERRED, max_width=DEFERRED, max_height=DEFERRED, structure_scale=DEFERRED, auto_scale=DEFERRED, atom_label_font_scale=DEFERRED, title_font_scale=DEFERRED, image_format=DEFERRED, bond_width_scaling=DEFERRED, callbacks=DEFERRED, title=DEFERRED, max_heavy_atoms=DEFERRED, device_pixel_ratio=DEFERRED)`; `cnotebook.__getattr__` raises `AttributeError`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_context.py`, except `test_hasattr_optional_export`, which Appendix A row D19 places in `tests/test_init.py`; see the end of this step)

```python
import warnings

import pytest
from openeye import oedepict

import cnotebook
from cnotebook.core.context import (
    CNotebookContext,
    cnotebook_context,
    create_local_context,
    render_options,
)
from cnotebook.core.errors import CNotebookWarning


def test_local_context_defers_title_and_label_scale():
    g = cnotebook_context.get()
    saved = (g.title, g.atom_label_font_scale, g.device_pixel_ratio)
    try:
        g.title = False
        g.atom_label_font_scale = 2.0
        g.device_pixel_ratio = 1.0
        loc = create_local_context()
        assert loc.title is False
        assert loc.atom_label_font_scale == 2.0
        assert loc.device_pixel_ratio == 1.0
        assert loc.display_options.GetTitleLocation() == oedepict.OETitleLocation_Hidden
    finally:
        g.title, g.atom_label_font_scale, g.device_pixel_ratio = saved


@pytest.mark.parametrize("value", [0, -1, -0.5])
def test_structure_scale_validation(value):
    ctx = CNotebookContext()
    with pytest.raises(ValueError, match="auto_scale=True"):
        ctx.structure_scale = value
    with pytest.raises(ValueError, match="structure_scale"):
        CNotebookContext(structure_scale=value)


@pytest.mark.parametrize(
    "name,value",
    [
        ("image_format", "gif"),
        ("width", -1),
        ("height", -5),
        ("min_width", 0),
        ("max_height", -3),
        ("device_pixel_ratio", 0.5),
        ("atom_label_font_scale", 0),
        ("title_font_scale", -1),
        ("max_heavy_atoms", 0),
    ],
)
def test_option_validation(name, value):
    ctx = CNotebookContext()
    with pytest.raises(ValueError, match=name):
        setattr(ctx, name, value)


def test_device_pixel_ratio_default_and_copy():
    ctx = CNotebookContext()
    assert ctx.device_pixel_ratio == 2.0
    ctx.device_pixel_ratio = 1.5
    assert ctx.copy().device_pixel_ratio == 1.5
    ctx.reset()
    assert ctx.device_pixel_ratio == 2.0


def test_render_options_restores_global():
    base = cnotebook_context.get()
    base_width = base.width
    with render_options(width=333, image_format="svg") as tmp:
        assert cnotebook_context.get() is tmp
        assert tmp.width == 333 and tmp.image_format == "svg"
        with render_options(width=444):
            assert cnotebook_context.get().width == 444
        assert cnotebook_context.get().width == 333
    assert cnotebook_context.get() is base
    assert base.width == base_width


def test_render_options_rejects_unknown_option():
    with pytest.raises(TypeError, match="no_such_option"):
        with render_options(no_such_option=1):
            pass
```

Append to `tests/test_init.py` (after Task 1 it already imports `pytest`, `cnotebook` and `CNotebookWarning`; add `import warnings` to its imports):

```python
def test_hasattr_optional_export(monkeypatch):
    monkeypatch.delattr(cnotebook, "MolGrid", raising=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", CNotebookWarning)
        assert hasattr(cnotebook, "MolGrid") in (True, False)
    with pytest.raises(AttributeError):
        getattr(cnotebook, "no_such_attribute")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_context.py tests/test_init.py -k "defers_title or structure_scale_validation or option_validation or device_pixel or render_options or hasattr_optional"`
Expected: FAIL (`ImportError: cannot import name 'render_options'`)

- [ ] **Step 3: Add validation, `device_pixel_ratio`, and `render_options` to `cnotebook/core/context.py`**

Add after the `DEFERRED` definition:

```python
from contextlib import contextmanager
from typing import Iterator

from cnotebook.core.vocabulary import IMAGE_FORMATS


def _validate(name: str, value: Any) -> None:
    """Raise ``ValueError`` when *value* is not acceptable for option *name*.

    Deferred values are always accepted.
    """
    if isinstance(value, _Deferred):
        return
    if name == "structure_scale":
        if not value > 0:
            raise ValueError(
                f"structure_scale must be > 0 (got {value!r}). To size structures to the canvas "
                "use auto_scale=True (OEScale_AutoScale is no longer a valid structure_scale)."
            )
    elif name == "image_format":
        if value not in IMAGE_FORMATS:
            raise ValueError(f"image_format must be one of {IMAGE_FORMATS} (got {value!r})")
    elif name in ("width", "height"):
        if value < 0:
            raise ValueError(f"{name} must be >= 0 (got {value!r})")
    elif name in ("min_width", "min_height", "max_width", "max_height"):
        if value is not None and not value > 0:
            raise ValueError(f"{name} must be None or > 0 (got {value!r})")
    elif name == "device_pixel_ratio":
        if not value >= 1.0:
            raise ValueError(f"device_pixel_ratio must be >= 1.0 (got {value!r})")
    elif name in ("atom_label_font_scale", "title_font_scale"):
        if not value > 0:
            raise ValueError(f"{name} must be > 0 (got {value!r})")
    elif name == "max_heavy_atoms":
        if value is not None and value < 1:
            raise ValueError(f"max_heavy_atoms must be None or >= 1 (got {value!r})")
```

In `CNotebookContext.__init__`:
- add the keyword parameter `device_pixel_ratio: float | _Deferred = 2.0` and change `title: bool = True` to `title: bool | _Deferred = True`;
- before creating the `DeferredValue` objects, call `_validate` for every option:

```python
        for _name, _value in (
            ("width", width), ("height", height), ("min_width", min_width), ("min_height", min_height),
            ("max_width", max_width), ("max_height", max_height), ("structure_scale", structure_scale),
            ("atom_label_font_scale", atom_label_font_scale), ("title_font_scale", title_font_scale),
            ("image_format", image_format), ("max_heavy_atoms", max_heavy_atoms),
            ("device_pixel_ratio", device_pixel_ratio),
        ):
            _validate(_name, _value)
```
- add `self._device_pixel_ratio = DeferredValue[float]("device_pixel_ratio", device_pixel_ratio)`.

Add the property pair (next to `title_font_scale`):

```python
    @property
    def device_pixel_ratio(self) -> float:
        """Raster oversampling factor for PNG output (CSS size stays logical)."""
        return self._device_pixel_ratio.get()

    @device_pixel_ratio.setter
    def device_pixel_ratio(self, value: float) -> None:
        _validate("device_pixel_ratio", value)
        self._device_pixel_ratio.set(value)
```

In every existing setter for `width`, `height`, `min_width`, `min_height`, `max_width`, `max_height`, `structure_scale`, `atom_label_font_scale`, `title_font_scale`, `image_format`, `max_heavy_atoms`, insert `_validate("<name>", value)` as the first statement. Add `self._device_pixel_ratio.reset()` to `reset()` and `device_pixel_ratio=self.device_pixel_ratio` to `copy()`.

Extend `create_local_context` with `atom_label_font_scale=DEFERRED`, `title=DEFERRED`, `device_pixel_ratio=DEFERRED` (all forwarded to the constructor; keep `scope="local"`).

Add at module end:

```python
@contextmanager
def render_options(**options: Any) -> Iterator[CNotebookContext]:
    """Temporarily override global render options for the enclosed block.

    :param options: ``CNotebookContext`` attribute names and values.
    :returns: The temporary context that is active inside the block.
    :raises TypeError: If an option name is not a context attribute.
    """
    for name in options:
        if not isinstance(getattr(CNotebookContext, name, None), property):
            raise TypeError(f"Unknown render option {name!r}")
    temporary = cnotebook_context.get().copy()
    for name, value in options.items():
        setattr(temporary, name, value)
    token = cnotebook_context.set(temporary)
    try:
        yield temporary
    finally:
        cnotebook_context.reset(token)
```

- [ ] **Step 4: Make `cnotebook.__getattr__` raise `AttributeError`**

In `cnotebook/__init__.py` replace the last two statements of the `if export is not None:` branch (`log.warning(message)` and `raise ImportError(message)`) with:

```python
        if name not in _WARNED_EXPORTS:
            _WARNED_EXPORTS.add(name)
            warn(message)
        raise AttributeError(message)
```

Add `_WARNED_EXPORTS: set[str] = set()` next to `_OPTIONAL_EXPORTS` and `from .core.errors import warn` to the imports. Update the docstring's `:raises ImportError:` line to `:raises AttributeError: If an optional export is requested while unavailable, or the name is unknown.`

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_context.py tests/test_init.py tests/test_render.py`
Expected: PASS (`test_init.py` tests that expected `ImportError` from the fallback, if any, must be changed to `AttributeError`).

- [ ] **Step 6: Commit**

```bash
git add cnotebook/core/context.py cnotebook/__init__.py tests/test_context.py tests/test_init.py
git commit -m "feat: validate context options, defer all local options, add render_options"
```

### Task 3: Depiction handle and non-mutating renderers

**Risk tier:** standard — changes the rendering path used by every formatter.

**Files:**
- Modify: `cnotebook/core/render.py` (add `Depiction`, `prepare_depiction_copy`, `make_depiction`; rewrite `oemol_to_disp`, `oedu_to_disp`, `oedu_to_image`), `cnotebook/marimo_ext.py:182-187`
- Test: `tests/test_render.py` (classes `TestOemolToDisp`, `TestOeduToDisp`, `TestOeduToImage`; new tests)

**Interfaces:**
- Produces: `Depiction(mol, display)` dataclass with `render_image(ctx) -> OEImage` and `to_html(ctx) -> str`; `prepare_depiction_copy(mol, *, clear_coords=None) -> OEMolBase`; `make_depiction(mol, *, ctx) -> Depiction`; `oemol_to_disp(mol, *, ctx) -> OE2DMolDisplay` (owner attached); `oedu_to_disp(du, *, ctx) -> Depiction | None`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_render.py`)

```python
import gc
import os

import pytest
from openeye import oechem, oedepict

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import (
    Depiction,
    make_depiction,
    oedu_to_disp,
    oedu_to_image,
    oemol_to_disp,
    oemol_to_html,
    prepare_depiction_copy,
)

_DU_PATH = os.path.join("examples", "assets", "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu")


def _omega_3d(smiles="CCO"):
    from openeye import oeomega

    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, smiles)
    oechem.OEAddExplicitHydrogens(mol)
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    assert omega(mol)
    return mol


def test_oemol_to_html_does_not_mutate_input():
    mol = _omega_3d()
    atoms = mol.NumAtoms()
    oemol_to_html(mol)
    assert mol.GetDimension() == 3
    assert mol.NumAtoms() == atoms


def test_prepare_depiction_copy_returns_copy_with_2d_coords():
    mol = _omega_3d()
    copy = prepare_depiction_copy(mol)
    assert copy is not mol
    assert copy.GetDimension() == 2
    assert mol.GetDimension() == 3


def test_prepare_depiction_copy_keeps_existing_2d_coordinates():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    oedepict.OEPrepareDepiction(mol)
    before = [mol.GetCoords(a) for a in mol.GetAtoms()]
    copy = prepare_depiction_copy(mol)
    after = [copy.GetCoords(a) for a in copy.GetAtoms()]
    assert [tuple(round(v, 3) for v in c) for c in before] == [tuple(round(v, 3) for v in c) for c in after]


def test_make_depiction_attaches_owner():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    dep = make_depiction(mol, ctx=CNotebookContext())
    assert isinstance(dep, Depiction)
    assert dep.display._cnotebook_owner is dep.mol
    assert dep.mol is not mol


def test_oemol_to_disp_keeps_owner_alive():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    disp = oemol_to_disp(mol, ctx=CNotebookContext())
    del mol
    gc.collect()
    image = oedepict.OEImage(disp.GetWidth(), disp.GetHeight())
    oedepict.OERenderMolecule(image, disp)
    assert len(oedepict.OEWriteImageToString("png", image)) > 0


@pytest.mark.skipif(not os.path.exists(_DU_PATH), reason="design unit asset missing")
def test_oedu_to_disp_returns_depiction():
    du = oechem.OEDesignUnit()
    assert oechem.OEReadDesignUnit(_DU_PATH, du)
    dep = oedu_to_disp(du, ctx=CNotebookContext())
    assert isinstance(dep, Depiction)
    assert dep.display.IsValid()
    image = oedu_to_image(du, ctx=CNotebookContext())
    assert image.GetWidth() > 0


def test_oedu_to_disp_apo_returns_none():
    class ApoDU:
        def GetLigand(self, lig):
            return False

    assert oedu_to_disp(ApoDU(), ctx=CNotebookContext()) is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py -k "not_mutate or prepare_depiction or attaches_owner or owner_alive or oedu_to_disp"`
Expected: FAIL (`ImportError: cannot import name 'Depiction'`)

- [ ] **Step 3: Implement in `cnotebook/core/render.py`**

Add near the top (after the imports):

```python
from dataclasses import dataclass


@dataclass
class Depiction:
    """A depiction-ready molecule copy and the display built from it.

    The display keeps a reference to ``mol`` through its ``_cnotebook_owner``
    attribute, so the molecule lives exactly as long as the display.
    """

    mol: oechem.OEMolBase
    display: oedepict.OE2DMolDisplay

    def __post_init__(self) -> None:
        self.display._cnotebook_owner = self.mol  # type: ignore[attr-defined]

    def render_image(self, ctx: CNotebookContext) -> oedepict.OEImage:
        """Rasterise the display into an image at the display's own size.

        :param ctx: Render context (image format decides nothing here yet; Task 4 adds oversampling).
        :returns: The rendered image.
        """
        image = oedepict.OEImage(self.display.GetWidth(), self.display.GetHeight())
        oedepict.OERenderMolecule(image, self.display)
        return image

    def to_html(self, ctx: CNotebookContext) -> str:
        """Render the display to an HTML image tag.

        :param ctx: Render context.
        :returns: HTML fragment.
        """
        return oedisp_to_html(self.display, ctx=ctx)


def prepare_depiction_copy(
    mol: oechem.OEMolBase, *, clear_coords: bool | None = None
) -> oechem.OEMolBase:
    """Return a copy of *mol* with 2D depiction coordinates; *mol* is never modified.

    :param mol: Source molecule (concrete or query).
    :param clear_coords: Recompute coordinates when ``True``; keep existing ones when
        ``False``; ``None`` keeps them only when the source already has 2D coordinates.
    :returns: The prepared copy.
    """
    work: oechem.OEMolBase = (
        oechem.OEQMol(mol) if isinstance(mol, oechem.OEQMolBase) else oechem.OEGraphMol(mol)
    )
    if clear_coords is None:
        clear_coords = work.GetDimension() != 2
    oedepict.OEPrepareDepiction(work, clear_coords)
    return work


def make_depiction(mol: oechem.OEMolBase, *, ctx: CNotebookContext) -> Depiction:
    """Prepare a copy of *mol* and build its display with *ctx*.

    :param mol: Source molecule.
    :param ctx: Render context.
    :returns: The depiction handle.
    """
    work = prepare_depiction_copy(mol)
    return Depiction(work, ctx.create_molecule_display(work))
```

Replace the body of `oemol_to_disp` with `return make_depiction(mol, ctx=ctx).display` and update its docstring ("The returned display references a prepared copy of *mol*, kept alive through the display's ``_cnotebook_owner`` attribute; *mol* is not modified.").

Replace `oedu_to_disp` with:

```python
def oedu_to_disp(du: oechem.OEDesignUnit, *, ctx: CNotebookContext) -> Depiction | None:
    """Depict the ligand of a design unit.

    :param du: Design unit.
    :param ctx: Render context.
    :returns: A :class:`Depiction` of the ligand, or ``None`` for an apo design unit.
    """
    lig = oechem.OEGraphMol()
    du.GetLigand(lig)
    if lig.NumAtoms() == 0:
        return None
    return make_depiction(lig, ctx=ctx)
```

In `oedu_to_image` replace `result = oedu_to_disp(du, ctx=ctx)` / `disp, _lig = result` with `dep = oedu_to_disp(du, ctx=ctx)` and use `dep.display` where `disp` was used (`if dep is not None:`).

In `cnotebook/marimo_ext.py:182-187` (`_compute_du_column_width`): replace the tuple unpacking with `candidate = int(result.display.GetWidth())` when `result is not None`.

- [ ] **Step 4: Update the mocked tests that pinned in-place preparation**

In `tests/test_render.py`:
- `TestOemolToDisp.test_oemol_to_disp_2d_molecule` and `test_oemol_to_disp_3d_molecule`: keep the `OEPrepareDepiction` patch but assert `mock_prepare.call_args[0][1] is False` (2D) / `is True` (3D) and `mock_prepare.call_args[0][0] is not mol`.
- `TestOeduToDisp` (three tests): delete them; the two new tests above cover the contract.
- `TestOeduToImage.test_with_ligand` and `test_apo_no_ligand`: the patched `oedu_to_disp` must return `Depiction(mol, display_mock)` (build a real `OEGraphMol` and a `MagicMock` display with `GetWidth`/`GetHeight` returning 200) or `None`.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py tests/test_marimo_ext.py tests/test_pandas_ext.py tests/test_polars_ext.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/core/render.py cnotebook/marimo_ext.py tests/test_render.py
git commit -m "fix: depict copies through a Depiction handle so rendering never mutates molecules"
```

### Task 4: Placeholder sizing, HiDPI rasterisation, max-dimension clamp

**Risk tier:** standard — changes the pixel output of every PNG cell.

**Files:**
- Modify: `cnotebook/core/render.py` (`render_empty_molecule`, `render_invalid_molecule`, `_create_exceeds_heavy_atoms_image`, `render_exceeds_max_heavy_atoms`, `oemol_to_image`, `oedu_to_image`, `oedisp_to_html`, `oeimage_to_html`, `oemol_to_html`, `Depiction.render_image`, `Depiction.to_html`)
- Test: `tests/test_render.py` (classes `TestOedispToHtml`, `TestOeimageToHtml`, `TestOemolToHtml`; new tests)

**Interfaces:**
- Produces: `placeholder_size(ctx) -> tuple[int, int]`; `oeimage_to_html(image, *, ctx, logical_width=None, logical_height=None) -> str`; PNG output oversampled by `ctx.device_pixel_ratio`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_render.py`)

```python
import base64
import re

from cnotebook.core.render import (
    oeimage_to_html,
    placeholder_size,
    render_empty_molecule,
    render_exceeds_max_heavy_atoms,
    render_invalid_molecule,
)


def _png_size(html: str) -> tuple[int, int]:
    b64 = re.search(r"base64,([^']+)'", html).group(1)
    data = base64.b64decode(b64)
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _css_width(html: str) -> int:
    return int(re.search(r"width:(\d+)px", html).group(1))


def test_placeholder_size_falls_back_to_defaults():
    ctx = CNotebookContext()
    ctx.min_width = None
    ctx.min_height = None
    assert placeholder_size(ctx) == (200, 200)
    ctx.min_width = 120.7
    assert placeholder_size(ctx) == (120, 200)


def test_placeholders_with_none_or_zero_min_sizes():
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
    ctx.min_width = None
    ctx.min_height = None
    for html in (
        render_empty_molecule(ctx=ctx),
        render_invalid_molecule(ctx=ctx),
        render_exceeds_max_heavy_atoms(oechem.OEGraphMol(), ctx=ctx),
    ):
        assert _png_size(html) == (200, 200)
    with pytest.raises(ValueError, match="min_width"):
        ctx.min_width = 0


def test_png_rendered_at_device_pixel_ratio():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    html = oemol_to_html(mol, ctx=ctx)
    width_px, _ = _png_size(html)
    assert width_px == 2 * _css_width(html)


def test_svg_ignores_device_pixel_ratio():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    ctx = CNotebookContext(image_format="svg", device_pixel_ratio=2.0)
    html = oemol_to_html(mol, ctx=ctx)
    assert "<svg" in html


def test_html_wrapper_respects_max_dimensions():
    image = oedepict.OEImage(800, 600)
    ctx = CNotebookContext(auto_scale=True, width=800, height=600, max_width=300, max_height=250, device_pixel_ratio=1.0)
    html = oeimage_to_html(image, ctx=ctx)
    assert _css_width(html) == 300


def test_oeimage_to_html_uses_logical_size():
    image = oedepict.OEImage(400, 400)
    ctx = CNotebookContext(device_pixel_ratio=1.0)
    html = oeimage_to_html(image, ctx=ctx, logical_width=200, logical_height=200)
    assert _css_width(html) == 200
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py -k "placeholder or device_pixel_ratio or max_dimensions or logical_size"`
Expected: FAIL (`ImportError: cannot import name 'placeholder_size'`)

- [ ] **Step 3: Implement**

Add to `cnotebook/core/render.py`:

```python
def placeholder_size(ctx: CNotebookContext) -> tuple[int, int]:
    """Canvas size for placeholder images.

    :param ctx: Render context.
    :returns: ``(width, height)`` in pixels, each at least 1, defaulting to 200 when the
        context has no minimum.
    """
    width = int(ctx.min_width) if ctx.min_width else 200
    height = int(ctx.min_height) if ctx.min_height else 200
    return max(1, width), max(1, height)


def _render_display_image(disp: oedepict.OE2DMolDisplay, ctx: CNotebookContext) -> oedepict.OEImage:
    """Rasterise *disp*, oversampling PNG output by the context's device pixel ratio."""
    scale = ctx.device_pixel_ratio if ctx.image_format == "png" else 1.0
    image = oedepict.OEImage(
        max(1, int(disp.GetWidth() * scale)), max(1, int(disp.GetHeight() * scale))
    )
    oedepict.OERenderMolecule(image, disp)
    return image
```

- In `render_empty_molecule`, `render_invalid_molecule`, `_create_exceeds_heavy_atoms_image`, `render_exceeds_max_heavy_atoms`, the empty/invalid branches of `oemol_to_image`, and the apo branch of `oedu_to_image`: delete the `assert min_width is not None` / `assert min_height is not None` pairs and replace the `min_width = ctx.min_width` / `min_height = ctx.min_height` pairs with `min_width, min_height = placeholder_size(ctx)`.
- `Depiction.render_image`: `return _render_display_image(self.display, ctx)`. `Depiction.to_html`: `return oeimage_to_html(self.render_image(ctx), ctx=ctx, logical_width=self.display.GetWidth(), logical_height=self.display.GetHeight())`.
- `oedisp_to_html`: replace the first three statements (image creation, render, bytes) and the sizing block with `return oeimage_to_html(_render_display_image(disp, ctx), ctx=ctx, logical_width=disp.GetWidth(), logical_height=disp.GetHeight())`.
- `oeimage_to_html(image, *, ctx, logical_width=None, logical_height=None)`: compute `intrinsic_w, intrinsic_h = (logical_width or image.GetWidth()), (logical_height or image.GetHeight())`, keep the existing ctx-width/height branches, then clamp:

```python
    if ctx.max_width is not None and display_width > ctx.max_width:
        display_height = display_height * (ctx.max_width / display_width) if display_width else display_height
        display_width = ctx.max_width
    if ctx.max_height is not None and display_height > ctx.max_height:
        display_width = display_width * (ctx.max_height / display_height) if display_height else display_width
        display_height = ctx.max_height
```

- `oemol_to_html`: for a valid molecule within the heavy-atom limit return `make_depiction(mol, ctx=ctx).to_html(ctx)`; otherwise return `oeimage_to_html(oemol_to_image(mol, ctx=ctx), ctx=ctx)` (placeholders are not oversampled).

- [ ] **Step 4: Update the mocked tests**

In `tests/test_render.py` classes `TestOedispToHtml` and `TestOeimageToHtml`: construct every `CNotebookContext(...)` with `device_pixel_ratio=1.0` so the mocked `OEImage` call expectations remain the display size; in `TestOemolToHtml.test_oemol_to_html_delegates` patch `cnotebook.core.render.make_depiction` to return a `Depiction` whose `to_html` is a `MagicMock(return_value="<img>")` for a valid molecule, and assert the result is `"<img>"`.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py tests/test_pandas_ext.py tests/test_molgrid.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/core/render.py tests/test_render.py
git commit -m "feat: safe placeholder sizing, HiDPI PNG rasterisation, and max-size clamp"
```
### Task 5: Public headless rendering API

**Risk tier:** high — durable file-writing API (`save_image`) and the public rendering entry points other tooling will trust.

**Files:**
- Modify: `cnotebook/core/render.py`, `cnotebook/core/__init__.py`, `cnotebook/__init__.py` (exports)
- Test: `tests/test_render.py`

**Interfaces:**
- Produces: `render_molecule(mol, *, format="png", ctx=None, **options) -> bytes`, `render_display(disp, *, format="png", ctx=None) -> bytes`, `render_design_unit(du, *, format="png", ctx=None, **options) -> bytes`, `save_image(obj, path, *, format=None, ctx=None, **options) -> pathlib.Path`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_render.py`)

```python
from pathlib import Path

from cnotebook.core.render import render_display, render_molecule, save_image


def _phenol():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    return mol


def test_render_molecule_png_and_svg_bytes():
    png = render_molecule(_phenol())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    svg = render_molecule(_phenol(), format="svg")
    assert b"<svg" in svg


def test_render_molecule_options_do_not_touch_global_context():
    from cnotebook.core.context import cnotebook_context

    before = cnotebook_context.get().width
    render_molecule(_phenol(), width=123, height=99)
    assert cnotebook_context.get().width == before


def test_render_molecule_rejects_bad_format_and_option():
    with pytest.raises(ValueError, match="format"):
        render_molecule(_phenol(), format="gif")
    with pytest.raises(TypeError, match="no_such"):
        render_molecule(_phenol(), no_such=1)


def test_render_display_bytes():
    dep = make_depiction(_phenol(), ctx=CNotebookContext())
    assert render_display(dep.display, format="svg").startswith(b"<?xml") or b"<svg" in render_display(dep.display, format="svg")


def test_save_image_infers_format_from_suffix(tmp_path: Path):
    out = save_image(_phenol(), tmp_path / "phenol.svg")
    assert out.exists() and b"<svg" in out.read_bytes()
    out_png = save_image(_phenol(), tmp_path / "phenol.png")
    assert out_png.read_bytes()[:4] == b"\x89PNG"
    with pytest.raises(ValueError, match="format"):
        save_image(_phenol(), tmp_path / "phenol.bmp")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py -k "render_molecule or render_display or save_image"`
Expected: FAIL (`ImportError`)

- [ ] **Step 3: Implement** (append to `cnotebook/core/render.py`)

```python
import os
from pathlib import Path

from cnotebook.core.context import cnotebook_context
from cnotebook.core.vocabulary import IMAGE_FORMATS


def _check_format(fmt: str) -> None:
    if fmt not in IMAGE_FORMATS:
        raise ValueError(f"format must be one of {IMAGE_FORMATS} (got {fmt!r})")


def _options_context(ctx: CNotebookContext | None, fmt: str, options: dict[str, Any]) -> CNotebookContext:
    """Copy *ctx* (or the global context), apply *options* and *fmt*."""
    resolved = (ctx if ctx is not None else cnotebook_context.get()).copy()
    for name, value in options.items():
        if not isinstance(getattr(CNotebookContext, name, None), property):
            raise TypeError(f"Unknown render option {name!r}")
        setattr(resolved, name, value)
    resolved.image_format = fmt
    return resolved


def render_molecule(
    mol: oechem.OEMolBase, *, format: str = "png", ctx: CNotebookContext | None = None, **options: Any
) -> bytes:
    """Render a molecule to image bytes without touching the notebook display machinery.

    :param mol: Molecule (not modified).
    :param format: ``"png"`` or ``"svg"``.
    :param ctx: Base render context; the global context when ``None``.
    :param options: Context attributes applied on a copy of the base context.
    :returns: Encoded image bytes.
    :raises ValueError: If *format* is not supported.
    :raises TypeError: If an option name is not a context attribute.
    """
    _check_format(format)
    resolved = _options_context(ctx, format, options)
    if mol.IsValid() and (
        resolved.max_heavy_atoms is None
        or oechem.OECount(mol, oechem.OEIsHeavy()) <= resolved.max_heavy_atoms
    ):
        image = make_depiction(mol, ctx=resolved).render_image(resolved)
    else:
        image = oemol_to_image(mol, ctx=resolved)
    return bytes(oedepict.OEWriteImageToString(format, image))


def render_display(
    disp: oedepict.OE2DMolDisplay, *, format: str = "png", ctx: CNotebookContext | None = None
) -> bytes:
    """Render an existing display object to image bytes.

    :param disp: Display to render.
    :param format: ``"png"`` or ``"svg"``.
    :param ctx: Render context used for oversampling; the global context when ``None``.
    :returns: Encoded image bytes.
    """
    _check_format(format)
    resolved = _options_context(ctx, format, {})
    return bytes(oedepict.OEWriteImageToString(format, _render_display_image(disp, resolved)))


def render_design_unit(
    du: oechem.OEDesignUnit, *, format: str = "png", ctx: CNotebookContext | None = None, **options: Any
) -> bytes:
    """Render a design unit's ligand (or the apo placeholder) to image bytes.

    :param du: Design unit.
    :param format: ``"png"`` or ``"svg"``.
    :param ctx: Base render context.
    :param options: Context attributes applied on a copy.
    :returns: Encoded image bytes.
    """
    _check_format(format)
    resolved = _options_context(ctx, format, options)
    return bytes(oedepict.OEWriteImageToString(format, oedu_to_image(du, ctx=resolved)))


def save_image(
    obj: Any, path: str | os.PathLike[str], *, format: str | None = None,
    ctx: CNotebookContext | None = None, **options: Any,
) -> Path:
    """Write a molecule, display or design unit image to *path*.

    :param obj: ``OEMolBase``, ``OE2DMolDisplay`` or ``OEDesignUnit``.
    :param path: Destination; the suffix selects the format when *format* is ``None``.
    :param format: Explicit image format.
    :param ctx: Base render context.
    :param options: Context attributes applied on a copy for molecules and design units; a prepared ``OE2DMolDisplay`` carries its own settings and ignores them.
    :returns: The written path.
    :raises ValueError: If the format cannot be determined or is unsupported.
    :raises TypeError: If *obj* is not a renderable type.
    """
    target = Path(path)
    fmt = format or target.suffix.lstrip(".").lower()
    _check_format(fmt)
    if isinstance(obj, oedepict.OE2DMolDisplay):
        data = render_display(obj, format=fmt, ctx=ctx)
    elif isinstance(obj, oechem.OEDesignUnit):
        data = render_design_unit(obj, format=fmt, ctx=ctx, **options)
    elif isinstance(obj, oechem.OEMolBase):
        data = render_molecule(obj, format=fmt, ctx=ctx, **options)
    else:
        raise TypeError(f"Cannot render object of type {type(obj).__name__}")
    target.write_bytes(data)
    return target
```

Add `render_molecule`, `render_display`, `render_design_unit`, `save_image`, `Depiction`, `make_depiction`, `prepare_depiction_copy` to the imports and `__all__` of `cnotebook/core/__init__.py`, and add `from .core.render import render_molecule as render_molecule, render_display as render_display, render_design_unit as render_design_unit, save_image as save_image` to `cnotebook/__init__.py` next to the `highlight_smarts` import.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_render.py tests/test_core_imports.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/core/render.py cnotebook/core/__init__.py cnotebook/__init__.py tests/test_render.py
git commit -m "feat: public render_molecule, render_display, render_design_unit and save_image"
```

### Task 6: Safe aligners and report dataclasses

**Risk tier:** high — the current MCS path kills the kernel; the change must be exercised on real molecules.

**Files:**
- Create: `cnotebook/core/columnops.py` (dataclasses only in this task)
- Modify: `cnotebook/core/align.py`
- Test: `tests/test_align.py`

**Interfaces:**
- Produces: `cnotebook.core.columnops.AlignmentReport(total, aligned, skipped_none, skipped_invalid, failed)`, `SimilarityResult(tanimotos, reference, target)`; aligners that copy references, skip `None`/invalid, forward kwargs; `OEMCSSearchAligner.validate` never calls `SingleMatch`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_align.py`)

```python
import pytest
from openeye import oechem, oedepict

from cnotebook.core.align import OEMCSSearchAligner, OESubSearchAligner, create_aligner
from cnotebook.core.columnops import AlignmentReport, SimilarityResult


def _mol(smiles):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    return mol


def test_mcss_aligner_aligns_real_molecules_without_single_match():
    ref = _mol("c1ccccc1O")
    target = _mol("c1ccccc1OC")
    aligner = create_aligner(ref, method="mcss")
    assert aligner(target) is True
    assert target.GetDimension() == 2


def test_smarts_aligner_aligns():
    target = _mol("c1ccccc1O")
    aligner = create_aligner("c1ccccc1")
    assert aligner.ss.GetPattern().GetDimension() == 2
    assert aligner(target) is True
    assert target.GetDimension() == 2


def test_subsearch_object_reference_gets_coordinates():
    ss = oechem.OESubSearch("c1ccccc1")
    aligner = OESubSearchAligner(ss)
    assert aligner.ss.GetPattern().GetDimension() == 2
    assert aligner(_mol("c1ccccc1N")) is True


def test_aligner_does_not_mutate_reference():
    ref = _mol("c1ccccc1O")
    assert ref.GetDimension() == 0
    create_aligner(ref, method="substructure")(_mol("c1ccccc1OC"))
    OEMCSSearchAligner(ref)(_mol("c1ccccc1OC"))
    create_aligner(ref)(_mol("c1ccccc1OC"))
    assert ref.GetDimension() == 0


def test_aligner_handles_none_and_invalid():
    aligner = create_aligner(_mol("c1ccccc1O"))
    assert aligner(None) is False
    assert aligner(oechem.OEGraphMol()) is False


def test_create_aligner_forwards_kwargs():
    fp = create_aligner(_mol("c1ccccc1O"), method="fp", threshold=0.9)
    assert fp.threshold == 0.9
    mcs = create_aligner(_mol("c1ccccc1O"), method="mcss", min_atoms=4)
    assert mcs.mcss.GetMinAtoms() == 4


def test_report_dataclasses():
    report = AlignmentReport(total=3, aligned=1, skipped_none=1, skipped_invalid=0, failed=[2])
    assert report.failed == [2]
    result = SimilarityResult(tanimotos=[1.0, None], reference=[None, None], target=[None, None])
    assert result.tanimotos[1] is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_align.py -k "real_molecules or smarts_aligner_aligns or subsearch_object or not_mutate_reference or none_and_invalid or forwards_kwargs or report_dataclasses"`
Expected: FAIL (`ModuleNotFoundError: cnotebook.core.columnops`); do not be surprised if the MCS test aborts the process before the fix, that is the defect.

- [ ] **Step 3: Create `cnotebook/core/columnops.py`**

```python
"""Backend-neutral column operations shared by the pandas and polars adapters.

This module starts with the report dataclasses; Task 11 adds the operations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cnotebook.core.render import Depiction


@dataclass
class AlignmentReport:
    """Outcome of aligning one column of molecules.

    :param total: Number of rows visited.
    :param aligned: Rows whose copy was aligned.
    :param skipped_none: Rows holding ``None``.
    :param skipped_invalid: Rows holding invalid molecules.
    :param failed: Row positions where the aligner returned ``False``.
    """

    total: int = 0
    aligned: int = 0
    skipped_none: int = 0
    skipped_invalid: int = 0
    failed: list[int] = field(default_factory=list)


@dataclass
class SimilarityResult:
    """Outcome of a fingerprint-similarity computation over one column.

    :param tanimotos: Tanimoto per row, ``None`` for skipped rows.
    :param reference: Reference depictions per row, ``None`` for skipped rows.
    :param target: Target depictions per row, ``None`` for skipped rows.
    """

    tanimotos: list[float | None]
    reference: list["Depiction | None"]
    target: list["Depiction | None"]
```

- [ ] **Step 4: Fix `cnotebook/core/align.py`**

- `Aligner.__call__`: at the top add

```python
        if mol_or_disp is None:
            return False
        mol = mol_or_disp if isinstance(mol_or_disp, oechem.OEMolBase) else mol_or_disp.GetMolecule()
        if mol is None or not mol.IsValid():
            log.debug("Aligner skipped a None or invalid molecule")
            return False
```
  and remove the later `mol = ...` line.

- `OESubSearchAligner.__init__`: after `self.ss = oechem.OESubSearch(ref)` in the first branch add `oedepict.OEPrepareDepiction(self.ss.GetPattern())`; in the `OESubSearch` case copy it unconditionally (`self.ss = oechem.OESubSearch(ref)`, so the caller's object is never mutated), then prepare the pattern. In the molecule branch keep the copy (`oechem.OEGraphMol(ref)`).
- `OESubSearchAligner.validate`: prefix with `if self.ss.GetPattern().GetDimension() != 2: return False`.
- `OEMCSSearchAligner.validate`: replace the body with `return next(iter(self.mcss.Match(mol, True)), None) is not None`.
- `OEMCSSearchAligner.__init__`: `self.refmol = oechem.OEGraphMol(ref)` (already a copy via `CreateCopy`; keep) and apply `min_atoms` also in the `OEMCSSearch` branch (`self.mcss.SetMinAtoms(min_atoms)` after the copy).
- `OEFingerprintAligner.__init__`: already copies the reference; no change.
- `create_aligner`: pass `**kwargs` in every constructor call (already done) and accept `method="fp"`/`"fingerprint"` for molecule references (already handled).

- [ ] **Step 5: Update existing tests that patch `SingleMatch` on the MCS aligner**

In `tests/test_align.py`, find tests that patch or assert `mcss.SingleMatch` (search for `SingleMatch`) and change them to patch `Match` returning an iterator (`iter([object()])` for a match, `iter([])` for none).

- [ ] **Step 6: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_align.py tests/test_pandas_ext.py tests/test_polars_ext.py`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add cnotebook/core/align.py cnotebook/core/columnops.py tests/test_align.py
git commit -m "fix: aligners avoid the MCS fatal stub, prepare SMARTS patterns, and never mutate references"
```

### Task 7: Multi-record SMILES loading and 3D generation for sub-3D molecules

**Risk tier:** standard — multi-file change across io, convert and the C3D builder.

**Files:**
- Modify: `cnotebook/core/io.py:83-87`, `cnotebook/core/convert.py:24-41,63-108,322-355`, `cnotebook/c3d/c3d.py:113-131,209-235`
- Test: `tests/test_core_io.py`, `tests/test_c3d_convert.py`, `tests/test_c3d.py`

**Interfaces:**
- Produces: `MoleculeData.frames: bool = False`; `convert_molecule(mol, name=None, disabled=False, *, generate_3d=True)`; `C3D.add_molecule(mol, name=None, disabled=False, *, generate_3d=True)`; `C3D.add_molecules(mols, prefix=None, enable="first", *, generate_3d=True)`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_core_io.py`:

```python
import pytest

from cnotebook.core.io import MoleculeParseError, load_molecules


def test_load_molecules_smiles_multi_record():
    mols = load_molecules("CCO ethanol\n\nc1ccccc1 benzene\n", "smiles")
    assert [m.GetTitle() for m in mols] == ["ethanol", "benzene"]


def test_load_molecules_smiles_reports_bad_line():
    with pytest.raises(MoleculeParseError, match="line 2"):
        load_molecules("CCO\nnot_a_smiles(\n", "smiles")
```

Append to `tests/test_c3d_convert.py`:

```python
import warnings

from openeye import oechem

from cnotebook.core.convert import convert_molecule
from cnotebook.core.errors import CNotebookWarning


def _two_d_molecule():
    ifs = oechem.oemolistream("examples/assets/two_series.sdf")
    mol = oechem.OEGraphMol()
    assert oechem.OEReadMolecule(ifs, mol)
    ifs.close()
    assert mol.GetDimension() == 2
    return mol


def _has_nonzero_z(sdf: str) -> bool:
    for line in sdf.splitlines()[4:]:
        parts = line.split()
        if len(parts) >= 4 and parts[3].isalpha():
            if abs(float(parts[2])) > 1e-6:
                return True
    return False


def test_2d_molecule_gets_3d_coordinates():
    mol = _two_d_molecule()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        data = convert_molecule(mol)
    assert any(issubclass(w.category, CNotebookWarning) for w in caught)
    assert _has_nonzero_z(data.data)
    assert mol.GetDimension() == 2


def test_generate_3d_false_keeps_2d():
    mol = _two_d_molecule()
    data = convert_molecule(mol, generate_3d=False)
    assert not _has_nonzero_z(data.data)
    assert data.frames is False
```

Append to `tests/test_c3d.py`:

```python
def test_add_molecule_generate_3d_flag(monkeypatch):
    from cnotebook.c3d import C3D
    import cnotebook.c3d.c3d as c3d_module

    seen = {}

    def fake_convert(mol, name=None, disabled=False, *, generate_3d=True):
        seen["generate_3d"] = generate_3d
        from cnotebook.core.convert import MoleculeData
        return MoleculeData(name="x", data="", format="sdf", source_type="molecule")

    monkeypatch.setattr(c3d_module, "convert_molecule", fake_convert)
    C3D().add_molecule(oechem.OEGraphMol(), generate_3d=False)
    assert seen["generate_3d"] is False
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_io.py tests/test_c3d_convert.py tests/test_c3d.py -k "multi_record or bad_line or 3d_coordinates or keeps_2d or generate_3d_flag"`
Expected: FAIL

- [ ] **Step 3: Implement**

`cnotebook/core/io.py`, SMILES branch:

```python
    if format == "smiles":
        mols: list[oechem.OEGraphMol] = []
        for number, line in enumerate(str(decoded).splitlines(), start=1):
            if not line.strip():
                continue
            mol = oechem.OEGraphMol()
            if not oechem.OESmilesToMol(mol, line.strip()):
                raise MoleculeParseError(f"Could not parse SMILES on line {number}.", format)
            mols.append(mol)
        if not mols:
            raise MoleculeParseError("No molecules found in smiles input.", format)
        return mols
```

`cnotebook/core/convert.py`: add `frames: bool = False` to `MoleculeData`; change `_ensure_3d_coords(mol)` to `_ensure_3d_coords(mol, *, generate_3d=True)` with the guard `if mol.GetDimension() >= 3 or not generate_3d: return mol` (replacing `>= 2`); `convert_molecule(mol, name=None, disabled=False, *, generate_3d=True)` passes `generate_3d` through and documents it (`:param generate_3d: Generate 3D coordinates with Omega when the molecule has fewer than three dimensions; pass False to send the coordinates as they are.`).

`cnotebook/c3d/c3d.py`: `add_molecule(self, mol, name=None, disabled=False, *, generate_3d=True)` forwards `generate_3d=generate_3d`; `add_molecules(self, mols, prefix=None, enable="first", *, generate_3d=True)` forwards it to each `add_molecule` call.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_io.py tests/test_c3d_convert.py tests/test_c3d.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/core/io.py cnotebook/core/convert.py cnotebook/c3d/c3d.py tests/test_core_io.py tests/test_c3d_convert.py tests/test_c3d.py
git commit -m "fix: parse every SMILES record and generate 3D coordinates for 2D input"
```

### Task 8: Configuration module and column-honouring display()

**Risk tier:** standard — new module wired into import and into `display()`.

**Files:**
- Create: `cnotebook/config.py`
- Modify: `cnotebook/__init__.py` (`display()` at 386-458; config load at import)
- Test: `tests/test_config.py` (new), `tests/test_init.py`

**Interfaces:**
- Produces: `cnotebook.config.UNSET`, `Config` dataclass (`render: dict`, `display_mode: str`, `c3d: dict`, `molgrid: dict`), `load_config(path: Path | None = None) -> Config`, `get_config() -> Config`, `configure(*, display_mode=None, c3d=None, molgrid=None, **render_options) -> None`, `resolve(section: str, key: str, explicit) -> Any`, `DEFAULTS` mapping; `cnotebook.display(obj, ctx=None, *, static=None)`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_config.py`:

```python
import importlib
import warnings

import pytest

from cnotebook.core.errors import CNotebookWarning


@pytest.fixture()
def fresh_config(monkeypatch, tmp_path):
    import cnotebook.config as config

    monkeypatch.delenv("CNOTEBOOK_CONFIG", raising=False)
    monkeypatch.delenv("CNOTEBOOK_DISPLAY_MODE", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(config, "_CONFIG", None)
    yield config
    monkeypatch.setattr(config, "_CONFIG", None)


def test_defaults_without_file(fresh_config):
    cfg = fresh_config.get_config()
    assert cfg.display_mode == "widget"
    assert cfg.c3d["width"] == 800
    assert cfg.molgrid["n_items_per_page"] == 24


def test_env_var_file_is_loaded(fresh_config, tmp_path, monkeypatch):
    path = tmp_path / "cn.toml"
    path.write_text('[display]\nmode = "static"\n[c3d]\nwidth = 640\n[molgrid]\nimage_format = "png"\n[render]\nimage_format = "svg"\n')
    monkeypatch.setenv("CNOTEBOOK_CONFIG", str(path))
    cfg = fresh_config.load_config()
    assert cfg.display_mode == "static"
    assert cfg.c3d["width"] == 640
    assert cfg.molgrid["image_format"] == "png"
    assert cfg.render["image_format"] == "svg"


def test_xdg_file_is_discovered(fresh_config, tmp_path):
    xdg = tmp_path / "xdg" / "cnotebook"
    xdg.mkdir(parents=True)
    (xdg / "config.toml").write_text('[molgrid]\nn_items_per_page = 12\n')
    assert fresh_config.load_config().molgrid["n_items_per_page"] == 12


def test_malformed_file_warns_and_uses_defaults(fresh_config, tmp_path, monkeypatch):
    path = tmp_path / "bad.toml"
    path.write_text("[display\nmode = ")
    monkeypatch.setenv("CNOTEBOOK_CONFIG", str(path))
    with pytest.warns(CNotebookWarning, match="bad.toml"):
        cfg = fresh_config.load_config()
    assert cfg.display_mode == "widget"


def test_unknown_and_invalid_keys_warn(fresh_config, tmp_path, monkeypatch):
    path = tmp_path / "cn.toml"
    path.write_text('[display]\nmode = "sideways"\n[c3d]\nbogus = 1\nwidth = "wide"\n')
    monkeypatch.setenv("CNOTEBOOK_CONFIG", str(path))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cfg = fresh_config.load_config()
    messages = " ".join(str(w.message) for w in caught if issubclass(w.category, CNotebookWarning))
    assert "sideways" in messages and "bogus" in messages and "wide" in messages
    assert cfg.display_mode == "widget" and cfg.c3d["width"] == 800


def test_display_mode_env_override(fresh_config, monkeypatch, tmp_path):
    monkeypatch.setenv("CNOTEBOOK_DISPLAY_MODE", "static")
    assert fresh_config.load_config().display_mode == "static"
    path = tmp_path / "cn.toml"
    path.write_text('[display]\nmode = "static"\n')
    monkeypatch.setenv("CNOTEBOOK_CONFIG", str(path))
    monkeypatch.setenv("CNOTEBOOK_DISPLAY_MODE", "nope")
    with pytest.warns(CNotebookWarning, match="nope"):
        assert fresh_config.load_config().display_mode == "widget"


def test_configure_and_resolve_precedence(fresh_config):
    fresh_config.get_config()
    assert fresh_config.resolve("c3d", "width", fresh_config.UNSET) == 800
    fresh_config.configure(display_mode="static", c3d={"width": 500}, molgrid={"theme": "dark"}, image_format="svg")
    assert fresh_config.get_config().display_mode == "static"
    assert fresh_config.resolve("c3d", "width", fresh_config.UNSET) == 500
    assert fresh_config.resolve("c3d", "width", 320) == 320
    assert fresh_config.resolve("molgrid", "theme", fresh_config.UNSET) == "dark"
    from cnotebook.core.context import cnotebook_context

    assert cnotebook_context.get().image_format == "svg"
    with pytest.raises(ValueError):
        fresh_config.configure(display_mode="sideways")
    with pytest.raises(KeyError):
        fresh_config.resolve("c3d", "bogus", fresh_config.UNSET)
```

Append to `tests/test_init.py`:

```python
def test_display_honours_column_contexts():
    pd = pytest.importorskip("pandas")
    oepd = pytest.importorskip("oepandas")
    import cnotebook
    from cnotebook.core.context import get_series_context

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    df = pd.DataFrame({"mol": pd.Series([mol], dtype=oepd.MoleculeDtype())})
    calls = []
    get_series_context(df["mol"].array.metadata, save=True).add_callback(lambda disp: calls.append(1))
    with patch("cnotebook._display_html", side_effect=lambda html, env: html):
        cnotebook.display(df)
    assert calls == [1]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_config.py tests/test_init.py -k "config or honours_column"`
Expected: FAIL (`ModuleNotFoundError: cnotebook.config`)

- [ ] **Step 3: Create `cnotebook/config.py`**

```python
"""Configuration defaults for cnotebook: TOML file, environment, and ``configure()``."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cnotebook.core.context import CNotebookContext, cnotebook_context
from cnotebook.core.errors import warn
from cnotebook.core.vocabulary import IMAGE_FORMATS

UNSET: Any = object()
"""Sentinel default for constructor parameters that resolve through :func:`resolve`."""

_THEMES = ("auto", "light", "dark")
_DISPLAY_MODES = ("widget", "static")

# section -> key -> (default, validator returning True when acceptable)
DEFAULTS: dict[str, dict[str, tuple[Any, Any]]] = {
    "display": {"mode": ("widget", lambda v: v in _DISPLAY_MODES)},
    "c3d": {
        "width": (800, lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0),
        "height": (None, lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v > 0)),
        "theme": ("auto", lambda v: v in _THEMES),
    },
    "molgrid": {
        "n_items_per_page": (24, lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0),
        "image_format": ("svg", lambda v: v in IMAGE_FORMATS),
        "theme": ("auto", lambda v: v in _THEMES),
        "width": (260, lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0),
        "height": (240, lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0),
    },
}


@dataclass
class Config:
    """Effective configuration.

    :param render: ``CNotebookContext`` options applied to the global context.
    :param display_mode: ``"widget"`` or ``"static"``.
    :param c3d: C3D constructor defaults.
    :param molgrid: MolGrid constructor defaults.
    """

    render: dict[str, Any] = field(default_factory=dict)
    display_mode: str = "widget"
    c3d: dict[str, Any] = field(default_factory=dict)
    molgrid: dict[str, Any] = field(default_factory=dict)


_CONFIG: Config | None = None


def _config_path() -> Path | None:
    explicit = os.environ.get("CNOTEBOOK_CONFIG")
    if explicit:
        return Path(explicit).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME")
    root = Path(base).expanduser() if base else Path.home() / ".config"
    candidate = root / "cnotebook" / "config.toml"
    return candidate if candidate.exists() else None


def _section(raw: dict[str, Any], name: str, source: str) -> dict[str, Any]:
    """Validate one section against ``DEFAULTS`` and return accepted values."""
    accepted: dict[str, Any] = {}
    for key, value in raw.items():
        spec = DEFAULTS[name].get(key)
        if spec is None:
            warn(f"{source}: unknown key '{name}.{key}' ignored")
            continue
        default, valid = spec
        if not valid(value):
            warn(f"{source}: invalid value {value!r} for '{name}.{key}', using {default!r}")
            continue
        accepted[key] = value
    return accepted


def _render_section(raw: dict[str, Any], source: str) -> dict[str, Any]:
    accepted: dict[str, Any] = {}
    probe = CNotebookContext()
    for key, value in raw.items():
        if not isinstance(getattr(CNotebookContext, key, None), property):
            warn(f"{source}: unknown key 'render.{key}' ignored")
            continue
        try:
            setattr(probe, key, value)
        except (ValueError, TypeError) as exc:
            warn(f"{source}: invalid value {value!r} for 'render.{key}' ({exc})")
            continue
        accepted[key] = value
    return accepted


def load_config(path: Path | None = None) -> Config:
    """Load configuration from *path*, the discovered file, and the environment.

    :param path: Explicit TOML file; discovery applies when ``None``.
    :returns: The loaded :class:`Config`, also stored as the effective configuration.
    """
    global _CONFIG
    cfg = Config(
        display_mode=DEFAULTS["display"]["mode"][0],
        c3d={k: v[0] for k, v in DEFAULTS["c3d"].items()},
        molgrid={k: v[0] for k, v in DEFAULTS["molgrid"].items()},
    )
    target = path if path is not None else _config_path()
    if target is not None:
        source = str(target)
        try:
            raw = tomllib.loads(target.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            warn(f"Could not read cnotebook config {source}: {exc}")
            raw = {}
        for name in raw:
            if name not in ("display", "render", "c3d", "molgrid"):
                warn(f"{source}: unknown section '{name}' ignored")
        display = _section(raw.get("display", {}), "display", source)
        if "mode" in display:
            cfg.display_mode = display["mode"]
        cfg.c3d.update(_section(raw.get("c3d", {}), "c3d", source))
        cfg.molgrid.update(_section(raw.get("molgrid", {}), "molgrid", source))
        cfg.render = _render_section(raw.get("render", {}), source)
    env_mode = os.environ.get("CNOTEBOOK_DISPLAY_MODE")
    if env_mode:
        if env_mode in _DISPLAY_MODES:
            cfg.display_mode = env_mode
        else:
            warn(f"CNOTEBOOK_DISPLAY_MODE={env_mode!r} is not one of {_DISPLAY_MODES}; using 'widget'")
            cfg.display_mode = "widget"
    _CONFIG = cfg
    return cfg


def get_config() -> Config:
    """Return the effective configuration, loading it on first use."""
    if _CONFIG is None:
        return load_config()
    return _CONFIG


def apply_render_defaults(cfg: Config | None = None) -> None:
    """Apply ``cfg.render`` to the global context (called once at import)."""
    cfg = cfg or get_config()
    ctx = cnotebook_context.get()
    for key, value in cfg.render.items():
        setattr(ctx, key, value)


def configure(
    *,
    display_mode: str | None = None,
    c3d: dict[str, Any] | None = None,
    molgrid: dict[str, Any] | None = None,
    **render_options: Any,
) -> None:
    """Change defaults at runtime; affects objects created afterwards.

    :param display_mode: ``"widget"`` or ``"static"``.
    :param c3d: C3D defaults (``width``, ``height``, ``theme``).
    :param molgrid: MolGrid defaults (``n_items_per_page``, ``image_format``, ``theme``, ``width``, ``height``).
    :param render_options: Global context options applied immediately.
    :raises ValueError: If a value is not acceptable.
    :raises KeyError: If a key is unknown.
    """
    cfg = get_config()
    if display_mode is not None:
        if display_mode not in _DISPLAY_MODES:
            raise ValueError(f"display_mode must be one of {_DISPLAY_MODES} (got {display_mode!r})")
        cfg.display_mode = display_mode
    for name, values in (("c3d", c3d), ("molgrid", molgrid)):
        for key, value in (values or {}).items():
            if key not in DEFAULTS[name]:
                raise KeyError(f"Unknown {name} option {key!r}")
            if not DEFAULTS[name][key][1](value):
                raise ValueError(f"Invalid value {value!r} for {name}.{key}")
            getattr(cfg, name)[key] = value
    ctx = cnotebook_context.get()
    for key, value in render_options.items():
        if not isinstance(getattr(CNotebookContext, key, None), property):
            raise KeyError(f"Unknown render option {key!r}")
        setattr(ctx, key, value)
        cfg.render[key] = value


def resolve(section: str, key: str, explicit: Any) -> Any:
    """Resolve a constructor parameter: explicit value, else configured value, else default.

    :param section: ``"c3d"``, ``"molgrid"`` or ``"display"``.
    :param key: Option name within the section.
    :param explicit: The constructor argument; :data:`UNSET` means not given.
    :returns: The resolved value.
    :raises KeyError: If the key is unknown.
    """
    if key not in DEFAULTS[section]:
        raise KeyError(f"Unknown {section} option {key!r}")
    if explicit is not UNSET:
        return explicit
    cfg = get_config()
    if section == "display":
        return cfg.display_mode
    return getattr(cfg, section).get(key, DEFAULTS[section][key][0])
```

- [ ] **Step 4: Wire the config into `cnotebook/__init__.py` and fix `display()`**

After the logging setup add:

```python
from . import config as config
from .config import configure as configure, get_config as get_config

config.apply_render_defaults()
```

Rewrite `display`:

```python
def display(obj, ctx: CNotebookContext | None = None, *, static: bool | None = None):
    """Display a chemistry object or frame in the current notebook environment.

    :param obj: ``OEMolBase``, ``OE2DMolDisplay``, ``OEDesignUnit``, ``OEImage``, a pandas or
        polars ``DataFrame``, or a C3D / MolGrid instance.
    :param ctx: Render context for bare objects. For frames ``None`` means "honour the
        per-column contexts"; an explicit context overrides every column.
    :param static: For C3D and MolGrid, force static (``True``) or widget (``False``) output.
    :returns: A displayable object appropriate for the environment.
    :raises TypeError: If the object type is not supported.
    """
    from .core.render import oedisp_to_html, oedu_to_html, oeimage_to_html, oemol_to_html

    env = get_env()
    if hasattr(obj, "display") and type(obj).__name__ in ("C3D", "MolGrid"):
        return obj.display(static=static)
    render_ctx = ctx if ctx is not None else cnotebook_context.get()
    if isinstance(obj, oechem.OEMolBase):
        return _display_html(oemol_to_html(obj, ctx=render_ctx), env)
    if isinstance(obj, oedepict.OE2DMolDisplay):
        return _display_html(oedisp_to_html(obj, ctx=render_ctx), env)
    if isinstance(obj, oechem.OEDesignUnit):
        return _display_html(oedu_to_html(obj, ctx=render_ctx), env)
    if isinstance(obj, oedepict.OEImage):
        return _display_html(oeimage_to_html(obj, ctx=render_ctx), env)
    if env.pandas_available:
        import pandas as pd
        if isinstance(obj, pd.DataFrame):
            from .pandas_ext import render_dataframe as _render_dataframe
            return _display_html(_render_dataframe(obj, ctx=ctx), env)
    if env.polars_available:
        import polars as pl
        if isinstance(obj, pl.DataFrame):
            from .polars_ext import render_polars_dataframe as _render_polars_dataframe
            return _display_html(_render_polars_dataframe(obj, ctx=ctx), env)
    raise TypeError(f"Cannot display object of type {type(obj).__name__}")
```

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_config.py tests/test_init.py`
Expected: PASS (`TestDisplayFunction.test_display_pandas_dataframe` asserts the render call; update its expected keyword to `ctx=None`).

- [ ] **Step 6: Commit**

```bash
git add cnotebook/config.py cnotebook/__init__.py tests/test_config.py tests/test_init.py
git commit -m "feat: configuration file and configure(), display() honours column contexts"
```

---

## Part B: DataFrame layer

### Task 9: Shared cell formatters

**Risk tier:** standard — new core module every adapter will depend on.

**Files:**
- Create: `cnotebook/core/formatters.py`
- Modify: `cnotebook/core/__init__.py` (export)
- Test: `tests/test_core_formatters.py` (new)

**Interfaces:**
- Consumes: `make_depiction`, `_render_display_image`, `oeimage_to_html`, `oedu_to_image`, `oemol_to_image`, placeholder renderers from Task 3-5.
- Produces: `molecule_cell_html(value, ctx) -> str`, `display_cell_html(value, ctx) -> str`, `design_unit_cell_html(value, ctx) -> str`, `molecule_cell_image(value, ctx) -> OEImage | None`, `display_cell_image(value, ctx) -> OEImage | None`, `design_unit_cell_image(value, ctx) -> OEImage | None`. Image results carry `image._cnotebook_logical_size = (width, height)` so a HiDPI raster can be displayed at its logical size.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_core_formatters.py`:

```python
import os

import pytest
from openeye import oechem, oedepict

from cnotebook.core.context import CNotebookContext
from cnotebook.core.formatters import (
    design_unit_cell_html,
    display_cell_html,
    display_cell_image,
    molecule_cell_html,
    molecule_cell_image,
)
from cnotebook.core.render import make_depiction

_DU_PATH = os.path.join("examples", "assets", "spruce_9Q03_ABC__DU__A1CM7_C-502.oedu")


def _mol(smiles="c1ccccc1O"):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    return mol


def test_molecule_cell_html_handles_none_and_non_molecules():
    ctx = CNotebookContext()
    assert molecule_cell_html(None, ctx) == ""
    assert molecule_cell_html("a<b&c", ctx) == "a&lt;b&amp;c"


def test_molecule_cell_html_placeholders():
    ctx = CNotebookContext(image_format="svg")
    assert "Empty Molecule" in molecule_cell_html(oechem.OEGraphMol(), ctx)
    big = _mol("C" * 120)
    ctx.max_heavy_atoms = 10
    assert "Exceeds Max Heavy Atoms" in molecule_cell_html(big, ctx)


def test_molecule_cell_html_applies_callbacks_on_a_copy():
    ctx = CNotebookContext(image_format="svg")
    seen = []
    ctx.add_callback(lambda disp: seen.append(disp.GetMolecule().NumAtoms()))
    mol = _mol()
    html = molecule_cell_html(mol, ctx)
    assert "<svg" in html
    assert seen == [mol.NumAtoms()]
    assert mol.GetDimension() == 0


def test_display_cell_html_copies_display():
    ctx = CNotebookContext(image_format="svg")
    dep = make_depiction(_mol(), ctx=ctx)
    touched = []
    ctx.add_callback(lambda disp: touched.append(disp))
    html = display_cell_html(dep.display, ctx)
    assert "<svg" in html
    assert touched and touched[0] is not dep.display
    assert display_cell_html(None, ctx) == ""
    assert display_cell_html("x<y", ctx) == "x&lt;y"


def test_molecule_cell_image_logical_size():
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    image = molecule_cell_image(_mol(), ctx)
    width, height = image._cnotebook_logical_size
    assert image.GetWidth() == 2 * width and image.GetHeight() == 2 * height
    assert molecule_cell_image(None, ctx) is None


def test_display_cell_image_returns_image():
    ctx = CNotebookContext()
    dep = make_depiction(_mol(), ctx=ctx)
    assert display_cell_image(dep.display, ctx).GetWidth() > 0


@pytest.mark.skipif(not os.path.exists(_DU_PATH), reason="design unit asset missing")
def test_design_unit_cell_html():
    du = oechem.OEDesignUnit()
    assert oechem.OEReadDesignUnit(_DU_PATH, du)
    html = design_unit_cell_html(du, CNotebookContext(image_format="svg"))
    assert "<svg" in html
    assert design_unit_cell_html(None, CNotebookContext()) == ""
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_formatters.py`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Create `cnotebook/core/formatters.py`**

```python
"""Cell formatters shared by the pandas, polars and marimo adapters.

Every function is pure with respect to its inputs: molecules are depicted on
copies and displays are copied before callbacks run.
"""

from __future__ import annotations

import html
from typing import Any

from openeye import oechem, oedepict

from cnotebook.core.context import CNotebookContext
from cnotebook.core.render import (
    _render_display_image,
    make_depiction,
    oedu_to_image,
    oeimage_to_html,
    oemol_to_image,
    render_empty_molecule,
    render_exceeds_max_heavy_atoms,
    render_invalid_molecule,
)


def _exceeds_limit(mol: oechem.OEMolBase, ctx: CNotebookContext) -> bool:
    return ctx.max_heavy_atoms is not None and oechem.OECount(mol, oechem.OEIsHeavy()) > ctx.max_heavy_atoms


def _tag(image: oedepict.OEImage, width: float, height: float) -> oedepict.OEImage:
    image._cnotebook_logical_size = (int(width), int(height))  # type: ignore[attr-defined]
    return image


def molecule_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one molecule (or query molecule) cell.

    :param value: ``OEMolBase``, ``None`` (empty cell) or any other object (escaped text).
    :param ctx: Column render context; its callbacks run on the depiction copy.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    if not isinstance(value, oechem.OEMolBase):
        return html.escape(str(value))
    if not value.IsValid():
        return render_empty_molecule(ctx=ctx) if value.NumAtoms() == 0 else render_invalid_molecule(ctx=ctx)
    if _exceeds_limit(value, ctx):
        return render_exceeds_max_heavy_atoms(value, ctx=ctx)
    depiction = make_depiction(value, ctx=ctx)
    for callback in ctx.callbacks:
        callback(depiction.display)
    return depiction.to_html(ctx)


def display_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one display-object cell; the display is copied before callbacks run.

    :param value: ``OE2DMolDisplay``, ``None`` or any other object.
    :param ctx: Column render context.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    if not isinstance(value, oedepict.OE2DMolDisplay) or not value.IsValid():
        return html.escape(str(value))
    owner = getattr(value, "_cnotebook_owner", None)
    copy = oedepict.OE2DMolDisplay(value)
    copy._cnotebook_owner = owner  # type: ignore[attr-defined]
    for callback in ctx.callbacks:
        callback(copy)
    return oeimage_to_html(
        _render_display_image(copy, ctx), ctx=ctx,
        logical_width=copy.GetWidth(), logical_height=copy.GetHeight(),
    )


def design_unit_cell_html(value: Any, ctx: CNotebookContext) -> str:
    """HTML for one design-unit cell.

    :param value: ``OEDesignUnit``, ``None`` or any other object.
    :param ctx: Column render context.
    :returns: HTML fragment.
    """
    if value is None:
        return ""
    if not isinstance(value, oechem.OEDesignUnit):
        return html.escape(str(value))
    return oeimage_to_html(oedu_to_image(value, ctx=ctx), ctx=ctx)


def molecule_cell_image(value: Any, ctx: CNotebookContext) -> oedepict.OEImage | None:
    """Image for one molecule cell (marimo path); ``None`` for ``None`` or non-molecules.

    :param value: ``OEMolBase`` or other.
    :param ctx: Column render context.
    :returns: Image tagged with ``_cnotebook_logical_size``.
    """
    if value is None or not isinstance(value, oechem.OEMolBase):
        return None
    if not value.IsValid() or _exceeds_limit(value, ctx):
        image = oemol_to_image(value, ctx=ctx)
        return _tag(image, image.GetWidth(), image.GetHeight())
    depiction = make_depiction(value, ctx=ctx)
    for callback in ctx.callbacks:
        callback(depiction.display)
    return _tag(depiction.render_image(ctx), depiction.display.GetWidth(), depiction.display.GetHeight())


def display_cell_image(value: Any, ctx: CNotebookContext) -> oedepict.OEImage | None:
    """Image for one display cell (marimo path)."""
    if value is None or not isinstance(value, oedepict.OE2DMolDisplay) or not value.IsValid():
        return None
    owner = getattr(value, "_cnotebook_owner", None)
    copy = oedepict.OE2DMolDisplay(value)
    copy._cnotebook_owner = owner  # type: ignore[attr-defined]
    for callback in ctx.callbacks:
        callback(copy)
    return _tag(_render_display_image(copy, ctx), copy.GetWidth(), copy.GetHeight())


def design_unit_cell_image(value: Any, ctx: CNotebookContext) -> oedepict.OEImage | None:
    """Image for one design-unit cell (marimo path)."""
    if value is None or not isinstance(value, oechem.OEDesignUnit):
        return None
    image = oedu_to_image(value, ctx=ctx)
    return _tag(image, image.GetWidth(), image.GetHeight())
```

Add `from cnotebook.core import formatters` and `"formatters"` to `cnotebook/core/__init__.py` (`__all__`).

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_formatters.py tests/test_core_imports.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/core/formatters.py cnotebook/core/__init__.py tests/test_core_formatters.py
git commit -m "feat: shared cell formatters for molecule, display and design-unit cells"
```

### Task 10: Table plan, cell tokens and row windows

**Risk tier:** high — the token substitution is a security-relevant HTML surface.

**Files:**
- Create: `cnotebook/core/table.py`
- Modify: `cnotebook/core/__init__.py` (export)
- Test: `tests/test_core_table.py` (new)

**Interfaces:**
- Produces: `ColumnKind`, `CellTokens`, `RowWindow`, `FrameAdapter` (Protocol), `cell_html(kind, value, ctx) -> str`, `pandas_max_rows_argument(nrows, max_rows, display_max_rows, display_min_rows) -> int | None`, `polars_row_window(nrows, max_rows, configured) -> RowWindow`, `render_table(adapter, *, ctx=None, max_rows=None) -> str`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_core_table.py`:

```python
import re

import pytest
from openeye import oechem

from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookError
from cnotebook.core.table import (
    CellTokens,
    ColumnKind,
    RowWindow,
    pandas_max_rows_argument,
    polars_row_window,
    render_table,
)


class ListFrameAdapter:
    """Minimal adapter over parallel lists for testing render_table."""

    def __init__(self, labels, kinds, columns, *, dtypes=None, index=True, ctx=None):
        self._labels, self._kinds, self._columns = labels, kinds, columns
        self._dtypes, self._index = dtypes, index
        self._ctx = ctx or CNotebookContext(image_format="svg")

    def columns(self):
        return list(self._labels)

    def kind(self, pos):
        return self._kinds[pos]

    def nrows(self):
        return len(self._columns[0]) if self._columns else 0

    def context(self, pos):
        return self._ctx

    def window(self, max_rows):
        return polars_row_window(self.nrows(), max_rows, None)

    def cell(self, row, pos):
        return self._columns[pos][row]

    def other_cell_text(self, row, pos):
        value = self._columns[pos][row]
        return "null" if value is None else str(value)

    def index_text(self, row):
        return str(row) if self._index else None

    def header_extra_rows(self):
        return [list(self._dtypes)] if self._dtypes else []


def _mol():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    return mol


def test_cell_tokens_substitute_exactly_once():
    tokens = CellTokens()
    a = tokens.token_for("<img a>")
    b = tokens.token_for("<img b>")
    assert a != b and a.startswith("@@CN-") and len(a.split("-")[1]) == 16
    assert tokens.substitute(f"<td>{a}</td><td>{b}</td>") == "<td><img a></td><td><img b></td>"
    with pytest.raises(CNotebookError):
        tokens.substitute(f"<td>{a}</td><td>{a}</td><td>{b}</td>")
    with pytest.raises(CNotebookError):
        tokens.substitute("<td>nothing</td>")


def test_cell_tokens_are_unpredictable_per_render():
    assert CellTokens().token_for("x").split("-")[1] != CellTokens().token_for("x").split("-")[1]


@pytest.mark.parametrize(
    "nrows,max_rows,dmax,dmin,expected",
    [
        (100, 5, 60, 10, 5),
        (3, 5, 60, 10, 5),
        (100, 0, 60, 10, None),
        (100, -1, 60, 10, None),
        (100, None, 60, 10, 10),
        (50, None, 60, 10, None),
        (100, None, None, 10, None),
        (100, None, 60, None, 60),
    ],
)
def test_pandas_max_rows_argument(nrows, max_rows, dmax, dmin, expected):
    assert pandas_max_rows_argument(nrows, max_rows, dmax, dmin) == expected


@pytest.mark.parametrize(
    "nrows,max_rows,configured,head,tail",
    [
        (100, 5, None, [0, 1, 2], [98, 99]),
        (3, 5, None, [0, 1, 2], []),
        (100, 0, None, list(range(100)), []),
        (100, None, None, [0, 1, 2, 3, 4], [95, 96, 97, 98, 99]),
        (100, None, 4, [0, 1], [98, 99]),
        (100, None, -1, list(range(100)), []),
        (8, None, 10, list(range(8)), []),
    ],
)
def test_polars_row_window(nrows, max_rows, configured, head, tail):
    window = polars_row_window(nrows, max_rows, configured)
    assert window.head == head and window.tail == tail and window.total == nrows
    assert window.truncated == bool(tail)


def test_render_table_escapes_labels_index_dtypes_and_cells():
    adapter = ListFrameAdapter(
        ["<b>name</b>", 'x" onmouseover="1'],
        [ColumnKind.OTHER, ColumnKind.OTHER],
        [["a&b", "<i>"], [1, None]],
        dtypes=["str<", "i64"],
    )
    html = render_table(adapter)
    assert "&lt;b&gt;name&lt;/b&gt;" in html and "&quot; onmouseover=&quot;1" in html
    assert "str&lt;" in html and "a&amp;b" in html and "&lt;i&gt;" in html and "<td>null</td>" in html
    assert "<b>name</b>" not in html and 'onmouseover="1' not in html
    assert html.startswith('<table border="1" class="dataframe">')


def test_render_table_renders_molecule_cells_and_min_width():
    ctx = CNotebookContext(image_format="svg", width=150)
    adapter = ListFrameAdapter(["mol"], [ColumnKind.MOLECULE], [[_mol(), None]], ctx=ctx, index=False)
    html = render_table(adapter)
    assert html.count("<svg") == 1
    assert 'min-width: 150px' in html
    assert "<th></th>" not in html.split("<tbody>")[0]


def test_render_table_truncation_row():
    adapter = ListFrameAdapter(["x"], [ColumnKind.OTHER], [[list(range(30))][0]])
    html = render_table(adapter, max_rows=4)
    assert html.count("<tr") == 1 + 4 + 1  # header rows are styled; body rows + ellipsis
    assert "<td>...</td>" in html and "<th>...</th>" in html


def test_render_table_explicit_ctx_overrides_columns():
    column_ctx = CNotebookContext(image_format="svg")
    override = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
    adapter = ListFrameAdapter(["mol"], [ColumnKind.MOLECULE], [[_mol()]], ctx=column_ctx)
    assert "<svg" in render_table(adapter)
    assert "data:image/png" in render_table(adapter, ctx=override)


def test_render_table_token_like_text_in_cells_is_plain_text():
    adapter = ListFrameAdapter(["mol", "note"], [ColumnKind.MOLECULE, ColumnKind.OTHER],
                               [[_mol()], ["@@CN-0000000000000000-1@@"]])
    html = render_table(adapter)
    assert "@@CN-0000000000000000-1@@" in html
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_table.py`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Create `cnotebook/core/table.py`**

```python
"""Backend-neutral table rendering: cell tokens, row windows and a markup writer.

pandas frames use their own HTML writer plus :class:`CellTokens`; polars frames
(and any adapter without a native writer) use :func:`render_table`.
"""

from __future__ import annotations

import html
import math
import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Any, Hashable, Protocol

from cnotebook.core import formatters
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookError


class ColumnKind(Enum):
    """How a column is rendered."""

    MOLECULE = "molecule"
    QUERY = "query"
    DISPLAY = "display"
    DESIGN_UNIT = "design_unit"
    OTHER = "other"


class CellTokens:
    """Per-render registry mapping unpredictable placeholder tokens to cell HTML."""

    def __init__(self) -> None:
        self._nonce = secrets.token_hex(8)
        self._cells: dict[str, str] = {}

    def token_for(self, cell_html: str) -> str:
        """Register *cell_html* and return its token.

        :param cell_html: Trusted depiction HTML.
        :returns: Token of the form ``@@CN-<nonce>-<n>@@``.
        """
        token = f"@@CN-{self._nonce}-{len(self._cells) + 1}@@"
        self._cells[token] = cell_html
        return token

    def substitute(self, document: str) -> str:
        """Replace every registered token in *document*.

        :param document: HTML produced by a backend writer.
        :returns: The document with tokens replaced.
        :raises CNotebookError: If any token does not occur exactly once.
        """
        for token, cell in self._cells.items():
            count = document.count(token)
            if count != 1:
                raise CNotebookError(f"Cell token {token} occurred {count} times; expected exactly once")
            document = document.replace(token, cell)
        return document


@dataclass
class RowWindow:
    """Row positions to render: ``head`` before the ellipsis, ``tail`` after it."""

    head: list[int]
    tail: list[int]
    total: int

    @property
    def truncated(self) -> bool:
        return len(self.head) + len(self.tail) < self.total


class FrameAdapter(Protocol):
    """What :func:`render_table` needs from a frame backend."""

    def columns(self) -> list[Hashable]: ...
    def kind(self, pos: int) -> ColumnKind: ...
    def nrows(self) -> int: ...
    def context(self, pos: int) -> CNotebookContext: ...
    def window(self, max_rows: int | None) -> RowWindow: ...
    def cell(self, row: int, pos: int) -> Any: ...
    def other_cell_text(self, row: int, pos: int) -> str: ...
    def index_text(self, row: int) -> str | None: ...
    def header_extra_rows(self) -> list[list[str]]: ...


def cell_html(kind: ColumnKind, value: Any, ctx: CNotebookContext) -> str:
    """Dispatch one cell to the shared formatters (OTHER cells are escaped text)."""
    if kind in (ColumnKind.MOLECULE, ColumnKind.QUERY):
        return formatters.molecule_cell_html(value, ctx)
    if kind is ColumnKind.DISPLAY:
        return formatters.display_cell_html(value, ctx)
    if kind is ColumnKind.DESIGN_UNIT:
        return formatters.design_unit_cell_html(value, ctx)
    return html.escape("" if value is None else str(value))


def pandas_max_rows_argument(
    nrows: int, max_rows: int | None, display_max_rows: int | None, display_min_rows: int | None
) -> int | None:
    """Value to pass as ``DataFrame.to_html(max_rows=...)`` (spec B1 decision table).

    :param nrows: Frame length.
    :param max_rows: Caller argument; ``None`` means the pandas rule, ``<= 0`` means all rows.
    :param display_max_rows: ``pandas.get_option("display.max_rows")``.
    :param display_min_rows: ``pandas.get_option("display.min_rows")``.
    :returns: ``None`` for no truncation, otherwise the row budget.
    """
    if max_rows is not None:
        return max_rows if max_rows > 0 else None
    if display_max_rows is None or nrows <= display_max_rows:
        return None
    return display_min_rows if display_min_rows is not None else display_max_rows


def polars_row_window(nrows: int, max_rows: int | None, configured: int | None) -> RowWindow:
    """Row window for polars frames (spec B1 decision table).

    :param nrows: Frame length.
    :param max_rows: Caller argument; ``None`` means the polars rule, ``<= 0`` means all rows.
    :param configured: ``POLARS_FMT_MAX_ROWS`` when set, else ``None`` (treated as 10).
    :returns: The window.
    """
    if max_rows is not None:
        limit: int | None = max_rows if max_rows > 0 else None
    else:
        budget = 10 if configured is None else configured
        limit = None if budget < 0 else budget
    if limit is None or nrows <= limit:
        return RowWindow(list(range(nrows)), [], nrows)
    head = math.ceil(limit / 2)
    tail = limit - head
    return RowWindow(list(range(head)), list(range(nrows - tail, nrows)), nrows)


def _th(text: Any) -> str:
    return f"<th>{html.escape(str(text), quote=True)}</th>"


def render_table(
    adapter: FrameAdapter, *, ctx: CNotebookContext | None = None, max_rows: int | None = None
) -> str:
    """Render a frame to pandas-style HTML markup.

    :param adapter: Frame backend.
    :param ctx: Overrides every column context when given.
    :param max_rows: See :func:`polars_row_window`.
    :returns: ``<table>`` markup; only depiction HTML is inserted raw.
    """
    labels = adapter.columns()
    kinds = [adapter.kind(pos) for pos in range(len(labels))]
    contexts = [ctx if ctx is not None else adapter.context(pos) for pos in range(len(labels))]
    window = adapter.window(max_rows)
    has_index = adapter.nrows() > 0 and adapter.index_text(0) is not None

    parts = ['<table border="1" class="dataframe">', "<thead>", '<tr style="text-align: right;">']
    if has_index:
        parts.append("<th></th>")
    for pos, label in enumerate(labels):
        style = ""
        if kinds[pos] is not ColumnKind.OTHER and contexts[pos].width > 0:
            style = f' style="min-width: {int(contexts[pos].width)}px;"'
        parts.append(f"<th{style}>{html.escape(str(label), quote=True)}</th>")
    parts.append("</tr>")
    for extra in adapter.header_extra_rows():
        parts.append("<tr>" + ("<th></th>" if has_index else "") + "".join(_th(c) for c in extra) + "</tr>")
    parts.append("</thead><tbody>")

    def row_html(row: int) -> str:
        cells = []
        if has_index:
            cells.append(_th(adapter.index_text(row)))
        for pos in range(len(labels)):
            if kinds[pos] is ColumnKind.OTHER:
                cells.append(f"<td>{html.escape(adapter.other_cell_text(row, pos))}</td>")
            else:
                cells.append(f"<td>{cell_html(kinds[pos], adapter.cell(row, pos), contexts[pos])}</td>")
        return "<tr>" + "".join(cells) + "</tr>"

    for row in window.head:
        parts.append(row_html(row))
    if window.truncated:
        parts.append("<tr>" + ("<th>...</th>" if has_index else "") + "".join("<td>...</td>" for _ in labels) + "</tr>")
    for row in window.tail:
        parts.append(row_html(row))
    parts.append("</tbody></table>")
    return "".join(parts)
```

Add `table` to `cnotebook/core/__init__.py` imports and `__all__`.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_table.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/core/table.py cnotebook/core/__init__.py tests/test_core_table.py
git commit -m "feat: table plan with nonce cell tokens, row windows and escaped markup writer"
```

### Task 11: Column operations

**Risk tier:** standard — single implementation of every accessor operation.

**Files:**
- Modify: `cnotebook/core/columnops.py` (add operations to the dataclasses module from Task 6)
- Test: `tests/test_core_columnops.py` (new)

**Interfaces:**
- Consumes: `create_aligner`, `create_structure_highlighter`, `make_depiction`, `Depiction`, `fingerprint_maker`, `warn`.
- Produces: `ColumnAdapter` (Protocol: `name`, `molecules()`, `replace_molecules(mols)`, `get_context(*, create)`, `set_context(ctx)`, `clear_context()`, `set_alignment_report(report)`); `highlight(col, pattern, *, color=None, style="overlay_default", ref=None, method=None, **align_kwargs) -> AlignmentReport | None`; `align_depictions(col, ref, method=None, **kwargs) -> AlignmentReport`; `set_render_options(col, **options) -> None`; `reset_depictions(col) -> None`; `clear_formatting_rules(col) -> None`; `recalculate_depiction_coordinates(col, *, clear_coords=True, add_depiction_hydrogens=True, perceive_bond_stereo=True, suppress_explicit_hydrogens=True, orientation=oedepict.OEDepictOrientation_Default) -> None`; `build_highlight_column(mols, patterns, *, colors=None, style="overlay_default", ctx) -> list[Depiction | None]`; `fingerprint_similarity(mols, ref, *, fptype="tree", num_bits=4096, min_distance=0, max_distance=4, atom_type=OEFPAtomType_DefaultTreeAtom, bond_type=OEFPBondType_DefaultTreeBond, ctx) -> SimilarityResult`; `ColorBondByOverlapScore` glyph class; `parse_color(value) -> OEColor | OEColorIter`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_core_columnops.py`:

```python
import gc

import pytest
from openeye import oechem, oedepict

from cnotebook.core import columnops
from cnotebook.core.columnops import AlignmentReport, SimilarityResult
from cnotebook.core.context import CNotebookContext, create_local_context
from cnotebook.core.errors import CNotebookWarning
from cnotebook.core.render import Depiction


class ListColumnAdapter:
    def __init__(self, mols, name="mol"):
        self.name = name
        self._mols = list(mols)
        self._ctx = None
        self.report = None
        self.replaced = 0

    def molecules(self):
        return list(self._mols)

    def replace_molecules(self, mols):
        self._mols = list(mols)
        self.replaced += 1

    def get_context(self, *, create):
        if self._ctx is None and create:
            self._ctx = create_local_context()
        return self._ctx

    def set_context(self, ctx):
        self._ctx = ctx

    def clear_context(self):
        self._ctx = None

    def set_alignment_report(self, report):
        self.report = report


def _mol(smiles):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    return mol


def test_highlight_adds_callbacks_and_optionally_aligns():
    col = ListColumnAdapter([_mol("c1ccccc1O"), _mol("c1ccccc1OC")])
    assert columnops.highlight(col, "c1ccccc1") is None
    assert len(col.get_context(create=False).callbacks) == 1
    report = columnops.highlight(col, ["[OH]", "c1ccccc1"], ref="first")
    assert isinstance(report, AlignmentReport) and report.aligned == 2
    assert len(col.get_context(create=False).callbacks) == 3
    with pytest.raises(TypeError):
        columnops.highlight(col, 42)


def test_align_depictions_copies_skips_and_reports():
    originals = [_mol("c1ccccc1O"), None, oechem.OEGraphMol(), _mol("c1ccccc1OC"), _mol("CCCCCC")]
    col = ListColumnAdapter(originals)
    with pytest.warns(CNotebookWarning, match="failed for 1 of 5"):
        report = columnops.align_depictions(col, "c1ccccc1")
    assert (report.total, report.aligned, report.skipped_none, report.skipped_invalid, report.failed) == (5, 2, 1, 1, [4])
    assert col.report is report and col.replaced == 1
    assert originals[0].GetDimension() == 0 and originals[3].GetDimension() == 0
    new = col.molecules()
    assert new[0] is not originals[0] and new[0].GetDimension() == 2 and new[1] is None


def test_align_depictions_first_and_kwargs(monkeypatch):
    seen = {}
    real = columnops.create_aligner

    def spy(ref, method=None, **kwargs):
        seen.update(kwargs)
        return real(ref, method=method, **kwargs)

    monkeypatch.setattr(columnops, "create_aligner", spy)
    col = ListColumnAdapter([None, _mol("c1ccccc1O"), _mol("c1ccccc1OC")])
    report = columnops.align_depictions(col, "first", method="fp", threshold=0.1)
    assert seen == {"threshold": 0.1} and report.aligned >= 1


def test_render_options_reset_and_clear():
    col = ListColumnAdapter([_mol("CCO")])
    columnops.set_render_options(col, image_format="svg", width=120)
    ctx = col.get_context(create=False)
    assert ctx.image_format == "svg" and ctx.width == 120
    with pytest.raises(TypeError):
        columnops.set_render_options(col, bogus=1)
    ctx.add_callback(lambda d: None)
    columnops.clear_formatting_rules(col)
    assert col.get_context(create=False).callbacks == ()
    columnops.reset_depictions(col)
    assert col.get_context(create=False) is None


def test_recalculate_depiction_coordinates_replaces_copies():
    mol = _mol("CCO")
    col = ListColumnAdapter([mol, None])
    columnops.recalculate_depiction_coordinates(col, add_depiction_hydrogens=False)
    new = col.molecules()
    assert new[0] is not mol and new[0].GetDimension() == 2 and mol.GetDimension() == 0 and new[1] is None


def test_build_highlight_column_owners_and_colors():
    ctx = CNotebookContext(image_format="svg")
    mols = [_mol("c1ccccc1O"), None, _mol("CCO")]
    deps = columnops.build_highlight_column(mols, ["c1ccccc1 | [OH]", None, oechem.OESubSearch("CO")],
                                            colors=["#FF0000", None, oechem.OEColor(oechem.OEBlue)], ctx=ctx)
    assert isinstance(deps[0], Depiction) and deps[1] is None and isinstance(deps[2], Depiction)
    assert deps[0].display._cnotebook_owner is deps[0].mol
    assert mols[0].GetDimension() == 0
    del mols
    gc.collect()
    assert "<svg" in deps[0].to_html(ctx)


def test_parse_color():
    color = columnops.parse_color("#00ff00")
    assert isinstance(color, oechem.OEColor) and color.GetG() == 255
    assert isinstance(columnops.parse_color(oechem.OEGetLightColors()), oechem.OEColorIter)
    with pytest.raises(ValueError):
        columnops.parse_color("red-ish")


def test_fingerprint_similarity_pads_none_rows():
    ctx = CNotebookContext(image_format="svg")
    mols = [_mol("c1ccccc1O"), None, oechem.OEGraphMol(), _mol("c1ccccc1OC")]
    result = columnops.fingerprint_similarity(mols, None, ctx=ctx)
    assert isinstance(result, SimilarityResult)
    assert len(result.tanimotos) == 4 and result.tanimotos[1] is None and result.tanimotos[2] is None
    assert result.tanimotos[0] == pytest.approx(1.0)
    assert isinstance(result.target[3], Depiction) and result.reference[1] is None
    assert mols[0].GetDimension() == 0
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_columnops.py`
Expected: FAIL (`AttributeError: module 'cnotebook.core.columnops' has no attribute 'highlight'`)

- [ ] **Step 3: Add the operations to `cnotebook/core/columnops.py`**

Append (after the dataclasses):

```python
import re
from collections.abc import Iterable
from typing import Any, Protocol

from openeye import oechem, oedepict, oegrapheme, oegraphsim

from cnotebook.core.align import create_aligner, fingerprint_maker
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import warn
from cnotebook.core.helpers import create_structure_highlighter
from cnotebook.core.render import Depiction, make_depiction

SMARTS_DELIMITER_RE = re.compile(r"\s*[|\r\n\t,]+\s*")
_PATTERN_TYPES = (str, oechem.OESubSearch, oechem.OEMCSSearch, oechem.OEQMol)
_OVERLAY_STYLES = ("overlay_default", "overlay_ball_and_stick")
_fingerprint_overlap_tag = oechem.OEGetTag("fingerprint_overlap")


class ColumnAdapter(Protocol):
    """What the column operations need from a backend column."""

    name: str

    def molecules(self) -> list[oechem.OEMolBase | None]: ...
    def replace_molecules(self, mols: list[oechem.OEMolBase | None]) -> None: ...
    def get_context(self, *, create: bool) -> CNotebookContext | None: ...
    def set_context(self, ctx: CNotebookContext) -> None: ...
    def clear_context(self) -> None: ...
    def set_alignment_report(self, report: AlignmentReport) -> None: ...


def _copy(mol: oechem.OEMolBase) -> oechem.OEMolBase:
    return oechem.OEQMol(mol) if isinstance(mol, oechem.OEQMolBase) else oechem.OEGraphMol(mol)


def parse_color(value: Any) -> oechem.OEColor | oechem.OEColorIter:
    """Accept an ``OEColor``, an ``OEColorIter`` or a ``#RRGGBB`` string.

    :raises ValueError: For strings that are not ``#RRGGBB``.
    :raises TypeError: For other types.
    """
    if isinstance(value, (oechem.OEColor, oechem.OEColorIter)):
        return value
    if isinstance(value, str):
        match = re.fullmatch(r"#([0-9a-fA-F]{2})([0-9a-fA-F]{2})([0-9a-fA-F]{2})", value.strip())
        if not match:
            raise ValueError(f"Colors given as strings must look like #RRGGBB (got {value!r})")
        return oechem.OEColor(*(int(part, 16) for part in match.groups()))
    raise TypeError(f"Unsupported color type {type(value).__name__}")


def highlight(
    col: ColumnAdapter, pattern: Any, *, color: Any = None, style: Any = "overlay_default",
    ref: Any = None, method: str | None = None, **align_kwargs: Any,
) -> AlignmentReport | None:
    """Add highlight callbacks for *pattern* to the column context; optionally align.

    :param col: Column adapter.
    :param pattern: SMARTS, ``OESubSearch``, ``OEMCSSearch``, ``OEQMol`` or an iterable of those.
    :param color: Highlight color(s); see :func:`parse_color`.
    :param style: Highlight style name or ``OEHighlightStyle`` constant.
    :param ref: Alignment reference forwarded to :func:`align_depictions` when given.
    :param method: Alignment method.
    :param align_kwargs: Extra aligner options.
    :returns: The alignment report when *ref* was given, else ``None``.
    :raises TypeError: For unsupported pattern types.
    """
    patterns = [pattern] if isinstance(pattern, _PATTERN_TYPES) else (list(pattern) if isinstance(pattern, Iterable) else None)
    if patterns is None or any(not isinstance(p, _PATTERN_TYPES) for p in patterns):
        raise TypeError("highlight patterns must be SMARTS strings, OESubSearch, OEMCSSearch or OEQMol objects")
    ctx = col.get_context(create=True)
    parsed_color = None if color is None else parse_color(color)
    for item in patterns:
        ctx.add_callback(create_structure_highlighter(query=item, color=parsed_color, style=style))
    col.set_context(ctx)
    if ref is not None:
        return align_depictions(col, ref, method=method, **align_kwargs)
    return None


def align_depictions(col: ColumnAdapter, ref: Any, method: str | None = None, **kwargs: Any) -> AlignmentReport:
    """Align copies of the column's molecules to *ref* and commit them.

    :param col: Column adapter.
    :param ref: Molecule, SMARTS, search object, or ``"first"``.
    :param method: Alignment method.
    :param kwargs: Extra aligner options.
    :returns: The report (also stored through ``set_alignment_report``).
    """
    mols = col.molecules()
    report = AlignmentReport(total=len(mols))
    if isinstance(ref, str) and ref == "first":
        first = next((m for m in mols if m is not None and m.IsValid()), None)
        if first is None:
            warn(f"No valid molecule found in column {col.name!r} for depiction alignment")
            col.set_alignment_report(report)
            return report
        ref = _copy(first)
    level = oechem.OEThrow.GetLevel()
    oechem.OEThrow.SetLevel(oechem.OEErrorLevel_Error)
    try:
        aligner = create_aligner(ref, method=method, **kwargs)
        out: list[oechem.OEMolBase | None] = []
        for position, mol in enumerate(mols):
            if mol is None:
                report.skipped_none += 1
                out.append(None)
                continue
            if not mol.IsValid():
                report.skipped_invalid += 1
                out.append(mol)
                continue
            copy = _copy(mol)
            if aligner(copy):
                report.aligned += 1
            else:
                report.failed.append(position)
            out.append(copy)
    finally:
        oechem.OEThrow.SetLevel(level)
    col.replace_molecules(out)
    col.set_alignment_report(report)
    if report.failed:
        warn(
            f"Depiction alignment failed for {len(report.failed)} of {report.total} rows in column "
            f"{col.name!r} (positions {report.failed[:10]})"
        )
    return report


def set_render_options(col: ColumnAdapter, **options: Any) -> None:
    """Apply context options to the column context, creating it if needed.

    :raises TypeError: If an option is not a context attribute.
    """
    for name in options:
        if not isinstance(getattr(CNotebookContext, name, None), property):
            raise TypeError(f"Unknown render option {name!r}")
    ctx = col.get_context(create=True)
    for name, value in options.items():
        setattr(ctx, name, value)
    col.set_context(ctx)


def reset_depictions(col: ColumnAdapter) -> None:
    """Remove the column context entirely."""
    col.clear_context()


def clear_formatting_rules(col: ColumnAdapter) -> None:
    """Drop the column's callbacks, keeping other options."""
    ctx = col.get_context(create=False)
    if ctx is not None:
        ctx.reset_callbacks()
        col.set_context(ctx)


def recalculate_depiction_coordinates(
    col: ColumnAdapter, *, clear_coords: bool = True, add_depiction_hydrogens: bool = True,
    perceive_bond_stereo: bool = True, suppress_explicit_hydrogens: bool = True,
    orientation: int = oedepict.OEDepictOrientation_Default,
) -> None:
    """Recompute 2D coordinates on copies and commit them."""
    opts = oedepict.OEPrepareDepictionOptions()
    opts.SetClearCoords(clear_coords)
    opts.SetAddDepictionHydrogens(add_depiction_hydrogens)
    opts.SetPerceiveBondStereo(perceive_bond_stereo)
    opts.SetSuppressHydrogens(suppress_explicit_hydrogens)
    opts.SetDepictOrientation(orientation)
    out: list[oechem.OEMolBase | None] = []
    for mol in col.molecules():
        if isinstance(mol, oechem.OEMolBase):
            copy = _copy(mol)
            oedepict.OEPrepareDepiction(copy, opts)
            out.append(copy)
        else:
            out.append(mol)
    col.replace_molecules(out)


def _parse_patterns(value: Any) -> list[oechem.OESubSearch]:
    """Turn a cell value into substructure searches (invalid entries are dropped)."""
    if value is None:
        return []
    if isinstance(value, oechem.OESubSearch):
        return [value] if value.IsValid() else []
    if isinstance(value, str):
        searches = [oechem.OESubSearch(p) for p in SMARTS_DELIMITER_RE.split(value) if p]
        return [s for s in searches if s.IsValid()]
    if isinstance(value, Iterable):
        found: list[oechem.OESubSearch] = []
        for item in value:
            found.extend(_parse_patterns(item))
        return found
    warn(f"Do not know how to highlight using: {type(value).__name__}")
    return []


def build_highlight_column(
    mols: list[Any], patterns: list[Any], *, colors: list[Any] | None = None,
    style: Any = "overlay_default", ctx: CNotebookContext,
) -> list[Depiction | None]:
    """Depict each molecule with its row's patterns highlighted.

    :param mols: Molecules (``None``/invalid rows yield ``None``).
    :param patterns: Per-row patterns (delimited SMARTS, searches, iterables, or ``None``).
    :param colors: Optional per-row colors; ``None`` entries use light colors.
    :param style: Highlight style.
    :param ctx: Render context for the displays.
    :returns: Depictions aligned with *mols*.
    """
    use_overlay = isinstance(style, str) and style in _OVERLAY_STYLES
    result: list[Depiction | None] = []
    for position, mol in enumerate(mols):
        if not isinstance(mol, oechem.OEMolBase) or not mol.IsValid():
            result.append(None)
            continue
        depiction = make_depiction(mol, ctx=ctx)
        color = parse_color(colors[position]) if colors is not None and colors[position] is not None else oechem.OEGetLightColors()
        overlay = use_overlay and not isinstance(color, oechem.OEColor)
        searches = _parse_patterns(patterns[position])
        if overlay:
            highlighter = oedepict.OEHighlightOverlayByBallAndStick(color)
            for search in searches:
                oedepict.OEAddHighlightOverlay(depiction.display, highlighter, search.Match(depiction.mol, True))
        else:
            single = color if isinstance(color, oechem.OEColor) else next(iter(color), oechem.OEColor(oechem.OELightBlue))
            style_int = oedepict.OEHighlightStyle_BallAndStick if isinstance(style, str) else style
            for search in searches:
                for match in search.Match(depiction.mol, True):
                    oedepict.OEAddHighlighting(depiction.display, single, style_int, match)
        result.append(depiction)
    return result


class ColorBondByOverlapScore(oegrapheme.OEBondGlyphBase):
    """Bond glyph colouring bonds by fingerprint overlap score."""

    def __init__(self, cg: oechem.OELinearColorGradient, tag: int):
        oegrapheme.OEBondGlyphBase.__init__(self)
        self.colorg = cg
        self.tag = tag

    def RenderGlyph(self, disp, bond):  # noqa: N802 - OpenEye callback name
        bdisp = disp.GetBondDisplay(bond)
        if bdisp is None or not bdisp.IsVisible() or not bond.HasData(self.tag):
            return False
        pen = oedepict.OEPen(self.colorg.GetColorAt(bond.GetData(self.tag)),
                             self.colorg.GetColorAt(bond.GetData(self.tag)), oedepict.OEFill_Off, disp.GetScale() / 3.0)
        layer = disp.GetLayer(oedepict.OELayerPosition_Below)
        layer.DrawLine(disp.GetAtomDisplay(bond.GetBgn()).GetCoords(), disp.GetAtomDisplay(bond.GetEnd()).GetCoords(), pen)
        return True

    def ColorBondByOverlapScore(self):  # noqa: N802
        return ColorBondByOverlapScore(self.colorg, self.tag).__disown__()


def fingerprint_similarity(
    mols: list[Any], ref: oechem.OEMolBase | None, *, fptype: str = "tree", num_bits: int = 4096,
    min_distance: int = 0, max_distance: int = 4,
    atom_type: str | int = oegraphsim.OEFPAtomType_DefaultTreeAtom,
    bond_type: str | int = oegraphsim.OEFPBondType_DefaultTreeBond, ctx: CNotebookContext,
) -> SimilarityResult:
    """Tanimoto and overlap-coloured depictions of each molecule against *ref*.

    :param mols: Molecules; ``None``/invalid rows produce ``None`` entries.
    :param ref: Reference molecule; the first valid molecule when ``None``.
    :param ctx: Render context for the displays.
    :returns: :class:`SimilarityResult` aligned with *mols*.
    """
    empty = SimilarityResult([None] * len(mols), [None] * len(mols), [None] * len(mols))
    if ref is None:
        ref = next((m for m in mols if isinstance(m, oechem.OEMolBase) and m.IsValid()), None)
        if ref is None:
            warn("No valid reference molecule available for fingerprint similarity")
            return empty
    if not ref.IsValid():
        warn("Reference molecule is not valid")
        return empty
    make_fp = fingerprint_maker(fptype=fptype, num_bits=num_bits, min_distance=min_distance,
                                max_distance=max_distance, atom_type=atom_type, bond_type=bond_type)
    ref_fp = make_fp(ref)
    if not ref_fp.IsValid():
        warn("Fingerprint from reference molecule is invalid")
        return empty
    tag = _fingerprint_overlap_tag
    result = SimilarityResult([], [], [])
    for mol in mols:
        if not isinstance(mol, oechem.OEMolBase) or not mol.IsValid():
            result.tanimotos.append(None); result.reference.append(None); result.target.append(None)
            continue
        target_mol = oechem.OEMol(mol)
        ref_mol = oechem.OEMol(ref)
        target_fp = make_fp(target_mol)
        if not target_fp.IsValid():
            result.tanimotos.append(None); result.reference.append(None); result.target.append(None)
            continue
        result.tanimotos.append(oegraphsim.OETanimoto(ref_fp, target_fp))
        target_bonds = [0] * target_mol.GetMaxBondIdx()
        ref_bonds = [0] * ref_mol.GetMaxBondIdx()
        for match in oegraphsim.OEGetFPOverlap(ref_mol, target_mol, ref_fp.GetFPTypeBase()):
            for bond in match.GetPatternBonds():
                ref_bonds[bond.GetIdx()] += 1
            for bond in match.GetTargetBonds():
                target_bonds[bond.GetIdx()] += 1
        for bond in target_mol.GetBonds():
            bond.SetData(tag, target_bonds[bond.GetIdx()])
        for bond in ref_mol.GetBonds():
            bond.SetData(tag, ref_bonds[bond.GetIdx()])
        maxvalue = max(0, max(target_bonds, default=0), max(ref_bonds, default=0))
        gradient = oechem.OELinearColorGradient()
        gradient.AddStop(oechem.OEColorStop(0.0, oechem.OEPinkTint))
        gradient.AddStop(oechem.OEColorStop(1.0, oechem.OEYellow))
        gradient.AddStop(oechem.OEColorStop(maxvalue, oechem.OEDarkGreen))
        glyph = ColorBondByOverlapScore(gradient, tag)
        oedepict.OEPrepareDepiction(ref_mol, False)
        oedepict.OEPrepareDepiction(target_mol, False)
        overlaps = oegraphsim.OEGetFPOverlap(ref_mol, target_mol, ref_fp.GetFPTypeBase())
        oedepict.OEPrepareMultiAlignedDepiction(target_mol, ref_mol, overlaps)
        ref_dep = Depiction(ref_mol, ctx.create_molecule_display(ref_mol))
        target_dep = Depiction(target_mol, ctx.create_molecule_display(target_mol))
        oegrapheme.OEAddGlyph(ref_dep.display, glyph, oechem.IsTrueBond())
        oegrapheme.OEAddGlyph(target_dep.display, glyph, oechem.IsTrueBond())
        result.reference.append(ref_dep)
        result.target.append(target_dep)
    return result
```

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_columnops.py tests/test_align.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/core/columnops.py tests/test_core_columnops.py
git commit -m "feat: single implementation of column operations over a ColumnAdapter protocol"
```

### Task 12: pandas adapter, part 1: frame rendering through pandas' writer

**Risk tier:** high — replaces the HTML formatter every pandas DataFrame goes through in Jupyter.

**Files:**
- Modify: `cnotebook/pandas_ext.py` (lines 110-345: formatter factories and `render_dataframe`)
- Test: `tests/test_pandas_ext.py` (classes `TestRenderDataframe`, `TestCreateMolFormatter`, `TestCreateDispFormatter`, `TestEscapeFormatter`; new tests)

**Interfaces:**
- Consumes: `CellTokens`, `ColumnKind`, `cell_html`, `pandas_max_rows_argument`, formatters.
- Produces: `classify_dtype(dtype) -> ColumnKind`; `PandasFrameAdapter(df, *, ctx=None)` implementing `FrameAdapter`; `render_dataframe(df, formatters=None, col_space=None, ctx=None, max_rows=None, **kwargs) -> str`; compatibility factories `create_mol_formatter(*, ctx)`, `create_disp_formatter(*, callbacks=None, ctx)`, `create_du_formatter(*, ctx)`, `escape_formatter(obj)` kept as thin wrappers.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_pandas_ext.py`)

```python
import re
import warnings

import pandas as pd
import pytest
from openeye import oechem, oeomega

import oepandas as oepd
from cnotebook.core.context import CNotebookContext, get_series_context
from cnotebook.core.errors import CNotebookWarning
from cnotebook.pandas_ext import PandasFrameAdapter, render_dataframe


def _mols(n, smiles="c1ccccc1O"):
    out = []
    for i in range(n):
        m = oechem.OEGraphMol()
        oechem.OESmilesToMol(m, smiles)
        m.SetTitle(f"m{i}")
        out.append(m)
    return out


def _frame(n=3, **extra):
    data = {"mol": pd.Series(_mols(n), dtype=oepd.MoleculeDtype())}
    data.update(extra)
    return pd.DataFrame(data)


def test_render_dataframe_truncates_like_pandas():
    df = pd.DataFrame({"a": range(5000)})
    html = render_dataframe(df)
    assert html.count("<tr") == pd.DataFrame({"a": range(5000)})._repr_html_().count("<tr")
    assert render_dataframe(df, max_rows=0).count("<tr") == 5001
    assert render_dataframe(df, max_rows=4).count("<tr") == 1 + 4 + 1


def test_render_dataframe_copies_only_window(monkeypatch):
    df = _frame(200)
    calls = []
    import cnotebook.pandas_ext as pe

    original = pe.cell_html

    def counting(kind, value, ctx):
        calls.append(1)
        return original(kind, value, ctx)

    monkeypatch.setattr(pe, "cell_html", counting)
    with pd.option_context("display.max_rows", 20, "display.min_rows", 10):
        render_dataframe(df)
    assert len(calls) == 10


def test_column_render_options_affect_html():
    df = _frame(1)
    df["mol"].chem.set_render_options(image_format="svg", width=123)
    html = render_dataframe(df)
    assert "<svg" in html and "min-width: 123px" in html
    ctx = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
    assert "data:image/png" in render_dataframe(df, ctx=ctx)


def test_render_dataframe_does_not_mutate_caller_dicts():
    df = _frame(1, x=[1])
    formatters = {"x": lambda v: f"[{v}]"}
    col_space = {"x": 50}
    html = render_dataframe(df, formatters=formatters, col_space=col_space)
    assert formatters == {"x": formatters["x"]} and list(formatters) == ["x"] and col_space == {"x": 50}
    assert "[1]" in html


def test_render_dataframe_ignores_escape_kwarg_with_warning():
    df = _frame(1, s=["a&b"])
    with pytest.warns(CNotebookWarning, match="escape"):
        html = render_dataframe(df, escape=False)
    assert "a&amp;b" in html


def test_other_cells_escaped():
    df = _frame(1, s=["a&b<c"], f=[1 / 3])
    html = render_dataframe(df)
    assert "a&amp;b&lt;c" in html and "0.333333" in html and "0.3333333333" not in html


def test_all_none_display_column_renders():
    df = pd.DataFrame({"d": pd.Series([None, None], dtype=oepd.DisplayDtype())})
    html = render_dataframe(df)
    assert html.count("<tr") == 3


def test_token_like_values_survive_in_ordinary_cells():
    df = _frame(1, note=["@@CN-0000000000000000-1@@"], **{"@@CN-x@@": ["h"]})
    df.index = ["@@CN-idx@@"]
    html = render_dataframe(df)
    assert html.count("@@CN-0000000000000000-1@@") == 1 and "@@CN-x@@" in html and "@@CN-idx@@" in html


def test_none_and_invalid_molecule_cells():
    df = pd.DataFrame({"mol": pd.Series([None, oechem.OEGraphMol(), *_mols(1)], dtype=oepd.MoleculeDtype())})
    html = render_dataframe(df)
    assert "Empty Molecule" in html and html.count("<tr") == 4


def test_frame_adapter_classification():
    df = _frame(1, x=[1])
    adapter = PandasFrameAdapter(df)
    assert [k.name for k in (adapter.kind(0), adapter.kind(1))] == ["MOLECULE", "OTHER"]
    assert adapter.columns() == ["mol", "x"]


def test_duplicate_column_labels_keep_their_own_kinds_and_contexts():
    left = pd.DataFrame({"mol": pd.Series(_mols(1), dtype=oepd.MoleculeDtype())})
    right = pd.DataFrame({"mol": ["plain text"]})
    df = pd.concat([left, right], axis=1)  # two columns labelled "mol": one molecule, one text
    html = render_dataframe(df)
    assert html.count("<img") + html.count("<svg") == 1 and "plain text" in html
    both = pd.concat([left, left.copy()], axis=1)
    both.iloc[:, 0].array.metadata["cnotebook"] = CNotebookContext(image_format="svg")
    both.iloc[:, 1].array.metadata["cnotebook"] = CNotebookContext(image_format="png", device_pixel_ratio=1.0)
    html = render_dataframe(both)
    assert "<svg" in html and "data:image/png" in html
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py -k "truncates_like or only_window or affect_html or mutate_caller or escape_kwarg or other_cells_escaped or all_none or token_like or invalid_molecule_cells or adapter_classification or duplicate_column"`
Expected: FAIL (`ImportError: cannot import name 'PandasFrameAdapter'`)

- [ ] **Step 3: Rewrite the rendering half of `cnotebook/pandas_ext.py`**

Replace lines 110-345 (from `def create_mol_formatter` through the end of `render_dataframe`) with:

```python
from typing import Hashable

from cnotebook.core import formatters as _fmt
from cnotebook.core.errors import warn
from cnotebook.core.table import CellTokens, ColumnKind, RowWindow, cell_html, pandas_max_rows_argument


def classify_dtype(dtype: Any) -> ColumnKind:
    """Map a pandas dtype to a :class:`ColumnKind`."""
    if isinstance(dtype, _oepandas_types("MoleculeDtype")):
        return ColumnKind.MOLECULE
    if isinstance(dtype, _oepandas_types("QueryDtype")):
        return ColumnKind.QUERY
    if isinstance(dtype, _oepandas_types("DisplayDtype")):
        return ColumnKind.DISPLAY
    if isinstance(dtype, _oepandas_types("DesignUnitDtype")):
        return ColumnKind.DESIGN_UNIT
    return ColumnKind.OTHER


class PandasFrameAdapter:
    """Frame adapter over a pandas DataFrame (positional column access)."""

    def __init__(self, df: pd.DataFrame, *, ctx: CNotebookContext | None = None):
        self.df = df
        self._ctx = ctx
        self._labels: list[Hashable] = list(df.columns)
        self._kinds = [classify_dtype(df.iloc[:, pos].dtype) for pos in range(len(self._labels))]

    def columns(self) -> list[Hashable]:
        return list(self._labels)

    def kind(self, pos: int) -> ColumnKind:
        return self._kinds[pos]

    def nrows(self) -> int:
        return len(self.df)

    def context(self, pos: int) -> CNotebookContext:
        if self._ctx is not None:
            return self._ctx
        metadata = getattr(self.df.iloc[:, pos].array, "metadata", None) or {}
        return get_series_context(metadata)

    def window(self, max_rows: int | None) -> RowWindow:
        budget = pandas_max_rows_argument(len(self.df), max_rows, pd.get_option("display.max_rows"), pd.get_option("display.min_rows"))
        if budget is None or len(self.df) <= budget:
            return RowWindow(list(range(len(self.df))), [], len(self.df))
        head = -(-budget // 2)
        return RowWindow(list(range(head)), list(range(len(self.df) - (budget - head), len(self.df))), len(self.df))

    def cell(self, row: int, pos: int) -> Any:
        return self.df.iloc[row, pos]

    def other_cell_text(self, row: int, pos: int) -> str:
        return str(self.df.iloc[row, pos])

    def index_text(self, row: int) -> str | None:
        return str(self.df.index[row])

    def header_extra_rows(self) -> list[list[str]]:
        return []


def create_mol_formatter(*, ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    """Formatter rendering molecule cells with *ctx* (compatibility wrapper)."""
    return lambda value: _fmt.molecule_cell_html(value, ctx)


@pass_cnotebook_context
def create_disp_formatter(*, callbacks: list[typing.Callable[[oedepict.OE2DMolDisplay], None]] | None = None,
                          ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    """Formatter rendering display cells; *callbacks* override the context's callbacks."""
    if callbacks is not None:
        ctx = ctx.copy()
        ctx.reset_callbacks()
        for callback in callbacks:
            ctx.add_callback(callback)
    return lambda value: _fmt.display_cell_html(value, ctx)


def create_du_formatter(*, ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    """Formatter rendering design-unit cells."""
    return lambda value: _fmt.design_unit_cell_html(value, ctx)


def escape_formatter(obj: Any) -> str:
    """Escape a plain value for HTML."""
    return html.escape("" if obj is None else str(obj))


def render_dataframe(
    df: pd.DataFrame,
    formatters: dict | None = None,
    col_space: dict[Hashable, str | int] | None = None,
    ctx: CNotebookContext | None = None,
    max_rows: int | None = None,
    **kwargs: Any,
) -> str:
    """Render a DataFrame with molecule-aware cells through pandas' own HTML writer.

    :param df: Frame to render (never modified).
    :param formatters: Extra pandas formatters for ordinary columns (copied, never mutated).
    :param col_space: Extra pandas ``col_space`` entries (copied, never mutated).
    :param ctx: Overrides every column context when given; ``None`` honours column contexts.
    :param max_rows: ``None`` for the pandas display rule, ``<= 0`` for all rows, else the row budget.
    :param kwargs: Forwarded to ``DataFrame.to_html``; ``escape`` is ignored with a warning.
    :returns: HTML table.
    """
    kwargs = dict(kwargs)
    if "escape" in kwargs:
        kwargs.pop("escape")
        warn("render_dataframe always escapes ordinary cells; the escape argument is ignored")
    adapter = PandasFrameAdapter(df, ctx=ctx)
    tokens = CellTokens()
    labels = adapter.columns()
    caller_formatters = dict(formatters or {})
    caller_space = dict(col_space or {})
    # pandas applies a list of formatters by position, which keeps duplicate and non-string labels distinct.
    positional_formatters: list[Any] = [caller_formatters.get(label) for label in labels]
    widths: dict[Hashable, int] = {}
    for label, value in caller_space.items():
        widths[label] = value
    for pos, label in enumerate(labels):
        kind = adapter.kind(pos)
        if kind is ColumnKind.OTHER:
            continue
        if positional_formatters[pos] is not None:
            warn(f"Overwriting the formatter for column {label!r} with the molecule formatter")
        column_ctx = adapter.context(pos)
        positional_formatters[pos] = lambda value, _kind=kind, _ctx=column_ctx: tokens.token_for(cell_html(_kind, value, _ctx))
        if column_ctx.width > 0:
            # col_space is keyed by label in pandas; duplicate labels share the larger width.
            widths[label] = max(int(column_ctx.width), int(widths.get(label) or 0))
    budget = pandas_max_rows_argument(len(df), max_rows, pd.get_option("display.max_rows"), pd.get_option("display.min_rows"))
    html_out = df.to_html(
        escape=True,
        formatters=positional_formatters if any(f is not None for f in positional_formatters) else None,
        col_space=widths or None,
        max_rows=budget,
        **kwargs,
    )
    assert html_out is not None
    return tokens.substitute(html_out)
```

Add `import html` to the module imports and keep `register_pandas_formatters` unchanged.

- [ ] **Step 4: Update existing tests in `tests/test_pandas_ext.py`**

- `TestCreateMolFormatter`, `TestCreateDispFormatter`: the factories now return formatters over the shared cell functions; tests asserting placeholder HTML strings still pass; tests that mock `oedisp_to_html` must patch `cnotebook.core.formatters.oeimage_to_html` instead.
- `TestEscapeFormatter.test_escape_formatter_string`: `&` is now escaped to `&amp;`; update the expected string.
- `TestRenderDataframe.test_render_dataframe_kwargs`: if it passes `escape=False`, expect `CNotebookWarning` and escaped output.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py tests/test_init.py tests/test_molgrid_pandas.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/pandas_ext.py tests/test_pandas_ext.py
git commit -m "feat: render pandas frames through pandas' writer with nonce tokens and display limits"
```

### Task 13: pandas adapter, part 2: accessor methods over column operations

**Risk tier:** standard — rewrites public accessor methods with defined return types.

**Files:**
- Modify: `cnotebook/pandas_ext.py` (lines 388-1435: accessor functions, monkey-patch block, molgrid accessors)
- Test: `tests/test_pandas_ext.py` (classes `TestPandasDataFrameHighlight`, `TestPandasDataFrameRenderOptions`, the recalculate tests at 1216-1281, fingerprint and highlight_using_column tests; new tests), `tests/test_molgrid_pandas.py`

**Interfaces:**
- Consumes: `columnops.*`, `Depiction`.
- Produces: `PandasColumnAdapter(series)`; `_attach() -> None` (idempotent, guarded); Series accessor methods `highlight(...) -> None`, `align_depictions(ref, method=None, **kwargs) -> AlignmentReport`, `alignment_report` property, `set_render_options(**options) -> None`, `reset_depictions() -> None`, `clear_formatting_rules() -> None`, `recalculate_depiction_coordinates(**options) -> None`, `molgrid(frame=None, title=True, tooltip_fields=None, **kwargs)`; DataFrame accessor methods `set_render_options(molecule_columns=None, **options)`, `recalculate_depiction_coordinates(molecule_columns=None, **options)`, `reset_depictions(molecule_columns=None)`, `clear_formatting_rules(molecule_columns=None)`, `highlight(molecule_column, pattern, **options)`, `copy_molecules(src, dst) -> DataFrame`, `highlight_using_column(molecule_column, pattern_column, *, highlighted_column="highlighted_substructures", color=None, color_column=None, style="overlay_default", inplace=False) -> DataFrame`, `fingerprint_similarity(molecule_column, ref=None, *, tanimoto_column=..., reference_similarity_column=..., target_similarity_column=..., fptype=..., num_bits=..., min_distance=..., max_distance=..., atom_type=..., bond_type=..., inplace=False) -> DataFrame`, `molgrid(mol_col, ...)`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_pandas_ext.py`)

```python
import gc

from cnotebook.core.columnops import AlignmentReport
import cnotebook.pandas_ext as pe


def _omega(smiles="CCO"):
    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, smiles)
    oechem.OEAddExplicitHydrogens(mol)
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    assert omega(mol)
    return mol


def test_dataframe_recalculate_depiction_coordinates_works():
    df = _frame(2)
    df.chem.recalculate_depiction_coordinates()
    assert all(m.GetDimension() == 2 for m in df["mol"])
    with pytest.warns(CNotebookWarning, match="missing"):
        df.chem.recalculate_depiction_coordinates(molecule_columns=["missing"])


def test_align_depictions_skips_none_and_forwards_kwargs(monkeypatch):
    seen = {}
    real = pe.columnops.create_aligner

    def spy(ref, method=None, **kwargs):
        seen.update(kwargs)
        return real(ref, method=method, **kwargs)

    monkeypatch.setattr(pe.columnops, "create_aligner", spy)
    series = pd.Series([*_mols(1), None, *_mols(2)], dtype=oepd.MoleculeDtype())
    report = series.chem.align_depictions(ref="first", threshold=0.1, fptype="circular")
    assert isinstance(report, AlignmentReport) and report.skipped_none == 1 and report.aligned == 3
    assert seen == {"threshold": 0.1, "fptype": "circular"}
    assert series.chem.alignment_report is report
    assert [m.GetDimension() if m is not None else None for m in series] == [2, None, 2, 2]


def test_align_depictions_does_not_touch_caller_molecules():
    mol3d = _omega()
    df = pd.DataFrame({"mol": pd.Series([mol3d], dtype=oepd.MoleculeDtype())})
    df["mol"].chem.align_depictions("first")
    assert mol3d.GetDimension() == 3 and df["mol"][0].GetDimension() == 2


def test_fingerprint_similarity_with_none_rows():
    df = pd.DataFrame({"mol": pd.Series([*_mols(1), None, *_mols(1, "c1ccccc1OC")], dtype=oepd.MoleculeDtype())})
    out = df.chem.fingerprint_similarity("mol")
    assert list(out.columns) == ["mol", "fingerprint_tanimoto", "reference_similarity", "target_similarity"]
    assert pd.isna(out["fingerprint_tanimoto"][1]) and out["target_similarity"][1] is None
    assert out["fingerprint_tanimoto"][0] == pytest.approx(1.0)
    out2 = pd.DataFrame({"mol": pd.Series([None, *_mols(1)], dtype=oepd.MoleculeDtype())}).chem.fingerprint_similarity("mol")
    assert out2["fingerprint_tanimoto"][1] == pytest.approx(1.0)


def test_highlight_using_column_renders_after_source_dropped():
    df = pd.DataFrame({"mol": pd.Series(_mols(2), dtype=oepd.MoleculeDtype()), "pat": ["c1ccccc1", "[OH]"]})
    out = df.chem.highlight_using_column("mol", "pat").drop(columns=["mol"])
    del df
    gc.collect()
    html = render_dataframe(out)
    assert html.count("<img") + html.count("<svg") == 2


def test_highlight_using_column_does_not_mutate_source_and_supports_color_column():
    mol3d = _omega("c1ccccc1O")
    df = pd.DataFrame({"mol": pd.Series([mol3d], dtype=oepd.MoleculeDtype()), "pat": ["[OH]"], "col": ["#FF0000"]})
    out = df.chem.highlight_using_column("mol", "pat", color_column="col")
    assert mol3d.GetDimension() == 3 and df["mol"][0] is mol3d
    assert "highlighted_substructures" in out.columns and out["highlighted_substructures"][0].IsValid()


def test_series_molgrid_frame_argument():
    df = _frame(2, MW=[46.0, 78.0])
    grid = df["mol"].chem.molgrid(frame=df)
    assert grid.information_fields == ["MW"]
    assert df["mol"].chem.molgrid().information_fields == []


def test_attach_is_idempotent_and_guarded(monkeypatch):
    from oepandas.pandas_extensions import OESeriesAccessor

    before = OESeriesAccessor.highlight
    pe._attach()
    pe._attach()
    assert OESeriesAccessor.highlight is before or callable(OESeriesAccessor.highlight)
    monkeypatch.setattr(pe, "_MIN_OEPANDAS", (99, 0, 0))
    monkeypatch.setattr(pe, "_ATTACHED", False)
    with pytest.warns(CNotebookWarning, match="pandas integration disabled"):
        pe._attach()
    monkeypatch.setattr(pe, "_MIN_OEPANDAS", (3, 3, 0))
    monkeypatch.setattr(pe, "_ATTACHED", False)
    pe._attach()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py -k "recalculate_depiction_coordinates_works or forwards_kwargs or caller_molecules or none_rows or source_dropped or color_column or frame_argument or attach_is"`
Expected: FAIL

- [ ] **Step 3: Rewrite the accessor half of `cnotebook/pandas_ext.py`**

Replace everything from `_series_highlight` (line 388) to the end of the file with:

```python
from cnotebook.core import columnops
from cnotebook.core.columnops import AlignmentReport

_MIN_OEPANDAS = (3, 3, 0)
_ATTACHED = False


def _require_molecule_series(series: pd.Series, method: str) -> Any:
    if not _is_depictable_molecule_dtype(series.dtype):
        raise TypeError(
            f"{method} only works on molecule columns ({_DEPICTABLE_MOLECULE_DTYPE_MESSAGE}). If this column has "
            "molecules, use series.chem.as_molecule() to convert to a molecule column first."
        )
    return _as_depictable_molecule_array(series.array)


class PandasColumnAdapter:
    """Column adapter over a pandas Series backed by an oepandas array."""

    def __init__(self, series: pd.Series):
        self.series = series
        self.name = str(series.name)
        self.array = _require_molecule_series(series, "column operation")

    def molecules(self) -> list[oechem.OEMolBase | None]:
        return list(self.array)

    def replace_molecules(self, mols: list[oechem.OEMolBase | None]) -> None:
        for position, mol in enumerate(mols):
            self.array[position] = mol

    def get_context(self, *, create: bool) -> CNotebookContext | None:
        ctx = self.array.metadata.get("cnotebook")
        if isinstance(ctx, CNotebookContext):
            return ctx
        if not create:
            return None
        return get_series_context(self.array.metadata, save=True)

    def set_context(self, ctx: CNotebookContext) -> None:
        self.array.metadata["cnotebook"] = ctx

    def clear_context(self) -> None:
        self.array.metadata.pop("cnotebook", None)

    def set_alignment_report(self, report: AlignmentReport) -> None:
        self.array.metadata["cnotebook_alignment_report"] = report


def _series_highlight(self, pattern, *, color=None, style="overlay_default", ref=None, method=None, **align_kwargs) -> None:
    """Highlight *pattern* in every molecule of this series; align when *ref* is given."""
    columnops.highlight(PandasColumnAdapter(self._obj), pattern, color=color, style=style, ref=ref, method=method, **align_kwargs)


def _series_align_depictions(self, ref, method=None, **kwargs) -> AlignmentReport:
    """Align copies of this series' molecules to *ref* and store them in the series."""
    return columnops.align_depictions(PandasColumnAdapter(self._obj), ref, method=method, **kwargs)


def _series_alignment_report(self) -> AlignmentReport | None:
    arr = _require_molecule_series(self._obj, "alignment_report")
    return arr.metadata.get("cnotebook_alignment_report")


def _series_set_render_options(self, **options) -> None:
    """Set render options for this molecule or query series."""
    options = {k: v for k, v in options.items() if v is not _RENDER_OPTION_UNSET}
    if options:
        columnops.set_render_options(PandasColumnAdapter(self._obj), **options)


def _series_reset_depictions(self) -> None:
    if hasattr(self._obj.array, "metadata"):
        columnops.reset_depictions(PandasColumnAdapter(self._obj))


def _series_clear_formatting_rules(self) -> None:
    if hasattr(self._obj.array, "metadata"):
        columnops.clear_formatting_rules(PandasColumnAdapter(self._obj))


def _series_recalculate_depiction_coordinates(self, *, clear_coords=True, add_depiction_hydrogens=True,
                                              perceive_bond_stereo=True, suppress_explicit_hydrogens=True,
                                              orientation=oedepict.OEDepictOrientation_Default) -> None:
    columnops.recalculate_depiction_coordinates(
        PandasColumnAdapter(self._obj), clear_coords=clear_coords, add_depiction_hydrogens=add_depiction_hydrogens,
        perceive_bond_stereo=perceive_bond_stereo, suppress_explicit_hydrogens=suppress_explicit_hydrogens,
        orientation=orientation,
    )


def _molecule_columns(df: pd.DataFrame, molecule_columns, method: str) -> list[Hashable]:
    if molecule_columns is None:
        return [c for c in df.columns if _is_depictable_molecule_dtype(df[c].dtype)]
    names = [molecule_columns] if isinstance(molecule_columns, str) else list(molecule_columns)
    for name in names:
        if name not in df.columns:
            warn(f"{name!r} not found in DataFrame columns ({', '.join(map(str, df.columns))}); skipped by {method}")
        elif not _is_depictable_molecule_dtype(df[name].dtype):
            raise TypeError(f"{method} only works on molecule columns; column {name!r} has dtype {df[name].dtype}")
    return [n for n in names if n in df.columns]


def _dataframe_set_render_options(self, molecule_columns=None, **options) -> None:
    for name in _molecule_columns(self._obj, molecule_columns, "set_render_options"):
        self._obj[name].chem.set_render_options(**options)


def _dataframe_recalculate_depiction_coordinates(self, molecule_columns=None, **options) -> None:
    for name in _molecule_columns(self._obj, molecule_columns, "recalculate_depiction_coordinates"):
        self._obj[name].chem.recalculate_depiction_coordinates(**options)


def _dataframe_reset_depictions(self, molecule_columns=None) -> None:
    for name in _molecule_columns(self._obj, molecule_columns, "reset_depictions"):
        self._obj[name].chem.reset_depictions()


def _dataframe_clear_formatting_rules(self, molecule_columns=None) -> None:
    for name in _molecule_columns(self._obj, molecule_columns, "clear_formatting_rules"):
        self._obj[name].chem.clear_formatting_rules()


def _dataframe_highlight(self, molecule_column, pattern, *, color=None, style="overlay_default") -> None:
    if molecule_column not in self._obj.columns:
        raise ValueError(f"Column {molecule_column!r} not found in DataFrame columns")
    self._obj[molecule_column].chem.highlight(pattern, color=color, style=style)


def _dataframe_copy_molecules(self, source_column, dest_column) -> pd.DataFrame:
    if source_column not in self._obj.columns:
        raise ValueError(f"Column {source_column!r} not found in DataFrame columns")
    if not isinstance(self._obj[source_column].dtype, oepd.MoleculeDtype):
        raise TypeError(f"copy_molecules only works on molecule columns; {source_column!r} has dtype {self._obj[source_column].dtype}")
    self._obj[dest_column] = self._obj[source_column].chem.copy_molecules()
    return self._obj


def _display_column(depictions: list, index) -> pd.Series:
    arr = oepd.DisplayArray([d.display if d is not None else None for d in depictions],
                            metadata={"cnotebook_depictions": depictions})
    return pd.Series(arr, index=index, dtype=oepd.DisplayDtype())


def _dataframe_highlight_using_column(self, molecule_column, pattern_column, *, highlighted_column="highlighted_substructures",
                                      color=None, color_column=None, style="overlay_default", inplace=False) -> pd.DataFrame:
    df = self._obj if inplace else self._obj.copy()
    for name in (molecule_column, pattern_column) + ((color_column,) if color_column else ()):
        if name not in df.columns:
            raise KeyError(f"{name!r} not found in DataFrame columns")
    arr = _require_molecule_series(df[molecule_column], "highlight_using_column")
    ctx = get_series_context(arr.metadata)
    colors = list(df[color_column]) if color_column else ([color] * len(df) if color is not None else None)
    depictions = columnops.build_highlight_column(list(arr), list(df[pattern_column]), colors=colors, style=style, ctx=ctx)
    df[highlighted_column] = _display_column(depictions, df.index)
    return df


def _dataframe_fingerprint_similarity(self, molecule_column, ref=None, *, tanimoto_column="fingerprint_tanimoto",
                                      reference_similarity_column="reference_similarity", target_similarity_column="target_similarity",
                                      fptype="tree", num_bits=4096, min_distance=0, max_distance=4,
                                      atom_type=oegraphsim.OEFPAtomType_DefaultTreeAtom,
                                      bond_type=oegraphsim.OEFPBondType_DefaultTreeBond, inplace=False) -> pd.DataFrame:
    df = self._obj if inplace else self._obj.copy()
    if molecule_column not in df.columns:
        raise KeyError(f"Molecule column not found in DataFrame: {molecule_column}")
    if not isinstance(df[molecule_column].dtype, oepd.MoleculeDtype):
        raise TypeError(f"Column {molecule_column!r} does not have dtype oepandas.MoleculeDtype")
    arr = df[molecule_column].array
    ctx = get_series_context(arr.metadata)
    result = columnops.fingerprint_similarity(list(arr), ref, fptype=fptype, num_bits=num_bits, min_distance=min_distance,
                                              max_distance=max_distance, atom_type=atom_type, bond_type=bond_type, ctx=ctx)
    df[tanimoto_column] = pd.Series([float("nan") if t is None else t for t in result.tanimotos], index=df.index, dtype=float)
    df[reference_similarity_column] = _display_column(result.reference, df.index)
    df[target_similarity_column] = _display_column(result.target, df.index)
    return df


def _series_molgrid(self, frame=None, title=True, tooltip_fields=None, **kwargs):
    """Interactive grid of this series' molecules; pass *frame* to include its other columns."""
    from cnotebook.grid import MolGrid

    return MolGrid(list(self._obj), dataframe=frame, mol_col=self._obj.name if frame is not None else None,
                   title=title, tooltip_fields=tooltip_fields, **kwargs)


def _dataframe_molgrid(self, mol_col, title=True, tooltip_fields=None, **kwargs):
    from cnotebook.grid import MolGrid

    return MolGrid(list(self._obj[mol_col]), dataframe=self._obj, mol_col=mol_col, title=title,
                   tooltip_fields=tooltip_fields, **kwargs)


def _attach() -> None:
    """Attach cnotebook methods to the oepandas accessors (idempotent, version-guarded)."""
    global _ATTACHED
    if _ATTACHED:
        return
    try:
        version = tuple(int(part) for part in oepd.__version__.split(".")[:3])
        if version < _MIN_OEPANDAS:
            raise ImportError(f"oepandas {oepd.__version__} is older than {'.'.join(map(str, _MIN_OEPANDAS))}")
        from oepandas.pandas_extensions import OEDataFrameAccessor, OESeriesAccessor
    except (ImportError, AttributeError, ValueError) as exc:
        warn(f"cnotebook pandas integration disabled: {exc}")
        return
    for name, func in {
        "highlight": _series_highlight, "align_depictions": _series_align_depictions,
        "set_render_options": _series_set_render_options, "reset_depictions": _series_reset_depictions,
        "clear_formatting_rules": _series_clear_formatting_rules,
        "recalculate_depiction_coordinates": _series_recalculate_depiction_coordinates, "molgrid": _series_molgrid,
    }.items():
        setattr(OESeriesAccessor, name, func)
    OESeriesAccessor.alignment_report = property(_series_alignment_report)  # type: ignore[attr-defined]
    for name, func in {
        "set_render_options": _dataframe_set_render_options,
        "recalculate_depiction_coordinates": _dataframe_recalculate_depiction_coordinates,
        "reset_depictions": _dataframe_reset_depictions, "clear_formatting_rules": _dataframe_clear_formatting_rules,
        "highlight": _dataframe_highlight, "copy_molecules": _dataframe_copy_molecules,
        "highlight_using_column": _dataframe_highlight_using_column,
        "fingerprint_similarity": _dataframe_fingerprint_similarity, "molgrid": _dataframe_molgrid,
    }.items():
        setattr(OEDataFrameAccessor, name, func)
    _ATTACHED = True


_attach()
```

Remove the now-unused `ColorBondByOverlapScore` class and `_fingerprint_overlap_tag` from `pandas_ext.py` (they live in `columnops`), and the `from copy import copy as shallow_copy` import.

- [ ] **Step 4: Update existing tests**

In `tests/test_pandas_ext.py`: the two tests at lines 1216-1281 that expect `TypeError`/`RuntimeError` from `recalculate_depiction_coordinates` now assert success and a `CNotebookWarning` for a missing column; `TestColorBondByOverlapScore` imports the class from `cnotebook.core.columnops`; any `caplog` assertion on accessor warnings becomes `pytest.warns(CNotebookWarning)`; tests asserting `align_depictions` returns `None` now accept an `AlignmentReport`.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py tests/test_molgrid_pandas.py tests/test_init.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/pandas_ext.py tests/test_pandas_ext.py
git commit -m "refactor: pandas accessors delegate to column operations with copy-and-commit semantics"
```

### Task 14: pandas Styler helper

**Risk tier:** high — produces HTML from user data; escaping is part of the contract.

**Files:**
- Modify: `cnotebook/pandas_ext.py` (add `_dataframe_style`, register in `_attach`)
- Test: `tests/test_pandas_ext.py`

**Interfaces:**
- Produces: `df.chem.style() -> pandas.io.formats.style.Styler`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_pandas_ext.py`)

```python
def test_style_formats_each_molecule_column_with_its_own_context():
    df = _frame(1)
    df["png"] = df["mol"].chem.copy_molecules()
    df["mol"].chem.set_render_options(image_format="svg")
    df["png"].chem.set_render_options(image_format="png", device_pixel_ratio=1.0)
    html = df.chem.style().to_html()
    assert "<svg" in html and "data:image/png" in html


def test_style_escapes_ordinary_values_and_labels():
    df = _frame(1, **{"<b>bad</b>": ["<script>alert(1)</script>"]})
    df.index = ["<i>row</i>"]
    html = df.chem.style().to_html()
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html
    assert "<b>bad</b>" not in html and "&lt;b&gt;bad&lt;/b&gt;" in html
    assert "<i>row</i>" not in html and "&lt;i&gt;row&lt;/i&gt;" in html
    assert "<img" in html or "<svg" in html
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py -k "style_"`
Expected: FAIL (`AttributeError: 'OEDataFrameAccessor' object has no attribute 'style'`)

- [ ] **Step 3: Implement** (add to `cnotebook/pandas_ext.py` before `_attach`)

```python
def _dataframe_style(self):
    """A pandas Styler with molecule cells rendered by cnotebook and everything else escaped.

    :returns: ``pandas.io.formats.style.Styler``.
    """
    df = self._obj
    adapter = PandasFrameAdapter(df)
    styler = df.style
    ordinary = [label for pos, label in enumerate(adapter.columns()) if adapter.kind(pos) is ColumnKind.OTHER]
    if ordinary:
        styler = styler.format(escape="html", subset=ordinary)
    styler = styler.format_index(escape="html", axis=0).format_index(escape="html", axis=1)
    for pos, label in enumerate(adapter.columns()):
        kind = adapter.kind(pos)
        if kind is ColumnKind.OTHER:
            continue
        column_ctx = adapter.context(pos)
        styler = styler.format(lambda value, _kind=kind, _ctx=column_ctx: cell_html(_kind, value, _ctx), subset=[label], escape=None)
    return styler
```

Register it in `_attach()`'s DataFrame mapping: `"style": _dataframe_style`.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_pandas_ext.py -k "style_"`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/pandas_ext.py tests/test_pandas_ext.py
git commit -m "feat: df.chem.style() renders molecule cells inside an escaped pandas Styler"
```
### Task 15: oepolars 0.4.0: tokened dtypes, `with_token`, method registration

**Risk tier:** standard — upstream package change with its own release; all code below.

**Files (repo `/Users/johnss51/Development/python/oepolars`, branch `feat/dtype-tokens`):**
- Modify: `oepolars/types/molecule.py`, `oepolars/types/display.py`, `oepolars/types/design_unit.py`, `oepolars/namespaces/dataframe.py`, `oepolars/namespaces/series.py`, `oepolars/__init__.py`, `CHANGELOG.md` (if present), `README.md`
- Create: `oepolars/extensions.py`
- Test: `tests/test_types_tokens.py`, `tests/test_extensions.py` (new)

**Interfaces:**
- Produces: `MoleculeType(token: str | None = None)`, `DisplayType(token=None)`, `DesignUnitType(token=None)` each with `.token` property; `df.chem.with_token(column: str, token: str | None) -> pl.DataFrame`; `series.chem.token -> str | None`; `oepolars.extensions.register_series_method(name, func, *, overwrite=False)`, `register_dataframe_method(name, func, *, overwrite=False)`; version `0.4.0`.

- [ ] **Step 1: Create the branch and write the failing tests**

```bash
cd /Users/johnss51/Development/python/oepolars && git checkout -b feat/dtype-tokens
```

`tests/test_types_tokens.py`:

```python
import polars as pl
import pytest
from openeye import oechem

import oepolars as oeplr


def _mols(n):
    out = []
    for _ in range(n):
        m = oechem.OEGraphMol()
        oechem.OESmilesToMol(m, "CCO")
        out.append(m)
    return out


def _frame(token, n=3):
    return pl.DataFrame([
        pl.Series("mol", _mols(n), dtype=oeplr.MoleculeType(token)),
        pl.Series("x", list(range(n))),
    ])


def test_token_property_and_default():
    assert oeplr.MoleculeType().token is None
    assert oeplr.MoleculeType("abc").token == "abc"
    assert oeplr.DisplayType("d").token == "d" and oeplr.DesignUnitType("u").token == "u"
    assert isinstance(oeplr.MoleculeType("abc"), oeplr.MoleculeType)


@pytest.mark.parametrize(
    "op",
    [
        lambda df: df.filter(pl.col("x") > 0),
        lambda df: df.select(pl.col("mol").alias("m2")).rename({"m2": "mol"}),
        lambda df: df.with_columns(y=pl.col("x") * 2),
        lambda df: df.sort("x", descending=True),
        lambda df: df.head(2),
        lambda df: pl.concat([df, df]),
        lambda df: df.join(pl.DataFrame({"x": [0, 1, 2], "z": [1, 2, 3]}), on="x"),
        lambda df: pl.DataFrame([df.get_column("mol")]),
    ],
)
def test_token_survives_frame_operations(op):
    out = op(_frame("tok"))
    dtype = out.schema["mol"]
    assert isinstance(dtype, oeplr.MoleculeType) and dtype.token == "tok"


def test_series_token_and_with_token():
    df = _frame("one")
    assert df.get_column("mol").chem.token == "one"
    retagged = df.chem.with_token("mol", "two")
    assert retagged.schema["mol"].token == "two" and df.schema["mol"].token == "one"
    assert retagged.get_column("mol")[0] is df.get_column("mol")[0]
    cleared = retagged.chem.with_token("mol", None)
    assert cleared.schema["mol"].token is None
    with pytest.raises(TypeError):
        df.chem.with_token("x", "nope")


def test_mixed_tokens_cannot_concat_but_cleared_frames_can():
    with pytest.raises(pl.exceptions.SchemaError):
        pl.concat([_frame("a", 1), _frame("b", 1)])
    a = _frame("a", 1).chem.with_token("mol", None)
    b = _frame("b", 1).chem.with_token("mol", None)
    assert len(pl.concat([a, b])) == 2
```

`tests/test_extensions.py`:

```python
import polars as pl
import pytest

import oepolars as oeplr
from oepolars import extensions


def test_register_methods_and_overwrite_guard():
    def greet(self):
        return f"hello {self._series.name}"

    extensions.register_series_method("greet_probe", greet)
    s = pl.Series("m", [], dtype=oeplr.MoleculeType())
    assert s.chem.greet_probe() == "hello m"
    with pytest.raises(ValueError):
        extensions.register_series_method("greet_probe", greet)
    extensions.register_series_method("greet_probe", lambda self: "again", overwrite=True)
    assert s.chem.greet_probe() == "again"

    def width(self):
        return self._df.width

    extensions.register_dataframe_method("width_probe", width)
    assert pl.DataFrame({"a": [1]}).chem.width_probe() == 1
```

- [ ] **Step 2: Run the tests to verify they fail**

Run (from the oepolars repo): `/Users/johnss51/Development/python/cnotebook/venv/bin/python -m pytest -q tests/test_types_tokens.py tests/test_extensions.py`
Expected: FAIL (`TypeError: __init__() takes 1 positional argument`, `ImportError: extensions`)

- [ ] **Step 3: Implement**

`oepolars/types/molecule.py` (same pattern for `display.py` with `"display"`/`DisplayType` and `design_unit.py` with `"design_unit"`/`DesignUnitType`):

```python
class MoleculeType(pl.BaseExtension):
    """Extension dtype for columns of OpenEye molecules.

    :param token: Opaque per-column token stored in the dtype metadata; it survives
        polars frame operations and lets clients key column-level settings.
    """

    def __init__(self, token: str | None = None) -> None:
        super().__init__("molecule", pl.Object, token)

    @property
    def token(self) -> str | None:
        """The per-column token, or ``None``."""
        return self.ext_metadata()


pl.register_extension_type("molecule", MoleculeType)
```

`oepolars/namespaces/dataframe.py` (inside `DataFrameChemNamespace`):

```python
    def with_token(self, column: str, token: str | None) -> pl.DataFrame:
        """Return a frame whose *column* carries *token* in its dtype metadata.

        Extension columns cannot be cast, so the column is rebuilt from its values;
        the Python objects are shared, not copied.

        :param column: Name of a MoleculeType, DisplayType or DesignUnitType column.
        :param token: New token, or ``None`` to clear it.
        :returns: The new frame.
        :raises TypeError: If *column* is not an OpenEye extension column.
        """
        from oepolars.types import DesignUnitType, DisplayType, MoleculeType

        dtype = self._df.schema[column]
        if not isinstance(dtype, (MoleculeType, DisplayType, DesignUnitType)):
            raise TypeError(f"Column {column!r} has dtype {dtype}; with_token needs an OpenEye extension column")
        series = pl.Series(column, self._df.get_column(column).to_list(), dtype=type(dtype)(token))
        return self._df.with_columns(series)
```

`oepolars/namespaces/series.py` (inside `SeriesChemNamespace`):

```python
    @property
    def token(self) -> str | None:
        """The per-column token from the dtype metadata, or ``None``."""
        return getattr(self._series.dtype, "token", None)
```

`oepolars/extensions.py`:

```python
"""Public hooks for packages that add methods to the ``chem`` namespaces."""

from __future__ import annotations

from typing import Any, Callable

from oepolars.namespaces.dataframe import DataFrameChemNamespace
from oepolars.namespaces.series import SeriesChemNamespace


def _register(cls: type, name: str, func: Callable[..., Any], overwrite: bool) -> None:
    if hasattr(cls, name) and not overwrite:
        raise ValueError(f"{cls.__name__} already defines {name!r}; pass overwrite=True to replace it")
    setattr(cls, name, func)


def register_series_method(name: str, func: Callable[..., Any], *, overwrite: bool = False) -> None:
    """Expose *func* as ``series.chem.<name>``.

    :param name: Method name.
    :param func: Function taking the namespace instance (``self._series`` is the Series).
    :param overwrite: Replace an existing attribute instead of raising.
    :raises ValueError: If *name* exists and *overwrite* is false.
    """
    _register(SeriesChemNamespace, name, func, overwrite)


def register_dataframe_method(name: str, func: Callable[..., Any], *, overwrite: bool = False) -> None:
    """Expose *func* as ``df.chem.<name>`` (``self._df`` is the DataFrame)."""
    _register(DataFrameChemNamespace, name, func, overwrite)
```

`oepolars/__init__.py`: add `from oepolars import extensions  # noqa: E402` after the namespaces import and `"extensions"` to `__all__`. Grep the package for `== MoleculeType()`-style comparisons (none exist today) and add a test asserting `isinstance` is used: the tests above already exercise tokened dtypes end to end.

Bump the version: `cd /Users/johnss51/Development/python/oepolars && /Users/johnss51/Applications/micromamba/envs/main/bin/vrzn -y set 0.4.0` (the repo has `vrzn.toml`). Add a `## [0.4.0]` entry to `CHANGELOG.md` (create the file with the Keep a Changelog header if absent) listing the token parameter, `with_token`, `series.chem.token`, `oepolars.extensions`, and the concat limitation for differing tokens. Document `with_token` and the extension hooks in `README.md` under the namespace section.

- [ ] **Step 4: Run the oepolars suite**

Run: `/Users/johnss51/Development/python/cnotebook/venv/bin/python -m pytest -q tests`
Expected: PASS

- [ ] **Step 5: Commit (oepolars repo)**

```bash
git add oepolars tests CHANGELOG.md README.md
git commit -m "feat: per-column tokens on extension dtypes, with_token, and method registration hooks"
```

The `0.4.0` tag and push are collected in Task 40.

### Task 16: polars adapter, part 1: token registry and frame rendering

**Risk tier:** high — owns the polars HTML rendering surface (escaping) and the token registry other code trusts; the legacy id-keyed store stays as a fallback until Task 17.

**Files:**
- Modify: `cnotebook/polars_ext.py` (lines 43-342: registry, formatter factories, `render_polars_dataframe`), `pyproject.toml` (`polars` extra floor `oepolars>=0.4.0`, `polars>=1.44.1`)
- Test: `tests/test_polars_ext.py` (`TestPolarsDataFrameRendering`, `TestPolarsCreateDispFormatter`; new tests)

**Interfaces:**
- Consumes: `render_table`, `polars_row_window`, `ColumnKind`, formatters, oepolars 0.4 `.token`.
- Produces: `ColumnState(context, alignment_report=None)`; `new_token() -> str`; `store_state(token, state)`; `state_for_token(token) -> ColumnState | None`; `context_for_token(token) -> CNotebookContext | None`; `clear_column_contexts()`; `classify_dtype(dtype) -> ColumnKind`; `configured_max_rows() -> int | None`; `PolarsFrameAdapter(df, *, ctx=None)`; `render_polars_dataframe(df, formatters=None, col_space=None, ctx=None, max_rows=None) -> str`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_polars_ext.py`)

```python
import polars as pl
import pytest
from openeye import oechem

import oepolars as oeplr
import cnotebook.polars_ext as pe
from cnotebook.core.context import CNotebookContext, create_local_context


def _mols(n, smiles="c1ccccc1O"):
    out = []
    for i in range(n):
        m = oechem.OEGraphMol()
        oechem.OESmilesToMol(m, smiles)
        m.SetTitle(f"m{i}")
        out.append(m)
    return out


def _pframe(n=3, token=None, **extra):
    cols = [pl.Series("mol", _mols(n), dtype=oeplr.MoleculeType(token))]
    for name, values in extra.items():
        cols.append(pl.Series(name, values))
    return pl.DataFrame(cols)


def test_render_polars_truncates_per_config():
    df = pl.DataFrame({"a": list(range(100))})
    with pl.Config(tbl_rows=6):
        html = pe.render_polars_dataframe(df)
    assert html.count("<tr>") == 6 + 1 + 1  # 6 rows + ellipsis + dtype header row (data rows use <tr>)
    assert pe.render_polars_dataframe(df, max_rows=0).count("<td>") == 100
    with pl.Config(tbl_rows=-1):
        assert pe.render_polars_dataframe(df).count("<td>") == 100


def test_configured_max_rows_handles_unset():
    with pl.Config(tbl_rows=7):
        assert pe.configured_max_rows() == 7
    assert pe.configured_max_rows() in (None, 10) or isinstance(pe.configured_max_rows(), int)


def test_render_polars_resolves_context_by_token():
    token = pe.new_token()
    ctx = create_local_context()
    ctx.image_format = "svg"
    ctx.width = 111
    pe.store_state(token, pe.ColumnState(ctx))
    html = pe.render_polars_dataframe(_pframe(1, token=token))
    assert "<svg" in html and "min-width: 111px" in html
    assert "molecule" in html  # dtype header row


def test_render_polars_escapes_and_honours_formatters():
    df = _pframe(1, note=["a&b<c>"], **{"<h>": ["x"]})
    html = pe.render_polars_dataframe(df, formatters={"note": lambda v: f"[{v}]"})
    assert "[a&amp;b&lt;c&gt;]" in html and "&lt;h&gt;" in html and "<h>" not in html


def test_render_polars_none_and_invalid_cells():
    df = pl.DataFrame([pl.Series("mol", [None, oechem.OEGraphMol(), *_mols(1)], dtype=oeplr.MoleculeType())])
    html = pe.render_polars_dataframe(df)
    assert "Empty Molecule" in html and html.count("<td>") == 3


def test_registry_is_bounded_and_clearable():
    pe.clear_column_contexts()
    for _ in range(pe._MAX_STATES + 5):
        pe.store_state(pe.new_token(), pe.ColumnState(create_local_context()))
    assert len(pe._STATES) == pe._MAX_STATES
    pe.clear_column_contexts()
    assert len(pe._STATES) == 0 and pe.context_for_token("missing") is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_polars_ext.py -k "truncates_per_config or configured_max_rows or by_token or honours_formatters or none_and_invalid_cells or bounded"`
Expected: FAIL

- [ ] **Step 3: Implement** (replace lines 43-342 of `cnotebook/polars_ext.py`; keep the legacy `_dataframe_column_contexts` block and its two helpers below the new code until Task 17)

```python
import html as _html
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from typing import Hashable

from cnotebook.core import formatters as _fmt
from cnotebook.core.columnops import AlignmentReport
from cnotebook.core.errors import warn
from cnotebook.core.table import ColumnKind, RowWindow, polars_row_window, render_table


@dataclass
class ColumnState:
    """Per-token column state."""

    context: CNotebookContext
    alignment_report: AlignmentReport | None = None


_STATES: "OrderedDict[str, ColumnState]" = OrderedDict()
_MAX_STATES = 10_000


def new_token() -> str:
    """Mint a fresh column token."""
    return uuid.uuid4().hex


def store_state(token: str, state: ColumnState) -> None:
    """Store *state* under *token*, evicting the oldest entries beyond the cap."""
    _STATES[token] = state
    _STATES.move_to_end(token)
    while len(_STATES) > _MAX_STATES:
        _STATES.popitem(last=False)


def state_for_token(token: str | None) -> ColumnState | None:
    """Return the state for *token*, or ``None`` when unknown."""
    if token is None:
        return None
    state = _STATES.get(token)
    if state is not None:
        _STATES.move_to_end(token)
    return state


def context_for_token(token: str | None) -> CNotebookContext | None:
    state = state_for_token(token)
    return state.context if state is not None else None


def clear_column_contexts() -> None:
    """Forget every stored column state (tokens on frames then resolve to fresh local contexts)."""
    _STATES.clear()


def classify_dtype(dtype: Any) -> ColumnKind:
    """Map a polars dtype to a :class:`ColumnKind`."""
    if isinstance(dtype, oeplr.MoleculeType):
        return ColumnKind.MOLECULE
    if isinstance(dtype, oeplr.DisplayType):
        return ColumnKind.DISPLAY
    if isinstance(dtype, oeplr.DesignUnitType):
        return ColumnKind.DESIGN_UNIT
    return ColumnKind.OTHER


def configured_max_rows() -> int | None:
    """polars' configured table row limit, or ``None`` when unset."""
    value = pl.Config.state(if_set=True).get("POLARS_FMT_MAX_ROWS")
    return int(value) if value is not None else None


class PolarsFrameAdapter:
    """Frame adapter over a polars DataFrame."""

    def __init__(self, df: pl.DataFrame, *, ctx: CNotebookContext | None = None,
                 formatters: dict[Hashable, Any] | None = None):
        self.df = df
        self._ctx = ctx
        self._formatters = dict(formatters or {})
        self._labels: list[Hashable] = list(df.columns)
        self._series = [df.to_series(pos) for pos in range(df.width)]
        self._kinds = [classify_dtype(s.dtype) for s in self._series]

    def columns(self) -> list[Hashable]:
        return list(self._labels)

    def kind(self, pos: int) -> ColumnKind:
        return self._kinds[pos]

    def nrows(self) -> int:
        return len(self.df)

    def context(self, pos: int) -> CNotebookContext:
        if self._ctx is not None:
            return self._ctx
        token = getattr(self._series[pos].dtype, "token", None)
        ctx = context_for_token(token)
        if ctx is not None:
            return ctx
        legacy = get_dataframe_column_context(self.df, str(self._labels[pos]))  # removed in Task 17
        return legacy if legacy is not None else create_local_context()

    def window(self, max_rows: int | None) -> RowWindow:
        return polars_row_window(len(self.df), max_rows, configured_max_rows())

    def cell(self, row: int, pos: int) -> Any:
        return self._series[pos][row]

    def other_cell_text(self, row: int, pos: int) -> str:
        value = self._series[pos][row]
        formatter = self._formatters.get(self._labels[pos])
        if formatter is not None:
            return str(formatter(value))
        return "null" if value is None else str(value)

    def index_text(self, row: int) -> str | None:
        return None

    def header_extra_rows(self) -> list[list[str]]:
        return [[str(dtype) for dtype in self.df.dtypes]]


def create_mol_formatter(*, ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    return lambda value: _fmt.molecule_cell_html(value, ctx)


@pass_cnotebook_context
def create_disp_formatter(*, callbacks: list[typing.Callable[[oedepict.OE2DMolDisplay], None]] | None = None,
                          ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    if callbacks is not None:
        ctx = ctx.copy()
        ctx.reset_callbacks()
        for callback in callbacks:
            ctx.add_callback(callback)
    return lambda value: _fmt.display_cell_html(value, ctx)


def create_du_formatter(*, ctx: CNotebookContext) -> typing.Callable[[Any], str]:
    return lambda value: _fmt.design_unit_cell_html(value, ctx)


def escape_formatter(obj: typing.Any) -> str:
    return _html.escape("" if obj is None else str(obj))


def render_polars_dataframe(
    df: pl.DataFrame,
    formatters: dict | None = None,
    col_space: dict[str, float | int] | None = None,
    ctx: CNotebookContext | None = None,
    max_rows: int | None = None,
) -> str:
    """Render a polars DataFrame with molecule-aware cells.

    :param df: Frame to render (never modified).
    :param formatters: Optional formatters for ordinary columns (output is escaped).
    :param col_space: Accepted for compatibility; molecule columns take their width from their context.
    :param ctx: Overrides every column context when given.
    :param max_rows: ``None`` for polars' configured limit, ``<= 0`` for all rows, else the row budget.
    :returns: HTML table with a dtype header row.
    """
    del col_space
    return render_table(PolarsFrameAdapter(df, ctx=ctx, formatters=formatters), ctx=ctx, max_rows=max_rows)
```

In `pyproject.toml` set the `polars` extra to `["polars>=1.44.1", "oepolars>=0.4.0"]` and the same two floors inside `dataframes`.

- [ ] **Step 4: Update existing tests**

`TestPolarsDataFrameRendering.test_render_empty_dataframe` and `test_render_with_null_molecules` may assert exact markup; adjust to the new table (dtype header row present, `null` text for missing values). `TestPolarsCreateDispFormatter` tests that patch `cnotebook.polars_ext.oedisp_to_html` now patch `cnotebook.core.formatters.oeimage_to_html`.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_polars_ext.py tests/test_molgrid_polars.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/polars_ext.py pyproject.toml tests/test_polars_ext.py
git commit -m "feat: token registry and table-plan rendering for polars frames"
```

### Task 17: polars adapter, part 2: copy-on-write accessors returning frames

**Risk tier:** standard — public polars accessor contract changes (returns frames).

**Files:**
- Modify: `cnotebook/polars_ext.py` (accessor functions from `_series_highlight` to the molgrid accessors; remove the legacy store and its fallback), `cnotebook/core/context.py` (add `CNotebookContext.clone()`)
- Test: `tests/test_polars_ext.py` (classes listed in Step 4; new tests), `tests/test_context.py`

**Interfaces:**
- Produces: `CNotebookContext.clone() -> CNotebookContext` (preserves deferred state and scope); `PolarsColumnAdapter(df, column)` with `frame` property; `fork_column(df, column, method) -> PolarsColumnAdapter` (new token, copied state); `_attach()` (idempotent, `oepolars>=0.4.0`, uses `oepolars.extensions`); DataFrame accessors `highlight`, `set_render_options`, `reset_depictions`, `clear_formatting_rules`, `align_depictions`, `alignment_report`, `copy_molecules`, `highlight_using_column`, `fingerprint_similarity`, `recalculate_depiction_coordinates`, `molgrid` and Series accessors `align_depictions -> pl.Series`, `molgrid`, all with the return types in spec B6.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_polars_ext.py`)

```python
import gc

from cnotebook.core.columnops import AlignmentReport
from cnotebook.core.context import DEFERRED, cnotebook_context
from cnotebook.core.errors import CNotebookWarning


def test_context_clone_preserves_deferral():
    local = create_local_context()
    local.width = 50
    clone = local.clone()
    assert clone.scope == "local" and clone.width == 50 and clone._image_format.is_deferred
    g = cnotebook_context.get()
    saved = g.image_format
    try:
        g.image_format = "svg"
        assert clone.image_format == "svg"
    finally:
        g.image_format = saved


def test_highlight_returns_new_frame_and_survives_filter():
    df = _pframe(3, x=[1, 2, 3])
    out = df.chem.highlight("mol", "c1ccccc1")
    assert out is not df and df.schema["mol"].token is None
    token = out.schema["mol"].token
    assert token and len(pe.context_for_token(token).callbacks) == 1
    filtered = out.filter(pl.col("x") > 1)
    assert filtered.schema["mol"].token == token
    assert pe.render_polars_dataframe(filtered).count("<svg") + pe.render_polars_dataframe(filtered).count("<img") == 2


def test_context_changes_do_not_leak_to_sibling_frames():
    base = _pframe(2).chem.set_render_options("mol", image_format="svg")
    sibling = base.filter(pl.col("mol").is_not_null())
    changed = base.chem.set_render_options("mol", width=321)
    assert changed.schema["mol"].token != base.schema["mol"].token
    assert pe.context_for_token(sibling.schema["mol"].token).width == 0
    assert pe.context_for_token(changed.schema["mol"].token).width == 321


def test_reset_and_clear_return_frames():
    out = _pframe(1).chem.highlight("mol", "[OH]")
    cleared = out.chem.clear_formatting_rules("mol")
    assert pe.context_for_token(cleared.schema["mol"].token).callbacks == ()
    reset = cleared.chem.reset_depictions("mol")
    assert reset.schema["mol"].token is None


def test_align_depictions_accepts_smarts_ref_without_mutation():
    df = _pframe(2)
    originals = df.get_column("mol").to_list()
    out = df.chem.align_depictions("mol", "c1ccccc1")
    report = out.chem.alignment_report("mol")
    assert isinstance(report, AlignmentReport) and report.aligned == 2
    assert all(m.GetDimension() == 0 for m in originals)
    assert all(m.GetDimension() == 2 for m in out.get_column("mol").to_list())
    series = df.get_column("mol").chem.align_depictions(oechem.OESubSearch("c1ccccc1"))
    assert isinstance(series, pl.Series) and series.dtype.token is not None


def test_reset_depictions_keeps_sibling_state():
    base = _pframe(2).chem.highlight("mol", "[OH]")
    sibling = base.filter(pl.col("mol").is_not_null())
    reset = base.chem.reset_depictions("mol")
    assert reset.schema["mol"].token is None
    assert len(pe.context_for_token(sibling.schema["mol"].token).callbacks) == 1


def test_generated_display_columns_carry_copied_context():
    base = _pframe(1, x=["[OH]"]).chem.set_render_options("mol", image_format="svg", width=133)
    out = base.chem.highlight_using_column("mol", "x")
    token = out.schema["highlighted_substructures"].token
    assert token and token != base.schema["mol"].token
    assert pe.context_for_token(token).width == 133
    sim = base.chem.fingerprint_similarity("mol")
    assert pe.context_for_token(sim.schema["target_similarity"].token).image_format == "svg"


def test_copy_molecules_mints_new_token():
    base = _pframe(1).chem.highlight("mol", "[OH]")
    out = base.chem.copy_molecules("mol", "copy")
    assert out.schema["copy"].token not in (None, base.schema["mol"].token)
    assert out.get_column("copy")[0] is not out.get_column("mol")[0]


def test_highlight_using_column_and_color_column_keep_owners():
    df = pl.DataFrame([
        pl.Series("mol", _mols(2), dtype=oeplr.MoleculeType()),
        pl.Series("pat", ["c1ccccc1", None]),
        pl.Series("col", ["#00FF00", None]),
    ])
    out = df.chem.highlight_using_column("mol", "pat", color_column="col").drop("mol")
    del df
    gc.collect()
    html = pe.render_polars_dataframe(out)
    assert html.count("<img") + html.count("<svg") == 2


def test_fingerprint_similarity_displays_keep_molecules():
    df = pl.DataFrame([pl.Series("mol", [*_mols(1), None, *_mols(1, "c1ccccc1OC")], dtype=oeplr.MoleculeType())])
    out = df.chem.fingerprint_similarity("mol").drop("mol")
    del df
    gc.collect()
    assert out["fingerprint_tanimoto"][1] is None and out["fingerprint_tanimoto"][0] == pytest.approx(1.0)
    html = pe.render_polars_dataframe(out)
    assert html.count("<img") + html.count("<svg") == 4


def test_polars_attach_is_idempotent_and_guarded(monkeypatch):
    pe._attach()
    pe._attach()
    monkeypatch.setattr(pe, "_MIN_OEPOLARS", (99, 0, 0))
    monkeypatch.setattr(pe, "_ATTACHED", False)
    with pytest.warns(CNotebookWarning, match="polars integration disabled"):
        pe._attach()
    monkeypatch.setattr(pe, "_MIN_OEPOLARS", (0, 4, 0))
    monkeypatch.setattr(pe, "_ATTACHED", False)
    pe._attach()
    assert not hasattr(pe, "_dataframe_column_contexts")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_polars_ext.py -k "clone or new_frame or sibling or reset_and_clear or smarts_ref or mints_new_token or keep_owners or keep_molecules or attach_is or copied_context"`
Expected: FAIL

- [ ] **Step 3: Add `clone()` to `CNotebookContext`** (`cnotebook/core/context.py`, next to `copy`)

```python
    def clone(self) -> "CNotebookContext":
        """Copy this context keeping deferred options deferred and the same scope.

        Unlike :meth:`copy`, which resolves every option to a concrete value.
        """
        def raw(value: "DeferredValue[Any]") -> Any:
            return DEFERRED if value.is_deferred else value.get()

        return CNotebookContext(
            width=raw(self._width), height=raw(self._height), min_width=raw(self._min_width),
            min_height=raw(self._min_height), max_width=raw(self._max_width), max_height=raw(self._max_height),
            structure_scale=raw(self._structure_scale), auto_scale=raw(self._auto_scale),
            atom_label_font_scale=raw(self._atom_label_font_scale), title_font_scale=raw(self._title_font_scale),
            image_format=raw(self._image_format), bond_width_scaling=raw(self._bond_width_scaling),
            callbacks=(DEFERRED if self._callbacks.is_deferred else list(self._callbacks.get())),
            title=raw(self._title), max_heavy_atoms=raw(self._max_heavy_atoms),
            device_pixel_ratio=raw(self._device_pixel_ratio), scope=self._scope,
        )
```

- [ ] **Step 4: Rewrite the accessor half of `cnotebook/polars_ext.py`**

Delete `_dataframe_column_contexts`, `_cleanup_dead_contexts`, `get_dataframe_column_context`, `set_dataframe_column_context`, the `ColorBondByOverlapScore` class, `_fingerprint_overlap_tag`, and the legacy fallback lines in `PolarsFrameAdapter.context` (return `create_local_context()` when the token is unknown). Replace everything from `_series_highlight` to the end of the file (keeping `register_polars_formatters`) with:

```python
from cnotebook.core import columnops

_MIN_OEPOLARS = (0, 4, 0)
_ATTACHED = False
_TOKENED = (oeplr.MoleculeType, oeplr.DisplayType, oeplr.DesignUnitType)


def _require_molecule(df: pl.DataFrame, column: str, method: str) -> None:
    if column not in df.columns:
        raise ValueError(f"Column {column!r} not found in DataFrame columns ({', '.join(df.columns)})")
    if not isinstance(df.schema[column], oeplr.MoleculeType):
        raise TypeError(f"{method} only works on molecule columns (oepolars.MoleculeType). Column {column!r} has type {df.schema[column]}.")


class PolarsColumnAdapter:
    """Column adapter over one tokened column of a polars frame; ``frame`` is the current frame."""

    def __init__(self, df: pl.DataFrame, column: str):
        self.frame = df
        self.column = column
        self.name = column

    @property
    def _token(self) -> str | None:
        return getattr(self.frame.schema[self.column], "token", None)

    def molecules(self) -> list[oechem.OEMolBase | None]:
        return self.frame.get_column(self.column).to_list()

    def replace_molecules(self, mols: list[oechem.OEMolBase | None]) -> None:
        dtype = self.frame.schema[self.column]
        self.frame = self.frame.with_columns(pl.Series(self.column, mols, dtype=type(dtype)(getattr(dtype, "token", None))))

    def get_context(self, *, create: bool) -> CNotebookContext | None:
        state = state_for_token(self._token)
        if state is not None:
            return state.context
        if not create:
            return None
        token = new_token()
        state = ColumnState(create_local_context())
        store_state(token, state)
        self.frame = self.frame.chem.with_token(self.column, token)
        return state.context

    def set_context(self, ctx: CNotebookContext) -> None:
        state = state_for_token(self._token)
        if state is None:
            token = new_token()
            store_state(token, ColumnState(ctx))
            self.frame = self.frame.chem.with_token(self.column, token)
        else:
            state.context = ctx

    def clear_context(self) -> None:
        # Only this frame drops the token; sibling frames that still carry it keep their state.
        if self._token is not None:
            self.frame = self.frame.chem.with_token(self.column, None)

    def set_alignment_report(self, report: AlignmentReport) -> None:
        state = state_for_token(self._token)
        if state is None:
            token = new_token()
            store_state(token, ColumnState(create_local_context(), report))
            self.frame = self.frame.chem.with_token(self.column, token)
        else:
            state.alignment_report = report


def fork_column(df: pl.DataFrame, column: str, method: str) -> PolarsColumnAdapter:
    """Copy-on-write: return an adapter over *df* with *column* re-tokened to a copied state."""
    _require_molecule(df, column, method)
    old = state_for_token(getattr(df.schema[column], "token", None))
    state = ColumnState(old.context.clone() if old else create_local_context(), old.alignment_report if old else None)
    token = new_token()
    store_state(token, state)
    return PolarsColumnAdapter(df.chem.with_token(column, token), column)


def _columns(df: pl.DataFrame, molecule_columns, method: str) -> list[str]:
    if molecule_columns is None:
        return [c for c in df.columns if isinstance(df.schema[c], oeplr.MoleculeType)]
    names = [molecule_columns] if isinstance(molecule_columns, str) else list(molecule_columns)
    out = []
    for name in names:
        if name not in df.columns:
            warn(f"{name!r} not found in DataFrame columns ({', '.join(df.columns)}); skipped by {method}")
        elif not isinstance(df.schema[name], oeplr.MoleculeType):
            warn(f"Column {name!r} does not have a MoleculeType; skipped by {method}")
        else:
            out.append(name)
    return out


def _dataframe_highlight(self, molecule_column, pattern, *, color=None, style="overlay_default", ref=None, method=None, **align_kwargs) -> pl.DataFrame:
    col = fork_column(self._df, molecule_column, "highlight")
    columnops.highlight(col, pattern, color=color, style=style, ref=ref, method=method, **align_kwargs)
    return col.frame


def _dataframe_set_render_options(self, molecule_columns=None, **options) -> pl.DataFrame:
    frame = self._df
    for name in _columns(frame, molecule_columns, "set_render_options"):
        col = fork_column(frame, name, "set_render_options")
        columnops.set_render_options(col, **options)
        frame = col.frame
    return frame


def _dataframe_reset_depictions(self, molecule_columns=None) -> pl.DataFrame:
    frame = self._df
    for name in _columns(frame, molecule_columns, "reset_depictions"):
        col = PolarsColumnAdapter(frame, name)
        columnops.reset_depictions(col)
        frame = col.frame
    return frame


def _dataframe_clear_formatting_rules(self, molecule_columns=None) -> pl.DataFrame:
    frame = self._df
    for name in _columns(frame, molecule_columns, "clear_formatting_rules"):
        col = fork_column(frame, name, "clear_formatting_rules")
        columnops.clear_formatting_rules(col)
        frame = col.frame
    return frame


def _dataframe_align_depictions(self, molecule_column, ref, method=None, **kwargs) -> pl.DataFrame:
    col = fork_column(self._df, molecule_column, "align_depictions")
    columnops.align_depictions(col, ref, method=method, **kwargs)
    return col.frame


def _dataframe_alignment_report(self, molecule_column) -> AlignmentReport | None:
    state = state_for_token(getattr(self._df.schema[molecule_column], "token", None))
    return state.alignment_report if state else None


def _dataframe_recalculate_depiction_coordinates(self, *, molecule_columns=None, **options) -> pl.DataFrame:
    frame = self._df
    for name in _columns(frame, molecule_columns, "recalculate_depiction_coordinates"):
        col = fork_column(frame, name, "recalculate_depiction_coordinates")
        columnops.recalculate_depiction_coordinates(col, **options)
        frame = col.frame
    return frame


def _dataframe_copy_molecules(self, source_column, dest_column) -> pl.DataFrame:
    _require_molecule(self._df, source_column, "copy_molecules")
    copies = [None if m is None else oechem.OEGraphMol(m) for m in self._df.get_column(source_column).to_list()]
    old = state_for_token(getattr(self._df.schema[source_column], "token", None))
    token = new_token()
    store_state(token, ColumnState(old.context.clone() if old else create_local_context()))
    return self._df.with_columns(pl.Series(dest_column, copies, dtype=oeplr.MoleculeType(token)))


def _copied_token(df: pl.DataFrame, column: str) -> str:
    """Mint a token whose state copies *column*'s current context (for generated columns)."""
    old = state_for_token(getattr(df.schema[column], "token", None))
    token = new_token()
    store_state(token, ColumnState(old.context.clone() if old else create_local_context(), None))
    return token


def _display_series(name: str, depictions: list, token: str) -> pl.Series:
    return pl.Series(name, [d.display if d is not None else None for d in depictions], dtype=oeplr.DisplayType(token))


def _dataframe_highlight_using_column(self, molecule_column, pattern_column, *, highlighted_column="highlighted_substructures",
                                      color=None, color_column=None, style="overlay_default", inplace=False) -> pl.DataFrame:
    del inplace
    df = self._df
    _require_molecule(df, molecule_column, "highlight_using_column")
    for name in (pattern_column,) + ((color_column,) if color_column else ()):
        if name not in df.columns:
            raise KeyError(f"{name!r} not found in DataFrame columns")
    ctx = PolarsFrameAdapter(df).context(df.columns.index(molecule_column))
    colors = df.get_column(color_column).to_list() if color_column else ([color] * len(df) if color is not None else None)
    depictions = columnops.build_highlight_column(df.get_column(molecule_column).to_list(), df.get_column(pattern_column).to_list(),
                                                  colors=colors, style=style, ctx=ctx)
    return df.with_columns(_display_series(highlighted_column, depictions, _copied_token(df, molecule_column)))


def _dataframe_fingerprint_similarity(self, molecule_column, ref=None, *, tanimoto_column="fingerprint_tanimoto",
                                      reference_similarity_column="reference_similarity", target_similarity_column="target_similarity",
                                      fptype="tree", num_bits=4096, min_distance=0, max_distance=4,
                                      atom_type=oegraphsim.OEFPAtomType_DefaultTreeAtom,
                                      bond_type=oegraphsim.OEFPBondType_DefaultTreeBond, inplace=False) -> pl.DataFrame:
    del inplace
    df = self._df
    _require_molecule(df, molecule_column, "fingerprint_similarity")
    ctx = PolarsFrameAdapter(df).context(df.columns.index(molecule_column))
    result = columnops.fingerprint_similarity(df.get_column(molecule_column).to_list(), ref, fptype=fptype, num_bits=num_bits,
                                              min_distance=min_distance, max_distance=max_distance, atom_type=atom_type,
                                              bond_type=bond_type, ctx=ctx)
    token = _copied_token(df, molecule_column)
    return df.with_columns([
        pl.Series(tanimoto_column, result.tanimotos, dtype=pl.Float64),
        _display_series(reference_similarity_column, result.reference, token),
        _display_series(target_similarity_column, result.target, token),
    ])


def _series_align_depictions(self, ref, method=None, **kwargs) -> pl.Series:
    series = self._series
    if not isinstance(series.dtype, oeplr.MoleculeType):
        raise TypeError("align_depictions only works on molecule columns (oepolars.MoleculeType).")
    col = fork_column(pl.DataFrame([series]), series.name, "align_depictions")
    columnops.align_depictions(col, ref, method=method, **kwargs)
    return col.frame.get_column(series.name)


def _series_recalculate_depiction_coordinates(self, **options) -> pl.Series:
    series = self._series
    if not isinstance(series.dtype, oeplr.MoleculeType):
        raise TypeError("recalculate_depiction_coordinates only works on molecule columns (oepolars.MoleculeType).")
    col = fork_column(pl.DataFrame([series]), series.name, "recalculate_depiction_coordinates")
    columnops.recalculate_depiction_coordinates(col, **options)
    return col.frame.get_column(series.name)


def _series_molgrid(self, title=True, tooltip_fields=None, **kwargs):
    from cnotebook.grid import MolGrid

    return MolGrid(self._series.to_list(), title=title, tooltip_fields=tooltip_fields, **kwargs)


def _dataframe_molgrid(self, mol_col, title=True, tooltip_fields=None, **kwargs):
    import pandas as pd

    from cnotebook.grid import MolGrid

    # MolGrid reads pandas frames until Task 32 teaches it polars, so keep the 3.x conversion of the
    # non-molecule columns to plain Python values (no pyarrow dependency).
    pdf = pd.DataFrame({col: self._df.get_column(col).to_list() for col in self._df.columns if col != mol_col})
    return MolGrid(self._df.get_column(mol_col).to_list(), dataframe=pdf, mol_col=mol_col, title=title,
                   tooltip_fields=tooltip_fields, **kwargs)


def _attach() -> None:
    """Register the accessor methods through oepolars' public hooks (idempotent, version-guarded)."""
    global _ATTACHED
    if _ATTACHED:
        return
    try:
        version = tuple(int(part) for part in oeplr.__version__.split(".")[:3])
        if version < _MIN_OEPOLARS:
            raise ImportError(f"oepolars {oeplr.__version__} is older than {'.'.join(map(str, _MIN_OEPOLARS))}")
        from oepolars import extensions
    except (ImportError, AttributeError, ValueError) as exc:
        warn(f"cnotebook polars integration disabled: {exc}")
        return
    for name, func in {
        "align_depictions": _series_align_depictions,
        "recalculate_depiction_coordinates": _series_recalculate_depiction_coordinates,
        "molgrid": _series_molgrid,
    }.items():
        extensions.register_series_method(name, func, overwrite=True)
    for name, func in {
        "highlight": _dataframe_highlight, "set_render_options": _dataframe_set_render_options,
        "reset_depictions": _dataframe_reset_depictions, "clear_formatting_rules": _dataframe_clear_formatting_rules,
        "align_depictions": _dataframe_align_depictions, "alignment_report": _dataframe_alignment_report,
        "recalculate_depiction_coordinates": _dataframe_recalculate_depiction_coordinates,
        "copy_molecules": _dataframe_copy_molecules, "highlight_using_column": _dataframe_highlight_using_column,
        "fingerprint_similarity": _dataframe_fingerprint_similarity, "molgrid": _dataframe_molgrid,
    }.items():
        extensions.register_dataframe_method(name, func, overwrite=True)
    _ATTACHED = True


_attach()
```

- [ ] **Step 5: Update existing polars tests to the new contracts**

In `tests/test_polars_ext.py`: every `df.chem.highlight(...)`, `set_render_options`, `reset_depictions`, `clear_formatting_rules`, `recalculate_depiction_coordinates`, `align_depictions`, `highlight_using_column`, `fingerprint_similarity` call now binds the returned frame (`df = df.chem.highlight(...)`); Series `align_depictions`/`recalculate_depiction_coordinates` return new Series; tests importing `get_dataframe_column_context` read the context through `pe.context_for_token(df.schema["mol"].token)`; `caplog`-based warning assertions become `pytest.warns(CNotebookWarning)`; `MolGrid` polars tests in `tests/test_molgrid_polars.py` are unchanged.

- [ ] **Step 6: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_polars_ext.py tests/test_context.py tests/test_molgrid_polars.py`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add cnotebook/polars_ext.py cnotebook/core/context.py tests/test_polars_ext.py tests/test_context.py
git commit -m "refactor: polars accessors return re-tokened frames with copy-on-write settings"
```

### Task 18: marimo adapter over the shared formatters

**Risk tier:** standard — patches marimo's private registry behind a guard.

**Files:**
- Modify: `cnotebook/marimo_ext.py` (whole file), `cnotebook/pandas_ext.py` (`_attach` tail), `cnotebook/polars_ext.py` (`_attach` tail)
- Test: `tests/test_marimo_ext.py`

**Interfaces:**
- Produces: `marimo_ext._attach() -> None` (idempotent, re-runnable); `marimo_pandas_formatter(df)`, `marimo_polars_formatter(df)`; `_CtxBoundImage(image, ctx)` honouring `image._cnotebook_logical_size`; no `_mime_` patches on DataFrame classes.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_marimo_ext.py`)

```python
import polars as pl
import pytest
from openeye import oechem

import oepolars as oeplr
import cnotebook.marimo_ext as me
import cnotebook.polars_ext as pe


def _mol():
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccccc1O")
    return mol


def test_polars_highlight_visible_in_marimo_formatter(monkeypatch):
    df = pl.DataFrame([pl.Series("mol", [_mol()], dtype=oeplr.MoleculeType())]).chem.highlight("mol", "c1ccccc1")
    captured = {}

    def fake_table(frame, **kwargs):
        captured.update(kwargs)

        class _T:
            def _mime_(self):
                return ("text/html", "")

        return _T()

    monkeypatch.setattr(me, "table", fake_table)
    me.marimo_polars_formatter(df)
    image = captured["format_mapping"]["mol"](df.get_column("mol")[0])
    plain = me._create_molecule_formatter(pe.PolarsFrameAdapter(df.chem.reset_depictions("mol")).context(0))(df.get_column("mol")[0])
    assert isinstance(image, me._CtxBoundImage)
    assert image._mime_()[1] != plain._mime_()[1]


def test_attach_is_idempotent_and_registers_both_backends():
    from marimo._output.formatting import OPINIONATED_FORMATTERS

    me._attach()
    me._attach()
    import pandas as pd

    assert OPINIONATED_FORMATTERS.formatters[pd.DataFrame].__name__ == "marimo_pandas_formatter"
    assert OPINIONATED_FORMATTERS.formatters[pl.DataFrame].__name__ == "marimo_polars_formatter"
    assert not hasattr(pd.DataFrame, "_mime_") or pd.DataFrame._mime_.__name__ != "_display_dataframe"


def test_ctx_bound_image_uses_logical_size():
    from cnotebook.core.context import CNotebookContext
    from cnotebook.core.formatters import molecule_cell_image

    ctx = CNotebookContext(image_format="png", device_pixel_ratio=2.0)
    image = molecule_cell_image(_mol(), ctx)
    html = me._CtxBoundImage(image, ctx)._mime_()[1]
    import re

    css = int(re.search(r"width:(\d+)px", html).group(1))
    assert css == image._cnotebook_logical_size[0]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_marimo_ext.py -k "visible_in_marimo or idempotent_and_registers or logical_size"`
Expected: FAIL

- [ ] **Step 3: Rewrite `cnotebook/marimo_ext.py`**

Keep the four bare-object `_mime_` hooks at the top (they import only OpenEye and `core.render`). Replace everything from the `_CtxBoundImage` section to the end with:

```python
import sys

from cnotebook.core import formatters as _fmt
from cnotebook.core.context import CNotebookContext, get_series_context
from cnotebook.core.errors import warn
from cnotebook.core.render import make_depiction, oeimage_to_html, oedu_to_disp

table: Any = None  # marimo's private table factory, bound by _attach()


class _CtxBoundImage:
    """Pair an image with the context that should drive its HTML serialisation."""

    __slots__ = ("_image", "_ctx")

    def __init__(self, image: oedepict.OEImage, ctx: CNotebookContext):
        self._image = image
        self._ctx = ctx

    def _mime_(self):
        logical = getattr(self._image, "_cnotebook_logical_size", None)
        if logical:
            return "text/html", oeimage_to_html(self._image, ctx=self._ctx, logical_width=logical[0], logical_height=logical[1])
        return "text/html", oeimage_to_html(self._image, ctx=self._ctx)


def _create_molecule_formatter(ctx: CNotebookContext):
    def formatter(mol):
        if mol is None:
            return ""
        image = _fmt.molecule_cell_image(mol, ctx)
        return _CtxBoundImage(image, ctx) if image is not None else str(mol)
    return formatter


def _create_display_formatter(ctx: CNotebookContext):
    def formatter(disp):
        if disp is None:
            return ""
        image = _fmt.display_cell_image(disp, ctx)
        return _CtxBoundImage(image, ctx) if image is not None else str(disp)
    return formatter


def _create_du_formatter(ctx: CNotebookContext):
    def formatter(du):
        if du is None:
            return ""
        image = _fmt.design_unit_cell_image(du, ctx)
        return _CtxBoundImage(image, ctx) if image is not None else str(du)
    return formatter


_WIDTH_SAMPLE = 200


def _column_width(values, kind, ctx: CNotebookContext) -> int:
    """Widest intrinsic canvas over the first ``_WIDTH_SAMPLE`` values."""
    width = 0
    for value in list(values)[:_WIDTH_SAMPLE]:
        candidate = 0
        if kind.name in ("MOLECULE", "QUERY") and isinstance(value, oechem.OEMolBase):
            if not value.IsValid() or value.NumAtoms() == 0 or (
                ctx.max_heavy_atoms is not None and oechem.OECount(value, oechem.OEIsHeavy()) > ctx.max_heavy_atoms
            ):
                candidate = int(ctx.min_width or 200)
            else:
                candidate = int(make_depiction(value, ctx=ctx).display.GetWidth())
        elif kind.name == "DISPLAY" and isinstance(value, oedepict.OE2DMolDisplay) and value.IsValid():
            candidate = int(value.GetWidth())
        elif kind.name == "DESIGN_UNIT" and isinstance(value, oechem.OEDesignUnit):
            dep = oedu_to_disp(value, ctx=ctx)
            candidate = int(dep.display.GetWidth()) if dep is not None else int(ctx.min_width or 200)
        width = max(width, candidate)
    return width


def _make_style_cell(column_widths: dict[str, int]):
    def style_cell(_row_id, column_name, _value):
        width = column_widths.get(column_name)
        if width is None:
            return {}
        return {"maxWidth": "none", "minWidth": f"{int(width)}px", "width": f"{int(width)}px", "overflow": "visible"}
    return style_cell


_FACTORIES = {"MOLECULE": _create_molecule_formatter, "QUERY": _create_molecule_formatter,
              "DISPLAY": _create_display_formatter, "DESIGN_UNIT": _create_du_formatter}


def _format_frame(adapter, df, values_for):
    format_mapping: dict[Any, Any] = {}
    widths: dict[str, int] = {}
    for pos, label in enumerate(adapter.columns()):
        kind = adapter.kind(pos)
        if kind.name == "OTHER":
            continue
        ctx = adapter.context(pos).copy()
        format_mapping[label] = _FACTORIES[kind.name](ctx)
        width = _column_width(values_for(pos), kind, ctx)
        if width:
            widths[str(label)] = width
    style_cell = _make_style_cell(widths) if widths else None
    return table(df, selection=None, format_mapping=format_mapping, pagination=True, style_cell=style_cell)._mime_()


def marimo_pandas_formatter(df):
    """Format a pandas DataFrame as a marimo table with cnotebook molecule cells."""
    from cnotebook.pandas_ext import PandasFrameAdapter

    adapter = PandasFrameAdapter(df)
    return _format_frame(adapter, df, lambda pos: df.iloc[:, pos])


def marimo_polars_formatter(df):
    """Format a polars DataFrame as a marimo table with cnotebook molecule cells."""
    from cnotebook.polars_ext import PolarsFrameAdapter

    adapter = PolarsFrameAdapter(df)
    return _format_frame(adapter, df, lambda pos: df.to_series(pos))


_MIN_MARIMO = (0, 13, 0)


def _attach() -> None:
    """Register table formatters for the DataFrame libraries that are already imported.

    Safe to call repeatedly; called again whenever pandas or polars support attaches.
    """
    global table
    try:
        import marimo

        version = tuple(int(part) for part in marimo.__version__.split(".")[:3])
        if version < _MIN_MARIMO:
            raise ImportError(f"marimo {marimo.__version__} is older than {'.'.join(map(str, _MIN_MARIMO))}")
        from marimo._output.formatting import OPINIONATED_FORMATTERS  # pyright: ignore
        from marimo._plugins.ui._impl.table import table as marimo_table  # pyright: ignore
    except (ImportError, AttributeError, ValueError) as exc:
        if not getattr(_attach, "_warned", False):
            _attach._warned = True  # type: ignore[attr-defined]
            warn(f"cnotebook marimo table integration disabled: {exc}")
        return
    table = marimo_table
    if "pandas" in sys.modules and "oepandas" in sys.modules:
        import pandas as pd

        OPINIONATED_FORMATTERS.formatters[pd.DataFrame] = marimo_pandas_formatter
    if "polars" in sys.modules and "oepolars" in sys.modules:
        import polars as pl

        OPINIONATED_FORMATTERS.formatters[pl.DataFrame] = marimo_polars_formatter


_attach()
```

Remove the module-level `import pandas as pd` and the `oepd`/`pl`/`oeplr` import blocks and the `from .pandas_ext import ...` line; the module now imports pandas/polars only inside functions. Delete the `_display_dataframe` and `_display_polars_dataframe` hooks. At the end of `pandas_ext._attach()` and `polars_ext._attach()` (before `_ATTACHED = True`) add:

```python
    if "marimo" in sys.modules:
        from cnotebook import marimo_ext

        marimo_ext._attach()
```

(with `import sys` in both modules).

- [ ] **Step 4: Update existing marimo tests**

Delete `TestPolarsSupport.test_polars_dataframe_has_mime_method` and `TestDisplayDataframe`; in `TestCreateMoleculeFormatter`/`TestCreateDisplayFormatter`/`TestCreateDuFormatter` the formatters return `_CtxBoundImage` for valid inputs and `""` for `None` (unchanged), and `str(value)` for non-molecules (unchanged); `TestColumnStyleCell.test_compute_*` tests now call `me._column_width(values, kind, ctx)` with `ColumnKind` values from `cnotebook.core.table`.

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_marimo_ext.py tests/test_pandas_ext.py tests/test_polars_ext.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cnotebook/marimo_ext.py cnotebook/pandas_ext.py cnotebook/polars_ext.py tests/test_marimo_ext.py
git commit -m "refactor: marimo tables use the shared formatters and token-aware contexts"
```

### Task 19: Cross-backend contract tests

**Risk tier:** low — tests only; content below.

**Files:**
- Create: `tests/test_frames_contract.py`

**Interfaces:**
- Consumes: pandas and polars adapters, marimo formatters, `render_dataframe`, `render_polars_dataframe`.

- [ ] **Step 1: Write the tests**

```python
import re

import pandas as pd
import polars as pl
import pytest
from openeye import oechem

import oepandas as oepd
import oepolars as oeplr
import cnotebook.marimo_ext as me
from cnotebook.core.context import CNotebookContext
from cnotebook.pandas_ext import render_dataframe
from cnotebook.polars_ext import render_polars_dataframe

SMILES = ["c1ccccc1O", "CCO", "C" * 130]


def _mols():
    out = []
    for smi in SMILES:
        m = oechem.OEGraphMol()
        oechem.OESmilesToMol(m, smi)
        out.append(m)
    return out + [None, oechem.OEGraphMol()]


def _cells(html: str) -> list[str]:
    return re.findall(r"<td>(.*?)</td>", html, flags=re.S)


def _images(cells: list[str]) -> list[str]:
    return [re.sub(r"Creation Date.*?-->", "", c) for c in cells]


def _marimo_html(formatted) -> str:
    # Formatters return a _CtxBoundImage for molecules and a plain string (empty for None) otherwise;
    # every value, None included, goes through the formatter so the public path is what is compared.
    return formatted._mime_()[1] if hasattr(formatted, "_mime_") else str(formatted)


@pytest.mark.parametrize("image_format", ["svg", "png"])
def test_pandas_and_polars_render_identical_cells(image_format):
    pdf = pd.DataFrame({"mol": pd.Series(_mols(), dtype=oepd.MoleculeDtype())})
    pdf["mol"].chem.set_render_options(image_format=image_format, device_pixel_ratio=1.0, max_heavy_atoms=100)
    pdf["mol"].chem.highlight("c1ccccc1")
    pdf["mol"].chem.align_depictions("first")
    plf = pl.DataFrame([pl.Series("mol", _mols(), dtype=oeplr.MoleculeType())])
    plf = plf.chem.set_render_options("mol", image_format=image_format, device_pixel_ratio=1.0, max_heavy_atoms=100)
    plf = plf.chem.highlight("mol", "c1ccccc1")
    plf = plf.chem.align_depictions("mol", "first")
    pandas_cells = _images(_cells(render_dataframe(pdf, max_rows=0)))
    polars_cells = _images(_cells(render_polars_dataframe(plf, max_rows=0)))
    assert pandas_cells == polars_cells
    assert "Empty Molecule" in pandas_cells[-1] and "Exceeds Max Heavy Atoms" in pandas_cells[2]


def test_marimo_formatters_match_table_renderers(monkeypatch):
    # Drive the public formatter functions, not the private factory, so the frame adapters,
    # the backend-specific value access and the format_mapping wiring are all exercised.
    captured: dict[str, object] = {}

    def fake_table(frame, **kwargs):
        captured.update(kwargs)

        class _T:
            def _mime_(self):
                return ("text/html", "")

        return _T()

    monkeypatch.setattr(me, "table", fake_table)

    pdf = pd.DataFrame({"mol": pd.Series(_mols(), dtype=oepd.MoleculeDtype())})
    pdf["mol"].chem.set_render_options(image_format="svg", max_heavy_atoms=100)
    pdf["mol"].chem.highlight("c1ccccc1")
    pdf["mol"].chem.align_depictions("first")
    me.marimo_pandas_formatter(pdf)
    pandas_formatter = captured["format_mapping"]["mol"]
    pandas_marimo = [_marimo_html(pandas_formatter(m)) for m in pdf["mol"]]
    assert _images(pandas_marimo) == _images(_cells(render_dataframe(pdf, max_rows=0)))

    captured.clear()
    plf = pl.DataFrame([pl.Series("mol", _mols(), dtype=oeplr.MoleculeType())])
    plf = plf.chem.set_render_options("mol", image_format="svg", max_heavy_atoms=100)
    plf = plf.chem.highlight("mol", "c1ccccc1").chem.align_depictions("mol", "first")
    me.marimo_polars_formatter(plf)
    polars_formatter = captured["format_mapping"]["mol"]
    polars_marimo = [_marimo_html(polars_formatter(m)) for m in plf.get_column("mol").to_list()]
    assert _images(polars_marimo) == _images(_cells(render_polars_dataframe(plf, max_rows=0)))
    assert _images(polars_marimo) == _images(pandas_marimo)


def test_fingerprint_similarity_parity():
    mols = _mols()[:2] + [None]
    pdf = pd.DataFrame({"mol": pd.Series(mols, dtype=oepd.MoleculeDtype())}).chem.fingerprint_similarity("mol")
    plf = pl.DataFrame([pl.Series("mol", mols, dtype=oeplr.MoleculeType())]).chem.fingerprint_similarity("mol")
    assert list(pdf["fingerprint_tanimoto"].fillna(-1)) == [(-1 if t is None else t) for t in plf["fingerprint_tanimoto"].to_list()]
    ctx = CNotebookContext(image_format="svg")
    p_html = _images(_cells(render_dataframe(pdf[["target_similarity"]], ctx=ctx)))
    l_html = _images(_cells(render_polars_dataframe(plf.select("target_similarity"), ctx=ctx)))
    assert p_html == l_html
```

- [ ] **Step 2: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_frames_contract.py`
Expected: PASS (if a difference appears, the adapters diverge; fix the adapter, never the test).

- [ ] **Step 3: Commit**

```bash
git add tests/test_frames_contract.py
git commit -m "test: cross-backend contract tests for pandas, polars and marimo cells"
```

---

## Part C: 3dmol-js-gui 0.4.0 (repo `/Users/johnss51/Development/web/3dmol-js-gui`, branch `feat/host-api`)

Integration anchors in the current source (0.3.4): `src/main.js` creates `terminal` (line 129), `registry` and `ctx` (lines 1330-1331), runs terminal input through `registry.execute(input, ctx)` inside `terminal.onCommand` (line 1912), defines `handleViewerClick(atom, viewerInstance)` (line 1399) wired by `setupClickHandler(handleViewerClick)` (line 1716), loads init molecules in the loop starting at line 1668, and ends the init block with `scheduleRender()` (line 1891). `src/state.js` exports `getState()`, `onStateChange(listener)` (line 1330), `notifyStateChange()`, `addSelection(name, expression, spec, atomCount)` and holds `objects`, `selections`, `surfaces`, `maps`, `isosurfaces` Maps. `src/commands/editing.js` registers `remove` (line 86). `src/commands/labeling.js` defines `VALID_PROPS` and `PROP_MAP`. `src/ui/sidebar.js` dispatches row actions by `data-kind` (lines 960-1049). The bundled 3Dmol exposes `addModelsAsFrames`, `getNumFrames`, `animate`, `stopAnimate`, `setFrame`, `setViewChangeCallback`, `pngURI`, `selectedAtoms`, `addCylinder`, `addLabel`, `removeShape`, `removeLabel`.

### Task 20: Host API (`window.c3d`) and events

**Risk tier:** standard — new public surface of the GUI, unit-tested with the existing mock viewer.

**Files:**
- Create: `src/api.js`, `tests/api.test.js`
- Modify: `src/main.js` (imports, `handleViewerClick`, end of init), `tests/static-offline-smoke.test.js`

**Interfaces:**
- Produces: `installHostApi({ registry, ctx, terminal, getViewer, getState, onStateChange, ready }) -> { api, emit, atomInfo }` and `window.c3d` with `version`, `ready`, `execute(command) -> {ok, output}`, `getView()`, `setView(view)`, `getState()`, `getSelection(name) -> AtomInfo[]`, `pngDataUrl()`, `on(event, handler) -> unsubscribe` for `ready | pick | view | selection`.

- [ ] **Step 1: Create the branch and write the failing tests**

```bash
cd /Users/johnss51/Development/web/3dmol-js-gui && git checkout -b feat/host-api
```

`tests/api.test.js`:

```js
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { installHostApi } from '../src/api.js';

function makeDeps() {
  const printed = [];
  const terminal = { print: vi.fn((text) => printed.push(text)) };
  const registry = {
    execute: vi.fn((input) => {
      if (input === 'boom') throw new Error('unknown command');
      terminal.print(`did ${input}`, 'result');
    }),
  };
  let viewCallback = null;
  const viewer = {
    getView: vi.fn(() => [1, 2, 3, 4, 5, 6, 7, 8]),
    setView: vi.fn(),
    pngURI: vi.fn(() => 'data:image/png;base64,QUJD'),
    selectedAtoms: vi.fn(() => [{ serial: 7, atom: 'CA', resn: 'ALA', resi: 3, chain: 'A', elem: 'C', x: 1, y: 2, z: 3, model: 0 }]),
    setViewChangeCallback: vi.fn((cb) => { viewCallback = cb; }),
  };
  const state = {
    objects: new Map([['prot', { modelIndex: 0 }]]),
    selections: new Map([['sele', { spec: { resi: 3 }, atomCount: 1 }]]),
    surfaces: new Map(), maps: new Map(), isosurfaces: new Map(),
  };
  let stateListener = null;
  const deps = {
    registry, ctx: { terminal }, terminal,
    getViewer: () => viewer, getState: () => state,
    onStateChange: (listener) => { stateListener = listener; },
    ready: Promise.resolve(),
  };
  return { deps, printed, viewer, state, fireView: () => viewCallback && viewCallback(), fireState: () => stateListener && stateListener(state) };
}

describe('host api', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); delete window.c3d; });

  it('installs window.c3d with a version and ready promise', async () => {
    const { deps } = makeDeps();
    installHostApi(deps);
    expect(typeof window.c3d.version).toBe('string');
    await expect(window.c3d.ready).resolves.toBeUndefined();
  });

  it('execute captures terminal output and reports failures without throwing', () => {
    const { deps } = makeDeps();
    installHostApi(deps);
    expect(window.c3d.execute('zoom')).toEqual({ ok: true, output: ['did zoom'] });
    const failed = window.c3d.execute('boom');
    expect(failed.ok).toBe(false);
    expect(failed.output).toContain('unknown command');
    expect(deps.terminal.print).toHaveBeenCalledWith('unknown command', 'error');
  });

  it('exposes view, state names, selections and png', () => {
    const { deps, viewer } = makeDeps();
    installHostApi(deps);
    expect(window.c3d.getView()).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
    window.c3d.setView([9]);
    expect(viewer.setView).toHaveBeenCalledWith([9]);
    expect(window.c3d.getState()).toEqual({ objects: ['prot'], selections: ['sele'], surfaces: [], maps: [], isosurfaces: [] });
    expect(window.c3d.getSelection('sele')).toEqual([{ serial: 7, atom: 'CA', resn: 'ALA', resi: 3, chain: 'A', elem: 'C', x: 1, y: 2, z: 3, entry: 'prot' }]);
    expect(() => window.c3d.getSelection('nope')).toThrow(/Unknown selection/);
    expect(window.c3d.pngDataUrl()).toBe('data:image/png;base64,QUJD');
  });

  it('emits debounced view events and pick events with modifiers', () => {
    const { deps, fireView } = makeDeps();
    const { emit, atomInfo } = installHostApi(deps);
    const views = [];
    const picks = [];
    window.c3d.on('view', (v) => views.push(v));
    const off = window.c3d.on('pick', (p) => picks.push(p));
    fireView(); fireView(); fireView();
    expect(views).toHaveLength(0);
    vi.advanceTimersByTime(160);
    expect(views).toEqual([[1, 2, 3, 4, 5, 6, 7, 8]]);
    emit('pick', { atom: atomInfo({ serial: 1, atom: 'N', resn: 'GLY', resi: 1, chain: 'A', elem: 'N', x: 0, y: 0, z: 0, model: 0 }), modifiers: { shift: true, ctrl: false, alt: false, meta: false } });
    expect(picks[0].atom.entry).toBe('prot');
    expect(picks[0].modifiers.shift).toBe(true);
    off();
    emit('pick', { atom: {}, modifiers: {} });
    expect(picks).toHaveLength(1);
  });

  it('emits selection events when named selections change', () => {
    const { deps, state, fireState } = makeDeps();
    installHostApi(deps);
    const events = [];
    window.c3d.on('selection', (e) => events.push(e));
    fireState();
    expect(events).toEqual([{ name: 'sele', count: 1 }]);
    state.selections.set('sele', { spec: {}, atomCount: 4 });
    fireState();
    state.selections.delete('sele');
    fireState();
    expect(events.slice(1)).toEqual([{ name: 'sele', count: 4 }, { name: 'sele', count: 0 }]);
  });
});
```

Append to `tests/static-offline-smoke.test.js` inside the `describe` block:

```js
  it('installs window.c3d and resolves ready after boot', async () => {
    await bootFixtureApp();
    expect(window.c3d).toBeDefined();
    expect(typeof window.c3d.execute).toBe('function');
    await expect(window.c3d.ready).resolves.toBeUndefined();
  });
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/api.test.js tests/static-offline-smoke.test.js`
Expected: FAIL (`Cannot find module '../src/api.js'`)

- [ ] **Step 3: Create `src/api.js`**

```js
import pkg from '../package.json';

/**
 * Build the host API object and its event emitter.
 *
 * @param {object} deps
 * @param {object} deps.registry - command registry with execute(input, ctx)
 * @param {object} deps.ctx - command context passed to handlers
 * @param {object} deps.terminal - terminal with print(text, type)
 * @param {() => object} deps.getViewer - returns the 3Dmol viewer
 * @param {() => object} deps.getState - returns the application state
 * @param {(listener: Function) => void} deps.onStateChange - subscribe to state changes
 * @param {Promise<void>} deps.ready - resolves when initialisation finished
 * @returns {{api: object, emit: Function, atomInfo: Function}}
 */
export function createHostApi({ registry, ctx, terminal, getViewer, getState, onStateChange, ready }) {
  const listeners = new Map();

  function on(event, handler) {
    if (!listeners.has(event)) listeners.set(event, new Set());
    listeners.get(event).add(handler);
    return () => listeners.get(event).delete(handler);
  }

  function emit(event, payload) {
    for (const handler of listeners.get(event) || []) {
      try {
        handler(payload);
      } catch (err) {
        console.error(`c3d "${event}" handler failed`, err);
      }
    }
  }

  function entryNameForModel(modelIndex) {
    for (const [name, obj] of getState().objects) {
      if (obj.modelIndex === modelIndex) return name;
    }
    return null;
  }

  function atomInfo(atom) {
    return {
      serial: atom.serial, atom: atom.atom, resn: atom.resn, resi: atom.resi, chain: atom.chain,
      elem: atom.elem, x: atom.x, y: atom.y, z: atom.z, entry: entryNameForModel(atom.model),
    };
  }

  function execute(command) {
    const output = [];
    const originalPrint = terminal.print;
    terminal.print = (text, type) => {
      output.push(String(text));
      originalPrint.call(terminal, text, type);
    };
    try {
      registry.execute(command, ctx);
      return { ok: true, output };
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      originalPrint.call(terminal, message, 'error');
      return { ok: false, output: [...output, message] };
    } finally {
      terminal.print = originalPrint;
    }
  }

  function getStateNames() {
    const st = getState();
    return {
      objects: [...st.objects.keys()], selections: [...st.selections.keys()], surfaces: [...st.surfaces.keys()],
      maps: [...st.maps.keys()], isosurfaces: [...st.isosurfaces.keys()],
    };
  }

  function getSelection(name) {
    const sel = getState().selections.get(name);
    if (!sel) throw new Error(`Unknown selection "${name}"`);
    return getViewer().selectedAtoms(sel.spec).map(atomInfo);
  }

  let known = new Map();
  onStateChange((st) => {
    const now = new Map();
    for (const [name, sel] of st.selections) now.set(name, sel.atomCount);
    for (const [name, count] of now) {
      if (!known.has(name) || known.get(name) !== count) emit('selection', { name, count });
    }
    for (const name of known.keys()) {
      if (!now.has(name)) emit('selection', { name, count: 0 });
    }
    known = now;
  });

  let viewTimer = null;
  const viewer = getViewer();
  if (viewer && typeof viewer.setViewChangeCallback === 'function') {
    viewer.setViewChangeCallback(() => {
      clearTimeout(viewTimer);
      viewTimer = setTimeout(() => emit('view', getViewer().getView()), 150);
    });
  }

  const api = {
    version: pkg.version,
    ready,
    execute,
    getView: () => getViewer().getView(),
    setView: (view) => { getViewer().setView(view); },
    getState: getStateNames,
    getSelection,
    pngDataUrl: () => getViewer().pngURI(),
    on,
  };
  ready.then(() => emit('ready'));
  return { api, emit, atomInfo };
}

/**
 * Install the host API on window.c3d.
 * @param {object} deps - see createHostApi
 * @returns {{api: object, emit: Function, atomInfo: Function}}
 */
export function installHostApi(deps) {
  const created = createHostApi(deps);
  window.c3d = created.api;
  return created;
}
```

- [ ] **Step 4: Wire it into `src/main.js`**

- Imports: `import { installHostApi } from './api.js';` and add `onStateChange` to the `./state.js` import list.
- After `const ctx = createCommandContext({...});` (line 1331 block end) add:

```js
let resolveHostReady;
const hostReady = new Promise((resolve) => { resolveHostReady = resolve; });
const host = installHostApi({
  registry, ctx, terminal, getViewer, getState, onStateChange, ready: hostReady,
});
```

- Change `function handleViewerClick(atom, viewerInstance)` to `function handleViewerClick(atom, viewerInstance, event)` and append as its last statement:

```js
  host.emit('pick', {
    atom: host.atomInfo(atom),
    modifiers: {
      shift: Boolean(event && event.shiftKey), ctrl: Boolean(event && event.ctrlKey),
      alt: Boolean(event && event.altKey), meta: Boolean(event && event.metaKey),
    },
  });
```

  and make `setupClickHandler` in `src/viewer.js` forward the event argument (`callback(atom, viewer, event)` where 3Dmol calls the click callback with `(atom, viewer, event, container)`).
- At the very end of `src/main.js` (after the quickstart setup, so it runs whether or not an init payload exists) add `resolveHostReady();`. Inside the `if (init) { ... }` block this runs after the final `scheduleRender()` because the whole block is synchronous apart from awaited loads; if the block awaits loads, move `resolveHostReady()` into the same `.then`/`await` continuation that runs the final `scheduleRender()`.

- [ ] **Step 5: Run the tests and the build**

Run: `npm test && npm run build`
Expected: PASS; build succeeds.

- [ ] **Step 6: Commit (GUI repo)**

```bash
git add src/api.js src/main.js src/viewer.js tests/api.test.js tests/static-offline-smoke.test.js
git commit -m "feat: window.c3d host API with execute, view, selection, png and events"
```

### Task 21: `distance` measurements

**Risk tier:** standard — new command, state collection and sidebar node.

**Files:**
- Create: `src/commands/measure.js`, `tests/commands-measure.test.js`
- Modify: `src/state.js` (measurements Map, add/remove/next-name, display tree node), `src/commands/editing.js` (`remove` handles measurements), `src/ui/sidebar.js` (kind `measurement`), `src/main.js` (register), `README.md` (command table)

**Interfaces:**
- Produces: state functions `addMeasurement(name, entry)`, `removeMeasurement(name) -> entry | undefined`, `getNextMeasurementName() -> string`; command `distance <selection A>, <selection B> [, <name>]`; `remove <name>` removes a measurement; sidebar group "Measurements" with leaf kind `measurement` supporting visibility toggle and remove.

- [ ] **Step 1: Write the failing tests**

`tests/commands-measure.test.js`:

```js
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createCommandRegistry } from '../src/commands/registry.js';
import { registerMeasureCommands } from '../src/commands/measure.js';
import { getState, removeMeasurement } from '../src/state.js';

const mockViewer = {
  selectedAtoms: vi.fn(),
  addCylinder: vi.fn(() => ({ id: 'cyl' })),
  addLabel: vi.fn(() => ({ id: 'lbl' })),
  removeShape: vi.fn(),
  removeLabel: vi.fn(),
};

vi.mock('../src/viewer.js', () => ({ getViewer: () => mockViewer, scheduleRender: vi.fn() }));
vi.mock('../src/commands/resolve-selection.js', () => ({
  resolveSelection: (text) => ({ text }),
  getSelSpec: (result) => ({ sel: result.text }),
}));

describe('distance', () => {
  let registry;
  let terminal;
  let ctx;

  beforeEach(() => {
    registry = createCommandRegistry();
    registerMeasureCommands(registry);
    terminal = { lines: [], print(msg, type) { this.lines.push({ msg, type }); } };
    ctx = { terminal };
    for (const name of [...getState().measurements.keys()]) removeMeasurement(name);
    mockViewer.selectedAtoms.mockReset();
    mockViewer.addCylinder.mockClear();
    mockViewer.addLabel.mockClear();
  });

  it('draws a dashed cylinder and label between selection centroids', () => {
    mockViewer.selectedAtoms.mockImplementation(({ sel }) =>
      sel === 'resi 1' ? [{ x: 0, y: 0, z: 0 }, { x: 2, y: 0, z: 0 }] : [{ x: 1, y: 4, z: 0 }]);
    registry.execute('distance resi 1, resi 2, d1', ctx);
    expect(mockViewer.addCylinder).toHaveBeenCalledWith(expect.objectContaining({ start: { x: 1, y: 0, z: 0 }, end: { x: 1, y: 4, z: 0 }, dashed: true }));
    expect(mockViewer.addLabel.mock.calls[0][0]).toBe('4.00 Å');
    expect(getState().measurements.get('d1').distance).toBeCloseTo(4);
    expect(terminal.lines[0].msg).toBe('Distance d1: 4.00 Å');
  });

  it('auto-names measurements and rejects empty selections', () => {
    mockViewer.selectedAtoms.mockImplementation(({ sel }) => (sel === 'empty' ? [] : [{ x: 0, y: 0, z: 0 }]));
    registry.execute('distance resi 1, resi 2', ctx);
    expect([...getState().measurements.keys()]).toEqual(['distance1']);
    expect(() => registry.execute('distance resi 1, empty', ctx)).toThrow(/empty/);
    expect(() => registry.execute('distance resi 1', ctx)).toThrow(/Usage/);
  });

  it('remove deletes the shapes and the state entry', () => {
    mockViewer.selectedAtoms.mockImplementation(() => [{ x: 0, y: 0, z: 0 }]);
    registry.execute('distance a, b, d2', ctx);
    const entry = removeMeasurement('d2');
    expect(entry.shape).toEqual({ id: 'cyl' });
    expect(getState().measurements.has('d2')).toBe(false);
  });
});
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/commands-measure.test.js`
Expected: FAIL (module not found)

- [ ] **Step 3: Implement**

`src/state.js`: add `measurements: new Map()` to the state object; export

```js
/**
 * Register a measurement (name -> { a, b, distance, shape, label, visible }).
 */
export function addMeasurement(name, entry) {
  state.measurements.set(name, { visible: true, ...entry });
  _notify();
}

/** Remove a measurement and return its entry (undefined when absent). */
export function removeMeasurement(name) {
  const entry = state.measurements.get(name);
  state.measurements.delete(name);
  _notify();
  return entry;
}

/** Next free name of the form distance<n>. */
export function getNextMeasurementName() {
  let n = 1;
  while (state.measurements.has(`distance${n}`)) n += 1;
  return `distance${n}`;
}
```

and, in `buildDefaultTree(st)`, append a group node `{ type: 'group', name: 'Measurements', children: [...st.measurements.keys()].map((name) => ({ type: 'measurement', name })) }` when `st.measurements.size > 0` (follow the exact node shape the existing surfaces group uses).

`src/commands/measure.js`:

```js
import { parseArgs } from './registry.js';
import { getSelSpec, resolveSelection } from './resolve-selection.js';
import { getViewer, scheduleRender } from '../viewer.js';
import { addMeasurement, getNextMeasurementName } from '../state.js';

function centroid(atoms) {
  const sum = atoms.reduce((acc, a) => ({ x: acc.x + a.x, y: acc.y + a.y, z: acc.z + a.z }), { x: 0, y: 0, z: 0 });
  return { x: sum.x / atoms.length, y: sum.y / atoms.length, z: sum.z / atoms.length };
}

/**
 * Register the measurement commands (distance).
 * @param {object} registry
 */
export function registerMeasureCommands(registry) {
  registry.register('distance', {
    usage: 'distance <selection A>, <selection B> [, <name>]',
    help: 'Draw a dashed distance between the centroids of two selections.',
    handler: (args, ctx) => {
      const parts = parseArgs(args).map((p) => p.trim()).filter(Boolean);
      if (parts.length < 2) throw new Error('Usage: distance <selection A>, <selection B> [, <name>]');
      const [textA, textB] = parts;
      const name = parts[2] || getNextMeasurementName();
      const viewer = getViewer();
      const atomsA = viewer.selectedAtoms(getSelSpec(resolveSelection(textA)));
      const atomsB = viewer.selectedAtoms(getSelSpec(resolveSelection(textB)));
      if (!atomsA.length || !atomsB.length) throw new Error('distance: one of the selections is empty');
      const start = centroid(atomsA);
      const end = centroid(atomsB);
      const distance = Math.hypot(end.x - start.x, end.y - start.y, end.z - start.z);
      const shape = viewer.addCylinder({ start, end, radius: 0.08, dashed: true, color: 'yellow', fromCap: 1, toCap: 1 });
      const label = viewer.addLabel(`${distance.toFixed(2)} Å`, {
        position: { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2, z: (start.z + end.z) / 2 },
        backgroundOpacity: 0.6, fontSize: 12,
      });
      addMeasurement(name, { a: textA, b: textB, distance, shape, label });
      scheduleRender();
      ctx.terminal.print(`Distance ${name}: ${distance.toFixed(2)} Å`, 'result');
    },
  });
}
```

`src/commands/editing.js`, at the top of the `remove` handler after `selStr` is validated:

```js
      const measurement = getState().measurements.get(selStr);
      if (measurement) {
        const viewer = getViewer();
        viewer.removeShape(measurement.shape);
        viewer.removeLabel(measurement.label);
        removeMeasurement(selStr);
        scheduleRender();
        ctx.terminal.print(`Removed measurement ${selStr}`, 'result');
        return;
      }
```

(import `getState`, `removeMeasurement` from `../state.js`).

`src/ui/sidebar.js`: in the `data-kind` dispatch add a `kind === 'measurement'` branch mirroring the `surface` branch: the visibility button toggles `entry.visible`, hides or shows the shape and label (`shape.hidden = !visible; label` re-added or removed), and the remove action runs the same removal as the command. Render measurement rows with the glyph class used for surfaces and the label `${name} (${distance.toFixed(2)} Å)`.

`src/main.js`: `import { registerMeasureCommands } from './commands/measure.js';` and call `registerMeasureCommands(registry);` next to the other `register*Commands(registry)` calls. Add the command to the README command table.

- [ ] **Step 4: Run the tests**

Run: `npm test`
Expected: PASS (update `tests/ui/sidebar-tree.test.js` expectations if a tree snapshot includes the new group).

- [ ] **Step 5: Commit (GUI repo)**

```bash
git add src/state.js src/commands/measure.js src/commands/editing.js src/ui/sidebar.js src/main.js tests/commands-measure.test.js README.md
git commit -m "feat: distance measurements with sidebar entries"
```

### Task 22: Frame entries, `animate` and `frame` commands

**Risk tier:** high — owns several concurrently active per-entry animation timers and their shared start/stop lifecycle (concurrency under the rubric).

**Files:**
- Create: `src/commands/animation.js`, `tests/commands-animation.test.js`
- Modify: `src/viewer.js` (`loadModelData` frames option), `src/main.js` (init loop passes `frames`), `src/state.js` (`addObject` stores `frames` count), `README.md`

**Interfaces:**
- Produces: `loadModelData(data, format, { frames: true })` uses `addModelsAsFrames`; state objects carry `frames: number` and `model`; commands `animate <entry> [interval_ms] [forward|backward|backAndForth]`, `animate stop [entry]`, `frame <entry> <n>` (0-based), each driving only the named entry's model through a per-entry scheduler.

- [ ] **Step 1: Write the failing tests**

`tests/commands-animation.test.js`:

```js
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createCommandRegistry } from '../src/commands/registry.js';
import { registerAnimationCommands } from '../src/commands/animation.js';

const mockViewer = { render: vi.fn() };
const confs = { modelIndex: 0, frames: 3, model: { setFrame: vi.fn() } };
const other = { modelIndex: 1, frames: 4, model: { setFrame: vi.fn() } };
const prot = { modelIndex: 2, frames: 1, model: { setFrame: vi.fn() } };
const state = { objects: new Map([['confs', confs], ['other', other], ['prot', prot]]) };
vi.mock('../src/viewer.js', () => ({ getViewer: () => mockViewer, scheduleRender: vi.fn() }));
vi.mock('../src/state.js', () => ({ getState: () => state }));

describe('animation commands', () => {
  let registry;
  const ctx = { terminal: { print: vi.fn() } };
  beforeEach(() => {
    vi.useFakeTimers();
    registry = createCommandRegistry();
    registerAnimationCommands(registry);
    vi.clearAllMocks();
  });
  afterEach(() => { registry.execute('animate stop', ctx); vi.useRealTimers(); });

  it('animate advances only the named entry, forward with wrap-around', () => {
    registry.execute('animate confs 50', ctx);
    vi.advanceTimersByTime(210);
    expect(confs.model.setFrame.mock.calls.map((c) => c[0])).toEqual([0, 1, 2, 0]);
    expect(other.model.setFrame).not.toHaveBeenCalled();
    expect(mockViewer.render).toHaveBeenCalledTimes(4);
  });

  it('backAndForth bounces and stop <entry> stops only that entry', () => {
    registry.execute('animate confs 10 backAndForth', ctx);
    registry.execute('animate other 10', ctx);
    vi.advanceTimersByTime(55);
    expect(confs.model.setFrame.mock.calls.map((c) => c[0])).toEqual([0, 1, 2, 1, 0]);
    registry.execute('animate stop confs', ctx);
    vi.advanceTimersByTime(30);
    expect(confs.model.setFrame).toHaveBeenCalledTimes(5);
    expect(other.model.setFrame.mock.calls.length).toBeGreaterThan(5);
    registry.execute('animate stop', ctx);
    const after = other.model.setFrame.mock.calls.length;
    vi.advanceTimersByTime(30);
    expect(other.model.setFrame).toHaveBeenCalledTimes(after);
  });

  it('rejects unknown entries, entries without frames and bad loop modes', () => {
    expect(() => registry.execute('animate nope', ctx)).toThrow(/Unknown entry/);
    expect(() => registry.execute('animate prot', ctx)).toThrow(/no frames/);
    expect(() => registry.execute('animate confs 100 sideways', ctx)).toThrow(/loop/);
    expect(() => registry.execute('animate', ctx)).toThrow(/Usage/);
  });

  it('frame validates the 0-based range and touches only the named model', () => {
    registry.execute('frame confs 2', ctx);
    expect(confs.model.setFrame).toHaveBeenCalledWith(2);
    expect(other.model.setFrame).not.toHaveBeenCalled();
    expect(() => registry.execute('frame confs 3', ctx)).toThrow(/out of range 0-2/);
    expect(() => registry.execute('frame prot 0', ctx)).toThrow(/no frames/);
    expect(confs.model.setFrame).toHaveBeenCalledTimes(1);
  });
});
```

Append to `tests/viewer.test.js` (inside `describe('viewer.js')`):

```js
  it('loadModelData uses addModelsAsFrames for frame entries', () => {
    initViewer(makeContainer());
    mockViewer.addModelsAsFrames = vi.fn(() => ({ getID: () => 3, getNumFrames: () => 4 }));
    const model = loadModelData('data', 'sdf', { frames: true, zoom: false, render: false });
    expect(mockViewer.addModelsAsFrames).toHaveBeenCalledWith('data', 'sdf', expect.objectContaining({ keepH: true }));
    expect(model.getNumFrames()).toBe(4);
  });
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/commands-animation.test.js tests/viewer.test.js`
Expected: FAIL

- [ ] **Step 3: Implement**

`src/viewer.js`, in `loadModelData(data, format, options = {})`: destructure `frames = false` from options and replace the `viewer.addModel(...)` call with

```js
  const model = frames
    ? viewer.addModelsAsFrames(data, format, { keepH: true, assignBonds: true })
    : viewer.addModel(data, format, { keepH: true, assignBonds: true });
```

`src/state.js`, `addObject(name, model, modelIndex)`: store `frames: typeof model.getNumFrames === 'function' ? model.getNumFrames() : 1` on the object entry (the entry already keeps `model`, which the animation commands drive directly).

`src/main.js`, in the init molecule loop (line 1668 onward), pass `frames: Boolean(entry.frames)` in the options object handed to `loadModelData` for flat entries, children and group entries.

`src/commands/animation.js`:

```js
import { getViewer, scheduleRender } from '../viewer.js';
import { getState } from '../state.js';

const LOOPS = ['forward', 'backward', 'backAndForth'];
// Per-entry interval ids; 3Dmol's viewer-wide animate()/setFrame() would move every model, so each
// framed entry gets its own scheduler that drives model.setFrame() alone.
const timers = new Map();

function frameEntry(name) {
  const obj = getState().objects.get(name);
  if (!obj) throw new Error(`Unknown entry "${name}"`);
  if (!(obj.frames > 1)) throw new Error(`Entry "${name}" has no frames`);
  return obj;
}

function stopEntry(name) {
  const timer = timers.get(name);
  if (timer !== undefined) {
    clearInterval(timer);
    timers.delete(name);
  }
}

/**
 * Register animate and frame commands.
 * @param {object} registry
 */
export function registerAnimationCommands(registry) {
  registry.register('animate', {
    usage: 'animate <entry> [interval_ms] [forward|backward|backAndForth] | animate stop [entry]',
    help: 'Animate the frames of one entry loaded with frames; stop halts one entry or all.',
    handler: (args, ctx) => {
      const parts = args.trim().split(/\s+/).filter(Boolean);
      if (!parts.length) throw new Error('Usage: animate <entry> [interval_ms] [forward|backward|backAndForth] | animate stop [entry]');
      if (parts[0] === 'stop') {
        const targets = parts[1] ? [parts[1]] : [...timers.keys()];
        targets.forEach(stopEntry);
        ctx.terminal.print(parts[1] ? `Animation of ${parts[1]} stopped` : 'Animation stopped', 'result');
        return;
      }
      const [entry, intervalText, loop = 'forward'] = parts;
      const obj = frameEntry(entry);
      const interval = intervalText ? Number.parseInt(intervalText, 10) : 100;
      if (!Number.isInteger(interval) || interval <= 0) throw new Error(`Invalid interval "${intervalText}"`);
      if (!LOOPS.includes(loop)) throw new Error(`Unknown loop mode "${loop}" (forward, backward, backAndForth)`);
      stopEntry(entry);
      let frame = loop === 'backward' ? obj.frames - 1 : 0;
      let direction = loop === 'backward' ? -1 : 1;
      const timer = setInterval(() => {
        obj.model.setFrame(frame);
        getViewer().render();
        frame += direction;
        if (frame >= obj.frames || frame < 0) {
          if (loop === 'backAndForth') {
            direction = -direction;
            frame += 2 * direction;
          } else {
            frame = loop === 'backward' ? obj.frames - 1 : 0;
          }
        }
      }, interval);
      timers.set(entry, timer);
      ctx.terminal.print(`Animating ${entry} (${interval} ms, ${loop})`, 'result');
    },
  });

  registry.register('frame', {
    usage: 'frame <entry> <n>',
    help: 'Show frame n (0-based) of one entry loaded with frames.',
    handler: (args, ctx) => {
      const [entry, nText] = args.trim().split(/\s+/).filter(Boolean);
      if (!entry || nText === undefined) throw new Error('Usage: frame <entry> <n>');
      const obj = frameEntry(entry);
      const n = Number.parseInt(nText, 10);
      if (!Number.isInteger(n) || n < 0 || n >= obj.frames) throw new Error(`Frame "${nText}" out of range 0-${obj.frames - 1}`);
      stopEntry(entry);
      obj.model.setFrame(n);
      scheduleRender();
      ctx.terminal.print(`Frame ${n} of ${entry}`, 'result');
    },
  });
}
```

Register in `src/main.js` with the other command modules; document `frames: true` entries and both commands in `README.md`.

- [ ] **Step 4: Run the tests**

Run: `npm test`
Expected: PASS

- [ ] **Step 5: Commit (GUI repo)**

```bash
git add src/viewer.js src/state.js src/main.js src/commands/animation.js tests/commands-animation.test.js tests/viewer.test.js README.md
git commit -m "feat: frame entries with animate and frame commands"
```

### Task 23: Label templates, payload operations, README host API section, release 0.4.0

**Risk tier:** standard.

**Files:**
- Modify: `src/commands/labeling.js`, the init operations module (`src/init-operations.js` or the module that `tests/init-operations.test.js` imports), `README.md`, `CHANGELOG.md`, `package.json`/`package-lock.json` (via vrzn)
- Test: `tests/commands-full.test.js` (label cases), `tests/init-operations.test.js`

**Interfaces:**
- Produces: `label <selection>, <template>` with `{name} {atom} {resn} {resi} {chain} {elem} {index}` placeholders; init operations `label`, `distance`, `animate`; version `0.4.0`.

- [ ] **Step 1: Write the failing tests**

Append to the `label` describe block in `tests/commands-full.test.js`:

```js
    it('expands templates per atom and rejects unknown placeholders', () => {
      mockViewer.selectedAtoms.mockReturnValue([{ atom: 'CA', resn: 'ALA', resi: 3, chain: 'A', elem: 'C', serial: 9, x: 0, y: 0, z: 0 }]);
      registry.execute('label resi 3, {resn}{resi}:{chain}', ctx);
      expect(addTrackedLabel).toHaveBeenCalledWith('ALA3:A', expect.anything());
      expect(() => registry.execute('label resi 3, {bogus}', ctx)).toThrow(/Unknown label placeholder "bogus"/);
    });
```

Append to `tests/init-operations.test.js`:

```js
  it('applies label, distance and animate operations through the registry', () => {
    const executed = [];
    const registry = { execute: (input) => executed.push(input) };
    applyInitOperations([
      { op: 'label', selection: 'resn LIG', template: '{resn}{resi}' },
      { op: 'distance', a: 'resi 1', b: 'resi 2', name: 'd1' },
      { op: 'distance', a: 'resi 1', b: 'resi 2', name: null },
      { op: 'animate', entry: 'confs', interval: 50, loop: 'backAndForth' },
    ], { registry, ctx: {} });
    expect(executed).toEqual(['label resn LIG, {resn}{resi}', 'distance resi 1, resi 2, d1', 'distance resi 1, resi 2', 'animate confs 50 backAndForth']);
  });
```

(`applyInitOperations` is the module's exported entry point; use the real export name from the existing test file's import line, and pass the registry/context the same way that module already receives them.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/commands-full.test.js tests/init-operations.test.js`
Expected: FAIL

- [ ] **Step 3: Implement**

`src/commands/labeling.js`, in the `label` handler after `property` is computed and before the existing `VALID_PROPS.includes(property)` check: when the last argument contains `{` treat it as a template. The module imports only `resolveSelection` from `./resolve-selection.js` (not `getSelSpec`), so the branch resolves atoms exactly as the property path below it does: `result.spec` through `getViewer().selectedAtoms`, otherwise `result.atoms`. Add no import.

```js
      const template = parts[parts.length - 1].trim();
      if (template.includes('{')) {
        for (const match of template.matchAll(/\{(\w+)\}/g)) {
          if (!VALID_PROPS.includes(match[1])) throw new Error(`Unknown label placeholder "${match[1]}". Valid: ${VALID_PROPS.join(', ')}`);
        }
        const result = resolveSelection(selStr);
        const atoms = result.spec ? getViewer().selectedAtoms(result.spec) : result.atoms;
        for (const atom of atoms) {
          const text = template.replace(/\{(\w+)\}/g, (_, key) => String(atom[PROP_MAP[key]]));
          addTrackedLabel(text, { x: atom.x, y: atom.y, z: atom.z });
        }
        scheduleRender();
        ctx.terminal.print(`Labeled ${atoms.length} atom(s)`, 'result');
        return;
      }
```

Init operations module: add cases that translate the three operations to command strings and run them through the registry:

```js
    case 'label':
      registry.execute(`label ${op.selection}, ${op.template}`, ctx);
      break;
    case 'distance':
      registry.execute(`distance ${op.a}, ${op.b}${op.name ? `, ${op.name}` : ''}`, ctx);
      break;
    case 'animate':
      registry.execute(`animate ${op.entry} ${op.interval ?? 100} ${op.loop ?? 'forward'}`, ctx);
      break;
```

`README.md`: add a "Host API" section documenting `window.c3d` (methods, events, the same-origin requirement) and the three new commands plus `frames: true` entries. `CHANGELOG.md`: `## [0.4.0]` with Added (host API, distance, frames/animate/frame, label templates, payload operations). Version: `/Users/johnss51/Applications/micromamba/envs/main/bin/vrzn -y set 0.4.0` (updates `package.json` and `package-lock.json` per `vrzn.toml`).

- [ ] **Step 4: Run the full suite and build**

Run: `npm test && npm run build`
Expected: PASS

- [ ] **Step 5: Commit (GUI repo)**

```bash
git add src/commands/labeling.js src tests README.md CHANGELOG.md package.json package-lock.json
git commit -m "feat: label templates and payload operations; release 0.4.0"
```

The `v0.4.0` tag, the merge to master and the push are created in Task 40 after the user confirms.

### Task 24: cnotebook submodule bump to 3dmol-js-gui 0.4.0

**Risk tier:** standard — replaces the shipped viewer bundle.

**Files:**
- Modify: `vendor/3dmol-js-gui` (submodule pointer), `cnotebook/core/static/3dmol-gui.js`, `cnotebook/core/static/3dmol-gui.css`, `CONTRIBUTING.md` (note about fetching from a local checkout)
- Test: `tests/test_core_viewer3d.py`

**Interfaces:**
- Consumes: the head of the `feat/host-api` branch of 3dmol-js-gui in the local checkout (Task 23, version 0.4.0 in `package.json`).
- Produces: `cnotebook/core/static/3dmol-gui.js` exposing `window.c3d`, consumed at runtime by the Task 27 controller.

- [ ] **Step 1: Write the failing test** (append to `tests/test_core_viewer3d.py`)

```python
def test_bundled_gui_exposes_host_api():
    bundle = (Path("cnotebook/core/static/3dmol-gui.js")).read_text()
    assert "window.c3d" in bundle or "c3d=" in bundle
    assert '"0.4.0"' in bundle or "0.4.0" in bundle
```

- [ ] **Step 2: Run it to verify it fails**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_viewer3d.py -k host_api`
Expected: FAIL

- [ ] **Step 3: Fetch the local GUI commit into the submodule and rebuild the assets**

```bash
git -C vendor/3dmol-js-gui fetch /Users/johnss51/Development/web/3dmol-js-gui feat/host-api
git -C vendor/3dmol-js-gui checkout FETCH_HEAD
rm -rf vendor/3dmol-js-gui/dist
(cd vendor/3dmol-js-gui && npm ci && npm run build)
cp vendor/3dmol-js-gui/dist/assets/main-*.js cnotebook/core/static/3dmol-gui.js
cp vendor/3dmol-js-gui/dist/assets/main-*.css cnotebook/core/static/3dmol-gui.css
```

Add to `CONTRIBUTING.md` under "Updating 3dmol-js-gui Assets": "Before the GUI release is pushed, point the submodule at a local checkout with `git -C vendor/3dmol-js-gui fetch <path> <ref>` and `git -C vendor/3dmol-js-gui checkout FETCH_HEAD`, then run the build and copy steps above."

- [ ] **Step 4: Verify the viewer still boots headlessly (optional when the shell is absent)**

Generate a scene and load it in the Playwright headless shell if present:

```bash
venv/bin/python - <<'EOF'
from openeye import oechem
from cnotebook.c3d import C3D
m = oechem.OEGraphMol(); oechem.OESmilesToMol(m, "c1ccccc1O")
open("/tmp/claude/c3d_check.html", "w").write(C3D().add_molecule(m).to_html())
EOF
SHELL_BIN=$(ls ~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell 2>/dev/null | tail -1)
[ -n "$SHELL_BIN" ] && "$SHELL_BIN" --headless --disable-gpu --use-angle=swiftshader --enable-unsafe-swiftshader --enable-logging=stderr --v=0 --virtual-time-budget=8000 --dump-dom file:///tmp/claude/c3d_check.html 2>&1 | grep -c "CONSOLE.*rror" || echo "headless shell not installed; skipped"
```

Expected: `0` error lines (or the skip message).

- [ ] **Step 5: Run the tests and commit**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_core_viewer3d.py tests/test_c3d.py`
Expected: PASS

```bash
git add vendor/3dmol-js-gui cnotebook/core/static/3dmol-gui.js cnotebook/core/static/3dmol-gui.css CONTRIBUTING.md tests/test_core_viewer3d.py
git commit -m "build: update 3dmol-js-gui to 0.4.0 with the host API"
```

---

## Part D: C3D widget

### Task 25: JavaScript test toolchain and the shared script-safe JSON contract

**Risk tier:** high — defines the escaping used for every payload inserted into a viewer document.

**Files:**
- Create: `package.json`, `vitest.config.js`, `tests/js/fixtures/script_json_vectors.json`, `tests/js/c3d_widget.test.js`, `cnotebook/c3d/static/c3d_widget.js` (initial module with `escapeScriptJson` and `buildSrcdoc`)
- Modify: `cnotebook/core/viewer3d.py` (public `escape_script_json`), `.gitignore` (`node_modules/`), `pyproject.toml` (`package-data` adds `c3d/static/*`)
- Test: `tests/test_core_viewer3d.py`, `tests/js/c3d_widget.test.js`

**Interfaces:**
- Produces: `cnotebook.core.viewer3d.escape_script_json(payload: dict) -> str`; JS exports `escapeScriptJson(value) -> string` and `buildSrcdoc(assets, payloadJson, width, height) -> string` from `cnotebook/c3d/static/c3d_widget.js`; `npm test` runs `tests/js/**/*.test.js` with happy-dom.

- [ ] **Step 1: Create the vectors fixture and the failing tests**

`tests/js/fixtures/script_json_vectors.json`:

```json
{
  "forbidden": ["<", ">", "&", "\u2028", "\u2029"],
  "cases": [
    {"input": {"name": "</script><img src=x onerror=alert(1)>"}},
    {"input": {"note": "a&b<c>d", "n": 1, "list": ["<", ">", "&"]}},
    {"input": {"sep": "line\u2028sep\u2029end", "quote": "46\" onmouseover=\"x"}},
    {"input": {"unicode": "caf\u00e9 \u00fc", "nested": {"k": "</SCRIPT >"}}}
  ]
}
```

Append to `tests/test_core_viewer3d.py`:

```python
import json
from pathlib import Path


def test_escape_script_json_vectors():
    spec = json.loads(Path("tests/js/fixtures/script_json_vectors.json").read_text())
    for case in spec["cases"]:
        out = viewer3d.escape_script_json(case["input"])
        for bad in spec["forbidden"]:
            assert bad not in out
        assert json.loads(out) == case["input"]
```

`tests/js/c3d_widget.test.js`:

```js
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { buildSrcdoc, escapeScriptJson } from "../../cnotebook/c3d/static/c3d_widget.js";

const vectors = JSON.parse(readFileSync(new URL("./fixtures/script_json_vectors.json", import.meta.url), "utf8"));

describe("escapeScriptJson", () => {
  it("matches the shared vectors", () => {
    for (const { input } of vectors.cases) {
      const out = escapeScriptJson(input);
      for (const bad of vectors.forbidden) expect(out).not.toContain(bad);
      expect(JSON.parse(out)).toEqual(input);
    }
  });
});

describe("buildSrcdoc", () => {
  it("inlines assets and the escaped payload in the same structure as the Python renderer", () => {
    const html = buildSrcdoc({ threeDmol: "/*3d*/", gui: "/*gui*/", css: "body{}" }, { molecules: [{ name: "</script>" }] }, 640, 480);
    expect(html).toContain('<div id="app">');
    expect(html).toContain("#app { width: 640px; height: 480px; }");
    expect(html).toContain("window.__C3D_INIT__ = ");
    expect(html).not.toContain("</script><");
    expect(html).toContain("\\u003c/script\\u003e");
    expect(html.indexOf("/*3d*/")).toBeLessThan(html.indexOf("__C3D_INIT__"));
    expect(html.indexOf("__C3D_INIT__")).toBeLessThan(html.indexOf("/*gui*/"));
  });
});
```

- [ ] **Step 2: Create the toolchain**

`package.json`:

```json
{
  "name": "cnotebook-js",
  "private": true,
  "type": "module",
  "scripts": {
    "test": "vitest run"
  },
  "devDependencies": {
    "happy-dom": "^20.6.1",
    "vitest": "^3.2.4"
  }
}
```

`vitest.config.js`:

```js
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "happy-dom",
    include: ["tests/js/**/*.test.js"],
  },
});
```

Run `npm install` (creates `package-lock.json`, which is committed) and add `node_modules/` to `.gitignore`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `npm test -- tests/js/c3d_widget.test.js` and `venv/bin/python -m pytest -q -o addopts="" tests/test_core_viewer3d.py`
Expected: FAIL (module not found; `AttributeError: escape_script_json`)

- [ ] **Step 4: Implement**

In `cnotebook/core/viewer3d.py` add after `_script_safe_json`:

```python
def escape_script_json(payload: dict[str, Any]) -> str:
    """Public name for :func:`_script_safe_json`; the JS widget applies the same escaping.

    :param payload: JSON-serializable payload.
    :returns: JSON text safe to inline in a ``<script>`` block.
    """
    return _script_safe_json(payload)
```

Create `cnotebook/c3d/static/c3d_widget.js` (Task 27 extends this file; keep these exports):

```js
// C3D anywidget front end: hosts one viewer iframe per widget instance and bridges traits.
// The Python side replaces the quoted sentinel object below, exactly once, with
// {"threeDmol": ..., "gui": ..., "css": ...}. The sentinel is a plain object literal outside any
// comment, so the unsubstituted template stays valid JavaScript for the vitest suite.
const ASSETS = globalThis.__CNOTEBOOK_ASSETS__ || {"__cnotebook_assets__": null};

/**
 * JSON text safe to inline inside a <script> block (mirrors Python's escape_script_json).
 * @param {unknown} value
 * @returns {string}
 */
export function escapeScriptJson(value) {
  return JSON.stringify(value)
    .replace(/</g, "\\u003c")
    .replace(/>/g, "\\u003e")
    .replace(/&/g, "\\u0026")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029");
}

/**
 * Build the standalone viewer document (same structure as cnotebook.core.viewer3d.render_html).
 * @param {{threeDmol: string, gui: string, css: string}} assets
 * @param {object|string} payload - init payload object, or already-escaped JSON text
 * @param {number} width
 * @param {number} height
 * @returns {string}
 */
export function buildSrcdoc(assets, payload, width, height) {
  const payloadJson = typeof payload === "string" ? payload : escapeScriptJson(payload);
  return [
    "<!DOCTYPE html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="UTF-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
    "<style>",
    assets.css,
    `#app { width: ${Math.trunc(width)}px; height: ${Math.trunc(height)}px; }`,
    "</style>",
    "<script>",
    assets.threeDmol,
    "</script>",
    "</head>",
    "<body>",
    '<div id="app">',
    '  <div id="menubar-container" class="menubar"></div>',
    '  <div id="viewer-container" class="viewer-container"></div>',
    '  <div id="sidebar-container" class="sidebar"></div>',
    '  <div id="terminal-container" class="terminal"></div>',
    "</div>",
    "<script>",
    `window.__C3D_INIT__ = ${payloadJson};`,
    "</script>",
    '<script type="module">',
    assets.gui,
    "</script>",
    "</body>",
    "</html>",
  ].join("\n");
}

export default { render() {} };
```

The sentinel `{"__cnotebook_assets__": null}` must appear exactly once in the file and never inside a comment (the bundled 3Dmol asset begins with `/*! ... */`, so a substitution inside a comment would terminate that comment and break the module).

In `pyproject.toml`, `[tool.setuptools.package-data]`: `cnotebook = ["py.typed", "grid/static/*", "c3d/static/*", "core/static/*"]`.

- [ ] **Step 5: Run the tests**

Run: `npm test -- tests/js/c3d_widget.test.js && venv/bin/python -m pytest -q -o addopts="" tests/test_core_viewer3d.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add package.json package-lock.json vitest.config.js .gitignore pyproject.toml tests/js cnotebook/c3d/static/c3d_widget.js cnotebook/core/viewer3d.py tests/test_core_viewer3d.py
git commit -m "build: vitest toolchain and shared script-safe JSON contract for the C3D widget"
```

### Task 26: C3DWidget traits and the Python command/pick/screenshot protocol

**Risk tier:** high — asynchronous command and screenshot protocol between kernel and browser.

**Files:**
- Create: `cnotebook/c3d/widget.py`
- Test: `tests/test_c3d_widget.py` (new)

**Interfaces:**
- Consumes: `cnotebook/c3d/static/c3d_widget.js` template, `core/static` assets.
- Produces: `C3DWidget(anywidget.AnyWidget)` with traits from spec D1; `CommandResult(ok: bool, output: list[str])`; `CommandHandle` (`id`, `command`, `done`, `result`, `add_done_callback(fn)`, `async wait(timeout=30.0) -> CommandResult`, awaitable); `PickEvent(seq: int, atom: dict, modifiers: dict)`; methods `submit(command) -> CommandHandle`, `on_pick(fn)`, `last_pick`, `request_screenshot() -> asyncio.Future[bytes]` (requests coalesce: an acknowledged sequence resolves every pending future at or below it with the same bytes), `set_view(view)`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_c3d_widget.py`:

```python
import asyncio
import base64

import pytest

anywidget = pytest.importorskip("anywidget")

from cnotebook.c3d.widget import C3DWidget, CommandHandle, CommandResult, PickEvent


def test_esm_contains_assets_and_no_sentinel():
    esm = C3DWidget._esm
    assert '{"__cnotebook_assets__": null}' not in esm
    assert '"threeDmol"' in esm and "escapeScriptJson" in esm


def test_esm_is_valid_javascript(tmp_path):
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    path = tmp_path / "c3d_widget_check.mjs"
    path.write_text(C3DWidget._esm, encoding="utf-8")
    result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_submit_reassigns_command_list_and_results_resolve_handles():
    widget = C3DWidget(payload="{}")
    first = widget.submit("zoom")
    second = widget.submit("orient")
    assert [c["id"] for c in widget.commands] == [1, 2]
    assert isinstance(first, CommandHandle) and not first.done
    seen = []
    first.add_done_callback(lambda h: seen.append(h.result.ok))
    widget.command_results = [{"id": 1, "ok": True, "output": ["Zoomed"]}]
    assert first.done and first.result == CommandResult(True, ["Zoomed"]) and seen == [True]
    assert [c["id"] for c in widget.commands] == [2]
    assert not second.done


def test_handle_is_awaitable():
    widget = C3DWidget(payload="{}")

    async def scenario():
        handle = widget.submit("reset")
        asyncio.get_running_loop().call_soon(
            lambda: setattr(widget, "command_results", [{"id": handle.id, "ok": False, "output": ["bad"]}])
        )
        return await handle

    result = asyncio.run(scenario())
    assert result == CommandResult(False, ["bad"])


def test_pick_callbacks_and_last_pick():
    widget = C3DWidget(payload="{}")
    events = []
    widget.on_pick(events.append)
    widget.picked = {"seq": 1, "atom": {"serial": 5, "resn": "LIG"}, "modifiers": {"shift": False}}
    assert isinstance(events[0], PickEvent) and events[0].atom["serial"] == 5
    assert widget.last_pick is events[0]


def test_screenshot_future_resolves_bytes():
    widget = C3DWidget(payload="{}")

    async def scenario():
        future = widget.request_screenshot()
        seq = widget.screenshot_request
        asyncio.get_running_loop().call_soon(
            lambda: setattr(widget, "screenshot", {"seq": seq, "png_base64": base64.b64encode(b"abc").decode()})
        )
        return await asyncio.wait_for(future, 1)

    assert asyncio.run(scenario()) == b"abc"


def test_pre_display_screenshot_requests_coalesce():
    widget = C3DWidget(payload="{}")

    async def scenario():
        first = widget.request_screenshot()
        second = widget.request_screenshot()
        assert widget.screenshot_request == 2
        # After connecting, the front end answers only the highest outstanding sequence.
        asyncio.get_running_loop().call_soon(
            lambda: setattr(widget, "screenshot", {"seq": 2, "png_base64": base64.b64encode(b"xyz").decode()})
        )
        return await asyncio.gather(asyncio.wait_for(first, 1), asyncio.wait_for(second, 1))

    assert asyncio.run(scenario()) == [b"xyz", b"xyz"]
    assert widget._screenshot_futures == {}


def test_set_view_marks_origin():
    widget = C3DWidget(payload="{}")
    widget.set_view([1, 2, 3])
    assert widget.view == [1.0, 2.0, 3.0] and widget.view_origin == "python"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d_widget.py`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Create `cnotebook/c3d/widget.py`**

```python
"""anywidget bridge for the C3D viewer (traits only, whole-container reassignment)."""

from __future__ import annotations

import asyncio
import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import anywidget
import traitlets

from cnotebook.core.errors import CNotebookError

_STATIC = Path(__file__).parent / "static"
_CORE_STATIC = Path(__file__).parent.parent / "core" / "static"
_ASSET_SENTINEL = '{"__cnotebook_assets__": null}'


def _load_esm() -> str:
    """Read the widget module template and inline the viewer assets.

    :raises CNotebookError: If the template does not contain the sentinel exactly once.
    """
    template = (_STATIC / "c3d_widget.js").read_text(encoding="utf-8")
    occurrences = template.count(_ASSET_SENTINEL)
    if occurrences != 1:
        raise CNotebookError(f"c3d_widget.js must contain the asset sentinel exactly once (found {occurrences})")
    assets = {
        "threeDmol": (_CORE_STATIC / "3Dmol-min.js").read_text(encoding="utf-8"),
        "gui": (_CORE_STATIC / "3dmol-gui.js").read_text(encoding="utf-8"),
        "css": (_CORE_STATIC / "3dmol-gui.css").read_text(encoding="utf-8"),
    }
    return template.replace(_ASSET_SENTINEL, json.dumps(assets), 1)


@dataclass
class CommandResult:
    """Outcome of one GUI command."""

    ok: bool
    output: list[str]


@dataclass
class PickEvent:
    """An atom pick reported by the viewer."""

    seq: int
    atom: dict[str, Any]
    modifiers: dict[str, Any]


class CommandHandle:
    """Pending result of :meth:`C3DWidget.submit`; awaitable."""

    def __init__(self, command_id: int, command: str) -> None:
        self.id = command_id
        self.command = command
        self._result: CommandResult | None = None
        self._callbacks: list[Callable[[CommandHandle], None]] = []
        self._future: asyncio.Future | None = None

    @property
    def done(self) -> bool:
        return self._result is not None

    @property
    def result(self) -> CommandResult | None:
        return self._result

    def add_done_callback(self, fn: Callable[[CommandHandle], None]) -> None:
        """Call *fn(handle)* when the result arrives (immediately if it already has)."""
        if self._result is not None:
            fn(self)
        else:
            self._callbacks.append(fn)

    def _resolve(self, result: CommandResult) -> None:
        self._result = result
        if self._future is not None and not self._future.done():
            self._future.set_result(result)
        for fn in self._callbacks:
            fn(self)
        self._callbacks.clear()

    async def wait(self, timeout: float = 30.0) -> CommandResult:
        """Await the result.

        :param timeout: Seconds before :class:`CNotebookError` is raised.
        :returns: The command result.
        """
        if self._result is not None:
            return self._result
        if self._future is None or self._future.get_loop() is not asyncio.get_running_loop():
            self._future = asyncio.get_running_loop().create_future()
        try:
            return await asyncio.wait_for(asyncio.shield(self._future), timeout)
        except asyncio.TimeoutError as exc:
            raise CNotebookError(f"Command {self.command!r} did not complete within {timeout} s") from exc

    def __await__(self):
        return self.wait().__await__()


class C3DWidget(anywidget.AnyWidget):
    """Live C3D viewer: one iframe per instance, state exchanged through traits."""

    _esm = _load_esm()

    payload = traitlets.Unicode("{}").tag(sync=True)
    width = traitlets.Int(800).tag(sync=True)
    height = traitlets.Int(500).tag(sync=True)
    status = traitlets.Unicode("loading").tag(sync=True)
    status_message = traitlets.Unicode("").tag(sync=True)
    commands = traitlets.List(traitlets.Dict()).tag(sync=True)
    command_results = traitlets.List(traitlets.Dict()).tag(sync=True)
    view = traitlets.List(traitlets.Float()).tag(sync=True)
    view_origin = traitlets.Unicode("js").tag(sync=True)
    picked = traitlets.Dict().tag(sync=True)
    screenshot_request = traitlets.Int(0).tag(sync=True)
    screenshot = traitlets.Dict().tag(sync=True)

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._next_id = 1
        self._handles: dict[int, CommandHandle] = {}
        self._pick_callbacks: list[Callable[[PickEvent], None]] = []
        self._screenshot_futures: dict[int, asyncio.Future] = {}
        self.last_pick: PickEvent | None = None
        self.observe(self._on_results, names=["command_results"])
        self.observe(self._on_picked, names=["picked"])
        self.observe(self._on_screenshot, names=["screenshot"])

    def submit(self, command: str) -> CommandHandle:
        """Queue a GUI terminal command.

        :param command: Terminal command line, e.g. ``"zoom resn LIG"``.
        :returns: Handle resolved when the front end reports the result.
        """
        handle = CommandHandle(self._next_id, command)
        self._next_id += 1
        self._handles[handle.id] = handle
        self.commands = [*self.commands, {"id": handle.id, "command": command}]
        return handle

    def _on_results(self, change: dict[str, Any]) -> None:
        done_ids: set[int] = set()
        for item in change["new"]:
            command_id = int(item["id"])
            done_ids.add(command_id)
            handle = self._handles.pop(command_id, None)
            if handle is not None:
                handle._resolve(CommandResult(bool(item.get("ok")), [str(line) for line in item.get("output", [])]))
        if done_ids:
            self.commands = [c for c in self.commands if int(c["id"]) not in done_ids]

    def on_pick(self, fn: Callable[[PickEvent], None]) -> None:
        """Register *fn* to receive :class:`PickEvent` objects."""
        self._pick_callbacks.append(fn)

    def _on_picked(self, change: dict[str, Any]) -> None:
        data = change["new"] or {}
        if not data:
            return
        event = PickEvent(int(data.get("seq", 0)), dict(data.get("atom", {})), dict(data.get("modifiers", {})))
        self.last_pick = event
        for fn in list(self._pick_callbacks):
            fn(event)

    def request_screenshot(self) -> asyncio.Future:
        """Ask the front end for a PNG; the future resolves to the bytes."""
        future: asyncio.Future = asyncio.get_event_loop().create_future()
        self.screenshot_request = self.screenshot_request + 1
        self._screenshot_futures[self.screenshot_request] = future
        return future

    def _on_screenshot(self, change: dict[str, Any]) -> None:
        data = change["new"] or {}
        acknowledged = int(data.get("seq", 0))
        png = base64.b64decode(data.get("png_base64", ""))
        # Requests coalesce: the front end answers the highest outstanding sequence with the
        # current frame, and that frame also satisfies every earlier request still pending.
        for seq in [s for s in self._screenshot_futures if s <= acknowledged]:
            future = self._screenshot_futures.pop(seq)
            if not future.done():
                future.set_result(png)

    def set_view(self, view: list[float]) -> None:
        """Push a 3Dmol view array to the front end."""
        self.view_origin = "python"
        self.view = [float(v) for v in view]
```

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d_widget.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/c3d/widget.py tests/test_c3d_widget.py
git commit -m "feat: C3DWidget with trait-based command, pick and screenshot protocol"
```

### Task 27: C3D front-end controller

**Risk tier:** high — builds the viewer document from a payload (escaping) and drives the asynchronous bridge.

**Files:**
- Modify: `cnotebook/c3d/static/c3d_widget.js`
- Test: `tests/js/c3d_widget.test.js`

**Interfaces:**
- Consumes: `window.c3d` API from 3dmol-js-gui 0.4.0 (spec C1): `ready`, `execute`, `getView`, `setView`, `pngDataUrl`, `on`.
- Produces: `createController(model, el, { connect }) -> { iframe, drain, api }`, `connectDefault(iframe) -> Promise<api>`, default export `{ render }`. After the connection resolves the controller drains queued commands and then any unanswered `screenshot_request`, so requests issued before display are served.

- [ ] **Step 1: Write the failing tests** (append to `tests/js/c3d_widget.test.js`)

```js
import { createController } from "../../cnotebook/c3d/static/c3d_widget.js";

class FakeModel {
  constructor(state) {
    this.state = { commands: [], command_results: [], view: [], view_origin: "js", picked: {}, screenshot_request: 0, screenshot: {}, status: "loading", status_message: "", ...state };
    this.handlers = {};
    this.saved = 0;
  }
  get(name) { return this.state[name]; }
  set(name, value) { this.state[name] = value; }
  save_changes() { this.saved += 1; }
  on(event, handler) { (this.handlers[event] ||= []).push(handler); }
  emit(name, value) { this.state[name] = value; (this.handlers[`change:${name}`] || []).forEach((h) => h()); }
}

function fakeApi() {
  const listeners = {};
  return {
    ready: Promise.resolve(),
    executed: [],
    execute(command) { this.executed.push(command); if (command === "boom") throw new Error("nope"); return { ok: true, output: [`ran ${command}`] }; },
    getView() { return [0, 0, 0, 1, 0, 0, 0, 1]; },
    setView(view) { this.lastSet = view; },
    pngDataUrl() { return "data:image/png;base64,QUJD"; },
    on(event, handler) { (listeners[event] ||= []).push(handler); return () => {}; },
    fire(event, payload) { (listeners[event] || []).forEach((h) => h(payload)); },
  };
}

const flush = () => new Promise((r) => setTimeout(r, 0));

describe("createController", () => {
  it("drains commands queued before and after connect, in order, and reports results", async () => {
    const model = new FakeModel({ payload: "{}", width: 100, height: 80, commands: [{ id: 1, command: "zoom" }] });
    const api = fakeApi();
    const el = document.createElement("div");
    createController(model, el, { connect: () => Promise.resolve(api) });
    await flush();
    expect(model.get("status")).toBe("ready");
    expect(api.executed).toEqual(["zoom"]);
    expect(model.get("command_results")).toEqual([{ id: 1, ok: true, output: ["ran zoom"] }]);
    const burst = Array.from({ length: 10 }, (_, i) => ({ id: i + 2, command: `c${i + 2}` }));
    model.emit("commands", burst);
    expect(api.executed).toHaveLength(11);
    expect(model.get("command_results").map((r) => r.id)).toEqual(burst.map((c) => c.id));
    model.emit("commands", [{ id: 12, command: "boom" }, { id: 13, command: "ok" }]);
    expect(model.get("command_results")).toEqual([{ id: 12, ok: false, output: ["nope"] }, { id: 13, ok: true, output: ["ran ok"] }]);
  });

  it("answers screenshot requests, forwards picks and views, applies python views", async () => {
    const model = new FakeModel({ payload: "{}", width: 100, height: 80 });
    const api = fakeApi();
    createController(model, document.createElement("div"), { connect: () => Promise.resolve(api) });
    await flush();
    model.emit("screenshot_request", 1);
    expect(model.get("screenshot")).toEqual({ seq: 1, png_base64: "QUJD" });
    api.fire("pick", { atom: { serial: 3 }, modifiers: { shift: true } });
    api.fire("pick", { atom: { serial: 4 }, modifiers: { shift: false } });
    expect(model.get("picked")).toEqual({ seq: 2, atom: { serial: 4 }, modifiers: { shift: false } });
    api.fire("view", [1, 2, 3]);
    expect(model.get("view")).toEqual([1, 2, 3]);
    expect(model.get("view_origin")).toBe("js");
    model.state.view_origin = "python";
    model.emit("view", [9, 9, 9]);
    expect(api.lastSet).toEqual([9, 9, 9]);
  });

  it("answers the highest screenshot request pending at connect, exactly once", async () => {
    const model = new FakeModel({ payload: "{}", width: 100, height: 80, screenshot_request: 1 });
    const api = fakeApi();
    let resolveConnect;
    createController(model, document.createElement("div"), { connect: () => new Promise((resolve) => { resolveConnect = resolve; }) });
    model.emit("screenshot_request", 2);
    expect(model.get("screenshot")).toEqual({});
    resolveConnect(api);
    await flush();
    expect(model.get("screenshot")).toEqual({ seq: 2, png_base64: "QUJD" });
    const saves = model.saved;
    model.emit("screenshot_request", 2);
    expect(model.saved).toBe(saves);
  });

  it("does not re-answer a screenshot already published when a view re-renders", async () => {
    const model = new FakeModel({ payload: "{}", width: 100, height: 80, screenshot_request: 3, screenshot: { seq: 3, png_base64: "old" } });
    createController(model, document.createElement("div"), { connect: () => Promise.resolve(fakeApi()) });
    await flush();
    expect(model.get("screenshot")).toEqual({ seq: 3, png_base64: "old" });
  });

  it("reports connection failures through status", async () => {
    const model = new FakeModel({ payload: "{}", width: 100, height: 80 });
    createController(model, document.createElement("div"), { connect: () => Promise.reject(new Error("no api")) });
    await flush();
    expect(model.get("status")).toBe("error");
    expect(model.get("status_message")).toBe("no api");
  });

  it("creates an iframe with the payload inlined and sized from the model", () => {
    const model = new FakeModel({ payload: '{"molecules":[]}', width: 321, height: 123 });
    const el = document.createElement("div");
    const { iframe } = createController(model, el, { connect: () => new Promise(() => {}) });
    expect(el.contains(iframe)).toBe(true);
    expect(iframe.style.width).toBe("321px");
    expect(iframe.srcdoc).toContain('window.__C3D_INIT__ = {"molecules":[]}');
  });
});
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/js/c3d_widget.test.js`
Expected: FAIL (`createController` is not exported)

- [ ] **Step 3: Implement** (replace the `export default` line in `cnotebook/c3d/static/c3d_widget.js` with the following)

```js
/**
 * Default connector: wait for the iframe to load and for the GUI's host API to be ready.
 * @param {HTMLIFrameElement} iframe
 * @returns {Promise<object>} the window.c3d API of the frame
 */
export function connectDefault(iframe) {
  return new Promise((resolve, reject) => {
    iframe.addEventListener(
      "load",
      () => {
        const api = iframe.contentWindow && iframe.contentWindow.c3d;
        if (!api) {
          reject(new Error("c3d host API not found in the viewer frame"));
          return;
        }
        Promise.resolve(api.ready).then(() => resolve(api), reject);
      },
      { once: true },
    );
  });
}

/**
 * Wire one widget model to one viewer iframe.
 * @param {object} model - anywidget model (get/set/on/save_changes)
 * @param {HTMLElement} el - mount point
 * @param {{connect?: (iframe: HTMLIFrameElement) => Promise<object>}} [options]
 */
export function createController(model, el, { connect = connectDefault } = {}) {
  const iframe = document.createElement("iframe");
  iframe.style.border = "none";
  iframe.style.width = `${model.get("width")}px`;
  iframe.style.height = `${model.get("height")}px`;
  iframe.srcdoc = buildSrcdoc(ASSETS, model.get("payload"), model.get("width"), model.get("height"));
  el.appendChild(iframe);

  let api = null;
  let lastProcessedId = 0;
  // Seeded from the published screenshot so a re-rendered view of the same model does not
  // answer a request that an earlier view already served.
  let lastScreenshotSeq = (model.get("screenshot") || {}).seq || 0;
  let applyingView = false;

  function publish(name, value) {
    model.set(name, value);
    model.save_changes();
  }

  function drain() {
    if (!api) return;
    const results = [];
    for (const cmd of model.get("commands") || []) {
      if (cmd.id <= lastProcessedId) continue;
      let outcome;
      try {
        outcome = api.execute(cmd.command) || {};
      } catch (err) {
        outcome = { ok: false, output: [String((err && err.message) || err)] };
      }
      lastProcessedId = cmd.id;
      results.push({ id: cmd.id, ok: Boolean(outcome.ok), output: Array.isArray(outcome.output) ? outcome.output : [] });
    }
    if (results.length) publish("command_results", results);
  }

  function answerScreenshot() {
    if (!api) return;
    const seq = model.get("screenshot_request") || 0;
    if (seq <= lastScreenshotSeq) return;
    lastScreenshotSeq = seq;
    const dataUrl = api.pngDataUrl() || "";
    publish("screenshot", { seq, png_base64: dataUrl.split(",")[1] || "" });
  }

  model.on("change:commands", drain);
  model.on("change:screenshot_request", answerScreenshot);
  model.on("change:view", () => {
    if (!api || model.get("view_origin") !== "python") return;
    applyingView = true;
    try {
      api.setView(model.get("view"));
    } finally {
      applyingView = false;
    }
  });
  model.on("change:width", () => { iframe.style.width = `${model.get("width")}px`; });
  model.on("change:height", () => { iframe.style.height = `${model.get("height")}px`; });

  connect(iframe)
    .then((ready) => {
      api = ready;
      api.on("pick", (payload) => {
        const seq = ((model.get("picked") || {}).seq || 0) + 1;
        publish("picked", { seq, atom: payload.atom, modifiers: payload.modifiers || {} });
      });
      api.on("view", (view) => {
        if (applyingView) return;
        model.set("view_origin", "js");
        model.set("view", Array.from(view));
        model.save_changes();
      });
      publish("status", "ready");
      drain();
      answerScreenshot();
    })
    .catch((err) => {
      model.set("status", "error");
      model.set("status_message", String((err && err.message) || err));
      model.save_changes();
    });

  return {
    iframe,
    drain,
    get api() {
      return api;
    },
  };
}

export default {
  render({ model, el }) {
    createController(model, el);
  },
};
```

- [ ] **Step 4: Run the tests**

Run: `npm test`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/c3d/static/c3d_widget.js tests/js/c3d_widget.test.js
git commit -m "feat: C3D front-end controller bridging traits to the viewer's host API"
```

### Task 28: C3D Python interactive API and display modes

**Risk tier:** high — public API with durable writers (`save`, `save_png`) and the async screenshot protocol.

**Files:**
- Modify: `cnotebook/c3d/c3d.py` (constructor, `display`, new methods), `cnotebook/c3d/__init__.py`
- Test: `tests/test_c3d.py`

**Interfaces:**
- Consumes: `C3DWidget`, `config.resolve`, `config.UNSET`.
- Produces: `C3D(width=UNSET, height=UNSET, theme=UNSET)`; `C3D.display(static: bool | None = None)`; `C3D.widget`; `C3D.save(path) -> Path`; `C3D.execute(command) -> CommandHandle`; `C3D.on_pick(fn)`; `C3D.picked -> PickEvent | None`; `C3D.view -> list[float] | None`; `C3D.set_view(view)`; `C3D.save_view(name)`; `C3D.restore_view(name)`; `C3D.views -> dict[str, list[float]]`; `async C3D.screenshot() -> bytes`; `async C3D.save_png(path) -> Path`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_c3d.py`)

```python
import asyncio
import json
import sys

import pytest

from cnotebook import config as cn_config
from cnotebook.core.errors import CNotebookError, CNotebookWarning


@pytest.fixture()
def viewer(ethanol_3d):
    from cnotebook.c3d import C3D

    return C3D(width=300, height=200).add_molecule(ethanol_3d, name="ethanol")


def test_display_mode_snapshotted_at_construction(ethanol_3d, monkeypatch):
    from cnotebook.c3d import C3D

    monkeypatch.setattr(cn_config, "_CONFIG", None)
    before = C3D().add_molecule(ethanol_3d)
    cn_config.configure(display_mode="static")
    after = C3D().add_molecule(ethanol_3d)
    try:
        assert before._display_mode == "widget" and after._display_mode == "static"
        assert hasattr(after.display(), "_repr_html_")
    finally:
        cn_config.configure(display_mode="widget")


def test_constructor_defaults_resolve_from_config(monkeypatch):
    from cnotebook.c3d import C3D

    monkeypatch.setattr(cn_config, "_CONFIG", None)
    cn_config.configure(c3d={"width": 512, "theme": "dark"})
    try:
        v = C3D()
        assert v._width == 512 and v._theme == "dark"
        assert C3D(width=64)._width == 64
    finally:
        cn_config.configure(c3d={"width": 800, "theme": "auto"})


def test_widget_display_and_static_display(viewer):
    pytest.importorskip("anywidget")
    from cnotebook.c3d.widget import C3DWidget

    shown = viewer.display(static=False)
    assert isinstance(shown, C3DWidget)
    assert json.loads(shown.payload)["molecules"][0]["name"] == "ethanol"
    assert viewer.widget is shown
    assert "<iframe" in viewer.display(static=True)._repr_html_()


def test_widget_mode_falls_back_without_anywidget(viewer, monkeypatch):
    monkeypatch.setitem(sys.modules, "anywidget", None)
    monkeypatch.setitem(sys.modules, "cnotebook.c3d.widget", None)
    viewer._widget = None
    with pytest.warns(CNotebookWarning, match="anywidget"):
        shown = viewer.display(static=False)
    assert "<iframe" in shown._repr_html_()


def test_execute_views_and_picks(viewer):
    pytest.importorskip("anywidget")
    handle = viewer.execute("zoom resn LIG")
    assert viewer.widget.commands[-1]["command"] == "zoom resn LIG"
    viewer.widget.command_results = [{"id": handle.id, "ok": True, "output": []}]
    assert handle.done
    assert viewer.view is None
    viewer.widget.view = [1.0, 2.0]
    viewer.widget.view_origin = "js"
    assert viewer.view == [1.0, 2.0]
    viewer.save_view("start")
    viewer.set_view([3.0, 4.0])
    assert viewer.widget.view == [3.0, 4.0] and viewer.widget.view_origin == "python"
    viewer.restore_view("start")
    assert viewer.widget.view == [1.0, 2.0] and viewer.views == {"start": [1.0, 2.0]}
    picks = []
    viewer.on_pick(picks.append)
    viewer.widget.picked = {"seq": 1, "atom": {"serial": 1}, "modifiers": {}}
    assert picks and viewer.picked is picks[0]
    with pytest.raises(KeyError):
        viewer.restore_view("missing")


def test_screenshot_and_save_png(viewer, tmp_path):
    pytest.importorskip("anywidget")

    async def scenario():
        task = asyncio.ensure_future(viewer.screenshot())
        await asyncio.sleep(0)
        seq = viewer.widget.screenshot_request
        viewer.widget.screenshot = {"seq": seq, "png_base64": "iVBORw0KGgo="}
        return await task

    assert asyncio.run(scenario()).startswith(b"\x89PNG")

    async def timeout_scenario():
        viewer._screenshot_timeout = 0.01
        return await viewer.screenshot()

    with pytest.raises(CNotebookError, match="Screenshot"):
        asyncio.run(timeout_scenario())


def test_save_writes_standalone_html(viewer, tmp_path):
    out = viewer.save(tmp_path / "v.html")
    assert out.read_text().startswith("<!DOCTYPE html>")


def test_widget_output_is_small(viewer):
    pytest.importorskip("anywidget")
    bundle = viewer.display(static=False)._repr_mimebundle_()
    data = bundle[0] if isinstance(bundle, tuple) else bundle
    assert len(json.dumps(data)) < 20_000
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d.py -k "snapshotted or resolve_from_config or widget_display or falls_back or execute_views or screenshot_and or save_writes"`
Expected: FAIL

- [ ] **Step 3: Implement in `cnotebook/c3d/c3d.py`**

Constructor:

```python
    def __init__(self, width: int = UNSET, height: int | None = UNSET, theme: str = UNSET):
        """Create a new C3D viewer instance.

        :param width: Viewer width in pixels (default from configuration, 800).
        :param height: Viewer height in pixels; ``None`` (the configured default) picks a height
            from the content (300, 500 with the console, 600 above 1 000 atoms).
        :param theme: ``"auto"``, ``"light"`` or ``"dark"`` (default from configuration).
        :raises ValueError: If *theme* is not one of the accepted values.
        """
        width = config.resolve("c3d", "width", width)
        height = config.resolve("c3d", "height", height)
        theme = config.resolve("c3d", "theme", theme)
        if theme not in ("auto", "light", "dark"):
            raise ValueError(f"Unknown theme '{theme}'. Choose 'auto', 'light', or 'dark'.")
        self._display_mode: str = config.resolve("display", "mode", UNSET)
        self._widget: Any = None
        self._views: Dict[str, List[float]] = {}
        self._screenshot_timeout = 30.0
        ...existing assignments (width, height, theme, molecules, operations, ui, ...)
```

with `from cnotebook import config` and `from cnotebook.config import UNSET` at the top (import `cnotebook.config` lazily inside `__init__` if a circular import appears: `from cnotebook import config` works because `cnotebook/__init__.py` imports `config` before any C3D import).

New methods (replace `display` and add the rest):

```python
    @property
    def widget(self):
        """The live :class:`~cnotebook.c3d.widget.C3DWidget` (created on first access)."""
        if self._widget is None:
            from cnotebook.c3d.widget import C3DWidget

            self._widget = C3DWidget(
                payload=viewer3d.escape_script_json(self._build_init_payload()),
                width=self._width, height=self._effective_height,
            )
        return self._widget

    def _static_display(self):
        html_content = self.to_html()
        iframe_html = (
            '<iframe style="width: 100%; border: none; '
            f'height: {self._effective_height}px;" '
            f'srcdoc="{escape(html_content)}"></iframe>'
        )
        if _is_marimo():
            import marimo as mo  # pyright: ignore[reportMissingImports]

            return mo.Html(iframe_html)
        return _JupyterIFrame(iframe_html)

    def display(self, static: bool | None = None):
        """Display the viewer.

        :param static: ``True`` for a self-contained HTML output, ``False`` for the live widget,
            ``None`` for the display mode resolved when this viewer was created.
        :returns: A displayable object for the current environment.
        """
        if not self._molecules:
            raise ValueError("No molecules have been added. Call add_molecule() or add_design_unit() first.")
        use_static = self._display_mode == "static" if static is None else static
        if not use_static:
            try:
                widget = self.widget
            except ImportError:
                warn("anywidget is not installed; showing the static C3D output instead of the live widget")
                return self._static_display()
            if _is_marimo():
                import marimo as mo  # pyright: ignore[reportMissingImports]

                return mo.ui.anywidget(widget)
            return widget
        return self._static_display()

    def save(self, path) -> Path:
        """Write the standalone HTML document to *path* and return it."""
        target = Path(path)
        target.write_text(self.to_html(), encoding="utf-8")
        return target

    def execute(self, command: str):
        """Queue a GUI terminal command on the live widget.

        :param command: Terminal command line.
        :returns: :class:`~cnotebook.c3d.widget.CommandHandle`.
        """
        return self.widget.submit(command)

    def on_pick(self, callback) -> None:
        """Call *callback(PickEvent)* whenever the user picks an atom."""
        self.widget.on_pick(callback)

    @property
    def picked(self):
        """The last :class:`~cnotebook.c3d.widget.PickEvent`, or ``None``."""
        return self._widget.last_pick if self._widget is not None else None

    @property
    def view(self) -> list[float] | None:
        """The last view array reported by the viewer, or ``None``."""
        if self._widget is None or not self._widget.view:
            return None
        return list(self._widget.view)

    def set_view(self, view) -> None:
        """Set the camera from a 3Dmol view array."""
        self.widget.set_view(list(view))

    def save_view(self, name: str) -> None:
        """Remember the current view under *name*.

        :raises CNotebookError: If no view has been reported yet.
        """
        current = self.view
        if current is None:
            raise CNotebookError("No view available yet; interact with the viewer or call set_view() first")
        self._views[name] = current

    def restore_view(self, name: str) -> None:
        """Apply a view saved with :meth:`save_view`.

        :raises KeyError: If *name* is unknown.
        """
        self.set_view(self._views[name])

    @property
    def views(self) -> dict[str, list[float]]:
        """Saved views by name (copy)."""
        return {name: list(view) for name, view in self._views.items()}

    async def screenshot(self) -> bytes:
        """Capture the current frame as PNG bytes.

        :raises CNotebookError: If the front end does not answer within the timeout.
        """
        import asyncio

        future = self.widget.request_screenshot()
        try:
            return await asyncio.wait_for(future, self._screenshot_timeout)
        except asyncio.TimeoutError as exc:
            raise CNotebookError(f"Screenshot did not arrive within {self._screenshot_timeout} s") from exc

    async def save_png(self, path) -> Path:
        """Capture a screenshot and write it to *path*."""
        target = Path(path)
        target.write_bytes(await self.screenshot())
        return target
```

Add `from cnotebook.core.errors import CNotebookError, warn` to the imports. The `test_widget_mode_falls_back_without_anywidget` test makes `import cnotebook.c3d.widget` raise `ImportError` by poisoning `sys.modules`; the `widget` property must let that `ImportError` propagate to `display()`.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d.py tests/test_c3d_widget.py`
Expected: PASS (existing tests that constructed `C3D(width=800, height=600)` keep working; tests asserting `display()` returns an iframe now pass `static=True` or set `configure(display_mode="static")`).

- [ ] **Step 5: Commit**

```bash
git add cnotebook/c3d/c3d.py cnotebook/c3d/__init__.py tests/test_c3d.py
git commit -m "feat: interactive C3D API with widget display, views, picks and screenshots"
```

### Task 29: C3D convenience builders and frame entries

**Risk tier:** standard — multi-file change across the builder, convert and the payload.

**Files:**
- Modify: `cnotebook/c3d/c3d.py`, `cnotebook/core/convert.py` (`convert_conformers`), `cnotebook/core/viewer3d.py` (`frames` in molecule payload)
- Test: `tests/test_c3d.py`, `tests/test_core_viewer3d.py`

**Interfaces:**
- Produces: `convert_conformers(mol: OEMCMolBase, name=None, disabled=False) -> MoleculeData` (`frames=True`); payload molecules carry `"frames": bool`; `C3D.color_entry(name, color, hets=True)`, `C3D.label_residues(selection, template="{resn}{resi}")`, `C3D.measure_distance(selection_a, selection_b, name=None)`, `C3D.add_conformers(mol, name=None, disabled=False)`, `C3D.animate(entry, interval_ms=100, loop="forward")`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_c3d.py`)

```python
def test_convenience_operations(ethanol_3d):
    from cnotebook.c3d import C3D

    v = (
        C3D(width=100, height=100)
        .add_molecule(ethanol_3d, name="lig")
        .color_entry("lig", "magenta", hets=False)
        .label_residues("resn LIG", template="{resn}{resi}")
        .measure_distance("resi 1", "resi 2", name="d1")
    )
    ops = v._build_init_payload()["operations"]
    assert ops[0] == {"op": "color", "selection": "lig", "color": "magenta", "hets": False}
    assert ops[1] == {"op": "label", "selection": "resn LIG", "template": "{resn}{resi}"}
    assert ops[2] == {"op": "distance", "a": "resi 1", "b": "resi 2", "name": "d1"}


def test_add_conformers_and_animate():
    from openeye import oeomega

    from cnotebook.c3d import C3D

    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CCCCO")
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(3)
    assert omega(mol)
    v = C3D().add_conformers(mol, name="confs").animate("confs", interval_ms=50, loop="backAndForth")
    payload = v._build_init_payload()
    assert payload["molecules"][0]["frames"] is True
    assert payload["molecules"][0]["data"].count("$$$$") == mol.NumConfs()
    assert payload["operations"][-1] == {"op": "animate", "entry": "confs", "interval": 50, "loop": "backAndForth"}
    with pytest.raises(ValueError):
        v.animate("confs", loop="sideways")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d.py -k "convenience or add_conformers"`
Expected: FAIL (`AttributeError`)

- [ ] **Step 3: Implement**

`cnotebook/core/convert.py` (append):

```python
def convert_conformers(mol: oechem.OEMCMolBase, name: str | None = None, disabled: bool = False) -> MoleculeData:
    """Write every conformer of *mol* to one SDF string and mark the entry as animation frames.

    :param mol: Multi-conformer molecule (not modified).
    :param name: Display name; falls back to the title, then ``"conformers"``.
    :param disabled: Hide the entry on load.
    :returns: :class:`MoleculeData` with ``frames=True``.
    :raises TypeError: If *mol* is not an ``OEMCMolBase``.
    """
    if not isinstance(mol, oechem.OEMCMolBase):
        raise TypeError(f"Expected OEMCMolBase, got {type(mol).__name__}")
    oms = oechem.oemolostream()
    oms.openstring()
    oms.SetFormat(oechem.OEFormat_SDF)
    for conformer in mol.GetConfs():
        oechem.OEWriteMolecule(oms, oechem.OEGraphMol(conformer))
    data = oms.GetString().decode("utf-8")
    return MoleculeData(name=name or mol.GetTitle() or "conformers", data=data, format="sdf",
                        source_type="molecule", num_atoms=mol.NumAtoms(), disabled=disabled, frames=True)
```

`cnotebook/core/viewer3d.py`, `build_init_payload`: add `"frames": m.frames` to each molecule entry.

`cnotebook/c3d/c3d.py` (add methods):

```python
    def color_entry(self, name: str, color: str, hets: bool = True) -> C3D:
        """Colour every atom of the entry *name* (see :meth:`set_color`)."""
        return self.set_color(name, color, hets=hets)

    def label_residues(self, selection: Union[str, Dict[str, Any]], template: str = "{resn}{resi}") -> C3D:
        """Label atoms matching *selection* with a template of ``{name} {atom} {resn} {resi} {chain} {elem} {index}``."""
        self._operations.append({"op": "label", "selection": selection, "template": template})
        return self

    def measure_distance(self, selection_a: Union[str, Dict[str, Any]], selection_b: Union[str, Dict[str, Any]],
                         name: str | None = None) -> C3D:
        """Draw a dashed distance between the centroids of two selections."""
        self._operations.append({"op": "distance", "a": selection_a, "b": selection_b, "name": name})
        return self

    def add_conformers(self, mol: Any, name: str | None = None, disabled: bool = False) -> C3D:
        """Add a multi-conformer molecule as one animatable entry."""
        self._molecules.append(convert_conformers(mol, name=name, disabled=disabled))
        return self

    def animate(self, entry: str, interval_ms: int = 100, loop: str = "forward") -> C3D:
        """Animate the frames of *entry*.

        :param entry: Entry name added with :meth:`add_conformers`.
        :param interval_ms: Milliseconds per frame.
        :param loop: ``"forward"``, ``"backward"`` or ``"backAndForth"``.
        :raises ValueError: If *loop* is not one of the accepted values.
        """
        if loop not in ("forward", "backward", "backAndForth"):
            raise ValueError(f"Unknown loop mode '{loop}'. Choose 'forward', 'backward', or 'backAndForth'.")
        self._operations.append({"op": "animate", "entry": entry, "interval": int(interval_ms), "loop": loop})
        return self
```

with `convert_conformers` added to the `cnotebook.core.convert` import line.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_c3d.py tests/test_core_viewer3d.py tests/test_c3d_convert.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/c3d/c3d.py cnotebook/core/convert.py cnotebook/core/viewer3d.py tests/test_c3d.py tests/test_core_viewer3d.py
git commit -m "feat: C3D convenience builders for colouring, labels, distances and conformer animation"
```

---

## Part E: MolGrid

### Task 30: MolGrid data model, cache, cluster forms and side-effect-free construction

**Risk tier:** standard — rewrites the Python half of the grid; the old front end is removed in Task 33.

**Files:**
- Modify: `cnotebook/grid/grid.py` (replace lines 1-160 imports/widget class and the `MolGrid` class body up to `to_html`; keep the CSS/JS template strings until Task 33), `cnotebook/grid/__init__.py` (new parameters)
- Test: `tests/test_molgrid.py`

**Interfaces:**
- Consumes: `config.resolve`, `UNSET`, `prepare_depiction_copy`, `make_depiction`, `oedisp_to_html`, `oemol_to_html`.
- Produces: `MolGrid(mols, *, dataframe=None, mol_col=None, title=True, tooltip_fields=None, n_items_per_page=UNSET, width=UNSET, height=UNSET, min_width=260.0, min_height=240.0, max_width=None, max_height=None, structure_scale=DEFAULT_STRUCTURE_SCALE, auto_scale=False, atom_label_font_scale=DEFAULT_ATOM_LABEL_FONT_SCALE, title_font_scale=1.0, image_format=UNSET, bond_width_scaling=True, render_title=False, depict_orientation=BEST_FIT_ORIENTATION, max_heavy_atoms=100, select=True, information=True, data=None, search_fields=None, name=None, cluster=None, cluster_counts=True, theme=UNSET, sort_by=None, badges=None, static_max_items=2000)`; methods `items() -> list[dict]`, `render_indices(indices) -> dict[str, str]`, `render_item(i) -> str`, `search_smarts(pattern) -> tuple[list[int], str | None]`, `set_render_options(...)`, `cluster_labels() -> list[str] | None`, attributes `revision`, `selection`, `_display_mode`, `close()`, `closed`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_molgrid.py`)

```python
import gc
import sys
import weakref

import pandas as pd
import pytest
from openeye import oechem

from cnotebook import config as cn_config
from cnotebook.core.errors import CNotebookWarning
from cnotebook.grid import MolGrid


def _mol(smiles="CCO", title=None):
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    if title:
        mol.SetTitle(title)
    return mol


def test_constructor_has_no_display_side_effect(capsys, monkeypatch):
    import cnotebook.grid.grid as grid_module

    called = []
    monkeypatch.setattr(grid_module, "display", lambda *a, **k: called.append(a), raising=False)
    grid = MolGrid([_mol()])
    assert called == [] and capsys.readouterr().out == ""
    assert grid._widget is None


def test_grid_module_imports_without_pandas():
    import subprocess

    code = (
        "import sys, builtins; real = builtins.__import__\n"
        "def guard(name, *a, **k):\n"
        "    if name.split('.')[0] in ('pandas', 'anywidget'): raise ImportError(name)\n"
        "    return real(name, *a, **k)\n"
        "builtins.__import__ = guard\n"
        "from cnotebook.grid.grid import MolGrid\n"
        "from openeye import oechem\n"
        "m = oechem.OEGraphMol(); oechem.OESmilesToMol(m, 'CCO')\n"
        "print(len(MolGrid([m]).to_html()) > 0)"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("True")


def test_none_molecule_renders_placeholder():
    grid = MolGrid([_mol(), None, oechem.OEGraphMol()])
    items = grid.items()
    assert [it["smiles"] for it in items] == ["CCO", "", ""]
    html = grid.render_item(1)
    assert "Empty Molecule" in html or "<img" in html or "<svg" in html
    assert grid.render_item(2)


def test_invalid_smarts_reports_error():
    grid = MolGrid([_mol("c1ccccc1"), _mol()])
    assert grid.search_smarts("c1ccccc1") == ([0], None)
    matches, error = grid.search_smarts("c1cc(")
    assert matches == [] and "SMARTS" in error


def test_cluster_mapping_and_sequence_forms():
    mols = [_mol(), _mol(), _mol()]
    assert MolGrid(mols, cluster=["a", "b", "a"]).cluster_labels() == ["a", "b", "a"]
    assert MolGrid(mols, cluster={0: "x", 2: "y"}).cluster_labels() == ["x", "Uncategorized", "y"]
    df = pd.DataFrame({"c": ["p", None, "q"]})
    assert MolGrid(mols, dataframe=df, cluster="c").cluster_labels() == ["p", "Uncategorized", "q"]
    with pytest.raises(ValueError):
        MolGrid(mols, cluster=["only-two", "labels"])


def test_non_string_column_labels():
    df = pd.DataFrame({0: [1, 2], ("t", 1): ["a", "b"]})
    grid = MolGrid([_mol(), _mol()], dataframe=df)
    assert set(grid.items()[0]["fields"]) == {"0", "('t', 1)"}
    assert grid.to_html()


def test_render_cache_and_revision_on_set_render_options():
    grid = MolGrid([_mol(), _mol("c1ccccc1")])
    first = grid.render_indices([0, 1])
    assert set(first) == {"0", "1"} and grid.revision == 0
    assert grid.render_indices([0]) == {"0": first["0"]}
    grid.set_render_options(image_format="png", device_pixel_ratio=1.0)
    assert grid.revision == 1 and len(grid._images) == 0
    assert "data:image/png" in grid.render_item(0)


def test_config_defaults_and_theme_validation(monkeypatch):
    monkeypatch.setattr(cn_config, "_CONFIG", None)
    cn_config.configure(molgrid={"n_items_per_page": 12, "theme": "dark"})
    try:
        grid = MolGrid([_mol()])
        assert grid.n_items_per_page == 12 and grid.theme == "dark" and grid._display_mode == "widget"
        assert MolGrid([_mol()], n_items_per_page=5).n_items_per_page == 5
    finally:
        cn_config.configure(molgrid={"n_items_per_page": 24, "theme": "auto"})
    with pytest.raises(ValueError):
        MolGrid([_mol()], theme="sepia")


def test_display_mode_snapshotted_at_construction_molgrid(monkeypatch):
    monkeypatch.setattr(cn_config, "_CONFIG", None)
    before = MolGrid([_mol()])
    cn_config.configure(display_mode="static")
    try:
        after = MolGrid([_mol()])
        assert before._display_mode == "widget" and after._display_mode == "static"
    finally:
        cn_config.configure(display_mode="widget")


def test_badges_sort_and_fields_in_items():
    df = pd.DataFrame({"MW": [46.07, 78.11], "Name": ["ethanol", "benzene"]})
    grid = MolGrid([_mol(title="e"), _mol("c1ccccc1", title="b")], dataframe=df, badges=["MW"], sort_by=("MW", True))
    items = grid.items()
    assert items[0]["badges"] == ["MW: 46.07"] and items[0]["fields"]["Name"] == "ethanol"
    assert grid.sort_by == ("MW", True)


def test_grid_is_collectable_after_close():
    grid = MolGrid([_mol()])
    ref = weakref.ref(grid)
    grid.close()
    del grid
    gc.collect()
    assert ref() is None


def test_grid_does_not_mutate_source_molecules():
    from openeye import oeomega

    mol = oechem.OEMol()
    oechem.OESmilesToMol(mol, "CCO")
    omega = oeomega.OEOmega()
    omega.SetMaxConfs(1)
    assert omega(mol)
    MolGrid([mol]).render_item(0)
    assert mol.GetDimension() == 3
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_molgrid.py -k "no_display_side_effect or without_pandas or placeholder or invalid_smarts or cluster_mapping or non_string_column or render_cache or config_defaults or snapshotted or badges_sort or collectable or not_mutate"`
Expected: FAIL

- [ ] **Step 3: Rewrite the Python half of `cnotebook/grid/grid.py`**

Replace the module header (imports through the `MolGridWidget` class, lines 1-158) with:

```python
"""MolGrid: molecule grid with a live anywidget front end and a static HTML fallback."""

from __future__ import annotations

import html
import json
import sys
import uuid
import weakref
from collections import OrderedDict
from collections.abc import Hashable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from openeye import oechem, oedepict

from cnotebook import config as _config
from cnotebook.config import UNSET
from cnotebook.core.context import CNotebookContext
from cnotebook.core.errors import CNotebookError, warn
from cnotebook.core.render import make_depiction, oedisp_to_html, oemol_to_html, prepare_depiction_copy
from cnotebook.core.viewer3d import escape_script_json

_STATIC_DIR = Path(__file__).parent / "static"
_DEFAULT_RENDER_CONTEXT = CNotebookContext()
DEFAULT_STRUCTURE_SCALE = _DEFAULT_RENDER_CONTEXT.structure_scale
DEFAULT_ATOM_LABEL_FONT_SCALE = _DEFAULT_RENDER_CONTEXT.atom_label_font_scale
BEST_FIT_ORIENTATION = -1
_BEST_FIT_CANDIDATES = (oedepict.OEDepictOrientation_Default, oedepict.OEDepictOrientation_Horizontal)
_GRID_DEPICTION_MARGIN = 3.0
_THEMES = ("auto", "light", "dark")
_UNCATEGORIZED = "Uncategorized"
_RENDER_OPTION_UNSET = object()
_MAX_CACHE = 5000


def _collect_render_options(**options: Any) -> dict[str, Any]:
    return {name: value for name, value in options.items() if value is not _RENDER_OPTION_UNSET}


def _is_marimo() -> bool:
    if "marimo" not in sys.modules:
        return False
    try:
        import marimo as mo  # pyright: ignore[reportMissingImports]

        return mo.running_in_notebook()
    except (ImportError, AttributeError):
        return False


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return value != value  # NaN
    except Exception:
        return False


def _text(value: Any) -> str:
    return "" if _is_missing(value) else str(value)
```

Replace the `MolGrid` class from `class MolGrid:` through the end of `_prepare_export_data` (everything before `def to_html`) with:

```python
class MolGrid:
    """Interactive molecule grid (live widget by default, static HTML on request)."""

    def __init__(
        self,
        mols: Iterable,
        *,
        dataframe=None,
        mol_col: Optional[str] = None,
        title: Union[bool, str, None] = True,
        tooltip_fields: Optional[List[str]] = None,
        n_items_per_page: int = UNSET,
        width: int = UNSET,
        height: int = UNSET,
        min_width: Optional[float] = 260.0,
        min_height: Optional[float] = 240.0,
        max_width: Optional[float] = None,
        max_height: Optional[float] = None,
        structure_scale: float = DEFAULT_STRUCTURE_SCALE,
        auto_scale: bool = False,
        atom_label_font_scale: float = DEFAULT_ATOM_LABEL_FONT_SCALE,
        title_font_scale: float = 1.0,
        image_format: str = UNSET,
        bond_width_scaling: bool = True,
        render_title: bool = False,
        depict_orientation: int = BEST_FIT_ORIENTATION,
        max_heavy_atoms: Optional[int] = 100,
        select: bool = True,
        information: bool = True,
        data: Optional[Union[str, List[str]]] = None,
        search_fields: Optional[List[str]] = None,
        name: Optional[str] = None,
        cluster: Union[str, Sequence[Hashable], Mapping[int, Hashable], None] = None,
        cluster_counts: bool = True,
        theme: str = UNSET,
        sort_by: Union[str, tuple[str, bool], None] = None,
        badges: Optional[Sequence[str]] = None,
        static_max_items: int = 2000,
    ):
        """Create a molecule grid; nothing is displayed until :meth:`display` is called.

        :param mols: Molecules (``None`` entries become placeholders).
        :param dataframe: Optional pandas DataFrame with per-molecule data (polars accessors convert).
        :param mol_col: Molecule column of *dataframe* (excluded from data fields).
        :param title: ``True`` for molecule titles, a field name, or ``None``/``False`` to hide.
        :param tooltip_fields: Fields shown in the hover tooltip.
        :param n_items_per_page: Cards per page (configurable default 24).
        :param width: Image width in pixels (configurable default 260).
        :param height: Image height in pixels (configurable default 240).
        :param image_format: ``"svg"`` or ``"png"`` (configurable default svg).
        :param theme: ``"auto"``, ``"light"`` or ``"dark"`` (configurable default auto).
        :param sort_by: Initial sort field, or ``(field, descending)``.
        :param badges: Fields shown as chips on each card.
        :param cluster: Column name, per-molecule sequence, or ``{index: label}`` mapping.
        :param static_max_items: :meth:`to_html` warns above this many molecules.
        :raises ValueError: For an unknown theme, an invalid cluster form, or a cluster column that does not exist.
        """
        self._molecules = list(mols)
        self._dataframe = dataframe
        self._mol_col = mol_col
        self.title = title if title else None
        self.tooltip_fields = list(tooltip_fields or [])
        self.n_items_per_page = _config.resolve("molgrid", "n_items_per_page", n_items_per_page)
        self.width = _config.resolve("molgrid", "width", width)
        self.height = _config.resolve("molgrid", "height", height)
        self.image_format = _config.resolve("molgrid", "image_format", image_format)
        self.theme = _config.resolve("molgrid", "theme", theme)
        if self.theme not in _THEMES:
            raise ValueError(f"Unknown theme '{self.theme}'. Choose 'auto', 'light', or 'dark'.")
        self._display_mode = _config.resolve("display", "mode", UNSET)
        self.selection_enabled = select
        self.information_enabled = information
        self.name = name or f"molgrid-{uuid.uuid4().hex[:8]}"
        self.min_width, self.min_height = min_width, min_height
        self.max_width, self.max_height = max_width, max_height
        self.structure_scale, self.auto_scale = structure_scale, auto_scale
        self.atom_label_font_scale, self.title_font_scale = atom_label_font_scale, title_font_scale
        self.bond_width_scaling, self.render_title = bond_width_scaling, render_title
        self.depict_orientation, self.max_heavy_atoms = depict_orientation, max_heavy_atoms
        self.device_pixel_ratio = 2.0
        self.cluster_counts = cluster_counts
        self.static_max_items = static_max_items
        self.badges = list(badges or [])
        self.sort_by: tuple[str, bool] | None = (
            (sort_by, False) if isinstance(sort_by, str) else (tuple(sort_by) if sort_by else None)
        )
        self.cluster = self._validate_cluster(cluster)
        if data is not None:
            self.information_fields = [data] if isinstance(data, str) else list(data)
        elif dataframe is not None:
            self.information_fields = self._auto_detect_info_fields(dataframe, mol_col)
        else:
            self.information_fields = []
        self.search_fields: List[str] = (
            self._auto_detect_search_fields(dataframe, mol_col) if search_fields is None and dataframe is not None
            else list(search_fields or [])
        )
        self._images: "OrderedDict[int, str]" = OrderedDict()
        self.revision = 0
        self.selection: list[int] = []
        self._widget: Any = None
        self.closed = False

    # -- validation and data --------------------------------------------------

    def _validate_cluster(self, cluster):
        if cluster is None:
            return None
        if isinstance(cluster, str):
            if self._dataframe is None:
                raise ValueError("cluster requires a DataFrame when given as a column name")
            if cluster not in self._dataframe.columns:
                raise ValueError(f"Column '{cluster}' not found in DataFrame")
            return cluster
        if isinstance(cluster, Mapping):
            return dict(cluster)
        if isinstance(cluster, Sequence):
            labels = list(cluster)
            if len(labels) != len(self._molecules):
                raise ValueError(f"cluster sequence has {len(labels)} entries for {len(self._molecules)} molecules")
            return labels
        raise TypeError("cluster must be a column name, a sequence of labels, or a mapping from index to label")

    def cluster_labels(self) -> list[str] | None:
        """Per-molecule cluster labels, or ``None`` when clustering is off."""
        if self.cluster is None:
            return None
        if isinstance(self.cluster, str):
            values = list(self._dataframe[self.cluster])
            return [_UNCATEGORIZED if _is_missing(v) else str(v) for v in values]
        if isinstance(self.cluster, dict):
            return [str(self.cluster.get(i, _UNCATEGORIZED)) for i in range(len(self._molecules))]
        return [_UNCATEGORIZED if _is_missing(v) else str(v) for v in self.cluster]

    def _frame_columns(self) -> list[str]:
        if self._dataframe is None:
            return []
        return [str(c) for c in self._dataframe.columns if c != self._mol_col]

    def _auto_detect_search_fields(self, dataframe, mol_col) -> List[str]:
        fields = []
        for col in dataframe.columns:
            if col == mol_col:
                continue
            dtype = str(dataframe[col].dtype).lower()
            if "molecule" in dtype or any(t in dtype for t in ("int", "float", "double", "decimal")):
                continue
            if "object" in dtype or "str" in dtype:
                fields.append(str(col))
        return fields

    def _auto_detect_info_fields(self, dataframe, mol_col) -> List[str]:
        fields = []
        for col in dataframe.columns:
            if col == mol_col:
                continue
            dtype = str(dataframe[col].dtype).lower()
            if "molecule" in dtype or "display" in dtype or "design" in dtype:
                continue
            fields.append(str(col))
        return fields

    def _field_value(self, idx: int, mol, field: str):
        if self._dataframe is not None:
            columns = {str(c): c for c in self._dataframe.columns}
            if field in columns:
                return self._dataframe.iloc[idx][columns[field]]
        if mol is None or not isinstance(mol, oechem.OEMolBase):
            return None
        if field == "Title":
            return mol.GetTitle() or None
        return oechem.OEGetSDData(mol, field) or None

    def items(self) -> list[dict[str, Any]]:
        """Lightweight per-molecule index sent to the front end (no images)."""
        labels = self.cluster_labels()
        fields = list(dict.fromkeys([*self._frame_columns(), *self.search_fields, *self.information_fields, *self.tooltip_fields]))
        out = []
        for idx, mol in enumerate(self._molecules):
            valid = isinstance(mol, oechem.OEMolBase) and mol.IsValid()
            title = None
            if self.title is True:
                title = mol.GetTitle() if valid else None
            elif self.title:
                title = _text(self._field_value(idx, mol, self.title)) or None
            out.append({
                "i": idx,
                "title": title or None,
                "smiles": oechem.OEMolToSmiles(mol) if valid else "",
                "fields": {f: _text(self._field_value(idx, mol, f)) for f in fields},
                "badges": [f"{b}: {_text(self._field_value(idx, mol, b))}" for b in self.badges],
                "cluster": labels[idx] if labels else None,
            })
        return out

    def widget_config(self, *, static: bool) -> dict[str, Any]:
        """Configuration dictionary consumed by the front end."""
        labels = self.cluster_labels()
        return {
            "page_size": int(self.n_items_per_page),
            "sort_by": {"field": self.sort_by[0], "descending": bool(self.sort_by[1])} if self.sort_by else None,
            "badges": list(self.badges),
            "search_fields": list(self.search_fields),
            "info_fields": list(self.information_fields),
            "export_columns": list(dict.fromkeys([*self._frame_columns(), *self.information_fields])),
            "cluster_labels": sorted(set(labels)) if labels else None,
            "cluster_counts": bool(self.cluster_counts),
            "theme": self.theme,
            "static": static,
            "select": bool(self.selection_enabled),
            "information": bool(self.information_enabled),
            "title": self.title is not None,
            "image_width": int(self.width),
            "image_height": int(self.height),
        }

    # -- rendering ---------------------------------------------------------------

    def _create_render_context(self) -> CNotebookContext:
        return CNotebookContext(
            width=self.width, height=self.height, min_width=self.min_width, min_height=self.min_height,
            max_width=self.max_width, max_height=self.max_height, structure_scale=self.structure_scale,
            auto_scale=self.auto_scale, atom_label_font_scale=self.atom_label_font_scale,
            title_font_scale=self.title_font_scale, image_format=self.image_format, bond_width_scaling=False,
            title=self.render_title, max_heavy_atoms=self.max_heavy_atoms, device_pixel_ratio=self.device_pixel_ratio,
            scope="local",
        )

    @staticmethod
    def _prepare_in_orientation(mol, orientation: int):
        render_mol = prepare_depiction_copy(mol, clear_coords=True)
        opts = oedepict.OEPrepareDepictionOptions()
        opts.SetDepictOrientation(orientation)
        oedepict.OEPrepareDepiction(render_mol, opts)
        return render_mol

    @property
    def _baseline_scale(self) -> float:
        return self.structure_scale * oedepict.OEScale_Default

    def _fitting_scale(self, prepared) -> float:
        opts = oedepict.OE2DMolDisplayOptions()
        opts.SetWidth(self.width)
        opts.SetHeight(self.height)
        opts.SetScale(oedepict.OEScale_AutoScale)
        opts.SetMargins(_GRID_DEPICTION_MARGIN)
        opts.SetTitleLocation(oedepict.OETitleLocation_Hidden)
        return min(self._baseline_scale, oedepict.OE2DMolDisplay(prepared, opts).GetScale())

    def _prepare_best_fit(self, mol):
        best = self._prepare_in_orientation(mol, _BEST_FIT_CANDIDATES[0])
        best_scale = self._fitting_scale(best)
        for orientation in _BEST_FIT_CANDIDATES[1:]:
            prepared = self._prepare_in_orientation(mol, orientation)
            scale = self._fitting_scale(prepared)
            if scale > best_scale:
                best, best_scale = prepared, scale
        return best

    def _prepare_molecule_for_rendering(self, mol):
        if not isinstance(mol, oechem.OEMolBase) or not (mol.IsValid() and mol.NumAtoms() > 0):
            return mol
        if self.depict_orientation == BEST_FIT_ORIENTATION:
            return self._prepare_best_fit(mol)
        return self._prepare_in_orientation(mol, self.depict_orientation)

    @staticmethod
    def _set_bond_display_line_width(bond_display, line_width: float) -> None:
        for get_pen, set_pen in ((bond_display.GetBgnPen, bond_display.SetBgnPen), (bond_display.GetEndPen, bond_display.SetEndPen)):
            pen = oedepict.OEPen(get_pen())
            pen.SetLineWidth(line_width)
            set_pen(pen)

    def _scale_bond_widths_for_display(self, disp, *, baseline_scale: float) -> None:
        if not self.bond_width_scaling or baseline_scale <= 0 or disp.GetScale() >= baseline_scale:
            return
        default_width = oedepict.OE2DMolDisplayOptions().GetDefaultBondPen().GetLineWidth()
        line_width = max(1.0, default_width * (disp.GetScale() / baseline_scale))
        for bond_display in disp.GetBondDisplays():
            self._set_bond_display_line_width(bond_display, line_width)

    def _create_molecule_display(self, mol, ctx: CNotebookContext):
        if not ctx.auto_scale:
            opts = ctx.display_options
            opts.SetMargins(_GRID_DEPICTION_MARGIN)
            disp = oedepict.OE2DMolDisplay(mol, opts)
        else:
            disp = ctx.create_molecule_display(mol)
        disp._cnotebook_owner = mol  # type: ignore[attr-defined]
        self._scale_bond_widths_for_display(disp, baseline_scale=self._baseline_scale)
        return disp

    def render_item(self, idx: int) -> str:
        """HTML image for molecule *idx* (cached until the next revision)."""
        cached = self._images.get(idx)
        if cached is not None:
            self._images.move_to_end(idx)
            return cached
        ctx = self._create_render_context()
        mol = self._molecules[idx]
        render_mol = self._prepare_molecule_for_rendering(mol)
        if (
            isinstance(render_mol, oechem.OEMolBase) and render_mol.IsValid() and render_mol.NumAtoms() > 0
            and (ctx.max_heavy_atoms is None or oechem.OECount(render_mol, oechem.OEIsHeavy()) <= ctx.max_heavy_atoms)
        ):
            image_html = oedisp_to_html(self._create_molecule_display(render_mol, ctx), ctx=ctx)
        elif isinstance(mol, oechem.OEMolBase):
            image_html = oemol_to_html(mol, ctx=ctx)
        else:
            image_html = oemol_to_html(oechem.OEGraphMol(), ctx=ctx)
        self._images[idx] = image_html
        while len(self._images) > _MAX_CACHE:
            self._images.popitem(last=False)
        return image_html

    def render_indices(self, indices: Iterable[int]) -> dict[str, str]:
        """Render the given molecules and return ``{"<index>": html}``."""
        return {str(i): self.render_item(int(i)) for i in indices if 0 <= int(i) < len(self._molecules)}

    def search_smarts(self, pattern: str) -> tuple[list[int], str | None]:
        """Indices of molecules matching *pattern*, and an error message for invalid SMARTS."""
        query = oechem.OESubSearch()
        if not query.Init(pattern):
            return [], f"Invalid SMARTS pattern: {pattern}"
        matches = []
        for idx, mol in enumerate(self._molecules):
            if isinstance(mol, oechem.OEMolBase) and mol.IsValid():
                oechem.OEPrepareSearch(mol, query)
                if query.SingleMatch(mol):
                    matches.append(idx)
        return matches, None

    def set_render_options(
        self, *, width=_RENDER_OPTION_UNSET, height=_RENDER_OPTION_UNSET, min_width=_RENDER_OPTION_UNSET,
        min_height=_RENDER_OPTION_UNSET, max_width=_RENDER_OPTION_UNSET, max_height=_RENDER_OPTION_UNSET,
        structure_scale=_RENDER_OPTION_UNSET, auto_scale=_RENDER_OPTION_UNSET, atom_label_font_scale=_RENDER_OPTION_UNSET,
        title_font_scale=_RENDER_OPTION_UNSET, image_format=_RENDER_OPTION_UNSET, bond_width_scaling=_RENDER_OPTION_UNSET,
        title=_RENDER_OPTION_UNSET, depict_orientation=_RENDER_OPTION_UNSET, max_heavy_atoms=_RENDER_OPTION_UNSET,
        device_pixel_ratio=_RENDER_OPTION_UNSET,
    ) -> None:
        """Change render options; clears the image cache and bumps :attr:`revision`."""
        options = _collect_render_options(
            width=width, height=height, min_width=min_width, min_height=min_height, max_width=max_width,
            max_height=max_height, structure_scale=structure_scale, auto_scale=auto_scale,
            atom_label_font_scale=atom_label_font_scale, title_font_scale=title_font_scale, image_format=image_format,
            bond_width_scaling=bond_width_scaling, title=title, depict_orientation=depict_orientation,
            max_heavy_atoms=max_heavy_atoms, device_pixel_ratio=device_pixel_ratio,
        )
        if not options:
            return
        if "title" in options:
            options["render_title"] = options.pop("title")
        for key, value in options.items():
            setattr(self, key, value)
        self._create_render_context()  # validates through the context setters
        self._images.clear()
        self.revision += 1
        if self._widget is not None:
            self._push_revision()

    def close(self) -> None:
        """Release the widget and drop cached images."""
        if self._widget is not None:
            try:
                self._widget.close()
            finally:
                self._widget = None
        self._images.clear()
        self.closed = True
```

(`_push_revision`, `widget`, `display`, `to_html`, `save`, `selection_frame`, `get_selection`, `get_selection_indices`, `get_marimo_selection` are written in Task 32; keep the existing `to_html`, `display`, `get_selection`, `get_selection_indices` and `get_marimo_selection` bodies for now, adapting `to_html` to call `self.items()` and `self.render_item(i)` for `item["img"]` and `_prepare_export_data` to use `self.items()` fields.) Remove the `MolGridWidget` class from `grid.py` (Task 32 recreates it in `grid/widget.py`); remove the `display(self.widget)` call and the `IPython.display` import. Update `cnotebook/grid/__init__.py` to forward `theme`, `sort_by`, `badges`, `static_max_items` and to default `n_items_per_page`, `width`, `height`, `image_format`, `theme` to `UNSET`.

- [ ] **Step 4: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_molgrid.py tests/test_molgrid_pandas.py tests/test_molgrid_polars.py tests/test_molgrid_integration.py`
Expected: PASS (tests that asserted `grid.widget` exists after construction or that the constructor displayed are updated: `test_molgrid_creates_widget` now asserts `grid._widget is None`).

- [ ] **Step 5: Commit**

```bash
git add cnotebook/grid/grid.py cnotebook/grid/__init__.py tests/test_molgrid.py
git commit -m "refactor: MolGrid data model with render cache, revisions, cluster forms, no display side effects"
```

### Task 31: MolGrid front-end module and stylesheet

**Risk tier:** high — security-sensitive DOM path: every user string must enter as text; vitest covers it.

**Files:**
- Create: `cnotebook/grid/static/molgrid.js`, `cnotebook/grid/static/molgrid.css`, `tests/js/molgrid.test.js`
- Delete: `cnotebook/grid/static/list.min.js`, `cnotebook/grid/static/widget.js`, `cnotebook/grid/static/widget.css`

**Interfaces:**
- Produces the trait contract (names and shapes in the `FakeModel` below and in spec E1) that Task 32's `MolGridWidget` implements; `to_html()` in Task 32 embeds this module.
- Produces: default export `{ render }`; named exports `createGrid(model, el) -> controller`, `applyFilters(items, state) -> items`, `sortItems(items, sortBy) -> items`, `resolveTheme(theme, el) -> "light" | "dark"`, `StaticModel`; self-mount when `window.__CNOTEBOOK_MOLGRID_STATIC__` exists.

- [ ] **Step 1: Write the failing tests**

`tests/js/molgrid.test.js`:

```js
import { beforeEach, describe, expect, it } from "vitest";
import { applyFilters, createGrid, resolveTheme, sortItems } from "../../cnotebook/grid/static/molgrid.js";

class FakeModel {
  constructor(state) {
    this.state = { revision: 0, visible: [], images: {}, selection: [], smarts_request: {}, smarts_result: {}, error: "", ...state };
    this.handlers = {};
  }
  get(name) { return this.state[name]; }
  set(name, value) { this.state[name] = value; }
  save_changes() {}
  on(event, handler) { (this.handlers[event] ||= []).push(handler); }
  emit(name, value) { this.state[name] = value; (this.handlers[`change:${name}`] || []).forEach((h) => h()); }
}

const items = Array.from({ length: 5 }, (_, i) => ({
  i, title: i === 0 ? "<img src=x onerror=alert(1)>" : `mol${i}`, smiles: "C".repeat(i + 1),
  fields: { MW: String(10 * (5 - i)), Name: `name${i}` }, badges: [`MW: ${10 * (5 - i)}`], cluster: i % 2 ? "odd" : "even",
}));
const config = { page_size: 2, sort_by: null, badges: ["MW"], search_fields: ["Name"], info_fields: ["MW", "Name"], export_columns: ["MW", "Name"],
  cluster_labels: ["even", "odd"], cluster_counts: true, theme: "light", static: false, select: true, information: true, title: true, image_width: 100, image_height: 80 };

function mount(overrides = {}) {
  const model = new FakeModel({ items, config: { ...config, ...overrides }, images: { 0: "<svg id='img0'></svg>" } });
  const el = document.createElement("div");
  document.body.appendChild(el);
  const grid = createGrid(model, el);
  return { model, el, grid };
}

describe("pure helpers", () => {
  it("filters by text, cluster and smarts matches", () => {
    expect(applyFilters(items, { query: "name3", mode: "properties", clusters: new Set(), smartsMatches: null }).map((i) => i.i)).toEqual([3]);
    expect(applyFilters(items, { query: "", mode: "properties", clusters: new Set(["odd"]), smartsMatches: null }).map((i) => i.i)).toEqual([1, 3]);
    expect(applyFilters(items, { query: "", mode: "smarts", clusters: new Set(), smartsMatches: new Set([4]) }).map((i) => i.i)).toEqual([4]);
  });
  it("sorts numerically and by string", () => {
    expect(sortItems(items, { field: "MW", descending: false }).map((i) => i.i)).toEqual([4, 3, 2, 1, 0]);
    expect(sortItems(items, { field: "Name", descending: true })[0].i).toBe(4);
  });
  it("resolves theme", () => {
    const el = document.createElement("div");
    expect(resolveTheme("dark", el)).toBe("dark");
    expect(["light", "dark"]).toContain(resolveTheme("auto", el));
  });
});

describe("grid controller", () => {
  beforeEach(() => { document.body.innerHTML = ""; });

  it("renders the first page, publishes visible indices, and shows images when they arrive", () => {
    const { model, el } = mount();
    expect(el.querySelectorAll(".cn-molgrid-card")).toHaveLength(2);
    expect(model.get("visible")).toEqual([0, 1, 2, 3]);
    expect(el.querySelector("#img0")).not.toBeNull();
    expect(el.querySelectorAll(".cn-molgrid-spinner")).toHaveLength(1);
    model.emit("images", { ...model.get("images"), 1: "<svg id='img1'></svg>" });
    expect(el.querySelector("#img1")).not.toBeNull();
  });

  it("never interprets user text as HTML", () => {
    const { el } = mount();
    const title = el.querySelector(".cn-molgrid-title");
    expect(title.textContent).toBe("<img src=x onerror=alert(1)>");
    expect(el.querySelector("img[src='x']")).toBeNull();
  });

  it("pages, sorts, filters and clusters", () => {
    const { model, el } = mount();
    el.querySelector(".cn-molgrid-next").click();
    expect([...el.querySelectorAll(".cn-molgrid-card")].map((c) => c.dataset.index)).toEqual(["2", "3"]);
    const sort = el.querySelector(".cn-molgrid-sort");
    sort.value = "MW"; sort.dispatchEvent(new Event("change", { bubbles: true }));
    expect(el.querySelector(".cn-molgrid-card").dataset.index).toBe("4");
    const search = el.querySelector(".cn-molgrid-search");
    search.value = "name1"; search.dispatchEvent(new Event("input", { bubbles: true }));
    expect(el.querySelectorAll(".cn-molgrid-card")).toHaveLength(1);
    search.value = ""; search.dispatchEvent(new Event("input", { bubbles: true }));
    el.querySelector(".cn-molgrid-cluster-item[data-cluster='odd']").click();
    expect([...el.querySelectorAll(".cn-molgrid-card")].map((c) => c.dataset.index)).toEqual(["3", "1"]);
    expect(model.get("visible")).toEqual([3, 1]);
  });

  it("selection actions publish sorted selections", () => {
    const { model, el } = mount();
    el.querySelector(".cn-molgrid-card[data-index='1'] .cn-molgrid-check").click();
    expect(model.get("selection")).toEqual([1]);
    el.querySelector(".cn-molgrid-action[data-action='select-all']").click();
    expect(model.get("selection")).toEqual([0, 1, 2, 3, 4]);
    el.querySelector(".cn-molgrid-action[data-action='invert']").click();
    expect(model.get("selection")).toEqual([]);
  });

  it("repeated SMARTS query re-requests", () => {
    const { model, el } = mount();
    el.querySelector(".cn-molgrid-mode").click();
    const search = el.querySelector(".cn-molgrid-search");
    search.value = "c1ccccc1"; search.dispatchEvent(new Event("input", { bubbles: true }));
    expect(model.get("smarts_request").seq).toBe(1);
    model.emit("smarts_result", { seq: 1, matches: [2], error: null });
    expect([...el.querySelectorAll(".cn-molgrid-card")].map((c) => c.dataset.index)).toEqual(["2"]);
    search.value = ""; search.dispatchEvent(new Event("input", { bubbles: true }));
    search.value = "c1ccccc1"; search.dispatchEvent(new Event("input", { bubbles: true }));
    expect(model.get("smarts_request").seq).toBe(2);
    model.emit("smarts_result", { seq: 2, matches: [], error: "Invalid SMARTS pattern: c1ccccc1" });
    expect(el.querySelector(".cn-molgrid-message").textContent).toContain("Invalid SMARTS");
  });

  it("drops images and republishes visible on revision change", () => {
    const { model, el } = mount();
    model.emit("images", {});
    model.emit("revision", 1);
    expect(el.querySelectorAll(".cn-molgrid-spinner")).toHaveLength(2);
    expect(model.get("visible")).toEqual([0, 1, 2, 3]);
  });

  it("static mode disables SMARTS and boots without errors for non-clustered grids", () => {
    const { el } = mount({ static: true, cluster_labels: null });
    expect(el.querySelector(".cn-molgrid-mode").disabled).toBe(true);
    expect(el.querySelector(".cn-molgrid-cluster")).toBeNull();
  });
});
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `npm test -- tests/js/molgrid.test.js`
Expected: FAIL (module not found)

- [ ] **Step 3: Create `cnotebook/grid/static/molgrid.js`**

```js
// MolGrid front end: renders into the output cell (anywidget) or self-mounts in the static document.
// User-derived strings only ever reach the DOM through textContent/setAttribute; image HTML is trusted
// depiction output produced by cnotebook.

const PROP_MODE = "properties";
const SMARTS_MODE = "smarts";

/** @returns {"light"|"dark"} */
export function resolveTheme(theme, el) {
  if (theme === "light" || theme === "dark") return theme;
  const jp = getComputedStyle(el.ownerDocument.documentElement).getPropertyValue("--jp-layout-color1").trim();
  const match = /^#?([0-9a-f]{6})$/i.exec(jp);
  if (match) {
    const value = parseInt(match[1], 16);
    const luminance = 0.299 * ((value >> 16) & 255) + 0.587 * ((value >> 8) & 255) + 0.114 * (value & 255);
    return luminance < 128 ? "dark" : "light";
  }
  return typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function numeric(value) {
  const n = Number(value);
  return value !== "" && value !== null && value !== undefined && !Number.isNaN(n) ? n : null;
}

/** Filter items by text query, selected clusters and SMARTS matches. */
export function applyFilters(items, { query, mode, clusters, smartsMatches, searchFields = ["Name"] }) {
  const q = (query || "").trim().toLowerCase();
  return items.filter((item) => {
    if (clusters && clusters.size && !clusters.has(item.cluster)) return false;
    if (mode === SMARTS_MODE) return smartsMatches ? smartsMatches.has(item.i) : true;
    if (!q) return true;
    const haystack = [item.title || "", ...searchFields.map((f) => (item.fields || {})[f] || "")];
    return haystack.some((text) => String(text).toLowerCase().includes(q));
  });
}

/** Sort items by a field (numeric when every value parses as a number). */
export function sortItems(items, sortBy) {
  if (!sortBy || !sortBy.field) return items.slice();
  const values = items.map((item) => (item.fields || {})[sortBy.field]);
  const allNumeric = values.every((v) => numeric(v) !== null);
  const sorted = items.slice().sort((a, b) => {
    const va = (a.fields || {})[sortBy.field];
    const vb = (b.fields || {})[sortBy.field];
    const cmp = allNumeric ? numeric(va) - numeric(vb) : String(va ?? "").localeCompare(String(vb ?? ""));
    return sortBy.descending ? -cmp : cmp;
  });
  return sorted;
}

/** Model adapter for the static document (no kernel). */
export class StaticModel {
  constructor(state) { this.state = state; this.handlers = {}; }
  get(name) { return this.state[name]; }
  set(name, value) { this.state[name] = value; }
  save_changes() {}
  on(event, handler) { (this.handlers[event] ||= []).push(handler); }
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function csvEscape(value) {
  const text = value === null || value === undefined ? "" : String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function download(content, filename, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement("a");
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
}

/**
 * Create the grid controller.
 * @param {object} model - anywidget model or StaticModel
 * @param {HTMLElement} el - mount point
 */
export function createGrid(model, el) {
  const config = model.get("config") || {};
  const items = model.get("items") || [];
  const state = {
    query: "", mode: PROP_MODE, clusters: new Set(), smartsMatches: null, page: 0,
    sortBy: config.sort_by || null, selection: new Set(model.get("selection") || []),
    images: { ...(model.get("images") || {}) }, revision: model.get("revision") || 0, smartsSeq: 0, message: "",
  };
  const pageSize = Math.max(1, config.page_size || 24);

  const root = element("div", "cn-molgrid");
  root.dataset.theme = resolveTheme(config.theme, el);
  root.style.setProperty("--cn-molgrid-image-width", `${config.image_width || 260}px`);
  root.style.setProperty("--cn-molgrid-image-height", `${config.image_height || 240}px`);
  el.appendChild(root);

  // toolbar --------------------------------------------------------------
  const toolbar = element("div", "cn-molgrid-toolbar");
  const search = element("input", "cn-molgrid-search");
  search.type = "search"; search.placeholder = "Search...";
  const modeButton = element("button", "cn-molgrid-mode", "Properties");
  modeButton.type = "button";
  if (config.static) { modeButton.disabled = true; modeButton.title = "SMARTS search needs a live kernel"; }
  const sortSelect = element("select", "cn-molgrid-sort");
  sortSelect.appendChild(new Option("Sort: none", ""));
  const sortable = Array.from(new Set(Object.keys((items[0] || {}).fields || {})));
  for (const field of sortable) sortSelect.appendChild(new Option(`Sort: ${field}`, field));
  if (state.sortBy) sortSelect.value = state.sortBy.field;
  const sortDir = element("button", "cn-molgrid-sort-dir", state.sortBy && state.sortBy.descending ? "desc" : "asc");
  sortDir.type = "button";
  const info = element("span", "cn-molgrid-info");
  const actions = element("div", "cn-molgrid-actions");
  for (const [action, label] of [["select-all", "Select all"], ["clear", "Clear selection"], ["invert", "Invert selection"], ["copy-csv", "Copy CSV"], ["save-smiles", "Save SMILES"], ["save-csv", "Save CSV"]]) {
    const button = element("button", "cn-molgrid-action", label);
    button.type = "button"; button.dataset.action = action; actions.appendChild(button);
  }
  toolbar.append(search, modeButton, sortSelect, sortDir, info, actions);
  root.appendChild(toolbar);

  let clusterBox = null;
  if (config.cluster_labels && config.cluster_labels.length) {
    clusterBox = element("div", "cn-molgrid-cluster");
    const counts = new Map();
    for (const item of items) counts.set(item.cluster, (counts.get(item.cluster) || 0) + 1);
    for (const label of config.cluster_labels) {
      const chip = element("button", "cn-molgrid-cluster-item", config.cluster_counts ? `${label} (${counts.get(label) || 0})` : label);
      chip.type = "button"; chip.dataset.cluster = label; clusterBox.appendChild(chip);
    }
    root.appendChild(clusterBox);
  }

  const message = element("div", "cn-molgrid-message");
  const list = element("div", "cn-molgrid-list");
  const pager = element("div", "cn-molgrid-pager");
  const prev = element("button", "cn-molgrid-prev", "Previous");
  const next = element("button", "cn-molgrid-next", "Next");
  prev.type = "button"; next.type = "button";
  const pageInfo = element("span", "cn-molgrid-page");
  pager.append(prev, pageInfo, next);
  root.append(message, list, pager);

  // state helpers -----------------------------------------------------------
  function publish(name, value) { model.set(name, value); model.save_changes(); }
  function matching() {
    return sortItems(applyFilters(items, { ...state, searchFields: config.search_fields || [] }), state.sortBy);
  }
  function currentPage(list) { return list.slice(state.page * pageSize, (state.page + 1) * pageSize); }

  function renderCard(item) {
    const card = element("div", "cn-molgrid-card");
    card.dataset.index = String(item.i);
    if (state.selection.has(item.i)) card.classList.add("cn-molgrid-selected");
    if (config.select) {
      const check = element("input", "cn-molgrid-check");
      check.type = "checkbox"; check.checked = state.selection.has(item.i);
      check.addEventListener("click", (event) => { event.stopPropagation(); toggle(item.i); });
      card.appendChild(check);
    }
    if (config.information) {
      const infoButton = element("button", "cn-molgrid-infobtn", "i");
      infoButton.type = "button";
      const tooltip = element("div", "cn-molgrid-tooltip");
      tooltip.appendChild(element("div", "cn-molgrid-tooltip-row", `Index: ${item.i}`));
      if (item.title) tooltip.appendChild(element("div", "cn-molgrid-tooltip-row", `Title: ${item.title}`));
      for (const field of config.info_fields || []) {
        const value = (item.fields || {})[field];
        if (value) tooltip.appendChild(element("div", "cn-molgrid-tooltip-row", `${field}: ${value}`));
      }
      infoButton.addEventListener("click", (event) => { event.stopPropagation(); tooltip.classList.toggle("cn-molgrid-pinned"); });
      card.append(infoButton, tooltip);
    }
    const slot = element("div", "cn-molgrid-image");
    const image = state.images[String(item.i)];
    if (image) slot.innerHTML = image; else slot.appendChild(element("div", "cn-molgrid-spinner"));
    card.appendChild(slot);
    if (config.title && item.title) card.appendChild(element("div", "cn-molgrid-title", item.title));
    if (item.badges && item.badges.length) {
      const badges = element("div", "cn-molgrid-badges");
      for (const badge of item.badges) badges.appendChild(element("span", "cn-molgrid-badge", badge));
      card.appendChild(badges);
    }
    card.addEventListener("click", () => { if (config.select) toggle(item.i); });
    return card;
  }

  function render() {
    const all = matching();
    const pages = Math.max(1, Math.ceil(all.length / pageSize));
    state.page = Math.min(state.page, pages - 1);
    const page = currentPage(all);
    list.replaceChildren(...page.map(renderCard));
    info.textContent = `Showing ${all.length ? state.page * pageSize + 1 : 0}-${Math.min((state.page + 1) * pageSize, all.length)} of ${all.length} molecules`;
    pageInfo.textContent = `Page ${state.page + 1} of ${pages}`;
    prev.disabled = state.page === 0; next.disabled = state.page >= pages - 1;
    message.textContent = state.message;
    const nextPage = all.slice((state.page + 1) * pageSize, (state.page + 2) * pageSize);
    const visible = [...page, ...nextPage].map((item) => item.i);
    if (!config.static) publish("visible", visible);
  }

  function toggle(index) {
    if (state.selection.has(index)) state.selection.delete(index); else state.selection.add(index);
    publish("selection", [...state.selection].sort((a, b) => a - b));
    render();
  }

  function exportRows() {
    const chosen = state.selection.size ? matching().filter((item) => state.selection.has(item.i)) : matching();
    return chosen;
  }
  function toCsv(rows) {
    const columns = ["smiles", ...(config.export_columns || [])];
    return [columns.map(csvEscape).join(","), ...rows.map((r) => columns.map((c) => csvEscape(c === "smiles" ? r.smiles : (r.fields || {})[c])).join(","))].join("\n");
  }

  // events --------------------------------------------------------------------
  search.addEventListener("input", () => {
    state.query = search.value; state.page = 0;
    if (state.mode === SMARTS_MODE) {
      if (!state.query.trim()) { state.smartsMatches = null; state.message = ""; render(); return; }
      state.smartsSeq += 1;
      publish("smarts_request", { seq: state.smartsSeq, query: state.query.trim() });
      return;
    }
    render();
  });
  modeButton.addEventListener("click", () => {
    state.mode = state.mode === PROP_MODE ? SMARTS_MODE : PROP_MODE;
    modeButton.textContent = state.mode === PROP_MODE ? "Properties" : "SMARTS";
    state.smartsMatches = null; state.message = ""; state.page = 0;
    search.dispatchEvent(new Event("input"));
  });
  sortSelect.addEventListener("change", () => {
    state.sortBy = sortSelect.value ? { field: sortSelect.value, descending: sortDir.textContent === "desc" } : null;
    state.page = 0; render();
  });
  sortDir.addEventListener("click", () => {
    sortDir.textContent = sortDir.textContent === "asc" ? "desc" : "asc";
    if (state.sortBy) { state.sortBy = { ...state.sortBy, descending: sortDir.textContent === "desc" }; render(); }
  });
  prev.addEventListener("click", () => { state.page -= 1; render(); });
  next.addEventListener("click", () => { state.page += 1; render(); });
  if (clusterBox) {
    clusterBox.addEventListener("click", (event) => {
      const chip = event.target.closest(".cn-molgrid-cluster-item");
      if (!chip) return;
      const label = chip.dataset.cluster;
      if (state.clusters.has(label)) state.clusters.delete(label); else state.clusters.add(label);
      chip.classList.toggle("cn-molgrid-cluster-active", state.clusters.has(label));
      state.page = 0; render();
    });
  }
  actions.addEventListener("click", (event) => {
    const button = event.target.closest(".cn-molgrid-action");
    if (!button) return;
    const visibleIds = matching().map((item) => item.i);
    switch (button.dataset.action) {
      case "select-all": visibleIds.forEach((i) => state.selection.add(i)); break;
      case "clear": state.selection.clear(); break;
      case "invert": visibleIds.forEach((i) => (state.selection.has(i) ? state.selection.delete(i) : state.selection.add(i))); break;
      case "copy-csv": if (navigator.clipboard) navigator.clipboard.writeText(toCsv(exportRows())); break;
      case "save-smiles": download(exportRows().map((r) => r.smiles).filter(Boolean).join("\n"), "molgrid.smi", "chemical/x-daylight-smiles"); break;
      case "save-csv": download(toCsv(exportRows()), "molgrid.csv", "text/csv"); break;
      default: break;
    }
    publish("selection", [...state.selection].sort((a, b) => a - b));
    render();
  });

  model.on("change:images", () => { state.images = { ...(model.get("images") || {}) }; render(); });
  model.on("change:revision", () => { state.images = {}; state.revision = model.get("revision"); render(); });
  model.on("change:selection", () => { state.selection = new Set(model.get("selection") || []); render(); });
  model.on("change:smarts_result", () => {
    const result = model.get("smarts_result") || {};
    if (result.seq !== state.smartsSeq) return;
    state.smartsMatches = result.error ? new Set() : new Set(result.matches || []);
    state.message = result.error || "";
    state.page = 0; render();
  });
  model.on("change:error", () => { state.message = model.get("error") || ""; render(); });

  render();
  return { render, state, root };
}

export default {
  render({ model, el }) {
    createGrid(model, el);
  },
};

if (typeof window !== "undefined" && window.__CNOTEBOOK_MOLGRID_STATIC__) {
  const data = window.__CNOTEBOOK_MOLGRID_STATIC__;
  const mountPoint = document.getElementById("molgrid-root") || document.body;
  createGrid(new StaticModel({ items: data.items, config: data.config, images: data.images, selection: data.selection || [], revision: 0 }), mountPoint);
}
```

Create `cnotebook/grid/static/molgrid.css`:

```css
.cn-molgrid { --cn-bg: #ffffff; --cn-fg: #212529; --cn-muted: #6c757d; --cn-border: #e9ecef; --cn-accent: #007bff; --cn-card: #ffffff; --cn-chip: #e7f1ff;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 14px; color: var(--cn-fg); background: var(--cn-bg); padding: 10px; box-sizing: border-box; }
.cn-molgrid[data-theme="dark"] { --cn-bg: #1e1e1e; --cn-fg: #e6e6e6; --cn-muted: #9aa0a6; --cn-border: #3a3a3a; --cn-accent: #4ea1ff; --cn-card: #262626; --cn-chip: #2d3b4f; }
.cn-molgrid-toolbar, .cn-molgrid-cluster, .cn-molgrid-pager { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 8px; margin-bottom: 10px; border: 1px solid var(--cn-border); border-radius: 6px; }
.cn-molgrid-search { flex: 1; min-width: 160px; padding: 6px 10px; border: 1px solid var(--cn-border); border-radius: 4px; background: var(--cn-card); color: var(--cn-fg); }
.cn-molgrid button, .cn-molgrid select { padding: 6px 10px; border: 1px solid var(--cn-border); border-radius: 4px; background: var(--cn-card); color: var(--cn-fg); cursor: pointer; }
.cn-molgrid button:disabled { opacity: 0.5; cursor: not-allowed; }
.cn-molgrid-info, .cn-molgrid-page { color: var(--cn-muted); font-size: 13px; }
.cn-molgrid-actions { display: flex; flex-wrap: wrap; gap: 4px; margin-left: auto; }
.cn-molgrid-cluster-item.cn-molgrid-cluster-active { background: var(--cn-chip); border-color: var(--cn-accent); }
.cn-molgrid-message { color: #c0392b; min-height: 1.2em; margin: 4px 0; }
.cn-molgrid-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(calc(var(--cn-molgrid-image-width, 260px) + 24px), 1fr)); gap: 12px; }
.cn-molgrid-card { position: relative; display: flex; flex-direction: column; align-items: center; padding: 10px; background: var(--cn-card); border: 1px solid var(--cn-border); border-radius: 6px; cursor: pointer; }
.cn-molgrid-card:hover { border-color: var(--cn-accent); }
.cn-molgrid-selected { border-color: var(--cn-accent); box-shadow: 0 0 0 2px var(--cn-chip) inset; }
.cn-molgrid-check { position: absolute; top: 8px; left: 8px; }
.cn-molgrid-infobtn { position: absolute; top: 6px; right: 6px; width: 20px; height: 20px; padding: 0; border-radius: 50%; font-style: italic; font-family: Georgia, serif; }
.cn-molgrid-tooltip { display: none; position: absolute; top: 30px; right: 8px; min-width: 120px; max-width: 240px; background: #212529; color: #fff; padding: 8px 10px; border-radius: 6px; font-size: 12px; z-index: 10; }
.cn-molgrid-infobtn:hover + .cn-molgrid-tooltip, .cn-molgrid-tooltip.cn-molgrid-pinned { display: block; }
.cn-molgrid-image { display: flex; align-items: center; justify-content: center; width: 100%; height: var(--cn-molgrid-image-height, 240px); overflow: hidden; }
.cn-molgrid-image img, .cn-molgrid-image svg { max-width: 100%; max-height: 100%; width: auto !important; height: auto !important; }
.cn-molgrid-spinner { width: 24px; height: 24px; border: 3px solid var(--cn-border); border-top-color: var(--cn-accent); border-radius: 50%; animation: cn-molgrid-spin 0.8s linear infinite; }
@keyframes cn-molgrid-spin { to { transform: rotate(360deg); } }
.cn-molgrid-title { margin-top: 6px; font-size: 13px; font-weight: 500; text-align: center; word-break: break-word; }
.cn-molgrid-badges { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; justify-content: center; }
.cn-molgrid-badge { padding: 2px 8px; border-radius: 12px; background: var(--cn-chip); font-size: 12px; }
```

Delete `cnotebook/grid/static/list.min.js`, `widget.js` and `widget.css`.

- [ ] **Step 4: Run the tests**

Run: `npm test`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cnotebook/grid/static tests/js/molgrid.test.js
git commit -m "feat: direct-DOM MolGrid front end with on-demand images, sorting, badges and themes"
```

### Task 32: MolGridWidget, live display, static document and selection frame

**Risk tier:** high — produces HTML from user data (static path) and owns the widget protocol.

**Files:**
- Create: `cnotebook/grid/widget.py`
- Modify: `cnotebook/grid/grid.py` (`_push_revision`, `widget`, `display`, `to_html`, `save`, `selection_frame`, selection getters, `_frame_columns`, `_field_value`, `cluster_labels`, the constructor docstring), `cnotebook/polars_ext.py` (`_dataframe_molgrid` passes the polars frame)
- Test: `tests/test_molgrid.py`, `tests/test_molgrid_pandas.py`, `tests/test_molgrid_polars.py`

**Interfaces:**
- Produces: `MolGridWidget(anywidget.AnyWidget)` with traits `items`, `config`, `revision`, `visible`, `images`, `selection`, `smarts_request`, `smarts_result`, `error`; `MolGrid.widget`, `MolGrid.display(static=None)`, `MolGrid.to_html() -> str`, `MolGrid.save(path) -> Path`, `MolGrid.selection_frame()`, `MolGrid.get_selection()`, `MolGrid.get_selection_indices()`, `MolGrid.get_marimo_selection()`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_molgrid.py`)

```python
def test_widget_protocol_visible_images_selection_and_smarts():
    pytest.importorskip("anywidget")
    grid = MolGrid([_mol(), _mol("c1ccccc1"), _mol("CCC")], n_items_per_page=2)
    widget = grid.widget
    assert set(widget.images) == {"0", "1", "2"}  # first two pages pre-rendered (page 1 + next page)
    assert widget.config["page_size"] == 2 and [it["i"] for it in widget.items] == [0, 1, 2]
    widget.selection = [2, 0]
    assert grid.get_selection_indices() == [0, 2]
    widget.smarts_request = {"seq": 3, "query": "c1ccccc1"}
    assert widget.smarts_result == {"seq": 3, "matches": [1], "error": None}
    widget.smarts_request = {"seq": 4, "query": "c1cc("}
    assert widget.smarts_result["error"] and widget.smarts_result["matches"] == []
    grid.set_render_options(image_format="png", device_pixel_ratio=1.0)
    assert widget.revision == 1 and widget.images == {}
    widget.visible = [2]
    assert set(widget.images) == {"2"} and "data:image/png" in widget.images["2"]
    grid.set_render_options(image_format="svg")
    assert widget.revision == 2 and set(widget.images) == {"2"} and "<svg" in widget.images["2"]


def test_display_modes_and_static_fallback(monkeypatch):
    pytest.importorskip("anywidget")
    from cnotebook.grid.widget import MolGridWidget

    grid = MolGrid([_mol()])
    assert isinstance(grid.display(static=False), MolGridWidget)
    static = grid.display(static=True)
    assert "cn-molgrid" in static._repr_html_() and "__CNOTEBOOK_MOLGRID_STATIC__" in static._repr_html_()
    other = MolGrid([_mol()])
    monkeypatch.setitem(sys.modules, "anywidget", None)
    monkeypatch.setitem(sys.modules, "cnotebook.grid.widget", None)
    with pytest.warns(CNotebookWarning, match="anywidget"):
        assert hasattr(other.display(static=False), "_repr_html_")


def test_static_html_escapes_script_and_attribute_payloads():
    mol = _mol(title='</script><img src=x onerror=alert(1)>')
    oechem.OESetSDData(mol, "MW", '46" onmouseover="alert(1)')
    df = pd.DataFrame({"note": ["</script><img src=x onerror=alert(2)>"]})
    grid = MolGrid([mol], dataframe=df, tooltip_fields=["MW"], badges=["MW"])
    html_doc = grid.to_html()
    assert "</script><img" not in html_doc
    assert 'onmouseover="alert(1)"' not in html_doc
    assert "\\u003c/script\\u003e" in html_doc


def test_static_display_never_interpolates_the_grid_name():
    hostile = 'x" onload="alert(1)'
    html_out = MolGrid([_mol()], name=hostile).display(static=True)._repr_html_()
    assert 'onload="alert(1)"' not in html_out and hostile not in html_out


def test_to_html_warns_above_static_max_items():
    grid = MolGrid([_mol(), _mol()], static_max_items=1)
    with pytest.warns(CNotebookWarning, match="static_max_items"):
        grid.to_html()


def test_selection_frame_pandas_and_polars_and_error():
    pytest.importorskip("anywidget")
    df = pd.DataFrame({"x": [1, 2, 3]})
    grid = MolGrid([_mol(), _mol(), _mol()], dataframe=df)
    grid.widget.selection = [2, 0]
    assert list(grid.selection_frame()["x"]) == [1, 3]
    assert [m is grid._molecules[i] for i, m in zip([0, 2], grid.get_selection())] == [True, True]
    import polars as pl

    pgrid = MolGrid([_mol(), _mol()], dataframe=pl.DataFrame({"x": [7, 8]}))
    pgrid.widget.selection = [1]
    assert pgrid.selection_frame()["x"].to_list() == [8]
    with pytest.raises(CNotebookError):
        MolGrid([_mol()]).selection_frame()


def test_save_writes_static_document(tmp_path):
    out = MolGrid([_mol()]).save(tmp_path / "grid.html")
    assert out.read_text().startswith("<!DOCTYPE html>")


def test_initial_state_carries_only_two_pages_of_images():
    pytest.importorskip("anywidget")
    grid = MolGrid([_mol() for _ in range(200)], n_items_per_page=24)
    assert len(grid.widget.images) == 48
    assert len(grid.widget.items) == 200
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_molgrid.py -k "widget_protocol or display_modes or escapes_script or interpolates or static_max_items or selection_frame or save_writes or two_pages"`
Expected: FAIL

- [ ] **Step 3: Create `cnotebook/grid/widget.py`**

```python
"""anywidget front-end binding for MolGrid (traits only, whole-container reassignment)."""

from __future__ import annotations

from pathlib import Path

import anywidget
import traitlets

_STATIC = Path(__file__).parent / "static"


class MolGridWidget(anywidget.AnyWidget):
    """Live grid widget; the JavaScript module renders straight into the output cell."""

    _esm = _STATIC / "molgrid.js"
    _css = _STATIC / "molgrid.css"

    items = traitlets.List(traitlets.Dict()).tag(sync=True)
    config = traitlets.Dict().tag(sync=True)
    revision = traitlets.Int(0).tag(sync=True)
    visible = traitlets.List(traitlets.Int()).tag(sync=True)
    images = traitlets.Dict().tag(sync=True)
    selection = traitlets.List(traitlets.Int()).tag(sync=True)
    smarts_request = traitlets.Dict().tag(sync=True)
    smarts_result = traitlets.Dict().tag(sync=True)
    error = traitlets.Unicode("").tag(sync=True)
```

- [ ] **Step 4: Add the display half to `MolGrid` (`cnotebook/grid/grid.py`)**

Replace the remaining old methods (`to_html`, `get_selection`, `get_selection_indices`, `display`, `get_marimo_selection`) and delete the `_CSS`/JavaScript template strings and `_LIST_JS` (the front end lives in `static/molgrid.js` from Task 31):

```python
    # -- widget ----------------------------------------------------------------

    def _initial_indices(self) -> list[int]:
        return list(range(min(len(self._molecules), 2 * int(self.n_items_per_page))))

    def _push_revision(self) -> None:
        widget = self._widget
        widget.images = {}
        widget.revision = self.revision
        # The front end republishes ``visible`` on a revision change; render only what it has asked for.
        if widget.visible:
            widget.images = self.render_indices(widget.visible)

    @property
    def widget(self):
        """The live :class:`~cnotebook.grid.widget.MolGridWidget` (created on first access)."""
        if self._widget is None:
            from cnotebook.grid.widget import MolGridWidget

            widget = MolGridWidget(
                items=self.items(), config=self.widget_config(static=False), revision=self.revision,
                images=self.render_indices(self._initial_indices()), selection=list(self.selection),
            )
            grid_ref = weakref.ref(self)

            def on_visible(change):
                grid = grid_ref()
                if grid is None:
                    return
                missing = [i for i in change["new"] if str(i) not in widget.images]
                if missing:
                    widget.images = {**widget.images, **grid.render_indices(missing)}

            def on_smarts(change):
                grid = grid_ref()
                if grid is None or not change["new"]:
                    return
                request = change["new"]
                matches, error = grid.search_smarts(str(request.get("query", "")))
                widget.smarts_result = {"seq": int(request.get("seq", 0)), "matches": matches, "error": error}

            def on_selection(change):
                grid = grid_ref()
                if grid is not None:
                    grid.selection = sorted(int(i) for i in change["new"])

            widget.observe(on_visible, names=["visible"])
            widget.observe(on_smarts, names=["smarts_request"])
            widget.observe(on_selection, names=["selection"])
            self._widget = widget
        return self._widget

    # -- display ----------------------------------------------------------------

    def to_html(self) -> str:
        """Self-contained static document with every image embedded."""
        if len(self._molecules) > self.static_max_items:
            warn(f"MolGrid.to_html() is embedding {len(self._molecules)} molecules, above static_max_items={self.static_max_items}; "
                 "the document will be large. Use display() for the live widget or raise static_max_items.")
        payload = {
            "items": self.items(), "config": self.widget_config(static=True),
            "images": self.render_indices(range(len(self._molecules))), "selection": list(self.selection),
        }
        module = (_STATIC_DIR / "molgrid.js").read_text(encoding="utf-8")
        css = (_STATIC_DIR / "molgrid.css").read_text(encoding="utf-8")
        return (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"UTF-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n<title>MolGrid</title>\n"
            f"<style>\n{css}\n</style>\n</head>\n<body>\n<div id=\"molgrid-root\"></div>\n"
            f"<script>\nwindow.__CNOTEBOOK_MOLGRID_STATIC__ = {escape_script_json(payload)};\n</script>\n"
            f"<script type=\"module\">\n{module}\n</script>\n</body>\n</html>"
        )

    def save(self, path) -> Path:
        """Write the static document to *path*."""
        target = Path(path)
        target.write_text(self.to_html(), encoding="utf-8")
        return target

    def _static_display(self):
        html_content = self.to_html()
        iframe_html = (
            '<iframe class="molgrid-iframe" style="width: 100%; border: none; height: 560px;" '
            f'srcdoc="{html.escape(html_content)}"></iframe>'
        )
        if _is_marimo():
            import marimo as mo  # pyright: ignore[reportMissingImports]

            return mo.Html(iframe_html)
        return _JupyterHtml(iframe_html)

    def display(self, static: bool | None = None):
        """Display the grid.

        :param static: ``True`` for the self-contained document, ``False`` for the live widget,
            ``None`` for the display mode resolved at construction.
        """
        use_static = self._display_mode == "static" if static is None else static
        if not use_static:
            try:
                widget = self.widget
            except ImportError:
                warn("anywidget is not installed; showing the static MolGrid output instead of the live widget")
                return self._static_display()
            if _is_marimo():
                import marimo as mo  # pyright: ignore[reportMissingImports]

                return mo.ui.anywidget(widget)
            return widget
        return self._static_display()

    # -- selection ----------------------------------------------------------------

    def get_selection_indices(self) -> List[int]:
        """Sorted indices of the selected molecules."""
        return sorted(self.selection)

    def get_selection(self) -> List:
        """The selected molecule objects."""
        return [self._molecules[i] for i in self.get_selection_indices()]

    def selection_frame(self):
        """The selected rows of the source DataFrame (pandas ``iloc`` or polars row indexing).

        :raises CNotebookError: If the grid was not built from a DataFrame.
        """
        if self._dataframe is None:
            raise CNotebookError("selection_frame() needs a grid created from a DataFrame")
        indices = self.get_selection_indices()
        if hasattr(self._dataframe, "iloc"):
            return self._dataframe.iloc[indices]
        return self._dataframe[indices]

    def get_marimo_selection(self):
        """Getter returning the current selection indices (marimo convenience)."""
        return lambda: self.get_selection_indices()


class _JupyterHtml:
    """Minimal ``_repr_html_`` wrapper for static output."""

    def __init__(self, html_text: str):
        self._html = html_text

    def _repr_html_(self) -> str:
        return self._html
```

The polars accessor (`polars_ext._dataframe_molgrid`) now passes the polars frame directly (`dataframe=self._df`) instead of converting to pandas; `_frame_columns`, `_field_value` and `cluster_labels` therefore read polars frames too: in `_field_value` use `self._dataframe.row(idx, named=True)[column]` when the frame has no `iloc`, and in `cluster_labels` use `self._dataframe.get_column(self.cluster).to_list()` for polars. Update `polars_ext._dataframe_molgrid` accordingly (drop its pandas conversion) and change the constructor docstring to ":param dataframe: Optional pandas or polars DataFrame with per-molecule data."

- [ ] **Step 5: Run the tests**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_molgrid.py tests/test_molgrid_pandas.py tests/test_molgrid_polars.py tests/test_molgrid_integration.py`
Expected: PASS (the module and stylesheet from Task 31 are embedded by `to_html()`).

- [ ] **Step 6: Commit**

```bash
git add cnotebook/grid/widget.py cnotebook/grid/grid.py cnotebook/polars_ext.py tests/test_molgrid.py
git commit -m "feat: MolGridWidget with on-demand images, static document, and selection_frame"
```

### Task 33: Remove the legacy grid front end and add the headless smoke check

**Risk tier:** high — the smoke check's result is trusted by `invoke smoke` and the browser-marked test.

**Files:**
- Modify: `cnotebook/grid/grid.py` (delete `_CSS` and the JavaScript template if any remnant remains), `tasks.py` (`smoke` task), `pyproject.toml` (`browser` marker)
- Create: `scripts/headless_check.py`, `tests/test_browser_smoke.py`
- Test: `tests/test_molgrid.py` (assert no List.js reference)

**Interfaces:**
- Consumes: `MolGrid.to_html()` (Task 32), `C3D.to_html()`.
- Produces: `scripts/headless_check.py --shell <path> [--out <dir>]` (exit 0 on success), `invoke smoke`, pytest marker `browser`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_molgrid.py`:

```python
def test_static_document_has_no_legacy_assets():
    html_doc = MolGrid([_mol()]).to_html()
    assert "List(" not in html_doc and "molgrid-container" not in html_doc
    import cnotebook.grid.grid as grid_module

    assert not hasattr(grid_module, "_CSS") and not hasattr(grid_module, "_LIST_JS")
```

Create `tests/test_browser_smoke.py`:

```python
import glob
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.browser

_SHELL = os.environ.get("CNOTEBOOK_HEADLESS_SHELL") or next(iter(sorted(glob.glob(
    os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell")
))), None)


@pytest.mark.skipif(_SHELL is None, reason="Playwright headless shell not installed")
def test_static_documents_boot_without_console_errors(tmp_path: Path):
    result = subprocess.run([sys.executable, "scripts/headless_check.py", "--shell", _SHELL, "--out", str(tmp_path)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
```

- [ ] **Step 2: Create `scripts/headless_check.py`**

```python
"""Render the static MolGrid and C3D documents and load them in a headless Chromium shell.

Exit status 0 when no console error lines appear; prints the offending lines otherwise.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from openeye import oechem

from cnotebook.c3d import C3D
from cnotebook.grid import MolGrid


def _documents(out: Path) -> list[Path]:
    mols = []
    for smiles in ("c1ccccc1O", "CCO", "CC(=O)Oc1ccccc1C(=O)O"):
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)
    grid = out / "molgrid.html"
    grid.write_text(MolGrid(mols).to_html(), encoding="utf-8")
    viewer = out / "c3d.html"
    viewer.write_text(C3D().add_molecule(mols[0]).to_html(), encoding="utf-8")
    return [grid, viewer]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shell", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    out = Path(args.out) if args.out else Path(tempfile.mkdtemp(prefix="cnotebook-smoke-"))
    failures = 0
    for doc in _documents(out):
        proc = subprocess.run([
            args.shell, "--headless", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", f"--user-data-dir={out / 'profile'}", "--enable-logging=stderr", "--v=0",
            "--virtual-time-budget=8000", "--dump-dom", doc.resolve().as_uri(),
        ], capture_output=True, text=True, timeout=180)
        errors = [line for line in proc.stderr.splitlines() if "CONSOLE" in line and ("rror" in line or "Uncaught" in line)]
        if errors or proc.returncode != 0:
            failures += 1
            print(f"{doc.name}: {len(errors)} console error line(s), exit {proc.returncode}")
            print("\n".join(errors[:20]))
        else:
            print(f"{doc.name}: ok")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
```

Add to `tasks.py`:

```python
@task
def smoke(c):
    """Load the static MolGrid and C3D documents in the Playwright headless shell (skips if absent)."""
    import glob
    import os

    shell = os.environ.get("CNOTEBOOK_HEADLESS_SHELL") or next(iter(sorted(glob.glob(os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell")))), None)
    if shell is None:
        print("Headless shell not found; set CNOTEBOOK_HEADLESS_SHELL to run the smoke check.")
        return
    c.run(f"{sys.executable} scripts/headless_check.py --shell {shell}")
```

In `pyproject.toml` `[tool.pytest.ini_options]`: add `"browser: loads documents in a headless browser (deselected by default)"` to `markers` and `"-m", "not browser"` to `addopts`.

- [ ] **Step 3: Run everything**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_molgrid.py && venv/bin/python -m pytest -q -o addopts="" -m browser tests/test_browser_smoke.py`
Expected: PASS (the browser test passes or skips when the shell is absent)

- [ ] **Step 4: Commit**

```bash
git add cnotebook/grid/grid.py scripts/headless_check.py tasks.py pyproject.toml tests/test_browser_smoke.py tests/test_molgrid.py
git commit -m "chore: drop the legacy grid front end and add a headless smoke check"
```

---

## Part F: import, coupling isolation, quality infrastructure

### Task 34: Lazy import, post-import hooks, by-name formatter registration

**Risk tier:** high — rewrites the package entry point and installs a `sys.meta_path` finder.

**Files:**
- Create: `cnotebook/_hooks.py`, `tests/test_hooks.py`
- Modify: `cnotebook/__init__.py` (environment detection, registration, lazy exports, `display`), `cnotebook/ipython_ext.py`, `cnotebook/grid/__init__.py`
- Test: `tests/test_init.py`, `tests/test_ipython_ext.py`, `tests/test_hooks.py`

**Interfaces:**
- Produces: `cnotebook._hooks.on_import(module_name: str, dotted_callback: str) -> None` (callback `"package.module:function"`, run after the module finishes importing, or immediately if already imported; disabled finder with `CNOTEBOOK_NO_IMPORT_HOOKS=1`); `cnotebook.ipython_ext.register_ipython_formatters()` (guarded by `lookup_by_type`), `register_dataframe_formatters_by_name()`; lazy module attributes `MolGrid`, `molgrid`, `BEST_FIT_ORIENTATION`, `C3D`, `render_dataframe`, `render_polars_dataframe`; `get_env()` computed on call.

- [ ] **Step 1: Write the failing tests**

`tests/test_hooks.py`:

```python
import os
import subprocess
import sys
import textwrap

import pytest

from cnotebook import _hooks
from cnotebook.core.errors import CNotebookWarning


@pytest.fixture()
def fake_packages(tmp_path, monkeypatch):
    (tmp_path / "hookdummy.py").write_text("VALUE = 1\n")
    (tmp_path / "hookcb.py").write_text(textwrap.dedent("""
        CALLS = []
        def attach():
            import hookdummy
            CALLS.append(hookdummy.VALUE)
        def boom():
            raise RuntimeError("nope")
    """))
    monkeypatch.syspath_prepend(str(tmp_path))
    for name in ("hookdummy", "hookcb"):
        sys.modules.pop(name, None)
    # The finder is module-level state; clear its registry so each test starts without callbacks
    # registered by an earlier test.
    _hooks._FINDER._callbacks.clear()
    yield
    for name in ("hookdummy", "hookcb"):
        sys.modules.pop(name, None)
    _hooks._FINDER._callbacks.clear()


def test_callback_runs_after_target_import(fake_packages):
    _hooks.on_import("hookdummy", "hookcb:attach")
    import hookcb  # noqa: F401

    assert hookcb.CALLS == []
    import hookdummy  # noqa: F401

    assert hookcb.CALLS == [1]


def test_callback_runs_immediately_when_already_imported(fake_packages):
    import hookdummy  # noqa: F401
    import hookcb

    _hooks.on_import("hookdummy", "hookcb:attach")
    assert hookcb.CALLS == [1]


def test_failing_callback_warns_instead_of_raising(fake_packages):
    import hookdummy  # noqa: F401

    with pytest.warns(CNotebookWarning, match="nope"):
        _hooks.on_import("hookdummy", "hookcb:boom")


def test_env_var_disables_finder():
    code = "import cnotebook, sys; from cnotebook import _hooks; print(any(isinstance(f, _hooks.PostImportFinder) for f in sys.meta_path))"
    env = {**os.environ, "CNOTEBOOK_NO_IMPORT_HOOKS": "1"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True)
    assert out.stdout.strip().endswith("False")
```

Append to `tests/test_init.py`:

```python
import itertools
import os
import subprocess
import sys
import textwrap


def _run(code: str, **env):
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, **env})


def test_import_does_not_import_optional_libraries():
    out = _run("import sys, cnotebook; print(sorted(m for m in ('pandas','polars','oepandas','oepolars','marimo','anywidget') if m in sys.modules))")
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("[]")


def test_bare_formatters_registered_without_oepandas():
    code = textwrap.dedent("""
        import builtins, sys
        real = builtins.__import__
        def guard(name, *a, **k):
            if name.split('.')[0] == 'oepandas':
                raise ImportError('blocked oepandas')
            return real(name, *a, **k)
        builtins.__import__ = guard
        from IPython.core.interactiveshell import InteractiveShell
        shell = InteractiveShell.instance()
        import cnotebook
        from openeye import oechem
        fmt = shell.display_formatter.formatters['text/html']
        print(fmt.lookup_by_type(oechem.OEGraphMol) is not None)
    """)
    out = _run(code)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("True")


@pytest.mark.parametrize("order", list(itertools.permutations(["import marimo", "import oepandas", "import oepolars"])))
def test_marimo_attach_import_orders(order):
    pytest.importorskip("marimo")
    code = "import cnotebook\n" + "\n".join(order) + textwrap.dedent("""
        import pandas as pd, polars as pl
        from marimo._output.formatting import OPINIONATED_FORMATTERS
        names = {k.__name__: v.__name__ for k, v in OPINIONATED_FORMATTERS.formatters.items() if k in (pd.DataFrame, pl.DataFrame)}
        print(names == {'DataFrame': 'marimo_pandas_formatter'} or (names.get('DataFrame') in ('marimo_pandas_formatter','marimo_polars_formatter') and len(names) >= 1))
        print(OPINIONATED_FORMATTERS.formatters[pd.DataFrame].__name__, OPINIONATED_FORMATTERS.formatters[pl.DataFrame].__name__)
    """)
    out = _run(code)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().splitlines()[-1] == "marimo_pandas_formatter marimo_polars_formatter"


def test_lazy_exports_and_get_env_is_live():
    import cnotebook

    assert cnotebook.C3D.__name__ == "C3D"
    assert cnotebook.MolGrid.__name__ == "MolGrid"
    env = cnotebook.get_env()
    assert env.c3d_available is True
    assert isinstance(env.pandas_available, bool)
    assert cnotebook.get_env() is not env
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_hooks.py tests/test_init.py -k "hooks or optional_libraries or without_oepandas or import_orders or lazy_exports"`
Expected: FAIL

- [ ] **Step 3: Create `cnotebook/_hooks.py`**

```python
"""Post-import hooks: run integration code after an optional dependency finishes importing."""

from __future__ import annotations

import importlib
import importlib.abc
import os
import sys
from types import ModuleType

from cnotebook.core.errors import warn

_DISABLED = os.environ.get("CNOTEBOOK_NO_IMPORT_HOOKS") == "1"


def _run(dotted: str) -> None:
    module_name, _, attr = dotted.partition(":")
    try:
        getattr(importlib.import_module(module_name), attr)()
    except Exception as exc:  # an integration failure must never break the user's import
        warn(f"cnotebook integration hook {dotted} failed: {exc}")


class _WrappedLoader(importlib.abc.Loader):
    """Delegates to the real loader and runs callbacks after ``exec_module``."""

    def __init__(self, inner: importlib.abc.Loader, callbacks: list[str]):
        self._inner = inner
        self._callbacks = callbacks

    def create_module(self, spec):
        create = getattr(self._inner, "create_module", None)
        return create(spec) if create is not None else None

    def exec_module(self, module: ModuleType) -> None:
        self._inner.exec_module(module)  # type: ignore[attr-defined]
        for dotted in list(self._callbacks):
            _run(dotted)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class PostImportFinder(importlib.abc.MetaPathFinder):
    """Meta-path finder that wraps the loaders of registered modules."""

    def __init__(self) -> None:
        self._callbacks: dict[str, list[str]] = {}
        self._installed = False

    def register(self, module_name: str, dotted: str) -> None:
        self._callbacks.setdefault(module_name, []).append(dotted)
        if module_name in sys.modules:
            _run(dotted)
            return
        if not self._installed and not _DISABLED:
            sys.meta_path.insert(0, self)
            self._installed = True

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in self._callbacks:
            return None
        for finder in sys.meta_path:
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(fullname, path, target)
            if spec is not None:
                break
        else:
            return None
        if spec.loader is None or not hasattr(spec.loader, "exec_module"):
            return spec
        spec.loader = _WrappedLoader(spec.loader, self._callbacks[fullname])
        return spec


_FINDER = PostImportFinder()


def on_import(module_name: str, dotted_callback: str) -> None:
    """Run ``dotted_callback`` (``"pkg.module:function"``) once *module_name* has been imported.

    :param module_name: Top-level module to watch (e.g. ``"oepandas"``).
    :param dotted_callback: Callable to run afterwards; its module is imported only then.
    """
    _FINDER.register(module_name, dotted_callback)
```

- [ ] **Step 4: Update `cnotebook/ipython_ext.py`**

```python
"""IPython formatter registration for bare OpenEye objects and, by name, for DataFrames."""

import logging
from typing import Any, Callable

from openeye import oechem, oedepict

from .core.render import oedisp_to_html, oedu_to_html, oeimage_to_html, oemol_to_html

try:
    from IPython.core.getipython import get_ipython as _get_ipython
except ModuleNotFoundError:  # IPython is optional
    _get_ipython = None

log = logging.getLogger("cnotebook")


def _html_formatter():
    shell = _get_ipython() if _get_ipython is not None else None
    if shell is None:
        return None
    return shell.display_formatter.formatters["text/html"]  # pyright: ignore[reportOptionalMemberAccess]


def register_ipython_formatters() -> None:
    """Register HTML formatters for OpenEye types (idempotent)."""
    html_formatter = _html_formatter()
    if html_formatter is None:
        log.debug("[cnotebook] no IPython shell; formatters not registered")
        return
    for typ, func in ((oechem.OEMolBase, oemol_to_html), (oedepict.OE2DMolDisplay, oedisp_to_html),
                      (oechem.OEDesignUnit, oedu_to_html), (oedepict.OEImage, oeimage_to_html)):
        try:
            html_formatter.lookup_by_type(typ)
        except KeyError:
            html_formatter.for_type(typ, func)


def _render_pandas(df: Any) -> str:
    try:
        from cnotebook.pandas_ext import render_dataframe
    except ImportError:
        return df._repr_html_()
    return render_dataframe(df)


def _render_polars(df: Any) -> str:
    try:
        from cnotebook.polars_ext import render_polars_dataframe
    except ImportError:
        return df._repr_html_()
    return render_polars_dataframe(df)


def register_dataframe_formatters_by_name() -> None:
    """Register DataFrame HTML formatters by type name so pandas and polars are not imported."""
    html_formatter = _html_formatter()
    if html_formatter is None:
        return
    html_formatter.for_type_by_name("pandas.core.frame", "DataFrame", _render_pandas)
    html_formatter.for_type_by_name("polars.dataframe.frame", "DataFrame", _render_polars)
```

(Keep `register_pandas_formatters`/`register_polars_formatters` in the adapters for direct callers; they are no longer called at import.)

- [ ] **Step 5: Rewrite the detection/registration part of `cnotebook/__init__.py`**

Replace `_detect_environment`, the `_env_info` singleton, the four registration blocks, `_OPTIONAL_EXPORTS` and `__getattr__` with:

```python
import importlib
import importlib.metadata
import importlib.util
import sys


def _installed(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _version(name: str) -> str:
    module = sys.modules.get(name)
    if module is not None and getattr(module, "__version__", None):
        return str(module.__version__)
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return ""


def _detect_environment() -> CNotebookEnvInfo:
    """Current environment, computed without importing optional libraries."""
    ipython_version = ""
    is_jupyter = False
    if "IPython" in sys.modules:
        from IPython.core.getipython import get_ipython

        shell = get_ipython()
        if shell is not None:
            ipython_version = sys.modules["IPython"].__version__
            is_jupyter = shell.__class__.__name__ == "ZMQInteractiveShell"
    is_marimo = False
    marimo_version = ""
    if "marimo" in sys.modules:
        try:
            is_marimo = bool(sys.modules["marimo"].running_in_notebook())
            marimo_version = sys.modules["marimo"].__version__ if is_marimo else ""
        except Exception:
            is_marimo = False
    return CNotebookEnvInfo(
        pandas_version=_version("pandas") if _installed("pandas") and _installed("oepandas") else "",
        polars_version=_version("polars") if _installed("polars") and _installed("oepolars") else "",
        ipython_version=ipython_version,
        marimo_version=marimo_version,
        molgrid_available=_installed("anywidget"),
        c3d_available=True,
        is_jupyter_notebook=is_jupyter,
        is_marimo_notebook=is_marimo,
    )


def get_env() -> CNotebookEnvInfo:
    """Environment information computed on each call (nothing is imported to answer)."""
    return _detect_environment()


def _activate_ipython() -> None:
    if "IPython" not in sys.modules:
        return
    from .ipython_ext import register_dataframe_formatters_by_name, register_ipython_formatters

    register_ipython_formatters()
    register_dataframe_formatters_by_name()


_activate_ipython()

from . import _hooks  # noqa: E402

_hooks.on_import("oepandas", "cnotebook.pandas_ext:_attach")
_hooks.on_import("oepolars", "cnotebook.polars_ext:_attach")
_hooks.on_import("marimo", "cnotebook.marimo_ext:_attach")

_LAZY_EXPORTS = {
    "MolGrid": ("cnotebook.grid", "MolGrid"),
    "molgrid": ("cnotebook.grid", "molgrid"),
    "BEST_FIT_ORIENTATION": ("cnotebook.grid", "BEST_FIT_ORIENTATION"),
    "C3D": ("cnotebook.c3d", "C3D"),
    "render_dataframe": ("cnotebook.pandas_ext", "render_dataframe"),
    "render_polars_dataframe": ("cnotebook.polars_ext", "render_polars_dataframe"),
}
_WARNED_EXPORTS: set[str] = set()


def __getattr__(name: str):
    """Resolve optional exports on first access (PEP 562).

    :raises AttributeError: With an actionable message when the export cannot be imported.
    """
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr = target
    try:
        value = getattr(importlib.import_module(module_name), attr)
    except ImportError as exc:
        message = (
            f"cnotebook.{name} is unavailable: importing {module_name} failed ({exc}). "
            "Install the optional dependency it names, or import the submodule directly to see the full error."
        )
        if name not in _WARNED_EXPORTS:
            _WARNED_EXPORTS.add(name)
            warn(message)
        raise AttributeError(message) from exc
    globals()[name] = value
    return value
```

In `display()` replace `env.pandas_available` / `env.polars_available` with `"pandas" in sys.modules` / `"polars" in sys.modules` (a frame can only exist if its library is imported). Remove the module-level `from .grid import ...` and `from .c3d import C3D` blocks. Ensure `cnotebook/grid/__init__.py` imports only `cnotebook.grid.grid`.

- [ ] **Step 6: Update tests that pinned eager behaviour**

`tests/test_init.py`: `TestCNotebookEnvInfo.test_get_env_returns_singleton` becomes `test_get_env_returns_equal_values` (compare `repr()` of two calls); `TestEnvDetection` tests patch `importlib.util.find_spec` instead of module imports; `TestModuleImports.test_all_expected_exports` accesses each export through `getattr(cnotebook, name)`; `tests/test_ipython_ext.py::test_registration_uses_lookup_by_type` (new) asserts a `MagicMock` formatter whose `lookup_by_type` raises `KeyError` receives four `for_type` calls and one whose `lookup_by_type` succeeds receives none.

- [ ] **Step 7: Run the tests and measure import time**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_hooks.py tests/test_init.py tests/test_ipython_ext.py tests/test_marimo_ext.py tests/test_pandas_ext.py tests/test_polars_ext.py`
Expected: PASS

Run:

```bash
venv/bin/python - <<'EOF'
import re, subprocess, sys
def cumulative(code, module):
    out = subprocess.run([sys.executable, "-X", "importtime", "-c", code], capture_output=True, text=True).stderr
    match = re.search(r"\|\s+(\d+)\s+\|\s+" + re.escape(module) + r"$", out, re.M)
    return int(match.group(1)) if match else 0
openeye = cumulative("import openeye.oechem, openeye.oedepict", "openeye.oedepict") + cumulative("import openeye.oechem", "openeye.oechem")
total = cumulative("import cnotebook", "cnotebook")
print(f"cnotebook cumulative {total/1000:.0f} ms; delta over openeye {(total - openeye)/1000:.0f} ms")
EOF
```

Expected: the printed delta is under 300 ms (spec F1 acceptance).

- [ ] **Step 8: Commit**

```bash
git add cnotebook/_hooks.py cnotebook/__init__.py cnotebook/ipython_ext.py cnotebook/grid/__init__.py tests/test_hooks.py tests/test_init.py tests/test_ipython_ext.py
git commit -m "feat: lazy import with post-import hooks and by-name DataFrame formatter registration"
```

### Task 35: Lint and type baseline to zero

**Risk tier:** standard — touches many files even though each fix is mechanical.

**Files:**
- Modify: `pyproject.toml` (`[tool.ruff]`), every Python file ruff or mypy flags, `cnotebook/pandas_ext.py:24-33`, `cnotebook/polars_ext.py:26-35` (duplicate `get_ipython` definitions)

**Interfaces:**
- Produces: clean `ruff check cnotebook tests` and `mypy cnotebook` (consumed by Task 36's `invoke check` and Task 37's lint job); module-level `_get_ipython` in `pandas_ext.py` and `polars_ext.py`.

- [ ] **Step 1: Configure ruff and record the baseline**

Add to `pyproject.toml`:

```toml
[tool.ruff]
line-length = 120
target-version = "py311"
exclude = ["build", "dist", "venv", "vendor", "docs/_build", "examples"]
```

Run: `ruff check cnotebook tests | tail -1` and note the count.

- [ ] **Step 2: Apply automatic fixes, then the manual ones**

Run: `ruff check cnotebook tests --fix` then `ruff check cnotebook tests` and fix every remaining finding by hand (unused imports, unused variables, ambiguous names). Do not silence rules with blanket `noqa`; a narrow `# noqa: <code>` with a reason is acceptable for OpenEye callback names (`N802`) only.

- [ ] **Step 3: Fix mypy**

In `pandas_ext.py` and `polars_ext.py` replace the `get_ipython: Any = None` plus try-import pair with:

```python
try:
    from IPython.core.getipython import get_ipython as _get_ipython
except ModuleNotFoundError:
    _get_ipython = None
ipython_present = _get_ipython is not None
```

and use `_get_ipython` in `register_*_formatters`. Run `mypy cnotebook` until it reports zero errors.

- [ ] **Step 4: Run the full suite**

Run: `ruff check cnotebook tests && mypy cnotebook && venv/bin/python -m pytest -q -o addopts="" && npm test`
Expected: all pass with zero lint and type findings.

- [ ] **Step 5: Commit**

```bash
git add -A cnotebook tests pyproject.toml
git commit -m "chore: bring ruff and mypy to a clean baseline"
```

### Task 36: Invoke tasks and packaging metadata

**Risk tier:** high — `invoke check` and the packaging metadata are trusted by CI and the release.

**Files:**
- Modify: `tasks.py`, `pyproject.toml`
- Create: `tests/test_packaging.py`

**Interfaces:**
- Produces: `invoke test`, `invoke check`; the extras and version floors in `pyproject.toml` consumed by Task 37's CI matrix.

- [ ] **Step 1: Write the failing test**

`tests/test_packaging.py`:

```python
import glob
import tomllib
from pathlib import Path


def test_pyproject_metadata():
    data = tomllib.loads(Path("pyproject.toml").read_text())
    project = data["project"]
    classifiers = project["classifiers"]
    assert "Programming Language :: Python :: 3.10" not in classifiers
    for minor in ("3.11", "3.12", "3.13"):
        assert f"Programming Language :: Python :: {minor}" in classifiers
    extras = project["optional-dependencies"]
    assert not any(dep.startswith("jinja2") for dep in extras["notebook"])
    assert any(dep.startswith("anywidget>=0.9") for dep in extras["notebook"])
    assert any(dep.startswith("marimo>=0.13") for dep in extras["notebook"])
    assert any(dep.startswith("oepolars>=0.4") for dep in extras["polars"])
    assert any(dep.startswith("polars>=1.44") for dep in extras["polars"])
    assert any(dep.startswith("oepandas>=3.3") for dep in extras["pandas"])
    for dep in ("ruff", "mypy", "invoke", "build", "twine", "pytest"):
        assert any(d.startswith(dep) for d in extras["dev"])
    for pattern in data["tool"]["setuptools"]["package-data"]["cnotebook"]:
        if "*" in pattern:
            assert glob.glob(str(Path("cnotebook") / pattern)), pattern
```

- [ ] **Step 2: Run it to verify it fails**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_packaging.py`
Expected: FAIL

- [ ] **Step 3: Update `pyproject.toml`**

- Classifiers: remove `3.10`, add `"Programming Language :: Python :: 3.13"`.
- Extras: `dev = ["invoke", "build", "twine", "pytest", "ruff", "mypy"]`; `notebook = ["anywidget>=0.9.0", "ipython>=8.0.0", "marimo>=0.13.0"]`; `pandas = ["pandas>=2.2.2", "oepandas>=3.3.0"]`; `polars = ["polars>=1.44.1", "oepolars>=0.4.0"]`; `dataframes` = the union.
- Package data (already updated in Task 25): `["py.typed", "grid/static/*", "c3d/static/*", "core/static/*"]`.

- [ ] **Step 4: Update `tasks.py`**

Replace the `test` task and add `check`:

```python
@task
def test(c):
    """Run the Python and JavaScript test suites."""
    c.run(f"{sys.executable} -m pytest tests/")
    c.run("npm test")


@task
def check(c):
    """Lint, type-check, and run every test suite."""
    c.run("ruff check cnotebook tests")
    c.run("mypy cnotebook")
    c.run("npm test")
    c.run(f"{sys.executable} -m pytest tests/")
```

- [ ] **Step 5: Run the tests and commit**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_packaging.py && venv/bin/python -m invoke check`
Expected: PASS

```bash
git add pyproject.toml tasks.py tests/test_packaging.py
git commit -m "build: packaging metadata, dependency floors, and invoke check task"
```

### Task 37: CI workflow and changelog-version test

**Risk tier:** high — CI gates that later machinery trusts, and the release-discipline test.

**Files:**
- Create: `.github/workflows/ci.yml`
- Modify: `tests/test_init.py` (add `test_changelog_lists_current_version`), `tests/test_core_depiction.py` (delete `test_version_bumped`), `docs/conf.py` (only if `sphinx-build -W` reports warnings that need `suppress_warnings`)

**Interfaces:**
- Consumes: ruff, mypy, `npm test`, pytest (Tasks 25, 35, 36), `docs/requirements.txt`.
- Produces: `.github/workflows/ci.yml` jobs `lint`, `js`, `build`, `docs`, `python`; `tests/test_init.py::test_changelog_lists_current_version`, consumed by Task 40's version bump.

- [ ] **Step 1: Write the failing test** (append to `tests/test_init.py`)

```python
def test_changelog_lists_current_version():
    import cnotebook

    text = Path("CHANGELOG.md").read_text()
    assert f"## [{cnotebook.__version__}]" in text
```

(with `from pathlib import Path` at the top). Delete `tests/test_core_depiction.py::test_version_bumped`.

- [ ] **Step 2: Run it**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_init.py -k changelog tests/test_core_depiction.py`
Expected: PASS for the current 3.1.3 heading (it guards the later bump).

- [ ] **Step 3: Create `.github/workflows/ci.yml`**

```yaml
name: CI

on:
  push:
    branches: [master, release/**]
  pull_request:

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install ruff mypy
      - run: ruff check cnotebook tests
      - run: mypy cnotebook

  js:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "22"
          cache: npm
      - run: npm ci
      - run: npm test

  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: false
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install build twine
      - run: python -m build
      - run: twine check dist/*

  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r docs/requirements.txt
      - run: sphinx-build -W -b html docs docs/_build/html

  python:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python: ["3.11", "3.12", "3.13"]
        deps: [latest, minimum]
        # openeye_min is attached to each Python through include rather than declared as a matrix
        # axis. An include entry can add a new key to the existing combinations but can never
        # overwrite an axis value, so a per-Python floor exception is a one-line edit here and
        # never spawns an extra job. 2025.2.1 publishes one manylinux_2_28 wheel tagged
        # py310.py311.py312.py313, which covers every entry below.
        include:
          - python: "3.11"
            openeye_min: "2025.2.1"
          - python: "3.12"
            openeye_min: "2025.2.1"
          - python: "3.13"
            openeye_min: "2025.2.1"
    env:
      OE_LICENSE_PRESENT: ${{ secrets.OE_LICENSE != '' }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
      - name: Write the OpenEye licence
        if: env.OE_LICENSE_PRESENT == 'true'
        run: printf '%s' "${{ secrets.OE_LICENSE }}" > "$RUNNER_TEMP/oe_license.txt"
      - name: Install (latest dependencies)
        if: env.OE_LICENSE_PRESENT == 'true' && matrix.deps == 'latest'
        run: pip install --extra-index-url https://pypi.anaconda.org/openeye/simple ".[test,dataframes,notebook]"
      - name: Install (minimum dependencies)
        if: env.OE_LICENSE_PRESENT == 'true' && matrix.deps == 'minimum'
        # openeye_min is the toolkit floor attached to this Python by the matrix include above.
        run: |
          pip install --extra-index-url https://pypi.anaconda.org/openeye/simple ".[test]" \
            "openeye-toolkits==${{ matrix.openeye_min }}" \
            "pandas==2.2.0" "oepandas==3.3.0" "polars==1.44.1" "oepolars==0.4.0" \
            "anywidget==0.9.0" "ipython==8.0.0" "marimo==0.13.0"
      - name: Run the Python suite
        if: env.OE_LICENSE_PRESENT == 'true'
        env:
          OE_LICENSE: ${{ runner.temp }}/oe_license.txt
        run: python -m pytest -m "not browser"
      - name: Skipped notice
        if: env.OE_LICENSE_PRESENT != 'true'
        run: echo "Python tests skipped - no OE_LICENSE secret configured"
```

Before committing the workflow, confirm that the toolkit floor publishes a Linux wheel for every Python in the matrix (the runner is `ubuntu-latest`). Query the index listing instead of downloading the wheels, which are several hundred megabytes each:

```bash
curl -fsSL https://pypi.anaconda.org/openeye/simple/openeye-toolkits/ | grep -o 'OpenEye_toolkits-2025\.2\.1-[^"<]*manylinux[^"<]*\.whl' | sort -u
```

Expected (verified against the public index on 2026-09-09):

```
OpenEye_toolkits-2025.2.1-py310.py311.py312.py313-none-manylinux_2_28_aarch64.whl
OpenEye_toolkits-2025.2.1-py310.py311.py312.py313-none-manylinux_2_28_x86_64.whl
```

The `py311`, `py312` and `py313` tags on the `x86_64` wheel cover every matrix entry, so all three `include` entries pin `2025.2.1` and no per-Python exception exists. Should a future floor lack a wheel for some Python, the exception is a spec change first (section 2 floors and F4), and only then a one-line edit of that Python's `openeye_min` value in the `include` list, with the version stated in the workflow comment.

- [ ] **Step 4: Make the documentation build licence-free**

In `docs/conf.py` replace the `autodoc_mock_imports = [...]` assignment and the comment above it (which says OpenEye is not mocked and a licence is required) with:

```python
# The docs build runs without OpenEye or the optional notebook/DataFrame libraries; autodoc imports
# cnotebook against these mocks. Keep the list in sync with the imports in the package.
autodoc_mock_imports = [
    "openeye", "openeye.oechem", "openeye.oedepict", "openeye.oegraphsim", "openeye.oegrapheme",
    "openeye.oeomega", "openeye.oegrid",
    "numpy", "pandas", "oepandas", "oepandas.pandas_extensions", "polars", "oepolars", "oepolars.extensions",
    "anywidget", "traitlets", "marimo", "IPython", "IPython.core.getipython", "IPython.display",
]
```

Validate in a clean environment that has none of those packages:

```bash
uv venv "$TMPDIR/docs-venv" && uv pip install --python "$TMPDIR/docs-venv/bin/python" -r docs/requirements.txt
"$TMPDIR/docs-venv/bin/python" -m sphinx -W -b html docs "$TMPDIR/docs-build"
```

Expected: exit 0. Fix every warning Sphinx reports (typically a module-level statement that needs a mocked name, or a cross-reference autodoc cannot resolve) until the clean build passes.

- [ ] **Step 5: Validate the workflow file**

Run (install `pyyaml` into the venv with `uv pip install pyyaml` if missing):

```bash
venv/bin/python - <<'EOF'
import pathlib
import yaml

workflow = yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text())
matrix = workflow['jobs']['python']['strategy']['matrix']
assert 'openeye_min' not in matrix, 'openeye_min must be attached through include, not declared as an axis'
assert {entry['python'] for entry in matrix['include']} == set(matrix['python'])
assert all(set(entry) == {'python', 'openeye_min'} for entry in matrix['include'])
print('yaml ok, matrix ok')
EOF
```

Expected: `yaml ok, matrix ok`. The assertions guard the include semantics: an include entry that only adds `openeye_min` to a matching `python` extends the existing combinations, whereas an entry that repeats an axis value with a different setting would spawn a separate job without `deps`.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/ci.yml tests/test_init.py tests/test_core_depiction.py docs/conf.py
git commit -m "ci: lint, JavaScript, build, docs and licence-gated Python jobs"
```

---

## Part G: documentation, examples, release

### Task 38: Documentation

**Risk tier:** standard — user-facing docs must match the shipped API; a test guards the known errors.

**Files:**
- Modify: `README.md`, `docs/c3d.rst`, `docs/molgrid.rst`, `docs/rendering.rst`, `docs/advanced_rendering.rst`, `docs/dataframes.rst`, `docs/index.rst` (toctree), `docs/api/index.rst`, `docs/api/cnotebook.rst`
- Create: `docs/configuration.rst`, `docs/migration-4.rst`, `docs/api/core.rst`, `tests/test_docs.py`

**Interfaces:**
- Consumes: every public API from Parts A-E.
- Produces: `docs/configuration.rst`, `docs/migration-4.rst` (entries M01-M23), `docs/api/core.rst`, `tests/test_docs.py`.

- [ ] **Step 1: Write the failing tests**

`tests/test_docs.py`:

```python
import re
from pathlib import Path


def test_add_style_examples_use_style_then_selection():
    for path in ("README.md", "docs/c3d.rst"):
        text = Path(path).read_text()
        assert 'add_style({"chain"' not in text, path
        assert re.search(r'add_style\("cartoon",\s*\{"chain": "A"\}', text), path


def test_migration_guide_covers_every_breaking_change():
    text = Path("docs/migration-4.rst").read_text()
    for number in range(1, 24):
        assert f"M{number:02d}" in text, f"M{number:02d} missing from the migration guide"


def test_molgrid_docs_use_autodoc():
    text = Path("docs/molgrid.rst").read_text()
    assert ".. autoclass:: cnotebook.grid.MolGrid" in text
    assert "width=200, height=200" not in text


def test_rendering_docs_defaults_match_code():
    from cnotebook.core.context import CNotebookContext

    text = Path("docs/rendering.rst").read_text()
    ctx = CNotebookContext()
    assert f"``{ctx.atom_label_font_scale}``" in text
    assert "device_pixel_ratio" in text and "``2.0``" in text
```

- [ ] **Step 2: Run them to verify they fail**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_docs.py`
Expected: FAIL

- [ ] **Step 3: Apply the documentation changes**

README and `docs/c3d.rst`: in the builder examples change `.add_style({"chain": "A"}, "cartoon", color="blue")` to `.add_style("cartoon", {"chain": "A"}, color="blue")`. Add to README under "C3D Interactive 3D Viewer":

```markdown
### Interactive use

`display()` shows a live widget by default. Atom picks, the camera view and terminal commands are available from Python:

```python
viewer = C3D().add_design_unit(du, name="complex").set_preset("sites")
viewer.on_pick(lambda pick: print(pick.atom["resn"], pick.atom["resi"]))
viewer.display()

viewer.execute("zoom resn 502")          # any GUI terminal command
viewer.save_view("site")                 # after interacting
png = await viewer.screenshot()          # PNG bytes
viewer.save("complex.html")              # standalone HTML, no kernel needed
```

Use `display(static=True)`, `to_html()` or `save()` for self-contained output, or set `[display] mode = "static"` in the configuration file.
```

and an equivalent "Interactive grids" note in the MolGrid section (`badges=`, `sort_by=`, `theme=`, `selection_frame()`, `save()`). Replace the README "Installation" optional-backends line for polars with `"cnotebook[polars]"` (requires `oepolars>=0.4.0`).

`docs/molgrid.rst`: replace the "API Reference" section body with

```rst
API Reference
-------------

.. autoclass:: cnotebook.grid.MolGrid
   :members: display, to_html, save, get_selection, get_selection_indices, selection_frame, set_render_options, close

.. autofunction:: cnotebook.grid.molgrid
```

and add subsections "Badges and sorting" (`badges=["MW"]`, `sort_by=("MW", True)`), "Themes" (`theme="auto"|"light"|"dark"`, JupyterLab theme detection), "Selections as DataFrames" (`grid.selection_frame()`), "Cluster labels" (column name, sequence, mapping), and "Static export" (`grid.save("grid.html")`, `display(static=True)`, `static_max_items`).

`docs/c3d.rst`: add sections "Interactive use" (as in the README plus `view`, `set_view`, `save_view`, `restore_view`, `picked`), "Measurements, labels and animation" (`measure_distance`, `label_residues`, `add_conformers`, `animate`), and "Display modes" (widget vs static, configuration key, `save`).

`docs/rendering.rst`: in the options table set `atom_label_font_scale` default to ``1.15``, add the row `| ``device_pixel_ratio`` | ``float`` | ``2.0`` | Raster oversampling for PNG output (CSS size stays logical). |`, and add a "Temporary options" subsection showing `with cnotebook.render_options(width=300, image_format="svg"): mol` and a "Warnings" subsection (`CNotebookWarning`, `warnings.filterwarnings("ignore", category=cnotebook.CNotebookWarning)`).

`docs/advanced_rendering.rst` (replace the stub):

```rst
Advanced Rendering
==================

Configuration file
------------------

CNotebook reads ``$CNOTEBOOK_CONFIG`` or ``~/.config/cnotebook/config.toml`` at import:

.. code-block:: toml

    [render]
    image_format = "svg"
    structure_scale = 0.8

    [display]
    mode = "widget"        # or "static"

    [c3d]
    width = 800
    theme = "auto"

    [molgrid]
    n_items_per_page = 24
    image_format = "svg"
    theme = "auto"

Unknown keys and invalid values produce a ``CNotebookWarning`` and are ignored. ``CNOTEBOOK_DISPLAY_MODE``
overrides the display mode. ``cnotebook.configure(display_mode="static", c3d={"width": 640}, image_format="svg")``
changes the same settings at runtime for objects created afterwards.

Temporary options
-----------------

.. code-block:: python

    with cnotebook.render_options(width=300, height=300, auto_scale=True):
        display(mol)

HiDPI output
------------

PNG images are rasterised at ``device_pixel_ratio`` (default 2) times their CSS size. Set
``cnotebook.cnotebook_context.get().device_pixel_ratio = 1.0`` to restore 1:1 rasters.

Headless rendering
------------------

.. code-block:: python

    from cnotebook import render_molecule, save_image

    png = render_molecule(mol, format="png", width=400)
    save_image(mol, "mol.svg")

Import hooks
------------

Importing ``cnotebook`` imports none of pandas, polars or marimo. Accessor methods attach the moment
``oepandas``, ``oepolars`` or ``marimo`` is imported, in any order. Set ``CNOTEBOOK_NO_IMPORT_HOOKS=1`` to
disable the import hook; integrations then attach only for libraries already imported when cnotebook loads.

Display modes
-------------

C3D and MolGrid show live widgets by default (small notebook outputs, atom picks, selections). Static
self-contained HTML is available through ``display(static=True)``, ``to_html()`` and ``save(path)``, or by
setting the display mode to ``"static"``. Live outputs need a running kernel and do not appear in static
renders such as GitHub's notebook preview; saving JupyterLab widget state re-embeds the viewer assets.
```

`docs/configuration.rst`: a short page linking to the configuration section above with the full key table (section, key, type, default, meaning) copied from the spec's A4 list.

`docs/migration-4.rst`:

```rst
Migrating to CNotebook 4.0
==========================

Each item carries the identifier used in the changelog.

- **M01** MolGrid no longer displays from its constructor: call ``grid.display()``.
- **M02** C3D and MolGrid default to widget output: use ``display(static=True)``, ``to_html()``, ``save()`` or ``configure(display_mode="static")`` for self-contained HTML.
- **M03** ``cnotebook.display(df)`` honours column settings; pass ``ctx=`` to override every column.
- **M04** DataFrame output truncates like pandas and polars; ``render_dataframe(df, max_rows=0)`` renders all rows.
- **M05** Displaying a molecule no longer mutates it; 3D coordinates and hydrogens survive display.
- **M06** pandas ``align_depictions`` and ``recalculate_depiction_coordinates`` replace column molecules with copies; keep your own references if you relied on in-place mutation.
- **M07** ``series.chem.align_depictions`` returns an ``AlignmentReport`` (previously ``None``).
- **M08** polars accessor methods return new frames: ``df = df.chem.highlight("mol", "c1ccccc1")``.
- **M09** polars support requires ``oepolars>=0.4.0``.
- **M10** ``series.chem.molgrid(frame=df)`` replaces the automatic DataFrame discovery.
- **M11** ``structure_scale <= 0`` raises ``ValueError``; use ``auto_scale=True``.
- **M12** Invalid context options raise ``ValueError`` at assignment time.
- **M13** User-facing warnings are ``CNotebookWarning``; filter them with the ``warnings`` module.
- **M14** No stream handler is attached to the ``cnotebook`` logger; call ``cnotebook.enable_debugging()`` for console logging.
- **M15** ``oedu_to_disp`` returns a ``Depiction`` (``.display`` and ``.mol``) instead of a tuple.
- **M16** ``render_dataframe`` ignores ``escape=`` (with a warning) and merges caller formatters.
- **M17** The DataFrame ``recalculate_depiction_coordinates`` keyword is ``add_depiction_hydrogens``.
- **M18** Integrations attach through post-import hooks; import order no longer matters; ``CNOTEBOOK_NO_IMPORT_HOOKS=1`` opts out.
- **M19** ``get_env()`` reports the current state on each call.
- **M20** Unavailable optional exports raise ``AttributeError``, so ``hasattr`` works.
- **M21** PNG output is rasterised at ``device_pixel_ratio`` 2; set it to ``1.0`` to restore the old size.
- **M22** Live outputs are ``MolGridWidget`` and ``C3DWidget`` instances rather than iframe HTML.
- **M23** polars frames whose molecule columns carry different render tokens cannot be concatenated; call ``df.chem.reset_depictions()`` on both frames before ``pl.concat``/``vstack``, or apply settings after concatenating.
```

`docs/dataframes.rst`: in the polars sections change every mutating call to the assignment form, add the ``molgrid(frame=...)`` note, the ``color_column`` parameter, the ``df.chem.style()`` helper under pandas, and the concatenation note (M23). `docs/index.rst`: add ``configuration`` and ``migration-4`` to the toctree. `docs/api/core.rst`: ``automodule`` entries for ``cnotebook.core.render``, ``cnotebook.core.table``, ``cnotebook.core.columnops``, ``cnotebook.core.formatters``, ``cnotebook.config``; link it from ``docs/api/index.rst``.

- [ ] **Step 4: Build and test**

Run: `venv/bin/python -m pytest -q -o addopts="" tests/test_docs.py && venv/bin/python -m sphinx -W -b html docs docs/_build/html`
Expected: PASS; Sphinx exits 0.

- [ ] **Step 5: Commit**

```bash
git add README.md docs tests/test_docs.py
git commit -m "docs: 4.0 configuration, migration guide, interactive C3D and MolGrid, corrected examples"
```

### Task 39: Examples

**Risk tier:** standard — multi-file edits across demos and notebooks.

**Files:**
- Modify: `examples/01-demo/pandas_marimo_demo.py`, `examples/01-demo/polars_marimo_demo.py`, `examples/02-molgrid/molgrid_marimo_demo.py`, the Jupyter notebooks under `examples/`

**Interfaces:**
- Consumes: the 4.0 APIs (frame-returning polars accessors, `badges`, `sort_by`, `selection_frame`, the interactive C3D API).
- Produces: updated marimo demos, `examples/01-demo/c3d_interactive_demo.py`, re-executed notebooks.

- [ ] **Step 1: Update the marimo demos**

- `polars_marimo_demo.py`: every `df.chem.highlight(...)`, `df.chem.set_render_options(...)`, `df.chem.align_depictions(...)`, `df.chem.fingerprint_similarity(...)` becomes `df = df.chem.<method>(...)` (or a new name in a new cell, since marimo cells cannot redefine variables from other cells).
- `pandas_marimo_demo.py`: add a cell showing `df.chem.style().background_gradient(subset=["MW"])` and one showing `with cnotebook.render_options(image_format="svg"): mo.output.append(mol)`.
- `molgrid_marimo_demo.py`: construct grids with `badges=["MW"]`, `sort_by="MW"`, `theme="auto"`; show `grid.selection_frame()` in the selection cell; keep `grid.display()` calls.
- Add `examples/01-demo/c3d_interactive_demo.py` (marimo) with a design unit viewer, `viewer.on_pick`, `viewer.execute("zoom resn 502")`, and `mo.ui.anywidget` display.

Run each demo headlessly: `venv/bin/python -m marimo run --headless examples/01-demo/polars_marimo_demo.py` is interactive; instead check they import and execute their cells with `venv/bin/python -m marimo export html examples/01-demo/polars_marimo_demo.py -o /tmp/claude/polars_demo.html` (repeat for each demo).
Expected: each export succeeds.

- [ ] **Step 2: Re-execute the Jupyter notebooks**

Run: `for nb in examples/01-demo/*.ipynb examples/02-molgrid/*.ipynb examples/03-clusters/*.ipynb; do venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace "$nb" || exit 1; done`
Expected: all notebooks execute (install `jupyter`/`nbconvert` into the venv with `uv pip install nbconvert ipykernel` if missing). Notebook cells that used the removed polars in-place semantics must be edited first (same assignment form as the marimo demos).

- [ ] **Step 3: Commit**

```bash
git add examples
git commit -m "docs: update example notebooks and marimo demos for 4.0"
```

### Task 40: Changelog, version 4.0.0, final verification, release steps

**Risk tier:** high — release artefacts and outward-facing pushes.

**Files:**
- Modify: `CHANGELOG.md`, `cnotebook/__init__.py` (via vrzn)

**Interfaces:**
- Consumes: `vrzn`, `invoke check`, `invoke smoke`, `scripts/headless_check.py`.
- Produces: the `## [4.0.0]` changelog entry, version 4.0.0 in `cnotebook/__init__.py`, the release commit, and the user-confirmed merges, tags and pushes.

- [ ] **Step 1: Write the changelog entry**

Insert at the top of `CHANGELOG.md` (below the header):

```markdown
## [4.0.0] - <release date>

### Added
- `cnotebook.render_molecule`, `render_display`, `render_design_unit`, `save_image` headless rendering API
- `cnotebook.render_options()` context manager, `cnotebook.configure()`, `get_config()`, and a TOML configuration file
- `CNotebookContext.device_pixel_ratio` (HiDPI PNG output)
- Live anywidget outputs for C3D and MolGrid with `display(static=...)`, `save()`, and a global display mode
- C3D: `execute`, `on_pick`/`picked`, `view`/`set_view`/`save_view`/`restore_view`, `screenshot`/`save_png`, `color_entry`, `label_residues`, `measure_distance`, `add_conformers`, `animate`
- MolGrid: on-demand image loading, `badges`, `sort_by`, `theme`, `selection_frame()`, `close()`, cluster sequences and mappings
- pandas `df.chem.style()`, `color_column` for `highlight_using_column`, `alignment_report`
- polars token-based column settings that survive frame operations (requires oepolars 0.4.0)
- Post-import hooks, lazy exports, `CNotebookWarning`, `CNotebookError`
- JavaScript test suite, headless smoke check, GitHub Actions CI

### Changed
- One table plan renders pandas (through pandas' own writer), polars and marimo frames with shared cell formatters
- 3dmol-js-gui updated to 0.4.0 (host API, distance measurements, frame animation, label templates)
- Import no longer imports pandas, polars, marimo or anywidget

### Fixed
- D01 MCS alignment no longer aborts the kernel
- D02 Displaying a molecule no longer destroys its 3D coordinates or hydrogens
- D03 Display columns keep their molecules alive; rendering after the source frame is dropped no longer hangs
- D04 MolGrid no longer allows script or attribute injection from data
- D05 SMARTS alignment aligns instead of silently failing
- D06 `cnotebook.display(df)` honours per-column settings
- D07 pandas column render options apply in Jupyter tables
- D08 Local contexts defer `title` and `atom_label_font_scale`
- D09 polars highlights render in marimo
- D10 The dict form of MolGrid `cluster` works
- D11 2D molecules receive 3D coordinates before 3D display
- D12 Multi-record SMILES input parses every record
- D13 DataFrame `recalculate_depiction_coordinates` works (misspelled keyword removed)
- D14 `None` molecules render as placeholders in MolGrid; SMARTS search reports errors
- D15 `fingerprint_similarity` tolerates `None` and invalid rows
- D16 `align_depictions` skips `None` rows and forwards keyword arguments
- D17 polars alignment accepts SMARTS references without mutating them
- D18 Bare OpenEye objects render without oepandas installed
- D19 `hasattr(cnotebook, "MolGrid")` works
- D20 Non-clustered grids no longer raise a JavaScript ReferenceError
- D21 Placeholder images tolerate missing minimum sizes
- D22 `structure_scale <= 0` is rejected with guidance
- D23 `series.chem.molgrid` works on pandas 3 (`frame=` argument)
- D24 MolGrid instances are released after `close()`
- D25 Repeated SMARTS queries are re-evaluated
- D26 Non-string column labels work in MolGrid
- D27 polars fingerprint similarity prepares depictions before alignment
- D28 polars similarity displays keep their molecules alive
- D29 `render_dataframe` never mutates caller dictionaries
- D30 All-`None` display columns render
- D31 `cnotebook.grid` imports without pandas
- D32 IPython formatter registration uses `lookup_by_type`
- D33 HTML wrappers respect `max_width`/`max_height`
- D34 Constructing a MolGrid has no display side effect
- D35 Invalid SMARTS patterns produce a visible message
- D36 User-facing warnings use the `warnings` module
- D37 No logging handler is attached at import
- D38 DataFrame output truncates like pandas and polars
- D39 Only displayed rows are copied and depicted
- D40 Packaging metadata corrected (extras, classifiers, package data)
- D41 Optional libraries are no longer imported at import time
- D42 Ordinary cells escape ampersands
- D43 Documentation examples use the correct `add_style` argument order
- D44 ruff and mypy baselines are clean

### Removed
- `pd.DataFrame._mime_` and polars `_mime_` monkey-patches
- The id-keyed polars column store
- List.js and the inline grid JavaScript

### Migration
- M01 MolGrid constructor no longer displays; call `display()`
- M02 Widget output is the default; use `display(static=True)`, `to_html()`, `save()`, or `configure(display_mode="static")`
- M03 `cnotebook.display(df)` honours column settings; pass `ctx=` to override
- M04 DataFrame output truncates; `render_dataframe(df, max_rows=0)` for all rows
- M05 Displaying molecules never mutates them
- M06 pandas alignment and recalculation replace column molecules with copies
- M07 pandas `series.chem.align_depictions` returns an `AlignmentReport`
- M08 polars accessor methods return new frames
- M09 polars requires `oepolars>=0.4.0`
- M10 `series.chem.molgrid(frame=df)`
- M11 `structure_scale <= 0` raises; use `auto_scale=True`
- M12 Context option validation raises `ValueError`
- M13 Warnings are `CNotebookWarning`
- M14 Call `enable_debugging()` for console logging
- M15 `oedu_to_disp` returns a `Depiction`
- M16 `render_dataframe` ignores `escape=`
- M17 Keyword spelled `add_depiction_hydrogens`
- M18 Post-import hooks attach integrations; `CNOTEBOOK_NO_IMPORT_HOOKS=1` opts out
- M19 `get_env()` is computed per call
- M20 Unavailable exports raise `AttributeError`
- M21 PNG rasterised at device pixel ratio 2
- M22 Live outputs are widget instances
- M23 Differently tokened polars frames cannot be concatenated; `reset_depictions()` first
```

Replace `<release date>` with the actual date on the day of the release (ISO format, as in the existing entries).

- [ ] **Step 2: Bump the version and run the complete verification**

```bash
/Users/johnss51/Applications/micromamba/envs/main/bin/vrzn -y set 4.0.0
venv/bin/python -m invoke check
venv/bin/python -m invoke smoke
venv/bin/python -m pytest -q -o addopts="" -m browser tests/test_browser_smoke.py
```

Expected: every command passes (the smoke steps skip cleanly when the headless shell is absent); `tests/test_init.py::test_changelog_lists_current_version` passes against the new heading.

- [ ] **Step 3: Measure the acceptance numbers and record them in the changelog entry's Changed section**

```bash
venv/bin/python -X importtime -c "import cnotebook" 2>&1 | grep -E "\| +cnotebook$"
venv/bin/python - <<'EOF'
import pandas as pd, oepandas as oepd
from openeye import oechem
from cnotebook.pandas_ext import render_dataframe
mols = []
for i in range(5000):
    m = oechem.OEGraphMol(); oechem.OESmilesToMol(m, "c1ccccc1O"); mols.append(m)
df = pd.DataFrame({"mol": pd.Series(mols, dtype=oepd.MoleculeDtype()), "x": range(5000)})
html = render_dataframe(df)
print("rows emitted:", html.count("<tr"), "bytes:", len(html))
EOF
```

Expected: cnotebook adds under 300 ms; rows emitted equals `display.min_rows + 2` (header plus ellipsis) and a size under 200 KB.

- [ ] **Step 4: Manual interactivity checklist (record the outcome in the release commit message body)**

In JupyterLab (`venv/bin/python -m jupyter lab`), open `examples/examples-from-docs/c3d.ipynb` and a scratch notebook:
1. `viewer.display()` shows the live viewer; clicking an atom populates `viewer.picked` and fires an `on_pick` callback.
2. Rotating the view updates `viewer.view`; `viewer.set_view(...)` moves the camera; `viewer.execute("zoom resn 502")` returns a done handle.
3. `await viewer.screenshot()` returns PNG bytes; `viewer.save_png("shot.png")` writes a file.
4. A `MolGrid` of 200 molecules shows page 1 immediately, loads images when paging, filters by SMARTS, and `grid.selection_frame()` reflects clicks.
5. With `configure(display_mode="static")`, both objects render as iframes and the notebook file grows by the expected sizes.

In marimo (`venv/bin/python -m marimo edit examples/01-demo/c3d_interactive_demo.py`): picks and views appear as reactive values, and the MolGrid selection cell updates on clicks.

- [ ] **Step 5: Commit the release**

```bash
git add CHANGELOG.md cnotebook/__init__.py
git commit -m "chore: release 4.0.0"
```

- [ ] **Step 6: Merge and publish (each command requires the user's explicit confirmation; stop and ask before running them)**

1. 3dmol-js-gui: `git -C /Users/johnss51/Development/web/3dmol-js-gui checkout master && git -C /Users/johnss51/Development/web/3dmol-js-gui merge --ff-only feat/host-api && git -C /Users/johnss51/Development/web/3dmol-js-gui tag v0.4.0 && git -C /Users/johnss51/Development/web/3dmol-js-gui push origin master v0.4.0`
2. oepolars: `git -C /Users/johnss51/Development/python/oepolars checkout master && git -C /Users/johnss51/Development/python/oepolars merge --ff-only feat/dtype-tokens && git -C /Users/johnss51/Development/python/oepolars tag v0.4.0 && git -C /Users/johnss51/Development/python/oepolars push origin master v0.4.0`, then publish 0.4.0 to the package index used for oepolars (the repo's existing `publish` task).
3. cnotebook: `git checkout master && git merge --ff-only release/4.0 && git tag v4.0.0 && git push origin master v4.0.0`, then `venv/bin/python -m invoke publish` when the user confirms publication.

After the 3dmol-js-gui push, re-run `venv/bin/python -m invoke update-gui --ref v0.4.0` to confirm the submodule pointer matches the published tag (it will be a no-op rebuild).

---

## Appendix: coverage matrix

| Spec section | Tasks |
|---|---|
| 3.1 ownership and mutation model | 3, 9, 11, 13, 17 |
| A1 non-mutating rendering, placeholders, HiDPI, headless API | 3, 4, 5 |
| A2 safe aligners | 6, 11 |
| A3 loading and conversion | 7, 29 |
| A4 contexts and configuration | 2, 8, 28, 30 |
| A5 warnings, errors, optional exports | 1, 2, 34 |
| B1 table plan, tokens, row windows | 10, 12, 16 |
| B2 cell formatters | 9 |
| B3 column operations | 11 |
| B4 pandas adapter, Styler | 12, 13, 14 |
| B5 oepolars 0.4.0 | 15 |
| B6 polars adapter | 16, 17 |
| B7 marimo adapter | 18, 34 |
| B8 contract tests | 19 |
| C1 host API | 20 |
| C2 commands and payload operations | 21, 22, 23 |
| C3 delivery and submodule bump | 23, 24 |
| D1 widget traits | 26 |
| D2 JS module and escaping | 25, 27 |
| D3 Python API and conveniences | 28, 29 |
| E1 grid traits | 32 |
| E2 grid module | 31 |
| E3 grid Python API | 30, 32 |
| E4 grid tests | 30, 31, 32, 33 |
| F1 import sequence | 34 |
| F2 attach functions | 13, 17, 18 |
| F3 tests, JS toolchain, invoke, lint | 25, 33, 35, 36, 37 |
| F4 CI | 37 |
| F5 packaging | 25, 36 |
| G1 documentation | 38, 39 |
| G2 changelog and release | 40 |

| Defect | Task | Defect | Task | Defect | Task | Defect | Task |
|---|---|---|---|---|---|---|---|
| D01 | 6 | D12 | 7 | D23 | 13 | D34 | 30 |
| D02 | 3 | D13 | 13 | D24 | 30 | D35 | 30 |
| D03 | 3, 13 | D14 | 30 | D25 | 31 | D36 | 1 |
| D04 | 32 | D15 | 11, 13 | D26 | 30 | D37 | 1 |
| D05 | 6 | D16 | 11, 13 | D27 | 11, 19 | D38 | 10, 12, 16 |
| D06 | 8 | D17 | 17 | D28 | 17 | D39 | 12, 16 |
| D07 | 12 | D18 | 34 | D29 | 12 | D40 | 36 |
| D08 | 2 | D19 | 2, 34 | D30 | 12 | D41 | 34 |
| D09 | 18 | D20 | 31 | D31 | 30 | D42 | 12 |
| D10 | 30 | D21 | 4 | D32 | 34 | D43 | 38 |
| D11 | 7 | D22 | 2 | D33 | 4 | D44 | 35 |
