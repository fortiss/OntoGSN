# -*- coding: utf-8 -*-
"""Print each place of a term, of a query or rule ID, or of a node of the design record.

    python development/dev_tools/where.py gsn:Goal
    python development/dev_tools/where.py RQ-GSN-top_goals --group queries
    python development/dev_tools/where.py "Context Scope" --count

What it accepts:
  a prefixed name      gsn:Goal, gsnaug:Issue, gsnalign:layer, gsndesign:section
  a full IRI           https://w3id.org/OntoGSN/ontology#Goal
  a bare local name    Goal, inContextOf. If two namespaces declare it, each one is printed.
  a query or rule ID   RQ-GSN-top_goals, RL-AUG-invalid_support
  the name of a rule   "Context Scope", which is the rdfs:label of the SWRL rule
  a node of a record   dd-0125, st-0094, why-0012, src-0021, aug-dd-0027, std-0136

The prefixes come from the @prefix lines of the sources, of the shapes and of the records.
A file of RDF also uses its own @prefix and PREFIX lines, so ':Goal' matches in a file that
binds the empty prefix to the namespace of the term.

What matches. The match is exact: gsn:Goal matches neither gsn:GoalStructure nor gsn:AwayGoal.
  a term     the prefixed name and the full IRI, each with a boundary on its two sides. The
             bare local name matches in three places only: between quotation marks or after
             a namespace object (GSN.Goal) in a script, and as one part of a
             gsndesign:structuralKey ("top|domain|Goal") in a record. Such a place carries
             the mark [bare], because the bare name does not state its namespace.
             --loose also matches the bare name as a word in each file, with the mark [loose].
  an ID      the ID with a boundary, and the file of the ID. For a rule, also its name.
  a rule     the name as a phrase, but not inside the longer name of a second rule
             ("Context Scope" does not match "Context Scope Inheritance"), and the ID.
  a node     the name with a boundary: dd-0027 does not match aug-dd-0027.

The groups, in the order of the output. A group with no place is not printed.
  declaration  the lines of the sources and of the shapes that state the term as a subject
  sources      each other use in the sources of the components and in the alignment files,
               and each use in ontogsn-design-sections.ttl, the file of the sections
  shapes       the SHACL shapes
  queries      the stored queries and rules, and the rows of the registries
  data         the example cases and the test data
  record       the design records, one place for each node: the statement records about the
               term, their decisions, rationales and source passages, and then each other
               node that names the term
  coverage     the statements of the standard that name it, or that quote a passage above
  tools        the scripts and the workflows
  documents    the documents, the website pages and the diagram
  generated    with --all only: the generated files and the copies

The default does not list the generated files and the copies: the folders serializations/
(but its README), docs/playground/, docs/documentation/, docs/augmentation/, docs/evaluation/,
alignments/vendor/ and .claude/, the inventory, ontogsn-design-queries.ttl, docs/_data/counts.json,
the SVG files of the diagrams, the vendored scripts of the website and the copies at the
old paths of layout_check.py. The last line states how many places that leaves out. --all
lists them. No run reads .git/, node_modules/, a binary file such as the workbook, or this
script, because its examples are no uses.

The script reads only. The exit code is 0 if a place exists, 1 if the name is found nowhere,
and 2 if the prefix is unknown.
"""
import argparse
import bisect
import difflib
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry  # noqa: E402

REPO = registry.REPO

MAIN = "ontology/ontogsn-main.ttl"
AUGMENTATION = "augmentation/ontogsn-augmentation.ttl"
VOCABULARY = "development/design/ontogsn-design.ttl"
RECORDS = ("development/design/ontogsn-design-data.ttl",
           "development/design/ontogsn-augmentation-design.ttl",
           "development/design/ontogsn-align-design.ttl")
COVERAGE = "development/design/ontogsn-design-coverage.ttl"
# the examples of this file are no uses, so a scan does not read it
THIS = "development/dev_tools/where.py"
COMPONENTS = {MAIN: "OntoGSN-Main", AUGMENTATION: "OntoGSN-Augmentation",
              VOCABULARY: "OntoGSN-Design"}

