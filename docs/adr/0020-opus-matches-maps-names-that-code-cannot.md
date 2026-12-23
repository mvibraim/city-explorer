# ADR-0020: Let Opus match a place to a Maps entry when no name matches in code

Status: Accepted · Date: 2026-12-23 · Plan: `docs/plans/0018-city-travel-guide/plan.md`

Adds a step to ADR-0016, which stays accepted.

## Context
A Maps entry belongs to a place when one name contains the other (BR-021). In the Amsterdam guide of 2026-12-23, 7 places had no Maps link. For 6 of them Google had returned the right entry, and the name check rejected it:
- "Albert Cuyp Markt" for Albert Cuyp Market (Albert Cuypmarkt);
- "Le Laboratoire SIX 7" for Le Laboratoire SIX7;
- "Pancakehouse Upstairs" for Upstairs Pancakes (Pannenkoekenhuis Upstairs);
- "Firma Ad Straathof Marktbakkerij" for Bakery Ad Straathof;
- "A. van Wees Tasting Locality" for Proeflokaal A. van Wees;
- "Poffertjes Albert Cuyp" for the Albert Cuyp Market poffertjes stall.

ADR-0016 chose code rules over a Claude check of every link, because that would cost about 70 calls per city and vary between runs. It named a Claude check as the next step if many correct links are lost.

Measured on 2026-12-23 with 15 Opus calls, on Amsterdam and part of Paris: Opus found all 6, and "Paris Montparnasse – Top of the city" for Montparnasse Tower. It picked none for the other 8. Three were places whose entry Google hadn't returned, and 5 were controls with the right entry removed.

## Decision
Chose to ask Opus only when Google returned entries and none matches in code. Opus gets the place's names and the names of Google's entries from the first search. It picks the entry that is the same place, or none when it isn't sure (BR-009). Another branch, a business inside or next to the place, and a place that only serves the same food are not the same place.

The entry it picks then counts as the place's matching entry, so the rest of ADR-0016 applies as it is: a thin entry searches again with the country, and a permanently closed one leaves the place out (BR-008). The names go into the prompt between markers, as data (NFR-002).

Rejected:
- **Ignore spaces in the name check:** free and exact, but it fixes only 2 of the 6.
- **Match on shared words:** "Upstairs" or "Albert Cuyp" alone would also match a neighbor or another stall.
- **Ask Opus about every place:** it costs about 100 calls for Amsterdam instead of about 7, for links that code already gets right.

## Consequences
A city's first run makes about one short Opus call per place that Google finds under another name. The answers are cached with no expiry, and a changed list of Google entries asks again (ADR-0006). A matched place also takes Google's photos and may gain an Instagram link. An Opus answer can now give a wrong link, or remove a place whose picked entry is closed. A failed call leaves the place without a link. Revisit if a wrong link shows up in a guide.
