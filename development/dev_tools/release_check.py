# -*- coding: utf-8 -*-
"""Make sure that every place that states a version or a rule count agrees.

    python development/dev_tools/release_check.py            # report, exit 1 on a disagreement
    python development/dev_tools/release_check.py --check    # the same, the form check_all.py calls
    python development/dev_tools/release_check.py --online   # after a release: also Zenodo and upstream
    python development/dev_tools/release_check.py --online --no-upstream   # the same, without upstream

It also makes sure that each CHANGELOG entry under the version protocol of
development/README.md states the version part that it moves, and that the part agrees with
the step between the two version numbers.

A release writes the same number into many files: the ontology header, CITATION.cff, the
CHANGELOG tables, the release nodes of the design records, the augmentation, the website.
This script reads those places and compares them. It writes nothing.

A disagreement fails the check. A note does not: it marks a place that legitimately lags
behind a release, such as the alignment, which a person checks again after each ontology
release, and the website pages that show the output of a report.

With --online, the script also asks three hosts, as the last step of a release (see the
checklist in development/README.md, "Releases"). It asks Zenodo for the newest version of the
record of the framework, and it compares that version with the version of the framework in
docs/assets/versions/ontogsn-versions.ttl, if the release moves the major number of a
component. It asks the two remotes of this clone, origin and upstream, for their branch
main and their tags, and it compares them. With --no-upstream, it leaves this comparison
out: the weekly job of reports.yml passes the option, because upstream can be behind origin
between two releases. It asks w3id.org for the version IRI of the
ontology and of the Augmentation, which answer when the tag of the version exists. It also
asks for the IRI of each alignment file, which answers when its rule at w3id.org exists. check_all.py and the pre-commit hook do not pass
--online, because a check of each commit must not depend on a network or on a release.

The fields are single header lines, so the script reads them with regular expressions. It
parses no graph, so it costs well under a second in the pre-commit hook.
"""
import argparse
import glob
import io
import json
import os
import re
import subprocess
import sys
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ONTOLOGY = "ontology/ontogsn-main.ttl"
# the name of the ontology of the GSN standard; "OntoGSN" alone is the framework
MAIN_NAME = "OntoGSN-Main"
SHAPES_FULL = "ontology/shapes/ontogsn-main-shapes.ttl"
AUGMENTATION = "augmentation/ontogsn-augmentation.ttl"
AUGMENTATION_SHAPES = "augmentation/shapes/ontogsn-augmentation-shapes.ttl"
AUGMENTATION_README = "augmentation/README.md"
ALIGNMENT = "alignments/ontogsn-align.ttl"
# one file for each aligned model; ALIGNMENT imports them, and each has its own version
ALIGNMENT_SACM = "alignments/ontogsn-align-sacm.ttl"
ALIGNMENT_PARTS = sorted(["alignments/ontogsn-align-argo.ttl", "alignments/ontogsn-align-aif.ttl",
                          "alignments/ontogsn-align-amo.ttl", ALIGNMENT_SACM])
CITATION = "CITATION.cff"
CHANGELOG = "CHANGELOG.md"
RELEASES_PAGE = "docs/_pages/releases.md"
FRONT_PAGE = "docs/index.html"
RULES_DIR = "ontology/queries/rules"

# The versions of the framework and of its components, and the Zenodo record of the
# framework. The number is the one of the DOI 10.5281/zenodo.17808330, which stands for
# every version of the record.
VERSION_GRAPH = "docs/assets/versions/ontogsn-versions.ttl"
ZENODO_RECORD = "17808330"
ZENODO_LATEST = "https://zenodo.org/api/records/{}/versions/latest".format(ZENODO_RECORD)
# a component of the version graph, and its name in the headings of the CHANGELOG
GRAPH_COMPONENTS = {"main": "Ontology", "augmentation": "Augmentation",
                    "alignments": "Alignment", "design": "Design record"}
# the two remotes of development/README.md, "Releases", by their names in a clone
WORK_REMOTE, RELEASE_REMOTE = "origin", "upstream"

