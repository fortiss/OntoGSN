# -*- coding: utf-8 -*-
"""Start a stored query or a rule: its file, and its row in the registry.

    python development/dev_tools/new_query.py RQ-GSN-goal_owner --text "Which person owns each goal?"
    python development/dev_tools/new_query.py WQ-AUG-create_issue --text "Open an issue on an element"
    python development/dev_tools/new_query.py --rule "Context Inheritance"
    python development/dev_tools/new_query.py --rule "Shape Mechanism Reads" --scope AUG --derivation
    python development/dev_tools/new_query.py RQ-GSN-goal_owner --text "..." --dry-run

The section "The ID of a query or a rule" of development/dev_tools/README.md gives the standard.
This script does steps 3 to 5 of its procedure. It refuses an ID that breaks the standard, an ID
that a row names in 'replaces', and a rule whose name is on no SWRL rule of the source file.

The file that it writes is a start. An engine accepts it, and it finds nothing: its WHERE block
ends with FILTER(false). For a file of OntoGSN-Main, query_check.py therefore fails until a
person writes the body.
"""
import argparse
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry  # noqa: E402

# scope -> (folder of a read or a write, folder of a rule, folder of a derivation, source file)
PLACES = {
    "GSN": ("ontology/queries", "ontology/queries/rules", None, "ontology/ontogsn-main.ttl"),
    "AUG": ("augmentation/queries", "augmentation/queries/rules",
            "augmentation/queries/derivations", "augmentation/ontogsn-augmentation.ttl"),
}
SLUG_WORDS = 5
ORDER_STEP = 10

PREFIXES = {
    "GSN": ("PREFIX gsn:    <https://w3id.org/OntoGSN/ontology#>\n"
            "PREFIX schema: <http://schema.org/>\n"),
    "AUG": ("PREFIX gsn:    <https://w3id.org/OntoGSN/ontology#>\n"
            "PREFIX gsnaug: <https://w3id.org/OntoGSN/augmentation#>\n"
            "PREFIX schema: <http://schema.org/>\n"),
}
# The pattern of the start. A file of the scope AUG must name a gsnaug: term.
PATTERN = {
    "GSN": "  ?element a gsn:Goal ;\n           schema:identifier ?elementId .\n",
    "AUG": "  ?element a gsnaug:Mechanism ;\n           schema:identifier ?elementId .\n",
}
FORMS = {
    "read": "SELECT ?elementId\nWHERE {{\n{pattern}  FILTER(false)\n}}\nORDER BY ?elementId\n",
    "insert": ("INSERT {{\n  ?element gsn:statement ?statement .\n}}\nWHERE {{\n"
               "  VALUES ?statement {{ \"A statement.\" }}\n{pattern}  FILTER(false)\n}}\n"),
    "delete": ("DELETE {{\n  ?element gsn:statement ?statement .\n}}\nWHERE {{\n"
               "{pattern}  ?element gsn:statement ?statement .\n  FILTER(false)\n}}\n"),
    "change": ("DELETE {{\n  ?element gsn:statement ?old .\n}}\nINSERT {{\n"
               "  ?element gsn:statement ?statement .\n}}\nWHERE {{\n"
               "  VALUES ?statement {{ \"A statement.\" }}\n{pattern}"
               "  ?element gsn:statement ?old .\n  FILTER(false)\n}}\n"),
}
# the first word of the slug of a write -> the form and the 'expect' of the file
WRITES = {"create": "insert", "update": "change", "delete": "delete"}


def rule_names(scope):
    """The rdfs:label of each SWRL rule in the source file of the scope."""
    from rdflib import Graph, Namespace
    from rdflib.namespace import RDF, RDFS

    swrl = Namespace("http://www.w3.org/2003/11/swrl#")
    graph = Graph()
    graph.parse(os.path.join(registry.REPO, PLACES[scope][3]), format="turtle")
    return {str(label) for rule in graph.subjects(RDF.type, swrl.Imp)
            for label in graph.objects(rule, RDFS.label)}


def folder_of(kind, scope, derivation):
    reads, rules, derivations, _ = PLACES[scope]
    if kind != "RL":
        return reads
    return derivations if derivation else rules


def next_order(rows, folder):
    """The order of a new rule: one step after the last rule of the folder."""
    orders = [int(row["order"]) for row in rows
              if row["file"].startswith(folder + "/") and row["order"].isdigit()]
    return max(orders, default=0) + ORDER_STEP


def refusals(kind, scope, slug, identifier, name, derivation):
    """Each reason why the ID or the rule cannot start."""
    found = []
    rows = registry.load()
    if not registry.parse(identifier):
        return [f"'{identifier}' is not an ID of the form KIND-SCOPE-slug"]
    if any(row["id"] == identifier for row in rows):
        found.append(f"{identifier} is already an ID")
    for row in rows:
        if identifier in row["replaces"].split():
            found.append(f"{row['id']} replaces {identifier}, so that ID is never used again")
    if kind == "WQ" and slug.split("_", 1)[0] not in WRITES:
        found.append(f"the slug of a write starts with {', '.join(WRITES)}")
    if derivation and (kind != "RL" or PLACES[scope][2] is None):
        found.append("only a rule of the scope AUG can be a derivation")
    if kind == "RL" and not derivation and name not in rule_names(scope):
        found.append(f"no SWRL rule in {PLACES[scope][3]} has the rdfs:label '{name}'. "
                     "Add the rule to that file first")
    return found


