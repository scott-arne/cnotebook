# Auto Theme Detection Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add automatic theme detection so C3D viewers match their host environment's color scheme without explicit configuration.

**Architecture:** The Python `C3D` constructor gains a `theme` parameter defaulting to `"auto"`. The value passes through to JS as-is. On the JS side, two detection functions (`detectThemeFromParent` for VSCode, `detectThemeFromMedia` for OS dark mode) resolve `"auto"` to a concrete theme before applying.

**Tech Stack:** Python (pytest), JavaScript (ES modules, Vitest)

---

## Chunk 1: Python Changes (cnotebook)

### Task 1: Constructor `theme` Parameter and `set_theme()` Update

**Files:**
- Modify: `cnotebook/c3d/c3d.py` (constructor at line 84, set_theme at line 383)
- Test: `tests/test_c3d.py`

- [ ] **Step 1: Update existing tests and write new failing tests**

In `tests/test_c3d.py`, update and add tests:

**In `TestC3DConstructor` class** — add a test for the new parameter:

```python
def test_constructor_theme_parameter(self):
    """Constructor should accept theme parameter."""
    from cnotebook.c3d import C3D

    viewer = C3D(theme="dark")
    assert viewer._theme == "dark"

def test_constructor_theme_default_auto(self):
    """Constructor should default theme to 'auto'."""
    from cnotebook.c3d import C3D

    viewer = C3D()
    assert viewer._theme == "auto"

def test_constructor_theme_rejects_invalid(self):
    """Constructor should raise ValueError for invalid theme."""
    from cnotebook.c3d import C3D

    with pytest.raises(ValueError, match="Unknown theme"):
        C3D(theme="blue")
```

**In `TestC3DBuilder` class** — update `test_set_theme_raises_on_invalid` and add auto test:

```python
def test_set_theme_accepts_auto(self):
    """set_theme should accept 'auto'."""
    from cnotebook.c3d import C3D

    viewer = C3D()
    viewer.set_theme("auto")
    assert viewer._theme == "auto"
```

**In `TestC3DPayload` class** — update `test_theme_default_light_in_payload`:

```python
def test_theme_default_auto_in_payload(self, ethanol_3d):
    """Default theme should be 'auto' in payload."""
    from cnotebook.c3d import C3D

    viewer = C3D()
    viewer.add_molecule(ethanol_3d)
    payload = viewer._build_init_payload()

    assert payload["theme"] == "auto"

def test_theme_auto_in_payload(self, ethanol_3d):
    """set_theme('auto') should appear in payload."""
    from cnotebook.c3d import C3D

    viewer = C3D()
    viewer.add_molecule(ethanol_3d)
    viewer.set_theme("auto")
    payload = viewer._build_init_payload()

    assert payload["theme"] == "auto"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py -v -k "theme" 2>&1 | tail -20`
Expected: FAIL — constructor doesn't accept `theme`, set_theme doesn't accept `"auto"`, default is `"light"` not `"auto"`

- [ ] **Step 3: Implement the changes**

In `cnotebook/c3d/c3d.py`:

**Update constructor** (line 84) — add `theme` parameter and validation:

```python
def __init__(self, width: int = 800, height: int | None = None, theme: str = "auto"):
    """Create a new C3D viewer instance.

    :param width: Viewer width in pixels.
    :param height: Viewer height in pixels. When ``None`` (the default),
        the height is chosen automatically: 300 px if the largest
        molecule has at most 1 000 atoms, otherwise 600 px.
    :param theme: Color theme. ``"auto"`` detects from the host
        environment, ``"dark"`` or ``"light"`` sets explicitly.
    """
    if theme not in ("auto", "light", "dark"):
        raise ValueError(
            f"Unknown theme '{theme}'. Choose 'auto', 'light', or 'dark'."
        )
    self._width = width
    self._height = height
    self._molecules: List[MoleculeData] = []
    self._operations: List[Dict[str, Any]] = []
    self._ui: Dict[str, bool] = {
        "sidebar": True,
        "menubar": True,
        "terminal": True,
    }
    self._ui_explicit = False
    self._background: Optional[str] = None
    self._background_explicit = False
    self._theme: str = theme
    self._zoom_to: Optional[Dict[str, Any]] = None
    self._orient: Optional[Union[bool, str, Dict[str, Any]]] = None
```

**Update `set_theme`** (line 383) — accept `"auto"`:

```python
def set_theme(self, theme: str = "auto") -> C3D:
    """Set the GUI color theme.

    Controls the overall UI appearance (panel backgrounds, text color,
    borders) **and** the viewer background color when no explicit
    background has been set via :meth:`set_background`.

    :param theme: ``"auto"``, ``"light"``, or ``"dark"``.
    :returns: Self, for method chaining.
    :raises ValueError: If *theme* is not ``"auto"``, ``"light"``, or ``"dark"``.
    """
    if theme not in ("auto", "light", "dark"):
        raise ValueError(
            f"Unknown theme '{theme}'. Choose 'auto', 'light', or 'dark'."
        )
    self._theme = theme
    return self
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/test_c3d.py -v -k "theme" 2>&1 | tail -20`
Expected: PASS

