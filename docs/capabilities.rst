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

Where the engines draw differently
----------------------------------

These differences are known and measured; none is a bug, and each paragraph says what to do about it where there is something to do.

Aligning an existing display re-lays out the picture on RDKit and leaves it unchanged on OpenEye. When an aligner
moves the atoms of a display that already exists, RDKit redraws the canvas and bond length for the moved molecule,
while OpenEye keeps the atom positions the display was built with, as in 4.x. When both engines must show the same
picture, align the molecule or column first, then display it.

With an unreadable first SDF record, OpenEye ``load_molecule`` returns a later record, because its reader skips
records it cannot parse with only a printed warning. RDKit raises instead, so a caller reading the first record never gets a
later one in its place. Make the first record readable.

With ``bond_width_scaling`` on, RDKit halos scale with the drawing by RDKit's own rule rather than OpenEye's, so
they can be up to about 20% off OpenEye, and the lasso band does not follow the scaled stroke. Under ``auto_scale``,
strokes can differ by 1 px because RDKit
draws a slightly shorter bond. For the ``color`` highlight style, whose halo is a stroke, a probe of one molecule
found the RDKit halo 12.5% wider than OpenEye's at structure scales 1.0 and 1.25 (4.5 px against 4.0 px), 3.8% wider at
3.0, and equal at 0.8, 1.5 and 2.0. With ``bond_width_scaling`` off the halos were equal (3.0 px) at every scale probed,
so turn it off for highlighted output when the halo width matters. The other highlight styles draw filled halos and
were not measured.

The choice between a square minimum canvas and the 50 px minimum is hand-fitted on RDKit, so near OpenEye's switch
point at non-default scales the canvas differs. OCCO and CC(C)O are affected, and n-methylpyridinium at structure
scale 0.6 is -10.7%. Give an explicit width and height when the exact size matters.

Title gaps widened as RDKit canvases grew toward OpenEye's. Capsaicin ``title_bottom`` went from +2.00 to +2.10 px,
and the gaps of atp, atorvastatin and penicillin-g widened too. The gaps are sub-pixel to two pixels, so no action
is needed.

With one or both sides set under ``auto_scale``, the boxed extent changes the fitted RDKit bond length, so the
drawing is unchanged only on the default-scale path; with a side set, the result moves toward OpenEye. Leave width and
height unset, or set both, to compare the engines.

A callback that swaps in a much larger labelled molecule can put ink past the canvas through RDKit's own fit, which
uses a fixed font and shrinking bonds, as the fallback for a canvas that is too small does. Size the canvas for the
molecule the callback produces, or have the callback annotate the molecule rather than replace it.

Any highlight shrinks the RDKit structure by 6-17%, where OpenEye keeps its scale, because RDKit fits the highlight
circles into the panel as well. Compare plain and highlighted drawings only on the same engine.


What the errors mean
--------------------

``EngineCapabilityError`` means the RDKit engine received a request only OpenEye can serve, such as
``fptype="tree"`` or ``load_molecules("x.oeb")``. ``EngineUnavailableError`` means only OpenEye could
serve the request and OpenEye is not installed. A rendering option without an exact RDKit equivalent
(cogwheel highlighting, square orientation) falls back to the nearest look and warns once per session.
