"""The home page's 49-molecule DataFrame in marimo's table UI, with OpenEye molecules (docs/index.rst)."""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full")


@app.cell
def _():
    import importlib.util
    from pathlib import Path

    import cnotebook  # noqa: F401  (registers the molecule formatters)

    # The frame comes from scripts/doc_examples/openeye/index.py, so this table and the
    # home page's Jupyter table show the same molecules. marimo does not put the
    # repository on sys.path, so the module is loaded by its path.
    _path = Path(__file__).resolve().parent.parent / "openeye" / "index.py"
    _spec = importlib.util.spec_from_file_location("doc_examples_openeye_index", _path)
    index = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(index)
    return (index,)


@app.cell
def _(index):
    # Molecule, Name and MolWt columns; the Molecule column holds OpenEye molecules
    df = index.molecule_frame()

    # Displayed as the cell's last expression, so cnotebook's formatter builds the table.
    df  # noqa: B018
    return  # noqa: PLR1711


if __name__ == "__main__":
    app.run()
