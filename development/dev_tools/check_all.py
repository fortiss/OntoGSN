# -*- coding: utf-8 -*-
"""Run every consistency check in the repository.

    python development/dev_tools/check_all.py                     # report
    python development/dev_tools/check_all.py --strict            # exit 1 if a derived file is stale
    python development/dev_tools/check_all.py --strict --staged   # only the checks the commit affects
    python development/dev_tools/check_all.py --strict --changed  # only the checks the working tree affects
    python development/dev_tools/check_all.py --fix               # regenerate the derived files, then check
    python development/dev_tools/check_all.py --fix --verify      # also execute the stored queries and record the result
    python development/dev_tools/check_all.py --fix --no-check    # regenerate only, and run no check
    python development/dev_tools/check_all.py --jobs 1            # one check at a time
    python development/dev_tools/check_all.py --strict --fast     # without the four slow checks, which do not gate
    python development/dev_tools/check_all.py --strict --quiet    # one line for each check that passes
    python development/dev_tools/check_all.py --strict --no-store # run each check, also one that passed before

A check that passed does not run again while its inputs are the same: the result store,
before run_check(), says what the inputs are. CI sets the variable CI, and then each check
runs.

Without --fix, nothing regenerates anything here. This answers one question: is what is
committed self-consistent? Five of the twenty-six checks are about derived files being current, one is
about the front page making the same files in Pyodide as Python does, one is
about each file of a component being where the layout standard puts it, one is
about every stored query having been verified against what is committed, one is about
every file stating the same version and the same number of rules, one is about the
alignment files naming terms that exist, one is about the version graph agreeing with the
file headers, one is about every document stating the counts that its source has, one is
about each link of the website leading to a file or a page that exists, two are
about the fixtures of the ontology and of the Augmentation still passing the shapes after
the rules run, one is about the records of the Augmentation and of the alignment holding
together, one is about the design record still agreeing with the ontology, one is about
the generated part of the design record being current, one is about the workbook of the
design record showing what the record holds, one is about the design record
covering the standard as the recorded baseline says, one is about the Graffoo diagrams
still drawing the ontologies, one is about the website reports being made from this
commit, and the last three ask the OWL 2 DL profile checker, an OWL-DL reasoner and the
OOPS! pitfall scanner what they make of the ontology and the Augmentation as they now stand.

Only the first fifteen gate. The design-record report lists things a person has to judge - an
axiom nobody has documented, a sentence that needs rewriting - and a build should not fail
because a human decision is outstanding. The
generated part of the record, ontogsn-design-inventory.ttl, is rebuilt by
prov_inventory.py, and a stale copy is reported but does not gate, like the record itself. The
workbook is a view of the record for a reader, and no tool reads it, so a stale workbook does
not gate either. A
diagram difference is the same kind of thing: somebody has to redraw a page. The
reasoner and OOPS! checks compare against a recorded baseline, and both baselines contain
findings that are correct and deliberate, so a difference there is a prompt to look, not a
verdict. Both also depend on something outside this repository - a JVM, somebody else's
server - and report SKIPPED when it is missing.

The profile check, profile_check.py, is of the same kind as the reasoner check. It asks the
OWL 2 DL profile checker of the OWL API which axioms leave the profile, and it compares the
violations with a recorded baseline. It needs a JVM, reports SKIPPED without one, does not
gate, and never runs in the hook.

--staged exists because the full run takes about 25 seconds, almost all of it in
development/dev_tools/build.py, which re-serializes the whole ontology to two formats to compare
them. That is fine in CI and far too slow for a pre-commit hook, so the hook checks only
what the commit touches: editing a shape does not require re-verifying the RDF/XML. The
reasoner and OOPS! checks never run in the hook at all - eleven seconds and a run of a
second JVM tool are not what a commit should cost - which is what "in_hook" below says.

--changed selects the checks as --staged does, but from each file that differs from the
last commit: a staged file, a file that is not staged, and a new file that git does not
ignore. It is for the time before a commit, when a person or an agent wants the checks of
the files in work. It leaves out no check, so pass --fast with it to leave out the slow
checks.

--fix runs eight scripts before the checks: the four generators build.py,
build_separated.py, build_full.py and build_augmentation.py, layout_check.py, which writes the
copies at the old paths, playground_sync.py, which copies the ontology into the Playground, prov_to_workbook.py, which builds the workbook of the design
record, and doc_counts.py, which corrects the counts that the
READMEs and the website pages state. Each one writes only the files that
changed, and a generator refuses to write a file that does not say what its source says. A person still starts it, and a person still stages the
result. CI never passes --fix. It does not run query_check.py, because that script executes
the stored queries and is a verification, not a build.

--verify does that second step. It runs query_check.py, which executes each stored query
that changed and records the outcome, and then prov_inventory.py, which rebuilds the generated
part of the design record from that outcome. It runs after the generators and before
doc_counts.py, because some counts read the generated record. A query that fails stops the
run, so --verify never records a result that nobody saw. With --fix --verify, one command
prepares a commit after a change to the ontology or to a query.

The alignment check, align_check.py, gates. It asks whether each alignment file loads, and
whether each term that a mapping names is declared: in OntoGSN-Main, in the Augmentation, or in
the local copy of the aligned model.

The link check, link_check.py, gates. It reads each link of a website page to the branch
main of this repository as a path of the working tree, and the path must exist. It asks no
host. link_check.py --online does, after a merge into main.

--no-check stops after the scripts of --fix and --verify. release.py uses it between two of
its steps, where a full run of the checks tells nothing yet.

The coverage check, coverage_check.py, measures how the design record covers the GSN
Community Standard v3: how many normative statements of the standard have a decision, and
how many axioms and rules cite a passage. It compares the result with a recorded baseline.
It does not gate, because a new decision moves the numbers, and that is no mistake.
doc_counts.py reads the same numbers. It gates on a document that states a stale number,
and on a list of statements that breaks its rule.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# a check runs under --staged when a staged path starts with one of its triggers
CHECKS = [
    {"name": "derived serializations",
     "command": ["development/dev_tools/build.py", "--check"],
     "fix": ["development/dev_tools/build.py"],
     "gating": True,
     "triggers": ("augmentation/ontogsn-augmentation.ttl",
                  "augmentation/serializations/ontogsn-augmentation.rdf",
                  "augmentation/serializations/ontogsn-augmentation.jsonld",
                  "ontology/ontogsn-main.ttl", "ontology/serializations/ontogsn-main.rdf",
                  "ontology/serializations/ontogsn-main.jsonld", "development/dev_tools/build.py")},
    {"name": "separated serializations",
     "command": ["development/dev_tools/build_separated.py", "--check"],
     "fix": ["development/dev_tools/build_separated.py"],
     "gating": True,
     "triggers": ("ontology/ontogsn-main.ttl", "ontology/serializations/separated/",
                  "development/dev_tools/build_separated.py",
                  "development/dev_tools/variants.py")},
    # ontogsn-main-shapes.ttl is the source of the shapes. build_full.py writes its two other
    # formats and the three formats of each section.
    {"name": "shapes files of the sections",
     "command": ["development/dev_tools/build_full.py", "--check"],
     "fix": ["development/dev_tools/build_full.py"],
     "gating": True,
     "triggers": ("ontology/shapes/", "development/dev_tools/build_full.py",
                  "development/dev_tools/variants.py")},
    # OntoGSN-Augmentation alone and with OntoGSN-Main as one file, at the three scopes of
    # the separated serializations, and the shapes of the two as one file. It is after
    # the shapes files of the sections, because --fix runs in this order.
    {"name": "serializations of the Augmentation",
     "command": ["development/dev_tools/build_augmentation.py", "--check"],
     "fix": ["development/dev_tools/build_augmentation.py"],
     "gating": True,
     "triggers": ("ontology/ontogsn-main.ttl", "augmentation/ontogsn-augmentation.ttl",
                  "augmentation/serializations/", "augmentation/shapes/", "ontology/shapes/",
                  "development/dev_tools/build_augmentation.py",
                  "development/dev_tools/variants.py")},
    # variants.py makes each derived file on request, and the website will not store these
    # files. So this check reads what the module makes, and no stored file: each scope
    # holds what its name says, the sections cover the ontology, each shape is in one
    # section, and each file parses back to its graph.
    {"name": "files made on request",
     "command": ["development/dev_tools/variants.py", "--check"],
     "gating": True,
     "triggers": ("ontology/ontogsn-main.ttl", "augmentation/ontogsn-augmentation.ttl",
                  "ontology/shapes/ontogsn-main-shapes.ttl",
                  "augmentation/shapes/ontogsn-augmentation-shapes.ttl",
                  "development/dev_tools/variants.py", "development/dev_tools/build.py")},
    # Each file of a component is where the standard of development/README.md puts it. Until the
    # new rules are live at w3id.org, the same script keeps a copy of 14 files at their old paths,
    # and --fix writes the copies. It is after the generators, because it copies what they write.
    {"name": "layout of the components",
     "command": ["development/dev_tools/layout_check.py", "--check"],
     "fix": ["development/dev_tools/layout_check.py"],
     "gating": True,
     "triggers": ("ontology/", "augmentation/", "alignments/",
                  "development/dev_tools/layout_check.py")},
    # Executes nothing: it recomputes each query's verification key and compares it with
    # development/design/ontogsn-design-queries.ttl. A stale key means a query nobody has
    # re-run since it, the ontology or the fixture changed - so it gates, and the fix is
    # to run the script without --check and commit the record it writes.
    {"name": "stored queries verified",
     "command": ["development/dev_tools/query_check.py", "--check"],
     "verify": ["development/dev_tools/query_check.py"],
     "gating": True,
     # It also fails on a comment in any SPARQL file, other than the header lines at the
     # top of the file ('# name:', '# expect:').
     "triggers": ("ontology/queries/", "ontology/example/", "development/dev_tools/testdata/", "development/dev_tools/query_check.py",
                  "ontology/ontogsn-main.ttl",
                  "development/design/ontogsn-design-queries.ttl",
                  "augmentation/queries/", "augmentation/queries/rules/",
                  "augmentation/queries/derivations/", "docs/playground/assets/data/queries/")},
    # docs/playground/ is a copy of the OntoGSN Workbench with the ontology of this branch.
    # The check needs no Workbench: it compares each copied file with its recorded checksum
    # and the ontology copy with its source. --fix copies the ontology again. A copied file
    # that differs is an edit in the wrong place, which a person moves to the Workbench.
    {"name": "Playground copy",
     "command": ["development/dev_tools/playground_sync.py", "--check"],
     "fix": ["development/dev_tools/playground_sync.py", "--ontology-only"],
     "gating": True,
     "triggers": ("docs/playground/", "ontology/ontogsn-main.ttl",
                  "development/dev_tools/playground_sync.py")},
    # Reads header lines only, so it costs a fraction of a second. It gates because a
    # version that two files state differently is a mistake, not a judgement.
    {"name": "version fields and rule counts agree",
     "command": ["development/dev_tools/release_check.py", "--check"],
     "gating": True,
     "triggers": ("ontology/ontogsn-main.ttl", "ontology/shapes/",
                  "ontology/queries/rules/", "augmentation/ontogsn-augmentation.ttl",
                  "augmentation/shapes/", "augmentation/README.md", "alignments/",
                  "development/design/", "CITATION.cff", "CHANGELOG.md", "README.md",
                  "docs/_pages/", "docs/index.html", "docs/evaluation/index.md",
                  "ontology/queries/README.md", "ontology/serializations/separated/README.md",
                  "development/dev_tools/README.md",
                  "development/dev_tools/release_check.py")},
    # The alignment files: each parses, each import leads to a file here, and each term that
    # a mapping names is declared where its namespace lives. It gates because a mapping that
    # names a term that does not exist is a mistake, and it needs nothing outside Python.
    {"name": "alignment files name terms that exist",
     "command": ["development/dev_tools/align_check.py", "--check"],
     "gating": True,
     "triggers": ("alignments/", "ontology/ontogsn-main.ttl",
                  "augmentation/ontogsn-augmentation.ttl",
                  "development/dev_tools/align_check.py")},
    # The version graph states the version of the framework and of each component file, and
    # what each depends on. The check reads the graph and the file headers. It gates because
    # a version or an import that the graph states differently from the file is a mistake.
    {"name": "version graph",
     "command": ["development/dev_tools/version_graph.py", "--check"],
     "gating": True,
     "triggers": ("docs/assets/versions/", "ontology/ontogsn-main.ttl",
                  "ontology/shapes/ontogsn-main-shapes.ttl",
                  "augmentation/ontogsn-augmentation.ttl", "augmentation/shapes/",
                  "alignments/", "development/design/",
                  "development/dev_tools/version_graph.py")},
    # Counts in the design record, the query folder, the augmentation, the alignment and
    # the last reports, and compares each number that a README or a website page states.
    # It gates because a wrong count is a mistake, and --fix corrects it.
    {"name": "counts in the documents",
     "command": ["development/dev_tools/doc_counts.py", "--check"],
     "fix": ["development/dev_tools/doc_counts.py"],
     # it reads the generated design record, so it runs after the --verify scripts
     "fix_last": True,
     "gating": True,
     "triggers": ("development/design/", "alignments/", "augmentation/README.md",
                  "augmentation/ontogsn-augmentation.ttl", "augmentation/shapes/",
                  "augmentation/queries/registry.csv", "augmentation/queries/", "augmentation/queries/rules/",
                  "augmentation/queries/derivations/", "development/dev_tools/registry.py",
                  "ontology/queries/", "ontology/serializations/", "ontology/README.md",
                  "README.md",
                  "docs/_data/counts.json", "docs/_pages/", "docs/index.html",
                  "docs/evaluation/", "development/dev_tools/testdata/",
                  "development/dev_tools/README.md",
                  "development/dev_tools/coverage_check.py",
                  "development/dev_tools/doc_counts.py", "ontology/example/run_rules.py")},
    # The links of the website pages that a person writes. A link to the branch main of this
    # repository is read as a path of the working tree, so a link to a file that does not
    # exist fails before the merge. It asks no host, and it gates.
    {"name": "links of the website",
     "command": ["development/dev_tools/link_check.py", "--check"],
     "gating": True,
     "triggers": ("docs/index.html", "docs/404.md", "docs/_pages/", "docs/_data/navigation.yml",
                  "docs/evaluation/index.md", "docs/evaluation/databases/",
                  "docs/evaluation/reasoners/", "CHANGELOG.md",
                  "development/dev_tools/link_check.py")},
    # The fixtures against the SHACL shapes of the ontology, before and after the rules run,
    # compared with a recorded baseline. It gates because it needs nothing outside Python,
    # and a finding that is not in the baseline is a shape or a rule that changed its result.
    {"name": "fixtures validate against the shapes",
     "command": ["development/dev_tools/shacl_check.py", "--check"],
     "gating": True,
     "triggers": ("ontology/shapes/", "ontology/queries/rules/", "ontology/example/",
                  "ontology/ontogsn-main.ttl", "development/dev_tools/testdata/",
                  "development/dev_tools/shacl_check.py")},
    # The same question for the Augmentation: its files parse, its rules reach a fixpoint,
    # each SWRL rule has a SPARQL twin, and its shapes validate its fixture before and after
    # the rules run. It has no baseline: the script states what it expects, and it gates.
    {"name": "Augmentation runs and validates",
     "command": ["development/dev_tools/augmentation_check.py"],
     "gating": True,
     "triggers": ("augmentation/", "ontology/shapes/", "ontology/queries/rules/",
                  "ontology/ontogsn-main.ttl",
                  "development/dev_tools/augmentation_check.py")},
    # The records of the Augmentation and of the alignment, which prov_check.py does not
    # read. It asks whether each record holds together: each link leads to a node that the
    # record defines, each node has its text, and each recorded checksum of a current file
    # is right. It gates because a finding is a broken link, not a decision that waits.
    {"name": "design records of the Augmentation and the alignment",
     "command": ["development/dev_tools/record_check.py", "--check"],
     "gating": True,
     "triggers": ("development/design/ontogsn-augmentation-design.ttl",
                  "development/design/ontogsn-align-design.ttl", "augmentation/", "alignments/",
                  "ontology/ontogsn-main.ttl", "ontology/shapes/",
                  "development/dev_tools/record_check.py")},
    {"name": "design record",
     "command": ["development/dev_tools/prov_check.py"],
     "gating": False,
     # the record describes the ontology, the shapes and the stored queries, so a change
     # to any of them can invalidate it
     # "development/design/" also covers 'requirements.csv', which lives there and is
     # an input that prov_inventory.py reads, with the registries of the queries
     "triggers": ("development/design/", "ontology/ontogsn-main.ttl", "ontology/shapes/",
                  "ontology/queries/")},
    # Rebuilds ontogsn-design-inventory.ttl in a temporary folder and compares it with
    # the committed file. It writes nothing. A stale file means that a query, a
    # serialization or the record changed and nobody ran prov_inventory.py afterwards.
    {"name": "generated design record",
     "command": ["development/dev_tools/prov_inventory.py", "--check"],
     "verify": ["development/dev_tools/prov_inventory.py"],
     "gating": False,
     "triggers": ("development/design/", "ontology/serializations/", "ontology/shapes/",
                  "ontology/queries/", "augmentation/queries/", "augmentation/queries/rules/",
                  "augmentation/queries/derivations/", "augmentation/queries/registry.csv",
                  "development/dev_tools/testdata/coverage_baseline.txt",
                  "development/dev_tools/registry.py", "development/dev_tools/prov_inventory.py")},
    # The workbook is a view of the three design records for a reader. The check builds the
    # rows from the records and compares them with the cells of the committed file. It does
    # not gate, because no tool reads the workbook. --fix writes the file only if a cell
    # differs, because each save changes the bytes of the file.
    {"name": "workbook of the design record",
     "command": ["development/dev_tools/prov_to_workbook.py", "--check"],
     "fix": ["development/dev_tools/prov_to_workbook.py"],
     "gating": False,
     "triggers": ("development/design/", "development/dev_tools/prov_to_workbook.py",
                  "development/dev_tools/workbook_io.py")},
    # Reads the list of the statements of the standard and the design record, and compares
    # the coverage in both directions with a recorded baseline. It needs rdflib only, so it
    # runs in the hook. A difference means that a decision, a passage or a statement
    # changed. A person then looks at it and records the baseline again.
    {"name": "coverage of the standard",
     "command": ["development/dev_tools/coverage_check.py", "--check"],
     "gating": False,
     "triggers": ("development/design/ontogsn-design-coverage.ttl",
                  "development/design/ontogsn-design-data.ttl",
                  "development/dev_tools/testdata/coverage_baseline.txt",
                  "development/dev_tools/coverage_check.py")},
    # The diagrams are drawn by hand, so a difference is a drawing job for a person, not a
    # broken build. It reads the drawio file and the ontologies, nothing else.
    {"name": "Graffoo diagrams",
     "command": ["development/dev_tools/graffoo_check.py", "--check"],
     "gating": False,
     "triggers": ("development/design/Graffoo Diagram.drawio", "ontology/ontogsn-main.ttl",
                  "alignments/ontogsn-align-argo.ttl", "augmentation/ontogsn-augmentation.ttl",
                  "development/design/ontogsn-design.ttl", "development/dev_tools/graffoo_check.py")},
    # The reports that the website publishes: is each one made from the files of this
    # commit? It runs no tool and compares the recorded inputs only. It does not gate,
    # because the reports workflow regenerates a stale report after the merge to main.
    {"name": "website reports current",
     "command": ["development/dev_tools/reports.py", "--check"],
     "gating": False,
     "triggers": ("ontology/ontogsn-main.ttl", "ontology/serializations/ontogsn-main.rdf",
                  "augmentation/ontogsn-augmentation.ttl", "docs/documentation/",
                  "docs/augmentation/", "docs/evaluation/", "development/dev_tools/reports.py",
                  "development/dev_tools/oops_check.py")},
    # The OWL 2 DL profile checker of the OWL API, over the ontology and the Augmentation. It
    # is the same kind of check as the reasoner check after it: it wants a JVM, it reports
    # SKIPPED and exits 0 without one, it compares with a recorded baseline, it does not gate,
    # and it stays out of the pre-commit hook. The ontology is not in OWL 2 DL today, so the
    # question is whether the violations changed.
    {"name": "OWL 2 DL profile (OWL API)",
     "command": ["development/dev_tools/profile_check.py", "--check"],
     "gating": False,
     "in_hook": False,
     "slow": True,
     "triggers": ("ontology/ontogsn-main.ttl", "augmentation/ontogsn-augmentation.ttl",
                  "development/dev_tools/testdata/profile_baseline.txt",
                  "development/dev_tools/java/", "development/dev_tools/profile_check.py")},
    # The two below reach outside Python: both want a JVM, and the second also wants the
    # build of OOPS! that reports.py makes. Both report SKIPPED and exit 0 when what they
    # need is absent, and neither gates - an ontology is not broken because a machine has no
    # Java or no build. Both stay out of the pre-commit hook: eleven seconds, and one minute
    # for OOPS!, are not what a commit should cost.
    {"name": "OWL-DL consistency (Pellet)",
     "command": ["development/dev_tools/reasoner_check.py", "--check"],
     "gating": False,
     "in_hook": False,
     "slow": True,
     "triggers": ("ontology/ontogsn-main.ttl", "ontology/example/", "development/dev_tools/testdata/",
                  "augmentation/ontogsn-augmentation.ttl", "augmentation/example/",
                  "development/dev_tools/reasoner_check.py")},
    {"name": "OOPS! pitfall scan",
     "command": ["development/dev_tools/oops_check.py", "--check"],
     "gating": False,
     "in_hook": False,
     "slow": True,
     "triggers": ("ontology/serializations/ontogsn-main.rdf", "ontology/ontogsn-main.ttl",
                  "augmentation/ontogsn-augmentation.ttl", "development/dev_tools/oops_check.py",
                  "development/dev_tools/reports.py")},
    # The front page makes each file that the repository does not store: its script,
    # docs/assets/js/og-generate.js, runs variants.py in Pyodide. This check runs the same
    # script in Pyodide under Node, and it compares each file with the file that this Python
    # makes. It wants Node and the package pyodide, it reports SKIPPED and exits 0 without
    # them, it does not gate, and it stays out of the pre-commit hook: it takes about 50
    # seconds, and the first run reads one package from a server.
    {"name": "files made in the browser",
     "command": ["development/dev_tools/browser_check.py", "--check"],
     "gating": False,
     "in_hook": False,
     "slow": True,
     "triggers": ("ontology/ontogsn-main.ttl", "augmentation/ontogsn-augmentation.ttl",
                  "ontology/shapes/ontogsn-main-shapes.ttl",
                  "augmentation/shapes/ontogsn-augmentation-shapes.ttl",
                  "docs/assets/js/og-generate.js", "docs/assets/py/",
                  "development/dev_tools/variants.py", "development/dev_tools/build.py",
                  "development/dev_tools/browser_check.py",
                  "development/dev_tools/browser_check.mjs",
                  "development/dev_tools/constraints.txt")},
]


def staged_paths():
    result = subprocess.run(["git", "diff", "--cached", "--name-only"],
                            cwd=REPO, capture_output=True, text=True)
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def changed_paths():
    """Each path that differs from the last commit: staged, not staged, or new."""
    # --no-renames gives the old path of a moved file also, because a check can read it.
    # The second command lists the new files that git does not ignore.
    paths = set()
    for command in (["git", "diff", "--name-only", "--no-renames", "HEAD"],
                    ["git", "ls-files", "--others", "--exclude-standard"]):
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True)
        paths.update(line.strip() for line in result.stdout.splitlines() if line.strip())
    return sorted(paths)


def run_check(check):
    """Run one check, and return its exit code, its output and its duration.

    The output of the script and its errors are one stream, in the order the script wrote
    them, so that main() can print the checks one after another.
    """
    start = time.time()
    result = subprocess.run([sys.executable] + list(check["command"]), cwd=REPO,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return result.returncode, result.stdout, time.time() - start


# --- the result store ---------------------------------------------------------
# A check that passed is not run again while its inputs are the same. The store keeps the
# output of the check with a key, and the key is a checksum of the inputs: the command,
# the versions of Python and of the packages, and the content of each file that the check
# can read. A check that fails, and a check that prints SKIPPED, is never stored.
#
# The triggers of a check do not name every file that it reads, so READS names the folders.
# The names come from a record of the files that each check opened. Every check also reads
# development/dev_tools/. A check with no entry reads the whole repository, which is the
# safe answer for a new check.
EVERYTHING = ("",)
READS = {
    "derived serializations": ("ontology/", "augmentation/"),
    "separated serializations": ("ontology/",),
    "shapes files of the sections": ("ontology/",),
    "serializations of the Augmentation": ("ontology/", "augmentation/"),
    "files made on request": ("ontology/", "augmentation/"),
    "layout of the components": ("ontology/", "augmentation/", "alignments/"),
    "stored queries verified": ("ontology/", "augmentation/", "development/design/",
                                "docs/playground/"),
    "Playground copy": ("ontology/", "docs/"),
    "version fields and rule counts agree": EVERYTHING,
    "alignment files name terms that exist": ("ontology/", "augmentation/", "alignments/"),
    "version graph": ("ontology/", "augmentation/", "alignments/", "development/design/",
                      "docs/assets/"),
    "counts in the documents": EVERYTHING,
    "links of the website": EVERYTHING,
    "fixtures validate against the shapes": ("ontology/",),
    "Augmentation runs and validates": ("ontology/", "augmentation/"),
    "design records of the Augmentation and the alignment": (
        "ontology/", "augmentation/", "alignments/", "development/design/"),
    "design record": ("ontology/", "development/design/"),
    "generated design record": ("ontology/", "augmentation/", "development/design/"),
    "workbook of the design record": ("development/design/",),
    "coverage of the standard": ("development/design/",),
    "Graffoo diagrams": ("ontology/", "augmentation/", "alignments/", "development/design/"),
    "website reports current": ("ontology/", "augmentation/", "docs/augmentation/",
                                "docs/documentation/", "docs/evaluation/"),
    "OWL 2 DL profile (OWL API)": ("ontology/", "augmentation/"),
    "OWL-DL consistency (Pellet)": ("ontology/", "augmentation/", "alignments/"),
    "OOPS! pitfall scan": ("ontology/", "augmentation/"),
    "files made in the browser": ("ontology/", "augmentation/", "docs/assets/js/",
                                  "docs/assets/py/"),
}
ALWAYS_READ = ("development/dev_tools/",)
NOT_INPUTS = {".git", "__pycache__", ".ruff_cache", ".mypy_cache", ".claude", "node_modules"}
PACKAGES = ("rdflib", "pyparsing", "pyshacl", "pyoxigraph", "owlready2", "openpyxl")
# A stored result is used for one day. A check can depend on something that is not a file
# of the repository, for example the date or a JVM.
STORE_SECONDS = 24 * 60 * 60


class Store:
    """The results of the checks that passed, in a file of the git folder."""

    def __init__(self):
        found = subprocess.run(["git", "rev-parse", "--git-path", "ontogsn-check-store.json"],
                               cwd=REPO, capture_output=True, text=True)
        self.path = os.path.join(REPO, found.stdout.strip()) if found.returncode == 0 else None
        self.results = {}
        if self.path and os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as handle:
                    self.results = json.load(handle)
            except (OSError, ValueError):
                self.results = {}
        self.files = None
        self.checksums = {}
        self.environment = [sys.version] + [self.version(name) for name in PACKAGES]

    @staticmethod
    def version(package):
        try:
            return package + " " + importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            return package + " -"

    def all_files(self):
        if self.files is None:
            self.files = []
            for folder, folders, names in os.walk(REPO):
                folders[:] = sorted(f for f in folders if f not in NOT_INPUTS)
                for name in sorted(names):
                    relative = os.path.relpath(os.path.join(folder, name), REPO)
                    self.files.append(relative.replace(os.sep, "/"))
        return self.files

    def checksum(self, relative):
        if relative not in self.checksums:
            try:
                with open(os.path.join(REPO, relative), "rb") as handle:
                    self.checksums[relative] = hashlib.sha256(handle.read()).hexdigest()
            except OSError:
                self.checksums[relative] = "-"
        return self.checksums[relative]

    def key(self, check):
        """The checksum of all that the check can read. Call it before the check runs."""
        # A document in development/dev_tools/ is no input of a script, so a change of the
        # README there does not make each check run again.
        reads = tuple(check["triggers"]) + READS.get(check["name"], EVERYTHING)
        inputs = [(f, self.checksum(f)) for f in self.all_files()
                  if f.startswith(reads)
                  or (f.startswith(ALWAYS_READ) and not f.endswith(".md"))]
        text = json.dumps([check["command"], self.environment, inputs])
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def get(self, check, key):
        """The stored output of the check, or None if the check has to run."""
        entry = self.results.get(check["name"])
        if entry and entry["key"] == key and time.time() - entry["time"] < STORE_SECONDS:
            return entry["output"].encode("utf-8", "surrogateescape")
        return None

    def put(self, check, key, returncode, output):
        if returncode == 0 and b"SKIPPED" not in output:
            self.results[check["name"]] = {
                "key": key, "time": time.time(),
                "output": output.decode("utf-8", "surrogateescape")}
        else:
            self.results.pop(check["name"], None)

    def save(self):
        if not self.path:
            return
        try:
            with open(self.path + ".tmp", "w", encoding="utf-8") as handle:
                json.dump(self.results, handle)
            os.replace(self.path + ".tmp", self.path)
        except OSError:
            pass                    # the store saves time only, so a run without it is correct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if any derived file is out of date")
    ap.add_argument("--staged", action="store_true",
                    help="only run the checks affected by the staged changes")
    ap.add_argument("--changed", action="store_true",
                    help="only run the checks affected by the files that differ from the "
                         "last commit: staged, not staged, or new")
    ap.add_argument("--fix", action="store_true",
                    help="regenerate the derived files first: build.py, "
                         "build_separated.py, build_full.py and build_augmentation.py, write the copies "
                         "at the old paths: layout_check.py, build "
                         "the workbook of the design record: prov_to_workbook.py, and correct "
                         "the counts in the documents: doc_counts.py")
    ap.add_argument("--no-check", action="store_true",
                    help="with --fix or --verify: stop after these scripts, and run no check")
    ap.add_argument("--verify", action="store_true",
                    help="execute the stored queries and record the outcome first: "
                         "query_check.py, then prov_inventory.py")
    ap.add_argument("--fast", action="store_true",
                    help="leave out the profile check, the reasoner check and the OOPS! "
                         "scan. They take the most time, and they do not gate")
    ap.add_argument("--quiet", action="store_true",
                    help="print one line for a check or a script that passes, and the "
                         "full output only for one that fails")
    ap.add_argument("--no-store", action="store_true",
                    help="run each check, also one that passed before with the same "
                         "inputs. This is the default if the variable CI is set")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1),
                    help="how many checks run at the same time (default: the number of "
                         "processors, 8 at most). The scripts of --fix and --verify always "
                         "run one after another")
    args = ap.parse_args()
    if args.staged and args.changed:
        ap.error("--staged and --changed select the checks in two ways. Pass one of them")

    checks = [c for c in CHECKS if not (args.fast and c.get("slow"))]
    if args.staged:
        paths = staged_paths()
        checks = [c for c in checks
                  if c.get("in_hook", True) and any(p.startswith(c["triggers"]) for p in paths)]
        if not checks:
            print(f"{len(paths)} staged file(s), none affecting a derived artefact")
            return
    elif args.changed:
        paths = changed_paths()
        checks = [c for c in checks if any(p.startswith(c["triggers"]) for p in paths)]
        if not checks:
            print(f"{len(paths)} changed file(s), none affecting a derived artefact")
            return

    # The order is: the generators, then the --verify scripts, then the fixes that read
    # what the --verify scripts wrote.
    steps = []
    if args.fix:
        steps += [("regenerate", c, c["fix"]) for c in checks
                  if "fix" in c and not c.get("fix_last")]
    if args.verify:
        steps += [("verify and record", c, c["verify"]) for c in checks if "verify" in c]
    if args.fix:
        steps += [("regenerate", c, c["fix"]) for c in checks
                  if "fix" in c and c.get("fix_last")]
    for verb, check, command in steps:
        if args.quiet:
            began = time.time()
            result = subprocess.run([sys.executable] + command, cwd=REPO,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode == 0:
                print(f"  done    {time.time() - began:4.0f} s  {verb}: {check['name']}")
            else:
                print(f"\n{'=' * 72}\n  {verb}: {check['name']}\n{'=' * 72}")
                sys.stdout.flush()
                sys.stdout.buffer.write(result.stdout)
                sys.stdout.buffer.flush()
        else:
            print(f"\n{'=' * 72}\n  {verb}: {check['name']}\n{'=' * 72}")
            result = subprocess.run([sys.executable] + command, cwd=REPO)
        if result.returncode != 0:
            # a generator that refuses to write has found a real problem in its source,
            # and a query that fails must be seen before anything records it
            sys.exit(f"\n{command[0]} failed - nothing was checked")

    if args.no_check:
        if not steps:
            sys.exit("--no-check needs --fix or --verify")
        print("\n  --no-check: {} script(s) ran, and no check".format(len(steps)))
        return

    # The checks read the repository and write nothing into it, so they run at the same
    # time. Each result is printed in the order of CHECKS, when the check before it is done.
    #
    # The keys of the store are made here, after the scripts of --fix and --verify and
    # before a check starts, so that a key is of the files that the check reads.
    failures, stale = [], False
    start = time.time()
    store = None if args.no_store or os.environ.get("CI") else Store()
    keys = {c["name"]: store.key(c) for c in checks} if store else {}
    stored = {c["name"]: store.get(c, keys[c["name"]]) for c in checks} if store else {}
    reused = 0
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = [None if stored.get(check["name"]) is not None
                   else pool.submit(run_check, check) for check in checks]
        for check, future in zip(checks, results):
            name = check["name"]
            if future is None:
                returncode, output, took = 0, stored[name], "stored"
                reused += 1
            else:
                returncode, output, seconds = future.result()
                took = f"{seconds:.0f} s"
                if store:
                    store.put(check, keys[name], returncode, output)
            if args.quiet and returncode == 0:
                print(f"  ok      {took:>6}  {name}")
            else:
                print(f"\n{'=' * 72}\n  {name}  ({took})\n{'=' * 72}")
                sys.stdout.flush()
                sys.stdout.buffer.write(output)
                sys.stdout.buffer.flush()
            if returncode != 0:
                failures.append((name, check["gating"]))
                stale = stale or "fix" in check
    elapsed = time.time() - start
    if store:
        store.save()

    print(f"\n{'=' * 72}")
    if steps:
        flags = [flag for flag, on in (("--fix", args.fix), ("--verify", args.verify)) if on]
        print(f"  {' and '.join(flags)} ran before the checks. Stage any file that changed.")
    print(f"  {len(checks)} check(s) in {elapsed:.0f} s"
          + (f": {reused} from the store, because their inputs are the same. "
             "To run each check, pass --no-store" if reused else ""))
    if not failures:
        print(f"  {len(checks)} check(s) passed - everything is current and consistent")
        return
    for name, gating in failures:
        print(f"  {'FAILED  ' if gating else 'needs a look:  '}{name}")
    if stale and not args.fix:
        print("  To regenerate the derived files, run:\n"
              "      python development/dev_tools/check_all.py --fix")
    failed = {name for name, _ in failures}
    if not args.verify and any("verify" in c and c["name"] in failed for c in checks):
        print("  To execute the stored queries and record the result, run:\n"
              "      python development/dev_tools/check_all.py --fix --verify")
    if args.strict and any(gating for _, gating in failures):
        sys.exit(1)


if __name__ == "__main__":
    main()
