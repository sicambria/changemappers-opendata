# Proposals for the Changemappers app

This repository mirrors the app's content and never edits it. Some issues can only be resolved in the app. They are collected here, each written so an app maintainer can act on it directly. The maintainers decide whether and how to take them up.

## 1. RDG goal titles and meanings differ between content and taxonomy

28 of the 30 RDG goal records in `docs/data/<locale>/causes.json` describe a different goal than the canonical taxonomy (`src/lib/taxonomy/index.ts`) under the same id. [rdg-title-drift.md](rdg-title-drift.md) lists them. That table regenerates on every sync, so it shows the current state.

## 2. Adopt the functions and scales taxonomies

Causes in the app have a `neededFunctions` field, but it is empty in every locale, and the app has no list of functions or scales. This repository maintains both as SKOS concept schemes:

- [functions](../taxonomies/functions.md): 9 organizational functions, ids such as `education-training`, `policy-advocacy`
- [scales](../taxonomies/scales.md): 5 levels, `scale-1` (Individual) to `scale-5` (Global)

Suggested change: add both lists to the app's taxonomy module with these ids. Then `neededFunctions` can hold function ids, and initiatives can carry a `scale`. Once that is done, this repository would mirror the lists from upstream like the RDG taxonomy, and `ontology/taxonomies/functions.yml` and `scales.yml` would become generated files. Until then they are maintained here, and the ontology already accepts `function_ids` and `scale_id`.

## 3. Name the Hungarian initiatives file for what it is

`docs/data/hu/initiatives.json` is not a translation of the English and Spanish files. It is a separate catalog of ecovillages and changemaker events for 2026–2027. This repository now builds it as its own records (21 initiatives, 20 events; Nagyszékely, which appears in both catalogs, is merged). A distinct file name, for example `ecovillages.json`, with English and Spanish versions would make its role clear to every reader of the app's data.

## 4. Data that would answer the open competency questions

Four [competency questions](../COMPETENCY_QUESTIONS.md) are marked as gaps. They would become answerable with: links from initiatives to the causes they address and the tactics they use; a scale for each initiative; organization records with their collaborations; and links from tactics to the skills they require.
