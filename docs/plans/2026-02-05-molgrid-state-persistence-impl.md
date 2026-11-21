# MolGrid State Persistence Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Enable MolGrid UI state (selection, cluster filters, pagination, search) to persist when a Jupyter notebook is saved and reopened.

**Architecture:** Move to full AnyWidget rendering where the widget model is the source of truth for all state. JavaScript renders the grid dynamically using model data and state. Jupyter automatically persists widget model state in notebook metadata.

**Tech Stack:** Python (traitlets, anywidget), JavaScript (ES modules, List.js), Jupyter widget protocol

---

## Task 1: Add New Traitlets to MolGridWidget

**Files:**
- Modify: `cnotebook/grid/grid.py:43-108` (MolGridWidget class)
- Test: `tests/test_molgrid.py`

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_widget_has_state_traitlets():
    """Test that MolGridWidget has all required state traitlets."""
    from cnotebook.grid.grid import MolGridWidget

    widget = MolGridWidget()

    # Data traitlets
    assert hasattr(widget, 'grid_data')
    assert hasattr(widget, 'grid_config')
    assert hasattr(widget, 'css_content')
    assert hasattr(widget, 'list_js')

    # State traitlets
    assert hasattr(widget, 'selection')
    assert hasattr(widget, 'selected_clusters')
    assert hasattr(widget, 'current_page')
    assert hasattr(widget, 'search_query')
    assert hasattr(widget, 'search_mode')

    # Verify defaults
    assert widget.grid_data == "[]"
    assert widget.grid_config == "{}"
    assert widget.selected_clusters == "[]"
    assert widget.current_page == 1
    assert widget.search_query == ""
    assert widget.search_mode == "properties"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_widget_has_state_traitlets -v`
Expected: FAIL with AttributeError for missing traitlets

**Step 3: Write minimal implementation**

In `cnotebook/grid/grid.py`, update the `MolGridWidget` class (around line 43):

```python
class MolGridWidget(anywidget.AnyWidget):
    """Jupyter widget for MolGrid state management and rendering.

    This widget handles the complete MolGrid lifecycle including rendering,
    state persistence, and communication with the Jupyter kernel.

    :ivar grid_id: Unique identifier for this grid instance.
    :ivar grid_data: JSON-encoded array of molecule data objects.
    :ivar grid_config: JSON-encoded configuration object.
    :ivar css_content: CSS styles for the grid.
    :ivar list_js: List.js library source code.
    :ivar selection: JSON-encoded dictionary of selected molecule indices.
    :ivar selected_clusters: JSON-encoded array of active cluster filter labels.
    :ivar current_page: Current page number (1-indexed).
    :ivar search_query: Current search text.
    :ivar search_mode: Search mode ("properties" or "smarts").
    :ivar smarts_query: Current SMARTS query string from user input.
    :ivar smarts_matches: JSON-encoded list of molecule indices matching SMARTS.
    """

    _esm = (_STATIC_DIR / "widget.js").read_text()
    _css = (_STATIC_DIR / "widget.css").read_text()

    # Identity
    grid_id = traitlets.Unicode("").tag(sync=True)

    # Data (set once at init)
    grid_data = traitlets.Unicode("[]").tag(sync=True)
    grid_config = traitlets.Unicode("{}").tag(sync=True)
    css_content = traitlets.Unicode("").tag(sync=True)
    list_js = traitlets.Unicode("").tag(sync=True)

    # UI State (bidirectional sync, persisted)
    selection = traitlets.Unicode("{}").tag(sync=True)
    selected_clusters = traitlets.Unicode("[]").tag(sync=True)
    current_page = traitlets.Int(1).tag(sync=True)
    search_query = traitlets.Unicode("").tag(sync=True)
    search_mode = traitlets.Unicode("properties").tag(sync=True)

    # SMARTS (async substructure search)
    smarts_query = traitlets.Unicode("").tag(sync=True)
    smarts_matches = traitlets.Unicode("[]").tag(sync=True)
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_widget_has_state_traitlets -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "feat(grid): add state traitlets to MolGridWidget"
```

---

## Task 2: Add _build_config Method to MolGrid

**Files:**
- Modify: `cnotebook/grid/grid.py` (MolGrid class)
- Test: `tests/test_molgrid.py`

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_build_config_returns_expected_structure(test_molecules):
    """Test that _build_config returns correct configuration structure."""
    from cnotebook import MolGrid
    import pandas as pd

    df = pd.DataFrame({
        'mol': test_molecules,
        'Name': ['Ethanol', 'Acetic Acid', 'Benzene', 'Acetaminophen', 'Ibuprofen'],
        'MW': [46.07, 60.05, 78.11, 151.16, 206.29],
        'Cluster': ['A', 'A', 'B', 'B', 'C'],
    })

    grid = MolGrid(
        test_molecules,
        dataframe=df,
        mol_col='mol',
        title='Name',
        search_fields=['Name'],
        cluster='Cluster',
        cluster_counts=True,
        n_items_per_page=12,
    )

    config = grid._build_config()

    assert config['items_per_page'] == 12
    assert config['title_field'] == 'Name'
    assert config['search_fields'] == ['Name']
    assert config['cluster_enabled'] is True
    assert config['cluster_counts'] is True
    assert config['selection_enabled'] is True
    assert 'info_enabled' in config
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_build_config_returns_expected_structure -v`
Expected: FAIL with AttributeError: 'MolGrid' object has no attribute '_build_config'

