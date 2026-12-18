DataFrame Integration
=====================

CNotebook provides seamless integration with `Pandas`_ and `Polars`_ DataFrames through
the ``chem`` accessor, enabling chemistry-aware operations on molecular data.

.. _Pandas: https://pandas.pydata.org/
.. _Polars: https://pola.rs/

Pandas Integration
------------------

Prerequisites
^^^^^^^^^^^^^

.. engine:: openeye

    .. code-block:: bash

        pip install "cnotebook[oepandas]"    # OpenEye molecules

.. engine:: rdkit

    .. code-block:: bash

        pip install "cnotebook[rdpandas]"    # RDKit molecules

.. engine:: openeye

    The examples in this section use OpenEye molecules; see `RDKit columns (rdpandas and rdpolars)`_
    for RDKit.

.. engine:: rdkit

    The examples in this section use RDKit molecules held in rdpandas ``rdmolecule`` columns.

Creating Molecule Columns
^^^^^^^^^^^^^^^^^^^^^^^^^

Convert SMILES strings to molecule objects:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepandas as oepd
        import pandas as pd

        df = pd.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "Molecule": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        })

        # Convert SMILES column to molecules (in place)
        df.chem.as_molecule("Molecule", inplace=True)

        # Display the DataFrame
        df

    You should see:

    .. raw:: html
        :file: _static/tables/dataframes-pandas-molecules.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import pandas as pd
        import rdpandas

        df = pd.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "Molecule": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        })

        # Convert SMILES column to molecules (in place)
        df.chem.as_molecule("Molecule", inplace=True)

        # Display the DataFrame
        df

    You should see:

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-molecules.html

.. note::
    Molecule columns automatically render as chemical structures when displaying
    the DataFrame. This also works for anything that returns a DataFrame, such
    as ``df.head()``.

Creating Query Columns
^^^^^^^^^^^^^^^^^^^^^^

.. engine:: openeye

    OEPandas query columns use ``QueryDtype`` and render through the same CNotebook
    depiction path as molecule columns:

    .. code-block:: python

        import cnotebook
        import oepandas as oepd
        import pandas as pd

        queries = pd.DataFrame({
            "Name": ["Alcohol query", "Nitrogen query"],
            "Query": ["[#6]-[#8]", "[#7]"],
        })

        queries.chem.as_query("Query", inplace=True)
        queries["Query"].chem.set_render_options(image_format="svg", title=False)
        queries

.. engine:: rdkit

    rdpandas query columns use ``QueryDtype`` and render through the same CNotebook
    depiction path as molecule columns:

    .. code-block:: python

        import cnotebook
        import pandas as pd
        import rdpandas

        queries = pd.DataFrame({
            "Name": ["Alcohol query", "Nitrogen query"],
            "Query": ["[#6]-[#8]", "[#7]"],
        })

        queries.chem.as_query("Query", inplace=True)
        queries["Query"].chem.set_render_options(image_format="svg", title=False)
        queries

Substructure Highlighting
^^^^^^^^^^^^^^^^^^^^^^^^^

.. engine:: openeye

    You can highlight a substructures within a DataFrame column using SMARTS. By default this uses ball-and-stick-style
    highlighting that supports overlapping matches, using the ``oechem.OEGetLightColors()`` scheme.

.. engine:: rdkit

    You can highlight substructures within a DataFrame column using SMARTS. By default this uses ball-and-stick-style
    highlighting that supports overlapping matches, cycling through the ``highlight_palette`` of the active style
    (eight light colours under the default ``openeye`` style preset; see :doc:`styles`).

.. code-block:: python

    # Highlight a single pattern using the DataFrame above
    df.Molecule.chem.highlight("c1ccccc1")  # Highlight benzene rings

    # Display the DataFrame
    df

Outputs:

.. engine:: openeye

    .. raw:: html
        :file: _static/tables/dataframes-pandas-highlight-a.html

.. engine:: rdkit

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-highlight-a.html

.. note::
    Highlighting persists until you remove it with ``df.chem.clear_formatting_rules()`` for a DataFrame or
    ``df["column_name"].chem.clear_formatting_rules()``.

You can also use any of the normal highlighting capabilities:

.. engine:: openeye

    .. code-block:: python

        # Remove the highlighting added above
        df["Molecule"].chem.clear_formatting_rules()

        # Highlight using normal stick highlighting
        df.Molecule.chem.highlight("c1ccccc1", style=oedepict.OEHighlightStyle_Stick, color=oechem.OELightBlue)

        # Display the DataFrame
        df

    .. raw:: html
        :file: _static/tables/dataframes-pandas-highlight-b.html

.. engine:: rdkit

    .. code-block:: python

        # Remove the highlighting added above
        df["Molecule"].chem.clear_formatting_rules()

        # Highlight using normal stick highlighting
        df.Molecule.chem.highlight("c1ccccc1", style="stick", color="#a0a0ff")  # Light blue

        # Display the DataFrame
        df

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-highlight-b.html

Finally, you can highlight a substructure based on the value in another column, rather than a fixed pattern:

.. code-block:: python

    # Remove the highlighting added above
    df["Molecule"].chem.clear_formatting_rules()

    # Add a different pattern for each row
    df["Pattern"] = ["cc", "cnc", "ncn"]

    # Highlight using that pattern with a slightly different style
    df = df.chem.highlight_using_column("Molecule", "Pattern")

    # Display the DataFrame
    df

.. engine:: openeye

    .. raw:: html
        :file: _static/tables/dataframes-pandas-highlight-c.html

.. engine:: rdkit

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-highlight-c.html

Note that this creates a new column with display objects instead of molecules.

.. engine:: openeye

    ``color`` gives every row the same highlight colour. To vary the colour per row, put the
    colours in a column of their own and name it with ``color_column``, which overrides
    ``color``. Colours are ``#RRGGBB`` strings, CSS colour names such as ``"red"``, or
    ``OEColor`` objects:

.. engine:: rdkit

    ``color`` gives every row the same highlight colour. To vary the colour per row, put the
    colours in a column of their own and name it with ``color_column``, which overrides
    ``color``. Colours are ``#RRGGBB`` strings, CSS colour names such as ``"red"``, or
    ``(r, g, b)`` tuples of integers:

.. code-block:: python

    # One colour per row, alongside the per-row pattern
    df["Pattern"] = ["cc", "cnc", "ncn"]
    df["Color"] = ["#ff0000", "#00aa00", "#0000ff"]

    df = df.chem.highlight_using_column("Molecule", "Pattern", color_column="Color")

Unlike the in-place pandas helpers, ``highlight_using_column`` defaults to
``inplace=False``: it copies the frame, adds the display column to the copy and returns
it, leaving the original untouched. Assign the result, as above, or pass ``inplace=True``.
The same parameter exists on the polars accessor, which always returns a new frame:

.. code-block:: python

    df = df.chem.highlight_using_column("smiles", "Pattern", color_column="Color")

Molecular Alignment
^^^^^^^^^^^^^^^^^^^

Align molecule depictions for visual comparison:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepandas as oepd

        # Read the example unaligned molecules
        df = oepd.read_sdf("examples/assets/rotations.sdf", no_title=True)

        # Rename the "Molecule" column to "Original" so that we can
        # see the original unaligned molecules
        df = df.rename(columns={"Molecule": "Original"})

        # Create a new molecule column called "Aligned" so that we can
        # see the aligned molecules
        df["Aligned"] = df.Original.chem.copy_molecules()

        # Align the depictions based on the first molecule
        # By default this does a path fingerprint-based alignment
        df.Aligned.chem.align_depictions("first")

        # Show the structures
        df.head()

    Outputs:

    .. raw:: html
        :file: _static/tables/dataframes-pandas-align.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import rdpandas as rdpd

        # Read the example unaligned molecules
        df = rdpd.read_sdf("examples/assets/rotations.sdf", no_title=True)

        # Rename the "Molecule" column to "Original" so that we can
        # see the original unaligned molecules
        df = df.rename(columns={"Molecule": "Original"})

        # Create a new molecule column called "Aligned" so that we can
        # see the aligned molecules
        df["Aligned"] = df.Original.chem.copy_molecules()

        # Align the depictions based on the first molecule
        # With a molecule reference this does an MCS-based alignment
        df.Aligned.chem.align_depictions("first")

        # Show the structures
        df.head()

    Outputs:

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-align.html

    The fingerprint aligner is not available with RDKit, so a molecule reference such as
    ``"first"`` aligns by maximum common substructure (MCS) instead. RDKit's MCS search can
    match differently from OpenEye's, so the aligned depictions may differ between the
    engines; see :doc:`capabilities`.


