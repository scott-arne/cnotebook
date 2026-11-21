# MolGrid State Persistence Design

**Date:** 2026-02-05
**Status:** Approved
**Branch:** `state`

## Overview

Enable MolGrid UI state to persist when a Jupyter notebook is saved and reopened. Users will see selections, cluster filters, pagination, and search state restored automatically.

## Problem

Currently, MolGrid displays content in an iframe with static HTML. JavaScript state (selected items, cluster filters, current page) lives only in browser memory and is lost when the notebook is saved and reopened.

## Solution

Move to full AnyWidget rendering where the widget model is the source of truth for all state. Jupyter automatically persists widget model state in notebook metadata.

## Architecture

### Current Flow
```
Python MolGrid.__init__()
    → _prepare_data() generates molecule images + metadata
    → Creates MolGridWidget (for postMessage communication only)
    → display() calls to_html() → returns static iframe HTML
```

### New Flow
```
Python MolGrid.__init__()
    → _prepare_data() generates molecule images + metadata
    → Creates MolGridWidget with data + config as traitlets
    → Widget's JavaScript render() builds iframe dynamically
    → State changes update traitlets → JS re-renders affected parts
```

## Widget Model (Traitlets)

```python
class MolGridWidget(anywidget.AnyWidget):
    # Identity
    grid_id = traitlets.Unicode("").tag(sync=True)

    # Data (set once, read-only after init)
    grid_data = traitlets.Unicode("[]").tag(sync=True)      # JSON array of molecule objects
    grid_config = traitlets.Unicode("{}").tag(sync=True)    # JSON settings object
    css_content = traitlets.Unicode("").tag(sync=True)      # CSS string
    list_js = traitlets.Unicode("").tag(sync=True)          # List.js library code

    # UI State (bidirectional sync)
    selection = traitlets.Unicode("{}").tag(sync=True)      # {index: smiles, ...}
    selected_clusters = traitlets.Unicode("[]").tag(sync=True)  # ["Cluster A", ...]
    current_page = traitlets.Int(1).tag(sync=True)          # 1-indexed page number
    search_query = traitlets.Unicode("").tag(sync=True)     # Current search text
    search_mode = traitlets.Unicode("properties").tag(sync=True)  # "properties" or "smarts"

    # SMARTS (existing, for async substructure search)
    smarts_query = traitlets.Unicode("").tag(sync=True)
    smarts_matches = traitlets.Unicode("[]").tag(sync=True)
```

### grid_data Item Structure
```json
{
  "index": 0,
  "smiles": "CCO",
  "img": "<svg>...</svg>",
  "title": "Ethanol",
  "cluster": "Cluster A",
  "search_fields": {"MW": "46.07", "LogP": "-0.31"}
}
```

### grid_config Structure
```json
{
  "items_per_page": 24,
  "title_field": "Name",
  "search_fields": ["MW", "LogP"],
  "cluster_enabled": true,
  "cluster_counts": true,
  "selection_enabled": true,
  "info_enabled": true
}
```

## JavaScript Rendering

### File Structure
```
cnotebook/grid/static/
├── widget.js          # Main AnyWidget render function + state management
├── widget.css         # CSS (loaded via traitlet)
├── list.min.js        # List.js (loaded via traitlet)
├── templates.js       # NEW: HTML template functions
└── grid-controller.js # NEW: Grid logic (filtering, pagination, selection)
```

### Rendering Strategy

The `render()` function will:

1. **Initial render** - Build complete HTML structure:
   - Create iframe element
   - Generate `srcdoc` from templates using `grid_data` and `grid_config`
   - Embed current state as initial values
   - Initialize List.js inside iframe

2. **State change handlers** - Listen for traitlet changes:
   - `change:selection` → Update checkbox states in iframe
   - `change:selected_clusters` → Update cluster pills + apply filter
   - `change:current_page` → Call `list.show()` to paginate
   - `change:search_query` → Apply search filter
   - `change:smarts_matches` → Apply SMARTS filter

3. **Iframe → Widget sync** - PostMessage from iframe updates traitlets:
   - User clicks checkbox → posts selection → `model.set("selection", ...)`
   - User clicks cluster → posts clusters → `model.set("selected_clusters", ...)`
   - User changes page → posts page → `model.set("current_page", ...)`

