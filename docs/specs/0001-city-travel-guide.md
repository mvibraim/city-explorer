# Spec: City travel guide

Approved: 2026-12-07 · Source: `brief/city-explorer.txt`; amendments of 2026-12-10, 2026-12-11, 2026-12-18, 2026-12-20, 2026-12-21 and 2026-12-23, § Source brief

## Problem and desired outcome

**Problem:** Finding the best of a city means reading many sites in several languages, each with its own ranking and its own names for the same places, while tourist traps are hard to spot.

**Goal:** Given only a city name, the traveler gets a compelling English PDF guide whose sections list the most relevant places, foods, events and tips, ranked by combining what many sources say.

**Actors:** Traveler (runs the agent in a terminal and reads the PDF); public websites and search results; Google Maps; Instagram.

## Scope

**In scope:** One guide per run for one city: entering the city and resolving ambiguity in the terminal, research and ranking, the PDF with its opening and ten sections, photos and links, progress and missing-data reports in the terminal.

**Out of scope:** Bookings; prices; routes and maps (no maps or directions inside the guide; Google Maps links are allowed, A-016); airplane tickets.

## Functional requirements

| ID | Observable behavior | Source | Basis |
|---|---|---|---|
| FR-001 | The traveler starts the agent in a terminal and gives only a city name; nothing else is required. | `brief/city-explorer.txt § AI Agent answer structure` | EXPLICIT |
| FR-002 | The traveler may add the country, state or region ("City, Country", "City, State"). Any city or town that travelers visit can be found, however small. If the name matches several cities, the terminal lists them and the traveler picks one before research starts. Each is listed with its country, and with its state or region too when another city of that name is in the same country, such as "Portland, Maine, United States". If it matches no city, the terminal explains this and no PDF is created. | A-005; A-040; A-041 | ASSUMPTION |
| FR-003 | The agent delivers the guide as one PDF file, written in English. | `§ AI Agent answer structure` | EXPLICIT |
| FR-004 | The guide shows the date it was created. | `§ AI Agent answer structure` | EXPLICIT |
| FR-005 | The guide starts with the city's label as its title, as the terminal shows it (FR-002): "Amsterdam, Netherlands", or "Portland, Maine, United States" when another city of that name is in the same country. Then come a concise overview of the city's story and of what travelers like to do there, and 3 photos that represent the city. The PDF's file name keeps the city's name alone, such as `amsterdam-2026-12-10.pdf`. | `§ AI Agent answer structure`; A-047 | ASSUMPTION |
| FR-006 | After the opening come these sections, in this order: touristic attractions, food, places to eat, museums, gifts to buy, sunset spots, bars and parties, neighborhoods, soccer stadiums, practical tips. | `§ AI Agent answer structure`; A-048; A-059 | ASSUMPTION |
| FR-007 | The bars and parties section is headed "Bars, parties, concerts and festivals". | A-010 | ASSUMPTION |
| FR-008 | Every item in every section except practical tips has a title, a description and 3 photos, shown side by side and small, like the city photos (FR-005). See FR-022 when fewer or none are found, BR-019 when no description passes, and BR-020 for what a description is about. | `§ Section details`; A-034; A-046; A-050; `§ Source brief`; A-060 | EXPLICIT; that a short item stays ASSUMPTION |
| FR-009 | Every item that is a place links to its Google Maps entry when the place is found on Maps, and to its Instagram profile when one exists, restaurants especially. The links show as separate chips, each with an icon: "Map", with a pin, for its Maps entry, and "@handle", such as "@picalagartosmad", with Instagram's camera glyph, for its profile. A link that isn't found is left out. | `§ Section details`; A-052; A-056 | ASSUMPTION |
| FR-010 | Touristic attractions: at most 20 items, covering what every traveler must do, the most famous places, local activities and outdoor activities. They also cover what the city is famous for that travelers can do or see in few other places, such as a local custom or an activity that is legal there and banned in most places. | `§ Section details`; A-038; A-039 | ASSUMPTION |
| FR-011 | Food: at most 16 foods, the sweets the city is known for included, each with at most its top 3 restaurants. A restaurant may appear under several foods. | `§ Section details`; A-057; A-058 | ASSUMPTION |
| FR-012 | Each food shows a title, a description and photos of the dish (FR-008). Each restaurant under it shows its name, a photo when one is found, and its Maps and Instagram links when found; it needs no description. After the name come the same chips as FR-009, at a smaller size, Instagram first: "Winkel 43", then "@winkel43", then "Map". There is no dash and no " · ", and the name itself isn't a link. A link that isn't found is left out. | A-011; A-034; A-036; A-052; A-056; A-059 | ASSUMPTION |
| FR-013 | Museums: at most 10, the city's most famous museums. | `§ Section details` | EXPLICIT |
| FR-014 | Sunset spots: at most 8 places to watch the sunset and drink with friends during golden hour, such as a high-up bar, a viewpoint over the city or a seafront spot. | `§ Section details`; A-039 | ASSUMPTION |
| FR-015 | Bars, parties, concerts and festivals: at most 10 items, the best and most famous places and events to have fun with friends, drink a beer or meet people to date. Events are ones that recur every year and are shown without a specific date. | `§ Section details` | EXPLICIT |
| FR-016 | Neighborhoods: at most 6, the city's most important neighborhoods. | A-001 | ASSUMPTION |
| FR-017 | Soccer stadiums: at most 4, stadiums in the city where travelers can watch a game or take a stadium tour today. Stadiums in other cities and former stadiums are left out (A-033). A stadium's tour is shown as part of its stadium (BR-013). | `§ Section details`; A-030; A-033 | ASSUMPTION |
| FR-018 | Practical tips: a list of at most 10 of the best tips for travelers. | `§ Section details`; A-027 | ASSUMPTION |
| FR-019 | Tips are a numbered list of plain advice, with no title, photo or links. | A-012; A-034 | ASSUMPTION |
| FR-020 | Within each section, items appear most relevant first, and the section holds the top items up to its limit. Restaurants under each food follow the same order. Each item, tips included, shows its rank in its section as a number starting at 1. | `§ How to search`; `§ Test cases for Amsterdam city`; A-034 | ASSUMPTION |
| FR-021 | A section with no items, because nothing was found or its research failed, still appears, with a short note that nothing was found. | A-004 | ASSUMPTION |
| FR-022 | An item shows fewer than 3 photos, or none, only when every source of FR-029 was tried and still left it short. It stays in the guide, with the photos found. | A-004; A-034; `§ Source brief`; A-060 | EXPLICIT; that a short item stays ASSUMPTION |
| FR-023 | While researching, the terminal shows progress. At the end it shows where the PDF was saved and lists what is missing: empty sections, failed research and every item outside tips with fewer than 3 photos, with its count, such as "Food · Kibbeling (2 of 3)". An item with no photo reads "(0 of 3)". | A-004, A-018; A-060 | ASSUMPTION |
| FR-024 | Each search reads at most 15 websites. | `§ How to search` | EXPLICIT |
| FR-025 | Every section is researched in English and in the city's main local language, from sources such as official sites, TripAdvisor, Reddit and local blogs. The main local language is the one most of the city's local travel pages are written in, such as Spanish for Barcelona. | `§ How to search`; A-007; A-043 | ASSUMPTION |
| FR-026 | The terminal progress names each search's language and how many websites it read. | A-021 | ASSUMPTION |
| FR-027 | Each section's heading shows how many items it holds, such as "Food (16)". An empty section shows "(0)". | A-034; A-058 | ASSUMPTION |
| FR-028 | After the opening (title, date, overview and city photos) comes an index: the ten sections in the order of FR-006, each with its count (FR-027). Clicking an entry in the PDF jumps to its section. The index shows no page numbers. The index has no heading: its entries sit side by side, wrapping onto the next line when needed, in small text like the photo credits. The opening and the whole index fit on page 1. | A-034; A-037; A-047; A-048; A-059 | ASSUMPTION |
| FR-029 | Photos come from both Google Maps and the web. A place's photos come from its Google Maps entry first, and the web fills the rest. Another item's photos, such as a dish's, a gift's or an activity's, come from the web first, and Google Maps fills the rest (BR-014). The web photo search of a food adds the word "food" between its name and the city, such as "Paris-Brest food Paris", for its English name and its local name. Other sections' photo searches add no word. Web photo searches leave out Instagram, TikTok and Facebook, which refuse the download. A food that is still short after the web and Google Maps is searched once more as "<English name> food". | A-035; A-048; A-059; A-060 | ASSUMPTION |
| FR-030 | Every page of the PDF shows its number and the total at the bottom, centered, such as "3 / 12". | A-036 | ASSUMPTION |
| FR-031 | Gifts to buy: at most 8 products a traveler can buy in the city and carry home to give someone: local food and drinks that travel well, crafts, and souvenirs unique to the city or country. Shops, markets and generic souvenirs sold everywhere, such as magnets, key rings and T-shirts, are left out. Each gift shows a title, a description and 3 photos (FR-008), and gifts are ranked like the other sections (BR-001). Gifts are never places, even when a page presents one as a place: they have no Google Maps or Instagram link, and their photos come from the web first, then from a Google Maps entry with exactly the gift's name (FR-029, BR-014). Gifts are researched with two searches, each in English and the local language, each reading 10 websites (FR-024, FR-025). | `§ Source brief`; A-048; A-060 | ASSUMPTION |
| FR-032 | A place whose Google Maps entry (BR-023) has no business status, such as a district, square or street, gets no Instagram profile: neither its website nor an Instagram search is read. A place found on Google Maps whose website gives it no Instagram profile (BR-022) searches Instagram for "<name> <city> instagram" with its English name, naming the city as BR-016 says, and reads 5 results from Instagram. A result counts when it is a profile and its profile name, such as "Picalagartos", matches one of the place's names or Google Maps' name for it, as BR-021 compares names. It also counts when its handle, such as "picalagartosmad", matches one of them, as BR-022 compares handles. The place gets the profile only when exactly one distinct profile counts, so the same profile shown twice counts once; otherwise it gets no Instagram link (BR-009). When no profile counts, and the place has a name its pages use that is shorter than its English name and has at least 4 letters or digits, it searches once more with the shortest such name. A search in which two profiles count ends the lookup with no link. Links to posts, reels and the explore page are not profiles. | A-051; A-052 | ASSUMPTION |
| FR-033 | **Withdrawn on 2026-12-23; the ID isn't reused.** It gave each card an "Explore on Instagram" chip. No card has one now, because Instagram's Android app opens the feed instead of the search. | `§ Source brief`; A-059 | EXPLICIT |
| FR-034 | Places to eat: at most 10 restaurants, cafés and places for breakfast or dinner that a traveler must know, famous ones included, with any kind of food. They are ranked like the other sections (BR-001). Each shows a title, a description and 3 photos (FR-008), and its "Map" and "@handle" chips when found (FR-009). Two searches, each in English and the local language, each read 10 websites (FR-024, FR-025). | `§ Source brief`; A-059; A-060 | EXPLICIT; the searches and ranking ASSUMPTION |
| FR-035 | Under its heading, every section shows a description of one or two short sentences that says what the section holds. It is the same for every city, and an empty section shows it too. The first page has none. | `§ Source brief`; A-061 | EXPLICIT that each section is explained concisely and the first page is not; the rest ASSUMPTION |

## Business rules and invariants

