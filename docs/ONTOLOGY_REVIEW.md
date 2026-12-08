# Ontology and Repository Review

**Date:** 2026-12-08, updated 2026-12-09 · **Releases:** 1.2.0 and 2.0.0 · **Upstream:** changemappers @ `a570dc3`

This review compares the modelling approach and repository structure with current practice for open knowledge graphs. Section 2 lists what release 1.2.0 fixed. Section 3 lists the gaps the review found next, and section 4 records how release 2.0.0 addressed each of them. Section 5 lists what remains open.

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

## 3. Gaps found after 1.2.0, in priority order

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

## 4. What 2.0.0 changed

| Gap | Resolution |
|---|---|
| 3.1 Parallel model descriptions | The model is a LinkML schema in `ontology/schema/`. `scripts/generate_artifacts.py` generates the JSON Schemas, JSON-LD context, SHACL shapes, OWL and class reference; CI fails on any stale output, and `linkml-lint` runs clean. `api/graph/schema.json` and `api/endpoints/` were removed. |
| 3.2 Semantic layer | Every data file carries an `@context`. Classes and slots map to schema.org, ORG, PROV-O, DCAT, SKOS, Dublin Core, ESCO and SOSA. Each class keeps its own `cm:` IRI with an exact or close match, because the local definitions are narrower or broader than the external terms. All IRIs use `https://w3id.org/changemappers/`, and the redirect is ready to register (`w3id/`). The build exports the graph as N-Triples, and CI validates it against the SHACL shapes. |
| 3.3 Classifications as types | The 7 concept-like entity types were removed. RDG goals and domains, functions and scales are SKOS concept schemes, referenced by id in JSON and by concept IRI in RDF. Functions and scales stay opendata-only for now; `function_ids` (Initiative, Organization) and `scale_id` (Initiative) can refer to them. |
| 3.4 Competency questions | 14 questions in `ontology/competency/questions.yaml`, run in CI as SPARQL ([list](COMPETENCY_QUESTIONS.md)). Ten are answered today. Four are marked as gaps, which makes the next relationships to populate explicit: `addresses` and `implements` for initiatives, `scale_id`, organizations with `collaborates_with`, and `requires` from tactics to skills. |
| 3.5 Multilingual records | Records keep English in their fields and other locales under `translations`. In RDF these become language-tagged literals, and the SHACL shapes allow one value per language. Coverage: causes and patterns (es, hu), skills (134 with es and hu), initiatives and events (es). |
| 3.6 Upstream naming drift | Measured: for 28 of 30 goals the content record describes a different goal than the canonical taxonomy under the same id, which is more than a naming issue. [docs/upstream/rdg-title-drift.md](upstream/rdg-title-drift.md) lists them, regenerates on every sync, and proposes the steps for the app. |
| 3.7 Source data quality | All 146 story → tactic references link. The seven mismatches cited tactics missing from the local catalog, so six were added (#166–#171) and the citations corrected; the build now fails on any unresolved reference. The three duplicate patterns are linked with `relates_to`. `examples/` validates in CI. The `geo/` layers referenced no published record and moved to `examples/geo/`. The hand-written `docs/entities/` pages were replaced by generated ones. |
| Hungarian initiatives | The Hungarian `initiatives.json` turned out to be a separate catalog, not a translation. It is now built as 21 initiatives and 20 events of its own. |
| Structure (old section 5) | `md/`, `research/` and `html/` moved into `docs/` and `visualizer/`. `datapackage.json` (Frictionless v2) accompanies the DCAT catalog. A weekly workflow checks for upstream drift. |

## 5. What remains open

These items need someone outside this repository; [docs/upstream/](upstream/README.md) sets out the proposals for the app.

- **Register the w3id redirect.** Submitting `w3id/.htaccess` to perma-id/w3id.org needs a maintainer's GitHub account. Until it is merged, the IRIs are stable but do not resolve.
- **Upstream drift check needs a token.** The app repository is private, so the weekly workflow needs an `UPSTREAM_TOKEN` secret with read access; without it the workflow skips.
- **RDG goal meanings (3.6)**: the app maintainers decide which description is authoritative for each id.
- **Functions and scales**: maintained here until the app adopts them; the proposal says how.
- **Populate the gap competency questions** with records from the app or contributors.
- **Kept as they are, on purpose:** the learning program titled in Japanese keeps the slug `program-48` (from its source row), because a romanized slug would be a guess; a maintainer who reads Japanese can add one, with a crosswalk entry if the id changes. The event dated only "2026 April (expected)" has no `start_date`, because the schema needs a full date; the source text stays in `extensions`. Hungarian-catalog events with only estimated dates keep them in `extensions` for the same reason.

## References

1. LinkML generators: https://linkml.io/linkml/generators/ · LinkML and RDF: https://linkml.io/linkml/data/rdf
2. W3C, Data Catalog Vocabulary (DCAT) Version 3, Recommendation 22 August 2024: https://www.w3.org/TR/vocab-dcat-3/
3. W3C, SKOS Simple Knowledge Organization System Reference: https://www.w3.org/TR/skos-reference/
4. W3C, PROV-O: The PROV Ontology: https://www.w3.org/TR/prov-o/
5. W3C, The Organization Ontology: https://www.w3.org/TR/vocab-org/ · schema.org: https://schema.org/
6. Permanent Identifiers for the Web (w3id.org): https://w3id.org/ · https://github.com/perma-id/w3id.org
7. Keet & Khan, Discerning and Characterising Types of Competency Questions for Ontologies (2024), on NeOn's use of competency questions: https://arxiv.org/abs/2412.13688
8. Data Package standard v2: https://datapackage.org/standard/data-package/
