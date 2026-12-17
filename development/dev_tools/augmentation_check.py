# -*- coding: utf-8 -*-
"""Parse, run and validate the augmentation against its fixture.

    python development/dev_tools/augmentation_check.py

Three things, in the order they can fail:

    1. every file parses, and the SWRL rules are well-formed atom lists
    2. the SPARQL rules reach a fixpoint, and each SWRL rule has a SPARQL twin
    3. the SHACL shapes validate the fixture before and after the rules run

Before the rules run, every mechanism in the fixture that a SHACL shape implements is run over the data,
and the report it produces is kept in the graph, linked to the mechanism and the artefact. That
is what RL-AUG-conforming_report_confirms_solution and RL-AUG-failing_report_refutes_solution read: the status of a solution is derived from a report, not asserted.
RL-AUG-conforming_part_report_confirms_solution and RL-AUG-failing_part_report_refutes_solution read the same kind of report over a part of the artefact; the fixture carries two of
those by hand. The four rules read the newest report from each mechanism over each target, so
the fixture also carries an earlier failing report from the same shape, which the run's newer
report retires, a second mechanism over one artefact, whose passing report must not lift a
solution that the other mechanism's report refutes, and a struck report, a later failing run
that a review invalidated, which must neither count nor retire the run before it.

The derivations in derivations/ run with the rules but are not twinned. The derivations of the group mechanism_terms walk RDF
lists, and RL-AUG-current_report finds the newest report, which SWRL cannot do. So they exist in SPARQL only and
are kept out of the twin count. RL-AUG-current_report sets gsnaug:currentReport, the link that the SWRL forms of
the groups truth_from_report and validity_from_report read in the place of the newest-report guard of the SPARQL twins.

development/dev_tools/check_all.py runs this script as one of its checks, and it gates there.
The script reads only the Augmentation and the files of the ontology that it imports, so a
failure here names the Augmentation and not the core.
"""
import glob
import os
import sys
from datetime import datetime, timezone

from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import RDFS, XSD
from rdflib.plugins.sparql import prepareUpdate

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(REPO, "augmentation")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry  # noqa: E402

GSN = Namespace("https://w3id.org/OntoGSN/ontology#")
AUG = Namespace("https://w3id.org/OntoGSN/augmentation#")
EX = Namespace("https://example.org/case#")
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")
SHACL = "http://www.w3.org/ns/shacl#"
SH = Namespace(SHACL)
PROV = Namespace("http://www.w3.org/ns/prov#")

ONTOLOGY = os.path.join(HERE, "ontogsn-augmentation.ttl")
SHAPES = os.path.join(HERE, "shapes", "ontogsn-augmentation-shapes.ttl")
FIXTURE = os.path.join(HERE, "example", "example_issues.ttl")
CORE = os.path.join(REPO, "ontology", "ontogsn-main.ttl")
CORE_RULES = os.path.join(REPO, "ontology", "queries", "rules")
AUG_RULES = os.path.join(HERE, "queries", "rules")
DERIVATIONS = os.path.join(HERE, "queries", "derivations")

failures = []


def head(title):
    print(f"\n{'=' * 72}\n  {title}\n{'=' * 72}")


def check(condition, ok, bad):
    print(f"  {'OK  ' if condition else 'FAIL'}  {ok if condition else bad}")
    if not condition:
        failures.append(bad)


# --------------------------------------------------------------------------- parse

head("parse")

graphs = {}
for label, path in [("ontology", ONTOLOGY), ("shapes", SHAPES), ("fixture", FIXTURE)]:
    graph = Graph()
    graph.parse(path, format="turtle")
    graphs[label] = graph
    print(f"  {label:9} {len(graph):5} triples  {os.path.relpath(path, REPO)}")

ontology = graphs["ontology"]

