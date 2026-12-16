import logging
import math
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager

# noinspection PyPackageRequirements
from contextvars import ContextVar
from enum import Enum
from functools import wraps
from typing import Any, ClassVar, Generic, Literal, NamedTuple, TypeVar

from cnotebook.core.errors import warn
from cnotebook.core.vocabulary import IMAGE_FORMATS
from cnotebook.styles import Style, get_style

log = logging.getLogger("cnotebook")


class _Deferred(Enum):
    """
    Sentinel to defer to global context
    This uses the approach suggested by Guido van Rossum
    https://github.com/python/typing/issues/236#issuecomment-227180301
    """
    DEFERRED = 0


DEFERRED = _Deferred.DEFERRED


class CallbackEntry(NamedTuple):
    """One display callback and the engine it is restricted to (``None``: every engine)."""

    func: Callable[[Any], None]
    engine: str | None


def _callback_entry(item: Callable[[Any], None] | CallbackEntry) -> CallbackEntry:
    """Normalise a callable or an entry; a callable keeps its ``cnotebook_engine`` restriction.

    Reading the attribute here is what lets a restricted highlighter survive the legacy
    ``callbacks`` setter, which only ever sees bare callables.
    """
    if isinstance(item, CallbackEntry):
        return item
    return CallbackEntry(item, getattr(item, "cnotebook_engine", None))


def _validate(name: str, value: Any) -> None:
    """Raise ``ValueError`` when *value* is not acceptable for option *name*.

    Deferred values are always accepted.
    """
    if isinstance(value, _Deferred):
        return

    # Reject bool (which is a subclass of int) for numeric options
    if isinstance(value, bool) and name not in ("title", "auto_scale", "bond_width_scaling"):
        raise ValueError(f"{name} must be numeric, not bool")

    if name == "structure_scale":
        if not isinstance(value, (int, float)):
            raise ValueError(f"structure_scale must be numeric (got {type(value).__name__})")
        if not math.isfinite(value):
            raise ValueError(f"structure_scale must be finite (got {value!r})")
        if not value > 0:
            raise ValueError(
                f"structure_scale must be > 0 (got {value!r}). To size structures to the canvas "
                "use auto_scale=True (OEScale_AutoScale is no longer a valid structure_scale)."
            )
    elif name == "image_format":
        if value not in IMAGE_FORMATS:
            raise ValueError(f"image_format must be one of {IMAGE_FORMATS} (got {value!r})")
    elif name in ("width", "height"):
        if not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be numeric (got {type(value).__name__})")
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite (got {value!r})")
        if value < 0:
            raise ValueError(f"{name} must be >= 0 (got {value!r})")
    elif name in ("min_width", "min_height", "max_width", "max_height"):
        if value is not None:
            if not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be numeric or None (got {type(value).__name__})")
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite (got {value!r})")
            if not value > 0:
                raise ValueError(f"{name} must be None or > 0 (got {value!r})")
    elif name == "device_pixel_ratio":
        if not isinstance(value, (int, float)):
            raise ValueError(f"device_pixel_ratio must be numeric (got {type(value).__name__})")
        if not math.isfinite(value):
            raise ValueError(f"device_pixel_ratio must be finite (got {value!r})")
        if not value >= 1.0:
            raise ValueError(f"device_pixel_ratio must be >= 1.0 (got {value!r})")
    elif name in ("atom_label_font_scale", "title_font_scale"):
        if not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be numeric (got {type(value).__name__})")
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite (got {value!r})")
        if not value > 0:
            raise ValueError(f"{name} must be > 0 (got {value!r})")
    elif name == "style":
        # get_style raises ValueError for an unknown name and TypeError for a wrong type;
        # both are reported as ValueError so configure() and config files treat them alike.
        try:
            get_style(value)
        except TypeError as exc:
            raise ValueError(str(exc)) from exc
    elif name == "max_heavy_atoms" and value is not None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"max_heavy_atoms must be an integer or None (got {type(value).__name__})")
        if value < 1:
            raise ValueError(f"max_heavy_atoms must be None or >= 1 (got {value!r})")


########################################################################################################################
# Global Rendering Context
########################################################################################################################

T = TypeVar('T')


