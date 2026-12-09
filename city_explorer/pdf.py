"""Turn a guide into HTML with Jinja2, then print it to PDF with Chromium (ADR-0004)."""

import re
import unicodedata
from pathlib import Path

from jinja2 import Environment, PackageLoader
from playwright.sync_api import sync_playwright

from city_explorer.guide import Guide

# Chromium draws these in the page margin; their style must be inline (ADR-0004).
# The empty header stops Chromium's default one (the date and the page title).
HEADER = "<span></span>"
FOOTER = (
    '<div style="width: 100%; text-align: center; font-size: 9pt; color: #888;">'
    '<span class="pageNumber"></span> / <span class="totalPages"></span></div>'
)

templates = Environment(
    loader=PackageLoader("city_explorer", "templates"), autoescape=True
)


def render_html(guide: Guide) -> str:
    return templates.get_template("guide.html").render(guide=guide)


def slugify(name: str) -> str:
    """'São Paulo' -> 'sao-paulo'. Names with no Latin letters become 'guide'."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-") or "guide"


def pdf_path(guide: Guide, folder: Path) -> Path:
    return folder / f"{slugify(guide.city)}-{guide.created.isoformat()}.pdf"


def write_pdf(guide: Guide, folder: Path) -> Path:
    """Print the guide to `folder` and return the PDF's path."""
    path = pdf_path(guide, folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_content(render_html(guide))
        page.pdf(
            path=str(path),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=HEADER,
            footer_template=FOOTER,
        )
        browser.close()
    return path
