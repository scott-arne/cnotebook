# C3D Batch Add Methods Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `add_molecules()` and `add_design_units()` batch methods to the C3D class.

**Architecture:** Both methods delegate to the existing single-entry methods (`add_molecule` / `add_design_unit`), computing `name` and `disabled` per item based on `prefix` and `enable` parameters. A shared helper `_resolve_disabled` handles the enable-to-disabled mapping to avoid duplicating that logic.

**Tech Stack:** Python 3.10+, OpenEye toolkit (`oechem`), pytest

---

## File Structure

| File | Action | Responsibility |
|------|--------|----------------|
| `cnotebook/c3d/c3d.py` | Modify (lines 1-10 for imports, insert after line 148) | Add `add_molecules()` and `add_design_units()` methods |
| `tests/test_c3d.py` | Modify (append new test classes) | Tests for both batch methods |

No new files needed. Both methods live on the existing `C3D` class.

---

## Chunk 1: `add_molecules` (TDD)

### Task 1: Enable validation tests and helper

**Files:**
- Test: `tests/test_c3d.py` (append new class `TestC3DAddMolecules`)
- Modify: `cnotebook/c3d/c3d.py:1-10` (add import), insert after line 148

- [ ] **Step 1: Write failing tests for enable validation**

Append to `tests/test_c3d.py`:

```python
# ---------------------------------------------------------------------------
# TestC3DAddMolecules
# ---------------------------------------------------------------------------


class TestC3DAddMolecules:
    """Verify the add_molecules batch method."""

    def test_invalid_enable_string_raises_value_error(self):
        """add_molecules should raise ValueError for unknown enable strings."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        with pytest.raises(ValueError, match="Unknown enable mode"):
            viewer.add_molecules([], enable="none")

    def test_invalid_enable_type_raises_type_error(self):
        """add_molecules should raise TypeError for non-string, non-Sequence enable."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        with pytest.raises(TypeError, match="enable must be"):
            viewer.add_molecules([], enable=42)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddMolecules -v`
Expected: FAIL — `add_molecules` does not exist yet.

- [ ] **Step 3: Write minimal add_molecules with enable validation**

In `cnotebook/c3d/c3d.py`, add import at line 9 (after existing imports, before `from cnotebook.c3d.convert`):

```python
from collections.abc import Iterable, Sequence
```

Then insert after the `add_design_unit` method (after line 148), before the `add_style` method:

```python
    def add_molecules(
        self,
        mols: Iterable,
        prefix: str | None = None,
        enable: str | Sequence[bool] = "first",
    ) -> C3D:
        """Add multiple OpenEye molecules to the viewer.

        :param mols: Iterable of OpenEye molecules (``OEMolBase`` subclasses).
        :param prefix: Optional prefix prepended to each entry's name via
            ``f"{prefix}{base_name}"``.
        :param enable: Controls which entries are visible on load.
            ``"all"`` enables all, ``"first"`` enables only the first
            (default), or a ``Sequence[bool]`` where ``True`` means enabled.
            If the sequence is shorter than *mols*, remaining entries are
            disabled.
        :returns: Self, for method chaining.
        :raises ValueError: If *enable* is an unrecognized string.
        :raises TypeError: If *enable* is not a string or ``Sequence``.
        """
        self._validate_enable(enable)
        items = list(mols)
        for i, mol in enumerate(items):
            disabled = self._resolve_disabled(enable, i)
            name = self._resolve_batch_name(mol.GetTitle(), prefix, i) if prefix is not None else None
            self.add_molecule(mol, name=name, disabled=disabled)
        return self
```

Also add these private helpers on the `C3D` class (before `add_molecules`, after `add_design_unit`):

