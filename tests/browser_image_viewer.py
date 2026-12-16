"""Browser regression test for the catalogue image viewer (no external network)."""
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright, expect
from build_catalog import write_site

# SVG data URLs are useful fixtures: the preview and node tree are distinct,
# large enough to exercise zoom, and don't require external servers.
from urllib.parse import quote
def image(color):
    return "data:image/svg+xml," + quote(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000"><rect width="1600" height="1000" fill="{color}"/></svg>')


def main():
    source = {"id": "library", "title": "Library", "repo": "example/library", "count": 3}
    def entry(title, preview=None, tree=None):
        return dict(id=title, origin="library", title=title, category="Studies",
                    format="json", path=title+".json", repository="example/library",
                    nodes=[], preview=preview, node_tree_image=tree,
                    download="https://example.org/file.json", source="https://example.org")
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)
        write_site([source], [entry("No image"), entry("Single", image("blue")),
                             entry("Double", image("red"), image("green"))], out)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for viewport in ({"width": 1280, "height": 800}, {"width": 390, "height": 844}):
                page = browser.new_page(viewport=viewport)
                page.goto((out / "index.html").as_uri())
                expect(page.locator('[data-id="No image"] img')).to_have_count(0)
                expect(page.locator('[data-id="Single"] .node-link')).to_have_count(0)
                page.locator("#q").fill("Double")
                card = page.locator('[data-id="Double"]')
                trigger = card.locator(".preview-button")
                trigger.click()
                dialog = page.locator("#image-viewer")
                expect(dialog).to_be_visible()
                expect(page.locator("#viewer-image")).to_be_visible()
                assert page.locator("#viewer-image").get_attribute("src") == image("red")
                page.locator("#viewer-image").click()
                expect(page.locator("#viewer-stage")).to_have_class("viewer-stage zoomed")
                page.locator("#viewer-image").click()
                page.keyboard.press("Escape")
                expect(dialog).not_to_be_visible()
                expect(trigger).to_be_focused()
                expect(page.locator("#q")).to_have_value("Double")
                tree = card.get_by_text("View node tree", exact=True)
                tree.click()
                expect(dialog).to_be_visible()
                expect(page.locator("#viewer-image")).to_be_visible()
                assert page.locator("#viewer-image").get_attribute("src") == image("green")
                page.locator("#viewer-close").click()
                expect(dialog).not_to_be_visible()
                expect(tree).to_be_focused()
                tree.click()
                expect(page.locator("#viewer-image")).to_be_visible()
                page.locator("#viewer-stage").click(position={"x": 1, "y": 1})
                expect(dialog).not_to_be_visible()
                assert len(page.context.pages) == 1
                assert page.locator("body").evaluate("(el) => !el.classList.contains('viewer-open')")
                page.close()
            browser.close()
    print("PASS image viewer desktop and mobile")


if __name__ == "__main__":
    main()
