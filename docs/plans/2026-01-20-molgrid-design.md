# MolGrid Interactive Molecule Grid - Design Document

## Overview

Add interactive molecule grid functionality to cnotebook, inspired by mols2grid. This feature enables users to display OpenEye molecules in a paginated, searchable, sortable grid with SMARTS-based substructure highlighting.

## Requirements

- **Two entry points**: `cnotebook.molgrid(iterable, ...)` and `Series.chem.molgrid(...)`
- **Pagination**: Configurable items per page (default 24)
- **Sorting**: By any displayed property (title, tooltip fields)
- **Search**: Toggle between text (properties) and SMARTS search
- **SMARTS highlighting**: Matching substructures highlighted in molecule images
- **Selection**: Multi-selection with checkboxes, programmatic access
- **Environment support**: Jupyter and Marimo via AnyWidget

## Architecture

### Technology Stack

- **Backend**: Python with OpenEye for molecule rendering and SMARTS matching
- **Frontend**: HTML/CSS/JavaScript with List.js for pagination/sorting, embedded in iframe
- **Widget**: AnyWidget for Jupyter/Marimo communication (traitlets for state sync)
- **Templates**: Jinja2 for HTML generation

### File Structure

```
cnotebook/
├── molgrid/
│   ├── __init__.py          # Public API exports
│   ├── grid.py              # MolGrid class (main implementation)
│   ├── widget.py            # MolGridWidget (AnyWidget subclass)
│   ├── select.py            # SelectionRegister for tracking selections
│   ├── templates/
│   │   ├── grid.html        # Main interactive template
│   │   └── js/
│   │       ├── main.js      # Initialization, List.js setup
│   │       ├── search.js    # Search bar, mode toggle, debounce
│   │       ├── sort.js      # Sort dropdown, column sorting
│   │       └── selection.js # Checkbox handling, state sync
│   └── static/
│       └── styles.css       # Grid styling
├── pandas_ext.py            # Add df.chem.molgrid(), series.chem.molgrid()
└── polars_ext.py            # Same for Polars
```

### Data Flow

1. User calls `molgrid(mols)` or `series.chem.molgrid()`
2. Python pre-renders all molecule images (SVG/PNG via OpenEye)
3. Jinja2 generates HTML with embedded data and JavaScript
4. AnyWidget displays iframe in Jupyter/Marimo
5. User interactions (search, sort, select) handled client-side where possible
6. SMARTS search triggers Python callback → re-render with highlights → update display

## Public API

### Function-level API

```python
import cnotebook

grid = cnotebook.molgrid(
    mols,                          # Iterable[OEMolBase]
    # Display options
    title_field="Title",           # Molecule field for title (None to hide)
    tooltip_fields=None,           # List of fields for tooltip (None = no tooltip)
    # Grid layout
    n_items_per_page=24,           # Molecules per page
    n_cols=None,                   # Columns (auto-calculated if None)
    # Molecule rendering (inherit from context if not specified)
    width=None,                    # Image width in pixels
    height=None,                   # Image height in pixels
    image_format=None,             # "svg" or "png"
    # Selection
    selection=True,                # Enable checkboxes
    # Search
    search_fields=None,            # Fields for text search (default: title_field)
    name=None,                     # Grid identifier (auto-generated if None)
)
```

### Series Accessor (OEPandas)

```python
df["mol"].chem.molgrid(
    title_field="Name",            # Column name from parent DataFrame
    tooltip_fields=["MW", "LogP"], # Other columns for tooltip
    ...
)
```

### DataFrame Accessor (OEPandas/OEPolars)

```python
df.chem.molgrid(
    mol_col="mol",                 # Which column contains molecules
    title_field="Name",            # Column for title
    tooltip_fields=["MW", "LogP"],
    ...
)
```

### MolGrid Object Methods

```python
grid.display()                     # Show in notebook (returns widget)
grid.get_selection()               # Returns list of selected molecules
grid.get_selection_indices()       # Returns list of indices
grid.get_marimo_selection()        # Returns marimo state getter (marimo only)
grid.filter(mask)                  # Filter by boolean mask
grid.filter_by_index(indices)      # Filter by index list
grid.to_html()                     # Export static HTML
```

## Widget Communication

### MolGridWidget Traitlets

```python
class MolGridWidget(anywidget.AnyWidget):
    grid_id = traitlets.Unicode().tag(sync=True)
    selection = traitlets.Unicode("{}").tag(sync=True)
    search_query = traitlets.Unicode("").tag(sync=True)
    search_mode = traitlets.Unicode("properties").tag(sync=True)
    search_results = traitlets.Unicode("{}").tag(sync=True)
    filter_mask = traitlets.List([]).tag(sync=True)
    is_searching = traitlets.Bool(False).tag(sync=True)
```

### SMARTS Search Flow

1. User types in search bar (SMARTS mode selected)
2. JS debounces 500ms, updates `widget.search_query` and `widget.search_mode`
3. Python observes change, processes SMARTS:
   - Parse with OESubSearch
   - Match against all molecules
   - Re-render matches with OEAddHighlighting
   - Set `widget.search_results` with highlighted SVGs
4. JS receives results, updates display with highlighted images

### Text Search Flow

1. User types in search bar (Properties mode selected)
2. JS debounces 500ms
3. List.js filters client-side (no Python round-trip)

## UI Layout

```
┌─────────────────────────────────────────────────────────────┐
│  ┌──────────────────────────┐  ┌─────────────────────────┐  │
│  │ Search...                │  │ [Properties ↔ SMARTS]   │  │
│  └──────────────────────────┘  └─────────────────────────┘  │
│                                                             │
│  Sort by: [Title ▼]  [↑↓]              Showing 1-24 of 156  │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │ [☐]     │  │ [☑]     │  │ [☐]     │  │ [☐]     │        │
│  │   MOL   │  │   MOL   │  │   MOL   │  │   MOL   │        │
│  │ Aspirin │  │ Caffeine│  │ Ibuprof.│  │ Acetam. │        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
├─────────────────────────────────────────────────────────────┤
│              [ < ]  1  2  3  ...  7  [ > ]                  │
└─────────────────────────────────────────────────────────────┘
```

### Cell Structure

- Checkbox (top-left corner)
- Molecule image (center, with tooltip on hover)
- Title text (bottom, optional)

### Tooltip

- CSS-based using `data-tooltip` attribute
- Appears on hover over molecule image
- Displays configured tooltip fields

## Integration

### Context Integration

MolGrid inherits from global `cnotebook_context` for image size and format, with per-grid overrides allowed.

### Environment Detection

- Jupyter: `display(widget)` then return `HTML(iframe)`
- Marimo: Return `mo.vstack([widget, mo.Html(iframe)])`

Detection via `"marimo" in sys.modules`

### Pandas/Polars Extensions

Add `molgrid()` method to:
- `SeriesChemAccessor` / `SeriesChemNamespace`
- `DataFrameChemAccessor` / `DataFrameChemNamespace`

Series accessor auto-detects parent DataFrame for column references.

## Dependencies

New dependencies to add:
- `anywidget` - Widget framework
- `jinja2` - Template rendering

## Implementation Order

1. Core `MolGrid` class with basic rendering (no interactivity)
2. Jinja2 template with static HTML grid
3. `MolGridWidget` with AnyWidget, iframe display
4. Pagination via List.js
5. Text search (client-side)
6. Sorting (client-side)
7. Selection with checkbox sync
8. SMARTS search with Python callback
9. Pandas/Polars accessor integration
10. Marimo environment support
