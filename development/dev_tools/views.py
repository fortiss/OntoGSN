# -*- coding: utf-8 -*-
"""The view of a Turtle file without the words of its prose, and the kind of a change.

Two scripts use this module, and it has no command of its own.

    check_all.py    takes checksum() as the input key of a check that does not read the words
    diff_kind.py    prints kinds(), the kinds of the triples that differ between two versions

Four checks read a source and its shapes, and no one of them reads the words of an
annotation: the fixtures against the shapes, the run of the Augmentation, the files made on
request and the counts in the documents. For such a check, a new skos:definition text is no
new input. The table VIEWS of check_all.py names the files of each check that have a view.

The words. WORDS lists the predicates of a source whose literal is prose, and SHAPE_WORDS
lists those of a shapes file. The lists are fixed, and they are strict:

- a literal only. An IRI stays.
- a term only. The words of the ontology node, which is the header, stay.
- an existing triple only. The view keeps the subject, the predicate, the language and the
  datatype, and it replaces the words with one constant. So a new annotation and a removed
  annotation change the view, and the number of triples stays what it is.
- rdfs:label, skos:altLabel and gsn:renderedAs of a source are not in the list. A stored
  query selects rdfs:label, and a rule file names the label of its rule. The design file
  development/design/ontogsn-design-sections.ttl also names a rule by its label, and
  variants.py puts the rule in a section by it. That file has no view: check_all.py takes
  its bytes.

The canonical form. A Turtle file names most blank nodes with [ ... ], and a parser gives
each one a new name on each run. Here a blank node gets the checksum of its outgoing
triples as its name, and the name of a blank node object is taken first. The words are left
out of the name, so new words in an sh:message change one triple, and not the name of the
property shape and of each node above it. A change of a constraint changes the name, and
then each triple of the node differs, which is the safe direction. The form is a multiset:
two equal blank nodes of one parent have one name. A blank node with two parents, the
target of a reified axiom, adds one entry with the number of its parents.

rdflib.compare.to_isomorphic gives an exact canonical form of each graph. It takes 20
seconds on ontology/ontogsn-main.ttl, and this form takes 0.1 seconds.

The limits, each one with its answer:

- A cycle of blank nodes has no such name. canonical() raises NotATree, checksum() returns
  None, and check_all.py then takes the checksum of the bytes.
- A file that does not parse has no view. checksum() returns None.
- Two graphs that differ only in which equal blank nodes share a parent can have one form.
  Turtle with [ ... ] cannot write such a pair.
- A shape or a rule can read the words. guard() looks for that with the SPARQL parser of
  rdflib: a shape or a rule that names a predicate of GUARDED, or that has a variable as a
  predicate, or that the parser does not read, makes the view unsafe. check_all.py then
  takes the bytes of each file. guard() names the first reason.
"""
import collections
import hashlib
from rdflib import OWL, RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import SKOS
from rdflib.paths import Path
from rdflib.plugins.sparql.algebra import translateQuery, translateUpdate
from rdflib.plugins.sparql.parser import parseQuery, parseUpdate
from rdflib.term import Variable

SH = Namespace("http://www.w3.org/ns/shacl#")
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")
GSN = Namespace("https://w3id.org/OntoGSN/ontology#")
GSNAUG = Namespace("https://w3id.org/OntoGSN/augmentation#")
DESIGN = Namespace("https://w3id.org/OntoGSN/design#")

# The prose of a term of a source. No check with a view reads the words.
WORDS = frozenset({SKOS.definition, SKOS.note, SKOS.scopeNote, SKOS.example,
                   SKOS.editorialNote, SKOS.historyNote, SKOS.changeNote, RDFS.comment})
# The prose of a shape. pySHACL copies sh:message into sh:resultMessage, and no check with
# a view reads that value: a line of the baseline of shacl_check.py holds none.
SHAPE_WORDS = frozenset({SH.message, SH.name, SH.description, RDFS.label}) | WORDS
# What a shape or a rule must not name, for the view to be safe.
GUARDED = SHAPE_WORDS | {SH.resultMessage}
# The annotations of a source that a tool reads as data. diff_kind.py reports them apart.
# gsn:coreOrExtension left OntoGSN-Main and its shapes with 1.5.0. It stays here, and in
# kind_of(), for a comparison with a version that holds it.
LABELS = frozenset({RDFS.label, SKOS.prefLabel, SKOS.altLabel, GSN.coreOrExtension,
                    GSN.renderedAs, GSN.inferredOnly, OWL.deprecated})
VERSION = frozenset({OWL.versionInfo, OWL.versionIRI, OWL.priorVersion,
                     GSNAUG.augmentedOntoGSNVersion})
