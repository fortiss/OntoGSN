#!/usr/bin/env python3
"""Make one derived file of OntoGSN from the text of its sources.

    python development/dev_tools/variants.py --list
    python development/dev_tools/variants.py --row main --scope pruned --section core
    python development/dev_tools/variants.py --row everything --scope skeletal --format jsonld -o out.jsonld
    python development/dev_tools/variants.py --row main --scope shapes --section pattern --format rdf

The functions graph() and make() take the Turtle text of the sources and return one graph or
the text of one file. They read no file and they write no file. The build scripts call them,
and a browser can call them too, because the module needs only rdflib, build.py and
sections.py.

A file has four coordinates.

ROW - which ontology the file holds:

    main          OntoGSN-Main
    augmentation  OntoGSN-Augmentation only. The file imports OntoGSN-Main and PROV-O.
    everything    OntoGSN-Augmentation together with OntoGSN-Main, so that a tool can load
                  one file. The file does not import OntoGSN-Main. It keeps the import of
                  PROV-O, which is not part of this repository.

SCOPE - how much of the ontology the file holds. One thing leaves at each step, so that a
comparison between two scopes has one variable:

    complete   Declarations, logical axioms, annotations, SWRL rules and the publication
               metadata.
    pruned     complete without the rule layer and without the publication metadata. The
               rule layer is the SWRL rules and the properties flagged gsn:inferredOnly. The
               annotations of the terms stay: rdfs:label, skos:definition, skos:note,
               skos:altLabel and gsn:renderedAs.
    skeletal   pruned without all prose. Declarations and logical axioms only. The terms
               keep their IRIs, their declarations and each axiom that they take part in.
    shapes     The SHACL shapes of the row, not the ontology.

SECTION - a section of the GSN Community Standard. Only the row main has sections:

    core        Core GSN                       confidence  Confidence Argument Extension
    pattern     Argument Pattern Extension     dialectic   Dialectic Extension
    modular     Modular Extension

A term, a rule or a shape belongs to the section that the design file
development/design/ontogsn-design-sections.ttl states for it. OntoGSN-Main and its shapes do
not state the section. The header of sections.py gives the keys of that file. An axiom
annotation is in the section of the term that it annotates, if the design file gives it no
other section. A general class axiom is in Core GSN. Everything that a term reaches through
blank nodes travels with it, so a class keeps its restrictions and a rule keeps its atoms.
The five sections partition the ontology: their union is the whole.

FORMAT - ttl (Turtle), rdf (RDF/XML) or jsonld (JSON-LD). build.py gives each blank node a
label from its own structure and sorts the output, so the same sources give the same bytes.

Each file parses alone. A section that names a term of another section gets a bare rdf:type
declaration for it, and each external annotation property or datatype that the section uses
is declared. The declaration says what kind of thing the name is. For the definition, load
the section that owns the term.
"""
import argparse
import os
import sys

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import OWL

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build                                  # canonical(), serialize()
import sections as design_file                # the section of a term, a rule and a shape

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# source key -> the path of the source in the repository
SOURCES = {
    "main": "ontology/ontogsn-main.ttl",
    "augmentation": "augmentation/ontogsn-augmentation.ttl",
    "main-shapes": "ontology/shapes/ontogsn-main-shapes.ttl",
    "augmentation-shapes": "augmentation/shapes/ontogsn-augmentation-shapes.ttl",
    # the section of each term, rule and shape of OntoGSN-Main
    "sections": design_file.PATH,
}

ROWS = ("main", "augmentation", "everything")
SCOPES = ("complete", "pruned", "skeletal")
SHAPES = "shapes"
FORMATS = {"ttl": "turtle", "rdf": "xml", "jsonld": "json-ld"}

# section key -> the name of the section
MODULES = design_file.MODULES
SECTIONS = tuple(key for key, _ in MODULES)
SECTION_VALUE = dict(MODULES)
# The section that each other section builds on. Its file has the IRI of OntoGSN-Main.
BASE = "core"

GSN = Namespace("https://w3id.org/OntoGSN/ontology#")
GSNAUG = Namespace("https://w3id.org/OntoGSN/augmentation#")
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")
SWRLA = Namespace("http://swrl.stanford.edu/ontologies/3.3/swrla.owl#")
DC = Namespace("http://purl.org/dc/elements/1.1/")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
SCHEMA = Namespace("http://schema.org/")
SH = Namespace("http://www.w3.org/ns/shacl#")
ONTOLOGY = URIRef("https://w3id.org/OntoGSN/ontology")
SHAPES_IRI = URIRef("https://w3id.org/OntoGSN/shapes")
AUGMENTATION = URIRef("https://w3id.org/OntoGSN/augmentation")

# Everything that `skeletal` drops: the words, as opposed to the logic. gsn:renderedAs
# describes the diagram notation. A reasoner does not need it.
PROSE = {RDFS.label, RDFS.comment, SKOS.definition, SKOS.note, SKOS.altLabel,
         SKOS.prefLabel, SKOS.example, SCHEMA.description, DC.description,
         GSN.renderedAs}
# the Augmentation also uses skos:scopeNote for prose
AUGMENTATION_PROSE = PROSE | {SKOS.scopeNote}
# what an axiom annotation holds besides its annotation
REIFICATION = {RDF.type, OWL.annotatedSource, OWL.annotatedProperty, OWL.annotatedTarget}

DECLARATION = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty,
               OWL.AnnotationProperty, OWL.NamedIndividual, RDFS.Datatype}

