# -*- coding: utf-8 -*-
"""Write the counts that the documents state, from the files that they count.

    python development/dev_tools/doc_counts.py            # rewrite the stale numbers
    python development/dev_tools/doc_counts.py --check    # exit 1 if a number is stale
    python development/dev_tools/doc_counts.py --no-cache # count each part again

Several READMEs and website pages state a count: the decisions of the design record, the
statements of the standard that the record covers, the stored queries, the classes of the
augmentation, the pitfalls of the last OOPS! report. A
person wrote those numbers, so they went stale. This script counts in the source of each
number and compares. Without --check, it replaces a stale number in place and changes
nothing else.

Each count has one definition and one name, in counts().

A Markdown file names its counts with a marker on a line of its own:

    [count]: <> (queries)

    `ontology/queries/` holds 43 CRUD SPARQL queries ...

Markdown reads the marker as a link definition that nothing uses, so GitHub shows nothing.
The marker applies to the next block: a paragraph, a heading, a table or a fenced code
block. The names bind to the whole numbers of that block, in order. A `_` skips a number:

    [count]: <> (_ _ ontology_classes)

    ARGO has 16 classes and 22 object properties. OntoGSN-Main has 20 classes.

A whole number is a run of digits that is not part of a version, a date, an identifier or
a file name, so `1.3.1`, `2026-11-12`, `S17` and `v001` are not counted. A block with fewer
numbers than its marker names is an error. Keep a blank line before and after the marker.
A marker inside a fenced code block is an example, as the one above, and the script skips it.

A second marker names a whole table that this script writes:

    [table]: <> (core_rule_twins)

    | Rule | Name | ...

The script replaces the block after the marker with the table of that name, from tables().

A Turtle header cannot hold a marker. For it, TEXTS holds the file, a regular expression
with one group per value, and the name of the count for each group. A pattern that matches
nothing is an error. The output block of the Tutorial is in TEXTS too: tutorial_counts() runs
ontology/example/run_rules.py over the case of the page, and the block states what the run
printed. A number that the text writes with a thousands separator keeps it.

A page of the website states no number. Jekyll renders the pages, and a page names a count
as a variable:

    The folder has {{ site.data.counts.queries }} stored SPARQL queries.

This script writes each count of counts() into docs/_data/counts.json, the data file that
Jekyll reads for these variables. A variable that names no count is an error.

The Releases page of the website has two tables that this script keeps current. The table
of the components has one row for each entry of CHANGELOG.md: the script writes the date,
the part, the version and the link from the heading of the entry, and a person writes the
cells "Breaking" and "Summary". The table of the framework has a row for the version of the
framework in the version graph, with the version of each component. An entry with no
summary is an error, so a release cannot leave the page behind.

The number of SWRL rules and the version fields are not here. release_check.py compares
those, and it writes nothing, because a version is a decision and not a count.
"""
import argparse
import functools
import glob
import hashlib
import importlib.metadata
import io
import json
import os
import re
import subprocess
import sys
import tempfile

from rdflib import OWL, RDF, RDFS, SKOS, Graph, Namespace, URIRef

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import coverage_check  # noqa: E402
import registry  # noqa: E402
import release_check  # noqa: E402

REPO =os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DESIGN = Namespace("https://w3id.org/OntoGSN/design#")
SH = Namespace("http://www.w3.org/ns/shacl#")
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")

GSN = "https://w3id.org/OntoGSN/ontology#"
GSNAUG = "https://w3id.org/OntoGSN/augmentation#"
GSNALIGN = "https://w3id.org/OntoGSN/alignment#"

ONTOLOGY = "ontology/ontogsn-main.ttl"
QUERY_DIR = "ontology/queries"
# the folders of the SPARQL twins of the SWRL rules
CORE_RULES = "ontology/queries/rules/"
AUGMENTATION_RULES = "augmentation/queries/rules/"
VOCABULARY = "development/design/ontogsn-design.ttl"
RECORD = "development/design/ontogsn-design-data.ttl"
GENERATED = "development/design/ontogsn-design-inventory.ttl"
ALIGNMENT_RECORD = "development/design/ontogsn-align-design.ttl"
AUGMENTATION = "augmentation/ontogsn-augmentation.ttl"
AUGMENTATION_SHAPES = "augmentation/shapes/ontogsn-augmentation-shapes.ttl"
# the file that imports the alignments, and one file for each aligned model
ALIGNMENT = "alignments/ontogsn-align.ttl"
# the vendored copy of ARGO. Its terms have two namespace forms, with "/" and with "#",
# so the common start of both is the test
ARGO = "alignments/vendor/argo.ttl"
ARGO_NS = "http://www.github/argumentsontology"
ALIGNMENT_PARTS = {
    "argo": "alignments/ontogsn-align-argo.ttl",
    "aif": "alignments/ontogsn-align-aif.ttl",
    "amo": "alignments/ontogsn-align-amo.ttl",
    "sacm": "alignments/ontogsn-align-sacm.ttl",
}
# the SKOS properties that state a correspondence
MAPPING_PROPERTIES = (SKOS.exactMatch, SKOS.closeMatch, SKOS.broadMatch, SKOS.narrowMatch,
                      SKOS.relatedMatch)