RECORD_WORDS = frozenset({DESIGN.rationaleText, DESIGN.naturalLanguage,
                          DESIGN.retirementReason, DESIGN.quotedText, DESIGN.passageText,
                          RDFS.label, RDFS.comment, SKOS.note})
# the SPARQL texts of a shapes graph
SPARQL_TEXTS = (SH.select, SH.ask, SH.construct, SH.update)

BLANK = "..."


class NotATree(Exception):
    """The blank nodes of the graph have a cycle."""


def family(path):
    """What kind of Turtle file a path is: 'shapes', 'record', 'fixture' or 'source'."""
    path = "/" + path.replace("\\", "/")
    if "/shapes/" in path:
        return "shapes"
    if path.startswith("/development/design/"):
        return "record"
    if "/example/" in path or "/testdata/" in path:
        return "fixture"
    return "source"


def words_of(kind):
    """The predicates whose literal is prose, in a file of this family."""
    return {"shapes": SHAPE_WORDS, "record": RECORD_WORDS, "source": WORDS}.get(kind, frozenset())


def parse(text):
    graph = Graph()
    graph.parse(data=text, format="turtle")
    return graph


def canonical(graph, kind="source"):
    """-> (Counter of canonical triples, {canonical triple: owner}).

    A canonical triple is (subject, predicate, object) with each blank node as its name and
    each other term in N3. The owner is (root, types of the root, the subject is the root,
    the triple holds words). The root is the named subject, or the top blank node, that the
    triple hangs from. A blank node with two parents takes a named parent first.
    """
    words = words_of(kind)
    headers = set(graph.subjects(RDF.type, OWL.Ontology))
    parents = collections.defaultdict(set)
    for s, _, o in graph:
        if isinstance(o, BNode):
            parents[o].add(s)
    names, open_nodes = {}, set()

    def is_words(s, p, o):
        """A literal of prose on a term. In a source, a blank node is no term."""
        if p not in words or not isinstance(o, Literal) or s in headers:
            return False
        return kind != "source" or isinstance(s, URIRef)

    def blank(literal):
        return '"{}"{}'.format(BLANK, "@" + literal.language if literal.language
                               else "^^" + str(literal.datatype) if literal.datatype else "")

    def name(node):
        if node in names:
            return names[node]
        if node in open_nodes:
            raise NotATree("a cycle of blank nodes")
        open_nodes.add(node)
        parts = sorted((p.n3(), blank(o) if is_words(node, p, o) else term(o))
                       for p, o in graph.predicate_objects(node))
        open_nodes.discard(node)
        names[node] = "_:" + hashlib.sha1(repr(parts).encode("utf-8")).hexdigest()[:20]
        return names[node]

    def term(node):
        return name(node) if isinstance(node, BNode) else node.n3()

    def root(node):
        seen = set()
        while isinstance(node, BNode) and parents.get(node) and node not in seen:
            seen.add(node)
            node = min(parents[node], key=lambda n: (isinstance(n, BNode), term(n)))
        return node

    triples, owner = collections.Counter(), {}
    for s, p, o in graph:
        top = root(s)
        key = (term(s), p, term(o))
        triples[key] += 1
        owner[key] = (term(top), frozenset(graph.objects(top, RDF.type)), s == top,
                      blank(o) if is_words(s, p, o) else None)
    for node, above in parents.items():
        if len(above) > 1:
            key = (term(node), URIRef("urn:ontogsn:parents"), Literal(len(above)).n3())
            triples[key] += 1
            owner[key] = (term(root(node)), frozenset(), False, None)
    return triples, owner


def checksum(text, path):
    """The checksum of the view of a Turtle text without the words of its prose, or None if
    the text has no view: it does not parse, or its blank nodes have a cycle."""
    try:
        graph = parse(text)
        triples, owner = canonical(graph, family(path))
    except Exception:  # a text that no parser reads has no view, whatever the error is
        return None
    digest = hashlib.sha256()
    for prefix, namespace in sorted((str(a), str(b)) for a, b in graph.namespaces()):
        digest.update("{} {}\n".format(prefix, namespace).encode("utf-8"))
    for (s, p, o), number in sorted((key, n) for key, n in triples.items()):
        value = owner[(s, p, o)][3] or o
        digest.update("{} {} {} {}\n".format(s, p, value, number).encode("utf-8"))
    return digest.hexdigest()


