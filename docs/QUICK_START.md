# ChangeMappers Open Data Quick Start Guide

## Welcome

This guide helps you quickly get started with ChangeMappers Open Data, whether you're a researcher, practitioner, developer, or data analyst.

## What is ChangeMappers Open Data?

ChangeMappers Open Data provides structured data about social change actors, organizations, initiatives, and the tools and patterns they use. Our goal is to make knowledge about effective change-making accessible and actionable.

## Data Overview

### Core Entities

| Entity | What It Represents | Example Use |
|--------|-------------------|-------------|
| Actor | Individuals and groups driving change | Find experts, partners |
| Organization | NGOs, foundations, corporations | Identify collaborators |
| Initiative | Coordinated change efforts | Discover campaigns |
| Cause | Issues being addressed | Explore problem areas |
| Pattern | Proven approaches | Learn what works |
| Story | Narrative documentation | Read case studies |
| Skill | Capabilities needed | Assess competencies |
| Tool | Resources for change | Find helpful tools |
| Location | Geographic context | Map activities |

### How Entities Connect

```mermaid
graph LR
    Actor --> Organization
    Actor --> Initiative
    Organization --> Initiative
    Initiative --> Cause
    Initiative --> Project
    Pattern --> Tool
    Skill --> Pattern
    Location --> Actor
    Location --> Organization
```

## Getting Data

### Download Options

1. **Full Dataset**: Download complete JSON/CSV exports
2. **Entity-Specific**: Download individual entity types
3. **API Access**: Query data programmatically
4. **Schema Files**: Access JSON Schema definitions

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

## Understanding the Schema

### Required Fields

Every entity has these required fields:
- `id` - UUID identifier
- `slug` - URL-friendly name
- `name` or `title` - Display name
- `created_at` - Creation timestamp

### Optional Fields

Most entities have:
- `description` - Full description
- `tags` - Freeform categorization
- `metadata` - Additional custom data

### Reference Fields

Entities reference each other using UUID arrays:
- `locations` - Array of location UUIDs
- `initiatives` - Array of initiative UUIDs
- `organizations` - Array of organization UUIDs

## Taxonomy Quick Reference

### Domains (Areas of Work)

| Domain | Code |
|--------|------|
| Environment | ENV |
| Health | HEA |
| Education | EDU |
| Social Justice | SOC |
| Economic Development | ECO |
| Governance | GOV |

### Scales (Scope)

| Scale | Level |
|-------|-------|
| Global | 8 |
| International | 7 |
| National | 6 |
| Regional | 5 |
| Municipal | 4 |
| Community | 3 |
| Neighborhood | 2 |
| Household | 1 |

### Functions (Roles)

| Category | Examples |
|----------|----------|
| Governance | Decision Making, Oversight |
| Operations | Implementation, Management |
| Engagement | Organizing, Outreach |
| Learning | Research, Evaluation |
| Communication | Messaging, Media |
| Mobilization | Advocacy, Campaigning |
| Support | Technical, Administrative |
| Financing | Fundraising, Grantmaking |

## Data Quality

### Validation

All data is validated against JSON schemas:
- Field types are enforced
- Enum values are standardized
- Required fields are checked
- Patterns are validated

### Contributing Data

See [CONTRIBUTING_DATA.md](CONTRIBUTING_DATA.md) for guidelines on contributing.

## Tools for Working with Data

### Command Line

- `jq` - JSON processor
- `csvkit` - CSV toolkit
- `sqlite3` - SQLite database

### Programming Languages

- Python: `json`, `pandas`
- JavaScript: `JSON.parse()`
- R: `jsonlite`

### Visualization

- Tableau
- Power BI
- Observable
- D3.js

## Example Workflows

### Research Workflow

1. Download relevant entity data
2. Filter by domain/location of interest
3. Identify key actors and organizations
4. Examine patterns they use
5. Read related stories

### Analysis Workflow

1. Load data into analysis tool
2. Create relationship mappings
3. Analyze network structures
4. Identify patterns and gaps
5. Visualize findings

### Application Development

1. Review schema definitions
2. Design data integration
3. Implement API queries
4. Build user interface
5. Add visualization features

## Getting Help

### Documentation

- [Data Dictionary](DATA_DICTIONARY.md)
- [Entity Documentation](entities/)
- [Taxonomy Documentation](taxonomies/)

### Community

- GitHub Discussions
- Issue Tracker
- Community Chat

## Next Steps

1. Explore the [Data Dictionary](DATA_DICTIONARY.md)
2. Review specific [Entity Documentation](entities/)
3. Check the [Taxonomies](taxonomies/)
4. Start using the data!