GROUPS = (
    ("declaration", "the declaration in the source"),
    ("sources", "other uses in the sources"),
    ("shapes", "the SHACL shapes"),
    ("queries", "the stored queries and rules"),
    ("data", "the example and the test data"),
    ("record", "the design record"),
    ("coverage", "the coverage of the standard"),
    ("tools", "the tools"),
    ("documents", "the documents and the website"),
    ("generated", "the generated files and the copies"),
)
# the parts of the group 'record', in the order of the output
PARTS = ("statement", "decision", "rationale", "passage", "other")
PART_TITLES = {"statement": "statement records", "decision": "decisions", "rationale": "rationales",
               "passage": "source passages", "other": "other nodes that name it"}

NEVER_FOLDERS = {".git", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache",
                 "_site", ".jekyll-cache", ".sass-cache", ".venv", "venv"}
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".icon", ".whl", ".xlsx", ".pdf", ".woff", ".woff2",
          ".ttf", ".eot", ".zip", ".jar", ".class", ".pyc", ".map", ".bkp"}
LEFT_OUT_FOLDERS = ("docs/playground/", "docs/documentation/", "docs/augmentation/", "docs/evaluation/",
                    "alignments/vendor/", ".claude/", "docs/assets/js/vendor/", "docs/assets/js/plugins/",
                    "docs/assets/js/lunr/")
LEFT_OUT_FILES = {"development/design/ontogsn-design-inventory.ttl",
                  "development/design/ontogsn-design-queries.ttl", "docs/_data/counts.json",
                  "docs/assets/js/main.min.js"}
RDF_TYPES = {".ttl", ".rq", ".sparql", ".trig", ".n3"}
CODE_TYPES = {".py", ".js", ".mjs", ".java", ".sh", ".ps1", ".yml", ".yaml", ".toml", ".cfg"}
# a bare local name matches in a file of these types
SCRIPT_TYPES = {".py", ".js", ".mjs", ".java"}
OTHER_RDF_TYPES = {".rdf", ".owl", ".jsonld", ".nt", ".xml"}

PREFIX_RE = re.compile(r"(?mi)^\s*(?:@prefix|PREFIX)\s+([\w-]*):\s*<([^>]*)>")
SUBJECT_RE = re.compile(r"(?m)^([A-Za-z][\w-]*|):([A-Za-z_][\w-]*)(?=\s)")
NODE_RE = re.compile(r"^(?:gsndesign:)?((?:aug-|align-)?(?:dd|st|why|src|std)-[\w-]+)$")
LINK_RE = re.compile(r"(prov:wasGeneratedBy|prov:generated|gsndesign:hasRationale|prov:used|"
                     r"gsndesign:quotedIn)\s+([^;\n]*)")
NAME_IN_LINK_RE = re.compile(r"gsndesign:([\w-]+)")
TEXT_PROPERTIES = ("gsndesign:statementText", "gsndesign:naturalLanguage", "gsndesign:rationaleText",
                   "gsndesign:quotedText", "gsndesign:passageText", "rdfs:label", "dc:title")
BEFORE = r"(?<![\w-])"
AFTER = r"(?![\w-])"
CUT = 110
# the @prefix and PREFIX lines of a file are in its first characters
HEAD = 6000
# the forms of a match that do not state the namespace
WEAK = ("bare", "key", "loose")
WORD_RE = re.compile(r"[\w-]")
LOOSE_RE = re.compile(r"[\w:-]")
NEWLINE_RE = re.compile("\n")

_texts = {}


def read_text(path):
    """The text of a file of the repository, as UTF-8. Each file is read one time."""
    if path not in _texts:
        with open(os.path.join(REPO, *path.split("/")), "rb") as handle:
            _texts[path] = handle.read().decode("utf-8", "replace")
    return _texts[path]


def source_files():
    """The sources of the components: the two ontologies, the vocabulary of the record and
    the alignment files."""
    found = [MAIN, AUGMENTATION, VOCABULARY]
    for path in sorted(glob.glob(os.path.join(REPO, "alignments", "ontogsn-align*.ttl"))):
        found.append("alignments/" + os.path.basename(path))
    return [path for path in found if os.path.exists(os.path.join(REPO, path))]


