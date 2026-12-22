# -*- coding: utf-8 -*-
"""Say what kind of change a Turtle file of a component has.

    python development/dev_tools/diff_kind.py                         # each changed file, against the last commit
    python development/dev_tools/diff_kind.py ontology/ontogsn-main.ttl
    python development/dev_tools/diff_kind.py --base release/2026.12.0 # against another commit
    python development/dev_tools/diff_kind.py --old a.ttl --new b.ttl  # two files

The RSC audit hub measures a copy of the release branch. The rule is: a change of a rule,
a query or a shape constraint means that the evaluations of the hub run again, and a change
of annotations only needs no new evaluation. A person judged the kind of a change by eye.
This script judges it from the graphs of the two versions, with the canonical form of
views.py, so the order of the lines and the names of the blank nodes play no part.

With no path, the script reads each file that differs from the commit: staged, not staged,
or new. It judges a Turtle file, a SPARQL file and a file registry.csv under ontology/,
augmentation/ and alignments/. It names each other file, and that file does not change the
answer.

The kinds, from the one that changes least:

    format                         the bytes differ and the graph is the same
    annotation words               the words of a skos:definition, skos:note, skos:scopeNote,
                                   skos:example or rdfs:comment that the two versions have
    shape words                    the words of an sh:message, sh:name, sh:description,
                                   rdfs:label or rdfs:comment of a shapes file
    annotation added or removed    one version has the annotation, and the other has not
    label                          rdfs:label, skos:altLabel, skos:prefLabel,
                                   gsn:renderedAs, gsn:inferredOnly, and
                                   gsn:coreOrExtension of a version before OntoGSN-Main 1.5.0
    header                         a triple of the ontology node: a version, a date, a text
    fixture                        a file of an example
    shape constraint               each other triple of a shapes file
    SWRL rule                      a triple of a rule, also its label
    axiom                          each other triple of a source, also an owl:imports
    query or rule file             a .rq or .sparql file differs. The script does not read it
    registry                       a file registry.csv differs. It holds the order and the
                                   group of each rule. The script does not read it

The last line of the output is the answer, and the exit code states it too:

    0    annotation words only: format, annotation words and shape words. The evaluations
         of the hub do not run again
    10   a rule, a query, a shape constraint or an axiom changed. The evaluations run again
    11   in doubt: a label, the header, a fixture, a registry, or an annotation that came or
         went. A stored query selects rdfs:label, and a rule file names the label of its
         rule, so the script does not call these changes annotations. The evaluations run
         again
    12   no answer: a file does not parse, or its blank nodes have a cycle. The
         evaluations run again
    2    the arguments are wrong

The script is strict. Each kind that is not in the list of the code 0 means that the
evaluations run again. It reads no sibling repository, and it starts no evaluation.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import views  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMPONENTS = ("ontology/", "augmentation/", "alignments/")
WORDS_ONLY = {"format", "annotation words", "shape words"}
QUERY = "query or rule file"
REGISTRY = "registry"
IN_DOUBT = {"annotation added or removed", "label", "header", "fixture", "record words",
            "record structure", REGISTRY}
JUDGED = (".ttl", ".rq", ".sparql", "/registry.csv")

SAME, LOGIC, DOUBT, UNKNOWN = 0, 10, 11, 12


def git(*arguments):
    done = subprocess.run(["git"] + list(arguments), cwd=REPO, capture_output=True)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def changed_paths(base):
    """Each path that differs from the commit: staged, not staged, or new."""
    paths = set()
    for command in (["diff", "--name-only", "--no-renames", base],
                    ["ls-files", "--others", "--exclude-standard"]):
        paths.update(line.strip() for line in git(*command)[1].splitlines() if line.strip())
    return sorted(paths)


def read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def judge(old, new, path):
    """-> ({kind: number of triples}, the error or None) for two texts of one file."""
    if path.endswith((".rq", ".sparql")):
        return ({} if old == new else {QUERY: 1}), None
    if path.endswith("/registry.csv"):
        return ({} if old == new else {REGISTRY: 1}), None
    try:
        return views.kinds(old, new, path), None
    except views.NotATree:
        return {}, "the blank nodes have a cycle"
    except Exception as error:  # the error of the parser is the answer
        return {}, "does not parse: " + (str(error).splitlines() or ["?"])[0][:120]


def code_of(found, error):
    if error:
        return UNKNOWN
    kinds = set(found)
    if kinds - WORDS_ONLY - IN_DOUBT:
        return LOGIC
    return DOUBT if kinds & IN_DOUBT else SAME


def main():
    ap = argparse.ArgumentParser(
        description="Say what kind of change a Turtle file of a component has.")
    ap.add_argument("paths", nargs="*",
                    help="files of the repository. Default: each file that differs from "
                         "the commit")
    ap.add_argument("--base", default="HEAD",
                    help="the commit to compare with (default: HEAD, the last commit)")
    ap.add_argument("--old", help="compare two files: the file before the change")
    ap.add_argument("--new", help="compare two files: the file after the change")
    args = ap.parse_args()
    if bool(args.old) != bool(args.new) or (args.old and args.paths):
        ap.error("pass --old and --new together, and no path with them")

    judged, others = [], []
    if args.old:
        judged.append((args.new, read(args.old), read(args.new)))
    else:
        for path in args.paths or changed_paths(args.base):
            path = os.path.relpath(os.path.join(os.getcwd(), path), REPO).replace(os.sep, "/") \
                if args.paths else path
            if path.startswith(COMPONENTS) and path.endswith(JUDGED):
                judged.append((path, git("show", "{}:{}".format(args.base, path))[1],
                               read(os.path.join(REPO, path))))
            else:
                others.append(path)

    worst = SAME
    for path, old, new in judged:
        found, error = judge(old, new, path)
        code = code_of(found, error)
        if old == new:
            print("{}: no change".format(path))
            continue
        worst = max(worst, code)
        print("{}: {}".format(path, error or ", ".join(
            "{} ({})".format(kind, found[kind]) for kind in views.KINDS + (QUERY, REGISTRY)
            if kind in found)))
    for path in others:
        print("{}: not a Turtle file, a SPARQL file or a registry of a component. It does not "
              "change the answer".format(path))

    print()
    if not judged:
        print("No Turtle file, no SPARQL file and no registry of a component differs. The "
              "evaluations of the RSC audit hub do not run again.")
    elif worst == SAME:
        print("Annotation words only. No rule, no query and no shape constraint changed: the "
              "evaluations of the RSC audit hub do not run again.")
    elif worst == LOGIC:
        print("A rule, a query, a shape constraint or an axiom changed: the evaluations of "
              "the RSC audit hub run again.")
    elif worst == DOUBT:
        print("More than the words of an annotation changed, and the script does not call it "
              "an annotation only. In doubt, the evaluations of the RSC audit hub run again.")
    else:
        print("The script has no answer for a file. In doubt, the evaluations of the RSC "
              "audit hub run again.")
    return worst


if __name__ == "__main__":
    sys.exit(main())
