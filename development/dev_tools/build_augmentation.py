#!/usr/bin/env python3
"""Regenerate augmentation/serializations/ from ontogsn-augmentation.ttl and ontogsn.ttl.

    python development/dev_tools/build_augmentation.py            # rewrite the 23 derived files
    python development/dev_tools/build_augmentation.py --check    # fail if they are out of date (CI)

Two contents x 3 scopes x 3 formats (Turtle, RDF/XML and JSON-LD) = 18 files, and 5 files
of shapes.

CONTENT - which ontology the file holds:

    ontogsn-augmentation-<scope>             OntoGSN-Augmentation only. The file imports
                                             OntoGSN-Main and PROV-O, as the source does.
    ontogsn-augmentation-with-main-<scope>   OntoGSN-Augmentation together with OntoGSN-Main,
                                             so that a tool can load one file. The file does
                                             not import OntoGSN-Main. It keeps the import of
                                             PROV-O, which is not part of this repository.

ontogsn-augmentation-with-main-shapes holds the SHACL shapes of OntoGSN-Main and of the
Augmentation as one graph, in the three formats: the union of ontogsn-shapes_0_full.ttl and
ontogsn-augmentation-shapes.ttl, with nothing added and nothing removed. Each ontology node
of the two files stays, because the SPARQL constraints name those nodes for their prefixes.

ontogsn-augmentation-shapes holds the shapes of the Augmentation alone, in RDF/XML and
JSON-LD. The Turtle file is the source, augmentation/shapes/ontogsn-augmentation-shapes.ttl.

SCOPE - what is included. The three levels are the levels of build_separated.py, and the
functions that make them are the functions of that script:

    complete   everything: declarations, logical axioms, annotations, SWRL rules, and the
               publication metadata of the Augmentation
    pruned     complete minus the rule layer (the SWRL rules and the properties flagged
               gsn:inferredOnly) and minus the publication metadata. The annotations of
               the terms are kept.
    skeletal   pruned minus all prose. Declarations and logical axioms only.

The ontology node of each file has the IRI of the Augmentation. It states the version of
the Augmentation and the version of OntoGSN-Main that the file holds or imports. The script
stops if the Augmentation names another version of OntoGSN-Main than ontogsn.ttl has,
because a file with the two then holds a pair that nobody checked.

`skeletal` drops skos:scopeNote in addition to the prose that build_separated.py drops,
because the Augmentation uses that property for prose.
"""
import argparse
import os
import sys

from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import OWL

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # canonical(), serialize(), verify()
import build_separated as separated           # closure(), prune(), add_support()

MAIN_SOURCE = os.path.join(REPO, "ontology", "serializations", "ontogsn.ttl")
SOURCE = os.path.join(REPO, "augmentation", "ontogsn-augmentation.ttl")
OUT_DIR = os.path.join(REPO, "augmentation", "serializations")
MAIN_SHAPES = os.path.join(REPO, "ontology", "shapes", "ontogsn-shapes_0_full.ttl")
SHAPES = os.path.join(REPO, "augmentation", "shapes", "ontogsn-augmentation-shapes.ttl")
SHAPES_STEM = "ontogsn-augmentation-shapes"
ALL_SHAPES_STEM = "ontogsn-augmentation-with-main-shapes"

GSNAUG = Namespace("https://w3id.org/OntoGSN/augmentation#")
MAIN = separated.ONTOLOGY
AUGMENTATION = URIRef("https://w3id.org/OntoGSN/augmentation")
DC = separated.DC

PROSE = separated.PROSE | {separated.SKOS.scopeNote}

CARRIES = {
    "complete": "Includes the SWRL rules, every annotation and the publication metadata.",
    "pruned": "Excludes the SWRL rules, the inferred-only properties and the publication "
              "metadata; the term annotations are kept.",
    "skeletal": "Declarations and logical axioms only - no rules, no prose.",
}