**Step 3: Write minimal implementation**

Add to `MolGrid` class in `cnotebook/grid/grid.py` (after `__init__`):

```python
def _build_config(self) -> dict:
    """Build configuration dictionary for the widget.

    :returns: Configuration dict with all grid settings.
    """
    return {
        "items_per_page": self.n_items_per_page,
        "title_field": self.title,
        "search_fields": self.search_fields or [],
        "cluster_enabled": self.cluster is not None,
        "cluster_counts": self.cluster_counts,
        "selection_enabled": self.selection_enabled,
        "info_enabled": self.information_enabled and len(self.information_fields) > 0,
        "info_fields": self.information_fields,
        "tooltip_fields": self.tooltip_fields,
    }
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_build_config_returns_expected_structure -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "feat(grid): add _build_config method to MolGrid"
```

---

## Task 3: Create JavaScript Template Functions

**Files:**
- Create: `cnotebook/grid/static/templates.js`
- Test: Manual verification (JavaScript)

**Step 1: Create the templates.js file**

Create `cnotebook/grid/static/templates.js`:

```javascript
/**
 * HTML template generation functions for MolGrid.
 * These functions build the grid HTML from data and configuration.
 */

/**
 * Escape HTML special characters to prevent XSS.
 * @param {string} str - String to escape
 * @returns {string} Escaped string
 */
export function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}

/**
 * Build a single grid cell HTML.
 * @param {Object} item - Molecule data object
 * @param {Object} config - Grid configuration
 * @returns {string} HTML string for the cell
 */
export function buildCellHtml(item, config) {
    const tooltipParts = [];
    if (item.tooltip) {
        for (const [key, value] of Object.entries(item.tooltip)) {
            if (value) tooltipParts.push(`${key}: ${value}`);
        }
    }
    const tooltipAttr = tooltipParts.length > 0
        ? `title="${escapeHtml(tooltipParts.join('\n'))}"`
        : '';

    const titleDisplay = item.title
        ? `<div class="molgrid-title">${escapeHtml(item.title)}</div>`
        : '';

    const checkboxHtml = config.selection_enabled
        ? `<input type="checkbox" class="molgrid-checkbox" data-index="${item.index}">`
        : '';

    // Info button
    let infoHtml = '';
    if (config.info_enabled) {
        let infoRows = `<div class="molgrid-info-tooltip-row"><span class="molgrid-info-tooltip-label">Index:</span><span class="molgrid-info-tooltip-value">${item.index}</span></div>`;
        if (item.mol_title) {
            infoRows += `<div class="molgrid-info-tooltip-row"><span class="molgrid-info-tooltip-label">Title:</span><span class="molgrid-info-tooltip-value">${escapeHtml(item.mol_title)}</span></div>`;
        }
        if (item.info_fields) {
            for (const [field, value] of Object.entries(item.info_fields)) {
                if (value !== null && value !== undefined) {
                    infoRows += `<div class="molgrid-info-tooltip-row"><span class="molgrid-info-tooltip-label">${escapeHtml(field)}:</span><span class="molgrid-info-tooltip-value">${escapeHtml(String(value))}</span></div>`;
                }
            }
        }
        infoHtml = `
            <button class="molgrid-info-btn" type="button">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="16" x2="12" y2="12"></line>
                    <line x1="12" y1="8" x2="12.01" y2="8"></line>
                </svg>
                <div class="molgrid-info-tooltip">${infoRows}</div>
            </button>`;
    }

    // Hidden spans for List.js
    const searchFieldsHtml = item.search_fields
        ? Object.entries(item.search_fields).map(([field, value]) =>
            `<span class="${escapeHtml(field)}" style="display:none;">${escapeHtml(String(value ?? ''))}</span>`
          ).join('\n')
        : '';

    const clusterSpan = item.cluster !== undefined
        ? `<span class="cluster" style="display:none;">${escapeHtml(item.cluster)}</span>`
        : '';

    const clusterAttr = item.cluster !== undefined
        ? `data-cluster="${escapeHtml(item.cluster)}"`
        : '';

    return `
        <li class="molgrid-cell" data-index="${item.index}" data-smiles="${escapeHtml(item.smiles)}" ${clusterAttr} ${tooltipAttr}>
            ${checkboxHtml}
            ${infoHtml}
            <div class="molgrid-image">${item.img}</div>
            ${titleDisplay}
            <span class="title" style="display:none;">${escapeHtml(item.title ?? '')}</span>
            <span class="index" style="display:none;">${item.index}</span>
            <span class="smiles" style="display:none;">${escapeHtml(item.smiles)}</span>
            ${clusterSpan}
            ${searchFieldsHtml}
        </li>`;
}

/**
 * Build cluster dropdown HTML.
 * @param {Array} data - Grid data array
 * @param {Object} config - Grid configuration
 * @returns {string} HTML string for cluster row
 */
export function buildClusterRowHtml(data, config) {
    if (!config.cluster_enabled) return '';

    // Build cluster map: {label: [indices]}
    const clusterMap = {};
    for (const item of data) {
        const label = item.cluster || 'Uncategorized';
        if (!clusterMap[label]) clusterMap[label] = [];
        clusterMap[label].push(item.index);
    }

    const clusterLabels = Object.keys(clusterMap).sort();

    const clusterItemsHtml = clusterLabels.map(label => {
        const countHtml = config.cluster_counts
            ? `<span class="molgrid-cluster-count">(${clusterMap[label].length})</span>`
            : '';
        return `
            <div class="molgrid-cluster-item" data-cluster="${escapeHtml(label)}">
                <span class="molgrid-cluster-label">${escapeHtml(label)}</span>
                ${countHtml}
            </div>`;
    }).join('');

    return `
        <div class="molgrid-cluster-row">
            <button class="molgrid-cluster-btn" type="button">
                Cluster
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="6 9 12 15 18 9"></polyline>
                </svg>
            </button>
            <div class="molgrid-cluster-dropdown">
                <div class="molgrid-cluster-search">
                    <input type="text" placeholder="Search clusters..." class="molgrid-cluster-search-input">
                </div>
                <div class="molgrid-cluster-list">
                    ${clusterItemsHtml}
                </div>
            </div>
            <div class="molgrid-cluster-pills"></div>
        </div>`;
}

/**
 * Build the complete grid HTML document.
 * @param {Array} data - Grid data array
 * @param {Object} config - Grid configuration
 * @param {string} css - CSS styles
 * @param {string} listJs - List.js library code
 * @param {string} gridId - Unique grid identifier
 * @returns {string} Complete HTML document
 */
export function buildGridHtml(data, config, css, listJs, gridId) {
    const itemsHtml = data.map(item => buildCellHtml(item, config)).join('');
    const clusterRowHtml = buildClusterRowHtml(data, config);
    const searchFieldsJs = JSON.stringify(config.search_fields || []);

    return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>${css}</style>
</head>
<body>
    <div id="${gridId}" class="molgrid-container">
        ${clusterRowHtml}
        <div class="molgrid-toolbar">
            <div class="molgrid-search">
                <input type="text" class="molgrid-search-input search" placeholder="Search...">
                <label class="molgrid-search-mode">
                    <span class="molgrid-search-mode-text molgrid-search-mode-active">Properties</span>
                    <input type="checkbox" class="molgrid-search-toggle">
                    <span class="molgrid-search-mode-text">SMARTS</span>
                </label>
            </div>
            <div class="molgrid-pagination">
                <button class="molgrid-prev" type="button">&lt; Prev</button>
                <span class="molgrid-showing">
                    Showing <span class="showing-start">1</span>-<span class="showing-end">${Math.min(config.items_per_page, data.length)}</span> of <span class="showing-total">${data.length}</span>
                </span>
                <button class="molgrid-next" type="button">Next &gt;</button>
            </div>
            <div class="molgrid-actions">
                <button class="molgrid-actions-btn" type="button">
                    Actions
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="6 9 12 15 18 9"></polyline>
                    </svg>
                </button>
                <div class="molgrid-actions-menu">
                    <button class="molgrid-action-item" data-action="export-csv">Export CSV</button>
                    <button class="molgrid-action-item" data-action="export-smiles">Export SMILES</button>
                    <button class="molgrid-action-item" data-action="select-all">Select All</button>
                    <button class="molgrid-action-item" data-action="deselect-all">Deselect All</button>
                </div>
            </div>
        </div>
        <ul class="list molgrid-grid">
            ${itemsHtml}
        </ul>
        <ul class="pagination"></ul>
    </div>
    <script>${listJs}</script>
    <script type="module">
        // Grid controller will be injected here
        window.MOLGRID_ID = "${gridId}";
        window.MOLGRID_CONFIG = ${JSON.stringify(config)};
        window.MOLGRID_SEARCH_FIELDS = ${searchFieldsJs};
    </script>
</body>
</html>`;
}
```

**Step 2: Verify file exists and has correct syntax**

Run: `node --check /Users/johnss51/Development/python/cnotebook/cnotebook/grid/static/templates.js`
Expected: No output (syntax OK)

**Step 3: Commit**

```bash
git add cnotebook/grid/static/templates.js
git commit -m "feat(grid): add JavaScript template functions"
```

---

## Task 4: Create JavaScript Grid Controller

**Files:**
- Create: `cnotebook/grid/static/grid-controller.js`

**Step 1: Create the grid-controller.js file**

Create `cnotebook/grid/static/grid-controller.js`:

```javascript
/**
 * Grid controller for managing List.js, filtering, pagination, and selection.
 * This runs inside the iframe and communicates with the parent widget via postMessage.
 */

