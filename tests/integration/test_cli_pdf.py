import base64
from datetime import date

import httpx
from pypdf import PdfReader

from city_explorer import cli, photos, places, research, writing
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.guide import Photo
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

# A 1x1 PNG, so Chromium really embeds an image in the PDF.
PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kg"
    "AAAABJRU5ErkJggg=="
)
PHOTO = Photo(f"data:image/png;base64,{PNG}", "Jan de Vries")

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Places to eat",
    "Museums",
    "Gifts to buy",
    "Sunset spots",
    "Bars, parties, concerts and festivals",
    "Neighborhoods",
    "Soccer stadiums",
    "Practical tips",
]


def after_index(text):
    """The guide's text from the first section on, past the index (FR-028)."""
    first = "Touristic attractions ("
    return text[text.index(first, text.index(first) + 1) :]


# What each stubbed page lists, in order.
PAGE_LISTS = {
    "en-1": ["Rijksmuseum", "Van Gogh Museum", "Anne Frank House"],
    "en-2": ["Van Gogh Museum", "Rijksmuseum"],
    "nl-1": ["Rijksmuseum", "Anne Frank House", "NEMO Science Museum"],
    "todo-1": ["Rijksmuseum", "Dam Square", "Vondelpark"],
    "tips-1": ["Bike lanes", "Trams"],
}


def stub_services(monkeypatch):
    """Stub Claude and Tavily; ranking and the PDF run for real."""
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )
    monkeypatch.setattr(cli, "find_cities", lambda name: [amsterdam])
    monkeypatch.setattr(
        research,
        "translate_query",
        lambda query, language: "musea" if "museums" in query else f"{query} (nl)",
    )

    def fake_search(query, max_results):
        # Only museums and attractions find pages; the other sections stay empty.
        names = {
            "musea": ["nl-1"],
            "best museums to visit in Amsterdam": ["en-1", "en-2"],
            "top things to do in Amsterdam": ["todo-1"],
            "practical tips for visiting Amsterdam": ["tips-1"],
        }
        return [Page(f"https://{name}.com/list", name) for name in names.get(query, [])]

    def fake_read(pages, section, city):
        return [
            [
                ExtractedItem(
                    english_name=name,
                    local_name=name,
                    position=position,
                    description=f"{name} is worth a visit.",
                    # Dam Square stands in for an activity: not a place.
                    is_place=not page.text.startswith("tips") and name != "Dam Square",
                )
                for position, name in enumerate(PAGE_LISTS[page.text], start=1)
            ]
            for page in pages
        ]

    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", fake_read)
    monkeypatch.setattr(research, "group_names", lambda sources, section, city: {})
    monkeypatch.setattr(research, "merge_repeats", lambda *args: {})
    monkeypatch.setattr(
        research,
        "same_as_shown",
        lambda titles, shown, city: [t for t in titles if t in shown],
    )
    monkeypatch.setattr(research, "weak_tips", lambda tips, city: [])

    # Google Places: the Rijksmuseum is found with a photo; Dam Square is not.
    def fake_find_place(item, city):
        if item.english_name == "Rijksmuseum":
            return {
                "displayName": {"text": "Rijksmuseum"},
                "googleMapsUri": "https://maps.google.com/?cid=1",
                "businessStatus": "OPERATIONAL",  # a business is searched (FR-032)
                "photos": [{"name": "rijks-photo"}],
            }
        return None

    monkeypatch.setattr(places, "find_place", fake_find_place)

    # The Rijksmuseum's website gives no profile, so its Instagram is searched.
    def fake_instagram(query):
        if query != "Rijksmuseum Amsterdam instagram":
            return []
        return [
            {
                "url": "https://www.instagram.com/rijksmuseum/",
                "title": "Rijksmuseum (@rijksmuseum)",
            }
        ]

    monkeypatch.setattr(places, "instagram_results", fake_instagram)
    monkeypatch.setattr(places, "download_photo", lambda photo: PHOTO)
    monkeypatch.setattr(cli, "city_photos", lambda city: [PHOTO, PHOTO, PHOTO])
    monkeypatch.setattr(
        writing, "search_pages", lambda query, max_results: [Page("https://o.com", "")]
    )
    monkeypatch.setattr(
        writing,
        "overview_from_pages",
        lambda pages, city: "Amsterdam is a city of canals and bikes.",
    )


