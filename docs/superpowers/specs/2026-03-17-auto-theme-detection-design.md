# Auto Theme Detection for C3D Viewer

## Summary

Add automatic theme detection to the C3D viewer so it matches the host environment's
color scheme (VSCode dark/light, OS dark mode) without requiring explicit configuration.
The Python `C3D` constructor gains a `theme` parameter defaulting to `"auto"`, and the
3dmol-js-gui resolves `"auto"` at render time using a two-tier detection strategy.

## Motivation

Users working in VSCode with a dark theme currently see a light-themed C3D viewer by
default, creating a jarring visual mismatch. Requiring `set_theme("dark")` on every
viewer instance is tedious. Auto-detection eliminates this friction.

## Scope

This feature spans two repositories:

| Repository | Changes |
|---|---|
| `cnotebook` (Python) | `C3D` constructor and `set_theme()` accept `"auto"` |
| `3dmol-js-gui` (JS) | Resolve `"auto"` to `"dark"` or `"light"` at render time |

---

## Python Changes (cnotebook)

### Constructor

```python
class C3D:
    def __init__(self, width: int = 800, height: int | None = None, theme: str = "auto"):
```

- `theme` accepts `"auto"`, `"dark"`, or `"light"`.
- Default changes from `"light"` to `"auto"`.
- The `height` parameter is unchanged.

### `set_theme()` method

```python
def set_theme(self, theme: str = "auto") -> C3D:
    if theme not in ("auto", "light", "dark"):
        raise ValueError(
            f"Unknown theme '{theme}'. Choose 'auto', 'light', or 'dark'."
        )
    self._theme = theme
    return self
```

- Accepts `"auto"`, `"light"`, or `"dark"`.
- Raises `ValueError` for unrecognized values.
- The constructor validates using the same allowed set.

### Payload

The `_build_init_payload()` method passes the theme value through as-is. When
`theme="auto"`, the JSON payload contains `"theme": "auto"`. No Python-side
environment detection is performed.

---

## JavaScript Changes (3dmol-js-gui)

### Theme Resolution Functions

Two new module-scope functions provide the detection logic:

#### `detectThemeFromParent()`

Walks up the iframe chain (up to 5 levels) looking for VSCode's
`data-vscode-theme-kind` attribute on any ancestor `document.body`.

```js
function detectThemeFromParent() {
  try {
    let win = window;
    for (let i = 0; i < 5; i++) {
      if (!win.parent || win.parent === win) break;
      win = win.parent;
      const kind = win.document.body.dataset.vscodeThemeKind;
      if (kind) {
        // Check for 'light' first — 'vscode-high-contrast-light' contains
        // both 'high-contrast' and 'light', and should resolve to light.
        if (kind.includes('light')) return 'light';
        return 'dark';
      }
    }
  } catch (e) {
    // Cross-origin access blocked — expected outside VSCode
  }
  return null;
}
```

**VSCode theme kind values:**
- `vscode-dark` -> `"dark"` (no `"light"` substring)
- `vscode-light` -> `"light"` (contains `"light"`)
- `vscode-high-contrast` -> `"dark"` (no `"light"` substring)
- `vscode-high-contrast-light` -> `"light"` (contains `"light"`)

#### `detectThemeFromMedia()`

Falls back to the OS-level `prefers-color-scheme` media query.

```js
function detectThemeFromMedia() {
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    return 'dark';
  }
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
    return 'light';
  }
  return null;
}
```

### Init Block Changes

The theme application block in `main.js` (currently lines 1100-1113) is updated to
resolve `"auto"` before applying:

```js
// Apply theme
let resolvedTheme = init.theme;
if (resolvedTheme === 'auto') {
  resolvedTheme = detectThemeFromParent()
    || detectThemeFromMedia()
    || 'dark';  // ultimate fallback matches current default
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
```

### What Stays the Same

- **CSS theme system** — `:root` (dark) and `body[data-theme="light"]` are unchanged.
- **`onThemeChange()` callback** — Runtime toggling via the menubar is unchanged. It
  continues to accept only `"dark"` or `"light"`.
