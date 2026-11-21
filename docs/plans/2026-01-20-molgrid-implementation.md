# MolGrid Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add interactive molecule grid functionality with pagination, sorting, text/SMARTS search, and selection to cnotebook.

**Architecture:** AnyWidget-based widget displays an iframe containing a Jinja2-rendered HTML grid. List.js handles client-side pagination/sorting/text-search. SMARTS search triggers Python callbacks via traitlet sync, re-rendering molecules with OpenEye highlighting.

**Tech Stack:** Python, OpenEye Toolkits, AnyWidget, Jinja2, List.js, HTML/CSS/JavaScript

---

## Task 1: Add Dependencies

**Files:**
- Modify: `pyproject.toml`

**Step 1: Add anywidget and jinja2 dependencies**

In `pyproject.toml`, add to the dependencies list:

```toml
dependencies = [
    "openeye-toolkits",
    "anywidget>=0.9.0",
    "jinja2>=3.0.0",
]
```

**Step 2: Verify dependencies install**

Run: `pip install -e .`
Expected: SUCCESS, anywidget and jinja2 installed

**Step 3: Commit**

```bash
git add pyproject.toml
git commit -m "feat(molgrid): add anywidget and jinja2 dependencies"
```

---

## Task 2: Create MolGrid Package Structure

**Files:**
- Create: `cnotebook/molgrid/__init__.py`
- Create: `cnotebook/molgrid/grid.py`
- Create: `cnotebook/molgrid/widget.py`
- Create: `cnotebook/molgrid/select.py`
- Create: `tests/test_molgrid.py`

**Step 1: Write failing test for MolGrid import**

```python
# tests/test_molgrid.py
"""Tests for MolGrid interactive molecule grid."""


def test_molgrid_import():
    """Test that MolGrid can be imported."""
    from cnotebook.molgrid import MolGrid
    assert MolGrid is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_import -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Create package structure with minimal implementation**

```python
# cnotebook/molgrid/__init__.py
"""Interactive molecule grid for Jupyter and Marimo notebooks."""

from cnotebook.molgrid.grid import MolGrid

__all__ = ["MolGrid"]
```

```python
# cnotebook/molgrid/grid.py
"""MolGrid class for displaying molecules in an interactive grid."""

from typing import Iterable, Optional, List


class MolGrid:
    """Interactive molecule grid widget.

    :param mols: Iterable of OpenEye molecule objects.
    :param title_field: Molecule field to display as title (None to hide).
    :param tooltip_fields: List of fields for tooltip display.
    :param n_items_per_page: Number of molecules per page.
    :param n_cols: Number of columns (auto-calculated if None).
    :param width: Image width in pixels.
    :param height: Image height in pixels.
    :param image_format: Image format ("svg" or "png").
    :param selection: Enable selection checkboxes.
    :param search_fields: Fields for text search.
    :param name: Grid identifier.
    """

    def __init__(
        self,
        mols: Iterable,
        *,
        title_field: Optional[str] = "Title",
        tooltip_fields: Optional[List[str]] = None,
        n_items_per_page: int = 24,
        n_cols: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        image_format: Optional[str] = None,
        selection: bool = True,
        search_fields: Optional[List[str]] = None,
        name: Optional[str] = None,
    ):
        self._molecules = list(mols)
        self.title_field = title_field
        self.tooltip_fields = tooltip_fields or []
        self.n_items_per_page = n_items_per_page
        self.n_cols = n_cols
        self.width = width
        self.height = height
        self.image_format = image_format
        self.selection_enabled = selection
        self.search_fields = search_fields
        self.name = name
```

```python
# cnotebook/molgrid/widget.py
"""AnyWidget-based widget for MolGrid."""

# Placeholder for widget implementation
```

```python
# cnotebook/molgrid/select.py
"""Selection state management for MolGrid."""

# Placeholder for selection register
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_molgrid_import -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/ tests/test_molgrid.py
git commit -m "feat(molgrid): create package structure with MolGrid class"
```

---

## Task 3: Implement Molecule Data Preparation

**Files:**
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for molecule data extraction**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_stores_molecules():
    """Test that MolGrid stores molecule data."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")
    mol1.SetTitle("Ethanol")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")
    mol2.SetTitle("Ethane")

    grid = MolGrid([mol1, mol2])

    assert len(grid._molecules) == 2
    assert grid._molecules[0].GetTitle() == "Ethanol"


def test_molgrid_extracts_data():
    """Test that MolGrid extracts molecule data for display."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    mol.SetTitle("Ethanol")
    oechem.OESetSDData(mol, "MW", "46.07")

    grid = MolGrid([mol], title_field="Title", tooltip_fields=["MW"])
    data = grid._prepare_data()

    assert len(data) == 1
    assert data[0]["index"] == 0
    assert data[0]["title"] == "Ethanol"
    assert data[0]["tooltip"]["MW"] == "46.07"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_extracts_data -v`
Expected: FAIL with "AttributeError: '_prepare_data'"

**Step 3: Implement _prepare_data method**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add at top of file
from openeye import oechem

# Add method to MolGrid class
    def _prepare_data(self) -> List[dict]:
        """Prepare molecule data for template rendering.

        :returns: List of dicts with molecule data for each item.
        """
        data = []
        for idx, mol in enumerate(self._molecules):
            item = {
                "index": idx,
                "title": None,
                "tooltip": {},
                "smiles": oechem.OEMolToSmiles(mol) if mol.IsValid() else "",
            }

            # Extract title
            if self.title_field:
                if self.title_field == "Title":
                    item["title"] = mol.GetTitle() or None
                else:
                    item["title"] = oechem.OEGetSDData(mol, self.title_field) or None

            # Extract tooltip fields
            for field in self.tooltip_fields:
                if field == "Title":
                    item["tooltip"][field] = mol.GetTitle()
                else:
                    item["tooltip"][field] = oechem.OEGetSDData(mol, field)

            data.append(item)

        return data
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement molecule data extraction"
```

---

## Task 4: Implement Molecule Image Rendering

**Files:**
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for image rendering**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_renders_images():
    """Test that MolGrid renders molecule images."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol], width=150, height=100, image_format="svg")
    data = grid._prepare_data()

    assert "img" in data[0]
    assert data[0]["img"].startswith("<svg") or "data:image" in data[0]["img"]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_renders_images -v`