# the design records that hold a gsndesign:FormalGraph node per described file
DESIGN_RECORDS = (
    "development/design/ontogsn-design-data.ttl",
    "development/design/ontogsn-augmentation-design.ttl",
    "development/design/ontogsn-align-design.ttl",
)

# The files that state the number of SWRL rules of the core ontology. The augmentation
# README is not here: it counts the augmentation's own rules.
RULE_COUNT_FILES = (
    "README.md",
    "alignments/README.md",
    "development/design/README.md",
    "development/dev_tools/README.md",
    "docs/_pages/tutorial.md",
    "ontology/queries/README.md",
    "ontology/shapes/README.md",
)
RULE_COUNT_PATTERNS = (r"\b(\d+)\s+SWRL rules\b", r"\bof (\d+) rules fired\b",
                       r"\bthe (\d+) rule queries\b")

# Pages that show the output of a report or of a run. They follow a release, so a
# difference here is a note.
LAGGING_PAGES = (
    # the Evaluation page reads the versions of its reports from the data file of the website
    ("docs/_data/counts.json", r'"(?:oops|foops)_ontology_version": "(\d+\.\d+(?:\.\d+)?)"'),
    ("docs/_pages/tutorial.md", r"comes from OntoGSN-Main (\d+\.\d+(?:\.\d+)?)"),
)

# the component rows of the CHANGELOG that have a "## <name> <version>" heading
CHANGELOG_HEADINGS = {
    "Ontology": "Ontology",
    "SHACL shapes": "SHACL shapes",
    "Augmentation, and its shapes": "Augmentation",
    "Design record": "Design record",
}


def read(path):
    return io.open(os.path.join(REPO, path), encoding="utf-8").read()


def first(pattern, text, flags=0):
    match = re.search(pattern, text, flags)
    return match.group(1) if match else None


def version_info(path):
    """The first owl:versionInfo of a file, which is the one in its ontology header."""
    return first(r'owl:versionInfo\s+"([^"]+)"', read(path))


def formal_graphs(path):
    """(node, version, described path) for each gsndesign:FormalGraph node of a record."""
    found = []
    blocks = re.split(r"\n(?=\S+\s*\n\s+a gsndesign:FormalGraph\b)", read(path))
    for block in blocks[1:]:
        block = block.split("\n\n")[0]
        found.append((block.split()[0],
                      first(r'owl:versionInfo\s+"([^"]+)"', block),
                      first(r'gsndesign:path\s+"([^"]+)"', block),
                      first(r'rdfs:label\s+"([^"]+)"', block)))
    return found


def table_rows(text, header):
    """The cell lists of the Markdown table whose header row starts with `header`."""
    rows, inside = [], False
    for line in text.splitlines():
        if line.startswith(header):
            inside = True
            continue
        if inside:
            if not line.startswith("|"):
                break
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not set(cells[0]) <= set(":- "):
                rows.append(cells)
    return rows


class Report:
    def __init__(self):
        self.errors, self.notes, self.passed = [], [], 0

    def same(self, what, found, expected, where, note=False):
        if found == expected:
            self.passed += 1
            return
        line = "{}: {} says {}, expected {}".format(
            where, what, "nothing" if found is None else repr(found), repr(expected))
        (self.notes if note else self.errors).append(line)

    def holds(self, condition, line):
        if condition:
            self.passed += 1
        else:
            self.errors.append(line)


def ontology_header(text):
    """The block of the ontology node: from its declaration to the `.` before an empty line."""
    match = re.search(r"^<https://w3id\.org/OntoGSN/ontology>\s+(?:rdf:type|a)\s+owl:Ontology\b"
                      r".*?\.[ \t]*\r?\n(?=[ \t]*\r?\n|\Z)", text, re.M | re.S)
    return match.group(0) if match else ""


