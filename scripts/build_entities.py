#!/usr/bin/env python3
"""Build canonical entity and relationship files from source datasets.

Inputs (never edited by this script):
  data/upstream/changemappers/en/*.json   mirrored from the changemappers app (see sync_upstream.py)
  data/sources/*.json                     datasets maintained in this repository

Outputs (generated, do not hand-edit):
  data/entities/<type>.json
  data/relationships/uses.json            story -> pattern links stated in the story sources
  catalog/datasets.jsonld                 DCAT catalog of all published datasets

Output is deterministic: identifiers are UUIDv5 over a stable key, and timestamps come from the
upstream manifest (last commit touching the source file) or from the source file's own metadata.
Source fields that the ontology does not model yet are kept verbatim under `extensions`.

Usage:
  python scripts/build_entities.py           # write outputs
  python scripts/build_entities.py --check   # fail if outputs are stale
"""

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "data" / "upstream" / "changemappers"
SOURCES = ROOT / "data" / "sources"
ENTITIES = ROOT / "data" / "entities"
RELATIONSHIPS = ROOT / "data" / "relationships"
SCHEMA_BASE = "https://changemappers.org/schemas/entities/"

MANIFEST = json.loads((UPSTREAM / "MANIFEST.json").read_text(encoding="utf-8"))
TAXONOMY = json.loads((UPSTREAM / "rdg-taxonomy.json").read_text(encoding="utf-8"))
RDG_DOMAIN = {g["id"]: g["domain_id"] for g in TAXONOMY["goals"]}
DOMAIN_TO_CAUSE_TYPE = {"D1": "social", "D2": "environmental", "D3": "economic", "D4": "political", "D5": "systemic"}
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
# Hand-maintained sources carry no commit history of their own here; date them by their dataset release.
SOURCES_DATE = "2026-04-08T00:00:00Z"


def uid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, key))


def slugify(text: str) -> str:
    text = re.sub(r"[_/]", " ", text.lower().replace("&", "and"))
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return re.sub(r"-+", "-", re.sub(r"[\s_]+", "-", text)).strip("-")


def snake(text: str) -> str:
    return slugify(text).replace("-", "_")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def upstream(name: str):
    meta = MANIFEST["files"][f"en/{name}"]
    return load(UPSTREAM / "en" / name), f"changemappers:{meta['upstream_path']}", meta["last_modified"]


def source(name: str):
    return load(SOURCES / name), f"opendata:data/sources/{name}", SOURCES_DATE


def base(kind: str, key: str, slug: str, name: str, description: str, src: str, ts: str, source_id=None) -> dict:
    rec = {"id": uid(f"{kind}-{key}"), "slug": slug or f"{kind}-{source_id}", "name": name, "description": description or ""}
    rec.update({"created_at": ts, "updated_at": ts, "source": src})
    if source_id is not None:
        rec["source_record_id"] = str(source_id)
    return rec


def ext(record: dict, keys) -> dict:
    out = {k: record[k] for k in keys if record.get(k) not in (None, "", [], {})}
    return {"extensions": out} if out else {}


def parse_event_dates(raw: str):
    """'2025. Mar. 20-21.' -> ('2025-03-20', '2025-03-21'); (None, None) unless the day is known."""
    m = re.fullmatch(r"(\d{4})\. (\w{3})\.? (\d{1,2})(?:-(\d{1,2}))?\.", raw)
    if m:
        y, mon, d1, d2 = m.groups()
        start = f"{y}-{MONTHS[mon]:02d}-{int(d1):02d}"
        return start, f"{y}-{MONTHS[mon]:02d}-{int(d2):02d}" if d2 else None
    m = re.fullmatch(r"(\d{4})\. (\w{3})\.? (\d{1,2})\.? - (?:(\d{4})\. )?(\w{3})\.? (\d{1,2})\.", raw)
    if m:
        y1, mon1, d1, y2, mon2, d2 = m.groups()
        return f"{y1}-{MONTHS[mon1]:02d}-{int(d1):02d}", f"{y2 or y1}-{MONTHS[mon2]:02d}-{int(d2):02d}"
    return None, None


# --- builders: each returns a list of records --------------------------------