## Python-Side Changes

### MolGrid.__init__
```python
def __init__(self, ...):
    # Existing: _prepare_data() generates self._data

    # NEW: Create widget with all data/config
    self.widget = MolGridWidget(
        grid_id=self.name,
        grid_data=json.dumps(self._data),
        grid_config=json.dumps(self._build_config()),
        css_content=_CSS,
        list_js=_LIST_JS,
        selection="{}",
        selected_clusters="[]",
        current_page=1,
        search_query="",
        search_mode="properties",
    )

    # Existing: Set up SMARTS observer
    self.widget.observe(self._on_smarts_query, names=["smarts_query"])
```

### Simplified display()
```python
def display(self):
    """Display the grid. Returns the widget itself."""
    if _is_marimo():
        import marimo as mo
        return mo.ui.anywidget(self.widget)
    else:
        return self.widget
```

### New _build_config() Method
```python
def _build_config(self) -> dict:
    return {
        "items_per_page": self.items_per_page,
        "title_field": self.title,
        "search_fields": self.search,
        "cluster_enabled": self.cluster is not None,
        "cluster_counts": self.cluster_counts,
        "selection_enabled": True,
        "info_enabled": self.data is not None,
    }
```

## State Persistence Flow

### Save
```
User interacts → JS updates model → model.save_changes()
                                  → Jupyter stores in notebook metadata
```

### Reopen
```
Jupyter loads notebook → Restores widget model with saved state
                       → Calls render()
                       → render() reads model state
                       → Builds HTML with restored selection, clusters, page, etc.
                       → User sees grid exactly as they left it
```

### What Persists
- `selection` - Which molecules are selected
- `selected_clusters` - Active cluster filters
- `current_page` - Which page they were viewing
- `search_query` - Search text in the box
- `search_mode` - Properties vs SMARTS toggle state

### What Does NOT Persist
- `grid_data` - Regenerated from DataFrame on cell re-run
- `grid_config` - Regenerated from parameters on cell re-run
- `smarts_matches` - Transient, recalculated when needed

## Edge Cases & Error Handling

### Kernel Restart
Python object gone, widget state may exist. On cell re-run, new MolGrid is created with fresh state. This is expected behavior.

### DataFrame Changed Between Saves
Selection stores `{index: smiles}`. On restore, validate that `grid_data[index].smiles === stored_smiles`. Skip mismatches and log warning.

### Cluster Labels Changed
Filter `selected_clusters` to only include labels that exist in current `grid_data`. Silently drop invalid ones.

### Page Out of Range
Clamp `current_page` to valid range on restore.

### Widget State vs Python State Divergence
Traitlet sync handles this automatically. Change in Python syncs to JS and re-renders.

## Testing Strategy

### Unit Tests (Python)
- Widget traitlets initialized with correct defaults
- `_prepare_data()` output matches expected schema
- `_build_config()` includes all settings
- Selection property read/write from Python
- SMARTS observer still works

### Integration Tests (Playwright)
- State persistence simulation: create widget → interact → serialize → restore → verify
- Bidirectional sync: Python sets selection → checkboxes update; click checkbox → Python updates
- Cluster filtering end-to-end

### Manual Testing Checklist
- [ ] Save notebook with selections → reopen → selections restored
- [ ] Save notebook with cluster filter → reopen → filter restored
- [ ] Save notebook on page 3 → reopen → still on page 3
- [ ] Kernel restart → re-run cell → fresh state (expected)

## Migration & Backward Compatibility

### API Changes
- `display()` return type changes from `HTML` to `MolGridWidget` (both displayable)
- `to_html()` preserved for standalone HTML export
- New properties added: `selection`, `selected_clusters`, `current_page`, `search_query`, `search_mode`

### No Deprecations
This is additive. `to_html()` remains for export use cases.

## Implementation Tasks

1. Update `MolGridWidget` with new traitlets
2. Create `templates.js` with HTML generation functions
3. Create `grid-controller.js` with state management
4. Rewrite `widget.js` render function to build iframe dynamically
5. Update Python `__init__` to populate new traitlets
6. Simplify `display()` to return widget
7. Add state validation on restore
8. Update tests
9. Manual testing in Jupyter and Marimo