def shape_files():
    found = []
    for folder in ("ontology/shapes", "augmentation/shapes"):
        for path in sorted(glob.glob(os.path.join(REPO, folder, "*.ttl"))):
            found.append(folder + "/" + os.path.basename(path))
    return found


def old_paths():
    """The copies at the old paths, which layout_check.py names while they exist."""
    try:
        import layout_check
    except Exception:  # noqa: BLE001 - the list is an extra, and the script works without it
        return set()
    return set(getattr(layout_check, "OLD_PATHS", {}))


class Names:
    """What the sources declare: the prefixes, the terms, the IDs, the rules and the nodes."""

    def __init__(self):
        self.sources = source_files()
        self.shapes = [path for path in shape_files() if path not in old_paths()]
        self.records = [path for path in RECORDS + (COVERAGE,)
                        if os.path.exists(os.path.join(REPO, path))]
        self.prefixes = {}  # prefix -> namespace
        self.terms = {}     # local name -> {namespace: the file that declares it}
        for path in self.sources + self.shapes + self.records:
            text = read_text(path)
            local = dict(PREFIX_RE.findall(text))
            for prefix, namespace in local.items():
                if prefix:
                    self.prefixes.setdefault(prefix, namespace)
            if path in self.records:
                continue
            for prefix, name in SUBJECT_RE.findall(text):
                if prefix in local:
                    self.terms.setdefault(name, {}).setdefault(local[prefix], path)
        self.rows = registry.load()
        self.ids = {row["id"]: row for row in self.rows}
        self.rules = {row["text"].strip(): row for row in self.rows if row["id"].startswith("RL-")}
        self._nodes = None

    def prefix_of(self, namespace):
        found = sorted((len(prefix), prefix) for prefix, value in self.prefixes.items()
                       if value == namespace)
        return found[0][1] if found else None

    def aliases(self, namespace):
        return {prefix for prefix, value in self.prefixes.items() if value == namespace}

    @property
    def nodes(self):
        """name -> Node, for each node of the three records and of the coverage file."""
        if self._nodes is None:
            self._nodes = {}
            for path in self.records:
                for node in read_nodes(path):
                    self._nodes.setdefault(node.name, node)
        return self._nodes


class Node:
    """One node of a record: the lines from its name to the next node."""

    def __init__(self, path, name, start):
        self.path, self.name, self.start, self.lines = path, name, start, []

    def kind(self):
        head = " ".join(self.lines[:3])
        for kind in ("StatementRecord", "DesignDecision", "Rationale", "SourcePassage",
                     "StandardStatement"):
            if "gsndesign:" + kind in head:
                return kind
        return ""

    def retired(self):
        return any("gsndesign:RetiredDecision" in line for line in self.lines[:3])

    def links(self, name):
        found = []
        for line in self.lines:
            for match in LINK_RE.finditer(line):
                if match.group(1) == name:
                    found.extend(NAME_IN_LINK_RE.findall(match.group(2)))
        return found

    def text(self):
        for line in self.lines:
            for name in TEXT_PROPERTIES:
                if name in line:
                    value = line.split(name, 1)[1].strip().rstrip(";.,").strip()
                    value = re.sub(r'"(?:@[a-z-]+|\^\^\S+)$', '"', value).strip('"')
                    return value.replace('\\"', '"')
        for line in self.lines:
            if "gsndesign:clause" in line:
                return "clause " + line.split("gsndesign:clause", 1)[1].strip(' ";.')
        return self.lines[1].strip() if len(self.lines) > 1 else ""


def read_nodes(path):
    """The nodes of a record file. A node starts at a line with no indent, outside a long literal."""
    found, node, in_literal = [], None, False
    for number, line in enumerate(read_text(path).splitlines(), start=1):
        if not in_literal and line[:1] not in ("", " ", "\t", "#", "@"):
            name = line.split()[0]
            node = Node(path, name.split(":", 1)[1] if name.startswith("gsndesign:") else name, number)
            found.append(node)
        if node is not None:
            node.lines.append(line)
        if line.count('"""') % 2:
            in_literal = not in_literal
    return found


