# Changemappers Open Data

[![License: CC-BY-SA 4.0](https://img.shields.io/badge/Data-CC--BY--SA%204.0-blue.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![License: AGPL v3](https://img.shields.io/badge/Code-AGPL%20v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![CI](https://github.com/sicambria/changemappers-opendata/actions/workflows/ci.yml/badge.svg)](https://github.com/sicambria/changemappers-opendata/actions/workflows/ci.yml)
[![Website](https://img.shields.io/badge/Changemappers-Open_Data_Hub-blue)](https://changemappers.org/opendata/)

**Part of [changemappers.org](https://changemappers.org/) — Mapping pathways to regenerative futures**

---

## Overview

Changemappers Open Data publishes the knowledge base behind [changemappers.org](https://changemappers.org/) as open, validated, machine-readable data: causes mapped to the Regenerative Developmental Goals (RDGs), change patterns, stories, skills, learning programs, traditions, frameworks, tools, initiatives and events.

The repository contains:

- **An ontology** written in [LinkML](https://linkml.io/) (`ontology/schema/`): 28 entity types and 20 relationship types. JSON Schemas, a JSON-LD context, SHACL shapes, OWL and the [class reference](docs/ontology/README.md) are all generated from it.
- **Classification schemes as SKOS**: the RDG taxonomy (5 domains, 30 goals), organizational functions and scales (`ontology/taxonomies/`).
- **962 entity records** across 11 populated types, 146 story→pattern and 3 pattern→pattern relationships (`data/entities/`, `data/relationships/`), with Spanish and Hungarian names where upstream provides them.
- **A knowledge graph**: every record as RDF (`data/rdf/changemappers.nt`), validated against the SHACL shapes and queried by [competency questions](docs/COMPETENCY_QUESTIONS.md).
- **A byte-identical mirror** of the Changemappers application's content datasets in English, Spanish and Hungarian (`data/upstream/changemappers/`).
- **A DCAT catalog** (`catalog/datasets.jsonld`) and a **Frictionless Data Package** (`datapackage.json`), both with provenance.

Some issues can only be fixed in the Changemappers app; [docs/upstream/](docs/upstream/README.md) collects them as proposals.

Identifiers are persistent IRIs under `https://changemappers.org/opendata/`; the nginx rules that make them resolve are in [`redirects/`](redirects/README.md).

---

## How the data flows

```
changemappers app (docs/data/<locale>/*.json, src/lib/taxonomy/index.ts)
        │  scripts/sync_upstream.py   (mirror at upstream HEAD + MANIFEST.json with commit and sha256)
        ▼
data/upstream/changemappers/  ──►  ontology/taxonomies/{domains.yml, rdg.skos.jsonld}, ontology/schema/rdg.yaml,
                                   docs/upstream/rdg-title-drift.md

ontology/schema/*.yaml  (LinkML: the single source of truth for the model)
        │  scripts/generate_artifacts.py
        ▼
schemas/, ontology/generated/{context.jsonld, shapes.shacl.ttl, changemappers.owl.ttl}, docs/ontology/

data/upstream/ + data/sources/  (datasets maintained here)
        │  scripts/build_entities.py  (deterministic ids and timestamps)
        ▼
data/entities/, data/relationships/, data/rdf/changemappers.nt, catalog/datasets.jsonld, datapackage.json
        │  validate.py · check_shacl.py · check_competency.py
        ▼
CI: JSON Schema, referential integrity, domain/range, SHACL, competency questions, Data Package
```

Everything under `data/upstream/`, `data/entities/`, `data/relationships/`, `data/rdf/`, `schemas/`, `ontology/generated/`, `docs/ontology/`, `catalog/` and `datapackage.json` is generated. To change the model, edit `ontology/schema/` and regenerate; to change upstream content, change it in the Changemappers application and re-sync; to change a dataset maintained here, edit `data/sources/` and rebuild.

```bash
pip install -r requirements.txt
python scripts/sync_upstream.py --upstream ../changemappers   # refresh the mirror from upstream HEAD
python scripts/generate_artifacts.py                          # regenerate schemas, context, shapes, docs
python scripts/build_entities.py                              # regenerate entities, RDF, catalog, datapackage
python scripts/validate.py                                    # validate data and examples
python scripts/check_shacl.py                                 # validate the RDF export
python scripts/check_competency.py                            # run the competency questions
```

---

## Repository Structure

```
changemappers-opendata/
├── api/                    # FastAPI read-only API over data/ (not yet deployed)
├── catalog/datasets.jsonld # DCAT catalog (generated)
├── datapackage.json        # Frictionless Data Package (generated)
├── data/
│   ├── upstream/changemappers/  # mirror of the app's content datasets (generated, never hand-edited)
│   ├── sources/            # datasets maintained in this repository
│   ├── entities/           # canonical entity records (generated)
│   ├── relationships/      # canonical relationship records (generated)
│   ├── rdf/                # the same records as an RDF knowledge graph (generated)
│   └── crosswalks/         # old → new identifier mappings between releases
├── docs/                   # guides, data dictionary, class reference, competency questions, proposals for the app
├── examples/               # invented records (and GeoJSON layers) showing the full model; not real data
├── ontology/
│   ├── schema/             # LinkML ontology: the source of truth
│   ├── generated/          # JSON-LD context, SHACL shapes, OWL (generated)
│   ├── taxonomies/         # RDG, functions and scales (YAML and SKOS)
│   └── competency/         # competency questions as SPARQL
├── schemas/                # JSON Schemas (generated)
├── scripts/                # sync, generation, build, validation and export tooling
├── visualizer/             # browser visualizations
└── redirects/              # nginx rules that make the changemappers.org/opendata/ identifiers resolve
```

---

## Data Catalog

### Populated entity types

| Type | Records | Built from |
|------|--------:|-----------|
| [`cause`](data/entities/causes.json) | 50 | causes.json |
| [`event`](data/entities/events.json) | 41 | initiatives.json (en, and the separate hu catalog) |
| [`framework`](data/entities/frameworks.json) | 16 | metamodels.json |
| [`initiative`](data/entities/initiatives.json) | 83 | initiatives.json (en, and the separate hu catalog) |
| [`pattern`](data/entities/patterns.json) | 271 | grassroots-change-patterns.json, power-patterns.json, systemic-change-patterns.json |
| [`practice`](data/entities/practices.json) | 8 | practice-cards.json |
| [`program`](data/entities/programs.json) | 63 | learning-programs.json |
| [`skill`](data/entities/skills.json) | 300 | regenerative-skills.json |
| [`story`](data/entities/stories.json) | 47 | systemic-change-stories.json |
| [`tool`](data/entities/tools.json) | 48 | open_source_tools.json |
| [`tradition`](data/entities/traditions.json) | 35 | traditions.json |

Records carry `source` (provenance), `source_record_id`, and `extensions` holding source fields the ontology does not model yet. Causes carry `primary_rdg_id`, `cross_rdg_ids` and `domain_ids` from the [RDG taxonomy](docs/taxonomies/domains.md).

### Ontology

The model lives in [`ontology/schema/`](ontology/schema/) as LinkML and reuses established vocabularies: schema.org, W3C ORG, PROV-O, DCAT, SKOS, Dublin Core, ESCO and SOSA. Each class has its own IRI under `https://changemappers.org/opendata/ontology/` and declares its exact or close match in those vocabularies. Every data file carries an `@context`, so each record is also JSON-LD.

**Entity types (28):** Actor, Cause, Citation, Dataset, Event, Framework, Impact, Indicator, Initiative, Location, Media, Metamodel, Methodology, Metric, Narrative, Organization, Outcome, Pattern, Practice, Program, Project, Resource, Skill, Story, Timeline, Tool, Tradition, Transition. Types without records yet are modelled so contributions have a target; [`examples/`](examples/) shows what such records look like. Generated reference pages: [docs/ontology/](docs/ontology/README.md).

**Relationship types (20):** addresses, collaborates_with, contradicts, derives_from, enables, follows, funds, implements, initiates, located_in, measures, occurs_at, part_of, precedes, produces, relates_to, requires, supports, transforms_to, uses. Each restricts its source and target entity types, enforced by both JSON Schema and SHACL. In RDF, a relationship record is a node with its own attributes and also a direct edge (`cm:uses`) between the two entities.

**Classifications** (RDG domains and goals, functions, scales) are SKOS concept schemes, referenced from records by id and from RDF by concept IRI.

**Translations:** records keep English values in their fields and other languages under `translations` (`{"hu": {"name": …}}`); in RDF these become language-tagged literals.

**Competency questions:** [docs/COMPETENCY_QUESTIONS.md](docs/COMPETENCY_QUESTIONS.md) lists the questions the graph should answer and which ones still lack data. For the review behind this design, see [docs/ONTOLOGY_REVIEW.md](docs/ONTOLOGY_REVIEW.md).

---

## API Documentation

### Current Status

> **Note:** The API implementation is available in this repository (`api/` directory) but is not yet deployed to a public endpoint. You can run the API locally using the instructions below.

### Running the API Locally

```bash
# Install dependencies
pip install -r api/requirements.txt

# Run the server
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Access the API documentation
open http://localhost:8000/v1/docs
```

### Available Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/health` | GET | Health check with entity counts |
| `/v1/{entity_type}` | GET | List entities with pagination and filtering |
| `/v1/{entity_type}/{id}` | GET | Get single entity by ID or slug |
| `/v1/search` | GET | Full-text search across entities |
| `/v1/graph/{id}` | GET | Graph traversal with configurable depth |
| `/v1/taxonomies` | GET | List all entity types with counts |

### API Specifications

The running API serves its OpenAPI description at `/v1/openapi.json`.

---

## Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:

- Contributing data
- Contributing code
- Data quality standards
- Pull request process

Please read our [Code of Conduct](CODE_OF_CONDUCT.md) before contributing.

---

## License

This repository uses dual licensing:

### Data License: CC-BY-SA 4.0

All data files (JSON, CSV, and other data formats) are licensed under the Creative Commons Attribution-ShareAlike 4.0 International License.

You are free to:
- Share and redistribute the material
- Adapt, remix, and build upon it

Under the following terms:
- **Attribution** — You must give appropriate credit
- **ShareAlike** — If you remix or transform, you must distribute under the same license

See [LICENSE](LICENSE) for full text or visit https://creativecommons.org/licenses/by-sa/4.0/

### Code License: GNU AGPL v3.0

All code (scripts, API implementations, utilities) is licensed under the GNU Affero General Public License v3.0.

This ensures that:
- You can use, study, and modify the code
- Any modifications must be shared under the same license
- Network use (including SaaS) requires providing source code

See [LICENSE](LICENSE) for full text or visit https://www.gnu.org/licenses/agpl-3.0/

---

## Contact

- **Website:** https://changemappers.org/
- **Open Data Portal:** https://changemappers.org/opendata/
- **Issues:** https://github.com/sicambria/changemappers-opendata/issues

---

*Mapping pathways to regenerative futures*
