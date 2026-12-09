#!/usr/bin/env python3
"""Mirror canonical Changemappers data into this repository and derive the RDG taxonomy.

Upstream source of truth (in the changemappers application repository, at HEAD):
  - docs/data/<locale>/*.json      -> data/upstream/changemappers/<locale>/*.json (byte-identical)
  - src/lib/taxonomy/index.ts      -> data/upstream/changemappers/rdg-taxonomy.json (parsed)

Derived, never hand-edited:
  - ontology/taxonomies/domains.yml      RDG domains, goals, social causes/topics, legacy aliases
  - ontology/taxonomies/rdg.skos.jsonld  SKOS concept schemes for the same
  - docs/taxonomies/domains.md           human-readable table
  - ontology/schema/rdg.yaml             LinkML enums of RDG ids, imported by the ontology
  - docs/upstream/rdg-title-drift.md     goals whose app content title differs from the canonical one (a proposal for upstream)

Hand-maintained input:
  - ontology/taxonomies/rdg-v04-candidates.yml  RDG v0.4 candidate concepts, published in rdg.skos.jsonld

Usage:
  python scripts/sync_upstream.py --upstream ../changemappers   # pull from upstream HEAD
  python scripts/sync_upstream.py --check                        # offline: verify mirror + derived files
  python scripts/sync_upstream.py --check --upstream ../changemappers  # also verify against upstream HEAD
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MIRROR = ROOT / "data" / "upstream" / "changemappers"
MANIFEST = MIRROR / "MANIFEST.json"
TAXONOMY_JSON = MIRROR / "rdg-taxonomy.json"
DOMAINS_YML = ROOT / "ontology" / "taxonomies" / "domains.yml"
SKOS_JSONLD = ROOT / "ontology" / "taxonomies" / "rdg.skos.jsonld"
DOMAINS_MD = ROOT / "docs" / "taxonomies" / "domains.md"
DRIFT_MD = ROOT / "docs" / "upstream" / "rdg-title-drift.md"
RDG_LINKML = ROOT / "ontology" / "schema" / "rdg.yaml"
CANDIDATES_YML = ROOT / "ontology" / "taxonomies" / "rdg-v04-candidates.yml"

DATA_PREFIX = "docs/data/"
TAXONOMY_TS = "src/lib/taxonomy/index.ts"
LOCALES = ("en", "es", "hu")
BASE_IRI = "https://changemappers.org/opendata/ontology/"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def git_bytes(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def upstream_files(repo: Path) -> list:
    names = git(repo, "ls-tree", "-r", "--name-only", "HEAD", DATA_PREFIX).splitlines()
    return sorted(n for n in names if re.fullmatch(rf"{DATA_PREFIX}({'|'.join(LOCALES)})/[^/]+\.json", n))


# --- taxonomy parsing -------------------------------------------------------

def _block(src: str, name: str) -> str:
    m = re.search(rf"\b{name}\s*=\s*([\[{{])", src)
    if not m:
        raise ValueError(f"{TAXONOMY_TS}: {name} not found")
    open_ch = m.group(1)
    close_ch = "]" if open_ch == "[" else "}"
    depth, start = 0, m.start(1)
    for i in range(start, len(src)):
        if src[i] == open_ch:
            depth += 1
        elif src[i] == close_ch:
            depth -= 1
            if depth == 0:
                return src[start:i + 1]
    raise ValueError(f"{TAXONOMY_TS}: unbalanced {name}")


def _str(tok: str) -> str:
    return tok[1:-1].replace("\\'", "'")


STR = r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\""


def parse_taxonomy(src: str) -> dict:
    domains = [
        {"id": d, "name": _str(n), "sort_order": int(o), "rdg_range": _str(r)}
        for d, n, o, r in re.findall(
            rf"id:\s*'(D\d)',\s*name:\s*({STR}),\s*sortOrder:\s*(\d+),\s*rdgRange:\s*({STR})",
            _block(src, "RDG_DOMAINS"),
        )
    ]
    rows = [[_str(t) for t in re.findall(STR, r)] for r in re.findall(r"\[([^\[\]]+)\]", _block(src, "RDG_ROWS"))]
    goals = [
        {"id": i, "number": n + 1, "domain_id": d, "official_title": t, "slug": s, "sort_order": n + 1}
        for n, (i, d, t, s) in enumerate(rows)
    ]
    crows = [[_str(t) for t in re.findall(STR, r)] for r in re.findall(r"\[([^\[\]]+)\]", _block(src, "CAUSE_ROWS"))]
    causes = [
        {"slug": s, "title": t, "kind": k, "primary_rdg_id": p, "cross_rdg_ids": [c for c in x.split(",") if c]}
        for s, t, k, p, x in crows
    ]
    aliases = dict(
        (_str(k) if k[0] in "'\"" else k, v)
        for k, v in re.findall(rf"({STR}|[A-Z_][A-Z0-9_]*)\s*:\s*'(RDG\d\d)'", _block(src, "LEGACY_RDG_KEY_ALIASES"))
    )
    if len(domains) != 5 or len(goals) != 30:
        raise ValueError(f"unexpected taxonomy shape: {len(domains)} domains, {len(goals)} goals")
    return {"domains": domains, "goals": goals, "social_causes": causes, "legacy_key_aliases": aliases}


# --- derived taxonomy artifacts --------------------------------------------

def load_mirror_causes() -> dict:
    return {loc: json.loads((MIRROR / loc / "causes.json").read_text(encoding="utf-8")) for loc in LOCALES}


def build_domains_yml(tax: dict, causes: dict) -> str:
    by_rdg = {loc: {c["primaryRdgId"]: c for c in rows if c.get("taxonomyKind") == "rdg-goal"} for loc, rows in causes.items()}
    out_domains = []
    for d in tax["domains"]:
        rdgs = []
        for g in (g for g in tax["goals"] if g["domain_id"] == d["id"]):
            en = by_rdg["en"].get(g["id"], {})
            rdgs.append({
                "id": g["id"],
                "number": g["number"],
                "slug": g["slug"],
                "title": g["official_title"],
                "legacy_slug": en.get("slug"),
                "content_titles": {loc: by_rdg[loc].get(g["id"], {}).get("title") for loc in LOCALES},
                "description": en.get("description"),
                "problems": en.get("problems"),
                "solutions": en.get("solutions"),
            })
        out_domains.append({**d, "rdgs": rdgs})
    doc = {
        "metadata": {
            "taxonomy_id": "rdg",
            "generated_by": "scripts/sync_upstream.py",
            "source": f"changemappers:{TAXONOMY_TS} + docs/data/<locale>/causes.json",
            "description": (
                "Regenerative Developmental Goals: 5 domains (D1-D5) and 30 goals (RDG01-RDG30), plus the "
                "open list of social causes and topics mapped to one primary RDG and optional cross-RDGs. "
                "Official titles are the published RDG titles, carried by the app's taxonomy module. content_titles "
                "carry the localized titles used in the upstream content catalog."
            ),
        },
        "domains": out_domains,
        "social_causes": tax["social_causes"],
        "legacy_key_aliases": tax["legacy_key_aliases"],
    }
    header = "# GENERATED by scripts/sync_upstream.py from upstream changemappers. Do not edit by hand.\n"
    return header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)


def build_skos(tax: dict, causes: dict) -> str:
    rdg_scheme, cause_scheme = BASE_IRI + "rdg", BASE_IRI + "social-causes"
    by_rdg = {loc: {c["primaryRdgId"]: c for c in rows if c.get("taxonomyKind") == "rdg-goal"} for loc, rows in causes.items()}
    by_slug = {loc: {c["slug"]: c for c in rows} for loc, rows in causes.items()}
    graph = [
        {"@id": rdg_scheme, "@type": "skos:ConceptScheme", "skos:prefLabel": {"@language": "en", "@value": "Regenerative Developmental Goals"},
         "skos:hasTopConcept": [{"@id": f"{rdg_scheme}/{d['id']}"} for d in tax["domains"]]},
        {"@id": cause_scheme, "@type": "skos:ConceptScheme", "skos:prefLabel": {"@language": "en", "@value": "Social causes and topics"}},
    ]
    for d in tax["domains"]:
        graph.append({"@id": f"{rdg_scheme}/{d['id']}", "@type": "skos:Concept", "skos:notation": d["id"],
                      "skos:prefLabel": {"@language": "en", "@value": d["name"]},
                      "skos:inScheme": {"@id": rdg_scheme}, "skos:topConceptOf": {"@id": rdg_scheme}})
    for g in tax["goals"]:
        alt = [{"@language": loc, "@value": by_rdg[loc][g["id"]]["title"]} for loc in LOCALES if g["id"] in by_rdg[loc]]
        node = {"@id": f"{rdg_scheme}/{g['id']}", "@type": "skos:Concept", "skos:notation": g["id"],
                "skos:prefLabel": {"@language": "en", "@value": g["official_title"]}, "skos:altLabel": alt,
                "skos:broader": {"@id": f"{rdg_scheme}/{g['domain_id']}"}, "skos:inScheme": {"@id": rdg_scheme}}
        if g["id"] in by_rdg["en"]:
            node["skos:definition"] = {"@language": "en", "@value": by_rdg["en"][g["id"]]["description"]}
        graph.append(node)
    cand = yaml.safe_load(CANDIDATES_YML.read_text(encoding="utf-8"))
    cand_scheme = BASE_IRI + cand["scheme"]["id"]
    graph.append({"@id": cand_scheme, "@type": "skos:ConceptScheme",
                  "skos:prefLabel": {"@language": "en", "@value": cand["scheme"]["label"]},
                  "skos:definition": {"@language": "en", "@value": cand["scheme"]["definition"]}})
    for c in cand["concepts"]:
        node = {"@id": f"{cand_scheme}/{c['slug']}", "@type": "skos:Concept", "skos:notation": c["slug"],
                "skos:prefLabel": {"@language": "en", "@value": c["label"]}, "skos:inScheme": {"@id": cand_scheme},
                "skos:topConceptOf": {"@id": cand_scheme},
                "skos:broader": [{"@id": f"{rdg_scheme}/{x}"} for x in c.get("narrower", [])],
                "skos:related": [{"@id": f"{rdg_scheme}/{x}"} for x in c.get("related", [])]}
        if c.get("scope_note"):
            node["skos:scopeNote"] = {"@language": "en", "@value": c["scope_note"]}
        graph.append(node)
    for c in tax["social_causes"]:
        labels = [{"@language": loc, "@value": by_slug[loc][c["slug"]]["title"]} for loc in LOCALES if c["slug"] in by_slug[loc]]
        graph.append({"@id": f"{cause_scheme}/{c['slug']}", "@type": "skos:Concept", "skos:notation": c["slug"],
                      "skos:prefLabel": labels or {"@language": "en", "@value": c["title"]}, "skos:inScheme": {"@id": cause_scheme},
                      "skos:broadMatch": {"@id": f"{rdg_scheme}/{c['primary_rdg_id']}"},
                      "skos:relatedMatch": [{"@id": f"{rdg_scheme}/{x}"} for x in c["cross_rdg_ids"]]})
    doc = {"@context": {"skos": "http://www.w3.org/2004/02/skos/core#"}, "@graph": graph}
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def build_domains_md(tax: dict) -> str:
    goals = {d["id"]: [g for g in tax["goals"] if g["domain_id"] == d["id"]] for d in tax["domains"]}
    lines = [
        "<!-- GENERATED by scripts/sync_upstream.py. Do not edit by hand. -->",
        "# RDG Domain Taxonomy",
        "",
        "Changemappers classifies causes, topics and contributions with the Regenerative Developmental Goals (RDGs):",
        "5 domains (`D1`-`D5`), each holding 6 of the 30 goals (`RDG01`-`RDG30`). Social causes and topics are an open",
        "list; each maps to one primary RDG and optional cross-RDGs. Always store the stable id (`RDG07`), never a title.",
        "",
        "Machine-readable forms: [`ontology/taxonomies/domains.yml`](../../ontology/taxonomies/domains.yml) and the SKOS",
        "concept schemes in [`ontology/taxonomies/rdg.skos.jsonld`](../../ontology/taxonomies/rdg.skos.jsonld).",
        "The canonical goal list is the published RDG set (RDG Framework v0.3, Part III), as harmonized in",
        "[`docs/rdg/DECISIONS-2026-12-harmonization.md`](../rdg/DECISIONS-2026-12-harmonization.md); this table is",
        "mirrored from the Changemappers application, which carries it in `src/lib/taxonomy/index.ts`.",
        "",
    ]
    for d in tax["domains"]:
        lines += [f"## {d['id']} - {d['name']}", "", "| Id | Goal | Slug |", "|---|---|---|"]
        lines += [f"| `{g['id']}` | {g['official_title']} | `{g['slug']}` |" for g in goals[d["id"]]]
        lines.append("")
    cand = yaml.safe_load(CANDIDATES_YML.read_text(encoding="utf-8"))
    lines += ["## RDG v0.4 candidate concepts", "",
              "Sub-themes of published goals, open to community deliberation toward a future v0.4. They are not goals.",
              "Source: [`ontology/taxonomies/rdg-v04-candidates.yml`](../../ontology/taxonomies/rdg-v04-candidates.yml).",
              "", "| Concept | Sub-theme of | Note |", "|---|---|---|"]
    lines += [f"| {c['label']} | {', '.join(f'`{x}`' for x in c.get('narrower', [])) or '-'} | {c.get('scope_note', '')} |"
              for c in cand["concepts"]]
    lines.append("")
    lines += ["## Social causes and topics", "", "| Slug | Title | Kind | Primary RDG | Cross RDGs |", "|---|---|---|---|---|"]
    lines += [f"| `{c['slug']}` | {c['title']} | {c['kind']} | `{c['primary_rdg_id']}` | {', '.join(c['cross_rdg_ids'])} |"
              for c in tax["social_causes"]]
    return "\n".join(lines) + "\n"


def build_rdg_linkml(tax: dict) -> str:
    """LinkML enums for RDG ids; each value's meaning is its SKOS concept, so JSON strings become concept IRIs in RDF."""
    doc = {
        "id": "https://changemappers.org/opendata/schema/rdg",
        "name": "changemappers-rdg",
        "title": "RDG taxonomy enums (generated)",
        "default_prefix": "cm",
        "default_range": "string",
        "prefixes": {"linkml": "https://w3id.org/linkml/", "cm": BASE_IRI, "rdg": BASE_IRI + "rdg/"},
        "imports": ["linkml:types"],
        "enums": {
            "RdgDomainEnum": {"description": "RDG domain ids", "permissible_values": {
                d["id"]: {"description": d["name"], "meaning": f"rdg:{d['id']}"} for d in tax["domains"]}},
            "RdgGoalEnum": {"description": "Regenerative Developmental Goal ids", "permissible_values": {
                g["id"]: {"description": g["official_title"], "meaning": f"rdg:{g['id']}"} for g in tax["goals"]}},
        },
    }
    header = "# GENERATED by scripts/sync_upstream.py from upstream changemappers. Do not edit by hand.\n"
    return header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110)


