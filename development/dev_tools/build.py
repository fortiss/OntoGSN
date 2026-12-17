#!/usr/bin/env python3
"""Regenerate the alternative serializations of ontogsn-main.ttl and ontogsn-augmentation.ttl.

The two Turtle files are the maintained sources. The RDF/XML and JSON-LD files of the same
name in the folder serializations/ of each component are derived. The redirects at w3id.org
answer with them when a client asks for one of these formats:

    python development/dev_tools/build.py            # rewrite the derived files
    python development/dev_tools/build.py --check    # fail if they are out of date (CI)

Blank nodes are relabelled deterministically before writing. Turtle spells most of them
as anonymous `[ … ]` blocks, so a parser invents fresh identifiers on every run; without
canonicalisation each rebuild would produce a completely different file for an unchanged
ontology. Labels are derived from each blank node's own structure, so they stay put
unless that part of the graph actually changes.

OWL/XML (`ontogsn.owl`) is deprecated and no longer produced: it needs the OWL API, which
is not part of this toolchain. Use the Turtle, RDF/XML or JSON-LD files instead.
"""
import argparse
import hashlib
import io
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from xml.etree import ElementTree

from rdflib import RDF, BNode, Graph, URIRef
from rdflib.compare import to_isomorphic
from rdflib.plugins.serializers.turtle import TurtleSerializer

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# (source, folder of the derived files, {derived file -> rdflib serializer})
SOURCES = [
    (os.path.join(REPO, "ontology", "ontogsn-main.ttl"),
     os.path.join(REPO, "ontology", "serializations"),
     {"ontogsn-main.rdf": "xml", "ontogsn-main.jsonld": "json-ld"}),
    (os.path.join(REPO, "augmentation", "ontogsn-augmentation.ttl"),
     os.path.join(REPO, "augmentation", "serializations"),
     {"ontogsn-augmentation.rdf": "xml", "ontogsn-augmentation.jsonld": "json-ld"}),
]

SWRL_IMP = URIRef("http://www.w3.org/2003/11/swrl#Imp")


def _signatures(graph, rounds=8):
    """A structure-derived fingerprint per blank node.

    Each node starts from the named terms around it, then absorbs its neighbours'
    fingerprints until they stop changing. rdflib's own to_canonical_graph is not stable
    across processes, which would make every rebuild look like a change.
    """
    blanks = {n for t in graph for n in t if isinstance(n, BNode)}
    sig = dict.fromkeys(blanks, "")
    for _ in range(rounds):
        nxt = {}
        for node in blanks:
            parts = [f">{p}|{sig[o] if isinstance(o, BNode) else o}"
                     for p, o in graph.predicate_objects(node)]
            parts += [f"<{p}|{sig[s] if isinstance(s, BNode) else s}"
                      for s, p in graph.subject_predicates(node)]
            nxt[node] = hashlib.sha1("".join(sorted(parts)).encode("utf-8")).hexdigest()
        if nxt == sig:
            break
        sig = nxt
    return sig


def canonical(graph):
    """A copy of `graph` with short, content-derived blank node labels."""
    sig = _signatures(graph)
    # ties are structurally interchangeable nodes, so either assignment yields the same
    # sorted triples; the secondary key only keeps the numbering total
    order = sorted(sig, key=lambda n: (sig[n], str(n)))
    rename = {str(node): BNode("genid%04d" % i) for i, node in enumerate(order, 1)}
    canon = graph

    renamed = [tuple(rename.get(str(t), t) if isinstance(t, BNode) else t for t in triple)
               for triple in canon]

    out = Graph()
    for prefix, namespace in graph.namespaces():
        out.bind(prefix, namespace)
    # inserted in sorted order: rdflib serializes in store order, so without this the
    # layout would shift from run to run even though the graph is identical
    for triple in sorted(renamed, key=lambda t: (str(t[0]), str(t[1]), str(t[2]))):
        out.add(triple)
    return out


