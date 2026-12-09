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
import hashlib
import json
import re
import sys
import uuid
from pathlib import Path

import rdf_export

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "data" / "upstream" / "changemappers"
SOURCES = ROOT / "data" / "sources"
ENTITIES = ROOT / "data" / "entities"
RELATIONSHIPS = ROOT / "data" / "relationships"
SCHEMA_BASE = "https://changemappers.org/opendata/schemas/entities/"
CONTEXT = "https://changemappers.org/opendata/ontology/context.jsonld"

MANIFEST = json.loads((UPSTREAM / "MANIFEST.json").read_text(encoding="utf-8"))
ONTOLOGY_VERSION = re.search(r"^version: (\S+)", (ROOT / "ontology" / "schema" / "changemappers.yaml")
                             .read_text(encoding="utf-8"), re.M).group(1)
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


def upstream(name: str, locale: str = "en"):
    meta = MANIFEST["files"][f"{locale}/{name}"]
    return load(UPSTREAM / locale / name), f"changemappers:{meta['upstream_path']}", meta["last_modified"]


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
        rec = base("cause", r["slug"], r["slug"], r["title"], r["description"], src, ts, r["slug"])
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
    for row, r in enumerate(rows, 1):
        slug = slugify(r["name"])
        rec = base("tradition", slug, slug, r["name"], r.get("desc"), src, ts, row)
        rec.update({"type": snake(r["type"]), "origin": r.get("region")})
        rec.update(ext(r, ["details"]))
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


# Titles without Latin letters get a hand-checked romanized slug (Hepburn), so their slug and id are meaningful.
ROMANIZED_SLUGS = {"再生農業入門コース": "saisei-nogyo-nyumon-kosu"}  # "Introductory course in regenerative agriculture"


def build_programs():
    rows, src, ts = upstream("learning-programs.json")
    fmt = {"Online": "online", "Hybrid": "hybrid", "In-person": "in_person", "In Person": "in_person", "Self-paced": "self_paced"}
    out = []
    for r in rows:
        slug = ROMANIZED_SLUGS.get(r["title"]) or slugify(r["title"])
        if not slug:
            raise SystemExit(f"program {r['id']}: title has no Latin letters; add it to ROMANIZED_SLUGS")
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
                    "location": r.get("location"), "result": r.get("result")})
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


# The Hungarian initiatives.json is not a translation of the English one: it is a separate catalog of
# ecovillages and intentional communities, with international events for 2026-2027. Its records are built
# as their own initiatives and events; a record whose name already exists in the English catalog is merged.
ECO_FIELDS = ["communityType", "city", "region", "country", "latitude", "longitude", "foundingYear", "website"]
EVENT_TYPES = {"CONFERENCE": "conference", "CONVERGENCE": "gathering", "GATHERING": "gathering",
               "RETREAT": "gathering", "TRAINING": "training"}


def name_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def build_initiatives():
    data, src, ts = upstream("initiatives.json")
    out = []
    for row, r in enumerate(data["initiatives"], 1):
        slug = slugify(r["name"])
        rec = base("initiative", slug, slug, r["name"], r.get("description"), src, ts, row)
        rec.update({"category": snake(r["type"]), "tags": r.get("tags", [])})
        rec.update(ext(r, ["region", "city"]))
        out.append(rec)
    by_name = {name_key(r["name"]): r for r in out}
    eco, src, ts = upstream("initiatives.json", "hu")
    for row, r in enumerate(eco["initiatives"], 1):
        fields = {k: r[k] for k in ECO_FIELDS if r.get(k) not in (None, "", [])}
        if name_key(r["name"]) in by_name:
            by_name[name_key(r["name"])].setdefault("extensions", {})["ecovillage_catalog"] = fields
            continue
        slug = slugify(r["name"])
        rec = base("initiative", f"eco-{slug}", slug, r["name"], r.get("description"), src, ts, row)
        rec.update({"category": snake(r["communityType"]), "tags": r.get("focusAreas", []), "extensions": fields})
        out.append(rec)
    return dedupe_slugs(out)


def build_events():
    data, src, ts = upstream("initiatives.json")
    out = []
    for row, r in enumerate(data["events"], 1):
        slug = slugify(r["name"])
        start, end = parse_event_dates(r["date"])
        rec = base("event", slug, slug, r["name"], r.get("topic"), src, ts, row)
        rec.update({"type": "gathering", "location": r.get("location")})
        if start:
            rec["start_date"] = start
        elif m := re.match(r"(\d{4})\. (\w{3})\.", r["date"]):  # only year and month known, e.g. "2026. Apr. (expected)"
            rec["start_period"] = f"{m[1]}-{MONTHS[m[2]]:02d}"
        if end:
            rec["end_date"] = end
        rec.update(ext(r, ["date", "topic", "season"]))
        out.append(rec)
    eco, src, ts = upstream("initiatives.json", "hu")
    for row, r in enumerate(eco["events"], 1):
        slug = slugify(r["name"])
        rec = base("event", f"eco-{slug}", slug, r["name"], r.get("description"), src, ts, row)
        rec.update({"type": EVENT_TYPES[r["category"]], "location": r.get("location"), "virtual": r.get("isOnline")})
        if r.get("website"):
            rec["website"] = r["website"]
        if r.get("dateConfidence") == "confirmed":
            rec.update({k: r[v] for k, v in (("start_date", "startDate"), ("end_date", "endDate")) if r.get(v)})
        elif r.get("startDate"):  # estimated: keep only the month as known
            rec["start_period"] = r["startDate"][:7]
        rec.update(ext(r, ["category", "latitude", "longitude", "startDate", "endDate", "dateConfidence"]))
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