/**
 * Initialize the grid controller.
 * @param {string} gridId - Unique grid identifier
 * @param {Object} config - Grid configuration
 * @param {Object} initialState - Initial state from widget model
 */
export function initGridController(gridId, config, initialState) {
    const container = document.getElementById(gridId);
    if (!container) {
        console.error('Grid container not found:', gridId);
        return;
    }

    // Initialize List.js
    const searchFields = config.search_fields || [];
    const baseValueNames = ['title', 'index', 'smiles'].concat(searchFields);
    if (config.cluster_enabled) {
        baseValueNames.push('cluster');
    }

    const options = {
        valueNames: baseValueNames,
        page: config.items_per_page,
        pagination: {
            innerWindow: 1,
            outerWindow: 1,
            left: 1,
            right: 1,
            paginationClass: 'pagination',
            item: '<li><a class="page" href="javascript:void(0)"></a></li>'
        }
    };

    const molgridList = new List(gridId, options);

    // State
    let selectedIndices = new Set(Object.keys(initialState.selection || {}).map(Number));
    let selectedClusters = new Set(initialState.selected_clusters || []);
    let searchMode = initialState.search_mode || 'properties';
    let smartsMatchIndices = null;

    // Elements
    const searchInput = container.querySelector('.molgrid-search-input');
    const searchModeToggle = container.querySelector('.molgrid-search-toggle');
    const prevBtn = container.querySelector('.molgrid-prev');
    const nextBtn = container.querySelector('.molgrid-next');

    // ========================================
    // Helper Functions
    // ========================================

    function postToParent(type, data) {
        window.parent.postMessage({ type, gridId, ...data }, '*');
    }

    function updateShowingInfo() {
        const totalItems = molgridList.matchingItems.length;
        const currentPage = molgridList.i;
        const perPage = molgridList.page;

        const start = totalItems > 0 ? currentPage : 0;
        const end = Math.min(currentPage + perPage - 1, totalItems);

        const showingStart = container.querySelector('.showing-start');
        const showingEnd = container.querySelector('.showing-end');
        const showingTotal = container.querySelector('.showing-total');

        if (showingStart) showingStart.textContent = start;
        if (showingEnd) showingEnd.textContent = end;
        if (showingTotal) showingTotal.textContent = totalItems;

        // Update button states
        const totalPages = Math.ceil(totalItems / perPage);
        const currentPageNum = Math.ceil(currentPage / perPage);

        if (prevBtn) prevBtn.disabled = currentPageNum <= 1;
        if (nextBtn) nextBtn.disabled = currentPageNum >= totalPages || totalPages <= 1;
    }

    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // ========================================
    // Selection
    // ========================================

    function updateSelectionState() {
        const selection = {};
        container.querySelectorAll('.molgrid-checkbox:checked').forEach(cb => {
            const cell = cb.closest('.molgrid-cell');
            const idx = parseInt(cell.dataset.index, 10);
            const smiles = cell.dataset.smiles;
            selection[idx] = smiles;
        });
        postToParent('MOLGRID_SELECTION', { selection });
    }

    function restoreSelection() {
        container.querySelectorAll('.molgrid-checkbox').forEach(cb => {
            const cell = cb.closest('.molgrid-cell');
            const idx = parseInt(cell.dataset.index, 10);
            cb.checked = selectedIndices.has(idx);
        });
    }

    container.addEventListener('change', (e) => {
        if (e.target.classList.contains('molgrid-checkbox')) {
            const cell = e.target.closest('.molgrid-cell');
            const idx = parseInt(cell.dataset.index, 10);
            if (e.target.checked) {
                selectedIndices.add(idx);
            } else {
                selectedIndices.delete(idx);
            }
            updateSelectionState();
        }
    });

    // ========================================
    // Pagination
    // ========================================

    function goToPage(pageNum) {
        const perPage = molgridList.page;
        const startIndex = (pageNum - 1) * perPage + 1;
        molgridList.show(startIndex, perPage);
        updateShowingInfo();
        restoreSelection();
        postToParent('MOLGRID_PAGE_CHANGE', { page: pageNum });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            const currentPage = molgridList.i;
            const perPage = molgridList.page;
            if (currentPage > 1) {
                const newStart = Math.max(1, currentPage - perPage);
                molgridList.show(newStart, perPage);
                updateShowingInfo();
                restoreSelection();
                const pageNum = Math.ceil(newStart / perPage);
                postToParent('MOLGRID_PAGE_CHANGE', { page: pageNum });
            }
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            const totalItems = molgridList.matchingItems.length;
            const currentPage = molgridList.i;
            const perPage = molgridList.page;
            if (currentPage + perPage <= totalItems) {
                const newStart = currentPage + perPage;
                molgridList.show(newStart, perPage);
                updateShowingInfo();
                restoreSelection();
                const pageNum = Math.ceil(newStart / perPage);
                postToParent('MOLGRID_PAGE_CHANGE', { page: pageNum });
            }
        });
    }

    // ========================================
    // Search
    // ========================================

    function applySmartsFilter(matchIndices) {
        smartsMatchIndices = new Set(matchIndices);
        molgridList.filter(function(item) {
            const idx = parseInt(item.values().index, 10);
            return smartsMatchIndices.has(idx);
        });
        molgridList.i = 1;
        updateShowingInfo();
        restoreSelection();
    }

    function clearSmartsFilter() {
        smartsMatchIndices = null;
        molgridList.filter();
        molgridList.i = 1;
        updateShowingInfo();
        restoreSelection();
    }

    function performSearch(query) {
        if (!query) {
            molgridList.search();
            clearSmartsFilter();
        } else if (searchMode === 'smarts') {
            molgridList.search();
            postToParent('MOLGRID_SMARTS_QUERY', { query });
        } else {
            clearSmartsFilter();
            const fieldsToSearch = ['title'].concat(searchFields);
            molgridList.search(query, fieldsToSearch);
            molgridList.i = 1;
            updateShowingInfo();
            restoreSelection();
        }
        postToParent('MOLGRID_SEARCH_CHANGE', { query, mode: searchMode });
    }

    if (searchInput) {
        const debouncedSearch = debounce((e) => {
            performSearch(e.target.value);
        }, 300);
        searchInput.addEventListener('input', debouncedSearch);

        // Restore search query
        if (initialState.search_query) {
            searchInput.value = initialState.search_query;
            performSearch(initialState.search_query);
        }
    }

    if (searchModeToggle) {
        searchModeToggle.checked = initialState.search_mode === 'smarts';
        searchModeToggle.addEventListener('change', function() {
            searchMode = this.checked ? 'smarts' : 'properties';
            // Update visual styling
            const modeTexts = container.querySelectorAll('.molgrid-search-mode-text');
            modeTexts.forEach((el, i) => {
                el.classList.toggle('molgrid-search-mode-active', i === (this.checked ? 1 : 0));
            });
            // Re-run search with new mode
            if (searchInput && searchInput.value) {
                performSearch(searchInput.value);
            }
        });
    }

    // Listen for SMARTS results from parent
    window.addEventListener('message', (event) => {
        if (event.data && event.data.gridId === gridId && event.data.type === 'MOLGRID_SMARTS_RESULTS') {
            const matches = JSON.parse(event.data.matches);
            applySmartsFilter(matches);
        }
    });

    // ========================================
    // Cluster Filtering
    // ========================================

    if (config.cluster_enabled) {
        const clusterBtn = container.querySelector('.molgrid-cluster-btn');
        const clusterDropdown = container.querySelector('.molgrid-cluster-dropdown');
        const clusterSearchInput = container.querySelector('.molgrid-cluster-search-input');
        const clusterList = container.querySelector('.molgrid-cluster-list');
        const clusterPillsContainer = container.querySelector('.molgrid-cluster-pills');

        function applyClusterFilter() {
            if (selectedClusters.size === 0) {
                molgridList.filter();
            } else {
                molgridList.filter(function(item) {
                    const clusterValue = item.values().cluster;
                    return selectedClusters.has(clusterValue);
                });
            }
            molgridList.i = 1;
            updateShowingInfo();
            restoreSelection();
            postToParent('MOLGRID_CLUSTERS_CHANGE', { clusters: Array.from(selectedClusters) });
        }

        function createPill(label) {
            const pill = document.createElement('span');
            pill.className = 'molgrid-cluster-pill';
            pill.setAttribute('data-cluster', label);
            const labelSpan = document.createElement('span');
            labelSpan.textContent = label;
            const removeBtn = document.createElement('button');
            removeBtn.className = 'molgrid-cluster-pill-remove';
            removeBtn.type = 'button';
            removeBtn.innerHTML = '&times;';
            pill.appendChild(labelSpan);
            pill.appendChild(removeBtn);

            removeBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                removeCluster(label);
            });

            return pill;
        }

        function addCluster(label) {
            if (!selectedClusters.has(label)) {
                selectedClusters.add(label);
                clusterPillsContainer.appendChild(createPill(label));
                const item = clusterList.querySelector(`.molgrid-cluster-item[data-cluster="${CSS.escape(label)}"]`);
                if (item) item.classList.add('selected');
                applyClusterFilter();
            }
        }

        function removeCluster(label) {
            selectedClusters.delete(label);
            const pill = clusterPillsContainer.querySelector(`.molgrid-cluster-pill[data-cluster="${CSS.escape(label)}"]`);
            if (pill) pill.remove();
            const item = clusterList.querySelector(`.molgrid-cluster-item[data-cluster="${CSS.escape(label)}"]`);
            if (item) item.classList.remove('selected');
            applyClusterFilter();
        }

        // Restore selected clusters
        for (const label of selectedClusters) {
            clusterPillsContainer.appendChild(createPill(label));
            const item = clusterList.querySelector(`.molgrid-cluster-item[data-cluster="${CSS.escape(label)}"]`);
            if (item) item.classList.add('selected');
        }
        if (selectedClusters.size > 0) {
            applyClusterFilter();
        }

        // Toggle dropdown
        if (clusterBtn) {
            clusterBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                clusterDropdown.classList.toggle('show');
                if (clusterDropdown.classList.contains('show') && clusterSearchInput) {
                    clusterSearchInput.focus();
                }
            });
        }

        // Close dropdown on outside click
        document.addEventListener('click', (e) => {
            if (clusterDropdown && !clusterDropdown.contains(e.target) && e.target !== clusterBtn) {
                clusterDropdown.classList.remove('show');
            }
        });

        // Filter cluster list
        if (clusterSearchInput) {
            clusterSearchInput.addEventListener('input', (e) => {
                const query = e.target.value.toLowerCase();
                clusterList.querySelectorAll('.molgrid-cluster-item').forEach(item => {
                    const label = item.querySelector('.molgrid-cluster-label').textContent.toLowerCase();
                    item.style.display = label.indexOf(query) !== -1 ? '' : 'none';
                });
            });
        }

        // Handle cluster item click
        if (clusterList) {
            clusterList.addEventListener('click', (e) => {
                const item = e.target.closest('.molgrid-cluster-item');
                if (!item) return;
                const label = item.getAttribute('data-cluster');
                if (selectedClusters.has(label)) {
                    removeCluster(label);
                } else {
                    addCluster(label);
                }
            });
        }
    }

    // ========================================
    // Actions Menu
    // ========================================

    const actionsBtn = container.querySelector('.molgrid-actions-btn');
    const actionsMenu = container.querySelector('.molgrid-actions-menu');

    if (actionsBtn && actionsMenu) {
        actionsBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            actionsMenu.classList.toggle('show');
        });

        document.addEventListener('click', () => {
            actionsMenu.classList.remove('show');
        });

        actionsMenu.addEventListener('click', (e) => {
            const action = e.target.dataset.action;
            if (action === 'select-all') {
                container.querySelectorAll('.molgrid-checkbox').forEach(cb => {
                    cb.checked = true;
                    const cell = cb.closest('.molgrid-cell');
                    selectedIndices.add(parseInt(cell.dataset.index, 10));
                });
                updateSelectionState();
            } else if (action === 'deselect-all') {
                container.querySelectorAll('.molgrid-checkbox').forEach(cb => {
                    cb.checked = false;
                });
                selectedIndices.clear();
                updateSelectionState();
            } else if (action === 'export-csv' || action === 'export-smiles') {
                postToParent('MOLGRID_EXPORT', { format: action === 'export-csv' ? 'csv' : 'smiles' });
            }
            actionsMenu.classList.remove('show');
        });
    }

    // ========================================
    // Info Button
    // ========================================

    container.addEventListener('click', (e) => {
        if (e.target.closest('.molgrid-info-btn')) {
            const btn = e.target.closest('.molgrid-info-btn');
            const tooltip = btn.querySelector('.molgrid-info-tooltip');
            if (tooltip) {
                // Toggle pinned state
                tooltip.classList.toggle('pinned');
            }
        }
    });

    // ========================================
    // Initial State
    // ========================================

    // Restore page
    if (initialState.current_page && initialState.current_page > 1) {
        goToPage(initialState.current_page);
    }

    // Restore selection checkboxes
    restoreSelection();

    // Update display
    updateShowingInfo();

    // Report height to parent for iframe sizing
    function reportHeight() {
        const height = document.body.scrollHeight;
        postToParent('MOLGRID_HEIGHT', { height });
    }
    reportHeight();
    window.addEventListener('resize', debounce(reportHeight, 100));

    // Return controller for external access
    return {
        goToPage,
        setSelection: (sel) => {
            selectedIndices = new Set(Object.keys(sel).map(Number));
            restoreSelection();
        },
        setClusters: (clusters) => {
            // Clear existing
            selectedClusters.clear();
            container.querySelectorAll('.molgrid-cluster-pill').forEach(p => p.remove());
            container.querySelectorAll('.molgrid-cluster-item.selected').forEach(i => i.classList.remove('selected'));
            // Add new
            for (const label of clusters) {
                selectedClusters.add(label);
                const pillsContainer = container.querySelector('.molgrid-cluster-pills');
                if (pillsContainer) pillsContainer.appendChild(createPill(label));
                const item = container.querySelector(`.molgrid-cluster-item[data-cluster="${CSS.escape(label)}"]`);
                if (item) item.classList.add('selected');
            }
            applyClusterFilter();
        }
    };
}
```

**Step 2: Verify file exists and has correct syntax**

Run: `node --check /Users/johnss51/Development/python/cnotebook/cnotebook/grid/static/grid-controller.js`
Expected: No output (syntax OK)

**Step 3: Commit**

```bash
git add cnotebook/grid/static/grid-controller.js
git commit -m "feat(grid): add JavaScript grid controller"
```

---

## Task 5: Rewrite widget.js for Full Rendering

**Files:**
- Modify: `cnotebook/grid/static/widget.js`

**Step 1: Rewrite widget.js**

Replace contents of `cnotebook/grid/static/widget.js`:

```javascript
import { buildGridHtml } from './templates.js';
import { initGridController } from './grid-controller.js';

