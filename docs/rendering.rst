Basic Rendering
=======================

.. engine:: openeye

    Rendering molecules "just works" in both Jupyter and Marimo. OpenEye objects
    are recognized as first-class objects, so by terminating a cell with an object,
    it will render.

.. engine:: rdkit

    Rendering molecules "just works" in both Jupyter and Marimo. RDKit objects
    are recognized as first-class objects, so by terminating a cell with an object,
    it will render.

All you have to do is import cnotebook and it takes care of the rest. There
are also extensive customization options if you don't like the defaults!

Molecules
---------

.. engine:: openeye

    Concrete molecules, such as ``OEGraphMol`` and ``OEMol`` are straightforwardly
    rendered using the global rendering context (more on that later).

    .. code-block:: python

        import cnotebook
        from openeye import oechem

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

        mol

    Will output:

    .. image:: _static/caffeine.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    Molecules, such as the RDKit ``Chem.Mol`` objects ``Chem.MolFromSmiles`` returns, are
    straightforwardly rendered using the global rendering context (more on that later).

    .. code-block:: python

        import cnotebook
        from rdkit import Chem

        mol = Chem.MolFromSmiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

        mol

    Will output:

    .. image:: _static/rdkit/caffeine.png
        :align: center
        :scale: 50%

Query Molecules
---------------

.. engine:: openeye

    Query molecules, such as ``OEQMol`` can also be displayed.

    .. code-block:: python

        import cnotebook
        from openeye import oechem

        qmol = oechem.OEQMol()

        with oechem.oemolistream("examples/assets/egfr_template.mol") as ifs:
            oechem.OEReadMDLQueryFile(ifs, qmol)

        qmol

    Will display:

    .. image:: _static/qmol.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    Query molecules, such as the RDKit ``Chem.Mol`` objects ``Chem.MolFromSmarts`` returns,
    can also be displayed. This SMARTS draws the query in ``examples/assets/egfr_template.mol``:
    a pyrimidine with two heavy-atom substituents joined by ring bonds of any order.

    .. code-block:: python

        import cnotebook
        from rdkit import Chem

        # [!#1] is any heavy atom (drawn as A) and ~@ is any ring bond
        qmol = Chem.MolFromSmarts("[!#1]~@[#6]1=[#6](~@[!#1])-[#6]=[#7]-[#6]=[#7]-1")
        qmol.SetProp("_Name", "egfr_template")

        qmol

    Will display:

    .. image:: _static/rdkit/qmol.png
        :align: center
        :scale: 50%

Display Objects
---------------

