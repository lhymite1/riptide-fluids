# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)


def _update_live(_self, context):
    from .operators import apply_settings_to_scene
    try:
        apply_settings_to_scene(context, report=None)
    except Exception:
        # Never let cache / RNA updates crash Blender's UI.
        pass



class RiptideSceneSettings(bpy.types.PropertyGroup):
    simulation_method: EnumProperty(
        name="Method",
        items=(
            ("FLIP", "FLIP", "Splashy, energetic liquid (high FLIP ratio)"),
            ("APIC", "APIC", "Stable, swirly liquid — viscous and small-scale"),
        ),
        default="FLIP",
        update=_update_live,
    )
    resolution: IntProperty(
        name="Resolution",
        description="Voxels on the longest domain edge",
        default=64,
        min=32,
        max=1024,
        update=_update_live,
    )
    preview_resolution: IntProperty(
        name="Preview Resolution",
        default=32,
        min=16,
        max=256,
        update=_update_live,
    )
    time_scale: FloatProperty(
        name="Time Scale",
        default=1.0,
        min=0.01,
        max=10.0,
        update=_update_live,
    )
    cfl: FloatProperty(
        name="CFL",
        default=2.0,
        min=0.5,
        max=8.0,
        update=_update_live,
    )
    frame_start: IntProperty(name="Start", default=1, min=0)
    frame_end: IntProperty(name="End", default=120, min=1)
    use_timeline_range: BoolProperty(name="Use Timeline Range", default=True)
    gravity: FloatVectorProperty(
        name="Gravity",
        default=(0.0, 0.0, -9.81),
        size=3,
        update=_update_live,
    )
    viscosity: FloatProperty(
        name="Viscosity",
        default=0.05,
        min=0.0,
        max=10.0,
        update=_update_live,
    )
    use_viscosity: BoolProperty(name="Use Viscosity", default=False, update=_update_live)
    surface_tension: FloatProperty(
        name="Surface Tension",
        default=0.0,
        min=0.0,
        max=2.0,
        update=_update_live,
    )
    flip_ratio: FloatProperty(
        name="FLIP Ratio",
        default=0.95,
        min=0.0,
        max=1.0,
        update=_update_live,
    )
    particle_radius: FloatProperty(
        name="Particle Radius",
        default=1.0,
        min=0.2,
        max=4.0,
        update=_update_live,
    )
    particle_number: IntProperty(
        name="Particles Per Cell",
        default=4,
        min=1,
        max=16,
        update=_update_live,
    )
    use_mesh: BoolProperty(name="Generate Mesh", default=True, update=_update_live)
    mesh_scale: IntProperty(name="Mesh Subdivisions", default=2, min=1, max=4, update=_update_live)
    use_whitewater: BoolProperty(name="Whitewater", default=False, update=_update_live)
    use_foam: BoolProperty(name="Foam", default=True, update=_update_live)
    use_spray: BoolProperty(name="Spray", default=True, update=_update_live)
    use_bubbles: BoolProperty(name="Bubbles", default=True, update=_update_live)
    use_dust: BoolProperty(name="Dust", default=False, update=_update_live)
    boundary_width: FloatProperty(name="Boundary Width", default=0.0, min=0.0, max=1.0)
    cache_directory: StringProperty(
        name="Cache",
        default="//cache_riptide/",
        subtype="DIR_PATH",
    )
    cache_type: EnumProperty(
        name="Cache Type",
        items=(
            ("REPLAY", "Replay", "Simulate while playing the timeline"),
            ("MODULAR", "Modular", "Bake data and mesh separately"),
            ("ALL", "All", "Bake everything into a final cache"),
        ),
        default="ALL",
        update=_update_live,
    )
    display_mode: EnumProperty(
        name="Display",
        items=(
            ("FINAL", "Final", "Render mesh"),
            ("PREVIEW", "Preview", "Preview mesh"),
            ("PARTICLES", "Particles", "Liquid particles"),
        ),
        default="PREVIEW",
    )


class RiptideObjectSettings(bpy.types.PropertyGroup):
    object_type: EnumProperty(
        name="Type",
        items=(
            ("NONE", "None", ""),
            ("DOMAIN", "Domain", "Contains the simulation"),
            ("FLUID", "Fluid", "Initial liquid volume"),
            ("INFLOW", "Inflow", "Emits liquid"),
            ("OUTFLOW", "Outflow", "Deletes liquid"),
            ("OBSTACLE", "Obstacle", "Solid collision"),
            ("FORCE", "Force Field", "Attract / wind / vortex"),
        ),
        default="NONE",
    )
    enabled: BoolProperty(name="Enabled", default=True)
    inflow_velocity: FloatVectorProperty(name="Inflow Velocity", default=(0.0, 0.0, -1.5), size=3)
    use_inflow_velocity: BoolProperty(name="Use Inflow Velocity", default=True)
    obstacle_friction: FloatProperty(name="Friction", default=0.0, min=0.0, max=1.0)
    is_planar: BoolProperty(name="Planar", default=False)
    force_mode: EnumProperty(
        name="Force Mode",
        items=(
            ("FORCE", "Point", "Attract / repel"),
            ("WIND", "Wind", "Directional wind"),
            ("VORTEX", "Vortex", "Swirl"),
        ),
        default="FORCE",
    )
    force_strength: FloatProperty(name="Strength", default=5.0, min=-50.0, max=50.0)


classes = (RiptideSceneSettings, RiptideObjectSettings)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.riptide = PointerProperty(type=RiptideSceneSettings)
    bpy.types.Object.riptide = PointerProperty(type=RiptideObjectSettings)


def unregister():
    del bpy.types.Object.riptide
    del bpy.types.Scene.riptide
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
