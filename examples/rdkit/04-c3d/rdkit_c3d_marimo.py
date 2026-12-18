import marimo

__generated_with = "0.19.11"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    from cnotebook import C3D
    from pathlib import Path
    from rdkit import Chem

    EXAMPLES_DIRECTORY = Path(__file__).parent.parent.parent
    return C3D, Chem, EXAMPLES_DIRECTORY, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Interactive 3D Viewer

    ```C3D``` builds a 3D scene and displays it as a live widget. In Marimo the widget is
    wrapped in ```mo.ui.anywidget``` for you, so ```viewer.display()``` returns something the
    cell can render and the rest of the notebook can drive from Python.

    ## Table of Contents

    - [Building the Viewer](#building-the-viewer)
    - [Atom Picks](#atom-picks)
    - [Terminal Commands](#terminal-commands)
    - [Saving a Static Copy](#saving-a-static-copy)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Building the Viewer

    The scene is assembled with chained builder calls and shown with ```display()```. Once the
    widget exists the builder methods refuse to run, so everything the scene needs is set up
    before it is displayed.

    Not available with RDKit: design units are OpenEye only. The scene loads the 9Q03 binding
    site instead, which holds the protein residues and the ligand (residue ```LIG```), and adds
    the protein and the ligand as separate molecules. The ligand reaches the viewer without its
    residue name, so the selections below use ```ligand``` rather than ```resn LIG```.
    """)
    return


@app.cell
def _(Chem, EXAMPLES_DIRECTORY):
    site_path = EXAMPLES_DIRECTORY / "assets" / "9Q03_site.pdb"

    site = Chem.MolFromPDBFile(str(site_path)) if site_path.exists() else None
    if site is None:
        protein = ligand = None
    else:
        # Split the binding site into the ligand and the protein
        ligand = Chem.SplitMolByPDBResidues(site, whiteList=["LIG"])["LIG"]
        protein = Chem.DeleteSubstructs(site, ligand)
    return ligand, protein, site_path


@app.cell
def _(mo):
    # Picks arrive from the browser, so the callback writes to state and the cell that
    # reads the state re-runs on its own
    get_pick, set_pick = mo.state(None)
    return get_pick, set_pick


@app.cell
def _(C3D, ligand, mo, protein, set_pick, site_path):
    mo.stop(
        protein is None,
        mo.md(f"""
        Binding site ```{site_path.name}``` was not found, so there is nothing to show.
        The rest of this notebook needs it.
        """),
    )

    viewer = (
        C3D(width=700, height=450)
        .add_molecule(protein, name="protein")
        .add_molecule(ligand, name="ligand")
        .set_preset("sites")
        .set_ui(sidebar=True, menubar=True, console=True)
        .zoom_to("ligand")
    )

    # Register the callback before displaying; this creates the widget and freezes the
    # builder, so every builder call has to come before it
    viewer.on_pick(lambda pick: set_pick(pick))

    viewer.display()
    return (viewer,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Atom Picks

    ```on_pick``` is called with a ```PickEvent``` for every atom clicked in the viewer, and
    ```viewer.picked``` always holds the most recent one. Click an atom above.
    """)
    return


@app.cell
def _(get_pick, mo):
    _pick = get_pick()

    if _pick is None:
        mo.output.append(mo.md("*No atom picked yet. Click an atom in the viewer above.*"))
    else:
        _atom = _pick.atom
        mo.output.append(mo.md(f"""
        **Pick {_pick.seq}:** {_atom.get('resn')}{_atom.get('resi')}
        atom {_atom.get('atom')} ({_atom.get('elem')}) in chain {_atom.get('chain')}
        """))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Terminal Commands

    ```execute``` queues any GUI terminal command on the live widget and returns a handle that
    settles when the front end reports the result. It needs the viewer to be on screen, which is
    why it lives in its own cell behind a button. marimo hands the viewer's reply to Python only
    after the running cell has finished, so a cell that awaited the handle would wait until it
    timed out. The cell registers a callback instead, which stores the result in state, and the
    cell after it shows the result.
    """)
    return


@app.cell
def _(mo):
    zoom_button = mo.ui.run_button(label="Run: zoom ligand")
    zoom_button
    return (zoom_button,)


@app.cell
def _(mo):
    get_result, set_result = mo.state(None)
    return get_result, set_result


@app.cell
def _(mo, set_result, viewer, zoom_button):
    mo.stop(not zoom_button.value, mo.md("*Press the button to zoom the viewer to the ligand.*"))

    # Not awaited: the reply arrives only once this cell has finished
    viewer.execute("zoom ligand").add_done_callback(lambda handle: set_result(handle.result))
    return


@app.cell
def _(get_result, mo):
    _result = get_result()
    mo.stop(_result is None)

    # output is the terminal's lines, so join them; an indented fence inside a
    # triple-quoted mo.md would be dedented into the surrounding markdown
    _lines = "\n".join(_result.output) or "(no output)"

    mo.md(f"Command accepted: **{_result.ok}**\n\n```\n{_lines}\n```")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The camera is reported a short moment after it stops moving, so ```save_view("site")```
    belongs in a later cell than the ```execute``` that moved it. ```restore_view(name)``` puts
    the camera back, and ```await viewer.screenshot()``` returns the current frame as PNG bytes.

    ## Saving a Static Copy

    ```viewer.to_html()``` renders the scene as a self-contained document and
    ```viewer.save(path)``` writes it out. Neither needs a kernel to open afterwards, which
    makes them the way to share a viewer with someone who only has the file.
    """)
    return


@app.cell
def _(mo, viewer):
    mo.md(f"""
    The standalone document is {len(viewer.to_html()) // 1024} KB. Write it out with
    ```viewer.save('complex.html')```.
    """)
    return


if __name__ == "__main__":
    app.run()