function render({ model, el }) {
    const gridId = model.get("grid_id");

    // Parse data from model
    const gridData = JSON.parse(model.get("grid_data") || "[]");
    const gridConfig = JSON.parse(model.get("grid_config") || "{}");
    const cssContent = model.get("css_content") || "";
    const listJs = model.get("list_js") || "";

    // Get current state
    const initialState = {
        selection: JSON.parse(model.get("selection") || "{}"),
        selected_clusters: JSON.parse(model.get("selected_clusters") || "[]"),
        current_page: model.get("current_page") || 1,
        search_query: model.get("search_query") || "",
        search_mode: model.get("search_mode") || "properties"
    };

    // Build HTML
    const htmlContent = buildGridHtml(gridData, gridConfig, cssContent, listJs, gridId);

    // Create iframe
    const iframe = document.createElement('iframe');
    iframe.id = `molgrid-iframe-${gridId}`;
    iframe.className = 'molgrid-iframe';
    iframe.style.cssText = 'width: 100%; border: none; height: 500px; overflow: hidden;';
    iframe.srcdoc = htmlContent;

    el.appendChild(iframe);

    // Wait for iframe to load, then initialize controller
    iframe.addEventListener('load', () => {
        const iframeWindow = iframe.contentWindow;
        const iframeDocument = iframe.contentDocument;

        // Inject initial state and initialize controller
        iframeWindow.eval(`
            import('/static/grid-controller.js').then(module => {
                window.gridController = module.initGridController(
                    '${gridId}',
                    ${JSON.stringify(gridConfig)},
                    ${JSON.stringify(initialState)}
                );
            }).catch(err => {
                console.error('Failed to load grid controller:', err);
            });
        `);
    });

    // Listen for messages from iframe
    const messageHandler = (event) => {
        if (!event.data || event.data.gridId !== gridId) return;

        switch (event.data.type) {
            case 'MOLGRID_SELECTION':
                model.set('selection', JSON.stringify(event.data.selection));
                model.save_changes();
                break;
            case 'MOLGRID_CLUSTERS_CHANGE':
                model.set('selected_clusters', JSON.stringify(event.data.clusters));
                model.save_changes();
                break;
            case 'MOLGRID_PAGE_CHANGE':
                model.set('current_page', event.data.page);
                model.save_changes();
                break;
            case 'MOLGRID_SEARCH_CHANGE':
                model.set('search_query', event.data.query);
                model.set('search_mode', event.data.mode);
                model.save_changes();
                break;
            case 'MOLGRID_SMARTS_QUERY':
                model.set('smarts_query', event.data.query);
                model.save_changes();
                break;
            case 'MOLGRID_HEIGHT':
                iframe.style.height = event.data.height + 'px';
                break;
        }
    };

    window.addEventListener('message', messageHandler);

    // Listen for state changes from Python and sync to iframe
    model.on('change:selection', () => {
        const iframe = el.querySelector('iframe');
        if (iframe && iframe.contentWindow && iframe.contentWindow.gridController) {
            const selection = JSON.parse(model.get('selection') || '{}');
            iframe.contentWindow.gridController.setSelection(selection);
        }
    });

    model.on('change:selected_clusters', () => {
        const iframe = el.querySelector('iframe');
        if (iframe && iframe.contentWindow && iframe.contentWindow.gridController) {
            const clusters = JSON.parse(model.get('selected_clusters') || '[]');
            iframe.contentWindow.gridController.setClusters(clusters);
        }
    });

    model.on('change:current_page', () => {
        const iframe = el.querySelector('iframe');
        if (iframe && iframe.contentWindow && iframe.contentWindow.gridController) {
            iframe.contentWindow.gridController.goToPage(model.get('current_page'));
        }
    });

    model.on('change:smarts_matches', () => {
        const iframe = el.querySelector('iframe');
        if (iframe && iframe.contentWindow) {
            iframe.contentWindow.postMessage({
                type: 'MOLGRID_SMARTS_RESULTS',
                gridId: gridId,
                matches: model.get('smarts_matches')
            }, '*');
        }
    });

    // Cleanup on widget removal
    return () => {
        window.removeEventListener('message', messageHandler);
    };
}

