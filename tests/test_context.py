import pytest

try:
    from openeye import oechem, oedepict
except ImportError:
    # The RDKit-only CI job runs this module without OpenEye; the tests that need it skip.
    oechem = oedepict = None

requires_openeye = pytest.mark.skipif(oechem is None, reason="OpenEye Toolkits not installed")

from cnotebook.context import (
    DEFERRED,
    CNotebookContext,
    DeferredValue,
    _Deferred,
    cnotebook_context,
    create_local_context,
    get_series_context,
    pass_cnotebook_context,
    render_options,
)
from cnotebook.core.errors import CNotebookWarning


class TestDeferredValue:
    """Test the DeferredValue class"""
    
    def test_init_with_value(self):
        """Test initialization with a concrete value"""
        dv = DeferredValue("test", 42)
        assert dv.name == "test"
        assert dv.get() == 42
        assert not dv.is_deferred
    
    def test_init_with_deferred(self):
        """Test initialization with DEFERRED sentinel"""
        dv = DeferredValue("width", DEFERRED)
        assert dv.name == "width"
        assert dv.is_deferred
        # Value should come from context when accessed
        # For width, it should get some default value
        value = dv.get()
        assert isinstance(value, (int, float))
    
    def test_set_value(self):
        """Test setting a value"""
        dv = DeferredValue("test", 42)
        dv.set(100)
        assert dv.get() == 100
        assert not dv.is_deferred
    
    def test_set_deferred(self):
        """Test setting to deferred"""
        dv = DeferredValue("test", 42)
        dv.set(DEFERRED)
        assert dv.is_deferred
    
    def test_reset(self):
        """Test reset functionality"""
        dv = DeferredValue("test", 42)
        dv.set(100)
        dv.reset()
        assert dv.get() == 42
    
    def test_deferred_missing_attribute(self):
        """Test error when deferred attribute is missing from context"""
        dv = DeferredValue("nonexistent_attribute", DEFERRED)
        # This should raise an AttributeError when trying to access a non-existent attribute
        with pytest.raises(AttributeError):
            dv.get()
    
    def test_str_repr(self):
        """Test string representations"""
        dv = DeferredValue("test", 42)
        assert str(dv) == "42"
        assert repr(dv) == "42"