class DeferredValue(Generic[T]):
    """A value that can be deferred to the global CNotebook context.

    When a value is set to ``DEFERRED``, accessing it will look up the
    corresponding attribute from the global context instead.
    """

    def __init__(self, name: str, value: T | _Deferred):
        """Create a deferred value.

        :param name: Attribute name to look up in global context when deferred.
        :param value: Initial value, or ``DEFERRED`` to use global context.
        """
        self.name = name
        self._value = value
        self._initial_value = value

    def reset(self):
        """
        Reset this deferred value to the initial value (when the object was created)
        """
        self._value = self._initial_value

    @property
    def is_deferred(self) -> bool:
        """
        Check if the value is deferred to the global context
        :return: True if the value is deferred to the global
        """
        return self._value is DEFERRED

    def get(self) -> T:
        """
        If the value is DEFERRED then we defer to the local context
        :return: Value
        """
        value = self._value
        if isinstance(value, _Deferred):
            ctx = cnotebook_context.get()
            if not hasattr(ctx, self.name):
                raise AttributeError(f"Global context missing attribute '{self.name}'")
            return getattr(ctx, self.name)
        return value

    def set(self, value: T | _Deferred) -> None:
        """
        Set a value (we never set the global context)
        :param value: Value to set
        """
        self._value = value

    def __str__(self):
        return str(self.get())

    def __repr__(self):
        return repr(self.get())


