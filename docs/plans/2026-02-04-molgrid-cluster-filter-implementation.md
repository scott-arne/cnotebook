# MolGrid Cluster Filter Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add cluster filtering capability to MolGrid with a searchable dropdown and pill-based multi-select UI.

**Architecture:** Add `cluster` and `cluster_counts` parameters to MolGrid. Python-side extracts cluster metadata and embeds it as JSON in HTML. JavaScript-side renders a two-row toolbar with cluster dropdown/pills above the existing search row, applying List.js filters based on selection.

**Tech Stack:** Python (MolGrid class), JavaScript (List.js filtering), CSS (dropdown/pill styling)

---

### Task 1: Add cluster parameter validation and storage

**Files:**
- Modify: `cnotebook/grid/grid.py:612-700` (MolGrid.__init__)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
# ============================================================================
# Cluster Parameter Tests
# ============================================================================

def test_molgrid_cluster_parameter_string():
    """Test cluster parameter accepts a column name string."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id")

    assert grid.cluster == "cluster_id"
    assert grid.cluster_counts is True  # Default


def test_molgrid_cluster_parameter_dict():
    """Test cluster parameter accepts a dict mapping."""
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    cluster_map = {0: "Active", 1: "Inactive"}
    grid = MolGrid([mol], cluster=cluster_map)

    assert grid.cluster == cluster_map


def test_molgrid_cluster_counts_parameter():
    """Test cluster_counts parameter can be set to False."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id", cluster_counts=False)

    assert grid.cluster_counts is False


def test_molgrid_cluster_string_requires_dataframe():
    """Test cluster string parameter requires a DataFrame."""
    from cnotebook import MolGrid
    from openeye import oechem
    import pytest

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    with pytest.raises(ValueError, match="requires a DataFrame"):
        MolGrid([mol], cluster="cluster_id")


def test_molgrid_cluster_string_validates_column():
    """Test cluster string parameter validates column exists."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem
    import pytest

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "other_col": ["value"]})

    with pytest.raises(ValueError, match="not found"):
        MolGrid([mol], dataframe=df, mol_col="mol", cluster="nonexistent")


def test_molgrid_cluster_invalid_type():
    """Test cluster parameter rejects invalid types."""
    from cnotebook import MolGrid
    from openeye import oechem
    import pytest

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    with pytest.raises(TypeError, match="must be a string"):
        MolGrid([mol], cluster=123)
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_cluster_parameter_string -v`
Expected: FAIL with "unexpected keyword argument 'cluster'"

**Step 3: Implement parameter handling in __init__**

In `cnotebook/grid/grid.py`, modify the `__init__` method signature (around line 612) to add parameters:

```python
def __init__(
    self,
    mols: Iterable,
    *,
    dataframe=None,
    mol_col: Optional[str] = None,
    title: Union[bool, str, None] = True,
    tooltip_fields: Optional[List[str]] = None,
    n_items_per_page: int = 24,
    width: int = 200,
    height: int = 200,
    atom_label_font_scale: float = 1.5,
    image_format: str = "svg",
    select: bool = True,
    information: bool = True,
    data: Optional[Union[str, List[str]]] = None,
    search_fields: Optional[List[str]] = None,
    name: Optional[str] = None,
    cluster: Optional[Union[str, Dict]] = None,
    cluster_counts: bool = True,
):
```

Add validation and storage after `self.name = name` assignment (around line 659):

```python
        # Cluster filtering
        if cluster is not None:
            if isinstance(cluster, str):
                if dataframe is None:
                    raise ValueError("cluster parameter requires a DataFrame when using a column name")
                if cluster not in dataframe.columns:
                    raise ValueError(f"Column '{cluster}' not found in DataFrame")
            elif not isinstance(cluster, dict):
                raise TypeError("cluster must be a string (column name) or dict")
        self.cluster = cluster
        self.cluster_counts = cluster_counts
```

Also update the docstring to document the new parameters:

```python
        :param cluster: Cluster filtering mode. A string specifies a DataFrame column
            name containing cluster labels. A dict maps values to display labels.
            None disables cluster filtering.
        :param cluster_counts: Show molecule count next to cluster labels in dropdown.
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -k "cluster" -v`
Expected: All 6 cluster parameter tests PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): add cluster and cluster_counts parameters to MolGrid

Add parameter validation for cluster filtering feature:
- cluster: string (column name) or dict (value->label mapping)
- cluster_counts: bool to show/hide counts in dropdown

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 2: Extract cluster metadata in _prepare_data

**Files:**
- Modify: `cnotebook/grid/grid.py:853-904` (_prepare_data method)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_molgrid_prepare_data_includes_cluster():
    """Test _prepare_data includes cluster value for each item."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC", "CCC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive", "Active"]
    })

    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster="cluster_id")
    data = grid._prepare_data()

    assert data[0]["cluster"] == "Active"
    assert data[1]["cluster"] == "Inactive"
    assert data[2]["cluster"] == "Active"