Expected: FAIL with KeyError or assertion

**Step 3: Implement image rendering in _prepare_data**

Modify `cnotebook/molgrid/grid.py`:

```python
# Add imports at top
from cnotebook import cnotebook_context
from cnotebook.render import oemol_to_html

# Modify __init__ to resolve context values
    def __init__(
        self,
        mols: Iterable,
        *,
        title_field: Optional[str] = "Title",
        tooltip_fields: Optional[List[str]] = None,
        n_items_per_page: int = 24,
        n_cols: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        image_format: Optional[str] = None,
        selection: bool = True,
        search_fields: Optional[List[str]] = None,
        name: Optional[str] = None,
    ):
        self._molecules = list(mols)
        self.title_field = title_field
        self.tooltip_fields = tooltip_fields or []
        self.n_items_per_page = n_items_per_page
        self.n_cols = n_cols
        self.selection_enabled = selection
        self.search_fields = search_fields
        self.name = name

        # Resolve rendering settings from context
        ctx = cnotebook_context.get()
        self.width = width if width is not None else ctx.width
        self.height = height if height is not None else ctx.height
        self.image_format = image_format if image_format is not None else ctx.image_format

# Modify _prepare_data to include images
    def _prepare_data(self) -> List[dict]:
        """Prepare molecule data for template rendering.

        :returns: List of dicts with molecule data for each item.
        """
        data = []
        ctx = cnotebook_context.get().copy()
        ctx.width = self.width
        ctx.height = self.height
        ctx.image_format = self.image_format

        for idx, mol in enumerate(self._molecules):
            item = {
                "index": idx,
                "title": None,
                "tooltip": {},
                "smiles": oechem.OEMolToSmiles(mol) if mol.IsValid() else "",
                "img": oemol_to_html(mol, ctx=ctx),
            }

            # Extract title
            if self.title_field:
                if self.title_field == "Title":
                    item["title"] = mol.GetTitle() or None
                else:
                    item["title"] = oechem.OEGetSDData(mol, self.title_field) or None

            # Extract tooltip fields
            for field in self.tooltip_fields:
                if field == "Title":
                    item["tooltip"][field] = mol.GetTitle()
                else:
                    item["tooltip"][field] = oechem.OEGetSDData(mol, field)

            data.append(item)

        return data
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement molecule image rendering"
```

---

## Task 5: Create Jinja2 Template Structure

