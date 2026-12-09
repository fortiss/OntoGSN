# -*- coding: utf-8 -*-
"""Make sure that each file of a component is where the layout standard puts it.

    python development/dev_tools/layout_check.py            # write the copies at the old paths, then check
    python development/dev_tools/layout_check.py --check    # check only, and write nothing

The standard is the section "The layout of a component" of development/README.md. The layout
is frozen since the framework release 2026.12.0: a tool, a redirect at w3id.org and a copy in
another repository name these paths. This script fails when a component folder holds an entry
that the standard does not name, or when an RDF file of a component does not start with a
prefix of its component.

The script has a second part, and that part is temporary. The redirects at w3id.org that are
live point to the paths of before the release 2026.12.0. OLD_PATHS lists these paths. Each one
holds a copy of the file at the new path, so that each IRI under https://w3id.org/OntoGSN
answers while the pull request with the new rules waits at perma-id/w3id.org. The script
writes the copies, and --check fails if a copy is missing or differs from its source.

When the new rules are live at w3id.org, delete the copies, OLD_PATHS and the functions
old_paths() and write_old_paths(), and delete the paragraph on the copies in
development/README.md.
"""
import argparse
import io
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# component folder -> (the prefixes of its RDF files, the entries that the folder can hold)
COMPONENTS = {
    "ontology": (("ontogsn-main",), {
        "README.md", "ontogsn-main.ttl", "serializations", "shapes", "queries", "example"}),
    # ontogsn-everything is a file that holds the Augmentation together with OntoGSN-Main
    "augmentation": (("ontogsn-augmentation", "ontogsn-everything"), {
        "README.md", "HOW-TO.md", "ontogsn-augmentation.ttl", "catalog-v001.xml",
        "serializations", "shapes", "queries", "example"}),
    "alignments": (("ontogsn-align",), {
        "README.md", "catalog-v001.xml", "vendor",
        "ontogsn-align.ttl", "ontogsn-align-argo.ttl", "ontogsn-align-aif.ttl",
        "ontogsn-align-amo.ttl", "ontogsn-align-sacm.ttl"}),
}
# the folders of a component whose files have names of their own
FREE_NAMES = ("example/", "vendor/", "queries/")
RDF = (".ttl", ".rdf", ".jsonld")
# what a folder queries/ can hold beside its .rq files
QUERY_ENTRIES = {"README.md", "registry.csv", "rules", "derivations"}

# Temporary. old path -> new path, for each path that a live rule at w3id.org points to.
OLD_PATHS = {
    "ontology/serializations/ontogsn.ttl": "ontology/ontogsn-main.ttl",
    "ontology/serializations/ontogsn.rdf": "ontology/serializations/ontogsn-main.rdf",
    "ontology/serializations/ontogsn.jsonld": "ontology/serializations/ontogsn-main.jsonld",
    "ontology/shapes/ontogsn-shapes_0_full.ttl": "ontology/shapes/ontogsn-main-shapes.ttl",
}

# The exit code if the one finding is a copy that differs from its source. check_all.py
# reads it: such a result gates only with --release. Each other finding ends with the code 1.
STALE = 3


def read_bytes(relative):
    with io.open(os.path.join(REPO, relative), "rb") as handle:
        return handle.read()


def files():
    """The files of the three component folders: tracked, or new and not ignored."""
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--"] + sorted(COMPONENTS),
        cwd=REPO, capture_output=True, text=True, check=True).stdout.splitlines()
    return [path for path in listed if os.path.exists(os.path.join(REPO, path))]


def layout():
    """The findings against the standard."""
    findings = []
    for path in files():
        if path in OLD_PATHS:
            continue
        folder, _, rest = path.partition("/")
        prefixes, entries = COMPONENTS[folder]
        entry = rest.split("/")[0]
        if entry not in entries:
            findings.append("{}: the standard names no entry {} in {}/".format(path, entry, folder))
            continue
        if rest.startswith("queries/"):
            inner = rest.split("/")[1]
            if inner not in QUERY_ENTRIES and not inner.endswith(".rq"):
                findings.append("{}: the standard names no entry {} in queries/".format(path, inner))
        name = os.path.basename(path)
        if name.endswith(RDF) and "/" in rest and not rest.startswith(FREE_NAMES) \
                and not any(re.match(re.escape(prefix) + r"[-.]", name) for prefix in prefixes):
            findings.append("{}: the name does not start with {}".format(
                path, " or ".join(prefixes)))
    for folder in sorted(COMPONENTS):
        if not os.path.exists(os.path.join(REPO, folder, "README.md")):
            findings.append("{}/ has no README.md".format(folder))
    return findings


def old_paths():
    """Temporary. The copies at the old paths that are missing or differ from their source."""
    findings = []
    for old, new in sorted(OLD_PATHS.items()):
        if not os.path.exists(os.path.join(REPO, old)):
            findings.append("{}: the copy of {} is missing".format(old, new))
        elif read_bytes(old) != read_bytes(new):
            findings.append("{}: the copy differs from {}".format(old, new))
    return findings


def write_old_paths():
    """Temporary. Write each copy that is missing or differs. Returns the number written."""
    written = 0
    for old, new in sorted(OLD_PATHS.items()):
        content = read_bytes(new)
        target = os.path.join(REPO, old)
        if not os.path.exists(target) or read_bytes(old) != content:
            with io.open(target, "wb") as handle:
                handle.write(content)
            written += 1
    return written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="check only, and write nothing")
    args = ap.parse_args()

    if not args.check:
        print("{} copy(ies) at the old paths written".format(write_old_paths()))
    findings = layout() + old_paths()
    # A copy that differs is a stale generated file, and each other finding is a mistake.
    stale_only = bool(findings) and all(": the copy differs from " in line for line in findings)
    for line in findings:
        print(("STALE: " if ": the copy differs from " in line else "LAYOUT: ") + line)
    print("{} file(s) in {} component folder(s), {} copy(ies) at the old paths: {} finding(s)".format(
        len(files()), len(COMPONENTS), len(OLD_PATHS), len(findings)))
    if findings:
        if any("copy" in line for line in findings):
            print("run python development/dev_tools/layout_check.py to write the copies")
        sys.exit(STALE if stale_only else 1)


if __name__ == "__main__":
    main()