The ``align_depictions`` method accepts the following parameters:

.. engine:: openeye

    +---------------+------------------------------------------------------------------+-------------------+
    | Parameter     | Description                                                      | Default           |
    +===============+==================================================================+===================+
    | ``ref``       | Alignment reference. Can be:                                     | Required          |
    |               |                                                                  |                   |
    |               | - ``"first"`` - Use the first molecule as reference              |                   |
    |               | - ``oechem.OEMolBase`` - A molecule to use as reference          |                   |
    |               | - ``oechem.OESubSearch`` - A substructure search pattern         |                   |
    |               | - ``oechem.OEMCSSearch`` - A maximum common substructure search  |                   |
    |               | - ``str`` - A SMARTS pattern                                     |                   |
    +---------------+------------------------------------------------------------------+-------------------+
    | ``method``    | Alignment method. Can be:                                        | ``None`` (auto)   |
    |               |                                                                  |                   |
    |               | - ``"substructure"`` / ``"ss"`` - Substructure-based alignment   |                   |
    |               | - ``"mcss"`` - Maximum common substructure alignment             |                   |
    |               | - ``"fingerprint"`` / ``"fp"`` - Fingerprint-based alignment     |                   |
    |               | - ``None`` - Auto-detect based on ``ref`` type                   |                   |
    +---------------+------------------------------------------------------------------+-------------------+

.. engine:: rdkit

    +---------------+------------------------------------------------------------------+-------------------+
    | Parameter     | Description                                                      | Default           |
    +===============+==================================================================+===================+
    | ``ref``       | Alignment reference. Can be:                                     | Required          |
    |               |                                                                  |                   |
    |               | - ``"first"`` - Use the first molecule as reference              |                   |
    |               | - ``Chem.Mol`` - A molecule to use as reference                  |                   |
    |               | - A query ``Chem.Mol`` (from ``Chem.MolFromSmarts``) - A         |                   |
    |               |   substructure search pattern                                    |                   |
    |               | - ``str`` - A SMARTS pattern                                     |                   |
    +---------------+------------------------------------------------------------------+-------------------+
    | ``method``    | Alignment method. Can be:                                        | ``None`` (auto)   |
    |               |                                                                  |                   |
    |               | - ``"substructure"`` / ``"ss"`` - Substructure-based alignment   |                   |
    |               | - ``"mcss"`` - Maximum common substructure alignment             |                   |
    |               | - ``"fingerprint"`` / ``"fp"`` - Not available with RDKit;       |                   |
    |               |   raises ``EngineCapabilityError``                               |                   |
    |               | - ``None`` - Auto-detect based on ``ref`` type: MCS for a        |                   |
    |               |   molecule, substructure for a query or SMARTS pattern           |                   |
    +---------------+------------------------------------------------------------------+-------------------+

    RDKit has no search objects, so a query molecule or a SMARTS string selects substructure
    alignment and ``method="mcss"`` with a molecule reference selects MCS alignment (see :doc:`capabilities`).

``align_depictions`` returns an :class:`~cnotebook.core.columnops.AlignmentReport` saying
how many rows aligned and which did not; the Series keeps the last report as
``alignment_report``:

.. code-block:: python

    report = df.Aligned.chem.align_depictions("first")
    print(report.aligned, "of", report.total, "aligned; failed rows:", report.failed)

    # The same report, later
    report = df.Aligned.chem.alignment_report

Fingerprint Similarity
^^^^^^^^^^^^^^^^^^^^^^