class TestCNotebookContext:
    """Test the CNotebookContext class"""
    
    @requires_openeye
    def test_init_default(self):
        """Test default initialization"""
        ctx = CNotebookContext()
        assert ctx.width == 0
        assert ctx.height == 0
        assert ctx.min_width == 200.0
        assert ctx.min_height == 200.0
        assert ctx.max_width is None
        assert ctx.max_height is None
        assert ctx.structure_scale == pytest.approx(0.6)
        assert ctx.auto_scale is False
        assert ctx.effective_scale == pytest.approx(0.6 * oedepict.OEScale_Default)
        assert ctx.atom_label_font_scale == pytest.approx(1.15)
        assert ctx.image_format == "png"
        assert ctx.bond_width_scaling is False
        assert ctx.title is True
        assert ctx.max_heavy_atoms == 100
        assert len(ctx.callbacks) >= 0
    
    def test_init_with_parameters(self):
        """Test initialization with custom parameters"""
        ctx = CNotebookContext(
            width=300,
            height=400,
            min_width=100,
            min_height=150,
            max_width=500,
            max_height=600,
            image_format="svg",
            bond_width_scaling=True,
            title=False,
            max_heavy_atoms=50
        )
        assert ctx.width == 300
        assert ctx.height == 400
        assert ctx.min_width == 100
        assert ctx.min_height == 150
        assert ctx.max_width == 500
        assert ctx.max_height == 600
        assert ctx.image_format == "svg"
        assert ctx.bond_width_scaling is True
        assert ctx.title is False
        assert ctx.max_heavy_atoms == 50
    
    def test_property_setters(self):
        """Test property setters"""
        ctx = CNotebookContext()
        
        ctx.width = 300
        assert ctx.width == 300
        
        ctx.height = 400
        assert ctx.height == 400
        
        ctx.min_width = 100
        assert ctx.min_width == 100
        
        ctx.structure_scale = 0.8
        assert ctx.structure_scale == 0.8

        ctx.auto_scale = True
        assert ctx.auto_scale is True

        ctx.image_format = "svg"
        assert ctx.image_format == "svg"
    
    def test_width_max_warning(self):
        """Test warning when width exceeds max_width"""
        ctx = CNotebookContext(max_width=400)
        with pytest.warns(CNotebookWarning, match="exceeds max_width"):
            ctx.width = 500
    
    def test_height_max_warning(self):
        """Test warning when height exceeds max_height"""
        ctx = CNotebookContext(max_height=300)
        with pytest.warns(CNotebookWarning, match="exceeds max_height"):
            ctx.height = 400
    
    def test_image_mime_type(self):
        """Test image MIME type property"""
        ctx = CNotebookContext(image_format="png")
        assert ctx.image_mime_type == "image/png"
        
        ctx.image_format = "svg"
        assert ctx.image_mime_type == "image/svg+xml"
    
    def test_image_mime_type_unknown(self):
        """Test error for unknown image format"""
        ctx = CNotebookContext()
        ctx._image_format.set("unknown")
        with pytest.raises(KeyError, match="No MIME type registered for image format unknown"):
            _ = ctx.image_mime_type
    
    @requires_openeye
    def test_display_options(self):
        """Test display options property"""
        ctx = CNotebookContext(
            width=300,
            height=400,
            structure_scale=0.8,
            atom_label_font_scale=1.4,
            title_font_scale=1.2,
            bond_width_scaling=True,
            title=False
        )
        
        opts = ctx.display_options
        assert isinstance(opts, oedepict.OE2DMolDisplayOptions)
        assert opts.GetWidth() == 300
        assert opts.GetHeight() == 400
        # structure_scale is a factor of OpenEye's default structure scale.
        assert opts.GetScale() == pytest.approx(0.8 * oedepict.OEScale_Default)
        assert opts.GetAtomLabelFontScale() == pytest.approx(1.4)
        assert opts.GetTitleFontScale() == pytest.approx(1.2)
        assert opts.GetBondWidthScaling() is True

    @requires_openeye
    def test_effective_scale_is_factor_of_default(self):
        """effective_scale multiplies structure_scale by OpenEye's default scale."""
        ctx = CNotebookContext(structure_scale=1.0)
        assert ctx.effective_scale == pytest.approx(oedepict.OEScale_Default)

        ctx.structure_scale = 0.5
        assert ctx.effective_scale == pytest.approx(0.5 * oedepict.OEScale_Default)

    @requires_openeye
    def test_auto_scale_overrides_structure_scale(self):
        """auto_scale forces AutoScale regardless of structure_scale."""
        ctx = CNotebookContext(structure_scale=1.5, auto_scale=True)
        assert ctx.effective_scale == oedepict.OEScale_AutoScale
        assert ctx.display_options.GetScale() == oedepict.OEScale_AutoScale

        ctx.auto_scale = False
        assert ctx.effective_scale == pytest.approx(1.5 * oedepict.OEScale_Default)

    def test_copy_preserves_auto_scale(self):
        """copy should preserve auto_scale."""
        assert CNotebookContext(auto_scale=True).copy().auto_scale is True
        assert CNotebookContext(auto_scale=False).copy().auto_scale is False

    def test_add_callback(self):
        """Test adding callbacks"""
        ctx = CNotebookContext()
        
        def dummy_callback(disp):
            pass
        
        initial_count = len(ctx.callbacks)
        ctx.add_callback(dummy_callback)
        assert len(ctx.callbacks) == initial_count + 1
        assert dummy_callback in ctx.callbacks
    
    def test_add_callback_to_deferred(self):
        """Test adding callback when callbacks are deferred"""
        ctx = CNotebookContext(callbacks=DEFERRED, scope="local")
        
        def dummy_callback(disp):
            pass
        
        ctx.add_callback(dummy_callback)
        assert len(ctx.callbacks) == 1
        assert dummy_callback in ctx.callbacks
    
    def test_reset_callbacks(self):
        """reset_callbacks should clear callbacks added to the context."""
        ctx = CNotebookContext()
        
        def dummy_callback(disp):
            pass
        
        ctx.add_callback(dummy_callback)
        ctx.reset_callbacks()

        assert isinstance(ctx.callbacks, tuple)
        assert ctx.callbacks == ()

    def test_reset_clears_added_callbacks(self):
        """reset should restore default empty callbacks after add_callback."""
        ctx = CNotebookContext()

        def dummy_callback(disp):
            pass

        ctx.add_callback(dummy_callback)
        ctx.reset()

        assert ctx.callbacks == ()
    
    @requires_openeye
    def test_create_molecule_display(self):
        """Test creating molecule display"""
        ctx = CNotebookContext(width=300, height=400)
        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCO")
        oedepict.OEPrepareDepiction(mol)

        disp = ctx.create_molecule_display(mol)

        assert isinstance(disp, oedepict.OE2DMolDisplay)
        assert disp.GetWidth() == 300
        assert disp.GetHeight() == 400
    
    def test_max_heavy_atoms_setter(self):
        """Test max_heavy_atoms property setter"""
        ctx = CNotebookContext()
        assert ctx.max_heavy_atoms == 100

        ctx.max_heavy_atoms = 50
        assert ctx.max_heavy_atoms == 50

        ctx.max_heavy_atoms = None
        assert ctx.max_heavy_atoms is None

    def test_copy(self):
        """Test copying context"""
        ctx = CNotebookContext(
            width=300,
            height=400,
            image_format="svg"
        )

        ctx_copy = ctx.copy()
        assert ctx_copy.width == 300
        assert ctx_copy.height == 400
        assert ctx_copy.image_format == "svg"
        assert id(ctx) != id(ctx_copy)  # Different objects
    
    def test_copy_preserves_max_heavy_atoms(self):
        """Test that copy preserves max_heavy_atoms"""
        ctx = CNotebookContext(max_heavy_atoms=75)
        ctx_copy = ctx.copy()
        assert ctx_copy.max_heavy_atoms == 75

        ctx_none = CNotebookContext(max_heavy_atoms=None)
        ctx_none_copy = ctx_none.copy()
        assert ctx_none_copy.max_heavy_atoms is None

    def test_copy_preserves_atom_label_font_scale(self):
        """copy should preserve atom_label_font_scale."""
        ctx = CNotebookContext(atom_label_font_scale=1.7)

        ctx_copy = ctx.copy()

        assert ctx_copy.atom_label_font_scale == pytest.approx(1.7)

    def test_clone_keeps_deferred_options_deferred(self):
        """clone must not resolve deferred options the way copy does."""
        ctx = create_local_context()
        ctx.width = 300

        clone = ctx.clone()

        assert clone is not ctx
        assert clone.scope == "local"
        assert clone.width == 300
        assert clone._image_format.is_deferred
        assert clone._callbacks.is_deferred
        # copy resolves every option, which is what clone exists to avoid
        assert not ctx.copy()._image_format.is_deferred

    def test_clone_copies_resolved_options_and_callbacks(self):
        """A clone carries the resolved options and its own callback list."""
        def callback(disp):
            pass

        ctx = CNotebookContext(width=120, image_format="svg", callbacks=[callback],
                               max_heavy_atoms=None, device_pixel_ratio=3.0)

        clone = ctx.clone()

        assert clone.scope == "global"
        assert clone.width == 120
        assert clone.image_format == "svg"
        assert clone.max_heavy_atoms is None
        assert clone.device_pixel_ratio == pytest.approx(3.0)
        assert clone.callbacks == (callback,)

        clone.reset_callbacks()
        assert ctx.callbacks == (callback,)

    def test_clone_carries_every_constructor_option(self):
        """clone() lists its keywords by hand, so a new option must not slip past it."""
        import inspect

        options = [name for name in inspect.signature(CNotebookContext.__init__).parameters if name != "self"]
        # A local context defers everything, so a dropped keyword shows up as a
        # concrete default in the clone rather than as a deferral.
        source = create_local_context()
        source.width = 321
        source.title = False

        clone = source.clone()

        assert clone.scope == source.scope
        for name in options:
            if name == "scope":
                continue
            mine, theirs = getattr(source, f"_{name}"), getattr(clone, f"_{name}")
            assert theirs.is_deferred == mine.is_deferred, f"clone() dropped {name!r}"
            if not mine.is_deferred:
                assert theirs.get() == mine.get(), f"clone() changed {name!r}"

    def test_clone_follows_the_global_context_for_deferred_options(self):
        """Options left deferred still track the global context after cloning."""
        clone = create_local_context().clone()
        saved = cnotebook_context.get().image_format
        try:
            cnotebook_context.get().image_format = "svg"
            assert clone.image_format == "svg"
        finally:
            cnotebook_context.get().image_format = saved

    def test_reset(self):
        """Test resetting context to defaults"""
        ctx = CNotebookContext()
        ctx.width = 300
        ctx.height = 400
        ctx.image_format = "svg"
        ctx.atom_label_font_scale = 1.7
        ctx.max_heavy_atoms = 50

        ctx.reset()

        # Should be back to defaults
        assert ctx.width == 0
        assert ctx.height == 0
        assert ctx.image_format == "png"
        assert ctx.atom_label_font_scale == pytest.approx(1.15)
        assert ctx.max_heavy_atoms == 100


