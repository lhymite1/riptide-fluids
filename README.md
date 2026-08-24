# Riptide Fluids — Blender 5 extension

FLIP-style liquid workflow for Blender 5.0 and newer.

## Install

1. Blender 5 → **Edit → Preferences → Extensions**
2. Dropdown → **Install from Disk**
3. Select `riptide-fluids-blender5.zip`
4. Enable **Riptide Fluids**
5. 3D View → press **N** → **Riptide** tab

## Quick start

1. **File → Save** the .blend (optional but recommended)
2. **Quick Setup — Dam Break**
3. Adjust Resolution / Viscosity / Whitewater
4. **Bake All**
5. Play the timeline

## Cache

Default path is `//cache_riptide/` — next to the saved .blend.

If the file is still unsaved, Riptide writes cache into Blender's temp folder
instead of the process working directory. On Windows that working directory is
often Program Files, which used to raise `PermissionError: [WinError 5]`.

## Object types

| Type | Blender mapping |
| --- | --- |
| Domain | Fluid modifier, type Domain, liquid, FLIP or APIC |
| Fluid | Flow / Geometry (initial volume) |
| Inflow | Flow / Inflow |
| Outflow | Flow / Outflow |
| Obstacle | Effector / Collision |
| Force Field | Empty + force field, domain effector weights |

Riptide is an original toolkit. It uses Blender's built-in Mantaflow FLIP/APIC
solver and does not include or require the commercial Flip Fluids engine.