Color molecules by similarity to a reference:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepandas as oepd
        from openeye import oechem, oedepict

        # Read the example EGFR molecule file
        df = oepd.read_smi("examples/assets/egfr.smi")

        # Use Gefitinib as a reference
        # We call oedepict.OEPrepareDepiction to give the SMILES string nice 2D coordinates
        gefitinib = oechem.OEGraphMol()
        oechem.OESmilesToMol(gefitinib, "COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")
        oedepict.OEPrepareDepiction(gefitinib)

        # Align all molecules to Gefitinib by their maximum common substructure
        df.Molecule.chem.align_depictions(gefitinib, method="mcss")

        # Show similarity to Gefitinib
        df.chem.fingerprint_similarity("Molecule", gefitinib, inplace=True)

        # Show just the fingerprint similarity
        df[["reference_similarity", "target_similarity"]]

    This will output aligned structures that are colored by fingerprint similarity for both the target and reference:

    .. raw:: html
        :file: _static/tables/dataframes-pandas-fingerprint.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import rdpandas as rdpd
        from rdkit import Chem

        # Read the example EGFR molecule file
        df = rdpd.read_smi("examples/assets/egfr.smi")

        # Use Gefitinib as a reference
        gefitinib = Chem.MolFromSmiles("COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")

        # Align all molecules to Gefitinib
        df.Molecule.chem.align_depictions(gefitinib)

        # Show similarity to Gefitinib (path fingerprints, the RDKit default)
        df.chem.fingerprint_similarity("Molecule", gefitinib, inplace=True)

        # Show just the fingerprint similarity
        df[["reference_similarity", "target_similarity"]]

    This will output aligned structures that are colored by fingerprint similarity for both the target and reference:

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-pandas-fingerprint.html

    With RDKit the default fingerprint is ``path``, and the molecules are aligned by MCS. The
    fingerprint bits, and with them the similarity values and the overlap colouring, differ
    from the OpenEye output; see :doc:`capabilities`. ``fptype="circular"`` selects Morgan
    fingerprints. ``fptype="maccs"`` gives RDKit's 167-bit MACCS keys, which yield a
    similarity value, but their bits cannot be traced back to bonds, so those depictions are
    neither overlap-coloured nor aligned.

Styling a Frame
^^^^^^^^^^^^^^^

``df.chem.style()`` returns a ``pandas.io.formats.style.Styler`` whose molecule cells are
rendered by CNotebook and whose other cells are escaped, so the whole pandas styling API
is available on a frame that contains molecules:

.. code-block:: python

    # Molecular weights of the five EGFR molecules above
    df["MW"] = [362.5, 249.3, 348.5, 248.3, 291.3]

    styler = df.chem.style()
    styler.background_gradient(subset=["MW"])

The Styler captures the frame and each column's render options at the moment it is
built: changes made to the frame or its render options afterwards show up only in a
Styler built after the change. Objects stored in cells are shared, so mutating one in
place does show.

``style()`` needs unique column labels, because ``Styler.format`` resolves its ``subset``
by label while the CNotebook adapters address columns by position; a frame with duplicate
labels raises ``ValueError``. Use :func:`~cnotebook.pandas_ext.render_dataframe` for such
a frame. A duplicate index is fine.

Polars Integration
------------------

Prerequisites
^^^^^^^^^^^^^

.. engine:: openeye

    .. code-block:: bash

        pip install "cnotebook[oepolars]"    # OpenEye molecules

.. engine:: rdkit

    .. code-block:: bash

        pip install "cnotebook[rdpolars]"    # RDKit molecules

.. engine:: openeye

    The examples in this section use OpenEye molecules; see `RDKit columns (rdpandas and rdpolars)`_
    for RDKit.

.. engine:: rdkit

    The examples in this section use RDKit molecules held in rdpolars ``rdmolecule`` columns.

Creating Molecule Columns
^^^^^^^^^^^^^^^^^^^^^^^^^

Convert SMILES strings to molecule objects:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepolars as oeplr
        import polars as pl

        df = pl.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "smiles": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        }).chem.as_molecule("smiles")

        # Display the DataFrame
        df

    This outputs the same styled DataFrame (depending on whether you are using Jupyter or Marimo):

    .. raw:: html
        :file: _static/tables/dataframes-polars-molecules.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import polars as pl
        import rdpolars as rdplr

        df = pl.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "smiles": ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        }).chem.as_molecule("smiles")

        # Display the DataFrame
        df

    This outputs the same styled DataFrame (depending on whether you are using Jupyter or Marimo):

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-polars-molecules.html

DataFrames display automatically in both Jupyter and Marimo when left as a bare statement at the end of a cell.

Reading Molecule Files
^^^^^^^^^^^^^^^^^^^^^^

Read molecules directly from files:

.. engine:: openeye

    .. code-block:: python

        # Read from SMILES file
        df = oeplr.read_smi("molecules.smi")

        # Read from SDF file
        df_sdf = oeplr.read_sdf("molecules.sdf")

.. engine:: rdkit

    .. code-block:: python

        # Read from SMILES file
        df = rdplr.read_smi("molecules.smi")

        # Read from SDF file
        df_sdf = rdplr.read_sdf("molecules.sdf")

Substructure Highlighting
^^^^^^^^^^^^^^^^^^^^^^^^^