class Target:
    """One thing to look for: a term, a query, a rule or a node of a record."""

    def __init__(self, kind, name, title):
        self.kind, self.name, self.title = kind, name, title
        self.namespace = self.local = self.identifier = self.label = self.node = None
        self.declared = False
        self.longer = ()
        self.strict_end = True
        self._compiled = {}
        self._core = None
        self._width = 0

    def needles(self):
        return [value for value in (self.local, self.identifier, self.label, self.node) if value]

    def before(self, path, text, names, loose):
        """For a term and one file: the regular expression for the text in front of the local
        name. The name of a group is the form of the match."""
        kind = os.path.splitext(path)[1].lower()
        aliases = names.aliases(self.namespace)
        if kind in RDF_TYPES:
            own = dict(PREFIX_RE.findall(text[:HEAD]))
            aliases = {alias for alias in aliases if own.get(alias, self.namespace) == self.namespace}
            aliases |= {prefix for prefix, value in own.items() if value == self.namespace}
        key = (kind in SCRIPT_TYPES, path in RECORDS, tuple(sorted(aliases)), loose)
        if key not in self._compiled:
            parts = ["(?P<iri>" + re.escape(self.namespace) + ")"]
            named = sorted(alias for alias in aliases if alias)
            if named:
                parts.append("(?P<name>" + BEFORE + "(?:" + "|".join(map(re.escape, named)) + "):)")
            if "" in aliases:
                parts.append(r"(?P<empty>(?<![\w:#/<.-]):)")
            if self.declared and key[0]:
                parts.append(r"(?P<object>[A-Z0-9_]\.)")
                parts.append("(?P<quoted>[\"'])")
            if self.declared and key[1]:
                parts.append('(?P<key>["|])')
            self._compiled[key] = re.compile("(?:" + "|".join(parts) + r")\Z")
        return self._compiled[key]

    def matches(self, path, text, names, loose):
        """Each match in the text, as (offset, form). The search looks for the literal name
        first, and then it reads the text in front of it: that is the quick order."""
        if self.kind == "term":
            if self._core is None:
                after = AFTER if self.strict_end else r"(?!\w)"
                self._core = re.compile(re.escape(self.local) + after)
                self._width = max(len(self.namespace), 40)
            before = self.before(path, text, names, loose)
            for match in self._core.finditer(text):
                start, end = match.start(), match.end()
                found = before.search(text, max(0, start - self._width), start)
                form = found.lastgroup if found else None
                if form == "quoted":
                    form = "bare" if text[end:end + 1] in ("'", '"') else None
                elif form == "object":
                    form = "bare"
                elif form == "key" and text[end:end + 1] not in ('"', "|"):
                    form = None
                if form is None and loose and not LOOSE_RE.match(text[max(0, start - 1):start]):
                    form = "loose"
                if form:
                    yield start - (found.end() - found.start() if form in ("iri", "name", "empty") else 0), form
            return
        for form, value in (("id", self.identifier), ("node", self.node), ("label", self.label)):
            if not value or value not in text:
                continue
            if form not in self._compiled:
                self._compiled[form] = re.compile(re.escape(value) + AFTER)
            for match in self._compiled[form].finditer(text):
                start = match.start()
                if start and WORD_RE.match(text[start - 1]):
                    continue
                if form == "label" and self.inside_longer(text, start):
                    continue
                yield start, form

    def find(self, path, text, names, loose):
        """Each line of the text that names the target, as (line, column, form, the line).
        One line counts one time."""
        if not any(needle in text for needle in self.needles()):
            return []
        starts = None
        found = {}  # line number -> the hit. An exact form replaces a bare one.
        for offset, form in sorted(self.matches(path, text, names, loose)):
            if starts is None:
                starts = [0] + [m.end() for m in NEWLINE_RE.finditer(text)]
            number = bisect.bisect_right(starts, offset)
            begin = starts[number - 1]
            end = starts[number] if number < len(starts) else len(text)
            line = text[begin:end]
            if form == "key" and "structuralKey" not in line:
                continue
            if number in found and not (found[number][2] in WEAK and form not in WEAK):
                continue
            found[number] = (number, offset - begin, form, line)
        return [found[number] for number in sorted(found)]

    def inside_longer(self, text, start):
        """The name of the rule is here a part of the longer name of a second rule."""
        for longer in self.longer:
            offset = longer.find(self.label)
            while offset >= 0:
                if text[start - offset:start - offset + len(longer)] == longer and start >= offset:
                    return True
                offset = longer.find(self.label, offset + 1)
        return False


