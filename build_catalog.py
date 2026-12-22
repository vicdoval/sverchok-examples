"""Build a static ecosystem catalogue without executing example code."""
import argparse
import json
import re
import shutil
from collections import Counter
import subprocess
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit
from documentation_inventory import write_inventory

HERE = Path(__file__).resolve().parent
LIMIT = 16_000_000
# Layout helpers are not functional node types in the public catalogue.
EXCLUDED_NODE_TYPES = frozenset({"NodeFrame", "NodeReroute"})


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def node_info(obj):
    found = {}
    def walk(v):
        if isinstance(v, dict):
            nodes = v.get("nodes")
            if isinstance(nodes, dict):
                pairs = nodes.items()
            elif isinstance(nodes, list):
                pairs = ((n.get("name", ""), n) for n in nodes if isinstance(n, dict))
            else:
                pairs = ()
            for name, node in pairs:
                if isinstance(node, dict) and isinstance(node.get("bl_idname"), str):
                    node_type = node["bl_idname"]
                    if node_type in EXCLUDED_NODE_TYPES:
                        continue
                    names = found.setdefault(node_type, set())
                    names.update(x for x in (name, node.get("label")) if isinstance(x, str) and x)
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(obj)
    return [{"id": k, "names": sorted(v)} for k, v in sorted(found.items())]


def parse(data):
    obj = json.loads(data.decode("utf-8-sig"))
    if not isinstance(obj, dict) or not (
        isinstance(obj.get("nodes"), (dict, list)) or isinstance(obj.get("main_tree"), dict)
    ):
        raise ValueError("Unrecognized tree")
    return node_info(obj)


def inspect_file(path):
    if path.suffix.lower() == ".blend":
        return None
    if path.suffix.lower() == ".json":
        if path.stat().st_size > LIMIT:
            raise ValueError("JSON too large")
        return parse(path.read_bytes())
    merged = {}
    parsed = 0
    budget = LIMIT
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.lower().endswith(".json"):
                continue
            if member.file_size > budget:
                raise ValueError("ZIP JSON budget exceeded")
            budget -= member.file_size
            try:
                nodes = parse(archive.read(member))
            except (ValueError, UnicodeError):
                continue
            parsed += 1
            for node in nodes:
                merged.setdefault(node["id"], set()).update(node["names"])
    if not parsed:
        raise ValueError("No recognized tree in ZIP")
    return [{"id": k, "names": sorted(v)} for k, v in sorted(merged.items())]


def apply_metadata(entries, metadata):
    """Only attach reviewed references to an existing library file."""
    by_path = {e["path"]: e for e in entries if e["origin"] == "library"}
    for path, values in metadata["examples"].items():
        if path not in by_path:
            raise ValueError(f"Metadata references missing library example: {path}")
        for key in ("preview", "node_tree_image", "documentation"):
            if key in values:
                url = urlsplit(values[key])
                if url.scheme != "https" or not url.netloc:
                    raise ValueError(f"Expected an HTTPS URL for {path}: {key}")
        for key in ("title", "description", "preview", "node_tree_image", "documentation"):
            if key in values:
                by_path[path][key] = values[key]


PREVIEW_EXTENSIONS = (".webp", ".png", ".jpg", ".jpeg")
NODE_TREE_SUFFIX = "_nodes"


def apply_preview_files(entries, preview_dir=None):
    """Match optional screenshots by the example filename, without network probes.

    Flat filenames are supported when the stem is unique across the catalogue.
    For collisions (or for explicit organization), use <origin>/<example path
    without extension>. Explicit metadata URLs take precedence.
    """
    preview_dir = Path(preview_dir) if preview_dir is not None else None
    stems = Counter(Path(e["path"]).stem for e in entries)
    for entry in entries:
        path = Path(entry["path"])
        # Legacy metadata sometimes pointed both roles to one combined screenshot.
        if entry.get("node_tree_image") == entry.get("preview"):
            entry["node_tree_image"] = None
        if preview_dir is not None:
            scoped = Path(entry["origin"]) / path.with_suffix("")
            candidates = [scoped]
            if stems[path.stem] == 1:
                candidates.append(Path(path.stem))
            for field, suffix in (("preview", ""), ("node_tree_image", NODE_TREE_SUFFIX)):
                if entry.get(field):
                    continue
                for candidate in candidates:
                    for ext in PREVIEW_EXTENSIONS:
                        relative = candidate.parent / (candidate.name + suffix + ext)
                        image = preview_dir / relative
                        if image.is_file() and not image.is_symlink() and image.resolve().is_relative_to(preview_dir.resolve()):
                            entry[field] = "assets/previews/" + quote(relative.as_posix(), safe="/")
                            break
                    if entry.get(field):
                        break
        # A tree-only screenshot is still a valid single-image example.
        if not entry.get("preview") and entry.get("node_tree_image"):
            entry["preview"] = entry.pop("node_tree_image")
            entry["node_tree_image"] = None
        if entry.get("node_tree_image") == entry.get("preview"):
            entry["node_tree_image"] = None


