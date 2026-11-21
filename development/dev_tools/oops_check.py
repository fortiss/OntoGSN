# -*- coding: utf-8 -*-
"""Submit the ontology to the OOPS! pitfall scanner, and compare the result with a baseline.

    python development/dev_tools/oops_check.py                    # compare against the baselines
    python development/dev_tools/oops_check.py --write-baseline   # record the current results
    python development/dev_tools/oops_check.py --check            # CI: exit 1 on any difference
    python development/dev_tools/oops_check.py -v                 # list every affected element
    python development/dev_tools/oops_check.py --subject augmentation   # scan one subject only

Two subjects are scanned, each against its own baseline:

    ontogsn        ontology/serializations/ontogsn.rdf       testdata/oops_baseline.txt
    augmentation   OntoGSN and the Augmentation, merged      testdata/oops_baseline_augmentation.txt

The Augmentation is not a standalone ontology: it imports OntoGSN and extends it. It is
therefore scanned together with OntoGSN, as one graph with one ontology node, the node of
the Augmentation. Its import of OntoGSN is removed, because OntoGSN is in the graph. Its
import of PROV-O stays, so OOPS! loads PROV-O as a user of the Augmentation does. The
pitfalls of PROV-O's own axioms are therefore in that baseline too.

OOPS! (oops.linkeddata.es) evaluates an ontology against a catalogue of modelling pitfalls.
It was run by hand during development and the paper reports what it found; this runs the
same scan over its REST interface so the report is a fact about the current version rather
than a memory of an old one.

Why a baseline rather than "no pitfalls": several findings are correct and are not going to
be fixed. The useful question is not "are there findings?" but "did the findings change?",
which is what a recorded baseline answers. Each line of the baseline has a reason:

    P34  the SWRL vocabulary, which Protege writes untyped and which is not OntoGSN's to declare
    P11  two schema.org properties. A domain on another vocabulary's term is worse than the pitfall
    P08  the same two schema.org properties. OntoGSN's own terms all carry a definition
    P13  no named inverses, a design decision: dd-1086 in development/design/
    P24  self-reference in the restrictions on Goal, Module and Relationship, a design
         decision: dd-1087
    P30  rdf:Statement and gsn:Argument, a false match and a design decision: dd-1088
    P10  no disjoint classes. Open, no decision yet
    SUGGESTION  gsn:relatedTo as symmetric. Open, no decision yet

The baseline of the Augmentation holds these too, and more:

    P19  prov:hadActivity and prov:hadRole, PROV-O's own axioms, which the Augmentation
         does not change
    P30  also prov:End with gsn:Goal, and prov:Organization with gsnaug:System, false matches
    P11, P08  also dcterms:isPartOf and dcterms:requires, for the same reason as above
    P13  also the object properties of the Augmentation and of PROV-O
    P34  also sh:ValidationReport, which is not the Augmentation's to declare
    P10  gone, because PROV-O declares disjoint classes. OntoGSN's own classes still have none

P06 (cycles in the class hierarchy) is missing because OOPS! fails on it with a
ConcurrentModificationException and reports it as not evaluated. This script therefore runs
P06 itself, as one SPARQL query over the same file, before it asks the service. The query
runs without the network, so a cycle fails --check even when OOPS! is down. The reasoner
check does not catch a cycle, because a cycle only makes its classes equivalent and the
ontology stays consistent. When OOPS! evaluates P06 again, the local query can go.

Two things are deliberately normalised before submitting.

The ontology node is rewritten as a typed <owl:Ontology> element. rdflib's RDF/XML writer
emits it as an <rdf:Description> with an rdf:type child, which is the same graph and which
OOPS! does not recognise: submitted as generated, it reports P39 (critical, "no ontology URI
declared") and P38 ("no owl:Ontology tag") against an ontology that declares both. Both
disappear once the element is typed. Fixing development/dev_tools/build.py instead would work
equally well and would change a published artefact, so the normalisation lives here.

The service is asked about content, not about a URI. w3id.org resolves to the copy on the
main branch, which is not what a person is about to commit.

The network is not a gate. A scan that cannot reach the service reports SKIPPED and exits 0:
OOPS! being down is not a defect in the ontology, and it is the only check in this
repository that depends on somebody else's server being up.
"""
import argparse
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ONTOLOGY_RDF = os.path.join(REPO, "ontology", "serializations", "ontogsn.rdf")
ONTOLOGY_TTL = os.path.join(REPO, "ontology", "serializations", "ontogsn.ttl")
AUGMENTATION_TTL = os.path.join(REPO, "augmentation", "ontogsn-augmentation.ttl")
TESTDATA = os.path.join(REPO, "development", "dev_tools", "testdata")
BASELINE = os.path.join(TESTDATA, "oops_baseline.txt")
AUGMENTATION_BASELINE = os.path.join(TESTDATA, "oops_baseline_augmentation.txt")

