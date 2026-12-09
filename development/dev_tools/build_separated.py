#!/usr/bin/env python3
"""Regenerate ontology/serializations/separated/ from ontogsn-main.ttl.

    python development/dev_tools/build_separated.py            # rewrite the 54 derived files
    python development/dev_tools/build_separated.py --check    # fail if they are out of date (CI)

Two axes: 6 modules x 3 scopes = 18 graphs. Each graph has 3 formats (Turtle, RDF/XML and
JSON-LD), so the folder has 54 files. variants.py makes each graph, and its header says what
a scope and a module are. This script writes the files and makes sure that nothing is lost.

A full rewrite takes about a minute and a quarter, because every file written is re-parsed
and compared to its source by graph isomorphism, and blank-node canonicalisation is not
cheap on the two graphs with all sections. `--check` writes nothing, so that is the one to
put in CI.
"""
import argparse
import os
import sys

from rdflib import BNode, Graph, URIRef
from rdflib.namespace import OWL

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # serialize(), verify()
import variants                               # graph(), canonical(), notes()

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(REPO, "ontology", "serializations")

SOURCE = os.path.join(REPO, "ontology", "ontogsn-main.ttl")
OUT_DIR = os.path.join(HERE, "separated")

ONTOLOGY = variants.ONTOLOGY
FORMATS = variants.FORMATS


def stems():
    """-> {filename stem -> (scope, section)}. The file with all sections has no section in
    its name."""
    out = {}
    for scope in variants.SCOPES:
        out[f"ontogsn-main-{scope}"] = (scope, None)
        for section in variants.SECTIONS:
            out[f"ontogsn-main-{scope}-{section}"] = (scope, section)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    sources = variants.read_sources(("main",))
    source = Graph()
    source.parse(data=sources["main"], format="turtle")
    version = str(source.value(ONTOLOGY, OWL.versionInfo) or "unknown")
    print(f"ontogsn-main.ttl: {len(source)} triples, version {version}")
    for line in variants.notes(sources):
        print(line)

    graphs = {stem: variants.graph(sources, "main", scope, section)
              for stem, (scope, section) in stems().items()}

    # Nothing may be lost. Every named triple of ontogsn-main.ttl has to survive into
    # the complete file with all sections - which is itself assembled only from the five sections, so this
    # also proves the sections between them cover the whole ontology. The owl:Ontology
    # node is excluded because every file states a header of its own instead.
    def named(g):
        return {t for t in g if not any(isinstance(x, BNode) for x in t)}

    dropped = ({t for t in named(source) if t[0] != ONTOLOGY}
               - named(graphs["ontogsn-main-complete"]))
    if dropped:
        for triple in sorted(dropped, key=str)[:10]:
            print("    " + " ".join(source.qname(x) if isinstance(x, URIRef)
                                    else str(x)[:40] for x in triple))
        sys.exit(f"\n{len(dropped)} named triples of ontogsn-main.ttl reach no section - "
                 "refusing to write a partition that loses axioms")

    os.makedirs(OUT_DIR, exist_ok=True)
    stale, written = [], 0
    for stem, (scope, section) in sorted(stems().items()):
        canonical = variants.canonical(sources, "main", scope, section)
        for extension, fmt in sorted(FORMATS.items()):
            path = os.path.join(OUT_DIR, f"{stem}.{extension}")
            text = build.serialize(canonical, fmt)
            current = None
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    current = fh.read()
            if current == text:
                continue
            if args.check:
                stale.append(f"{stem}.{extension}")
                continue
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            # a derived file that does not say the same thing as its source is worse
            # than no file at all - the same check build.py makes
            rebuilt = Graph()
            rebuilt.parse(path, format=fmt)
            ok, _ = build.verify(canonical, rebuilt)
            if not ok:
                sys.exit(f"{stem}.{extension} does not say the same thing as "
                         "ontogsn-main.ttl - not written")
            written += 1

    counts = {stem: len(g) for stem, g in graphs.items()}
    print()
    for stem in sorted(counts):
        print(f"  {stem:28} {counts[stem]:>5} triples")

    print("\nevery axiom of ontogsn-main.ttl lands in a section; nothing dropped")

    if args.check:
        if stale:
            sys.exit(f"\nout of date: {', '.join(stale)}\n"
                     "run python development/dev_tools/build_separated.py")
        print(f"all {len(graphs) * len(FORMATS)} files are current")
    else:
        print(f"wrote {written} of {len(graphs) * len(FORMATS)} files to "
              f"{os.path.relpath(OUT_DIR, os.path.dirname(HERE))}/")


if __name__ == "__main__":
    main()
