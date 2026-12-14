Migrating to CNotebook 5.0
==========================

Each item carries the identifier used in the changelog.

Installation
------------

.. engine:: openeye

    - **N01** CNotebook no longer installs a toolkit. Install ``cnotebook[openeye]`` for the 4.x setup, or ``cnotebook[rdkit]``.
    - **N02** The ``pandas``, ``polars`` and ``dataframes`` extras are gone. Use ``cnotebook[oepandas]``, ``[oepolars]``, ``[rdpandas]``, ``[rdpolars]`` or ``[all]``.
    - **N03** DataFrame support needs ``oepandas>=3.4.0`` and ``oepolars>=0.6.0``, the releases with the shared ``.chem`` registry. Older releases are skipped with a ``CNotebookWarning``.
    - **N04** ``import cnotebook`` with neither toolkit installed raises ``ImportError`` naming both extras.

.. engine:: rdkit

    CNotebook 4.x supported only the OpenEye Toolkits, so there is no 4.x RDKit code to port.
    Each item says what the 5.0 change means when you use the RDKit engine.

    - **N01** CNotebook no longer installs a toolkit. Install ``cnotebook[rdkit]`` for the RDKit engine.
    - **N02** The ``pandas``, ``polars`` and ``dataframes`` extras are gone. Use ``cnotebook[rdpandas]``, ``[rdpolars]`` or ``[all]``.
    - **N03** DataFrame support needs ``rdpandas>=1.0.0`` and ``rdpolars>=1.0.0``, the releases with the shared ``.chem`` registry. Older releases are skipped with a ``CNotebookWarning``.
    - **N04** ``import cnotebook`` with neither toolkit installed raises ``ImportError`` naming both extras.

Rendering
---------

.. engine:: openeye

    - **N05** ``Depiction.render_image`` and the documented helpers that returned an ``OEImage`` internally now return ``RenderedImage``. ``oemol_to_image``, ``oedu_to_image`` and ``oeimage_to_html`` keep their OpenEye types.
    - **N06** ``CNotebookContext.display_options`` and ``effective_scale`` are OpenEye-only and raise ``EngineUnavailableError`` without OpenEye.
    - **N07** Display callbacks that call OpenEye APIs must be registered with ``add_callback(func, engine="openeye")``, or carry ``func.cnotebook_engine = "openeye"``, so they are not handed an ``RDKitDisplay``.
    - **N08** The ``oemol_to_*``, ``oedisp_to_*`` and ``oedu_to_*`` functions accept OpenEye objects only; use ``render_molecule``, ``molecule_to_html`` and ``display`` for either toolkit.
    - **N13** ``Depiction(mol, display)`` is gone. Build a depiction with ``make_depiction(mol, ctx=ctx)``, or ``Depiction(engine, mol, ctx, rules=...)``; wrap a native display built elsewhere with ``Depiction.from_display(engine, mol, display, ctx)``. ``Depiction.display`` is a read-only property that builds the display on first access.
    - **N14** ``highlight_alerts`` and ``summary_image`` in ``cnotebook.core.depiction`` return a ``RenderedImage`` (image bytes in ``.data``, MIME type in ``.mime_type``) instead of an ``OEImage``.

.. engine:: rdkit

    - **N05** ``Depiction.render_image`` and the documented helpers return a ``RenderedImage`` for RDKit molecules, the same type they return for OpenEye ones, so code that reads the result works with either engine.
    - **N06** ``CNotebookContext.display_options`` and ``effective_scale`` are OpenEye-only and raise ``EngineUnavailableError`` in an installation without OpenEye. The ``RDKitDisplay`` options come from the render context (see :doc:`rendering`).
    - **N07** Display callbacks that call RDKit APIs should be registered with ``add_callback(func, engine="rdkit")``, or carry ``func.cnotebook_engine = "rdkit"``, so they are not handed an ``OE2DMolDisplay`` when OpenEye is installed too. A callback without an engine runs on both.
    - **N08** The ``oemol_to_*``, ``oedisp_to_*`` and ``oedu_to_*`` functions accept OpenEye objects only; use ``render_molecule``, ``molecule_to_html`` and ``display`` for RDKit molecules.
    - **N13** ``Depiction(mol, display)`` is gone. Build a depiction of an RDKit molecule with ``make_depiction(mol, ctx=ctx)``, or ``Depiction(engine, mol, ctx, rules=...)``; wrap an ``RDKitDisplay`` built elsewhere with ``Depiction.from_display(engine, mol, display, ctx)``. ``Depiction.display`` is a read-only property that builds the display on first access.
    - **N14** ``highlight_alerts`` and ``summary_image`` in ``cnotebook.core.depiction`` accept RDKit molecules and return a ``RenderedImage`` (image bytes in ``.data``, MIME type in ``.mime_type``).