def test_cli_writes_the_guide_pdf(tmp_path, monkeypatch, capsys):
    # Claude and Tavily are stubbed; the PDF is really printed with Chromium.
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    out = capsys.readouterr().out
    today = date.today()
    pdf = tmp_path / "guides" / f"amsterdam-{today.isoformat()}.pdf"
    assert pdf.exists()
    assert pdf.name in out
    assert "- Soccer stadiums" in out
    assert "Museums · English · " in out
    assert "Museums · Dutch · " in out
    assert "Soccer stadiums · English · " in out  # every place section is searched
    # AC-064: traditional food and sweets, each in English and the local language
    assert [line for line in out.splitlines() if line.startswith("Food · ")] == [
        'Food · English · "traditional food to try in Amsterdam" · 0 websites read',
        'Food · Dutch · "traditional food to try in Amsterdam (nl)" · 0 websites read',
        (
            'Food · English · "best desserts and sweets to try in Amsterdam"'
            " · 0 websites read"
        ),
        (
            'Food · Dutch · "best desserts and sweets to try in Amsterdam (nl)"'
            " · 0 websites read"
        ),
    ]

    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert text.lstrip().startswith("Amsterdam, Netherlands")  # FR-005, AC-001
    assert f"{today.day} {today:%B %Y}" in text
    assert "Overview · English · " in out
    overview = text.index("Amsterdam is a city of canals and bikes.")
    first = "Touristic attractions ("
    assert overview < text.index(first) < text.index(first, text.index(first) + 1)
    assert "Index" not in text
    body = after_index(text)
    positions = [body.index(heading) for heading in HEADINGS]
    assert positions == sorted(positions)
    assert text.count("Museums (4)") == 2  # in the index and on the heading
    assert text.count("Nothing found for this section.") == len(HEADINGS) - 3


def test_every_section_says_what_it_shows(tmp_path, monkeypatch):
    # FR-035, AC-072: under each heading, and never on page 1
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = PdfReader(next((tmp_path / "guides").glob("*.pdf")))
    # lines may wrap, so the spaces are joined
    pages = [" ".join(page.extract_text().split()) for page in pdf.pages]
    for section in SECTIONS:
        assert section.intro not in pages[0], section.key
        page = next((p for p in pages[1:] if section.intro in p), "")
        assert f"{section.heading} (" in page, section.key


def test_a_long_label_and_overview_fit_on_page_1(tmp_path, monkeypatch):
    # FR-028, AC-052: the title, overview, photos and index share page 1
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)
    portland = City(
        name="Portland",
        region="Maine",
        search_name="Portland, Maine",
        country="United States",
        language="English",
    )
    monkeypatch.setattr(cli, "find_cities", lambda name: [portland])
    # 150 words, the longest overview the eval allows
    sentence = "Travelers love the working harbor, old brick streets and lighthouses. "
    ending = "Come hungry, stay very curious and watch the evening tide."
    overview = sentence * 14 + ending
    assert len(overview.split()) == 150
    monkeypatch.setattr(cli, "write_overview", lambda city: overview)

    assert cli.main(["portland"]) == 0

    pdf = PdfReader(next((tmp_path / "guides").glob("*.pdf")))
    first_page = " ".join(pdf.pages[0].extract_text().split())  # lines may wrap
    assert first_page.startswith("Portland, Maine, United States")
    assert "watch the evening tide." in first_page
    for section in SECTIONS:
        assert f"{section.heading} (" in first_page


def test_tips_show_their_advice_without_a_title(tmp_path, monkeypatch):
    # FR-019: the tip's advice, with no title
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    tips = after_index(text)[after_index(text).index("Practical tips") :]
    assert tips.index("Bike lanes is worth a visit.") < tips.index("Trams is worth")
    assert "Bike lanes" not in tips.splitlines()  # no title line


def test_museums_are_listed_most_relevant_first(tmp_path, monkeypatch):
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    body = after_index(text)
    museums = body[body.index("Museums") : body.index("Sunset spots")]
    expected = [
        "Rijksmuseum",
        "Van Gogh Museum",
        "Anne Frank House",
        "NEMO Science Museum",
    ]
    positions = [museums.index(name) for name in expected]
    assert positions == sorted(positions)
    assert "Rijksmuseum is worth a visit." in museums