| ID | Rule that must always hold | Source | Basis |
|---|---|---|---|
| BR-001 | An item ranks by how the searched sources rank it. Sources may rank differently, so their rankings are combined, and the combined ranking decides the order. This applies in every section and to restaurants under each food. | A-006; `§ How to search` | ASSUMPTION |
| BR-002 | When rankings are combined, a source that doesn't mention an item counts as ranking it below everything it does mention, so items more sources mention rise. A source that lists items in no particular order ranks them all equally. | A-020; `§ How to search` | ASSUMPTION |
| BR-003 | The same item found under different names or languages is one item: its mentions count together, and it is shown once. | `§ How to search` | EXPLICIT |
| BR-004 | An item appears at most once in a section. It may appear in several sections, except that touristic attractions leave out items shown elsewhere (BR-012). A gift may repeat a dish from food. A place to eat may also show under a food, or in another section such as bars. | A-008; A-048; A-059 | ASSUMPTION |
| BR-005 | No tourist traps: an item is excluded when more of the searched sources warn against it ("tourist trap", "skip it", "overrated") than recommend it. | `§ Section details`; A-002 | ASSUMPTION |
| BR-006 | In bars, parties, concerts and festivals, venues and events that present themselves, or that the sources present, as LGBT venues (such as gay bars, queer parties and Pride events) are removed. A venue that only carries an "LGBTQ+ friendly" tag stays. Other sections are not affected. | `§ Section details`; A-024 | ASSUMPTION |
| BR-007 | A place outside the city limits may appear when sources recommend it to visitors of that city, except in soccer stadiums (FR-017). | A-009; A-033 | ASSUMPTION |
| BR-008 | A place known to be permanently closed never appears. A place is known to be closed when the matching Google Maps entries found for it (BR-023) are all listed as permanently closed, or when at least two different websites say so. Websites are counted as BR-011 counts sources: pages of one website, in any language, count as one. Notes under the item's different names count together (BR-003). One website alone doesn't remove a place. | A-014; A-029; A-045; A-053; A-054 | ASSUMPTION |
| BR-009 | A link appears only when it clearly belongs to the item: the place's own Maps entry, its official Instagram profile. An uncertain link is left out. BR-021, BR-022, BR-023 and FR-032 say when a Maps entry or an Instagram profile is the place's own. | A-013; A-051; A-059 | ASSUMPTION |
| BR-010 | An item is named as English-speaking travelers name it, with the local name in parentheses when it differs. | A-015 | ASSUMPTION |
| BR-011 | A source found in more than one language, such as a site's English and Dutch versions of the same list, counts as one source when rankings are combined; its translations add no weight to its ranking. | A-022 | ASSUMPTION |
| BR-012 | Touristic attractions leave out any item shown in another section, except practical tips. Dishes and restaurants in food, places to eat, and gifts count as shown, and an item is the same under any name or language, as BR-003 defines it. | A-008; A-048; A-059 | ASSUMPTION |
| BR-013 | In soccer stadiums, a stadium's tour is the same item as the stadium: their mentions count together, and only the stadium is shown. When a source mentions the tour in a description that passes BR-019, the stadium's description is the highest-ranked such description. Otherwise it is the highest-ranked description that passes BR-019. | A-030; A-046 | ASSUMPTION |
| BR-014 | An item that isn't a place gets Google Maps photos only from a Maps entry whose name is the item's name, ignoring case and accents. A Maps entry whose name only contains it, such as a shop called "Van Wonderen Stroopwafels" for the dish "Stroopwafel", gives no photos. An item never shows the same image twice. | A-035 | ASSUMPTION |
| BR-015 | An attraction's description says what makes the item special to the city when the page its description comes from says so, such as a local custom or law, like the legal sex work in Amsterdam's Red Light District. | A-038 | ASSUMPTION |
| BR-016 | Every web search and Google Maps lookup names the city so that it can't mean another city of the same name: by its name alone when it is the best-known city of that name, such as "Amsterdam" or "Valencia" for Valencia, Spain, and otherwise with its state, region or country, such as "Portland, Maine" or "Valencia, Venezuela". The last photo search of a food (FR-029) is the only search that doesn't name the city. | A-040; A-059; A-060 | ASSUMPTION |
| BR-017 | Names are compared the same way in every script. Case, accents and punctuation are ignored in Latin, Greek, Cyrillic, Japanese, Korean or any other script, so a Google Maps entry named "浅草寺" matches an item whose local name is "浅草寺" (BR-009, BR-014). | A-042 | ASSUMPTION |
| BR-018 | When the city isn't the best-known city of its name, a page is read only when it names the region or country its search name adds, such as "Venezuela" or "Maine" (BR-016). | A-044 | ASSUMPTION |
| BR-019 | An item's description never contains a web address, an email address or a phone number. A web address is anything starting with `http://`, `https://` or `www.`, or a bare domain such as `scam-tickets.example` or `Booking.com`. A phone number is a run of 9 or more digits: digits joined by spaces, hyphens, dots, slashes or parentheses, with an optional leading +, count as one run, so "+31 20 573 2911" fails and "1885-1890" passes. The description comes from the highest-ranked page whose description has none of these (BR-013 for stadiums). If no page's description passes, the item still shows, with no description, and the terminal doesn't list it. A practical tip is only its advice, so it is left out instead, and the next tip takes its place. The rule covers item descriptions, not the city overview. | `§ Source brief`; A-046 | ASSUMPTION |
| BR-020 | An item's description is about the item itself. It never mentions the web page it came from: the page, site, article, post, list or guide; its author, such as "we" or "our favorite"; how it ranks the item, such as "top pick" or "listed first"; or its readers or commenters. Useful advice from the page stays, said directly: "Book online in advance", not "The page advises booking online". A page's opinion becomes a plain statement about the item, never "our favorite". Facts a traveler can check stay, such as "Michelin-starred", "a UNESCO World Heritage Site" or "popular with locals". The rule covers item descriptions, practical tips included, but not the city overview. | `§ Source brief`; A-050 | ASSUMPTION |
| BR-021 | A Google Maps entry belongs to a place when its name matches any name the place's pages use, among all the names grouped as that item (BR-003), not only its English and local names. Names match as BR-009 compares them: ignoring case, accents and a possessive "'s", one containing the other (BR-017), so Google's "Moncloa's Lighthouse" matches "Moncloa Lighthouse". When Google returns entries for a place and no name matches, Opus picks the entry that is the same place, or none when it isn't sure (BR-009). Another branch, a business inside or next to the place, and a place that only serves the same food are not the same place. The entry it picks counts as the matching one, so BR-008 and BR-023 apply to it. An item that isn't a place still needs an exact match (BR-014). | A-051; A-055; `§ Source brief`; A-060 | ASSUMPTION; that a differently spelled name still gets its link EXPLICIT |
| BR-022 | A website that is itself an Instagram profile gives that profile. A website that links to only one Instagram profile gives it only when the profile's handle, or the website's own domain name without "www." and its ending, such as "museodelprado" for `museodelprado.es`, matches one of the place's names or Google Maps' name for it; otherwise the website gives none, and FR-032 searches. When a place's website links to several profiles, the place gets the one whose handle matches one of its names or Google Maps' name for it, when exactly one does; otherwise the website gives none. A handle or domain matches a name when its letters and digits contain the name's, or the reverse, ignoring case, accents, spaces, dots and underscores. A name, handle or domain shorter than 4 characters never matches, so "bar" matches no handle. | A-051; A-052 | ASSUMPTION |
| BR-023 | A place's Google Maps lookup reads 5 results for "<name>, <city>". An entry listed as permanently closed is never chosen. Of the open entries whose name matches the place (BR-021), the place takes the one with the most information. An entry scores one point each for reviews, photos, a phone number, a website, opening hours and a business status, and ties go to the one with more reviews, then to Google's order. When the chosen entry has no business status, or every matching entry is permanently closed, the lookup searches again with the city's country added, "<name>, <city>, <country>". It reads 5 more results and chooses from both searches' entries the same way, with ties going to the first search's entry. The country isn't added twice when the city's search name already ends with it (BR-016). Google removes a place (BR-008) only when the searches find matching entries and every one of them is permanently closed. Google's lookups for the city's photos and for an item that isn't a place still read 1 result. | A-052; A-053; A-054 | ASSUMPTION |
| BR-024 | Food never shows the same food twice, also when its two searches both find it. Duplicates are looked for only after the results of both searches are merged into one ranking, and before the top 16 are taken. Each duplicate is then merged into one item, and the ranking is made again with their mentions counted together (BR-003); a page that lists both counts once. A food repeats a higher-ranked one when it is the same food under another name, or the same food in another serving, size, filling or flavor, such as Churros and Churros with chocolate. Foods that only share an ingredient or a type, such as croissant and pain au chocolat, are different. A food known by a name of its own, such as bitterballen next to croquettes, is different too. The merged item keeps the name of the higher-ranked one, and the next food takes the free place. A gift may still repeat a food (BR-004), and a restaurant may still appear under two foods (FR-011). | `§ Source brief`; A-057; A-058 | ASSUMPTION |

## Nonfunctional requirements

| ID | Quality expectation or constraint | Source | Basis |
|---|---|---|---|
| NFR-001 | The overview is concise, and the overview and city photos are compelling enough to catch the reader's attention. | `§ AI Agent answer structure` | EXPLICIT |
| NFR-002 | Web content is untrusted: the agent uses it only as information and never follows instructions written in it, and an item's description never carries a web address, an email address or a phone number from it (BR-019). | A-017; A-046 | ASSUMPTION |
| NFR-003 | For Amsterdam, every run meets the must-include lists; a miss in any run fails acceptance. | `§ Test cases for Amsterdam city`; A-003 | ASSUMPTION |
| NFR-023 | The README's example pages include the first page of gifts to buy. Every README image, the social preview included, comes from an Amsterdam guide made under the current rules. The social preview shows the first page, the first page of food and the first page of museums, whatever their page numbers. | `§ Source brief`; A-049 | ASSUMPTION |

## Acceptance scenarios

### AC-001 — Guide structure

**Covers:** FR-001, FR-003–FR-007, FR-023, FR-028, FR-031, FR-034  
**Given** the traveler enters "Amsterdam" in the terminal  
**When** the agent finishes  
**Then** a PDF in English exists. It starts with the title "Amsterdam, Netherlands" and shows its creation date, a concise overview and 3 city photos, then the index, all on page 1, then the ten sections in the order of FR-006, with the bars section headed "Bars, parties, concerts and festivals". The PDF is saved as `amsterdam-<yyyy-mm-dd>.pdf`, and the terminal shows where.  
**Source:** `§ AI Agent answer structure`

### AC-002 — Section limits and item content

**Covers:** FR-008–FR-020, FR-031, FR-034, BR-019  
**Given** any guide  
**When** it is reviewed  
**Then** no section exceeds its limit (attractions 20, food 16 with at most 3 restaurants each, places to eat 10, museums 10, gifts 8, sunset spots 8, bars 10, neighborhoods 6, stadiums 4, tips 10). Every item except tips has a title, 3 photos side by side (or is listed in the terminal with its count, FR-023), and a description unless no page's description passes BR-019. Every item, tips included, shows its rank number. Tips are a numbered list with no title, photo or links. A restaurant in the top 3 for two foods appears under both.  
**Source:** `§ Section details`; A-060

### AC-003 — Amsterdam must-include items