export default { render };
```

**Step 2: Commit**

```bash
git add cnotebook/grid/static/widget.js
git commit -m "feat(grid): rewrite widget.js for full AnyWidget rendering"
```

---

## Task 6: Update Python MolGrid to Use New Widget

**Files:**
- Modify: `cnotebook/grid/grid.py`
- Test: `tests/test_molgrid.py`

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_widget_initialized_with_data(test_molecules):
    """Test that widget is initialized with grid data and config."""
    from cnotebook import MolGrid
    import json

    grid = MolGrid(test_molecules)

    # Check widget has data
    assert grid.widget.grid_data != "[]"
    data = json.loads(grid.widget.grid_data)
    assert len(data) == len(test_molecules)
    assert all('img' in item for item in data)
    assert all('smiles' in item for item in data)

    # Check widget has config
    assert grid.widget.grid_config != "{}"
    config = json.loads(grid.widget.grid_config)
    assert 'items_per_page' in config
    assert 'selection_enabled' in config


def test_display_returns_widget(test_molecules):
    """Test that display() returns the widget itself."""
    from cnotebook import MolGrid
    from cnotebook.grid.grid import MolGridWidget

    grid = MolGrid(test_molecules)
    result = grid.display()

    assert isinstance(result, MolGridWidget)
    assert result is grid.widget
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_widget_initialized_with_data tests/test_molgrid.py::test_display_returns_widget -v`
Expected: FAIL