def test_places_link_to_google_maps_with_photos(tmp_path, monkeypatch, capsys):
    # FR-005, FR-008, FR-009, FR-022, FR-023, AC-013
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = PdfReader(next((tmp_path / "guides").glob("*.pdf")))
    links = [
        annotation.get_object().get("/A", {}).get("/URI")
        for page in pdf.pages
        for annotation in page.get("/Annots", [])
    ]
    assert links.count("https://maps.google.com/?cid=1") == 1
    assert links.count("https://www.instagram.com/rijksmuseum/") == 1  # FR-032
    assert any(page.images for page in pdf.pages)  # the photos are embedded
    text = "\n".join(page.extract_text() for page in pdf.pages)
    text = " ".join(text.split())  # a card's links may wrap onto two lines
    # FR-009, AC-063: links say what they do
    assert "Map" in text
    assert "@rijksmuseum" in text
    assert "Explore on Instagram" not in text  # FR-033 withdrawn, AC-067
    assert "Locate on map" not in text
    assert "@rijksmuseum on Instagram" not in text
    assert "Google Maps" not in text.replace("(Google Maps)", "")
    assert not [link for link in links if "instagram.com/explore" in (link or "")]
    # the 3 city photos and the Rijksmuseum's, each with its credit
    assert text.count("Jan de Vries (Google Maps)") == 4

    out = capsys.readouterr().out
    assert "Items with fewer than 3 photos:" in out
    assert "  - Museums · Van Gogh Museum (0 of 3)" in out
    assert "  - Museums · Rijksmuseum (1 of 3)" in out


def test_items_that_are_not_places_get_a_web_photo(tmp_path, monkeypatch, capsys):
    # FR-008: Tavily's first image, downloaded and credited to its website
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    class FakeTavily:
        def __init__(self, **options):
            pass

        def invoke(self, args):
            return {"images": ["https://www.example.com/dam.png"], "results": []}

    def serve(request):
        content = base64.b64decode(PNG)
        return httpx.Response(
            200, content=content, headers={"content-type": "image/png"}
        )

    monkeypatch.setattr(photos, "TavilySearch", FakeTavily)
    monkeypatch.setattr(
        photos, "http", httpx.Client(transport=httpx.MockTransport(serve))
    )

    assert cli.main(["amsterdam"]) == 0

    pdf = PdfReader(next((tmp_path / "guides").glob("*.pdf")))
    text = "\n".join(page.extract_text() for page in pdf.pages)
    body = after_index(text)
    attractions = body[: body.index("Food")]
    assert "Photos: example.com" in attractions
    listed = "  - Touristic attractions · Dam Square (1 of 3)"  # one image found
    assert listed in capsys.readouterr().out


def test_attractions_leave_out_items_shown_in_museums(tmp_path, monkeypatch):
    # BR-012, AC-020
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    body = after_index(text)
    attractions = body[: body.index("Food")]
    assert "Dam Square" in attractions and "Vondelpark" in attractions
    assert "Rijksmuseum" not in attractions


def test_the_index_links_inside_the_pdf(tmp_path, monkeypatch):
    # FR-028, AC-023: clicking an index entry jumps to its section
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = PdfReader(next((tmp_path / "guides").glob("*.pdf")))
    page = next(p for p in pdf.pages if "Touristic attractions (" in p.extract_text())
    inside = [
        annotation
        for annotation in (a.get_object() for a in page.get("/Annots", []))
        if "/Dest" in annotation or annotation.get("/A", {}).get("/S") == "/GoTo"
    ]
    assert len(inside) == len(HEADINGS)


def test_every_page_shows_its_number_and_the_total(tmp_path, monkeypatch):
    # FR-030, AC-026: "n / N" at the bottom of each page, the title page too
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pages = PdfReader(next((tmp_path / "guides").glob("*.pdf"))).pages
    assert len(pages) > 1
    for number, page in enumerate(pages, start=1):
        assert f"{number} / {len(pages)}" in page.extract_text()