def _stable_xml(text, namespaces):
    """Sort the RDF/XML document.

    rdflib does not emit subjects or properties in store order, so the layout shifts
    between runs. The output is flat and uses no rdf:parseType="Collection", so neither
    element order carries meaning and both can be sorted.
    """
    for prefix, uri in namespaces:
        ElementTree.register_namespace(prefix, str(uri))
    root = ElementTree.fromstring(text)

    def key(element):
        return (element.tag, tuple(sorted(element.attrib.items())), element.text or "")

    for description in root:
        description[:] = sorted(description, key=key)
    root[:] = sorted(root, key=key)
    ElementTree.indent(root, space="  ")
    return ElementTree.tostring(root, encoding="unicode", xml_declaration=True) + "\n"


def _stable_json(node, ordered=False):
    """Sort every array except @list, whose order is the list itself."""
    if isinstance(node, list):
        items = [_stable_json(x) for x in node]
        return items if ordered else sorted(
            items, key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False))
    if isinstance(node, dict):
        return {k: _stable_json(v, ordered=(k == "@list")) for k, v in node.items()}
    return node


class _Turtle(TurtleSerializer):
    """The Turtle serializer of rdflib, with one other order of the subjects.

    rdflib writes a blank node with one reference inside its parent, as [ ... ] or as an
    item of ( ... ). It writes a blank node with two references as a subject of its own,
    after each blank node with one reference. A blank node below it is then not written
    yet, and rdflib writes it as a subject too, in the order of the labels. If a later cell
    of a list comes before the first cell, rdflib writes the item of that cell as [ ... ]
    and then names the same item by its label inside ( ... ). The file then holds one cell
    more than the graph, and an item with no content. The target of an axiom annotation is
    such a blank node with two references.

    Here a blank node with two references comes before each blank node with one reference.
    Each blank node below it is then written inside it. A graph with no such blank node
    gets the same text as before.
    """

    def orderSubjects(self):
        ordered = super().orderSubjects()

        def late(subject):
            return isinstance(subject, BNode) and self._references[subject] == 1

        return [s for s in ordered if not late(s)] + [s for s in ordered if late(s)]


def serialize(graph, fmt):
    if fmt == "turtle":
        stream = io.BytesIO()
        _Turtle(graph).serialize(stream, encoding="utf-8")
        return stream.getvalue().decode("utf-8")
    kwargs = {"format": fmt}
    if fmt == "json-ld":
        kwargs.update(indent=2, auto_compact=False)
    data = graph.serialize(**kwargs)
    text = data if isinstance(data, str) else data.decode("utf-8")

    if fmt == "xml":
        return _stable_xml(text, list(graph.namespaces()))
    if fmt == "json-ld":
        return json.dumps(_stable_json(json.loads(text)), indent=2,
                          sort_keys=True, ensure_ascii=False) + "\n"
    return text


def _without_list_typing(graph):
    """JSON-LD writes a list as @list, which carries the structure without typing each
    cell rdf:List. Those assertions are redundant, so they are excluded from both sides
    of the comparison rather than treated as data loss."""
    out = Graph()
    for triple in graph:
        if not (triple[1] == RDF.type and triple[2] == RDF.List):
            out.add(triple)
    return out


def verify(source, rebuilt):
    """-> (ok, number of redundant rdf:List typings the format could not carry).

    Compared by isomorphism: a round-trip invents its own blank node names, so the
    triples cannot be matched literally.
    """
    dropped = (len(list(source.subjects(RDF.type, RDF.List)))
               - len(list(rebuilt.subjects(RDF.type, RDF.List))))
    ok = to_isomorphic(_without_list_typing(source)) == \
        to_isomorphic(_without_list_typing(rebuilt))
    return ok, dropped


# The exit code of --check if the one finding is a stale file. check_all.py reads it: such
# a result gates only with --release. Each other finding ends with the code 1.
STALE = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the derived files are current; write nothing")
    args = ap.parse_args()

    stale = []
    for source_path, folder, targets in SOURCES:
        stale += build(source_path, folder, targets, args.check)
    if args.check and stale:
        print(f"out of date: {', '.join(stale)} - run python development/dev_tools/build.py",
              file=sys.stderr)
        sys.exit(STALE)


