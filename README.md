# Sverchok Examples

An open-source example library and searchable catalogue for Sverchok and its ecosystem of Blender add-ons.

## Two complementary components

**Offline library:** an optional Blender add-on without custom nodes. It registers its own example categories in Sverchok's existing Examples menu. It is not a replacement for the examples bundled with Sverchok or its extensions. Some examples require development versions of Sverchok; see the catalogue descriptions.

**Online catalogue:** a GitHub Pages website indexing examples from this library, Sverchok, Open3D, Extra, PyNite and TopologicSverchok. Search by title, category, node type or file format, and download individual examples directly from their source repository. External examples are not bundled in the add-on.

## Installation

Download the library ZIP from the published website or the Actions build artifact. Enable Sverchok first, then use Blender's Install from Disk and enable Sverchok Examples. The library itself does not access the network. The optional Browse online examples menu entry opens the website in a browser.

## Building the catalogue

Requires Python 3.10+ and Git. No Blender is needed for indexing.

```sh
python -m unittest discover -s tests -v
python build_catalog.py
python -m http.server 8000 --directory site
```

The generated site contains an index, a machine-readable catalogue, and a ZIP with only the installable library. Add additional source repositories to sources.json. Example URLs are pinned to source revisions. JSON and ZIP trees are inspected without running scripts; BLEND files have no node index. A checkout failure fails the build rather than silently dropping a source.

## Publishing

In repository Settings > Pages, select GitHub Actions as the source, then run the Build and publish example catalog workflow. The website is published from a Pages artifact rather than a literal gh-pages branch. Existing documentation images are linked by URL rather than copied. Project-owned previews are stored in the separate gh-pages branch and included in the Pages artifact, never in the add-on package.

## Optional example images

Store images under `gh-pages:assets/previews/`, not on main. The catalogue automatically matches the exact filename stem (case-sensitive) of the example:

- `Creating Lines.json` with no matching image: text-only card.
- `Creating Lines.webp`: one preview, no separate node-tree link.
- `Creating Lines.webp` and `Creating Lines_nodes.webp`: main preview plus a **View node tree** link to the second image.

Supported extensions: .webp, .png, .jpg and .jpeg (lowercase; priority in that order). The two images can have different extensions. A lone _nodes screenshot is displayed as the single preview. If stems are shared by multiple examples, use the unambiguous directory structure `assets/previews/<origin>/<example-path-without-extension>.webp` (e.g. `assets/previews/library/json_examples/Examples Node Studies/Creating Lines.webp`), and the corresponding _nodes image. The scoped filename takes priority over a unique flat filename.

External images from existing documentation still use the optional metadata fields `preview` and `node_tree_image`. Explicit URLs take priority over automatic matching; identical URLs count as one image. To preview locally, check out gh-pages separately (e.g. using git worktree) and run `python build_catalog.py --preview-dir /path/to/gh-pages/assets/previews`. CI fetches these assets before building. Image-only pushes to gh-pages automatically rebuild and publish the catalogue from main. The asset branch is never used as the add-on source.

## Licensing and safety

This project's code is licensed under GNU GPL v3. External examples retain their original licenses and attribution; the catalogue links to their original locations. Node trees can include executable scripts: import only examples you trust. Static indexing does not establish compatibility with Blender.


## Documentation-to-example workflow

The catalogue build produces documentation_candidates.json by inspecting the Examples sections of Sverchok node documentation. Each candidate is a screenshot reference, not a confirmed node tree. Review the actual screenshot, reconstruct the node tree using supported nodes and explicit settings, export to JSON, and test import and evaluation in Blender before publishing a documentation link.

Store reviewed metadata in example_metadata.json under the exact library-relative file path, with title, description, preview (the original documentation image URL), optional node_tree_image, and documentation (the reference page). Reuse original public image URLs rather than copying the binary files. If an old screenshot no longer represents current behavior, update it or mark the example as adapted instead of claiming an exact reproduction.

Use stable links to the example in the catalogue for documentation, with an individual direct-download link once the example is published. Preserve the existing examples in core Sverchok. Private repositories are deliberately excluded from the public index and must not be accessed using CI credentials.

## Development examples

Bisect - Reconstruct Vert Data requires the unmerged Bisect MK2 and nested-index List Item. CI validates it separately against vicdoval/sverchok commit cdf6bef2dd908c07b51501a9b23aee46d249e847. The stable test suite retains its existing revision. Update the development pin and consolidate the test after upstream integration.