.. engine:: openeye

    Substructure highlighting must be done at the DataFrame level in Polars due to its architecture. It works exactly
    the same way as Pandas otherwise. By default this uses ball-and-stick-style highlighting that supports overlapping
    matches, using the ``oechem.OEGetLightColors()`` scheme.

.. engine:: rdkit

    Substructure highlighting must be done at the DataFrame level in Polars due to its architecture. It works exactly
    the same way as Pandas otherwise. By default this uses ball-and-stick-style highlighting that supports overlapping
    matches, cycling through the ``highlight_palette`` of the active style (eight light colours under the default
    ``openeye`` style preset; see :doc:`styles`).

.. code-block:: python

    # Highlight a single pattern using the DataFrame above
    df = df.chem.highlight("smiles", "c1ccccc1")  # Highlight benzene rings

    # Display the DataFrame
    df

Outputs:

.. engine:: openeye

    .. raw:: html
        :file: _static/tables/dataframes-polars-highlight-a.html

.. engine:: rdkit

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-polars-highlight-a.html

.. note::
    Highlighting persists until you remove it with ``df = df.chem.clear_formatting_rules()``, which
    returns a new frame like every other polars accessor method.

Finally, you can highlight a substructure based on the value in another column, rather than a fixed pattern:

.. code-block:: python

    # Remove the highlighting added above
    df = df.chem.clear_formatting_rules()

    # Add a column with patterns to highlight
    df = df.with_columns(
        pl.Series("Pattern", ["cc", "cnc", "ncn"])
    )

    # Highlight each row using the Pattern column
    df = df.chem.highlight_using_column("smiles", "Pattern")

    # Display the DataFrame
    df

.. engine:: openeye

    .. raw:: html
        :file: _static/tables/dataframes-polars-highlight-b.html

.. engine:: rdkit

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-polars-highlight-b.html

Molecular Alignment
^^^^^^^^^^^^^^^^^^^

Align molecule depictions:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepolars as oepl

        # Read the example unaligned molecules
        df = oepl.read_sdf("examples/assets/rotations.sdf", no_title=True)

        # # Rename the "Molecule" column to "Original" so that we can
        # # see the original unaligned molecules
        df = df.rename({"Molecule": "Original"})

        # # Create a new molecule column called "Aligned" so that we can
        # # see the aligned molecules
        df = df.chem.copy_molecules("Original", "Aligned")

        # Align the depictions based on the first molecule
        # By default this does a path fingerprint-based alignment
        df = df.chem.align_depictions("Aligned", "first")

        # Show the structures
        df.head()

    This will output:

    .. raw:: html
        :file: _static/tables/dataframes-polars-align.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import rdpolars as rdplr

        # Read the example unaligned molecules
        df = rdplr.read_sdf("examples/assets/rotations.sdf", no_title=True)

        # Rename the "Molecule" column to "Original" so that we can
        # see the original unaligned molecules
        df = df.rename({"Molecule": "Original"})

        # Create a new molecule column called "Aligned" so that we can
        # see the aligned molecules
        df = df.chem.copy_molecules("Original", "Aligned")

        # Align the depictions based on the first molecule
        # With a molecule reference this does an MCS-based alignment
        df = df.chem.align_depictions("Aligned", "first")

        # Show the structures
        df.head()

    This will output:

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-polars-align.html

    The fingerprint aligner is not available with RDKit, so a molecule reference such as
    ``"first"`` aligns by maximum common substructure (MCS) instead. RDKit's MCS search can
    match differently from OpenEye's, so the aligned depictions may differ between the
    engines; see :doc:`capabilities`.

The ``align_depictions`` method accepts the following parameters:

.. engine:: openeye

    +---------------+------------------------------------------------------------------+-------------------+
    | Parameter     | Description                                                      | Default           |
    +===============+==================================================================+===================+
    | ``ref``       | Alignment reference. Can be:                                     | Required          |
    |               |                                                                  |                   |
    |               | - ``"first"`` - Use the first molecule as reference              |                   |
    |               | - ``oechem.OEMolBase`` - A molecule to use as reference          |                   |
    |               | - ``oechem.OESubSearch`` - A substructure search pattern         |                   |
    |               | - ``oechem.OEMCSSearch`` - A maximum common substructure search  |                   |
    |               | - ``str`` - A SMARTS pattern                                     |                   |
    +---------------+------------------------------------------------------------------+-------------------+
    | ``method``    | Alignment method. Can be:                                        | ``None`` (auto)   |
    |               |                                                                  |                   |
    |               | - ``"substructure"`` / ``"ss"`` - Substructure-based alignment   |                   |
    |               | - ``"mcss"`` - Maximum common substructure alignment             |                   |
    |               | - ``"fingerprint"`` / ``"fp"`` - Fingerprint-based alignment     |                   |
    |               | - ``None`` - Auto-detect based on ``ref`` type                   |                   |
    +---------------+------------------------------------------------------------------+-------------------+