def build_drift_md(tax: dict) -> str:
    """Goals whose title in the app's content catalog (docs/data/<locale>/causes.json) differs from the canonical one."""
    content = {loc: {c["primaryRdgId"]: c for c in json.loads((MIRROR / loc / "causes.json").read_text(encoding="utf-8"))
                     if c.get("taxonomyKind") == "rdg-goal"} for loc in ("en", "es", "hu")}
    rows = []
    for g in tax["goals"]:
        current = re.sub(r"^RDG \d+: ", "", content["en"].get(g["id"], {}).get("title", ""))
        if current and current != g["official_title"]:
            rows.append((g, current))
    lines = [
        "<!-- GENERATED by scripts/sync_upstream.py. Do not edit by hand. -->",
        "# Proposal for the Changemappers app: align RDG content titles",
        "",
        f"In the app's content catalog (`docs/data/<locale>/causes.json`), {len(rows)} of {len(tax['goals'])} RDG goal "
        "records carry an English title that differs from the canonical one in the app's taxonomy module "
        "(`src/lib/taxonomy/index.ts`). The canonical list is the published RDG set, as decided in "
        "[`docs/rdg/DECISIONS-2026-12-harmonization.md`](../rdg/DECISIONS-2026-12-harmonization.md).",
        "",
        "Suggested next step for the app maintainers: align each content title listed below to the canonical title. "
        "Spanish and Hungarian titles are shown for reference; where the English change is more than wording, they "
        "need a translator's review. This table regenerates on every sync and empties itself once upstream is aligned.",
        "",
        "| Id | Current content title (en) | Canonical title | Current es | Current hu |",
        "|---|---|---|---|---|",
    ]
    for g, current in rows:
        es = content["es"].get(g["id"], {}).get("title", "")
        hu = content["hu"].get(g["id"], {}).get("title", "")
        lines.append(f"| `{g['id']}` | {current} | {g['official_title']} | {es} | {hu} |")
    if not rows:
        lines.append("| | All goals are aligned. | | | |")
    return "\n".join(lines) + "\n"


