# -*- coding: utf-8 -*-
"""Make sure that each file of a component is where the layout standard puts it.

    python development/dev_tools/layout_check.py --check

The standard is the section "The layout of a component" of development/README.md. The layout
is frozen since the framework release 2026.12.0: a tool, a redirect at w3id.org and a copy in
another repository name these paths. This script fails when a component folder holds an entry
that the standard does not name, or when an RDF file of a component does not start with a
prefix of its component. It also fails when a Turtle source or a shapes file of a component
holds a `#` comment line, as the section "Texts" of development/README.md states.

The script writes nothing. It accepts --check, as each other check does, and the option
changes nothing.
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
# The folders whose Turtle files hold no # comment line, as the source of a component does.
# The files in example/ are not in this list. The files in serializations/ are generated.
COMMENT_FREE = ("shapes/",)
IRI = re.compile(r'<[^<>"{}|^`\\\s]*>')
# what a folder queries/ can hold beside its .rq files
QUERY_ENTRIES = {"README.md", "registry.csv", "rules", "derivations"}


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


def comment_lines(text):
    """The numbers of the lines of a Turtle text that hold a `#` comment and nothing else.

    A `#` inside an IRI or inside a string is no comment. That includes each line of a long
    string, so the scan reads the text token by token.
    """
    found, line, start, index = [], 1, 0, 0
    while index < len(text):
        char = text[index]
        if char == "\n":
            line, start = line + 1, index + 1
        elif char == "<":
            match = IRI.match(text, index)
            if match:
                index = match.end()
                continue
        elif char in "\"'":
            quote = char * 3 if text.startswith(char * 3, index) else char
            index += len(quote)
            while index < len(text) and not text.startswith(quote, index):
                if text[index] == "\n":
                    line, start = line + 1, index + 1
                index += 2 if text[index] == "\\" else 1
            index += len(quote)
            continue
        elif char == "#":
            if not text[start:index].strip():
                found.append(line)
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
            continue
        index += 1
    return found


def comments():
    """A finding for each `#` comment line in a Turtle source or a shapes file."""
    findings = []
    for path in files():
        rest = path.partition("/")[2]
        if not path.endswith(".ttl") \
                or not ("/" not in rest or rest.startswith(COMMENT_FREE)):
            continue
        text = read_bytes(path).decode("utf-8").replace("\r\n", "\n")
        for line in comment_lines(text):
            findings.append("{}:{}: a Turtle file of a component holds no # comment line".format(
                path, line))
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="accepted, and it changes nothing: the script writes no file")
    ap.parse_args()

    findings = layout() + comments()
    for line in findings:
        print("LAYOUT: " + line)
    print("{} file(s) in {} component folder(s): {} finding(s)".format(
        len(files()), len(COMPONENTS), len(findings)))
    if findings:
        sys.exit(1)


if __name__ == "__main__":
    main()