.. engine:: rdkit

    +---------------+------------------------------------------------------------------+-------------------+
    | Parameter     | Description                                                      | Default           |
    +===============+==================================================================+===================+
    | ``ref``       | Alignment reference. Can be:                                     | Required          |
    |               |                                                                  |                   |
    |               | - ``"first"`` - Use the first molecule as reference              |                   |
    |               | - ``Chem.Mol`` - A molecule to use as reference                  |                   |
    |               | - A query ``Chem.Mol`` (from ``Chem.MolFromSmarts``) - A         |                   |
    |               |   substructure search pattern                                    |                   |
    |               | - ``str`` - A SMARTS pattern                                     |                   |
    +---------------+------------------------------------------------------------------+-------------------+
    | ``method``    | Alignment method. Can be:                                        | ``None`` (auto)   |
    |               |                                                                  |                   |
    |               | - ``"substructure"`` / ``"ss"`` - Substructure-based alignment   |                   |
    |               | - ``"mcss"`` - Maximum common substructure alignment             |                   |
    |               | - ``"fingerprint"`` / ``"fp"`` - Not available with RDKit;       |                   |
    |               |   raises ``EngineCapabilityError``                               |                   |
    |               | - ``None`` - Auto-detect based on ``ref`` type: MCS for a        |                   |
    |               |   molecule, substructure for a query or SMARTS pattern           |                   |
    +---------------+------------------------------------------------------------------+-------------------+

    RDKit has no search objects, so a query molecule or a SMARTS string selects substructure
    alignment and ``method="mcss"`` with a molecule reference selects MCS alignment (see :doc:`capabilities`).

The frame keeps the outcome of the last alignment of each column as an
:class:`~cnotebook.core.columnops.AlignmentReport`:

.. code-block:: python

    df = df.chem.align_depictions("Aligned", "first")
    report = df.chem.alignment_report("Aligned")
    print(report.aligned, "of", report.total, "aligned; failed rows:", report.failed)

Fingerprint Similarity
^^^^^^^^^^^^^^^^^^^^^^

Color molecules by similarity:

.. engine:: openeye

    .. code-block:: python

        import cnotebook
        import oepolars as oepl
        from openeye import oechem, oedepict

        # Read the example EGFR molecule file
        df = oepl.read_smi("examples/assets/egfr.smi")

        # Use Gefitinib as a reference
        # We call oedepict.OEPrepareDepiction to give the SMILES string nice 2D coordinates
        gefitinib = oechem.OEGraphMol()
        oechem.OESmilesToMol(gefitinib, "COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")
        oedepict.OEPrepareDepiction(gefitinib)

        # Align all molecules to Gefitinib by their maximum common substructure
        df = df.chem.align_depictions("Molecule", gefitinib, method="mcss")

        # Show similarity to Gefitinib
        df = df.chem.fingerprint_similarity("Molecule", gefitinib)

        # Show just the fingerprint similarity
        df[["reference_similarity", "target_similarity"]]

    This outputs:

    .. raw:: html
        :file: _static/tables/dataframes-polars-fingerprint.html

.. engine:: rdkit

    .. code-block:: python

        import cnotebook
        import rdpolars as rdplr
        from rdkit import Chem

        # Read the example EGFR molecule file
        df = rdplr.read_smi("examples/assets/egfr.smi")

        # Use Gefitinib as a reference
        gefitinib = Chem.MolFromSmiles("COc1cc2c(cc1OCCCN3CCOCC3)c(ncn2)Nc4ccc(c(c4)Cl)F")

        # Align all molecules to Gefitinib
        df = df.chem.align_depictions("Molecule", gefitinib)

        # Show similarity to Gefitinib (path fingerprints, the RDKit default)
        df = df.chem.fingerprint_similarity("Molecule", gefitinib)

        # Show just the fingerprint similarity
        df[["reference_similarity", "target_similarity"]]

    This outputs:

    .. raw:: html
        :file: _static/rdkit/tables/dataframes-polars-fingerprint.html

    With RDKit the default fingerprint is ``path``, and the molecules are aligned by MCS. The
    fingerprint bits, and with them the similarity values and the overlap colouring, differ
    from the OpenEye output; see :doc:`capabilities`. ``fptype="circular"`` selects Morgan
    fingerprints. ``fptype="maccs"`` gives RDKit's 167-bit MACCS keys, which yield a
    similarity value, but their bits cannot be traced back to bonds, so those depictions are
    neither overlap-coloured nor aligned.