def header(graph, scope, version, main_version, with_main):
    """The owl:Ontology node of a file. 'complete' carries the publication metadata of the
    Augmentation. The other scopes carry only what identifies the file."""
    iri = AUGMENTATION
    out = {(iri, RDF.type, OWL.Ontology),
           (iri, OWL.versionInfo, Literal(version)),
           (iri, GSNAUG.augmentedOntoGSNVersion, Literal(main_version)),
           (iri, DC.source, Literal(str(AUGMENTATION)))}
    if with_main:
        out |= {(iri, DC.source, Literal(str(MAIN))),
                (iri, DC.title, Literal("OntoGSN-Augmentation with OntoGSN-Main", lang="en")),
                (iri, DC.description, Literal(
                    f"The {scope} OntoGSN-Augmentation {version}, together with OntoGSN-Main "
                    f"{main_version}, which it extends. The file holds the terms of "
                    f"OntoGSN-Main, so it does not import that ontology. Generated from "
                    f"ontogsn-augmentation.ttl and ontogsn.ttl by "
                    f"development/dev_tools/build_augmentation.py. {CARRIES[scope]}",
                    lang="en"))}
    else:
        out |= {(iri, DC.title, Literal("OntoGSN-Augmentation", lang="en")),
                (iri, DC.description, Literal(
                    f"The {scope} OntoGSN-Augmentation {version}. The file imports "
                    f"OntoGSN-Main {main_version} and does not hold its terms. Generated "
                    f"from ontogsn-augmentation.ttl by "
                    f"development/dev_tools/build_augmentation.py. {CARRIES[scope]}",
                    lang="en"))}
    # an import is logic, not metadata, so each scope keeps the imports of the Augmentation
    # that the file does not hold
    for imported in graph.objects(AUGMENTATION, OWL.imports):
        if not (with_main and imported == MAIN):
            out.add((iri, OWL.imports, imported))
    if scope == "complete":
        for predicate, obj in graph.predicate_objects(AUGMENTATION):
            if predicate in (RDF.type, OWL.versionInfo, OWL.imports, DC.title,
                             DC.description, DC.source, GSNAUG.augmentedOntoGSNVersion):
                continue
            out.add((iri, predicate, obj))
            # an agent node, such as the publisher with its name and URL
            if isinstance(obj, BNode):
                out |= separated.closure(graph, obj)
    return out


def build_all(graph, augmentation, version, main_version):
    """-> {filename stem -> Graph}. `graph` holds the two sources, `augmentation` the
    Augmentation only."""
    headers = separated.closure(graph, MAIN) | separated.closure(graph, AUGMENTATION)
    contents = (
        # (stem, the triples, the graph that says what a used term is, with OntoGSN-Main)
        ("ontogsn-augmentation", set(augmentation) - headers, augmentation, False),
        ("ontogsn-augmentation-with-main", set(graph) - headers, graph, True),
    )
    graphs = {}
    for stem, everything, declared_in, with_main in contents:
        for scope in separated.SCOPES:
            # the rule layer is read from the two sources: OntoGSN-Main flags the
            # inferred-only properties
            body = everything if scope == "complete" else separated.prune(graph, everything)
            if scope == "skeletal":
                body = {t for t in body if t[1] not in PROSE}
            # the header before the support declarations, as in build_separated.py
            body = body | header(graph, scope, version, main_version, with_main)
            # The file of the Augmentation alone gets a declaration only for a term that
            # the Augmentation declares. The import gives the terms of OntoGSN-Main.
            body = body | separated.add_support(declared_in, body)
            out = Graph()
            for prefix, uri in declared_in.namespaces():
                out.bind(prefix, uri, override=True, replace=True)
            for triple in body:
                out.add(triple)
            graphs[f"{stem}-{scope}"] = out
    return graphs