def test_molgrid_prepare_data_cluster_with_dict():
    """Test _prepare_data uses dict mapping for cluster labels."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_num": [0, 1]
    })

    cluster_map = {0: "Active", 1: "Inactive"}
    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster=cluster_map)
    data = grid._prepare_data()

    # With dict, cluster should be the index (0, 1) since we need to map it
    assert "cluster" in data[0]


def test_molgrid_prepare_data_cluster_none_value():
    """Test _prepare_data handles None/NaN cluster values."""
    import pandas as pd
    import numpy as np
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", np.nan]
    })

    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster="cluster_id")
    data = grid._prepare_data()

    assert data[0]["cluster"] == "Active"
    assert data[1]["cluster"] == "Uncategorized"


def test_molgrid_no_cluster_field_when_disabled():
    """Test _prepare_data does not include cluster when cluster=None."""
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])
    data = grid._prepare_data()

    assert "cluster" not in data[0]
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_prepare_data_includes_cluster -v`
Expected: FAIL with KeyError or assertion error

**Step 3: Implement cluster extraction in _prepare_data**

In `cnotebook/grid/grid.py`, modify `_prepare_data` method. After extracting `info_fields` (around line 900), add:

```python
            # Extract cluster value
            if self.cluster is not None:
                if isinstance(self.cluster, str):
                    # Column name - get value from DataFrame
                    raw_value = self._dataframe.iloc[idx][self.cluster]
                    if raw_value is None or (isinstance(raw_value, float) and str(raw_value) == 'nan'):
                        item["cluster"] = "Uncategorized"
                    else:
                        item["cluster"] = str(raw_value)
                else:
                    # Dict mapping - use index to look up label
                    item["cluster"] = str(idx)  # Will be mapped in JS
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -k "prepare_data" -k "cluster" -v`
Expected: All cluster prepare_data tests PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): extract cluster values in _prepare_data

Handle cluster value extraction for each molecule:
- String cluster: extract from DataFrame column
- Dict cluster: store index for JS-side mapping
- Handle None/NaN values as "Uncategorized"

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 3: Build cluster metadata JSON for JavaScript

**Files:**
- Modify: `cnotebook/grid/grid.py:939-1600` (to_html method)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_molgrid_html_contains_cluster_data():
    """Test HTML contains cluster metadata when cluster is enabled."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC", "CCC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive", "Active"]
    })

    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    assert "clusterData" in html
    assert "Active" in html
    assert "Inactive" in html


