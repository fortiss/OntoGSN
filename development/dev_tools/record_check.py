# -*- coding: utf-8 -*-
"""Check the structure of the design records of the Augmentation and of the alignment.

    python development/dev_tools/record_check.py            # report
    python development/dev_tools/record_check.py --check    # CI: exit 1 on a finding, 3 if only a checksum is stale
    python development/dev_tools/record_check.py -v         # also list the notes in full

prov_check.py reads the record of the ontology, three files in development/design/. It
compares each statement record with the axiom, the rule or the shape that it describes.
The records of the Augmentation and of the alignment are written by hand, they hold no
structural key, and prov_check.py does not read them. Until this check, nothing read them
at all: a decision that pointed at a rationale that was never written parsed without a
word.

With one exception, step 8, this check does not compare a record with the vocabulary that
it describes. It asks whether the record holds together:

    1. the file parses
    2. each link of a decision, a statement record or a passage leads to a node of the
       right kind, which the record defines
    3. each node has the text that its kind needs: a decision its sentence and formalism,
       a rationale and a passage their text, a retired decision its reason
    4. each decision has a rationale and a source, or says that it has none
    5. a decision and its statement record point at each other
    6. the file of each release node exists, and the recorded checksum of a node that has
       the current version of its file is the checksum of that file
    7. each term of OntoGSN-Main, of the Augmentation or of the alignment that a current
       statement record names is declared in the file that owns its namespace
    8. each SWRL rule of the Augmentation has one statement record with the name of the
       rule in gsndesign:ruleName, and the text of that record is the rule as
       ttl_model.py renders it. prov_inventory.py joins the SPARQL twin of a rule to this
       record, and it derives the differences of the twin from this text

A rationale, a passage or a statement record that nothing points at is a note, not a
finding. So is a term that step 7 cannot look up.

ACCEPTED lists the findings of step 7 that are known and wait for a person. It is empty
now. An entry is a statement record that still describes a term that a later release
renamed or removed, where the repair is a change of the decision and not of a link. The
report counts the accepted findings, and an entry that no longer applies is a finding.

A recorded checksum of step 6 that differs from its file is of two kinds. The checksum of a
release node, gsndesign:FormalGraph, is a recorded value: release.py prepare writes it
again. So it is printed as STALE, and with --check the script ends with the code 3 if it is
the one finding. check_all.py gates on that code only with --release. The checksum of a
cited artefact names the file that a decision cites, for example the copy of ARGO, so a
difference there is a finding, and the code is 1.

Everything here is pure Python over files of this repository. The check gates in
check_all.py, because each finding is a broken link or a missing text, and not a decision
that waits for a person.
"""
import argparse
import os
import re
import sys

from rdflib import OWL, RDF, Graph, Literal, Namespace, URIRef

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matching  # noqa: E402
import ttl_model  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

P = Namespace("https://w3id.org/OntoGSN/design#")
PROV = Namespace("http://www.w3.org/ns/prov#")

# The exit code of --check if the one finding is a recorded checksum of a release node that
# differs from its file. check_all.py states the same number, and it gates on this code
# only with --release.
STALE = 3

RECORDS = [
    {"name": "Augmentation",
     "path": "development/design/ontogsn-augmentation-design.ttl",
     "namespace": "https://w3id.org/OntoGSN/design#aug-",
     "passage": P.SourcePassage, "passage_text": P.quotedText,
     # the file whose SWRL rules step 8 compares with the record
     "rules": "augmentation/ontogsn-augmentation.ttl"},
    {"name": "alignment",
     "path": "development/design/ontogsn-align-design.ttl",
     "namespace": "https://w3id.org/OntoGSN/design#align-",
     "passage": P.CitedPassage, "passage_text": P.passageText},
]

# the namespaces whose terms step 7 looks up, and the files that declare them
TERM_FILES = {
    "https://w3id.org/OntoGSN/ontology#": ["ontology/ontogsn-main.ttl"],
    "https://w3id.org/OntoGSN/shapes#": ["ontology/shapes/ontogsn-main-shapes.ttl"],
    "https://w3id.org/OntoGSN/augmentation#": ["augmentation/ontogsn-augmentation.ttl"],
    "https://w3id.org/OntoGSN/augmentation/shapes#": ["augmentation/shapes/ontogsn-augmentation-shapes.ttl"],
    "https://w3id.org/OntoGSN/alignment#": "alignments/",
    "https://w3id.org/OntoGSN/alignment/sacm#": "alignments/",
}

