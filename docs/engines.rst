Choosing an Engine
==================

CNotebook draws and processes molecules with either the OpenEye Toolkits or RDKit. Install the
toolkit you use through its extra (see :doc:`installation`); CNotebook itself requires neither.

Which engine draws a molecule
-----------------------------

Each object is handled by the toolkit it belongs to: an ``OEMolBase`` is drawn by OpenEye and an
RDKit ``Chem.Mol`` by RDKit. One notebook can show both, side by side, in the same table or grid.
CNotebook never converts a molecule from one toolkit to the other.

The default engine
------------------

The default engine is used only when CNotebook creates molecules itself: SMILES strings passed to
``MolGrid``, ``load_molecules`` and ``load_molecule``, and SMARTS patterns compiled before the
molecule they will be matched against is known. It is resolved in this order:

1. ``cnotebook.configure(engine="rdkit")`` (or ``"openeye"``, or ``"auto"``)
2. the ``CNOTEBOOK_ENGINE`` environment variable
3. ``engine`` in the ``[render]`` table of the configuration file (see :doc:`configuration`)
4. ``"auto"``

``"auto"`` picks OpenEye when it is installed and licensed, otherwise RDKit. Checking the licence
imports OpenEye, which is the only case in which CNotebook imports a toolkit you did not use; set
``engine="rdkit"`` to avoid it.

.. code-block:: python

    import cnotebook

    cnotebook.configure(engine="rdkit")
    grid = cnotebook.MolGrid(["CCO", "c1ccccc1O"])   # parsed with RDKit
    grid.display()

Mixing toolkits
---------------

Functions that take two molecules (alignment to a reference, fingerprint similarity) need both from
the same toolkit and raise ``MixedToolkitError`` otherwise. A DataFrame ``.chem`` call that spans
columns of both toolkits raises the namespace's ``MixedToolkitError``; call it on each toolkit's
columns separately. Rendering a frame that mixes toolkits works.

Display callbacks
-----------------

``add_callback(func, engine="openeye")`` restricts a callback to one engine. A callback without an
engine runs for both and receives an ``OE2DMolDisplay`` or an ``RDKitDisplay``.

What RDKit cannot do yet is listed in :doc:`capabilities`.
