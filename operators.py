# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import bpy
from bpy.props import EnumProperty, StringProperty
from mathutils import Vector


def set_if(obj, name, value):
    if obj is None or not hasattr(obj, name):
        return False
    try:
        setattr(obj, name, value)
        return True
    except Exception:
        return False


def get_fluid_mod(obj):
    if obj is None:
        return None
    for mod in obj.modifiers:
        if mod.type == "FLUID":
            return mod
    return None


def ensure_fluid_mod(obj):
    mod = get_fluid_mod(obj)
    if mod is None:
        mod = obj.modifiers.new(name="Riptide Fluid", type="FLUID")
    return mod


def find_domain(context):
    scene = context.scene
    for obj in scene.objects:
        if getattr(obj, "riptide", None) and obj.riptide.object_type == "DOMAIN":
            return obj
        mod = get_fluid_mod(obj)
        if mod and mod.fluid_type == "DOMAIN":
            return obj
    return None


def _temp_root(tempdir=None):
    if tempdir is None:
        tempdir = getattr(getattr(bpy, "app", None), "tempdir", None) or tempfile.gettempdir()
    tempdir = os.path.normpath(tempdir or tempfile.gettempdir())
    return tempdir or tempfile.gettempdir()


def resolve_cache_directory(raw, blend_filepath=None, tempdir=None):
    """Return an absolute cache path that is never CWD-relative.

    Blender's `//` prefix means "next to the .blend". On an unsaved file,
    `bpy.path.abspath('//cache_riptide/')` collapses to the relative
    `cache_riptide/`. `os.makedirs` then writes into Blender's process CWD,
    which on Windows is often Program Files and raises WinError 5.
    """
    raw = (raw or "//cache_riptide/").strip()
    if blend_filepath is None:
        blend_filepath = getattr(getattr(bpy, "data", None), "filepath", "") or ""
    temp_root = _temp_root(tempdir)

    if raw.startswith("//"):
        rel = raw[2:].replace("\\", "/").strip("/") or "cache_riptide"
        rel = rel.replace("/", os.sep)
        if blend_filepath:
            base = os.path.dirname(os.path.abspath(blend_filepath))
            return os.path.normpath(os.path.join(base, rel))
        return os.path.normpath(os.path.join(temp_root, rel))

    path = os.path.expanduser(raw)
    if not os.path.isabs(path):
        if blend_filepath:
            base = os.path.dirname(os.path.abspath(blend_filepath))
            path = os.path.join(base, path)
        else:
            path = os.path.join(temp_root, os.path.basename(path.rstrip("/\\")) or "cache_riptide")
    return os.path.normpath(path)


def ensure_cache_directory(path, report=None, tempdir=None):
    """Create `path`, falling back to Blender's temp dir if it is not writable."""
    path = os.path.normpath(path or "")
    fallback = os.path.normpath(os.path.join(_temp_root(tempdir), "cache_riptide"))

    def _try_mkdir(candidate):
        os.makedirs(candidate, exist_ok=True)
        if not os.path.isdir(candidate):
            raise PermissionError("not a directory")
        probe = os.path.join(candidate, ".riptide_write_test")
        with open(probe, "wb") as handle:
            handle.write(b"ok")
        try:
            os.remove(probe)
        except OSError:
            pass
        return candidate

    if path:
        try:
            return _try_mkdir(path)
        except OSError as exc:
            if os.path.normcase(path) == os.path.normcase(fallback):
                if report:
                    report({"ERROR"}, f"Cannot create cache folder: {exc}")
                return None
            try:
                created = _try_mkdir(fallback)
            except OSError as exc2:
                if report:
                    report({"ERROR"}, f"Cannot create cache folder: {exc2}")
                return None
            if report:
                report(
                    {"WARNING"},
                    f"Could not write cache to {path}. Using temp folder instead.",
                )
            return created
    try:
        return _try_mkdir(fallback)
    except OSError as exc:
        if report:
            report({"ERROR"}, f"Cannot create cache folder: {exc}")
        return None


