"""Makes the README's page images from a guide PDF, then the social preview
that shows some of them (S02, S03, NFR-017, NFR-019).

uv run --with pypdfium2 python scripts/readme_images.py guides/<guide>.pdf
"""

import sys
from pathlib import Path

import pypdfium2
from playwright.sync_api import sync_playwright

# The opening, then the first page of attractions, food, museums, sunset spots,
# bars and neighborhoods, and the page with the soccer stadiums.
PAGES = [1, 2, 5, 7, 8, 9, 11, 12]
WIDTH = 900  # sharp enough to read the photo credits, and small to download
IMAGES = Path(__file__).parent.parent / "docs" / "images"


def save_pages(pdf_path: str) -> None:
    IMAGES.mkdir(exist_ok=True)
    pdf = pypdfium2.PdfDocument(pdf_path)
    for number in PAGES:
        page = pdf[number - 1]
        image = page.render(scale=WIDTH / page.get_width()).to_pil()
        path = IMAGES / f"amsterdam-page-{number}.jpg"
        image.convert("RGB").save(path, quality=85, optimize=True)
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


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
