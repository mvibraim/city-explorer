# ADR-0003: Use Tavily for search and Google Places for place data

Status: Superseded by ADR-0015 · Date: 2026-12-07 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
Each search reads at most 15 websites in English or the local language (FR-024, FR-025). Items need photos (FR-005, FR-008, FR-012). Places need their own Google Maps entry (FR-009, BR-009), and permanently closed places must be dropped (BR-008). An Instagram profile is linked only when it clearly belongs to the place (BR-009). Many sites, such as TripAdvisor and Instagram, block automated reading.

## Decision
Chose Tavily (`langchain-tavily`) over Brave Search plus our own page fetching. One Tavily call returns up to 15 results with each page's cleaned text (`max_results=15`, `include_raw_content`), and it can return image results for dishes, activities and events. That removes our own fetching and HTML cleaning code.

Chose the Google Places API (New), called with `httpx`, over unverified Google Maps search links. A Text Search returns the place's own `googleMapsUri`, its photos, its `businessStatus` and its `websiteUri`. An Instagram link is taken only from the place's own website.

API keys `TAVILY_API_KEY` and `GOOGLE_MAPS_API_KEY` are read from `.env`.

## Consequences
The code stays small, and each link or photo comes from a source that identifies the place. The Google key needs a Cloud project with billing turned on. Google requires showing the photographer credit next to its photos. A guide uses roughly 50–100 Tavily credits, so running evals in every task will probably need a paid Tavily plan. Sites that block Tavily still give fewer sources. Revisit if Tavily misses key sources for a city, its price changes, or Google's free monthly usage no longer covers normal use.