def check_ontology(report):
    header = ontology_header(read(ONTOLOGY))
    version = first(r'owl:versionInfo\s+"([^"]+)"', header)
    issued = first(r'terms:issued\s+"([^"]+)"', header)
    modified = first(r'terms:modified\s+"([^"]+)"', header)
    report.holds(version is not None, ONTOLOGY + ": the header has no owl:versionInfo")
    if version is None:
        return None, None

    # The ontology has the name OntoGSN-Main. OntoGSN is the name of the framework, as the
    # section "Names" of development/README.md states.
    report.same("dc:title", first(r'dc:title\s+"([^"]+)"', header), MAIN_NAME, ONTOLOGY)
    report.holds((MAIN_NAME + " (Version ") in header,
                 "{}: terms:bibliographicCitation does not name {}".format(ONTOLOGY, MAIN_NAME))
    # A citation names the component, and then the framework with its calendar version,
    # because the Zenodo record holds the framework.
    framework = framework_version()
    for path, text in ((ONTOLOGY, header), (AUGMENTATION, read(AUGMENTATION))):
        report.same("the version of the framework in terms:bibliographicCitation",
                    first(r'terms:bibliographicCitation\s+"[^"]*In OntoGSN \(Version ([^)]+)\)', text),
                    framework, path)
    report.same("owl:versionIRI", first(r"owl:versionIRI\s+<([^>]+)>", header),
                "https://w3id.org/OntoGSN/ontology/" + version, ONTOLOGY)
    report.same("the version in terms:bibliographicCitation",
                first(r'terms:bibliographicCitation\s+"[^"]*?\(Version ([^)]+)\)', header),
                version, ONTOLOGY)
    prior = first(r"owl:priorVersion\s+<([^>]+)>", header)
    report.holds(prior is not None and not prior.endswith("/" + version),
                 "{}: owl:priorVersion is {}, which is not an earlier version than {}".format(
                     ONTOLOGY, prior, version))
    report.holds(issued is not None and modified is not None and modified >= issued,
                 "{}: terms:modified {} is before terms:issued {}".format(
                     ONTOLOGY, modified, issued))

    cff = read(CITATION)
    # CITATION.cff cites the framework, so it has the name and the version of the framework
    report.same("title", first(r'^title:\s*"?([^"\n]+)"?', cff, re.M), "OntoGSN", CITATION)
    report.same("version", first(r'^version:\s*"?([^"\n]+)"?', cff, re.M), framework, CITATION)
    report.same("date-released", first(r'^date-released:\s*"?([^"\n]+)"?', cff, re.M),
                issued, CITATION)

    report.same("gsnaug:augmentedOntoGSNVersion",
                first(r'gsnaug:augmentedOntoGSNVersion\s+"([^"]+)"', read(AUGMENTATION)),
                version, AUGMENTATION)
    report.same('"Written against OntoGSN-Main"',
                first(r"Written against \*\*OntoGSN-Main ([^*]+)\*\*", read(AUGMENTATION_README)),
                version, AUGMENTATION_README)
    report.same("the version in the citation",
                first(r"OntoGSN \(Version ([^)]+)\)", read(FRONT_PAGE)), framework, FRONT_PAGE)
    report.holds(re.search(r"\|\s*Ontology\s*\|\s*\[" + re.escape(version) + r"\]",
                           read(RELEASES_PAGE)) is not None,
                 "{}: no row for ontology {}".format(RELEASES_PAGE, version))

    # The alignment is checked by a person after each ontology release, and the annotation
    # records the release of the last check. A difference is the signal to check again.
    # Each alignment file states the annotation, because each can be loaded alone.
    for path in [ALIGNMENT] + ALIGNMENT_PARTS:
        report.same("gsnalign:alignedOntoGSNVersion",
                    first(r'gsnalign:alignedOntoGSNVersion\s+"([^"]+)"', read(path)),
                    version, path, note=True)
    for path, pattern in LAGGING_PAGES:
        for found in re.findall(pattern, read(path)):
            report.same("the ontology version", found, version, path, note=True)
    return version, issued


def check_components(report):
    report.same("owl:versionInfo", version_info(AUGMENTATION_SHAPES),
                version_info(AUGMENTATION), AUGMENTATION_SHAPES)
    # The SACM file maps terms of the Augmentation, so it also records that version. As for
    # the ontology version, a difference is a note: a person checks the file again.
    report.same("gsnalign:alignedAugmentationVersion",
                first(r'gsnalign:alignedAugmentationVersion\s+"([^"]+)"', read(ALIGNMENT_SACM)),
                version_info(AUGMENTATION), ALIGNMENT_SACM, note=True)


