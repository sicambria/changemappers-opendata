#!/usr/bin/env python3
"""Validate the RDF export (data/rdf/changemappers.nt) against the generated SHACL shapes."""

import collections
import sys
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace

ROOT = Path(__file__).resolve().parent.parent
SH = Namespace("http://www.w3.org/ns/shacl#")


def main() -> int:
    data = Graph().parse(ROOT / "data" / "rdf" / "changemappers.nt")
    shapes = Graph().parse(ROOT / "ontology" / "generated" / "shapes.shacl.ttl")
    conforms, report, _ = validate(data, shacl_graph=shapes, inference="none")
    if conforms:
        print(f"shacl: PASSED ({len(data)} triples)")
        return 0
    counts = collections.Counter()
    for r in report.subjects(None, SH.ValidationResult):
        counts[(str(report.value(r, SH.sourceConstraintComponent)).split("#")[-1],
                str(report.value(r, SH.resultPath)), str(report.value(r, SH.resultMessage))[:160])] += 1
    for (component, path, message), n in counts.most_common(30):
        print(f"{n:5d}  {component}  {path}\n       {message}")
    print(f"shacl: FAILED ({sum(counts.values())} violations)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