def term_target(names, namespace, local):
    prefix = names.prefix_of(namespace)
    shown = (prefix + ":" + local) if prefix else "<" + namespace + local + ">"
    declared_in = names.terms.get(local, {}).get(namespace)
    if declared_in:
        component = "OntoGSN-Alignments, " if declared_in.startswith("alignments/") else ""
        title = "a term of " + COMPONENTS.get(declared_in, component + declared_in)
    else:
        title = "a term that the sources do not declare"
    target = Target("term", shown, title + ", <" + namespace + local + ">")
    target.namespace, target.local, target.declared = namespace, local, bool(declared_in)
    target.strict_end = any(name.startswith(local + "-") for name in names.terms)
    return target


def id_target(names, identifier):
    row = names.ids.get(identifier)
    kind = "rule" if identifier.startswith("RL-") else "query"
    if row:
        title = "a {} of {}, {}".format(kind, "OntoGSN-Main" if row["scope"] == "GSN" else
                                        "OntoGSN-Augmentation", row["file"])
    else:
        title = "an ID that no registry has"
    target = Target(kind, identifier, title)
    target.identifier = identifier
    if row and kind == "rule":
        target.label = row["text"].strip()
        target.name = '{} "{}"'.format(identifier, target.label)
        target.longer = tuple(name for name in names.rules
                              if name != target.label and target.label in name)
    return target


def node_target(names, name):
    node = names.nodes[name]
    kind = {"StatementRecord": "a statement record", "DesignDecision": "a decision",
            "Rationale": "a rationale", "SourcePassage": "a source passage",
            "StandardStatement": "a statement of the standard"}.get(node.kind(), "a node")
    target = Target("node", name, "{} of the design record, {}".format(kind, node.path))
    target.node = name
    return target


def resolve(names, text):
    """Each target that the input names. -> (targets, an error message or None)"""
    text = text.strip().strip("<>").strip()
    targets = []
    if re.match(r"^[a-z][a-z0-9+.-]*://", text):
        cut = max(text.rfind("#"), text.rfind("/")) + 1
        return [term_target(names, text[:cut], text[cut:])], None
    if registry.parse(text):
        return [id_target(names, text)], None
    match = NODE_RE.match(text)
    if match and match.group(1) in names.nodes:
        return [node_target(names, match.group(1))], None
    lowered = text.strip('"').lower()
    for label, row in names.rules.items():
        if label.lower() == lowered:
            targets.append(id_target(names, row["id"]))
    if re.match(r"^[\w-]*:[\w.-]+$", text):
        prefix, local = text.split(":", 1)
        if prefix not in names.prefixes:
            return [], "the sources bind no prefix '{}:'. They bind: {}".format(
                prefix, ", ".join(sorted(names.prefixes)))
        if prefix == "gsndesign" and local in names.nodes and local not in names.terms:
            return [node_target(names, local)], None
        return [term_target(names, names.prefixes[prefix], local)], None
    for namespace in sorted(names.terms.get(text, {})):
        targets.append(term_target(names, namespace, text))
    if not targets and text in names.nodes:
        targets.append(node_target(names, text))
    return targets, None