MAIN_CARRIES = {
    "complete": "Includes the SWRL rules and every annotation.",
    "pruned": "Excludes the SWRL rules and the inferred-only properties; the term annotations are kept.",
    "skeletal": "Declarations and logical axioms only - no rules, no prose.",
}
AUGMENTATION_CARRIES = {
    "complete": "Includes the SWRL rules, every annotation and the publication metadata.",
    "pruned": "Excludes the SWRL rules, the inferred-only properties and the publication "
              "metadata; the term annotations are kept.",
    "skeletal": "Declarations and logical axioms only - no rules, no prose.",
}

# Parsed sources and their partitions, so that a second file from the same sources is fast.
_CACHE = {}


def _cached(key, compute):
    if key not in _CACHE:
        _CACHE[key] = compute()
    return _CACHE[key]


def _parse(text):
    """The graph of a Turtle text. The graph is shared: do not change it."""
    def compute():
        parsed = Graph()
        parsed.parse(data=text, format="turtle")
        return parsed
    return _cached(("parse", text), compute)


# --------------------------------------------------------------------------- the cuts

def closure(graph, node, seen=None):
    """Every triple that hangs off `node`, through blank nodes but never through named terms.

    A class expression and the atoms of a rule are subgraphs of blank nodes, so this keeps
    them with their class and their rule. It stops at a named term, so that a section does
    not take the definition of each term that it mentions.
    """
    seen = seen if seen is not None else set()
    if node in seen:
        return set()
    seen.add(node)
    out = set()
    for predicate, obj in graph.predicate_objects(node):
        out.add((node, predicate, obj))
        if isinstance(obj, BNode):
            out |= closure(graph, obj, seen)
    return out


def is_swrl(graph, node):
    if (node, RDF.type, SWRL.Imp) in graph or (node, RDF.type, SWRL.Variable) in graph:
        return True
    return any(str(t).startswith(str(SWRL)) for t in graph.objects(node, RDF.type))


def _entries(text):
    """The entries of the design file, from its Turtle text."""
    return _cached(("sections", text), lambda: design_file.read(text))


# the predicates of a general class axiom, which has a class expression as its subject
GENERAL_AXIOM = (RDFS.subClassOf, OWL.equivalentClass, OWL.disjointWith)


def assign(graph, entries):
    """-> ({section value -> set of subject nodes}, [subjects with no section]).

    `entries` is the design file, as sections.read() gives it. A term has the section of
    its IRI there, and a rule has the section of its rdfs:label. An axiom annotation has the
    section that the design file states for its term and its property. With no such entry,
    it has the section of the term that it annotates. A general class axiom is in Core GSN.
    """
    sections = {value: set() for _, value in MODULES}
    unassigned = []
    for subject in set(graph.subjects()):
        if subject == ONTOLOGY:
            continue                              # replaced by the header of each file
        if isinstance(subject, URIRef) and not str(subject).startswith(str(GSN)):
            # imported vocabulary (rdf:, xsd:, dc:, skos:, schema: ...). OntoGSN-Main does
            # not place it in a section. add_support() declares what a file uses.
            continue
        if isinstance(subject, URIRef) and (subject, RDF.type, SWRL.Variable) in graph:
            continue                              # travels with the rules that use it
        if isinstance(subject, URIRef):
            values = entries.terms.get(subject, [])
        elif (subject, RDF.type, SWRL.Imp) in graph:
            values = [value for label in graph.objects(subject, RDFS.label)
                      for value in entries.rules.get(str(label), [])]
        elif (subject, RDF.type, OWL.Axiom) in graph:
            # nothing leads to an axiom annotation, so no closure brings it
            annotated = [(source, annotation)
                         for source in graph.objects(subject, OWL.annotatedSource)
                         for annotation in graph.objects(subject, OWL.annotatedProperty)]
            values = [value for key in annotated for value in entries.annotations.get(key, [])]
            if not values:
                values = [value for source, _ in annotated
                          for value in entries.terms.get(source, [])]
        elif any((subject, predicate, None) in graph for predicate in GENERAL_AXIOM):
            values = [design_file.GENERAL]
        else:
            # part of the expression of another subject, which the closure brings
            continue
        if not values:
            unassigned.append(subject)
            continue
        for value in values:
            sections[value].add(subject)
    return sections, unassigned


