"""Engine registry: which toolkit handles an object, and which engine creates new molecules (spec A4).

``engine_for`` dispatches on the object's own toolkit and imports only that engine, so an
RDKit molecule never imports OpenEye and the other way round. ``engine_preference`` imports
nothing; ``default_engine`` resolves it the first time cnotebook has to create a molecule.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import threading
from typing import Any

from cnotebook.core.errors import EngineUnavailableError, MixedToolkitError, warn_once
from cnotebook.core.types import ObjectKind
from cnotebook.engines.base import Capability, Engine

__all__ = [
    "ENGINE_NAMES", "Capability", "Engine", "available_engines", "default_engine", "engine_for",
    "engine_preference", "get_engine", "molecule_engine", "require_same_engine",
    "set_engine_preference", "toolkit_of", "validate_preference",
]

ENGINE_NAMES: tuple[str, ...] = ("openeye", "rdkit")
PREFERENCES: tuple[str, ...] = ("auto", *ENGINE_NAMES)
_MODULES: dict[str, str] = {"openeye": "cnotebook.engines.openeye", "rdkit": "cnotebook.engines.rdkit"}
_TOOLKIT_PACKAGES: dict[str, str] = {"openeye": "openeye", "rdkit": "rdkit"}
_INSTALL_HINT = "install cnotebook[openeye] or cnotebook[rdkit]"
# Top-level module names OpenEye classes report: SWIG classes give the bare toolkit module
# ("oechem"), not "openeye.oechem". An explicit set, so an unrelated "oe..." package is not
# taken for OpenEye; a test checks it against the installed openeye package.
_OPENEYE_MODULES: frozenset[str] = frozenset({
    "openeye", "oebioisostere", "oechem", "oedepict", "oedocking", "oeet", "oefastrocs", "oeff", "oegrapheme",
    "oegraphsim", "oegrid", "oeiupac", "oemedchem", "oemolprop", "oeomega", "oequacpac", "oesaiph",
    "oeshape", "oesitehopper", "oespicoli", "oespruce", "oestats", "oeszmap", "oeszybki", "oezap",
})

_LOCK = threading.RLock()
_ENGINES: dict[str, Engine] = {}
_FAILURES: dict[str, EngineUnavailableError] = {}
_PREFERENCE_OVERRIDE: str | None = None


def validate_preference(value: object) -> str:
    """Return *value* when it is ``"auto"``, ``"openeye"`` or ``"rdkit"``.

    :raises ValueError: For anything else.
    """
    if not isinstance(value, str) or value not in PREFERENCES:
        raise ValueError(f"engine must be one of {PREFERENCES} (got {value!r})")
    return value


def available_engines() -> tuple[str, ...]:
    """Engines whose toolkit is importable, probed with ``find_spec`` without importing it."""
    found = []
    for name in ENGINE_NAMES:
        package = _TOOLKIT_PACKAGES[name]
        try:
            if importlib.util.find_spec(package) is not None:
                found.append(name)
        except ValueError:
            # find_spec raises this for a module already imported with ``__spec__`` unset
            # (a pytest plugin preloads openeye that way); that module is importable.
            if package in sys.modules:
                found.append(name)
        except ImportError:
            continue
    return tuple(found)


def get_engine(name: str) -> Engine:
    """The engine called *name*, created on first use.

    :raises ValueError: For an unknown engine name.
    :raises EngineUnavailableError: When the toolkit is missing or (OpenEye) not licensed.
    """
    if name not in ENGINE_NAMES:
        raise ValueError(f"unknown engine {name!r} (valid: {ENGINE_NAMES})")
    with _LOCK:
        engine = _ENGINES.get(name)
        if engine is not None:
            return engine
        failure = _FAILURES.get(name)
        if failure is not None:
            raise failure
        try:
            module = importlib.import_module(_MODULES[name])
            engine = module.ENGINE
        except EngineUnavailableError as exc:
            _FAILURES[name] = exc
            raise
        except ImportError as exc:
            error = EngineUnavailableError(name, f"{_TOOLKIT_PACKAGES[name]} cannot be imported ({exc})")
            _FAILURES[name] = error
            raise error from exc
        _ENGINES[name] = engine
        return engine


def toolkit_of(obj: Any) -> str | None:
    """The toolkit *obj* belongs to, from the module names along its class hierarchy.

    OpenEye's SWIG classes report bare module names such as ``"oechem"`` and ``"oedepict"``,
    so a module whose first dotted component is one of the OpenEye toolkit modules counts as
    OpenEye, as do ``openeye`` and ``openeye.*``. Subclasses defined in user code resolve
    through their toolkit base class. Nothing is imported.
    """
    for cls in type(obj).__mro__:
        module = getattr(cls, "__module__", "") or ""
        first = module.split(".", 1)[0]
        if first in _OPENEYE_MODULES:
            return "openeye"
        if first == "rdkit" or module == "cnotebook.engines.rdkit" or module.startswith("cnotebook.engines.rdkit."):
            return "rdkit"
    return None


def engine_for(obj: Any) -> tuple[Engine, ObjectKind] | None:
    """The engine that handles *obj* and what it recognised *obj* as.

    :returns: ``None`` for objects of no known toolkit and objects the engine does not handle.
    :raises EngineUnavailableError: When *obj* belongs to a toolkit whose engine cannot be used.
    """
    if obj is None:
        return None
    toolkit = toolkit_of(obj)
    if toolkit is None:
        return None
    engine = get_engine(toolkit)
    kind = engine.kind(obj)
    return None if kind is None else (engine, kind)


def molecule_engine(mol: Any) -> Engine:
    """The engine of a molecule or query molecule.

    :raises TypeError: When *mol* is not a molecule of an installed engine.
    """
    found = engine_for(mol)
    if found is None or found[1] not in (ObjectKind.MOLECULE, ObjectKind.QUERY):
        raise TypeError(f"expected a molecule, got {type(mol).__name__}")
    return found[0]


def find_molecule_engine(obj: Any) -> Engine | None:
    """Return the engine that owns *obj* when it is a molecule or a query molecule (non-raising ``molecule_engine``).

    :param obj: Any value.
    :returns: The owning engine, or ``None`` for ``None`` and for anything that is not a
        molecule of an installed toolkit.
    """
    found = engine_for(obj)
    if found is None or found[1] not in (ObjectKind.MOLECULE, ObjectKind.QUERY):
        return None
    return found[0]


def _config_engine() -> str | None:
    """The ``[render] engine`` value from the config file, or ``None``."""
    from cnotebook import config

    return config.get_config().engine


def engine_preference() -> str:
    """The configured engine preference; never imports a toolkit.

    Precedence: ``configure(engine=...)``, then ``CNOTEBOOK_ENGINE``, then ``[render] engine``
    in the config file, then ``"auto"``. An invalid environment value warns once and counts
    as ``"auto"``.
    """
    if _PREFERENCE_OVERRIDE is not None:
        return _PREFERENCE_OVERRIDE
    env = os.environ.get("CNOTEBOOK_ENGINE")
    if env:
        if env in PREFERENCES:
            return env
        warn_once(f"engine-env:{env}", f"CNOTEBOOK_ENGINE={env!r} is not one of {PREFERENCES}; using 'auto'")
        return "auto"
    return _config_engine() or "auto"


def set_engine_preference(value: str | None) -> None:
    """Set the runtime preference; ``None`` goes back to environment and config resolution.

    :raises ValueError: For an unknown value.
    """
    global _PREFERENCE_OVERRIDE
    _PREFERENCE_OVERRIDE = None if value is None else validate_preference(value)


def default_engine() -> Engine:
    """The engine cnotebook uses when it creates molecules from text.

    ``"auto"`` picks OpenEye when it is importable and licensed, otherwise RDKit. Resolving
    ``"auto"`` may import OpenEye to check the licence; displaying or processing an existing
    molecule never calls this.

    :raises EngineUnavailableError: When no engine can be used.
    """
    preference = engine_preference()
    if preference != "auto":
        return get_engine(preference)
    available = available_engines()
    reasons: dict[str, str] = {}
    for name in ENGINE_NAMES:
        if name not in available:
            reasons[name] = f"{_TOOLKIT_PACKAGES[name]} is not installed"
            continue
        try:
            return get_engine(name)
        except EngineUnavailableError as exc:
            reasons[name] = exc.reason
    causes = "; ".join(f"{name}: {reason}" for name, reason in reasons.items())
    raise EngineUnavailableError("auto", f"neither the OpenEye Toolkits nor RDKit can be used ({causes}); {_INSTALL_HINT}")


def require_same_engine(*objs: Any) -> Engine:
    """The one engine shared by every toolkit object in *objs* (``None`` and strings are skipped).

    :returns: That engine, or :func:`default_engine` when no argument belongs to a toolkit.
    :raises MixedToolkitError: When the objects come from different toolkits.
    """
    toolkits: set[str] = set()
    for obj in objs:
        toolkit = None if obj is None or isinstance(obj, str) else toolkit_of(obj)
        if toolkit is not None:
            toolkits.add(toolkit)
    # Reject a mix before resolving any engine, so an unavailable toolkit cannot mask the mix.
    if len(toolkits) > 1:
        raise MixedToolkitError(
            f"cannot combine {' and '.join(sorted(toolkits))} objects in one operation; "
            "convert them to one toolkit first"
        )
    return get_engine(next(iter(toolkits))) if toolkits else default_engine()


def _reset_for_tests() -> None:
    """Forget cached engines, cached failures and the preference override."""
    global _PREFERENCE_OVERRIDE
    with _LOCK:
        _ENGINES.clear()
        _FAILURES.clear()
        _PREFERENCE_OVERRIDE = None
