# -*- coding: utf-8 -*-
"""The section of each term, each rule and each shape of OntoGSN-Main.

    python development/dev_tools/sections.py          # print the number of entries

A section is a section of the GSN Community Standard v3: Core GSN or one of the four
extensions. OntoGSN-Main and its shapes do not state the section of a term. The file
development/design/ontogsn-design-sections.ttl states it, with one statement for each entry:

    gsn:Goal gsndesign:section gsndesign:sec-core .
    gsnsh:GoalShape gsndesign:section gsndesign:sec-core .
    [ rdfs:label "Assumption Invalidation" ; gsndesign:section gsndesign:sec-dialectic ] .
    [ owl:annotatedSource gsn:Argument ; owl:annotatedProperty rdfs:subClassOf ;
      gsndesign:section gsndesign:sec-confidence ] .

A term and a shape have an IRI, and the IRI is the key. A SWRL rule is a blank node in the
source, so its key is its rdfs:label. An axiom annotation is a blank node too. It has the
section of the term that it annotates, and it needs no entry. An entry with
owl:annotatedSource and owl:annotatedProperty gives another section to each axiom annotation
of that term and that property. A general class axiom has no key, and it is in Core GSN.

read() takes the Turtle text of the file and reads no file, so that variants.py can call it
in a browser. load() reads the file of the repository. The module needs only rdflib.
"""
import os

from rdflib import BNode, Graph, Namespace, RDFS, URIRef
from rdflib.namespace import OWL

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = "development/design/ontogsn-design-sections.ttl"

DESIGN = Namespace("https://w3id.org/OntoGSN/design#")

# section key -> the name of the section. The key is the last part of the name of a section
# file, and gsndesign:sec-<key> is the section in the design record.
MODULES = [
    ("core", "Core GSN"),
    ("pattern", "Argument Pattern Extension"),
    ("modular", "Modular Extension"),
    ("confidence", "Confidence Argument Extension"),
    ("dialectic", "Dialectic Extension"),
]
VALUE_OF = {DESIGN["sec-" + key]: value for key, value in MODULES}
IRI_OF = {value: iri for iri, value in VALUE_OF.items()}
# the section of a general class axiom
GENERAL = "Core GSN"


class Sections:
    """The entries of the design file. Each table maps a key to the sorted list of the names
    of its sections. A list with more than one name is a mistake, and so is each line of
    `problems`: an entry with no key, or with a value that is no section of OntoGSN-Main."""

    def __init__(self):
        self.terms = {}           # the IRI of a term or of a shape
        self.rules = {}           # the rdfs:label of a SWRL rule
        self.annotations = {}     # (owl:annotatedSource, owl:annotatedProperty)
        self.problems = []

    def term(self, iri):
        """The name of the section of a term or of a shape, or "" if it has no entry."""
        return (self.terms.get(iri) or [""])[0]

    def rule(self, label):
        """The name of the section of the rule with this rdfs:label, or ""."""
        return (self.rules.get(str(label)) or [""])[0]


def read(text):
    """-> the Sections of the Turtle text of the design file."""
    graph = Graph()
    graph.parse(data=text, format="turtle")
    found = Sections()

    def add(table, key, value):
        table[key] = sorted(set(table.get(key, [])) | {value})

    for subject, section in sorted(graph.subject_objects(DESIGN.section), key=str):
        value = VALUE_OF.get(section)
        labels = sorted(str(label) for label in graph.objects(subject, RDFS.label))
        sources = sorted(graph.objects(subject, OWL.annotatedSource), key=str)
        properties = sorted(graph.objects(subject, OWL.annotatedProperty), key=str)
        if isinstance(subject, URIRef):
            name = str(subject)
        elif labels:
            name = "the rule " + " / ".join(labels)
        elif sources:
            name = "the axiom annotations of " + " / ".join(str(s) for s in sources)
        else:
            name = "a blank node"
        if value is None:
            found.problems.append(f"{name} has the value {section}, which is no section of "
                                  "OntoGSN-Main")
        elif isinstance(subject, URIRef):
            add(found.terms, subject, value)
        elif not isinstance(subject, BNode):
            found.problems.append(f"{name} is no term and no blank node")
        elif len(labels) == 1 and not sources and not properties:
            add(found.rules, labels[0], value)
        elif len(sources) == 1 and len(properties) == 1 and not labels:
            add(found.annotations, (sources[0], properties[0]), value)
        else:
            found.problems.append(f"{name} has no key: a rule has one rdfs:label, and the "
                                  "axiom annotations of a term have one owl:annotatedSource "
                                  "and one owl:annotatedProperty")
    return found


_LOADED = {}


def load(path=None):
    """The Sections of the file of the repository. A second call reads no file."""
    path = path or os.path.join(REPO, PATH)
    if path not in _LOADED:
        with open(path, encoding="utf-8") as handle:
            _LOADED[path] = read(handle.read())
    return _LOADED[path]


if __name__ == "__main__":
    loaded = load()
    print(f"{PATH}: {len(loaded.terms)} terms and shapes, {len(loaded.rules)} rules, "
          f"{len(loaded.annotations)} entries for axiom annotations")
    for line in loaded.problems:
        print(line)
