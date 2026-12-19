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