def build_shapes(paths):
    """The shapes of the given files as one graph."""
    out = Graph()
    for path in paths:
        source = Graph()
        source.parse(path, format="turtle")
        for prefix, uri in source.namespaces():
            out.bind(prefix, uri, override=True, replace=True)
        for triple in source:
            out.add(triple)
    return out


def named(triples):
    return {t for t in triples if not any(isinstance(x, BNode) for x in t)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    main_graph, augmentation = Graph(), Graph()
    main_graph.parse(MAIN_SOURCE, format="turtle")
    augmentation.parse(SOURCE, format="turtle")
    main_version = str(main_graph.value(MAIN, OWL.versionInfo) or "unknown")
    version = str(augmentation.value(AUGMENTATION, OWL.versionInfo) or "unknown")
    written_against = str(augmentation.value(AUGMENTATION, GSNAUG.augmentedOntoGSNVersion))
    print(f"ontogsn-augmentation.ttl: {len(augmentation)} triples, version {version}")
    print(f"ontogsn.ttl: {len(main_graph)} triples, version {main_version}")
    if written_against != main_version:
        sys.exit(f"\nthe Augmentation names OntoGSN-Main {written_against}, and ontogsn.ttl "
                 f"is {main_version} - refusing to write the two as one file")

    # one graph of the two files. The prefixes of the Augmentation come last, so that
    # they decide a prefix that both files bind.
    graph = Graph()
    for source in (main_graph, augmentation):
        for prefix, uri in source.namespaces():
            graph.bind(prefix, uri, override=True, replace=True)
        for triple in source:
            graph.add(triple)

    graphs = build_all(graph, augmentation, version, main_version)

    # Nothing may be lost: each named triple of a source is in the complete file, except
    # the ontology nodes, which the header of the file replaces.
    for stem, sources in (("ontogsn-augmentation", named(augmentation)),
                          ("ontogsn-augmentation-with-main",
                           named(main_graph) | named(augmentation))):
        dropped = ({t for t in sources if t[0] not in (MAIN, AUGMENTATION)}
                   - named(graphs[f"{stem}-complete"]))
        if dropped:
            for triple in sorted(dropped, key=str)[:10]:
                print("    " + " ".join(graph.qname(x) if isinstance(x, URIRef)
                                        else str(x)[:40] for x in triple))
            sys.exit(f"\n{len(dropped)} named triples of the sources are not in "
                     f"{stem}-complete - refusing to write a file that loses axioms")
        # and the lower scopes hold what their names say
        for scope in ("pruned", "skeletal"):
            left = [t for t in graphs[f"{stem}-{scope}"]
                    if str(t[1]).startswith(str(separated.SWRL))
                    or (scope == "skeletal" and t[1] in PROSE and t[0] != AUGMENTATION)]
            if left:
                sys.exit(f"\n{stem}-{scope} still holds {len(left)} triple(s) of a rule "
                         "or of prose - not written")

    formats = sorted(separated.FORMATS.items())
    outputs = [(stem, graphs[stem], formats) for stem in sorted(graphs)]
    # the shapes of the Augmentation have a Turtle source, so only the other formats
    outputs.append((SHAPES_STEM, build_shapes([SHAPES]),
                    [pair for pair in formats if pair[0] != "ttl"]))
    outputs.append((ALL_SHAPES_STEM, build_shapes([MAIN_SHAPES, SHAPES]), formats))

    os.makedirs(OUT_DIR, exist_ok=True)
    stale, written = [], 0
    for stem, content, formats in outputs:
        canonical = build.canonical(content)
        # rdflib reserves `schema` for https://schema.org/, as in build_separated.py
        canonical.bind("schema", "http://schema.org/", override=True, replace=True)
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
    for stem, content, _ in outputs:
        print(f"  {stem:42} {len(content):>5} triples")
    print("\nevery axiom of the sources is in the complete files; nothing dropped")

    total = sum(len(formats) for _, _, formats in outputs)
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
