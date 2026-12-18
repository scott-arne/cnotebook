CNotebook Documentation
=======================

**CNotebook** provides ergonomic chemistry visualization in Jupyter Notebooks and
Marimo with the OpenEye Toolkits or RDKit. Simply import the package and your molecular
data will be automatically rendered as chemical structures.

Key Features
------------

- **Zero Configuration**: Just import and molecules render as structures
- **OpenEye or RDKit**: Each molecule is drawn by its own toolkit, with a shared look (see :doc:`engines`)
- **Style Presets**: One preset drives both renderers (see :doc:`styles`)
- **Multiple Environments**: Supports Jupyter Notebooks and Marimo
- **DataFrame Integration**: Works with Pandas and Polars DataFrames
- **MolGrid Interactive Grids**: Browse, search, and select molecules
- **C3D 3D Viewer**: Interactive 3Dmol.js viewer with built-in GUI
- **Substructure Highlighting**: SMARTS pattern highlighting
- **Molecular Alignment**: Align molecules to reference structures

.. engine:: openeye

    - **Design Unit Support**: Render protein-ligand complexes from ``OEDesignUnit``

.. engine:: rdkit

    - **Design Unit Support**: Not available with RDKit; design units are OpenEye only. Load the
      protein and the ligand as separate molecules instead (see :doc:`capabilities`)

=====================
Native Object Support
=====================

.. engine:: openeye

    Make ``OEMol``, ``OEGraphMol``, ``OE2DMolDisplay`` and ``OEDesignUnit``, and RDKit ``Chem.Mol``,
    first-class citizens in your notebook with native, highly configurable rendering.

    .. image:: _static/molecule_with_style.png
        :align: center
        :scale: 50%

.. engine:: rdkit

    Make RDKit ``Chem.Mol`` molecules, query molecules and ``RDKitDisplay`` objects
    first-class citizens in your notebook with native, highly configurable rendering.

    .. image:: _static/rdkit/molecule_with_style.png
        :align: center
        :scale: 50%

===========================
Pandas and Polars in Marimo
===========================

Works with the native Marimo table UI.

.. engine:: openeye

    .. image:: _static/marimo_pandas_polars.png
        :align: center

.. engine:: rdkit

    .. image:: _static/rdkit/marimo_pandas_polars.png
        :align: center

============================
Pandas and Polars in Jupyter
============================

Keep the same look-and-feel without changing any ``DataFrame`` rendering in Jupyter notebooks.

.. engine:: openeye

    .. raw:: html
        :file: _static/tables/index-table.html

.. engine:: rdkit

    .. raw:: html
        :file: _static/rdkit/tables/index-table.html

=====================
Molecule Grid Support
=====================

Access searchable, interactive molecule grids from iterables of molecule objects,
and directly from ``DataFrame`` or ``Series`` in Pandas and Polars.

.. engine:: openeye

    .. image:: _static/molgrid_example.png
        :align: center

.. engine:: rdkit

    .. image:: _static/rdkit/molgrid_example.png
        :align: center

Contents
--------

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   installation
   quickstart

.. toctree::
   :maxdepth: 2
   :caption: User Guide

   rendering
   engines
   styles
   capabilities
   parity_gallery
   dataframes
   molgrid
   c3d
   configuration
   advanced_rendering
   migration-5
   migration-4

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/index

Indices and Tables
------------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
