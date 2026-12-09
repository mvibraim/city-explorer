import base64
import io
from datetime import date

from PIL import Image

from city_explorer.guide import Item, Photo, empty_guide
from city_explorer.pdf import PRINT_WIDTH, render_html, shrink_photo


def data_uri(width: int, mode: str = "RGB", fmt: str = "JPEG") -> str:
    image = Image.new(mode, (width, width // 2), "red")
    buffer = io.BytesIO()
    image.save(buffer, fmt)
    body = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/{fmt.lower()};base64,{body}"


def open_uri(uri: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(uri.partition(",")[2])))


def test_a_wide_photo_is_shrunk_to_the_print_width():
    image = open_uri(shrink_photo(data_uri(2000)))
    assert image.width == PRINT_WIDTH
    assert image.height == PRINT_WIDTH // 2


def test_a_narrow_photo_keeps_its_size():
    assert open_uri(shrink_photo(data_uri(300))).width == 300


def test_a_transparent_png_becomes_a_jpeg():
    result = shrink_photo(data_uri(1000, "RGBA", "PNG"))
    assert result.startswith("data:image/jpeg;base64,")
    assert open_uri(result).format == "JPEG"


def test_data_pillow_cannot_read_is_returned_unchanged():
    uri = "data:image/jpeg;base64,anBlZw=="
    assert shrink_photo(uri) == uri


def test_the_template_embeds_the_shrunk_photo():
    guide = empty_guide("Amsterdam", date(2026, 12, 9))
    big = data_uri(2000)
    photo = Photo(data_uri=big, credit="Ann")
    guide.sections[0].items = [Item(title="Dam", description="x", photos=[photo])]
    assert big not in render_html(guide)
