"""Optional offline example library for Sverchok. No custom nodes."""
from pathlib import Path

bl_info = {
    "name": "Sverchok Examples",
    "author": "Sverchok Examples contributors",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "Sverchok Node Editor > Examples",
    "description": "Additional example node trees and online ecosystem catalogue",
    "category": "Node",
}

PROVIDER = "Sverchok Examples"
EXAMPLES = Path(__file__).resolve().parent / "json_examples"
CATALOG = "https://vicdoval.github.io/Sverchok-examples/"
_classes = []
_menu = None


def draw_online(self, context):
    self.layout.separator()
    self.layout.operator("wm.url_open", text="Browse online examples", icon="URL").url = CATALOG


def register():
    global _menu
    import bpy
    from sverchok.ui import sv_examples_menu as menu
    if _menu is not None:
        return
    try:
        for folder in sorted(EXAMPLES.iterdir()):
            if folder.is_dir():
                # Sverchok shares a global namespace for example category menus.
                if not folder.name.startswith("Examples "):
                    raise ValueError("Library categories must start with Examples ")
                cls = menu.make_submenu_classes(EXAMPLES, folder.name)
                bpy.utils.register_class(cls)
                _classes.append(cls)
        menu.add_extra_examples(PROVIDER, EXAMPLES)
        menu.SV_MT_LayoutsExamples.append(draw_online)
        _menu = menu
    except Exception:
        menu.extra_examples.pop(PROVIDER, None)
        for cls in reversed(_classes):
            bpy.utils.unregister_class(cls)
        _classes.clear()
        raise


def unregister():
    global _menu
    if _menu is None:
        return
    import bpy
    _menu.SV_MT_LayoutsExamples.remove(draw_online)
    _menu.extra_examples.pop(PROVIDER, None)
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
    _classes.clear()
    _menu = None
