# -*- coding: utf-8 -*-
"""Generate the human-readable design documentation from the design record.

    python development/dev_tools/prov_to_workbook.py            # write development/design/Design Documentation.xlsx
    python development/dev_tools/prov_to_workbook.py --check    # exit 1 if the workbook differs from the record
    python development/dev_tools/prov_to_workbook.py --force    # write the workbook also if no cell differs

The design-record Turtle is the source of truth; this workbook is a view of it, for people
who would rather read a spreadsheet than a graph. Nothing reads it back.

The script compares the cells of the workbook with the three records. It does not compare
the bytes or the time of the file, because each save writes a new time into the file. So
without --force it writes the workbook only if a cell differs.
"""
import argparse
import collections
import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rdflib import Graph, Namespace, RDF
from rdflib.namespace import SKOS

import coverage_check
import workbook_io

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROV_DIR = os.path.join(REPO, "development", "design")
TBOX = os.path.join(PROV_DIR, "ontogsn-design.ttl")
DATA = os.path.join(PROV_DIR, "ontogsn-design-data.ttl")
OUT = os.path.join(PROV_DIR, "Design Documentation.xlsx")

# Three records, three vocabularies. They share the gsndesign: backbone and are read into one
# graph each rather than one graph together, because each numbers its decisions from dd-0001
# and merging them would collide. The label goes into the sheet's first column, so a reader
# filtering on it sees one vocabulary at a time.
RECORDS = [
    ("OntoGSN-Main", DATA),
    ("OntoGSN-Augmentation", os.path.join(PROV_DIR, "ontogsn-augmentation-design.ttl")),
    ("OntoGSN-Alignments", os.path.join(PROV_DIR, "ontogsn-align-design.ttl")),
]

P = Namespace("https://w3id.org/OntoGSN/design#")
PROV = Namespace("http://www.w3.org/ns/prov#")

SRC = "Item in source"
PG = "Page(s) / locator"
RSN = "Reason(s) for in-/exclusion"
NL = "Item in Natural Language"
TTL = "Item in OntoGSN TTL"
NONE = "(none)"


def load(data=DATA):
    """The vocabulary and one record, in one graph - the concept labels live in the
    vocabulary, and rdflib does not follow owl:imports."""
    graph = Graph()
    graph.parse(TBOX, format="turtle")
    graph.parse(data, format="turtle")
    return graph


def locator(graph, passage):
    """Where the passage is. The core record cites the standard and gives a page; the
    augmentation and the alignment cite specifications, rules and a process model, and each
    declares its own locator property in its own namespace. Matched on the local name so
    this does not have to know either of them."""
    page = text(graph, passage, P.pageRef)
    if page:
        return page
    for predicate, value in graph.predicate_objects(passage):
        if str(predicate).rsplit("#", 1)[-1] == "locator":
            return str(value)
    return ""


@functools.lru_cache(maxsize=None)
def coverage_inputs():
    """The statements of the standard, by passage, and the core record."""
    statements, record, _ = coverage_check.load()
    return coverage_check.statements_by_passage(statements), record


def quoted(graph, passage):
    """The words of the passage. The record of the Augmentation holds them in
    gsndesign:quotedText. The core record holds them there only where they are not the sum
    of the statements that quote the passage; otherwise coverage_check.passage_text() builds
    them from the list of the statements. The record of the alignment declares passageText
    in its own namespace, so that one is matched on the local name, as the locator is."""
    words = text(graph, passage, P.quotedText)
    if words:
        return words
    if (passage, RDF.type, P.SourcePassage) in graph and str(passage).startswith(str(P)):
        quoting, record = coverage_inputs()
        name = str(passage).rsplit("#", 1)[-1]
        if quoting.get(name):
            return coverage_check.passage_text(name, record, quoting)
    for predicate, value in graph.predicate_objects(passage):
        if str(predicate).rsplit("#", 1)[-1] == "passageText":
            return str(value)
    return ""


def text(graph, subject, predicate):
    value = graph.value(subject, predicate)
    return "" if value is None else str(value)


def label(graph, node):
    return "" if node is None else str(graph.value(node, SKOS.prefLabel) or "")