def section_problems(sources):
    """Each difference between the design file and the two sources of OntoGSN-Main.

    Each term and each rule of OntoGSN-Main and each shape has exactly one section in the
    design file, and each entry of the design file names something that exists. `sources`
    holds the keys main, main-shapes and sections.
    """
    main, shapes = _parse(sources["main"]), _parse(sources["main-shapes"])
    entries = _entries(sources["sections"])
    where = SOURCES["sections"]
    problems = [f"{where}: {line}" for line in entries.problems]

    def one(name, values):
        if len(values) != 1:
            problems.append(f"{name} has {' and '.join(values) or 'no section'} in {where}, "
                            "and it must have exactly one section")

    terms = {s for s in main.subjects()
             if isinstance(s, URIRef) and str(s).startswith(str(GSN))
             and (s, RDF.type, SWRL.Variable) not in main}
    for term in sorted(terms):
        one(main.qname(term), entries.terms.get(term, []))
    labels = {}
    for rule in main.subjects(RDF.type, SWRL.Imp):
        found = sorted(str(label) for label in main.objects(rule, RDFS.label))
        if len(found) != 1:
            problems.append(f"{SOURCES['main']}: a SWRL rule has {len(found)} values of "
                            "rdfs:label, and the label is its key in " + where)
        for label in found:
            labels[label] = labels.get(label, 0) + 1
    for label in sorted(labels):
        if labels[label] > 1:
            problems.append(f"{SOURCES['main']}: {labels[label]} SWRL rules have the label "
                            f"{label!r}, and the label is the key of a rule in {where}")
        one(f"the rule {label!r}", entries.rules.get(label, []))
    shape_names = {s for s in shapes.subjects()
                   if isinstance(s, URIRef) and (s, RDF.type, OWL.Ontology) not in shapes}
    for shape in sorted(shape_names):
        one(shapes.qname(shape), entries.terms.get(shape, []))

    for term in sorted(set(entries.terms) - terms - shape_names):
        problems.append(f"{where} has an entry for {term}, which is no term of "
                        f"{SOURCES['main']} and no shape of {SOURCES['main-shapes']}")
    for label in sorted(set(entries.rules) - set(labels)):
        problems.append(f"{where} has an entry for the rule {label!r}, and {SOURCES['main']} "
                        "has no SWRL rule with this label")
    annotated = {(main.value(a, OWL.annotatedSource), main.value(a, OWL.annotatedProperty))
                 for a in main.subjects(RDF.type, OWL.Axiom)}
    for key in sorted(entries.annotations):
        one(f"the entry for the axiom annotations of {main.qname(key[0])} and "
            f"{main.qname(key[1])}", entries.annotations[key])
        if key not in annotated:
            problems.append(f"{where} has an entry for the axiom annotations of {key[0]} and "
                            f"{key[1]}, and {SOURCES['main']} has no such axiom annotation")
    return problems


def inferred_only(graph):
    """The properties flagged gsn:inferredOnly true. A rule derives them and a case never
    asserts them, so they belong to the rule layer."""
    return {s for s, o in graph.subject_objects(GSN.inferredOnly)
            if isinstance(o, Literal) and o.toPython() is True}


def prune(graph, triples):
    """Drop the rule layer: the rules, and the inferred-only properties that only the rules
    use. The publication metadata leaves in another way: no header copies it."""
    helpers = inferred_only(graph)
    kept = set()
    for triple in triples:
        subject, predicate, obj = triple
        if str(predicate).startswith(str(SWRL)) or predicate == SWRLA.isRuleEnabled:
            continue
        if is_swrl(graph, subject):
            continue
        if subject in helpers or obj in helpers:
            continue
        if isinstance(obj, URIRef) and str(obj).startswith(str(SWRL)):
            continue
        kept.add(triple)
    # The rdf:List cells of the body and the head of a rule are blank nodes with no type, so
    # no test above removes them, and they point at variables that are gone.
    return rooted(graph, kept)


def rooted(graph, triples):
    """Drop each blank node that nothing leads to any more.

    A blank node stays if a root of the file leads to it. A root is a named term, or a blank
    node that is a root in the source too: an axiom annotation or a general class axiom.
    Reachability from the kept triples alone would let an orphaned chain vouch for itself.
    """
    inner = {o for o in graph.objects() if isinstance(o, BNode)}

    def is_root(node):
        return not isinstance(node, BNode) or node not in inner

    outgoing = {}
    for triple in triples:
        outgoing.setdefault(triple[0], []).append(triple[2])
    reachable, frontier = set(), [t[2] for t in triples if is_root(t[0])]
    while frontier:
        node = frontier.pop()
        if not isinstance(node, BNode) or node in reachable:
            continue
        reachable.add(node)
        frontier.extend(outgoing.get(node, ()))
    return {t for t in triples if is_root(t[0]) or t[0] in reachable}


def strip_prose(graph, triples, prose=PROSE):
    """Drop the words and keep the logic. Only whole triples leave, and nothing is rewritten.

    An axiom annotation that held only words is then empty: it repeats an axiom that its
    class states. It leaves too, with each blank node that only it led to.
    """
    kept = {t for t in triples if t[1] not in prose}
    empty = {t[0] for t in kept if t[1] == RDF.type and t[2] == OWL.Axiom}
    empty -= {t[0] for t in kept if t[0] in empty and t[1] not in REIFICATION}
    return rooted(graph, {t for t in kept if t[0] not in empty})


def complete_section(graph, subjects):
    triples = set()
    for subject in subjects:
        triples |= closure(graph, subject)
    # the atoms of a rule name variables, and the rule needs their declarations
    for variable in graph.subjects(RDF.type, SWRL.Variable):
        if any(variable in (t[2],) for t in triples):
            triples.add((variable, RDF.type, SWRL.Variable))
    return triples


def add_support(graph, triples):
    """Declare what the file uses but does not own, so that the file parses alone.

    Two kinds: a gsn: term that an axiom of another section defines, and an external
    annotation property or datatype. Each gets a bare rdf:type and no definition.
    """
    owned = {t[0] for t in triples}
    named = {x for t in triples for x in t if isinstance(x, URIRef)}
    used_predicates = {t[1] for t in triples}
    support = set()
    for term in named | used_predicates:
        if term in owned or term == RDF.type:
            continue
        for kind in graph.objects(term, RDF.type):
            if kind in DECLARATION:
                support.add((term, RDF.type, kind))
    return support


# --------------------------------------------------------------------------- OntoGSN-Main

