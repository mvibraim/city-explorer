import base64
import io
import re
from datetime import date

from PIL import Image

from city_explorer.guide import Item, Photo, empty_guide
from city_explorer.pdf import render_html, shrink_photo


def data_uri(width: int, height: int, mode: str = "RGB", fmt: str = "JPEG") -> str:
    image = Image.new(mode, (width, height), "red")
    buffer = io.BytesIO()
    image.save(buffer, fmt)
    body = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/{fmt.lower()};base64,{body}"


def open_uri(uri: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(uri.partition(",")[2])))


def size(uri: str) -> tuple[int, int]:
    return open_uri(uri).size


def test_a_tall_photo_loses_its_top_and_bottom():
    # 600 x 1600 cropped to a 300 x 248 box's shape, then shrunk to 300 wide
    assert size(shrink_photo(data_uri(600, 1600), 300, 248)) == (300, 248)


def test_a_wide_photo_loses_its_sides():
    # 3000 x 500 cropped to 605 x 500, then shrunk to 300 wide
    assert size(shrink_photo(data_uri(3000, 500), 300, 248)) == (300, 248)


def test_a_photo_already_in_shape_is_only_shrunk():
    assert size(shrink_photo(data_uri(1200, 1242), 600, 621)) == (600, 621)


def test_a_small_photo_is_cropped_but_not_enlarged():
    assert size(shrink_photo(data_uri(200, 400), 300, 248)) == (200, 165)


def test_the_crop_keeps_the_centre():
    # object-fit: cover shows the centre, so the crop must keep the same part.
    image = Image.new("RGB", (100, 300), "white")
    image.paste("black", (0, 0, 100, 100))
    image.paste("black", (0, 200, 100, 300))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    uri = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
    result = open_uri(shrink_photo(uri, 100, 100))
    assert result.size == (100, 100)
    assert result.getpixel((50, 2))[0] > 200
    assert result.getpixel((50, 97))[0] > 200


def test_a_transparent_png_becomes_a_jpeg():
    result = shrink_photo(data_uri(1000, 500, "RGBA", "PNG"), 300, 248)
    assert result.startswith("data:image/jpeg;base64,")
    assert open_uri(result).format == "JPEG"


def test_data_pillow_cannot_read_is_returned_unchanged():
    uri = "data:image/jpeg;base64,anBlZw=="
    assert shrink_photo(uri, 300, 248) == uri


def embedded_sizes(html: str) -> list[tuple[int, int]]:
    uris = re.findall(r'src="(data:image/jpeg;base64,[^"]+)"', html)
    return [size(uri) for uri in uris]


def test_the_template_embeds_item_photos_at_300_px_and_city_photos_at_600():
    guide = empty_guide("Amsterdam", date(2026, 12, 21))
    photo = Photo(data_uri=data_uri(2000, 1500), credit="Ann")
    guide.photos = [photo]
    guide.sections[0].items = [Item(title="Dam", description="x", photos=[photo])]
    assert embedded_sizes(render_html(guide)) == [(600, 621), (300, 248)]