**Step 3: Update MolGrid.__init__ and display()**

In `cnotebook/grid/grid.py`, update the `__init__` method (around line 872):

Replace the widget creation section with:

```python
        # Prepare data for widget
        self._data = self._prepare_data()

        # Create widget with all data and config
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

        # Observe selection changes
        self.widget.observe(self._on_selection_change, names=["selection"])

        # Observe SMARTS query changes
        self.widget.observe(self._on_smarts_query, names=["smarts_query"])
```

Update the `display()` method:

```python
def display(self):
    """Display the grid in the notebook.

    Automatically detects Jupyter vs Marimo environment.
    Returns the widget which renders the complete grid.

    :returns: MolGridWidget instance.
    """
    if _is_marimo():
        import marimo as mo
        return mo.ui.anywidget(self.widget)
    else:
        return self.widget
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py::test_widget_initialized_with_data tests/test_molgrid.py::test_display_returns_widget -v`
Expected: PASS

**Step 5: Run full test suite**

Run: `pytest tests/test_molgrid.py -v`
Expected: All tests pass (some may need adjustment)

**Step 6: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "feat(grid): update MolGrid to use full AnyWidget rendering"
```

---

## Task 7: Add State Accessor Properties

**Files:**
- Modify: `cnotebook/grid/grid.py`
- Test: `tests/test_molgrid.py`

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_state_accessor_properties(test_molecules):
    """Test that state accessor properties work correctly."""
    from cnotebook import MolGrid

    grid = MolGrid(test_molecules)

    # Test selection property
    assert grid.selected_indices == []
    grid.widget.selection = '{"0": "CCO", "2": "c1ccccc1"}'
    assert set(grid.selected_indices) == {0, 2}

    # Test selected_clusters property
    assert grid.selected_clusters == []
    grid.widget.selected_clusters = '["Cluster A", "Cluster B"]'
    assert grid.selected_clusters == ["Cluster A", "Cluster B"]

    # Test current_page property
    assert grid.current_page == 1
    grid.widget.current_page = 3
    assert grid.current_page == 3

    # Test search_query property
    assert grid.search_query == ""
    grid.widget.search_query = "test"
    assert grid.search_query == "test"

    # Test search_mode property
    assert grid.search_mode == "properties"
    grid.widget.search_mode = "smarts"
    assert grid.search_mode == "smarts"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_state_accessor_properties -v`