OOPS_REPORT = "docs/evaluation/oops"
FOOPS_REPORT = "docs/evaluation/foops"
AUGMENTATION_OOPS_REPORT = "docs/evaluation/augmentation/oops"
AUGMENTATION_FOOPS_REPORT = "docs/evaluation/augmentation/foops"
PROFILE_BASELINE = "development/dev_tools/testdata/profile_baseline.txt"
REASONER_BASELINE = "development/dev_tools/testdata/reasoner_baseline.txt"

QUERY_README = "ontology/queries/README.md"

# The Releases page of the website, and the two tables that this script keeps current there.
# The page links each version to its entry in the CHANGELOG, and each version of the
# framework to its tag.
RELEASES_PAGE = "docs/_pages/releases.md"
CHANGELOG = "CHANGELOG.md"
CHANGELOG_LINK = "https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#"
TAG_LINK = "https://github.com/fortiss/OntoGSN/tree/ontogsn-"
# the components that have entries in the CHANGELOG, in the order of the page within one day
RELEASE_PARTS = ("Ontology", "SHACL shapes", "Augmentation", "Alignment", "Design record")
COMPONENT_HEADER = "| Date | Part | Version | Breaking | Summary |"
FRAMEWORK_HEADER = ("| OntoGSN | Date | OntoGSN-Main | SHACL shapes | Augmentation | Alignments "
                    "| Design record |")

# The Tutorial of the website, the script that its step 3 runs, and the line that the script
# prints at the end of a run. The case of the Tutorial is the first Turtle block of the page.
TUTORIAL = "docs/_pages/tutorial.md"
RUN_RULES = "ontology/example/run_rules.py"
TUTORIAL_CASE = r"^```turtle\r?\n(.*?)^```"
RUN_RESULT = (r"reached a fixpoint after (\d+) pass\(es\)\s+"
              r"(\d+) of (\d+) rules fired; ([\d,]+) -> ([\d,]+) triples")
RUN_COUNTS = ("tutorial_passes", "tutorial_rules_fired", "tutorial_rules",
              "tutorial_triples", "tutorial_triples_after")

# The website: the data file that this script writes, and a variable of a page that reads it.
WEBSITE = "docs"
WEBSITE_COUNTS = "docs/_data/counts.json"
VARIABLE = re.compile(r"site\.data\.counts\.(\w+)")
# folders of the website whose files are not pages of ours, or are a build of the pages
WEBSITE_SKIPPED_FOLDERS = {"_site", "assets", "node_modules", "playground", "vendor"}

# The marker of a count in a Markdown file, and a whole number in the block after it.
MARKER = re.compile(r"^\[count\]: <> \(([^)\r\n]*)\)[ \t]*\r?$", re.M)
TABLE = re.compile(r"^\[table\]: <> \(([^)\r\n]*)\)[ \t]*\r?$", re.M)
# a fenced code block, from its opening fence to its closing fence
FENCED = re.compile(r"^```[^\n]*\n.*?^```", re.M | re.S)
NUMBER = re.compile(r"(?<![\w.,~/#:\-\[{])\d+(?![\w\-\]]|[.,]\d)")
# folders whose Markdown files are not read: Jekyll renders the website
SKIPPED_FOLDERS = {".git", "docs", "vendor", "node_modules", "__pycache__"}

# (file, pattern with one group per value, the count for each group), for the files that
# cannot hold a marker
TEXTS = (
    (RECORD, r"Why each of the (\d+) axioms, rules and constraints", ("decisions",)),
    (TUTORIAL, RUN_RESULT, RUN_COUNTS),
)


def path_of(relative):
    return os.path.join(REPO, relative)


@functools.lru_cache(maxsize=None)
def load(relative):
    """The graph of one file. A run reads a file one time: no caller changes the graph."""
    graph = Graph()
    graph.parse(path_of(relative))
    return graph


def load_json(relative):
    with io.open(path_of(relative), encoding="utf-8") as handle:
        return json.load(handle)


def instances(graph, cls, namespace=None):
    """The named instances of a class, or only those in one namespace."""
    return {s for s in graph.subjects(RDF.type, cls)
            if isinstance(s, URIRef) and (namespace is None or str(s).startswith(namespace))}


def query_files():
    return sorted(os.path.basename(p)[:-3] for p in glob.glob(path_of(QUERY_DIR + "/*.rq")))


