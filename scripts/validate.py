#!/usr/bin/env python3
"""Validate the open dataset. Exits non-zero on any error.

Checks:
  1. every JSON/YAML file in the repository parses
  2. data/entities/*.json records validate against schemas/entities/<type>.schema.json (with formats)
  3. data/relationships/*.json records validate against schemas/relationships/<type>.schema.json,
     reference existing entities, and respect the ontology's allowed_from / allowed_to
  4. RDG references (primary_rdg_id, cross_rdg_ids, domain_ids on causes) exist in ontology/taxonomies/domains.yml
  5. ids are globally unique and slugs are unique per entity type
  6. ontology/entities/*.yml and schemas/entities/*.schema.json agree on field names, required fields and enums
  7. the same checks for examples/ (illustrative data) when --examples is given

Usage:
  python scripts/validate.py [--examples]
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = ROOT / "ontology"
SCHEMAS = ROOT / "schemas"
ENTITY_FIELDS_IGNORED = {"$schema"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tracked_files(*patterns: str) -> list:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard", *patterns],
                         capture_output=True, text=True, check=True).stdout.split()
    return [ROOT / p for p in out]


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


def validator(schema_path: Path) -> Draft7Validator:
    return Draft7Validator(load_json(schema_path), format_checker=Draft7Validator.FORMAT_CHECKER)


def entity_type_of(path: Path, data: dict) -> str:
    info = data.get("dataset_info", {})
    if info.get("entity_type"):
        return info["entity_type"]
    schema = info.get("schema", "")
    return schema.rsplit("/", 1)[-1].split(".")[0] if schema else path.stem.rstrip("s")


def check_entities(data_dir: Path, errors: list) -> dict:
    """Returns {entity_id: OntologyClassName}."""
    classes = {yaml.safe_load(p.read_text(encoding="utf-8"))["id"]: yaml.safe_load(p.read_text(encoding="utf-8"))["name"]
               for p in (ONTOLOGY / "entities").glob("*.yml")}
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
            ids[rec.get("id")] = classes.get(etype, etype)
            slugs[rec.get("slug")] += 1
        errors += [f"{path.relative_to(ROOT)}: duplicate slug '{s}' x{n}" for s, n in slugs.items() if s and n > 1]
    return ids


def check_relationships(data_dir: Path, ids: dict, errors: list) -> None:
    for path in sorted((data_dir / "relationships").glob("*.json")):
        data = load_json(path)
        rtype = data.get("relationship_type", path.stem)
        schema_path = SCHEMAS / "relationships" / f"{rtype}.schema.json"
        onto_path = ONTOLOGY / "relationships" / f"{rtype}.yml"
        if not schema_path.exists() or not onto_path.exists():
            errors.append(f"{path.relative_to(ROOT)}: unknown relationship type '{rtype}'")
            continue
        v = validator(schema_path)
        onto = yaml.safe_load(onto_path.read_text(encoding="utf-8"))
        allowed_from, allowed_to = set(onto.get("allowed_from") or []), set(onto.get("allowed_to") or [])
        for i, rec in enumerate(data.get("records", [])):
            where = f"{path.relative_to(ROOT)}[{i}]"
            for err in v.iter_errors(rec):
                errors.append(f"{where}: {err.message[:200]}")
            for end, allowed in (("source_id", allowed_from), ("target_id", allowed_to)):
                cls = ids.get(rec.get(end))
                if cls is None:
                    errors.append(f"{where}: {end} {rec.get(end)} does not exist")
                elif allowed and "Entity" not in allowed and cls not in allowed:
                    errors.append(f"{where}: {end} is a {cls}, not allowed for '{rtype}' ({sorted(allowed)})")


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


def check_alignment(errors: list) -> None:
    for onto_path in sorted((ONTOLOGY / "entities").glob("*.yml")):
        onto = yaml.safe_load(onto_path.read_text(encoding="utf-8"))
        schema_path = SCHEMAS / "entities" / f"{onto['id']}.schema.json"
        name = onto_path.relative_to(ROOT)
        if not schema_path.exists():
            errors.append(f"{name}: no matching schema {schema_path.relative_to(ROOT)}")
            continue
        schema = load_json(schema_path)
        fields = {f["name"]: f for f in onto["schema"]["fields"]}
        props = schema["properties"]
        for missing in sorted(set(fields) - set(props)):
            errors.append(f"{name}: field '{missing}' missing from schema")
        for missing in sorted(set(props) - set(fields) - ENTITY_FIELDS_IGNORED):
            errors.append(f"{name}: schema property '{missing}' missing from ontology")
        req_onto = {n for n, f in fields.items() if f.get("required")}
        if req_onto != set(schema.get("required", [])):
            errors.append(f"{name}: required differs (ontology-only {sorted(req_onto - set(schema.get('required', [])))}, "
                          f"schema-only {sorted(set(schema.get('required', [])) - req_onto)})")
        for n, f in fields.items():
            if f.get("enum_values") and n in props:
                if set(f["enum_values"]) != set(props[n].get("enum", [])):
                    errors.append(f"{name}: enum '{n}' differs from schema")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--examples", action="store_true", help="also validate examples/")
    args = ap.parse_args()
    errors = []
    check_parse(errors)
    check_alignment(errors)
    roots = [ROOT / "data"] + ([ROOT / "examples"] if args.examples else [])
    for root in roots:
        ids = check_entities(root, errors)
        check_relationships(root, ids, errors)
        check_taxonomy_refs(root, errors)
    for e in errors:
        print(f"  {e}")
    print(f"validation: {'FAILED' if errors else 'PASSED'} ({len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