Expected: FAIL with AttributeError

**Step 3: Add state accessor properties to MolGrid**

Add to `MolGrid` class in `cnotebook/grid/grid.py`:

```python
@property
def selected_indices(self) -> List[int]:
    """Get list of currently selected molecule indices.

    :returns: List of selected indices.
    """
    selection = json.loads(self.widget.selection)
    return [int(idx) for idx in selection.keys()]

@property
def selected_clusters(self) -> List[str]:
    """Get list of currently selected cluster labels.

    :returns: List of cluster labels.
    """
    return json.loads(self.widget.selected_clusters)

@property
def current_page(self) -> int:
    """Get current page number (1-indexed).

    :returns: Current page number.
    """
    return self.widget.current_page

@property
def search_query(self) -> str:
    """Get current search query text.

    :returns: Search query string.
    """
    return self.widget.search_query

@property
def search_mode(self) -> str:
    """Get current search mode.

    :returns: Either "properties" or "smarts".
    """
    return self.widget.search_mode
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_state_accessor_properties -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "feat(grid): add state accessor properties to MolGrid"
```

---

## Task 8: Update Existing Tests for New Architecture

**Files:**
- Modify: `tests/test_molgrid.py`
- Modify: `tests/test_molgrid_integration.py`

**Step 1: Run existing tests to identify failures**

