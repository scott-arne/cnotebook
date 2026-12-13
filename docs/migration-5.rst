Migrating to CNotebook 5.0
==========================

Each item carries the identifier used in the changelog.

Installation
------------

- **N01** CNotebook no longer installs a toolkit. Install ``cnotebook[openeye]`` for the 4.x setup, or ``cnotebook[rdkit]``.
- **N02** The ``pandas``, ``polars`` and ``dataframes`` extras are gone. Use ``cnotebook[oepandas]``, ``[oepolars]``, ``[rdpandas]``, ``[rdpolars]`` or ``[all]``.
- **N03** DataFrame support needs ``oepandas>=3.4.0`` and ``oepolars>=0.6.0``, the releases with the shared ``.chem`` registry. Older releases are skipped with a ``CNotebookWarning``.
- **N04** ``import cnotebook`` with neither toolkit installed raises ``ImportError`` naming both extras.

Rendering
---------

- **N05** ``Depiction.render_image`` and the documented helpers that returned an ``OEImage`` internally now return ``RenderedImage``. ``oemol_to_image``, ``oedu_to_image`` and ``oeimage_to_html`` keep their OpenEye types.
- **N06** ``CNotebookContext.display_options`` and ``effective_scale`` are OpenEye-only and raise ``EngineUnavailableError`` without OpenEye.
- **N07** Display callbacks that call OpenEye APIs must be registered with ``add_callback(func, engine="openeye")``, or carry ``func.cnotebook_engine = "openeye"``, so they are not handed an ``RDKitDisplay``.
- **N08** The ``oemol_to_*``, ``oedisp_to_*`` and ``oedu_to_*`` functions accept OpenEye objects only; use ``render_molecule``, ``molecule_to_html`` and ``display`` for either toolkit.

DataFrames
----------

- **N09** cnotebook's ``.chem`` methods are registered through the shared registry, not set on ``oepandas.pandas_extensions.OESeriesAccessor`` or ``OEDataFrameAccessor``; code that read them from those classes must go through ``series.chem``.
- **N10** A DataFrame ``.chem`` call spanning molecule columns of both toolkits raises ``MixedToolkitError`` (a ``TypeError``); catch it through ``chem_namespace_errors("pandas")`` or ``pd.Series.chem.MixedToolkitError``.
- **N11** polars query columns (``QueryType``) render as depictions instead of text.
- **N12** ``get_env().pandas_available`` and ``polars_available`` are true with rdpandas or rdpolars as well; ``get_env().frame_providers`` lists the installed packages.

New errors
----------

``EngineCapabilityError`` (an OpenEye-only request reached the RDKit engine), ``EngineUnavailableError``
(the toolkit a request needs is not installed or licensed) and ``MixedToolkitError`` (two toolkits in one
operation) are importable from ``cnotebook.core.types``.
