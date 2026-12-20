# ADR-0016: Take the Maps entry with the most information, and an Instagram profile only from a place's own website or name

Status: Accepted · Date: 2026-12-20 · Plan: `docs/plans/0011-city-travel-guide/plan.md`

Amended 2026-12-20, before S01 built it: a thin entry searches Google again with the country, and a permanently closed entry is never chosen. See the Amendment section below. The decision is otherwise as accepted.

## Context
ADR-0015 kept Google's top result for a place, took the only Instagram profile its website links to, and searched Instagram for any place found on Google with no profile from its website. Three guides showed wrong links (A-052):
- Madrid's Moncloa Lighthouse got a bare landmark entry for "Faro de Moncloa", with no business status, website or hours. Google has a second entry for it.
- Vallecas Stadium got `rayovallecano`, the club's profile. Google's website for the stadium is a page on the club's site, which links to one profile. Other stadiums and tourist portals, such as esmadrid.com, have the same problem.
- Amsterdam's Red Light District got `amsterdamredlightdistricttour`, a tour company. Google's entry, "De Wallen", is a district with no business status, and a district has no official profile.

## Decision
Keep ADR-0015's services and its order (the website, then an Instagram search), with three changes:
1. Google is asked for 5 results, not 1. Of those whose name matches the place (BR-021), the place takes the one with the most information: reviews, photos, phone, website, opening hours and a business status, one point each, with ties going to the one with more reviews (BR-023). The added fields are in the price tier that `websiteUri` already needs, and a Text Search costs the same for 1 or 5 results.
2. A website that links to only one profile gives it only when the profile's handle or the website's own domain matches a name of the place, as BR-022 compares handles. A website that is itself an Instagram profile still gives it (BR-022).
3. A Google entry with no business status is a district, square or street. It gets no Instagram link and no Instagram search (FR-032).

Chose code rules over a Claude check of each link. A model would know that `rayovallecano` is the club, but it would cost about 70 calls per city, vary between runs (NFR-003), put Tavily titles into a prompt (NFR-002), and still judge a profile it can't open. Chose Google's business status over its `types` field, because one missing value covers districts, squares and streets, where `types` needs a list to maintain.

## Consequences
Places get their visitor entry rather than a bare landmark, and clubs, tourist portals and tour companies no longer lend a place their profile. Every place is asked again on Google once, because the fields change the cache key (ADR-0006). A correct profile whose handle and website domain both differ from the place's names is lost from the website, though the Instagram search can still find it by its profile name. A shop or hotel whose name contains the place's name could have more information than the place. Revisit if many correct links are lost, if Google's richer entry is often another business, or if wrong profiles still show up; a Claude check is the next step then.

## Amendment (2026-12-20)
S01's probe showed that 5 results don't hold both entries (A-054). Google's only result for "Moncloa Lighthouse, Madrid" is the bare "Faro de Moncloa", with no business status. The rich "Moncloa's Lighthouse", with 4450 reviews, comes back only for a query that adds ", Spain" or a word such as "viewpoint", and then alone.

Decision 1 therefore gains a second search:
- An entry with no business status is thin. When the chosen entry is thin, or every matching entry is permanently closed, Google is asked again for 5 results with "<name>, <city>, <country>".
- The place takes the richest matching entry across both lists, with ties going to the first search's entry.
- A permanently closed entry is never chosen. A place is left out (BR-008) only when every matching entry found is closed.
- The first search's cache key doesn't change. The second search is its own `places` entry, kept 7 days (ADR-0006).

Chose the country over a word such as "viewpoint", because it fits every place and BR-016 already names the city. Chose the business status as the test for thin, because it is one field already fetched and the same test decision 3 uses for an area.

Rejected: always making both searches, because it doubles Google's calls for the 9 places in 10 whose first entry has a status.

The second search costs one Google call for about 1 place in 9: 60 of 529 cached entries have no business status, and 8 are closed. Most thin entries are districts and squares, and Google usually returns the same entry for them again. A district could instead pick up a richer business whose name contains its own, so S01 lists every thin entry that changed.

## Amendment 2 (2026-12-20)
Building S01 showed that the rich "Moncloa's Lighthouse" fails BR-021: punctuation is dropped, so "moncloas lighthouse" is not contained in "Moncloa Lighthouse" or "Faro de Moncloa" (A-055). The name match for places now ignores a possessive "'s". Chose this over accepting any entry from the second search, which could pick a shop or hotel. An item that isn't a place keeps its exact match (BR-014).