def main_header(graph, module, value, scope, version):
    """The owl:Ontology node of a file of OntoGSN-Main.

    The file with all sections has the IRI of OntoGSN-Main, and so has the file of Core GSN,
    because each other section builds on it. The file of an extension has a blank node: it
    is no ontology with a name of its own, and a tool can load it beside the file of Core
    GSN. Two files with one ontology IRI do not load into one OWL API manager.

    'complete' carries the publication metadata. The other scopes carry only what
    identifies the file: its source and its version.
    """
    whole = module == "full"
    node = ONTOLOGY if whole or module == BASE else BNode(f"ontology-{module}")
    out = {(node, RDF.type, OWL.Ontology),
           (node, OWL.versionInfo, Literal(version)),
           (node, DC.source, Literal(str(ONTOLOGY)))}
    title = "OntoGSN-Main" if whole else f"OntoGSN-Main: {value}"
    out.add((node, DC.title, Literal(title, lang="en")))
    builds_on = "" if whole or module == BASE else (
        f"The section uses terms of the {SECTION_VALUE[BASE]} section, and this file holds "
        f"only their declarations. Load it together with the file of the "
        f"{SECTION_VALUE[BASE]} section. ")
    out.add((node, DC.description, Literal(
        f"The {scope} "
        f"{'ontology' if whole else value + ' section'} of OntoGSN-Main. "
        f"Generated from ontogsn-main.ttl by development/dev_tools/variants.py. "
        f"{builds_on}{MAIN_CARRIES[scope]}", lang="en")))
    if scope == "complete":
        skip = {RDF.type, OWL.versionInfo, DC.title, DC.description, DC.source}
        if not whole:
            # a section is not the document of a version, and a blank node takes no
            # version IRI
            skip |= {OWL.versionIRI, OWL.priorVersion}
        for predicate, obj in graph.predicate_objects(ONTOLOGY):
            if predicate in skip:
                continue
            out.add((node, predicate, obj))
            # an agent node, such as the publisher with its name and URL
            if isinstance(obj, BNode):
                out |= closure(graph, obj)
    return out


def _partition(graph, version, entries):
    """-> ({module -> (triples, section value)}, notes).

    The five sections and "full", their union. A note is a line for the person who builds:
    a subject with no section, or a declaration that no axiom uses. Both go to Core GSN, so
    that a file with all sections holds the whole source. check() fails on a subject with
    no section.
    """
    notes = []
    sections, unassigned = assign(graph, entries)
    if unassigned:
        notes.append(f"  {len(unassigned)} subjects have no section in "
                     f"{SOURCES['sections']} and are placed in Core GSN:")
        for subject in sorted(unassigned, key=str):
            name = str(subject).split("#")[-1] if isinstance(subject, URIRef) \
                else "a general class axiom"
            kinds = sorted(graph.qname(k) for k in graph.objects(subject, RDF.type))
            notes.append(f"    {name:26} {', '.join(kinds) or 'no rdf:type'}")
        sections["Core GSN"] |= set(unassigned)

    out = {}
    for module, value in MODULES:
        out[module] = (complete_section(graph, sections[value]), value)
    everything = set()
    for module, _ in MODULES:
        everything |= out[module][0]

    # The sections hold what the axioms use, so a declaration that nothing references
    # reaches no section. It is in the source, so it travels with Core GSN.
    trial = everything | main_header(graph, "full", "", "complete", version)
    trial |= add_support(graph, trial)
    residual = {t for t in graph
                if not any(isinstance(x, BNode) for x in t) and t[0] != ONTOLOGY} - trial
    if residual:
        notes.append(f"  {len(residual)} declarations are unused by any axiom and are kept in "
                     f"Core GSN:")
        for triple in sorted(residual, key=str):
            notes.append(f"    {graph.qname(triple[0]):26} declared "
                         f"{graph.qname(triple[2])}, referenced nowhere")
        core = out["core"]
        out["core"] = (core[0] | residual, core[1])
        everything |= residual

    out["full"] = (everything, "")
    return out, notes


def _main_partition(text, sections_text):
    def compute():
        graph = _parse(text)
        version = str(graph.value(ONTOLOGY, OWL.versionInfo) or "unknown")
        return _partition(graph, version, _entries(sections_text)) + (version,)
    return _cached(("partition", text, sections_text), compute)


def _main_graph(text, sections_text, scope, section):
    graph = _parse(text)
    out, _, version = _main_partition(text, sections_text)
    module = section or "full"
    triples, value = out[module]
    body = triples if scope == "complete" else prune(graph, triples)
    if scope == "skeletal":
        body = strip_prose(graph, body)
    # The header comes before the support declarations, so that a vocabulary that only the
    # header uses, such as dc:contributor, is declared too.
    body = body | main_header(graph, module, value, scope, version)
    body = body | add_support(graph, body)
    return _as_graph(body, graph)


def _as_graph(triples, prefixes_of):
    out = Graph()
    # replace=True, or rdflib keeps its own reservation of `schema` for https://schema.org/
    # and renames the binding of the ontology to `schema1`
    for prefix, uri in prefixes_of.namespaces():
        out.bind(prefix, uri, override=True, replace=True)
    for triple in triples:
        out.add(triple)
    return out


# --------------------------------------------------------------------------- the Augmentation

