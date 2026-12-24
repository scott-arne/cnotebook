C3D Interactive 3D Viewer
=========================

C3D provides an interactive 3D molecule viewer for Jupyter and Marimo notebooks,
powered by `3Dmol.js <https://3dmol.csb.pitt.edu/>`_. It generates self-contained
HTML with no external network requests, making it suitable for offline use and
secure environments.

The viewer includes a built-in GUI with a sidebar for toggling molecule visibility,
a menubar with view controls, and a console for executing 3Dmol.js commands
interactively.

Quick Start
-----------

.. engine:: openeye

    .. code-block:: python

        from cnotebook.c3d import C3D
        from openeye import oechem

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "c1ccccc1 benzene")  # SMILES with optional title

        viewer = C3D().add_molecule(mol)
        viewer.display()

    You'll see the following warning ``Molecule 'benzene' lacks 3D coordinates; generating with OEOmega.`` This is normal,
    since the molecule converted from SMILES contains no 3D coordinates but you're trying to display it in 3D.

    .. iframe:: _static/c3d-benzene.html

.. engine:: rdkit

    .. code-block:: python

        from cnotebook.c3d import C3D
        from rdkit import Chem

        mol = Chem.MolFromSmiles("c1ccccc1")
        mol.SetProp("_Name", "benzene")  # optional title

        viewer = C3D().add_molecule(mol)
        viewer.display()

    You'll see the following warning ``Molecule 'benzene' lacks 3D coordinates; generating with ETKDGv3.`` This is
    normal, since the molecule converted from SMILES contains no 3D coordinates but you're trying to display it in 3D.
    CNotebook adds hydrogens to a copy of the molecule and embeds one conformer with RDKit's ETKDGv3 and a fixed
    random seed, so the same molecule always gets the same coordinates. The conformer is not the one OpenEye's Omega
    would generate; see :doc:`capabilities`.

    .. iframe:: _static/rdkit/c3d-benzene.html

C3D is also available at the top level when its dependencies are present:

.. code-block:: python

    import cnotebook

    # ... code that loads a molecule ...
    viewer = cnotebook.C3D().add_molecule(mol)
    viewer.display()

Adding Molecules
----------------

.. engine:: openeye

    Use ``add_molecule`` to add OpenEye molecules. If the molecule lacks 3D
    coordinates, CNotebook will automatically generate them using Omega.

    .. code-block:: python

        # Read two molecules from the example notebooks
        mol1 = oechem.OEGraphMol()
        mol2 = oechem.OEGraphMol()

        with oechem.oemolistream("examples/assets/5FQD_ligand.sdf") as ifs:
            oechem.OEReadMolecule(ifs, mol1)

        with oechem.oemolistream("examples/assets/6XK9_ligand.sdf") as ifs:
            oechem.OEReadMolecule(ifs, mol2)

        # View them both as sticks
        viewer = (
            C3D()
            .add_molecule(mol1)
            .add_molecule(mol2)
            .add_style("stick")
        )
        viewer.display()

.. engine:: rdkit

    Use ``add_molecule`` to add RDKit molecules. If the molecule lacks 3D
    coordinates, CNotebook will automatically generate them with ETKDGv3.

    .. code-block:: python

        # Read two molecules from the example notebooks, keeping their explicit hydrogens
        mol1 = Chem.MolFromMolFile("examples/assets/5FQD_ligand.sdf", removeHs=False)
        mol2 = Chem.MolFromMolFile("examples/assets/6XK9_ligand.sdf", removeHs=False)

        # View them both as sticks
        viewer = (
            C3D()
            .add_molecule(mol1)
            .add_molecule(mol2)
            .add_style("stick")
        )
        viewer.display()

    RDKit removes explicit hydrogens when it reads a file unless ``removeHs=False`` is passed. The
    title of an RDKit molecule is its ``_Name`` property, which RDKit sets from the first line of each
    SDF record.

Note that adding two molecules automatically displays the sidebar. The names of
each entry on the sidebar are taken from the molecule titles. If you want to
custom names, use the ``name`` parameter on ``add_molecule`` and provide your
own name.

.. engine:: openeye

    .. iframe:: _static/c3d-two-mols.html

.. engine:: rdkit

    .. iframe:: _static/rdkit/c3d-two-mols.html

Adding Design Units
-------------------