def check_changelog(report, version, issued):
    text = read(CHANGELOG)
    components = table_rows(text, "| Component | Version | File |")
    report.holds(bool(components), CHANGELOG + ": no component table")
    for name, stated, path in components:
        path = path.strip("`")
        report.same("the component table, row " + name, stated, version_info(path), CHANGELOG)
        heading = CHANGELOG_HEADINGS.get(name)
        if heading:
            own = r"^## " + re.escape(heading) + " " + re.escape(stated) + r"\b"
            # a shapes release that ships with an ontology release is named in its heading
            joint = r"^## Ontology .* shapes " + re.escape(stated) + r"\b"
            report.holds(
                re.search(own, text, re.M) is not None
                or (name == "SHACL shapes" and re.search(joint, text, re.M) is not None),
                '{}: no "## {} {}" entry'.format(CHANGELOG, heading, stated))

    releases = table_rows(text, "| Ontology | Date | Shapes | Breaking |")
    report.holds(bool(releases), CHANGELOG + ": no release table")
    if releases and version:
        newest = releases[0]
        report.same("the first row of the release table", newest[0], version, CHANGELOG)
        report.same("the date of that row", newest[1], issued, CHANGELOG)
        shapes = version_info(SHAPES_FULL)
        report.holds(shapes in re.findall(r"\d+\.\d+(?:\.\d+)?", newest[2]),
                     "{}: the release table row {} does not name shapes {}".format(
                         CHANGELOG, newest[0], shapes))


# The version protocol of development/README.md, section "Releases", applies from these
# versions on. Each CHANGELOG entry of such a version states the part that moved, in a line
# "Version part: minor." and, for shapes that ship with an ontology release, "Shapes: minor.".
PROTOCOL_FROM = {
    "Ontology": (1, 4, 0),
    "SHACL shapes": (1, 3, 0),
    "Augmentation": (0, 7, 0),
    "Alignment": (0, 1, 1),
    "Design record": (1, 5, 0),
}
PARTS = ("major", "minor", "patch")


def version_tuple(text):
    numbers = [int(n) for n in text.split(".")]
    return tuple(numbers + [0] * (3 - len(numbers)))


def moved_parts(new, old):
    """The parts that the step from `old` to `new` can name. While the major number is 0,
    a major change moves the minor number, so that step can name either."""
    for index, part in enumerate(PARTS):
        if new[index] != old[index]:
            if old[0] == 0 and part == "minor":
                return {"major", "minor"}
            return {part}
    return set()


def changelog_entries(text):
    """(component, version, shapes version or None, body) for each "## " entry."""
    entries = []
    pieces = re.split(r"^## ", text, flags=re.M)[1:]
    for piece in pieces:
        heading, _, body = piece.partition("\n")
        for name in PROTOCOL_FROM:
            match = re.match(re.escape(name) + r" (\d+\.\d+(?:\.\d+)?)\b", heading)
            if match:
                shapes = first(r"\bshapes (\d+\.\d+(?:\.\d+)?)\b", heading)
                entries.append((name, match.group(1), shapes, body))
    return entries


def check_version_parts(report):
    entries = changelog_entries(read(CHANGELOG))
    # every version of each component, newest first, from the own and the joint headings
    history = {name: [] for name in PROTOCOL_FROM}
    for name, version, shapes, _ in entries:
        history[name].append(version)
        if shapes and shapes not in history["SHACL shapes"]:
            history["SHACL shapes"].append(shapes)

    def expected(name, version):
        versions = history[name]
        older = versions[versions.index(version) + 1:]
        if not older:
            return None
        return moved_parts(version_tuple(version), version_tuple(older[0]))

    for name, version, shapes, body in entries:
        checks = [(name, version, first(r"^Version part: (\w+)\.", body, re.M))]
        if shapes:
            checks.append(("SHACL shapes", shapes, first(r"^Version part: \w+\. Shapes: (\w+)\.", body, re.M)))
        for component, stated_version, stated in checks:
            if version_tuple(stated_version) < PROTOCOL_FROM[component]:
                continue
            parts = expected(component, stated_version)
            where = "{}: the entry of {} {}".format(CHANGELOG, component, stated_version)
            report.holds(stated in PARTS, where + " states no version part")
            if stated in PARTS and parts:
                report.holds(stated in parts, "{} states the part {}, but the number moved as {}".format(
                    where, stated, " or ".join(sorted(parts))))


