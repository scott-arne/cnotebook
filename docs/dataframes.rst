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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th>Name</th>
              <th style="min-width: 0.0;">Molecule</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td>Benzene</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 12:59:39 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td>Pyridine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 12:59:39 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td>Pyrimidine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 12:59:39 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th>Name</th>
              <th style="min-width: 0.0;">Molecule</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td>Benzene</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:25:15 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="80.48" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="80.48" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="132.61" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.39" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td>Pyridine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:25:15 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td>Pyrimidine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:25:15 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th>Name</th>
              <th style="min-width: 0.0;">Molecule</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td>Benzene</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:41:28 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="#a0a0ff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td>Pyridine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:41:28 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td>Pyrimidine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:41:28 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th>Name</th>
              <th style="min-width: 0.0;">Molecule</th>
              <th>Pattern</th>
              <th style="min-width: 200.0;">highlighted_substructures</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td>Benzene</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td>
              <td>cc</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="#e5c49b" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="#f2ef9b" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="#dae387" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="#b6d9ab" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="#a1d2b6" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <path d="M 80.48 98.80 L 80.48 92.80 A 6.00 6.00 0 0 1 85.68 95.80 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 85.68 95.80 A 6.00 6.00 0 0 1 85.68 101.80 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 98.80 L 85.68 101.80 A 6.00 6.00 0 0 1 80.48 104.80 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 80.48 104.80 A 6.00 6.00 0 0 1 75.29 101.80 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 98.80 L 75.29 101.80 A 6.00 6.00 0 0 1 75.29 95.80 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 75.29 95.80 A 6.00 6.00 0 0 1 80.48 92.80 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 80.48 115.42 A 6.00 6.00 0 0 1 85.68 118.42 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 85.68 118.42 A 6.00 6.00 0 0 1 85.68 124.42 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 80.48 121.42 L 85.68 124.42 A 6.00 6.00 0 0 1 80.48 127.42 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 80.48 127.42 A 6.00 6.00 0 0 1 75.29 124.42 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 80.48 121.42 L 75.29 124.42 A 6.00 6.00 0 0 1 75.29 118.42 z" &nbsp;&nbsp;fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 75.29 118.42 A 6.00 6.00 0 0 1 80.48 115.42 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 100.00 126.61 A 6.00 6.00 0 0 1 105.20 129.61 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 105.20 129.61 A 6.00 6.00 0 0 1 105.20 135.61 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 100.00 132.61 L 105.20 135.61 A 6.00 6.00 0 0 1 100.00 138.61 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 100.00 138.61 A 6.00 6.00 0 0 1 94.80 135.61 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 100.00 132.61 L 94.80 135.61 A 6.00 6.00 0 0 1 94.80 129.61 z" &nbsp;&nbsp;fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 94.80 129.61 A 6.00 6.00 0 0 1 100.00 126.61 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 119.52 121.42 L 119.52 115.42 A 6.00 6.00 0 0 1 124.71 118.42 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 119.52 121.42 L 124.71 118.42 A 6.00 6.00 0 0 1 124.71 124.42 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 121.42 L 124.71 124.42 A 6.00 6.00 0 0 1 119.52 127.42 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 119.52 121.42 L 119.52 127.42 A 6.00 6.00 0 0 1 114.32 124.42 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 121.42 L 114.32 124.42 A 6.00 6.00 0 0 1 114.32 118.42 z" &nbsp;&nbsp;fill="#dae387"></path>
        <path d="M 119.52 121.42 L 114.32 118.42 A 6.00 6.00 0 0 1 119.52 115.42 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 119.52 92.80 A 6.00 6.00 0 0 1 124.71 95.80 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 124.71 95.80 A 6.00 6.00 0 0 1 124.71 101.80 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <path d="M 119.52 98.80 L 124.71 101.80 A 6.00 6.00 0 0 1 119.52 104.80 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 119.52 104.80 A 6.00 6.00 0 0 1 114.32 101.80 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <path d="M 119.52 98.80 L 114.32 101.80 A 6.00 6.00 0 0 1 114.32 95.80 z" &nbsp;&nbsp;fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 114.32 95.80 A 6.00 6.00 0 0 1 119.52 92.80 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 100.00 81.39 A 6.00 6.00 0 0 1 105.20 84.39 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 105.20 84.39 A 6.00 6.00 0 0 1 105.20 90.39 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 105.20 90.39 A 6.00 6.00 0 0 1 100.00 93.39 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 100.00 93.39 A 6.00 6.00 0 0 1 94.80 90.39 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 94.80 90.39 A 6.00 6.00 0 0 1 94.80 84.39 z" &nbsp;&nbsp;fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 94.80 84.39 A 6.00 6.00 0 0 1 100.00 81.39 z" &nbsp;&nbsp;fill="#a1d2b6"></path>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td>Pyridine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
              <td>cnc</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="80.48" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.39" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="87.39" x2="119.52" y2="98.80" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="94.74" y2="90.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="105.26" y1="90.46" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td>Pyrimidine</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
              <td>ncn</td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 14:47:29 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="119.52" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.81" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.38" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.81" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.81" x2="100.00" y2="87.38" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="115.33" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.81" x2="105.26" y2="90.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.07" y1="100.95" x2="100.80" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        <text x="100.00" y="90.35" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th style="min-width: 0.0;">Original</th>
              <th style="min-width: 0.0;">Aligned</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="51.29" y1="110.00" x2="51.29" y2="104.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.29" y1="110.00" x2="51.29" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.89" y1="110.00" x2="55.89" y2="102.35" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.89" y1="110.00" x2="55.89" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.29" y1="121.25" x2="70.77" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="132.50" x2="90.26" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="71.59" y1="126.72" x2="84.84" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="121.25" x2="90.26" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="98.75" x2="70.77" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="84.84" y1="100.93" x2="71.59" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.03" y1="93.13" x2="70.77" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.03" y1="93.13" x2="56.56" y2="95.70" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="121.25" x2="109.74" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="132.50" x2="129.23" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.56" y1="126.72" x2="123.81" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="121.25" x2="129.23" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="98.75" x2="109.74" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.81" y1="100.93" x2="110.56" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="87.50" x2="90.26" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="98.75" x2="148.71" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.29" y="101.72" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.97" y1="110.14" x2="55.95" y2="102.47" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.97" y1="110.14" x2="55.99" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.40" y1="121.42" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="71.77" y1="126.81" x2="84.96" y2="119.15" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="84.89" y1="100.94" x2="71.66" y2="93.26" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.56" y1="126.75" x2="123.81" y2="119.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.21" y1="121.39" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.81" y1="100.97" x2="110.58" y2="93.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="70.77" y1="98.75" x2="70.77" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.37" y1="102.35" x2="75.37" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="90.26" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="132.50" x2="109.74" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="91.08" y1="126.72" x2="104.32" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="98.75" x2="90.26" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="104.32" y1="100.93" x2="91.08" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="87.50" x2="70.77" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="126.87" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="126.87" x2="143.44" y2="124.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="122.89" x2="130.05" y2="126.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="122.89" x2="143.30" y2="119.07" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="115.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="98.75" x2="129.23" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="143.30" y1="100.93" x2="130.05" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="87.50" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="51.29" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="148.71" y="124.22" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="129.21" y1="121.39" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.62" y1="117.77" x2="124.64" y2="102.44" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.00" y1="93.20" x2="95.75" y2="100.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.77" y1="119.14" x2="108.93" y2="126.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="70.05" y2="93.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="56.78" y2="101.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.40" y1="121.42" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.81" y1="119.22" x2="70.12" y2="126.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="70.77" y1="98.75" x2="70.77" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.37" y1="102.35" x2="75.37" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="90.26" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="132.50" x2="109.74" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="91.08" y1="126.72" x2="104.32" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="98.75" x2="90.26" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="104.32" y1="100.93" x2="91.08" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="87.50" x2="70.77" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="132.50" x2="148.71" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="130.05" y1="126.72" x2="143.30" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="104.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="93.13" x2="143.44" y2="95.70" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="93.13" x2="129.23" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="97.11" x2="143.30" y2="100.93" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="97.11" x2="130.05" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="87.50" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="98.75" x2="51.29" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="148.71" y="101.72" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
              <td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" &nbsp;&nbsp;="" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Jan 29 21:37:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="129.25" y1="98.83" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.64" y1="102.44" x2="124.62" y2="117.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.21" y1="121.39" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.93" y1="126.75" x2="95.77" y2="119.14" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.75" y1="100.93" x2="109.00" y2="93.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.12" y1="126.81" x2="56.81" y2="119.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="56.78" y2="101.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="70.05" y2="93.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.86" y1="87.48" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">&nbsp;&nbsp;N </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe">
          <thead>
            <tr style="text-align: right;">
              <th></th>
              <th>reference_similarity</th>
              <th>target_similarity</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>0</th>
              <td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#72b800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#b2d900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#cde600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#d5ea00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#3c9e00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#269200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#269200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#9ccd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#e4f100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td>
              <td><div style="width:223px;height:153px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 223.00 153.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="223.00" height="153.00" fill="white"></rect>
        <line x1="141.71" y1="137.30" x2="162.87" y2="145.28" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="138.12" y2="115.09" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.12" y1="115.09" x2="155.48" y2="100.78" stroke="#f3f900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="155.48" y1="100.78" x2="176.64" y2="108.76" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="180.44" y2="131.05" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="180.44" y1="131.05" x2="162.87" y2="145.28" stroke="#f3f900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="194.00" y2="94.45" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="194.00" y1="94.45" x2="190.29" y2="72.25" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="207.73" y2="57.77" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="169.18" y2="64.28" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="151.84" y2="78.82" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="165.41" y2="41.97" stroke="#359a00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="144.25" y2="34.21" stroke="#40a000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.25" y1="34.21" x2="126.88" y2="48.53" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="130.68" y2="70.84" stroke="#c9e400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="130.68" y1="70.84" x2="151.84" y2="78.82" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="105.79" y2="40.68" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="105.79" y1="40.68" x2="88.45" y2="55.01" stroke="#c5e200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.45" y1="55.01" x2="92.20" y2="77.20" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.20" y1="77.20" x2="74.85" y2="91.54" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="74.85" y1="91.54" x2="53.77" y2="83.69" stroke="#168b00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.77" y1="83.69" x2="49.88" y2="61.41" stroke="#1a8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.77" y1="83.69" x2="36.26" y2="97.99" stroke="#1a8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="36.26" y1="97.99" x2="15.06" y2="90.10" stroke="#81c000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="15.06" y1="90.10" x2="11.38" y2="67.91" stroke="#d8ec00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="11.38" y1="67.91" x2="28.68" y2="53.52" stroke="#d8ec00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.68" y1="53.52" x2="49.88" y2="61.41" stroke="#81c000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="182.75" y2="27.63" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="182.75" y1="27.63" x2="203.96" y2="35.46" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="203.96" y1="35.46" x2="207.73" y2="57.77" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="162.87" y2="145.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="146.72" y1="134.28" x2="161.11" y2="139.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="138.12" y2="115.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.12" y1="115.09" x2="155.48" y2="100.78" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="143.83" y1="116.35" x2="155.63" y2="106.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="155.48" y1="100.78" x2="176.64" y2="108.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="180.44" y2="131.05" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.72" y1="113.10" x2="175.30" y2="128.26" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="180.44" y1="131.05" x2="162.87" y2="145.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="194.00" y2="94.45" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="194.00" y1="94.45" x2="190.29" y2="72.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="199.01" y1="65.01" x2="190.29" y2="72.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="199.01" y1="65.01" x2="202.69" y2="61.95" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="196.07" y1="61.47" x2="190.14" y2="66.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="196.07" y1="61.47" x2="199.75" y2="58.42" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="169.18" y2="64.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.51" y1="71.55" x2="169.18" y2="64.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.51" y1="71.55" x2="156.86" y2="74.61" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="157.56" y1="68.03" x2="163.45" y2="63.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="157.56" y1="68.03" x2="153.91" y2="71.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="165.41" y2="41.97" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="144.25" y2="34.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.44" y1="45.05" x2="146.05" y2="39.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.25" y1="34.21" x2="126.88" y2="48.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="130.68" y2="70.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="132.02" y1="51.33" x2="134.60" y2="66.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.26" y1="74.83" x2="130.68" y2="70.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.26" y1="74.83" x2="145.72" y2="76.51" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.34" y1="44.60" x2="126.88" y2="48.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.34" y1="44.60" x2="112.72" y2="43.26" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="97.12" y1="47.85" x2="100.09" y2="45.39" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="97.12" y1="47.85" x2="88.45" y2="55.01" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.45" y1="55.01" x2="92.20" y2="77.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.20" y1="77.20" x2="74.85" y2="91.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.31" y1="87.61" x2="74.85" y2="91.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.31" y1="87.61" x2="59.91" y2="85.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.82" y1="72.55" x2="52.64" y2="77.23" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.82" y1="72.55" x2="49.88" y2="61.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.01" y1="90.84" x2="48.70" y2="87.83" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.01" y1="90.84" x2="36.26" y2="97.99" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="36.26" y1="97.99" x2="15.06" y2="90.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="15.06" y1="90.10" x2="11.38" y2="67.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="11.38" y1="67.91" x2="28.68" y2="53.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.68" y1="53.52" x2="49.88" y2="61.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.08" y1="34.80" x2="165.41" y2="41.97" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.08" y1="34.80" x2="177.70" y2="31.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.36" y1="31.55" x2="188.90" y2="29.90" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.36" y1="31.55" x2="203.96" y2="35.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="191.76" y1="35.86" x2="187.30" y2="34.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="191.76" y1="35.86" x2="198.98" y2="38.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="205.85" y1="46.61" x2="203.96" y2="35.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="205.85" y1="46.61" x2="206.64" y2="51.31" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="151.84" y="82.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="105.79" y="43.98" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="53.77" y="86.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="182.75" y="30.93" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="207.73" y="61.07" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>1</th>
              <td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#3f9f00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#6fb700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#eff700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#eff700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td>
              <td><div style="width:129px;height:157px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 129.00 157.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="129.00" height="157.00" fill="white"></rect>
        <line x1="100.18" y1="149.13" x2="114.37" y2="131.52" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="77.96" y2="145.60" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.96" y1="145.60" x2="69.78" y2="124.64" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="69.78" y1="124.64" x2="83.97" y2="107.03" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="106.33" y2="110.38" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.33" y1="110.38" x2="114.37" y2="131.52" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="75.80" y2="86.07" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="88.04" y2="67.00" stroke="#078300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="53.88" y2="80.33" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.88" y1="80.33" x2="52.57" y2="57.70" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="52.57" y1="57.70" x2="73.68" y2="49.47" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="81.71" y2="28.45" stroke="#4fa700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="88.04" y2="67.00" stroke="#078300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.04" y1="67.00" x2="110.39" y2="63.47" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.39" y1="63.47" x2="118.26" y2="42.25" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.26" y1="42.25" x2="103.92" y2="24.75" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="103.92" y1="24.75" x2="81.71" y2="28.45" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="52.57" y1="57.70" x2="33.63" y2="45.55" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="11.65" y2="50.35" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="28.84" y2="23.57" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.84" y1="23.57" x2="6.85" y2="28.36" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="6.85" y1="28.36" x2="11.65" y2="50.35" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="114.37" y2="131.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.87" y1="143.42" x2="108.52" y2="131.45" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="77.96" y2="145.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.96" y1="145.60" x2="69.78" y2="124.64" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.94" y1="140.58" x2="75.38" y2="126.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="69.78" y1="124.64" x2="83.97" y2="107.03" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="106.33" y2="110.38" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.87" y1="112.11" x2="102.07" y2="114.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.33" y1="110.38" x2="114.37" y2="131.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="75.80" y2="86.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="88.04" y2="67.00" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="53.88" y2="80.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.45" y1="80.70" x2="58.55" y2="76.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.22" y1="69.01" x2="53.88" y2="80.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.22" y1="69.01" x2="52.95" y2="64.24" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.12" y1="53.59" x2="58.67" y2="55.32" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.12" y1="53.59" x2="73.68" y2="49.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.70" y1="38.96" x2="73.68" y2="49.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.70" y1="38.96" x2="79.37" y2="34.57" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.99" y1="40.60" x2="79.26" y2="47.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.99" y1="40.60" x2="83.67" y2="36.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="88.04" y2="67.00" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.04" y1="67.00" x2="110.39" y2="63.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.89" y1="61.89" x2="106.09" y2="59.49" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.32" y1="52.86" x2="110.39" y2="63.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.32" y1="52.86" x2="115.98" y2="48.40" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="111.09" y1="33.50" x2="114.11" y2="37.19" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="111.09" y1="33.50" x2="103.92" y2="24.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.53" y1="36.41" x2="110.55" y2="40.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.53" y1="36.41" x2="102.65" y2="30.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.82" y1="26.60" x2="103.92" y2="24.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.82" y1="26.60" x2="88.17" y2="27.37" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="43.10" y1="51.63" x2="47.06" y2="54.16" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="43.10" y1="51.63" x2="33.63" y2="45.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="11.65" y2="50.35" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="28.84" y2="23.57" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.84" y1="23.57" x2="6.85" y2="28.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="6.85" y1="28.36" x2="11.65" y2="50.35" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="52.57" y="61.00" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="118.26" y="45.55" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="81.71" y="31.75" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>2</th>
              <td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#93c900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#4ea700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#e4f100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#f8fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#4ea700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#82c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#96ca00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#a0cf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#86c200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#a0cf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#cae400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#cae400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td>
              <td><div style="width:213px;height:148px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 213.00 148.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="213.00" height="148.00" fill="white"></rect>
        <line x1="118.93" y1="128.57" x2="138.33" y2="140.18" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="119.34" y2="106.07" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.34" y1="106.07" x2="138.97" y2="95.07" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="95.07" x2="158.38" y2="106.69" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="158.15" y2="129.30" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.15" y1="129.30" x2="138.33" y2="140.18" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="178.00" y2="95.69" stroke="#96ca00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.00" y1="95.69" x2="178.29" y2="73.19" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="198.03" y2="62.16" stroke="#82c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="158.94" y2="61.72" stroke="#3a9d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="159.19" y2="39.09" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="139.24" y2="72.67" stroke="#44a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.24" y1="72.67" x2="119.85" y2="61.22" stroke="#d4e900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.85" y1="61.22" x2="120.14" y2="38.60" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="139.81" y2="27.42" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.81" y1="27.42" x2="159.19" y2="39.09" stroke="#44a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.19" y1="39.09" x2="178.81" y2="27.94" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.81" y1="27.94" x2="198.29" y2="39.54" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.29" y1="39.54" x2="198.03" y2="62.16" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="100.77" y2="27.16" stroke="#c4e100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.77" y1="27.16" x2="81.17" y2="38.22" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.17" y1="38.22" x2="80.95" y2="60.71" stroke="#e1f000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.95" y1="60.71" x2="61.36" y2="71.77" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="61.20" y2="94.27" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="42.01" y2="60.28" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.01" y1="60.28" x2="22.32" y2="71.40" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.32" y1="71.40" x2="21.97" y2="94.01" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="21.97" y1="94.01" x2="41.51" y2="105.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="41.51" y1="105.39" x2="61.20" y2="94.27" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="138.33" y2="140.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.40" y1="126.48" x2="137.59" y2="134.37" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="119.34" y2="106.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.34" y1="106.07" x2="138.97" y2="95.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.73" y1="108.32" x2="138.08" y2="100.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="95.07" x2="158.38" y2="106.69" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="158.15" y2="129.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.74" y1="110.26" x2="153.59" y2="125.63" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.15" y1="129.30" x2="138.33" y2="140.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="168.19" y1="101.19" x2="158.38" y2="106.69" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="168.19" y1="101.19" x2="172.29" y2="98.89" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.15" y1="84.44" x2="178.09" y2="89.14" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.15" y1="84.44" x2="178.29" y2="73.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.16" y1="67.67" x2="178.29" y2="73.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.16" y1="67.67" x2="192.31" y2="65.36" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="185.92" y1="63.66" x2="179.21" y2="67.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="185.92" y1="63.66" x2="190.07" y2="61.34" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="158.94" y2="61.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="163.58" y1="58.15" x2="163.75" y2="42.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="139.24" y2="72.67" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.24" y1="72.67" x2="119.85" y2="61.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.48" y1="66.87" x2="125.29" y2="59.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.85" y1="61.22" x2="120.14" y2="38.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="139.81" y2="27.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.56" y1="40.81" x2="138.94" y2="33.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.81" y1="27.42" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.00" y1="33.52" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.00" y1="33.52" x2="173.11" y2="31.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="33.74" x2="184.44" y2="31.29" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="33.74" x2="198.29" y2="39.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="186.20" y1="37.69" x2="182.08" y2="35.24" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="186.20" y1="37.69" x2="192.82" y2="41.63" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.16" y1="50.85" x2="198.29" y2="39.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.16" y1="50.85" x2="198.11" y2="55.61" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.45" y1="32.88" x2="120.14" y2="38.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.45" y1="32.88" x2="107.13" y2="30.92" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.97" y1="32.69" x2="94.33" y2="30.79" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.97" y1="32.69" x2="81.17" y2="38.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.17" y1="38.22" x2="80.95" y2="60.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.95" y1="60.71" x2="61.36" y2="71.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="61.20" y2="94.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="42.01" y2="60.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.01" y1="60.28" x2="22.32" y2="71.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.14" y1="82.70" x2="22.32" y2="71.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.14" y1="82.70" x2="22.07" y2="87.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="31.74" y1="99.70" x2="27.63" y2="97.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="31.74" y1="99.70" x2="41.51" y2="105.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="41.51" y1="105.39" x2="61.20" y2="94.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="178.00" y="98.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="185.00" y="98.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="178.81" y="31.24" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="198.03" y="65.46" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.77" y="30.46" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="21.97" y="97.31" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="14.97" y="97.31" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>3</th>
              <td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#83c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#64b200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#1c8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#279300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#6ab500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#43a100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#8ec700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#a5d200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#a8d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#d4ea00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#cce500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td>
              <td><div style="width:129px;height:147px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 129.00 147.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="129.00" height="147.00" fill="white"></rect>
        <line x1="40.30" y1="128.21" x2="59.85" y2="139.58" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="40.42" y2="105.71" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.42" y1="105.71" x2="59.91" y2="94.46" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.91" y1="94.46" x2="79.46" y2="105.83" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="79.53" y2="128.44" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.53" y1="128.44" x2="59.85" y2="139.58" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="98.94" y2="94.57" stroke="#a5d200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="94.57" x2="98.94" y2="72.07" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="118.51" y2="60.86" stroke="#8ec700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="79.35" y2="60.85" stroke="#389b00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="79.39" y2="38.18" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="59.81" y2="72.09" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.81" y1="72.09" x2="40.32" y2="60.84" stroke="#48a400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="17.60" y2="60.95" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="40.22" y2="38.12" stroke="#6db600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="59.88" y2="26.75" stroke="#64b200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.88" y1="26.75" x2="79.39" y2="38.18" stroke="#46a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.39" y1="38.18" x2="98.95" y2="26.74" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.95" y1="26.74" x2="118.51" y2="38.19" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="38.19" x2="118.51" y2="60.86" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="17.49" y2="38.23" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="38.23" x2="17.60" y2="60.95" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="59.85" y2="139.58" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.74" y1="126.05" x2="59.03" y2="133.78" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="40.42" y2="105.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.42" y1="105.71" x2="59.91" y2="94.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.84" y1="107.90" x2="59.09" y2="100.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.91" y1="94.46" x2="79.46" y2="105.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="79.53" y2="128.44" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="74.87" y1="109.46" x2="74.92" y2="124.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.53" y1="128.44" x2="59.85" y2="139.58" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.20" y1="100.20" x2="79.46" y2="105.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.20" y1="100.20" x2="93.27" y2="97.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="83.32" x2="98.94" y2="88.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="83.32" x2="98.94" y2="72.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.72" y1="66.46" x2="98.94" y2="72.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.72" y1="66.46" x2="112.82" y2="64.11" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.44" y1="62.47" x2="99.78" y2="66.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.44" y1="62.47" x2="110.54" y2="60.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="79.35" y2="60.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.96" y1="57.23" x2="83.98" y2="41.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="59.81" y2="72.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.81" y1="72.09" x2="40.32" y2="60.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="58.99" y1="66.31" x2="45.74" y2="58.66" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="17.60" y2="60.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="40.22" y2="38.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="59.88" y2="26.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.67" y1="40.28" x2="59.04" y2="32.56" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.88" y1="26.75" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.17" y1="32.46" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.17" y1="32.46" x2="93.30" y2="30.04" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.73" y1="32.46" x2="104.60" y2="30.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.73" y1="32.46" x2="118.51" y2="38.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.41" y1="36.43" x2="102.28" y2="34.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.41" y1="36.43" x2="113.06" y2="40.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="49.52" x2="118.51" y2="38.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="49.52" x2="118.51" y2="54.31" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.86" y1="38.18" x2="40.22" y2="38.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.86" y1="38.18" x2="24.04" y2="38.20" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.55" y1="49.59" x2="17.53" y2="44.78" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.55" y1="49.59" x2="17.60" y2="60.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="98.94" y="97.87" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="105.94" y="97.87" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="98.95" y="30.04" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="118.51" y="64.16" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="41.53" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="10.49" y="41.53" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td>
            </tr>
            <tr>
              <th>4</th>
              <td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#67b300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#47a300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td>
              <td><div style="width:143px;height:154px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 143.00 154.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="143.00" height="154.00" fill="white"></rect>
        <line x1="92.08" y1="144.77" x2="114.65" y2="146.12" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="82.07" y2="124.62" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="82.07" y1="124.62" x2="94.41" y2="105.81" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="94.41" y1="105.81" x2="116.98" y2="107.16" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="127.21" y2="127.32" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="127.21" y1="127.32" x2="114.65" y2="146.12" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="129.32" y2="88.35" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.32" y1="88.35" x2="119.20" y2="68.25" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="131.57" y2="49.25" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="96.68" y2="66.89" stroke="#57ab00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="87.51" y2="87.64" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="86.47" y2="46.70" stroke="#57ab00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.47" y1="46.70" x2="98.79" y2="27.87" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.79" y1="27.87" x2="121.36" y2="29.06" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.36" y1="29.06" x2="131.57" y2="49.25" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.47" y1="46.70" x2="64.22" y2="42.36" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.22" y1="42.36" x2="46.82" y2="56.98" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="47.42" y2="79.71" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="26.94" y2="46.07" stroke="#1f8f00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.94" y1="46.07" x2="7.54" y2="58.02" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="7.54" y1="58.02" x2="8.14" y2="80.75" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="8.14" y1="80.75" x2="28.15" y2="91.53" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.15" y1="91.53" x2="47.42" y2="79.71" stroke="#2f9700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="47.42" y1="79.71" x2="65.66" y2="93.36" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="65.66" y1="93.36" x2="87.51" y2="87.64" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="114.65" y2="146.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.96" y1="140.40" x2="111.31" y2="141.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="82.07" y2="124.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="82.07" y1="124.62" x2="94.41" y2="105.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="87.89" y1="124.13" x2="96.28" y2="111.34" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="94.41" y1="105.81" x2="116.98" y2="107.16" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="127.21" y2="127.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.52" y1="112.47" x2="121.48" y2="126.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="127.21" y1="127.32" x2="114.65" y2="146.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.15" y1="97.75" x2="116.98" y2="107.16" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.15" y1="97.75" x2="125.27" y2="94.53" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.26" y1="78.30" x2="126.00" y2="81.74" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.26" y1="78.30" x2="119.20" y2="68.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.38" y1="58.75" x2="119.20" y2="68.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.38" y1="58.75" x2="128.00" y2="54.74" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.53" y1="56.24" x2="117.32" y2="62.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.53" y1="56.24" x2="124.14" y2="52.23" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="96.68" y2="66.89" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.10" y1="77.27" x2="96.68" y2="66.89" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.10" y1="77.27" x2="90.16" y2="81.65" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="99.15" y1="61.58" x2="92.21" y2="47.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.63" y1="37.28" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.63" y1="37.28" x2="95.20" y2="33.35" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.07" y1="28.46" x2="105.33" y2="28.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.07" y1="28.46" x2="121.36" y2="29.06" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.83" y1="33.06" x2="105.08" y2="32.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.83" y1="33.06" x2="117.51" y2="33.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.47" y1="39.16" x2="121.36" y2="29.06" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.47" y1="39.16" x2="128.61" y2="43.41" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.35" y1="44.53" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.35" y1="44.53" x2="71.48" y2="43.77" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.52" y1="49.67" x2="58.56" y2="47.11" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.52" y1="49.67" x2="46.82" y2="56.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="47.42" y2="79.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.32" y1="60.74" x2="42.73" y2="76.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="26.94" y2="46.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.94" y1="46.07" x2="7.54" y2="58.02" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.25" y1="51.90" x2="13.06" y2="60.02" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="7.54" y1="58.02" x2="8.14" y2="80.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="8.14" y1="80.75" x2="28.15" y2="91.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="13.53" y1="78.42" x2="27.13" y2="85.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.15" y1="91.53" x2="47.42" y2="79.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="47.42" y1="79.71" x2="65.66" y2="93.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.58" y1="90.50" x2="65.66" y2="93.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.58" y1="90.50" x2="81.18" y2="89.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="129.32" y="91.65" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="98.79" y="31.17" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="131.57" y="52.55" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="64.22" y="45.66" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="87.51" y="90.94" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="87.51" y="98.94" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td>
            </tr>
          </tbody>
        </table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>Name</th><th style="min-width: 0.0px;">smiles</th></tr></thead><tbody><tr><td>Benzene</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 07:49:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td></tr><tr><td>Pyridine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 07:49:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td>Pyrimidine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 07:49:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr></tbody></table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>Name</th><th style="min-width: 0.0px;">smiles</th></tr></thead><tbody><tr><td>Benzene</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:48:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="80.48" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="80.48" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="132.61" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.39" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td></tr><tr><td>Pyridine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:48:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td>Pyrimidine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:48:52 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr></tbody></table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>Name</th><th style="min-width: 0.0px;">smiles</th><th>Pattern</th><th style="min-width: 200.0px;">highlighted_substructures</th></tr></thead><tbody><tr><td>Benzene</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td><td>cc</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="#e5c49b" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="#f2ef9b" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="#dae387" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="#b6d9ab" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="#a1d2b6" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <path d="M 80.48 98.80 L 80.48 92.80 A 6.00 6.00 0 0 1 85.68 95.80 z" fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 85.68 95.80 A 6.00 6.00 0 0 1 85.68 101.80 z" fill="#e5c49b"></path>
        <path d="M 80.48 98.80 L 85.68 101.80 A 6.00 6.00 0 0 1 80.48 104.80 z" fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 80.48 104.80 A 6.00 6.00 0 0 1 75.29 101.80 z" fill="#e5c49b"></path>
        <path d="M 80.48 98.80 L 75.29 101.80 A 6.00 6.00 0 0 1 75.29 95.80 z" fill="#db9ca9"></path>
        <path d="M 80.48 98.80 L 75.29 95.80 A 6.00 6.00 0 0 1 80.48 92.80 z" fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 80.48 115.42 A 6.00 6.00 0 0 1 85.68 118.42 z" fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 85.68 118.42 A 6.00 6.00 0 0 1 85.68 124.42 z" fill="#f2ef9b"></path>
        <path d="M 80.48 121.42 L 85.68 124.42 A 6.00 6.00 0 0 1 80.48 127.42 z" fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 80.48 127.42 A 6.00 6.00 0 0 1 75.29 124.42 z" fill="#f2ef9b"></path>
        <path d="M 80.48 121.42 L 75.29 124.42 A 6.00 6.00 0 0 1 75.29 118.42 z" fill="#e5c49b"></path>
        <path d="M 80.48 121.42 L 75.29 118.42 A 6.00 6.00 0 0 1 80.48 115.42 z" fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 100.00 126.61 A 6.00 6.00 0 0 1 105.20 129.61 z" fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 105.20 129.61 A 6.00 6.00 0 0 1 105.20 135.61 z" fill="#dae387"></path>
        <path d="M 100.00 132.61 L 105.20 135.61 A 6.00 6.00 0 0 1 100.00 138.61 z" fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 100.00 138.61 A 6.00 6.00 0 0 1 94.80 135.61 z" fill="#dae387"></path>
        <path d="M 100.00 132.61 L 94.80 135.61 A 6.00 6.00 0 0 1 94.80 129.61 z" fill="#f2ef9b"></path>
        <path d="M 100.00 132.61 L 94.80 129.61 A 6.00 6.00 0 0 1 100.00 126.61 z" fill="#dae387"></path>
        <path d="M 119.52 121.42 L 119.52 115.42 A 6.00 6.00 0 0 1 124.71 118.42 z" fill="#dae387"></path>
        <path d="M 119.52 121.42 L 124.71 118.42 A 6.00 6.00 0 0 1 124.71 124.42 z" fill="#b6d9ab"></path>
        <path d="M 119.52 121.42 L 124.71 124.42 A 6.00 6.00 0 0 1 119.52 127.42 z" fill="#dae387"></path>
        <path d="M 119.52 121.42 L 119.52 127.42 A 6.00 6.00 0 0 1 114.32 124.42 z" fill="#b6d9ab"></path>
        <path d="M 119.52 121.42 L 114.32 124.42 A 6.00 6.00 0 0 1 114.32 118.42 z" fill="#dae387"></path>
        <path d="M 119.52 121.42 L 114.32 118.42 A 6.00 6.00 0 0 1 119.52 115.42 z" fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 119.52 92.80 A 6.00 6.00 0 0 1 124.71 95.80 z" fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 124.71 95.80 A 6.00 6.00 0 0 1 124.71 101.80 z" fill="#a1d2b6"></path>
        <path d="M 119.52 98.80 L 124.71 101.80 A 6.00 6.00 0 0 1 119.52 104.80 z" fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 119.52 104.80 A 6.00 6.00 0 0 1 114.32 101.80 z" fill="#a1d2b6"></path>
        <path d="M 119.52 98.80 L 114.32 101.80 A 6.00 6.00 0 0 1 114.32 95.80 z" fill="#b6d9ab"></path>
        <path d="M 119.52 98.80 L 114.32 95.80 A 6.00 6.00 0 0 1 119.52 92.80 z" fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 100.00 81.39 A 6.00 6.00 0 0 1 105.20 84.39 z" fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 105.20 84.39 A 6.00 6.00 0 0 1 105.20 90.39 z" fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 105.20 90.39 A 6.00 6.00 0 0 1 100.00 93.39 z" fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 100.00 93.39 A 6.00 6.00 0 0 1 94.80 90.39 z" fill="#a1d2b6"></path>
        <path d="M 100.00 87.39 L 94.80 90.39 A 6.00 6.00 0 0 1 94.80 84.39 z" fill="#db9ca9"></path>
        <path d="M 100.00 87.39 L 94.80 84.39 A 6.00 6.00 0 0 1 100.00 81.39 z" fill="#a1d2b6"></path>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="132.61" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="117.80" x2="114.92" y2="102.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="100.00" y2="87.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        </svg>

        </div></td></tr><tr><td>Pyridine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="85.93" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.56" y1="97.06" x2="99.20" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td><td>cnc</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="80.48" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.39" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.80" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="80.48" y1="98.80" x2="100.00" y2="87.39" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.00" y1="87.39" x2="119.52" y2="98.80" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.90" y1="119.22" x2="99.17" y2="126.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="80.48" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.80" x2="94.74" y2="90.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.93" y1="100.95" x2="99.20" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="105.26" y1="90.46" x2="119.52" y2="98.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.80" x2="119.52" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.92" y1="102.42" x2="114.92" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="121.42" x2="100.00" y2="132.61" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="100.00" y="90.36" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td>Pyrimidine</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="115.33" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="110.11" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="93.09" x2="105.26" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="114.07" y2="100.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.44" y1="97.06" x2="100.80" y2="93.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.00" y="90.35" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td><td>ncn</td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Fri Jan 30 16:55:00 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <circle cx="119.52" cy="121.42" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="119.52" cy="98.81" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <circle cx="100.00" cy="87.38" r="6.00" fill="#db9ca9" stroke="#db9ca9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></circle>
        <line x1="119.52" y1="121.42" x2="119.52" y2="98.81" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.81" x2="100.00" y2="87.38" stroke="#db9ca9" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="114.23" y2="124.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.76" y1="127.02" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="114.11" y2="119.22" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.47" y1="123.03" x2="100.83" y2="126.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="115.33" x2="119.52" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.52" y1="98.81" x2="105.26" y2="90.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.07" y1="100.95" x2="100.80" y2="93.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="94.74" y2="90.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.24" y1="93.09" x2="80.48" y2="98.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="98.81" x2="80.48" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="85.08" y1="102.42" x2="85.08" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.48" y1="121.42" x2="100.00" y2="132.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="119.52" y="124.39" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.00" y="90.35" fill="black" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr></tbody></table></div>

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

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe"><thead><tr style="text-align: right;"><th style="min-width: 0.0px;">Original</th><th style="min-width: 0.0px;">Aligned</th></tr></thead><tbody><tr><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="51.29" y1="110.00" x2="51.29" y2="104.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.29" y1="110.00" x2="51.29" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.89" y1="110.00" x2="55.89" y2="102.35" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.89" y1="110.00" x2="55.89" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.29" y1="121.25" x2="70.77" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="132.50" x2="90.26" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="71.59" y1="126.72" x2="84.84" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="121.25" x2="90.26" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="98.75" x2="70.77" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="84.84" y1="100.93" x2="71.59" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.03" y1="93.13" x2="70.77" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.03" y1="93.13" x2="56.56" y2="95.70" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="121.25" x2="109.74" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="132.50" x2="129.23" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.56" y1="126.72" x2="123.81" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="121.25" x2="129.23" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="98.75" x2="109.74" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.81" y1="100.93" x2="110.56" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="87.50" x2="90.26" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="98.75" x2="148.71" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.29" y="101.72" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.97" y1="110.14" x2="55.95" y2="102.47" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.97" y1="110.14" x2="55.99" y2="117.80" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.40" y1="121.42" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="71.77" y1="126.81" x2="84.96" y2="119.15" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="84.89" y1="100.94" x2="71.66" y2="93.26" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.56" y1="126.75" x2="123.81" y2="119.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.21" y1="121.39" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.81" y1="100.97" x2="110.58" y2="93.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="70.77" y1="98.75" x2="70.77" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.37" y1="102.35" x2="75.37" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="90.26" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="132.50" x2="109.74" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="91.08" y1="126.72" x2="104.32" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="98.75" x2="90.26" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="104.32" y1="100.93" x2="91.08" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="87.50" x2="70.77" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="126.87" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="126.87" x2="143.44" y2="124.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="122.89" x2="130.05" y2="126.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="122.89" x2="143.30" y2="119.07" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="115.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="98.75" x2="129.23" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="143.30" y1="100.93" x2="130.05" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="87.50" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="51.29" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="148.71" y="124.22" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="129.21" y1="121.39" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.62" y1="117.77" x2="124.64" y2="102.44" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.00" y1="93.20" x2="95.75" y2="100.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.77" y1="119.14" x2="108.93" y2="126.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="70.05" y2="93.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="56.78" y2="101.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.40" y1="121.42" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.81" y1="119.22" x2="70.12" y2="126.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="70.77" y1="98.75" x2="70.77" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.37" y1="102.35" x2="75.37" y2="117.65" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="121.25" x2="90.26" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="132.50" x2="109.74" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="91.08" y1="126.72" x2="104.32" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="98.75" x2="90.26" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="104.32" y1="100.93" x2="91.08" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.26" y1="87.50" x2="70.77" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.74" y1="121.25" x2="129.23" y2="132.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="132.50" x2="148.71" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="130.05" y1="126.72" x2="143.30" y2="119.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="121.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="148.71" y1="110.00" x2="148.71" y2="104.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="93.13" x2="143.44" y2="95.70" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="93.13" x2="129.23" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="97.11" x2="143.30" y2="100.93" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="136.67" y1="97.11" x2="130.05" y2="93.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.23" y1="87.50" x2="109.74" y2="98.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.77" y1="98.75" x2="51.29" y2="87.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="148.71" y="101.72" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td><td><div style="width:200px;max-width:200px;height:200px;max-height:200px">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 200.00 200.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Mon Feb  2 10:08:34 2026 -->
        <rect width="200.00" height="200.00" fill="white"></rect>
        <line x1="129.25" y1="98.83" x2="129.21" y2="121.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.64" y1="102.44" x2="124.62" y2="117.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.21" y1="121.39" x2="109.73" y2="132.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.73" y1="132.52" x2="90.37" y2="121.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.93" y1="126.75" x2="95.77" y2="119.14" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.32" y1="98.77" x2="109.80" y2="87.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.75" y1="100.93" x2="109.00" y2="93.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.80" y1="87.41" x2="129.25" y2="98.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.37" y1="121.33" x2="70.98" y2="132.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.98" y1="132.59" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.12" y1="126.81" x2="56.81" y2="119.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.40" y2="121.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.37" y1="110.15" x2="51.35" y2="104.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="56.60" y2="95.80" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.10" y1="93.18" x2="70.86" y2="87.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="56.78" y2="101.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.42" y1="97.15" x2="70.05" y2="93.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="70.86" y1="87.48" x2="90.32" y2="98.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.25" y1="98.83" x2="148.66" y2="87.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="51.34" y="101.84" fill="blue" font-family="Arial" font-size="9" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr></tbody></table></div>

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

        # # Show just the fingerprint similarity
        df[["reference_similarity", "target_similarity"]]

    This outputs:

    .. raw:: html

        <div class="lm-Widget jp-RenderedHTMLCommon jp-RenderedHTML jp-mod-trusted jp-OutputArea-output" data-mime-type="text/html"><table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>reference_similarity</th><th>target_similarity</th></tr><tr><th>ext[display]</th><th>ext[display]</th></tr></thead><tbody><tr><td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#72b800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#b2d900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#cde600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#d5ea00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#3c9e00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#269200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#269200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#9ccd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#e4f100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td><td><div style="width:223px;height:153px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 223.00 153.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="223.00" height="153.00" fill="white"></rect>
        <line x1="141.71" y1="137.30" x2="162.87" y2="145.28" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="138.12" y2="115.09" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.12" y1="115.09" x2="155.48" y2="100.78" stroke="#f3f900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="155.48" y1="100.78" x2="176.64" y2="108.76" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="180.44" y2="131.05" stroke="#d1e800" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="180.44" y1="131.05" x2="162.87" y2="145.28" stroke="#f3f900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="194.00" y2="94.45" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="194.00" y1="94.45" x2="190.29" y2="72.25" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="207.73" y2="57.77" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="169.18" y2="64.28" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="151.84" y2="78.82" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="165.41" y2="41.97" stroke="#359a00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="144.25" y2="34.21" stroke="#40a000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.25" y1="34.21" x2="126.88" y2="48.53" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="130.68" y2="70.84" stroke="#c9e400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="130.68" y1="70.84" x2="151.84" y2="78.82" stroke="#dced00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="105.79" y2="40.68" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="105.79" y1="40.68" x2="88.45" y2="55.01" stroke="#c5e200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.45" y1="55.01" x2="92.20" y2="77.20" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.20" y1="77.20" x2="74.85" y2="91.54" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="74.85" y1="91.54" x2="53.77" y2="83.69" stroke="#168b00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.77" y1="83.69" x2="49.88" y2="61.41" stroke="#1a8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.77" y1="83.69" x2="36.26" y2="97.99" stroke="#1a8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="36.26" y1="97.99" x2="15.06" y2="90.10" stroke="#81c000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="15.06" y1="90.10" x2="11.38" y2="67.91" stroke="#d8ec00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="11.38" y1="67.91" x2="28.68" y2="53.52" stroke="#d8ec00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.68" y1="53.52" x2="49.88" y2="61.41" stroke="#81c000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="182.75" y2="27.63" stroke="#98cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="182.75" y1="27.63" x2="203.96" y2="35.46" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="203.96" y1="35.46" x2="207.73" y2="57.77" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="162.87" y2="145.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="146.72" y1="134.28" x2="161.11" y2="139.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.71" y1="137.30" x2="138.12" y2="115.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.12" y1="115.09" x2="155.48" y2="100.78" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="143.83" y1="116.35" x2="155.63" y2="106.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="155.48" y1="100.78" x2="176.64" y2="108.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="180.44" y2="131.05" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.72" y1="113.10" x2="175.30" y2="128.26" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="180.44" y1="131.05" x2="162.87" y2="145.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="176.64" y1="108.76" x2="194.00" y2="94.45" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="194.00" y1="94.45" x2="190.29" y2="72.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="199.01" y1="65.01" x2="190.29" y2="72.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="199.01" y1="65.01" x2="202.69" y2="61.95" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="196.07" y1="61.47" x2="190.14" y2="66.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="196.07" y1="61.47" x2="199.75" y2="58.42" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="190.29" y1="72.25" x2="169.18" y2="64.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.51" y1="71.55" x2="169.18" y2="64.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.51" y1="71.55" x2="156.86" y2="74.61" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="157.56" y1="68.03" x2="163.45" y2="63.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="157.56" y1="68.03" x2="153.91" y2="71.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.18" y1="64.28" x2="165.41" y2="41.97" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="165.41" y1="41.97" x2="144.25" y2="34.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="160.44" y1="45.05" x2="146.05" y2="39.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.25" y1="34.21" x2="126.88" y2="48.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.88" y1="48.53" x2="130.68" y2="70.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="132.02" y1="51.33" x2="134.60" y2="66.50" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.26" y1="74.83" x2="130.68" y2="70.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="141.26" y1="74.83" x2="145.72" y2="76.51" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.34" y1="44.60" x2="126.88" y2="48.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.34" y1="44.60" x2="112.72" y2="43.26" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="97.12" y1="47.85" x2="100.09" y2="45.39" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="97.12" y1="47.85" x2="88.45" y2="55.01" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.45" y1="55.01" x2="92.20" y2="77.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.20" y1="77.20" x2="74.85" y2="91.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.31" y1="87.61" x2="74.85" y2="91.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.31" y1="87.61" x2="59.91" y2="85.97" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.82" y1="72.55" x2="52.64" y2="77.23" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="51.82" y1="72.55" x2="49.88" y2="61.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.01" y1="90.84" x2="48.70" y2="87.83" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.01" y1="90.84" x2="36.26" y2="97.99" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="36.26" y1="97.99" x2="15.06" y2="90.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="15.06" y1="90.10" x2="11.38" y2="67.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="11.38" y1="67.91" x2="28.68" y2="53.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.68" y1="53.52" x2="49.88" y2="61.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.08" y1="34.80" x2="165.41" y2="41.97" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.08" y1="34.80" x2="177.70" y2="31.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.36" y1="31.55" x2="188.90" y2="29.90" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.36" y1="31.55" x2="203.96" y2="35.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="191.76" y1="35.86" x2="187.30" y2="34.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="191.76" y1="35.86" x2="198.98" y2="38.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="205.85" y1="46.61" x2="203.96" y2="35.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="205.85" y1="46.61" x2="206.64" y2="51.31" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="151.84" y="82.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="105.79" y="43.98" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="53.77" y="86.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="182.75" y="30.93" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="207.73" y="61.07" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#3f9f00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#6fb700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#eff700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#eff700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#c7e300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td><td><div style="width:129px;height:157px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 129.00 157.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="129.00" height="157.00" fill="white"></rect>
        <line x1="100.18" y1="149.13" x2="114.37" y2="131.52" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="77.96" y2="145.60" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.96" y1="145.60" x2="69.78" y2="124.64" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="69.78" y1="124.64" x2="83.97" y2="107.03" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="106.33" y2="110.38" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.33" y1="110.38" x2="114.37" y2="131.52" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="75.80" y2="86.07" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="88.04" y2="67.00" stroke="#078300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="53.88" y2="80.33" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.88" y1="80.33" x2="52.57" y2="57.70" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="52.57" y1="57.70" x2="73.68" y2="49.47" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="81.71" y2="28.45" stroke="#4fa700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="88.04" y2="67.00" stroke="#078300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.04" y1="67.00" x2="110.39" y2="63.47" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.39" y1="63.47" x2="118.26" y2="42.25" stroke="#f7fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.26" y1="42.25" x2="103.92" y2="24.75" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="103.92" y1="24.75" x2="81.71" y2="28.45" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="52.57" y1="57.70" x2="33.63" y2="45.55" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="11.65" y2="50.35" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="28.84" y2="23.57" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.84" y1="23.57" x2="6.85" y2="28.36" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="6.85" y1="28.36" x2="11.65" y2="50.35" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="114.37" y2="131.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.87" y1="143.42" x2="108.52" y2="131.45" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.18" y1="149.13" x2="77.96" y2="145.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.96" y1="145.60" x2="69.78" y2="124.64" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.94" y1="140.58" x2="75.38" y2="126.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="69.78" y1="124.64" x2="83.97" y2="107.03" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="106.33" y2="110.38" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.87" y1="112.11" x2="102.07" y2="114.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.33" y1="110.38" x2="114.37" y2="131.52" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.97" y1="107.03" x2="75.80" y2="86.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="88.04" y2="67.00" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.80" y1="86.07" x2="53.88" y2="80.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.45" y1="80.70" x2="58.55" y2="76.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.22" y1="69.01" x2="53.88" y2="80.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="53.22" y1="69.01" x2="52.95" y2="64.24" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.12" y1="53.59" x2="58.67" y2="55.32" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="63.12" y1="53.59" x2="73.68" y2="49.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.70" y1="38.96" x2="73.68" y2="49.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="77.70" y1="38.96" x2="79.37" y2="34.57" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.99" y1="40.60" x2="79.26" y2="47.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.99" y1="40.60" x2="83.67" y2="36.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="73.68" y1="49.47" x2="88.04" y2="67.00" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="88.04" y1="67.00" x2="110.39" y2="63.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.89" y1="61.89" x2="106.09" y2="59.49" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.32" y1="52.86" x2="110.39" y2="63.47" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.32" y1="52.86" x2="115.98" y2="48.40" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="111.09" y1="33.50" x2="114.11" y2="37.19" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="111.09" y1="33.50" x2="103.92" y2="24.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.53" y1="36.41" x2="110.55" y2="40.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="107.53" y1="36.41" x2="102.65" y2="30.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.82" y1="26.60" x2="103.92" y2="24.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.82" y1="26.60" x2="88.17" y2="27.37" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="43.10" y1="51.63" x2="47.06" y2="54.16" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="43.10" y1="51.63" x2="33.63" y2="45.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="11.65" y2="50.35" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="33.63" y1="45.55" x2="28.84" y2="23.57" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.84" y1="23.57" x2="6.85" y2="28.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="6.85" y1="28.36" x2="11.65" y2="50.35" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="52.57" y="61.00" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="118.26" y="45.55" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="81.71" y="31.75" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        </svg>

        </div></td></tr><tr><td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#93c900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#4ea700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#e4f100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#f8fb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#fbfd00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#4ea700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#82c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#96ca00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#a0cf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#86c200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#a0cf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#badc00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#cae400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#cae400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td><td><div style="width:213px;height:148px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 213.00 148.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="213.00" height="148.00" fill="white"></rect>
        <line x1="118.93" y1="128.57" x2="138.33" y2="140.18" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="119.34" y2="106.07" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.34" y1="106.07" x2="138.97" y2="95.07" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="95.07" x2="158.38" y2="106.69" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="158.15" y2="129.30" stroke="#aad400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.15" y1="129.30" x2="138.33" y2="140.18" stroke="#ebf500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="178.00" y2="95.69" stroke="#96ca00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.00" y1="95.69" x2="178.29" y2="73.19" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="198.03" y2="62.16" stroke="#82c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="158.94" y2="61.72" stroke="#3a9d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="159.19" y2="39.09" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="139.24" y2="72.67" stroke="#44a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.24" y1="72.67" x2="119.85" y2="61.22" stroke="#d4e900" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.85" y1="61.22" x2="120.14" y2="38.60" stroke="#b7db00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="139.81" y2="27.42" stroke="#75ba00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.81" y1="27.42" x2="159.19" y2="39.09" stroke="#44a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.19" y1="39.09" x2="178.81" y2="27.94" stroke="#8cc600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.81" y1="27.94" x2="198.29" y2="39.54" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.29" y1="39.54" x2="198.03" y2="62.16" stroke="#b0d700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="100.77" y2="27.16" stroke="#c4e100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="100.77" y1="27.16" x2="81.17" y2="38.22" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.17" y1="38.22" x2="80.95" y2="60.71" stroke="#e1f000" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.95" y1="60.71" x2="61.36" y2="71.77" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="61.20" y2="94.27" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="42.01" y2="60.28" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.01" y1="60.28" x2="22.32" y2="71.40" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.32" y1="71.40" x2="21.97" y2="94.01" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="21.97" y1="94.01" x2="41.51" y2="105.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="41.51" y1="105.39" x2="61.20" y2="94.27" stroke="#f5fa00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="138.33" y2="140.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.40" y1="126.48" x2="137.59" y2="134.37" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.93" y1="128.57" x2="119.34" y2="106.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.34" y1="106.07" x2="138.97" y2="95.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.73" y1="108.32" x2="138.08" y2="100.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.97" y1="95.07" x2="158.38" y2="106.69" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.38" y1="106.69" x2="158.15" y2="129.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.74" y1="110.26" x2="153.59" y2="125.63" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.15" y1="129.30" x2="138.33" y2="140.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="168.19" y1="101.19" x2="158.38" y2="106.69" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="168.19" y1="101.19" x2="172.29" y2="98.89" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.15" y1="84.44" x2="178.09" y2="89.14" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.15" y1="84.44" x2="178.29" y2="73.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.16" y1="67.67" x2="178.29" y2="73.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.16" y1="67.67" x2="192.31" y2="65.36" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="185.92" y1="63.66" x2="179.21" y2="67.41" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="185.92" y1="63.66" x2="190.07" y2="61.34" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="178.29" y1="73.19" x2="158.94" y2="61.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="163.58" y1="58.15" x2="163.75" y2="42.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.94" y1="61.72" x2="139.24" y2="72.67" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.24" y1="72.67" x2="119.85" y2="61.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="138.48" y1="66.87" x2="125.29" y2="59.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.85" y1="61.22" x2="120.14" y2="38.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="120.14" y1="38.60" x2="139.81" y2="27.42" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.56" y1="40.81" x2="138.94" y2="33.20" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="139.81" y1="27.42" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.00" y1="33.52" x2="159.19" y2="39.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="169.00" y1="33.52" x2="173.11" y2="31.18" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="33.74" x2="184.44" y2="31.29" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="33.74" x2="198.29" y2="39.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="186.20" y1="37.69" x2="182.08" y2="35.24" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="186.20" y1="37.69" x2="192.82" y2="41.63" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.16" y1="50.85" x2="198.29" y2="39.54" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="198.16" y1="50.85" x2="198.11" y2="55.61" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.45" y1="32.88" x2="120.14" y2="38.60" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.45" y1="32.88" x2="107.13" y2="30.92" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.97" y1="32.69" x2="94.33" y2="30.79" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="90.97" y1="32.69" x2="81.17" y2="38.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="81.17" y1="38.22" x2="80.95" y2="60.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="80.95" y1="60.71" x2="61.36" y2="71.77" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="61.20" y2="94.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="61.36" y1="71.77" x2="42.01" y2="60.28" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.01" y1="60.28" x2="22.32" y2="71.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.14" y1="82.70" x2="22.32" y2="71.40" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="22.14" y1="82.70" x2="22.07" y2="87.46" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="31.74" y1="99.70" x2="27.63" y2="97.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="31.74" y1="99.70" x2="41.51" y2="105.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="41.51" y1="105.39" x2="61.20" y2="94.27" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="178.00" y="98.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="185.00" y="98.99" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="178.81" y="31.24" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="198.03" y="65.46" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="100.77" y="30.46" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="21.97" y="97.31" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="14.97" y="97.31" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td></tr><tr><td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#89c400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#83c100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#64b200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#1c8d00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#279300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#6ab500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#43a100" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#8ec700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#a5d200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#a8d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#d4ea00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#cce500" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#bede00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td><td><div style="width:129px;height:147px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 129.00 147.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="129.00" height="147.00" fill="white"></rect>
        <line x1="40.30" y1="128.21" x2="59.85" y2="139.58" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="40.42" y2="105.71" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.42" y1="105.71" x2="59.91" y2="94.46" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.91" y1="94.46" x2="79.46" y2="105.83" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="79.53" y2="128.44" stroke="#b6da00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.53" y1="128.44" x2="59.85" y2="139.58" stroke="#eef600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="98.94" y2="94.57" stroke="#a5d200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="94.57" x2="98.94" y2="72.07" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="118.51" y2="60.86" stroke="#8ec700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="79.35" y2="60.85" stroke="#389b00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="79.39" y2="38.18" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="59.81" y2="72.09" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.81" y1="72.09" x2="40.32" y2="60.84" stroke="#48a400" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="17.60" y2="60.95" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="40.22" y2="38.12" stroke="#6db600" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="59.88" y2="26.75" stroke="#64b200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.88" y1="26.75" x2="79.39" y2="38.18" stroke="#46a200" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.39" y1="38.18" x2="98.95" y2="26.74" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.95" y1="26.74" x2="118.51" y2="38.19" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="38.19" x2="118.51" y2="60.86" stroke="#bd0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="17.49" y2="38.23" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="38.23" x2="17.60" y2="60.95" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="59.85" y2="139.58" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.74" y1="126.05" x2="59.03" y2="133.78" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.30" y1="128.21" x2="40.42" y2="105.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.42" y1="105.71" x2="59.91" y2="94.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.84" y1="107.90" x2="59.09" y2="100.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.91" y1="94.46" x2="79.46" y2="105.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.46" y1="105.83" x2="79.53" y2="128.44" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="74.87" y1="109.46" x2="74.92" y2="124.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.53" y1="128.44" x2="59.85" y2="139.58" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.20" y1="100.20" x2="79.46" y2="105.83" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.20" y1="100.20" x2="93.27" y2="97.85" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="83.32" x2="98.94" y2="88.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="83.32" x2="98.94" y2="72.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.72" y1="66.46" x2="98.94" y2="72.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.72" y1="66.46" x2="112.82" y2="64.11" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.44" y1="62.47" x2="99.78" y2="66.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.44" y1="62.47" x2="110.54" y2="60.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.94" y1="72.07" x2="79.35" y2="60.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="83.96" y1="57.23" x2="83.98" y2="41.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="79.35" y1="60.85" x2="59.81" y2="72.09" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.81" y1="72.09" x2="40.32" y2="60.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="58.99" y1="66.31" x2="45.74" y2="58.66" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="17.60" y2="60.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.32" y1="60.84" x2="40.22" y2="38.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="40.22" y1="38.12" x2="59.88" y2="26.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="45.67" y1="40.28" x2="59.04" y2="32.56" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="59.88" y1="26.75" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.17" y1="32.46" x2="79.39" y2="38.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="89.17" y1="32.46" x2="93.30" y2="30.04" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.73" y1="32.46" x2="104.60" y2="30.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="108.73" y1="32.46" x2="118.51" y2="38.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.41" y1="36.43" x2="102.28" y2="34.02" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="106.41" y1="36.43" x2="113.06" y2="40.33" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="49.52" x2="118.51" y2="38.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="118.51" y1="49.52" x2="118.51" y2="54.31" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.86" y1="38.18" x2="40.22" y2="38.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.86" y1="38.18" x2="24.04" y2="38.20" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.55" y1="49.59" x2="17.53" y2="44.78" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.55" y1="49.59" x2="17.60" y2="60.95" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="98.94" y="97.87" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="105.94" y="97.87" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="98.95" y="30.04" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="118.51" y="64.16" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="41.53" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="10.49" y="41.53" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td></tr><tr><td><div style="width:249px;height:203px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 249.00 203.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="249.00" height="203.00" fill="white"></rect>
        <line x1="134.46" y1="30.55" x2="134.53" y2="53.05" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.53" y1="53.05" x2="154.05" y2="64.24" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="#67b300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="212.57" y2="52.84" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="#47a300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="#97cb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="86.87" x2="134.58" y2="98.15" stroke="#9fcf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.58" y1="98.15" x2="115.07" y2="86.93" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.10" y1="86.98" x2="56.63" y2="98.26" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.63" y1="98.26" x2="56.73" y2="120.76" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="37.16" y1="132.10" x2="17.49" y2="120.94" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.49" y1="120.94" x2="17.59" y2="98.32" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="232.23" y2="86.82" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.23" y1="86.82" x2="232.20" y2="64.19" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.20" y1="64.19" x2="212.57" y2="52.84" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="98.10" x2="212.63" y2="120.60" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="120.60" x2="193.14" y2="131.84" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="#cfe700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="#afd700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="#5faf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="#bfdf00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="173.39" y2="188.09" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="134.44" y2="165.39" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.46" y2="30.55" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="134.49" y1="41.80" x2="134.51" y2="45.66" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="140.94" y2="56.73" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.29" y1="58.65" x2="154.05" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="158.65" y1="67.86" x2="158.65" y2="83.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.05" y1="64.24" x2="173.57" y2="52.82" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="52.82" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="174.37" y1="58.62" x2="187.65" y2="66.39" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="193.10" y2="64.24" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.84" y1="58.54" x2="206.92" y2="56.15" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.10" y1="64.24" x2="193.13" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="173.57" y2="98.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="187.72" y1="84.67" x2="174.42" y2="92.29" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.57" y1="98.07" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="154.05" y2="86.87" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.31" y1="92.51" x2="140.98" y2="94.44" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="128.17" y2="94.46" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.83" y1="92.54" x2="115.07" y2="86.93" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="115.07" y1="86.93" x2="95.61" y2="98.21" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.61" y1="98.21" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="76.10" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="66.37" y1="92.62" x2="62.30" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="50.97" y2="94.98" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.90" y1="92.62" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.66" y2="104.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.68" y1="109.51" x2="56.73" y2="120.76" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="56.73" y1="120.76" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="37.16" y2="132.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="27.33" y1="126.52" x2="23.92" y2="124.59" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.53" y2="113.54" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.54" y1="109.63" x2="17.59" y2="98.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="17.59" y1="98.32" x2="37.16" y2="86.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.13" y1="86.87" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.43" y1="92.46" x2="226.55" y2="90.09" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="213.47" y2="92.30" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.14" y1="88.47" x2="224.26" y2="86.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.22" y2="80.27" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="232.21" y1="75.51" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="232.20" y2="64.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="222.39" y1="58.52" x2="218.24" y2="56.12" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="226.76" y2="66.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="220.08" y1="62.50" x2="215.94" y2="60.10" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="98.10" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="212.63" y1="109.35" x2="212.63" y2="114.05" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="206.96" y2="123.87" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="202.89" y1="126.22" x2="193.14" y2="131.84" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="188.55" y1="135.48" x2="188.60" y2="150.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="193.14" y1="131.84" x2="173.59" y2="120.48" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.59" y1="120.48" x2="154.10" y2="131.72" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="172.77" y1="126.26" x2="159.52" y2="133.91" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="154.10" y1="131.72" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="153.97" y1="154.22" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="159.42" y1="152.07" x2="172.71" y2="159.79" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.53" y1="165.59" x2="193.21" y2="154.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.53" y2="165.59" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="173.46" y1="176.84" x2="173.44" y2="179.85" stroke="#82d700" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="153.97" y2="154.22" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="144.21" y1="159.81" x2="139.73" y2="162.37" stroke="#00cd00" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="134.53" y="56.35" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="134.58" y="101.45" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="56.63" y="101.56" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="17.49" y="124.24" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="232.23" y="90.12" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.57" y="56.14" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="212.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="219.63" y="123.90" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        <text x="173.39" y="191.39" fill="#82d700" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  Cl </text>
        <text x="134.44" y="168.69" fill="#00cd00" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  F </text>
        </svg>

        </div></td><td><div style="width:143px;height:154px;max-width:none">
            <!--?xml version="1.0" encoding="UTF-8"?-->

        <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0.00 0.00 143.00 154.00">
        <!-- Created by OpenEye Scientific Software -->
        <!-- Creation Date Thu Dec 17 12:54:24 2026 -->
        <rect width="143.00" height="154.00" fill="white"></rect>
        <line x1="92.08" y1="144.77" x2="114.65" y2="146.12" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="82.07" y2="124.62" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="82.07" y1="124.62" x2="94.41" y2="105.81" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="94.41" y1="105.81" x2="116.98" y2="107.16" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="127.21" y2="127.32" stroke="#8fc700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="127.21" y1="127.32" x2="114.65" y2="146.12" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="129.32" y2="88.35" stroke="#d7eb00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="129.32" y1="88.35" x2="119.20" y2="68.25" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="131.57" y2="49.25" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="96.68" y2="66.89" stroke="#57ab00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="87.51" y2="87.64" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="86.47" y2="46.70" stroke="#57ab00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.47" y1="46.70" x2="98.79" y2="27.87" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="98.79" y1="27.87" x2="121.36" y2="29.06" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.36" y1="29.06" x2="131.57" y2="49.25" stroke="#7b0" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="86.47" y1="46.70" x2="64.22" y2="42.36" stroke="#e7f300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="64.22" y1="42.36" x2="46.82" y2="56.98" stroke="#a7d300" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="47.42" y2="79.71" stroke="green" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="26.94" y2="46.07" stroke="#1f8f00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.94" y1="46.07" x2="7.54" y2="58.02" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="7.54" y1="58.02" x2="8.14" y2="80.75" stroke="yellow" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="8.14" y1="80.75" x2="28.15" y2="91.53" stroke="#dfef00" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.15" y1="91.53" x2="47.42" y2="79.71" stroke="#2f9700" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="47.42" y1="79.71" x2="65.66" y2="93.36" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="65.66" y1="93.36" x2="87.51" y2="87.64" stroke="#ffabbb" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="114.65" y2="146.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="95.96" y1="140.40" x2="111.31" y2="141.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.08" y1="144.77" x2="82.07" y2="124.62" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="82.07" y1="124.62" x2="94.41" y2="105.81" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="87.89" y1="124.13" x2="96.28" y2="111.34" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="94.41" y1="105.81" x2="116.98" y2="107.16" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="116.98" y1="107.16" x2="127.21" y2="127.32" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="114.52" y1="112.47" x2="121.48" y2="126.18" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="127.21" y1="127.32" x2="114.65" y2="146.12" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.15" y1="97.75" x2="116.98" y2="107.16" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="123.15" y1="97.75" x2="125.27" y2="94.53" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.26" y1="78.30" x2="126.00" y2="81.74" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="124.26" y1="78.30" x2="119.20" y2="68.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.38" y1="58.75" x2="119.20" y2="68.25" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="125.38" y1="58.75" x2="128.00" y2="54.74" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.53" y1="56.24" x2="117.32" y2="62.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="121.53" y1="56.24" x2="124.14" y2="52.23" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="119.20" y1="68.25" x2="96.68" y2="66.89" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.10" y1="77.27" x2="96.68" y2="66.89" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.10" y1="77.27" x2="90.16" y2="81.65" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="96.68" y1="66.89" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="99.15" y1="61.58" x2="92.21" y2="47.85" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.63" y1="37.28" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="92.63" y1="37.28" x2="95.20" y2="33.35" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.07" y1="28.46" x2="105.33" y2="28.21" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="110.07" y1="28.46" x2="121.36" y2="29.06" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.83" y1="33.06" x2="105.08" y2="32.81" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="109.83" y1="33.06" x2="117.51" y2="33.46" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.47" y1="39.16" x2="121.36" y2="29.06" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="126.47" y1="39.16" x2="128.61" y2="43.41" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.35" y1="44.53" x2="86.47" y2="46.70" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="75.35" y1="44.53" x2="71.48" y2="43.77" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.52" y1="49.67" x2="58.56" y2="47.11" stroke="red" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="55.52" y1="49.67" x2="46.82" y2="56.98" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="47.42" y2="79.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="42.32" y1="60.74" x2="42.73" y2="76.19" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="46.82" y1="56.98" x2="26.94" y2="46.07" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.94" y1="46.07" x2="7.54" y2="58.02" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="26.25" y1="51.90" x2="13.06" y2="60.02" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="7.54" y1="58.02" x2="8.14" y2="80.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="8.14" y1="80.75" x2="28.15" y2="91.53" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="13.53" y1="78.42" x2="27.13" y2="85.75" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="28.15" y1="91.53" x2="47.42" y2="79.71" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="47.42" y1="79.71" x2="65.66" y2="93.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.58" y1="90.50" x2="65.66" y2="93.36" stroke="black" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <line x1="76.58" y1="90.50" x2="81.18" y2="89.30" stroke="blue" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></line>
        <text x="129.32" y="91.65" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="98.79" y="31.17" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="131.57" y="52.55" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="64.22" y="45.66" fill="red" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  O </text>
        <text x="87.51" y="90.94" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  N </text>
        <text x="87.51" y="98.94" fill="blue" font-family="Arial" font-size="10" font-style="normal" font-weight="normal" text-anchor="middle">  H </text>
        </svg>

        </div></td></tr></tbody></table></div>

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