.. engine:: openeye

    Design units (protein-ligand complexes) are added with ``add_design_unit``.
    The full complex is extracted and written as PDB format for 3Dmol.js.

    .. code-block:: python

        from openeye import oechem
        from cnotebook.c3d import C3D

        du = oechem.OEDesignUnit()
        oechem.OEReadDesignUnit("examples/assets/spruce_9Q03_ABC__DU__A1CM7_C-502.oedu", du)

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .set_preset("sites")
            .orient("resi 502")
        )
        viewer.display()

    Note that ``orient`` will orient the molecule based on its principal components and zoom to it. It
    does not guarantee that no residues will be in the way.

    .. iframe:: _static/c3d-design-unit.html

.. engine:: rdkit

    .. note::

        Not available with RDKit: design units are OpenEye only, so ``add_design_unit``
        cannot be used on the RDKit engine. The nearest alternative is to load the protein
        and the ligand as separate molecules and add each with ``add_molecule``. See
        :doc:`capabilities`.

        .. code-block:: python

            from rdkit import Chem
            from cnotebook.c3d import C3D

            # The 9Q03 binding site: protein residues and the ligand, residue LIG
            site = Chem.MolFromPDBFile("examples/assets/9Q03_site.pdb")

            # Split it into the ligand and the protein
            ligand = Chem.SplitMolByPDBResidues(site, whiteList=["LIG"])["LIG"]
            protein = Chem.DeleteSubstructs(site, ligand)

            viewer = (
                C3D()
                .add_molecule(protein, name="protein")
                .add_molecule(ligand, name="ligand")
                .set_preset("sites")
                .orient("ligand")
            )
            viewer.display()

        A molecule with PDB residue information on more than one standard amino-acid residue is
        written for 3Dmol.js as PDB, and any other molecule as SDF, so the presets draw the protein
        as a cartoon and the ligand as sticks. The ``sites`` preset adds the residues near a ligand
        only when the ligand is in the same entry; to see them, add the whole complex as one
        molecule, ``C3D().add_molecule(site, name="complex")``. The RDKit examples on the rest of
        this page use ``site``, ``protein`` and ``ligand`` from this example.

        Note that ``orient`` will orient the molecule based on its principal components and zoom
        to it. It does not guarantee that no residues will be in the way.

Disabled Molecules
------------------

.. engine:: openeye

    Molecules and design units can be loaded in a disabled state using the
    ``disabled`` parameter. Disabled entries are not displayed when the viewer starts,
    but can be toggled on via the sidebar.

.. engine:: rdkit

    Molecules can be loaded in a disabled state using the ``disabled`` parameter.
    Disabled entries are not displayed when the viewer starts, but can be toggled on
    via the sidebar.

.. code-block:: python

    # ... load two molecules 'mol' and 'ref'
    viewer = (
        C3D()
        .add_molecule(mol, name="active")
        .add_molecule(ref, name="reference", disabled=True)
    )
    viewer.display()

Alternate Locations
-------------------

A crystal structure can model an atom in several alternate locations. By default the viewer
shows only the atoms whose location is blank or ``A``. Pass ``all_alt_locs=True`` to show every
location that the molecule holds, which a file with numbered locations (``1``, ``2``) needs too.

.. engine:: openeye

    OEChem drops the other locations unless the file is read with ``OEIFlavor_PDB_ALTLOC``:

    .. code-block:: python

        ifs = oechem.oemolistream()
        ifs.SetFlavor(
            oechem.OEFormat_PDB,
            oechem.OEIFlavor_PDB_DEFAULT | oechem.OEIFlavor_PDB_ALTLOC,
        )
        ifs.open("structure.pdb")
        mol = oechem.OEGraphMol()
        oechem.OEReadMolecule(ifs, mol)

        viewer = C3D().add_molecule(mol, name="structure", all_alt_locs=True)
        viewer.display()

    ``add_molecules``, ``add_design_unit`` and ``add_design_units`` take the option too. It
    affects entries sent to the viewer as PDB: design units, and molecules with residue
    information for a protein. Other molecules are sent as SDF, which has no alternate locations.