def build(source_path, folder, targets, check):
    """Write, or with check compare, the derived files of one source. Returns the stale ones."""
    source = Graph()
    source.parse(source_path, format="turtle")
    print(f"{os.path.basename(source_path)}: {len(source)} triples")

    # The OWL API, and so Protege, reads a SWRL rule that has an IRI of its own with an
    # empty body and head from Turtle and JSON-LD; only a blank-node rule survives. rdflib
    # reads both, so nothing else here would notice.
    named = sorted(str(r) for r in source.subjects(RDF.type, SWRL_IMP) if not isinstance(r, BNode))
    if named:
        sys.exit(f"{len(named)} SWRL rule(s) have an IRI, which Protege cannot read from "
                 f"Turtle - write each rule as a blank node: {', '.join(named[:5])}")

    graph = canonical(source)

    stale, to_write = [], []
    for name, fmt in sorted(targets.items()):
        path = os.path.join(folder, name)
        text = serialize(graph, fmt)

        current = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                current = fh.read()
        if current == text:
            print(f"  {name:<28} unchanged")
        elif check:
            stale.append(name)
            print(f"  {name:<28} OUT OF DATE")
        else:
            to_write.append((name, path, fmt, text))
    if not to_write:
        return stale

    # A comparison by isomorphism takes most of the time of a run, and it protects a write.
    # So it runs only when a file is to be written, and the comparisons run at the same
    # time, each in a process of its own: the two of the canonical form, the one of the
    # source without its list typing, and one for each file. A file is written when every
    # comparison agrees, so a file that says something else is never on the disk.
    with ProcessPoolExecutor(max_workers=min(len(to_write) + 3, os.cpu_count() or 1)) as pool:
        of_source = pool.submit(_digest, source)
        of_canonical = pool.submit(_digest, graph)
        expected = pool.submit(_digest, graph, without_list_typing=True)
        rebuilt = [pool.submit(_digest_of_text, text, fmt, pathlib.Path(path).as_uri())
                   for _, path, fmt, text in to_write]
        of_source, of_canonical, expected = (
            of_source.result(), of_canonical.result(), expected.result())
        rebuilt = [future.result() for future in rebuilt]

    if of_canonical[:2] != of_source[:2]:
        sys.exit("canonicalisation changed the graph - refusing to write")
    # a derived file that does not say the same thing as the source is worse than none
    for (name, _, _, _), found in zip(to_write, rebuilt):
        if found[:2] != expected[:2]:
            sys.exit(f"{name} does not say the same thing as the source - not written")
    for (name, path, _, text), found in zip(to_write, rebuilt):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        dropped = expected[2] - found[2]
        note = f", {dropped} redundant rdf:List typings dropped" if dropped else ""
        print(f"  {name:<28} written and verified ({len(text):,} bytes{note})")
    return stale


def _digest(graph, without_list_typing=False):
    """-> (number of triples, a hash that isomorphic graphs share, number of rdf:List typings).

    Two graphs are isomorphic when the first two values agree: this is the comparison that
    rdflib makes for two graphs of to_isomorphic(). The hash is a SHA-256 sum of the
    canonical triples, so it is the same in every process.
    """
    lists = len(list(graph.subjects(RDF.type, RDF.List)))
    if without_list_typing:
        graph = _without_list_typing(graph)
    return len(graph), to_isomorphic(graph).internal_hash(), lists


def _digest_of_text(text, fmt, address):
    """_digest() of the graph that a reader gets from the text of a derived file.

    `address` is the address of the file, which a relative IRI in the text is read against,
    as it is when rdflib reads the file itself.
    """
    rebuilt = Graph()
    rebuilt.parse(data=text, format=fmt, publicID=address)
    return _digest(rebuilt, without_list_typing=True)


if __name__ == "__main__":
    main()