class TestPassCNotebookContextDecorator:
    """Test the pass_cnotebook_context decorator"""
    
    def test_decorator_with_default_context(self):
        """Test decorator passes default context"""
        @pass_cnotebook_context
        def wrapped(*, ctx):
            return ctx
        
        result = wrapped()
        assert result is not None
        assert isinstance(result, CNotebookContext)
    
    def test_decorator_with_provided_context(self):
        """Test decorator with provided context"""
        @pass_cnotebook_context
        def wrapped(*, ctx):
            return ctx
        
        custom_ctx = CNotebookContext()
        result = wrapped(ctx=custom_ctx)
        assert result == custom_ctx
    
    def test_decorator_with_none_context(self):
        """Test decorator with None context"""
        @pass_cnotebook_context
        def wrapped(*, ctx):
            return ctx
        
        result = wrapped(ctx=None)
        assert result is not None
        assert isinstance(result, CNotebookContext)
    
    def test_decorator_with_invalid_context(self):
        """Test decorator with invalid context type"""
        @pass_cnotebook_context
        def wrapped(*, ctx):
            return ctx
        
        with pytest.raises(TypeError, match="Received object of type.*for OERenderContext"):
            wrapped(ctx="invalid")


class TestCreateLocalContext:
    """Test create_local_context function"""
    
    def test_create_local_context_defaults(self):
        """Test creating local context with defaults"""
        ctx = create_local_context()
        assert ctx.scope == "local"
        assert ctx._width.is_deferred
        assert ctx._height.is_deferred
    
    def test_create_local_context_with_values(self):
        """Test creating local context with specific values"""
        ctx = create_local_context(width=300, height=400, image_format="svg")
        assert ctx.scope == "local"
        assert ctx.width == 300
        assert ctx.height == 400
        assert ctx.image_format == "svg"