.. engine:: rdkit

    RDKit drops the other locations unless the file is read with ``flavor=1``. Turn off
    ``proximityBonding`` as well, because it bonds atoms of different locations to each other, and
    such a molecule does not sanitize:

    .. code-block:: python

        mol = Chem.MolFromPDBFile(
            "structure.pdb", flavor=1, sanitize=False, proximityBonding=False
        )

        viewer = C3D().add_molecule(mol, name="structure", all_alt_locs=True)
        viewer.display()

    ``add_molecules`` takes the option too. It affects molecules sent to the viewer as PDB, which
    are those with PDB residue information on more than one standard amino-acid residue. Other
    molecules are sent as SDF, which has no alternate locations.

View Presets
------------

Presets are compound styles defined in the GUI that combine multiple
representations into a common visualization. When a preset is set, it replaces
any styles added via ``add_style``.

Available presets:

- ``"simple"`` -- Element-coloured cartoon with per-chain carbons and sticks
  for ligands.
- ``"sites"`` -- Like *simple*, plus stick representation for residues within
  5 angstroms of ligands.
- ``"ball-and-stick"`` -- Ball-and-stick for ligands only.

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .set_preset("sites")
        )
        viewer.display()

.. engine:: rdkit

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(site, name="complex")
            .set_preset("sites")
        )
        viewer.display()

Custom Styles
-------------

For finer control, add individual 3Dmol.js styles with ``add_style``:

.. code-block:: python

    viewer = (
        C3D()
        .add_molecule(mol)
        .add_style("cartoon", {"chain": "A"}, color="blue")
        .add_style("stick")
        .remove_style("stick", "not ligand")
    )
    viewer.display()

Style presets: ``cartoon``, ``stick``, ``sphere``, ``line``, ``cross``, ``surface``.

``show_style`` is a synonym for ``add_style``. ``hide_style`` is a synonym for
``remove_style``.

For hydrogen display cleanup, ``show_polar_hydrogens(rep)`` applies *rep* to
``polar_hydrogen`` and ``hide_nonpolar_hydrogens()`` removes all styles from
``nonpolar_hydrogen``. Pass a representation name to
``hide_nonpolar_hydrogens(rep)`` to remove only that representation.

You can also pass a raw 3Dmol.js style dict for full control:

.. code-block:: python

    viewer.add_style({"cartoon": {"color": "spectrum"}}, {"resi": 42})

Surfaces, Maps, and Isosurfaces
-------------------------------

.. engine:: openeye

    Molecular and solvent-accessible surfaces can be added to molecules, design
    units, or selections. The surface operations are applied in chain order, like
    style operations.

    .. code-block:: python

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .set_preset("sites")
            .add_surface("complex", name="complex_surface", type="molecular")
        )
        viewer.display()

.. engine:: rdkit

    Molecular and solvent-accessible surfaces can be added to molecules or
    selections. The surface operations are applied in chain order, like
    style operations.

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(site, name="complex")
            .set_preset("sites")
            .add_surface("complex", name="complex_surface", type="molecular")
        )
        viewer.display()

Density maps can be embedded from local CCP4/MRC/MAP/CUBE files. The generated
HTML remains self-contained.

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .add_map("density.ccp4", name="2Fo-Fc", show_box=True)
            .add_isosurface("2Fo-Fc", name="density_mesh", level=None)
        )
        viewer.display()

.. engine:: rdkit

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(site, name="complex")
            .add_map("density.ccp4", name="2Fo-Fc", show_box=True)
            .add_isosurface("2Fo-Fc", name="density_mesh", level=None)
        )
        viewer.display()

``level=None`` lets the GUI choose a suggested contour level from the map data.

.. engine:: openeye

    OpenEye ``OEScalarGrid`` objects can also be passed directly to ``add_map``.

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(mol, name="ligand")
            .add_map(grid, name="site_grid")
            .add_isosurface("site_grid", name="site_surface", representation="surface")
        )

.. engine:: rdkit

    .. note::

        Not available with RDKit: ``add_map`` accepts no grid object on the RDKit engine, and
        passing one raises ``TypeError``. File-path maps work on both engines, so the nearest
        alternative is to write the grid to a CCP4, MRC, MAP or CUBE file and pass its path. See
        :doc:`capabilities`.

        .. code-block:: python

            viewer = (
                C3D()
                .add_molecule(mol, name="ligand")
                .add_map("site_grid.cube", name="site_grid")
                .add_isosurface("site_grid", name="site_surface", representation="surface")
            )