# (record, statement record, term): a current statement record that names a term that no
# file declares. Remove an entry when its statement record is rewritten or its decision is
# retired.
ACCEPTED = set()


def local(node, namespace):
    text = str(node)
    return text[len(namespace):] if text.startswith(namespace) else "<{}>".format(text)


def has_text(graph, node, prop):
    return any(isinstance(o, Literal) and str(o).strip() for o in graph.objects(node, prop))


def declared_terms():
    """-> {namespace: the IRIs that the files of that namespace give a type to}."""
    found = {}
    for namespace, source in TERM_FILES.items():
        if isinstance(source, str):
            folder = os.path.join(REPO, source)
            paths = sorted(os.path.join(source, name) for name in os.listdir(folder)
                           if name.endswith(".ttl")) if os.path.isdir(folder) else []
        else:
            paths = [path for path in source if os.path.exists(os.path.join(REPO, path))]
        terms = set()
        for path in paths:
            graph = Graph().parse(os.path.join(REPO, path), format="turtle")
            terms |= {str(s) for s in graph.subjects(RDF.type, None) if isinstance(s, URIRef)}
            # a shape or a property shape that a file names as a subject is declared too
            terms |= {str(s) for s in graph.subjects() if isinstance(s, URIRef)}
        found[namespace] = terms if paths else None
    return found


def current_version(path):
    """The owl:versionInfo that a Turtle file states now, or None."""
    full = os.path.join(REPO, path)
    if not os.path.isfile(full) or not path.endswith(".ttl"):
        return None
    with open(full, encoding="utf-8") as fh:
        match = re.search(r'owl:versionInfo\s+"([^"]+)"', fh.read())
    return match.group(1) if match else None


