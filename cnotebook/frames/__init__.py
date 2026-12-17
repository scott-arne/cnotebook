"""DataFrame provider support: which packages give cnotebook molecule columns.

Only plain data lives here, so ``cnotebook.__init__`` can read it without importing any
DataFrame library or toolkit. The records themselves are in :mod:`cnotebook.frames.providers`.
"""

#: Molecule DataFrame packages cnotebook adapts, by DataFrame library.
PROVIDER_PACKAGES: dict[str, tuple[str, ...]] = {
    "pandas": ("oepandas", "rdpandas"),
    "polars": ("oepolars", "rdpolars"),
}

#: First release of each provider package that implements ``.chem`` protocol v1; an older
#: release is disabled when it is imported and does not count as available.
PROVIDER_MINIMUM_VERSIONS: dict[str, str] = {
    "oepandas": "3.4.0",
    "oepolars": "0.6.0",
    "rdpandas": "1.0.0",
    "rdpolars": "1.0.0",
}