**Files:**
- Create: `cnotebook/molgrid/templates/grid.html`
- Create: `cnotebook/molgrid/templates/js/main.js`
- Create: `cnotebook/molgrid/templates/css/styles.css`
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for HTML generation**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_generates_html():
    """Test that MolGrid generates HTML output."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")
    mol.SetTitle("Ethanol")

    grid = MolGrid([mol])
    html = grid.to_html()

    assert "<html" in html.lower()
    assert "molgrid" in html.lower()
    assert "Ethanol" in html
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_generates_html -v`
Expected: FAIL with AttributeError

**Step 3: Create templates directory and files**

```html
<!-- cnotebook/molgrid/templates/grid.html -->
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MolGrid</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/list.js/2.3.1/list.min.js"></script>
    <style>
{{ css }}
    </style>
</head>
<body>
    <div id="molgrid-{{ grid_id }}" class="molgrid-container">
        <!-- Toolbar -->
        <div class="molgrid-toolbar">
            <div class="molgrid-search">
                <input type="text" class="molgrid-search-input search" placeholder="Search...">
                <div class="molgrid-search-toggle">
                    <label class="toggle-switch">
                        <input type="checkbox" id="search-mode-{{ grid_id }}">
                        <span class="toggle-label" data-on="SMARTS" data-off="Properties"></span>
                    </label>
                </div>
            </div>
            <div class="molgrid-sort">
                <label>Sort by:</label>
                <select class="sort-select" id="sort-select-{{ grid_id }}">
                    <option value="">--</option>
                    {% if title_field %}
                    <option value="title">{{ title_field }}</option>
                    {% endif %}
                    {% for field in tooltip_fields %}
                    <option value="tooltip-{{ field }}">{{ field }}</option>
                    {% endfor %}
                </select>
                <button class="sort-order-btn" id="sort-order-{{ grid_id }}" data-order="asc">↑</button>
            </div>
            <div class="molgrid-info">
                Showing <span class="showing-start">1</span>-<span class="showing-end">{{ n_items_per_page }}</span> of <span class="total-count">{{ total_count }}</span>
            </div>
        </div>

        <!-- Grid -->
        <div class="molgrid-list list">
            {% for item in items %}
            <div class="molgrid-cell" data-index="{{ item.index }}">
                {% if selection %}
                <div class="molgrid-checkbox">
                    <input type="checkbox" data-index="{{ item.index }}">
                </div>
                {% endif %}
                <div class="molgrid-image" {% if item.tooltip %}data-tooltip="{{ item.tooltip | tojson | e }}"{% endif %}>
                    {{ item.img | safe }}
                </div>
                {% if item.title %}
                <div class="molgrid-title title">{{ item.title }}</div>
                {% endif %}
                <!-- Hidden data for search -->
                <span class="smiles" style="display:none;">{{ item.smiles }}</span>
                {% for field, value in item.tooltip.items() %}
                <span class="tooltip-{{ field }}" style="display:none;">{{ value }}</span>
                {% endfor %}
            </div>
            {% endfor %}
        </div>

        <!-- Pagination -->
        <div class="molgrid-pagination">
            <ul class="pagination"></ul>
        </div>
    </div>

    <script>
{{ js }}
    </script>
</body>
</html>
```

```css
/* cnotebook/molgrid/templates/css/styles.css */
.molgrid-container {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    max-width: 100%;
    padding: 10px;
}

.molgrid-toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 15px;
    align-items: center;
    margin-bottom: 15px;
    padding: 10px;
    background: #f5f5f5;
    border-radius: 5px;
}

.molgrid-search {
    display: flex;
    align-items: center;
    gap: 10px;
}

.molgrid-search-input {
    padding: 8px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    width: 200px;
    font-size: 14px;
}

.molgrid-search-toggle {
    display: flex;
    align-items: center;
}

.toggle-switch {
    position: relative;
    display: inline-block;
}

.toggle-switch input {
    opacity: 0;
    width: 0;
    height: 0;
}

.toggle-label {
    display: inline-block;
    padding: 6px 12px;
    background: #e0e0e0;
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
    font-weight: 500;
}

.toggle-label::before {
    content: attr(data-off);
}

.toggle-switch input:checked + .toggle-label {
    background: #4a90d9;
    color: white;
}

.toggle-switch input:checked + .toggle-label::before {
    content: attr(data-on);
}

.molgrid-sort {
    display: flex;
    align-items: center;
    gap: 8px;
}

.molgrid-sort label {
    font-size: 14px;
    color: #666;
}

.sort-select {
    padding: 6px 10px;
    border: 1px solid #ccc;
    border-radius: 4px;
    font-size: 14px;
}

.sort-order-btn {
    padding: 6px 10px;
    border: 1px solid #ccc;
    border-radius: 4px;
    background: white;
    cursor: pointer;
    font-size: 14px;
}

.sort-order-btn:hover {
    background: #f0f0f0;
}

.molgrid-info {
    margin-left: auto;
    font-size: 14px;
    color: #666;
}

.molgrid-list {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 15px;
}

.molgrid-cell {
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 10px;
    background: white;
    position: relative;
    transition: box-shadow 0.2s;
}

.molgrid-cell:hover {
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.molgrid-checkbox {
    position: absolute;
    top: 8px;
    left: 8px;
    z-index: 1;
}

.molgrid-checkbox input {
    width: 18px;
    height: 18px;
    cursor: pointer;
}

.molgrid-image {
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100px;
    position: relative;
}

.molgrid-image img,
.molgrid-image svg {
    max-width: 100%;
    height: auto;
}

.molgrid-image[data-tooltip]:hover::after {
    content: attr(data-tooltip);
    position: absolute;
    bottom: 100%;
    left: 50%;
    transform: translateX(-50%);
    background: #333;
    color: white;
    padding: 8px 12px;
    border-radius: 4px;
    font-size: 12px;
    white-space: pre-line;
    z-index: 10;
    max-width: 250px;
}

.molgrid-title {
    text-align: center;
    font-size: 13px;
    color: #333;
    margin-top: 8px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.molgrid-pagination {
    margin-top: 20px;
    display: flex;
    justify-content: center;
}

.molgrid-pagination .pagination {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    gap: 5px;
}

.molgrid-pagination .pagination li {
    display: inline-block;
}

.molgrid-pagination .pagination li a {
    display: block;
    padding: 8px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    text-decoration: none;
    color: #333;
    cursor: pointer;
}

.molgrid-pagination .pagination li.active a {
    background: #4a90d9;
    color: white;
    border-color: #4a90d9;
}

.molgrid-pagination .pagination li a:hover {
    background: #f0f0f0;
}

.molgrid-cell.hidden {
    display: none;
}

.molgrid-loading {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    background: rgba(255,255,255,0.9);
    padding: 20px;
    border-radius: 8px;
    z-index: 100;
}
```

```javascript
// cnotebook/molgrid/templates/js/main.js
(function() {
    var gridId = '{{ grid_id }}';
    var nItemsPerPage = {{ n_items_per_page }};
    var searchFields = {{ search_fields | tojson }};

    // Initialize List.js
    var options = {
        valueNames: ['title', 'smiles'].concat(searchFields.map(function(f) { return 'tooltip-' + f; })),
        page: nItemsPerPage,
        pagination: {
            innerWindow: 2,
            outerWindow: 1,
            paginationClass: 'pagination'
        }
    };

    var molgridList = new List('molgrid-' + gridId, options);

    // Update showing info
    function updateShowingInfo() {
        var total = molgridList.matchingItems.length;
        var page = molgridList.i;
        var perPage = molgridList.page;
        var start = Math.min(page, total);
        var end = Math.min(page + perPage - 1, total);

        document.querySelector('.showing-start').textContent = total > 0 ? start : 0;
        document.querySelector('.showing-end').textContent = end;
        document.querySelector('.total-count').textContent = total;
    }

    molgridList.on('updated', updateShowingInfo);
    updateShowingInfo();

    // Sort functionality
    var sortSelect = document.getElementById('sort-select-' + gridId);
    var sortOrderBtn = document.getElementById('sort-order-' + gridId);
    var currentOrder = 'asc';

    sortSelect.addEventListener('change', function() {
        var field = this.value;
        if (field) {
            molgridList.sort(field, { order: currentOrder });
        }
    });

    sortOrderBtn.addEventListener('click', function() {
        currentOrder = currentOrder === 'asc' ? 'desc' : 'asc';
        this.textContent = currentOrder === 'asc' ? '↑' : '↓';
        var field = sortSelect.value;
        if (field) {
            molgridList.sort(field, { order: currentOrder });
        }
    });

    // Search mode toggle
    var searchModeToggle = document.getElementById('search-mode-' + gridId);
    var searchInput = document.querySelector('.molgrid-search-input');
    var debounceTimer = null;

    searchInput.addEventListener('input', function() {
        clearTimeout(debounceTimer);
        var query = this.value;
        var isSmarts = searchModeToggle.checked;

        debounceTimer = setTimeout(function() {
            if (isSmarts && query.trim()) {
                // SMARTS search - notify Python via widget
                if (window.molgridWidget) {
                    window.molgridWidget.model.set('search_query', query);
                    window.molgridWidget.model.set('search_mode', 'smarts');
                    window.molgridWidget.model.save_changes();
                }
            } else {
                // Text search - client-side via List.js
                molgridList.search(query);
            }
        }, 500);
    });

    // Selection handling
    var selectionState = {};

    document.querySelectorAll('.molgrid-checkbox input').forEach(function(checkbox) {
        checkbox.addEventListener('change', function() {
            var index = this.dataset.index;
            if (this.checked) {
                var smiles = this.closest('.molgrid-cell').querySelector('.smiles').textContent;
                selectionState[index] = smiles;
            } else {
                delete selectionState[index];
            }

            // Sync with widget
            if (window.molgridWidget) {
                window.molgridWidget.model.set('selection', JSON.stringify(selectionState));
                window.molgridWidget.model.save_changes();
            }
        });
    });

    // Expose for widget communication
    window.molgridState = {
        list: molgridList,
        selection: selectionState,
        gridId: gridId
    };
})();
```

**Step 4: Implement to_html method in grid.py**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add import at top
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
import uuid

# Add class-level template environment
_template_dir = Path(__file__).parent / "templates"
_env = Environment(loader=FileSystemLoader(_template_dir), autoescape=False)

# Add method to MolGrid class
    def to_html(self) -> str:
        """Generate HTML for the grid.

        :returns: Complete HTML document as string.
        """
        if self.name is None:
            self.name = f"molgrid-{uuid.uuid4().hex[:8]}"

        data = self._prepare_data()

        # Load CSS and JS
        css_path = _template_dir / "css" / "styles.css"
        js_path = _template_dir / "js" / "main.js"

        css = css_path.read_text() if css_path.exists() else ""
        js_template = _env.from_string(js_path.read_text()) if js_path.exists() else ""

        # Determine search fields
        search_fields = self.search_fields or []
        if not search_fields and self.title_field:
            search_fields = [self.title_field]
        search_fields.extend(self.tooltip_fields)

        # Render JS with variables
        js = js_template.render(
            grid_id=self.name,
            n_items_per_page=self.n_items_per_page,
            search_fields=search_fields,
        ) if js_template else ""

        # Render main template
        template = _env.get_template("grid.html")
        html = template.render(
            grid_id=self.name,
            items=data,
            title_field=self.title_field,
            tooltip_fields=self.tooltip_fields,
            n_items_per_page=self.n_items_per_page,
            total_count=len(data),
            selection=self.selection_enabled,
            css=css,
            js=js,
        )

        return html
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add cnotebook/molgrid/templates/ cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): add Jinja2 templates and HTML generation"
```

---

## Task 6: Implement MolGridWidget with AnyWidget

**Files:**
- Modify: `cnotebook/molgrid/widget.py`
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for widget creation**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_creates_widget():
    """Test that MolGrid creates an AnyWidget."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])

    assert grid.widget is not None
    assert hasattr(grid.widget, 'grid_id')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_creates_widget -v`
Expected: FAIL with AttributeError

**Step 3: Implement MolGridWidget**

```python
# cnotebook/molgrid/widget.py
"""AnyWidget-based widget for MolGrid communication."""

