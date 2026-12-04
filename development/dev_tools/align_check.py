# -*- coding: utf-8 -*-
"""Check that the alignment files load, and that each term they name exists.

    python development/dev_tools/align_check.py            # report
    python development/dev_tools/align_check.py --check    # CI: exit 1 on any finding
    python development/dev_tools/align_check.py -v         # also list what was counted
    python development/dev_tools/align_check.py --online   # also look up the terms of AIF

The alignment is one file for each aligned model, and alignments/ontogsn-align.ttl imports
them. release_check.py compares their versions, and doc_counts.py counts their mappings.
Neither asks whether a mapping still names a term that exists. A term of OntoGSN-Main that is
renamed or removed leaves its mapping behind, and no other check sees it. This one does.

Five things, in the order in which they can fail:

    1. each file parses and declares one ontology, with the IRI that the catalog names
    2. each import of ontogsn-align.ttl leads to a file of this repository
    3. each term of OntoGSN-Main, of the Augmentation and of the alignment itself is declared
       in the file that owns its namespace
    4. each term of an aligned model is declared in the local copy of that model, where
       this repository holds one
    5. each SKOS mapping has its subject in OntoGSN-Main or the Augmentation and its object in
       the aligned model of its file, and no pair of terms has two mapping properties

Step 4 covers ARGO and AMO, whose files are vendored in alignments/vendor/, and SACM,
whose elements get a name in the SACM file itself. The file of AIF states no license, so
this repository holds no copy of it. The terms of AIF are counted and not looked up, and
the report says so. With --online, the check downloads the file of AIF, makes sure that it
is the file that the design record of the alignment names by its checksum, and looks the
terms up in it. The download is not kept. check_all.py runs the check without --online,
because a check that gates must not wait for another host.

Everything here is pure Python over files of this repository. The check gates in
check_all.py: a finding is a mapping that names nothing.
"""
import argparse
import hashlib
import os
import re
import sys
import urllib.request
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
        "source": None,
        # where --online reads the file, and the node of the record that holds its checksum
        "online": "https://arg-tech.org/wp-content/uploads/AIF.owl",
        "record_node": "https://w3id.org/OntoGSN/alignment/design#aif-owl-1.0"},
    "alignments/ontogsn-align-amo.ttl": {
        "name": "AMO",
        "namespaces": ("http://purl.org/spar/amo/",),
        "source": "alignments/vendor/amo.ttl"},
    "alignments/ontogsn-align-sacm.ttl": {
        "name": "SACM",
        "namespaces": (GSNSACM,),
        "source": "alignments/ontogsn-align-sacm.ttl"},
}

MAPPING_PROPERTIES = (SKOS.exactMatch, SKOS.closeMatch, SKOS.broadMatch, SKOS.narrowMatch,
                      SKOS.relatedMatch)
CATALOG_NS = "{urn:oasis:names:tc:entity:xmlns:xml:catalog}"
RECORD = "development/design/ontogsn-align-design.ttl"
OWL_XML = "{http://www.w3.org/2002/07/owl#}"
TIMEOUT = 30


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


def online_terms(model):
    """-> (the IRIs that the file of a model declares, None), or (None, the reason why not).

    The file is in the OWL/XML syntax, which rdflib does not read, so the declarations are
    read from the XML. The checksum is the one of matching.file_checksum: SHA-256 over the
    bytes with the line ends as LF."""
    recorded = Graph().parse(os.path.join(REPO, RECORD), format="turtle").value(
        URIRef(model["record_node"]), URIRef("https://w3id.org/OntoGSN/design#fileChecksum"))
    try:
        request = urllib.request.Request(model["online"], headers={"User-Agent": "align_check"})
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = response.read()
    except Exception as error:  # no network, or the host does not answer
        return None, "{} did not answer ({})".format(model["online"], type(error).__name__)
    digest = hashlib.sha256(re.sub(b"\r\n?", b"\n", data)).hexdigest()
    if recorded is None or str(recorded) != digest:
        return None, ("{} serves a file with the checksum {}..., and the record names "
                      "{}...".format(model["online"], digest[:12], str(recorded)[:12]))
    root = ET.fromstring(data)
    base = root.get("{http://www.w3.org/XML/1998/namespace}base", "")
    found = set()
    for declaration in root.iter(OWL_XML + "Declaration"):
        for entity in declaration:
            iri = entity.get("IRI")
            if iri:
                found.add(base + iri if iri.startswith("#") else iri)
    return found, None


def catalog():
    """-> {ontology IRI: path of its file, relative to the repository}."""
    tree = ET.parse(os.path.join(REPO, CATALOG))
    return {node.get("name"): ALIGNMENTS + "/" + node.get("uri")
            for node in tree.getroot().iter(CATALOG_NS + "uri")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="exit 1 on any finding")
    parser.add_argument("-v", "--verbose", action="store_true", help="list what was counted")
    parser.add_argument("--online", action="store_true",
                        help="download the file of a model that is not vendored, and look "
                             "its terms up")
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

    # 3. the terms of OntoGSN-Main, of the Augmentation and of the alignment are declared
    owners = [(GSN, "OntoGSN-Main", declared(load(ONTOLOGY))),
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
            known, reason = online_terms(model) if args.online else (None, None)
            if known is None:
                notes.append("{}: {} terms of {} are not looked up, because {}".format(
                    path, len(terms), model["name"],
                    reason or "this repository holds no copy of {}. --online reads it from "
                              "its host".format(model["name"])))
                continue
            for iri in terms:
                if iri not in known:
                    findings.append("{}: names {}, which {} does not declare".format(
                        path, short(iri), model["online"]))
            counted.append("{}: {} terms of {}, looked up in {}".format(
                path, len(terms), model["name"], model["online"]))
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

    # 5. each mapping goes from OntoGSN-Main or the Augmentation to the model of its file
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
                                    "OntoGSN-Main, of the Augmentation or of the alignment".format(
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