def check_design_records(report):
    for record in DESIGN_RECORDS:
        nodes = formal_graphs(record)
        report.holds(bool(nodes), record + ": no gsndesign:FormalGraph node")
        described = {}
        for node, stated, path, label in nodes:
            # a vendored copy of somebody else's ontology carries their version scheme
            if path and "/vendor/" in path:
                continue
            report.holds(stated is not None and node.endswith("-" + stated),
                         "{}: {} has owl:versionInfo {}".format(record, node, stated))
            report.holds(stated is not None and label is not None and label.endswith(stated),
                         '{}: {} has the label "{}" and owl:versionInfo {}'.format(
                             record, node, label, stated))
            if path:
                described.setdefault(path, set()).add(stated)
        # one node per file is the current release; older ones stay for retired decisions
        for path, stated in sorted(described.items()):
            if os.path.isfile(os.path.join(REPO, path)):
                current = version_info(path)
                report.holds(current in stated,
                             "{}: no release node for {} at its version {} (found {})".format(
                                 record, path, current,
                                 ", ".join(sorted(str(s) for s in stated))))


def check_rule_counts(report):
    rules = len(re.findall(r"\brdf:type\s+swrl:Imp\b", read(ONTOLOGY)))
    files = len(glob.glob(os.path.join(REPO, RULES_DIR, "*.rq")))
    report.same("the number of *.rq files", files, rules, RULES_DIR)
    for path in RULE_COUNT_FILES:
        text = read(path)
        for pattern in RULE_COUNT_PATTERNS:
            for found in re.findall(pattern, text):
                report.same("the number of SWRL rules", int(found), rules, path)
    return rules


def framework_version():
    """The newest version of the framework in the version graph, or None."""
    releases = framework_releases()
    return releases[0][0] if releases else None


def framework_releases(text=None):
    """[(version of the framework, {name in the CHANGELOG: version of the component})], newest
    first, from the version graph, or from the text of another revision of it."""
    found = []
    for block in re.split(r"\n\s*\n", read(VERSION_GRAPH) if text is None else text):
        version = first(r"^ver:ontogsn-(\d{4}\.\d+\.\d+)\b", block, re.M)
        if not version:
            continue
        parts = {GRAPH_COMPONENTS[key]: number
                 for key, number in re.findall(r"\bver:([a-z]+)-(\d+\.\d+(?:\.\d+)?)\b", block)
                 if key in GRAPH_COMPONENTS}
        found.append((version, parts))
    return sorted(found, key=lambda release: version_tuple(release[0]), reverse=True)


def highest_part(release, before):
    """The highest version part that a component moves in a release of the framework, and
    the components of the release without an entry that states a part."""
    stated = {(name, version): first(r"^Version part: (\w+)\.", body, re.M)
              for name, version, _, body in changelog_entries(read(CHANGELOG))}
    moved = [(name, version) for name, version in sorted(release[1].items())
             if not before or before[1].get(name) != version]
    parts = [stated.get(key) for key in moved]
    unknown = ["{} {}".format(*key) for key, part in zip(moved, parts) if part not in PARTS]
    known = [part for part in parts if part in PARTS]
    return (min(known, key=PARTS.index) if known else None), unknown


