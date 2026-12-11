"""Run in Blender; check imported topology and numerical outputs of curated examples."""
import json
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]


def verify_tree(tree, spec):
    expected = spec["nodes"]
    assert {n.name: n.bl_idname for n in tree.nodes} == expected
    links = sorted([l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name] for l in tree.links)
    assert links == sorted(spec["links"]), (links, spec["links"])
    # Sverchok caches inputs and outputs separately. Use the real evaluator
    # to propagate links, apply socket conversions and expose processing errors.
    from sverchok.core.update_system import SearchTree
    evaluator = SearchTree(tree)
    for node in tree.nodes:
        for socket in (*node.inputs, *node.outputs):
            socket.sv_forget()
    for name in spec["process"]:
        print(f"Evaluate {tree.name}: {name}", flush=True)
        evaluator.update_node(tree.nodes[name], suppress=False)
    for check in spec["checks"]:
        output = tree.nodes[check["node"]].outputs[check["socket"]].sv_get(deepcopy=False)
        group = output[0]
        if "count" in check:
            assert len(group) == check["count"], (check, group)
        if "bounds" in check:
            bounds = [[min(float(v[i]) for v in group) for i in range(3)],
                      [max(float(v[i]) for v in group) for i in range(3)]]
            assert all(abs(a-b) < 1e-6 for row, expected_row in zip(bounds, check["bounds"]) for a,b in zip(row, expected_row)), (check, bounds)


def main():
    bpy.ops.preferences.addon_enable(module="sverchok")
    bpy.ops.preferences.addon_enable(module="sverchok_examples")
    from sverchok.ui.sv_examples_menu import extra_examples
    from sverchok.utils.sv_json_import import JSONImporter
    from sverchok.utils.sv_json_export import JSONExporter
    assert "Sverchok Examples" in extra_examples
    for case in sorted((ROOT / "tests" / "cases").glob("*.json")):
        spec = json.loads(case.read_text())
        path = ROOT / spec["path"]
        tree = bpy.data.node_groups.new(case.stem, "SverchCustomTreeType")
        clone = bpy.data.node_groups.new(case.stem + "_roundtrip", "SverchCustomTreeType")
        try:
            JSONImporter.init_from_path(str(path)).import_into_tree(tree)
            verify_tree(tree, spec)
            JSONImporter(JSONExporter.get_tree_structure(tree)).import_into_tree(clone)
            verify_tree(clone, spec)
            print("PASS", spec["path"], flush=True)
        finally:
            bpy.data.node_groups.remove(clone)
            bpy.data.node_groups.remove(tree)
    bpy.ops.preferences.addon_disable(module="sverchok_examples")
    assert "Sverchok Examples" not in extra_examples


if __name__ == "__main__":
    main()