def derived_outputs() -> dict:
    tax = json.loads(TAXONOMY_JSON.read_text(encoding="utf-8"))
    causes = load_mirror_causes()
    return {DOMAINS_YML: build_domains_yml(tax, causes), SKOS_JSONLD: build_skos(tax, causes),
            DOMAINS_MD: build_domains_md(tax), RDG_LINKML: build_rdg_linkml(tax), DRIFT_MD: build_drift_md(tax)}


# --- commands ---------------------------------------------------------------

def sync(repo: Path) -> None:
    if git(repo, "status", "--porcelain", "--", DATA_PREFIX, TAXONOMY_TS).strip():
        print(f"note: {repo} has uncommitted changes under {DATA_PREFIX} or {TAXONOMY_TS}; mirroring HEAD only")
    files = upstream_files(repo)
    wanted = set()
    manifest_files = {}
    for name in files:
        rel = name[len(DATA_PREFIX):]
        data = git_bytes(repo, "show", f"HEAD:{name}")
        json.loads(data)  # upstream must be valid JSON
        dest = MIRROR / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        wanted.add(dest)
        manifest_files[rel] = {
            "upstream_path": name,
            "sha256": sha256(data),
            "last_modified": git(repo, "log", "-1", "--format=%cI", "HEAD", "--", name).strip(),
        }
    for stale in MIRROR.glob("*/*.json"):
        if stale not in wanted:
            stale.unlink()
            print(f"removed stale {stale.relative_to(ROOT)}")

    ts_src = git_bytes(repo, "show", f"HEAD:{TAXONOMY_TS}")
    TAXONOMY_JSON.write_text(json.dumps(parse_taxonomy(ts_src.decode("utf-8")), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    manifest = {
        "upstream": "changemappers",
        "commit": git(repo, "rev-parse", "HEAD").strip(),
        "commit_date": git(repo, "log", "-1", "--format=%cI", "HEAD").strip(),
        "license": "CC-BY-SA-4.0",
        "taxonomy_source": {
            "upstream_path": TAXONOMY_TS,
            "sha256": sha256(ts_src),
            "last_modified": git(repo, "log", "-1", "--format=%cI", "HEAD", "--", TAXONOMY_TS).strip(),
        },
        "files": manifest_files,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for path, text in derived_outputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(f"synced {len(files)} files from changemappers@{manifest['commit'][:9]}")


def check(repo) -> int:
    errors = []
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    on_disk = {str(p.relative_to(MIRROR)) for p in MIRROR.glob("*/*.json")}
    for rel, meta in manifest["files"].items():
        p = MIRROR / rel
        if not p.exists():
            errors.append(f"missing mirror file {rel}")
        elif sha256(p.read_bytes()) != meta["sha256"]:
            errors.append(f"{rel} differs from manifest (mirror files must not be hand-edited)")
    errors += [f"unmanifested mirror file {r}" for r in sorted(on_disk - set(manifest["files"]))]
    try:
        derived = derived_outputs()
    except (ValueError, KeyError) as e:
        derived = {}
        errors.append(f"cannot derive taxonomy from mirror: {e}")
    for path, text in derived.items():
        if path.read_text(encoding="utf-8") != text:
            errors.append(f"{path.relative_to(ROOT)} is stale; run scripts/sync_upstream.py")
    if repo:
        head = git(repo, "rev-parse", "HEAD").strip()
        upstream = {n[len(DATA_PREFIX):]: sha256(git_bytes(repo, "show", f"HEAD:{n}")) for n in upstream_files(repo)}
        local = {k: v["sha256"] for k, v in manifest["files"].items()}
        for rel in sorted(set(upstream) | set(local)):
            if upstream.get(rel) != local.get(rel):
                errors.append(f"{rel}: out of sync with changemappers@{head[:9]}")
        if sha256(git_bytes(repo, "show", f"HEAD:{TAXONOMY_TS}")) != manifest["taxonomy_source"]["sha256"]:
            errors.append(f"{TAXONOMY_TS}: out of sync with changemappers@{head[:9]}")
    for e in errors:
        print(f"  {e}")
    print(f"upstream sync check: {'FAILED' if errors else 'PASSED'} (manifest commit {manifest['commit'][:9]})")
    return 1 if errors else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", type=Path, help="path to a local changemappers checkout")
    ap.add_argument("--check", action="store_true", help="verify instead of writing")
    args = ap.parse_args()
    if args.check:
        return check(args.upstream)
    if not args.upstream:
        ap.error("--upstream is required to sync")
    sync(args.upstream)
    return 0


if __name__ == "__main__":
    sys.exit(main())