- **`localStorage` save/restore** — Saves the resolved concrete value, not `"auto"`.
  This means if a user manually toggles the theme via the menubar, that preference
  persists and is used on next load (standalone mode only; in embedded mode
  `init.theme` takes precedence because the init block at lines 1100-1113 runs
  *after* the localStorage restore block at lines 673-692, overriding it).
- **Background color logic** — `userSetBgColor` flag and `init.background` override
  behavior are unchanged.
- **Menubar theme picker** — Continues to offer only "Dark" and "Light" options. No
  "Auto" option in the menubar.

---

## Detection Priority

The resolution chain for `theme: "auto"` is:

1. **VSCode `data-vscode-theme-kind`** — Checked first by walking up the iframe
   parent chain. Most specific signal.
2. **`prefers-color-scheme` media query** — Reflects the OS dark mode setting.
   Covers JupyterLab dark theme (which typically sets this), plain browsers, and
   other notebook environments.
3. **Fallback: `"dark"`** — If neither detection method returns a result (e.g.,
   old browser without media query support), default to dark to match the existing
   3dmol-js-gui default.

---

## Interaction with Existing Features

| Scenario | Behavior |
|---|---|
| `C3D(theme="auto")` in VSCode dark | Resolves to `"dark"` |
| `C3D(theme="auto")` in VSCode light | Resolves to `"light"` |
| `C3D(theme="auto")` in JupyterLab dark | Falls through to `prefers-color-scheme`, resolves to `"dark"` |
| `C3D(theme="auto")` in plain browser | Uses OS dark mode preference |
| `C3D(theme="dark")` | Explicit — no detection, always dark |
| `C3D(theme="light")` | Explicit — no detection, always light |
| `C3D(theme="auto").set_background("#ff0000")` | Theme auto-detected, but background is explicit red. `userSetBgColor` prevents theme from overriding it |
| User toggles theme via menubar after auto | Works normally — `onThemeChange` handles it |

---

## Testing

### Python (cnotebook)

- `C3D()` defaults to `theme="auto"` in the payload.
- `C3D(theme="dark")` produces `"dark"` in the payload.
- `C3D(theme="light")` produces `"light"` in the payload.
- `C3D(theme="invalid")` raises `ValueError`.
- `set_theme("auto")` is accepted.
- `set_theme("invalid")` raises `ValueError`.

### JavaScript (3dmol-js-gui)

- `detectThemeFromParent()` returns `"dark"` when parent body has
  `data-vscode-theme-kind="vscode-dark"`.
- `detectThemeFromParent()` returns `"light"` when parent body has
  `data-vscode-theme-kind="vscode-light"`.
- `detectThemeFromParent()` returns `"dark"` when parent body has
  `data-vscode-theme-kind="vscode-high-contrast"`.
- `detectThemeFromParent()` returns `"light"` when parent body has
  `data-vscode-theme-kind="vscode-high-contrast-light"`.
- `detectThemeFromParent()` returns `null` when no parent or cross-origin.
- `detectThemeFromMedia()` returns `"dark"` when `prefers-color-scheme: dark` matches.
- `detectThemeFromMedia()` returns `"light"` when `prefers-color-scheme: light` matches.
- `detectThemeFromMedia()` returns `null` when `matchMedia` is unavailable.
- Init with `theme: "auto"` resolves and applies correctly.
- Init with `theme: "dark"` bypasses detection.
- Init with `theme: "light"` bypasses detection.

---

## Backward Compatibility

The default theme changes from `"light"` to `"auto"`. In environments where
`prefers-color-scheme` is not set and VSCode is not detected, the ultimate
fallback is `"dark"` (matching the 3dmol-js-gui's own default). This means:

- **In VSCode**: Theme will now match automatically (improvement).
- **In JupyterLab**: Theme will follow the OS preference (likely an improvement).
- **In environments with no detection signals**: Falls back to `"dark"` instead of
  the previous `"light"`. Users who prefer light can use `C3D(theme="light")`.

The `"dark"` fallback is the chosen default because it matches the 3dmol-js-gui's
standalone default and is the most common preference among computational chemistry
users. The previous `"light"` default in the Python wrapper was a divergence from
the JS default; this change aligns them.