import anywidget
import traitlets


class MolGridWidget(anywidget.AnyWidget):
    """Widget for bidirectional communication between Python and JavaScript.

    :param grid_id: Unique identifier for this grid.
    """

    # Widget identity
    grid_id = traitlets.Unicode("").tag(sync=True)

    # Selection state - JSON dict {index: smiles}
    selection = traitlets.Unicode("{}").tag(sync=True)

    # Search state
    search_query = traitlets.Unicode("").tag(sync=True)
    search_mode = traitlets.Unicode("properties").tag(sync=True)
    search_results = traitlets.Unicode("{}").tag(sync=True)

    # Filtering
    filter_mask = traitlets.List([]).tag(sync=True)

    # Loading indicator
    is_searching = traitlets.Bool(False).tag(sync=True)

    # ESM module for JavaScript side (minimal - just model sync)
    _esm = """
    export function render({ model, el }) {
        window.molgridWidget = { model: model };

        // Listen for search results from Python
        model.on('change:search_results', () => {
            const results = JSON.parse(model.get('search_results'));
            if (window.molgridState && results.matches) {
                // Update images with highlighted versions
                Object.entries(results.matches).forEach(([idx, data]) => {
                    const cell = document.querySelector(`.molgrid-cell[data-index="${idx}"] .molgrid-image`);
                    if (cell && data.img) {
                        cell.innerHTML = data.img;
                    }
                });
                // Filter to show only matches
                if (window.molgridState.list) {
                    window.molgridState.list.filter(item => {
                        return results.matches.hasOwnProperty(item.values().index);
                    });
                }
            }
        });

        // Listen for filter mask changes
        model.on('change:filter_mask', () => {
            const mask = model.get('filter_mask');
            if (window.molgridState && window.molgridState.list && mask.length > 0) {
                window.molgridState.list.filter(item => {
                    const idx = parseInt(item.values().index);
                    return mask[idx] === true;
                });
            }
        });
    }
    """

    _css = ""
```

**Step 4: Add widget to MolGrid class**

Modify `cnotebook/molgrid/grid.py` `__init__`:

```python
# Add import at top
from cnotebook.molgrid.widget import MolGridWidget

# Add to end of __init__
        # Create widget
        if self.name is None:
            self.name = f"molgrid-{uuid.uuid4().hex[:8]}"
        self.widget = MolGridWidget(grid_id=self.name)

        # Observe search changes
        self.widget.observe(self._on_search_change, names=['search_query', 'search_mode'])
```

Add search handler method:

```python
    def _on_search_change(self, change):
        """Handle search query changes from JavaScript."""
        if self.widget.search_mode == "smarts" and self.widget.search_query.strip():
            self.widget.is_searching = True
            try:
                results = self._process_smarts_search(self.widget.search_query)
                self.widget.search_results = str(results)
            finally:
                self.widget.is_searching = False
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add cnotebook/molgrid/widget.py cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement MolGridWidget with AnyWidget"
```

---

## Task 7: Implement SMARTS Search with Highlighting

**Files:**
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for SMARTS search**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_smarts_search():
    """Test that MolGrid performs SMARTS search with highlighting."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")  # Has OH
    mol1.SetTitle("Ethanol")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")  # No OH
    mol2.SetTitle("Ethane")

    grid = MolGrid([mol1, mol2])
    results = grid._process_smarts_search("[OH]")

    assert "matches" in results
    assert len(results["matches"]) == 1
    assert 0 in results["matches"]  # Ethanol matches
    assert "img" in results["matches"][0]


def test_molgrid_invalid_smarts():
    """Test that MolGrid handles invalid SMARTS gracefully."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])
    results = grid._process_smarts_search("invalid[[[smarts")

    assert "error" in results
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_smarts_search -v`
Expected: FAIL with AttributeError

**Step 3: Implement _process_smarts_search**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add imports at top
from openeye import oedepict
from cnotebook.helpers import create_structure_highlighter

