# Sverchok Examples

An open-source example library and searchable catalogue for Sverchok and its ecosystem of Blender add-ons.

## Two complementary components

**Offline library:** an optional Blender add-on without custom nodes. It registers its own example categories in Sverchok's existing Examples menu. It is not a replacement for the examples bundled with Sverchok or its extensions. The initial infrastructure contains no original example trees yet.

**Online catalogue:** a GitHub Pages website indexing examples from this library, Sverchok, Open3D, Architecture, Extra, PyNite and TopologicSverchok. Search by title, category, node type or file format, and download individual examples directly from their source repository. External examples are not bundled in the add-on.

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

In repository Settings > Pages, select GitHub Actions as the source, then run the Build and publish example catalog workflow. The website is published from a Pages artifact rather than a literal gh-pages branch. Generated previews and node tree images will be published as site assets in a later phase; they are not included in the add-on package.

## Licensing and safety

This project's code is licensed under GNU GPL v3. External examples retain their original licenses and attribution; the catalogue links to their original locations. Node trees can include executable scripts: import only examples you trust. Static indexing does not establish compatibility with Blender.