def start_text(kind, scope, slug, name, derivation):
    """The text of the new file: its header lines, its prefixes and a body that finds nothing."""
    if kind == "RQ":
        form, expect = "read", "rows"
    elif kind == "WQ":
        form = expect = WRITES[slug.split("_", 1)[0]]
    else:
        form = expect = "insert"
    header = []
    if kind == "RL":
        header.append(f"# name:      {name}")
    if scope == "GSN":
        header.append(f"# expect:    {expect}" if kind == "RL" else f"# expect: {expect}")
    body = FORMS[form].format(pattern=PATTERN[scope])
    return ("\n".join(header) + "\n\n" if header else "") + PREFIXES[scope] + "\n" + body


def csv_line(row):
    """One row as a line of the registry. A field with a comma gets quotation marks."""
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerow([row[column] for column in registry.COLUMNS])
    return out.getvalue()


def insert_row(path, row):
    """Write the row into the registry, at its place in the order of the IDs. The other lines
    do not change."""
    full = os.path.join(registry.REPO, path)
    with open(full, encoding="utf-8", newline="") as handle:
        lines = handle.read().splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    place = len(lines)
    for number, line in enumerate(lines[1:], start=1):
        if line.split(",", 1)[0] > row["id"]:
            place = number
            break
    lines.insert(place, csv_line(row))
    with open(full, "w", encoding="utf-8", newline="") as handle:
        handle.writelines(lines)


def next_steps(kind, scope, file, derivation):
    folder = file.rsplit("/", 1)[0]
    steps = [f"Write the body of {file}. Its WHERE block ends with FILTER(false), so it finds nothing."]
    if kind == "RL" and scope == "GSN":
        steps.append("If the example case does not fire the rule, add one small case for it to "
                     "development/dev_tools/testdata/rule_cases.ttl.")
    elif kind == "RL":
        steps.append("development/dev_tools/augmentation_check.py states the number of the rules "
                     "and what they derive. Correct it."
                     if not derivation else
                     "development/dev_tools/augmentation_check.py states what the derivations "
                     "write. Correct it.")
    steps.append(f"Describe the {'rule' if kind == 'RL' else 'query'} in {folder}/README.md.")
    steps.append("Write the reason for a choice into the design record, and not into the file.")
    steps.append("Run: python development/dev_tools/check_all.py --verify")
    steps.append("Run: python development/dev_tools/doc_counts.py")
    return steps


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("id", nargs="?", help="the ID of a read or a write, for example RQ-GSN-goal_owner")
    ap.add_argument("--rule", metavar="NAME",
                    help="start a rule. NAME is the rdfs:label of its SWRL rule, or the name of a derivation")
    ap.add_argument("--scope", choices=sorted(PLACES), default="GSN", help="the scope of a rule (default GSN)")
    ap.add_argument("--derivation", action="store_true", help="the rule is a derivation, with no SWRL form")
    ap.add_argument("--text", help="the question of a read, or the operation of a write")
    ap.add_argument("--parameters", default="", help="the parameters in the VALUES block")
    ap.add_argument("--role", default="", help="the role that asks the question")
    ap.add_argument("--origin", choices=registry.ORIGINS, default="core")
    ap.add_argument("--group", default="", help="the family of a rule")
    ap.add_argument("--dry-run", action="store_true", help="print the file and the row, and write nothing")
    args = ap.parse_args()

    if bool(args.id) == bool(args.rule):
        ap.error("give the ID of a read or a write, or --rule NAME")
    if args.rule:
        kind, scope, name = "RL", args.scope, args.rule.strip()
        slug = registry.slug(name)
        identifier, text = f"RL-{scope}-{slug}", name
    else:
        identifier, name = args.id, None
        parts = registry.parse(identifier)
        if not parts:
            sys.exit(f"'{identifier}' is not an ID of the form KIND-SCOPE-slug")
        kind, scope, slug = parts
        if kind == "RL":
            sys.exit("the ID of a rule comes from its name. Use --rule NAME")
        if not args.text:
            ap.error("a read needs its question and a write needs its operation: --text")
        text = args.text.strip()

    found = refusals(kind, scope, slug, identifier, name, args.derivation)
    if found:
        sys.exit("\n".join(found))

    folder = folder_of(kind, scope, args.derivation)
    file = f"{folder}/{identifier}.rq"
    path, _ = registry.REGISTRIES[scope]
    rows = registry.read(path)[1]
    row = {"id": identifier, "file": file, "text": text, "parameters": args.parameters,
           "role": args.role, "origin": args.origin, "group": args.group,
           "order": str(next_order(rows, folder)) if kind == "RL" else "", "replaces": ""}
    content = start_text(kind, scope, slug, name, args.derivation)

    if kind != "RL" and len(slug.split("_")) > SLUG_WORDS:
        print(f"note: the slug has more than {SLUG_WORDS} words")
    if args.dry_run:
        print(f"--- {file}\n{content}")
        print(f"--- {path}\n{csv_line(row)}")
        return
    full = os.path.join(registry.REPO, *file.split("/"))
    if os.path.exists(full):
        sys.exit(f"{file} exists")
    with open(full, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    insert_row(path, row)
    print(f"wrote {file}\nadded a row to {path}")

    problems = registry.problems()
    if problems:
        print("\nregistry.py reports:")
        for line in problems:
            print("  " + line)
    print("\nNext:")
    for number, step in enumerate(next_steps(kind, scope, file, args.derivation), start=1):
        print(f"  {number}. {step}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