Maps, surfaces, and isosurfaces can be removed in the same ordered chain:

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .add_surface("complex", name="temporary_surface")
            .remove_surface("temporary_surface")
        )

.. engine:: rdkit

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(site, name="complex")
            .add_surface("complex", name="temporary_surface")
            .remove_surface("temporary_surface")
        )

Zoom Targets
------------

The ``zoom_to`` method sets the initial zoom target after loading.

- **String selection** -- Parsed by the GUI's selection engine:

  .. engine:: openeye

      .. code-block:: python

          viewer.zoom_to("resi 502")
          viewer.zoom_to("chain A")

  .. engine:: rdkit

      .. code-block:: python

          viewer.zoom_to("resn LIG")
          viewer.zoom_to("chain A")

- **Dict selection** -- Passed directly to 3Dmol.js:

  .. code-block:: python

      viewer.zoom_to({"chain": "A"})

- **None** -- Fit all molecules in view (the default).

UI Configuration
----------------

Control which GUI panels are visible:

.. code-block:: python

    viewer = (
        C3D()
        .add_molecule(mol)
        .set_ui(sidebar=True, menubar=True, console=True)
    )
    viewer.display()

When the console is visible and ``height`` was not set explicitly, C3D uses a
taller default cell height so the molecule viewer is not compressed by the
console. Pass ``height=...`` to :class:`~cnotebook.c3d.C3D` when you want to control the exact
JupyterLab iframe height.

.. engine:: openeye

    .. iframe:: _static/c3d-full-ui.html
        :width: calc(100% - 2.8rem)
        :height: 500px

    The scene in this viewer is set up in the example notebook
    ``examples/openeye/04-c3d/openeye_c3d_jupyter.ipynb``.

.. engine:: rdkit

    .. iframe:: _static/rdkit/c3d-full-ui.html
        :width: calc(100% - 2.8rem)
        :height: 500px

    The scene in this viewer is set up in the example script
    ``scripts/doc_examples/c3d.py`` (``c3d_full_ui``).

Background Color
----------------

Set the viewer background colour with any CSS colour string:

.. code-block:: python

    viewer.set_background("#ffffff")
    viewer.set_background("white")

Builder API
-----------

All configuration methods return ``self``, enabling fluent method chaining:

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D(width=1024, height=768)
            .add_design_unit(du, name="protein")
            .add_molecule(ligand, name="ligand")
            .add_style("cartoon", {"chain": "A"}, color="blue")
            .set_preset("sites")
            .set_ui(sidebar=True, menubar=True, console=False)
            .set_background("#ffffff")
            .zoom_to("resi 502")
        )
        viewer.display()

.. engine:: rdkit

    .. code-block:: python

        viewer = (
            C3D(width=1024, height=768)
            .add_molecule(protein, name="protein")
            .add_molecule(ligand, name="ligand")
            .add_style("cartoon", {"chain": "A"}, color="blue")
            .set_preset("sites")
            .set_ui(sidebar=True, menubar=True, console=False)
            .set_background("#ffffff")
            .zoom_to("ligand")
        )
        viewer.display()

Interactive use
---------------

``display()`` shows a live widget by default. Atom picks, the camera view and terminal
commands are all available from Python.

``display()`` returns a displayable object; it does not publish one. The notebook renders
it because it is the value of the cell, so it has to be the cell's last expression: a
statement after it discards the widget, nothing appears, and the interaction that follows
has no front end to reach. Build and display in one cell:

.. engine:: openeye

    .. code-block:: python

        # Cell 1: build the viewer, register callbacks, display it last
        viewer = C3D().add_design_unit(du, name="complex").set_preset("sites")
        viewer.on_pick(lambda pick: print(pick.atom["resn"], pick.atom["resi"]))
        viewer.display()

.. engine:: rdkit

    .. code-block:: python

        # Cell 1: build the viewer, register callbacks, display it last
        viewer = C3D().add_molecule(site, name="complex").set_preset("sites")
        viewer.on_pick(lambda pick: print(pick.atom["resn"], pick.atom["resi"]))
        viewer.display()

Then drive it from later cells, once the viewer above has rendered:

.. engine:: openeye

    .. code-block:: python

        # Cell 2
        await viewer.execute("zoom resi 502")    # any GUI terminal command