class TestGetSeriesContext:
    """Test get_series_context function"""
    
    def test_get_series_context_existing(self):
        """Test getting existing context from metadata"""
        existing_ctx = CNotebookContext(width=300)
        metadata = {"cnotebook": existing_ctx}
        
        result = get_series_context(metadata)
        assert result == existing_ctx
    
    def test_get_series_context_missing(self):
        """Test getting context when missing from metadata"""
        metadata = {}
        
        result = get_series_context(metadata)
        assert isinstance(result, CNotebookContext)
        assert result.scope == "local"
    
    def test_get_series_context_invalid_type(self):
        """Test getting context when invalid type in metadata"""
        metadata = {"cnotebook": "invalid"}

        with pytest.warns(CNotebookWarning, match="Replacing unexpected object"):
            result = get_series_context(metadata)

        assert isinstance(result, CNotebookContext)
        assert result.scope == "local"
    
    def test_get_series_context_save(self):
        """Test saving context to metadata"""
        metadata = {}
        
        result = get_series_context(metadata, save=True)
        assert "cnotebook" in metadata
        assert metadata["cnotebook"] == result


class TestEnum:
    """Test the _Deferred enum"""
    
    def test_deferred_enum(self):
        """Test the DEFERRED sentinel value"""
        assert isinstance(DEFERRED, _Deferred)
        assert DEFERRED == _Deferred.DEFERRED
        assert DEFERRED.value == 0