# Every SWRL rule must have a body and a head, and every atom list must terminate.
rules = sorted(ontology.subjects(RDF.type, SWRL.Imp))
print()
for rule in rules:
    label = ontology.value(rule, RDFS.label)
    atoms = 0
    for part in (SWRL.body, SWRL.head):
        node = ontology.value(rule, part)
        while node and node != RDF.nil:
            atoms += 1
            node = ontology.value(node, RDF.rest)
    print(f"  {str(label):38} {atoms} atoms")
check(len(rules) == 19, f"{len(rules)} SWRL rules", f"expected 19 SWRL rules, found {len(rules)}")

# Each SWRL rule needs a SPARQL twin, so the two never drift.
# in the order of the registry, because the rules do not all reach the same result in every order
sparql_rules = [os.path.join(REPO, *f.split("/")) for f in registry.rules_in_order("augmentation/queries/rules")]
check(len(sparql_rules) == len(rules),
      f"{len(sparql_rules)} SPARQL rules, one per SWRL rule",
      f"{len(sparql_rules)} SPARQL rules but {len(rules)} SWRL rules")

# --------------------------------------------------------------------------- rules

data = Graph()
data.parse(CORE, format="turtle")
data.parse(ONTOLOGY, format="turtle")
data.parse(FIXTURE, format="turtle")


def closure(source, node, target):
    """Copy the node's triples into target, following blank nodes, so the shape runs on its own."""
    for triple in source.triples((node, None, None)):
        if triple in target:
            continue
        target.add(triple)
        if isinstance(triple[2], BNode):
            closure(source, triple[2], target)


def run_shape_mechanisms(graph):
    """Run each mechanism that a shape implements over the artefact it checks; keep the report.

    pyshacl returns the report as a graph. Three triples are added to it - which mechanism
    produced it, which artefact it looked at, and when - and the result is merged into the data.
    Those three lines are the whole adapter between an engine and rules RL-AUG-conforming_report_confirms_solution and
    RL-AUG-failing_report_refutes_solution."""
    runs = 0
    for artefact, mechanism in graph.subject_objects(AUG.checkableWith):
        definitions = [d for d in graph.subjects(AUG.implements, mechanism)
                       if (d, RDF.type, SH.NodeShape) in graph]
        if not definitions:
            continue
        shape = Graph()
        for definition in definitions:
            closure(graph, definition, shape)
        conforms, report, text = validate(graph, shacl_graph=shape, advanced=True, inference="none")
        if not isinstance(report, Graph):
            failures.append(f"{mechanism} could not run: {text}")
            continue
        for node in report.subjects(RDF.type, SH.ValidationReport):
            report.add((node, PROV.wasGeneratedBy, mechanism))
            report.add((node, PROV.used, artefact))
            report.add((node, PROV.generatedAtTime,
                        Literal(datetime.now(timezone.utc).isoformat(timespec="seconds"), datatype=XSD.dateTime)))
        graph += report
        runs += 1
        print(f"  {str(mechanism).split('#')[-1]:20} over {str(artefact).split('#')[-1]:14} "
              f"{'conforms' if conforms else 'does not conform'}; report kept")
    return runs


head("shape mechanisms leave their report in the graph")

check(run_shape_mechanisms(data) == 1, "one shape mechanism ran", "expected exactly one shape mechanism to run")
check(bool(list(data.triples((None, PROV.wasGeneratedBy, EX["retention-shape"])))),
      "the retention shape's report is in the graph", "no report is linked to the retention shape")

head("rules to a fixpoint")

before = len(data)

updates = []
derivations = [os.path.join(REPO, *f.split("/")) for f in registry.rules_in_order("augmentation/queries/derivations")]
core_rules = [os.path.join(REPO, *f.split("/")) for f in registry.rules_in_order("ontology/queries/rules")]
for path in core_rules + sparql_rules + derivations:
    text = open(path, encoding="utf-8").read()
    upper = text.upper()
    if "INSERT" in upper or "DELETE" in upper:
        updates.append((os.path.basename(path), text))