Display objects store many different styling options and are handled natively.

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        from openeye import oechem, oedepict

        mol = oechem.OEMol()
        oechem.OESmilesToMol(mol, "CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

        # Calculate 2D coordinates (since we're using a display object)
        oedepict.OEPrepareDepiction(mol)

        # Customized display options
        opts = oedepict.OE2DMolDisplayOptions(200, 200, oedepict.OEScale_AutoScale)
        opts.SetAromaticStyle(oedepict.OEAromaticStyle_Circle)
        opts.SetAtomColorStyle(oedepict.OEAtomColorStyle_BlackCPK)
        opts.SetTitleLocation(oedepict.OETitleLocation_Bottom)

        disp = oedepict.OE2DMolDisplay(mol, opts)

        disp

    Outputs:

    .. image:: _static/caffeine_disp.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    The RDKit display object is ``RDKitDisplay``. Its options come from a render context and
    a style: here a 200x200 canvas the structure fills, CPK colours on a black background,
    and the title at the bottom.

    .. code-block:: python

        import cnotebook
        from cnotebook.render import make_depiction
        from cnotebook.styles import get_style
        from rdkit import Chem

        mol = Chem.MolFromSmiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")

        # Customized display options: CPK colours on black, title at the bottom
        style = get_style("openeye").derive(
            "black_cpk",
            background="black",
            atom_colors={6: "#b4b4b4"},
            bond_color="#b4b4b4",
            title_location="bottom",
        )
        ctx = cnotebook.cnotebook_context.get().copy()
        ctx.width = 200
        ctx.height = 200
        ctx.auto_scale = True  # fill the 200x200 canvas
        ctx.set_style(style)

        # make_depiction calculates 2D coordinates on a copy of the molecule;
        # its display is the RDKitDisplay built with these options
        disp = make_depiction(mol, ctx=ctx).display

        disp

    Outputs:

    .. image:: _static/rdkit/caffeine_disp.png
        :align: center
        :scale: 50%

    RDKit draws aromatic rings as Kekulé structures, so a style's ``aromatic_style="circle"``
    is ignored on this engine with a one-time warning, and RDKit computes its own 2D
    coordinates, so the layout can differ from OpenEye's. See :doc:`capabilities`.

Design Units
---------------

.. engine:: openeye

    OpenEye ``OEDesignUnit`` objects are supported natively in both 2D and 3D contexts.

    **2D Rendering (Marimo)**

    In Marimo, ``OEDesignUnit`` objects are automatically formatted as 2D images
    when displayed in a notebook cell. The design unit title and a structure overview
    are rendered using the standard CNotebook rendering pipeline.

    .. code-block:: python

        from openeye import oechem
        from cnotebook.c3d import C3D

        du = oechem.OEDesignUnit()
        oechem.OEReadDesignUnit("examples/assets/spruce_9Q03_ABC__DU__A1CM7_C-502.oedu", du)

        # Display it
        du

    .. image:: _static/design_unit_image.png

.. engine:: rdkit

    .. note::

        Not available with RDKit: design units are OpenEye only, so they have no 2D
        rendering on the RDKit engine. The nearest alternative is to load the protein and
        the ligand as separate molecules (for example with ``Chem.MolFromPDBFile`` and
        ``Chem.SDMolSupplier``) and display the ligand like any other molecule. See
        :doc:`capabilities`.

.. engine:: openeye

    **3D Viewing (C3D)**

    For interactive 3D visualization of design units, use the :doc:`C3D viewer <c3d>`:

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

    .. iframe:: _static/c3d-design-unit.html

    The design unit's full complex (all components) is extracted and converted to PDB
    format for 3Dmol.js. See :doc:`c3d` for full documentation of the 3D viewer.

.. engine:: rdkit

    .. note::

        Not available with RDKit: the :doc:`C3D viewer <c3d>` cannot load a design unit on
        the RDKit engine. The nearest alternative is to load the protein and the ligand as
        separate molecules (for example with ``Chem.MolFromPDBFile`` and
        ``Chem.SDMolSupplier``) and add each one to the viewer with ``add_molecule``. See
        :doc:`capabilities`.

Substructure Highlighting
-------------------------

The ``highlight_smarts`` helper makes SMARTS highlighting fun and easy:

**Single Molecule:**

.. engine:: openeye

    .. code-block:: python

        from cnotebook import highlight_smarts
        from openeye import oechem

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")

        # Highlight hydroxyl group
        highlight_smarts(mol, smarts="C(O)(F)(F)F")

    Outputs:

    .. image:: _static/highlight_OCF3.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    .. code-block:: python

        from cnotebook import highlight_smarts
        from rdkit import Chem

        mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")

        # Highlight the trifluoromethoxy group
        highlight_smarts(mol, smarts="C(O)(F)(F)F")

    Outputs:

    .. image:: _static/rdkit/highlight_OCF3.png
        :align: center
        :scale: 50%

Rendering Contexts
------------------

CNotebook uses contexts to control rendering style. You can also provide local
rendering contexts to just about anything for extensive customizability.

Global Context
^^^^^^^^^^^^^^

There is a single global context, which you are free to change however you like.

.. code-block:: python

    import cnotebook

    # Get the global context
    ctx = cnotebook.cnotebook_context.get()

This context object has the following attributes that can be set:

.. engine:: openeye

    +---------------------------+------------------+---------------+------------------------------------------------------+
    | Option                    | Type             | Default       | Description                                          |
    +===========================+==================+===============+======================================================+
    | ``width``                 | ``float``        | ``0`` (auto)  | Image width in pixels. When 0, determined by scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``height``                | ``float``        | ``0`` (auto)  | Image height in pixels. When 0, determined by scale. |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``min_width``             | ``float | None`` | ``200.0``     | Minimum image width in pixels.                       |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``min_height``            | ``float | None`` | ``200.0``     | Minimum image height in pixels.                      |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_width``             | ``float | None`` | ``None``      | Maximum image width in pixels.                       |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_height``            | ``float | None`` | ``None``      | Maximum image height in pixels.                      |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``structure_scale``       | ``float``        | ``0.6``       | Factor multiplied by ``OEScale_Default`` for scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``auto_scale``            | ``bool``         | ``False``     | Fill the image canvas (AutoScale) instead of scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``atom_label_font_scale`` | ``float``        | ``1.15``      | Scale factor for atom labels; must be greater        |
    |                           |                  |               | than 0. 0.5 to 2.0 is a recommended range, not       |
    |                           |                  |               | a limit.                                             |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``title_font_scale``      | ``float``        | ``1.0``       | Scale factor for the title; must be greater than     |
    |                           |                  |               | 0. 0.5 to 2.0 is a recommended range, not a          |
    |                           |                  |               | limit.                                               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``image_format``          | ``str``          | ``"png"``     | Output format: ``"png"`` or ``"svg"``.               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``device_pixel_ratio``    | ``float``        | ``2.0``       | Raster oversampling for PNG output (CSS size stays   |
    |                           |                  |               | logical).                                            |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``bond_width_scaling``    | ``bool``         | ``False``     | Enable bond width scaling based on structure scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_heavy_atoms``       | ``int | None``   | ``100``       | Molecules above this size show a placeholder.        |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``title``                 | ``bool``         | ``True``      | Whether to display the molecule title.               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``callbacks``             | ``iterable``     | ``()``        | Callbacks applied to a per-render copy of the        |
    |                           |                  |               | OE2DMolDisplay; annotate, never mutate.              |
    +---------------------------+------------------+---------------+------------------------------------------------------+

    Each callback receives a per-render copy of the display, so annotations it adds never leak
    into the display object the caller holds. That copy shares the caller's underlying
    molecule, however: a callback must annotate the display (labels, highlights, colours) and
    must not mutate the molecule, or it breaks the guarantee in M05 that displaying a molecule
    never changes it.

.. engine:: rdkit

    +---------------------------+------------------+---------------+------------------------------------------------------+
    | Option                    | Type             | Default       | Description                                          |
    +===========================+==================+===============+======================================================+
    | ``width``                 | ``float``        | ``0`` (auto)  | Image width in pixels. When 0, determined by scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``height``                | ``float``        | ``0`` (auto)  | Image height in pixels. When 0, determined by scale. |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``min_width``             | ``float | None`` | ``200.0``     | Minimum image width in pixels.                       |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``min_height``            | ``float | None`` | ``200.0``     | Minimum image height in pixels.                      |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_width``             | ``float | None`` | ``None``      | Maximum image width in pixels.                       |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_height``            | ``float | None`` | ``None``      | Maximum image height in pixels.                      |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``structure_scale``       | ``float``        | ``0.6``       | Factor multiplied by the style's ``bond_length``.    |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``auto_scale``            | ``bool``         | ``False``     | Fill the image canvas instead of using the scale.    |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``atom_label_font_scale`` | ``float``        | ``1.15``      | Scale factor for atom labels; must be greater        |
    |                           |                  |               | than 0. 0.5 to 2.0 is a recommended range, not       |
    |                           |                  |               | a limit.                                             |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``title_font_scale``      | ``float``        | ``1.0``       | Scale factor for the title; must be greater than     |
    |                           |                  |               | 0. 0.5 to 2.0 is a recommended range, not a          |
    |                           |                  |               | limit.                                               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``image_format``          | ``str``          | ``"png"``     | Output format: ``"png"`` or ``"svg"``.               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``device_pixel_ratio``    | ``float``        | ``2.0``       | Raster oversampling for PNG output (CSS size stays   |
    |                           |                  |               | logical).                                            |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``bond_width_scaling``    | ``bool``         | ``False``     | Enable bond width scaling based on structure scale.  |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``max_heavy_atoms``       | ``int | None``   | ``100``       | Molecules above this size show a placeholder.        |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``title``                 | ``bool``         | ``True``      | Whether to display the molecule title.               |
    +---------------------------+------------------+---------------+------------------------------------------------------+
    | ``callbacks``             | ``iterable``     | ``()``        | Callbacks applied to a per-render copy of the        |
    |                           |                  |               | ``RDKitDisplay``; changes stay in that copy.         |
    +---------------------------+------------------+---------------+------------------------------------------------------+

    Each callback receives a per-render copy of the ``RDKitDisplay``, and that copy holds its
    own copy of the molecule. Annotations a callback adds (labels, highlights, colours) never
    leak into the display object the caller holds, and a callback cannot reach the caller's
    molecule, so the guarantee in M05 that displaying a molecule never changes it holds
    whatever the callback does. The display is laid out for its molecule, though: when a
    callback changes the atoms or their coordinates, RDKit fits the drawing to the canvas
    itself instead of using that layout.

Here is an example of changing the global context to make all molecules a bit bigger,
scale bond widths, and turn off displaying titles.

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        from openeye import oechem

        # Get the global context
        ctx = cnotebook.cnotebook_context.get()

        # structure_scale is a factor of OpenEye's default scale, so 2.0 doubles it
        ctx.structure_scale = 2.0
        ctx.bond_width_scaling = True
        ctx.title = False

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")
        mol.SetTitle("You won't see this!")

        mol

    Outputs:

    .. image:: _static/global_context_example.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        from rdkit import Chem

        # Get the global context
        ctx = cnotebook.cnotebook_context.get()

        # structure_scale is a factor of the style's default bond length, so 2.0 doubles it
        ctx.structure_scale = 2.0
        ctx.bond_width_scaling = True
        ctx.title = False

        mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")
        mol.SetProp("_Name", "You won't see this!")

        mol

    Outputs:

    .. image:: _static/rdkit/global_context_example.png
        :align: center
        :scale: 50%

**You can always reset the global context:**

.. code-block:: python

    ctx.reset()

This is useful if you're interactively making lots of changes.

Local Contexts
^^^^^^^^^^^^^^

Let's say you only want to limit the scope of your changes. You can copy the global
context to a local context and modify it however you like. One cool feature is that
if you later modify a part of the global context that hasn't been explicitly set in
the local context, the change will propogate.

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        from openeye import oechem

        # Create the molecule
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "c1ccc(cc1)OC(F)(F)F")

        # Copy the global context
        local_context = cnotebook.cnotebook_context.get().copy()

        # Make the structure small
        local_context.structure_scale = 0.25

        cnotebook.display(mol, ctx=local_context)

    Outputs:

    .. image:: _static/local_context_example.png
        :align: center
        :scale: 50%

    Displaying ``mol`` on its own afterwards still uses the global context, at its usual size.

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        from rdkit import Chem

        # Create the molecule
        mol = Chem.MolFromSmiles("c1ccc(cc1)OC(F)(F)F")

        # Copy the global context
        local_context = cnotebook.cnotebook_context.get().copy()

        # Make the structure small
        local_context.structure_scale = 0.25

        cnotebook.display(mol, ctx=local_context)

    Outputs:

    .. image:: _static/rdkit/local_context_example.png
        :align: center
        :scale: 50%

    Displaying ``mol`` on its own afterwards still uses the global context, at its usual size.