def check_record(record, terms, findings, notes, accepted, stale):
    ns = record["namespace"]
    path = record["path"]

    def finding(text):
        if "{}: {}".format(path, text) not in findings:
            findings.append("{}: {}".format(path, text))

    def note(text):
        notes.append("{}: {}".format(path, text))

    if not os.path.exists(os.path.join(REPO, path)):
        finding("the file is missing")
        return {}
    try:
        graph = Graph().parse(os.path.join(REPO, path), format="turtle")
    except Exception as error:  # a syntax error of any kind is the finding
        finding("does not parse: {}".format(str(error).splitlines()[0]))
        return {}

    passage = record["passage"]
    passage_text = record["passage_text"]

    def nodes(kind):
        return {s for s in graph.subjects(RDF.type, kind) if isinstance(s, URIRef)}

    decisions = nodes(P.DesignDecision) | nodes(P.RetiredDecision)
    retired = nodes(P.RetiredDecision)
    rationales = nodes(P.Rationale)
    passages = nodes(passage)
    artefacts = nodes(P.CitedArtefact)
    statements = nodes(P.StatementRecord)
    graphs = nodes(P.FormalGraph)
    defined = {s for s in graph.subjects(RDF.type, None)}

    def link(subject, prop, label, allowed, kinds):
        """Each value of a link is a node of one of the allowed sets."""
        for target in graph.objects(subject, prop):
            if target not in allowed:
                state = "is not a {}".format(kinds) if target in defined else "is not defined"
                finding("{} {} {}, which {}".format(local(subject, ns), label,
                                                    local(target, ns), state))

    # 2 to 5: the decisions
    for decision in sorted(decisions):
        name = local(decision, ns)
        if not has_text(graph, decision, P.naturalLanguage):
            finding("{} has no gsndesign:naturalLanguage".format(name))
        if (decision, P.formalism, None) not in graph:
            finding("{} has no gsndesign:formalism".format(name))
        link(decision, P.hasRationale, "has the rationale", rationales, "rationale")
        link(decision, PROV.used, "uses", passages | artefacts, "passage or cited artefact")
        link(decision, PROV.generated, "generated", statements, "statement record")
        link(decision, P.supersededBy, "is superseded by", decisions, "decision")
        if (decision, P.hasRationale, None) not in graph and (decision, P.noRationaleRecorded, None) not in graph:
            finding("{} has no rationale, and does not say gsndesign:noRationaleRecorded".format(name))
        if (decision, PROV.used, None) not in graph and (decision, P.noSourceRecorded, None) not in graph:
            finding("{} has no source, and does not say gsndesign:noSourceRecorded".format(name))
        if decision in retired and not has_text(graph, decision, P.retirementReason):
            finding("{} is retired and has no gsndesign:retirementReason".format(name))
        for statement in graph.objects(decision, PROV.generated):
            if statement in statements and (statement, PROV.wasGeneratedBy, decision) not in graph:
                finding("{} generated {}, which does not name it with prov:wasGeneratedBy".format(
                    name, local(statement, ns)))

    # the statement records
    for statement in sorted(statements):
        name = local(statement, ns)
        if not has_text(graph, statement, P.statementText):
            finding("{} has no gsndesign:statementText".format(name))
        if (statement, P.inGraph, None) not in graph:
            finding("{} has no gsndesign:inGraph".format(name))
        link(statement, P.inGraph, "is in the graph", graphs, "release node")
        link(statement, PROV.wasGeneratedBy, "was generated by", decisions, "decision")
        makers = list(graph.objects(statement, PROV.wasGeneratedBy))
        if not makers:
            finding("{} has no prov:wasGeneratedBy".format(name))
        for decision in makers:
            if decision in decisions and (decision, PROV.generated, statement) not in graph:
                finding("{} names {}, which does not name it with prov:generated".format(
                    name, local(decision, ns)))

    # the rationales, the passages and the cited artefacts
    for rationale in sorted(rationales):
        if not has_text(graph, rationale, P.rationaleText):
            finding("{} has no gsndesign:rationaleText".format(local(rationale, ns)))
    for node in sorted(passages):
        name = local(node, ns)
        if not has_text(graph, node, passage_text):
            finding("{} has no quoted text".format(name))
        sources = list(graph.objects(node, PROV.specializationOf))
        if not sources:
            finding("{} names no artefact with prov:specializationOf".format(name))
        for source in sources:
            if str(source).startswith(ns) and source not in artefacts | graphs:
                finding("{} is a passage of {}, which is not a cited artefact of this "
                        "record".format(name, local(source, ns)))

    # 6: the release nodes and the files with a recorded checksum
    for node in sorted(graphs | artefacts):
        name = local(node, ns)
        file_path = graph.value(node, P.path)
        if file_path is None:
            if node in graphs:
                finding("{} has no gsndesign:path".format(name))
            continue
        file_path = str(file_path)
        exists = os.path.exists(os.path.join(REPO, file_path))
        if not exists:
            if node in graphs and node not in artefacts:
                finding("{} names the path {}, which does not exist".format(name, file_path))
            continue    # a cited artefact can be a file that is not in this repository
        recorded = graph.value(node, P.fileChecksum)
        if recorded is None or not os.path.isfile(os.path.join(REPO, file_path)):
            continue
        stated = graph.value(node, OWL.versionInfo)
        now = current_version(file_path)
        if stated is not None and now is not None and str(stated) != now:
            continue    # the node of an earlier version of the file
        actual = matching.file_checksum(os.path.join(REPO, file_path))
        if str(recorded) != actual:
            text = "{} records the checksum {}... for {}, and the file has {}...".format(
                name, str(recorded)[:12], file_path, actual[:12])
            if node in graphs and node not in artefacts:
                # the checksum of a release node: release.py prepare writes it
                if "{}: {}".format(path, text) not in stale:
                    stale.append("{}: {}".format(path, text))
            else:
                finding(text)

    # 7: the terms that the current statement records name
    newest = {}
    for node in graphs:
        file_path, stated = graph.value(node, P.path), graph.value(node, OWL.versionInfo)
        if file_path is not None and stated is not None:
            now = current_version(str(file_path))
            newest[node] = now is None or str(stated) == now
    for statement in sorted(statements):
        makers = set(graph.objects(statement, PROV.wasGeneratedBy))
        if makers and makers <= retired:
            continue
        if not all(newest.get(g, True) for g in graph.objects(statement, P.inGraph)):
            continue
        for prop in (P.aboutTerm, P.mentionsTerm):
            for term in graph.objects(statement, prop):
                for namespace, known in terms.items():
                    if not str(term).startswith(namespace) or str(term) in (known or ()):
                        continue
                    key = (record["name"], local(statement, ns), str(term))
                    if key in ACCEPTED:
                        accepted.add(key)
                    elif known is None:
                        note("{} names <{}>, and no file of that namespace is here to look "
                             "it up".format(local(statement, ns), term))
                    else:
                        finding("{} names <{}>, which no file of that namespace "
                                "declares".format(local(statement, ns), term))

    # 8: one current statement record for each SWRL rule, with the text of the rule
    if record.get("rules"):
        expected = {rule["label"]: "# {}\n{}".format(rule["label"], rule["dl"])
                    for rule in ttl_model.rules(ttl_model.load(os.path.join(REPO, record["rules"])))}
        named = {}
        for statement, rule_name in graph.subject_objects(P.ruleName):
            makers = set(graph.objects(statement, PROV.wasGeneratedBy))
            if not (makers and makers <= retired):
                named.setdefault(str(rule_name), []).append(statement)
        for rule_name in sorted(set(expected) | set(named)):
            records = sorted(named.get(rule_name, []))
            if rule_name not in expected:
                finding("{} names the rule '{}', which {} does not hold".format(
                    local(records[0], ns), rule_name, record["rules"]))
            elif not records:
                finding("the rule '{}' of {} has no statement record with "
                        "gsndesign:ruleName".format(rule_name, record["rules"]))
            elif len(records) > 1:
                finding("the rule '{}' has {} statement records: {}".format(
                    rule_name, len(records), ", ".join(local(r, ns) for r in records)))
            elif str(graph.value(records[0], P.statementText)) != expected[rule_name]:
                finding("{} does not state the rule '{}' as {} has it".format(
                    local(records[0], ns), rule_name, record["rules"]))

    # notes: nodes that nothing points at
    used = set()
    for prop in (P.hasRationale, PROV.used, PROV.generated, PROV.specializationOf):
        used |= set(graph.objects(None, prop))
    for kind, group in (("rationale", rationales), ("passage", passages), ("statement record", statements)):
        loose = sorted(local(node, ns) for node in group - used)
        if loose:
            note("{} {}(s) that nothing points at: {}".format(len(loose), kind, ", ".join(loose)))

    return {"decisions": len(decisions - retired), "retired": len(retired),
            "statements": len(statements), "rationales": len(rationales),
            "passages": len(passages)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="exit 1 on any finding")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each note in full")
    args = parser.parse_args()

    # stale: a gsndesign:fileChecksum of a release node that differs from its file. The
    # release writes it, so it is a recorded value that waits, and no broken record.
    findings, notes, accepted, stale = [], [], set(), []
    terms = declared_terms()
    for record in RECORDS:
        counts = check_record(record, terms, findings, notes, accepted, stale)
        if counts:
            print("{:<13} {decisions:>4} decisions, {retired:>3} retired, {statements:>4} statement "
                  "records, {rationales:>3} rationales, {passages:>3} passages".format(
                      record["name"], **counts))
    for line in notes:
        print("  note: " + (line if args.verbose or len(line) < 200 else line[:197] + "..."))
    for record, statement, term in sorted(ACCEPTED - accepted):
        findings.append("ACCEPTED lists {} of the record of the {} with <{}>, and the check no "
                        "longer finds it. Remove the entry".format(statement, record, term))
    for line in findings:
        print("  FINDING: " + line)
    for line in stale:
        print("  STALE: " + line)
    print("\n{} record(s), {} finding(s), {} stale checksum(s), {} accepted and listed in "
          "ACCEPTED, {} note(s)".format(len(RECORDS), len(findings), len(stale), len(accepted),
                                        len(notes)))
    if stale:
        print("release.py prepare writes each gsndesign:fileChecksum of a release node again.")
    if findings and args.check:
        sys.exit(1)
    if stale and args.check:
        sys.exit(STALE)


if __name__ == "__main__":
    main()