```python
    # ------------------------------------------------------------------
    # Batch helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_enable(enable: str | Sequence[bool]) -> None:
        """Validate the enable parameter eagerly.

        :param enable: Enable mode to validate.
        :raises ValueError: If *enable* is an unrecognized string.
        :raises TypeError: If *enable* is not a string or ``Sequence``.
        """
        if isinstance(enable, str):
            if enable not in ("all", "first"):
                raise ValueError(
                    f"Unknown enable mode '{enable}'. Choose 'all' or 'first'."
                )
        elif not isinstance(enable, Sequence):
            raise TypeError(
                f"enable must be 'all', 'first', or a Sequence[bool], "
                f"got {type(enable).__name__}"
            )

    @staticmethod
    def _resolve_disabled(enable: str | Sequence[bool], index: int) -> bool:
        """Compute the disabled flag for a batch entry.

        Assumes *enable* has already been validated by :meth:`_validate_enable`.

        :param enable: Enable mode — ``"all"``, ``"first"``, or a sequence of bools.
        :param index: 0-based index of the current entry.
        :returns: True if the entry should be disabled.
        """
        if isinstance(enable, str):
            if enable == "all":
                return False
            return index != 0  # "first"
        if index < len(enable):
            return not enable[index]
        return True

    @staticmethod
    def _resolve_batch_name(title: str, prefix: str, index: int) -> str:
        """Compute the prefixed name for a batch entry.

        :param title: The object's title (may be empty).
        :param prefix: The prefix string.
        :param index: 0-based index of the current entry.
        :returns: Prefixed name string.
        """
        base = title if title else str(index + 1)
        return f"{prefix}{base}"
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddMolecules -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add cnotebook/c3d/c3d.py tests/test_c3d.py
git commit -m "feat(c3d): add add_molecules with enable validation and batch helpers"
```

### Task 2: add_molecules enable modes

**Files:**
- Test: `tests/test_c3d.py` (add to `TestC3DAddMolecules`)

- [ ] **Step 1: Write additional tests for enable modes**

Append to `TestC3DAddMolecules` in `tests/test_c3d.py`:

```python
    def test_enable_all(self, ethanol_3d):
        """enable='all' should make all entries visible."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d, ethanol_3d, ethanol_3d], enable="all")
        assert all(m.disabled is False for m in viewer._molecules)

    def test_enable_first(self, ethanol_3d):
        """enable='first' should enable only the first entry."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d, ethanol_3d, ethanol_3d], enable="first")
        assert viewer._molecules[0].disabled is False
        assert viewer._molecules[1].disabled is True
        assert viewer._molecules[2].disabled is True

    def test_enable_sequence(self, ethanol_3d):
        """A Sequence[bool] should map True=enabled, False=disabled."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules(
            [ethanol_3d, ethanol_3d, ethanol_3d],
            enable=[True, False, True],
        )
        assert viewer._molecules[0].disabled is False
        assert viewer._molecules[1].disabled is True
        assert viewer._molecules[2].disabled is False

    def test_enable_sequence_shorter_than_input(self, ethanol_3d):
        """Short Sequence should disable remaining entries."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules(
            [ethanol_3d, ethanol_3d, ethanol_3d],
            enable=[True],
        )
        assert viewer._molecules[0].disabled is False
        assert viewer._molecules[1].disabled is True
        assert viewer._molecules[2].disabled is True

    def test_enable_first_single_element(self, ethanol_3d):
        """enable='first' with a single molecule should enable it."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d], enable="first")
        assert len(viewer._molecules) == 1
        assert viewer._molecules[0].disabled is False

    def test_enable_sequence_longer_than_input(self, ethanol_3d):
        """Extra enable values beyond len(mols) should be silently ignored."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d], enable=[True, False, True])
        assert len(viewer._molecules) == 1
        assert viewer._molecules[0].disabled is False
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddMolecules -v`
Expected: PASS (8 tests) — implementation already handles these cases.

- [ ] **Step 3: Commit**

```bash
git add tests/test_c3d.py
git commit -m "test(c3d): add enable mode tests for add_molecules"
```

### Task 3: add_molecules prefix and naming

**Files:**
- Test: `tests/test_c3d.py` (add to `TestC3DAddMolecules`)

- [ ] **Step 1: Write tests for prefix and name resolution**

Append to `TestC3DAddMolecules` in `tests/test_c3d.py`:

```python
    def test_prefix_with_titled_molecules(self, ethanol_3d):
        """Prefix should be prepended to existing titles."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d], prefix="Series A - ")
        assert viewer._molecules[0].name == "Series A - ethanol"

    def test_prefix_with_untitled_molecule(self):
        """Untitled molecules with prefix should get 1-based index names."""
        from cnotebook.c3d import C3D
        from openeye import oechem, oeomega

        mol1 = oechem.OEMol()
        oechem.OESmilesToMol(mol1, "C")
        mol2 = oechem.OEMol()
        oechem.OESmilesToMol(mol2, "CC")
        omega = oeomega.OEOmega()
        omega.SetMaxConfs(1)
        omega.SetStrictStereo(False)
        omega(mol1)
        omega(mol2)

        viewer = C3D()
        viewer.add_molecules([mol1, mol2], prefix="Mol ", enable="all")
        assert viewer._molecules[0].name == "Mol 1"
        assert viewer._molecules[1].name == "Mol 2"

    def test_no_prefix_delegates_naming(self, ethanol_3d):
        """Without prefix, name=None is passed and delegate uses its fallback."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules([ethanol_3d])
        # convert_molecule falls back to mol.GetTitle() which is "ethanol"
        assert viewer._molecules[0].name == "ethanol"

    def test_no_prefix_untitled_molecule(self):
        """Without prefix and no title, delegate falls back to 'molecule'."""
        from cnotebook.c3d import C3D
        from openeye import oechem, oeomega

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "C")
        omega = oeomega.OEOmega()
        omega.SetMaxConfs(1)
        omega.SetStrictStereo(False)
        omega(mol)

        viewer = C3D()
        viewer.add_molecules([mol], enable="all")
        assert viewer._molecules[0].name == "molecule"
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddMolecules -v`
Expected: PASS (12 tests)

- [ ] **Step 3: Commit**

```bash
git add tests/test_c3d.py
git commit -m "test(c3d): add prefix and naming tests for add_molecules"
```

### Task 4: add_molecules chaining, empty input, and composition

**Files:**
- Test: `tests/test_c3d.py` (add to `TestC3DAddMolecules`)

- [ ] **Step 1: Write tests for chaining, empty input, UI interaction, and composition**

Append to `TestC3DAddMolecules` in `tests/test_c3d.py`:

```python
    def test_returns_self(self, ethanol_3d):
        """add_molecules should return the C3D instance for chaining."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.add_molecules([ethanol_3d])
        assert result is viewer

    def test_empty_iterable(self):
        """Empty iterable should be a no-op and return self."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.add_molecules([])
        assert result is viewer
        assert len(viewer._molecules) == 0

    def test_ui_defaults_with_batch(self, ethanol_3d):
        """Batch-added molecules should count toward UI smart defaults."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules(
            [ethanol_3d, ethanol_3d, ethanol_3d], enable="all"
        )
        payload = viewer._build_init_payload()
        # 3 molecules -> full GUI
        assert payload["ui"]["sidebar"] is True
        assert payload["ui"]["menubar"] is True
        assert payload["ui"]["terminal"] is True

    def test_composition_with_single_add(self, ethanol_3d):
        """add_molecules should compose with add_molecule."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecule(ethanol_3d, name="solo")
        viewer.add_molecules([ethanol_3d, ethanol_3d], prefix="Batch ", enable="all")
        assert len(viewer._molecules) == 3
        assert viewer._molecules[0].name == "solo"
        assert viewer._molecules[1].name == "Batch ethanol"
        assert viewer._molecules[2].name == "Batch ethanol"

    def test_generator_input(self, ethanol_3d):
        """add_molecules should accept a generator (non-list iterable)."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        viewer.add_molecules((m for m in [ethanol_3d, ethanol_3d]), enable="all")
        assert len(viewer._molecules) == 2
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddMolecules -v`
Expected: PASS (17 tests)

- [ ] **Step 3: Commit**

```bash
git add tests/test_c3d.py
git commit -m "test(c3d): add chaining, empty, UI, and composition tests for add_molecules"
```

---

## Chunk 2: `add_design_units` (TDD)

### Task 5: add_design_units method and tests

**Files:**
- Modify: `cnotebook/c3d/c3d.py` (insert after `add_molecules`)
- Test: `tests/test_c3d.py` (append new class `TestC3DAddDesignUnits`)

`add_design_units` reuses the same `_resolve_disabled` and `_resolve_batch_name` helpers. The only difference is it calls `self.add_design_unit()` and reads titles via `du.GetTitle()`.

- [ ] **Step 1: Write tests for add_design_units**

Since `OEDesignUnit` objects are harder to construct in tests (they require full protein structures), we test validation and delegation using mocks. Append to `tests/test_c3d.py`:

```python
# ---------------------------------------------------------------------------
# TestC3DAddDesignUnits
# ---------------------------------------------------------------------------


class TestC3DAddDesignUnits:
    """Verify the add_design_units batch method."""

    def test_invalid_enable_string_raises_value_error(self):
        """add_design_units should raise ValueError for unknown enable strings."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        with pytest.raises(ValueError, match="Unknown enable mode"):
            viewer.add_design_units([], enable="none")

    def test_invalid_enable_type_raises_type_error(self):
        """add_design_units should raise TypeError for non-string, non-Sequence enable."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        with pytest.raises(TypeError, match="enable must be"):
            viewer.add_design_units([], enable=42)

    def test_returns_self(self):
        """add_design_units should return self for method chaining."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.add_design_units([])
        assert result is viewer

    def test_empty_iterable(self):
        """Empty iterable should be a no-op and return self."""
        from cnotebook.c3d import C3D

        viewer = C3D()
        result = viewer.add_design_units([])
        assert result is viewer
        assert len(viewer._molecules) == 0

    def test_delegates_to_add_design_unit(self):
        """add_design_units should call add_design_unit for each item."""
        from unittest.mock import patch, MagicMock
        from cnotebook.c3d import C3D

        viewer = C3D()
        du1 = MagicMock()
        du1.GetTitle.return_value = "complex_1"
        du2 = MagicMock()
        du2.GetTitle.return_value = "complex_2"

        with patch.object(viewer, "add_design_unit", return_value=viewer) as mock_add:
            viewer.add_design_units([du1, du2], prefix="DU ", enable="all")

        assert mock_add.call_count == 2
        mock_add.assert_any_call(du1, name="DU complex_1", disabled=False)
        mock_add.assert_any_call(du2, name="DU complex_2", disabled=False)

    def test_enable_first_with_delegation(self):
        """enable='first' should pass disabled=False for first, True for rest."""
        from unittest.mock import patch, MagicMock
        from cnotebook.c3d import C3D

        viewer = C3D()
        du1 = MagicMock()
        du1.GetTitle.return_value = ""
        du2 = MagicMock()
        du2.GetTitle.return_value = ""

        with patch.object(viewer, "add_design_unit", return_value=viewer) as mock_add:
            viewer.add_design_units([du1, du2], prefix="P", enable="first")

        calls = mock_add.call_args_list
        assert calls[0].kwargs["disabled"] is False
        assert calls[1].kwargs["disabled"] is True

    def test_no_prefix_passes_none_name(self):
        """Without prefix, name=None should be passed to add_design_unit."""
        from unittest.mock import patch, MagicMock
        from cnotebook.c3d import C3D

        viewer = C3D()
        du = MagicMock()
        du.GetTitle.return_value = "my_du"

        with patch.object(viewer, "add_design_unit", return_value=viewer) as mock_add:
            viewer.add_design_units([du], enable="all")

        mock_add.assert_called_once_with(du, name=None, disabled=False)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddDesignUnits -v`
Expected: FAIL — `add_design_units` does not exist yet.

- [ ] **Step 3: Implement add_design_units**

Insert after `add_molecules` in `cnotebook/c3d/c3d.py`:

```python
    def add_design_units(
        self,
        dus: Iterable,
        prefix: str | None = None,
        enable: str | Sequence[bool] = "first",
    ) -> C3D:
        """Add multiple OpenEye design units to the viewer.

        :param dus: Iterable of OpenEye design units (``OEDesignUnit``).
        :param prefix: Optional prefix prepended to each entry's name via
            ``f"{prefix}{base_name}"``.
        :param enable: Controls which entries are visible on load.
            ``"all"`` enables all, ``"first"`` enables only the first
            (default), or a ``Sequence[bool]`` where ``True`` means enabled.
            If the sequence is shorter than *dus*, remaining entries are
            disabled.
        :returns: Self, for method chaining.
        :raises ValueError: If *enable* is an unrecognized string.
        :raises TypeError: If *enable* is not a string or ``Sequence``.
        """
        self._validate_enable(enable)
        items = list(dus)
        for i, du in enumerate(items):
            disabled = self._resolve_disabled(enable, i)
            name = self._resolve_batch_name(du.GetTitle(), prefix, i) if prefix is not None else None
            self.add_design_unit(du, name=name, disabled=disabled)
        return self
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py::TestC3DAddDesignUnits -v`
Expected: PASS (7 tests)

- [ ] **Step 5: Run full test suite**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py -v`
Expected: All tests PASS (existing + new).

- [ ] **Step 6: Commit**

```bash
git add cnotebook/c3d/c3d.py tests/test_c3d.py
git commit -m "feat(c3d): add add_design_units batch method with tests"
```
