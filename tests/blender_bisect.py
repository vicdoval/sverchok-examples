"""Validate the contributed Bisect example against its pinned development build."""
import json
from pathlib import Path
import math
import bpy

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "json_examples/Examples Node Studies/Mesh/CAD/Bisect/Bisect - Reconstruct Vert Data.json"


def verify(tree, source):
    assert {n.name: n.bl_idname for n in tree.nodes} == {
        name: node["bl_idname"] for name, node in source["nodes"].items()}
    assert sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                  for l in tree.links) == sorted(
        (l["from_node"], l["from_socket"], l["to_node"], l["to_socket"]) for l in source["links"])
    from sverchok.core.update_system import SearchTree
    evaluator = SearchTree(tree)
    for name in ("Box", "Matrix In", "Random Num Gen", "Bisect", "List Item",
                 "Scalar Math", "List Math", "List Math.001", "Vector Math", "Sphere", "Sphere.001"):
        print("Evaluate", name, flush=True)
        evaluator.update_node(tree.nodes[name], suppress=False)
    def out(node, socket):
        return tree.nodes[node].outputs[socket].sv_get(deepcopy=False)
    vertices = out("Bisect", "vertices")[0]
    indices = out("Bisect", "Vertex Source Indices")[0]
    weights = out("Bisect", "Vertex Source Weights")[0]
    original = out("Random Num Gen", "Value")[0]
    reconstructed = out("List Math", "Function")[0]
    assert len(original) == 8
    assert len(vertices) == len(indices) == len(weights) == len(reconstructed) == 12
    for ids, ws, value in zip(indices, weights, reconstructed):
        assert len(ids) == len(ws) and len(ids) > 0
        assert all(0 <= i < len(original) for i in ids)
        assert math.isclose(sum(ws), 1.0, abs_tol=1e-6)
        assert math.isclose(float(value), sum(original[i]*w for i,w in zip(ids, ws)), abs_tol=1e-6)
    assert any(len(ids) > 1 for ids in indices)


def main():
    bpy.ops.preferences.addon_enable(module="sverchok")
    bpy.ops.preferences.addon_enable(module="sverchok_examples")
    from sverchok.utils.sv_json_import import JSONImporter
    from sverchok.utils.sv_json_export import JSONExporter
    source = json.loads(PATH.read_text())["main_tree"]
    tree = bpy.data.node_groups.new("Bisect example", "SverchCustomTreeType")
    clone = bpy.data.node_groups.new("Bisect roundtrip", "SverchCustomTreeType")
    try:
        JSONImporter.init_from_path(str(PATH)).import_into_tree(tree)
        verify(tree, source)
        JSONImporter(JSONExporter.get_tree_structure(tree)).import_into_tree(clone)
        verify(clone, source)
        print("PASS", PATH.name, flush=True)
    finally:
        bpy.data.node_groups.remove(clone)
        bpy.data.node_groups.remove(tree)


if __name__ == "__main__":
    main()
