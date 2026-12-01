# -*- coding: utf-8 -*-
"""Measure how the design record covers the GSN Community Standard v3, in both directions.

    python development/dev_tools/coverage_check.py                    # the report
    python development/dev_tools/coverage_check.py -v                 # also list the statements to look at
    python development/dev_tools/coverage_check.py --check            # exit 1 on a difference from the baseline
    python development/dev_tools/coverage_check.py --write-baseline   # record the current report
    python development/dev_tools/coverage_check.py --source FILE      # compare the list with a copy of the standard

The script reads two files that a person maintains:

    development/design/ontogsn-design-coverage.ttl   each statement of Part 0, Part 1 and the
                                                     Glossary, with its kind and the passages
                                                     of the record that quote it
    development/design/ontogsn-design-data.ttl       the design record

It computes two measures.

Completeness goes from the standard to the ontology. A statement is normative if its kind
is requirement, permission or definition. Each normative statement gets one status:

    represented                    at least one live decision uses a passage that quotes the
                                   statement, and that decision is not a decision to
                                   represent nothing
    deliberately not represented   each live decision that uses such a passage is a decision
                                   to represent nothing (gsndesign:NoFormalism)
    no decision                    no passage quotes the statement, or only retired decisions
                                   use the passage

A passage can quote several statements, and its decisions can address only some of them.
gsndesign:coverageOverride on a statement replaces the derived status in that case.

Faithfulness goes from the ontology to the standard. Its unit is one live decision that
produced a statement record. Such a decision either uses a passage of the standard, or it
has gsndesign:noSourceRecorded, which marks an interpretation, or it has neither.

The script fails, with or without --check, if the list breaks its own rule: a statement
without one kind, part, section, clause, page, ordinal and text, a clause position that two
statements share, a gsndesign:quotedIn that names no passage or a passage that does not
hold the text, an override without a note, or a passage that quotes no statement and has
no reason.

--source needs a copy of the standard, which is not in this repository
(http://scsc.uk/SCSC-141C). It makes sure that the text of each statement is in that copy,
in the order of the list, and it prints the text of the scope that no statement holds.
With a PDF it also compares the pages; this needs PyMuPDF. The check and the baseline do
not need the copy.

development/design/README.md gives the rule for the unit, the scope and the kinds.
"""
import argparse
import collections
import io
import os
import re
import sys

from rdflib import RDF, SKOS, Graph, Literal, Namespace

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECORD = "development/design/ontogsn-design-data.ttl"
COVERAGE = "development/design/ontogsn-design-coverage.ttl"
BASELINE = "development/dev_tools/testdata/coverage_baseline.txt"

DESIGN = Namespace("https://w3id.org/OntoGSN/design#")
PROV = Namespace("http://www.w3.org/ns/prov#")

NORMATIVE = ("requirement", "permission", "definition")
KINDS = NORMATIVE + ("informative",)
REPRESENTED, NOT_REPRESENTED, NO_DECISION = "represented", "not-represented", "no-decision"
STATUS_LABEL = {REPRESENTED: "represented", NOT_REPRESENTED: "deliberately not represented",
                NO_DECISION: "no decision"}
MODAL_VERBS = ("shall", "must", "should", "may", "can", "could", "cannot", "can only",
               "need to")
# the sections of the record that the scope holds, in the order of the standard
SECTIONS = (("sec-part0-glossary", "Part 0 and Glossary"), ("sec-core", "Core GSN"),
            ("sec-pattern", "Argument Pattern Extension"), ("sec-modular", "Modular Extension"),
            ("sec-confidence", "Confidence Argument Extension"),
            ("sec-dialectic", "Dialectic Extension"))
FORMS = ("axiom", "rule", "shape", "annotation only")
# annotation properties of RDFS that the ontology uses and does not declare
BUILT_IN_ANNOTATIONS = {"label", "comment"}
RESTRICTION = re.compile(r"^(only|some|value|exactly|min|max) ")

Statement = collections.namedtuple(
    "Statement", "id part section clause page ordinal kind modal text passages override "
                 "note doubt footnote")


def path_of(relative):
    return os.path.join(REPO, relative)


def local(node):
    return str(node).rsplit("#", 1)[-1]


def alnum(text):
    """The letters and digits of a text in lower case. Quotes, hyphens, bullets and line
    breaks differ between two copies of the standard, and letters and digits do not."""
    return "".join(ch.lower() for ch in text if ch.isalnum())


