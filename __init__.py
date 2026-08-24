# SPDX-License-Identifier: GPL-3.0-or-later
bl_info = {
    "name": "Riptide Fluids",
    "author": "Riptide Fluids",
    "version": (1, 0, 1),
    "blender": (5, 0, 0),
    "location": "View3D > Sidebar > Riptide",
    "description": "FLIP-style liquid simulation toolkit for Blender 5",
    "category": "Physics",
    "doc_url": "",
}

from . import properties, operators, ui


def register():
    properties.register()
    operators.register()
    ui.register()


def unregister():
    ui.unregister()
    operators.unregister()
    properties.unregister()