def augmentation_header(graph, scope, version, main_version, with_main):
    """The owl:Ontology node of a file of the Augmentation. It has the IRI of the
    Augmentation, and it states the version of the Augmentation and the version of
    OntoGSN-Main that the file holds or imports. 'complete' carries the publication
    metadata of the Augmentation."""
    iri = AUGMENTATION
    out = {(iri, RDF.type, OWL.Ontology),
           (iri, OWL.versionInfo, Literal(version)),
           (iri, GSNAUG.augmentedOntoGSNVersion, Literal(main_version)),
           (iri, DC.source, Literal(str(AUGMENTATION)))}
    if with_main:
        out |= {(iri, DC.source, Literal(str(ONTOLOGY))),
                (iri, DC.title, Literal("OntoGSN-Augmentation with OntoGSN-Main", lang="en")),
                (iri, DC.description, Literal(
                    f"The {scope} OntoGSN-Augmentation {version}, together with OntoGSN-Main "
                    f"{main_version}, which it extends. The file holds the terms of "
                    f"OntoGSN-Main, so it does not import that ontology. Generated from "
                    f"ontogsn-augmentation.ttl and ontogsn-main.ttl by "
                    f"development/dev_tools/variants.py. {AUGMENTATION_CARRIES[scope]}",
                    lang="en"))}
    else:
        out |= {(iri, DC.title, Literal("OntoGSN-Augmentation", lang="en")),
                (iri, DC.description, Literal(
                    f"The {scope} OntoGSN-Augmentation {version}. The file imports "
                    f"OntoGSN-Main {main_version} and does not hold its terms. Generated "
                    f"from ontogsn-augmentation.ttl by "
                    f"development/dev_tools/variants.py. {AUGMENTATION_CARRIES[scope]}",
                    lang="en"))}
    # an import is logic, not metadata, so each scope keeps the imports of the Augmentation
    # that the file does not hold
    for imported in graph.objects(AUGMENTATION, OWL.imports):
        if not (with_main and imported == ONTOLOGY):
            out.add((iri, OWL.imports, imported))
    if scope == "complete":
        for predicate, obj in graph.predicate_objects(AUGMENTATION):
            if predicate in (RDF.type, OWL.versionInfo, OWL.imports, DC.title,
                             DC.description, DC.source, GSNAUG.augmentedOntoGSNVersion):
                continue
            out.add((iri, predicate, obj))
            # an agent node, such as the publisher with its name and URL
            if isinstance(obj, BNode):
                out |= closure(graph, obj)
    return out


def versions(sources):
    """-> (version of OntoGSN-Main, version of the Augmentation, the version of OntoGSN-Main
    that the Augmentation names)."""
    main_graph, augmentation = _parse(sources["main"]), _parse(sources["augmentation"])
    return (str(main_graph.value(ONTOLOGY, OWL.versionInfo) or "unknown"),
            str(augmentation.value(AUGMENTATION, OWL.versionInfo) or "unknown"),
            str(augmentation.value(AUGMENTATION, GSNAUG.augmentedOntoGSNVersion)))


def _both(main_text, augmentation_text):
    """One graph of the two sources. The prefixes of the Augmentation come last, so that
    they decide a prefix that both files bind."""
    def compute():
        graph = Graph()
        for source in (_parse(main_text), _parse(augmentation_text)):
            for prefix, uri in source.namespaces():
                graph.bind(prefix, uri, override=True, replace=True)
            for triple in source:
                graph.add(triple)
        return graph
    return _cached(("both", main_text, augmentation_text), compute)


def _augmentation_graph(sources, scope, with_main):
    main_version, version, written_against = versions(sources)
    if written_against != main_version:
        # a file with the two would hold a pair that nobody checked
        raise ValueError(f"the Augmentation names OntoGSN-Main {written_against}, and "
                         f"ontogsn-main.ttl is {main_version}")
    augmentation = _parse(sources["augmentation"])
    graph = _both(sources["main"], sources["augmentation"])
    headers = closure(graph, ONTOLOGY) | closure(graph, AUGMENTATION)
    # The file of the Augmentation alone gets a declaration only for a term that the
    # Augmentation declares. The import gives the terms of OntoGSN-Main.
    declared_in = graph if with_main else augmentation
    everything = set(declared_in) - headers
    # the rule layer is read from the two sources: OntoGSN-Main flags the inferred-only
    # properties
    body = everything if scope == "complete" else prune(graph, everything)
    if scope == "skeletal":
        body = strip_prose(graph, body, AUGMENTATION_PROSE)
    # the header before the support declarations, as for OntoGSN-Main
    body = body | augmentation_header(graph, scope, version, main_version, with_main)
    body = body | add_support(declared_in, body)
    return _as_graph(body, declared_in)


# --------------------------------------------------------------------------- the shapes

def _union(texts):
    """The graphs of the given texts as one graph, with nothing added and nothing removed.
    Each ontology node stays, because the SPARQL constraints name those nodes for their
    prefixes."""
    out = Graph()
    for text in texts:
        source = _parse(text)
        for prefix, uri in source.namespaces():
            out.bind(prefix, uri, override=True, replace=True)
        for triple in source:
            out.add(triple)
    return out


def shape_sections(graph, entries):
    """-> {section value -> set of subjects} of a shapes graph.

    Each named subject has exactly one section in the design file, which `entries` holds.
    The ontology node of the file has none. A subject that breaks the rule would be in no
    section or in two, so it is an error.
    """
    sections = {value: set() for _, value in MODULES}
    problems = []
    for subject in sorted({s for s in graph.subjects() if isinstance(s, URIRef)}, key=str):
        if (subject, RDF.type, OWL.Ontology) in graph:
            continue
        values = entries.terms.get(subject, [])
        if len(values) != 1:
            problems.append(f"{subject} has {' and '.join(values) or 'no section'}")
            continue
        sections[values[0]].add(subject)
    if problems:
        raise ValueError(f"{SOURCES['sections']} must state exactly one section for each "
                         "shape: " + "; ".join(problems))
    return sections


