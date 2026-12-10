# ADR-0005: Research each section with a fixed list of searches

Status: Superseded by ADR-0010 · Date: 2026-12-07 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
ADR-0001 fixes the research steps, and S03 gave each section one English search plus its translation into the city's language (FR-024, FR-025). In S05, the Amsterdam must-include evals (AC-003, NFR-003) failed 3 of 3 runs for attractions, sunset spots, bars and neighborhoods. The spec was amended (BR-012, A-025). Even so, in one diagnostic run on 2026-12-07 some required items sat at the edge of their section's limit: Dam Square ranked 14th and cycling 12th in attractions (limit 15), and Centrum 6th in neighborhoods (limit 6). Items that close to the limit can drop out of a single run. Each search reads at most 15 websites (FR-024), so reaching more sources needs more searches.

## Decision
Chose a fixed list of English searches per section over one search per section, because one search left required items too close to their section's limit. Each search names only the kinds of things the spec asks for, never a specific place, so it works for any city instead of steering toward Amsterdam's test list:
- **Attractions:** "top things to do in {city}" and "famous landmarks in {city}" (FR-010: must-dos and the most famous places).
- **Neighborhoods:** "best neighborhoods to explore in {city}" and "where to stay in {city}".
- **Every other section:** keeps its one search.

Each search also runs in the city's language (FR-025). A page (same URL) found by more than one search of a section is read once and counts once.

Rejected:
- **Searches that name the must-include items:** this tunes the agent to the Amsterdam test (Q-003).
- **Follow-up searches chosen by the model:** this breaks ADR-0001's repeatable runs.
- **More than 15 websites per search:** this breaks FR-024.

## Consequences
Each section draws on more sources without changing the reading or ranking steps. The searches are data in `sections.py`, so tuning them is a one-line change that the evals check. The place sections now run 16 searches per guide instead of 12. That reads about 60 more pages and adds cost and time: at S05, an eval run costs about $3–5, takes 13–20 minutes and uses 48 Tavily credits. Only the same page counts once, so a website whose different pages answer two searches counts as two sources. Revisit if a section still misses must-include items, or if other cities (Q-003) show that the searches favor one kind of item.