ENDPOINT = "https://oops.linkeddata.es/rest"
TIMEOUT = 300

OOPS_NS = "http://oops.linkeddata.es/def#"
ONTOLOGY_IRI = "https://w3id.org/OntoGSN/ontology"
AUGMENTATION_IRI = "https://w3id.org/OntoGSN/augmentation"
OWL_ONTOLOGY = "http://www.w3.org/2002/07/owl#Ontology"

LEVEL_ORDER = {"Critical": 0, "Important": 1, "Minor": 2}

HEADER = """# Generated by development/dev_tools/oops_check.py. Do not edit by hand.
#
# What OOPS! (oops.linkeddata.es) reports about {subject}. Not expected to
# be empty - several of these are correct and deliberate, and the script's docstring says
# which. A new line here is a regression; a line that disappears is a fix, and both want
# the baseline rewritten deliberately.
#
# Elements are listed for a pitfall that names four or fewer, because those are the ones
# worth diffing. Run with -v to see them all.
"""

MANY = 4


def skip(reason):
    print(f"SKIPPED: {reason}")
    sys.exit(0)


def shorten(iri):
    return iri.rsplit("#", 1)[-1] if "#" in iri else iri.rsplit("/", 1)[-1] or iri


def retyped(text, iri, source):
    """RDF/XML with the node of the ontology iri written as a typed owl:Ontology element.

    Same graph, different syntax. See the docstring for why the difference matters to OOPS!.
    """
    pattern = re.compile(
        rf'<rdf:Description rdf:about="{re.escape(iri)}">(.*?)</rdf:Description>', re.S)

    def retype(match):
        body = match.group(1).replace(f'<rdf:type rdf:resource="{OWL_ONTOLOGY}" />', "")
        body = body.replace(f'<rdf:type rdf:resource="{OWL_ONTOLOGY}"/>', "")
        return f'<owl:Ontology rdf:about="{iri}">{body}</owl:Ontology>'

    normalised, count = pattern.subn(retype, text, count=1)
    if count != 1:
        print(f"note: could not find the ontology node in {source}; "
              "submitting it unchanged, which may add spurious P38/P39 findings")
    return normalised


def normalised_ontology():
    """The committed RDF/XML of OntoGSN, with its ontology node retyped."""
    with open(ONTOLOGY_RDF, encoding="utf-8") as fh:
        return retyped(fh.read(), ONTOLOGY_IRI, os.path.basename(ONTOLOGY_RDF))


def augmentation_graph():
    """OntoGSN and the Augmentation as one graph, with the Augmentation's ontology node only.

    The statements about the OntoGSN ontology node are dropped, and so is the Augmentation's
    import of OntoGSN, because OntoGSN is in the graph. The import of PROV-O stays.
    """
    from rdflib import Graph, OWL, URIRef
    graph = Graph()
    graph.parse(ONTOLOGY_TTL, format="turtle")
    graph.parse(AUGMENTATION_TTL, format="turtle")
    core = URIRef(ONTOLOGY_IRI)
    graph.remove((core, None, None))
    graph.remove((URIRef(AUGMENTATION_IRI), OWL.imports, core))
    return graph


def augmentation_content():
    """OntoGSN and the Augmentation as RDF/XML, the way OOPS! is given them."""
    text = augmentation_graph().serialize(format="xml")
    return retyped(text, AUGMENTATION_IRI, "the merged graph")


def scan(content):
    try:
        import requests
    except ImportError:
        skip("requests is not installed - pip install -r development/dev_tools/requirements.txt")
    envelope = ('<?xml version="1.0" encoding="UTF-8"?>\n<OOPSRequest>\n'
                '  <OntologyURI></OntologyURI>\n'
                f'  <OntologyContent><![CDATA[{content}]]></OntologyContent>\n'
                '  <Pitfalls></Pitfalls>\n'
                '  <OutputFormat>RDF/XML</OutputFormat>\n</OOPSRequest>')
    try:
        response = requests.post(ENDPOINT, data=envelope.encode("utf-8"),
                                 headers={"Content-Type": "application/xml"},
                                 timeout=TIMEOUT)
    except Exception as error:
        skip(f"could not reach {ENDPOINT} ({type(error).__name__})")
    if response.status_code != 200:
        skip(f"{ENDPOINT} answered HTTP {response.status_code}")
    return response.text