check(len(updates) > len(sparql_rules) + len(derivations),
      f"{len(updates)} update rules loaded ({len(sparql_rules)} augmentation rules, {len(derivations)} derivations)",
      "no core rules were loaded - the augmentation rules would run in isolation")

# Each rule is parsed one time, with the prefixes of the graph, as Graph.update() does. A
# round then runs the parsed form. A rule that does not parse is a failure.
namespaces = dict(data.namespaces())
prepared = []
for name, text in updates:
    try:
        prepared.append((name, prepareUpdate(text, initNs=namespaces)))
    except Exception as error:
        failures.append(f"{name}: {error}")

for round_number in range(1, 21):
    # Compared by content, not by size: a rule that deletes one value and inserts another
    # leaves the size alone, and two such rules alternating would pass for a fixpoint.
    snapshot = set(data)
    for name, update in prepared:
        try:
            data.update(update)
        except Exception as error:                       # a rule that cannot run is a failure
            failures.append(f"{name}: {error}")
    if set(data) == snapshot:
        print(f"  fixpoint after {round_number} round(s); {before} -> {len(data)} triples")
        break
else:
    failures.append("rules did not reach a fixpoint in 20 rounds")

print()
expected = [
    ("revise on a solution challenges it",  (EX.I3, GSN.challenges, EX.Sn1), True),
    ("resolve on a goal challenges it",     (EX.I4, GSN.challenges, EX.G1), True),
    # I4 and I7 both resolve against G1. Both must become challenges: a rule that writes the
    # defeat and the challenge in one guarded operation drops whichever of the two the store
    # returns second, and which one that is varies from run to run.
    ("a second resolve on the same goal challenges it too",
                                            (EX.I7, GSN.challenges, EX.G1), True),
    ("clarify challenges nothing",          (EX.I1, GSN.challenges, None), False),
    ("revise on a context challenges nothing", (EX.I2, GSN.challenges, None), False),
    ("challenger is inferred a Defeater",   (EX.I3, RDF.type, GSN.Defeater), True),
    ("clarify issue is not a Defeater",     (EX.I1, RDF.type, GSN.Defeater), False),
    ("solution under a revise issue is in doubt", (EX.Sn1, GSN.inDoubt, Literal(True)), True),
    ("goal under a resolve issue is defeated",    (EX.G1, GSN.defeated, Literal(True)), True),
    ("context under a revise issue is untouched", (EX["C-object"], GSN.inDoubt, None), False),
    ("the case names the system it assures", (EX.G1, AUG.assures, EX["it-system"]), True),
    ("the case names what requires it",      (EX.G1, AUG.requiredBy, EX.regulation), True),
    # derivations: a mechanism that is a shape or a rule gets its terms read off the node
    ("a shape mechanism reads its target class",   (EX["retention-shape"], AUG.readsTerm, EX.AccessLogEntry), True),
    ("a shape mechanism reads a plain path",       (EX["retention-shape"], AUG.readsTerm, EX.retainedUntil), True),
    ("a shape mechanism reads a sh:class",         (EX["retention-shape"], AUG.readsTerm, EX.AccessLog), True),
    ("a shape mechanism reads a sequence path",    (EX["retention-shape"], AUG.readsTerm, EX.retentionPolicy), True),
    ("a shape mechanism writes nothing",           (EX["retention-shape"], AUG.writesTerm, None), False),
    ("a rule mechanism reads its body",            (EX["expiry-rule"], AUG.readsTerm, EX.retainedUntil), True),
    ("a rule mechanism writes its head",           (EX["expiry-rule"], AUG.writesTerm, EX.Expiring), True),
    ("a rule mechanism does not read its head",    (EX["expiry-rule"], AUG.readsTerm, EX.Expiring), False),
    ("a query mechanism derives nothing",          (EX["log-query"], AUG.readsTerm, EX.AccessLogEntry), True),
    # RL-AUG-part_inherits_checkable_with: a part is checkable with whatever checks its artefact, and inherits nothing else
    ("a part is checkable with what checks its artefact",    (EX["access-log-row-42"], AUG.checkableWith, EX["retention-rule"]), True),
    ("a part inherits every checker, not just one",          (EX["access-log-row-42"], AUG.checkableWith, EX["expiry-rule"]), True),
    ("a part does not inherit what checked its artefact",    (EX["access-log-row-42"], AUG.checkedWith, None), False),
    ("a part does not inherit how its artefact is fetched",  (EX["access-log-row-42"], AUG.retrievableWith, None), False),
    ("a part of an artefact with no provenance inherits none", (EX["ctrl-row-7"], AUG.checkableWith, None), False),
    ("inheritance does not retype the part as an artefact",  (EX["access-log-row-42"], RDF.type, GSN.Artefact), False),
    # truth_from_report: a solution's truth is read off the report its artefact's mechanism left behind
    ("a conforming engine report makes the solution true",     (EX.Sn1, GSN.true, Literal(True)), True),
    # G1 rests on both. The core rules compose support, so one failing solution makes the goal
    # untrue (RL-GSN-solution_propagation_false), and the passing sibling does not lift it back (RL-GSN-solution_propagation_true guards on siblings).
    ("one failing solution under the goal makes it untrue",    (EX.G1, GSN.true, Literal(False)), True),
    ("the passing sibling does not lift the goal back",        (EX.G1, GSN.true, Literal(True)), False),
    ("a failing hand-written report makes the solution untrue", (EX.Sn2, GSN.true, Literal(False)), True),
    # The two guards that are not in the SWRL. The retention shape's earlier failing report
    # over the access log is retired by the report this run made; and the second mechanism
    # over the interview note passes, which does not lift a solution the first one refutes.
    ("an older failing report is retired by the newer conforming one", (EX.Sn1, GSN.true, Literal(False)), False),
    ("a conforming second check does not lift a refuted solution",    (EX.Sn2, GSN.true, Literal(True)), False),
    ("a goal with no checked solution under it is untouched",  (EX.G2, GSN.true, None), False),
    # RL-AUG-conforming_part_report_confirms_solution and RL-AUG-failing_part_report_refutes_solution: a report over a part reaches the solution through the artefact it refers to.
    # The key's checker is inherited by RL-AUG-part_inherits_checkable_with, so the chain RL-AUG-part_inherits_checkable_with -> RL-AUG-conforming_part_report_confirms_solution needs a second round.
    ("a conforming report over a part makes the solution true",  (EX.Sn3, GSN.true, Literal(True)), True),
    # The key check's later failing run is struck. Were it counted, Sn3 would be untrue; were
    # it skipped but still the newest, it would retire the conforming run and Sn3 would have
    # no status at all. Both tests are needed to tell the two mistakes apart.
    ("a struck failing re-run does not refute",                  (EX.Sn3, GSN.true, Literal(False)), False),
    ("a failing report over a part makes the solution untrue",   (EX.Sn4, GSN.true, Literal(False)), True),
    ("a failing part report does not also confirm",              (EX.Sn4, GSN.true, Literal(True)), False),
    ("a part report leaves the whole artefact's status alone",   (EX["config-export"], GSN.true, None), False),
    # validity_from_report: a check that decides validity sets gsn:valid, and leaves gsn:true to the checks of truth
    ("a passing validity check makes the solution valid",        (EX.Sn2, GSN.valid, Literal(True)), True),
    ("a validity check does not confirm the truth",              (EX.Sn2, GSN.true, Literal(True)), False),
    ("a failing validity check makes the solution invalid",      (EX.Sn1, GSN.valid, Literal(False)), True),
    ("a failing validity check does not refute the truth",       (EX.Sn1, GSN.true, Literal(True)), True),
    ("a check of truth sets no validity",                        (EX.Sn3, GSN.valid, None), False),
    # The part guard: a solution that names a part is decided only by the parts it names.
    ("a conforming report over a named part makes the solution true", (EX.Sn5, GSN.true, Literal(True)), True),
    ("a failing report over a part the solution does not name does not refute it",
                                                                  (EX.Sn5, GSN.true, Literal(False)), False),
    ("a solution that names no part is still refuted by any part", (EX.Sn4, GSN.true, Literal(False)), True),
    ("a conforming part does not lift a solution that names no part", (EX.Sn4, GSN.true, Literal(True)), False),
    # The composition guard covers every artefact a solution refers to: one failing artefact
    # outweighs a conforming one.
    ("a solution with one failing artefact is untrue",            (EX.Sn6, GSN.true, Literal(False)), True),
    ("a conforming second artefact does not make it true",        (EX.Sn6, GSN.true, Literal(True)), False),
    # issue_goal: the goal that an issue becomes gets a statement and the contexts it is read in
    ("an issue goal gets its description as its statement",
        (EX.I4, GSN.statement, Literal("The access log misses the first week of March.")), True),
    ("an issue goal gets the contexts of the goal it challenges", (EX.I4, GSN.inContextOf, EX["C-object"]), True),
    # Both contexts, not only the first: the guard must not see the first copy.
    ("an issue goal gets every context, not just one",           (EX.I4, GSN.inContextOf, EX["C-subject"]), True),
    ("an issue goal on a solution gets the contexts of the goal above it",
                                                                  (EX.I3, GSN.inContextOf, EX["C-subject"]), True),
    ("an issue goal with no description gets no statement",       (EX.I3, GSN.statement, None), False),
    ("an issue goal keeps the statement a person wrote",
        (EX.I7, GSN.statement, Literal("Encrypt the backups of the reporting system.")), False),
    ("an issue goal keeps the contexts a person gave it",         (EX.I7, GSN.inContextOf, EX["C-object"]), False),
    ("a clarify issue gets no statement",                         (EX.I1, GSN.statement, None), False),
    # RL-AUG-current_report: the current report of a target is the newest report of a mechanism that is not struck
    ("a retired report is not the current report",
        (EX["access-log"], AUG.currentReport, EX["retention-report-0"]), False),
    ("a second mechanism over the same artefact has its own current report",
        (EX["access-log"], AUG.currentReport, EX["scope-review-report-1"]), True),
    ("a struck report is not the current report",
        (EX["config-export-key-7"], AUG.currentReport, EX["key-check-report-2"]), False),
    ("the report before a struck report is the current report again",
        (EX["config-export-key-7"], AUG.currentReport, EX["key-check-report-1"]), True),
    ("a report over a part is not the current report of the whole artefact",
        (EX["config-export"], AUG.currentReport, None), False),
    # validity_propagation: an instance with an open placeholder is not valid
    ("an instance that is not yet instantiated is not valid",     (EX.G41, GSN.valid, Literal(False)), True),
    ("an instance with no open placeholder gets no value",        (EX.G42, GSN.valid, None), False),
    ("a template is no instance, so it gets no value",            (EX["G41-template"], GSN.valid, None), False),
    # RL-AUG-invalid_support: G40 rests on G41, which is not valid, and on G42, which has no value.
    # RL-GSN-mixed_support_invalidation does not fire here, because no support is valid.
    ("an element with a support that is not valid is not valid",  (EX.G40, GSN.valid, Literal(False)), True),
    # C30 is not valid. G30 holds it, and S30, G31 and Sn31 are under G30. The rules Context Scope
    # and Context Scope Inheritance of OntoGSN-Main put each of them in the scope of C30.
    ("the holder of a context that is not valid is not valid",    (EX.G30, GSN.valid, Literal(False)), True),
    ("the strategy under the holder is in the scope of the context", (EX.S30, GSN.inScopeOf, EX.C30), True),
    ("the goal under that strategy is in the scope too",          (EX.G31, GSN.inScopeOf, EX.C30), True),
    ("each element in the scope is not valid",                    (EX.G31, GSN.valid, Literal(False)), True),
    ("the solution in the scope is not valid",                    (EX.Sn31, GSN.valid, Literal(False)), True),
    # The shape gsnsh:InContextOfPropertyShape of OntoGSN-Main reports a solution in a context.
    ("no context link is stated on a solution",                   (EX.Sn31, GSN.inContextOf, None), False),
    ("no context link is stated on an element below the holder",  (EX.G31, GSN.inContextOf, None), False),
    ("a context with no validity value makes no element not valid", (EX.G2, GSN.valid, None), False),
]
for name, triple, wanted in expected:
    found = (triple in data) if triple[2] is not None else bool(list(data.triples(triple)))
    check(found == wanted, name, f"{name} - expected {wanted}, got {found}")