def _shapes_section(text, sections_text, section):
    """The shapes of one section, cut from the file with all sections.

    Each SPARQL constraint reads its prefixes from the node of the shapes file, so that node
    comes with its prefix declarations. The ontology node follows the rule of OntoGSN-Main:
    the file of Core GSN has the IRI of the shapes, and the file of an extension has a
    blank node, so that a tool can load the two files together.
    """
    graph = _parse(text)
    value = SECTION_VALUE[section]
    subjects = _cached(("shape sections", text, sections_text),
                       lambda: shape_sections(graph, _entries(sections_text)))[value]
    triples = set()
    for subject in subjects:
        triples |= closure(graph, subject)
    wholes = list(graph.subjects(RDF.type, OWL.Ontology))
    if len(wholes) != 1:
        raise ValueError(f"{SOURCES['main-shapes']} must have one ontology node, and it has "
                         f"{len(wholes)}")
    whole = wholes[0]
    for declaration in graph.objects(whole, SH.declare):
        triples.add((whole, SH.declare, declaration))
        triples |= closure(graph, declaration)
    node = whole if section == BASE else BNode(f"shapes-{section}")
    triples |= {(node, RDF.type, OWL.Ontology),
                (node, DC.title, Literal(f"{graph.value(whole, DC.title)}: {value}", lang="en")),
                (node, DC.description, Literal(
                    f"The shapes of the {value} section of OntoGSN-Main. Generated from "
                    f"ontogsn-main-shapes.ttl by development/dev_tools/variants.py.",
                    lang="en"))}
    for predicate in (DC.source, OWL.versionInfo):
        for obj in graph.objects(whole, predicate):
            triples.add((node, predicate, obj))
    return _as_graph(triples, graph)


# --------------------------------------------------------------------------- one file

def _checked(row, scope, section):
    if row not in ROWS:
        raise ValueError(f"unknown row {row!r}: one of {', '.join(ROWS)}")
    if scope not in SCOPES + (SHAPES,):
        raise ValueError(f"unknown scope {scope!r}: one of {', '.join(SCOPES + (SHAPES,))}")
    if section is not None and section not in SECTIONS:
        raise ValueError(f"unknown section {section!r}: one of {', '.join(SECTIONS)}")
    if section is not None and row != "main":
        raise ValueError(f"only the row main has sections, not {row}")


def needs(row, scope):
    """The keys of SOURCES that a file of this row and scope is made from."""
    # only the row main has sections, so only its files need the design file
    if scope == SHAPES:
        return {"main": ("main-shapes", "sections"), "augmentation": ("augmentation-shapes",),
                "everything": ("main-shapes", "augmentation-shapes")}[row]
    # the Augmentation alone needs OntoGSN-Main too: for its version, and for the
    # inferred-only flags that `pruned` reads
    return ("main", "sections") if row == "main" else ("main", "augmentation")


def graph(sources, row, scope, section=None):
    """One file as a graph. `sources` maps the keys of needs(row, scope) to Turtle text."""
    _checked(row, scope, section)
    if scope == SHAPES:
        if row == "main":
            text = sources["main-shapes"]
            return _parse(text) if section is None else \
                _shapes_section(text, sources["sections"], section)
        return _union([sources[key] for key in needs(row, scope)])
    if row == "main":
        return _main_graph(sources["main"], sources["sections"], scope, section)
    return _augmentation_graph(sources, scope, with_main=(row == "everything"))


def notes(sources):
    """What the cut of OntoGSN-Main reports: the subjects with no section and the
    declarations that no axiom uses."""
    return list(_main_partition(sources["main"], sources["sections"])[1])


def canonical(sources, row, scope, section=None):
    """One file as a graph that is ready to write: build.py gave each blank node its label
    and sorted the triples."""
    out = build.canonical(graph(sources, row, scope, section))
    # build.canonical() builds the graph again, and rdflib reserves `schema` for
    # https://schema.org/. Without this the file would say `schema1:`.
    out.bind("schema", "http://schema.org/", override=True, replace=True)
    return out


def make(sources, row, scope, section=None, extension="ttl"):
    """One file as text."""
    if extension not in FORMATS:
        raise ValueError(f"unknown format {extension!r}: one of {', '.join(FORMATS)}")
    return build.serialize(canonical(sources, row, scope, section), FORMATS[extension])


def name(row, scope, section=None, extension="ttl"):
    """The file name of a file. A name with no scope is the complete ontology."""
    _checked(row, scope, section)
    parts = ["ontogsn", row]
    if scope != "complete":
        parts.append(scope)
    if section:
        parts.append(section)
    return "-".join(parts) + "." + extension


def cells():
    """Each file that this module makes and that no stored file holds, as (row, scope,
    section, extension). The complete ontology of each row and its shapes in Turtle are
    stored files."""
    out = []
    for scope in SCOPES:
        for section in (None,) + SECTIONS:
            if scope == "complete" and section is None:
                continue
            out += [("main", scope, section, extension) for extension in FORMATS]
    for row in ("augmentation", "everything"):
        for scope in ("pruned", "skeletal"):
            out += [(row, scope, None, extension) for extension in FORMATS]
    for row in ROWS:
        out += [(row, SHAPES, None, extension) for extension in FORMATS if extension != "ttl"]
    for section in SECTIONS:
        out += [("main", SHAPES, section, extension) for extension in FORMATS]
    return out


def read_sources(keys, repo=REPO):
    """The text of the given sources, from the working tree."""
    sources = {}
    for key in keys:
        with open(os.path.join(repo, SOURCES[key]), encoding="utf-8") as handle:
            sources[key] = handle.read()
    return sources


# --------------------------------------------------------------------------- the checks

def _rule_layer(triples, helpers):
    """The triples that belong to the rule layer: a rule, or an inferred-only property."""
    return [t for t in triples
            if str(t[1]).startswith(str(SWRL)) or t[1] == SWRLA.isRuleEnabled
            or (isinstance(t[2], URIRef) and str(t[2]).startswith(str(SWRL)))
            or any(x in helpers for x in t)]


