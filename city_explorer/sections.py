"""The ten sections of the guide, in the order they appear (FR-006).

Every section is researched with its `queries`, and each search also runs in the
city's language (ADR-0005).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    key: str
    heading: str
    # What the section shows, printed under its heading (FR-035). It is for the
    # traveler, while `guidance` is for the page reader.
    intro: str = ""
    queries: tuple[str, ...] = ()  # English searches, with {city} for the city's name
    limit: int = 0  # the most items the section shows
    guidance: str = ""  # what the page reader should list
    drops_lgbt_venues: bool = False  # BR-006: only the bars section
    drops_traps: bool = True  # BR-005; a tip that warns travelers is still a tip
    merges_tours: bool = False  # BR-013: only the stadiums section
    merges_repeats: bool = False  # BR-024: only food, never the same food twice
    shows_photos: bool = True  # restaurants under dishes show their names only
    has_places: bool = True  # FR-031: gifts are never places
    pages: int = 10  # pages each search reads, under FR-024's 15 (ADR-0007)
    # A word between an item's name and the city in its web photo search
    # (FR-029): "Paris-Brest Paris" finds only the bicycle race of that name.
    photo_word: str = ""


SECTIONS = [
    Section(
        "attractions",
        "Touristic attractions",
        intro=(
            "Famous landmarks, local activities and things few other cities offer. "
            "Places shown in other sections aren't repeated here."
        ),
        # The third search finds what makes the city distinct, which landmark
        # lists rarely name (FR-010, A-038, ADR-0010).
        queries=(
            "top things to do in {city}",
            "famous landmarks in {city}",
            "unique things {city} is famous for",
        ),
        limit=20,  # FR-010, A-039
        # "Can do or see" keeps out traits a traveler can't visit, such as a
        # city's tolerance. "When the page says so" keeps the reader from adding
        # facts of its own (BR-015). No item is named, so it works for any city.
        guidance="the things every traveler must do and see: the most famous "
        "places, local activities, outdoor activities, and what the city is "
        "famous for that travelers can do or see in few other places, such as a "
        "local custom or an activity that is legal there and banned in most "
        "places. In each description, say what makes the item special to the "
        "city when the page says so, such as a local custom or law",
        # FR-024's maximum. Keukenhof dropped out with 10 (ADR-0007), and is
        # no longer tested (A-032); 15 stays for Dam Square and cycling, which
        # ranked near the limit.
        pages=15,
    ),
    Section(
        "food",
        "Food",
        intro=(
            "The traditional dishes, snacks, sweets and drinks the city is known for, "
            "with up to three places to try each one."
        ),
        # The second search finds the sweets the city is known for, which the
        # first one mostly misses (A-057).
        queries=(
            "traditional food to try in {city}",
            "best desserts and sweets to try in {city}",
        ),
        limit=16,  # FR-011, A-058
        merges_repeats=True,  # BR-024
        photo_word="food",
        guidance="the traditional dishes, snacks, sweets and drinks the city is "
        "known for, not restaurants",
    ),
    Section(
        "places_to_eat",
        "Places to eat",
        intro=(
            "Restaurants, cafés, bakeries and breakfast places worth knowing, "
            "whatever the food."
        ),
        # FR-034: food names restaurants only under a dish, so these are the
        # places to know whatever the food. No minimum Google rating: they are
        # ranked by the websites, like every other section.
        queries=(
            "best restaurants in {city}",
            "best cafés and breakfast places in {city}",
        ),
        limit=10,  # FR-034
        guidance="the restaurants, cafés, bakeries and breakfast places a traveler "
        "must know, famous ones included, with any kind of food; not dishes, food "
        "tours or shops that serve no food. In each description, say what the place "
        "is known for",
    ),
    Section(
        "museums",
        "Museums",
        intro="The city's most famous museums.",
        queries=("best museums to visit in {city}",),
        limit=10,  # FR-013
        guidance="the city's most famous museums",
    ),
    Section(
        "gifts",
        "Gifts to buy",
        intro=(
            "Local products to carry home: food and drinks that travel well, crafts, "
            "and souvenirs unique to the city or country."
        ),
        # FR-031, A-048: things to carry home. A gift may also be a dish in
        # food, and attractions leave gifts out (BR-012).
        queries=(
            "best souvenirs to buy in {city}",
            "local food and products to bring home from {city}",
        ),
        limit=8,  # FR-031
        # "Name the product" keeps a shop from standing in for what it sells.
        guidance="products a traveler can buy in the city and carry home to give "
        "someone: local food and drinks that travel well, crafts, and souvenirs "
        "unique to the city or country; not shops or markets, and not generic "
        "souvenirs sold everywhere, such as magnets, key rings and T-shirts. Name "
        "the product, not the shop that sells it",
        has_places=False,
    ),
    Section(
        "sunset_spots",
        "Sunset spots",
        intro=(
            "Viewpoints, high-up bars and waterfront spots to watch the sunset and "
            "have a drink with friends."
        ),
        # A second search for rooftop and sky bars, which the first one barely
        # finds (FR-014, ADR-0010).
        queries=(
            "best places to watch the sunset in {city}",
            "best rooftop bars and sky bars to watch the sunset in {city}",
        ),
        limit=8,  # FR-014, A-039
        guidance="places to watch the sunset and have a drink with friends during "
        "golden hour, such as high-up bars, viewpoints over the city and "
        "seafront spots",
    ),
    Section(
        "bars",
        "Bars, parties, concerts and festivals",  # FR-007
        intro=(
            "Bars, concert venues, parties and festivals for a fun night out. The "
            "festivals happen every year, so check this year's dates."
        ),
        queries=("best bars, parties, concerts and festivals in {city}",),
        limit=10,  # FR-015
        guidance="the best and most famous bars, parties, concert venues and "
        "festivals to have fun with friends, drink a beer or meet people to "
        "date; only events that happen every year, described without dates",
        drops_lgbt_venues=True,
    ),
    Section(
        "neighborhoods",
        "Neighborhoods",
        intro="The city's most important areas to explore.",
        queries=(
            "best neighborhoods to explore in {city}",
            "where to stay in {city}",
        ),
        limit=6,  # FR-016
        guidance="the city's most important neighborhoods for travelers to explore",
        pages=7,  # ADR-0007
    ),
    Section(
        "stadiums",
        "Soccer stadiums",
        intro="Soccer stadiums in the city where you can watch a game or take a tour.",
        queries=("soccer stadium tours and football matches in {city}",),
        limit=4,  # FR-017
        # FR-017 and A-033: only stadiums in the city itself, the one exception
        # to the prompt's rule that places outside the city count (BR-007).
        guidance="soccer (football) stadiums in the city itself where travelers "
        "can watch a game or take a stadium tour today. Leave out stadiums in "
        "other cities, even when the page says they are easy to reach, and "
        "former or demolished stadiums. List each stadium once under its own "
        "name, never its tour as a separate item, and mention a tour of the "
        "stadium in its description",
        merges_tours=True,
        pages=7,  # ADR-0007
    ),
    Section(
        "tips",
        "Practical tips",
        intro=(
            "Advice specific to this city, such as what to book ahead, how to get "
            "around and which local rules to know."
        ),
        queries=("practical tips for visiting {city}",),
        limit=10,  # FR-018
        guidance="practical tips for travelers that are specific to the city, such "
        "as preparing for the trip (tickets to book ahead, good areas to stay), "
        "getting around, local rules and fines, crowds and events, and "
        "sightseeing; no advice that would fit any city. Give each tip a short "
        "name, and make its description the advice itself, in one or two "
        "sentences, that makes sense on its own: name what it is about (such as "
        "the card or the place), and never refer to the tip's name or to the page",
        drops_traps=False,
    ),
]