- [ ] **Step 5: Run full test suite**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/ -v 2>&1 | tail -20`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
cd /Users/johnss51/Development/python/cnotebook
git add cnotebook/c3d/c3d.py tests/test_c3d.py
git commit -m "feat(c3d): add auto theme detection — constructor theme param and set_theme('auto')"
```

---

## Chunk 2: JavaScript Changes (3dmol-js-gui)

### Task 2: Theme Detection Functions and Init Block Update

**Files:**
- Modify: `src/main.js` (add detection functions, update init theme block at lines 1100-1113)
- Test: `tests/theme.test.js` (new file)

- [ ] **Step 1: Write failing tests**

Create `tests/theme.test.js` in the 3dmol-js-gui repo:

```js
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// We test the detection functions by importing them.
// Since they're module-scope in main.js which has side effects,
// we extract them to a testable module.
import { detectThemeFromParent, detectThemeFromMedia } from '../src/theme-detect.js';

describe('detectThemeFromParent', () => {
  let originalParent;

  beforeEach(() => {
    originalParent = window.parent;
  });

  afterEach(() => {
    Object.defineProperty(window, 'parent', { value: originalParent, writable: true });
  });

  it('returns "dark" for vscode-dark', () => {
    const parentWin = {
      parent: null,
      document: { body: { dataset: { vscodeThemeKind: 'vscode-dark' } } },
    };
    parentWin.parent = parentWin;
    Object.defineProperty(window, 'parent', { value: parentWin, writable: true });

    expect(detectThemeFromParent()).toBe('dark');
  });

  it('returns "light" for vscode-light', () => {
    const parentWin = {
      parent: null,
      document: { body: { dataset: { vscodeThemeKind: 'vscode-light' } } },
    };
    parentWin.parent = parentWin;
    Object.defineProperty(window, 'parent', { value: parentWin, writable: true });

    expect(detectThemeFromParent()).toBe('light');
  });

  it('returns "dark" for vscode-high-contrast', () => {
    const parentWin = {
      parent: null,
      document: { body: { dataset: { vscodeThemeKind: 'vscode-high-contrast' } } },
    };
    parentWin.parent = parentWin;
    Object.defineProperty(window, 'parent', { value: parentWin, writable: true });

    expect(detectThemeFromParent()).toBe('dark');
  });

  it('returns "light" for vscode-high-contrast-light', () => {
    const parentWin = {
      parent: null,
      document: { body: { dataset: { vscodeThemeKind: 'vscode-high-contrast-light' } } },
    };
    parentWin.parent = parentWin;
    Object.defineProperty(window, 'parent', { value: parentWin, writable: true });

    expect(detectThemeFromParent()).toBe('light');
  });

  it('returns null when no parent or same window', () => {
    Object.defineProperty(window, 'parent', { value: window, writable: true });
    expect(detectThemeFromParent()).toBeNull();
  });

  it('returns null on cross-origin access error', () => {
    const parentWin = {
      parent: null,
      get document() { throw new DOMException('cross-origin'); },
    };
    parentWin.parent = parentWin;
    Object.defineProperty(window, 'parent', { value: parentWin, writable: true });

    expect(detectThemeFromParent()).toBeNull();
  });
});

describe('detectThemeFromMedia', () => {
  let originalMatchMedia;

  beforeEach(() => {
    originalMatchMedia = window.matchMedia;
  });

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('returns "dark" when prefers-color-scheme: dark matches', () => {
    window.matchMedia = vi.fn((query) => ({
      matches: query === '(prefers-color-scheme: dark)',
    }));
    expect(detectThemeFromMedia()).toBe('dark');
  });

  it('returns "light" when prefers-color-scheme: light matches', () => {
    window.matchMedia = vi.fn((query) => ({
      matches: query === '(prefers-color-scheme: light)',
    }));
    expect(detectThemeFromMedia()).toBe('light');
  });

  it('returns null when matchMedia is unavailable', () => {
    window.matchMedia = undefined;
    expect(detectThemeFromMedia()).toBeNull();
  });

  it('returns null when no preference matches', () => {
    window.matchMedia = vi.fn(() => ({ matches: false }));
    expect(detectThemeFromMedia()).toBeNull();
  });
});
```

- [ ] **Step 2: Create the `src/theme-detect.js` module**