def near_names(names, text):
    """Names that are close to a name that is found nowhere."""
    text = text.strip().strip('<>"')
    if not registry.parse(text) and re.match(r"^[\w-]*:[\w.-]+$", text):
        text = text.split(":", 1)[1]
    pool = {}
    for local, places in names.terms.items():
        for namespace in places:
            prefix = names.prefix_of(namespace)
            pool.setdefault(local.lower(), (prefix + ":" + local) if prefix else local)
    for identifier in names.ids:
        pool.setdefault(identifier.lower(), identifier)
    for label in names.rules:
        pool.setdefault(label.lower(), '"' + label + '"')
    if NODE_RE.match(text):
        for name in names.nodes:
            pool.setdefault(name.lower(), name)
    close = difflib.get_close_matches(text.lower(), list(pool), n=6, cutoff=0.6)
    found = []
    for key in close:
        if pool[key] not in found:
            found.append(pool[key])
    return found


def all_files():
    """Each file of the working tree that a scan can read, as a path from the root."""
    for folder, folders, files in os.walk(REPO):
        folders[:] = sorted(name for name in folders if name not in NEVER_FOLDERS)
        relative = os.path.relpath(folder, REPO).replace(os.sep, "/")
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() in BINARY:
                continue
            yield name if relative == "." else relative + "/" + name


def is_left_out(path, copies):
    if path in LEFT_OUT_FILES or path in copies or path.startswith(LEFT_OUT_FOLDERS):
        return True
    if "/serializations/" in path and not path.endswith(".md"):
        return True
    return path.startswith("development/design/") and path.endswith(".svg")


def group_of(path, names):
    kind = os.path.splitext(path)[1].lower()
    if path in names.sources:
        return "sources"
    if path in RECORDS:
        return "record"
    if path == COVERAGE:
        return "coverage"
    if kind in CODE_TYPES or path.startswith("development/dev_tools/hooks/"):
        return "tools"
    if kind == ".ttl" and "/shapes/" in path:
        return "shapes"
    if kind in (".rq", ".sparql") or path.endswith("/queries/registry.csv"):
        return "queries"
    if kind != ".md" and path.startswith(("ontology/example/", "augmentation/example/",
                                          "development/dev_tools/testdata/")):
        return "data"
    if kind in OTHER_RDF_TYPES or kind == ".ttl":
        return "sources"
    return "documents"


def cut(line, column=0):
    """A short cut of a line. A long line is cut around the match."""
    line = line.rstrip("\r\n")
    if len(line) > CUT and column > CUT - 30:
        line = "... " + line[max(0, column - 40):]
    line = re.sub(r"\s+", " ", line).strip()
    return line if len(line) <= CUT else line[:CUT - 4].rstrip() + " ..."


def is_declaration(target, group, hit, path, names):
    """The line states the term as a subject, in the file that declares the term."""
    _, column, form, line = hit
    if target.kind == "term":
        if names.terms.get(target.local, {}).get(target.namespace) != path:
            return False
        return (column == 0 and form in ("name", "empty")) or (form == "iri" and line.startswith("#"))
    if target.kind == "rule":
        return group == "sources" and form == "label" and "rdfs:label" in line
    return False