def design_counts():
    record = load(RECORD)
    # A retired decision has the class RetiredDecision only, so it is not counted here.
    decisions = instances(record, DESIGN.DesignDecision)
    # A decision to represent nothing has the formalism NoFormalism. This is narrower than
    # "has no prov:generated": a decision about an RDF annotation also generates no
    # statement record, but it does represent something.
    for_nothing = {d for d in decisions
                   if (d, DESIGN.formalism, DESIGN.NoFormalism) in record}

    generated = load(GENERATED)
    # every query that the record describes: the core ones and those of the augmentation
    queries = instances(generated, DESIGN.Query)
    resting = {q for q in queries if (q, DESIGN.restsOnStatement, None) in generated}
    on_nothing = queries - resting
    augmentation = {q for q in on_nothing
                    if str(generated.value(q, DESIGN.path)).startswith("augmentation/")}

    alignment = load(ALIGNMENT_RECORD)
    return {
        "decisions": len(decisions),
        "decisions_for_nothing": len(for_nothing),
        "passages": len(instances(record, DESIGN.SourcePassage)),
        "rationales": len(instances(record, DESIGN.Rationale)),
        "statements": len(instances(record, DESIGN.StatementRecord)),
        "recorded_queries": len(queries),
        "queries_resting": len(resting),
        "queries_resting_on_nothing": len(on_nothing),
        "augmentation_queries_resting_on_nothing": len(augmentation),
        "axioms_rested_on": len({o for q in queries
                                 for o in generated.objects(q, DESIGN.restsOnStatement)}),
        "alignment_decisions": len(instances(alignment, DESIGN.DesignDecision)),
        "alignment_passages": len(instances(alignment, DESIGN.CitedPassage)),
        "alignment_rationales": len(instances(alignment, DESIGN.Rationale)),
    }


@functools.lru_cache(maxsize=None)
def coverage_inputs():
    """The list of the statements of the standard and the design record, read one time."""
    return coverage_check.load()


@functools.lru_cache(maxsize=None)
def coverage():
    """What coverage_check.py measures: how the design record covers the standard."""
    statements, record, _ = coverage_inputs()
    return coverage_check.measure(statements, record)


def coverage_counts():
    found = coverage()
    every = found["sections"]["All"]
    axioms_and_rules = found["faithfulness"]["OWL axioms and SWRL rules"]
    return {
        "standard_statements": found["statements"],
        "normative_statements": found["normative"],
        "informative_statements": found["statements"] - found["normative"],
        "statements_represented": every["represented"],
        "statements_represented_through": every["represented_through"],
        "statements_represented_sum": every["represented_sum"],
        "statements_not_represented": every["not_represented"],
        "statements_not_represented_through": every["not_represented_through"],
        # the statements with gsndesign:restates, and those that take their status from it
        "statements_restating": len(found["restating"]),
        "statements_through": every["represented_through"] + every["not_represented_through"],
        "statements_decided": every["decided"],
        "statements_no_decision": every["no_decision"],
        "statements_annotation_only": every["forms"]["annotation only"],
        "coverage_overrides": len(found["overrides"]),
        "statements_in_doubt": len(found["doubts"]),
        "passages_quoting": found["passages_quoting"],
        "passages_outside_scope": found["passages"] - found["passages_quoting"],
        "decisions_citing": found["decisions_citing"],
        "axiom_rule_decisions": sum(axioms_and_rules.values()),
        "axiom_rule_decisions_citing": axioms_and_rules["cites"],
    }


def file_counts():
    """The stored queries of the core by operation: the kind of the ID, and for a write the
    verb that its slug starts with."""
    names = query_files()
    found = {"queries": len(names),
             "read_queries": len([n for n in names if n.startswith("RQ-GSN-")])}
    for operation in ("create", "update", "delete"):
        found[operation + "_queries"] = len([n for n in names
                                             if n.startswith("WQ-GSN-" + operation + "_")])
    return found


def vocabulary_counts():
    """Terms that a vocabulary declares in its own namespace."""
    ontology = load(ONTOLOGY)
    augmentation = load(AUGMENTATION)
    shapes = load(AUGMENTATION_SHAPES)
    parts = {name: load(path) for name, path in ALIGNMENT_PARTS.items()}
    # the bridge terms have the namespace of the alignment, whichever file declares them
    alignment = load(ALIGNMENT)
    for part in parts.values():
        alignment += part
    properties = (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)

    def mappings(graph):
        return len({(s, p, o) for p in MAPPING_PROPERTIES for s, o in graph.subject_objects(p)})

    argo = load(ARGO)
    return {
        # ARGO also declares terms of BFO and CCO, which are not counted as its own
        "argo_classes": len(instances(argo, OWL.Class, ARGO_NS)),
        "argo_object_properties": len(instances(argo, OWL.ObjectProperty, ARGO_NS)),
        # a direct assertion is a sub-property axiom with a term of OntoGSN-Main as subject
        "argo_direct_assertions": len([s for s in parts["argo"].subjects(RDFS.subPropertyOf)
                                       if str(s).startswith(GSN)]),
        # a documentation axiom is an axiom that the ARGO file puts in the layer "documentation"
        "argo_documentation_axioms": len([
            a for a in parts["argo"].subjects(RDF.type, OWL.Axiom)
            if (a, URIRef(GSNALIGN + "layer"), None) in parts["argo"]
            and str(parts["argo"].value(a, URIRef(GSNALIGN + "layer"))) == "documentation"]),
        "aif_mappings": mappings(parts["aif"]),
        "amo_mappings": mappings(parts["amo"]),
        "sacm_mappings": mappings(parts["sacm"]),
        # the names that the SACM file gives to elements of the SACM metamodel
        "sacm_names": len(instances(parts["sacm"], SKOS.Concept)),
        "ontology_classes": len(instances(ontology, OWL.Class, GSN)),
        "ontology_object_properties": len(instances(ontology, OWL.ObjectProperty, GSN)),
        "ontology_datatype_properties": len(instances(ontology, OWL.DatatypeProperty, GSN)),
        "augmentation_classes": len(instances(augmentation, OWL.Class, GSNAUG)),
        "augmentation_properties": len(set().union(
            *(instances(augmentation, kind, GSNAUG) for kind in properties))),
        # the issue types are the named individuals of the vocabulary
        "augmentation_issue_types": len(instances(augmentation, OWL.NamedIndividual, GSNAUG)),
        "augmentation_rules": len(set(augmentation.subjects(RDF.type, SWRL.Imp))),
        "augmentation_shapes": len(instances(shapes, SH.NodeShape)),
        "alignment_classes": len(instances(alignment, OWL.Class, GSNALIGN)),
        # a bridge property links terms of the two ontologies, so the annotation
        # properties of the alignment are not counted
        "alignment_properties": len(instances(alignment, OWL.ObjectProperty, GSNALIGN)),
    }