def apply_object_scale(obj):
    if obj is None:
        return
    mw = obj.matrix_world.copy()
    loc, rot, _scale = mw.decompose()
    mesh = obj.data
    if getattr(mesh, "transform", None) is None:
        return
    mat = obj.matrix_world.to_3x3().normalized().to_4x4()
    # Prefer the operator so shape keys / instances stay consistent.
    view = bpy.context.view_layer
    prev = view.objects.active
    sel = [o for o in bpy.context.selected_objects]
    for o in sel:
        o.select_set(False)
    obj.select_set(True)
    view.objects.active = obj
    try:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    except Exception:
        pass
    obj.select_set(False)
    for o in sel:
        o.select_set(True)
    view.objects.active = prev
    del loc, rot, mat


def new_cube(context, name, location, scale):
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=location)
    obj = context.view_layer.objects.active
    obj.name = name
    obj.scale = scale
    apply_object_scale(obj)
    return obj


def tag_object(obj, kind):
    obj.riptide.object_type = kind
    obj.riptide.enabled = True
    color = {
        "DOMAIN": (0.35, 0.64, 0.83, 1),
        "FLUID": (0.18, 0.77, 0.71, 1),
        "INFLOW": (0.29, 0.87, 0.50, 1),
        "OUTFLOW": (0.97, 0.44, 0.44, 1),
        "OBSTACLE": (0.83, 0.63, 0.33, 1),
        "FORCE": (0.49, 0.83, 0.91, 1),
    }.get(kind, (1, 1, 1, 1))
    obj.color = color
    obj.display_type = "WIRE" if kind == "DOMAIN" else "TEXTURED"
    obj.show_wire = kind in {"DOMAIN", "INFLOW", "OUTFLOW", "FLUID"}


