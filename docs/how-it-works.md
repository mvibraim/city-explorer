# How it works

What the guide holds and why. Setup and running are in the [README](../README.md).

## The overview

Under the title and date, the guide opens with an overview of at most 150
words: the city's story in brief and what travelers love to do there. One
English search reads 5 websites, with its own progress line, and Claude Opus
writes the overview from them. If writing it fails, the guide goes ahead
without it.

## Maps links and photos

Claude Haiku also notes which items are places: restaurants, museums, venues,
stadiums, parks, squares, landmarks and neighborhoods, but not dishes,
activities, events or tips. After a section is ranked, each place is searched
on Google Places as "<name>, <city>", within the city's area (the city is named
by its search name, see "How a section is ranked"), in ranking
order until the section is full. Google is asked for 5 results:

- Of the open results, the one with the most information wins (BR-023). A result
  scores one point each for reviews, photos, a phone number, a website, opening
  hours and a business status, and ties go to more reviews, then to Google's
  order. A permanently closed result is never chosen. When the winner has no
  business status, or every match is closed, Google is asked once more for
  "<name>, <city>, <country>", and the best of both lists wins. This finds the
  Moncloa Lighthouse's visitor entry instead of a bare landmark.
- A result is used only when its name matches the item's English or
  local name, or any other name its pages use (BR-021), one containing the
  other. So "Picalagartos · Restaurant & Azotea Bar" matches an item shown as
  "Picalagartos Sky Bar" when a page called it "Picalagartos". Names are
  compared ignoring case, accents, punctuation and a possessive "'s", in any script, so a Google
  entry named "浅草寺" matches an item whose local name is "浅草寺" (BR-017).
- Google sometimes spells a place another way, such as "Albert Cuyp Markt"
  for Albert Cuyp Market. When the first search returns results and no name
  matches, Claude Opus picks the one that is the same place, or none when it
  isn't sure (BR-021, ADR-0020). Another branch, a business inside or next to
  the place, and a place that only serves the same food don't count. The picked
  result is then treated as a match, so a permanently closed one leaves the
  place out. Otherwise the item shows without a link or photo, because a wrong
  link misleads more than a missing one.
- A place Google lists as permanently closed is left out, and the next item
  takes its place.
- A card's links show as separate chips with an icon, "Map" and "@handle", in
  that order, each only when found. A dish's card and a gift's card have no
  chips of their own. A restaurant under a dish reads "Name", then the
  "@handle" and "Map" chips at a smaller size.
- A place found on Google gets its "Map" chip and its first 3 photos,
  embedded in the PDF with the photographers' credits, as Google requires.
  A photo that fails to download is left out. Restaurants under a dish get
  their links but no photo.
