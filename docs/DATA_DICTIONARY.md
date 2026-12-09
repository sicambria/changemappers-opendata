# Changemappers Data Dictionary

This page explains how to read the published records. The field-by-field definitions of every class, with types, cardinality, enums and vocabulary mappings, are generated from the ontology: see the [class reference](ontology/README.md). Those pages are always current, so this dictionary does not repeat them.

| Item | Value |
|---|---|
| Ontology version | 2.0.0 ([`ontology/schema/changemappers.yaml`](../ontology/schema/changemappers.yaml)) |
| Schema language | LinkML; JSON Schema 2019-09, SHACL and OWL are generated |
| Identifier base | `https://changemappers.org/opendata/` |

## Files

| Path | Contents |
|---|---|
| `data/entities/<type>.json` | `{"@context": …, "dataset_info": {…}, "records": [ … ]}`, one file per populated entity type |
| `data/relationships/<type>.json` | relationship records of one type |
| `data/rdf/changemappers.nt` | every record and relationship as N-Triples |
| `schemas/entities/<type>.schema.json` | JSON Schema for one record of that type |
| `ontology/generated/context.jsonld` | JSON-LD context that turns any record into RDF |
| `catalog/datasets.jsonld`, `datapackage.json` | DCAT catalog and Frictionless Data Package of all datasets |

## Fields every record has

| Field | Meaning | RDF property |
|---|---|---|
| `id` | UUID; the record's IRI is `https://changemappers.org/opendata/id/<id>` | `schema:identifier` |
| `slug` | readable identifier, unique within the type | `cm:slug` |
| `name` or `title` | label in English | `schema:name`, `dct:title` |
| `description` | English description | `schema:description` |
| `created_at`, `updated_at` | ISO 8601 timestamps (see below for how the build sets them) | `dct:created`, `dct:modified` |
| `source` | the dataset the record was built from | `dct:source` |
| `source_record_id` | the record's key in that dataset, for tracing it back | `cm:source_record_id` |
| `translations` | other languages: `{"es": {"name": …}, "hu": {…}}` | language-tagged literals on the same properties |
| `extensions` | source fields the ontology does not model yet, verbatim | not exported to RDF |

Classification fields hold concept ids rather than free text: `primary_rdg_id` and `cross_rdg_ids` (RDG goals such as `RDG22`), `domain_ids` (`D1`–`D5`), `scale_id` and `function_ids`. In RDF these become concept IRIs in the SKOS schemes listed under [Taxonomies](#taxonomies).

## Using the records as linked data

Every entity file starts with an `@context` that points at `https://changemappers.org/opendata/ontology/context.jsonld`. That address works once the nginx rules in [`redirects/`](../redirects/README.md) are deployed. Until then, use the copy in the repository:

```python
import json
from rdflib import Graph

doc = json.load(open("data/entities/causes.json"))
doc["@context"][0] = json.load(open("ontology/generated/context.jsonld"))["@context"]
g = Graph().parse(data=json.dumps(doc), format="json-ld")
```

The simplest route is the merged graph in `data/rdf/changemappers.nt`, which needs no context at all. [Competency questions](COMPETENCY_QUESTIONS.md) shows example SPARQL queries over it.

## Values Set by the Build

`scripts/build_entities.py` fills some required fields that the source datasets do not state. Read these as classification defaults, not as source facts. Every record's `source` names the dataset it came from, and the original field values are under `extensions`.

| Entity | Field | Value | Derivation |
|---|---|---|---|
| cause | `type` | environmental / social / economic / political / systemic | From the RDG domain: D2, D1, D3, D4, D5 |
| cause | `category` | rdg-goal / social-cause / topic | Upstream `taxonomyKind` |
| event | `type` | `gathering` | Fixed; the source has only a free-text topic |
| event | `start_date`, `end_date` | ISO date | Parsed from the source date text; absent when the day is not known |
| framework | `type` | `conceptual` | Fixed |
| framework | `description` | | Upstream `coreMechanism` |
| initiative | `category` | snake_case | Upstream `type` (thematic, for example `csa`) |
| pattern | `type` | `process` / `structural` / `tactic` | By source: grassroots patterns, power patterns, local tactics |
| pattern | `category` | `grassroots_change` / `power_dynamics` / tactic group | By source; tactics keep their own group |
| practice | `type`, `category` | `wellbeing`, `reflection` | Fixed for practice cards |
| program | `type` | `educational` | Fixed |
| program | `cost` | `free` / `fixed_fee` | From the numeric upstream cost (0 means free) |
| skill | `type` | `competency` | Fixed |
| skill | `category` | intentional / behavioral / cultural / social_systems | Integral quadrant the skill is listed under |
| story | `type` | `case_study` | Fixed |
| tool | `type` | `software` | Fixed |
| all | `id` | UUIDv5 | Over a stable key (type and slug or source id) |
| all | `created_at`, `updated_at` | | Last upstream commit that touched the source file. For `data/sources/`, the dataset release date |

## Relationships

A relationship record links two entities and says what kind of link it is:

| Field | Meaning |
|---|---|
| `id` | UUID |
| `relationship_type` | one of the 20 types, for example `uses` |
| `source_id`, `source_type` | the entity the link starts from, and its class |
| `target_id`, `target_type` | the entity it points to, and its class |
| `confidence` | 0 to 1, optional |
| `source_reference`, `notes` | where the link comes from, and remarks |
| `valid_from`, `valid_to`, `is_current` | when the link holds |

Each type restricts which classes it may connect; the [class reference](ontology/README.md#relationship-types) lists them. In RDF a relationship is a node carrying these fields, plus a direct edge between the two entities (`<story> cm:uses <pattern>`) for simple queries.

## Taxonomies

- [RDG domains and goals](taxonomies/domains.md) (SKOS: [`rdg.skos.jsonld`](../ontology/taxonomies/rdg.skos.jsonld))
- [Scales](taxonomies/scales.md) (SKOS: [`scales.skos.jsonld`](../ontology/taxonomies/scales.skos.jsonld))
- [Organizational functions](taxonomies/functions.md) (SKOS: [`functions.skos.jsonld`](../ontology/taxonomies/functions.skos.jsonld))

## Contact

Questions about the data are welcome as [GitHub issues](https://github.com/sicambria/changemappers-opendata/issues).