class CNotebookContext:
    """Context for rendering OpenEye objects in IPython/Jupyter environments.

    This context controls how molecules and other OpenEye objects are rendered
    as images. It supports deferred values that fall back to a global context.

    :cvar supported_mime_types: Mapping of image formats to MIME types.
    """

    # Supported image formats and their MIME types for rendering
    supported_mime_types: ClassVar[dict[str, str]] = {
        'png': 'image/png',
        'svg': 'image/svg+xml'
    }

    def __init__(
            self,
            *,
            width: float | _Deferred = 0,
            height: float | _Deferred = 0,
            min_width: float | None | _Deferred = 200.0,
            min_height: float | None | _Deferred = 200.0,
            max_width: float | None | _Deferred = None,
            max_height: float | None | _Deferred = None,
            structure_scale: float | _Deferred = 0.6,
            auto_scale: bool | _Deferred = False,
            atom_label_font_scale: float | _Deferred = 1.15,
            title_font_scale: float | _Deferred = 1.0,
            image_format: str | _Deferred = "png",
            bond_width_scaling: bool | _Deferred = False,
            callbacks: Iterable[Callable[[Any], None] | CallbackEntry] | None | _Deferred = None,
            scope: Literal["local", "global"] = "global",
            title: bool | _Deferred = True,
            max_heavy_atoms: int | None | _Deferred = 100,
            device_pixel_ratio: float | _Deferred = 2.0,
            style: str | Style | _Deferred = "openeye"
    ):
        """Create a rendering context.

        :param width: Image width in pixels. If 0, determined by structure scale.
        :param height: Image height in pixels. If 0, determined by structure scale.
        :param min_width: Minimum image width in pixels (prevents tiny images).
        :param min_height: Minimum image height in pixels (prevents tiny images).
        :param max_width: Maximum image width in pixels, or None for no limit.
        :param max_height: Maximum image height in pixels, or None for no limit.
        :param structure_scale: Scale factor applied to OpenEye's default
            structure scale (``oedepict.OEScale_Default``). A value of ``1.0``
            renders at OpenEye's default; the CNotebook default of ``0.6``
            renders slightly smaller. Ignored when ``auto_scale`` is ``True``.
        :param auto_scale: When ``True``, size the structure to fill the image
            canvas (OpenEye AutoScale) instead of using ``structure_scale``.
            Enables the min/max width/height enforcement in
            :meth:`create_molecule_display`. Defaults to ``False``.
        :param atom_label_font_scale: Scale factor for atom labels. Must be greater
            than 0; 0.5 to 2.0 is a recommended range, not a limit.
        :param title_font_scale: Scale factor for title font. Must be greater than 0;
            0.5 to 2.0 is a recommended range, not a limit.
        :param image_format: Output image format ("png" or "svg").
        :param bond_width_scaling: Whether to scale bond widths with structure scale.
        :param callbacks: List of callables (or `CallbackEntry` items) invoked on the native display before rendering.
            Each callback receives a per-render copy of the display, so annotations it
            adds never reach the caller's own display object. That copy shares the
            caller's underlying molecule, so a callback must annotate the display
            (labels, highlights, colours) and must not mutate the molecule; mutating it
            breaks the M05 guarantee that displaying a molecule never changes it.
        :param scope: Context scope - "local" defers unset values to global context,
            "global" uses defaults directly.
        :param title: Whether to display molecule titles.
        :param max_heavy_atoms: Maximum number of heavy atoms for a molecule to be
            rendered. Molecules exceeding this limit show a placeholder image instead.
            Set to None to disable the limit.
        :param style: Style preset name or :class:`~cnotebook.styles.Style` used by both
            engines. Defaults to ``"openeye"``, which reproduces the OpenEye Toolkits' look.
        """
        for _name, _value in (
            ("width", width), ("height", height), ("min_width", min_width), ("min_height", min_height),
            ("max_width", max_width), ("max_height", max_height), ("structure_scale", structure_scale),
            ("atom_label_font_scale", atom_label_font_scale), ("title_font_scale", title_font_scale),
            ("image_format", image_format), ("max_heavy_atoms", max_heavy_atoms),
            ("device_pixel_ratio", device_pixel_ratio), ("style", style),
        ):
            _validate(_name, _value)
        self._width = DeferredValue[float]("width", width)
        self._height = DeferredValue[float]("height", height)
        self._min_height = DeferredValue[float | None]("min_height", min_height)
        self._min_width = DeferredValue[float | None]("min_width", min_width)
        self._max_width = DeferredValue[float | None]("max_width", max_width)
        self._max_height = DeferredValue[float | None]("max_height", max_height)
        self._structure_scale = DeferredValue[float]("structure_scale", structure_scale)
        self._auto_scale = DeferredValue[bool]("auto_scale", auto_scale)
        self._atom_label_font_scale = DeferredValue[float]("atom_label_font_scale", atom_label_font_scale)
        self._title_font_scale = DeferredValue[float]("title_font_scale", title_font_scale)
        self._image_format = DeferredValue[str]("image_format", image_format)
        self._bond_width_scaling = DeferredValue[bool]("bond_width_scaling", bond_width_scaling)
        self._title = DeferredValue[bool]("title", title)
        self._max_heavy_atoms = DeferredValue[int | None]("max_heavy_atoms", max_heavy_atoms)
        self._device_pixel_ratio = DeferredValue[float]("device_pixel_ratio", device_pixel_ratio)
        self._style = DeferredValue[str | Style]("style", style)
        self._scope: Literal["local", "global"] = scope

        # Set the callbacks (and do some type checking). Entries are stored, not bare
        # callables, so an engine restriction travels with copies and clones.
        if callbacks is None:
            self._callbacks = DeferredValue[list[CallbackEntry]](
                "callback_entries",
                DEFERRED if scope == "local" else []
            )
        elif isinstance(callbacks, (str, bytes)):
            # A str is iterable, so the branch below would otherwise store one
            # "callback" per character and fail much later, inside a render.
            raise TypeError(f'Invalid type for display callbacks: {type(callbacks).__name__}')
        elif isinstance(callbacks, Iterable):
            # A one-shot iterable is spent by the first pass over it, so materialise it
            # before checking the elements; the list below is the only copy that exists.
            _callbacks = list(callbacks)
            for _index, _callback in enumerate(_callbacks):
                if not isinstance(_callback, CallbackEntry) and not callable(_callback):
                    raise TypeError(
                        f'Invalid type for display callback at index {_index}: {type(_callback).__name__}'
                    )
            self._callbacks = DeferredValue[list[CallbackEntry]](
                "callback_entries",
                [_callback_entry(c) for c in _callbacks]
            )
        elif callbacks is DEFERRED:
            self._callbacks = DeferredValue[list[CallbackEntry]](
                "callback_entries",
                DEFERRED
            )
        else:
            raise TypeError(f'Invalid type for display callbacks: {type(callbacks).__name__}')

    @property
    def width(self) -> float:
        return self._width.get()

    @width.setter
    def width(self, value: float) -> None:
        _validate("width", value)
        if self.max_width is not None and value > self.max_width:
            warn(f'Width exceeds max_width: {value} > {self.max_width}')

        self._width.set(value)

    @property
    def height(self) -> float:
        return self._height.get()

    @height.setter
    def height(self, value: float) -> None:
        _validate("height", value)
        if self.max_height is not None and value > self.max_height:
            warn(f'Height exceeds max_height: {value} > {self.max_height}')

        self._height.set(value)

    @property
    def min_width(self) -> float | None:
        return self._min_width.get()

    @min_width.setter
    def min_width(self, value: float | None) -> None:
        _validate("min_width", value)
        self._min_width.set(value)

    @property
    def max_width(self) -> float | None:
        return self._max_width.get()

    @max_width.setter
    def max_width(self, value: float | None):
        _validate("max_width", value)
        if value is not None and self.width > value:
            warn(f'Current width exceeds max_width: {self.width} > {value}')

        self._max_width.set(value)

    @property
    def max_height(self) -> float | None:
        return self._max_height.get()

    @max_height.setter
    def max_height(self, value: float | None):
        _validate("max_height", value)
        if value is not None and self.height > value:
            warn(f'Current height exceeds max_height: {self.height} > {value}')

        self._max_height.set(value)

    @property
    def min_height(self) -> float | None:
        return self._min_height.get()

    @min_height.setter
    def min_height(self, value: float | None) -> None:
        _validate("min_height", value)
        self._min_height.set(value)

    @property
    def structure_scale(self) -> float:
        return self._structure_scale.get()

    @structure_scale.setter
    def structure_scale(self, value: float) -> None:
        _validate("structure_scale", value)
        self._structure_scale.set(value)

    @property
    def auto_scale(self) -> bool:
        return self._auto_scale.get()

    @auto_scale.setter
    def auto_scale(self, value: bool) -> None:
        self._auto_scale.set(value)

    @property
    def effective_scale(self) -> float:
        """Resolved OpenEye display scale for the current settings (OpenEye only).

        :returns: ``oedepict.OEScale_AutoScale`` when :attr:`auto_scale` is enabled, otherwise
            ``structure_scale`` multiplied by the style's ``bond_length`` (37.5 px in the
            ``openeye`` preset, OpenEye's ``OEScale_Default``).
        :raises EngineUnavailableError: When the OpenEye Toolkits are not installed or licensed.
        """
        from cnotebook import engines

        engines.get_engine("openeye")
        from cnotebook.engines.openeye.depict import effective_scale

        return effective_scale(self)

    @property
    def atom_label_font_scale(self) -> float:
        return self._atom_label_font_scale.get()

    @atom_label_font_scale.setter
    def atom_label_font_scale(self, value: float) -> None:
        _validate("atom_label_font_scale", value)
        self._atom_label_font_scale.set(value)

    @property
    def title_font_scale(self) -> float:
        return self._title_font_scale.get()

    @title_font_scale.setter
    def title_font_scale(self, value: float) -> None:
        _validate("title_font_scale", value)
        self._title_font_scale.set(value)

    @property
    def device_pixel_ratio(self) -> float:
        """Raster oversampling factor for PNG output (CSS size stays logical)."""
        return self._device_pixel_ratio.get()

    @device_pixel_ratio.setter
    def device_pixel_ratio(self, value: float) -> None:
        _validate("device_pixel_ratio", value)
        self._device_pixel_ratio.set(value)

    @property
    def bond_width_scaling(self) -> bool:
        return self._bond_width_scaling.get()

    @bond_width_scaling.setter
    def bond_width_scaling(self, value: bool) -> None:
        self._bond_width_scaling.set(value)

    @property
    def image_format(self) -> str:
        return self._image_format.get()

    @image_format.setter
    def image_format(self, value: str) -> None:
        _validate("image_format", value)
        self._image_format.set(value)

    @property
    def scope(self) -> Literal["global", "local"]:
        return self._scope

    @property
    def callbacks(self) -> tuple[Callable[[Any], None], ...]:
        """Callables invoked on the native display before each render.

        Each callback receives the display that is about to be rendered. That display shares
        the depiction's molecule copy, so a callback must annotate the display (labels,
        highlights, colours) and must not mutate the molecule. Engine restrictions are kept
        in :attr:`callback_entries`.
        """
        return tuple(entry.func for entry in self._callbacks.get())

    @callbacks.setter
    def callbacks(self, value: Iterable[Callable[[Any], None]]) -> None:
        # str and bytes are iterable, so the Iterable check alone would accept "foo" and
        # store three single-character "callbacks" that only fail inside a later render.
        if isinstance(value, (str, bytes)):
            raise TypeError(f"callbacks must be an iterable of callables (got {type(value).__name__})")
        if not isinstance(value, Iterable):
            raise TypeError(f"callbacks must be iterable (got {type(value).__name__})")
        # A one-shot iterable is spent by the first pass over it, so materialise it
        # before checking the elements; the list below is the only copy that exists.
        callbacks = list(value)
        for index, callback in enumerate(callbacks):
            if not isinstance(callback, CallbackEntry) and not callable(callback):
                raise TypeError(
                    f"callbacks must be an iterable of callables "
                    f"(got {type(callback).__name__} at index {index})"
                )
        self._callbacks.set([_callback_entry(c) for c in callbacks])

    @property
    def callback_entries(self) -> tuple[CallbackEntry, ...]:
        """Every callback with the engine it is restricted to (``None``: every engine)."""
        return tuple(self._callbacks.get())

    def reset_callbacks(self) -> None:
        self._callbacks.set([])

    @property
    def title(self) -> bool:
        return self._title.get()

    @title.setter
    def title(self, value: bool) -> None:
        self._title.set(value)

    @property
    def style(self) -> str | Style:
        """Style preset name, or a :class:`~cnotebook.styles.Style`, used by both engines."""
        return self._style.get()

    @style.setter
    def style(self, value: str | Style) -> None:
        _validate("style", value)
        self._style.set(value)

    def set_style(self, style: str | Style) -> None:
        """Draw everything this context renders, with either engine, in one style.

        On the global context (``cnotebook.cnotebook_context.get()``) this changes every
        render in the session; on a copied context it changes only what that context draws.

        :param style: A registered style name (``"openeye"`` is the default), or a
            :class:`~cnotebook.styles.Style`.
        :raises ValueError: When ``style`` names no registered style.

        Example::

            cnotebook.cnotebook_context.get().set_style("openeye")
        """
        self.style = style

    @property
    def resolved_style(self) -> Style:
        """The :class:`~cnotebook.styles.Style` the current ``style`` option names.

        Looked up on every access, so re-registering a style under the same name takes
        effect on the next render.
        """
        return get_style(self.style)

    @property
    def max_heavy_atoms(self) -> int | None:
        return self._max_heavy_atoms.get()

    @max_heavy_atoms.setter
    def max_heavy_atoms(self, value: int | None) -> None:
        _validate("max_heavy_atoms", value)
        self._max_heavy_atoms.set(value)

    @property
    def image_mime_type(self) -> str:
        mime_type = self.supported_mime_types.get(self.image_format, None)
        if mime_type is None:
            raise KeyError(f'No MIME type registered for image format {self.image_format}')
        return mime_type

    @property
    def display_options(self) -> Any:
        """The ``oedepict.OE2DMolDisplayOptions`` for these settings (OpenEye only).

        :raises EngineUnavailableError: When the OpenEye Toolkits are not installed or licensed.
        """
        from cnotebook import engines

        engines.get_engine("openeye")
        from cnotebook.engines.openeye.depict import display_options

        return display_options(self)

    def add_callback(self, callback: Callable[[Any], None], engine: str | None = None) -> None:
        """Add a callback that annotates the native display before rendering.

        :param callback: Called with the native display.
        :param engine: ``"openeye"`` or ``"rdkit"`` restricts the callback to that engine;
            ``None`` takes the callable's ``cnotebook_engine`` attribute when it has one,
            otherwise the callback runs on every engine.
        :raises ValueError: For an unknown engine name.
        """
        from cnotebook.engines import ENGINE_NAMES

        if engine is not None and engine not in ENGINE_NAMES:
            raise ValueError(f"engine must be one of {ENGINE_NAMES} or None (got {engine!r})")
        entry = _callback_entry(callback) if engine is None else CallbackEntry(callback, engine)
        if self._callbacks.is_deferred:
            self._callbacks.set([])
        entries = list(self._callbacks.get())
        entries.append(entry)
        self._callbacks.set(entries)

    def create_molecule_display(
            self,
            mol: Any,
            min_height: float | None = None,
            min_width: float | None = None
    ) -> Any:
        """Create a native display for an already prepared molecule.

        On OpenEye this is the 4.x algorithm (``cnotebook.engines.openeye.depict.create_display``):
        min/max width/height are only enforced when :attr:`auto_scale` is enabled, because in
        fixed-scale mode the structure decides the canvas and clamping would only pad or crop.
        Other engines build the display through ``engine.make_display`` with the explicit
        minimums written into a context copy.

        :param mol: Prepared molecule; it is displayed as given, not copied.
        :param min_height: Minimum image height (only applied under auto_scale).
        :param min_width: Minimum image width (only applied under auto_scale).
        :returns: The engine's native display.
        :raises TypeError: When *mol* is not a molecule of an installed engine.
        """
        from cnotebook.engines import molecule_engine

        engine = molecule_engine(mol)
        if engine.name == "openeye":
            from cnotebook.engines.openeye.depict import create_display

            return create_display(mol, self, min_width=min_width, min_height=min_height)
        from cnotebook.core.render import Depiction

        ctx = self
        if min_width is not None or min_height is not None:
            ctx = self.copy()
            if min_width is not None:
                ctx.min_width = min_width
            if min_height is not None:
                ctx.min_height = min_height
        return engine.make_display(Depiction(engine, mol, ctx, apply_callbacks=False), ctx, None)

    def reset(self) -> None:
        """
        Reset the rendering context to default values
        """
        self._width.reset()
        self._height.reset()
        self._min_width.reset()
        self._min_height.reset()
        self._max_width.reset()
        self._max_height.reset()
        self._structure_scale.reset()
        self._auto_scale.reset()
        self._atom_label_font_scale.reset()
        self._title_font_scale.reset()
        self._image_format.reset()
        self._bond_width_scaling.reset()
        self._title.reset()
        self._max_heavy_atoms.reset()
        self._device_pixel_ratio.reset()
        self._style.reset()
        self._callbacks.reset()

    def copy(self) -> 'CNotebookContext':
        """
        Copy this object
        :return: Copy of the object
        """
        return CNotebookContext(
            width=self.width,
            height=self.height,
            min_width=self.min_width,
            min_height=self.min_height,
            max_width=self.max_width,
            max_height=self.max_height,
            structure_scale=self.structure_scale,
            auto_scale=self.auto_scale,
            atom_label_font_scale=self.atom_label_font_scale,
            title_font_scale=self.title_font_scale,
            title=self.title,
            image_format=self.image_format,
            bond_width_scaling=self.bond_width_scaling,
            callbacks=self.callback_entries,
            max_heavy_atoms=self.max_heavy_atoms,
            device_pixel_ratio=self.device_pixel_ratio,
            style=self.style,
        )

    def clone(self) -> 'CNotebookContext':
        """
        Copy this context keeping deferred options deferred and the same scope.

        Unlike :meth:`copy`, which resolves every option to whatever the global context
        holds at the moment of the call, this pins nothing: an option left deferred here
        is still deferred in the clone and keeps following the global context.

        :returns: An independent context with the same options and scope.
        """
        def raw(value: DeferredValue[Any]) -> Any:
            return DEFERRED if value.is_deferred else value.get()

        return CNotebookContext(
            width=raw(self._width),
            height=raw(self._height),
            min_width=raw(self._min_width),
            min_height=raw(self._min_height),
            max_width=raw(self._max_width),
            max_height=raw(self._max_height),
            structure_scale=raw(self._structure_scale),
            auto_scale=raw(self._auto_scale),
            atom_label_font_scale=raw(self._atom_label_font_scale),
            title_font_scale=raw(self._title_font_scale),
            title=raw(self._title),
            image_format=raw(self._image_format),
            bond_width_scaling=raw(self._bond_width_scaling),
            # A deferred callback list must stay deferred; a concrete one is copied so the
            # clone and the original cannot hand each other callbacks later.
            callbacks=DEFERRED if self._callbacks.is_deferred else list(self._callbacks.get()),
            max_heavy_atoms=raw(self._max_heavy_atoms),
            device_pixel_ratio=raw(self._device_pixel_ratio),
            style=raw(self._style),
            scope=self._scope,
        )