def copy_preview_files(preview_dir, out):
    """Copy only supported regular images into the website, never the add-on."""
    if preview_dir is None:
        return
    root = Path(preview_dir).resolve()
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in PREVIEW_EXTENSIONS or not path.is_file() or path.is_symlink():
            continue
        if not path.resolve().is_relative_to(root):
            continue
        target = out / "assets" / "previews" / path.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def scan(config, root):
    revision = git(root, "rev-parse", "HEAD").decode().strip()
    entries = []
    for name in sorted(set(git(root, "ls-files", "-z").decode().split("\0"))):
        if not name or not any(name.startswith(r.rstrip("/") + "/") for r in config["roots"]):
            continue
        p = root / name
        fmt = p.suffix.lower().lstrip(".")
        if fmt not in config["formats"] or not p.is_file() or p.is_symlink():
            continue
        try:
            nodes = inspect_file(p)
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
            print(f'Warning: {config["id"]}/{name}: {exc}')
            nodes = None
        title = re.sub(r"_+", " ", p.stem).strip()
        if title.endswith((".blend", ".zip")):
            title = title.rsplit(".", 1)[0]
        urlpath = quote(name, safe="/")
        repo = config["repo"]
        entries.append({
            "id": config["id"] + ":" + name, "origin": config["id"],
            "title": title, "category": ("/".join(p.relative_to(root).parts[1:-1])
                if config["id"] == "library" and name.startswith("json_examples/") else p.parent.name), "format": fmt,
            "path": name, "repository": repo, "revision": revision,
            "download": f"https://raw.githubusercontent.com/{repo}/{revision}/{urlpath}",
            "source": f"https://github.com/{repo}/blob/{revision}/{urlpath}",
            "nodes": nodes, "preview": None, "node_tree_image": None,
        })
    return dict(config, revision=revision, count=len(entries)), entries


def write_site(sources, entries, out):
    out.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "sources": sources, "examples": entries}
    (out / "catalog.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    template = (HERE / "web" / "index.template.html").read_text(encoding="utf-8")
    embedded = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    (out / "index.html").write_text(template.replace("/*CATALOG*/", embedded), encoding="utf-8")
    (out / ".nojekyll").touch()


def package_library(out):
    target = out / "downloads" / "sverchok-examples.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        paths = [HERE / "__init__.py", HERE / "LICENSE", HERE / "README.md"]
        paths.extend(p for p in (HERE / "json_examples").rglob("*") if p.is_file() and not p.is_symlink())
        for p in sorted(paths):
            archive.write(p, "sverchok_examples/" + p.relative_to(HERE).as_posix())
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "site")
    parser.add_argument("--preview-dir", type=Path, help="Local copy of gh-pages/assets/previews")
    parser.add_argument("--checkout", action="append", default=[], metavar="ID=PATH")
    args = parser.parse_args()
    overrides = dict(x.split("=", 1) for x in args.checkout)
    configs = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    sources, entries = [], []
    with tempfile.TemporaryDirectory() as temp:
        for config in configs:
            sid = config["id"]
            if sid in overrides:
                root = Path(overrides[sid]).resolve()
            elif config.get("local"):
                root = HERE
            else:
                root = Path(temp) / sid
                subprocess.run(["git", "clone", "--depth", "1", "--single-branch", "--branch",
                                config["ref"], "https://github.com/" + config["repo"] + ".git",
                                str(root)], check=True)
            source, examples = scan(config, root)
            sources.append(source)
            entries.extend(examples)
            if sid == "sverchok":
                write_inventory(root, source["revision"], args.out)
    if not entries:
        raise SystemExit("Refusing to publish an empty catalog")
    metadata = json.loads((HERE / "example_metadata.json").read_text(encoding="utf-8"))
    for sidecar in sorted((HERE / "metadata").glob("*.json")):
        extra = json.loads(sidecar.read_text(encoding="utf-8"))["examples"]
        overlap = metadata["examples"].keys() & extra.keys()
        if overlap:
            raise ValueError(f"Duplicate metadata: {overlap}")
        metadata["examples"].update(extra)
    apply_metadata(entries, metadata)
    apply_preview_files(entries, args.preview_dir)
    write_site(sources, entries, args.out)
    copy_preview_files(args.preview_dir, args.out)
    package_library(args.out)
    print(f'{len(entries)} examples; {sum(e["nodes"] is not None for e in entries)} with node metadata')


if __name__ == "__main__":
    main()