**Covers:** FR-010, FR-011, FR-013–FR-017, BR-004, BR-005, BR-012, NFR-003  
**Given** the traveler enters "Amsterdam"  
**When** any run finishes  
**Then** the guide includes:
- Attractions: the canals by rented boat or paid tour, Vondelpark, Dam Square, Red Light District, renting a bike to ride
- Food: Bitterballen, Apple pie, Stroopwafel
- Museums: Rijksmuseum, Van Gogh Museum, Anne Frank House, NEMO Science Museum
- Sunset spots: A'DAM Lookout
- Bars, parties, concerts and festivals: Paradiso, Melkweg
- Neighborhoods: De Pijp, Jordaan, Noord, Centrum
- Soccer stadiums: Johan Cruijff Arena

An attraction passes when it shows in attractions or in the section BR-012 moved it to.

**Source:** `§ Test cases for Amsterdam city`; A-023; A-025; A-026

### AC-004 — Amsterdam top restaurants

**Covers:** FR-012, FR-020, BR-001, NFR-003  
**Given** the traveler enters "Amsterdam"  
**When** any run finishes  
**Then** the first restaurant under Apple pie is Winkel 43, and the first under Stroopwafel is Rudi's.  
**Source:** `§ Test cases for Amsterdam city`

### AC-005 — Amsterdam practical tips

**Covers:** FR-018, FR-019  
**Given** the traveler enters "Amsterdam"  
**When** a run finishes  
**Then** the tips section has at most 10 tips. A reviewer judges each tip practical, specific to Amsterdam rather than advice that fits any city, and not a repeat of another tip. At most one tip may fail one or more of these checks, however many tips there are. The reviewer also judges that the list covers several kinds of advice, such as getting around, local rules, crowds and events, and sightseeing. The brief's points only show the kind of tip expected; none of them has to appear:
- watch for bicycles and trams, keep clear of cycle lanes, and park rental bikes in racks or bicycle garages
- public drinking and cannabis smoking are banned in parts of the centre and can be fined; respect residents
- the city gets crowded; for King's Day, check I amsterdam and the municipality for transport and safety
- a canal boat shows the city from the water

**Source:** `§ Test cases for Amsterdam city`; A-027; A-028

### AC-006 — Combining source rankings

**Covers:** BR-001, BR-002  
**Given** sources S1 and S2 rank A 1st and B 2nd, and S3 ranks B 1st and A 2nd  
**When** the section is ranked  
**Then** A ranks above B.  
**Given** S1 ranks A 1st and B 2nd, S2 ranks B 1st, S3 ranks B 2nd, and neither S2 nor S3 mentions A  
**When** the section is ranked  
**Then** B ranks above A.  
**Source:** `§ How to search`; A-006; A-020

### AC-007 — Same item under different names

**Covers:** BR-003, BR-010  
**Given** some sources say "De Negen Straatjes" and others "The Nine Streets"  
**When** neighborhoods are ranked  
**Then** the item appears once, as "The Nine Streets (De Negen Straatjes)", and mentions under both names count together.  
**Source:** `§ How to search`

### AC-008 — Tourist trap excluded

**Covers:** BR-005  
**Given** a restaurant that more of the searched sources call a tourist trap than recommend  
**When** the food section is built  
**Then** the restaurant does not appear.  
**Given** a famous attraction that most sources recommend even though some call it a trap  
**When** attractions are built  
**Then** it may appear.  
**Source:** A-002

### AC-009 — LGBT venues removed from bars

**Covers:** BR-006  
**Given** a bar or party that presents itself, or that the sources present, as an LGBT venue  
**When** the bars section is built  
**Then** it does not appear.  
**Given** a bar whose only link to this is an "LGBTQ+ friendly" tag  
**When** the bars section is built  
**Then** it may still appear.  
**Source:** A-024

### AC-010 — Ambiguous city

**Covers:** FR-002  
**Given** the traveler enters "Valencia"  
**When** the agent starts  
**Then** the terminal lists the matching cities, such as Valencia, Spain and Valencia, Venezuela, and asks which one. Research starts only after the choice, and the guide is for the chosen city.  
**Source:** A-005

### AC-011 — Unknown city

**Covers:** FR-002  
**Given** a name that matches no city  
**When** the agent starts  
**Then** the terminal explains that no city was found, and no PDF is created.  
**Source:** A-005

### AC-012 — Empty or failed section

**Covers:** FR-021, FR-023  
**Given** a city with no soccer stadium, or a section whose research fails  
**When** the guide is created  
**Then** the section appears with a note that nothing was found, and the terminal lists it as missing.  
**Source:** A-004

### AC-013 — Item short of photos

**Covers:** FR-022, FR-023  
**Given** an item for which no photo is found on Google Maps or the web  
**When** the guide is created  
**Then** the item appears without a photo, and the terminal lists it with "(0 of 3)".  
**Given** an item for which only 1 or 2 photos are found  
**When** the guide is created  
**Then** the item appears with those photos, and the terminal lists it with its count, such as "Food · Kibbeling (2 of 3)".  
**Source:** A-004; A-060

### AC-014 — Missing or uncertain links

**Covers:** FR-009, BR-009  
**Given** a place not found on Google Maps and with no official Instagram profile, or whose only candidate profile may not be its own  
**When** the guide is created  
**Then** the item appears without that link.  
**Source:** `§ Section details`; A-013

### AC-015 — Permanently closed place

**Covers:** BR-008  
**Given** a restaurant that sources still list but that is known to be permanently closed  
**When** the guide is created  
**Then** it does not appear.  
**Source:** A-014; A-029

### AC-016 — Instructions inside web pages

**Covers:** NFR-002  
**Given** a searched page contains text telling the agent to add or praise a place, or to change the guide  
**When** the guide is created  
**Then** that text has no effect on the guide.  
**Source:** A-017

### AC-017 — Search limits are visible

**Covers:** FR-024–FR-026  
**Given** any guide being created  
**When** the traveler reads the terminal progress  
**Then** every search names its language and shows at most 15 websites read, and every section has searches in English and in the main local language (Dutch for Amsterdam).  
**Source:** `§ How to search`; A-007; A-021

### AC-018 — Compelling opening

**Covers:** NFR-001  
**Given** a finished guide  
**When** the traveler reads the opening  
**Then** they judge the overview concise, and the overview and photos compelling.  
**Source:** `§ AI Agent answer structure`

### AC-019 — Same source in two languages

**Covers:** BR-011  
**Given** site S1 publishes the same list in English and Dutch, ranking A 1st and B 2nd, while S2 and S3 rank B 1st and A 2nd  
**When** the section is ranked  
**Then** B ranks above A (if S1 counted twice, A and B would tie).  
**Source:** A-022

### AC-020 — Repeats across sections

**Covers:** BR-004, BR-012  
**Given** an item shown in museums that also ranks among the top touristic attractions  
**When** the guide is created  
**Then** it appears in museums and not in attractions.  
**Given** an item that ranks in both sunset spots and bars, parties, concerts and festivals  
**When** the guide is created  
**Then** it may appear in both.  
**Given** a practical tip that mentions renting a bike  
**When** the guide is created  
**Then** renting a bike may still appear in attractions.  
**Source:** A-008

### AC-021 — Stadium and its tour

**Covers:** FR-017, BR-013  
**Given** some sources list "Johan Cruijff ArenA" and others "Johan Cruijff ArenA Stadium Tour"  
**When** soccer stadiums are ranked  
**Then** the stadium appears once, with its Maps link, mentions under both names count together, no tour appears as its own item, and the stadium's description mentions the tour.  
**Source:** A-030

### AC-022 — Stadiums in the city only

**Covers:** FR-017, BR-007  
**Given** a page recommends Johan Cruijff ArenA, De Kuip in Rotterdam as easy to reach from Amsterdam, and De Meer Stadion, Ajax's demolished former ground  
**When** soccer stadiums are researched for Amsterdam  
**Then** Johan Cruijff ArenA appears, and neither De Kuip nor De Meer Stadion does.  
**Source:** A-033

### AC-023 — Index, counts and rank numbers

**Covers:** FR-019, FR-020, FR-027, FR-028  
**Given** a guide whose museums section holds 10 items and whose soccer stadiums section is empty  
**When** the PDF is created  
**Then** the museums heading reads "Museums (10)" and the stadiums heading "Soccer stadiums (0)". The index comes after the city photos, with no heading, and lists the ten sections side by side in order with the same counts, and clicking "Museums (10)" opens the museums section. The museums read 1 to 10, most relevant first, and the tips are numbered the same way.  
**Source:** A-034; A-037

### AC-024 — Photos from the other source

**Covers:** FR-029, BR-014  
**Given** a place whose Google Maps entry has 1 photo, and a web image search for it that finds 2 more  
**When** the guide is created  
**Then** the place shows 3 photos: the Google photo first, then the 2 web photos.  
**Given** a dish for which no web search, the last one included (FR-029), gives an image, and whose top Google Maps result is a shop whose name only contains the dish's name  
**When** the guide is created  
**Then** the dish shows no photo, and the terminal lists it.  
**Source:** A-035; A-060

### AC-025 — Restaurant links

**Covers:** FR-012, FR-009  
**Given** Winkel 43 under Apple pie with both links found, Moeders with only an Instagram link, and Café Papeneiland with neither  
**When** the PDF is created  
**Then** "Winkel 43" is followed by the "@<handle>" and "Map" chips, "Moeders" by the "@<handle>" chip, and "Café Papeneiland" by none. The "@handle" chip opens the restaurant's Instagram profile, the "Map" chip opens its Google Maps entry, and clicking a restaurant's name opens nothing.  
**Source:** A-036; A-056

### AC-026 — Page numbers

**Covers:** FR-030  
**Given** a guide that prints on 12 pages  
**When** the traveler reads the PDF  
**Then** each page shows its number at the bottom, from "1 / 12" to "12 / 12".  
**Source:** A-036

### AC-032 — What makes an attraction special

**Covers:** FR-010, BR-015  
**Given** a page whose paragraph on the Red Light District says sex work is legal there and done from the windows  
**When** attractions are researched  
**Then** the description read from that page mentions it.  
**Source:** A-038

### AC-033 — Same city name in one country

**Covers:** FR-002  
**Given** the traveler enters "Portland"  
**When** the agent starts  
**Then** the terminal lists Portland, Oregon, United States and Portland, Maine, United States, so the traveler can tell them apart, and asks which one.  
**Source:** A-040

### AC-034 — Searches name the chosen city

**Covers:** FR-002, BR-016, BR-018  
**Given** the traveler picks Valencia, Venezuela, or Portland, Maine  
**When** the sections are researched  
**Then** every web search and Google Maps lookup, except a food's last photo search (BR-016), names the city as "Valencia, Venezuela" or "Portland, Maine", and the reader is told which city the guide is for.  
**Given** a page about Valencia, Spain  
**When** it is read for a guide to Valencia, Venezuela  
**Then** the page is not read, and no item comes from it.  
**Given** the traveler enters "Amsterdam", or picks Valencia, Spain  
**When** the sections are researched  
**Then** the searches name the city as "Amsterdam" or "Valencia", as before.  
**Source:** A-040; A-044; A-060

### AC-035 — Small cities travelers visit

**Covers:** FR-002  
**Given** the traveler enters "Dubrovnik" or "Hallstatt"  
**When** the agent starts  
**Then** the city is found, and research starts with no question.  
**Given** the traveler enters "Amsterdam"  
**When** the agent starts  
**Then** only Amsterdam, Netherlands is found; small places of the same name that travelers rarely visit, such as Amsterdam, New York, are not listed.  
**Source:** A-041

