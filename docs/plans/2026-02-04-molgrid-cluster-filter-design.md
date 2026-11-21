# MolGrid Cluster Filter Feature Design

**Date:** 2026-02-04
**Status:** Approved

## Overview

Add a `cluster` parameter to MolGrid that enables filtering molecules by cluster labels via a searchable dropdown with multi-select pill/tag UI.

## API Design

### New Parameters

```python
def __init__(
    self,
    ...,
    cluster: str | dict[Any, str] | None = None,
    cluster_counts: bool = True,
):
```

### Parameter Behavior

- `cluster=None` (default): No cluster UI shown, grid behaves as today
- `cluster="cluster_id"`: Uses the `cluster_id` column from the DataFrame as cluster labels
- `cluster={0: "Active", 1: "Inactive"}`: Direct mapping of values to display labels
- `cluster_counts=True`: Shows molecule count next to each cluster label (e.g., "Active (42)")
- `cluster_counts=False`: Shows only cluster labels

### Validation

- If `cluster` is a string, verify the column exists in the DataFrame
- Raise `ValueError` if the specified column doesn't exist
- Raise `TypeError` if `cluster` is not a string or dict

## UI Design

### Two-Row Toolbar Layout

When `cluster` is specified:

```
┌──────────────────────────────────────────────────────────────────────────┐
│ [Cluster ▼] [pill1 ×] [pill2 ×] [pill3 ×]                               │
├──────────────────────────────────────────────────────────────────────────┤
│ [Search Input] [Properties|SMARTS Toggle]              Info [⋮]         │
└──────────────────────────────────────────────────────────────────────────┘
```

When `cluster=None`: Single row layout (unchanged from current behavior).

### UI Components

1. **Cluster dropdown button** - Shows "Cluster ▼", clicking opens the dropdown list

2. **Dropdown list**:
   - Search/filter input at the top for finding clusters quickly
   - Scrollable list of cluster labels (with optional counts)
   - Click to select/add a cluster
   - Max height with overflow scroll for many clusters

3. **Selected cluster pills**:
   - Appear inline to the right of the dropdown
   - Each pill shows the cluster label with "×" button to remove
   - Clicking × removes that cluster from filter
   - When no pills remain, all molecules are shown

### Visual Styling

- Pills: rounded corners, subtle background color, small "×" icon
- Dropdown: matches existing actions dropdown styling (white background, subtle shadow, hover states)
- Search input inside dropdown: compact, placeholder "Search clusters..."

## Filtering Behavior

### Default State

- No clusters selected = show all molecules (filter is opt-in)
- User selects clusters to narrow down the displayed molecules

### Combined Filtering (AND logic)

Search operates within selected clusters:
- If "Active" cluster is selected and user searches "benzene"
- Result: active molecules containing "benzene"

### Implementation

**Python-side (`_prepare_data`):**

1. Extract cluster values from DataFrame column or apply dict mapping
2. Build cluster metadata: `{label: [list of molecule indices], ...}`
3. Compute counts if `cluster_counts=True`
4. Embed cluster data as JSON in the HTML template

**JavaScript-side:**

```javascript
// Each grid item has a data attribute
<div class="grid-item" data-cluster="Active">...</div>

// Filter logic
function applyClusterFilter(selectedClusters) {
    if (selectedClusters.length === 0) {
        molgridList.filter();  // Clear filter, show all
    } else {
        molgridList.filter(item => {
            return selectedClusters.includes(item.values().cluster);
        });
    }
}
```

### Selection Behavior

- `get_selection()` returns only from currently visible (filtered) molecules
- Selection checkboxes persist state even when molecules are filtered out
- Info display updates: "Showing X-Y of Z molecules"

## Edge Cases

1. **Missing cluster values** - Molecules with `None`/`NaN` grouped under "Uncategorized" label
2. **Empty clusters** - If a cluster has 0 molecules, still show in dropdown with "(0)" count
3. **Large number of clusters** - Dropdown search filters the list; max-height with scroll

## Files to Modify

1. `cnotebook/grid/grid.py` - Add parameters, update `_prepare_data()`, update HTML template
2. `cnotebook/pandas_ext.py` - Pass through `cluster` and `cluster_counts` parameters
3. `cnotebook/polars_ext.py` - Pass through parameters
4. `tests/test_molgrid.py` - Add tests for cluster functionality

No new files needed - JavaScript and CSS embedded in existing HTML template generation.