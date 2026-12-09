# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Part of [changemappers.org](https://changemappers.org/) — Mapping pathways to regenerative futures**

---

## [Unreleased]

### Changed
- **RDG goal titles follow the published framework.** The 30 goals keep their ids (`RDG01`–`RDG30`) but now carry the published titles and slugs, with two renames: RDG 3 is "Inner and Relational Maturation" and RDG 4 is "Developmental and Distributed Leadership". The previous titles came from an alternative set in the Goals Explorer's hidden metadata. Re-synced from the Changemappers application; the title-drift report is now empty. See `docs/rdg/DECISIONS-2026-12-harmonization.md`.

### Added
- **RDG v0.4 candidate concepts**: nine concepts from the alternative title set, kept as sub-themes of published goals and published as the SKOS scheme `rdg-v04-candidates` (source: `ontology/taxonomies/rdg-v04-candidates.yml`).
- **RDG AI Analysis Master Specification 1.1.0** in `docs/rdg/`, which is now its primary home, with the harmonization decision record.

## [2.0.0] - 2026-12-09

### Changed — breaking
- **The ontology is now a LinkML schema** (`ontology/schema/`), the single source of truth. JSON Schemas (`schemas/`), a JSON-LD context, SHACL shapes, OWL and the class reference (`docs/ontology/`) are generated from it by `scripts/generate_artifacts.py`, and CI fails when any of them is stale. `ontology/entities/*.yml`, `ontology/relationships/*.yml`, `schemas/utilities/`, `scripts/generate_relationship_schemas.py` and the hand-written `docs/entities/*.md` were removed.
- **Persistent identifiers**: schemas, context, ontology terms and records use `https://changemappers.org/opendata/` (records: `…/id/<uuid>`, terms: `…/ontology/<Term>`). Every data file carries an `@context`, so records are JSON-LD.
- **Vocabulary reuse**: classes and slots map to schema.org, W3C ORG, PROV-O, DCAT, SKOS, Dublin Core, ESCO and SOSA. Each class keeps its own `cm:` IRI and declares the external term as an exact or close match.
- **Classifications are SKOS concept schemes, not entity types**: Domain, Subdomain, Function, Scale, Sector, Topic and Phase were removed (35 → 28 entity types). RDG goals and domains, functions and scales are referenced by concept id (`RdgGoalEnum`, `RdgDomainEnum`, `FunctionEnum`, `ScaleEnum`). Functions and scales are published as SKOS in `ontology/taxonomies/`.
- Relationship records require `source_type` and `target_type`; each type restricts them to its allowed classes.
- Stories: the free-text outcome moved from `outcomes` (an id list) to `result`.
- `api/graph/schema.json` and `api/endpoints/*.json` were removed. They were unchecked hand-written drafts; the API serves its own OpenAPI description.
- Repository layout: `md/` → `docs/knowledge/`, `research/` → `docs/research/`, `html/` → `visualizer/pages/`, `geo/` → `examples/geo/` (its features referenced no published record).

