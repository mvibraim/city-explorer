"""Makes the README's page images from a guide PDF, then the social preview
that shows some of them (S02, S03, NFR-017, NFR-019).

Each section's page is found by its heading, not by its number, because pages
move whenever the guide changes (NFR-023).

uv run --with pypdfium2 python scripts/readme_images.py guides/<guide>.pdf
"""

import sys
from pathlib import Path

import pypdfium2
from playwright.sync_api import sync_playwright

from city_explorer.sections import SECTIONS

WIDTH = 900  # sharp enough to read the photo credits, and small to download
IMAGES = Path(__file__).parent.parent / "docs" / "images"


def image_pages(pdf: pypdfium2.PdfDocument) -> dict[str, int]:
    """Each image's name and the page it shows, in guide order."""
    texts = [page.get_textpage().get_text_range() for page in pdf]
    pages = {"opening": 1}
    for section in SECTIONS:
        if section.key == "tips":  # a page of text shows little at thumbnail size
            continue
        heading = f"{section.heading} ("  # as in "Food (10)" (FR-027)
        # From page 2, because the index on page 1 holds every heading.
        found = (n for n, text in enumerate(texts[1:], start=2) if heading in text)
        number = next(found, None)
        if number is None:
            sys.exit(f"No page after the first has the heading of {section.heading}.")
        pages[section.key.replace("_", "-")] = number
    return pages


def save_pages(pdf_path: str) -> None:
    IMAGES.mkdir(exist_ok=True)
    pdf = pypdfium2.PdfDocument(pdf_path)
    for name, number in image_pages(pdf).items():
        page = pdf[number - 1]
        image = page.render(scale=WIDTH / page.get_width()).to_pil()
        path = IMAGES / f"amsterdam-{name}.jpg"
        image.convert("RGB").save(path, quality=85, optimize=True)
        print(f"{path.name}: page {number}, {path.stat().st_size // 1024} KB")


def save_social_preview() -> None:
    path = IMAGES / "social-preview.png"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        # The size GitHub recommends for a social preview.
        page = browser.new_page(viewport={"width": 1280, "height": 640})
        page.goto((IMAGES / "social-preview.html").resolve().as_uri())
        page.screenshot(path=path)
        browser.close()
    print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    save_pages(sys.argv[1])
    save_social_preview()