def apply_settings_to_scene(context, report=None):
    scene = context.scene
    rt = scene.riptide
    domain = find_domain(context)
    if domain is None:
        if report:
            report({"WARNING"}, "No Riptide domain in the scene")
        return False
    mod = ensure_fluid_mod(domain)
    mod.fluid_type = "DOMAIN"
    ds = mod.domain_settings
    set_if(ds, "domain_type", "LIQUID")
    set_if(ds, "resolution_max", rt.resolution)
    set_if(ds, "preview_resolution", rt.preview_resolution)
    set_if(ds, "simulation_method", rt.simulation_method)
    set_if(ds, "flip_ratio", rt.flip_ratio)
    set_if(ds, "time_scale", rt.time_scale)
    set_if(ds, "cfl_condition", rt.cfl)
    set_if(ds, "use_adaptive_timesteps", True)
    set_if(ds, "use_mesh", rt.use_mesh)
    set_if(ds, "mesh_scale", rt.mesh_scale)
    set_if(ds, "particle_radius", rt.particle_radius)
    set_if(ds, "particle_number", rt.particle_number)
    set_if(ds, "use_viscosity", rt.use_viscosity or rt.viscosity > 0.001)
    set_if(ds, "viscosity_value", rt.viscosity)
    set_if(ds, "viscosity", rt.viscosity)
    set_if(ds, "surface_tension", rt.surface_tension)
    set_if(ds, "gravity", rt.gravity)
    start = scene.frame_start if rt.use_timeline_range else rt.frame_start
    end = scene.frame_end if rt.use_timeline_range else rt.frame_end
    set_if(ds, "cache_frame_start", start)
    set_if(ds, "cache_frame_end", end)
    set_if(ds, "cache_type", rt.cache_type)
    try:
        cache = resolve_cache_directory(rt.cache_directory)
        cache = ensure_cache_directory(cache, report)
        if cache:
            set_if(ds, "cache_directory", cache)
            if not bpy.data.filepath and report:
                report(
                    {"INFO"},
                    "Blend file is unsaved — cache is in Blender's temp folder. Save the .blend to keep it next to the file.",
                )
    except Exception as exc:
        if report:
            report({"WARNING"}, f"Cache folder skipped: {exc}")
    set_if(ds, "use_spray_particles", rt.use_whitewater and rt.use_spray)
    set_if(ds, "use_foam_particles", rt.use_whitewater and rt.use_foam)
    set_if(ds, "use_bubble_particles", rt.use_whitewater and rt.use_bubbles)
    set_if(ds, "use_dust_particles", rt.use_whitewater and rt.use_dust)

    for obj in scene.objects:
        rp = getattr(obj, "riptide", None)
        if rp is None or rp.object_type in {"NONE", "DOMAIN"}:
            continue
        if not rp.enabled:
            continue
        if rp.object_type in {"FLUID", "INFLOW", "OUTFLOW"}:
            fmod = ensure_fluid_mod(obj)
            fmod.fluid_type = "FLOW"
            fs = fmod.flow_settings
            set_if(fs, "flow_type", "LIQUID")
            behavior = {
                "FLUID": "GEOMETRY",
                "INFLOW": "INFLOW",
                "OUTFLOW": "OUTFLOW",
            }[rp.object_type]
            set_if(fs, "flow_behavior", behavior)
            set_if(fs, "use_plane_init", rp.is_planar)
            if rp.object_type != "OUTFLOW":
                set_if(fs, "use_initial_velocity", rp.use_inflow_velocity)
                set_if(fs, "velocity_coord", rp.inflow_velocity)
                set_if(fs, "fluid_velocity", rp.inflow_velocity)
        elif rp.object_type == "OBSTACLE":
            fmod = ensure_fluid_mod(obj)
            fmod.fluid_type = "EFFECTOR"
            es = fmod.effector_settings
            set_if(es, "effector_type", "COLLISION")
            set_if(es, "surface_distance", 0.0)
            set_if(es, "use_plane_init", rp.is_planar)
            set_if(es, "friction", rp.obstacle_friction)
        elif rp.object_type == "FORCE":
            if obj.field is None:
                try:
                    bpy.ops.object.forcefield_toggle()
                except Exception:
                    pass
            if getattr(obj, "field", None):
                set_if(obj.field, "type", rp.force_mode)
                set_if(obj.field, "strength", rp.force_strength)
    return True


def run_fluid_op(context, domain, idname):
    if domain is None:
        return False
    view = context.view_layer
    prev = view.objects.active
    try:
        view.objects.active = domain
        domain.select_set(True)
        op = getattr(bpy.ops.fluid, idname, None)
        if op is None:
            return False
        result = op()
        return "FINISHED" in result or "RUNNING_MODAL" in result
    except Exception:
        return False
    finally:
        view.objects.active = prev


class RIPTIDE_OT_quick_setup(bpy.types.Operator):
    bl_idname = "riptide.quick_setup"
    bl_label = "Quick Setup — Dam Break"
    bl_description = "Create a domain, fluid column, and obstacle ready to bake"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.length_unit = "METERS"
        scene.gravity = (0.0, 0.0, -9.81)
        scene.frame_start = 1
        scene.frame_end = 120
        rt = scene.riptide
        rt.simulation_method = "FLIP"
        rt.resolution = 64
        rt.use_mesh = True
        rt.cache_type = "ALL"

        domain = new_cube(context, "Riptide_Domain", (0.0, 0.0, 1.2), (2.0, 1.1, 1.2))
        tag_object(domain, "DOMAIN")
        fluid = new_cube(context, "Riptide_Fluid", (-0.85, 0.0, 0.95), (0.85, 0.95, 0.85))
        tag_object(fluid, "FLUID")
        block = new_cube(context, "Riptide_Obstacle", (0.7, 0.0, 0.4), (0.35, 0.55, 0.4))
        tag_object(block, "OBSTACLE")
        apply_settings_to_scene(context, self.report)
        self.report({"INFO"}, "Dam break ready — press Bake All")
        return {"FINISHED"}