def findings(rdf_text, verbose):
    from rdflib import Graph, Namespace
    oops = Namespace(OOPS_NS)
    graph = Graph()
    graph.parse(data=rdf_text, format="xml")

    rows = []
    subjects = set(graph.subjects(oops.hasCode, None)) | set(graph.subjects(oops.hasName, None))
    for subject in subjects:
        code = graph.value(subject, oops.hasCode)
        name = graph.value(subject, oops.hasName)
        level = str(graph.value(subject, oops.hasImportanceLevel) or "-")
        elements = sorted(shorten(str(o)) for o in graph.objects(subject, oops.hasAffectedElement))
        declared = graph.value(subject, oops.hasNumberAffectedElements)
        count = int(str(declared)) if declared is not None else len(elements)
        rows.append({"code": str(code) if code else str(name),
                     "name": str(name) if name else "",
                     "level": level, "count": count, "elements": elements})

    rows.sort(key=lambda r: (LEVEL_ORDER.get(r["level"], 3), r["code"]))

    lines = []
    for row in rows:
        lines.append(f'{row["code"]}  {row["level"]}  n={row["count"]}  {row["name"]}')
        if row["elements"] and (verbose or len(row["elements"]) <= MANY):
            for element in row["elements"]:
                lines.append(f'    {element}')
    return lines


CYCLE_QUERY = """
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?class WHERE {
    ?class rdfs:subClassOf+ ?class .
    FILTER(isIRI(?class))
} ORDER BY ?class
"""


def class_cycles(graph):
    """P06, run locally: every named class that is its own superclass through rdfs:subClassOf."""
    return [shorten(str(row[0])) for row in graph.query(CYCLE_QUERY)]


def ontology_graph():
    from rdflib import Graph
    return Graph().parse(ONTOLOGY_RDF, format="xml")


# name: (what is scanned, for the baseline header; the graph for P06; the content OOPS! is
# given; the baseline)
SUBJECTS = {
    "ontogsn": ("ontology/serializations/ontogsn.rdf",
                ontology_graph, normalised_ontology, BASELINE),
    "augmentation": ("ontology/serializations/ontogsn.ttl and\n"
                     "# augmentation/ontogsn-augmentation.ttl, merged, with the import of PROV-O",
                     augmentation_graph, augmentation_content, AUGMENTATION_BASELINE),
}


def read_baseline(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return [line.rstrip("\n") for line in fh
                if line.strip() and not line.startswith("#")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-baseline", action="store_true",
                        help="record the current result as the expected one")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the result differs from the baseline")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="list every affected element, not only the short lists")
    parser.add_argument("--subject", choices=list(SUBJECTS), action="append",
                        help="scan this subject only (default: all of them)")
    args = parser.parse_args()

    # -v lists elements the baseline does not record, so the two cannot be combined
    if args.write_baseline and args.verbose:
        raise SystemExit("--write-baseline records the short listing; run it without -v")

    differs = False
    for name in args.subject or list(SUBJECTS):
        print(f"===== {name} =====")
        differs |= scan_subject(name, args)
        print()
    if differs and args.check:
        sys.exit(1)


def scan_subject(name, args):
    """Scan one subject and compare it with its baseline. True if it differs."""
    description, graph_of, content_of, baseline = SUBJECTS[name]

    cycles = class_cycles(graph_of())
    if cycles:
        print(f"P06 (local)  FAILED: {len(cycles)} class(es) in a subclass cycle")
        for cls in cycles:
            print(f"    {cls}")
        if args.check:
            return True
    else:
        print("P06 (local)  no cycles in the class hierarchy")
    print()

    lines = findings(scan(content_of()), args.verbose)
    print("\n".join(lines))

    relative = os.path.relpath(baseline, REPO)
    if args.write_baseline:
        with open(baseline, "w", encoding="utf-8") as fh:
            fh.write(HEADER.format(subject=description) + "\n" + "\n".join(lines) + "\n")
        print(f"\nbaseline written to {relative}")
        return False

    expected = read_baseline(baseline)
    if expected is None:
        print(f"\nno baseline at {relative} - run with --write-baseline to record this result")
        return True

    if args.verbose:
        print("\n(-v lists more than the baseline records; not comparing)")
        return False

    if lines == expected:
        print("\nmatches the recorded baseline")
        return False

    print("\nDIFFERS from the recorded baseline")
    for line in [line for line in lines if line not in expected]:
        print(f"  new:  {line}")
    for line in [line for line in expected if line not in lines]:
        print(f"  gone: {line}")
    print("\nIf the change is intended, re-record it:"
          f"\n    python development/dev_tools/oops_check.py --subject {name} --write-baseline")
    return True


if __name__ == "__main__":
    main()
