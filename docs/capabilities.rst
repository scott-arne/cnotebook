RDKit Capabilities
==================

This page lists what the RDKit engine does at CNotebook 5.0, compared with the OpenEye engine.
Four rules decide how a difference shows up:

1. Same feature, results differ by nature (2D coordinates, fingerprint bits, MCS results, 3D
   conformers): runs without a warning; listed in the capability matrix.
2. A default that names an OpenEye-only choice adapts per engine as documented (``fptype=None``:
   ``tree`` on OpenEye, ``path`` on RDKit; fingerprint aligner as the default for a molecule
   reference becomes MCS on RDKit).
3. A rendering option with no exact RDKit equivalent falls back to the nearest look with one
   ``CNotebookWarning`` per option per session.
4. An explicit request for an OpenEye-only computation, format or type raises
   ``EngineCapabilityError`` when it reaches the RDKit engine, and ``EngineUnavailableError`` when
   only OpenEye could serve it and OpenEye is not installed.

Capability matrix
-----------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Capability
     - RDKit at 5.0
   * - Molecule depiction, titles, placeholders, sizing, HiDPI, PNG/SVG
     - equivalent under the ``openeye`` style (tolerances in :doc:`parity_gallery`)
   * - SMARTS highlighting: stick, ball-and-stick, color, overlay ball-and-stick, lasso
     - equivalent
   * - Cogwheel highlight
     - ball-and-stick with a warning (rule 3)
   * - Fingerprint-overlap bond colouring
     - ``path`` and ``circular``; ``maccs`` not attributable
   * - Substructure and MCS alignment
     - equivalent; MCS is RDKit's search with a 2 s default timeout, using the best result found
       if the timeout expires
   * - Approximate MCS
     - not available; RDKit's search with the timeout rule above is used
   * - Fingerprint aligner
     - ``EngineCapabilityError`` when requested; MCS is the default for a molecule reference
   * - Fingerprints ``path``, ``circular``
     - available; bits differ from OpenEye
   * - Fingerprint ``maccs``
     - available; RDKit 167-bit keys
   * - Fingerprints ``tree``, ``lingo``; OpenEye atom/bond type masks
     - ``EngineCapabilityError``
   * - SMARTS search
     - available; RDKit aromaticity model, documented differences
   * - Query molecules
     - available (Mol with query atoms)
   * - Orientation ``horizontal``, ``vertical``
     - available (cnotebook rotation)
   * - ``recalculate_depiction_coordinates`` options
     - available
   * - Loading SMILES, InChI, SDF, MOL, PDB
     - available
   * - Loading MOL2
     - limited to what RDKit parses
   * - Loading OEB; reading or writing OEDB, OEDU
     - ``EngineCapabilityError``
   * - Design units (display, columns, C3D, ``load_design_unit``)
     - OpenEye only
   * - C3D molecules and conformers
     - available; ETKDGv3 replaces Omega
   * - C3D ``OEScalarGrid`` maps
     - OpenEye only; file-path maps work on both
   * - MolGrid (render, search, selection, export, clusters)
     - available
   * - DataFrames (pandas, polars)
     - available through rdpandas/rdpolars (see :doc:`dataframes`)
   * - Display callbacks
     - available; receive ``RDKitDisplay`` (see :doc:`engines`)

Results that differ by engine
-----------------------------

These differences follow rule 1 and run without a warning:

- RDKit's MCS can align molecules that OEChem's MCS does not. For example, ethanol aligns onto
  phenol by its C-O bond on RDKit, while OpenEye's MCS does not align it.
- The default fingerprint (``fptype=None``) is ``tree`` on OpenEye and ``path`` on RDKit, so
  similarity values for the same pair of molecules differ between engines.
- RDKit SVG output draws placeholder and title text as glyph outlines. It looks the same as the
  OpenEye output, but the label text cannot be searched or selected in RDKit SVG.

What the errors mean
--------------------

``EngineCapabilityError`` means the RDKit engine received a request only OpenEye can serve, such as
``fptype="tree"`` or ``load_molecules("x.oeb")``. ``EngineUnavailableError`` means only OpenEye could
serve the request and OpenEye is not installed. A rendering option without an exact RDKit equivalent
(cogwheel highlighting, square orientation) falls back to the nearest look and warns once per session.