def report_counts():
    """What the committed OOPS! and FOOPS! reports say, as reports.py wrote them."""
    oops_build = load_json(OOPS_REPORT + "/build.json")
    pitfalls = load_json(OOPS_REPORT + "/oops.json")["pitfalls"]
    foops_build = load_json(FOOPS_REPORT + "/build.json")
    foops = load_json(FOOPS_REPORT + "/foops.json")
    aug_oops_build = load_json(AUGMENTATION_OOPS_REPORT + "/build.json")
    aug_pitfalls = load_json(AUGMENTATION_OOPS_REPORT + "/oops.json")["pitfalls"]
    aug_foops_build = load_json(AUGMENTATION_FOOPS_REPORT + "/build.json")
    aug_foops = load_json(AUGMENTATION_FOOPS_REPORT + "/foops.json")

    def importance(level, found=pitfalls):
        return len([p for p in found if p["importance"].upper() == level])

    def elements(code, found=pitfalls):
        # the finer codes of the open-source build, P13-N and P13-S, count under P13
        return sum(len(p["elements"]) for p in found
                   if p["code"] == code or p["code"].startswith(code + "-"))

    checks = foops["checks"]
    aug_checks = aug_foops["checks"]
    return {
        "oops_p13_elements": elements("P13"),
        "oops_p34_elements": elements("P34"),
        "aug_oops_ontology_version": aug_oops_build["ontology_version"],
        "aug_oops_augmentation_version": aug_oops_build["augmentation_version"],
        "aug_oops_tool_version": aug_oops_build["tool_version"],
        "aug_oops_important": importance("IMPORTANT", aug_pitfalls),
        "aug_oops_minor": importance("MINOR", aug_pitfalls),
        "aug_oops_critical": importance("CRITICAL", aug_pitfalls),
        "aug_foops_augmentation_version": aug_foops_build["augmentation_version"],
        "aug_foops_tool_version": aug_foops_build["tool_version"],
        "aug_foops_passed": len([c for c in aug_checks if c["status"] == "ok"]),
        "aug_foops_checks": len(aug_checks),
        "aug_foops_score": int(round(float(aug_foops["overall_score"]) * 100)),
        "oops_ontology_version": oops_build["ontology_version"],
        "oops_tool_version": oops_build["tool_version"],
        "oops_important": importance("IMPORTANT"),
        "oops_minor": importance("MINOR"),
        "oops_critical": importance("CRITICAL"),
        "foops_ontology_version": foops_build["ontology_version"],
        "foops_tool_version": foops_build["tool_version"],
        "foops_passed": len([c for c in checks if c["status"] == "ok"]),
        "foops_checks": len(checks),
        "foops_score": int(round(float(foops["overall_score"]) * 100)),
    }


def rule_twins(folder=CORE_RULES):
    """One entry per SWRL rule that has a SPARQL twin in `folder`: the ID, the name, the
    section, the file and the differences, as the design record states them. Sorted by
    section, then by ID. For a rule of the Augmentation, the section is the group of the
    rule in the registry."""
    generated = load(GENERATED)
    groups = {row["id"]: row["group"] for row in registry.load()}
    record = load(RECORD) + load(VOCABULARY)
    prov_generated = URIRef("http://www.w3.org/ns/prov#generated")
    label = URIRef("http://www.w3.org/2004/02/skos/core#prefLabel")
    twins = []
    for query in instances(generated, DESIGN.Query):
        statement = generated.value(query, DESIGN.translatesStatement)
        if statement is None or not str(generated.value(query, DESIGN.path)).startswith(folder):
            continue
        file = os.path.basename(str(generated.value(query, DESIGN.path)))
        decision = record.value(predicate=prov_generated, object=statement)
        section = record.value(record.value(decision, DESIGN.section), label)
        if folder != CORE_RULES:
            section = "`{}`".format(groups[file[:-3]]) if groups.get(file[:-3]) else ""
        twins.append({
            "rule": file[:-3],
            "name": str(generated.value(query, DESIGN.ruleName)),
            "section": str(section) if section else "",
            "file": file,
            "differences": sorted(str(record.value(d, label))
                                  for d in generated.objects(query, DESIGN.differsBy)),
        })
    return sorted(twins, key=lambda twin: (twin["section"], twin["rule"]))


def level(differences):
    """The level that the READMEs give to a twin, from its differences."""
    if "guard" in differences:
        return "narrower"
    return "close" if differences else "exact"