# The fixpoint above compares the graph after a whole round, so RL-AUG-conforming_report_confirms_solution writing true and RL-AUG-failing_report_refutes_solution writing
# false again in the same round would pass for one. Applied once more on its own, RL-AUG-conforming_report_confirms_solution must leave
# Sn6 alone, whatever order the rules run in.
probe = Graph()
probe += data
probe.update(open(os.path.join(AUG_RULES, "RL-AUG-conforming_report_confirms_solution.rq"),
                  encoding="utf-8").read())
check((EX.Sn6, GSN.true, Literal(True)) not in probe,
      "RL-AUG-conforming_report_confirms_solution alone does not confirm a solution that another of its artefacts refutes",
      "RL-AUG-conforming_report_confirms_solution confirms Sn6 although the report over its second artefact fails")

# The SWRL forms of the groups truth_from_report and validity_from_report cannot find the newest report, so they read gsnaug:currentReport.
# The body of RL-AUG-failing_report_refutes_solution is asked here as a query, with and without that atom. The access log has a
# retired failing report: without the pointer the body matches Sn1, and with it the body does not.
A6B_BODY = """
PREFIX gsn: <https://w3id.org/OntoGSN/ontology#>
PREFIX gsnaug: <https://w3id.org/OntoGSN/augmentation#>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX sh: <http://www.w3.org/ns/shacl#>
ASK {
  <%s> a gsn:Solution ; gsn:refersTo ?A .
  ?A a gsn:Artefact ; gsnaug:checkableWith ?M .
  ?M gsnaug:decides "truth" .
  ?R a sh:ValidationReport ; prov:wasGeneratedBy ?M ; prov:used ?A ; sh:conforms false .
  %s
}"""
check(bool(data.query(A6B_BODY % (EX.Sn1, "")).askAnswer),
      "without the pointer, the SWRL body of RL-AUG-failing_report_refutes_solution matches a retired failing report",
      "the fixture has no retired failing report for the SWRL body of RL-AUG-failing_report_refutes_solution")