class RIPTIDE_OT_create_object(bpy.types.Operator):
    bl_idname = "riptide.create_object"
    bl_label = "Create Riptide Object"
    bl_options = {"REGISTER", "UNDO"}

    object_type: EnumProperty(
        items=(
            ("DOMAIN", "Domain", ""),
            ("FLUID", "Fluid", ""),
            ("INFLOW", "Inflow", ""),
            ("OUTFLOW", "Outflow", ""),
            ("OBSTACLE", "Obstacle", ""),
            ("FORCE", "Force Field", ""),
        )
    )

    def execute(self, context):
        kind = self.object_type
        if kind == "DOMAIN" and find_domain(context):
            self.report({"ERROR"}, "A domain already exists")
            return {"CANCELLED"}
        loc = context.scene.cursor.location.copy()
        if kind == "FORCE":
            bpy.ops.object.empty_add(type="SPHERE", location=loc)
            obj = context.view_layer.objects.active
            obj.name = "Riptide_Force"
            obj.empty_display_size = 0.35
            tag_object(obj, "FORCE")
            try:
                bpy.ops.object.forcefield_toggle()
            except Exception:
                pass
            if getattr(obj, "field", None):
                obj.field.type = "FORCE"
                obj.field.strength = 5.0
        else:
            scales = {
                "DOMAIN": Vector((2.0, 2.0, 2.0)),
                "FLUID": Vector((0.6, 0.6, 0.6)),
                "INFLOW": Vector((0.35, 0.2, 0.35)),
                "OUTFLOW": Vector((0.4, 0.3, 0.4)),
                "OBSTACLE": Vector((0.4, 0.4, 0.4)),
            }
            obj = new_cube(context, f"Riptide_{kind.title()}", loc, scales[kind])
            tag_object(obj, kind)
        apply_settings_to_scene(context, self.report)
        return {"FINISHED"}


class RIPTIDE_OT_apply_settings(bpy.types.Operator):
    bl_idname = "riptide.apply_settings"
    bl_label = "Apply Settings to Domain"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if apply_settings_to_scene(context, self.report):
            self.report({"INFO"}, "Settings pushed to the domain")
            return {"FINISHED"}
        return {"CANCELLED"}


class RIPTIDE_OT_apply_transforms(bpy.types.Operator):
    bl_idname = "riptide.apply_transforms"
    bl_label = "Apply Scales on Simulation Objects"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        count = 0
        for obj in context.scene.objects:
            rp = getattr(obj, "riptide", None)
            if rp and rp.object_type != "NONE":
                apply_object_scale(obj)
                count += 1
        self.report({"INFO"}, f"Applied scale on {count} objects")
        return {"FINISHED"}


class RIPTIDE_OT_select_type(bpy.types.Operator):
    bl_idname = "riptide.select_type"
    bl_label = "Select Type"
    bl_options = {"REGISTER", "UNDO"}
    object_type: StringProperty()

    def execute(self, context):
        bpy.ops.object.select_all(action="DESELECT")
        for obj in context.scene.objects:
            rp = getattr(obj, "riptide", None)
            if rp and rp.object_type == self.object_type:
                obj.select_set(True)
                context.view_layer.objects.active = obj
        return {"FINISHED"}


class RIPTIDE_OT_bake(bpy.types.Operator):
    bl_idname = "riptide.bake"
    bl_label = "Bake All"
    bl_description = "Apply settings and bake the Mantaflow liquid cache"

    def execute(self, context):
        domain = find_domain(context)
        if domain is None:
            self.report({"ERROR"}, "Create a Domain first")
            return {"CANCELLED"}
        apply_settings_to_scene(context, self.report)
        if not run_fluid_op(context, domain, "bake_all"):
            if not run_fluid_op(context, domain, "bake_data"):
                self.report({"WARNING"}, "Could not invoke bake — use Physics > Fluid > Bake")
                return {"CANCELLED"}
        self.report({"INFO"}, "Bake started")
        return {"FINISHED"}