def twin_counts():
    twins = rule_twins()
    augmentation = rule_twins(AUGMENTATION_RULES)
    return {
        "aug_rule_twins": len(augmentation),
        "aug_rule_twins_exact": len([t for t in augmentation if not t["differences"]]),
        "aug_rule_twins_retracting": len([t for t in augmentation
                                          if "retraction" in t["differences"]]),
        "aug_rule_twins_guarding": len([t for t in augmentation if "guard" in t["differences"]]),
        "rule_twins": len(twins),
        "rule_twins_exact": len([t for t in twins if not t["differences"]]),
        "rule_twins_retracting": len([t for t in twins if "retraction" in t["differences"]]),
        "rule_twins_guarding": len([t for t in twins if "guard" in t["differences"]]),
        "rule_twins_node_content": len([t for t in twins
                                        if "node content" in t["differences"]]),
    }


def baseline_counts():
    """What the baselines of profile_check.py and reasoner_check.py record."""
    profile = read(PROFILE_BASELINE)

    def violations(pattern):
        return int(re.search(pattern, profile, re.M).group(1))

    return {
        "profile_violations": violations(r"^ontogsn: in OWL 2 DL: no, (\d+) violation"),
        "aug_profile_violations": violations(r"^augmentation: in OWL 2 DL: no, (\d+) violation"),
        "aug_profile_reification": violations(
            r"^augmentation: +(\d+)  the RDF reification terms"),
        "aug_profile_import": violations(
            r"^augmentation: +(\d+)  the terms of an import that is not followed"),
        "reasoner_ignored_rules": len(re.findall(r"^ignored rule: ", read(REASONER_BASELINE),
                                                 re.M)),
    }


def tutorial_counts():
    """What run_rules.py prints for the case of the Tutorial: the passes, the rules that fired,
    all rules, and the triples before and after the run."""
    case = tutorial_case()
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "my-case.ttl")
        with io.open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(case)
        run = subprocess.run([sys.executable, path_of(RUN_RULES), path, "--quiet"],
                             capture_output=True, text=True, encoding="utf-8")
    result = re.search(RUN_RESULT, run.stdout)
    if not result:
        sys.exit("{} did not reach a fixpoint on the case of {}:\n{}".format(
            RUN_RULES, TUTORIAL, run.stdout + run.stderr))
    return dict(zip(RUN_COUNTS, (int(value.replace(",", "")) for value in result.groups())))


# --- the store of the counts --------------------------------------------------------
# Four parts take almost all the time of a run, and a document changes none of them. So
# each part is kept in a file of the git folder, with a key: a checksum of the files that
# the part reads, of the scripts that compute it and of the versions of the packages. A
# part is computed again when its key changes. --no-cache computes each part, and so does a
# run with the variable CI or ONTOGSN_NO_STORE, which check_all.py --no-store sets. The
# other counts take 0.2 seconds together, and they are computed each time.
#
# part -> the files and the folders that it reads. The case of the Tutorial is a part of
# its key as a text, so that another sentence of the page does not start the rules again.
STORE = "ontogsn-count-store.json"
STORE_FORMAT = 1
SCRIPTS = ("development/dev_tools/doc_counts.py", "development/dev_tools/coverage_check.py",
           "development/dev_tools/registry.py")
REGISTRIES = tuple(path for path, _ in registry.REGISTRIES.values())
PARTS = {
    "design": (RECORD, GENERATED, ALIGNMENT_RECORD),
    "coverage": (RECORD, coverage_check.COVERAGE),
    "twins": (RECORD, GENERATED, VOCABULARY) + REGISTRIES,
    "tutorial": (RUN_RULES, ONTOLOGY, CORE_RULES) + REGISTRIES,
}
USE_STORE = True


def store_path():
    found = subprocess.run(["git", "rev-parse", "--git-path", STORE], cwd=REPO,
                           capture_output=True, text=True)
    return os.path.join(REPO, found.stdout.strip()) if found.returncode == 0 else None


def part_key(name, extra=""):
    """The checksum of all that a part reads."""
    files = []
    for source in SCRIPTS + PARTS[name]:
        if os.path.isdir(path_of(source)):
            files += sorted(os.path.join(folder, one) for folder, _, names
                            in os.walk(path_of(source)) for one in names)
        else:
            files.append(path_of(source))
    digest = hashlib.sha256()
    packages = [importlib.metadata.version(package) for package in ("rdflib", "pyoxigraph")]
    digest.update(json.dumps([name, STORE_FORMAT, sys.version, packages, extra]).encode("utf-8"))
    for path in files:
        digest.update(os.path.relpath(path, REPO).replace(os.sep, "/").encode("utf-8") + b"\0")
        try:
            with open(path, "rb") as handle:
                digest.update(hashlib.sha256(handle.read()).digest())
        except OSError:
            digest.update(b"-")
    return digest.hexdigest()