class Record:
    """The parts of the design record that the two measures read."""

    def __init__(self, graph):
        self.graph = graph
        self.passages = {local(p): str(graph.value(p, DESIGN.quotedText))
                         for p in graph.subjects(RDF.type, DESIGN.SourcePassage)}
        # A retired decision has the class RetiredDecision only, so it is not here.
        self.live = set(graph.subjects(RDF.type, DESIGN.DesignDecision))
        self.users = collections.defaultdict(list)       # passage -> live decisions
        for decision in self.live:
            for used in graph.objects(decision, PROV.used):
                if local(used) in self.passages:
                    self.users[local(used)].append(decision)
        keys = [str(k) for k in graph.objects(None, DESIGN.structuralKey)]
        self.annotation_properties = BUILT_IN_ANNOTATIONS | {
            key.split("|")[0] for key in keys if key.endswith("|a|AnnotationProperty")}

    def formalism(self, decision):
        return local(self.graph.value(decision, DESIGN.formalism))

    def key(self, decision):
        record = self.graph.value(decision, PROV.generated)
        return str(self.graph.value(record, DESIGN.structuralKey) or "") if record else ""

    def is_annotation(self, decision):
        """True if the decision produced an annotation: a label, a definition, a note, a
        rendering or a section tag, an annotation on an axiom, or the declaration or the
        domain of an annotation property. A reasoner reads none of these."""
        subject, predicate, obj = (self.key(decision).split("|", 2) + ["", ""])[:3]
        if subject.startswith("<") or subject in self.annotation_properties:
            return True
        return predicate in self.annotation_properties and not RESTRICTION.match(obj)

    def form(self, decision):
        formalism = self.formalism(decision)
        if formalism == "SWRL":
            return "rule"
        if formalism == "SHACL":
            return "shape"
        if formalism in ("OWL", "RDF"):
            return "annotation" if self.is_annotation(decision) else "axiom"
        return None


def load_statements(graph):
    statements = []
    for node in sorted(graph.subjects(RDF.type, DESIGN.StandardStatement), key=str):
        def one(predicate):
            values = list(graph.objects(node, predicate))
            return values[0] if len(values) == 1 else None

        def name(predicate, prefix=""):
            value = one(predicate)
            return local(value)[len(prefix):] if value is not None else None

        def text(predicate):
            value = one(predicate)
            return str(value) if value is not None else None

        scope = text(SKOS.scopeNote) or ""
        statements.append(Statement(
            id=local(node), part=name(DESIGN.part), section=name(DESIGN.section),
            clause=text(DESIGN.clause), page=text(DESIGN.page), ordinal=text(DESIGN.ordinal),
            kind=name(DESIGN.statementKind, "kind-"), modal=text(DESIGN.modalVerb),
            text=text(DESIGN.quotedText),
            passages=tuple(sorted(local(p) for p in graph.objects(node, DESIGN.quotedIn))),
            override=name(DESIGN.coverageOverride, "status-"), note=text(SKOS.note),
            doubt=text(SKOS.editorialNote), footnote=scope.startswith("Footnote")))
    return statements


def quotes(passage, statement):
    """True if the passage holds the statement, or a part of at least 25 letters of it."""
    whole, text = alnum(passage), alnum(statement)
    if text in whole:
        return True
    for part in re.split(r"\(\.\.\.\)|\(…\)|\n|\|", passage):
        part = alnum(re.sub(r"^\s*\d[:.]\d+(?:\.\d+)*\s+", "", part))
        if len(part) >= 25 and part in text:
            return True
    return False