# --- the guard -------------------------------------------------------------------
def _terms(node, triples, iris):
    """Collect each triple pattern and each IRI of a SPARQL algebra."""
    if isinstance(node, URIRef):
        iris.add(node)
    elif isinstance(node, dict):
        for key, value in node.items():
            if key == "triples":
                triples.extend(t for t in value if len(t) == 3)
            _terms(value, triples, iris)
    elif isinstance(node, (list, tuple, set, frozenset)):
        for value in node:
            _terms(value, triples, iris)
    elif isinstance(node, Path):
        for value in vars(node).values():
            _terms(value, triples, iris)


def sparql_reads_words(text):
    """The reason why a SPARQL text can read the words of an annotation, or None.

    The text is read with the SPARQL parser of rdflib, so the answer is exact: a pattern
    with a variable as its predicate, or an IRI of GUARDED in any place.
    """
    try:
        try:
            algebra = list(translateUpdate(parseUpdate(text)).algebra)
        except Exception:  # not an update, so a query
            algebra = translateQuery(parseQuery(text)).algebra
    except Exception:  # a text that the parser does not read gets no view
        return "is not SPARQL that rdflib reads"
    triples, iris = [], set()
    _terms(algebra, triples, iris)
    named = sorted(iris & GUARDED)
    if named:
        return "names <{}>".format(named[0])
    for s, p, o in triples:
        if isinstance(p, Variable):
            return "has the variable ?{} as a predicate".format(p)
    return None


def shapes_read_words(text):
    """The reason why a shapes graph can read the words of an annotation, or None."""
    try:
        graph = parse(text)
    except Exception:  # no view of a file that does not parse
        return "does not parse"
    declared = "".join("PREFIX {}: <{}>\n".format(graph.value(d, SH.prefix),
                                                  graph.value(d, SH.namespace))
                       for d in sorted(set(graph.objects(None, SH.declare)), key=str))
    for s, p, o in sorted(graph):
        if isinstance(o, URIRef) and o in GUARDED:
            return "names {} as a value of {}".format(o.n3(graph.namespace_manager),
                                                      p.n3(graph.namespace_manager))
        if p in SPARQL_TEXTS:
            reason = sparql_reads_words(declared + str(o))
            if reason:
                return "has a SPARQL text that " + reason
    return None


def guard(texts):
    """texts: {path: text} of the shapes files and of the rule files that a check runs.
    -> None if no one reads the words of an annotation, or one sentence with the reason."""
    for path in sorted(texts):
        reason = (shapes_read_words if path.endswith(".ttl") else sparql_reads_words)(texts[path])
        if reason:
            return "{} {}".format(path, reason)
    return None


# --- the kind of a change ---------------------------------------------------------
# the kinds, from the one that changes least
KINDS = ("format", "annotation words", "shape words", "record words", "annotation added or "
         "removed", "label", "header", "record structure", "fixture", "shape constraint",
         "SWRL rule", "axiom")


def kind_of(triple, owner, kind):
    """The kind of one canonical triple that differs, before the pairs are made."""
    _, p, _ = triple
    top, types, at_top, words = owner
    if kind == "fixture":
        return "fixture"
    if OWL.Ontology in types:
        return "axiom" if p == OWL.imports else "header"
    if kind == "record":
        return "record words" if words else "record structure"
    if kind == "shapes":
        if words:
            return "shape words"
        return "label" if p == GSN.coreOrExtension and at_top else "shape constraint"
    if SWRL.Imp in types:
        return "SWRL rule"
    if words:
        return "annotation words"
    if at_top and not top.startswith("_:") and p in LABELS:
        return "label"
    return "axiom"


def kinds(old_text, new_text, path):
    """{kind: number of canonical triples that differ} between two texts of one Turtle file.

    {} if the texts are equal, {'format': 1} if only the bytes differ. 'annotation words'
    counts a triple of prose whose subject and predicate are in the two versions. A triple
    of prose that one version has alone is 'annotation added or removed'. Raises NotATree,
    or the error of the parser, if a text has no canonical form.
    """
    if old_text == new_text:
        return {}
    fam = family(path)
    old, old_owner = canonical(parse(old_text), fam)
    new, new_owner = canonical(parse(new_text), fam)
    gone, come = old - new, new - old
    found = collections.Counter()
    # A subject and a predicate of prose that the two versions hold the same number of
    # times: the words changed. Another number: an annotation came or went.
    def prose(triples, owner):
        return collections.Counter({key[:2]: n for key, n in triples.items() if owner[key][3]})

    in_old, in_new = prose(old, old_owner), prose(new, new_owner)
    for side, owner in ((gone, old_owner), (come, new_owner)):
        for triple, number in side.items():
            name = kind_of(triple, owner[triple], fam)
            if name in ("annotation words", "shape words") \
                    and in_old[triple[:2]] != in_new[triple[:2]]:
                name = "annotation added or removed"
            found[name] += number
    return dict(found) if found else {"format": 1}
