from datetime import date

from pypdf import PdfReader

from city_explorer import cli, research, writing
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.search import Page

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Museums",
    "Sunset spots",
    "Bars, parties, concerts and festivals",
    "Neighborhoods",
    "Soccer stadiums",
    "Practical tips",
]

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
    amsterdam = City(name="Amsterdam", country="Netherlands", language="Dutch")
    monkeypatch.setattr(cli, "find_cities", lambda name: [amsterdam])
    monkeypatch.setattr(
        research,
        "translate_query",
        lambda query, language: "musea" if "museums" in query else f"{query} (nl)",
    )

    def fake_search(query):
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
                )
                for position, name in enumerate(PAGE_LISTS[page.text], start=1)
            ]
            for page in pages
        ]

    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", fake_read)
    monkeypatch.setattr(research, "group_names", lambda sources, section, city: {})
    monkeypatch.setattr(
        research,
        "same_as_shown",
        lambda titles, shown, city: [t for t in titles if t in shown],
    )
    monkeypatch.setattr(research, "weak_tips", lambda tips, city: [])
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

    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert text.lstrip().startswith("Amsterdam")  # the chosen city's name
    assert f"{today.day} {today:%B %Y}" in text
    assert "Overview · English · " in out
    overview = text.index("Amsterdam is a city of canals and bikes.")
    positions = [text.index(heading) for heading in HEADINGS]
    assert overview < positions[0]
    assert positions == sorted(positions)
    assert text.count("Nothing found for this section.") == len(HEADINGS) - 3


def test_tips_are_plain_bullets(tmp_path, monkeypatch):
    # FR-019: the tip's advice, with no title
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    tips = text[text.index("Practical tips") :]
    assert tips.index("Bike lanes is worth a visit.") < tips.index("Trams is worth")
    assert "Bike lanes" not in tips.splitlines()  # no title line


def test_museums_are_listed_most_relevant_first(tmp_path, monkeypatch):
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    museums = text[text.index("Museums") : text.index("Sunset spots")]
    expected = [
        "Rijksmuseum",
        "Van Gogh Museum",
        "Anne Frank House",
        "NEMO Science Museum",
    ]
    positions = [museums.index(name) for name in expected]
    assert positions == sorted(positions)
    assert "Rijksmuseum is worth a visit." in museums


def test_attractions_leave_out_items_shown_in_museums(tmp_path, monkeypatch):
    # BR-012, AC-020
    stub_services(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    pdf = next((tmp_path / "guides").glob("*.pdf"))
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    attractions = text[text.index("Touristic attractions") : text.index("Food")]
    assert "Dam Square" in attractions and "Vondelpark" in attractions
    assert "Rijksmuseum" not in attractions
