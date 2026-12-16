Configuration
=============

CNotebook reads a TOML configuration file once, when the package is imported, and
applies it to the global rendering context and to the defaults of ``C3D`` and
``MolGrid``. Nothing has to be configured: every key has a default, and a session
that never writes a file behaves exactly as the tables below describe.

:doc:`advanced_rendering` shows the same file in context alongside the runtime
equivalents.

Where the file is read from
---------------------------

There are two candidates, and the environment decides between them:

1. ``$CNOTEBOOK_CONFIG``, if it is set. The path is used as given (``~`` expanded) and
   nothing else is consulted; a missing file there is reported as a ``CNotebookWarning``
   rather than silently falling back to the second candidate.
2. Otherwise one path under the configuration root, which is ``$XDG_CONFIG_HOME`` when
   that variable is set and ``~/.config`` when it is not: ``<root>/cnotebook/config.toml``,
   used if it exists.

The second candidate is a single path, not a search. With ``XDG_CONFIG_HOME`` set to a
directory that has no ``cnotebook/config.toml``, no file is read at all, and a
``~/.config/cnotebook/config.toml`` that does exist is never looked at.

``CNOTEBOOK_DISPLAY_MODE`` is applied after the file and overrides ``[display] mode``.
A value that is neither ``widget`` nor ``static`` produces a ``CNotebookWarning`` and
``widget`` is used.

An unknown section, an unknown key, a key of the wrong type and a value outside its
allowed range each produce a ``CNotebookWarning`` and are ignored; the rest of the file
still applies. A file that cannot be read or parsed produces one warning and is skipped
entirely.

File format
-----------

.. code-block:: toml

    [display]
    mode = "widget"        # or "static"

    [render]
    engine = "auto"        # or "openeye", "rdkit"
    style = "bold"         # a built-in style or a [styles.<name>] table
    image_format = "svg"
    structure_scale = 0.8

    [styles.bold]
    base = "openeye"
    bond_width = 3.0

    [c3d]
    width = 800
    theme = "auto"

    [molgrid]
    n_items_per_page = 24
    image_format = "svg"
    theme = "auto"

Keys
----

``[display]``
^^^^^^^^^^^^^

+----------------------+---------------------------+-------------+------------------------------------------------+
| Key                  | Type                      | Default     | Meaning                                        |
+======================+===========================+=============+================================================+
| ``mode``             | ``"widget" | "static"``   | ``"widget"``| Whether C3D and MolGrid produce a live widget  |
|                      |                           |             | or self-contained HTML.                        |
+----------------------+---------------------------+-------------+------------------------------------------------+

``[c3d]``
^^^^^^^^^

+----------------------+---------------------------------+-----------+------------------------------------------+
| Key                  | Type                            | Default   | Meaning                                  |
+======================+=================================+===========+==========================================+
| ``width``            | ``int`` > 0                     | ``800``   | Default viewer width in pixels.          |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``height``           | ``int`` > 0 or ``None``         | ``None``  | Default viewer height; ``None`` lets the |
|                      |                                 |           | viewer choose its own aspect ratio.      |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``theme``            | ``"auto" | "light" | "dark"``   | ``"auto"``| Viewer colour theme; ``auto`` follows    |
|                      |                                 |           | the notebook.                            |
+----------------------+---------------------------------+-----------+------------------------------------------+

``[molgrid]``
^^^^^^^^^^^^^

+----------------------+---------------------------------+-----------+------------------------------------------+
| Key                  | Type                            | Default   | Meaning                                  |
+======================+=================================+===========+==========================================+
| ``n_items_per_page`` | ``int`` > 0                     | ``24``    | Cells shown on one page of the grid.     |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``image_format``     | ``"svg" | "png"``               | ``"svg"`` | Format of the depiction in each cell.    |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``theme``            | ``"auto" | "light" | "dark"``   | ``"auto"``| Grid colour theme; ``auto`` follows the  |
|                      |                                 |           | notebook.                                |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``width``            | ``int`` > 0                     | ``260``   | Cell width in pixels.                    |
+----------------------+---------------------------------+-----------+------------------------------------------+
| ``height``           | ``int`` > 0                     | ``240``   | Cell height in pixels.                   |
+----------------------+---------------------------------+-----------+------------------------------------------+