@functools.lru_cache(maxsize=None)
def part(name, extra=""):
    """What a part computes, from the store if its sources are the same."""
    compute = {"design": design_counts, "coverage": coverage_part, "twins": twins_part,
               "tutorial": tutorial_counts}[name]
    path = store_path() if USE_STORE else None
    if not path:
        return compute()
    stored = {}
    try:
        with io.open(path, encoding="utf-8") as handle:
            stored = json.load(handle)
    except (OSError, ValueError):
        pass
    key = part_key(name, extra)
    entry = stored.get(name) if isinstance(stored, dict) else None
    if isinstance(entry, dict) and entry.get("key") == key:
        return entry["value"]
    value = compute()
    try:
        # read again: a second run can write another part at the same time
        try:
            with io.open(path, encoding="utf-8") as handle:
                stored = json.load(handle)
        except (OSError, ValueError):
            stored = {}
        stored = stored if isinstance(stored, dict) else {}
        stored[name] = {"key": key, "value": value}
        with io.open(path + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(stored, handle)
        os.replace(path + ".tmp", path)
    except OSError:
        pass                    # the store saves time only
    # the same form as a value from the store, so a run does not depend on where it is from
    return json.loads(json.dumps(value))


def tutorial_case():
    case = re.search(TUTORIAL_CASE, read(TUTORIAL), re.M | re.S)
    if not case:
        sys.exit(TUTORIAL + ": no Turtle block holds the case")
    return case.group(1)


def coverage_part():
    """All that comes from the measure of coverage_check.py."""
    found = coverage()
    return {"counts": coverage_counts(),
            "tables": {"coverage_by_section": coverage_check.completeness_table(found),
                       "coverage_forms": coverage_check.forms_table(found),
                       "coverage_reasons": coverage_check.reasons_table(found),
                       "coverage_faithfulness": coverage_check.faithfulness_table(found)},
            "problems": [coverage_check.COVERAGE + ": " + line
                         for line in coverage_check.problems(*coverage_inputs())]}


def twins_part():
    """The counts and the two tables of the SPARQL twins of the rules."""
    lines = ["| Rule and its SPARQL update | Name | Section | Level | Differs by |",
             "| :--- | :--- | :--- | :--- | :--- |"]
    for twin in rule_twins():
        lines.append("| [`{rule}`]({file}) | {name} | {section} | {level} | {by} |".format(
            level=level(twin["differences"]), by=", ".join(twin["differences"]) or "none",
            **twin))
    augmentation = ["| Rule and its SPARQL update | Name | Group | Level | Differs by |",
                    "| :--- | :--- | :--- | :--- | :--- |"]
    for twin in rule_twins(AUGMENTATION_RULES):
        augmentation.append("| [`{rule}`]({file}) | {name} | {section} | {level} | {by} |".format(
            level=level(twin["differences"]), by=", ".join(twin["differences"]) or "none",
            **twin))
    return {"counts": twin_counts(),
            "tables": {"core_rule_twins": lines, "augmentation_rule_twins": augmentation}}


def counts():
    """Each value that a text states, by name."""
    found = {}
    for values in (part("design"), part("coverage")["counts"], file_counts(),
                   vocabulary_counts(), report_counts(), part("twins")["counts"],
                   baseline_counts(), part("tutorial", tutorial_case())):
        found.update(values)
    return found


def tables():
    """Each table that this script writes, by name, as its lines."""
    return dict(part("twins")["tables"], **part("coverage")["tables"])


def read(relative):
    # newline="" keeps the line endings of the file, so a rewrite changes numbers only
    with io.open(path_of(relative), encoding="utf-8", newline="") as handle:
        return handle.read()


def catalogue_gaps():
    """Stored queries without a row in the catalogue, and rows without a query. Also what the
    test of the registries finds (registry.py), and what breaks the rule of the list of the
    statements of the standard (coverage_check.py)."""
    listed = set(re.findall(r"^\| `((?:RQ|WQ)-GSN-[a-z0-9_]+)` \|",
                            read(QUERY_README), re.M))
    files = set(query_files())
    return ([QUERY_README + ": no row for " + name + ".rq" for name in sorted(files - listed)]
            + [QUERY_README + ": the row " + name + " has no file in " + QUERY_DIR
               for name in sorted(listed - files)]
            + registry.problems()
            + part("coverage")["problems"])


def anchor(heading):
    """The anchor that GitHub gives a heading: lower case, no punctuation, and a hyphen for
    each space."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def changelog_releases():
    """(date, part, version, link) for each entry of the CHANGELOG that is a release of a
    component. The newest day is first, and one day has the order of RELEASE_PARTS."""
    found = []
    for heading in re.findall(r"^## (.+?)\s*$", read(CHANGELOG), re.M):
        entry = re.match(r"({}) (\d+\.\d+(?:\.\d+)?)\b".format("|".join(RELEASE_PARTS)), heading)
        date = re.search(r"\d{4}-\d{2}-\d{2}", heading)
        if entry and date:
            found.append((date.group(), entry.group(1), entry.group(2),
                          CHANGELOG_LINK + anchor(heading)))
    # the sort is stable, so two entries of one part on one day keep the order of the file
    found.sort(key=lambda row: RELEASE_PARTS.index(row[1]))
    found.sort(key=lambda row: row[0], reverse=True)
    return found


def table_at(text, header):
    """(start, end, rows) of the Markdown table of `text` whose first line is `header`, or
    None. A row is the list of its cells, and the two header lines are not rows."""
    start = text.find(header)
    if start < 0:
        return None
    end, rows = start, []
    for line in re.finditer(r"[^\n]*\n?", text[start:]):
        if not line.group().startswith("|"):
            break
        end = start + line.end()
        rows.append([cell.strip() for cell in line.group().strip().strip("|").split("|")])
    return start, end, rows[2:]


def releases_page(text):
    """(the text of the Releases page with its two tables current, what a person must add)."""
    gaps = []
    newline = "\r\n" if "\r\n" in text else "\n"

    def write(text, header, rows):
        start, end, _ = table_at(text, header)
        lines = [header, "|" + " :--- |" * header.count(" | ") + " :--- |"]
        lines += [re.sub(r" +", " ", "| " + " | ".join(row) + " |") if "" in row
                  else "| " + " | ".join(row) + " |" for row in rows]
        return text[:start] + newline.join(lines) + newline + text[end:]

    # the components: the CHANGELOG gives the rows, and the page gives the two last cells
    table = table_at(text, COMPONENT_HEADER)
    if table is None:
        return text, ["{}: no table with the header {}".format(RELEASES_PAGE, COMPONENT_HEADER)]
    written = {}
    for cells in table[2]:
        version = re.match(r"\[([^\]]+)\]", cells[2]) if len(cells) == 5 else None
        if not version:
            gaps.append("{}: the row {} is not a row of five cells with a linked version"
                        .format(RELEASES_PAGE, " | ".join(cells[:3])))
            continue
        written[(cells[1], version.group(1))] = (cells[3], cells[4])
    releases = changelog_releases()
    rows = []
    for date, part, version, link in releases:
        breaking, summary = written.get((part, version), ("", ""))
        if not breaking:
            gaps.append('{}: write the cells "Breaking" and "Summary" of the row {} {}'
                        .format(RELEASES_PAGE, part, version))
        rows.append([date, part, "[{}]({})".format(version, link), breaking, summary])
    entries = {(part, version) for _, part, version, _ in releases}
    for part, version in sorted(set(written) - entries):
        gaps.append("{}: the row {} {} has no entry in {}".format(
            RELEASES_PAGE, part, version, CHANGELOG))
    text = write(text, COMPONENT_HEADER, rows)

    # the framework: the row of the current version is written, and each other row stays
    table = table_at(text, FRAMEWORK_HEADER)
    if table is None:
        return text, gaps + ["{}: no table with the header {}".format(
            RELEASES_PAGE, FRAMEWORK_HEADER)]
    version, parts = release_check.framework_releases()[0]
    released = release_check.first(r'^date-released:\s*"?([^"\n]+)"?', read(release_check.CITATION),
                                   re.M)
    current = ["[{0}]({1}{0})".format(version, TAG_LINK), released, parts["Ontology"],
               release_check.version_info(release_check.SHAPES_FULL), parts["Augmentation"],
               parts["Alignment"], parts["Design record"]]
    others = [cells for cells in table[2] if not cells[0].startswith("[{}]".format(version))]
    rows = sorted([current] + others, reverse=True,
                  key=lambda cells: release_check.version_tuple(
                      re.match(r"\[([\d.]+)\]", cells[0]).group(1)))
    return write(text, FRAMEWORK_HEADER, rows), gaps


def markdown_files():
    found = []
    for folder, folders, files in os.walk(REPO):
        folders[:] = sorted(f for f in folders if f not in SKIPPED_FOLDERS)
        for name in sorted(files):
            if name.endswith(".md"):
                found.append(os.path.relpath(os.path.join(folder, name), REPO)
                             .replace(os.sep, "/"))
    return found


def website_files():
    """The pages, includes and layouts of the website, which can hold a variable."""
    found = []
    for folder, folders, files in os.walk(path_of(WEBSITE)):
        folders[:] = sorted(f for f in folders if f not in WEBSITE_SKIPPED_FOLDERS)
        for name in sorted(files):
            if name.endswith((".md", ".html")):
                found.append(os.path.relpath(os.path.join(folder, name), REPO)
                             .replace(os.sep, "/"))
    return found


def website_counts(count):
    """The text of the data file of the website: each count by its name."""
    return json.dumps(count, indent=2, sort_keys=True) + "\n"


def block_after(text, start):
    """(start, end) of the block that follows a marker: up to the next blank line, or up
    to the closing fence of a code block."""
    lines = re.compile(r"[^\n]*\n?")
    position = start
    while position < len(text) and not lines.match(text, position).group().strip():
        position = lines.match(text, position).end()
    begin, fenced = position, text.startswith("```", position)
    while position < len(text):
        line = lines.match(text, position)
        inside = position > begin
        if not fenced and inside and (not line.group().strip()
                                      or MARKER.match(text, position)):
            break
        position = line.end()
        if fenced and inside and line.group().startswith("```"):
            break
    return begin, position


def outside_code(markers, text):
    """The markers that are not inside a fenced code block. A marker there is an example."""
    fenced = [block.span() for block in FENCED.finditer(text)]
    return [marker for marker in markers
            if not any(start < marker.start() < end for start, end in fenced)]


def marked_values(path, text, count, missing):
    """(start, end, name) for each number that a marker of this file binds to a count."""
    bound = []
    for marker in outside_code(MARKER.finditer(text), text):
        names = marker.group(1).split()
        line = text.count("\n", 0, marker.start()) + 1
        unknown = [n for n in names if n != "_" and n not in count]
        if unknown or not names:
            missing.append("{} line {}: the marker names {}".format(
                path, line,
                "an unknown count: " + ", ".join(unknown) if unknown else "no count"))
            continue
        begin, end = block_after(text, marker.end())
        numbers = list(NUMBER.finditer(text, begin, end))
        if len(numbers) < len(names):
            missing.append("{} line {}: the marker names {} value(s), and the block after "
                           "it has {} number(s)".format(path, line, len(names), len(numbers)))
            continue
        bound += [(number.start(), number.end(), name)
                  for number, name in zip(numbers, names) if name != "_"]
    return bound


# The exit code of --check if the one finding is a stale table or a stale data file, which
# this script writes as a whole. check_all.py reads it: such a result gates only with
# --release. A stale number in a text, and a missing marker or count, end with the code 1.
STALE = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="write nothing, and exit 1 if a number is stale. Exit 3 if only a "
                         "table or the data file of the website is stale")
    ap.add_argument("--no-cache", action="store_true",
                    help="compute each count again, also a part whose sources are the same "
                         "as in the last run")
    args = ap.parse_args()
    global USE_STORE
    USE_STORE = not (args.no_cache or os.environ.get("CI") or os.environ.get("ONTOGSN_NO_STORE"))

    count, table = counts(), tables()
    # stale: a number in a text that a person wrote. generated: a table or a file that
    # this script writes as a whole, so a difference is a stale generated file.
    texts, stale, generated, agree = {}, [], [], 0
    missing = catalogue_gaps()

    def compare(path, name, found):
        nonlocal agree
        # a number that the text writes with a thousands separator keeps it
        expected = "{:,}".format(count[name]) if "," in found else str(count[name])
        if found == expected:
            agree += 1
        else:
            stale.append("{}: {} says {}, the source has {}".format(
                path, name.replace("_", " "), found, expected))
        return expected

    for path in markdown_files():
        text = read(path)
        bound = marked_values(path, text, count, missing)
        # from the end, so that a replacement does not move the positions before it
        for start, end, name in sorted(bound, reverse=True):
            text = text[:start] + compare(path, name, text[start:end]) + text[end:]
        newline = "\r\n" if "\r\n" in text else "\n"
        written = False
        for marker in reversed(outside_code(TABLE.finditer(text), text)):
            name = marker.group(1).strip()
            if name not in table:
                missing.append("{}: the marker names an unknown table: {}".format(path, name))
                continue
            begin, end = block_after(text, marker.end())
            expected = newline.join(table[name]) + newline
            if text[begin:end] == expected:
                agree += 1
            else:
                generated.append("{}: the table {} differs from its source".format(path, name))
                text = text[:begin] + expected + text[end:]
            written = True
        if bound or written:
            texts[path] = text

    page = read(RELEASES_PAGE)
    texts[RELEASES_PAGE], gaps = releases_page(page)
    missing += gaps
    if texts[RELEASES_PAGE] == page:
        agree += 1
    else:
        generated.append("{}: a table of the releases differs from its source".format(
            RELEASES_PAGE))

    for path, pattern, names in TEXTS:
        text = texts.setdefault(path, read(path))
        if not re.search(pattern, text):
            missing.append("{}: no text matches {!r}".format(path, pattern))
            continue

        def correct(match, names=names, path=path):
            out, last = [], match.start()
            for index, name in enumerate(names, start=1):
                out.append(match.string[last:match.start(index)]
                           + compare(path, name, match.group(index)))
                last = match.end(index)
            return "".join(out) + match.string[last:match.end()]

        texts[path] = re.sub(pattern, correct, text)

    for path in website_files():
        for name in sorted(set(VARIABLE.findall(read(path))) - set(count)):
            missing.append("{}: the variable site.data.counts.{} names an unknown count"
                           .format(path, name))
    data = website_counts(count)
    data_is_current = os.path.isfile(path_of(WEBSITE_COUNTS)) and read(WEBSITE_COUNTS) == data
    if data_is_current:
        agree += 1
    else:
        generated.append("{}: the data file of the website differs from the counts".format(
            WEBSITE_COUNTS))

    for line in missing:
        print("MISSING: " + line)
    for line in stale + generated:
        print(("STALE: " if args.check else "corrected: ") + line)
    print("{} number(s) and table(s) agree with their source, {} stale, {} missing".format(
        agree, len(stale) + len(generated), len(missing)))

    if not args.check:
        for path, text in texts.items():
            if text != read(path):
                with io.open(path_of(path), "w", encoding="utf-8", newline="") as handle:
                    handle.write(text)
                print("wrote " + path)
        if not data_is_current:
            with io.open(path_of(WEBSITE_COUNTS), "w", encoding="utf-8", newline="") as handle:
                handle.write(data)
            print("wrote " + WEBSITE_COUNTS)
    if args.check and stale:
        print("To correct the numbers, run: python development/dev_tools/doc_counts.py")
    if missing or (args.check and stale):
        sys.exit(1)
    if args.check and generated:
        sys.exit(STALE)


if __name__ == "__main__":
    main()
