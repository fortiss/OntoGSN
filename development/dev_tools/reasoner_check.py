# -*- coding: utf-8 -*-
"""Put the ontology and the fixtures through an OWL-DL reasoner, and compare with a baseline.

    python development/dev_tools/reasoner_check.py                    # compare against the baseline
    python development/dev_tools/reasoner_check.py --write-baseline   # record the current result
    python development/dev_tools/reasoner_check.py --check            # CI: exit 1 on any difference
    python development/dev_tools/reasoner_check.py -v                 # show the reasoner's own output

SHACL answers whether data matches the constraints the ontology's axioms imply. It does not
answer whether those axioms can all hold at once, and it cannot: a shape is checked against
a graph, an inconsistency is a property of the axioms themselves. That is what this asks.

Eight graphs are checked, and two of them are expected to fail:

    ontology alone                         consistent, and no class unsatisfiable
    + the well-formed case                 consistent - a real assurance case has to reason
    + one trigger per rule                 consistent
    + the whole fixture                    INCONSISTENT, and the reason is known
    ontology + Augmentation                consistent, and no class unsatisfiable
    + the Augmentation's example case      consistent
    + the Augmentation's violations        INCONSISTENT, and the reason is known
    ontology + ARGO alignment + ARGO       recorded as the reasoner reports it

The fourth one is why this records a baseline instead of asserting "consistent". The tail of
example_case.ttl is deliberately malformed so the diagnostic queries have something to find,
and it closes a support cycle. gsn:supportedBy is asymmetric and irreflexive, so that cycle
is not merely bad practice - it is an OWL contradiction, and a reasoner is right to reject
it. "Consistent" is the wrong expectation for that graph; "inconsistent, for this reason,
and nothing else changed" is the right one.

The Augmentation is not a standalone ontology. It extends OntoGSN-Main, so its three graphs hold
OntoGSN-Main too. augmentation/testdata/example_violations.ttl is wrong on purpose, one node for
each SHACL shape. One of its issues supersedes itself, and gsnaug:supersedes is irreflexive,
so the reasoner rejects that graph for the same kind of reason. The import of PROV-O is not
followed (--ignore-imports), as for OntoGSN-Main.

The last graph holds OntoGSN-Main, alignments/ontogsn-align-argo.ttl and the vendored copy of
ARGO, alignments/vendor/argo.ttl. align_check.py only looks up the terms that the alignment
names. This graph asks if the axioms of the alignment can hold together with the axioms of
ARGO. The import of BFO by ARGO is not followed. A finding in this graph can belong to ARGO
and not to the alignment, so read the reason before you change a file here.

The well-formed graph is the same file cut at the banner announcing the malformed section,
so the split follows the fixture rather than a line number that would rot.

Pellet is the copy owlready2 bundles - nothing to install, but it needs a JVM on the PATH.
With no JVM, or no owlready2, this reports SKIPPED and exits 0. An absent reasoner is not a
defective ontology, and a machine that never had Java should not turn CI red.

One limitation is recorded rather than hidden. This Pellet has no swrlx:makeOWLThing
builtin, so every rule that mints an individual is dropped with a warning - nine of them at
1.3.0. Those rules are exactly what the SWRLAPI's Drools engine covered in Protege and what
ontology/queries/rules/ executes here, so the gap is real and worth seeing. The baseline records
which rules were dropped; a rule joining or leaving that list is a finding.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ONTOLOGY = os.path.join(REPO, "ontology", "serializations", "ontogsn.ttl")
TESTDATA = os.path.join(REPO, "development", "dev_tools", "testdata")
FIXTURE = os.path.join(REPO, "ontology", "example", "example_case.ttl")
AUGMENTATION = os.path.join(REPO, "augmentation", "ontogsn-augmentation.ttl")
AUGMENTATION_CASE = os.path.join(REPO, "augmentation", "testdata", "example_issues.ttl")
AUGMENTATION_VIOLATIONS = os.path.join(REPO, "augmentation", "testdata", "example_violations.ttl")
ALIGNMENT_ARGO = os.path.join(REPO, "alignments", "ontogsn-align-argo.ttl")
ARGO = os.path.join(REPO, "alignments", "vendor", "argo.ttl")
RULE_FIXTURE = os.path.join(TESTDATA, "rule_cases.ttl")
BASELINE = os.path.join(TESTDATA, "reasoner_baseline.txt")

# the banner the fixture puts in front of the section that is wrong on purpose
MALFORMED_MARKER = "Deliberately malformed"


def _ontology_rules():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ttl_model
    from rdflib import Graph
    graph = Graph().parse(ONTOLOGY, format="turtle")
    graph.parse(AUGMENTATION, format="turtle")
    return ttl_model.rules(graph)


ONTOLOGY_RULES = _ontology_rules()

JAVA_MEMORY = "2000"

SCENARIOS = [
    ("ontology", "ontology/serializations/ontogsn.ttl alone - the TBox"),
    ("well-formed case", "the ontology and example_case.ttl up to the malformed section"),
    ("rule triggers", "the ontology and rule_cases.ttl"),
    ("whole fixture", "the ontology and all of example_case.ttl, malformed tail included"),
    ("augmentation", "the ontology and augmentation/ontogsn-augmentation.ttl - the TBox"),
    ("augmentation case", "the ontology, the Augmentation and augmentation/testdata/example_issues.ttl"),
    ("augmentation violations", "the ontology, the Augmentation and "
                                "augmentation/testdata/example_violations.ttl"),
    ("alignment with ARGO", "the ontology, alignments/ontogsn-align-argo.ttl and "
                            "alignments/vendor/argo.ttl - the TBox"),
]

# the graphs without a case, for which unsatisfiable classes are asked
TBOXES = ("ontology", "augmentation", "alignment with ARGO")

IGNORED_RULE_RE = re.compile(r"Ignoring rule Rule\((\w+)[^)]*\)[^:]*: No builtin for (\S+)")

HEADER = """# Generated by development/dev_tools/reasoner_check.py. Do not edit by hand.
#
# What Pellet concludes about the ontology, the Augmentation, the fixtures and the alignment
# with ARGO. Two graphs
# are expected to be INCONSISTENT. The tail of example_case.ttl is malformed on purpose and
# closes a gsn:supportedBy cycle, which contradicts that property's asymmetry.
# example_violations.ttl of the Augmentation is wrong on purpose, and one of its issues
# supersedes itself, which contradicts the irreflexivity of gsnaug:supersedes. The
# expectation is not "consistent" but "exactly this, and nothing new".
#
# The ignored-rule lines are a limitation of this reasoner, not a defect in the ontology:
# the bundled Pellet has no swrlx:makeOWLThing builtin, so rules that mint an individual
# are dropped. ontology/queries/rules/ executes them instead.
"""


def skip(reason):
    print(f"SKIPPED: {reason}")
    sys.exit(0)


def pellet_classpath():
    """The classpath of the Pellet owlready2 ships.

    owlready2 exposes it under a private name, so fall back to globbing the jars it
    installs rather than depending on that name staying where it is.
    """
    try:
        import owlready2
    except ImportError:
        skip("owlready2 is not installed - pip install -r development/dev_tools/requirements.txt")
    try:
        from owlready2.reasoning import _PELLET_CLASSPATH
        return _PELLET_CLASSPATH
    except ImportError:
        jars = glob.glob(os.path.join(os.path.dirname(owlready2.__file__), "pellet", "*.jar"))
        if not jars:
            skip("owlready2 is installed but ships no Pellet jars")
        return os.pathsep.join(jars)


def java_exe():
    try:
        import owlready2
        candidate = owlready2.JAVA_EXE
    except ImportError:
        candidate = "java"
    if os.path.isfile(candidate):
        return candidate
    found = shutil.which(candidate)
    if not found:
        skip("no JVM on the PATH - the reasoner needs one, every other check does not")
    return found


def well_formed_text():
    """example_case.ttl with the deliberately malformed section removed."""
    with open(FIXTURE, encoding="utf-8") as fh:
        text = fh.read()
    if MALFORMED_MARKER not in text:
        raise SystemExit(f"{FIXTURE} no longer contains the {MALFORMED_MARKER!r} banner, "
                         "which is where this script cuts it")
    lines = text.split(MALFORMED_MARKER)[0].splitlines()
    # drop the banner's own rule of hashes, which the split left dangling
    while lines and set(lines[-1].strip()) <= set("#"):
        lines.pop()
    return "\n".join(lines) + "\n"


def graph_for(scenario):
    from rdflib import Graph
    graph = Graph()
    graph.parse(ONTOLOGY, format="turtle")
    if scenario == "well-formed case":
        graph.parse(data=well_formed_text(), format="turtle")
    elif scenario == "rule triggers":
        graph.parse(RULE_FIXTURE, format="turtle")
    elif scenario == "whole fixture":
        graph.parse(FIXTURE, format="turtle")
    if scenario.startswith("augmentation"):
        graph.parse(AUGMENTATION, format="turtle")
    if scenario == "augmentation case":
        graph.parse(AUGMENTATION_CASE, format="turtle")
    elif scenario == "augmentation violations":
        graph.parse(AUGMENTATION_VIOLATIONS, format="turtle")
    if scenario == "alignment with ARGO":
        graph.parse(ALIGNMENT_ARGO, format="turtle")
        graph.parse(ARGO, format="turtle")
    if scenario not in TBOXES:
        declare_all_different(graph)
    return graph


def declare_all_different(graph):
    """Declare every individual of the case different from every other one.

    OWL does not assume that two names stand for two individuals, so a rule's
    differentFrom atom holds only for individuals declared different. This does what
    Protege's Edit > Make all individuals different does, so that the rules are checked
    as a case author runs them.
    """
    from rdflib import BNode, OWL, RDF, URIRef
    from rdflib.collection import Collection
    terms = set(graph.subjects(RDF.type, OWL.Class)) | set(graph.subjects(RDF.type, OWL.Ontology))
    for kind in (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty,
                 RDF.Property, OWL.Restriction):
        terms |= set(graph.subjects(RDF.type, kind))
    classes = set(graph.subjects(RDF.type, OWL.Class))
    individuals = sorted({s for s, o in graph.subject_objects(RDF.type)
                          if isinstance(s, URIRef) and s not in terms
                          and (o in classes or o == OWL.NamedIndividual)})
    if len(individuals) > 1:
        node, members = BNode(), BNode()
        Collection(graph, members, individuals)
        graph.add((node, RDF.type, OWL.AllDifferent))
        graph.add((node, OWL.distinctMembers, members))


def run_pellet(subcommand, path, classpath, java):
    """-> (stdout, stderr). Pellet exits 0 whatever it concludes, so read the text."""
    command = [java, f"-Xmx{JAVA_MEMORY}M", "-cp", classpath, "pellet.Pellet", subcommand,
               "--loader", "Jena", "--input-format", "N-Triples", "--ignore-imports", path]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    return result.stdout or "", result.stderr or ""


def ignored_rules(stderr):
    """The rules the reasoner dropped, and the builtin it lacked, as sorted lines.

    A rule is a blank node, so Pellet cannot name it. The rules of the ontology that use a
    builtin Pellet reported missing are named by their rdfs:label instead, and the count
    Pellet reported is checked against them.
    """
    hits = IGNORED_RULE_RE.findall(stderr)
    missing = {builtin.rsplit("#", 1)[-1] for _, builtin in hits}
    lines = set()
    for builtin in missing:
        labels = [r["label"] for r in ONTOLOGY_RULES if f"{builtin}(" in r["dl"]]
        dropped = sum(1 for _, b in hits if b.rsplit("#", 1)[-1] == builtin)
        lines |= {f"{label} - no builtin {builtin}" for label in labels}
        if dropped != len(labels):
            lines.add(f"{dropped} rules dropped for {builtin}, but {len(labels)} rules use it")
    return sorted(lines)


def verdict(stdout):
    match = re.search(r"^Consistent:\s*(Yes|No)\s*$", stdout, re.M)
    if not match:
        return "unknown", ""
    if match.group(1) == "Yes":
        return "yes", ""
    reason = re.search(r"^Reason:\s*(.+?)\s*$", stdout, re.M)
    return "no", reason.group(1) if reason else "none given"


def unsatisfiable(stdout):
    if "Found no unsatisfiable concepts" in stdout:
        return []
    return sorted(line.strip() for line in stdout.splitlines()
                  if line.strip() and not line.startswith(("Found", "Reading", "Loading")))


def evaluate(verbose):
    classpath = pellet_classpath()
    java = java_exe()
    report = []
    dropped = {}
    workdir = tempfile.mkdtemp(prefix="ontogsn-reasoner-")
    try:
        for scenario, description in SCENARIOS:
            graph = graph_for(scenario)
            path = os.path.join(workdir, scenario.replace(" ", "_") + ".nt")
            graph.serialize(destination=path, format="nt", encoding="utf-8")

            stdout, stderr = run_pellet("consistency", path, classpath, java)
            state, reason = verdict(stdout)
            report.append(f"## {scenario} ({len(graph)} triples)")
            report.append(f"## {description}")
            report.append(f"consistent: {state}")
            if state == "no":
                report.append(f"reason: {reason}")
            elif state == "unknown":
                report.append("the reasoner printed no verdict; run with -v to see why")

            # Unsatisfiability is a property of the TBox, so asking once per TBox is enough -
            # and asking at all is meaningless once a graph is already inconsistent.
            if scenario in TBOXES:
                unsat_out, _ = run_pellet("unsat", path, classpath, java)
                found = unsatisfiable(unsat_out)
                report.append("unsatisfiable classes: " + (", ".join(found) if found else "none"))
            report.append("")

            # The dropped rules depend on the rule set, not on the data, so they are
            # reported once. A scenario that drops a different set is worth seeing, and
            # gets its own block below.
            dropped[scenario] = ignored_rules(stderr)

            if verbose:
                print(f"----- {scenario}: pellet consistency -----")
                print(stdout.strip() or "(no output)")
                print(stderr.strip() or "(no warnings)")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    common = set.intersection(*(set(v) for v in dropped.values())) if dropped else set()
    report.append("## rules this reasoner dropped, in every graph above")
    report.append("## not a defect in the ontology - see the header")
    for line in sorted(common):
        report.append(f"ignored rule: {line}")
    if not common:
        report.append("none")
    for scenario, lines in dropped.items():
        extra = sorted(set(lines) - common)
        if extra:
            report.append("")
            report.append(f"## dropped only in: {scenario}")
            for line in extra:
                report.append(f"ignored rule: {line}")
    return report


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
                        help="show the reasoner's own output")
    args = parser.parse_args()

    report = evaluate(args.verbose)
    rendered = "\n".join(report).rstrip("\n")

    if args.write_baseline:
        with open(BASELINE, "w", encoding="utf-8") as fh:
            fh.write(HEADER + "\n" + rendered + "\n")
        print(rendered)
        print(f"\nbaseline written to {os.path.relpath(BASELINE, REPO)}")
        return

    print(rendered)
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
          "\n    python development/dev_tools/reasoner_check.py --write-baseline")
    sys.exit(1 if args.check else 0)


if __name__ == "__main__":
    main()
