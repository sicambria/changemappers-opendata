# Examples

These records illustrate entity and relationship types that have no real data yet (actors, organizations, projects, locations, indicators, metrics, impacts, outcomes, methodologies, and every relationship type). They are **invented for illustration**, not observations, and are not part of the published dataset or the API.

Every example validates against the current schemas, and CI checks them with `python scripts/validate.py`. Release 2.0.0 brought them up to date:

- placeholder identifiers became UUIDs (UUID v5 of the old placeholder, so links between examples still hold);
- fields the schemas do not define, and enum values that had to be approximated, are kept under `extensions` (for example `extensions.original_type`);
- relationship examples whose endpoints never existed were removed, and each relationship type now has at least one example. Records whose `notes` begin with "Invented example" make no factual claim about the named methods or organizations. The `addresses` example links to a published cause.