def build_causes():
    rows, src, ts = upstream("causes.json")
    out = []
    for r in rows:
        domain = r.get("domainId") or RDG_DOMAIN.get(r.get("primaryRdgId"))
        rec = base("cause", r["slug"], r["slug"], r["title"], r["description"], src, ts)
        rec.update({
            "type": DOMAIN_TO_CAUSE_TYPE.get(domain, "systemic"),
            "category": r.get("taxonomyKind"),
            "problems": r.get("problems"),
            "solutions": r.get("solutions"),
            "primary_rdg_id": r.get("primaryRdgId"),
            "cross_rdg_ids": r.get("crossRdgIds", []),
            "domain_ids": [domain] if domain else [],
        })
        rec.update(ext(r, ["coverImage", "websites", "neededFunctions"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_frameworks():
    rows, src, ts = upstream("metamodels.json")
    out = []
    for r in rows:
        rec = base("framework", r["slug"], r["slug"], r["name"], r.get("coreMechanism"), src, ts, r["id"])
        rec.update({"type": "conceptual", "author": r.get("author"), "limitations": [r["limitations"]] if r.get("limitations") else [],
                    "use_cases": r.get("applicableFor", []), "tags": r.get("tags", [])})
        rec.update(ext(r, ["category", "origin", "originYear", "originTradition", "region", "nativeScale", "applicability",
                           "critics", "changemakerUse", "pairsWith", "domains", "keyQuote"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_traditions():
    rows, src, ts = upstream("traditions.json")
    out = []
    for r in rows:
        slug = slugify(r["name"])
        rec = base("tradition", slug, slug, r["name"], r.get("desc"), src, ts)
        rec.update({"type": snake(r["type"]), "origin": r.get("region")})
        rec.update(ext(r, ["details"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_programs():
    rows, src, ts = upstream("learning-programs.json")
    fmt = {"Online": "online", "Hybrid": "hybrid", "In-person": "in_person", "In Person": "in_person", "Self-paced": "self_paced"}
    out = []
    for r in rows:
        slug = slugify(r["title"])
        rec = base("program", slug, slug, r["title"], r.get("description"), src, ts, r["id"])
        rec.update({"type": "educational", "duration": r.get("duration"), "target_audience": r.get("entryCriteria")})
        if r.get("format") in fmt:
            rec["format"] = fmt[r["format"]]
        if isinstance(r.get("cost"), (int, float)):
            rec["cost"] = "free" if r["cost"] == 0 else "fixed_fee"
        rec.update(ext(r, ["format", "locationDetails", "cost", "language", "category", "rdg", "level", "link"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_skills():
    data, src, ts = upstream("regenerative-skills.json")
    out = []
    for quadrant, horizons in data["skillsDatabase"].items():
        for horizon, items in horizons.items():
            for r in items:
                rec = base("skill", f"rs-{r['id']}", f"regenerative-skill-{r['id']}", r["text"], r["text"], src, ts, r["id"])
                rec.update({"type": "competency", "category": snake(quadrant.split(" - ", 1)[-1]), "sub_category": r.get("domain"),
                            "extensions": {"quadrant": quadrant, "horizon": horizon, "level": r.get("level"),
                                           **({"inPersonOnly": True} if r.get("inPersonOnly") else {})}})
                out.append(rec)
    return out


def build_patterns():
    out = []
    data, src, ts = upstream("grassroots-change-patterns.json")
    for r in data:
        slug = slugify(r["name"])
        rec = base("pattern", f"gcp-{r['id']}", slug, r["name"], r.get("definition"), src, ts, r["id"])
        rec.update({"type": "process", "category": "grassroots_change", "solution_statement": r.get("mechanism"),
                    "risks": [r["risks"]] if r.get("risks") else []})
        rec.update(ext(r, ["abbr", "example", "levelOfChange", "successFactors", "scaling", "strengths", "weaknesses",
                           "bestContext", "chartX", "chartY", "chartR"]))
        out.append(rec)
    data, src, ts = upstream("power-patterns.json")
    for r in data:
        slug = slugify(r["name"])
        rec = base("pattern", f"pp-{r['id']}", slug, r["name"], r.get("essence"), src, ts, r["id"])
        rec.update({"type": "structural", "category": "power_dynamics", "problem_statement": r.get("tension")})
        rec.update(ext(r, ["number", "code", "type", "domain", "part", "section"]))
        out.append(rec)
    data, src, ts = source("systemic-change-patterns.json")
    for r in data["change-patterns"]:
        rec = base("pattern", str(r["id"]), slugify(r["name"]), r["name"], r.get("description"), src, ts, r["id"])
        rec.update({"type": "tactic", "category": snake(r["type"])})
        rec.update(ext(r, ["country", "c", "s", "t"]))
        out.append(rec)
    return dedupe_slugs(out)


def build_stories():
    data, src, ts = source("systemic-change-stories.json")
    out = []
    for r in data["change-stories"]:
        slug = slugify(r["title"])
        rec = base("story", slug, slug, r["title"], r.get("problem"), src, ts, r["id"])
        rec["title"] = rec.pop("name")
        rec.update({"type": "case_study", "summary": rec.pop("description"), "content": r.get("story", ""),
                    "location": r.get("location"), "outcomes": [r["result"]] if r.get("result") else []})
        rec.update(ext(r, ["country", "patternsUsed"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_tools():
    data, src, ts = source("open_source_tools.json")
    out = []
    for r in data:
        slug = slugify(r["name"])
        rec = base("tool", r["name"], slug, r["name"], r.get("description"), src, ts)
        rec.update({"type": "software", "category": snake(r["category"]), "url": r.get("url")})
        rec.update(ext(r, ["purpose", "platform", "ease_of_use"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def build_initiatives():
    data, src, ts = upstream("initiatives.json")
    out = []
    for r in data["initiatives"]:
        slug = slugify(r["name"])
        rec = base("initiative", slug, slug, r["name"], r.get("description"), src, ts)
        rec.update({"category": snake(r["type"]), "tags": r.get("tags", [])})
        rec.update(ext(r, ["region", "city"]))
        out.append(rec)
    return dedupe_slugs(out)


def build_events():
    data, src, ts = upstream("initiatives.json")
    out = []
    for r in data["events"]:
        slug = slugify(r["name"])
        start, end = parse_event_dates(r["date"])
        rec = base("event", slug, slug, r["name"], r.get("topic"), src, ts)
        rec.update({"type": "gathering", "location": r.get("location")})
        if start:
            rec["start_date"] = start
        if end:
            rec["end_date"] = end
        rec.update(ext(r, ["date", "topic", "season"]))
        out.append(rec)
    return dedupe_slugs(out)


def build_practices():
    data, src, ts = upstream("practice-cards.json")
    out = []
    for r in data["cards"]:
        rec = base("practice", r["id"], slugify(r["id"]), r["title"], r.get("invitation"), src, ts, r["id"])
        rec.update({"type": "wellbeing", "category": "reflection",
                    "steps": [{"order": n, "description": t} for n, t in enumerate(r.get("steps", []), 1)]})
        out.append(rec)
    return out


def dedupe_slugs(records: list) -> list:
    seen = {}
    for r in records:
        if r["slug"] in seen:
            r["slug"] = f"{r['slug']}-{r['source_record_id'] if r.get('source_record_id') else r['id'][:8]}".lower()
            r["slug"] = slugify(r["slug"])
        seen[r["slug"]] = r
    return records


def build_story_pattern_links(stories: list, patterns: list) -> list:
    """story --uses--> pattern, from the '#19 (Name)' references in systemic-change-stories.

    A reference is linked only when the cited number and name agree (share a word), or when the name alone
    identifies a tactic. References that fail both are skipped: the source cites a number whose tactic has
    a different name, so the intended target is ambiguous.
    """
    tactics = [p for p in patterns if p["type"] == "tactic"]
    by_num = {p["source_record_id"]: p for p in tactics}
    by_name = {slugify(p["name"]): p for p in tactics}
    words = lambda t: set(re.findall(r"[a-z]+", t.lower())) - {"the", "a", "of", "and", "for"}
    links = []
    for s in stories:
        for num, name in re.findall(r"#(\d+) \(([^)]*)\)", s.get("extensions", {}).get("patternsUsed", "")):
            p = by_num.get(num)
            if not (p and words(name) & words(p["name"])):
                p = by_name.get(slugify(name))
            if p:
                links.append({"id": uid(f"uses-{s['id']}-{p['id']}"), "relationship_type": "uses",
                              "source_id": s["id"], "source_type": "Story",
                              "target_id": p["id"], "target_type": "Pattern", "source": s["source"]})
    return list({l["id"]: l for l in links}.values())


BUILDERS = {
    "causes": ("cause", build_causes),
    "frameworks": ("framework", build_frameworks),
    "traditions": ("tradition", build_traditions),
    "programs": ("program", build_programs),
    "skills": ("skill", build_skills),
    "patterns": ("pattern", build_patterns),
    "stories": ("story", build_stories),
    "tools": ("tool", build_tools),
    "initiatives": ("initiative", build_initiatives),
    "events": ("event", build_events),
    "practices": ("practice", build_practices),
}


def render(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def outputs() -> dict:
    files, built = {}, {}
    for name, (entity, builder) in BUILDERS.items():
        records = builder()
        built[name] = records
        files[ENTITIES / f"{name}.json"] = render({
            "dataset_info": {
                "entity_type": entity,
                "schema": f"{SCHEMA_BASE}{entity}.schema.json",
                "sources": sorted({r["source"] for r in records}),
                "upstream_commit": MANIFEST["commit"],
                "record_count": len(records),
                "license": "CC-BY-SA-4.0",
                "generated_by": "scripts/build_entities.py",
            },
            "records": records,
        })
    links = build_story_pattern_links(built["stories"], built["patterns"])
    files[RELATIONSHIPS / "uses.json"] = render({
        "relationship_type": "uses",
        "description": "Story uses pattern: tactics named in the historical change stories (data/sources/systemic-change-stories.json).",
        "generated_by": "scripts/build_entities.py",
        "records": links,
    })
    files[ROOT / "catalog" / "datasets.jsonld"] = catalog(dict(files))
    return files


UPSTREAM_KIND = {
    "connection-guide.json": "Application content (UI copy for the connecting guide); mirrored for completeness, not modelled as entities.",
    "pre-meeting-audit.json": "Application content (UI copy for the pre-meeting audit tool); mirrored for completeness, not modelled as entities.",
}
RAW_BASE = "https://raw.githubusercontent.com/sicambria/changemappers-opendata/main/"


def catalog(files: dict) -> str:
    """DCAT catalog of every published dataset: derived entity/relationship files and the upstream mirror."""
    datasets = []
    for path, text in files.items():
        data = json.loads(text)
        info = data.get("dataset_info", {})
        rel = str(path.relative_to(ROOT))
        title = f"{info['entity_type'].capitalize()} entities" if info else f"'{data['relationship_type']}' relationships"
        datasets.append({
            "@id": rel, "@type": "dcat:Dataset", "dct:title": title,
            "dct:description": data.get("description") or f"{info.get('record_count')} records conforming to {info.get('schema')}",
            "dct:conformsTo": {"@id": info["schema"]} if info else None,
            "prov:wasDerivedFrom": sorted({r["source"] for r in data["records"]}),
            "prov:wasGeneratedBy": "scripts/build_entities.py",
            "dcat:distribution": {"@type": "dcat:Distribution", "dcat:downloadURL": {"@id": RAW_BASE + rel},
                                  "dcat:mediaType": "application/json"},
        })
    for rel, meta in sorted(MANIFEST["files"].items()):
        locale, name = rel.split("/")
        path = f"data/upstream/changemappers/{rel}"
        datasets.append({
            "@id": path, "@type": "dcat:Dataset", "dct:title": f"{name} ({locale})", "dct:language": locale,
            "dct:description": UPSTREAM_KIND.get(name, "Upstream source dataset, byte-identical mirror."),
            "dct:modified": meta["last_modified"],
            "prov:wasDerivedFrom": f"changemappers@{MANIFEST['commit']}:{meta['upstream_path']}",
            "spdx:checksum": {"spdx:algorithm": "sha256", "spdx:checksumValue": meta["sha256"]},
            "dcat:distribution": {"@type": "dcat:Distribution", "dcat:downloadURL": {"@id": RAW_BASE + path},
                                  "dcat:mediaType": "application/json"},
        })
    doc = {
        "@context": {"dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/",
                     "prov": "http://www.w3.org/ns/prov#", "spdx": "http://spdx.org/rdf/terms#",
                     "@base": "https://github.com/sicambria/changemappers-opendata/blob/main/"},
        "@id": "", "@type": "dcat:Catalog", "dct:title": "Changemappers Open Data",
        "dct:publisher": "changemappers.org", "dct:license": {"@id": "https://creativecommons.org/licenses/by-sa/4.0/"},
        "dcat:dataset": [{k: v for k, v in d.items() if v is not None} for d in datasets],
    }
    return render(doc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if generated files are stale")
    args = ap.parse_args()
    stale = []
    for path, text in outputs().items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")
    if args.check:
        for s in stale:
            print(f"  stale: {s}")
        print(f"entity build check: {'FAILED' if stale else 'PASSED'}")
        return 1 if stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
