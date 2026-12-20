# ADR-0016: Take the Maps entry with the most information, and an Instagram profile only from a place's own website or name

Status: Accepted · Date: 2026-12-20 · Plan: `docs/plans/0011-city-travel-guide/plan.md`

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
