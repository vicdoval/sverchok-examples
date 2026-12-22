"""Optional offline example library for Sverchok. No custom nodes."""
from pathlib import Path
from hashlib import sha256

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
CATALOG = "https://vicdoval.github.io/sverchok-examples/"
_classes = []
_menu = None


def draw_online(self, context):
    self.layout.separator()
    self.layout.operator("wm.url_open", text="Browse online examples", icon="URL").url = CATALOG


def _register_legacy_folder(bpy, menu, folder, root=False):
    """Older Sverchok only creates menu entries for immediate categories."""
    children = sorted(p for p in folder.iterdir() if p.is_dir())
    child_classes = [_register_legacy_folder(bpy, menu, p) for p in children]
    if root:
        # Match the ID expected by the legacy core's category menu.
        cls = menu.make_submenu_classes(EXAMPLES, folder.name)
    else:
        suffix = sha256(folder.relative_to(EXAMPLES).as_posix().encode()).hexdigest()[:20]
        name = "SV_MT_examples_" + suffix
        cls = type(name, (bpy.types.Menu,), {
            "bl_idname": name, "bl_label": folder.name,
        })

    def draw(self, context):
        for child in child_classes:
            self.layout.menu(child.bl_idname, text=child.bl_label, icon="FILE_FOLDER")
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix.lower() in {".json", ".zip"}:
                self.layout.operator("node.tree_importer_silent", text=path.stem).filepath = str(path)

    cls.draw = draw
    bpy.utils.register_class(cls)
    _classes.append(cls)
    return cls


def register():
    global _menu
    import bpy
    from sverchok.ui import sv_examples_menu as menu
    if _menu is not None:
        return
    try:
        # New Sverchok manages provider-scoped menus recursively. Keep a
        # compatibility path for older releases with flat category menus.
        if not hasattr(menu, "refresh_examples"):
            for folder in sorted(EXAMPLES.iterdir()):
                if folder.is_dir():
                    _register_legacy_folder(bpy, menu, folder, root=True)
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
