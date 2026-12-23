"""Import and evaluate the six contributed Bisect MK2 examples in Blender.

Viewers are deliberately not evaluated: GPU drawing requires an interactive
context. Their socket links and node settings remain part of the JSON test.
"""
import json
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "json_examples/Examples Node Studies/Mesh/CAD/Bisect"
EXPECTED = {
    "Cut by two Planes.json": {"Bisect MK2": 1, "Bisect MK2.001": 1},
    "Cutting a Box in two pieces.json": {"Bisect MK2": 1},
    "Section of a Torus.json": {"Bisect MK2": 1},
    "Sequential Cuts.json": {"Bisect MK2": 1},
    "Slicing a Box.json": {"Bisect MK2": 8},
    "Split a box in two parts.json": {"Bisect MK2": 2},
}


def plain(data):
    if isinstance(data, np.ndarray):
        return data.tolist()
    if isinstance(data, (list, tuple)):
        return [plain(x) for x in data]
    if isinstance(data, np.generic):
        return data.item()
    return data


def verify(tree, source, filename):
    expected = EXPECTED[filename]
    assert {n.name: n.bl_idname for n in tree.nodes} == {
        name: node["bl_idname"] for name, node in source["nodes"].items()}
    assert sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                  for l in tree.links) == sorted(
        (l["from_node"], l["from_socket"], l["to_node"], l["to_socket"]) for l in source["links"])
    from sverchok.core.update_system import SearchTree
    evaluator = SearchTree(tree)
    for node in evaluator.sort_nodes(list(tree.nodes)):
        if node.bl_idname.startswith("SvViewerDraw") or node.bl_idname == "NodeFrame":
            continue
        evaluator.update_node(node, suppress=False)
    results = {}
    for name, count in expected.items():
        node = tree.nodes[name]
        outputs = {s.name: plain(s.sv_get(deepcopy=False)) for s in node.outputs if s.is_linked}
        v, e, f = (outputs[k] for k in ("vertices", "edges", "polygons"))
        assert len(v) == len(e) == len(f) == count, (filename, name, len(v))
        assert all(v), (filename, name, "empty mesh")
        for coords, edges, faces in zip(v, e, f):
            assert all(len(p) == 3 and np.isfinite(p).all() for p in coords)
            assert all(0 <= i < len(coords) for row in edges + faces for i in row)
        if filename == "Slicing a Box.json":
            assert all(not faces for faces in f), filename
        else:
            assert all(f), filename
        if filename == "Cutting a Box in two pieces.json":
            assert {-1, 1} <= set(outputs["Face Side"][0])
        if filename == "Section of a Torus.json":
            paths, edges = outputs["Section Contours 2D"], outputs["Contour Edges"]
            assert len(paths) == len(edges) >= 2
            for path, edge in zip(paths, edges):
                assert np.asarray(path).shape[1] == 3 and np.allclose(np.asarray(path)[:, 2], 0)
                assert all(0 <= i < len(path) for row in edge for i in row)
        results[name] = outputs
    return results


def main():
    assert bpy.ops.preferences.addon_enable(module="sverchok") == {"FINISHED"}
    assert bpy.ops.preferences.addon_enable(module="sverchok_examples") == {"FINISHED"}
    from sverchok.ui import sv_examples_menu
    from sverchok.utils.sv_json_import import JSONImporter
    from sverchok.utils.sv_json_export import JSONExporter
    # The reconstruction example has its own attribute-transfer test.
    expected_files = EXPECTED.keys() | {"Bisect - Reconstruct Vert Data.json"}
    assert {p.name for p in FOLDER.glob("*.json")} == expected_files
    # The current core's recursive catalogue must index the entire hierarchy.
    if hasattr(sv_examples_menu, "_catalog"):
        paths = {Path(item.filepath).resolve() for item in sv_examples_menu._catalog.examples}
        assert all(p.resolve() in paths for p in FOLDER.glob("*.json"))
    for filename in EXPECTED:
        path = FOLDER / filename
        source = json.loads(path.read_text(encoding="utf-8"))["main_tree"]
        tree = bpy.data.node_groups.new(path.stem, "SverchCustomTreeType")
        clone = bpy.data.node_groups.new(path.stem + " roundtrip", "SverchCustomTreeType")
        try:
            importer = JSONImporter.init_from_path(str(path))
            importer.import_into_tree(tree)
            assert not importer.has_fails, importer.fail_massage
            expected = verify(tree, source, filename)
            importer = JSONImporter(JSONExporter.get_tree_structure(tree))
            importer.import_into_tree(clone)
            assert not importer.has_fails, importer.fail_massage
            assert verify(clone, source, filename) == expected
            print("PASS", filename, flush=True)
        finally:
            bpy.data.node_groups.remove(clone)
            bpy.data.node_groups.remove(tree)


if __name__ == "__main__":
    main()