########################################################################################################################
# !!!!!!!!! Global render context !!!!!!!!!
########################################################################################################################

# Create our global render context. Sharing one instance across every context that has not
# entered a local one is the intended behaviour: callers change process-wide render defaults
# by mutating the object `cnotebook_context.get()` hands back.
_GLOBAL_CONTEXT = CNotebookContext()

cnotebook_context: ContextVar[CNotebookContext] = ContextVar("cnotebook_context", default=_GLOBAL_CONTEXT)


########################################################################################################################
# Decorator to automatically pass global rendering context
########################################################################################################################

def pass_cnotebook_context(func):
    """
    Decorator that passes a copy of the current molecule render context
    :param func: Function to decorate
    :return: Decorated function
    """
    # TODO: Inspect func signature and check that it uses the ctx keyword
    @wraps(func)
    def call_with_render_context(*args, **kwargs):

        # If we happened to be called with a custom molecule render context
        if "ctx" in kwargs:
            ctx = kwargs.pop("ctx")

            if ctx is None:
                ctx = cnotebook_context.get().copy()

            # Other things are not OK
            elif not isinstance(ctx, CNotebookContext):
                raise TypeError(
                    f"Received object of type type {type(ctx).__name__} "
                    f"for OERenderContext (ctx) when calling {func.__name__}"
                )
        else:
            ctx = cnotebook_context.get().copy()

        # Call the function
        return func(*args, **kwargs, ctx=ctx)
    return call_with_render_context