class TestCNotebookContextEdgeCases:
    """Edge case tests for CNotebookContext covering additional branches."""

    def test_callbacks_invalid_type_raises(self):
        """Test that passing an invalid type for callbacks raises TypeError."""
        with pytest.raises(TypeError, match="Invalid type for display callbacks"):
            CNotebookContext(callbacks=123)

    def test_constructor_rejects_a_string_of_callbacks(self):
        """A str is iterable, so it must be rejected at construction rather than
        stored as one callback per character."""
        with pytest.raises(TypeError, match="Invalid type for display callbacks"):
            CNotebookContext(callbacks="foo")

    def test_setter_rejects_a_string_of_callbacks(self):
        """The same guard on the assignment path: the mistake has to fail here, not
        inside a later render as "'str' object is not callable"."""
        ctx = CNotebookContext()
        with pytest.raises(TypeError, match="callbacks must be an iterable of callables"):
            ctx.callbacks = "foo"
        assert ctx.callbacks == ()

    def test_setter_rejects_non_callable_callbacks(self):
        """An element that cannot be called has to fail here rather than inside a
        render, where it surfaces as "'NoneType' object is not callable"."""
        ctx = CNotebookContext()

        def dummy_callback(disp):
            pass

        with pytest.raises(TypeError, match="callbacks must be an iterable of callables"):
            ctx.callbacks = [None]
        with pytest.raises(TypeError, match="callbacks must be an iterable of callables"):
            ctx.callbacks = [1, dummy_callback]
        assert ctx.callbacks == ()

    def test_constructor_rejects_non_callable_callbacks(self):
        """The constructor applies the same per-element guard as the setter."""

        def dummy_callback(disp):
            pass

        with pytest.raises(TypeError, match="Invalid type for display callback"):
            CNotebookContext(callbacks=[None])
        with pytest.raises(TypeError, match="Invalid type for display callback"):
            CNotebookContext(callbacks=[1, dummy_callback])

    def test_setter_materialises_a_generator_of_callbacks(self):
        """A one-shot iterable is consumed once, so every later read sees the same
        callbacks instead of an empty sequence."""
        ctx = CNotebookContext()

        def dummy_callback(disp):
            pass

        ctx.callbacks = (callback for callback in [dummy_callback])

        assert ctx.callbacks == (dummy_callback,)
        assert ctx.callbacks == (dummy_callback,)

    def test_max_width_below_width_warns(self):
        """Test that setting max_width below current width triggers a warning."""
        ctx = CNotebookContext(width=500)
        with pytest.warns(CNotebookWarning, match="max_width"):
            ctx.max_width = 400

    def test_max_height_below_height_warns(self):
        """Test that setting max_height below current height triggers a warning."""
        ctx = CNotebookContext(height=500)
        with pytest.warns(CNotebookWarning, match="max_height"):
            ctx.max_height = 400

    def test_setters_coverage(self):
        """Exercise min_height, atom_label_font_scale, title_font_scale,
        bond_width_scaling, and title setters."""
        ctx = CNotebookContext()

        ctx.min_height = 300.0
        assert ctx.min_height == 300.0

        ctx.atom_label_font_scale = 1.5
        assert ctx.atom_label_font_scale == 1.5

        ctx.title_font_scale = 0.8
        assert ctx.title_font_scale == 0.8

        ctx.bond_width_scaling = True
        assert ctx.bond_width_scaling is True

        ctx.title = False
        assert ctx.title is False

    @requires_openeye
    def test_create_molecule_display_size_enforcement(self):
        """Test that create_molecule_display respects max_width under AutoScale."""
        ctx = CNotebookContext(max_width=200, auto_scale=True)

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "c1ccc2c(c1)cc1ccc3ccccc3c1c2")  # large molecule
        oedepict.OEPrepareDepiction(mol)

        disp = ctx.create_molecule_display(mol)
        assert isinstance(disp, oedepict.OE2DMolDisplay)
        assert disp.GetWidth() <= 200

    @requires_openeye
    def test_create_molecule_display_fixed_scale_skips_min_enforcement(self):
        """Fixed-scale mode must not pad a small structure up to min_width/min_height."""
        ctx = CNotebookContext(min_width=200, min_height=200)
        assert ctx.auto_scale is False

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCO")  # intrinsic canvas is far smaller than 200
        oedepict.OEPrepareDepiction(mol)

        disp = ctx.create_molecule_display(mol)
        assert disp.GetWidth() < 200
        assert disp.GetHeight() < 200

    @requires_openeye
    def test_create_molecule_display_fixed_scale_skips_max_enforcement(self):
        """Fixed-scale mode must not clamp a large structure down to max_width/max_height."""
        reference_ctx = CNotebookContext()
        ctx = CNotebookContext(max_width=150, max_height=150)
        assert ctx.auto_scale is False

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCCCCCCCCCCCCCCCCCCC")
        oedepict.OEPrepareDepiction(mol)

        reference_disp = reference_ctx.create_molecule_display(mol)
        disp = ctx.create_molecule_display(mol)
        assert reference_disp.GetWidth() > 150 or reference_disp.GetHeight() > 150
        assert disp.GetWidth() == reference_disp.GetWidth()
        assert disp.GetHeight() == reference_disp.GetHeight()

    @requires_openeye
    def test_create_molecule_display_autoscale_enforces_min(self):
        """AutoScale mode pads small structures up to the min canvas."""
        ctx = CNotebookContext(
            min_width=200,
            min_height=200,
            auto_scale=True,
        )

        mol = oechem.OEGraphMol()
        oechem.OESmilesToMol(mol, "CCO")
        oedepict.OEPrepareDepiction(mol)

        disp = ctx.create_molecule_display(mol)
        assert disp.GetWidth() >= 200
        assert disp.GetHeight() >= 200