def record_places(target, names, hits):
    """The places of the groups 'record' and 'coverage': one place for each node.
    hits: path -> the lines of the file that name the target."""
    nodes = names.nodes
    by_file = {}
    for node in nodes.values():
        by_file.setdefault(node.path, []).append(node)
    named = {}  # name -> [(line number, column, form, line)]
    for path, found in hits.items():
        starts = [node.start for node in by_file.get(path, [])]
        for hit in found:
            place = bisect.bisect_right(starts, hit[0]) - 1
            if place >= 0:
                named.setdefault(by_file[path][place].name, []).append(hit)

    statements, decisions, others = [], [], []
    for name, found in named.items():
        node = nodes[name]
        if node.path == COVERAGE:
            continue
        lines = " ".join(hit[3] for hit in found)
        if target.kind == "node":
            first = name == target.node
        elif target.kind == "term":
            first = "gsndesign:aboutTerm" in lines
        else:
            first = "gsndesign:ruleName" in lines
        if first and node.kind() == "StatementRecord":
            statements.append(name)
        elif first and node.kind() == "DesignDecision":
            decisions.append(name)
        elif first and target.kind == "node":
            others.insert(0, name)
        else:
            others.append(name)

    reasons = {}  # name -> the names of the nodes that lead to it

    def follow(origins, link, into):
        for origin in origins:
            for name in nodes[origin].links(link):
                if name in nodes:
                    reasons.setdefault(name, []).append(origin)
                    if name not in into:
                        into.append(name)

    first_statements = list(statements)
    follow(first_statements, "prov:wasGeneratedBy", decisions)
    follow(list(decisions), "prov:generated", statements)
    rationales, passages = [], []
    follow(decisions, "gsndesign:hasRationale", rationales)
    follow(decisions, "prov:used", passages)

    def place(name, part, role):
        node = nodes[name]
        found = named.get(name, [])
        entry = {"path": node.path, "line": found[0][0] if part == "other" and found else node.start,
                 "node": name, "part": part, "role": role,
                 "text": cut(found[0][3], found[0][1]) if part == "other" and found else cut(node.text()),
                 "lines": len(found)}
        if node.retired():
            entry["role"] = (role + ", retired").strip(", ")
        return entry

    def of(name, word):
        origins = sorted(set(reasons.get(name, [])))
        if not origins:
            return ""
        more = " +{}".format(len(origins) - 2) if len(origins) > 2 else ""
        return "{} {}{}".format(word, ", ".join(origins[:2]), more)

    record, done = [], set()
    for part, listed, word in (("statement", statements, ""), ("decision", decisions, "decides"),
                               ("rationale", rationales, "of"), ("passage", passages, "of"),
                               ("other", others, "")):
        for name in sorted(listed, key=lambda value: (nodes[value].path, nodes[value].start)):
            if name in done:
                continue
            done.add(name)
            role = of(name, word) if word else ""
            if part == "statement" and name in first_statements and target.kind == "term":
                role = "about the term"
            if target.kind == "node" and name == target.node:
                role = "the node"
            record.append(place(name, part, role))

    coverage = []
    quoted = set(passages)
    if target.kind == "node" and nodes[target.node].kind() == "SourcePassage":
        quoted.add(target.node)
    for node in by_file.get(COVERAGE, []):
        found = named.get(node.name, [])
        sources = [name for name in node.links("gsndesign:quotedIn") if name in quoted]
        if not found and not sources:
            continue
        role = "quotes " + ", ".join(sources) if sources else "names it"
        coverage.append({"path": node.path, "line": found[0][0] if found else node.start,
                         "node": node.name, "role": role, "lines": len(found),
                         "text": cut(found[0][3], found[0][1]) if found and not sources
                         else cut(node.text())})
    return record, coverage


def search(target, names, include_all=False, loose=False):
    """-> (group -> the places, the number of places and of files that the default leaves out)"""
    copies = old_paths()
    places = {name: [] for name, _ in GROUPS}
    left_places = left_files = 0
    record_hits = {}
    file_of_id = None
    if target.identifier and target.identifier in names.ids:
        file_of_id = names.ids[target.identifier]["file"]
    for path in all_files():
        if path == THIS:
            continue
        out = is_left_out(path, copies)
        found = []
        try:
            found = target.find(path, read_text(path), names, loose)
        except OSError:
            continue
        if path == file_of_id and not any(hit[0] == 1 for hit in found):
            found.insert(0, (1, 0, "file", "the file of " + target.identifier))
        if not found:
            continue
        if out and not include_all:
            left_places += len(found)
            left_files += 1
            continue
        group = "generated" if out else group_of(path, names)
        if group in ("record", "coverage"):
            record_hits[path] = found
            continue
        for hit in found:
            number, column, form, line = hit
            entry = {"path": path, "line": number, "text": cut(line, column)}
            if form in WEAK:
                entry["form"] = "loose" if form == "loose" else "bare"
            if group in ("sources", "shapes") and is_declaration(target, group, hit, path, names):
                places["declaration"].append(entry)
            else:
                places[group].append(entry)
    if record_hits or target.kind == "node":
        places["record"], places["coverage"] = record_places(target, names, record_hits)
    return places, left_places, left_files


