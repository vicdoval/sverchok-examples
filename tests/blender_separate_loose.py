"""Headless import, evaluation and round-trip of the Shared Edges example."""
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "json_examples" / "Examples Node Studies" / "Separate Loose by Shared Edges.json"


def evaluate(tree, original):
    from sverchok.core.update_system import UpdateTree

    expected_nodes = original["main_tree"]["nodes"]
    assert {n.name: n.bl_idname for n in tree.nodes} == {
        name: spec["bl_idname"] for name, spec in expected_nodes.items()}
    node = tree.nodes["Separate Loose Parts"]
    assert node.connectivity == "EDGE" and not node.include_isolated
    assert not node.inputs["Edges"].is_linked
    assert node.inputs["Polygons"].is_linked
    tree.sv_show = False
    UpdateTree.reset_tree(tree)
    list(UpdateTree.main_update(tree))
    errors = [(n.name, n.get("US_error")) for n in tree.nodes if n.get("US_error")]
    assert not errors, errors
    selected = tree.nodes["List Mask (Out)"].outputs["dataTrue"].sv_get()
    vertices = node.outputs["Vertices"].sv_get()
    polygons = node.outputs["Polygons"].sv_get()
    assert len(vertices) == len(polygons) and len(polygons) > 0
    assert sum(map(len, polygons)) == sum(map(len, selected))
    for coords, faces in zip(vertices, polygons):
        assert len(coords) > 0 and len(faces) > 0
        assert {i for face in faces for i in face} == set(range(len(coords)))
    return vertices, polygons


def main():
    bpy.ops.preferences.addon_enable(module="sverchok")
    from sverchok.utils.sv_json_import import JSONImporter
    from sverchok.utils.sv_json_export import JSONExporter
    from sverchok.old_nodes import is_old

    original = json.loads(PATH.read_text(encoding="utf-8"))
    trees = [bpy.data.node_groups.new(name, "SverchCustomTreeType")
             for name in ("Shared Edges", "Shared Edges roundtrip")]
    try:
        for tree in trees:
            tree.sv_process = False
        importer = JSONImporter(original)
        importer.import_into_tree(trees[0], print_log=False)
        assert not importer.has_fails, importer.fail_massage
        assert not any(is_old(n) for n in trees[0].nodes)
        reference = evaluate(trees[0], original)
        importer = JSONImporter(JSONExporter.get_tree_structure(trees[0]))
        importer.import_into_tree(trees[1], print_log=False)
        assert not importer.has_fails, importer.fail_massage
        assert evaluate(trees[1], original) == reference
        print("PASS", PATH.name, flush=True)
    finally:
        for tree in trees:
            bpy.data.node_groups.remove(tree)


if __name__ == "__main__":
    main()
