import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from build_catalog import node_info, inspect_file, package_library


class CatalogueTests(unittest.TestCase):
    def test_old_and_nested_new_trees(self):
        node = {"bl_idname": "SvTestNode", "label": "Test"}
        old = {"nodes": {"A": node}, "groups": {"Group": {"nodes": {"B": node}}}}
        new = {"main_tree": old}
        for data in (old, new):
            self.assertEqual(node_info(data), [{"id": "SvTestNode", "names": ["A", "B", "Test"]}])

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