Run: `pytest tests/test_molgrid.py tests/test_molgrid_integration.py -v`
Note which tests fail

**Step 2: Update tests that check display() return type**

Tests that expect `HTML` object need to be updated to expect `MolGridWidget`:

```python
def test_display_returns_displayable(test_molecules):
    """Test that display returns a displayable object."""
    from cnotebook import MolGrid
    from cnotebook.grid.grid import MolGridWidget

    grid = MolGrid(test_molecules)
    result = grid.display()

    # Now returns widget instead of HTML
    assert isinstance(result, MolGridWidget)
```

**Step 3: Update tests that check HTML content**

Tests that inspect HTML content should use `to_html()` method:

```python
def test_to_html_contains_expected_elements(test_molecules):
    """Test that to_html() generates correct HTML structure."""
    from cnotebook import MolGrid

    grid = MolGrid(test_molecules)
    html = grid.to_html()

    assert 'molgrid-container' in html
    assert 'molgrid-grid' in html
    assert len(test_molecules) == html.count('molgrid-cell')
```

**Step 4: Run tests to verify all pass**

Run: `pytest tests/test_molgrid.py tests/test_molgrid_integration.py -v`
Expected: All tests pass

**Step 5: Commit**

```bash
git add tests/test_molgrid.py tests/test_molgrid_integration.py
git commit -m "test(grid): update tests for new AnyWidget architecture"
```

---

## Task 9: Manual Testing Checklist

**Files:** None (manual testing)

**Step 1: Test in Jupyter notebook**

Create a test notebook with:

```python
import pandas as pd
from cnotebook import MolGrid
from openeye import oechem

# Create test data
mols = []
for smiles in ['CCO', 'CC(=O)O', 'c1ccccc1', 'CC(=O)Nc1ccc(O)cc1']:
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    mols.append(mol)

df = pd.DataFrame({
    'mol': mols,
    'Name': ['Ethanol', 'Acetic Acid', 'Benzene', 'Acetaminophen'],
    'Cluster': ['A', 'A', 'B', 'B']
})

grid = MolGrid(mols, dataframe=df, mol_col='mol', cluster='Cluster')
grid.display()
```

**Step 2: Test state persistence**

1. Select some molecules (checkboxes)
2. Select a cluster filter
3. Navigate to page 2
4. Type a search query
5. Save the notebook
6. Close and reopen the notebook
7. Verify all state is restored

**Step 3: Document results**

Create checklist:
- [ ] Selections persist across save/reload
- [ ] Cluster filters persist across save/reload
- [ ] Current page persists across save/reload
- [ ] Search query persists across save/reload
- [ ] Search mode persists across save/reload
- [ ] SMARTS search still works
- [ ] Export functions still work
- [ ] Info tooltips still work

**Step 4: Commit any fixes**

If issues found, fix and commit individually.

---

## Summary

This plan implements MolGrid state persistence through:

1. **Tasks 1-2**: Python-side changes (new traitlets, config builder)
2. **Tasks 3-4**: JavaScript infrastructure (templates, controller)
3. **Task 5**: Widget.js rewrite for full rendering
4. **Tasks 6-7**: Integration (MolGrid updates, accessor properties)
5. **Tasks 8-9**: Testing and validation

Each task includes TDD steps with specific test code and implementation code. Commits are granular and focused.