# Add method to MolGrid class
    def _render_molecule_with_highlight(self, mol, smarts_pattern: str) -> str:
        """Render molecule with SMARTS match highlighted.

        :param mol: OpenEye molecule object.
        :param smarts_pattern: SMARTS pattern to highlight.
        :returns: HTML string with highlighted molecule image.
        """
        ctx = cnotebook_context.get().copy()
        ctx.width = self.width
        ctx.height = self.height
        ctx.image_format = self.image_format

        if smarts_pattern:
            highlighter = create_structure_highlighter(
                query=smarts_pattern,
                color=oechem.OEBlueTint,
                style=oedepict.OEHighlightStyle_BallAndStick,
            )
            ctx.add_callback(highlighter)

        return oemol_to_html(mol, ctx=ctx)

    def _process_smarts_search(self, pattern: str) -> dict:
        """Process SMARTS search and return results with highlighted SVGs.

        :param pattern: SMARTS pattern to search for.
        :returns: Dict with matches and highlighted images, or error.
        """
        ss = oechem.OESubSearch(pattern)
        if not ss.IsValid():
            return {"error": f"Invalid SMARTS pattern: {pattern}"}

        results = {"matches": {}, "count": 0}

        for idx, mol in enumerate(self._molecules):
            if not mol.IsValid():
                continue

            oechem.OEPrepareSearch(mol, ss)
            if ss.SingleMatch(mol):
                results["matches"][idx] = {
                    "matched": True,
                    "img": self._render_molecule_with_highlight(mol, pattern),
                }

        results["count"] = len(results["matches"])
        return results
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement SMARTS search with highlighting"
```

---

## Task 8: Implement SelectionRegister

**Files:**
- Modify: `cnotebook/molgrid/select.py`
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for selection**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_selection():
    """Test that MolGrid tracks selection state."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")

    grid = MolGrid([mol1, mol2], name="test-grid")

    # Simulate selection via widget
    grid.widget.selection = '{"0": "CCO"}'

    selection = grid.get_selection()
    assert len(selection) == 1

    indices = grid.get_selection_indices()
    assert indices == [0]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_selection -v`
Expected: FAIL with AttributeError

**Step 3: Implement SelectionRegister**

```python
# cnotebook/molgrid/select.py
"""Selection state management for MolGrid instances."""

import ast
from typing import Dict, List, Optional


class SelectionRegister:
    """Singleton registry for tracking grid selections.

    Maintains selection state for multiple grid instances.
    """

    SELECTIONS: Dict[str, Dict[int, str]] = {}
    _current_grid: Optional[str] = None

    @classmethod
    def _init_grid(cls, grid_id: str):
        """Initialize selection tracking for a grid.

        :param grid_id: Unique grid identifier.
        """
        if grid_id not in cls.SELECTIONS:
            cls.SELECTIONS[grid_id] = {}
        cls._current_grid = grid_id

    @classmethod
    def selection_updated(cls, grid_id: str, change: dict):
        """Handle selection change from widget.

        :param grid_id: Grid identifier.
        :param change: Traitlet change dict with 'new' key.
        """
        cls._init_grid(grid_id)
        try:
            selection = ast.literal_eval(change["new"])
            cls.SELECTIONS[grid_id] = {int(k): v for k, v in selection.items()}
        except (ValueError, SyntaxError):
            pass

    @classmethod
    def get_selection(cls, grid_id: Optional[str] = None) -> Dict[int, str]:
        """Get selection for a grid.

        :param grid_id: Grid identifier (uses current if None).
        :returns: Dict mapping index to SMILES.
        """
        gid = grid_id or cls._current_grid
        if gid is None:
            return {}
        return cls.SELECTIONS.get(gid, {})

    @classmethod
    def list_grids(cls) -> List[str]:
        """List all registered grid IDs.

        :returns: List of grid identifiers.
        """
        return list(cls.SELECTIONS.keys())


register = SelectionRegister()
```

**Step 4: Add selection methods to MolGrid**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add import
from cnotebook.molgrid.select import register
from functools import partial
import ast

# Modify __init__ to register selection observer
        # Register selection tracking
        register._init_grid(self.name)
        selection_handler = partial(register.selection_updated, self.name)
        self.widget.observe(selection_handler, names=["selection"])

# Add selection methods
    def get_selection(self) -> List:
        """Get list of selected molecules.

        :returns: List of selected OEMol objects.
        """
        selection = register.get_selection(self.name)
        return [self._molecules[idx] for idx in sorted(selection.keys())]

    def get_selection_indices(self) -> List[int]:
        """Get indices of selected molecules.

        :returns: List of selected indices.
        """
        return sorted(register.get_selection(self.name).keys())
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add cnotebook/molgrid/select.py cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement SelectionRegister for tracking selections"
```

---

## Task 9: Implement display() Method with Environment Detection

**Files:**
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for display method**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_display_returns_html():
    """Test that display() returns displayable output."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])
    result = grid.display()

    # Should return something displayable
    assert result is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_display_returns_html -v`
Expected: FAIL with AttributeError

**Step 3: Implement display method**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add imports
import sys
from html import escape

# Add helper function
def _is_marimo() -> bool:
    """Check if running in marimo environment."""
    return "marimo" in sys.modules

# Add to MolGrid class
    def display(self):
        """Display the grid in the notebook.

        Automatically detects Jupyter vs Marimo environment.

        :returns: Displayable widget/HTML object.
        """
        html_content = self.to_html()

        # Create iframe wrapper
        iframe_html = f'''<iframe
            class="molgrid-iframe"
            style="width: 100%; min-height: 500px; border: none;"
            srcdoc="{escape(html_content)}"
        ></iframe>'''

        if _is_marimo():
            import marimo as mo
            return mo.vstack([self.widget, mo.Html(iframe_html)])
        else:
            from IPython.display import display, HTML
            display(self.widget)
            return HTML(iframe_html)

    def get_marimo_selection(self):
        """Get marimo reactive state for selection.

        Only available in marimo environment.

        :returns: State getter function.
        :raises RuntimeError: If not in marimo environment.
        """
        if not _is_marimo():
            raise RuntimeError("This method is only available in a marimo notebook.")

        import marimo as mo

        get_state, set_state = mo.state([])

        def _on_change(change):
            try:
                sel = ast.literal_eval(change["new"])
                set_state(list(sel.keys()))
            except (ValueError, SyntaxError):
                pass

        if not getattr(self.widget, "_marimo_hooked", False):
            self.widget.observe(_on_change, names=["selection"])
            self.widget._marimo_hooked = True

        return get_state
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement display() with Jupyter/Marimo detection"
```

---

## Task 10: Implement filter() and filter_by_index()

**Files:**
- Modify: `cnotebook/molgrid/grid.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for filtering**