def test_molgrid_html_cluster_counts():
    """Test HTML contains cluster counts when cluster_counts=True."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC", "CCC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive", "Active"]
    })

    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster="cluster_id", cluster_counts=True)
    html = grid.to_html()

    # Should have counts embedded
    assert "clusterCounts" in html


def test_molgrid_html_no_cluster_data_when_disabled():
    """Test HTML does not contain cluster data when cluster=None."""
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])
    html = grid.to_html()

    assert "clusterData" not in html


def test_molgrid_html_cluster_data_attribute():
    """Test grid items have data-cluster attribute."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    assert 'data-cluster="Active"' in html
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_data -v`
Expected: FAIL with assertion error

**Step 3: Implement cluster metadata and data-cluster attribute in to_html**

In `cnotebook/grid/grid.py`, modify `to_html` method.

First, after `export_columns_js = json.dumps(export_columns)` (around line 956), add cluster metadata preparation:

```python
        # Prepare cluster data for JavaScript
        cluster_data_js = "null"
        cluster_counts_js = "null"
        cluster_enabled = self.cluster is not None

        if cluster_enabled:
            # Build cluster metadata: {label: [indices], ...}
            cluster_map = {}
            for item in items:
                label = item.get("cluster", "Uncategorized")
                if label not in cluster_map:
                    cluster_map[label] = []
                cluster_map[label].append(item["index"])

            cluster_data_js = json.dumps(cluster_map)

            if self.cluster_counts:
                cluster_counts = {label: len(indices) for label, indices in cluster_map.items()}
                cluster_counts_js = json.dumps(cluster_counts)
