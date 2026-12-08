#!/usr/bin/env python3
"""Validate the open dataset. Exits non-zero on any error.

Checks:
  1. every JSON/YAML file in the repository parses
  2. data/entities/*.json records validate against schemas/entities/<type>.schema.json (with formats)
  3. data/relationships/*.json records validate against schemas/relationships/<type>.schema.json
     (which restricts source_type / target_type), reference existing entities, and name their real classes
  4. RDG references (primary_rdg_id, cross_rdg_ids, domain_ids on causes) exist in ontology/taxonomies/domains.yml
  5. ids are globally unique and slugs are unique per entity type
  6. the same checks for examples/ (illustrative data, which may link to published records)

Schemas are generated from the LinkML ontology; scripts/generate_artifacts.py --check verifies they are current.

Usage:
  python scripts/validate.py
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import validators
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = ROOT / "ontology"
SCHEMAS = ROOT / "schemas"
FULL = json.loads((SCHEMAS / "changemappers.schema.json").read_text(encoding="utf-8"))
REGISTRY = Registry().with_resource(FULL["$id"], Resource.from_contents(FULL))


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tracked_files(*patterns: str) -> list:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard", *patterns],
                         capture_output=True, text=True, check=True).stdout.split()
    return [ROOT / p for p in out if (ROOT / p).exists()]


def check_parse(errors: list) -> None:
    for p in tracked_files("*.json", "*.jsonld"):
        try:
            load_json(p)
        except ValueError as e:
            errors.append(f"{p.relative_to(ROOT)}: invalid JSON: {e}")
    for p in tracked_files("*.yml", "*.yaml"):
        try:
            yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            errors.append(f"{p.relative_to(ROOT)}: invalid YAML: {e}")


def validator(schema_path: Path):
    schema = load_json(schema_path)
    cls = validators.validator_for(FULL)
    return cls(schema, registry=REGISTRY, format_checker=cls.FORMAT_CHECKER)


def class_of(schema_path: Path) -> str:
    return load_json(schema_path)["title"]


def entity_type_of(path: Path, data: dict) -> str:
    info = data.get("dataset_info", {})
    if info.get("entity_type"):
        return info["entity_type"]
    schema = info.get("schema", "")
    return schema.rsplit("/", 1)[-1].split(".")[0] if schema else path.stem.rstrip("s")


def check_entities(data_dir: Path, errors: list) -> dict:
    """Returns {entity_id: OntologyClassName}."""
    ids = {}
    for path in sorted((data_dir / "entities").glob("*.json")):
        data = load_json(path)
        etype = entity_type_of(path, data)
        schema_path = SCHEMAS / "entities" / f"{etype}.schema.json"
        if not schema_path.exists():
            errors.append(f"{path.relative_to(ROOT)}: no schema for entity type '{etype}'")
            continue
        v = validator(schema_path)
        slugs = Counter()
        for i, rec in enumerate(data.get("records", [])):
            for err in v.iter_errors(rec):
                loc = ".".join(str(x) for x in err.absolute_path)
                errors.append(f"{path.relative_to(ROOT)}[{i}]{'.' + loc if loc else ''}: {err.message[:200]}")
            if rec.get("id") in ids:
                errors.append(f"{path.relative_to(ROOT)}[{i}]: duplicate id {rec['id']}")
            ids[rec.get("id")] = class_of(schema_path)
            slugs[rec.get("slug")] += 1
        errors += [f"{path.relative_to(ROOT)}: duplicate slug '{s}' x{n}" for s, n in slugs.items() if s and n > 1]
    return ids


def check_relationships(data_dir: Path, ids: dict, errors: list) -> None:
    for path in sorted((data_dir / "relationships").glob("*.json")):
        data = load_json(path)
        rtype = data.get("relationship_type", path.stem)
        schema_path = SCHEMAS / "relationships" / f"{rtype}.schema.json"
        if not schema_path.exists():
            errors.append(f"{path.relative_to(ROOT)}: unknown relationship type '{rtype}'")
            continue
        v = validator(schema_path)
        for i, rec in enumerate(data.get("records", [])):
            where = f"{path.relative_to(ROOT)}[{i}]"
            for err in v.iter_errors(rec):
                errors.append(f"{where}: {err.message[:200]}")
            for end in ("source", "target"):
                cls = ids.get(rec.get(f"{end}_id"))
                if cls is None:
                    errors.append(f"{where}: {end}_id {rec.get(f'{end}_id')} does not exist")
                elif rec.get(f"{end}_type") not in (None, cls):
                    errors.append(f"{where}: {end}_type is {rec.get(f'{end}_type')} but the entity is a {cls}")


def check_taxonomy_refs(data_dir: Path, errors: list) -> None:
    tax = yaml.safe_load((ONTOLOGY / "taxonomies" / "domains.yml").read_text(encoding="utf-8"))
    domains = {d["id"] for d in tax["domains"]}
    rdgs = {g["id"] for d in tax["domains"] for g in d["rdgs"]}
    path = data_dir / "entities" / "causes.json"
    if not path.exists():
        return
    for i, rec in enumerate(load_json(path)["records"]):
        refs = [("primary_rdg_id", rec.get("primary_rdg_id"), rdgs)] if rec.get("primary_rdg_id") else []
        refs += [("cross_rdg_ids", r, rdgs) for r in rec.get("cross_rdg_ids", [])]
        refs += [("domain_ids", d, domains) for d in rec.get("domain_ids", [])]
        errors += [f"{path.relative_to(ROOT)}[{i}].{f}: unknown taxonomy id {v}" for f, v, ok in refs if v not in ok]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    errors = []
    check_parse(errors)
    ids = {}
    for root in (ROOT / "data", ROOT / "examples"):  # examples may link to published records
        ids.update(check_entities(root, errors))
        check_relationships(root, ids, errors)
        check_taxonomy_refs(root, errors)
    for e in errors:
        print(f"  {e}")
    print(f"validation: {'FAILED' if errors else 'PASSED'} ({len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
