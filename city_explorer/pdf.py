"""Turn a guide into HTML with Jinja2, then print it to PDF with Chromium (ADR-0004)."""

import base64
import io
import re
import unicodedata
from pathlib import Path

from jinja2 import Environment, PackageLoader
from langsmith import traceable
from PIL import Image, UnidentifiedImageError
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


def crop_to_shape(image: Image.Image, width: int, height: int) -> Image.Image:
    """Keep the centre of the image in the shape width x height.

    The template's `object-fit: cover` draws only this centre anyway, so the
    rest of a photo was pixels in the PDF that no reader ever saw (0013/S01).
    """
    if image.width * height > image.height * width:  # wider than the box
        new_width = max(round(image.height * width / height), 1)
        left = (image.width - new_width) // 2
        return image.crop((left, 0, left + new_width, image.height))
    new_height = max(round(image.width * height / width), 1)
    top = (image.height - new_height) // 2
    return image.crop((0, top, image.width, top + new_height))


def shrink_photo(data_uri: str, width: int, height: int) -> str:
    """Return the photo as a JPEG data URI that fits a box of width x height px.

    The photo is cropped to the box's shape, then shrunk to the box's width. A
    smaller photo isn't enlarged. Only the PDF gets this copy: the cache keeps
    the original, and the duplicate check (BR-014) still compares the original
    bytes. An image Pillow can't read stays as it is, because a failure shrinks
    the guide, never stops it.
    """
    try:
        body = base64.b64decode(data_uri.partition(",")[2])
        image = Image.open(io.BytesIO(body))
        image.load()
    except UnidentifiedImageError, OSError, ValueError:
        return data_uri
    image = crop_to_shape(image, width, height)
    if image.width > width:
        new_height = max(round(image.height * width / image.width), 1)
        image = image.resize((width, new_height), Image.Resampling.LANCZOS)
    # JPEG has no transparency, so flatten PNGs and the like onto white first.
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        flat = Image.new("RGB", image.size, "white")
        flat.paste(image, mask=image.getchannel("A"))
        image = flat
    else:
        image = image.convert("RGB")
    buffer = io.BytesIO()
    # optimize and progressive store the same pixels in fewer bytes.
    image.save(buffer, "JPEG", quality=80, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def instagram_handle(url: str) -> str:
    """'https://www.instagram.com/picalagartosmad/' -> '@picalagartosmad' (FR-009)."""
    return "@" + url.rstrip("/").rpartition("/")[2]


templates.filters["small"] = shrink_photo
templates.filters["handle"] = instagram_handle


def render_html(guide: Guide) -> str:
    return templates.get_template("guide.html").render(guide=guide)


def slugify(name: str) -> str:
    """'São Paulo' -> 'sao-paulo'. Names with no Latin letters become 'guide'."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-") or "guide"


def pdf_path(guide: Guide, folder: Path) -> Path:
    return folder / f"{slugify(guide.city)}-{guide.created.isoformat()}.pdf"


@traceable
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
