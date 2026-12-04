# -*- coding: utf-8 -*-
"""Put the ontology and the Augmentation through the OWL 2 DL profile checker, and compare with a baseline.

    python development/dev_tools/profile_check.py                    # compare against the baseline
    python development/dev_tools/profile_check.py --write-baseline   # record the current result
    python development/dev_tools/profile_check.py --check            # CI: exit 1 on any difference
    python development/dev_tools/profile_check.py -v                 # list every violation

The reasoner check answers whether the axioms can all hold at once. It does not answer
whether the ontology stays inside OWL 2 DL, the profile for which a DL reasoner is complete.
A reasoner accepts an ontology that leaves the profile and reasons over what it understands.
That is what this asks, of the OWL 2 DL profile checker of the OWL API
(org.semanticweb.owlapi.profiles.OWL2DLProfile).

Two graphs are checked:

    ontogsn        ontology/serializations/ontogsn.ttl alone
    augmentation   augmentation/ontogsn-augmentation.ttl and OntoGSN-Main, which it imports

The Augmentation is not a standalone ontology. It imports OntoGSN-Main, and the checker reads the
imports closure, so the second graph holds the violations of OntoGSN-Main too. The import of
OntoGSN-Main resolves to the file in this repository, not to the network. The import of PROV-O is
not followed, as in reasoner_check.py. The checker then finds no declaration for a prov:
term that the Augmentation uses, and it reports each use as undeclared. Those violations
come from the setup and not from the Augmentation, so they are a group of their own.

Why a baseline and not "no violations": OntoGSN-Main is not in OWL 2 DL today. It declares four
terms of the RDF reification vocabulary (rdf:Statement, rdf:subject, rdf:predicate and
rdf:object) as a class and as object properties, and it uses three of them in axioms and
rules. OWL 2 DL reserves the rdf:, rdfs:, xsd: and owl: namespaces. The check therefore
does not fail because the ontology is not in the profile. It fails when the set of
violations changes: a new line is a new violation, and a line that disappears is a fix.

Each violation is counted four ways: by its kind, which is the simple class name of the
OWLProfileViolation, by the entity that it names, by the ontology that holds the axiom, and
by its cause. The causes are the RDF
reification terms, the terms of an import that is not followed, and everything else.
Everything else is always listed in full, because it is what stays when the reification
terms go.

The OWL API is the copy that owlready2 bundles with its Pellet, version 3.4.3. There is
nothing to install, but it needs a JVM on the PATH, Java 11 or newer, because Java runs
development/dev_tools/java/ProfileCheck.java from its source. With no JVM, or no owlready2,
this reports SKIPPED and exits 0, as reasoner_check.py does.

Three limits are recorded here and not hidden.

The checker reports each occurrence. An axiom that names rdf:object twice gives two
violations, so the totals count occurrences and not axioms. The baseline shows the number
in front of each line.

The checker has no opinion about SWRL. A rule is not part of OWL 2 DL, and the checker
passes a DL-safe rule without a violation of its own. It reports a rule only when the rule
names an entity that breaks the profile.

The narrower profiles EL, QL and RL each include the conditions of OWL 2 DL, so an ontology
outside OWL 2 DL is in none of them. Their violation counts are printed for information and
are not part of the baseline.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ONTOLOGY = os.path.join(REPO, "ontology", "serializations", "ontogsn.ttl")
AUGMENTATION = os.path.join(REPO, "augmentation", "ontogsn-augmentation.ttl")
TESTDATA = os.path.join(REPO, "development", "dev_tools", "testdata")
BASELINE = os.path.join(TESTDATA, "profile_baseline.txt")
JAVA_SOURCE = os.path.join(REPO, "development", "dev_tools", "java", "ProfileCheck.java")

# Java runs a source file directly from version 11 on
MIN_JAVA = 11
JAVA_MEMORY = "2000"

# name, description, the file to check, the files of the ontologies that it imports
GRAPHS = [
    ("ontogsn", "ontology/serializations/ontogsn.ttl alone", ONTOLOGY, []),
    ("augmentation", "augmentation/ontogsn-augmentation.ttl and OntoGSN-Main, which it imports",
     AUGMENTATION, [ONTOLOGY]),
]

# An import that is not followed, and the namespace of the terms that it would declare.
# Any other import that is not a file of this repository is not followed either, but the
# check cannot tell which undeclared terms are its own.
NOT_FOLLOWED = {
    "http://www.w3.org/ns/prov-o": "http://www.w3.org/ns/prov#",
}

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
REIFICATION = (RDF + "Statement", RDF + "subject", RDF + "predicate", RDF + "object")

# the three causes, in the order in which the report lists them
CAUSES = [
    ("reification", "the RDF reification terms (rdf:Statement, rdf:subject, rdf:predicate, rdf:object)"),
    ("import", "the terms of an import that is not followed"),
    ("other", "everything else"),
]

MARK = "@@"
PREFIX_RE = re.compile(r"^\s*@prefix\s+([A-Za-z][\w-]*):\s*<([^>]+)>\s*\.", re.M)
IRI_RE = re.compile(r"<([^<>\s]+)>")
LOCAL_NAME_RE = re.compile(r"[A-Za-z_][\w.-]*")

HEADER = """# Generated by development/dev_tools/profile_check.py. Do not edit by hand.
#
# What the OWL 2 DL profile checker of the OWL API reports about OntoGSN-Main, alone and with
# the Augmentation. Not expected to be empty: OntoGSN-Main declares and uses terms of the RDF
# reification vocabulary, which OWL 2 DL reserves. The expectation is not "in the profile"
# but "exactly these violations, and nothing new". A new line is a new violation. A line
# that disappears is a fix. Both want the baseline rewritten deliberately.
#
# The lines under "the terms of an import that is not followed" are not a defect. The check
# does not load PROV-O, so the checker finds no declaration for a prov: term.
#
# The number in front of a violation is how often the checker reports it for that axiom.
"""


def skip(reason):
    print(f"SKIPPED: {reason}")
    sys.exit(0)


def owlapi_jar():
    """The OWL API jar that owlready2 ships with its Pellet."""
    try:
        import owlready2
    except ImportError:
        skip("owlready2 is not installed - pip install -r development/dev_tools/requirements.txt")
    jars = sorted(glob.glob(os.path.join(os.path.dirname(owlready2.__file__), "pellet",
                                         "owlapi-distribution-*.jar")))
    if not jars:
        skip("owlready2 is installed but ships no OWL API jar")
    return jars[-1]


def java_exe():
    try:
        import owlready2
        candidate = owlready2.JAVA_EXE
    except ImportError:
        candidate = "java"
    found = candidate if os.path.isfile(candidate) else shutil.which(candidate)
    if not found:
        skip("no JVM on the PATH - the profile checker needs one, every other check but "
             "the reasoner does not")
    try:
        result = subprocess.run([found, "-version"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
    except OSError as error:
        skip(f"could not start {found} ({type(error).__name__})")
    version = re.search(r'version "(\d+)(?:\.(\d+))?', (result.stderr or "") + (result.stdout or ""))
    major = int(version.group(1)) if version else 0
    if major == 1 and version.group(2):
        major = int(version.group(2))
    if major < MIN_JAVA:
        skip(f"{found} is Java {major or 'of an unknown version'} - the profile checker needs "
             f"Java {MIN_JAVA} or newer, because Java runs ProfileCheck.java from its source")
    return found


def ontology_iris(path):
    """-> (the IRIs of the ontologies that a file declares, the IRIs that it imports)."""
    from rdflib import Graph, OWL, RDF as RDF_NS, URIRef
    graph = Graph().parse(path, format="turtle")
    declared = {str(s) for s in graph.subjects(RDF_NS.type, OWL.Ontology) if isinstance(s, URIRef)}
    return declared, {str(o) for o in graph.objects(None, OWL.imports)}


def prefixes(paths):
    """The prefixes that the files declare, longest namespace first, so that the baseline
    names a term as the ontology does."""
    found = {"http://www.w3.org/2002/07/owl#": "owl", RDF: "rdf",
             "http://www.w3.org/2000/01/rdf-schema#": "rdfs",
             "http://www.w3.org/2001/XMLSchema#": "xsd"}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for prefix, namespace in PREFIX_RE.findall(fh.read()):
                found.setdefault(namespace, prefix)
    return sorted(found.items(), key=lambda item: (-len(item[0]), item[0]))


def short(iri, known):
    for namespace, prefix in known:
        if iri.startswith(namespace) and LOCAL_NAME_RE.fullmatch(iri[len(namespace):]):
            return f"{prefix}:{iri[len(namespace):]}"
    return f"<{iri}>"


def shorten(text, known):
    """A text of the OWL API, with each <IRI> written with its prefix where one fits."""
    return IRI_RE.sub(lambda match: short(match.group(1), known), text)


def run_checker(name, root, local, ignored, jar, java):
    """-> the JSON objects that ProfileCheck.java prints for one graph."""
    command = [java, f"-Xmx{JAVA_MEMORY}M", "-cp", jar, JAVA_SOURCE, name, root]
    for path in local:
        command += ["--local", path]
    for iri in ignored:
        command += ["--ignore", iri]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    if result.returncode != 0:
        raise SystemExit(f"the profile checker failed on {name} (exit {result.returncode}):\n"
                         + (result.stderr or "")[-3000:])
    return [json.loads(line[len(MARK):]) for line in (result.stdout or "").splitlines()
            if line.startswith(MARK)], result.stderr or ""


def cause_of(row, namespaces):
    if row["entity"] in REIFICATION:
        return "reification"
    if row["kind"].startswith("UseOfUndeclared") and row["entity"].startswith(tuple(namespaces)):
        return "import"
    return "other"


def counted(counter):
    """The lines of a count, the largest first."""
    return [f"{n:>6}  {key}" for key, n in sorted(counter.items(), key=lambda item: (-item[1], item[0]))]


def evaluate(verbose):
    """-> (the lines to compare with the baseline, the lines to print)."""
    jar = owlapi_jar()
    java = java_exe()

    plans = []
    for name, description, root, local in GRAPHS:
        declared = set()
        for path in local:
            declared |= ontology_iris(path)[0]
        ignored = sorted(ontology_iris(root)[1] - declared)
        plans.append((name, description, root, local, ignored))

    # one JVM for each graph, side by side: most of the time is the start of the JVM
    with ThreadPoolExecutor(max_workers=len(plans)) as pool:
        runs = list(pool.map(lambda plan: run_checker(plan[0], plan[2], plan[3], plan[4], jar, java),
                             plans))

    checker = f"checker: OWL2DLProfile of the OWL API, {os.path.basename(jar)}"
    report, shown = [checker, ""], [checker]
    for (name, description, root, local, ignored), (rows, stderr) in zip(plans, runs):
        known = prefixes([root] + local)
        namespaces = [NOT_FOLLOWED[iri] for iri in ignored if iri in NOT_FOLLOWED]
        loaded = next(row for row in rows if "loaded" in row)
        profiles = {row["profile"]: row for row in rows if "profile" in row}
        violations = [row for row in rows if "kind" in row]
        if "OWL 2 DL" not in profiles:
            raise SystemExit(f"the profile checker printed no verdict for {name}:\n{stderr[-3000:]}")

        for row in violations:
            row["cause"] = cause_of(row, namespaces)
            row["names"] = (short(row["entity"], known) if row["entity"]
                            else shorten(row["expression"] or row["message"], known))
            row["where"] = (f'DLSafeRule "{row["rule"]}"' if row["rule"]
                            else shorten(row["axiom"], known) or "no axiom")
            row["in"] = short(row["ontology"], known) if row["ontology"] else "no ontology"

        dl = profiles["OWL 2 DL"]
        section = [
            "loaded: " + ", ".join(f"<{iri}>" for iri in loaded["loaded"]),
            "imports not followed: " + (", ".join(f"<{iri}>" for iri in ignored) or "none"),
            f"in OWL 2 DL: {'yes' if dl['inProfile'] else 'no'}, {len(violations)} violation(s)",
        ]
        if violations:
            section.append("by violation kind")
            section += counted(Counter(row["kind"] for row in violations))
            section.append("by entity")
            section += counted(Counter(row["names"] for row in violations))
            section.append("by ontology")
            section += counted(Counter(row["in"] for row in violations))
            section.append("by cause")
            by_cause = Counter(row["cause"] for row in violations)
            section += [f"{by_cause[cause]:>6}  {label}" for cause, label in CAUSES]

        details = {}
        for cause, label in CAUSES:
            lines = Counter(f'{row["kind"]} | {row["names"]} | {row["where"]} | in {row["in"]}'
                            for row in violations if row["cause"] == cause)
            details[cause] = [f"{n:>6}  {line}" for line, n in sorted(lines.items())]

        report.append(f"## {name}")
        report.append(f"## {description}")
        report += [f"{name}: {line}" for line in section]
        for cause, label in CAUSES:
            if details[cause]:
                report.append(f"{name}: violations, {label}")
                report += [f"{name}: {line}" for line in details[cause]]
        report.append("")

        shown.append(f"\n===== {name}: {description} =====")
        shown += section
        others = [profiles[p] for p in ("OWL 2 EL", "OWL 2 QL", "OWL 2 RL") if p in profiles]
        if others:
            shown.append("narrower profiles, for information: " + ", ".join(
                f"{p['profile'][-2:]} {'yes' if p['inProfile'] else 'no'} ({p['violations']})"
                for p in others))
        for cause, label in CAUSES:
            if details[cause] and (verbose or cause == "other"):
                shown.append(f"violations, {label}")
                shown += details[cause]
        if not verbose and any(details[cause] for cause in ("reification", "import")):
            shown.append("(-v lists the violations of the other causes too)")
        if verbose and stderr.strip():
            shown.append(f"----- {name}: what the JVM printed -----")
            shown.append(stderr.strip())
    return report, shown


def read_baseline():
    if not os.path.exists(BASELINE):
        return None
    with open(BASELINE, encoding="utf-8") as fh:
        return [line.rstrip("\n") for line in fh
                if line.startswith("## ") or not line.startswith("#")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-baseline", action="store_true",
                        help="record the current result as the expected one")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the result differs from the baseline")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="list every violation, not only the ones of 'everything else'")
    args = parser.parse_args()

    report, shown = evaluate(args.verbose)
    print("\n".join(shown))

    if args.write_baseline:
        with open(BASELINE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(HEADER + "\n" + "\n".join(report).rstrip("\n") + "\n")
        print(f"\nbaseline written to {os.path.relpath(BASELINE, REPO)}")
        return

    expected = read_baseline()
    if expected is None:
        print(f"\nno baseline at {os.path.relpath(BASELINE, REPO)} - "
              "run with --write-baseline to record this result")
        sys.exit(1 if args.check else 0)

    # compare on content, ignoring the blank lines that only lay the report out
    actual = [line for line in report if line.strip()]
    wanted = [line for line in expected if line.strip()]
    if actual == wanted:
        print("\nmatches the recorded baseline")
        return

    print("\nDIFFERS from the recorded baseline")
    for line in [line for line in actual if line not in wanted]:
        print(f"  new:  {line}")
    for line in [line for line in wanted if line not in actual]:
        print(f"  gone: {line}")
    print("\nIf the change is intended, re-record it:"
          "\n    python development/dev_tools/profile_check.py --write-baseline")
    sys.exit(1 if args.check else 0)


if __name__ == "__main__":
    main()