@requires_openeye
def test_local_context_defers_title_and_label_scale():
    g = cnotebook_context.get()
    saved = (g.title, g.atom_label_font_scale, g.device_pixel_ratio)
    try:
        g.title = False
        g.atom_label_font_scale = 2.0
        g.device_pixel_ratio = 1.0
        loc = create_local_context()
        assert loc.title is False
        assert loc.atom_label_font_scale == 2.0
        assert loc.device_pixel_ratio == 1.0
        assert loc.display_options.GetTitleLocation() == oedepict.OETitleLocation_Hidden
    finally:
        g.title, g.atom_label_font_scale, g.device_pixel_ratio = saved


@pytest.mark.parametrize("value", [0, -1, -0.5])
def test_structure_scale_validation(value):
    ctx = CNotebookContext()
    with pytest.raises(ValueError, match="auto_scale=True"):
        ctx.structure_scale = value
    with pytest.raises(ValueError, match="structure_scale"):
        CNotebookContext(structure_scale=value)


def test_device_pixel_ratio_default_and_copy():
    ctx = CNotebookContext()
    assert ctx.device_pixel_ratio == 2.0
    ctx.device_pixel_ratio = 1.5
    assert ctx.copy().device_pixel_ratio == 1.5
    ctx.reset()
    assert ctx.device_pixel_ratio == 2.0