check(not data.query(A6B_BODY % (EX.Sn1, "?A gsnaug:currentReport ?R .")).askAnswer,
      "with the pointer, the SWRL body of RL-AUG-failing_report_refutes_solution does not match a retired failing report",
      "the SWRL body of RL-AUG-failing_report_refutes_solution still matches the retired report over the access log")
check(bool(data.query(A6B_BODY % (EX.Sn2, "?A gsnaug:currentReport ?R .")).askAnswer),
      "with the pointer, the SWRL body of RL-AUG-failing_report_refutes_solution still matches a current failing report",
      "the SWRL body of RL-AUG-failing_report_refutes_solution no longer matches the failing report over the interview note")

# Every rule that reads a report in its SWRL form has the pointer atom.
pointer_rules = [str(ontology.value(rule, RDFS.label)) for rule in rules
                 if "Report" in str(ontology.value(rule, RDFS.label))]
without_pointer = []
for rule in rules:
    if "Report" not in str(ontology.value(rule, RDFS.label)):
        continue
    node, found = ontology.value(rule, SWRL.body), False
    while node and node != RDF.nil:
        found = found or ontology.value(ontology.value(node, RDF.first), SWRL.propertyPredicate) == AUG.currentReport
        node = ontology.value(node, RDF.rest)
    if not found:
        without_pointer.append(str(ontology.value(rule, RDFS.label)))