DataFrames
----------

.. engine:: openeye

    - **N09** cnotebook's ``.chem`` methods are registered through the shared registry, not set on ``oepandas.pandas_extensions.OESeriesAccessor`` or ``OEDataFrameAccessor``; code that read them from those classes must go through ``series.chem``.
    - **N10** A DataFrame ``.chem`` call spanning molecule columns of both toolkits raises ``MixedToolkitError`` (a ``TypeError``); catch it through ``chem_namespace_errors("pandas")`` or ``pd.Series.chem.MixedToolkitError``.
    - **N11** polars query columns (``QueryType``) render as depictions instead of text.
    - **N12** ``get_env().pandas_available`` and ``polars_available`` are true with rdpandas or rdpolars as well; ``get_env().frame_providers`` lists the installed packages.

.. engine:: rdkit

    - **N09** cnotebook's ``.chem`` methods are registered through the shared registry, not set on ``rdpandas.pandas_extensions.RDSeriesAccessor`` or ``RDDataFrameAccessor``; reach them through ``series.chem``.
    - **N10** A DataFrame ``.chem`` call spanning molecule columns of both toolkits raises ``MixedToolkitError`` (a ``TypeError``); catch it through ``chem_namespace_errors("pandas")`` or ``pd.Series.chem.MixedToolkitError``.
    - **N11** rdpolars query columns (``QueryType``) render as depictions instead of text.
    - **N12** ``get_env().pandas_available`` and ``polars_available`` are true with rdpandas or rdpolars, not only with oepandas or oepolars; ``get_env().frame_providers`` lists the installed packages.

Column operations and alignment
-------------------------------

.. engine:: openeye

    - **N15** ``core.columnops.parse_color`` returns a toolkit-neutral ``Color`` or ``Palette`` (``cnotebook.core.types``) instead of an ``OEColor`` or ``OEColorIter``. Code that needs the OpenEye object builds it from the channels, for example ``oechem.OEColor(c.r, c.g, c.b, c.a)``.
    - **N16** ``core.columnops.ColorBondByOverlapScore`` is removed. Fingerprint-overlap colouring is the ``BondColors`` display rule (``cnotebook.core.types``), which each engine draws itself.
    - **N17** ``OEFingerprintAligner.fptype`` holds the ``FingerprintSpec`` the aligner fingerprints with (``None`` for an invalid reference) instead of an ``OEFPTypeBase``. The constructor accepts the same arguments.

.. engine:: rdkit

    - **N15** ``core.columnops.parse_color`` returns a toolkit-neutral ``Color`` or ``Palette`` (``cnotebook.core.types``). Code that needs an RDKit colour takes it from the channels: ``c.to_floats()`` gives the ``(r, g, b, a)`` tuple scaled to 0..1 that RDKit's drawing options expect.
    - **N16** ``core.columnops.ColorBondByOverlapScore`` is removed. Fingerprint-overlap colouring is the ``BondColors`` display rule (``cnotebook.core.types``), which each engine draws itself; RDKit draws it for ``path`` and ``circular`` fingerprints, not ``maccs`` (see :doc:`capabilities`).
    - **N17** ``OEFingerprintAligner.fptype`` holds a ``FingerprintSpec``, but the fingerprint aligner is not available with RDKit: aligning an RDKit molecule with it raises ``EngineCapabilityError``. Use ``method="mcss"`` (the default for a molecule reference) or ``method="substructure"`` instead (see :doc:`capabilities`).

New errors
----------

``EngineCapabilityError`` (an OpenEye-only request reached the RDKit engine), ``EngineUnavailableError``
(the toolkit a request needs is not installed or licensed) and ``MixedToolkitError`` (two toolkits in one
operation) are importable from ``cnotebook.core.types``.
