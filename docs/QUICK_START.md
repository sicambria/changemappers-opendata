# ChangeMappers Open Data Quick Start Guide

## Welcome

This guide helps you quickly get started with ChangeMappers Open Data, whether you're a researcher, practitioner, developer, or data analyst.

## What is ChangeMappers Open Data?

ChangeMappers Open Data provides structured data about social change actors, organizations, initiatives, and the tools and patterns they use. Our goal is to make knowledge about effective change-making accessible and actionable.

## Data Overview

### Entity types with data

| Entity | Records | What it represents |
|---|---|---|
| Cause | 50 | Social and ecological problems, mapped to RDG goals |
| Pattern | 271 | Change patterns and nonviolent tactics |
| Story | 47 | Historical campaigns and the tactics they used |
| Skill | 300 | Capabilities change-makers need |
| Tool | 48 | Open-source tools for knowledge, privacy and collaboration |
| Initiative | 83 | Coordinated change efforts, including a Hungarian ecovillage catalog |
| Event | 41 | Gatherings and trainings |
| Program | 63 | Courses and programs |
| Tradition | 35 | Wisdom and practice traditions |
| Framework | 16 | Organizing frameworks |
| Practice | 8 | Reusable practices |

The ontology defines 28 entity types in all; the [class reference](ontology/README.md) describes every one, including those that await data (Actor, Organization, Location and others). Classifications (RDG goals and domains, functions, scales) are SKOS concept schemes, not entity types.

### How entities connect

Relationships are separate records in `data/relationships/`, each with `source_type` and `target_type`. Two types carry data today: `uses` (146 links from stories to the tactics they used) and `relates_to` (3 links between related patterns). The other 18 types are defined in the ontology and wait for data. See [COMPETENCY_QUESTIONS.md](COMPETENCY_QUESTIONS.md) for which questions the graph can answer now.

## Getting Data

### Options

1. **Records as JSON**: `data/entities/<type>.json` and `data/relationships/<type>.json`
2. **Linked data**: `data/rdf/changemappers.nt` (N-Triples) or the JSON-LD context in `ontology/generated/context.jsonld`
3. **Catalog**: `catalog/datasets.jsonld` (DCAT) and `datapackage.json` (Frictionless Data Package)
4. **Schemas**: JSON Schema in `schemas/`, SHACL shapes in `ontology/generated/shapes.shacl.ttl`, OWL in `ontology/generated/changemappers.owl.ttl`
5. **API**: a local read-only REST API, see [api/README.md](../api/README.md)

### File Structure

Each `data/entities/<type>.json` file holds `dataset_info` and a `records` array. See the [README](../README.md#repository-structure) for the full layout.

## Common Tasks

### 1. Causes mapped to an RDG domain

```bash
jq '.records[] | select(.domain_ids[]? == "D2") | {name, primary_rdg_id}' data/entities/causes.json
```

### 2. Patterns by category

```bash
jq -r '.records[] | select(.category == "grassroots_change") | .name' data/entities/patterns.json
```

### 3. Which tactics did a historical movement use?

```python
import json

stories = {r["id"]: r for r in json.load(open("data/entities/stories.json"))["records"]}
patterns = {r["id"]: r for r in json.load(open("data/entities/patterns.json"))["records"]}
for link in json.load(open("data/relationships/uses.json"))["records"]:
    print(stories[link["source_id"]]["title"], "->", patterns[link["target_id"]]["name"])
```

### 4. Content in Spanish or Hungarian

The upstream datasets are mirrored per locale in `data/upstream/changemappers/{en,es,hu}/`; RDG labels in all three languages are in `ontology/taxonomies/rdg.skos.jsonld`.

### 5. Query the knowledge graph with SPARQL

```python
from rdflib import Graph
g = Graph().parse("data/rdf/changemappers.nt")
q = """
PREFIX cm: <https://changemappers.org/opendata/ontology/>
PREFIX sdo: <http://schema.org/>
SELECT ?name (COUNT(?story) AS ?stories) WHERE {
  ?story cm:uses ?tactic . ?tactic sdo:name ?name . FILTER(lang(?name) = "")
} GROUP BY ?name ORDER BY DESC(?stories) LIMIT 5
"""
for row in g.query(q):
    print(row.name, row.stories)
```

More queries: [COMPETENCY_QUESTIONS.md](COMPETENCY_QUESTIONS.md).

## Understanding the Records

Every record has `id` (UUID), `slug`, a `name` or `title`, `created_at`, `updated_at` and `source`. Most have a `description`; many have `translations` and `extensions`. The [data dictionary](DATA_DICTIONARY.md) explains these fields, and the [class reference](ontology/README.md) lists every field of every type.

Relationships live in `data/relationships/`, one file per type, and link records by `source_id` and `target_id`.

## Taxonomy Quick Reference

| Scheme | Values | Reference |
|---|---|---|
| RDG domains | `D1`–`D5` | [domains.md](taxonomies/domains.md) |
| RDG goals | `RDG01`–`RDG30` | [domains.md](taxonomies/domains.md) |
| Scales | `scale-1` (Individual) to `scale-5` (Global) | [scales.md](taxonomies/scales.md) |
| Organizational functions | 9, for example `education-training`, `policy-advocacy` | [functions.md](taxonomies/functions.md) |

## Data Quality

### Validation

CI validates every record against the JSON Schemas generated from the ontology, checks that relationships point at existing records of allowed types, validates the RDF export against SHACL shapes, and runs the competency questions.

### Contributing Data

See [CONTRIBUTING_DATA.md](CONTRIBUTING_DATA.md) for guidelines on contributing.

## Tools for Working with Data

### Command line and libraries

- `jq` for JSON
- Python: `json`, `rdflib` (RDF and SPARQL), `pandas`
- JavaScript: `JSON.parse()`, or any JSON-LD library
- R: `jsonlite`

## Getting Help

- [Data dictionary](DATA_DICTIONARY.md)
- [Class reference](ontology/README.md)
- [Taxonomies](taxonomies/domains.md)
- [Issues](https://github.com/sicambria/changemappers-opendata/issues): bug reports, data corrections, new entity requests and feature ideas each have a template.
