"""Identify documentation screenshots that may merit downloadable examples.

This is an inventory, not visual recognition or proof of a matching node tree.
"""
import json
import re
from pathlib import Path
from urllib.parse import quote, urljoin

HEADING = re.compile(r"^([=~^\-`:#*+])\1{2,}\s*$")
IMAGE = re.compile(r"^\s*\.\.\s+(?:image|figure)::\s+(\S+)")
EXAMPLE = re.compile(r"\bexamples?\b", re.I)


def inspect_rst(text, path, revision):
    lines = text.splitlines()
    section = ""
    result = []
    title = next((line.strip() for line in lines if line.strip()), path.stem)
    repo_url = "https://github.com/nortikin/sverchok/blob/" + revision + "/"
    raw_url = "https://raw.githubusercontent.com/nortikin/sverchok/" + revision + "/"
    for i, line in enumerate(lines):
        if line.strip() and i + 1 < len(lines) and HEADING.fullmatch(lines[i + 1]):
            section = line.strip()
        match = IMAGE.match(line)
        if not match or not EXAMPLE.search(section):
            continue
        image = urljoin(raw_url + quote(path.as_posix(), safe="/"), match[1])
        if not image.startswith("https://"):
            continue
        result.append({
            "node": title, "section": section, "rst": path.as_posix(),
            "line": i + 1, "image": image,
            "source": repo_url + quote(path.as_posix(), safe="/") + "#L" + str(i + 1),
            "status": "needs_visual_review",
        })
    return result


def inventory(root, revision):
    result = []
    for path in sorted((root / "docs" / "nodes").rglob("*.rst")):
        result.extend(inspect_rst(path.read_text(encoding="utf-8-sig", errors="replace"),
                                  path.relative_to(root), revision))
    return result


def write_inventory(root, revision, out):
    out.mkdir(parents=True, exist_ok=True)
    records = inventory(root, revision)
    (out / "documentation_candidates.json").write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(records)} screenshot candidates (visual review required)")