check(len(pointer_rules) == 8 and not without_pointer,
      "the 8 SWRL rules that read a report read gsnaug:currentReport",
      f"{len(pointer_rules)} report rules, without the pointer: {without_pointer}")

# RL-AUG-current_report moves the pointer when a newer report arrives.
probe = Graph()
probe += data
probe.update("""
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX sh: <http://www.w3.org/ns/shacl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
INSERT DATA { <https://example.org/case#key-check-report-3> a sh:ValidationReport ; sh:conforms false ;
    prov:wasGeneratedBy <https://example.org/case#key-check> ;
    prov:used <https://example.org/case#config-export-key-7> ;
    prov:generatedAtTime "2099-01-01T00:00:00Z"^^xsd:dateTime }""")
probe.update(open(os.path.join(DERIVATIONS, "RL-AUG-current_report.rq"), encoding="utf-8").read())
check(set(probe.objects(EX["config-export-key-7"], AUG.currentReport)) == {EX["key-check-report-3"]},
      "RL-AUG-current_report moves the pointer to a newer report and removes the old pointer",
      "after a newer report, the pointers of the key are "
      f"{sorted(str(o).split('#')[-1] for o in probe.objects(EX['config-export-key-7'], AUG.currentReport))}")

# A rule is a blank node, so it is checked as a class: no rule that is not a mechanism reads a term.
reading_rules = [r for r in data.subjects(RDF.type, SWRL.Imp)
                 if (r, AUG.readsTerm, None) in data and (r, RDF.type, AUG.Mechanism) not in data]
