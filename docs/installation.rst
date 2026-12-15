Installation
============

Requirements
------------

CNotebook requires:

- Python 3.11 or later
- One of:

  - OpenEye Toolkits 2025.2.1 or later, with a valid licence
  - RDKit 2025.09.2 or later

CNotebook itself installs neither toolkit. Choose one, or both, through the extras below;
see :doc:`engines` for how CNotebook picks between them.

Installing CNotebook
--------------------

.. engine:: openeye

    Install from PyPI with the toolkit you use:

.. engine:: rdkit

    Install from PyPI with the toolkit you use:

    .. code-block:: bash

        pip install "cnotebook[rdkit]"

    or:

    .. code-block:: bash

        # with pandas and polars DataFrame columns
        pip install "cnotebook[rdpandas,rdpolars]"

.. engine:: openeye

    .. code-block:: bash

        pip install "cnotebook[openeye]"

    or:

    .. code-block:: bash

        # with pandas and polars DataFrame columns
        pip install "cnotebook[oepandas,oepolars]"

    Or install from source:

    .. code-block:: bash

        git clone https://github.com/your-repo/cnotebook.git
        cd cnotebook
        pip install -e ".[openeye]"

.. engine:: rdkit

    Or install from source:

    .. code-block:: bash

        git clone https://github.com/your-repo/cnotebook.git
        cd cnotebook
        pip install -e ".[rdkit]"

Optional Extras
---------------

.. engine:: openeye

    Each extra lists its requirements in full: ``oepandas`` installs the OpenEye Toolkits as well,
    so it needs no ``openeye`` beside it. Combine extras with a comma, for example
    ``pip install "cnotebook[rdpandas,notebook]"``.

.. engine:: rdkit

    Each extra lists its requirements in full: ``rdpandas`` installs RDKit as well, so it
    needs no ``rdkit`` beside it. Combine extras with a comma, for example
    ``pip install "cnotebook[rdpandas,notebook]"``.

.. engine:: openeye

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Extra
         - Installs
       * - ``cnotebook[openeye]``
         - ``openeye-toolkits>=2025.2.1``

.. engine:: rdkit

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Extra
         - Installs
       * - ``cnotebook[rdkit]``
         - ``rdkit>=2025.09.2``

.. engine:: openeye

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Extra
         - Installs
       * - ``cnotebook[oepandas]``
         - OpenEye with pandas columns: ``openeye-toolkits>=2025.2.1``, ``pandas>=2.2.2``, ``oepandas>=3.4.0``
       * - ``cnotebook[oepolars]``
         - OpenEye with polars columns: ``openeye-toolkits>=2025.2.1``, ``polars>=1.44.1``, ``oepolars>=0.6.0``

.. engine:: rdkit

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Extra
         - Installs
       * - ``cnotebook[rdpandas]``
         - RDKit with pandas columns: ``rdkit>=2025.09.2``, ``pandas>=2.2.2``, ``rdpandas>=1.0.0``
       * - ``cnotebook[rdpolars]``
         - RDKit with polars columns: ``rdkit>=2025.09.2``, ``polars>=1.44.1``, ``rdpolars>=1.0.0``

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Extra
     - Installs
   * - ``cnotebook[notebook]``
     - The interactive widgets (C3D and MolGrid in a notebook): ``anywidget>=0.9.0``,
       ``ipython>=8.0.0``, ``marimo>=0.13.0``
   * - ``cnotebook[all]``
     - Everything above: both toolkits, pandas, polars, the four DataFrame packages and the
       widget dependencies

.. engine:: openeye

    The pandas floor is ``2.2.2`` rather than ``2.2.0``: pandas 2.2.0 and 2.2.1 declare
    ``numpy<2`` while ``oepandas`` declares ``numpy>=2.0.0``, so no environment can
    hold both halves of the extra with an older pandas.

.. engine:: rdkit

    The pandas floor is ``2.2.2`` rather than ``2.2.0``: pandas 2.2.0 and 2.2.1 declare
    ``numpy<2`` while ``rdpandas`` declares ``numpy>=2.0.0``, so no environment can
    hold both halves of the extra with an older pandas.

CNotebook will automatically detect which backends are available and use them
accordingly.

OpenEye Toolkits License
------------------------

.. engine:: openeye

    The OpenEye engine requires a valid OpenEye Toolkits license (http://eyesopen.com/). Ensure your
    license file is properly configured before using CNotebook. Refer to the OpenEye
    documentation for license configuration details. Note that OpenEye offers free toolit
    licenses to academic institutions.

.. engine:: rdkit

    The RDKit engine needs no license file or key: RDKit is open source under the BSD
    license.

Verifying Installation
----------------------

To verify your installation is working correctly:

.. code-block:: python

    import cnotebook

    # Check available backends
    env = cnotebook.get_env()
    print(f"Pandas available: {env.pandas_available} ({env.pandas_version})")
    print(f"Polars available: {env.polars_available} ({env.polars_version})")
    print(f"IPython available: {env.ipython_available} ({env.ipython_version})")
    print(f"Marimo available: {env.marimo_available} ({env.marimo_version})")
    print(f"MolGrid available: {env.molgrid_available}")


You should see something similar, depending on your environment and the
notebook that you are using:

.. code-block:: text

    Pandas available: True (3.0.0)
    Polars available: True (1.37.1)
    IPython available: True (9.9.0)
    Marimo available: False ()
    MolGrid available: True