########################################################################################################################
# Local rendering context
########################################################################################################################

def create_local_context(
        width: float | _Deferred = DEFERRED,
        height: float | _Deferred = DEFERRED,
        min_width: float | None | _Deferred = DEFERRED,
        min_height: float | None | _Deferred = DEFERRED,
        max_width: float | None | _Deferred = DEFERRED,
        max_height: float | None | _Deferred = DEFERRED,
        structure_scale: float | _Deferred = DEFERRED,
        auto_scale: bool | _Deferred = DEFERRED,
        atom_label_font_scale: float | _Deferred = DEFERRED,
        title_font_scale: float | _Deferred = DEFERRED,
        image_format: str | _Deferred = DEFERRED,
        bond_width_scaling: bool | _Deferred = DEFERRED,
        callbacks: Iterable[Callable[[Any], None] | CallbackEntry] | None | _Deferred = DEFERRED,
        title: bool | _Deferred = DEFERRED,
        max_heavy_atoms: int | None | _Deferred = DEFERRED,
        device_pixel_ratio: float | _Deferred = DEFERRED,
        style: str | Style | _Deferred = DEFERRED
) -> CNotebookContext:
    return CNotebookContext(
        width=width,
        height=height,
        min_width=min_width,
        min_height=min_height,
        max_width=max_width,
        max_height=max_height,
        structure_scale=structure_scale,
        auto_scale=auto_scale,
        atom_label_font_scale=atom_label_font_scale,
        title_font_scale=title_font_scale,
        image_format=image_format,
        bond_width_scaling=bond_width_scaling,
        callbacks=callbacks,
        title=title,
        max_heavy_atoms=max_heavy_atoms,
        device_pixel_ratio=device_pixel_ratio,
        style=style,
        scope="local"
    )


