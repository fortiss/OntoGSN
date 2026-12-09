#!/usr/bin/env python3
"""Regenerate augmentation/serializations/ from ontogsn-augmentation.ttl and ontogsn-main.ttl.

    python development/dev_tools/build_augmentation.py            # rewrite the 23 derived files
    python development/dev_tools/build_augmentation.py --check    # fail if they are out of date (CI)

Two contents x 3 scopes x 3 formats (Turtle, RDF/XML and JSON-LD) = 18 files, and 5 files
of shapes. variants.py makes each graph, and its header says what a row and a scope are. This
script writes the files and makes sure that nothing is lost.

CONTENT - which ontology the file holds:

    ontogsn-augmentation-<scope>             The row "augmentation" of variants.py:
                                             OntoGSN-Augmentation only.
    ontogsn-augmentation-with-main-<scope>   The row "everything": OntoGSN-Augmentation
                                             together with OntoGSN-Main.

ontogsn-augmentation-with-main-shapes holds the SHACL shapes of OntoGSN-Main and of the
Augmentation as one graph, in the three formats: the union of ontogsn-main-shapes.ttl and
ontogsn-augmentation-shapes.ttl, with nothing added and nothing removed.

ontogsn-augmentation-shapes holds the shapes of the Augmentation alone, in RDF/XML and
JSON-LD. The Turtle file is the source, augmentation/shapes/ontogsn-augmentation-shapes.ttl.

The script stops if the Augmentation names another version of OntoGSN-Main than
ontogsn-main.ttl has, because a file with the two then holds a pair that nobody checked.
"""
import argparse
import os
import sys

from rdflib import BNode, Graph, URIRef

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # serialize(), verify()
import variants                               # graph(), canonical(), versions()

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = os.path.join(REPO, "augmentation", "serializations")
SHAPES_STEM = "ontogsn-augmentation-shapes"
ALL_SHAPES_STEM = "ontogsn-augmentation-with-main-shapes"
# row of variants.py -> the stem of its files
STEMS = {"augmentation": "ontogsn-augmentation", "everything": "ontogsn-augmentation-with-main"}

MAIN = variants.ONTOLOGY
AUGMENTATION = variants.AUGMENTATION
PROSE = variants.AUGMENTATION_PROSE


def named(triples):
    return {t for t in triples if not any(isinstance(x, BNode) for x in t)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    sources = variants.read_sources(variants.SOURCES)
    main_graph, augmentation = Graph(), Graph()
    main_graph.parse(data=sources["main"], format="turtle")
    augmentation.parse(data=sources["augmentation"], format="turtle")
    main_version, version, written_against = variants.versions(sources)
    print(f"ontogsn-augmentation.ttl: {len(augmentation)} triples, version {version}")
    print(f"ontogsn-main.ttl: {len(main_graph)} triples, version {main_version}")
    if written_against != main_version:
        sys.exit(f"\nthe Augmentation names OntoGSN-Main {written_against}, and ontogsn-main.ttl "
                 f"is {main_version} - refusing to write the two as one file")

    graphs = {f"{stem}-{scope}": variants.graph(sources, row, scope)
              for row, stem in STEMS.items() for scope in variants.SCOPES}

    # Nothing may be lost: each named triple of a source is in the complete file, except
    # the ontology nodes, which the header of the file replaces.
    for stem, in_sources in (("ontogsn-augmentation", named(augmentation)),
                             ("ontogsn-augmentation-with-main",
                              named(main_graph) | named(augmentation))):
        dropped = ({t for t in in_sources if t[0] not in (MAIN, AUGMENTATION)}
                   - named(graphs[f"{stem}-complete"]))
        if dropped:
            for triple in sorted(dropped, key=str)[:10]:
                print("    " + " ".join(augmentation.qname(x) if isinstance(x, URIRef)
                                        else str(x)[:40] for x in triple))
            sys.exit(f"\n{len(dropped)} named triples of the sources are not in "
                     f"{stem}-complete - refusing to write a file that loses axioms")
        # and the lower scopes hold what their names say
        for scope in ("pruned", "skeletal"):
            left = [t for t in graphs[f"{stem}-{scope}"]
                    if str(t[1]).startswith(str(variants.SWRL))
                    or (scope == "skeletal" and t[1] in PROSE and t[0] != AUGMENTATION)]
            if left:
                sys.exit(f"\n{stem}-{scope} still holds {len(left)} triple(s) of a rule "
                         "or of prose - not written")

    formats = sorted(variants.FORMATS.items())
    # (stem, row, scope, formats)
    outputs = sorted((f"{stem}-{scope}", row, scope, formats)
                     for row, stem in STEMS.items() for scope in variants.SCOPES)
    # the shapes of the Augmentation have a Turtle source, so only the other formats
    outputs.append((SHAPES_STEM, "augmentation", variants.SHAPES,
                    [pair for pair in formats if pair[0] != "ttl"]))
    outputs.append((ALL_SHAPES_STEM, "everything", variants.SHAPES, formats))

    os.makedirs(OUT_DIR, exist_ok=True)
    stale, written, sizes = [], 0, []
    for stem, row, scope, formats in outputs:
        canonical = variants.canonical(sources, row, scope)
        sizes.append((stem, len(canonical)))
        for extension, fmt in formats:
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
            # the same check as build.py: the file says what the graph says
            rebuilt = Graph()
            rebuilt.parse(path, format=fmt)
            ok, _ = build.verify(canonical, rebuilt)
            if not ok:
                sys.exit(f"{stem}.{extension} does not say the same thing as its "
                         "sources - not written")
            written += 1

    print()
    for stem, size in sizes:
        print(f"  {stem:42} {size:>5} triples")
    print("\nevery axiom of the sources is in the complete files; nothing dropped")

    total = sum(len(formats) for _, _, _, formats in outputs)
    if args.check:
        if stale:
            sys.exit(f"\nout of date: {', '.join(stale)}\n"
                     "run python development/dev_tools/build_augmentation.py")
        print(f"all {total} files are current")
    else:
        print(f"wrote {written} of {total} files to "
              f"{os.path.relpath(OUT_DIR, REPO).replace(os.sep, '/')}/")


if __name__ == "__main__":
    main()