def check_zenodo(report):
    """A release of the framework that moves the major number of a component has a Zenodo
    copy. One copy is an exception to the rule: the one of the release that the paper states,
    which a person adds when the paper is submitted."""
    releases = framework_releases()
    report.holds(bool(releases), VERSION_GRAPH + ": no version of the framework")
    if not releases:
        return
    newest, before = releases[0], (releases[1] if len(releases) > 1 else None)
    part, unknown = highest_part(newest, before)
    for name in unknown:
        report.notes.append("{}: no entry with a version part for {}".format(CHANGELOG, name))
    try:
        request = urllib.request.Request(ZENODO_LATEST, headers={
            "User-Agent": "release_check", "Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as answer:
            record = json.load(answer)
    except (OSError, ValueError) as error:
        report.errors.append("{} did not answer ({})".format(ZENODO_LATEST, type(error).__name__))
        return
    archived = (record.get("metadata") or {}).get("version")
    where = "the newest version of the Zenodo record {}".format(ZENODO_RECORD)
    if part == "major":
        # the copy of the framework has the version of the framework
        report.same("the version", archived, newest[0], where)
    else:
        report.notes.append("{} is {}. OntoGSN {} moves no major number, so it needs no copy"
                            .format(where, archived, newest[0]))


def remote_refs(remote):
    """{name of the branch main or of a tag: commit} of a remote, or None with the reason."""
    done = subprocess.run(["git", "ls-remote", "--heads", "--tags", remote],
                          cwd=REPO, capture_output=True, text=True)
    if done.returncode:
        return None, (done.stderr.strip().splitlines() or ["no answer"])[-1]
    refs = {}
    for line in done.stdout.splitlines():
        commit, _, name = line.partition("\t")
        # "^{}" is the commit behind an annotated tag, and that is the one to compare
        if name == "refs/heads/main" or name.startswith("refs/tags/"):
            refs[name[:-3] if name.endswith("^{}") else name] = commit
    return refs, None


def check_upstream(report):
    """After a release, upstream has the branch main and the tags of origin."""
    work, why = remote_refs(WORK_REMOTE)
    release, why_not = remote_refs(RELEASE_REMOTE)
    for remote, refs, reason in ((WORK_REMOTE, work, why), (RELEASE_REMOTE, release, why_not)):
        report.holds(refs is not None, "the remote {} did not answer: {}".format(remote, reason))
    if work is None or release is None:
        return
    for name in sorted(work):
        short = name.replace("refs/heads/", "the branch ").replace("refs/tags/", "the tag ")
        report.same(short, release.get(name, None) and release[name][:7], work[name][:7],
                    "the remote " + RELEASE_REMOTE)


def answers(iri):
    """Does the IRI answer 200, to a request for Turtle?"""
    request = urllib.request.Request(iri, headers={"Accept": "text/turtle",
                                                   "User-Agent": "release_check"})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.status == 200
    except (OSError, ValueError):
        return False


def check_iris(report):
    """After a release, the version IRI of the ontology and of the Augmentation answers,
    because the tag of the version exists. The IRI of each alignment file answers, because
    its rule at w3id.org exists."""
    for path in (ONTOLOGY, AUGMENTATION):
        iri = first(r"owl:versionIRI\s+<([^>]+)>", read(path))
        report.holds(iri is not None and answers(iri),
                     "{}: the version IRI {} does not answer 200".format(path, iri))
    for path in ALIGNMENT_PARTS:
        iri = first(r"^<(https://w3id\.org/OntoGSN/alignment/[^>]+)>", read(path), re.M)
        report.holds(iri is not None and answers(iri),
                     "{}: the ontology IRI {} does not answer 200".format(path, iri))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="accepted for symmetry with the other checks; the script never writes")
    ap.add_argument("--online", action="store_true",
                    help="after a release: also compare the newest Zenodo version with the "
                         "version of the framework, the remote upstream with origin, and "
                         "the IRIs with what w3id.org answers")
    ap.add_argument("--no-upstream", action="store_true",
                    help="with --online: leave out the comparison of the remote upstream "
                         "with origin")
    args = ap.parse_args()
    if args.no_upstream and not args.online:
        ap.error("--no-upstream needs --online")

    report = Report()
    version, issued = check_ontology(report)
    check_components(report)
    check_changelog(report, version, issued)
    check_version_parts(report)
    check_design_records(report)
    rules = check_rule_counts(report)
    if args.online:
        check_zenodo(report)
        if not args.no_upstream:
            check_upstream(report)
        check_iris(report)

    for line in report.notes:
        print("note: " + line)
    for line in report.errors:
        print("DISAGREES: " + line)
    print("ontology {}, {} SWRL rules: {} comparison(s) agree, {} disagree, {} note(s)".format(
        version, rules, report.passed, len(report.errors), len(report.notes)))
    if report.errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
