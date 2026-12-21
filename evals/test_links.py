"""A place's links, looked up with the real Google and Tavily (S03 of plan 0010)."""

from city_explorer.city import City
from city_explorer.guide import Item
from city_explorer.places import open_places

MADRID = City(
    name="Madrid",
    region="",
    search_name="Madrid",
    country="Spain",
    language="Spanish",
)


def test_picalagartos_gets_its_maps_and_instagram_links(eval_run):
    # AC-057, AC-059: Google names it "Picalagartos · Restaurant & Azotea Bar" and
    # its website gives no profile of its own, so Instagram is searched, first
    # for "Picalagartos Sky Bar" and then for "Picalagartos".
    item = Item(
        "Picalagartos Sky Bar",
        "",
        english_name="Picalagartos Sky Bar",
        local_name="Picalagartos Sky Bar",
        other_names=["Picalagartos", "Picalagartos Restaurant & Azotea Bar"],
        is_place=True,
    )

    [item] = open_places([item], MADRID, 1, with_photos=False)

    assert item.maps_url.startswith("https://")
    assert item.instagram_url == "https://www.instagram.com/picalagartosmad/"


def test_moncloa_lighthouse_gets_its_richer_entry(eval_run):
    # AC-062, BR-023, A-054, A-055: Google's answer for "Moncloa Lighthouse,
    # Madrid" is the bare "Faro de Moncloa", with no business status. The second
    # search, with the country, finds "Moncloa's Lighthouse", with 4450 reviews.
    item = Item(
        "Moncloa Lighthouse",
        "",
        english_name="Moncloa Lighthouse",
        local_name="Faro de Moncloa",
        is_place=True,
    )

    [item] = open_places([item], MADRID, 1, with_photos=False)

    assert "16580839384116550144" in item.maps_url


def test_vallecas_stadium_does_not_get_the_clubs_profile(eval_run):
    # AC-060, BR-022: the stadium's Google website is a page on the club's site,
    # which links only to the club's profile. The stadium has none of its own.
    item = Item(
        "Vallecas Stadium",
        "",
        english_name="Vallecas Stadium",
        local_name="Estadio de Vallecas",
        is_place=True,
    )

    [item] = open_places([item], MADRID, 1, with_photos=False)

    assert "rayovallecano" not in item.instagram_url


def test_the_red_light_district_gets_no_instagram(eval_run):
    # AC-061, FR-032: Google's entry "De Wallen" has no business status. The
    # district keeps its Maps link and gets no profile, not even by search.
    item = Item(
        "Red Light District",
        "",
        english_name="Red Light District",
        local_name="De Wallen",
        is_place=True,
    )
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )

    [item] = open_places([item], amsterdam, 1, with_photos=False)

    assert item.maps_url.startswith("https://")
    assert item.instagram_url == ""
