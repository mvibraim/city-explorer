# ADR-0015: Use Tavily and Google Places, and find Instagram profiles from the website, then from an Instagram search

Status: Superseded by ADR-0016 · Date: 2026-12-18 · Plan: `docs/plans/0010-city-travel-guide/plan.md`

Amended 2026-12-18, before S03 built it: a probe of Tavily showed that one query, "<English name> <city> instagram", misses places whose English name carries extra words, such as "Picalagartos Sky Bar". Step 2 now searches again with the shortest name, and counts distinct profiles. The decision is otherwise as accepted.

## Context
ADR-0003 chose Tavily for search and Google Places for place data, and took an Instagram link only from the place's own website. The Madrid guide of 2026-12-17 showed Picalagartos Sky Bar with no links. Google had found it as "Picalagartos · Restaurant & Azotea Bar", but the name check rejected it (BR-009). Its website links to two profiles of the group that owns it, azoteagrupo and azoteadelcirculo, so no profile was taken. Its own profile, picalagartosmad, is on no page the agent read. Tavily's page text keeps almost no links (A-051). A place's own profile often has a handle that differs from its name, while its profile name, such as "Picalagartos", stays close to it (FR-032). Instagram blocks automated reading, so the agent can't open a profile to check it.

## Decision
Keep ADR-0003's choices: Tavily (`langchain-tavily`) for web search, with each page's cleaned text and image results, and the Google Places API (New), called with `httpx`, for each place's `googleMapsUri`, photos, `businessStatus` and `websiteUri`. The keys `TAVILY_API_KEY` and `GOOGLE_MAPS_API_KEY` are read from `.env`.

Change how a place's Instagram profile is found, in this order:
1. The place's website, as Google lists it. A site that links to exactly one profile gives that profile, as before. A site that links to several gives the one whose handle matches one of the place's names, when exactly one does (BR-022).
2. When the website gives no profile, a Tavily search limited to instagram.com, `"<English name> <city> instagram"`. A result counts when it is a profile and its profile name, taken from the title Tavily returns, such as "Picalagartos (@picalagartosmad)", or its handle matches one of the place's names or Google's name for it. The place keeps a profile only when exactly one distinct profile counts. When no profile counts, one more search uses the place's shortest name, when it has a shorter one of at least 4 letters or digits, such as "Picalagartos Madrid instagram". Two counting profiles in a search end the lookup with no link (FR-032).

Chose this over three alternatives. Reading links from the pages already searched finds almost nothing, because Tavily's text drops links. Searching for the place's official website when Google lists none would cost a search and a page fetch, and still need a profile on that site. An Opus judge picking among candidates would cost one Claude call per place and be harder to test. Names are compared only in code, so no Tavily title goes into a prompt (NFR-002).

## Consequences
More places get their own Instagram profile, including a restaurant whose group's website links only to the group. Each place found on Google without a profile from its website costs one or two Tavily searches on a city's first run, about 40 to 60 for Madrid, kept for 30 days (ADR-0006). The rule "exactly one match" can still pick a fan account that is named like the place, and Tavily may miss a small place's profile, which then shows no link (BR-009). Revisit if wrong profiles show up in guides, Tavily stops indexing Instagram profiles or changes its title format, or Instagram offers a profile search the agent can use. Revisit the services under ADR-0003's conditions: Tavily misses key sources, its price changes, or Google's free monthly usage no longer covers normal use.
