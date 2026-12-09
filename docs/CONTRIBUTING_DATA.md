# Data Contribution Guidelines

## Overview

Thank you for your interest in contributing data to ChangeMappers Open Data! This guide explains how to contribute high-quality data that follows our standards and schemas.

## Before You Begin

### What We Accept

We welcome contributions of:
- New entity records (actors, organizations, initiatives, etc.)
- Updates to existing records
- Corrections to inaccurate data
- Additional relationships and connections
- Documentation improvements

### Data Quality Standards

All contributions must meet these standards:

| Standard | Requirement |
|----------|-------------|
| Accuracy | Data must be factually correct |
| Verifiable | Information should be sourceable |
| Complete | Required fields must be filled |
| Consistent | Follow existing naming conventions |
| Relevant | Must relate to change-making activities |

## Where your change goes

Published records in `data/entities/` and `data/relationships/` are generated, so a pull request edits their source instead. Run the build afterwards. [CONTRIBUTING.md](../CONTRIBUTING.md#where-to-make-a-change) has the full table. In short:

| Your content | Edit | Then run |
|---|---|---|
| Patterns and tactics, stories, open-source tools | the matching file in `data/sources/` (see its [README](../data/sources/README.md)) | `python scripts/build_entities.py` |
| Causes, skills, initiatives, events, programs, traditions, frameworks, practices | the Changemappers app, which is the upstream source; open an issue here if you cannot reach it | `python scripts/sync_upstream.py`, then `build_entities.py` |
| A new field, class or relationship type | the LinkML modules in `ontology/schema/` | `python scripts/generate_artifacts.py`, then `build_entities.py` |
| Functions or scales | `ontology/taxonomies/functions.yml` or `scales.yml` | `python scripts/generate_artifacts.py` |

Never edit generated files by hand. CI rebuilds them and fails when they differ.

## Contribution process

### 1. Prepare

1. Find the type in the [class reference](ontology/README.md) and note its required fields and enumerations. The JSON Schema is `schemas/entities/<type>.schema.json`.
2. Search the existing records for duplicates (by name and by slug).
3. Keep your source for every fact. Prefer primary sources and permanent URLs.

### 2. Format

Follow the shape of the neighbouring records in the source file:

- English text in the main fields, other languages under `translations` (`es`, `hu`).
- `slug`: lowercase letters, digits and hyphens, unique within the type.
- Classification fields hold concept ids, not free text: `primary_rdg_id` and `cross_rdg_ids` (`RDG01` to `RDG30`), `domain_ids` (`D1` to `D5`), `scale_id`, `function_ids`. See the [taxonomies](taxonomies/domains.md).
- Do not write `id`, `created_at` or `updated_at`. The build derives the UUID (a deterministic UUIDv5) and the timestamps, so that a rebuild with unchanged inputs gives byte-identical files.
- Fields the ontology does not model yet are kept under `extensions` by the build.

Relationships are records of their own in `data/relationships/<type>.json`, with `source_id`, `source_type`, `target_id` and `target_type`. Each relationship type allows only certain classes, which the validator enforces. Today the `uses` links come from the stories dataset; ask in an issue before adding a new relationship source.

### 3. Validate

```bash
pip install -r requirements.txt
python scripts/build_entities.py
python scripts/validate.py          # schemas, references, domain and range, duplicates
python scripts/check_shacl.py       # RDF export against the SHACL shapes
python scripts/check_competency.py  # competency questions
```

| Error | Fix |
|---|---|
| Missing required field | Add it; the class reference lists required fields |
| Invalid enum value | Use the exact value from the class reference |
| Unresolved reference | The id or tactic number must exist; the build stops on unknown story tactics |
| Pattern mismatch | Lowercase letters, digits and hyphens in slugs |
| Relationship domain or range | The source or target class is not allowed for that type |

### 4. Submit

Open a pull request with the source change and the regenerated files (CI checks both). If you cannot run the tooling, open an issue with the [data issue](../.github/ISSUE_TEMPLATE/data_issue.md) or [new entity](../.github/ISSUE_TEMPLATE/new_entity.md) template and a maintainer will help.

## Ethical Guidelines

### Privacy

- **Do not** include private contact information without consent
- **Do not** publish personally identifiable information
- **Do** respect visibility settings
- **Do** anonymize when appropriate

### Consent

- Obtain consent for personal stories
- Respect requests for removal
- Credit authors appropriately
- Honor privacy preferences

### Accuracy

- Cite sources when possible
- Distinguish fact from opinion
- Update outdated information
- Correct errors promptly

### Respect

- Use respectful language
- Honor indigenous territories
- Represent diverse perspectives
- Avoid bias in descriptions

## Review Process

### What to Expect

1. **Initial Check**: Schema validation
2. **Content Review**: Accuracy and relevance
3. **Relationship Verification**: Links validated
4. **Feedback**: Any issues or questions
5. **Approval**: Merge or publication

### Timeline

- Initial review: 1-3 days
- Full review: 1-2 weeks
- Complex contributions: May take longer

## Getting Help

### Questions?

- Check [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
- Review [QUICK_START.md](QUICK_START.md)
- Open a GitHub Discussion
- Create an Issue with question label

### Found an Error?

1. Check if already reported
2. Create an issue with details
3. Include the entity ID/slug
4. Provide correction with source

## Recognition

Contributors are acknowledged in:
- Commit history
- Release notes (`CHANGELOG.md`)

Thank you for contributing to open knowledge about social change!