def problems(statements, record, coverage):
    """What breaks the rule of the list. Each line needs a person."""
    found = []
    numbers = [s.id for s in statements]
    expected = ["std-%04d" % n for n in range(1, len(statements) + 1)]
    if numbers != expected:
        found.append("the identifiers are not std-0001 to std-%04d without a gap" % len(numbers))
    places = collections.Counter((s.clause, s.ordinal) for s in statements)
    known_sections = {code for code, _ in SECTIONS}
    for s in statements:
        for field in ("part", "section", "clause", "page", "ordinal", "kind", "text"):
            if getattr(s, field) is None:
                found.append("%s: it needs one %s" % (s.id, field))
        if s.kind is not None and s.kind not in KINDS:
            found.append("%s: the kind %r is not one of the four kinds" % (s.id, s.kind))
        if s.section is not None and s.section not in known_sections:
            found.append("%s: the section %r is outside the scope" % (s.id, s.section))
        if places[(s.clause, s.ordinal)] > 1:
            found.append("%s: another statement has the position %s in clause %s"
                         % (s.id, s.ordinal, s.clause))
        if s.modal is not None:
            if s.modal not in MODAL_VERBS:
                found.append("%s: %r is not a modal verb of the list" % (s.id, s.modal))
            elif s.kind not in ("requirement", "permission"):
                found.append("%s: a modal verb is for a requirement or a permission" % s.id)
            elif not re.search(r"\b" + s.modal.replace("need to", r"needs? to") + r"\b",
                               (s.text or "").lower()):
                found.append("%s: the text does not hold the modal verb %r" % (s.id, s.modal))
        for passage in s.passages:
            if passage not in record.passages:
                found.append("%s: gsndesign:quotedIn names %s, which is no passage of the "
                             "record" % (s.id, passage))
            elif s.text and not quotes(record.passages[passage], s.text):
                found.append("%s: the passage %s does not hold its text" % (s.id, passage))
        if s.override is not None:
            if s.override not in STATUS_LABEL:
                found.append("%s: the override %r is no coverage status" % (s.id, s.override))
            if not s.note:
                found.append("%s: the override needs a skos:note that says why" % s.id)
            if s.kind == "informative":
                found.append("%s: an informative statement has no status to override" % s.id)
    quoted = {p for s in statements for p in s.passages}
    for passage in sorted(record.passages):
        reason = coverage.value(DESIGN[passage], SKOS.scopeNote)
        if passage not in quoted and reason is None:
            found.append("%s: the passage quotes no statement and has no skos:scopeNote in "
                         "the coverage file" % passage)
        if passage in quoted and reason is not None:
            found.append("%s: the passage quotes a statement, and the coverage file says "
                         "that it is outside the scope" % passage)
    return found


def decisions_of(statement, record):
    return [d for passage in statement.passages for d in record.users.get(passage, [])]


def status_of(statement, record):
    """(status, derived status) of a normative statement."""
    decisions = decisions_of(statement, record)
    if not decisions:
        derived = NO_DECISION
    elif all(record.formalism(d) == "NoFormalism" for d in decisions):
        derived = NOT_REPRESENTED
    else:
        derived = REPRESENTED
    return statement.override or derived, derived


def forms_of(statement, record):
    """The forms of a represented statement. 'annotation only' excludes the other three."""
    forms = {record.form(d) for d in decisions_of(statement, record)} - {None}
    if forms == {"annotation"}:
        return {"annotation only"}
    return forms - {"annotation"}


