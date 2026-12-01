# -*- coding: utf-8 -*-
"""Check that the alignment files load, and that each term they name exists.

    python development/dev_tools/align_check.py            # report
    python development/dev_tools/align_check.py --check    # CI: exit 1 on any finding
    python development/dev_tools/align_check.py -v         # also list what was counted

The alignment is one file for each aligned model, and alignments/ontogsn-align.ttl imports
them. release_check.py compares their versions, and doc_counts.py counts their mappings.
Neither asks whether a mapping still names a term that exists. A term of OntoGSN that is
renamed or removed leaves its mapping behind, and no other check sees it. This one does.

Five things, in the order in which they can fail:

    1. each file parses and declares one ontology, with the IRI that the catalog names
    2. each import of ontogsn-align.ttl leads to a file of this repository
    3. each term of OntoGSN, of the Augmentation and of the alignment itself is declared
       in the file that owns its namespace
    4. each term of an aligned model is declared in the local copy of that model, where
       this repository holds one
    5. each SKOS mapping has its subject in OntoGSN or the Augmentation and its object in
       the aligned model of its file, and no pair of terms has two mapping properties

Step 4 covers ARGO, whose file is vendored in alignments/vendor/, and SACM, whose elements
get a name in the SACM file itself. No copy of AIF or of AMO is in this repository, so the
terms of these two models are counted and not looked up. The report says so.

Everything here is pure Python over files of this repository. The check gates in
check_all.py: a finding is a mapping that names nothing.
"""
import argparse
import os
import sys
import xml.etree.ElementTree as ET

from rdflib import OWL, RDF, SKOS, Graph, URIRef
from rdflib.namespace import DCTERMS

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALIGNMENTS = "alignments"
ROOT = "alignments/ontogsn-align.ttl"
CATALOG = "alignments/catalog-v001.xml"
ONTOLOGY = "ontology/serializations/ontogsn.ttl"
AUGMENTATION = "augmentation/ontogsn-augmentation.ttl"

GSN = "https://w3id.org/OntoGSN/ontology#"
GSNAUG = "https://w3id.org/OntoGSN/augmentation#"
GSNALIGN = "https://w3id.org/OntoGSN/alignment#"
GSNSACM = "https://w3id.org/OntoGSN/alignment/sacm#"

# the ontology IRIs that are files of this repository, other than the alignment files
LOCAL_ONTOLOGIES = {
    "https://w3id.org/OntoGSN/ontology": ONTOLOGY,
    "https://w3id.org/OntoGSN/augmentation": AUGMENTATION,
}

# For each alignment file: the namespaces of the aligned model, and the file that declares
# its terms. None means that this repository holds no copy of the model.
MODELS = {
    "alignments/ontogsn-align-argo.ttl": {
        "name": "ARGO",
        "namespaces": ("http://www.github/argumentsontology/", "http://www.github/argumentsontology#"),
        "source": "alignments/vendor/argo.ttl"},
    "alignments/ontogsn-align-aif.ttl": {
        "name": "AIF",
        "namespaces": ("http://www.arg.dundee.ac.uk/aif#",),
        "source": None},
    "alignments/ontogsn-align-amo.ttl": {
        "name": "AMO",
        "namespaces": ("http://purl.org/spar/amo/",),
        "source": None},
    "alignments/ontogsn-align-sacm.ttl": {
        "name": "SACM",
        "namespaces": (GSNSACM,),
        "source": "alignments/ontogsn-align-sacm.ttl"},
}

MAPPING_PROPERTIES = (SKOS.exactMatch, SKOS.closeMatch, SKOS.broadMatch, SKOS.narrowMatch,
                      SKOS.relatedMatch)
CATALOG_NS = "{urn:oasis:names:tc:entity:xmlns:xml:catalog}"


def load(relative):
    return Graph().parse(os.path.join(REPO, relative), format="turtle")


def short(iri):
    for namespace, prefix in ((GSNSACM, "gsnsacm:"), (GSNALIGN, "gsnalign:"), (GSNAUG, "gsnaug:"),
                              (GSN, "gsn:"), (str(SKOS), "skos:")):
        if iri.startswith(namespace):
            return prefix + iri[len(namespace):]
    return "<{}>".format(iri)


def iris(graph):
    """Each IRI that a graph names as a subject, a predicate or an object."""
    found = set()
    for triple in graph:
        found.update(str(node) for node in triple if isinstance(node, URIRef))
    return found


def declared(graph):
    """The IRIs that a graph gives a type to."""
    return {str(s) for s in graph.subjects(RDF.type, None) if isinstance(s, URIRef)}