class RIPTIDE_OT_free_cache(bpy.types.Operator):
    bl_idname = "riptide.free_cache"
    bl_label = "Free Cache"

    def execute(self, context):
        domain = find_domain(context)
        if domain is None:
            return {"CANCELLED"}
        if not run_fluid_op(context, domain, "free_all"):
            run_fluid_op(context, domain, "free_data")
        self.report({"INFO"}, "Cache freed")
        return {"FINISHED"}


class RIPTIDE_OT_pause_bake(bpy.types.Operator):
    bl_idname = "riptide.pause_bake"
    bl_label = "Pause Bake"

    def execute(self, context):
        domain = find_domain(context)
        run_fluid_op(context, domain, "pause_bake")
        return {"FINISHED"}


class RIPTIDE_OT_water_material(bpy.types.Operator):
    bl_idname = "riptide.water_material"
    bl_label = "Assign Water Material"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        domain = find_domain(context)
        if domain is None:
            self.report({"ERROR"}, "No domain")
            return {"CANCELLED"}
        mat = bpy.data.materials.get("Riptide_Water")
        if mat is None:
            mat = bpy.data.materials.new("Riptide_Water")
        mat.use_nodes = True
        nt = mat.node_tree
        principled = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if principled:
            def sock(names, value):
                for name in names:
                    if name in principled.inputs:
                        principled.inputs[name].default_value = value
                        return
            sock(("Base Color",), (0.05, 0.22, 0.28, 1.0))
            sock(("Roughness",), 0.02)
            sock(("Metallic",), 0.0)
            sock(("IOR",), 1.333)
            sock(("Transmission Weight", "Transmission"), 1.0)
            sock(("Alpha",), 1.0)
            sock(("Coat Weight", "Clearcoat"), 0.2)
        if domain.data.materials:
            domain.data.materials[0] = mat
        else:
            domain.data.materials.append(mat)
        self.report({"INFO"}, "Water material assigned to the domain")
        return {"FINISHED"}


class RIPTIDE_OT_load_preset(bpy.types.Operator):
    bl_idname = "riptide.load_preset"
    bl_label = "Load Preset"
    bl_options = {"REGISTER", "UNDO"}
    preset: EnumProperty(
        items=(
            ("DAM", "Dam Break", ""),
            ("INFLOW", "Waterfall Inflow", ""),
            ("HONEY", "Viscous Honey", ""),
            ("SPLASH", "Pool Splash", ""),
        )
    )

    def execute(self, context):
        scene = context.scene
        rt = scene.riptide
        if self.preset == "DAM":
            return bpy.ops.riptide.quick_setup()
        if self.preset == "HONEY":
            rt.simulation_method = "APIC"
            rt.use_viscosity = True
            rt.viscosity = 0.8
            rt.surface_tension = 0.4
            rt.flip_ratio = 0.55
            rt.use_whitewater = False
        elif self.preset == "INFLOW":
            rt.simulation_method = "FLIP"
            rt.use_whitewater = True
            rt.use_spray = True
            rt.use_foam = True
        elif self.preset == "SPLASH":
            rt.simulation_method = "FLIP"
            rt.surface_tension = 0.2
            rt.use_whitewater = True
        apply_settings_to_scene(context, self.report)
        self.report({"INFO"}, f"Preset {self.preset} applied to domain settings")
        return {"FINISHED"}


classes = (
    RIPTIDE_OT_quick_setup,
    RIPTIDE_OT_create_object,
    RIPTIDE_OT_apply_settings,
    RIPTIDE_OT_apply_transforms,
    RIPTIDE_OT_select_type,
    RIPTIDE_OT_bake,
    RIPTIDE_OT_free_cache,
    RIPTIDE_OT_pause_bake,
    RIPTIDE_OT_water_material,
    RIPTIDE_OT_load_preset,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