def rows_from(graph, which="OntoGSN-Main"):
    """-> (live rows, archived rows), each a dict keyed by workbook column."""
    live, archived = [], []
    # a retired decision is typed only as the subclass, and this graph is not reasoned over
    decisions = (set(graph.subjects(RDF.type, P.DesignDecision)) |
                 set(graph.subjects(RDF.type, P.RetiredDecision)))
    for decision in decisions:
        retired = (decision, RDF.type, P.RetiredDecision) in graph
        passage = graph.value(decision, PROV.used)
        rationale = graph.value(decision, P.hasRationale)
        statement = graph.value(decision, PROV.generated)

        no_source = graph.value(decision, P.noSourceRecorded)
        no_reason = graph.value(decision, P.noRationaleRecorded)

        row = {
            "graph": which,
            "uid": str(decision).rsplit("#dd-", 1)[-1],
            "row_key": text(graph, decision, P.positionKey),
            "part": label(graph, graph.value(decision, P.part)),
            "section": label(graph, graph.value(decision, P.section)),
            "language": label(graph, graph.value(decision, P.formalism)),
            SRC: NONE if no_source else quoted(graph, passage),
            PG: NONE if no_source else locator(graph, passage),
            NL: text(graph, decision, P.naturalLanguage),
            RSN: NONE if no_reason else text(graph, rationale, P.rationaleText),
            TTL: text(graph, statement, P.statementText),
            "nl_checksum": text(graph, decision, P.nlWrittenFor),
        }
        row["uid"] = "dd-" + row["uid"]
        if retired:
            row["archived_because"] = text(graph, decision, P.retirementReason)
            archived.append(row)
        else:
            live.append(row)

    # the sheets read in the standard's order, which is what the position key encodes.
    # The augmentation and the alignment have no position key - neither is organised by
    # a passage of the standard - so those rows fall back to the decision number.
    live.sort(key=lambda r: (r["row_key"] or r["uid"]))
    archived.sort(key=lambda r: (r["row_key"] or r["uid"]))
    return live, archived


def stale_rows(path, live, archived):
    """For each sheet, the number of rows that only the workbook file has or only the
    records give. A row that moved counts once, if the rows are the same and their order
    is not. None if the file does not exist."""
    if not os.path.exists(path):
        return None
    expected, found = workbook_io.cells(live, archived), workbook_io.read_cells(path)
    differences = {}
    for sheet in sorted(set(expected) | set(found)):
        ours = collections.Counter(map(tuple, expected.get(sheet, [])))
        theirs = collections.Counter(map(tuple, found.get(sheet, [])))
        changed = sum(((ours - theirs) + (theirs - ours)).values())
        in_order = expected.get(sheet, []) == found.get(sheet, [])
        differences[sheet] = changed or (0 if in_order else 1)
    return differences


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--check", action="store_true",
                    help="write nothing, and exit 1 if the workbook differs from the record")
    ap.add_argument("--force", action="store_true",
                    help="write the workbook also if no cell differs, for a change of the layout")
    args = ap.parse_args()

    live, archived = [], []
    for which, path in RECORDS:
        if not os.path.exists(path):
            print(f"  {which:22} missing, skipped ({os.path.relpath(path, REPO)})")
            continue
        rows, retired = rows_from(load(path), which)
        live += rows
        archived += retired
        print(f"  {which:22} {len(rows):4} live + {len(retired):3} retired")
    print(f"{len(live)} live + {len(archived)} retired decisions")

    differences = stale_rows(args.out, live, archived)
    name = os.path.relpath(args.out, REPO) if args.out.startswith(REPO) else args.out
    if differences is None:
        print(f"{name} does not exist")
    else:
        for sheet, rows in differences.items():
            if rows:
                print(f"  sheet '{sheet}': {rows} row(s) differ from the record")
        if not any(differences.values()):
            print(f"{name} shows what the record holds")
            if not args.force:
                return
    if args.check:
        print("The workbook is not current. To build it again, run:\n"
              "    python development/dev_tools/prov_to_workbook.py", file=sys.stderr)
        # the code that check_all.py reads as: a stale file, and no other finding
        sys.exit(3)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    workbook_io.write(args.out, live, archived)
    print(f"wrote {args.out} ({os.path.getsize(args.out):,} bytes)")


if __name__ == "__main__":
    main()
