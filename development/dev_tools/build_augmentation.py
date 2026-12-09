#!/usr/bin/env python3
"""Regenerate the four files of Everything in augmentation/serializations/.

    python development/dev_tools/build_augmentation.py            # rewrite the four files
    python development/dev_tools/build_augmentation.py --check    # fail if they are out of date (CI)

Everything is OntoGSN-Augmentation together with OntoGSN-Main, as one file:

    ontogsn-everything.ttl, .rdf, .jsonld   the two ontologies, complete
    ontogsn-everything-shapes.ttl           the SHACL shapes of the two, as one graph

The repository stores these four files, and the download table of the front page links to
them. variants.py makes each text, and this script writes it. The front page makes each
other file of the rows "augmentation" and "everything" in the browser, with the same
module. variants.py --check makes sure that no file loses a triple that its scope keeps.

The two formats of OntoGSN-Augmentation alone, ontogsn-augmentation.rdf and
ontogsn-augmentation.jsonld, are in the same folder. build.py writes them.

The script stops if the Augmentation names another version of OntoGSN-Main than
ontogsn-main.ttl has, because a file with the two then holds a pair that nobody checked.
"""
import argparse
import os
import sys

from rdflib import Graph

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # verify()
import variants                               # make(), name(), canonical(), versions()

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = os.path.join(REPO, "augmentation", "serializations")
ROW = "everything"
# (scope, extension) of each stored file
STORED = [("complete", extension) for extension in variants.FORMATS] + [(variants.SHAPES, "ttl")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    sources = variants.read_sources(variants.SOURCES)
    main_version, version, written_against = variants.versions(sources)
    print(f"ontogsn-augmentation.ttl: version {version}")
    print(f"ontogsn-main.ttl: version {main_version}")
    if written_against != main_version:
        sys.exit(f"\nthe Augmentation names OntoGSN-Main {written_against}, and ontogsn-main.ttl "
                 f"is {main_version} - refusing to write the two as one file")

    os.makedirs(OUT_DIR, exist_ok=True)
    stale, written = [], 0
    for scope, extension in STORED:
        name = variants.name(ROW, scope, None, extension)
        text = variants.make(sources, ROW, scope, None, extension)
        path = os.path.join(OUT_DIR, name)
        current = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                current = fh.read()
        if current == text:
            continue
        if args.check:
            stale.append(name)
            continue
        # the same check as build.py: the file says what the graph says
        rebuilt = Graph()
        rebuilt.parse(data=text, format=variants.FORMATS[extension])
        ok, _ = build.verify(variants.canonical(sources, ROW, scope), rebuilt)
        if not ok:
            sys.exit(f"{name} does not say the same thing as its sources - not written")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        written += 1

    if args.check:
        if stale:
            print(f"\nout of date: {', '.join(stale)}\n"
                  "run python development/dev_tools/build_augmentation.py", file=sys.stderr)
            # the code that check_all.py reads as: a stale file, and no other finding
            sys.exit(build.STALE)
        print(f"all {len(STORED)} files are current")
    else:
        print(f"wrote {written} of {len(STORED)} files to "
              f"{os.path.relpath(OUT_DIR, REPO).replace(os.sep, '/')}/")


if __name__ == "__main__":
    main()