def catalog():
    """-> {ontology IRI: path of its file, relative to the repository}."""
    tree = ET.parse(os.path.join(REPO, CATALOG))
    return {node.get("name"): ALIGNMENTS + "/" + node.get("uri")
            for node in tree.getroot().iter(CATALOG_NS + "uri")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="exit 1 on any finding")
    parser.add_argument("-v", "--verbose", action="store_true", help="list what was counted")
    args = parser.parse_args()

    findings, notes, counted = [], [], []
    mapped = catalog()

    # 1. the files parse, and each declares the ontology that the catalog names
    graphs = {}
    for path in [ROOT] + sorted(MODELS):
        if not os.path.exists(os.path.join(REPO, path)):
            findings.append("{}: the file is missing".format(path))
            continue
        try:
            graphs[path] = load(path)
        except Exception as error:  # a syntax error of any kind is the finding
            findings.append("{}: does not parse: {}".format(path, str(error).splitlines()[0]))
            continue
        ontologies = sorted(str(s) for s in graphs[path].subjects(RDF.type, OWL.Ontology))
        if len(ontologies) != 1:
            findings.append("{}: declares {} ontologies, expected one".format(path, len(ontologies)))
        elif path != ROOT and mapped.get(ontologies[0]) != path:
            findings.append("{}: declares <{}>, and the catalog does not map that IRI to this "
                            "file".format(path, ontologies[0]))
    for iri, path in sorted(mapped.items()):
        if not os.path.exists(os.path.join(REPO, path)):
            findings.append("{}: maps <{}> to {}, which is missing".format(CATALOG, iri, path))

    # 2. the imports of the root file lead to files of this repository
    if ROOT in graphs:
        imports = sorted(str(o) for o in graphs[ROOT].objects(None, OWL.imports))
        for iri in imports:
            if iri not in mapped and iri not in LOCAL_ONTOLOGIES:
                findings.append("{}: imports <{}>, which is no file of this repository and is "
                                "not in the catalog".format(ROOT, iri))
        for path in sorted(MODELS):
            if path in graphs and not any(mapped.get(iri) == path for iri in imports):
                findings.append("{}: does not import {}".format(ROOT, path))
        counted.append("{} imports of {}".format(len(imports), ROOT))

    # 3. the terms of OntoGSN, of the Augmentation and of the alignment are declared
    owners = [(GSN, "OntoGSN", declared(load(ONTOLOGY))),
              (GSNAUG, "the Augmentation", declared(load(AUGMENTATION)))]
    bridge = set()
    for graph in graphs.values():
        bridge |= {iri for iri in declared(graph) if iri.startswith(GSNALIGN)}
    owners.append((GSNALIGN, "an alignment file", bridge))
    for path, graph in sorted(graphs.items()):
        used = iris(graph)
        for namespace, owner, known in owners:
            terms = sorted(iri for iri in used if iri.startswith(namespace))
            for iri in terms:
                if iri not in known:
                    findings.append("{}: names {}, which {} does not declare".format(
                        path, short(iri), owner))
            if terms:
                counted.append("{}: {} terms of {}".format(path, len(terms), owner))

    # 4. the terms of each aligned model are declared in its local copy
    for path, model in sorted(MODELS.items()):
        if path not in graphs:
            continue
        terms = sorted(iri for iri in iris(graphs[path]) if iri.startswith(model["namespaces"]))
        if model["source"] is None:
            notes.append("{}: {} terms of {} are not looked up, because this repository holds "
                         "no copy of {}".format(path, len(terms), model["name"], model["name"]))
            continue
        source = graphs[path] if model["source"] == path else load(model["source"])
        known = declared(source)
        for iri in terms:
            if iri not in known:
                findings.append("{}: names {}, which {} does not declare".format(
                    path, short(iri), model["source"]))
        counted.append("{}: {} terms of {}, looked up in {}".format(
            path, len(terms), model["name"], model["source"]))

    # the names that the SACM file gives to elements of the metamodel
    sacm = graphs.get("alignments/ontogsn-align-sacm.ttl")
    if sacm is not None:
        names = sorted(str(s) for s in sacm.subjects(RDF.type, SKOS.Concept))
        targets = {str(o) for p in MAPPING_PROPERTIES for o in sacm.objects(None, p)}
        for iri in names:
            node = URIRef(iri)
            for prop, label in ((SKOS.prefLabel, "skos:prefLabel"), (SKOS.notation, "skos:notation"),
                                (DCTERMS.source, "terms:source")):
                if (node, prop, None) not in sacm:
                    findings.append("alignments/ontogsn-align-sacm.ttl: {} has no {}".format(
                        short(iri), label))
            if iri not in targets:
                notes.append("alignments/ontogsn-align-sacm.ttl: no mapping leads to {}".format(
                    short(iri)))

    # 5. each mapping goes from OntoGSN or the Augmentation to the model of its file
    total = 0
    for path, model in sorted(MODELS.items()):
        if path not in graphs:
            continue
        pairs = {}
        for prop in MAPPING_PROPERTIES:
            for s, o in graphs[path].subject_objects(prop):
                total += 1
                pairs.setdefault((str(s), str(o)), []).append(short(str(prop)))
                if not str(s).startswith((GSN, GSNAUG, GSNALIGN)):
                    findings.append("{}: the subject of the mapping {} {} {} is not a term of "
                                    "OntoGSN, of the Augmentation or of the alignment".format(
                                        path, short(str(s)), short(str(prop)), short(str(o))))
                if not str(o).startswith(model["namespaces"]):
                    findings.append("{}: the object of the mapping {} {} {} is not a term of "
                                    "{}".format(path, short(str(s)), short(str(prop)),
                                                short(str(o)), model["name"]))
        for (s, o), props in sorted(pairs.items()):
            if len(props) > 1:
                findings.append("{}: {} and {} have {} mapping properties: {}".format(
                    path, short(s), short(o), len(props), ", ".join(sorted(props))))
    if ROOT in graphs and any(True for p in MAPPING_PROPERTIES for _ in graphs[ROOT].subject_objects(p)):
        findings.append("{}: states a mapping, and it is the file that only imports".format(ROOT))
    counted.append("{} SKOS mappings in {} files".format(total, len(MODELS)))

    if args.verbose:
        for line in counted:
            print("  counted: " + line)
    for line in notes:
        print("  note: " + line)
    for line in findings:
        print("  FINDING: " + line)
    print("\n{} file(s), {} finding(s), {} note(s)".format(len(graphs), len(findings), len(notes)))
    if findings and args.check:
        sys.exit(1)


if __name__ == "__main__":
    main()