def test_render_options_restores_global():
    base = cnotebook_context.get()
    base_width = base.width
    with render_options(width=333, image_format="svg") as tmp:
        assert cnotebook_context.get() is tmp
        assert tmp.width == 333 and tmp.image_format == "svg"
        with render_options(width=444):
            assert cnotebook_context.get().width == 444
        assert cnotebook_context.get().width == 333
    assert cnotebook_context.get() is base
    assert base.width == base_width


def test_render_options_rejects_unknown_option():
    with pytest.raises(TypeError, match="no_such_option"), render_options(no_such_option=1):
        pass


@pytest.mark.parametrize(
    "name,value",
    [
        ("width", float("nan")),
        ("height", float("inf")),
        ("structure_scale", float("nan")),
        ("device_pixel_ratio", float("nan")),
        ("atom_label_font_scale", float("inf")),
        ("title_font_scale", float("-inf")),
        ("width", "not a number"),
        ("height", True),
        ("structure_scale", [1.0]),
        ("max_heavy_atoms", 3.14),
        ("max_heavy_atoms", float("nan")),
    ],
)
def test_option_rejects_non_finite_and_wrong_types(name, value):
    """Numeric options must reject NaN, inf, bool, non-numeric, and non-integer max_heavy_atoms."""
    ctx = CNotebookContext()
    with pytest.raises(ValueError, match=name):
        setattr(ctx, name, value)
    with pytest.raises(ValueError, match=name):
        CNotebookContext(**{name: value})


@pytest.mark.parametrize(
    "name,value",
    [
        ("image_format", "gif"),
        ("width", -1),
        ("height", -5),
        ("min_width", 0),
        ("min_height", 0),
        ("max_width", -1),
        ("max_height", -3),
        ("device_pixel_ratio", 0.5),
        ("atom_label_font_scale", 0),
        ("title_font_scale", -1),
        ("max_heavy_atoms", 0),
    ],
)
def test_option_validation_constructor_and_setter(name, value):
    """Test that validation works in both constructor and setter."""
    ctx = CNotebookContext()
    with pytest.raises(ValueError, match=name):
        setattr(ctx, name, value)
    with pytest.raises(ValueError, match=name):
        CNotebookContext(**{name: value})


def test_render_options_applies_callbacks():
    """render_options must support setting callbacks."""
    def my_callback(disp):
        disp.SetWidth(999)
    
    original_callbacks = cnotebook_context.get().callbacks
    try:
        with render_options(callbacks=[my_callback]) as tmp:
            assert len(tmp.callbacks) == 1
            assert tmp.callbacks[0] is my_callback
        assert cnotebook_context.get().callbacks == original_callbacks
    finally:
        cnotebook_context.get().reset_callbacks()


def test_render_options_rejects_read_only_property():
    """render_options must reject genuinely read-only properties like 'scope'."""
    with pytest.raises(TypeError, match="scope"), render_options(scope="local"):
        pass