def _expected(graph, body, scope, helpers, prose):
    """The triples of the body of a source that a file of this scope must hold.

    At pruned the rule layer leaves. At skeletal the prose leaves too, and with it each
    axiom annotation that held only prose. This says it again in another way than prune()
    and strip_prose() do, so that the check does not repeat an error of theirs.
    """
    if scope == "complete":
        return set(body)
    in_rules = set(graph.subjects(RDF.type, SWRL.Variable))
    # a rule with its atoms, and an inferred-only property with the class expressions of
    # its domain and its range
    for top in set(graph.subjects(RDF.type, SWRL.Imp)) | helpers:
        in_rules |= {t[0] for t in closure(graph, top)}
    kept = {t for t in body if t[0] not in in_rules} - set(_rule_layer(body, helpers))
    if scope == "skeletal":
        kept = {t for t in kept if t[1] not in prose}
        empty = {t[0] for t in kept if t[1] == RDF.type and t[2] == OWL.Axiom}
        empty -= {t[0] for t in kept if t[0] in empty and t[1] not in REIFICATION}
        kept = {t for t in kept if t[0] not in empty}
    return kept


def _same(made, rebuilt):
    """True if the two graphs say the same thing. The labels of build.canonical() come from
    the structure, so equal triples after it prove this in a short time. If they differ,
    the slow comparison of build.verify() decides."""
    one, two = (set(build.canonical(build._without_list_typing(g))) for g in (made, rebuilt))
    return one == two or build.verify(made, rebuilt)[0]


def _show(graph, triples, limit=5):
    def term(x):
        return graph.qname(x) if isinstance(x, URIRef) else str(x)[:40]
    return "; ".join(" ".join(term(x) for x in t) for t in sorted(triples, key=str)[:limit])