check(not reading_rules, "a rule that is not a mechanism derives nothing",
      f"{len(reading_rules)} rule(s) that are not mechanisms read a term")

# The rules of the group truth_from_report delete the old value before it writes the new one, so no solution ends up both ways.
two_valued = sorted(str(s).split("#")[-1] for s in data.subjects(RDF.type, GSN.Solution)
                    if len(set(data.objects(s, GSN.true))) > 1)
check(not two_valued, "no solution carries two truth values", f"two truth values on {two_valued}")
two_validities = sorted(str(s).split("#")[-1] for s in data.subjects(RDF.type, GSN.Solution)
                        if len(set(data.objects(s, GSN.valid))) > 1)
check(not two_validities, "no solution carries two validity values", f"two validity values on {two_validities}")

# --------------------------------------------------------------------------- shapes

head("shapes")

shapes = graphs["shapes"]
for label, target in [("as authored", None), ("after the rules", data)]:
    graph = Graph()
    graph.parse(CORE, format="turtle")
    graph.parse(ONTOLOGY, format="turtle")
    if target is None:
        graph.parse(FIXTURE, format="turtle")
    else:
        graph = target
    conforms, report, text = validate(graph, shacl_graph=shapes, advanced=True, inference="none")
    # A malformed shape makes pyshacl return a ValidationFailure rather than a report graph, and
    # a report with no results. Counting findings would read that as a clean pass.
    if not isinstance(report, Graph):
        check(False, "", f"{label}: the shapes themselves are invalid - {text}")
        continue
    findings = len(list(report.subjects(RDF.type, URIRef(SHACL + "ValidationResult"))))
    print(f"  {label:16} {'conforms' if conforms else str(findings) + ' finding(s)'}")
    for result in report.subjects(RDF.type, URIRef(SHACL + "ValidationResult")):
        print(f"      {report.value(result, URIRef(SHACL + 'focusNode'))}")
    check(conforms, f"{label}: no findings", f"{label}: {findings} unexpected finding(s)")

