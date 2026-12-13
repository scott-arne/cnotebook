"""FrameProvider records: what cnotebook needs to know about each molecule DataFrame package.

One record per package (oepandas, oepolars, rdpandas, rdpolars) says which dtypes the
package owns, which kind of cell each renders as, how to copy a molecule column and how
to build a display column. Records are registered by post-import hooks, so this module
never imports a DataFrame package or a toolkit the session has not imported itself.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial
from types import ModuleType
from typing import Any, Literal

from cnotebook.core.errors import warn
from cnotebook.core.table import ColumnKind
from cnotebook.core.versions import at_least


@dataclass(frozen=True)
class FrameProvider:
    """What cnotebook needs from one molecule DataFrame package.

    :param name: Package name, such as ``"rdpandas"``.
    :param library: ``"pandas"`` or ``"polars"``.
    :param toolkit: ``"openeye"`` or ``"rdkit"``.
    :param module: Importable module name of the package.
    :param minimum_version: Oldest release that implements ``.chem`` protocol v1.
    :param kind_of: Maps a dtype to the kind of cell it renders as; ``ColumnKind.OTHER``
        for dtypes rendered as text, including the package's fingerprint dtype.
    :param copy_molecules: Returns a column of copies of a molecule column.
    :param make_display_column: Builds a display column from ``(name, depictions, state)``,
        where *state* is the index for pandas and the dtype token for polars.
    :param owns_dtype: Whether a dtype belongs to this package.
    """

    name: str
    library: Literal["pandas", "polars"]
    toolkit: Literal["openeye", "rdkit"]
    module: str
    minimum_version: str
    kind_of: Callable[[Any], ColumnKind]
    copy_molecules: Callable[[Any], Any]
    make_display_column: Callable[[str, list[Any], Any], Any]
    owns_dtype: Callable[[Any], bool]


# (library, toolkit, first release with protocol v1) per package. The rd packages carry
# 0.1.0 until their 1.0.0 release (spec I4), so 0.1.0 is the floor during development.
_PACKAGES: dict[str, tuple[Literal["pandas", "polars"], Literal["openeye", "rdkit"], str]] = {
    "oepandas": ("pandas", "openeye", "3.4.0"),
    "oepolars": ("polars", "openeye", "0.6.0"),
    "rdpandas": ("pandas", "rdkit", "0.1.0"),
    "rdpolars": ("polars", "rdkit", "0.1.0"),
}

_PROVIDERS: dict[str, dict[str, FrameProvider]] = {"pandas": {}, "polars": {}}

# Library -> adapter module whose _attach() registers cnotebook's .chem methods. Filled by
# the adapter tasks once each adapter no longer imports a specific package.
_ADAPTERS: dict[str, str] = {"pandas": "cnotebook.pandas_ext", "polars": "cnotebook.polars_ext"}

# Libraries whose namespace already has cnotebook's preference callable.
_DEFAULT_SET: set[str] = set()


def register_frame_provider(provider: FrameProvider) -> None:
    """Register *provider*, replacing an earlier record of the same name.

    :param provider: Record to register.
    """
    _PROVIDERS[provider.library][provider.name] = provider


def frame_providers(library: str) -> tuple[FrameProvider, ...]:
    """List the registered providers of *library*, in registration order.

    :param library: ``"pandas"`` or ``"polars"``.
    :returns: The records; empty when no package of that library has been imported.
    """
    return tuple(_PROVIDERS.get(library, {}).values())


def provider_for_dtype(library: str, dtype: Any) -> FrameProvider | None:
    """Find the provider that owns *dtype*.

    :param library: ``"pandas"`` or ``"polars"``.
    :param dtype: Column dtype.
    :returns: The owning record, or ``None`` for a dtype no provider owns.
    """
    for provider in frame_providers(library):
        if provider.owns_dtype(dtype):
            return provider
    return None


def chem_namespace(library: str) -> ModuleType:
    """Return a ``_chem_namespace`` module that reaches the active ``.chem`` accessor.

    Every copy of the module finds the accessor that registered first, so the copy of
    the first registered provider is as good as any.

    :param library: ``"pandas"`` or ``"polars"``.
    :returns: The module.
    :raises LookupError: When no provider of *library* is registered.
    """
    providers = frame_providers(library)
    if not providers:
        raise LookupError(f"no {library} molecule DataFrame package (oepandas, rdpandas, ...) has been imported")
    return importlib.import_module(f"{providers[0].module}._chem_namespace")


def mixed_toolkit_error(library: str) -> type[Exception]:
    """Return the ``MixedToolkitError`` class the active ``.chem`` accessor raises.

    :param library: ``"pandas"`` or ``"polars"``.
    :returns: The namespace's class, so callers can catch it whichever package registered first.
    """
    return chem_namespace(library).chem_namespace_errors(library)[1]


def ensure_single_toolkit(library: str, dtypes: Iterable[Any], method: str) -> str | None:
    """Check that the owned dtypes among *dtypes* belong to one toolkit.

    :param library: ``"pandas"`` or ``"polars"``.
    :param dtypes: Dtypes of the columns a call works on; unowned dtypes are ignored.
    :param method: Accessor name, used in the message.
    :returns: The shared toolkit, or ``None`` when no dtype is owned.
    :raises TypeError: The namespace's ``MixedToolkitError`` when two toolkits are involved.
    """
    toolkits: set[str] = set()
    for dtype in dtypes:
        provider = provider_for_dtype(library, dtype)
        if provider is not None:
            toolkits.add(provider.toolkit)
    if len(toolkits) > 1:
        raise mixed_toolkit_error(library)(
            f"{method} works on columns of one toolkit at a time; these columns span "
            f"{', '.join(sorted(toolkits))}. Call it on each toolkit's columns separately."
        )
    return next(iter(toolkits), None)


def _preferred_toolkit(library: str) -> str:
    """Pick the toolkit for new molecule columns of *library*.

    Handed to ``set_default_toolkit`` and called only when a ``.chem`` call needs it.
    With one toolkit's providers registered there is nothing to choose, so the engine
    registry is not consulted and nothing is imported.

    :param library: ``"pandas"`` or ``"polars"``.
    :returns: ``"openeye"`` or ``"rdkit"``.
    """
    from cnotebook import engines

    toolkits = {provider.toolkit for provider in frame_providers(library)}
    if len(toolkits) == 1:
        return next(iter(toolkits))
    preference = engines.engine_preference()
    if preference in toolkits:
        return preference
    return engines.default_engine().name


def _types(module: ModuleType, names: Iterable[str]) -> dict[str, type]:
    """Collect the dtype classes a package exposes, skipping names it does not have.

    A name missing from the top level is looked up in the package's ``arrays`` subpackage
    as well: oepandas 3.4.0 exports ``FingerprintDtype`` only from ``oepandas.arrays``.
    """
    arrays = sys.modules.get(f"{module.__name__}.arrays")
    found: dict[str, type] = {}
    for name in names:
        typ = getattr(module, name, None)
        if not isinstance(typ, type) and arrays is not None:
            typ = getattr(arrays, name, None)
        if isinstance(typ, type):
            found[name] = typ
    return found


def _kind_function(classes: dict[str, type], kinds: dict[str, ColumnKind]) -> Callable[[Any], ColumnKind]:
    pairs = tuple((classes[name], kind) for name, kind in kinds.items() if name in classes)

    def kind_of(dtype: Any) -> ColumnKind:
        for typ, kind in pairs:
            if isinstance(dtype, typ):
                return kind
        return ColumnKind.OTHER

    return kind_of


def _pandas_provider(name: str, toolkit: Literal["openeye", "rdkit"], minimum: str) -> FrameProvider:
    """Build the record for oepandas or rdpandas."""
    import pandas as pd

    module = sys.modules[name]
    classes = _types(module, ("MoleculeDtype", "QueryDtype", "DisplayDtype", "DesignUnitDtype", "FingerprintDtype"))
    owned = tuple(classes.values())
    kind_of = _kind_function(classes, {"MoleculeDtype": ColumnKind.MOLECULE, "QueryDtype": ColumnKind.QUERY,
                                       "DisplayDtype": ColumnKind.DISPLAY, "DesignUnitDtype": ColumnKind.DESIGN_UNIT})

    def copy_molecules(series: Any) -> Any:
        # Both packages copy through their own Series method, which keeps the array metadata.
        return series.chem.copy_molecules()

    def make_display_column(label: str, depictions: list[Any], index: Any) -> Any:
        array = module.DisplayArray([d.display if d is not None else None for d in depictions],
                                    metadata={"cnotebook_depictions": depictions})
        return pd.Series(array, index=index, name=label, dtype=module.DisplayDtype())

    return FrameProvider(name=name, library="pandas", toolkit=toolkit, module=name, minimum_version=minimum,
                         kind_of=kind_of, copy_molecules=copy_molecules, make_display_column=make_display_column,
                         owns_dtype=lambda dtype: isinstance(dtype, owned))


def _polars_provider(name: str, toolkit: Literal["openeye", "rdkit"], minimum: str) -> FrameProvider:
    """Build the record for oepolars or rdpolars."""
    import polars as pl

    module = sys.modules[name]
    classes = _types(module, ("MoleculeType", "QueryType", "DisplayType", "DesignUnitType", "FingerprintType"))
    owned = tuple(classes.values())
    kind_of = _kind_function(classes, {"MoleculeType": ColumnKind.MOLECULE, "QueryType": ColumnKind.QUERY,
                                       "DisplayType": ColumnKind.DISPLAY, "DesignUnitType": ColumnKind.DESIGN_UNIT})

    def copy_molecules(series: Any) -> Any:
        # The engine copy keeps every conformer of a multi-conformer OpenEye molecule, which
        # oepolars' own copy (through the graph molecule constructor) would drop.
        from cnotebook.engines import engine_for

        copies = []
        for mol in series.to_list():
            found = None if mol is None else engine_for(mol)
            copies.append(mol if found is None else found[0].copy(mol))
        return pl.Series(series.name, copies, dtype=type(series.dtype)(None))  # type: ignore[call-arg]

    def make_display_column(label: str, depictions: list[Any], token: Any) -> Any:
        return pl.Series(label, [d.display if d is not None else None for d in depictions],
                         dtype=module.DisplayType(token))

    return FrameProvider(name=name, library="polars", toolkit=toolkit, module=name, minimum_version=minimum,
                         kind_of=kind_of, copy_molecules=copy_molecules, make_display_column=make_display_column,
                         owns_dtype=lambda dtype: isinstance(dtype, owned))


def _attach_package(name: str) -> None:
    """Register the record for package *name* and attach cnotebook's methods to its library.

    Runs from a post-import hook. A package too old for protocol v1 is reported and left
    out; the user's import is never broken.

    :param name: One of ``oepandas``, ``oepolars``, ``rdpandas``, ``rdpolars``.
    """
    library, toolkit, minimum = _PACKAGES[name]
    try:
        module = sys.modules.get(name) or importlib.import_module(name)
        version = str(getattr(module, "__version__", ""))
        # InvalidVersion is a ValueError, so an unreadable version lands in the handler below.
        if not at_least(version, minimum):
            raise ImportError(f"{name} {version} is older than {minimum}")
        namespace = importlib.import_module(f"{name}._chem_namespace")
        if getattr(namespace, "CHEM_PROTOCOL", None) != 1:
            raise ImportError(f"{name} implements .chem protocol {getattr(namespace, 'CHEM_PROTOCOL', None)}; "
                              "cnotebook needs protocol 1")
    except (ImportError, AttributeError, ValueError) as exc:
        warn(f"cnotebook {library} integration disabled for {name}: {exc}")
        return
    build = _pandas_provider if library == "pandas" else _polars_provider
    register_frame_provider(build(name, toolkit, minimum))
    if library not in _DEFAULT_SET:
        namespace.set_default_toolkit(library, partial(_preferred_toolkit, library))
        _DEFAULT_SET.add(library)
    adapter = _ADAPTERS.get(library)
    if adapter is not None:
        importlib.import_module(adapter)._attach()


def _attach_oepandas() -> None:
    """Post-import hook for oepandas."""
    _attach_package("oepandas")


def _attach_oepolars() -> None:
    """Post-import hook for oepolars."""
    _attach_package("oepolars")


def _attach_rdpandas() -> None:
    """Post-import hook for rdpandas."""
    _attach_package("rdpandas")


def _attach_rdpolars() -> None:
    """Post-import hook for rdpolars."""
    _attach_package("rdpolars")