def check(sources):
    """-> (lines of a report, problems). No problem means that each file is what its name
    says.

    The checks read the files that this module makes, and no stored file. A file keeps the
    blank nodes of its source, so the comparisons are exact: they need no isomorphism.
    Each file in each format is also read again and compared with its graph.
    """
    lines, problems = [], []
    main, augmentation = _parse(sources["main"]), _parse(sources["augmentation"])
    main_body = set(main) - closure(main, ONTOLOGY)
    augmentation_body = set(augmentation) - closure(augmentation, AUGMENTATION)
    both = _both(sources["main"], sources["augmentation"])
    helpers = inferred_only(both)

    def nodes(g):
        return set(g.subjects(RDF.type, OWL.Ontology))

    def scope_holds(label, g, scope, source, header, prose):
        """A file adds nothing to its source outside its header, and a lower scope holds
        what its name says."""
        added = {t for t in g if t[0] not in header} - source
        if added:
            problems.append(f"{label} holds {len(added)} triple(s) that no source holds: "
                            + _show(g, added))
        if scope != "complete":
            rules = _rule_layer(g, helpers)
            if rules:
                problems.append(f"{label} holds {len(rules)} triple(s) of the rule layer: "
                                + _show(g, rules))
        if scope == "skeletal":
            words = [t for t in g if t[1] in prose and t[0] not in header]
            if words:
                problems.append(f"{label} holds {len(words)} triple(s) of prose: "
                                + _show(g, words))

    # each term, each rule and each shape has one section, and each entry names something
    section_problems_found = section_problems(sources)
    problems += section_problems_found
    entries = _entries(sources["sections"])
    lines.append(f"{SOURCES['sections']}: "
                 + ("each term, each rule and each shape of OntoGSN-Main has one section, "
                    f"and each of the {len(entries.terms) + len(entries.rules)} entries and "
                    f"{len(entries.annotations)} entries for axiom annotations names "
                    "something that exists" if not section_problems_found
                    else f"{len(section_problems_found)} problems"))

    # OntoGSN-Main: the five sections cover the ontology, at each scope
    for scope in SCOPES:
        whole = graph(sources, "main", scope)
        if nodes(whole) != {ONTOLOGY}:
            problems.append(f"{name('main', scope)} does not have the IRI of OntoGSN-Main "
                            "as its one ontology node")
        scope_holds(name("main", scope), whole, scope, set(main), {ONTOLOGY}, PROSE)
        union = set()
        for section in SECTIONS:
            label = name("main", scope, section)
            part = graph(sources, "main", scope, section)
            header = nodes(part)
            wanted = len(header) == 1 and (
                header == {ONTOLOGY} if section == BASE
                else isinstance(next(iter(header)), BNode))
            if not wanted:
                problems.append(f"{label} does not have the ontology node of its section: "
                                f"the IRI of OntoGSN-Main for {BASE}, a blank node for "
                                "each other section")
            scope_holds(label, part, scope, set(main), header, PROSE)
            union |= {t for t in part if t[0] not in header}
        lost = {t for t in whole if t[0] != ONTOLOGY} - union
        if lost:
            problems.append(f"{len(lost)} triple(s) of {name('main', scope)} are in no "
                            f"section file: " + _show(main, lost))
        expected = _expected(main, main_body, scope, helpers, PROSE)
        if scope != "complete":
            # a lower scope has no publication metadata, so it does not declare the
            # vocabulary that only the metadata uses
            expected = {t for t in expected
                        if isinstance(t[0], BNode) or str(t[0]).startswith(str(GSN))}
        lost = expected - set(whole)
        if lost:
            problems.append(f"{name('main', scope)} lacks {len(lost)} triple(s) of "
                            f"{SOURCES['main']}: " + _show(main, lost))
        lines.append(f"OntoGSN-Main, {scope}: the file with all sections holds each of the "
                     f"{len(expected)} triples that the scope keeps, and the "
                     f"{len(SECTIONS)} section files hold each triple of that file")

    # the Augmentation alone, and with OntoGSN-Main
    for row, body in (("augmentation", augmentation_body),
                      ("everything", main_body | augmentation_body)):
        for scope in SCOPES:
            label = name(row, scope)
            g = graph(sources, row, scope)
            if nodes(g) != {AUGMENTATION}:
                problems.append(f"{label} does not have the IRI of the Augmentation as "
                                "its one ontology node")
            scope_holds(label, g, scope, set(main) | set(augmentation), {AUGMENTATION},
                        AUGMENTATION_PROSE)
            expected = _expected(both, body, scope, helpers, AUGMENTATION_PROSE)
            lost = expected - set(g)
            if lost:
                problems.append(f"{label} lacks {len(lost)} triple(s) of the sources: "
                                + _show(g, lost))
            lines.append(f"{row}, {scope}: the file holds each of the {len(expected)} "
                         "triples that the scope keeps")

    # the shapes: each shape is in exactly one section, and the cuts cover the file
    shapes = _parse(sources["main-shapes"])
    try:
        shape_sections(shapes, entries)
    except ValueError as error:
        # section_problems() named each shape
        if not section_problems_found:
            problems.append(f"{SOURCES['main-shapes']}: {error}")
    else:
        wholes = nodes(shapes)
        union, count = set(), 0
        for section in SECTIONS:
            label = name("main", SHAPES, section)
            cut = graph(sources, "main", SHAPES, section)
            header = nodes(cut)
            wanted = len(header) == 1 and (
                header == wholes if section == BASE
                else isinstance(next(iter(header)), BNode))
            if not wanted:
                problems.append(f"{label} does not have the ontology node of its section: "
                                f"the IRI of the shapes for {BASE}, a blank node for each "
                                "other section")
            bare = {str(o) for o in cut.objects(None, SH.prefixes)
                    if (o, SH.declare, None) not in cut}
            if bare:
                problems.append(f"{label} holds no prefix declaration on "
                                + ", ".join(sorted(bare)))
            added = {t for t in cut if t[0] not in nodes(cut)} - set(shapes)
            if added:
                problems.append(f"{label} holds {len(added)} triple(s) that the shapes "
                                "file does not hold: " + _show(cut, added))
            count += len(set(cut.subjects(RDF.type, SH.NodeShape))
                         | set(cut.subjects(RDF.type, SH.PropertyShape)))
            union |= set(cut)
        lost = {t for t in shapes if t[0] not in wholes} - union
        if lost:
            problems.append(f"{len(lost)} triple(s) of {SOURCES['main-shapes']} are in no "
                            "section file: " + _show(shapes, lost))
        lines.append(f"shapes of OntoGSN-Main: each of the {count} shapes is in one section "
                     f"file, and the {len(SECTIONS)} files hold each triple of the shapes")
    two = set(shapes) | set(_parse(sources["augmentation-shapes"]))
    if set(graph(sources, "everything", SHAPES)) != two:
        problems.append(f"{name('everything', SHAPES)} is not the two shapes files as one")

    # no file names a section as an ontology of its own
    forbidden = {URIRef(f"{base}/{section}") for section in SECTIONS
                 for base in (ONTOLOGY, SHAPES_IRI)}
    made = {}
    for row, scope, section, extension in cells():
        made.setdefault((row, scope, section), []).append(extension)
    for (row, scope, section), extensions in made.items():
        g = canonical(sources, row, scope, section)
        named = {x for t in g for x in t if isinstance(x, URIRef)} & forbidden
        if named:
            problems.append(f"{name(row, scope, section)} names "
                            + ", ".join(sorted(named)))
        for extension in extensions:
            rebuilt = Graph()
            rebuilt.parse(data=build.serialize(g, FORMATS[extension]),
                          format=FORMATS[extension])
            if not _same(g, rebuilt):
                problems.append(f"{name(row, scope, section, extension)} does not parse "
                                "back to the graph that it was made from")
    count = sum(len(extensions) for extensions in made.values())
    lines.append(f"{count} files: no one names a section as an ontology of its own, and each "
                 "one parses back to its graph")
    return lines, problems


def main():
    ap = argparse.ArgumentParser(description="Make one derived file of OntoGSN.")
    ap.add_argument("--row", choices=ROWS, default="main")
    ap.add_argument("--scope", choices=SCOPES + (SHAPES,), default="complete")
    ap.add_argument("--section", choices=SECTIONS,
                    help="a section of the standard; only with --row main")
    ap.add_argument("--format", choices=sorted(FORMATS), default="ttl", dest="extension")
    ap.add_argument("-o", "--output", help="write to this file; without it, to standard output")
    ap.add_argument("--list", action="store_true",
                    help="print the name of each file that this module makes, and stop")
    ap.add_argument("--check", action="store_true",
                    help="make sure that each file is what its name says, and stop")
    args = ap.parse_args()

    if args.list:
        for row, scope, section, extension in cells():
            print(name(row, scope, section, extension))
        return
    if args.check:
        try:
            lines, problems = check(read_sources(SOURCES))
        except ValueError as error:
            sys.exit(str(error))
        for line in lines:
            print(line)
        if problems:
            sys.exit("\n" + "\n".join(problems))
        return
    try:
        text = make(read_sources(needs(args.row, args.scope)), args.row, args.scope,
                    args.section, args.extension)
    except ValueError as error:
        sys.exit(str(error))
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    else:
        sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