class TestStyleOption:
    """The deferred style option added in 5.0 (spec B2)."""

    @pytest.fixture
    def scratch_styles(self):
        from cnotebook import styles

        before = dict(styles._REGISTRY)
        yield
        styles._REGISTRY.clear()
        styles._REGISTRY.update(before)

    def test_default_is_openeye(self):
        """A fresh context uses the openeye preset."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.styles import OPENEYE

        ctx = CNotebookContext()
        assert ctx.style == "openeye"
        assert ctx.resolved_style is OPENEYE

    def test_accepts_name_and_style(self, scratch_styles):
        """A registered name or a Style instance is accepted."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.styles import OPENEYE, register_style

        thick = OPENEYE.derive("thick", bond_width=3.0)
        register_style(thick)
        ctx = CNotebookContext()
        ctx.style = "thick"
        assert ctx.resolved_style is thick
        ctx.style = OPENEYE.derive("inline", bond_width=4.0)
        assert ctx.resolved_style.bond_width == 4.0

    def test_unknown_name_raises(self):
        """An unknown name raises ValueError from the setter and the constructor."""
        from cnotebook.core.context import CNotebookContext

        ctx = CNotebookContext()
        with pytest.raises(ValueError, match="no-such-style"):
            ctx.style = "no-such-style"
        with pytest.raises(ValueError, match="no-such-style"):
            CNotebookContext(style="no-such-style")

    def test_local_context_defers_style(self, scratch_styles):
        """A local context follows the global style until it sets its own."""
        from cnotebook.core.context import cnotebook_context, create_local_context
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("thin", bond_width=1.0))
        local = create_local_context()
        global_ctx = cnotebook_context.get()
        previous = global_ctx.style
        try:
            global_ctx.style = "thin"
            assert local.style == "thin"
            local.style = "openeye"
            assert local.style == "openeye"
        finally:
            global_ctx.style = previous

    def test_copy_clone_reset(self, scratch_styles):
        """copy() pins the style, clone() keeps deferral, reset() restores the default."""
        from cnotebook.core.context import CNotebookContext, create_local_context
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("thin", bond_width=1.0))
        ctx = CNotebookContext(style="thin")
        assert ctx.copy().style == "thin"
        assert ctx.clone().style == "thin"
        local = create_local_context()
        assert local.clone()._style.is_deferred
        # reset() restores the value given at construction, so use a default-built context.
        fresh = CNotebookContext()
        fresh.style = "thin"
        fresh.reset()
        assert fresh.style == "openeye"

    def test_render_options_sets_style(self, scratch_styles):
        """render_options(style=...) applies inside the block only."""
        from cnotebook.core.context import cnotebook_context, render_options
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("thin", bond_width=1.0))
        before = cnotebook_context.get().style
        with render_options(style="thin") as ctx:
            assert ctx.style == "thin"
        assert cnotebook_context.get().style == before

    def test_set_style_takes_a_name_or_a_style(self, scratch_styles):
        """set_style sets the style option from a registered name or a Style."""
        from cnotebook.core.context import CNotebookContext
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("thick", bond_width=3.0))
        ctx = CNotebookContext()
        assert ctx.set_style("thick") is None
        assert ctx.style == "thick"
        inline = OPENEYE.derive("inline", bond_width=4.0)
        ctx.set_style(inline)
        assert ctx.resolved_style is inline

    def test_set_style_rejects_an_unknown_name(self):
        """An unknown name raises ValueError and leaves the style unchanged."""
        from cnotebook.core.context import CNotebookContext

        ctx = CNotebookContext()
        with pytest.raises(ValueError, match="no-such-style"):
            ctx.set_style("no-such-style")
        assert ctx.style == "openeye"

    def test_set_style_on_a_copy_stays_in_the_copy(self, scratch_styles):
        """A copied context's style reaches only that copy; the copy keeps it when copied again."""
        from cnotebook.core.context import cnotebook_context
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("thin", bond_width=1.0))
        before = cnotebook_context.get().style
        local = cnotebook_context.get().copy()
        local.set_style("thin")
        assert cnotebook_context.get().style == before
        assert local.copy().style == "thin"

    def test_set_style_on_the_global_context_changes_every_render(self, scratch_styles):
        """Setting the global context's style changes what a render with no context draws."""
        Chem = pytest.importorskip("rdkit.Chem")
        from cnotebook.core.context import cnotebook_context
        from cnotebook.core.render import render_molecule
        from cnotebook.styles import OPENEYE, register_style

        register_style(OPENEYE.derive("heavy", bond_width=6.0))
        mol = Chem.MolFromSmiles("c1ccccc1O")
        global_ctx = cnotebook_context.get()
        previous = global_ctx.style
        default_svg = render_molecule(mol, format="svg")
        try:
            global_ctx.set_style("heavy")
            assert render_molecule(mol, format="svg") != default_svg
        finally:
            global_ctx.style = previous