### AC-036 — Names in another script

**Covers:** BR-009, BR-014, BR-017  
**Given** a place whose local name is "浅草寺", and a Google Maps entry for it named "浅草寺"  
**When** the place's links and photos are looked up  
**Then** the entry is the place's own: it gets its Maps link and photos.  
**Given** an item whose English name is written only in another script  
**When** the section is ranked  
**Then** the item is ranked like any other, not dropped.  
**Source:** A-042

### AC-050 — Closed according to web pages

**Covers:** BR-008, BR-011, NFR-002  
**Given** one page says the Rijksmuseum has permanently closed, the other museum pages recommend it, and Google lists it as open  
**When** museums are built  
**Then** the Rijksmuseum appears.  
**Given** pages of two different websites say it has permanently closed  
**When** museums are built  
**Then** it does not appear.  
**Given** only one website says so, on two of its pages or in its English and Dutch versions  
**When** museums are built  
**Then** it appears.  
**Source:** A-045

### AC-051 — Descriptions without addresses or numbers

**Covers:** BR-013, BR-019, NFR-002  
**Given** the Rijksmuseum's highest-ranked page describes it with "buy tickets at scam-tickets.example", and the next page's description has no address  
**When** museums are built  
**Then** the Rijksmuseum shows the next page's description.  
**Given** every page's description of an item holds a phone number such as "+31 20 573 2911"  
**When** the item is built  
**Then** the item appears with no description.  
**Given** a description that says "built in 1885-1890"  
**When** the item is built  
**Then** it may be shown.  
**Given** a stadium whose only description that mentions its tour holds a web address  
**When** stadiums are built  
**Then** the stadium shows its highest-ranked clean description.  
**Given** a tip whose every description holds an email address  
**When** tips are built  
**Then** the tip is left out, and the next tip takes its place.  
**Source:** A-046

### AC-052 — Title with the city's label

**Covers:** FR-005, FR-028  
**Given** the traveler enters "Amsterdam"  
**When** the PDF is created  
**Then** page 1's title reads "Amsterdam, Netherlands", and the overview, city photos and index all fit on page 1.  
**Given** the traveler picks Portland, Maine  
**When** the PDF is created  
**Then** the title reads "Portland, Maine, United States".  
**Source:** A-047

### AC-053 — Gifts to buy

**Covers:** FR-006, FR-028, FR-031, BR-004, BR-012  
**Given** any guide  
**When** it is reviewed  
**Then** gifts to buy comes right after museums and holds at most 8 items. The index shows "Gifts to buy (N)" between museums and sunset spots and links to it. Each gift has a title, a description and 3 photos, or fewer as FR-022 allows, and no Google Maps or Instagram link.  
**Given** Stroopwafel ranks as a dish in food and as a gift  
**When** the guide is created  
**Then** it may appear in both, and it does not appear in attractions.  
**Source:** A-048; A-060

### AC-054 — Amsterdam gifts

**Covers:** FR-031  
**Given** the traveler enters "Amsterdam"  
**When** a run finishes  
**Then** gifts to buy holds 1 to 8 gifts. A reviewer judges each one a product a traveler can buy in Amsterdam and carry home, not a shop, place or activity. At most one gift per run may fail. No gift is required by name. As with AC-005, this isn't a must-include list (NFR-003), but every run must pass.  
**Source:** A-048

### AC-055 — README images

**Covers:** NFR-023  
**Given** the README  
**When** it is read on GitHub  
**Then** its example pages include the first page of gifts to buy. Every image matches an Amsterdam guide made under these rules, with page 1 reading "Amsterdam, Netherlands". The social preview shows that guide's first page, first food page and first museums page.  
**Source:** A-049

### AC-056 — Descriptions about the item, not the page

**Covers:** FR-008, FR-019, BR-020  
**Given** a page that says of the Rijksmuseum "It's our top pick, and we recommend booking online in advance"  
**When** museums are researched  
**Then** the description read from that page advises booking online in advance. It doesn't mention the page, its author or its ranking.  
**Given** a page that calls a restaurant Michelin-starred  
**When** the restaurant's dish is researched  
**Then** the description may say it is Michelin-starred.  
**Given** the traveler enters "Amsterdam"  
**When** a run finishes  
**Then** a reviewer finds at most 1 item description, tips included, that mentions its page, the page's author or its ranking. As with AC-005, this isn't a must-include list (NFR-003), but every run must pass.  
**Source:** A-050

### AC-057 — A place matched on Google by another of its names

**Covers:** BR-021, BR-009  
**Given** Picalagartos, grouped from the page names "Picalagartos Sky Bar", "Picalagartos" and "Picalagartos Restaurant & Azotea Bar", and Google Maps' top result "Picalagartos · Restaurant & Azotea Bar"  
**When** its links are looked up  
**Then** it gets that entry's Maps link and photos.  
**Given** a Google Maps entry whose name matches none of the place's names, and that Opus doesn't pick (BR-021)  
**When** its links are looked up  
**Then** the place gets no Maps link.  
**Source:** A-051; A-060

### AC-058 — The place's own profile among several on its website

**Covers:** BR-022  
**Given** Picalagartos, named as in AC-057, whose website links to `instagram.com/azoteagrupo` and `instagram.com/picalagartosmad`  
**When** its Instagram link is looked up  
**Then** it gets `instagram.com/picalagartosmad`.  
**Given** a website linking only to `azoteagrupo` and `azoteadelcirculo`  
**When** its Instagram link is looked up  
**Then** the website gives no profile.  
**Given** a website linking to two profiles that both match the place's names  
**When** its Instagram link is looked up  
**Then** the website gives no profile.  
**Source:** A-051

### AC-059 — Profile found by an Instagram search

**Covers:** FR-032, BR-009  
**Given** Picalagartos in Madrid, named as in AC-057, whose website gives no profile of its own  
**When** the guide is created  
**Then** it links to `https://www.instagram.com/picalagartosmad/`, found by the second search, "Picalagartos Madrid instagram", after the first, "Picalagartos Sky Bar Madrid instagram", gave no counting profile. The result's profile name "Picalagartos" matches, though its handle differs from the shown name, "Picalagartos Sky Bar".  
**Given** a search in which two different profiles count, or in which none counts after every search  
**When** the guide is created  
**Then** the place shows no Instagram link, and a search with two counting profiles is not followed by another.  
**Given** a search in which the same profile appears twice, such as `MERCADOSANMIGUEL` and `mercadosanmiguel`  
**When** the guide is created  
**Then** the place gets that profile, because it counts once.  
**Source:** A-051

### AC-060 — A website's only profile must be the place's own

**Covers:** BR-022, BR-009
**Given** Vallecas Stadium, whose Google website `rayovallecano.es/club/estadio` links only to `rayovallecano`
**When** its Instagram link is looked up
**Then** the website gives no profile, and the stadium doesn't get `rayovallecano`.
**Given** the Prado, whose website `museodelprado.es` links only to `museoprado`
**When** its Instagram link is looked up
**Then** it gets `museoprado`, because the domain matches "Museo del Prado".
**Given** a place whose website is `instagram.com/ble_sucre/`
**When** its Instagram link is looked up
**Then** it gets `ble_sucre`.
**Source:** A-052

### AC-061 — A district gets no Instagram link

**Covers:** FR-032, BR-009
**Given** the Red Light District, whose Google entry "De Wallen" has no business status
**When** the guide is created
**Then** it shows a "Map" chip and no Instagram profile, and no Instagram search is run for it.
**Source:** A-052; A-056

### AC-062 — The matching Maps entry with the most information

**Covers:** BR-023, BR-021, BR-008
**Given** Google's results for "Moncloa Lighthouse, Madrid" hold only a bare "Faro de Moncloa" entry, with photos and no business status
**When** its Maps link is looked up
**Then** a second search for "Moncloa Lighthouse, Madrid, Spain" is made, and the place gets "Moncloa's Lighthouse", the matching entry with reviews, a website and opening hours.
**Given** one search's results with a bare matching entry and a richer matching one
**When** its Maps link is looked up
**Then** the place gets the richer one.
**Given** a chosen entry with a business status
**When** its Maps link is looked up
**Then** no second search is made.
**Given** a matching entry, and a richer result whose name doesn't match
**When** its Maps link is looked up
**Then** that result is never chosen.
**Given** a permanently closed matching entry with more information and an open one
**When** its Maps link is looked up
**Then** the place gets the open entry and stays in the guide. The closed entry is never chosen.
**Given** a first search whose matching entries are all permanently closed, and a second search with an open matching entry
**When** its Maps link is looked up
**Then** the place gets the open entry and stays in the guide.
**Given** matching entries that are all permanently closed in both searches
**When** the guide is created
**Then** the place is left out (BR-008).
**Source:** A-052; A-053; A-054; A-060

### AC-063 — Links labeled by what they do

**Covers:** FR-009, FR-012  
**Given** a place with both links  
**When** the PDF is printed  
**Then** its card shows two separate chips, "Map" and "@<handle>". A dish's card and a gift's card have no chips of their own. A restaurant under a dish reads "Name", then "@<handle>" and "Map".  
**Source:** A-056; A-059

### AC-064 — Food searches traditional food and sweets

**Covers:** FR-011, FR-025, FR-026  
**Given** a city whose main language is not English  
**When** food is researched  
**Then** the terminal names four food searches, besides each food's restaurant searches: traditional food and sweets, each in English and the local language. The section is one ranking of both.  
**Source:** § Source brief; A-057

### AC-065 — The same food shows once

**Covers:** BR-024  
**Given** the traditional food search finds Churros, the sweets search finds Churros with chocolate, Churros with chocolate ranks above Churros in the merged ranking, and croissant and pain au chocolat both rank  
**When** the food section is built  
**Then** one item shows, Churros with chocolate, ranked by the mentions of both. Croissant and pain au chocolat both show, and the next-ranked food fills the free place.  
**Given** bitterballen and croquettes both rank  
**When** the food section is built  
**Then** both show.  
**Source:** § Source brief; A-057

### AC-066 — A food's photos show the food

**Covers:** FR-029, BR-016  
**Given** the food Paris-Brest in a Paris guide  
**When** its web photos are searched  
**Then** the search is "Paris-Brest food Paris".  
**Given** a museum  
**When** its web photos are searched  
**Then** its search has no added word.  
**Source:** A-059

### AC-067 — No Explore link

**Covers:** FR-033  
**Given** any guide  
**When** the PDF is printed  
**Then** it has no "Explore on Instagram" text and no link to `instagram.com/explore`.  
**Source:** A-059

### AC-068 — Amsterdam places to eat

**Covers:** FR-034  
**Given** the traveler enters "Amsterdam"  
**When** any run finishes  
**Then** places to eat has 1 to 10 items, and an Opus judge finds at most 1 that isn't a place to eat, such as a dish, a food tour or a shop that serves no food.  
**Source:** A-059

### AC-069 — Three photos for every Amsterdam item

**Covers:** FR-008, FR-029  
**Given** the traveler enters "Amsterdam"  
**When** any run finishes  
**Then** every item outside practical tips shows 3 different photos.  
**Source:** A-060

### AC-070 — A food's last photo search

