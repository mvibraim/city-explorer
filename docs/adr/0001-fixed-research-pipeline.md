# ADR-0001: Build the guide with a fixed research pipeline

Status: Accepted · Date: 2026-12-07 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
The agent turns a city name into a ranked PDF guide (`docs/specs/0001-city-travel-guide.md`). The spec already fixes the steps: research every section in English and the local language (FR-024–FR-026), combine source rankings (BR-001, BR-002, BR-011), merge names (BR-003), apply exclusions (BR-005, BR-006, BR-008), then add photos and links. NFR-003 requires every Amsterdam run to include fixed lists of items, so runs must be repeatable. The project is also a course, so each step should be easy to read and test on its own.

## Decision
Chose a fixed pipeline over a tool-calling agent because the spec already defines the steps, the strict Amsterdam test needs repeatable runs, and each step can be tested alone with stubbed services. In this pipeline, Python code runs the same steps for every city, and Claude only makes judgment calls inside a step: reading a page, merging names, writing text. In a tool-calling agent, Claude would choose which searches to run and when to stop.

## Consequences
Runs are repeatable and cheaper. Each step is a plain function that tests can stub, and the order of steps is visible in the code. The agent can't adapt its research to an unusual city by itself: new kinds of research need code changes. Revisit if guides for cities outside Amsterdam keep missing items that only follow-up searches chosen by the model could find.