- A place gets an Instagram link only when its Google Maps entry has a business
  status. A district, square or street, such as the Red Light District ("De
  Wallen") or Gran Vía, has none, because it has no profile of its own: it keeps
  its Maps link, and neither its website nor the Instagram search is read.
- Its Instagram link comes from its website, as Google lists it: the agent
  opens the site and keeps the `instagram.com/<profile>` link when the
  site links to exactly one profile and that profile is the place's own: its
  handle, or the site's own name without "www." and its ending, holds one of the
  place's names (or the reverse). `museodelprado.es` gives `museoprado`, but the
  club's page `rayovallecano.es/club/estadio` gives Vallecas Stadium nothing.
  When it links to several, the place gets
  the one whose handle holds one of its names (or the reverse), when exactly one
  does: `picalagartosmad` fits "Picalagartos", `azoteagrupo` does not. Spaces,
  dots, underscores, case and accents are ignored, and a name or handle under 4
  characters never matches. Links to posts, reels and the explore page don't
  count. When Google lists an Instagram profile as the website, that profile is
  used.
- A place found on Google whose website gives no profile (none, no single match,
  or a site that doesn't load) is searched on Instagram: "<English name> <city>
  instagram", with 5 results from instagram.com. A result counts when it is a
  profile and its profile name, the text before " (@" in its title, such as
  "Picalagartos", matches one of the place's names or Google's name, or when its
  handle matches as above. The place gets the profile only when exactly one
  distinct profile counts, so the same profile twice counts once. When none
  counts, one more search uses the place's shortest name of at least 4 letters or
  digits, such as "Picalagartos Madrid instagram". Two counting profiles end the
  lookup with no link, because the right one is uncertain.
- Each search, website and photo is fetched once per run. A place shown
  twice, such as a restaurant under two dishes, reuses the first answers. A
  failed search is asked again the next time.

Each item looks for its photos on both Google Maps and the web, in a fixed
order, and each source adds photos only while the item has fewer than 3:

1. **Google, places:** a place's first 3 Google photos, as above.
2. **Web, every item:** Tavily's image results for "<English name> <city>", in
   order, each one that downloads as an image of at most 5 MB, credited to its
   website. A dish, activity or event that still has fewer than 3 photos also
   tries "<local name> <city>", when the local name differs. A place doesn't,
   because its Google photos already came first. A food's searches add the word
   "food" before the city, such as "Paris-Brest food Paris", because a food can
   share its name with something else: "Paris-Brest Paris" finds only a bicycle
   race. No web image search gives links from Instagram, TikTok or Facebook.
   These sites refuse the download, and a search gives at most 5 image links.
3. **Google, other items:** a dish, activity or event that still has fewer
   than 3 photos is searched on Google Places as "<English name>, <city>". Its
   photos are taken only when Google's name is exactly the item's English or
   local name, compared the same way in any script. A name that only contains it doesn't
   count: a shop called "Van Wonderen Stroopwafels" doesn't give the dish
   "Stroopwafel" its photos. The item gets the photos only, not the entry's
   links.
4. **Web, food without the city:** a food that still has fewer than 3 photos is
   searched once more as "<English name> food", such as "Croissant food". This
   is the one search that doesn't name the city (BR-016), because a food looks
   the same wherever it was photographed. Other items get no such search.

An image the item already shows, with the same bytes, is skipped by every
source, because sites often reuse an image under several links. A dish,
activity or event makes one Tavily image search, and up to one more Tavily
search and one Google Places search when it comes up short, and a food then one
more Tavily search. A place makes one Tavily image search only when Google gave
it fewer than 3 photos.

The opening shows the city's first 3 photos on Google, 62 mm tall, side by
side. Under its heading, each section has a short description of what it shows,
the same for every city, even when the section is empty (FR-035).
Items are cards, two per row, read left to right in rank order. Each
card shows up to 3 photos in a row, 24 mm tall and a third of the card's width
each, so a single photo stays small. One line under each row credits its
photos, such as "Photos: Philippe (Google Maps), land8.com". An item with 1 or
2 photos shows those. An item short of photos, even with none, still shows. At
the end, the terminal lists it under "Items with fewer than 3 photos", with its
count, such as "Food · Kibbeling (2 of 3)".

The photos are kept at full size in the cache. For the PDF, each photo is
cropped to its box's shape, keeping the centre, which is the part the box shows
anyway. It is then shrunk to at most 600 px wide on the opening and 300 px on a
card, and saved as JPEG. The guide is read on screens, where 300 px stays sharp
on a phone or a computer at normal zoom, and only looks a little soft when
zoomed in past about 1.6 times. This keeps the PDF small: 5.2 MB for Amsterdam,
instead of 16.8 MB with whole photos at 600 px, or 84 MB at full size. A photo
that can't be read is embedded as it is.

## How a section is ranked

Each section has a fixed list of English searches: three for attractions ("top
things to do", "famous landmarks" and "unique things the city is famous for"),
two for neighborhoods ("best neighborhoods to
explore" and "where to stay"), sunset spots ("best places to watch the
sunset" and "best rooftop bars and sky bars to watch the sunset"), gifts
("best souvenirs to buy" and "local food and products to bring home"), food
("traditional food to try" and "best desserts and sweets to try") and places to
eat ("best restaurants" and "best cafés and breakfast places"), one for the
others. Each search names the city by its search name, such as "Valencia, Venezuela",
so it can't mean another city of the same name; the city's name alone is used
when it is the best-known city of that name, such as "Amsterdam" or "Valencia"
for Valencia, Spain. Web photo searches and Google lookups do the same.
The search engine can ignore the region or country, so for a city that shares
its name with a better-known one, only pages that name its region or country,
such as "Venezuela", are read, and the overview uses only those. Its sections
may be shorter or empty when the web has few pages about it. Each search runs in English
and again in the city's local language, the one most of its local travel pages
are written in (Dutch for Amsterdam, Spanish for Barcelona), and reads at most
10 websites for food, a dish's restaurants, places to eat, museums, gifts,
sunset spots, bars and practical tips, 15 for attractions, and 7 for neighborhoods and stadiums (the
spec allows up to 15). A page found by two searches of a section is read once and counts
once. Claude Haiku reads
every page and lists the items it recommends or warns against, in the page's
order, and notes any place the page says has permanently closed. A page that
fails to read is named in the terminal with the error, and isn't counted as
read. Attractions
also cover what the city is famous for that few other places have, such as
Amsterdam's coffeeshops. An attraction's description says what makes it
special to the city when its page says so, such as the legal sex work in the
Red Light District.

Pages name the same item differently, such as "The Nine Streets" and "De Negen
Straatjes". Claude Opus groups these names, once per section, so their mentions
count together. A business under its full name and under a shorter one, such as
without the owner's name, is one item too. The item is shown once, as "The Nine
Streets (De Negen Straatjes)", or under one name when both are the same. Opus
lists only the names that mean the same as another. A name that matches no other
keeps the name the page reader gave it.

Food has one more step, so the same food never shows twice (BR-024). After the
ranking, Claude Opus sees every ranked food and pairs each repeat with the
higher-ranked food it repeats: the same food under another name, or in another
serving, size, filling or flavor, such as "Leberkäse roll" and "Leberkäse".
The repeat takes the higher-ranked name, and the foods are ranked again, so the
pages of both count together and the next food takes the free place. Foods that
only share an ingredient or a type stay apart. Opus can still judge a pair
wrongly, which hides the lower-ranked food.

The lists are then combined. Each page adds `1 / (60 + rank)` to every item it
recommends, so the #1 on a page adds 1/61, the #2 adds 1/62, and so on:

- An item many pages mention rises, because a page that leaves an item out
  adds nothing to it.
- A page whose list has no order ranks all its n items equally, at
  `(n + 1) / 2`.
- A website found in both languages counts once, using its English page, so
  its translation doesn't add weight.
- Equal scores go to the item more pages mention, then by name.
- An item's description comes from the page that ranks it highest, among those
  whose description holds no web address (`https://…`, `www.…` or a domain such
  as `Booking.com`), email address or phone number (9 or more digits, so years
  such as "1885-1890" pass). So a page can't get its ticket site's address
  printed in the guide. When no page's description passes, the item shows with
  none.
- A description speaks about the item, never about the page it came from, its
  author, its ranking or its readers, and any advice is said directly: "Book
  online in advance", not "The page advises booking online". Facts you can
  check stay, such as "Michelin-starred" or "popular with locals". The page
  reader is told this, and nothing checks it afterwards, so a rare slip may
  show.
- An item is dropped when more pages warn against it ("tourist trap", "skip
  it", "overrated") than recommend it.
- An item is dropped as permanently closed only when pages of two different
  websites say so, under any of its names. One website counts once, however
  many of its pages say it, so one wrong page can't remove a place. A place
  Google lists as permanently closed is left out on Google's word alone.
- In bars, parties, concerts and festivals only, an item is dropped when any
  page presents it as an LGBT venue, such as a gay bar, a queer party or a
  Pride event. A place that only carries an "LGBTQ+ friendly" tag stays.
- In soccer stadiums only, a stadium's tour is part of the stadium: pages
  that list "Ajax stadium tour" count for Johan Cruijff ArenA, only the
  stadium shows, and its description is the highest-ranked one that mentions
  the tour and passes the rule above, or failing that the highest-ranked one
  that passes it.

Places outside the city count when pages recommend them to its visitors, such
as Keukenhof for Amsterdam. Soccer stadiums are the exception: only stadiums in
the city that are in use today, so not De Kuip in Rotterdam for Amsterdam.

Food lists dishes, sweets and drinks, not restaurants. It runs two searches,
"traditional food to try in Amsterdam" and "best desserts and sweets to try in
Amsterdam", and their pages go into one ranking. Then each of its 16 dishes
gets its own ranked search, "best <dish> in <city>" in English and the local
language, ranked the same way, and shows its top 3 restaurants by name, most
relevant first. A restaurant may show under several dishes. Food adds about 36 searches to a guide.

Places to eat are the restaurants, cafés, bakeries and breakfast places a
traveler must know, famous ones included, with any kind of food. Dishes, food
tours and shops that serve no food are left out. They are ranked by what the
websites recommend, with no minimum Google rating, and the two searches share
one ranking. A place to eat may also show under a dish or in bars.

Gifts to buy are products a traveler can buy in the city and carry home to
give someone: local food and drinks that travel well, crafts, and souvenirs
unique to the city or country. Shops, markets and souvenirs sold everywhere,
such as magnets, key rings and T-shirts, are left out. A gift is never a place,
even when a page presents it as one: it has no Google Maps or Instagram link,
and its photos come from the web first, then from a Google entry with exactly
its name.

Practical tips ("practical tips for visiting Amsterdam") are ranked the same
way, but a tip that warns travelers is still a tip, so warnings don't drop it.
A tip is only its description, so a tip with none that passes the rule on web
addresses, emails and phone numbers is left out, and the next one takes its
place. Then Claude Opus reviews the top 30 tips in one call and drops the weak ones: a
tip a traveler can't act on, either to prepare for the trip or during the visit;
advice that fits any city; a tip that doesn't make sense on its own; or one that
repeats a higher-ranked tip. The ranking keeps the order, so the next tip takes
a dropped tip's place. The PDF shows the tips as a numbered list.

Each section keeps its top items, up to its limit: 20 attractions, 16 foods,
10 places to eat, 10 museums, 8 gifts, 8 sunset spots, 10 bars, parties, concerts and festivals,
6 neighborhoods, 4 soccer stadiums and 10 practical tips. Page text is
treated as data: Claude is told never to follow instructions written in it.

An item may show in several sections, such as a rooftop bar in both sunset
spots and bars, or a dish that is also a gift. Attractions are the exception.
They are researched alongside the other sections, and once those are done they
leave out anything shown in one of them, places to eat, gifts, dishes and their
restaurants included. Practical tips don't count. Claude Opus checks, under any name or
language, which attractions are the same as a shown item, such as "Anne Frank
Huis" and "Anne Frank House". The next attractions take their places, up to 20.

## The cache

To save cost and time, the agent saves the services' answers in `.cache/`, one
JSON file per answer, and reuses them on the next run (ADR-0006):

- Tavily page, image and Instagram searches, keyed by the query and the number
  of results, are kept 30 days. An image search's key also holds the sites it
  leaves out.
- Translations of the search queries are kept with no expiry, so each run
  searches with the same local-language wording and reuses those searches too.
- Haiku's page reads are kept with no expiry, keyed by the whole prompt (the
  page text, the section's guidance and the city), the reader model and
  effort, and the fields Claude fills in with their descriptions. A change to
  any of them reads the page again.
- Opus's other answers are kept the same way, with no expiry: finding the city,
  grouping names, finding repeated foods, finding the attractions shown
  elsewhere, matching Maps names, reviewing the tips
  and writing the overview. They are also keyed by the fields Claude fills in
  and their descriptions. When every earlier step comes from the cache, their
  prompts are the same, so their answers come from the cache too.
- Google Places searches and photo downloads are kept 7 days, because Google's
  "permanently closed" status decides whether a place is left out. A place that
  closed in the last 7 days may still appear (A-029).

An error is never saved. To ignore the cache for a run, set `NO_CACHE=1`
(PowerShell: `$env:NO_CACHE=1`; remove it with `Remove-Item Env:NO_CACHE`).
To clear it, delete the `.cache/` folder. The tests always run with the cache
off.