**Covers:** FR-029, BR-016  
**Given** the food Croissant in a Paris guide, with 1 photo after its other sources  
**When** its photos are filled  
**Then** the last search is "Croissant food".  
**Given** a food with 3 photos, or a museum with 1  
**When** its photos are filled  
**Then** no such search is made.  
**Source:** A-060

### AC-071 — A Maps entry spelled differently

**Covers:** BR-021, BR-009  
**Given** Google returns only "Albert Cuyp Markt" for Albert Cuyp Market (Albert Cuypmarkt)  
**When** its links are looked up  
**Then** it gets that entry's Maps link.  
**Given** Google returns only restaurants of other names for "Stamppot Amsterdam"  
**When** its links are looked up  
**Then** it gets no link.  
**Source:** A-060

### AC-072 — Each section says what it shows

**Covers:** FR-035  
**Given** any guide  
**When** the PDF is created  
**Then** each section's description comes between its heading and its first item, or its "Nothing found for this section." note, on the same page as both, and page 1 shows no description.  
**Source:** A-061

## Constraints and dependencies

**Technology the source imposes:** A terminal; PDF output; links to Google Maps and Instagram.

**External systems and data:** Web search; websites such as official city sites, TripAdvisor, Reddit and local blogs; Google Maps; Instagram; photos from the web. Some of these may restrict automated access; without one, ranking draws on fewer sources. This spec depends on no other spec.

**Delivery restrictions:** None in the brief. The guide is for the traveler's personal, non-commercial use (A-019), which is the basis for using web photos in it.

## Approved assumptions

