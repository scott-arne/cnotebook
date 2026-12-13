"""IPython formatter registration for bare toolkit objects and DataFrames, all by type name."""

import logging
from collections.abc import Callable
from typing import Any

from .core.render import display_to_html, molecule_to_html, oedu_to_html, oeimage_to_html
from .engines import available_engines

try:
    from IPython.core.getipython import get_ipython as _get_ipython
except ModuleNotFoundError:  # IPython is optional
    _get_ipython = None  # type: ignore[assignment]

log = logging.getLogger("cnotebook")

# IPython matches a deferred printer on the class's ``__module__`` and ``__name__``, and both
# libraries have moved the module their DataFrame reports: pandas 3 says "pandas" where
# pandas 2 said "pandas.core.frame". Registering every name a supported release uses costs an
# inert dict entry for the ones that never match, and is what keeps the match working across
# the whole supported range without importing either library to ask.
_PANDAS_DATAFRAME_NAMES = (("pandas", "DataFrame"), ("pandas.core.frame", "DataFrame"))
_POLARS_DATAFRAME_NAMES = (("polars", "DataFrame"), ("polars.dataframe.frame", "DataFrame"))

# RDKit's Mol reports ``rdkit.Chem.rdchem``; the display class is cnotebook's own.
RDKIT_TYPE_NAMES: tuple[tuple[str, str], ...] = (
    ("rdkit.Chem.rdchem", "Mol"),
    ("cnotebook.engines.rdkit.display", "RDKitDisplay"),
)

# IPython matches a deferred printer against every class in an object's MRO by __module__ and
# __name__, so registering a base class covers its subclasses without importing the toolkit.
# OpenEye's SWIG classes report the bare extension module ("oechem"); the package spelling is
# registered too in case a release reports that instead.
_TOOLKIT_TYPE_NAMES: dict[str, tuple[tuple[str, str, str], ...]] = {
    "openeye": (
        ("oechem", "OEMolBase", "molecule"), ("openeye.oechem", "OEMolBase", "molecule"),
        ("oedepict", "OE2DMolDisplay", "display"), ("openeye.oedepict", "OE2DMolDisplay", "display"),
        ("oechem", "OEDesignUnit", "design_unit"), ("openeye.oechem", "OEDesignUnit", "design_unit"),
        ("oedepict", "OEImage", "image"), ("openeye.oedepict", "OEImage", "image"),
    ),
    "rdkit": tuple(
        (module, name, kind)
        for (module, name), kind in zip(RDKIT_TYPE_NAMES, ("molecule", "display"), strict=True)
    ),
}

_RENDERERS: dict[str, Callable[..., str]] = {
    "molecule": molecule_to_html,
    "display": display_to_html,
    "design_unit": oedu_to_html,
    "image": oeimage_to_html,
}


def _html_formatter() -> Any:
    """Return the active shell's ``text/html`` formatter.

    :returns: The formatter, or ``None`` when no IPython shell with a display formatter
        is running.
    """
    shell = _get_ipython() if _get_ipython is not None else None
    if shell is None or shell.display_formatter is None:
        return None
    # pyright reads the traitlets descriptor as ``object``, so the guard above cannot
    # teach it what the attribute holds.
    return shell.display_formatter.formatters["text/html"]  # pyright: ignore[reportAttributeAccessIssue]


def register_ipython_formatters() -> None:
    """Register HTML formatters for the toolkit types cnotebook can draw.

    Only engines that are installed are registered, and only by type name, so no toolkit is
    imported. Calls are idempotent: a type name someone else has already claimed is left alone.
    """
    html_formatter = _html_formatter()
    if html_formatter is None:
        log.debug("[cnotebook] no IPython shell; formatters not registered")
        return
    for engine_name in available_engines():
        for module, name, kind in _TOOLKIT_TYPE_NAMES.get(engine_name, ()):
            if (module, name) in html_formatter.deferred_printers:
                continue
            html_formatter.for_type_by_name(module, name, _RENDERERS[kind])


def _render_pandas(df: Any) -> str:
    """Render a pandas DataFrame through cnotebook, or through pandas if no molecule package is loaded.

    :param df: Frame IPython asked to format.
    :returns: HTML for the frame.
    """
    from cnotebook.frames.providers import frame_providers

    if not frame_providers("pandas"):
        return df._repr_html_()
    try:
        from cnotebook.pandas_ext import render_dataframe
    except ImportError:
        return df._repr_html_()
    return render_dataframe(df)


def _render_polars(df: Any) -> str:
    """Render a polars DataFrame through cnotebook, or through polars if no molecule package is loaded.

    :param df: Frame IPython asked to format.
    :returns: HTML for the frame.
    """
    from cnotebook.frames.providers import frame_providers

    if not frame_providers("polars"):
        return df._repr_html_()
    try:
        from cnotebook.polars_ext import render_polars_dataframe
    except ImportError:
        return df._repr_html_()
    return render_polars_dataframe(df)


def register_dataframe_formatters_by_name() -> None:
    """Register DataFrame HTML formatters by type name, so neither library is imported.

    The renderers import their adapter on the first frame they are handed, which cannot
    happen before the frame's own library is imported.
    """
    html_formatter = _html_formatter()
    if html_formatter is None:
        return
    for names, func in ((_PANDAS_DATAFRAME_NAMES, _render_pandas),
                        (_POLARS_DATAFRAME_NAMES, _render_polars)):
        for module, name in names:
            html_formatter.for_type_by_name(module, name, func)
