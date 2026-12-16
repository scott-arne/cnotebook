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
