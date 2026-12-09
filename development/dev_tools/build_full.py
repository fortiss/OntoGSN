#!/usr/bin/env python3
"""Write the derived files of the shapes of OntoGSN-Main.

    python development/dev_tools/build_full.py            # rewrite the 17 derived files
    python development/dev_tools/build_full.py --check    # fail if they are out of date (CI)

The source is ontology/shapes/ontogsn-main-shapes.ttl, the file with the shapes of all
sections. A person edits it. This script writes:

  * ontogsn-main-shapes.rdf and ontogsn-main-shapes.jsonld, the same graph in two formats
  * ontogsn-main-shapes-<section>.ttl, .rdf and .jsonld for each of the five sections

variants.py holds the rule for the cut: a shape is in the section that its
gsn:coreOrExtension names. Each file is made as build.py makes the formats of the ontology,
so an unchanged source gives the same bytes.
"""
import argparse
import os
import sys

from rdflib import Graph

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # serialize(), verify()
import variants                               # canonical(), name()

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(REPO, "ontology", "shapes")


def outputs():
    """-> [(section or None, extension)]. The Turtle file with all sections is the source."""
    out = [(None, extension) for extension in sorted(variants.FORMATS) if extension != "ttl"]
    for section in variants.SECTIONS:
        out += [(section, extension) for extension in sorted(variants.FORMATS)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    sources = variants.read_sources(("main-shapes",))
    try:
        graphs = {section: variants.canonical(sources, "main", variants.SHAPES, section)
                  for section in (None,) + variants.SECTIONS}
    except ValueError as error:
        sys.exit(str(error))

    stale, written = [], 0
    for section, extension in outputs():
        filename = variants.name("main", variants.SHAPES, section, extension)
        path = os.path.join(HERE, filename)
        fmt = variants.FORMATS[extension]
        text = build.serialize(graphs[section], fmt)
        current = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                current = handle.read()
        if current == text:
            continue
        if args.check:
            stale.append(filename)
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        rebuilt = Graph()
        rebuilt.parse(path, format=fmt)
        ok, _ = build.verify(graphs[section], rebuilt)
        if not ok:
            sys.exit(f"{filename} does not say the same thing as its source - not written")
        written += 1

    for section in variants.SECTIONS:
        print(f"  {variants.name('main', variants.SHAPES, section):34} "
              f"{len(graphs[section]):>5} triples")
    total = len(outputs())
    if args.check:
        if stale:
            sys.exit(f"\nout of date: {', '.join(stale)}\n"
                     "run python development/dev_tools/build_full.py")
        print(f"all {total} files are current")
    else:
        print(f"wrote {written} of {total} files to ontology/shapes/")


if __name__ == "__main__":
    main()