# (entity file, upstream file, extract rows, row id field or None for row number, {source field: record field}, locales)
TRANSLATED = [
    ("causes", "causes.json", lambda d: d, "slug", {"title": "name", "description": "description",
                                                   "problems": "problems", "solutions": "solutions"}, ("es", "hu")),
    ("frameworks", "metamodels.json", lambda d: d, "id", {"name": "name", "coreMechanism": "description"}, ("es", "hu")),
    ("traditions", "traditions.json", lambda d: d, None, {"name": "name", "desc": "description"}, ("es", "hu")),
    ("programs", "learning-programs.json", lambda d: d, "id", {"title": "name", "description": "description"}, ("es", "hu")),
    ("skills", "regenerative-skills.json", lambda d: [r for q in d["skillsDatabase"].values() for h in q.values() for r in h],
     "id", {"text": "name", "domain": "sub_category"}, ("es", "hu")),
    ("patterns", "grassroots-change-patterns.json", lambda d: d, "id", {"name": "name", "definition": "description",
                                                                        "mechanism": "solution_statement"}, ("es", "hu")),
    ("patterns", "power-patterns.json", lambda d: d, "id", {"name": "name", "essence": "description",
                                                            "tension": "problem_statement"}, ("es", "hu")),
    # The Hungarian initiatives file is a separate catalog (built by build_initiatives and build_events),
    # not a translation, so only Spanish is aligned.
    ("initiatives", "initiatives.json", lambda d: d["initiatives"], None, {"name": "name", "description": "description"}, ("es",)),
    ("events", "initiatives.json", lambda d: d["events"], None, {"name": "name", "topic": "description"}, ("es",)),
    ("practices", "practice-cards.json", lambda d: d["cards"], "id", {"title": "name", "invitation": "description"}, ("es", "hu")),
]


def add_translations(name: str, records: list) -> None:
    """Attach `translations` ({lang: {field: value}}) from the mirrored es/hu files, matched by source id or row."""
    for entity_file, upstream_file, extract, id_field, fields, locales in TRANSLATED:
        if entity_file != name:
            continue
        src = f"changemappers:{MANIFEST['files']['en/' + upstream_file]['upstream_path']}"
        by_key = {r["source_record_id"]: r for r in records if r["source"] == src}
        for lang in locales:
            rows = extract(load(UPSTREAM / lang / upstream_file))
            for row, r in enumerate(rows, 1):
                rec = by_key.get(str(r[id_field] if id_field else row))
                vals = {f: r[k] for k, f in fields.items() if r.get(k) not in (None, "", [])}
                if rec is not None and vals:
                    rec.setdefault("translations", {})[lang] = vals