def print_places(target, places, left, args, out):
    shown = [name for name, _ in GROUPS if places[name] and args.group in (None, name)]
    total = sum(len(places[name]) for name, _ in GROUPS)
    out.append("{}  ({})".format(target.name, target.title))
    for number, (name, title) in enumerate(GROUPS, start=1):
        if name not in shown:
            continue
        found = places[name]
        if args.count:
            out.append("  {:<12} {:>5}".format(name, len(found)))
            continue
        out.append("")
        out.append("{}. {}: {} ({})".format(number, name, title, len(found)))
        rest = len(found)
        part = None
        for entry in found[:args.limit] if args.limit else found:
            rest -= 1
            if entry.get("part") and entry["part"] != part:
                part = entry["part"]
                size = sum(1 for other in found if other.get("part") == part)
                out.append("  {} ({})".format(PART_TITLES[part], size))
            start = "    " if entry.get("part") else "  "
            words = [start + "{}:{}".format(entry["path"], entry["line"])]
            if entry.get("node"):
                words.append(entry["node"])
            if entry.get("role"):
                words.append("[" + entry["role"] + "]")
            if entry.get("form"):
                words.append("[" + entry["form"] + "]")
            words.append(entry["text"])
            if entry.get("lines", 0) > 1:
                words.append("({} lines)".format(entry["lines"]))
            out.append("  ".join(words))
        if args.limit and rest > 0:
            out.append("  ... and {} more".format(rest))
    if not args.count:
        out.append("")
    if total:
        size = sum(1 for name, _ in GROUPS if places[name])
        end = "total: {} place{} in {} group{}.".format(total, "" if total == 1 else "s", size,
                                                        "" if size == 1 else "s")
    else:
        end = "total: 0 places."
    if left[0]:
        end += (" The default leaves out {} places in {} generated files and copies. "
                "--all lists them.".format(*left))
    out.append(end)
    return total


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help="a term, a query or rule ID, the name of a rule, or a node of a record")
    ap.add_argument("--all", action="store_true", help="also list the generated files and the copies")
    ap.add_argument("--group", choices=[name for name, _ in GROUPS], help="print one group")
    ap.add_argument("--count", action="store_true", help="print the count of each group, and no place")
    ap.add_argument("--limit", type=int, default=0, metavar="N", help="print N places of each group at most")
    ap.add_argument("--loose", action="store_true",
                    help="for a term, also match the bare local name as a word in each file")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args()

    names = Names()
    targets, error = resolve(names, args.name)
    if error:
        print(error, file=sys.stderr)
        sys.exit(2)
    results, lines, total = [], [], 0
    if len(targets) > 1:
        lines.append("'{}' names {} things. Each one follows.".format(args.name, len(targets)))
        lines.append("")
    for target in targets:
        places, left_places, left_files = search(target, names, args.all, args.loose)
        if len(results):
            lines.append("")
        total += print_places(target, places, (left_places, left_files), args, lines)
        results.append({"name": target.name, "kind": target.kind, "title": target.title,
                        "counts": {name: len(places[name]) for name, _ in GROUPS if places[name]},
                        "left_out": {"places": left_places, "files": left_files},
                        "places": {name: places[name] for name, _ in GROUPS
                                   if places[name] and args.group in (None, name)}})
    hint = []
    if not total:
        close = near_names(names, args.name)
        hint.append("'{}' is found nowhere.".format(args.name) if not targets or not any(
            result["left_out"]["places"] for result in results)
            else "'{}' is in generated files and copies only.".format(args.name))
        if close:
            hint.append("Near names: " + ", ".join(close))
        if not targets:
            hint.append("A bare name must be a term that the sources declare. "
                        "For a term of a second vocabulary, give the prefix.")
    if args.json:
        print(json.dumps({"input": args.name, "results": results, "hint": hint}, indent=1))
    else:
        for line in lines + hint:
            print(line)
    sys.exit(0 if total else 1)


if __name__ == "__main__":
    main()