### Added
- `data/rdf/changemappers.nt`: all records and relationships as RDF (14.4k triples), validated against the SHACL shapes in CI (`scripts/check_shacl.py`).
- Competency questions (`ontology/competency/questions.yaml`, [docs/COMPETENCY_QUESTIONS.md](docs/COMPETENCY_QUESTIONS.md)): 14 SPARQL queries that CI runs over the graph. Ten are answered by today's data; four mark gaps and say what data would answer them.
- Translations: skills (Spanish and Hungarian, 134 records), causes, patterns, initiatives and events carry `translations` from the upstream locales; in RDF they are language-tagged literals.
- 3 `relates_to` links between patterns that two source datasets describe under the same name (Flash Mobs, Sanctuary Spaces, Social Ostracism).
- All 146 story → tactic references now link (was 139). Seven cited a number belonging to another tactic, because the tactic itself was missing from `data/sources/systemic-change-patterns.json`. Six tactics were added there (#166–#171, described from the stories that cite them) and the citations corrected; the build now stops on any reference it cannot resolve.
- The Hungarian `initiatives.json`, a separate catalog of ecovillages and 2026–2027 events, is built as its own records: 21 initiatives and 20 events with websites and coordinates (initiatives 62 → 83, events 21 → 41). Nagyszékely, present in both catalogs, is merged.
- `docs/upstream/`: proposals for the app, including a generated table of the RDG goals whose content describes a different goal than the canonical taxonomy (28 of 30), and the case for moving functions and scales upstream.
- `datapackage.json`: Frictionless Data Package (v2) with sizes and sha256 hashes, validated in CI.
- `.github/workflows/upstream-drift.yml`: weekly check that the mirror still matches the app repository (needs an `UPSTREAM_TOKEN` secret).
- `redirects/`: nginx rules that make the `https://changemappers.org/opendata/` identifiers resolve, with the JSON-LD context served as `application/ld+json`.
- `linkml-lint` in CI; every class and slot has a description.

### Fixed
- The program titled in Japanese gets the slug `saisei-nogyo-nyumon-kosu` instead of `program-48`; its id changed, see `data/crosswalks/programs-1.2-to-2.0.json`.
- Events gain `start_period` (`YYYY` or `YYYY-MM`) for dates known only to the month; 5 events use it.
- All `examples/` records validate: placeholder ids became UUIDs, required fields were filled, values outside the enums were mapped (originals kept in `extensions`), and each relationship type has at least one example. CI now validates examples on every run.
- `docs/DATA_DICTIONARY.md` listed relationship types and enums that do not exist; it now explains how to read the records and links to the generated reference. `docs/taxonomies/functions.md` and `scales.md` described removed entity types and are now generated from the taxonomy files.

---

## [1.2.0] - 2026-12-08

### Changed — breaking
- **Synced with the Changemappers application** (commit `1f89afd`). All content datasets in `docs/data/{en,es,hu}/` are mirrored byte-for-byte in `data/upstream/changemappers/`, with a manifest of commit and sha256 per file. Previously only 2 of the 11 English files were identical, and the Spanish and Hungarian files were absent.
- **RDG taxonomy realigned to the canonical ids**: domains are `D1`–`D5`, goals `RDG01`–`RDG30` with their official titles. `ontology/taxonomies/domains.yml` is now generated from the app's taxonomy module and adds the 20 social causes/topics and the legacy key aliases. A SKOS version is in `ontology/taxonomies/rdg.skos.jsonld`.
- **Causes**: 59 → 50 records, following upstream. Each cause now carries `primary_rdg_id`, `cross_rdg_ids`, `domain_ids` and `category` (`rdg-goal`, `social-cause` or `topic`). Retired slugs are mapped in `data/crosswalks/causes-1.1-to-1.2.json`.
- **Invented sample records moved out of `data/`** into `examples/`: actors, organizations, projects, locations, indicators, metrics, impacts, outcomes, methodologies, the previous initiatives, events and practices, and all relationship files. Their identifiers were placeholders and 248 of 249 relationships pointed at records that did not exist.
- `data/legacy/` replaced by `data/upstream/changemappers/` (mirrored) and `data/sources/` (maintained here).
- `catalog/datasets.yml`, `catalog/entities.yml` and `catalog/relationships.yml` were removed. They described datasets and URLs that do not exist and duplicated the ontology. `catalog/datasets.jsonld` (DCAT, generated) replaces them.

### Added
- Entities built from upstream datasets that were not imported before: initiatives (62) and events (21) from `initiatives.json`, grassroots change patterns (50) and power patterns (50), practice cards (8). Skills now hold all 300 competencies; previously 1 placeholder record.
- 139 `uses` relationships (story → tactic), taken from the tactic references in the change stories.
- `scripts/sync_upstream.py`, `scripts/build_entities.py` (replaces `transform_legacy.py`; deterministic ids and timestamps), `scripts/validate.py` (replaces the three hand-written validators).
- Validation of relationship domain and range, RDG references, and ontology/schema alignment. Common record fields: `source`, `source_record_id`, `extensions`.
- `docs/DATA_DICTIONARY.md` documents which field values the build sets, as opposed to values taken from the source.
- `html/grassroots-change-patterns.html` (now `visualizer/pages/`) loads its data from the upstream mirror instead of an inline copy.

### Fixed
- CI could not fail: the schema step matched no files and ignored errors, and the JSON check never set a failing exit code. One workflow now runs the sync check, the build check, full validation and an API smoke test.
- 47 undefined class names in relationship `allowed_from`/`allowed_to` (such as Person, Campaign, Venue) mapped to defined entity types.
- Ontology YAML and JSON Schemas disagreed on 674 fields; they now match and CI keeps them matched.
- API: `/v1/search`, `/v1/graph/{id}` and `/v1/taxonomies` were unreachable because the generic entity route matched first. The graph endpoint now follows relationship records, and stories show their titles.
- `.kilo/` was tracked even though it is ignored.

### Removed
- `scripts/fix_schemas.py`, `scripts/reconcile_schemas.py`, `scripts/validate_schemas.py`, `scripts/validation/validate_schema.py`, `scripts/validation/validate_relationships.py`, `scripts/validation/validate_taxonomy.py`, `.github/workflows/data-validation.yml`.

---

## [1.1.0] - 2026-04-09

### Added

#### Schema Completion
- Reconciled all 35 entity JSON schemas with ontology YAML definitions
- Generated 20 relationship type schemas from ontology definitions
- Created schema validation and fix scripts (`scripts/validate_schemas.py`, `scripts/fix_schemas.py`)
- Enum values now align with ontology definitions

#### Data Import
- Transformed 434 legacy records to canonical format
- 8 legacy files transformed: tools, causes, patterns, stories, frameworks, traditions, programs, skills

#### API Implementation
- FastAPI-based REST API with read-only GET endpoints
- Entity endpoints: `/v1/{entity_type}`, `/v1/{entity_type}/{id}`
- Search endpoint: `/v1/search` with full-text search
- Graph traversal endpoint: `/v1/graph/{entity_id}`
- Taxonomies endpoint: `/v1/taxonomies`
- Health check: `/v1/health`
- Automatic OpenAPI documentation at `/v1/docs`

#### Geographic Data
- 8 GeoJSON layers available in `geo/layers/`

#### Scripts
- `scripts/validate_schemas.py` - Audit schema-ontology alignment
- `scripts/fix_schemas.py` - Apply ontology-based fixes
- `scripts/generate_relationship_schemas.py` - Generate relationship schemas
- `scripts/transform_legacy.py` - Transform legacy data

---

## [1.0.0] - 2024-01-15

### Added

#### Ontology
- Initial ontology definitions for 35 entity types across 6 categories
- Initial relationship types for 20 relationship types across 6 categories
- Taxonomy definitions for changemaker archetypes and classifications
- Meta-archetype system framework documentation

#### Data Structure
- Repository structure with organized directories for:
  - `data/` - Core datasets (entities, relationships)
  - `ontology/` - Entity and relationship type definitions
  - `schemas/` - JSON Schema validation schemas
  - `api/` - API specifications and endpoints
  - `catalog/` - Data catalog and metadata
  - `docs/` - Documentation
  - `geo/` - Geographic data and boundaries
  - `md/` - Knowledge base (archetypes, practices)
  - `scripts/` - Data processing scripts
  - `research/` - Research outputs and analysis

#### Documentation
- README.md with project overview and quick start guide
- LICENSE file with dual licensing (CC-BY-SA 4.0 for data, AGPL v3 for code)
- CONTRIBUTING.md with contribution guidelines
- CODE_OF_CONDUCT.md based on Contributor Covenant
- CHANGELOG.md for version history

#### Archetype Frameworks
- Meta-archetype system documentation (`00_meta_archetype_system.md`)
- Change network archetypes (12 movement types)
- Transition-temporal archetypes
- Organizational archetypes
- Resource archetypes
- Knowledge archetypes
- Scale archetypes
- Failure archetypes
- Relationship archetypes

#### Practice Documentation
- "The Architecture of Grassroots Transformation Nonviolent"
- "Reconnecting with the More-Than-Human World"

#### GitHub Infrastructure
- Issue templates for bug reports, feature requests, and data contributions
- Pull request templates
- GitHub Actions workflows for validation

### Security

- Data validation requirements for all contributions
- Source citation requirements for all data
- Privacy guidelines for personal information
- Code of Conduct enforcement procedures

---

## Version History Summary

| Version | Date | Description |
|---------|------|-------------|
| 1.1.0 | 2026-04-09 | MVP: Schema completion, data import, FastAPI implementation |
| 1.0.0 | 2024-01-15 | Initial release with ontology, documentation, and archetype frameworks |

---

## Upcoming Features

The following are planned for future releases:

### [1.2.0] - Planned
- Search and query API enhancements
- Data quality dashboard
- Automated data validation CI/CD
- Bulk import tools
- Write operations (POST/PUT/DELETE)

### [2.0.0] - Planned
- Graph database integration
- Real-time collaboration features
- Advanced relationship mapping
- Integration with changemappers.org platform

---

## How to Contribute to This Changelog

When submitting a pull request, please add an entry to the `[Unreleased]` section (or create it if it doesn't exist) describing your changes. Use the following categories:

- `Added` for new features
- `Changed` for changes in existing functionality
- `Deprecated` for soon-to-be removed features
- `Removed` for now removed features
- `Fixed` for any bug fixes
- `Security` for vulnerability fixes

---

*Changelog maintained by the Changemappers team*
*https://changemappers.org/*
