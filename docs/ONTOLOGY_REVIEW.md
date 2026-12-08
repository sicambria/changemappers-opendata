# Ontology and Repository Review

**Date:** 2026-12-08 · **Release:** 1.2.0 · **Upstream:** changemappers @ `1f89afd`

This review compares the modelling approach and repository structure with current practice for open knowledge graphs. Section 2 lists what release 1.2.0 fixed, and section 3 lists what remains, in priority order. One decision belongs to the maintainers: whether to adopt LinkML as the single source of truth (section 4).

## 1. Where the repository stood

| Area | State before 1.2.0 | Effect |
|---|---|---|
| Sync with the app | 2 of 11 English upstream files were identical. Spanish and Hungarian were absent. Causes used 59 retired slugs. | Consumers received outdated content and had no way to detect it. |
| RDG taxonomy | `domain-1`/`rdg-1` ids with an older title set (for example "Foundations of Human Development"). | The ids did not match the app's canonical `D1`/`RDG01`, so a join between the two failed. |
| Sources of truth | Ontology YAML, JSON Schema, `catalog/entities.yml`, `api/graph/schema.json`: four overlapping descriptions of the model. YAML and Schema disagreed on 674 fields. | Drift was repaired by one-off "fix" and "reconcile" scripts, which reported 73% alignment at best. |
| Relationship rules | `allowed_from`/`allowed_to` named 47 classes that do not exist (Person, Campaign, Venue and others). | Domain and range could not be enforced. |
| Data | 9 of 20 entity files and every relationship file were invented samples with placeholder ids. 248 of 249 relationships were dangling. Skills held 1 placeholder record. | The published graph had almost no real edges. |
| Catalog | It listed datasets and download URLs that do not exist. | Users who followed the catalog reached nothing. |
| CI | The schema step matched no files and ignored errors. The JSON check never failed. The taxonomy validator fell back to hard-coded values. | Every check passed whatever the data contained. |
| Provenance | Timestamps came from the moment the transform ran. There was no source commit and no checksums. | Every rebuild changed every record, and records could not be traced to their source. |

## 2. What 1.2.0 changed

- **Upstream mirror with a manifest.** `scripts/sync_upstream.py` copies `docs/data/<locale>/*.json` from upstream `HEAD` (never the working tree). It records the commit plus a sha256 and last-modified date for each file. `--check` verifies the mirror offline, and with `--upstream` it also compares against the live repository.
- **Generated taxonomy.** The RDG domains, goals, social causes and legacy aliases are parsed from the app's `src/lib/taxonomy/index.ts`, which the app's own taxonomy document names as the authority. From them the script emits YAML, a **SKOS** concept scheme with `prefLabel`/`altLabel` in en/es/hu and `broadMatch`/`relatedMatch` from causes to goals, and a Markdown table.
- **Deterministic build.** Ids are UUIDv5 over stable keys, and timestamps come from the upstream commit history. Every record carries `source` and `source_record_id`, so a rebuild with unchanged inputs is byte-identical, and CI checks this.
- **Lossless mapping.** Source fields the ontology does not model yet are kept under `extensions` rather than dropped. Before, for example, metamodels lost 18 of 20 fields.
- **One validator, which can fail.** `scripts/validate.py` covers JSON Schema with format checks, referential integrity, domain and range per relationship type, RDG id references, duplicate ids and slugs, and field-for-field alignment between the ontology and the schemas.
- **Honest data boundary.** Invented records moved to `examples/`. The catalog is generated as **DCAT** with **PROV** derivation and **SPDX** checksums.

## 3. Remaining gaps, in priority order

### 3.1 Two hand-maintained model descriptions (high)
The YAML ontology and the JSON Schemas are now aligned and CI-checked, but they are still maintained by hand in parallel. `api/graph/schema.json` and `api/endpoints/*.json` are further descriptions that no check covers. Current practice is a single schema language that generates every artifact. **LinkML** [1] is the established choice for this kind of data: one YAML model generates JSON Schema, a JSON-LD context, SHACL/ShEx shapes, OWL, Python and TypeScript classes, and documentation. Use SHACL for validating RDF data; OWL's open-world semantics suits reasoning rather than structural validation [1]. See section 4.

### 3.2 No semantic layer for the data (high)
Records are plain JSON with `snake_case` keys and `https://changemappers.org/...` identifiers, and those identifiers do not resolve. Current practice:
- publish a **JSON-LD `@context`** so every record is also RDF;
- reuse established vocabularies instead of minting every term [3][4][5]: schema.org (`Organization`, `Event`, `Place`, `CreativeWork`), **W3C ORG** for organizations and membership, **PROV-O** for provenance, **SKOS** for every classification, and **DCAT 3** (W3C Recommendation, August 2024 [2]) for the catalog;
- give identifiers persistent, resolvable IRIs, for example a `w3id.org/changemappers/` redirect, with content negotiation. w3id.org only redirects; it hosts nothing [6].