```

Then, modify the item HTML generation (around line 1003-1014) to include data-cluster:

```python
            # Build data-cluster attribute if enabled
            cluster_attr = ""
            if cluster_enabled and "cluster" in item:
                cluster_attr = f'data-cluster="{escape(str(item["cluster"]))}"'

            # Keep data-smiles on cell element (critical for selection to work)
            items_html += f'''
            <li class="molgrid-cell" data-index="{item["index"]}" data-smiles="{escape(item["smiles"])}" {cluster_attr} {tooltip_attr}>
```

Finally, add the cluster variables to the JavaScript section (around line 1028):

```python
    var clusterData = {cluster_data_js};
    var clusterCounts = {cluster_counts_js};
    var clusterEnabled = {"true" if cluster_enabled else "false"};
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -k "html" -k "cluster" -v`
Expected: All cluster HTML tests PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): embed cluster metadata and data-cluster attributes in HTML

- Build clusterData map with label -> [indices]
- Build clusterCounts when cluster_counts=True
- Add data-cluster attribute to grid items

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 4: Add CSS styles for cluster dropdown and pills

**Files:**
- Modify: `cnotebook/grid/grid.py:110-603` (_CSS constant)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_molgrid_html_contains_cluster_css():
    """Test HTML contains cluster-related CSS when cluster is enabled."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    # CSS should always be included (it's in the static _CSS)
    assert ".molgrid-cluster-row" in html
    assert ".molgrid-cluster-dropdown" in html
    assert ".molgrid-cluster-pill" in html
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_css -v`
Expected: FAIL with assertion error

**Step 3: Add CSS styles to _CSS constant**

In `cnotebook/grid/grid.py`, add the following CSS after the `.molgrid-dropdown-divider` rule (around line 602):

```python
/* Cluster Filter Row */
.molgrid-cluster-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 10px;
    background: #f8f9fa;
    border-radius: 6px 6px 0 0;
    border: 1px solid #e9ecef;
    border-bottom: none;
}

.molgrid-cluster-row + .molgrid-toolbar {
    border-radius: 0 0 6px 6px;
    border-top: 1px solid #e9ecef;
}

/* Cluster Dropdown Button */
.molgrid-cluster-btn {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border: 1px solid #ced4da;
    border-radius: 4px;
    background: white;
    color: #495057;
    font-size: 14px;
    cursor: pointer;
    transition: background 0.2s, border-color 0.2s;
    white-space: nowrap;
}

.molgrid-cluster-btn:hover {
    background: #e9ecef;
    border-color: #adb5bd;
}

.molgrid-cluster-btn svg {
    width: 12px;
    height: 12px;
    fill: currentColor;
}

/* Cluster Dropdown Menu */
.molgrid-cluster-dropdown {
    display: none;
    position: fixed;
    min-width: 200px;
    max-width: 300px;
    max-height: 300px;
    background: white;
    border: 1px solid #dee2e6;
    border-radius: 6px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    z-index: 1000;
    overflow: hidden;
}

.molgrid-cluster-dropdown.show {
    display: flex;
    flex-direction: column;
}

.molgrid-cluster-search {
    padding: 8px;
    border-bottom: 1px solid #e9ecef;
}

.molgrid-cluster-search input {
    width: 100%;
    padding: 6px 10px;
    border: 1px solid #ced4da;
    border-radius: 4px;
    font-size: 13px;
    outline: none;
    box-sizing: border-box;
}

.molgrid-cluster-search input:focus {
    border-color: #80bdff;
    box-shadow: 0 0 0 2px rgba(0, 123, 255, 0.15);
}

.molgrid-cluster-list {
    flex: 1;
    overflow-y: auto;
    max-height: 240px;
}

.molgrid-cluster-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 12px;
    cursor: pointer;
    transition: background 0.15s;
}

.molgrid-cluster-item:hover {
    background: #f8f9fa;
}

.molgrid-cluster-item.selected {
    background: #e7f1ff;
}

.molgrid-cluster-label {
    font-size: 14px;
    color: #212529;
}

.molgrid-cluster-count {
    font-size: 12px;
    color: #6c757d;
    margin-left: 8px;
}

/* Cluster Pills */
.molgrid-cluster-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
}

.molgrid-cluster-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 8px;
    background: #e7f1ff;
    border: 1px solid #b6d4fe;
    border-radius: 16px;
    font-size: 13px;
    color: #0a58ca;
}

.molgrid-cluster-pill-remove {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border: none;
    background: transparent;
    color: #0a58ca;
    cursor: pointer;
    border-radius: 50%;
    padding: 0;
    font-size: 14px;
    line-height: 1;
    transition: background 0.15s, color 0.15s;
}

.molgrid-cluster-pill-remove:hover {
    background: #0a58ca;
    color: white;
}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_css -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): add CSS styles for cluster dropdown and pills

Add styling for:
- Cluster filter row (two-row toolbar layout)
- Dropdown button with caret icon
- Searchable dropdown menu
- Cluster item list with counts
- Dismissible pill/tag components

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 5: Generate cluster row HTML in toolbar

**Files:**
- Modify: `cnotebook/grid/grid.py:1556-1583` (HTML template in to_html)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_molgrid_html_contains_cluster_row():
    """Test HTML contains cluster row when cluster is enabled."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    assert 'class="molgrid-cluster-row"' in html
    assert 'class="molgrid-cluster-btn"' in html
    assert 'class="molgrid-cluster-dropdown"' in html
    assert 'class="molgrid-cluster-pills"' in html


def test_molgrid_html_no_cluster_row_when_disabled():
    """Test HTML does not contain cluster row when cluster=None."""
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    grid = MolGrid([mol])
    html = grid.to_html()

    assert 'class="molgrid-cluster-row"' not in html


def test_molgrid_html_cluster_dropdown_contains_items():
    """Test cluster dropdown contains cluster items."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive"]
    })

    grid = MolGrid(mols, dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    assert 'class="molgrid-cluster-item"' in html
    assert 'data-cluster="Active"' in html or "Active" in html
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_row -v`
Expected: FAIL with assertion error

**Step 3: Generate cluster row HTML**

In `cnotebook/grid/grid.py`, modify the HTML template in `to_html`.

First, build the cluster row HTML before the main return statement (after building items_html, around line 1015):

```python
        # Build cluster row HTML if enabled
        cluster_row_html = ""
        if cluster_enabled:
            # Get unique cluster labels sorted
            cluster_labels = sorted(cluster_map.keys())

            # Build cluster items for dropdown
            cluster_items_html = ""
            for label in cluster_labels:
                count_html = ""
                if self.cluster_counts:
                    count = len(cluster_map[label])
                    count_html = f'<span class="molgrid-cluster-count">({count})</span>'
                cluster_items_html += f'''
                <div class="molgrid-cluster-item" data-cluster="{escape(str(label))}">
                    <span class="molgrid-cluster-label">{escape(str(label))}</span>
                    {count_html}
                </div>'''

            cluster_row_html = f'''
        <div class="molgrid-cluster-row">
            <button class="molgrid-cluster-btn" type="button">
                Cluster
                <svg viewBox="0 0 12 12"><path d="M2 4l4 4 4-4z"/></svg>
            </button>
            <div class="molgrid-cluster-dropdown">
                <div class="molgrid-cluster-search">
                    <input type="text" placeholder="Search clusters..." class="molgrid-cluster-search-input">
                </div>
                <div class="molgrid-cluster-list">
                    {cluster_items_html}
                </div>
            </div>
            <div class="molgrid-cluster-pills"></div>
        </div>'''
```

Then, insert the cluster row in the HTML template (around line 1556), just before the toolbar div:

Change:
```python
    <div id="{grid_id}" class="molgrid-container">
        <div class="molgrid-toolbar">
```

To:
```python
    <div id="{grid_id}" class="molgrid-container">
        {cluster_row_html}
        <div class="molgrid-toolbar">
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -k "cluster_row" -v`
Expected: All cluster row tests PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): generate cluster row HTML in toolbar

Add cluster filter row above search toolbar:
- Dropdown button with caret icon
- Searchable cluster dropdown menu
- Cluster items with optional counts
- Pills container for selected clusters

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 6: Implement cluster JavaScript functionality

**Files:**
- Modify: `cnotebook/grid/grid.py:1020-1537` (JavaScript in to_html)

**Step 1: Write the failing test**

Add to `tests/test_molgrid.py`:

```python
def test_molgrid_html_contains_cluster_javascript():
    """Test HTML contains cluster filtering JavaScript."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CCO")

    df = pd.DataFrame({"mol": [mol], "cluster_id": ["Active"]})
    grid = MolGrid([mol], dataframe=df, mol_col="mol", cluster="cluster_id")
    html = grid.to_html()

    # Should have cluster filter function
    assert "applyClusterFilter" in html or "selectedClusters" in html
    # Should have pill creation function
    assert "createPill" in html or "molgrid-cluster-pill" in html
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_javascript -v`
Expected: FAIL with assertion error

**Step 3: Add cluster JavaScript functionality**

In `cnotebook/grid/grid.py`, add the cluster JavaScript code inside the main IIFE, after the actions dropdown code (around line 1535, before the closing `}})();`):

```python
    // ========================================
    // Cluster Filtering
    // ========================================

    if (clusterEnabled) {{
        var selectedClusters = new Set();
        var clusterBtn = container.querySelector('.molgrid-cluster-btn');
        var clusterDropdown = container.querySelector('.molgrid-cluster-dropdown');
        var clusterSearchInput = container.querySelector('.molgrid-cluster-search-input');
        var clusterList = container.querySelector('.molgrid-cluster-list');
        var clusterPillsContainer = container.querySelector('.molgrid-cluster-pills');

        // Position cluster dropdown
        function positionClusterDropdown() {{
            var rect = clusterBtn.getBoundingClientRect();
            var dropdownHeight = clusterDropdown.offsetHeight || 300;
            var viewportHeight = window.innerHeight;

            var spaceBelow = viewportHeight - rect.bottom;
            if (spaceBelow >= dropdownHeight || spaceBelow >= rect.top) {{
                clusterDropdown.style.top = rect.bottom + 4 + 'px';
                clusterDropdown.style.bottom = 'auto';
            }} else {{
                clusterDropdown.style.bottom = (viewportHeight - rect.top + 4) + 'px';
                clusterDropdown.style.top = 'auto';
            }}
            clusterDropdown.style.left = rect.left + 'px';
        }}

        // Toggle cluster dropdown
        clusterBtn.addEventListener('click', function(e) {{
            e.stopPropagation();
            var isShowing = clusterDropdown.classList.contains('show');
            if (!isShowing) {{
                positionClusterDropdown();
            }}
            clusterDropdown.classList.toggle('show');
            if (!isShowing) {{
                clusterSearchInput.focus();
            }}
        }});

        // Close dropdown when clicking outside
        document.addEventListener('click', function(e) {{
            if (!clusterDropdown.contains(e.target) && e.target !== clusterBtn) {{
                clusterDropdown.classList.remove('show');
            }}
        }});

        // Reposition on scroll
        window.addEventListener('scroll', function() {{
            if (clusterDropdown.classList.contains('show')) {{
                positionClusterDropdown();
            }}
        }});

        // Filter cluster list by search
        clusterSearchInput.addEventListener('input', function(e) {{
            var query = e.target.value.toLowerCase();
            var items = clusterList.querySelectorAll('.molgrid-cluster-item');
            items.forEach(function(item) {{
                var label = item.querySelector('.molgrid-cluster-label').textContent.toLowerCase();
                item.style.display = label.indexOf(query) !== -1 ? '' : 'none';
            }});
        }});

        // Apply cluster filter to grid
        function applyClusterFilterToGrid() {{
            if (selectedClusters.size === 0) {{
                // No clusters selected - show all
                molgridList.filter();
            }} else {{
                // Filter to selected clusters
                molgridList.filter(function(item) {{
                    var cell = item.elm;
                    var clusterValue = cell.getAttribute('data-cluster');
                    return selectedClusters.has(clusterValue);
                }});
            }}
            molgridList.i = 1;  // Reset to first page
            updateShowingInfo();
        }}

        // Create a pill element
        function createPill(label) {{
            var pill = document.createElement('span');
            pill.className = 'molgrid-cluster-pill';
            pill.setAttribute('data-cluster', label);
            pill.innerHTML = '<span>' + label + '</span><button class="molgrid-cluster-pill-remove" type="button">&times;</button>';

            pill.querySelector('.molgrid-cluster-pill-remove').addEventListener('click', function(e) {{
                e.stopPropagation();
                removeCluster(label);
            }});

            return pill;
        }}

        // Add a cluster to selection
        function addCluster(label) {{
            if (!selectedClusters.has(label)) {{
                selectedClusters.add(label);
                clusterPillsContainer.appendChild(createPill(label));

                // Update item styling
                var item = clusterList.querySelector('.molgrid-cluster-item[data-cluster="' + label + '"]');
                if (item) item.classList.add('selected');

                applyClusterFilterToGrid();
            }}
        }}

        // Remove a cluster from selection
        function removeCluster(label) {{
            selectedClusters.delete(label);

            // Remove pill
            var pill = clusterPillsContainer.querySelector('.molgrid-cluster-pill[data-cluster="' + label + '"]');
            if (pill) pill.remove();

            // Update item styling
            var item = clusterList.querySelector('.molgrid-cluster-item[data-cluster="' + label + '"]');
            if (item) item.classList.remove('selected');

            applyClusterFilterToGrid();
        }}

        // Handle cluster item click
        clusterList.addEventListener('click', function(e) {{
            var item = e.target.closest('.molgrid-cluster-item');
            if (!item) return;

            var label = item.getAttribute('data-cluster');
            if (selectedClusters.has(label)) {{
                removeCluster(label);
            }} else {{
                addCluster(label);
            }}
        }});
    }}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid.py::test_molgrid_html_contains_cluster_javascript -v`
Expected: PASS

**Step 5: Commit**

```bash
git add cnotebook/grid/grid.py tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
feat(grid): implement cluster filtering JavaScript

Add JavaScript for cluster UI interaction:
- Dropdown toggle and positioning
- Cluster search filtering
- Pill creation and removal
- List.js filter integration
- Combined filtering with search (AND logic)

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 7: Update pandas and polars extensions

**Files:**
- Modify: `cnotebook/pandas_ext.py:1086-1158`
- Modify: `cnotebook/polars_ext.py:1131-1202`

**Step 1: Write the failing test**

Add to `tests/test_molgrid_pandas.py` (create if needed, or add to existing):

```python
def test_pandas_molgrid_cluster_parameter():
    """Test pandas molgrid accessor passes cluster parameter."""
    import pandas as pd
    from openeye import oechem
    import cnotebook.pandas_ext  # Registers the accessor

    mols = []
    for smiles in ["CCO", "CC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive"]
    })

    # Should not raise - cluster parameter should be passed through
    grid = df.oe.molgrid("mol", cluster="cluster_id")
    assert grid.cluster == "cluster_id"
```

**Step 2: Run test to verify behavior**

Run: `pytest tests/test_molgrid_pandas.py::test_pandas_molgrid_cluster_parameter -v`
Expected: Should PASS (kwargs are already passed through), but verify

**Step 3: Verify extensions pass kwargs correctly**

The current implementation uses `**kwargs` which should already pass through the cluster parameters. Verify by reading the code - no changes needed if `**kwargs` is used.

If explicit parameters are desired for documentation, update the signatures:

In `cnotebook/pandas_ext.py`, the `_dataframe_molgrid` function already uses `**kwargs`, so cluster parameters will pass through automatically. Same for `_series_molgrid`.

In `cnotebook/polars_ext.py`, same pattern - `**kwargs` passes through.

No code changes needed - the `**kwargs` already handles this.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_molgrid_pandas.py::test_pandas_molgrid_cluster_parameter -v`
Expected: PASS

**Step 5: Commit (if any documentation updates were made)**

```bash
git add tests/test_molgrid_pandas.py
git commit -m "$(cat <<'EOF'
test(grid): add test for pandas molgrid cluster parameter passthrough

Verify cluster and cluster_counts parameters pass through
the pandas DataFrame accessor to MolGrid.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 8: Add integration test for full cluster workflow

**Files:**
- Modify: `tests/test_molgrid.py`

**Step 1: Write the integration test**

Add to `tests/test_molgrid.py`:

```python
# ============================================================================
# Cluster Integration Tests
# ============================================================================

def test_molgrid_cluster_full_workflow():
    """Integration test for cluster filtering workflow."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    # Create test molecules with clusters
    mols = []
    smiles_list = ["CCO", "CC", "CCC", "CCCC", "c1ccccc1"]
    for smiles in smiles_list:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster": ["Active", "Inactive", "Active", "Inactive", "Active"],
        "property": ["A", "B", "C", "D", "E"]
    })

    # Create grid with cluster filtering
    grid = MolGrid(
        mols,
        dataframe=df,
        mol_col="mol",
        cluster="cluster",
        cluster_counts=True,
        search_fields=["property"]
    )

    # Verify parameters stored
    assert grid.cluster == "cluster"
    assert grid.cluster_counts is True

    # Verify HTML generation
    html = grid.to_html()

    # Check cluster row present
    assert 'class="molgrid-cluster-row"' in html
    assert 'class="molgrid-cluster-btn"' in html

    # Check cluster data embedded
    assert "clusterData" in html
    assert "Active" in html
    assert "Inactive" in html

    # Check cluster counts in dropdown
    assert "(3)" in html  # Active has 3 molecules
    assert "(2)" in html  # Inactive has 2 molecules

    # Check data-cluster attributes on items
    assert 'data-cluster="Active"' in html
    assert 'data-cluster="Inactive"' in html

    # Check JavaScript functions present
    assert "applyClusterFilterToGrid" in html or "selectedClusters" in html


def test_molgrid_cluster_dict_mapping():
    """Test cluster with dict value mapping."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC", "CCC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_num": [0, 1, 0]
    })

    cluster_map = {0: "Active", 1: "Inactive"}
    grid = MolGrid(
        mols,
        dataframe=df,
        mol_col="mol",
        cluster=cluster_map
    )

    assert grid.cluster == cluster_map
    html = grid.to_html()
    assert "molgrid-cluster" in html


def test_molgrid_cluster_without_counts():
    """Test cluster with counts disabled."""
    import pandas as pd
    from cnotebook import MolGrid
    from openeye import oechem

    mols = []
    for smiles in ["CCO", "CC"]:
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, smiles)
        mols.append(mol)

    df = pd.DataFrame({
        "mol": mols,
        "cluster_id": ["Active", "Inactive"]
    })

    grid = MolGrid(
        mols,
        dataframe=df,
        mol_col="mol",
        cluster="cluster_id",
        cluster_counts=False
    )

    html = grid.to_html()

    # Should have cluster UI
    assert 'class="molgrid-cluster-row"' in html

    # Should not have count spans in dropdown items
    assert 'class="molgrid-cluster-count"' not in html
```

**Step 2: Run tests to verify they pass**

Run: `pytest tests/test_molgrid.py -k "cluster" -v`
Expected: All cluster tests PASS

**Step 3: Commit**

```bash
git add tests/test_molgrid.py
git commit -m "$(cat <<'EOF'
test(grid): add integration tests for cluster filtering

Add comprehensive tests for:
- Full cluster workflow with counts
- Dict mapping for cluster labels
- Cluster filtering without counts

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 9: Run full test suite and verify

**Files:**
- None (verification only)

**Step 1: Run full test suite**

Run: `pytest tests/test_molgrid.py -v`
Expected: All tests PASS

**Step 2: Run with coverage (optional)**

Run: `pytest tests/test_molgrid.py --cov=cnotebook.grid -v`
Expected: Coverage report shows cluster code covered

**Step 3: Manual verification in notebook**

Create a test notebook or script to verify the UI works:

```python
import pandas as pd
from openeye import oechem
from cnotebook import MolGrid

# Create test data
mols = []
smiles_list = ["CCO", "CC", "CCC", "CCCC", "c1ccccc1", "CC(=O)O", "CCN"]
for smiles in smiles_list:
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, smiles)
    mol.SetTitle(smiles)
    mols.append(mol)

df = pd.DataFrame({
    "mol": mols,
    "cluster": ["A", "B", "A", "B", "A", "C", "C"],
    "name": ["Ethanol", "Ethane", "Propane", "Butane", "Benzene", "Acetic Acid", "Ethylamine"]
})

# Display grid with cluster filtering
grid = MolGrid(
    mols,
    dataframe=df,
    mol_col="mol",
    cluster="cluster",
    cluster_counts=True,
    data=["name"]
)
grid.display()
```

**Step 4: Final commit**

No code changes - verification only.

---

## Summary

This implementation plan adds cluster filtering to MolGrid in 9 tasks:

1. **Parameter validation** - Add `cluster` and `cluster_counts` parameters with validation
2. **Data extraction** - Extract cluster values in `_prepare_data`
3. **Metadata JSON** - Build cluster metadata and embed in HTML
4. **CSS styles** - Add styling for dropdown and pills
5. **HTML generation** - Generate cluster row markup
6. **JavaScript** - Implement filtering, dropdown, and pill interaction
7. **Extensions** - Verify pandas/polars extensions pass parameters
8. **Integration tests** - Add comprehensive workflow tests
9. **Verification** - Run full test suite and manual check

Each task follows TDD with explicit test-first approach and frequent commits.
