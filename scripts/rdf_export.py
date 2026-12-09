"""RDF export of the built entity and relationship files (used by build_entities.py).

Each record is read as JSON-LD through ontology/generated/context.jsonld, typed with its ontology class,
and given language-tagged copies of its translated fields. Relationship records become typed nodes and a
direct edge `<source> cm:<relationship_type> <target>` for simple querying. Nested objects get stable IRIs
(`<record>/<field>/<n>`) instead of blank nodes, so the output is byte-for-byte reproducible.
"""

import json
from pathlib import Path

from rdflib import RDF, Graph, Literal, URIRef

ROOT = Path(__file__).resolve().parent.parent
CONTEXT = json.loads((ROOT / "ontology" / "generated" / "context.jsonld").read_text(encoding="utf-8"))["@context"]
CM = "https://changemappers.org/opendata/ontology/"
ID = "https://changemappers.org/opendata/id/"
NOT_RDF = ("extensions", "translations")  # verbatim source fields stay JSON-only


DEFS = json.loads((ROOT / "schemas" / "changemappers.schema.json").read_text(encoding="utf-8"))["$defs"]


def _class_of(prop: dict):
    """Class name a JSON Schema property refers to (for nested objects), if any."""
    for p in [prop, prop.get("items", {})] + prop.get("anyOf", []) + prop.get("items", {}).get("anyOf", []):
        ref = p.get("$ref", "") if isinstance(p, dict) else ""
        if ref.startswith("#/$defs/") and "properties" in DEFS.get(ref[8:], {}):
            return ref[8:]
    return None


def _name_nested(value, path: str, cls):
    """Give nested objects a stable IRI and their ontology class."""
    if isinstance(value, list):
        return [_name_nested(v, f"{path}/{i}", cls) for i, v in enumerate(value, 1)]
    if isinstance(value, dict) and cls:
        props = DEFS[cls]["properties"]
        node = {"@id": path, "@type": CM + cls}
        for k, v in value.items():
            node[k] = _name_nested(v, f"{path}/{k}", _class_of(props.get(k, {})))
        return node
    return value


def _iri(term: str) -> URIRef:
    entry = CONTEXT.get(term)
    iri = entry.get("@id") if isinstance(entry, dict) else entry
    prefix, _, local = (iri or f"cm:{term}").partition(":")
    base = CONTEXT.get(prefix)
    base = base.get("@id") if isinstance(base, dict) else base
    return URIRef(base + local if base and local else CM + term)


def add_records(graph: Graph, records: list, cls: str) -> None:
    doc = []
    for rec in records:
        props = DEFS[cls]["properties"]
        node = {k: _name_nested(v, f"{rec['id']}/{k}", _class_of(props.get(k, {})))
                for k, v in rec.items() if k not in NOT_RDF}
        doc.append(node)
        subject = URIRef(ID + rec["id"])
        graph.add((subject, RDF.type, URIRef(CM + cls)))
        for lang, fields in (rec.get("translations") or {}).items():
            for field, value in fields.items():
                graph.add((subject, _iri(field), Literal(value, lang=lang)))
    graph.parse(data=json.dumps({"@context": CONTEXT, "@graph": doc}), format="json-ld")


def add_relationships(graph: Graph, records: list, cls: str) -> None:
    add_records(graph, records, cls)
    for rec in records:
        graph.add((URIRef(ID + rec["source_id"]), URIRef(CM + rec["relationship_type"]), URIRef(ID + rec["target_id"])))


def ntriples(graph: Graph) -> str:
    lines = sorted(set(graph.serialize(format="nt").splitlines()) - {""})
    return "\n".join(lines) + "\n"
