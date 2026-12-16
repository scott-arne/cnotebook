Styles and Presets
==================

A style preset controls how molecules look on both engines: atom colours, bond widths, fonts,
title placement, highlight colours and placeholder text. The default preset, ``openeye``,
reproduces the CNotebook 4.x OpenEye look; under it RDKit output matches OpenEye output within
the tolerances shown in :doc:`parity_gallery`, and OpenEye output is unchanged from 4.x.

Selecting a style
-----------------

``set_style`` takes a registered style name, or a ``Style``, and draws everything a context
renders in that style. Called on the global context it applies to the whole session; called on
a copy it applies only to what that copy draws:

.. code-block:: python

    import cnotebook

    # Every render in the session
    cnotebook.cnotebook_context.get().set_style("openeye")

    # Only renders that use this context
    ctx = cnotebook.cnotebook_context.get().copy()
    ctx.set_style("openeye")

``configure`` and ``render_options`` accept the same values:

.. code-block:: python

    cnotebook.configure(style="openeye")
    with cnotebook.context.render_options(style="openeye"):
        cnotebook.display(mol)

Built-in styles
---------------

Three presets are built in and cannot be replaced:

``openeye`` (the default)
    The OpenEye Toolkits' own look: OpenEye element colours, bonds 2 px wide and the title at
    the top.

``rdkit``
    RDKit's default look, for OpenEye output that looks like RDKit's: RDKit's element colours
    (sulfur yellow, chlorine green, fluorine cyan, phosphorus orange, hydrogen black), a double
    bond spacing of 15% of the bond length, labels 0.4 bond lengths tall, RDKit's narrower gap
    between bonds and labels, RDKit's pink highlight colour and the title at the bottom.

``acs1996``
    ChemDraw's ACS Document 1996 style sheet, the usual style for publication figures: every
    atom and bond black, Arial labels (Liberation Sans, which has Arial's metrics, on the RDKit
    engine) and the title at the bottom. ACS 1996 sets a fixed bond length of 14.4 pt, a line
    width of 0.6 pt, a bond spacing of 18% of the length, 10 pt labels and a margin width of
    1.6 pt between bonds and labels. The preset keeps every one of these in proportion to
    cnotebook's default 22.5 px bond, so ACS structures sit at the same size as other styles;
    that is 156% of ChemDraw's actual size.

    Some ACS 1996 values cannot be set in either toolkit, so they are approximate:

    * Wedge width (2.0 pt) and hash spacing (2.5 pt): each toolkit draws wedged and hashed
      bonds its own way.
    * Caption size (10 pt): cnotebook sizes titles as a percentage of the image height
      (``title_height``), not in points.
    * Line width in OpenEye SVG output: OpenEye writes whole-pixel stroke widths, so the
      0.94 px line is written as 1 px. PNG output draws it at its exact width.

    The proportions hold at the default ``structure_scale`` and ``atom_label_font_scale``.
    ``auto_scale`` and other structure scales change the bond length but not the line width.

.. code-block:: python

    cnotebook.cnotebook_context.get().set_style("acs1996")

Defining a style in Python
--------------------------

Derive a new preset from an existing one and register it:

.. code-block:: python

    from cnotebook.styles import get_style, register_style

    register_style(get_style("openeye").derive("bold", bond_width=3.0, title_location="bottom"))
    cnotebook.configure(style="bold")

``list_styles()`` lists the registered names.

Defining a style in the configuration file
------------------------------------------

A ``[styles.<name>]`` table defines a preset from a base preset and the fields it changes. The
table name is the style's name; a ``name`` key inside the table is rejected. :doc:`configuration`
lists the rules for these tables and for ``[render] style``.

.. code-block:: toml

    [styles.bold]
    base = "openeye"
    bond_width = 3.0
    title_location = "bottom"

    [render]
    style = "bold"

Engine-specific adjustments
---------------------------

``engine_overrides`` holds settings that apply to one engine only, such as RDKit font size
corrections. Most styles do not need it.