Concatenating Frames
^^^^^^^^^^^^^^^^^^^^

A molecule column's polars dtype carries a token identifying the render settings applied
to it, so two frames whose molecule columns were given different settings have different
dtypes and cannot be concatenated:

.. code-block:: python

    left = left.chem.set_render_options("mol", width=300)

    pl.concat([left, right])

raises:

.. engine:: openeye

    .. code-block:: text

        polars.exceptions.SchemaError: type Extension(PyExtensionType(name='molecule'), Object)
        is incompatible with expected type Extension(PyExtensionType(name='molecule',
        metadata='4731ee...'), Object)

.. engine:: rdkit

    .. code-block:: text

        polars.exceptions.SchemaError: type Extension(PyExtensionType(name='rdmolecule'), Object)
        is incompatible with expected type Extension(PyExtensionType(name='rdmolecule',
        metadata='049962...'), Object)

Clear the settings on both sides before concatenating, then apply them to the result:

.. code-block:: python

    combined = pl.concat([
        left.chem.reset_depictions("mol"),
        right.chem.reset_depictions("mol"),
    ])
    combined = combined.chem.set_render_options("mol", width=300)

Applying the render options after the concatenation keeps one token across the whole
result. ``vstack`` is subject to the same rule.

.. engine:: openeye

    See :doc:`migration-4` (M23).

.. engine:: rdkit

    RDKit columns follow the same rule.

RDKit columns (rdpandas and rdpolars)
-------------------------------------

.. engine:: rdkit
    :unpaired:

    .. _rdkit-dataframe-columns:

    rdpandas and rdpolars hold RDKit ``Chem.Mol`` objects in ``rdmolecule`` columns. The ``.chem``
    methods shown above work on these columns as they do on OpenEye columns: rendering,
    highlighting, alignment, fingerprint similarity and MolGrid. What each method does on RDKit
    is listed in :doc:`capabilities`.

    **Pandas:**

    .. code-block:: python

        import cnotebook
        import pandas as pd
        import rdpandas
        from rdkit import Chem

        smiles = ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        df = pd.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "Molecule": pd.Series([Chem.MolFromSmiles(s) for s in smiles], dtype="rdmolecule"),
        })

        # Highlight aromatic nitrogens (in place)
        df.Molecule.chem.highlight("n")

        df

    **Polars:**

    .. code-block:: python

        import cnotebook
        import polars as pl
        import rdpolars
        from rdkit import Chem

        smiles = ["c1ccccc1", "c1cnccc1", "n1cnccc1"]
        df = pl.DataFrame({
            "Name": ["Benzene", "Pyridine", "Pyrimidine"],
            "Molecule": pl.Series([Chem.MolFromSmiles(s) for s in smiles], dtype=rdpolars.MoleculeType()),
        })

        # Highlight aromatic nitrogens (returns a new frame)
        df = df.chem.highlight("Molecule", "n")

        df

One frame can hold OpenEye and RDKit molecule columns, and it renders as usual. A ``.chem``
call that spans molecule columns of both toolkits raises ``MixedToolkitError`` (a
``TypeError``); call it on each toolkit's columns separately. Catch the error through
``chem_namespace_errors("pandas")`` (imported from oepandas or rdpandas) or
``pd.Series.chem.MixedToolkitError`` (see
:doc:`migration-5`, N10). A cross-toolkit reference, such as a query or an alignment
reference from the other toolkit, raises ``cnotebook.core.errors.MixedToolkitError``
instead, which is not the namespace's class and is caught on neither route above; catch
``cnotebook.core.errors.MixedToolkitError`` for those, or ``TypeError``, which both
classes are.

MolGrid from DataFrames
-----------------------

Create interactive molecule grids from DataFrames:

**Pandas:**

.. engine:: openeye

    .. code-block:: python

        from cnotebook import MolGrid
        import oepandas as oepd

        # Read the example EGFR molecule file
        df = oepd.read_smi("examples/assets/egfr.smi")

        # 1. Create a molecule grid with all data
        grid = df.chem.molgrid("Molecule")

        # 2. Create a molecule grid with only the molecule series (no data)
        # grid = df["Molecule"].chem.molgrid()

        # Display the grid
        grid.display()

    This outputs:

    .. image:: _static/pandas_molgrid.png
        :align: center

.. engine:: rdkit

    .. code-block:: python

        from cnotebook import MolGrid
        import rdpandas as rdpd

        # Read the example EGFR molecule file
        df = rdpd.read_smi("examples/assets/egfr.smi")

        # 1. Create a molecule grid with all data
        grid = df.chem.molgrid("Molecule")

        # 2. Create a molecule grid with only the molecule series (no data)
        # grid = df["Molecule"].chem.molgrid()

        # Display the grid
        grid.display()

    This outputs:

    .. image:: _static/rdkit/pandas_molgrid.png
        :align: center

    The grid holds the same molecules in the same order as with OpenEye, but RDKit computes
    their 2D coordinates, so the depictions differ from the OpenEye ones; see
    :doc:`capabilities`.

**Polars:**

.. engine:: openeye

    The exact same code works above, just swap out ``oepandas`` for ``oepolars``:

    .. code-block:: python

        from cnotebook import MolGrid
        import oepolars as oepl

        # Read the example EGFR molecule file
        df = oepl.read_smi("examples/assets/egfr.smi")

        # 1. Create a molecule grid with all data
        grid = df.chem.molgrid("Molecule")

        # 2. Create a molecule grid with only the molecule series (no data)
        # grid = df["Molecule"].chem.molgrid()

        # Display the grid
        grid.display()

.. engine:: rdkit

    The exact same code works above, just swap out ``rdpandas`` for ``rdpolars``:

    .. code-block:: python

        from cnotebook import MolGrid
        import rdpolars as rdplr

        # Read the example EGFR molecule file
        df = rdplr.read_smi("examples/assets/egfr.smi")

        # 1. Create a molecule grid with all data
        grid = df.chem.molgrid("Molecule")

        # 2. Create a molecule grid with only the molecule series (no data)
        # grid = df["Molecule"].chem.molgrid()

        # Display the grid
        grid.display()

You should get the exact same molecule grid as with Pandas.

Series accessors and the source frame
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

A grid built from a Series has only the molecules, so its cards carry no data fields and
``selection_frame()`` has nothing to return. The pandas Series accessor takes a ``frame``
argument to supply the rest of the columns:

.. code-block:: python

    # The grid knows about every column of df, not just the molecules
    grid = df["Molecule"].chem.molgrid(frame=df)

This replaces the automatic DataFrame discovery of earlier releases, which guessed the
frame a Series came from. The polars Series accessor has no ``frame`` argument; use the
frame-level accessor, ``df.chem.molgrid("Molecule")``, which is equivalent.

See the :ref:`molgrid-class` documentation for more details on MolGrid features.

Row Limits
----------

A rendered table follows the display limits of its library rather than drawing every
molecule. A pandas frame longer than ``pandas.options.display.max_rows`` shows
``display.min_rows`` rows around an ellipsis, exactly as pandas prints it, and a polars
frame shows the ``tbl_rows`` configured through ``pl.Config``. The renderers take a
``max_rows`` argument for one call: ``0`` (or any value at or below zero) renders every
row, and a positive value is an explicit row budget.

.. code-block:: python

    from cnotebook import render_dataframe, render_polars_dataframe

    html = render_dataframe(df, max_rows=0)               # every row of a pandas frame
    html = render_polars_dataframe(polars_df, max_rows=50)  # at most 50 rows of a polars frame

Best Practices
--------------

1. **Memory Management**: For large datasets, consider using molecule indices
   rather than storing full molecule objects in memory.

2. **Performance**: Use PNG format for faster rendering of large DataFrames.
   SVG provides better quality but may be slower for many molecules.

3. **Column Naming**: Use descriptive column names and avoid conflicts with
   reserved names like "Molecule" when possible.

4. **Lazy Evaluation**: When using Polars, take advantage of lazy evaluation
   for complex operations on large datasets.