def measure(statements, record):
    """Every number of the report, by name. doc_counts.py reads this too."""
    normative = [s for s in statements if s.kind in NORMATIVE]
    status = {s.id: status_of(s, record)[0] for s in normative}
    rows = collections.OrderedDict()
    for code, label in SECTIONS:
        rows[label] = [s for s in normative if s.section == code]
    rows["Part 1"] = [s for s in normative if s.part == "part-1"]
    rows["All"] = normative

    def tally(group):
        counted = collections.Counter(status[s.id] for s in group)
        forms = collections.Counter(
            form for s in group if status[s.id] == REPRESENTED for form in forms_of(s, record))
        return {"normative": len(group), "represented": counted[REPRESENTED],
                "not_represented": counted[NOT_REPRESENTED],
                "no_decision": counted[NO_DECISION],
                "decided": counted[REPRESENTED] + counted[NOT_REPRESENTED],
                "forms": {form: forms[form] for form in FORMS}}

    sections = collections.OrderedDict((label, tally(group)) for label, group in rows.items())
    for label, _ in list(sections.items()):
        code = dict((lab, c) for c, lab in SECTIONS).get(label)
        every = [s for s in statements
                 if (s.section == code if code else
                     (s.part == "part-1" if label == "Part 1" else True))]
        sections[label]["statements"] = len(every)
    kinds = collections.OrderedDict()
    for kind in KINDS:
        group = [s for s in statements if s.kind == kind]
        kinds[kind] = tally(group) if kind in NORMATIVE else {"normative": 0}
        kinds[kind]["statements"] = len(group)
    modal = collections.Counter(s.modal or "(none)" for s in normative
                                if s.kind in ("requirement", "permission"))

    # faithfulness: one live decision that produced a statement record
    graph = record.graph
    groups = collections.OrderedDict(
        (name, collections.Counter()) for name in (
            "OWL axioms", "SWRL rules", "OWL axioms and SWRL rules", "OWL annotations",
            "OWL and SWRL, with the annotations", "SHACL shapes"))
    interpretation = collections.defaultdict(list)       # rationale -> decisions
    own_definitions, flag_rules = collections.Counter(), collections.Counter()
    outside = collections.Counter()
    for decision in sorted(record.live, key=str):
        formalism = record.formalism(decision)
        produced = graph.value(decision, PROV.generated)
        if formalism in ("SPARQL", "NoFormalism") or produced is None:
            outside[formalism] += 1
            continue
        if any(local(u) in record.passages for u in graph.objects(decision, PROV.used)):
            group = "cites"
        elif (decision, DESIGN.noSourceRecorded, Literal(True)) in graph:
            group = "interpretation"
        else:
            group = "not examined"
        form = record.form(decision)
        both, every = "OWL axioms and SWRL rules", "OWL and SWRL, with the annotations"
        names = {"axiom": ["OWL axioms", both, every],
                 "annotation": ["OWL annotations", every],
                 "rule": ["SWRL rules", both, every],
                 "shape": ["SHACL shapes"]}[form]
        for name in names:
            groups[name][group] += 1
        text = str(graph.value(produced, DESIGN.statementText))
        if form in ("axiom", "rule") and group == "interpretation":
            rationale = graph.value(decision, DESIGN.hasRationale)
            interpretation[local(rationale) if rationale else "(no rationale)"].append(decision)
        if record.key(decision).split("|")[1:2] == ["definition"] and "[OntoGSN]" in text:
            own_definitions[group] += 1
        if form == "rule":
            head = text.split("->")[-1]
            if re.search(r"\b(true|valid)\(", head):
                flag_rules[group] += 1
    families = []
    for rationale, decisions in interpretation.items():
        terms = sorted({record.key(d).split("|")[0] if record.form(d) == "axiom"
                        else str(graph.value(graph.value(d, PROV.generated), DESIGN.ruleName))
                        for d in decisions})
        why = graph.value(DESIGN[rationale], DESIGN.rationaleText)
        first = re.split(r"(?<=[.!?])\s", str(why))[0] if why else ""
        families.append((len(decisions), rationale, terms, first))
    families.sort(key=lambda f: (-f[0], f[1]))
    citing = sum(1 for d in record.live
                 if any(local(u) in record.passages for u in graph.objects(d, PROV.used)))
    return {
        "statements": len(statements), "normative": len(normative),
        "sections": sections, "kinds": kinds, "modal": modal,
        "overrides": [s for s in normative if s.override],
        "doubts": [s for s in statements if s.doubt],
        "no_decision": [s for s in normative if status[s.id] == NO_DECISION],
        "faithfulness": groups, "outside": outside, "families": families,
        "own_definitions": own_definitions, "flag_rules": flag_rules,
        "decisions_citing": citing, "live": len(record.live),
        "passages": len(record.passages),
        "passages_quoting": len({p for s in statements for p in s.passages}),
    }


def share(part, whole):
    return "%.1f %%" % (100.0 * part / whole) if whole else "-"