```python
# tests/test_molgrid.py - add this test
def test_molgrid_filter():
    """Test that MolGrid can filter by mask."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")

    mol3 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol3, "C")

    grid = MolGrid([mol1, mol2, mol3])
    grid.filter([True, False, True])

    assert grid.widget.filter_mask == [True, False, True]


def test_molgrid_filter_by_index():
    """Test that MolGrid can filter by indices."""
    from openeye import oechem
    from cnotebook.molgrid import MolGrid

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")

    mol3 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol3, "C")

    grid = MolGrid([mol1, mol2, mol3])
    grid.filter_by_index([0, 2])

    assert grid.widget.filter_mask == [True, False, True]
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_filter -v`
Expected: FAIL with AttributeError

**Step 3: Implement filter methods**

Add to `cnotebook/molgrid/grid.py`:

```python
# Add to MolGrid class
    def filter(self, mask: List[bool]):
        """Filter the grid using a boolean mask.

        :param mask: Boolean list, True to show, False to hide.
        """
        self.widget.filter_mask = list(mask)

    def filter_by_index(self, indices: List[int]):
        """Filter the grid to show only specified indices.

        :param indices: List of indices to show.
        """
        indices_set = set(indices)
        mask = [i in indices_set for i in range(len(self._molecules))]
        self.filter(mask)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/grid.py tests/test_molgrid.py
git commit -m "feat(molgrid): implement filter() and filter_by_index()"
```

---

## Task 11: Add Public molgrid() Function

**Files:**
- Modify: `cnotebook/molgrid/__init__.py`
- Modify: `cnotebook/__init__.py`
- Modify: `tests/test_molgrid.py`

**Step 1: Write failing test for public function**

```python
# tests/test_molgrid.py - add this test
def test_cnotebook_molgrid_function():
    """Test that cnotebook.molgrid() function works."""
    import cnotebook
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = cnotebook.molgrid([mol])

    assert grid is not None
    assert hasattr(grid, 'display')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_cnotebook_molgrid_function -v`
Expected: FAIL with AttributeError

**Step 3: Add molgrid function and export**

```python
# cnotebook/molgrid/__init__.py
"""Interactive molecule grid for Jupyter and Marimo notebooks."""

from cnotebook.molgrid.grid import MolGrid
from typing import Iterable, Optional, List


def molgrid(
    mols: Iterable,
    *,
    title_field: Optional[str] = "Title",
    tooltip_fields: Optional[List[str]] = None,
    n_items_per_page: int = 24,
    n_cols: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    image_format: Optional[str] = None,
    selection: bool = True,
    search_fields: Optional[List[str]] = None,
    name: Optional[str] = None,
) -> MolGrid:
    """Create an interactive molecule grid.

    :param mols: Iterable of OpenEye molecule objects.
    :param title_field: Molecule field for title (None to hide).
    :param tooltip_fields: List of fields for tooltip.
    :param n_items_per_page: Molecules per page.
    :param n_cols: Number of columns (auto if None).
    :param width: Image width in pixels.
    :param height: Image height in pixels.
    :param image_format: "svg" or "png".
    :param selection: Enable selection checkboxes.
    :param search_fields: Fields for text search.
    :param name: Grid identifier.
    :returns: MolGrid instance.
    """
    return MolGrid(
        mols,
        title_field=title_field,
        tooltip_fields=tooltip_fields,
        n_items_per_page=n_items_per_page,
        n_cols=n_cols,
        width=width,
        height=height,
        image_format=image_format,
        selection=selection,
        search_fields=search_fields,
        name=name,
    )


__all__ = ["MolGrid", "molgrid"]
```

Modify `cnotebook/__init__.py` to add export:

```python
# Add near the top with other imports
try:
    from cnotebook.molgrid import molgrid, MolGrid
    _molgrid_available = True
except ImportError:
    _molgrid_available = False

# Add to __all__ if it exists, or create it
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/molgrid/__init__.py cnotebook/__init__.py tests/test_molgrid.py
git commit -m "feat(molgrid): add public molgrid() function"
```

---

## Task 12: Add Pandas DataFrame/Series Accessors

**Files:**
- Modify: `cnotebook/pandas_ext.py`
- Create: `tests/test_molgrid_pandas.py`

**Step 1: Write failing test for Series accessor**

```python
# tests/test_molgrid_pandas.py
"""Tests for MolGrid pandas integration."""

import pytest

pytest.importorskip("pandas")
pytest.importorskip("oepandas")


def test_series_molgrid():
    """Test that Series.chem.molgrid() works."""
    import pandas as pd
    from openeye import oechem
    import oepandas as oepd
    import cnotebook

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")
    mol1.SetTitle("Ethanol")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")
    mol2.SetTitle("Ethane")

    df = pd.DataFrame({"mol": [mol1, mol2], "MW": [46.07, 30.07]})
    df["mol"] = df["mol"].astype(oepd.MoleculeDtype())

    grid = df["mol"].chem.molgrid()

    assert grid is not None
    assert len(grid._molecules) == 2


def test_dataframe_molgrid():
    """Test that DataFrame.chem.molgrid() works."""
    import pandas as pd
    from openeye import oechem
    import oepandas as oepd
    import cnotebook

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")
    mol1.SetTitle("Ethanol")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")
    mol2.SetTitle("Ethane")

    df = pd.DataFrame({"mol": [mol1, mol2], "Name": ["Ethanol", "Ethane"], "MW": [46.07, 30.07]})
    df["mol"] = df["mol"].astype(oepd.MoleculeDtype())

    grid = df.chem.molgrid(mol_col="mol", title_field="Name", tooltip_fields=["MW"])

    assert grid is not None
    data = grid._prepare_data()
    assert data[0]["title"] == "Ethanol"
    assert data[0]["tooltip"]["MW"] == 46.07
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid_pandas.py -v`
Expected: FAIL with AttributeError

**Step 3: Add accessor methods to pandas_ext.py**

Add to `cnotebook/pandas_ext.py`:

```python
# Add these functions after existing accessor extensions

def _series_molgrid(
    self,
    title_field: str = "Title",
    tooltip_fields: list = None,
    **kwargs
):
    """Display molecules in an interactive grid.

    :param title_field: Field for title (molecule property or DataFrame column).
    :param tooltip_fields: Fields for tooltip.
    :param kwargs: Additional arguments passed to MolGrid.
    :returns: MolGrid instance.
    """
    from cnotebook.molgrid import MolGrid

    series = self._obj
    mols = list(series)

    # Check if series is part of a DataFrame
    df = None
    if hasattr(series, '_cacher') and series._cacher is not None:
        # Series was sliced from DataFrame
        try:
            df = series._cacher[1]()
        except (TypeError, KeyError):
            pass

    # If we have a DataFrame, extract column data for tooltips
    dataframe = None
    if df is not None:
        dataframe = df

    return MolGrid(
        mols,
        dataframe=dataframe,
        mol_col=series.name,
        title_field=title_field,
        tooltip_fields=tooltip_fields,
        **kwargs
    )


def _dataframe_molgrid(
    self,
    mol_col: str,
    title_field: str = "Title",
    tooltip_fields: list = None,
    **kwargs
):
    """Display molecules from a column in an interactive grid.

    :param mol_col: Column containing molecules.
    :param title_field: Column for title display.
    :param tooltip_fields: Columns for tooltip.
    :param kwargs: Additional arguments passed to MolGrid.
    :returns: MolGrid instance.
    """
    from cnotebook.molgrid import MolGrid

    df = self._obj
    mols = list(df[mol_col])

    return MolGrid(
        mols,
        dataframe=df,
        mol_col=mol_col,
        title_field=title_field,
        tooltip_fields=tooltip_fields,
        **kwargs
    )


# Attach to accessors (add after existing accessor method attachments)
if _oepandas_available:
    from oepandas.series import SeriesChemAccessor
    SeriesChemAccessor.molgrid = _series_molgrid

    # Check if DataFrame accessor exists
    try:
        from oepandas.frame import DataFrameChemAccessor
        DataFrameChemAccessor.molgrid = _dataframe_molgrid
    except ImportError:
        pass
```

**Step 4: Update MolGrid to accept dataframe parameter**

Modify `cnotebook/molgrid/grid.py` `__init__`:

```python
# Add dataframe and mol_col parameters
    def __init__(
        self,
        mols: Iterable,
        *,
        dataframe=None,  # ADD THIS
        mol_col: Optional[str] = None,  # ADD THIS
        title_field: Optional[str] = "Title",
        # ... rest of parameters
    ):
        self._molecules = list(mols)
        self._dataframe = dataframe
        self._mol_col = mol_col
        # ... rest of __init__
```

Update `_prepare_data` to use DataFrame columns:

```python
    def _prepare_data(self) -> List[dict]:
        """Prepare molecule data for template rendering."""
        data = []
        ctx = cnotebook_context.get().copy()
        ctx.width = self.width
        ctx.height = self.height
        ctx.image_format = self.image_format

        for idx, mol in enumerate(self._molecules):
            item = {
                "index": idx,
                "title": None,
                "tooltip": {},
                "smiles": oechem.OEMolToSmiles(mol) if mol.IsValid() else "",
                "img": oemol_to_html(mol, ctx=ctx),
            }

            # Extract title - check DataFrame first, then molecule
            if self.title_field:
                if self._dataframe is not None and self.title_field in self._dataframe.columns:
                    item["title"] = self._dataframe.iloc[idx][self.title_field]
                elif self.title_field == "Title":
                    item["title"] = mol.GetTitle() or None
                else:
                    item["title"] = oechem.OEGetSDData(mol, self.title_field) or None

            # Extract tooltip fields - check DataFrame first, then molecule
            for field in self.tooltip_fields:
                if self._dataframe is not None and field in self._dataframe.columns:
                    item["tooltip"][field] = self._dataframe.iloc[idx][field]
                elif field == "Title":
                    item["tooltip"][field] = mol.GetTitle()
                else:
                    item["tooltip"][field] = oechem.OEGetSDData(mol, field)

            data.append(item)

        return data
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_molgrid_pandas.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add cnotebook/pandas_ext.py cnotebook/molgrid/grid.py tests/test_molgrid_pandas.py
git commit -m "feat(molgrid): add pandas Series and DataFrame accessors"
```

---

## Task 13: Add Polars DataFrame/Series Accessors

**Files:**
- Modify: `cnotebook/polars_ext.py`
- Create: `tests/test_molgrid_polars.py`

**Step 1: Write failing test for Polars accessor**

```python
# tests/test_molgrid_polars.py
"""Tests for MolGrid polars integration."""

import pytest

pytest.importorskip("polars")
pytest.importorskip("oepolars")


def test_polars_series_molgrid():
    """Test that Polars Series.chem.molgrid() works."""
    import polars as pl
    from openeye import oechem
    import oepolars as oepl
    import cnotebook

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")
    mol1.SetTitle("Ethanol")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")
    mol2.SetTitle("Ethane")

    df = pl.DataFrame({"mol": [mol1, mol2], "MW": [46.07, 30.07]})

    grid = df["mol"].chem.molgrid()

    assert grid is not None
    assert len(grid._molecules) == 2


def test_polars_dataframe_molgrid():
    """Test that Polars DataFrame.chem.molgrid() works."""
    import polars as pl
    from openeye import oechem
    import oepolars as oepl
    import cnotebook

    mol1 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol1, "CCO")

    mol2 = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol2, "CC")

    df = pl.DataFrame({
        "mol": [mol1, mol2],
        "Name": ["Ethanol", "Ethane"],
        "MW": [46.07, 30.07]
    })

    grid = df.chem.molgrid(mol_col="mol", title_field="Name", tooltip_fields=["MW"])

    assert grid is not None
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid_polars.py -v`
Expected: FAIL with AttributeError

**Step 3: Add accessor methods to polars_ext.py**

Add to `cnotebook/polars_ext.py`:

```python
# Add these functions after existing accessor extensions

def _polars_series_molgrid(
    self,
    title_field: str = "Title",
    tooltip_fields: list = None,
    **kwargs
):
    """Display molecules in an interactive grid.

    :param title_field: Field for title.
    :param tooltip_fields: Fields for tooltip.
    :param kwargs: Additional arguments passed to MolGrid.
    :returns: MolGrid instance.
    """
    from cnotebook.molgrid import MolGrid

    series = self._series
    mols = list(series.to_list())

    return MolGrid(
        mols,
        title_field=title_field,
        tooltip_fields=tooltip_fields,
        **kwargs
    )


def _polars_dataframe_molgrid(
    self,
    mol_col: str,
    title_field: str = "Title",
    tooltip_fields: list = None,
    **kwargs
):
    """Display molecules from a column in an interactive grid.

    :param mol_col: Column containing molecules.
    :param title_field: Column for title display.
    :param tooltip_fields: Columns for tooltip.
    :param kwargs: Additional arguments passed to MolGrid.
    :returns: MolGrid instance.
    """
    from cnotebook.molgrid import MolGrid
    import pandas as pd

    df = self._df
    mols = list(df[mol_col].to_list())

    # Convert to pandas for data access (Polars doesn't have iloc)
    pdf = df.to_pandas()

    return MolGrid(
        mols,
        dataframe=pdf,
        mol_col=mol_col,
        title_field=title_field,
        tooltip_fields=tooltip_fields,
        **kwargs
    )


# Attach to accessors
if _oepolars_available:
    from oepolars.namespaces.series import SeriesChemNamespace
    SeriesChemNamespace.molgrid = _polars_series_molgrid

    from oepolars.namespaces.frame import DataFrameChemNamespace
    DataFrameChemNamespace.molgrid = _polars_dataframe_molgrid
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid_polars.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/polars_ext.py tests/test_molgrid_polars.py
git commit -m "feat(molgrid): add polars Series and DataFrame accessors"
```

---

## Task 14: Integration Testing

**Files:**
- Create: `tests/test_molgrid_integration.py`

**Step 1: Write integration tests**

```python
# tests/test_molgrid_integration.py
"""Integration tests for MolGrid."""

import pytest
from openeye import oechem


def create_test_molecules():
    """Create a set of test molecules."""
    smiles_list = [
        ("CCO", "Ethanol"),
        ("CC(=O)O", "Acetic Acid"),
        ("c1ccccc1", "Benzene"),
        ("CC(=O)Nc1ccc(O)cc1", "Acetaminophen"),
        ("CC(C)Cc1ccc(C(C)C(=O)O)cc1", "Ibuprofen"),
    ]
    mols = []
    for smiles, name in smiles_list:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mol.SetTitle(name)
        oechem.OESetSDData(mol, "SMILES", smiles)
        mols.append(mol)
    return mols


def test_full_workflow():
    """Test complete MolGrid workflow."""
    from cnotebook.molgrid import MolGrid

    mols = create_test_molecules()

    # Create grid
    grid = MolGrid(
        mols,
        title_field="Title",
        tooltip_fields=["SMILES"],
        n_items_per_page=3,
        selection=True,
    )

    # Generate HTML
    html = grid.to_html()
    assert "Ethanol" in html
    assert "Benzene" in html
    assert "pagination" in html.lower()

    # Test SMARTS search
    results = grid._process_smarts_search("c1ccccc1")  # Aromatic ring
    assert results["count"] >= 3  # Benzene, Acetaminophen, Ibuprofen

    # Test filtering
    grid.filter([True, True, False, False, False])
    assert grid.widget.filter_mask == [True, True, False, False, False]


def test_smarts_highlighting_quality():
    """Test that SMARTS highlighting produces valid SVG."""
    from cnotebook.molgrid import MolGrid

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "c1ccc(O)cc1")  # Phenol

    grid = MolGrid([mol], image_format="svg")
    results = grid._process_smarts_search("[OH]")

    assert 0 in results["matches"]
    img = results["matches"][0]["img"]

    # Should be valid SVG
    assert "<svg" in img.lower() or "data:image" in img


def test_empty_grid():
    """Test MolGrid with no molecules."""
    from cnotebook.molgrid import MolGrid

    grid = MolGrid([])
    html = grid.to_html()

    assert "molgrid" in html.lower()


def test_invalid_molecules():
    """Test MolGrid handles invalid molecules gracefully."""
    from cnotebook.molgrid import MolGrid

    valid = oechem.OEGraphMol()
    oechem.OESmilesToMol(valid, "CCO")

    invalid = oechem.OEGraphMol()  # Empty/invalid

    grid = MolGrid([valid, invalid])
    html = grid.to_html()

    # Should render without crashing
    assert "molgrid" in html.lower()
```

**Step 2: Run integration tests**

Run: `pytest tests/test_molgrid_integration.py -v`
Expected: PASS

**Step 3: Commit**

```bash
git add tests/test_molgrid_integration.py
git commit -m "test(molgrid): add integration tests"
```

---

## Task 15: Final Cleanup and Documentation

**Files:**
- Modify: `cnotebook/molgrid/__init__.py`
- Modify: `cnotebook/__init__.py`

**Step 1: Ensure clean exports in __init__.py**

Verify `cnotebook/molgrid/__init__.py` has proper `__all__`:

```python
__all__ = ["MolGrid", "molgrid"]
```

**Step 2: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests PASS

**Step 3: Final commit**

```bash
git add -A
git commit -m "feat(molgrid): complete MolGrid implementation

- Interactive molecule grid with pagination, sorting, search
- SMARTS search with substructure highlighting
- Multi-selection with checkbox sync
- Jupyter and Marimo support via AnyWidget
- Pandas and Polars DataFrame/Series accessors
- Inherits rendering settings from cnotebook context"
```

---

## Summary

This implementation plan creates a full-featured interactive molecule grid with:

1. **Core MolGrid class** - Handles molecule storage, rendering, and HTML generation
2. **MolGridWidget** - AnyWidget-based bidirectional communication
3. **Jinja2 templates** - HTML/CSS/JS for the interactive grid UI
4. **List.js integration** - Client-side pagination, sorting, text search
5. **SMARTS search** - Server-side matching with OpenEye highlighting
6. **SelectionRegister** - Selection state tracking across grids
7. **Environment detection** - Automatic Jupyter vs Marimo adaptation
8. **DataFrame accessors** - `series.chem.molgrid()` and `df.chem.molgrid()` for both Pandas and Polars