def build_story_pattern_links(stories: list, patterns: list) -> list:
    """story --uses--> pattern, from the '#19 (Name)' references in systemic-change-stories.

    A reference is linked when the cited number and name agree (share a word), or when the name alone
    identifies a tactic. Anything else is reported as an error, so a mismatched citation cannot slip in.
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
            if not p:
                raise SystemExit(f"story {s['slug']!r}: tactic reference #{num} ({name}) matches no tactic")
            links.append({"id": uid(f"uses-{s['id']}-{p['id']}"), "relationship_type": "uses",
                          "source_id": s["id"], "source_type": "Story",
                          "target_id": p["id"], "target_type": "Pattern", "source": s["source"]})
    return list({l["id"]: l for l in links}.values())


def build_pattern_matches(patterns: list) -> list:
    """pattern --relates_to--> pattern where two source datasets describe the same practice under one name."""
    by_name = {}
    for p in patterns:
        by_name.setdefault(p["name"].lower(), []).append(p)
    links = []
    for group in by_name.values():
        for a, b in zip(group, group[1:]):
            links.append({"id": uid(f"relates_to-{a['id']}-{b['id']}"), "relationship_type": "relates_to",
                          "source_id": a["id"], "source_type": "Pattern", "target_id": b["id"], "target_type": "Pattern",
                          "relationship_nature": "analogous",
                          "source": "opendata:scripts/build_entities.py (exact name match)"})
    return links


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
        add_translations(name, records)
        built[name] = records
        files[ENTITIES / f"{name}.json"] = render({
            "@context": [CONTEXT, {"records": "@graph", "dataset_info": None}],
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
    files[RELATIONSHIPS / "relates_to.json"] = render({
        "relationship_type": "relates_to",
        "description": "Pattern relates to pattern: the same practice appears, by exact name, in two source datasets.",
        "generated_by": "scripts/build_entities.py",
        "records": build_pattern_matches(built["patterns"]),
    })
    graph = rdf_export.Graph()
    for path, text in files.items():
        data = json.loads(text)
        if "dataset_info" in data:
            rdf_export.add_records(graph, data["records"], data["dataset_info"]["entity_type"].capitalize())
        else:
            cls = "".join(w.capitalize() for w in data["relationship_type"].split("_"))
            rdf_export.add_relationships(graph, data["records"], cls)
    files[ROOT / "data" / "rdf" / "changemappers.nt"] = rdf_export.ntriples(graph)
    files[ROOT / "catalog" / "datasets.jsonld"] = catalog(dict(files))
    files[ROOT / "datapackage.json"] = datapackage(dict(files))
    return files


def datapackage(files: dict) -> str:
    """Frictionless Data Package (v2) listing the same datasets as the DCAT catalog."""
    def resource(rel: str, raw: bytes, **extra) -> dict:
        media = "application/n-triples" if rel.endswith(".nt") else "application/json"
        name = re.sub(r"[^a-z0-9._-]+", "-", rel.lower().removeprefix("data/").rsplit(".", 1)[0])
        return {"name": name, "path": rel, "format": rel.rsplit(".", 1)[1], "mediatype": media,
                "encoding": "utf-8", "bytes": len(raw), "hash": "sha256:" + hashlib.sha256(raw).hexdigest(), **extra}
    resources = []
    for path, text in sorted(files.items()):
        rel = str(path.relative_to(ROOT))
        if rel.startswith("catalog/"):
            continue
        extra = {}
        if path.suffix == ".json":
            data = json.loads(text)
            info = data.get("dataset_info")
            stem = info["schema"].rsplit("/", 1)[1] if info else f"{data['relationship_type']}.schema.json"
            folder = "entities" if info else "relationships"
            extra = {"title": f"{info['entity_type'].capitalize()} entities" if info
                     else f"'{data['relationship_type']}' relationships", "jsonSchema": f"schemas/{folder}/{stem}"}
        else:
            extra = {"title": "Knowledge graph (RDF)"}
        resources.append(resource(rel, text.encode("utf-8"), **extra))
    for rel, meta in sorted(MANIFEST["files"].items()):
        path = f"data/upstream/changemappers/{rel}"
        resources.append(resource(path, (ROOT / path).read_bytes(), title=f"{rel} (upstream mirror)"))
    return render({
        "$schema": "https://datapackage.org/profiles/2.0/datapackage.json",
        "name": "changemappers-opendata",
        "title": "Changemappers Open Data",
        "description": "Entities, relationships and an RDF knowledge graph for mapping systemic change, with the "
                       "upstream Changemappers content they are built from. The DCAT catalog in "
                       "catalog/datasets.jsonld describes the same datasets.",
        "homepage": "https://github.com/sicambria/changemappers-opendata",
        "version": ONTOLOGY_VERSION,
        "licenses": [{"name": "CC-BY-SA-4.0", "path": "https://creativecommons.org/licenses/by-sa/4.0/",
                      "title": "Creative Commons Attribution-ShareAlike 4.0"}],
        "keywords": ["systemic change", "regeneration", "ontology", "linked data"],
        "resources": resources,
    })


UPSTREAM_KIND = {
    "connection-guide.json": "Application content (UI copy for the connecting guide); mirrored for completeness, not modelled as entities.",
    "pre-meeting-audit.json": "Application content (UI copy for the pre-meeting audit tool); mirrored for completeness, not modelled as entities.",
}
RAW_BASE = "https://raw.githubusercontent.com/sicambria/changemappers-opendata/main/"


def catalog(files: dict) -> str:
    """DCAT catalog of every published dataset: derived entity/relationship files and the upstream mirror."""
    datasets = []
    for path, text in files.items():
        rel = str(path.relative_to(ROOT))
        if path.suffix == ".nt":
            datasets.append({
                "@id": rel, "@type": "dcat:Dataset", "dct:title": "Knowledge graph (RDF)",
                "dct:description": "All entities and relationships as N-Triples, typed with the Changemappers ontology.",
                "dct:conformsTo": {"@id": "https://changemappers.org/opendata/schema"},
                "prov:wasGeneratedBy": "scripts/build_entities.py",
                "dcat:distribution": {"@type": "dcat:Distribution", "dcat:downloadURL": {"@id": RAW_BASE + rel},
                                      "dcat:mediaType": "application/n-triples"},
            })
            continue
        data = json.loads(text)
        info = data.get("dataset_info", {})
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