.. engine:: rdkit

    .. code-block:: python

        # Cell 2
        await viewer.execute("zoom resn LIG")    # any GUI terminal command

.. code-block:: python

    # Cell 3: run once the camera shows what you want to keep
    viewer.save_view("site")
    png = await viewer.screenshot()          # PNG bytes

``viewer.save("complex.html")`` writes the standalone document at any point; it needs no
kernel to open.

Once a viewer is on screen as a widget the builder methods refuse to run and raise
``CNotebookError``: the widget was initialized from the scene as it stood, and a later
``add_molecule`` would make ``to_html()`` and ``save()`` disagree with what is on screen.
Live changes go through ``execute()``, or build a new ``C3D``.

Picks
^^^^^

``on_pick(callback)`` registers a callback that receives a ``PickEvent`` with ``seq``,
``atom`` (the 3Dmol atom record) and ``modifiers`` (the keyboard modifiers held during
the click). An exception raised by the callback is logged, not propagated.

``viewer.picked`` holds the last ``PickEvent``, or ``None``. Reading it never brings a
widget into being: with no widget there can have been no pick.

The camera
^^^^^^^^^^

``viewer.view`` is a copy of the last view array the front end reported, 3Dmol's
``getView()`` vector ``[x, y, z, zoom, qx, qy, qz, qw]``, or ``None`` if the viewer has
not reported one yet. ``set_view(view)`` points the camera at such an array, and
``save_view(name)`` and ``restore_view(name)`` store and recall them by name.

``save_view`` is the one place where the asynchrony is visible. It copies ``viewer.view``
synchronously, and ``viewer.view`` holds whatever the browser last sent: the front end
publishes a camera a short debounce after the camera stops moving, not when the command
that moved it returns. Awaiting ``execute()`` therefore says the command ran, not that its
camera has arrived, and a ``save_view`` on the next line can store the previous camera.
Save the view from a later cell, once the frame shows what you mean to keep:

.. engine:: openeye

    .. code-block:: python

        # Cell 1: remember where you are, then move
        viewer.save_view("overview")
        await viewer.execute("zoom resi 502")

.. engine:: rdkit

    .. code-block:: python

        # Cell 1: remember where you are, then move
        viewer.save_view("overview")
        await viewer.execute("zoom resn LIG")

.. code-block:: python

    # Cell 2: the frame now shows the site, so this stores the site
    viewer.save_view("site")

.. code-block:: python

    # Cell 3: and go back
    viewer.restore_view("overview")

``save_view`` raises ``CNotebookError`` when the viewer has not reported a view at all
yet, which is the state a freshly displayed viewer is in until it is moved: interact with
it, or call ``set_view()`` first, to give it one.

Terminal commands
^^^^^^^^^^^^^^^^^

``execute(command)`` queues any GUI terminal command on the live widget and returns a
``CommandHandle`` that settles, and can be awaited, when the front end reports the
result.

.. engine:: openeye

    .. code-block:: python

        result = await viewer.execute("zoom resi 502")

.. engine:: rdkit

    .. code-block:: python

        result = await viewer.execute("zoom resn LIG")

``result`` is a ``CommandResult`` with ``ok`` (whether the front end accepted the command)
and ``output`` (the terminal lines it produced). Awaiting the handle guarantees that much
and no more: any camera the command moved is reported separately, so do not read
``viewer.view`` or call ``save_view()`` on the following line and expect the new camera.
A command submitted before the widget is on screen is queued and runs when it connects;
``execute()`` on a closed viewer raises ``CNotebookError`` rather than returning a handle.
When the same viewer is displayed in more than one cell the views mirror each other, but a
command result is pruned once the first view reports it, so a view still working through an
earlier asynchronous command can miss later ones: treat the first view as the authoritative
one.

.. note::

    In marimo, do not await the handle. marimo hands the viewer's reply to Python only after
    the running cell has finished, so a cell that awaits ``execute()`` waits until the
    command times out. Register a callback that stores the result in state instead, and
    show it from another cell:

    .. code-block:: python

        # Cell 1
        get_result, set_result = mo.state(None)

    .. code-block:: python

        # Cell 2
        viewer.execute("zoom all").add_done_callback(lambda handle: set_result(handle.result))

    .. code-block:: python

        # Cell 3: re-runs when the result arrives
        get_result()

Measurements, labels and animation
----------------------------------