head("shapes reject what they are meant to reject")

# A shape that never fires constrains nothing, so each one is made to fire once.
violations = Graph()
violations.parse(CORE, format="turtle")
violations.parse(ONTOLOGY, format="turtle")
violations.parse(os.path.join(HERE, "example", "example_violations.ttl"), format="turtle")
_, report, _ = validate(violations, shacl_graph=shapes, advanced=True, inference="none")

BAD = Namespace("https://example.org/bad#")
reported = {(str(report.value(result, SH.focusNode)), str(report.value(result, SH.sourceShape)))
            for result in report.subjects(RDF.type, SH.ValidationResult)}
focus_nodes = {node for node, _ in reported}

must_report = [
    ("an issue about two things",            BAD["I-two-targets"]),
    ("an issue with no type",                BAD["I-untyped"]),
    ("an issue with a type outside the three", BAD["I-bogus-type"]),
    ("an issue superseding itself",          BAD["I-self"]),
    ("a response to no issue",               BAD["A-no-issue"]),
    ("a response to two issues",             BAD["A-two-issues"]),
    ("an artefact stored in a person",       BAD["artefact"]),
    ("an artefact part that is part of a person", BAD["part"]),
    ("provenance hung on a solution",        BAD["Sn1"]),
    ("a goal assuring something that is not a system", BAD["G1"]),
    ("an element required by, instantiated from and owned by the wrong kinds of thing",
                                             BAD["G2"]),
    ("a goal instantiated with a mechanism", BAD["G4"]),
    ("a reference instantiable with a person", BAD["IDR1"]),
    ("a role-holder that is not an agent, holding something that is not a role",
                                             BAD["not-an-agent"]),
    ("a bare note that is owned, reviewed and linked from", BAD["a-sticky-note"]),
    ("something other than a case covered in an audit cycle",   BAD["case-1"]),
    ("an issue raised against something outside the case",      BAD["I-off-target"]),
    ("an outcome outside the four",          BAD["I-bogus-outcome"]),
    ("an issue held by two agents at once",  BAD["I-two-holders"]),
    ("an audit cycle that is not one, and a raiser that is not an agent", BAD["I-bad-cycle"]),
    ("an issue resolved with no response",   BAD["I-resolved-unanswered"]),
    ("an artefact replacing a person",       BAD["artefact-revision"]),
    ("a mechanism automated by a word",      BAD["mechanism"]),
    ("a mechanism reading a literal",        BAD["mechanism-literal-term"]),
    ("an artefact that reads a term",        BAD["artefact-that-reads"]),
    ("a mechanism with two scripts",         BAD["mechanism-two-scripts"]),
    ("a mechanism that requires a word",     BAD["mechanism-needs-a-word"]),
    ("an element reviewed by its own owner", BAD["G3"]),
    ("a report with no timestamp",           BAD["report-undated"]),
    ("a conforming report that disagrees with a failing one at the same time", BAD["report-yes"]),
    ("a failing report that disagrees with a conforming one at the same time", BAD["report-no"]),
    ("a struck report that names no activity", BAD["report-struck-anonymously"]),
    ("a current report that is a report over another artefact", BAD["evidence-4"]),
    ("a definition that implements something other than a mechanism", BAD["definition-of-nothing"]),
    ("a mechanism typed as its own rule",       BAD["self-defined"]),
    ("a check that decides a word",             BAD["decides-a-word"]),
    ("a check that decides nothing",            BAD["undecided"]),
]
for name, node in must_report:
    check(str(node) in focus_nodes, f"reported: {name}", f"NOT reported: {name}")

head("result")
if failures:
    print(f"  {len(failures)} failure(s)")
    for failure in failures:
        print(f"    - {failure}")
    sys.exit(1)
print("  augmentation parses, runs to a fixpoint and validates")