def table(header, rows, text_columns=1):
    """A Markdown table, as the lines of a README. The first columns hold text, and the
    other columns hold numbers."""
    lines = ["| " + " | ".join(header) + " |",
             "|" + " :--- |" * text_columns + " ---: |" * (len(header) - text_columns)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return lines


def completeness_table(found):
    rows = []
    for label, row in found["sections"].items():
        rows.append((label, row["normative"], row["represented"], row["not_represented"],
                     row["no_decision"], share(row["represented"], row["normative"]),
                     share(row["decided"], row["normative"])))
    return table(("Section", "Normative statements", "Represented",
                  "Deliberately not represented", "No decision", "Represented, share",
                  "Decided, share"), rows)


def forms_table(found):
    rows = [(label, row["represented"]) + tuple(row["forms"][form] for form in FORMS)
            for label, row in found["sections"].items()]
    return table(("Section", "Represented", "As an axiom", "As a rule", "As a shape",
                  "As an annotation only"), rows)


def kinds_table(found):
    rows = []
    for kind, row in found["kinds"].items():
        if kind in NORMATIVE:
            rows.append((kind, row["statements"], row["represented"], row["not_represented"],
                         row["no_decision"], share(row["represented"], row["normative"]),
                         share(row["decided"], row["normative"])))
        else:
            rows.append((kind, row["statements"], "-", "-", "-", "-", "-"))
    return table(("Kind", "Statements", "Represented", "Deliberately not represented",
                  "No decision", "Represented, share", "Decided, share"), rows)


def faithfulness_table(found):
    rows = []
    for name, group in found["faithfulness"].items():
        total = sum(group.values())
        rows.append((name, total, group["cites"], group["interpretation"],
                     group["not examined"], share(group["cites"], total)))
    return table(("Decisions that produced", "Decisions", "Cite a passage",
                  "No passage: interpretation", "Not examined", "Cite a passage, share"), rows)


def report(found):
    """The report as text. This is also the baseline."""
    out = ["Coverage of the GSN Community Standard v3: Part 0, Part 1 and the Glossary",
           "",
           "%d statements, %d normative and %d informative"
           % (found["statements"], found["normative"],
              found["statements"] - found["normative"]),
           "%d of the %d passages of the record quote a statement of the scope"
           % (found["passages_quoting"], found["passages"]),
           "",
           "Completeness: the status of the normative statements, by section", ""]
    out += completeness_table(found)
    out += ["", "The forms of the represented statements. A statement with several forms "
                "counts in each.", ""]
    out += forms_table(found)
    out += ["", "The statements by kind", ""]
    out += kinds_table(found)
    out += ["", "The modal verbs of the requirements and the permissions", ""]
    out += table(("Modal verb", "Statements"),
                 sorted(found["modal"].items(), key=lambda item: (-item[1], item[0])))
    out += ["", "Faithfulness: the live decisions that produced a statement record", ""]
    out += faithfulness_table(found)
    out += ["", "Outside this measure: %s"
            % ", ".join("%d %s" % (count, name)
                        for name, count in sorted(found["outside"].items())),
            "%d of the %d live decisions cite a passage"
            % (found["decisions_citing"], found["live"]),
            "",
            "The axioms and rules with no passage, by rationale", ""]
    out += table(("Rationale", "About", "Decisions"),
                 [(rationale, ", ".join(terms), count)
                  for count, rationale, terms, _ in found["families"]], text_columns=2)
    own, flags = found["own_definitions"], found["flag_rules"]
    out += ["",
            "Definitions with the prefix [OntoGSN]: %d, of which %d cite a passage"
            % (sum(own.values()), own["cites"]),
            "Rules whose head writes gsn:true or gsn:valid: %d, of which %d cite a passage"
            % (sum(flags.values()), flags["cites"]),
            "",
            "%d statements have a status that a person set, and %d have a kind in doubt"
            % (len(found["overrides"]), len(found["doubts"]))]
    return "\n".join(out) + "\n"


def details(found, record):
    out = ["", "Normative statements with no decision", ""]
    for s in found["no_decision"]:
        out.append("  %s  %-22s p. %-3s %-11s %s" % (s.id, s.clause, s.page, s.kind, s.text))
    out += ["", "Statements with a status that a person set", ""]
    for s in found["overrides"]:
        out.append("  %s  %s, derived: %s. %s"
                   % (s.id, STATUS_LABEL[s.override], STATUS_LABEL[status_of(s, record)[1]],
                      s.note))
    out += ["", "Statements with a kind in doubt", ""]
    for s in found["doubts"]:
        out.append("  %s  %-11s %s" % (s.id, s.kind, s.doubt))
    out += ["", "The axioms and rules with no passage: the first sentence of each rationale",
            ""]
    for count, rationale, _, first in found["families"]:
        out.append("  %3d  %s  %s" % (count, rationale, first))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------------------
# --source: the list against a copy of the standard
# ---------------------------------------------------------------------------------------

RUNNING_HEAD = re.compile(r"^\s*(GSN Community Standard\. Version 3\. May 2021"
                          r"|SCSC Assurance Case Working Group|\d{1,3})\s*$")


def read_source(path):
    """(text, the page of each character or None)."""
    if not path.lower().endswith(".pdf"):
        with io.open(path, encoding="utf-8") as handle:
            return handle.read(), None
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            sys.exit("a PDF needs PyMuPDF: pip install pymupdf")
    text, pages = [], []
    for number, page in enumerate(pymupdf.open(path), start=1):
        lines = page.get_text("text").split("\n")
        head = 0
        # the running head and the page number are the first lines of a page
        while head < min(len(lines), 6) and (RUNNING_HEAD.match(lines[head])
                                             or not lines[head].strip()):
            head += 1
        body = "\n".join(lines[head:]) + "\n"
        text.append(body)
        pages += [number] * len(body)
    return "".join(text), pages


def compare_with_source(statements, path):
    text, pages = read_source(path)
    index = [i for i, ch in enumerate(text) if ch.isalnum()]
    stream = "".join(text[i].lower() for i in index)
    missing, wrong_page, spans, cursor = [], [], [], 0
    for s in statements:
        wanted = alnum(s.text)
        at = stream.find(wanted) if s.footnote else stream.find(wanted, cursor)
        length = len(wanted)
        if at < 0:
            # the copy can hold a footnote mark inside the sentence, and the list leaves it out
            for cut in range(1, len(wanted)):
                marked = re.compile(re.escape(wanted[:cut]) + r"\d{1,2}" + re.escape(wanted[cut:]))
                match = marked.search(stream, cursor)
                if match:
                    at, length = match.start(), match.end() - match.start()
                    break
        if at < 0:
            missing.append(s)
            continue
        spans.append((at, at + length, s))
        if not s.footnote:
            cursor = at + length
        if pages is not None and str(pages[index[at]]) != s.page:
            wrong_page.append((s, pages[index[at]]))
    print("%d of %d statements are in %s, in the order of the list"
          % (len(spans), len(statements), os.path.basename(path)))
    for s in missing:
        print("  NOT FOUND  %s  %s  %s" % (s.id, s.clause, s.text[:90]))
    for s, page in wrong_page:
        print("  PAGE  %s states page %s, and the text starts on page %s" % (s.id, s.page, page))
    # the text of the scope between two statements that follow each other
    spans.sort(key=lambda span: span[0])
    rest = []
    for (_, end, before), (start, _, after) in zip(spans, spans[1:]):
        if start <= end or before.part != after.part or \
                before.clause.startswith("Glossary") != after.clause.startswith("Glossary"):
            continue                      # Part 2 is between Part 1 and the Glossary
        gap = re.sub(r"\s+", " ", text[index[end - 1] + 1:index[start]]).strip(" .,:;)]’”'\"")
        if len(alnum(gap)) >= 20:
            rest.append((before.id, gap))
    print("\n%d pieces of text between two statements have 20 letters or more. They are "
          "headings, captions, the labels of figures and tables, or text that the list "
          "does not hold:" % len(rest))
    for after, gap in rest:
        print("  after %s: %s" % (after, gap if len(gap) <= 200 else gap[:197] + "..."))
    return 1 if missing or wrong_page else 0


def load():
    record = Record(Graph().parse(path_of(RECORD)))
    coverage = Graph().parse(path_of(COVERAGE))
    return load_statements(coverage), record, coverage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if the report differs from the baseline")
    ap.add_argument("--write-baseline", action="store_true",
                    help="record the current report as the baseline")
    ap.add_argument("--source", metavar="FILE",
                    help="a copy of the standard as PDF, text or Markdown")
    ap.add_argument("-v", "--verbose", action="store_true",
                    help="also list the statements to look at")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    statements, record, coverage = load()
    broken = problems(statements, record, coverage)
    for line in broken:
        print("PROBLEM: " + line)
    if broken:
        sys.exit("%d problem(s) in %s - nothing was measured" % (len(broken), COVERAGE))
    if args.source:
        sys.exit(compare_with_source(statements, args.source))

    found = measure(statements, record)
    text = report(found)
    if args.write_baseline:
        with io.open(path_of(BASELINE), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print("wrote " + BASELINE)
        return
    if args.check:
        baseline = ""
        if os.path.exists(path_of(BASELINE)):
            with io.open(path_of(BASELINE), encoding="utf-8") as handle:
                baseline = handle.read().replace("\r\n", "\n")
        if baseline != text:
            import difflib
            for line in difflib.unified_diff(baseline.splitlines(), text.splitlines(),
                                             "baseline", "now", lineterm="", n=1):
                print(line)
            sys.exit("the coverage differs from " + BASELINE + ". If the change is "
                     "intended, run coverage_check.py --write-baseline")
        rows = found["sections"]["All"]
        print("the coverage agrees with the baseline: %d normative statements, %d "
              "represented, %d deliberately not represented, %d with no decision"
              % (rows["normative"], rows["represented"], rows["not_represented"],
                 rows["no_decision"]))
        return
    print(text, end="")
    if args.verbose:
        print(details(found, record), end="")


if __name__ == "__main__":
    main()
