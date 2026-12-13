"""DataFrame provider support: which packages give cnotebook molecule columns.

Only plain data lives here, so ``cnotebook.__init__`` can read it without importing any
DataFrame library or toolkit. The records themselves are in :mod:`cnotebook.frames.providers`.
"""

#: Molecule DataFrame packages cnotebook adapts, by DataFrame library.
PROVIDER_PACKAGES: dict[str, tuple[str, ...]] = {
    "pandas": ("oepandas", "rdpandas"),
    "polars": ("oepolars", "rdpolars"),
}
