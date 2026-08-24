# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from .operators import find_domain


class RiptidePanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Riptide"


class RIPTIDE_PT_helper(RiptidePanel, bpy.types.Panel):
    bl_label = "Helper"
    bl_idname = "RIPTIDE_PT_helper"

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        col.operator("riptide.quick_setup", icon="PHYSICS")
        col.separator()
        grid = col.grid_flow(columns=2, align=True)
        op = grid.operator("riptide.create_object", text="Domain")
        op.object_type = "DOMAIN"
        op = grid.operator("riptide.create_object", text="Fluid")
        op.object_type = "FLUID"
        op = grid.operator("riptide.create_object", text="Inflow")
        op.object_type = "INFLOW"
        op = grid.operator("riptide.create_object", text="Outflow")
        op.object_type = "OUTFLOW"
        op = grid.operator("riptide.create_object", text="Obstacle")
        op.object_type = "OBSTACLE"
        op = grid.operator("riptide.create_object", text="Force")
        op.object_type = "FORCE"
        col.separator()
        col.operator("riptide.apply_transforms", icon="DRIVER_TRANSFORM")
        col.operator("riptide.apply_settings", icon="CHECKMARK")
        row = col.row(align=True)
        row.operator("riptide.bake", icon="PLAY")
        row.operator("riptide.pause_bake", text="", icon="PAUSE")
        col.operator("riptide.free_cache", icon="TRASH")
        col.operator("riptide.water_material", icon="MATERIAL")


class RIPTIDE_PT_object(RiptidePanel, bpy.types.Panel):
    bl_label = "Object"
    bl_idname = "RIPTIDE_PT_object"

    def draw(self, context):
        obj = context.object
        layout = self.layout
        if obj is None or not hasattr(obj, "riptide"):
            layout.label(text="Select an object")
            return
        rp = obj.riptide
        layout.prop(rp, "object_type")
        layout.prop(rp, "enabled")
        if rp.object_type in {"FLUID", "INFLOW"}:
            layout.prop(rp, "use_inflow_velocity")
            layout.prop(rp, "inflow_velocity")
        if rp.object_type in {"FLUID", "INFLOW", "OUTFLOW", "OBSTACLE"}:
            layout.prop(rp, "is_planar")
        if rp.object_type == "OBSTACLE":
            layout.prop(rp, "obstacle_friction")
        if rp.object_type == "FORCE":
            layout.prop(rp, "force_mode")
            layout.prop(rp, "force_strength")


class RIPTIDE_PT_simulation(RiptidePanel, bpy.types.Panel):
    bl_label = "Simulation"
    bl_idname = "RIPTIDE_PT_simulation"

    def draw(self, context):
        rt = context.scene.riptide
        layout = self.layout
        layout.prop(rt, "simulation_method", expand=True)
        layout.prop(rt, "resolution")
        layout.prop(rt, "preview_resolution")
        layout.prop(rt, "time_scale")
        layout.prop(rt, "cfl")
        layout.prop(rt, "flip_ratio")
        layout.prop(rt, "use_timeline_range")
        if not rt.use_timeline_range:
            row = layout.row(align=True)
            row.prop(rt, "frame_start")
            row.prop(rt, "frame_end")


class RIPTIDE_PT_cache(RiptidePanel, bpy.types.Panel):
    bl_label = "Cache"
    bl_idname = "RIPTIDE_PT_cache"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        rt = context.scene.riptide
        layout = self.layout
        layout.prop(rt, "cache_type")
        layout.prop(rt, "cache_directory")
        if not bpy.data.filepath:
            layout.label(text="Unsaved file — cache uses temp folder", icon="INFO")
        domain = find_domain(context)
        if domain:
            layout.label(text=f"Domain: {domain.name}", icon="CUBE")
        else:
            layout.label(text="No domain", icon="ERROR")


class RIPTIDE_PT_world(RiptidePanel, bpy.types.Panel):
    bl_label = "World"
    bl_idname = "RIPTIDE_PT_world"

    def draw(self, context):
        rt = context.scene.riptide
        layout = self.layout
        layout.prop(rt, "gravity")
        layout.prop(rt, "use_viscosity")
        layout.prop(rt, "viscosity")
        layout.prop(rt, "surface_tension")


class RIPTIDE_PT_surface(RiptidePanel, bpy.types.Panel):
    bl_label = "Surface"
    bl_idname = "RIPTIDE_PT_surface"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        rt = context.scene.riptide
        layout = self.layout
        layout.prop(rt, "use_mesh")
        layout.prop(rt, "mesh_scale")
        layout.prop(rt, "particle_radius")
        layout.prop(rt, "particle_number")


class RIPTIDE_PT_whitewater(RiptidePanel, bpy.types.Panel):
    bl_label = "Whitewater"
    bl_idname = "RIPTIDE_PT_whitewater"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        rt = context.scene.riptide
        layout = self.layout
        layout.prop(rt, "use_whitewater")
        col = layout.column()
        col.enabled = rt.use_whitewater
        col.prop(rt, "use_foam")
        col.prop(rt, "use_spray")
        col.prop(rt, "use_bubbles")
        col.prop(rt, "use_dust")


class RIPTIDE_PT_presets(RiptidePanel, bpy.types.Panel):
    bl_label = "Presets"
    bl_idname = "RIPTIDE_PT_presets"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        for pid, label in (
            ("DAM", "Dam Break"),
            ("INFLOW", "Waterfall"),
            ("HONEY", "Honey"),
            ("SPLASH", "Splash"),
        ):
            op = col.operator("riptide.load_preset", text=label)
            op.preset = pid


class RIPTIDE_PT_select(RiptidePanel, bpy.types.Panel):
    bl_label = "Select"
    bl_idname = "RIPTIDE_PT_select"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        for t in ("DOMAIN", "FLUID", "INFLOW", "OUTFLOW", "OBSTACLE", "FORCE"):
            op = col.operator("riptide.select_type", text=t.title())
            op.object_type = t


classes = (
    RIPTIDE_PT_helper,
    RIPTIDE_PT_object,
    RIPTIDE_PT_simulation,
    RIPTIDE_PT_cache,
    RIPTIDE_PT_world,
    RIPTIDE_PT_surface,
    RIPTIDE_PT_whitewater,
    RIPTIDE_PT_presets,
    RIPTIDE_PT_select,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