def get_series_context(metadata: dict[Any, Any], save: bool = False) -> CNotebookContext:
    """
    Get the series context, else wrap the global context into a series context. This looks for the key "cnotebook" in
    the metadta.
    :param metadata: Series metadata
    :param save: Whether to save any new metadata object that we create
    :return: Series rendering context
    """
    ctx = metadata.get("cnotebook", create_local_context())

    # Make sure context is a valid object
    if not isinstance(ctx, CNotebookContext):
        warn(f"Replacing unexpected object of type {type(ctx).__name__} for metadata key 'cnotebook' with a local context")

        ctx = create_local_context()

    if save:
        metadata["cnotebook"] = ctx

    return ctx


# Server-friendly alias. The HTTP layer constructs explicit RenderContext
# instances and never relies on the global cnotebook_context ContextVar.
RenderContext = CNotebookContext


@contextmanager
def render_options(**options: Any) -> Iterator[CNotebookContext]:
    """Temporarily override global render options for the enclosed block.

    :param options: ``CNotebookContext`` attribute names and values.
    :returns: The temporary context that is active inside the block.
    :raises TypeError: If an option name is not a context attribute.
    """
    for name in options:
        attr = getattr(CNotebookContext, name, None)
        if not isinstance(attr, property):
            raise TypeError(f"Unknown render option {name!r}")
        if attr.fset is None:
            raise TypeError(f"Render option {name!r} is read-only")
    temporary = cnotebook_context.get().copy()
    for name, value in options.items():
        setattr(temporary, name, value)
    token = cnotebook_context.set(temporary)
    try:
        yield temporary
    finally:
        cnotebook_context.reset(token)