```js
/**
 * Theme auto-detection for embedded environments.
 *
 * Provides two detection strategies:
 * 1. VSCode parent iframe detection via data-vscode-theme-kind
 * 2. OS-level prefers-color-scheme media query
 */

/**
 * Detect theme from VSCode parent iframe.
 *
 * Walks up the iframe chain (up to 5 levels) looking for VSCode's
 * data-vscode-theme-kind attribute on any ancestor document.body.
 *
 * @returns {"dark"|"light"|null}
 */
export function detectThemeFromParent() {
  try {
    let win = window;
    for (let i = 0; i < 5; i++) {
      if (!win.parent || win.parent === win) break;
      win = win.parent;
      const kind = win.document.body.dataset.vscodeThemeKind;
      if (kind) {
        if (kind.includes('light')) return 'light';
        return 'dark';
      }
    }
  } catch (e) {
    // Cross-origin access blocked — expected outside VSCode
  }
  return null;
}

/**
 * Detect theme from OS-level color scheme preference.
 *
 * @returns {"dark"|"light"|null}
 */
export function detectThemeFromMedia() {
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    return 'dark';
  }
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
    return 'light';
  }
  return null;
}

/**
 * Resolve "auto" theme to a concrete "dark" or "light" value.
 *
 * @param {string} theme - The theme value ("auto", "dark", or "light").
 * @returns {"dark"|"light"} The resolved theme.
 */
export function resolveTheme(theme) {
  if (theme !== 'auto') return theme;
  return detectThemeFromParent()
    || detectThemeFromMedia()
    || 'dark';
}
```

- [ ] **Step 3: Run tests to verify they pass**

Run: `cd /Users/johnss51/Development/web/3dmol-js-gui && npx vitest run tests/theme.test.js --reporter=verbose 2>&1 | tail -20`
Expected: PASS

- [ ] **Step 4: Update the init block in `src/main.js`**

Add import at top of main.js (with other imports):

```js
import { resolveTheme } from './theme-detect.js';
```

Replace the theme block at lines 1100-1113:

```js
// Apply theme
if (init.theme === 'light' || init.theme === 'dark') {
  const state = getState();
  state.settings.theme = init.theme;
  document.body.dataset.theme = init.theme === 'light' ? 'light' : '';
  menubar.setTheme(init.theme);
  if (!state.settings.userSetBgColor) {
    const bgColor = init.theme === 'light' ? '#ffffff' : '#000000';
    state.settings.bgColor = bgColor;
    v.setBackgroundColor(bgColor);
  }
  refreshLabels();
  notifyStateChange();
}
```

With:

```js
// Apply theme (resolve "auto" to concrete value)
{
  let resolvedTheme = init.theme;
  if (resolvedTheme === 'auto') {
    resolvedTheme = resolveTheme(resolvedTheme);
  }

  if (resolvedTheme === 'light' || resolvedTheme === 'dark') {
    const state = getState();
    state.settings.theme = resolvedTheme;
    document.body.dataset.theme = resolvedTheme === 'light' ? 'light' : '';
    menubar.setTheme(resolvedTheme);
    if (!state.settings.userSetBgColor) {
      const bgColor = resolvedTheme === 'light' ? '#ffffff' : '#000000';
      state.settings.bgColor = bgColor;
      v.setBackgroundColor(bgColor);
    }
    refreshLabels();
    notifyStateChange();
  }
}
```

- [ ] **Step 5: Run full test suite**

Run: `cd /Users/johnss51/Development/web/3dmol-js-gui && npx vitest run --reporter=verbose 2>&1 | tail -20`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
cd /Users/johnss51/Development/web/3dmol-js-gui
git add src/theme-detect.js src/main.js tests/theme.test.js
git commit -m "feat: add auto theme detection with VSCode and OS dark mode support"
```

---

## Chunk 3: Verification

### Task 3: Cross-Repository Verification

- [ ] **Step 1: Run Python tests**

Run: `cd /Users/johnss51/Development/python/cnotebook && python -m pytest tests/ -v 2>&1 | tail -20`
Expected: All PASS

- [ ] **Step 2: Run JS tests**

Run: `cd /Users/johnss51/Development/web/3dmol-js-gui && npx vitest run 2>&1 | tail -5`
Expected: All PASS

- [ ] **Step 3: Review all changes**

Python: `cd /Users/johnss51/Development/python/cnotebook && git log --oneline -3`
JS: `cd /Users/johnss51/Development/web/3dmol-js-gui && git log --oneline -3`

---

## Summary of Files Modified

| Repository | File | Change |
|---|---|---|
| cnotebook | `cnotebook/c3d/c3d.py` | Constructor `theme` param, `set_theme` accepts `"auto"` |
| cnotebook | `tests/test_c3d.py` | Tests for auto theme, constructor param, payload |
| 3dmol-js-gui | `src/theme-detect.js` | New: `detectThemeFromParent`, `detectThemeFromMedia`, `resolveTheme` |
| 3dmol-js-gui | `src/main.js` | Init block resolves `"auto"` theme |
| 3dmol-js-gui | `tests/theme.test.js` | New: tests for detection functions |