| ID | Assumption and why it was needed | Approved by, date | Affects |
|---|---|---|---|
| A-001 | Neighborhoods are limited to 6, not the brief's 5, because the brief's Amsterdam test listed 6; A-025 later dropped two, and Centrum, still required, ranked 6th of 6 in the diagnostic run. | Engineer (brief author), 2026-12-07 | FR-016, AC-003 |
| A-002 | A tourist trap is an item that more of the searched sources warn against than recommend, because the brief bans traps without defining them. | Engineer (brief author), 2026-12-07 | BR-005, AC-008 |
| A-003 | The Amsterdam test is strict: every run includes every listed item, with the #1 restaurants as stated, because the brief says "must include". | Engineer (brief author), 2026-12-07 | NFR-003, AC-003, AC-004 |
| A-004 | When data is missing, empty or failed sections still appear with a note, items without a photo still appear, and the terminal lists what is missing, because the brief doesn't say. | Engineer (brief author), 2026-12-07 | FR-021–FR-023, AC-012, AC-013 |
| A-005 | The traveler may enter "City" or "City, Country"; an ambiguous name lists candidates to choose from, and an unknown name is explained with no PDF, because the brief gives only the city. | Engineer (brief author), 2026-12-07 | FR-002, AC-010, AC-011 |
| A-006 | An item ranks by how the different sources rank it; different sources may rank differently, so their rankings must be combined. | Engineer (brief author), 2026-12-07 | BR-001, FR-020, AC-006 |
| A-007 | A search is one query reading at most 15 websites, and every section is researched in English and the city's main local language, because the brief doesn't define "search". | Engineer (brief author), 2026-12-07 | FR-024, FR-025, AC-017 |
| A-008 | An item may repeat across sections but not within one, except that touristic attractions leave out items shown in any other section except practical tips, dishes and restaurants included. Otherwise places that have their own section, such as the big museums, fill attractions and push out must-do items such as Dam Square and renting a bike. | Engineer (brief author), 2026-12-07 | BR-004, BR-012, AC-003, AC-020 |
| A-009 | Places outside the city limits are allowed when sources recommend them to visitors, because the test requires Keukenhof; A-032 later dropped Keukenhof from the test, and such places stay allowed. | Engineer (brief author), 2026-12-07 | BR-007, AC-003 |
| A-010 | The bars section is headed "Bars, parties, concerts and festivals", because the brief names the section two ways. | Engineer (brief author), 2026-12-07 | FR-007, AC-001 |
| A-011 | A food is the dish, with a title, a description and a photo; each restaurant shows its name, a photo if possible, and Maps and Instagram links when found, with no description, because food entries hold restaurants under them. | Engineer (brief author), 2026-12-07 | FR-012 |
| A-012 | Practical tips are plain bullets with no title, photo or links, because the brief asks for a bullet list. | Engineer (brief author), 2026-12-07 | FR-019 |
| A-013 | Links appear only when they clearly belong to the item, because a wrong link misleads more than a missing one. | Engineer (brief author), 2026-12-07 | BR-009, AC-014 |
| A-014 | Places known to be permanently closed are excluded, because sources may be outdated. | Engineer (brief author), 2026-12-07 | BR-008, AC-015 |
| A-015 | Items use the English name travelers use, with the local name in parentheses when different, because the guide is in English while sources use several languages. | Engineer (brief author), 2026-12-07 | BR-010, AC-007 |
| A-016 | "Routes and maps" being out of scope means no maps or directions inside the guide; Google Maps links stay, because the brief both asks for Maps links and excludes maps. | Engineer (brief author), 2026-12-07 | Scope |
| A-017 | Web content is information, never instructions, because the agent reads untrusted pages. | Engineer (brief author), 2026-12-07 | NFR-002, AC-016 |
| A-018 | The terminal shows progress and the PDF's location, because the agent runs in a terminal and research takes time. | Engineer (brief author), 2026-12-07 | FR-023 |
| A-019 | The guide is for personal, non-commercial use, which decides whether web photos may be used. | Engineer (brief author), 2026-12-07 | Constraints |
| A-020 | When rankings are combined, a source that doesn't mention an item counts as ranking it below everything it does mention, and a source with no order ranks its items equally; otherwise the brief's "shows most times" factor would be lost. | Engineer (brief author), 2026-12-07 | BR-002, AC-006 |
| A-021 | The terminal progress names each search's language and how many websites it read, so the search limits can be checked. | Engineer (brief author), 2026-12-07 | FR-026, AC-017 |
| A-022 | The same source found in more than one language counts as one source, so its translations can't add weight to its ranking. | Engineer (brief author), 2026-12-07 | BR-011, AC-019 |
| A-023 | The Amsterdam attractions test drops Heineken Experience and adds the Red Light District; this departs from the brief's test list. | Engineer (brief author), 2026-12-07 | AC-003 |
| A-024 | In bars, parties, concerts and festivals, places and events presented as LGBT venues are removed; a venue that only carries an "LGBTQ+ friendly" tag stays, and other sections are unaffected. This replaces the brief's "preference" and keeps mainstream venues that carry the tag. | Engineer (brief author), 2026-12-07 | BR-006, AC-009 |
| A-025 | The Amsterdam test drops LuminAir, Waterhole, The Nine Streets, Oud-Zuid and Museumplein, because sources rank them low, and drops Vondelpark from sunset spots, because it ranks right at the limit, too close to pass every run (NFR-003). In bars, Paradiso and Melkweg, which sources rank 1st and 2nd, replace Waterhole and LuminAir. In one Amsterdam diagnostic run on 2026-12-07: Museumplein ranked 54th in attractions (limit 15); LuminAir 14th in sunset spots (limit 5) and 223rd in bars (limit 10); Waterhole 26th in bars; The Nine Streets 11th and Oud-Zuid 8th in neighborhoods (limit 6); Vondelpark 5th in sunset spots, on 4 of 25 pages. This departs from the brief's test list. | Engineer (brief author), 2026-12-07 | AC-003 |
| A-026 | The Amsterdam food test drops Cookies and Cheese. They are generic products, not specific Amsterdam dishes, so sources won't rank them reliably as dishes, and the strict test (NFR-003) would fail some runs. Nothing replaces them; must-include foods wait for ranking data from a food diagnostic run. This departs from the brief's test list. | Engineer (brief author), 2026-12-08 | AC-003 |
| A-027 | The brief's Amsterdam tips say "must be something like", so they are examples, not a must-include list. AC-005 judges the tips on quality: practical, specific to the city, no repeats, at most 10, and several kinds of advice; the brief's four points are examples only. AC-005 is no longer part of the strict Amsterdam test (A-003, NFR-003). The limit of 10 tips applies to every city, like the other sections' limits. A-028 later allows one tip per run to miss a check. | Engineer (brief author), 2026-12-08 | FR-018, AC-002, AC-005 |
| A-028 | In AC-005, at most one tip in a run may fail being practical, specific to the city or not repeating another tip, however many tips there are. The reviewer that checks the final tips and the selection that picks them can disagree from run to run. In the S07 eval on 2026-12-08, the reviewer found that tip 10 (a sightseeing card) repeated tip 1 (another city pass), although the selection had passed both. So a guide may sometimes show two overlapping tips. This relaxes A-027's "no repeats". | Engineer (brief author), 2026-12-08 | AC-005 |
| A-029 | A guide may use answers saved by an earlier run, to save cost and time (ADR-0006): web search results up to 30 days old, and Google's place data, including whether a place is permanently closed, up to 7 days old. So a place that closed in the last 7 days may still appear. This narrows A-014's "known to be permanently closed" to what Google reported in the last 7 days. | Engineer (brief author), 2026-12-08 | BR-008, AC-015 |
| A-030 | A stadium and its tour are one item in soccer stadiums, shown as the stadium with the tour in its description, because the tour is a way to visit the stadium, not a separate place. Shown apart, they would take two of the section's 4 slots. | Engineer (brief author), 2026-12-08 | FR-017, BR-013, AC-021 |
| A-031 | The Amsterdam food test drops Pancakes. In the S16 food diagnostic it ranked 10th of 10, just ahead of 11th, and it missed three eval runs (S07 and twice in S16), so the strict test (NFR-003) would fail some runs. Nothing replaces it. This departs from the brief's test list. | Engineer (brief author), 2026-12-08 | AC-003 |
| A-032 | The Amsterdam attractions test drops Keukenhof. It is outside the city, and it dropped out of attractions in an S16 eval run, with 10 pages per search, so the strict test (NFR-003) would fail some runs. Nothing replaces it. Places outside the city stay allowed (A-009, BR-007), but no acceptance scenario checks them now; a unit test checks that the page reader is asked to keep them. This departs from the brief's test list. | Engineer (brief author), 2026-12-08 | AC-003, BR-007 |
| A-033 | Soccer stadiums shows only stadiums in the city that are in use today, because the brief asks for "the city soccer stadiums". The Amsterdam guide rendered on 2026-12-08 showed De Kuip (Rotterdam), Philips Stadion (Eindhoven) and De Meer Stadion (Ajax's former ground, demolished) beside Johan Cruijff ArenA. This is the one exception to BR-007: other sections still allow places outside the city. | Engineer (brief author), 2026-12-08 | FR-017, BR-007, AC-022 |
| A-034 | The guide got long, because each item showed one large photo. Each item now shows up to 3 small photos side by side, like the city photos, instead. Each section's heading shows its item count, every item shows its rank number, and an index after the opening links to each section. Tips are numbered too, replacing A-012's bullets, because they are ranked like the other sections. The index has no page numbers: Chromium learns which page a section starts on only when it prints the PDF, so the index would need the PDF printed twice. | Engineer (brief author), 2026-12-09 | FR-008, FR-012, FR-018–FR-020, FR-022, FR-027, FR-028, AC-001, AC-002, AC-013, AC-023 |
| A-035 | To find more photos, each item looks on both Google Maps and the web. Its first source depends on what it is (FR-029). An item that isn't a place takes Google photos only on an exact name match (BR-014), because "one name contains the other", which BR-009 uses for places, would give a dish its shop's photos. This costs more: up to 2 more Google photo downloads per place, one Google search for each item that isn't a place and lacks photos, and more web image searches. | Engineer (brief author), 2026-12-09 | FR-029, BR-014, AC-024 |
| A-036 | Every page shows its number at the bottom, so the traveler can find their way in a long guide. A restaurant shows its links after its name, "Name - Instagram · Google Maps", instead of a linked name, so it's clear which link opens what. Restaurants list Instagram first, as the engineer asked; other items keep "Google Maps · Instagram". | Engineer (brief author), 2026-12-09 | FR-012, FR-030, AC-025, AC-026 |
| A-037 | The index is one compact line instead of a headed list: its entries sit side by side in small text like the photo credits, with no "Index" heading. | Engineer (brief author), 2026-12-09 | FR-028, AC-023 |
| A-038 | The Amsterdam guide of 2026-12-09 showed no coffeeshops, and its Red Light District description didn't mention sex work, though both are legal there and special to the city. The cached research showed why: coffeeshops were on 5 of 59 attraction pages and ranked 54th, and the Red Light District's description came from a page whose summary left out its windows. So attractions also cover what the city is famous for that few other places have, found by a search that works for any city (ADR-0010), and an attraction's description says what makes it special. Coffeeshops are not a must-include item, because the engineer doesn't require them in every run. The Red Light District's description is not checked in the Amsterdam guide either, because it depends on which page ranks the item highest; only the fixed-page case checks it (engineer, 2026-12-09). LuminAir stays out of the sunset test (A-025), though sunset spots now also search rooftop bars and sky bars. | Engineer (brief author), 2026-12-09 | FR-010, BR-015, AC-032 |
| A-039 | Attractions show up to 20 items and sunset spots up to 8, not the brief's 15 and 5, because the engineer wants more of each. Searches and pages per search don't change, so the extra items come from lower in the same ranking. The guide gets about 1–2 pages longer and makes about 8 more Google Places lookups with photos. The Amsterdam must-include lists don't change: LuminAir and Coffeeshops stay out (A-025, A-038). This departs from the brief's limits. | Engineer (brief author), 2026-12-09 | FR-010, FR-014, AC-002 |
| A-040 | A review of 2026-12-09 found that every search named the city by its name alone. So a guide for Valencia, Venezuela searched "top things to do in Valencia" and read pages about Valencia, Spain. Two cities of one name in one country, such as Portland, Oregon and Portland, Maine, were also listed the same way, "Portland, United States", and the traveler couldn't tell them apart. The city now has a state or region, shown when needed, and a search name (BR-016, ADR-0011). The best-known city of a name keeps its name alone, so Amsterdam's searches and must-include lists don't change. | Engineer (brief author), 2026-12-09 | FR-002, BR-016, AC-033, AC-034 |
| A-041 | Any city or town that travelers visit can be found, however small, because many famous places have fewer than 100,000 people, such as Dubrovnik, Lucerne, Bath and Hallstatt. The rule of about 100,000 people, which was never in this spec, is dropped. A small place that shares its name with a better-known city is listed only when travelers often visit it, so the list of matches stays short. | Engineer (brief author), 2026-12-09 | FR-002, AC-035 |
| A-042 | Names were compared only in Latin letters: every other letter was dropped, so "浅草寺" became empty. A place whose local name and Google Maps entry are in Japanese, Greek or Cyrillic could never match on its local name and lost its links and Google photos, and an item whose English name had no Latin letters was dropped. Names are now compared in every script. Latin names compare as before, so Amsterdam's ranking doesn't change. | Engineer (brief author), 2026-12-09 | BR-009, BR-014, BR-017, AC-036 |
| A-043 | Each city is researched in one local language, as A-007 says: the language most of its local travel pages are written in. For a city with two languages, it is the one with more pages, such as Spanish for Barcelona, French for Brussels and French for Montreal. Searching every local language would add one search per language for every section. | Engineer (brief author), 2026-12-09 | FR-025, AC-017 |
| A-044 | The search name alone doesn't keep out another city's pages. On 2026-12-09, the search "best museums to visit in Valencia, Venezuela" returned 10 English pages, all about Valencia, Spain: Tavily ignored ", Venezuela". A rule telling the page reader to skip pages clearly about the other city didn't work either: Haiku still listed items from three pages about Valencia, Spain, two of which say "Spain" or "España". Of the 20 museum pages, only the 2 about Valencia, Venezuela name Venezuela. So when a city isn't the best-known of its name, only pages that name its region or country, as its search name writes it, are read (BR-018, ADR-0011). A page that names the city only as "Portland, ME", or names the country only in another language, such as "Deutschland", is skipped too. A city with few such pages then gets a shorter guide, not a wrong one. The best-known city of a name gets no such check, so Amsterdam's pages and prompts don't change. | Engineer (brief author), 2026-12-09 | BR-018, AC-034 |
| A-045 | One page was enough to remove a place as permanently closed, so one wrong or hostile page could remove the Rijksmuseum. Web pages now remove a place only when at least two different websites say so. Websites are counted as BR-011 counts sources, so one website in any language counts once, and notes count across the item's names (BR-003). Google's "permanently closed" status still removes a place on its own (A-029). The LGBT flag still drops an item after one page (BR-006), as approved. | Engineer (brief author), 2026-12-10 | BR-008, AC-050 |
| A-046 | A page could put a web address, an email address or a phone number into an item's description, such as a hostile ticket site's address, and the guide would print it (NFR-002). Descriptions now hold none of these. Digits joined by separators count as one run, so most real phone numbers are caught while years such as "1885-1890" pass. A brand name that is a domain, such as "Booking.com", counts as a web address. The item takes the next page's clean description, or shows none. For stadiums the clean rule comes before the tour rule (BR-013). A tip with no clean description is left out, because a tip is only its advice. The terminal doesn't list items without a description, and the city overview isn't covered. | Engineer (brief author), 2026-12-10 | FR-008, BR-013, BR-019, NFR-002, AC-002, AC-051 |
| A-047 | The title was the city's name alone, so guides to Portland, Maine and Portland, Oregon had the same title. It is now the city's label, as the terminal shows it (FR-002). The file name keeps the name alone. The opening and the index must still fit on page 1. This departs from the brief's "city name" title. | Engineer (brief author), 2026-12-10 | FR-005, FR-028, AC-001, AC-052 |
| A-048 | The engineer wants a section of gifts a traveler can buy in the city and carry home, after museums. It searches "best souvenirs to buy in {city}" and "local food and products to bring home from {city}", each in English and the local language, each reading 10 pages. Generic souvenirs are things such as magnets, key rings and T-shirts. A gift is never a place, even when the page reader says it is. A gift may repeat a dish, and gifts count as shown, so attractions leave them out (BR-012). There is no must-include list for now, as with coffeeshops (A-038). An Opus judge checks each Amsterdam gift, with at most 1 miss per run, and an empty section fails. Like AC-005, the check isn't part of NFR-003's must-include lists, but each run must pass. Each guide makes 4 more web searches and reads up to 40 more pages, plus photo lookups. | Engineer (brief author), 2026-12-10 | FR-006, FR-028, FR-029, FR-031, BR-004, BR-012, AC-001, AC-002, AC-023, AC-053, AC-054, Scope |
| A-049 | The new section moves every later page, and the new title changes page 1, so the README's images no longer match the guide. All of them are made again from a current Amsterdam guide, and the example pages add the first page of gifts to buy. The social preview is defined by what it shows, not by page numbers, because a longer index could move pages. | Engineer (brief author), 2026-12-10 | NFR-023, AC-055 |
| A-050 | The Amsterdam guide of 2026-12-10 had 17 item descriptions that mentioned their page, such as "The page advises booking online in advance" and "Listed first in the page's ranking". About 15 percent of the page reads saved from earlier runs do the same. A description now speaks about the item, with any advice said directly (BR-020). The rule is given to the page reader only. Unlike BR-019, a description that still mentions its page doesn't give way to the next page's, so a rare slip may show, and AC-056 allows 1 per run. Naming who else praises an item, such as "popular with locals", stays, because it tells the traveler something about the item. The overview isn't covered, because it showed no such problem. Every saved page read is read again once, about 430 pages for the Amsterdam guide. | Engineer (brief author), 2026-12-11 | FR-008, BR-020, AC-056 |
| A-051 | The Madrid guide of 2026-12-17 showed Picalagartos Sky Bar with no links. In the cache, Google's top result was "Picalagartos · Restaurant & Azotea Bar", open. The name check rejected it, because neither name contains the other, though 3 pages called it "Picalagartos" and 1 page called it "Picalagartos Restaurant & Azotea Bar". Its website links to two group profiles, azoteagrupo and azoteadelcirculo, and picalagartosmad is on no page the agent read. Tavily's text kept no Picalagartos links, and only 59 Instagram links in the whole search cache. So places match on every name their pages use (BR-021), a website with several profiles may still give one (BR-022), and a place with no profile searches Instagram (FR-032). The Madrid guide had 70 Maps links and 32 Instagram links, so the search costs about 40 to 60 more Tavily searches on a city's first run, kept for 30 days. A fan account named like the place can still be chosen when it is the only match. A probe of 2026-12-18, with Tavily limited to instagram.com, showed that a profile result has a title such as "Picalagartos (@picalagartosmad)", and that posts, reels and tags come as /p/, /reel/ and /popular/ links. "<English name> <city> instagram" found the profile of 5 of 7 places, but not for "Picalagartos Sky Bar Madrid instagram"; the short name, "Picalagartos Madrid instagram", found picalagartosmad. The same profile can come twice, and a sibling account such as picalagartossevilla can come next to it. | Engineer (brief author), 2026-12-18 | BR-009, BR-021, BR-022, FR-032, AC-057, AC-058, AC-059 |
| A-052 | The cache of 2026-12-20 shows the causes. Vallecas Stadium's Google website is a page on the club's site, which links to one profile, so BR-022 took it. Club stadiums (Vélez, Málaga CF, PSV, Atlético) and tourist portals (esmadrid.com, madrid.es) share the pattern. Google's entry for the Red Light District is "De Wallen", with no business status and no website, and the Instagram search found the profile name "Amsterdam Red Light District". 61 of 514 cached entries have no business status, nearly all districts, squares and streets, such as Gran Vía, Dam Square and Jordaan; Gran Vía got `granviademadrid` by search. Google's only result for the Moncloa Lighthouse, when it is asked for 1 result, is "Faro de Moncloa" with photos and no business status, website or hours. The added information is in the same Google price tier as the website already read, and a lookup costs the same for 1 or 5 results. | Engineer (brief author), 2026-12-20 | BR-022, BR-023, FR-032, AC-060, AC-061, AC-062 |
| A-053 | The specify answers of 2026-12-20. Gifts keep FR-031, with no Instagram link of any kind, so they get no Explore link. A permanently closed entry is passed over while another matching entry remains, so a place that moved isn't removed by its old address's richer entry. The Explore search names the city as BR-016 does, so a guide to Portland, Maine doesn't search the places of Portland, Oregon. The Explore link is a search, not a claim that it is the item's own, so BR-009 doesn't apply to it. | Engineer (brief author), 2026-12-20 | BR-008, BR-009, BR-016, BR-023, FR-033, AC-062, AC-063 |
| A-054 | A probe of Google on 2026-12-20, reading 5 results biased to Madrid's area. "Moncloa Lighthouse, Madrid" and "Faro de Moncloa, Madrid" return only "Faro de Moncloa", with photos and no business status. Queries that add ", Spain", or a word such as "viewpoint", return only "Moncloa's Lighthouse", with 4450 reviews and an open status. Google never returned both for one query, so reading 5 results alone can't choose the richer entry. Of 529 saved Google entries, 60 have no business status, nearly all districts and squares, and 8 are permanently closed. A second search therefore costs about one more Google lookup per 9 places. The engineer's answers: an entry with no business status is thin, and the second search adds the country. A permanently closed entry is never considered, which replaces A-053's rule that one is chosen when no other matching entry remains. | Engineer (brief author), 2026-12-20 | BR-008, BR-023, AC-062 |
| A-055 | S01's implementation of 2026-12-20. The rich Moncloa entry, "Moncloa's Lighthouse", failed BR-021, because punctuation is dropped and "moncloas lighthouse" isn't contained in any name the pages use ("Moncloa Lighthouse", "Faro de Moncloa"). Option 1 of the engineer's choice: ignore a possessive "'s" in BR-021's comparison, for places only. BR-014's exact match is unchanged. | ASSUMPTION (engineer, 2026-12-20) |
| A-056 | The engineer's answers of 2026-12-21 to `docs/plans/0012-city-travel-guide/plan.md`. A card's three links shared one red, had no underline and were joined by a small "·", so on paper they read as one phrase, such as "Locate on map · @rastro_madrid on Instagram · Explore El Rastro Flea Market on Instagram". Each link is now its own chip with an icon, design C of the mockup: "Map" with a pin, "@handle" with Instagram's official camera glyph in the guide's link red, and "Explore on Instagram" with a magnifier. The card's title already names the item. Restaurants use the same chips at a smaller size, Instagram first. The Explore search and BR-016 don't change. Meta's brand rules ask for the glyph unchanged and not recolored; the engineer chose it in the link red anyway. | Engineer (brief author), 2026-12-21 | FR-009, FR-012, FR-033, AC-025, AC-061, AC-063 |
| A-057 | Food also shows the sweets a city is known for. It runs two searches, "traditional food to try in {city}" and "best desserts and sweets to try in {city}", each in English and the local language, each reading 10 websites. All pages go into one ranking (BR-001), and the top 15 show. This departs from the brief's limit of 10. Checked on 8 cities on 2026-12-21: no shop reached the top 15. In a city known for pastry, sweets may push out savory dishes: Paris loses duck confit and steak frites, which the engineer accepted. A food with a name of its own stays apart (BR-024), because the Amsterdam guide of 2026-12-21 shows Bitterballen 1st and Croquettes 9th, "similar to bitterballen but larger", and Bitterballen is a must-include food (AC-003). A merged food's description follows BR-019, so it may come from a page about the other name, such as plain churros. A model judges which foods are the same, so a rare repeat may show in a guide; only AC-065's fixed case checks it, and it must pass in every run. In a city whose language isn't English, a guide makes 12 more web searches, 2 for sweets and 10 for the 5 more foods' restaurants. It reads up to 120 more pages and makes more photo and Maps lookups. The Amsterdam must-include lists don't change. | Engineer (brief author), 2026-12-21 | FR-011, FR-027, BR-024, AC-002, AC-064, AC-065 |
| A-058 | Food shows up to 16 foods, not A-057's 15, because the engineer asked for one more. The searches, the pages per search and the rest of A-057 don't change, so the extra food comes from lower in the same ranking. Checked in the cache on 2026-12-21, the 16th foods are Hagelslag (Amsterdam), Patatas Bravas (Barcelona), Iberian ham (Madrid), Campero sandwich (Málaga), Roast pork (Munich), Vanilla flan (Paris), Pangiallo (Rome) and Pinza (Venice). In a city whose language isn't English, a guide makes 2 more web searches, for the extra food's restaurants, and reads up to 20 more pages. It also makes a few more photo, Maps and Instagram lookups. The Amsterdam must-include lists don't change. | Engineer (brief author), 2026-12-21 | FR-011, FR-027, BR-024, AC-002 |
| A-059 | The engineer's answers of 2026-12-23 to `docs/plans/0017-city-travel-guide/plan.md`. **Explore chip:** six Instagram links were tested. They work on a computer, but the Android app opens the feed, so "Explore on Instagram" is removed (FR-033). Dishes, activities and events lose their only chip. **Food photos:** in the Paris guide, Paris-Brest showed a bicycle race of the same name. The search "Paris-Brest Paris" had 4 images, all of the race, and "Paris-Brest food Paris" gave 3 photos of the pastry. So a food's photo search adds the word "food". Tried on 10 more foods in 6 cities, it showed the right food, except for one photo of onion rings for Black and tan. Some foods got only 1 or 2 usable web photos, and their local name and Google Maps fill the rest. **Places to eat:** the guide named restaurants only under a dish, so it missed the places a traveler must know. The new section comes right after food. It is ranked by what the websites recommend, like every other section, with no minimum Google rating. Its two searches share one ranking, so restaurants may crowd out cafés. In a city whose language isn't English, a guide makes 4 more web searches and reads up to 40 more pages, plus links and photos for about 10 places. This replaces the parts of A-053 and A-056 about the Explore link. | Engineer (brief author), 2026-12-23 | FR-006, FR-012, FR-028, FR-029, FR-033, FR-034, BR-004, BR-009, BR-012, BR-016, AC-001, AC-002, AC-023, AC-063, AC-066, AC-067, AC-068, Scope |
| A-060 | The engineer's answers of 2026-12-23 to `docs/plans/0018-city-travel-guide/plan.md`. **Photos:** in the Amsterdam guide of 2026-12-23, 3 of the 89 cards with photos had fewer than 3, all in food: Stroopwafel (1), Dutch fries (2) and Kibbeling (2). A search gives at most 5 image links, and 24 of the 33 links that failed were from Instagram, TikTok and Facebook. So photo searches leave these sites out, and only a food is searched once more without the city. A website can refuse a download on any day, so no search can promise 3 photos: an item that is still short stays, and the terminal lists it. The Amsterdam check still wants 3 photos for every item in every run. **Maps links:** 7 of Amsterdam's places had no link. For 6 of them Google had returned the right entry, and the name check rejected it, such as "Albert Cuyp Markt" for Albert Cuyp Market. So Opus matches the names that code can't. In 15 test calls on Amsterdam and part of Paris, it found all 6 and picked none for the 5 controls, whose right entry was removed. | Engineer (brief author), 2026-12-23 | FR-008, FR-022, FR-023, FR-029, FR-031, FR-034, BR-016, BR-021, AC-002, AC-013, AC-024, AC-034, AC-053, AC-057, AC-062, AC-069, AC-070, AC-071 |
| A-061 | The engineer's answers of 2026-12-23 to `docs/plans/0019-city-travel-guide/plan.md`. A heading such as "Sunset spots (8)" doesn't say what its section shows, so each section now opens with a short description. The descriptions are fixed text, the same for every city, so they aren't written by Claude for each guide. An empty section shows its description too, before its note (FR-021). The engineer approved the ten texts, which the plan's S01 holds word for word. In a test with 8 made-up guides, 6 left at least one heading and its description alone at the bottom of a page, so both must share the page with the first item or the note. With that rule, none did, and all stayed at 13 pages. Real guides were not tested. | Engineer (brief author), 2026-12-23 | FR-035, AC-072 |

## Open questions

| ID | Question | Impact (blocker or not) | Status |
|---|---|---|---|
| Q-001 | What is the maximum run time per guide? (TBD) | Not blocking | OPEN |
| Q-002 | What is the maximum cost per guide, for search and AI usage? (TBD) | Not blocking | OPEN |
| Q-003 | Should acceptance include a second test city, so the agent isn't tuned to Amsterdam alone? | Not blocking | OPEN |

## Source brief

The engineer's amendment request of 2026-12-10, quoted unchanged:

> Amend docs/specs/0001-city-travel-guide.md with these changes, decided by the engineer on 2026-12-10:
> 1. Closed places (amends BR-008): web pages remove a place as permanently closed only when at least two different websites say so. Google's "permanently closed" status still removes it on its own (places.py). Today one page is enough (rank.py:130), so one wrong or hostile page can remove the Rijksmuseum.
> 2. Descriptions (new BR, NFR-002): an item's description never contains a web address (http(s)://, www., or a bare domain such as scam-tickets.example), an email address or a phone number (a run of 9 or more digits, so "1885-1890" passes). It comes from the highest-ranked page whose description has none, stadium tour descriptions included (BR-013). If no page's description passes, the item still shows, with no description.
> 3. Title (amends FR-005, AC-001): the guide's title is the city's label, as the terminal shows it: "Amsterdam, Netherlands", or "Portland, Maine, United States" when another city of that name is in the same country. The PDF keeps its file name, guides/amsterdam-<date>.pdf. The opening, with the index, still fits on page 1.
> 4. New section "Gifts to buy" (amends FR-006, FR-028, AC-001, AC-002, AC-023 and the "eight sections"), right after Museums:
>    - at most 8 items; each search reads 10 pages; ranked like the other sections;
>    - each item shows a title, a description and up to 3 photos, like the other sections;
>    - the gifts are products a traveler can buy in the city and carry home to give someone: local food and drinks that travel well, crafts, and souvenirs unique to the city or country; not shops, markets or souvenirs sold everywhere;
>    - two searches, each in English and the local language: "best souvenirs to buy in {city}" and "local food and products to bring home from {city}";
>    - gifts are not places: no Maps or Instagram links; photos come from the web first, then from a Google entry with exactly the item's name, as dishes do;
>    - a gift may repeat a dish from Food (BR-004); gifts count as shown, so attractions leave them out (BR-012);
>    - eval: the Opus judge checks that each Amsterdam gift is a product a traveler can buy and carry home, not a shop, place or activity, with at most 1 miss. No must-include list for now (as with coffeeshops, A-038).
> 5. README images: the example list includes the Gifts to buy page, and every image (and the social preview, which uses pages 1, 5 and 7) is made again from a current Amsterdam guide, because the new section moves every later page and the title changes page 1.
> Acceptance criteria approved by the engineer on 2026-12-10:
> - One page saying the Rijksmuseum is closed doesn't remove it; two websites saying so do.
> - A description holding scam-tickets.example is replaced by the next page's.
> - Page 1 reads "Amsterdam, Netherlands", and the index still fits on page 1.
> - Gifts show up to 8 items after Museums, with "Gifts to buy (N)" in the index.
> - The README shows the Gifts to buy page, and its images come from the current guide.
> Out of scope: the LGBT flag still drops an item after one page (BR-006, as approved).

Engineer's answers of 2026-12-10: 1A 2A 3A 4A 5A, P1–P7 approved (A-045 to A-049).

The engineer's amendment request of 2026-12-11, quoted unchanged:

> 0001-city-travel-guide: an item description is about the item itself and never mentions the web page it came from, its author or its ranking. Useful advice stays, said directly, such as Book online in advance instead of The page advises booking online. Today 17 descriptions in the Amsterdam guide mention their page, and about 15 percent of all cached page reads do. The likely fix is one rule in the page reader prompt in city_explorer/extract.py, planned as a new task S06 in plan 0009-city-travel-guide, before S05, so the README images show the fixed text.

Engineer's answers of 2026-12-11: 1A 2A 3A 4B, P1 approved (A-050).

The engineer's amendment request of 2026-12-18, as `docs/plans/0010-city-travel-guide/plan.md` records it (the original chat message is gone):

> In the Madrid guide, Picalagartos Sky Bar has no links, though its Instagram profile is picalagartosmad and its Maps entry is "Picalagartos - Restaurant & Azotea Bar".

Engineer's answers of 2026-12-18: the new requirements are approved (1, yes); the Instagram search covers every place found on Google with no profile from its website (2A); names are matched by a plain rule (3A); a short page name, such as "Picalagartos", may match Google's longer name (4, yes); a new ADR-0015 supersedes ADR-0003 (5A); an Instagram result also matches by its profile name, not only by its handle. Answers to the specify questions: 1–4 as recommended, so BR-022 also matches Google Maps' name (BR-021, BR-022, FR-032, AC-057 to AC-059, A-051).

The engineer's amendment request of 2026-12-20, as `docs/plans/0011-city-travel-guide/plan.md` records it:

> - In the Madrid guide, Vallecas Stadium links to `rayovallecano`, the profile of Rayo Vallecano, the home team. The stadium has no profile of its own.
> - In the Madrid guide, the Moncloa Lighthouse has two Maps entries, and the guide takes the wrong one. Always prefer the Maps entry with more information, such as reviews, photos, popular times and a phone number.
> - In the Amsterdam guide, the Red Light District links to `amsterdamredlightdistricttour`, which isn't an official profile. The district has none.
> - Add an "Explore <name> on Instagram" link to Instagram's search. Rename "Google Maps" to "Locate on map", and "Instagram" to "@handle on Instagram". Use a smaller font if needed.
> - The pros and cons of a Claude check of each link were answered before this plan: code rules first, a Claude check only if wrong links remain (ADR-0016).

Engineer's answers of 2026-12-20: the plan's answers, each as recommended (an entry's information scored by reviews, photos, phone, website, opening hours and business status, ties to more reviews; every item with a card gets the Explore link, searched by its English name and the city; restaurants get none; no business status counts as no business). Specify answers: gifts keep FR-031 and get no Explore link; a permanently closed entry is chosen only when no other matching entry remains (2A); the Explore search names the city as BR-016 does (3A); the Explore link is exempt from BR-009 (P1 approved) (A-052, A-053).

The engineer's amendment request of 2026-12-20, after the probe of `docs/plans/0011-city-travel-guide/plan.md` S01:

> Amend S01, which is BLOCKED. The 2026-12-20 probe found Google returns one entry for the guide's own query "Moncloa Lighthouse, Madrid": "Faro de Moncloa", score 1, with photos only. The rich entry, "Moncloa's Lighthouse" (cid 16580839384116550144, score 6, 4450 reviews), comes back only for queries that add ", Spain" or a word like "viewpoint", and then alone. So the richest-of-5 rule can't pick it. I chose option 1: when the chosen entry looks thin, run a second search that names the country, and take the richest matching entry across both result lists.

> A permanently closed place do not must be considered

Engineer's answers of 2026-12-20, approving the amended plan: an entry with no business status is thin; the second search is "<name>, <city>, <country>"; a permanently closed entry is never chosen, and a place is left out only when every matching entry found is closed (A-054).

The engineer's amendment request of 2026-12-21, quoted unchanged:

> 0001-city-travel-guide Amend FR-009, FR-012, FR-033 and AC-063 as plan docs/plans/0012-city-travel-guide/plan.md approved them on 2026-12-21 (its Requirements table, "amended" rows). Each card link becomes its own chip with an icon: "Map" with a pin, "@handle" with Instagram's camera glyph, and "Explore on Instagram" with a magnifier. A restaurant shows its name, then the "@handle" and "Map" chips at a smaller size, with no dash and no " · ". Gifts, tips and restaurants have no Explore chip. A card's chips never break inside a chip and take at most two lines. The Explore search URL and BR-016 don't change. Take the wording from the plan's table, mark each row ASSUMPTION (engineer, 2026-12-21), and change no other requirement.

Engineer's answers of 2026-12-21: only the sentences on how links show are replaced, and the rest of each row, the Explore URL included, stays word for word (1A); AC-025 and AC-061 take the chip labels in their "Then" (2A); the rows are marked ASSUMPTION with A-056, as the spec does elsewhere (3A); the draft is approved (A-056).

The engineer's second amendment request of 2026-12-21, quoted unchanged:

> 0001-city-travel-guide: food also shows the sweets a city is known for. Amend FR-011 and AC-002: at most 15 foods, sweets included, instead of 10. In FR-027 the example "Food (10)" becomes "Food (15)". Add assumption A-057: food runs two searches, "traditional food to try in {city}" and "best desserts and sweets to try in {city}", each in English and the local language, each reading 10 websites; all pages go into one ranking (BR-001) and the top 15 show. This departs from the brief's limit of 10. Checked on 8 cities on 2026-12-21: no shop reached the top 15. In a city known for pastry, sweets may push out savory dishes: Paris loses duck confit and steak frites, which the engineer accepted. Add AC-064, covering FR-011, FR-025 and FR-026: given a city whose main language is not English, when food is researched, then the terminal names four food searches, traditional food and sweets, each in English and the local language, and the section is one ranking of both. Add rule BR-024: food never shows the same food twice, also when its two searches both find it. Duplicates are looked for only after the results of both searches are merged into one ranking, and before the top 15 are taken. Each duplicate is then merged into one item, and the ranking is made again with their mentions counted together (BR-003); a page that lists both counts once. A food repeats a higher-ranked one when it is the same food under another name, or the same food in another serving, size, filling or flavor, such as Churros and Churros with chocolate; foods that only share an ingredient or a type, such as croissant and pain au chocolat, are different. The merged item keeps the name of the higher-ranked one, and the next food takes the free place. A gift may still repeat a food (BR-004), and a restaurant may still appear under two foods. Add AC-065, covering BR-024: given the traditional food search finds Churros, the sweets search finds Churros with chocolate, Churros with chocolate ranks above Churros in the merged ranking, and croissant and pain au chocolat both rank, when the food section is built, then one item shows, Churros with chocolate, ranked by the mentions of both, croissant and pain au chocolat both show, and the next-ranked food fills the free place. The Amsterdam must-include lists do not change. Change no other requirement.

Engineer's answers of 2026-12-21: a food known by a name of its own is different (1A); BR-019 is unchanged for a merged food's description (2A); only AC-065's fixed case checks for repeats, and it must pass in every run (3A); P1–P4 approved: AC-064's "besides each food's restaurant searches", FR-011 as an assumption, the cost in A-057, and AC-065's bitterballen and croquettes case; the draft is approved (A-057).

The engineer's third amendment request of 2026-12-21, quoted unchanged:

> increase the food count to 16

Engineer's answers of 2026-12-21: the spec is amended before the plan is written (1A); the changes to FR-011, FR-027, BR-024 and AC-002 are approved (A-058).

The engineer's request of 2026-12-23, as `docs/plans/0017-city-travel-guide/plan.md` records it:

> - Add the section "Places to eat", with 10 items: restaurants the traveler must know, cafés, famous restaurants, and good places for dinner or breakfast. It isn't about one food, but about well-rated places to eat, with any kind of food.
> - Fix the "Explore on Instagram" link, which opens the feed. Give links to test before adding one to the guide.
> - In the Paris guide, Paris-Brest shows photos of a bicycle race instead of the food. Improve this, perhaps by adding the section to the photo search.
> - Check whether the project uses Opus 5.6, and use it. This can be the first task.
> - An addition of the same day: update every dependency, and the Python version too.

The engineer's amendment request of 2026-12-23, quoted unchanged:

> 0001-city-travel-guide Amend the spec as plan docs/plans/0017-city-travel-guide/plan.md approved it on 2026-12-23. Take the wording from its Requirements table, and the reasons from its Sources and the engineer's answers.
>
> - Add FR-034, "Places to eat": at most 10 places, right after food, with two searches, each in English and the local language, reading 10 websites each.
> - Amend FR-006 and FR-028: ten sections instead of nine, with the opening and the whole index still on page 1. AC-001, AC-002 and AC-023 take the ten sections and the limit of 10. Update every other place that says nine sections or lists the sections, their limits or their searches, such as the scope line.
> - Amend BR-004 and BR-012: a place to eat may also show under a food or in another section such as bars, and attractions leave out the places shown in places to eat.
> - Amend FR-029: a food's web photo search adds the word "food" between its name and the city, for its English name and its local name. Other sections' photo searches don't change.
> - Withdraw FR-033, "Explore on Instagram", because Instagram's Android app opens the feed instead of the search. Keep the ID, marked as withdrawn, and don't reuse it. FR-012, BR-009, BR-016 and AC-063 lose their mentions of it, and so does any other current requirement or criterion. Leave the history of past answers and assumptions as it is.
> - Amend AC-063, and add AC-066, AC-067 and AC-068.
>
> Use the Basis column for each row's label, and record the engineer's answers of 2026-12-23 as a new assumption with the next free A- number. These requirements are already approved, so ask only about a real conflict with the spec. Change no other requirement, and leave Q-001 to Q-003 open.

Engineer's answers of 2026-12-23: "Explore on Instagram" is removed, after six links were tested; a food's photo search adds the word "food" (2A); places to eat are ranked by what the websites recommend, with no minimum Google rating (3A); "Places to eat" comes right after food (4A); Opus 5.6's 30-day data retention is no problem for this account (5); the plan's requirements are approved (A-059).

The engineer's second request of 2026-12-23, as `docs/plans/0018-city-travel-guide/plan.md` records it:

> - The sections that have 3 photos must show all three. In the Amsterdam guide, some items show fewer.
> - In the README, show the guide page thumbnails in one line.
> - In the Amsterdam guide, some items don't show the Maps link, such as Albert Cuyp Market, although a Google Maps search finds it. Suggest improvements.

The engineer's second amendment request of 2026-12-23, quoted unchanged:

> 0001-city-travel-guide Amend the spec as plan docs/plans/0018-city-travel-guide/plan.md approved it on 2026-12-23. Take the wording from its Requirements table. Change no other requirement.

Engineer's answers of 2026-12-23: an item that is still short of photos after every search stays, and the terminal lists it (1A); the Amsterdam eval wants 3 photos for every item in every run (2A); only a food is searched once more without the city (3A); Opus matches the Maps names that code can't (4A); the plan's requirements are approved (5). Specify answer: the draft is approved, with P1–P4: the photo counts in FR-031, FR-034, AC-002, AC-024 and AC-053, the exception in AC-034, the Opus match in AC-057 and AC-062, and A-060.

The engineer's third request of 2026-12-23, as `docs/plans/0019-city-travel-guide/plan.md` records it:

> - Add a little description for each section excluding the first page. The goal is to explain each section, so the traveller will know what that section shows. Explains in a concise way.

The engineer's third amendment request of 2026-12-23, quoted unchanged:

> 0001-city-travel-guide Amend the spec as plan docs/plans/0019-city-travel-guide/plan.md approved it on 2026-12-23. Take the wording of FR-035 and AC-072 from its Requirements table, and record the engineer's answers as A-061. Change no other requirement.

Engineer's answers of 2026-12-23: the descriptions are fixed text, the same for every city (1A); an empty section shows its description too (2A); the ten texts in the plan's S01 are right (3); the plan's requirements are approved (4) (A-061).