### 3.3 Classification schemes modelled as entity types (medium)
Domain, Subdomain, Function, Scale, Sector, Topic and Phase are defined as entity types with full record schemas. Three of them also exist as taxonomies in `ontology/taxonomies/`. Classifications are better modelled as SKOS concept schemes, which the RDG taxonomy now is, and referenced from records by concept IRI. That would remove 7 near-empty entity types and one source of duplication. The `scales` and `functions` taxonomies are still opendata-only, and nothing in the app uses `neededFunctions` any more. Decide whether to retire them or to move them upstream.

### 3.4 Competency questions and scope (medium)
The ontology declares 35 types, of which 11 have data. Ontology engineering methods start from the questions the graph must answer. NeOn uses competency questions both to scope an ontology and to validate it [7]. An example: *which tactics did movements addressing RDG22 use, and where?* Writing 10–20 such questions would show which of the 24 empty types matter and which relationships to populate first. Today only `uses` (story → tactic) has real edges.

### 3.5 Multilingual records (medium)
The upstream content exists in en, es and hu, but entity records are built from English only. Two options fit current practice: JSON-LD language maps (`"name": {"en": …, "hu": …}`), or one record per id with per-locale label properties. The taxonomy already does this through SKOS labels.

### 3.6 Upstream naming drift (low, upstream)
The app's own content catalog (`docs/data/*/causes.json`) still uses the older RDG titles. Its taxonomy document already records this. This repository mirrors upstream faithfully, exposes the canonical titles alongside the content titles, and maps through `primaryRdgId`. The fix belongs in the app.

### 3.7 Source data quality (low)
- In `data/sources/systemic-change-stories.json`, 7 tactic references cite a number whose tactic has a different name. These links are skipped rather than guessed.
- One learning program has a non-Latin title and gets the slug `program-48`.
- One event has only an approximate date, so it has no `start_date`.
- Three patterns (Flash Mobs, Sanctuary Spaces, Social Ostracism) appear both in the upstream grassroots patterns and in the local tactics. They are separate records at different levels of detail. Link them, for example with `relates_to` (or `skos:closeMatch` once patterns become concepts), rather than merging them.
- The records in `examples/` do not validate against current schemas.
- `geo/layers/*.geojson` have not been reviewed against the data and may reference the moved sample records.
- The prose pages in `docs/entities/*.md` are hand-written and are not checked against the ontology.

## 4. Decision for maintainers: adopt LinkML?

**Recommended: yes, in one step, not partially.** Convert `ontology/entities/*.yml` and `ontology/relationships/*.yml` into a LinkML schema, generate `schemas/` and a JSON-LD context from it, and delete the hand-maintained JSON Schemas, `api/graph/schema.json` and `api/endpoints/*.json`. The alignment check in `scripts/validate.py` makes the conversion safe to verify, because both sides are currently identical.

The conversion touches every file in `ontology/` and `schemas/`, so it is a project decision rather than a fix. Done halfway, it would leave three sources of truth instead of two.

## 5. Repository structure: assessment

The `data/` / `ontology/` / `schemas/` / `catalog/` split matches common open-data repositories, and dual licensing (CC-BY-SA data, AGPL code) is appropriate. Release 1.2.0 adds the conventions that were missing: a clear line between mirrored, maintained and generated data; a generated catalog; deterministic builds that CI verifies; and a crosswalk for identifiers that changed. The remaining structural improvements:
- `md/`, `html/` and `research/` are loose content outside any pipeline. Move them to `docs/` or publish them as datasets.
- Package releases as a **Frictionless Data Package** (`datapackage.json`, v2 [8]) in addition to DCAT, which is the format most tabular consumers expect.
- Add a scheduled workflow that runs `sync_upstream.py --check --upstream` against the app repository, so drift is detected without waiting for a manual sync.

## References

1. LinkML generators: https://linkml.io/linkml/generators/ · LinkML and RDF: https://linkml.io/linkml/data/rdf
2. W3C, Data Catalog Vocabulary (DCAT) Version 3, Recommendation 22 August 2024: https://www.w3.org/TR/vocab-dcat-3/
3. W3C, SKOS Simple Knowledge Organization System Reference: https://www.w3.org/TR/skos-reference/
4. W3C, PROV-O: The PROV Ontology: https://www.w3.org/TR/prov-o/
5. W3C, The Organization Ontology: https://www.w3.org/TR/vocab-org/ · schema.org: https://schema.org/
6. Permanent Identifiers for the Web (w3id.org): https://w3id.org/ · https://github.com/perma-id/w3id.org
7. Keet & Khan, Discerning and Characterising Types of Competency Questions for Ontologies (2024), on NeOn's use of competency questions: https://arxiv.org/abs/2412.13688
8. Data Package standard v2: https://datapackage.org/standard/data-package/