You can pass any renderable object (e.g., molecules or DataFrames) to ``cnotebook.display``
with an optional context and it will render.

.. _temporary-options:

Temporary options
^^^^^^^^^^^^^^^^^

``render_options`` is a context manager that applies options to the global context
for the duration of a block and restores the previous values on exit, including when
the block raises.

.. code-block:: python

    from cnotebook.context import render_options

    with render_options(width=300, image_format="svg"):
        mol

Anything rendered inside the block uses the temporary values; anything rendered after
it is back to the previous settings. ``render_options`` lives in
:mod:`cnotebook.core.context` and is re-exported from ``cnotebook.context``; it is not
an attribute of the top-level ``cnotebook`` package.

Environment-Specific Behavior
-----------------------------

CNotebook automatically adjusts rendering based on the environment.
You can check the detected environment using the ``get_env()`` function:

.. code-block:: python

    import cnotebook

    env = cnotebook.get_env()

    print(f"IPython: {env.ipython_available} ({env.ipython_version})")
    print(f"Marimo: {env.marimo_available} ({env.marimo_version})")
    print(f"Pandas: {env.pandas_available} ({env.pandas_version})")
    print(f"Polars: {env.polars_available} ({env.polars_version})")
    print(f"Jupyter Notebook: {env.is_jupyter_notebook}")
    print(f"Marimo Notebook: {env.is_marimo_notebook}")

Results will depend in your specific environment, but it will look something like this:

.. code-block:: text

    IPython: False ()
    Marimo: True (0.19.5)
    Pandas: True (3.0.0)
    Polars: True (1.37.1)
    Jupyter Notebook: False
    Marimo Notebook: True

Warnings
--------

Every user-facing warning CNotebook raises is a ``CNotebookWarning``: an unknown
configuration key, a width above ``max_width``, an optional export whose backend
failed to import, an ignored ``escape=`` argument. They are emitted with
``warnings.warn``, so the standard library controls them.

.. code-block:: python

    import warnings
    from cnotebook.core.errors import CNotebookWarning

    warnings.filterwarnings("ignore", category=CNotebookWarning)

    # Or turn them into errors while you track one down
    warnings.simplefilter("error", CNotebookWarning)

``CNotebookWarning`` is exported from :mod:`cnotebook.core.errors`; it is not an
attribute of the top-level ``cnotebook`` package. Errors CNotebook raises itself are
``CNotebookError`` from the same module.

The ``cnotebook`` logger never gets a stream handler at import. Call
``cnotebook.enable_debugging()`` to attach one when you want the debug log on the
console.