These are builder methods: they return ``self``, they are applied when the scene is
built, and like every builder method they raise ``CNotebookError`` on a viewer that is
already displayed as a widget.

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D()
            .add_design_unit(du, name="complex")
            .label_residues("resi 502", template="{resn}{resi}")
            .measure_distance("resi 502", "chain A and resi 45", name="contact")
        )
        viewer.display()

.. engine:: rdkit

    .. code-block:: python

        viewer = (
            C3D()
            .add_molecule(site, name="complex")
            .label_residues("resn LIG", template="{resn}{resi}")
            .measure_distance("resn LIG", "chain C and resi 380", name="contact")
        )
        viewer.display()

``label_residues(selection, template="{resn}{resi}")`` labels every matching atom. The
template accepts the ``{name}``, ``{atom}``, ``{resn}``, ``{resi}``, ``{chain}``,
``{elem}`` and ``{index}`` placeholders.

``measure_distance(selection_a, selection_b, name=None)`` draws a dashed distance between
the centroids of two selections; without a name the viewer numbers the measurement the
way the ``distance`` terminal command does.

Both read their selection as text -- a selection expression such as ``"chain A"`` or an
entry name -- so, unlike ``add_style``, they do not accept a raw 3Dmol.js selection dict.

Conformers are added as one entry whose frames are the conformers, and ``animate`` plays
them:

.. engine:: openeye

    .. code-block:: python

        viewer = (
            C3D()
            .add_conformers(mcmol, name="poses")
            .animate("poses", interval_ms=200, loop="backAndForth")
        )
        viewer.display()

    ``add_conformers`` needs a multi-conformer molecule (``OEMCMolBase``) with at least two
    conformers. ``animate(entry, interval_ms=100, loop="forward")`` names an entry already
    added to the same viewer; ``loop`` is ``"forward"``, ``"backward"`` or ``"backAndForth"``.

.. engine:: rdkit

    .. code-block:: python

        from rdkit.Chem import AllChem

        mcmol = Chem.AddHs(Chem.MolFromSmiles("CC(C)Cc1ccc(cc1)C(C)C(=O)O"))
        AllChem.EmbedMultipleConfs(mcmol, numConfs=10, randomSeed=42)

        viewer = (
            C3D()
            .add_conformers(mcmol, name="poses")
            .animate("poses", interval_ms=200, loop="backAndForth")
        )
        viewer.display()

    ``add_conformers`` needs an RDKit molecule with at least two conformers, such as one embedded
    with ``AllChem.EmbedMultipleConfs``; each conformer becomes one frame. ETKDG conformers are not
    the ones OpenEye's Omega generates; see :doc:`capabilities`. ``animate(entry, interval_ms=100,
    loop="forward")`` names an entry already added to the same viewer; ``loop`` is ``"forward"``,
    ``"backward"`` or ``"backAndForth"``.

HTML Export
-----------

Use ``to_html()`` to get the raw HTML string for embedding or saving:

.. code-block:: python

    html = viewer.to_html()
    with open("viewer.html", "w") as f:
        f.write(html)

The generated HTML is fully self-contained with all JavaScript and CSS inlined.
``viewer.save("viewer.html")`` does the same thing in one call and returns the ``Path``
it wrote.

Display modes
-------------

``display()`` produces a live widget: a small notebook output that keeps the scene in the
kernel and supports picks, terminal commands and the camera API. That needs a running
kernel, and it does not appear in a static render such as GitHub's notebook preview.
Saving JupyterLab widget state re-embeds the viewer assets, so a saved notebook does show
the viewer again.

The static form embeds the whole scene in the output instead, so it survives with no
kernel at all:

.. code-block:: python

    viewer.display(static=True)   # self-contained HTML in the notebook output

.. code-block:: python

    html = viewer.to_html()       # the same document as a string
    viewer.save("viewer.html")    # written to a file

These are three ways to reach the same document, not a sequence: ``display(static=True)``
has to end its cell like any other ``display()`` call.

To make the static form the default for every viewer, set the display mode once:

.. code-block:: python

    import cnotebook

    cnotebook.configure(display_mode="static")

or put it in the configuration file:

.. code-block:: toml

    [display]
    mode = "static"

``CNOTEBOOK_DISPLAY_MODE=static`` in the environment does the same for one session. See
:doc:`configuration` for the rest of the file.
