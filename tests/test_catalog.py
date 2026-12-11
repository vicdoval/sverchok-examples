import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from build_catalog import node_info, inspect_file, package_library, apply_metadata
from documentation_inventory import inspect_rst


class CatalogueTests(unittest.TestCase):
    def test_old_and_nested_new_trees(self):
        node = {"bl_idname": "SvTestNode", "label": "Test"}
        old = {"nodes": {"A": node}, "groups": {"Group": {"nodes": {"B": node}}}}
        new = {"main_tree": old}
        for data in (old, new):
            self.assertEqual(node_info(data), [{"id": "SvTestNode", "names": ["A", "B", "Test"]}])

    def test_layout_helpers_are_not_indexed(self):
        tree = {"main_tree": {"nodes": {
            "Frame": {"bl_idname": "NodeFrame", "label": "Layout"},
            "Reroute": {"bl_idname": "NodeReroute"},
            "Actual": {"bl_idname": "SvTestNode"},
        }, "groups": {"Group": {"nodes": [
            {"name": "Nested frame", "bl_idname": "NodeFrame"},
            {"name": "Nested reroute", "bl_idname": "NodeReroute"},
            {"name": "Nested", "bl_idname": "SvTestNode"},
            {"name": "Frame", "bl_idname": "SvOtherNode"},
        ]}}}}
        expected = [
            {"id": "SvOtherNode", "names": ["Frame"]},
            {"id": "SvTestNode", "names": ["Actual", "Nested"]},
        ]
        self.assertEqual(node_info(tree), expected)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "tree.json"
            path.write_text(json.dumps(tree), encoding="utf-8")
            self.assertEqual(inspect_file(path), expected)
            archive = path.with_suffix(".zip")
            with zipfile.ZipFile(archive, "w") as z:
                z.write(path, "tree.json")
            self.assertEqual(inspect_file(archive), expected)

    def test_json_and_zip(self):
        tree = {"nodes": {"A": {"bl_idname": "SvTestNode"}}}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "tree.json"
            path.write_text(json.dumps(tree), encoding="utf-8")
            expected = [{"id": "SvTestNode", "names": ["A"]}]
            self.assertEqual(inspect_file(path), expected)
            archive = path.with_suffix(".zip")
            with zipfile.ZipFile(archive, "w") as z:
                z.write(path, "tree.json")
            self.assertEqual(inspect_file(archive), expected)

    def test_documentation_candidates(self):
        rst = "Node\n====\n\n.. image:: icon.png\n\nExamples\n--------\n\n.. image:: demo.png\n\nNotes\n-----\n\n.. image:: other.png\n"
        rows = inspect_rst(rst, Path("docs/nodes/demo.rst"), "abc")
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["image"].endswith("/docs/nodes/demo.png"))
        self.assertEqual(rows[0]["status"], "needs_visual_review")

    def test_metadata(self):
        rows = [{"origin": "library", "path": "json_examples/test.json"}]
        apply_metadata(rows, {"examples": {"json_examples/test.json": {"preview": "https://example.org/demo.png"}}})
        self.assertEqual(rows[0]["preview"], "https://example.org/demo.png")
        with self.assertRaises(ValueError):
            apply_metadata(rows, {"examples": {"missing.json": {}}})

    def test_package(self):
        with tempfile.TemporaryDirectory() as temp:
            path = package_library(Path(temp))
            with zipfile.ZipFile(path) as archive:
                files = archive.namelist()
                self.assertIn("sverchok_examples/__init__.py", files)
                self.assertIn("sverchok_examples/LICENSE", files)
                self.assertIn("sverchok_examples/json_examples/README.md", files)
                self.assertFalse(any("web/" in name or ".github/" in name for name in files))


if __name__ == "__main__":
    unittest.main()