``[render]``
^^^^^^^^^^^^

``[render]`` accepts any writable :class:`~cnotebook.core.context.CNotebookContext`
option by name and applies it to the global context at import. The option names,
types and defaults are the table in :doc:`rendering`; the validation is the context's
own, so a value the context rejects is reported as a ``CNotebookWarning`` and skipped.

``callbacks`` is the one exception: TOML cannot express a callable, so a
``render.callbacks`` key in the file is rejected with a warning whatever its value. Set
callbacks on the context in Python, or pass them to :func:`cnotebook.configure`.

Two keys in ``[render]`` choose the engine and the look:

``engine``
    ``"auto"``, ``"openeye"`` or ``"rdkit"``; default ``"auto"``. The engine CNotebook uses
    when it creates molecules itself, from SMILES or SMARTS text; molecules you pass in are
    always drawn by their own toolkit. This key is not a context option: it has the lowest
    precedence, below ``cnotebook.configure(engine=...)`` and the ``CNOTEBOOK_ENGINE``
    environment variable. Any other value produces a ``CNotebookWarning`` and ``"auto"`` is
    used. :doc:`engines` explains the choice and the resolution order.

``style``
    The name of a style preset; default ``"openeye"``. The built-in presets are ``"openeye"``,
    ``"rdkit"`` and ``"acs1996"``. It is the context's ``style`` option,
    so it applies to both engines, and a name that is not registered is reported as a
    ``CNotebookWarning`` and skipped. It may name a ``[styles.<name>]`` table from the same
    file, because those tables are registered before ``[render]`` is applied. :doc:`styles`
    describes the presets and their fields.

``[styles.<name>]``
^^^^^^^^^^^^^^^^^^^

Each ``[styles.<name>]`` table registers a style preset called ``<name>``, derived from an
existing preset, so ``[render] style``, :func:`cnotebook.configure` and ``render_options``
can select it by name.

- ``base`` is required and names the preset to start from: a built-in style such as
  ``openeye``, or a table that appears earlier in the file (tables are applied in file order).
- Every other key is a field of ``cnotebook.styles.Style`` to change, with the field's
  name, for example ``bond_width``, ``title_location`` or ``highlight_color``. Colours are
  strings such as ``"#3355ff"``; palettes are arrays of them. ``name`` is not allowed, as the
  table name is the style's name.
- A table with no ``base``, an unknown base, an unknown field or an invalid value produces one
  ``CNotebookWarning`` naming the table, and that style is skipped. A table may not redefine a
  style that was registered in Python or is built in.

:doc:`styles` shows the same table next to the Python equivalent, ``Style.derive``.

Changing settings at runtime
----------------------------

:func:`cnotebook.configure` changes the same settings without a file. Render options
are applied to the global context immediately; ``c3d`` and ``molgrid`` options become
the defaults for objects created afterwards, and objects that already exist are
unaffected.

.. code-block:: python

    import cnotebook

    cnotebook.configure(
        display_mode="static",
        c3d={"width": 640},
        molgrid={"n_items_per_page": 12},
        image_format="svg",
        style="openeye",
        engine="rdkit",
    )

``engine`` sets the default engine (see :doc:`engines`) and takes precedence over
``CNOTEBOOK_ENGINE`` and ``[render] engine``. ``style`` is a render option like
``image_format``: any registered style name, or a ``cnotebook.styles.Style`` object
(see :doc:`styles`).

``configure`` validates everything before it applies anything: an unknown key raises
``KeyError`` and an unacceptable value raises ``ValueError``, and in both cases no
setting has changed. This is the difference from the configuration file, which warns
and carries on.

:func:`cnotebook.get_config` returns the effective configuration as a ``Config``
dataclass with the ``render``, ``display_mode``, ``c3d`` and ``molgrid`` fields, and
``engine``, the ``[render] engine`` value read from the file (``None`` when the file sets
none).

.. code-block:: python

    import cnotebook

    cfg = cnotebook.get_config()
    print(cfg.display_mode, cfg.molgrid["n_items_per_page"])

To apply a rendering option to one block only rather than to the whole session, use
``render_options``; see :ref:`temporary-options`.
