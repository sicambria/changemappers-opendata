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

- **An ontology**: 35 entity types and 20 relationship types (`ontology/`), with matching JSON Schemas (`schemas/`).
- **The RDG taxonomy**: 5 domains, 30 goals and the social cause/topic list, as YAML and as SKOS (`ontology/taxonomies/`).
- **915 entity records** across 11 populated types, plus 139 story→pattern relationships (`data/entities/`, `data/relationships/`).
- **A byte-identical mirror** of the Changemappers application's content datasets in English, Spanish and Hungarian (`data/upstream/changemappers/`).
- **A DCAT catalog** with provenance for every dataset (`catalog/datasets.jsonld`).

---

## How the data flows

```
changemappers app (docs/data/<locale>/*.json, src/lib/taxonomy/index.ts)
        │  scripts/sync_upstream.py   (mirror at upstream HEAD + MANIFEST.json with commit and sha256)
        ▼
data/upstream/changemappers/  ──►  ontology/taxonomies/{domains.yml, rdg.skos.jsonld}, docs/taxonomies/domains.md
data/sources/  (datasets maintained here)
        │  scripts/build_entities.py  (deterministic ids and timestamps)
        ▼
data/entities/*.json, data/relationships/uses.json, catalog/datasets.jsonld
        │  scripts/validate.py
        ▼
CI: schemas, referential integrity, domain/range, taxonomy ids, ontology ↔ schema alignment
```

Everything under `data/upstream/`, `data/entities/`, `data/relationships/`, `catalog/` and `ontology/taxonomies/domains.yml` is generated. To change upstream content, change it in the Changemappers application and re-sync; to change a dataset maintained here, edit `data/sources/` and rebuild.

```bash
pip install -r requirements.txt
python scripts/sync_upstream.py --upstream ../changemappers   # refresh the mirror from upstream HEAD
python scripts/build_entities.py                              # regenerate entities and catalog
python scripts/validate.py                                    # validate everything
python scripts/sync_upstream.py --check --upstream ../changemappers   # confirm the mirror matches upstream
```

---

## Repository Structure

```
changemappers-opendata/
├── api/                    # FastAPI read-only API over data/ (not yet deployed)
├── catalog/datasets.jsonld # DCAT catalog (generated)
├── data/
│   ├── upstream/changemappers/  # mirror of the app's content datasets (generated, never hand-edited)
│   ├── sources/            # datasets maintained in this repository
│   ├── entities/           # canonical entity records (generated)
│   ├── relationships/      # canonical relationship records (generated)
│   └── crosswalks/         # old → new identifier mappings between releases
├── docs/                   # guides, data dictionary, ontology review
├── examples/               # illustrative records showing the full model; not real data
├── geo/                    # GeoJSON layers
├── ontology/               # entity, relationship and taxonomy definitions
├── schemas/                # JSON Schemas (kept aligned with ontology/ by CI)
├── scripts/                # sync, build, validation and export tooling
└── visualizer/             # browser visualizations
```

---

## Data Catalog

### Populated entity types

| Type | Records | Built from |
|------|--------:|-----------|
| [`cause`](data/entities/causes.json) | 50 | causes.json |
| [`event`](data/entities/events.json) | 21 | initiatives.json |
| [`framework`](data/entities/frameworks.json) | 16 | metamodels.json |
| [`initiative`](data/entities/initiatives.json) | 62 | initiatives.json |
| [`pattern`](data/entities/patterns.json) | 265 | grassroots-change-patterns.json, power-patterns.json, systemic-change-patterns.json |
| [`practice`](data/entities/practices.json) | 8 | practice-cards.json |
| [`program`](data/entities/programs.json) | 63 | learning-programs.json |
| [`skill`](data/entities/skills.json) | 300 | regenerative-skills.json |
| [`story`](data/entities/stories.json) | 47 | systemic-change-stories.json |
| [`tool`](data/entities/tools.json) | 48 | open_source_tools.json |
| [`tradition`](data/entities/traditions.json) | 35 | traditions.json |

Records carry `source` (provenance), `source_record_id`, and `extensions` holding source fields the ontology does not model yet. Causes carry `primary_rdg_id`, `cross_rdg_ids` and `domain_ids` from the [RDG taxonomy](docs/taxonomies/domains.md).

### Ontology

**Entity types (35):** Actor, Cause, Citation, Dataset, Domain, Event, Framework, Function, Impact, Indicator, Initiative, Location, Media, Metamodel, Methodology, Metric, Narrative, Organization, Outcome, Pattern, Phase, Practice, Program, Project, Resource, Scale, Sector, Skill, Story, Subdomain, Timeline, Tool, Topic, Tradition, Transition. Types without records yet are modelled so contributions have a target; [`examples/`](examples/) shows what such records look like.

**Relationship types (20):** addresses, collaborates_with, contradicts, derives_from, enables, follows, funds, implements, initiates, located_in, measures, occurs_at, part_of, precedes, produces, relates_to, requires, supports, transforms_to, uses. Each declares `allowed_from` / `allowed_to` entity types, enforced by validation.

For a review of the modelling approach and the recommended next steps, see [docs/ONTOLOGY_REVIEW.md](docs/ONTOLOGY_REVIEW.md).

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

The running API serves its OpenAPI description at `/v1/openapi.json`. The files in `api/endpoints/` are earlier hand-written drafts and may differ from the implementation.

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
