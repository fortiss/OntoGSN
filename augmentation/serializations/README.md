# The generated files of OntoGSN-Augmentation

The source of OntoGSN-Augmentation is
[`../ontogsn-augmentation.ttl`](../ontogsn-augmentation.ttl). The files in this folder are
generated. Do not edit a generated file by hand.

## The stored files

| File | Content | Script |
| :--- | :--- | :--- |
| `ontogsn-augmentation.rdf`, `ontogsn-augmentation.jsonld` | The graph of the source in RDF/XML and in JSON-LD. The IRI `https://w3id.org/OntoGSN/augmentation` answers with them when a client asks for one of these formats. | `development/dev_tools/build.py` |
| `ontogsn-everything.ttl`, `ontogsn-everything.rdf`, `ontogsn-everything.jsonld` | Everything: the Augmentation and OntoGSN-Main together, complete, so that a tool loads one file. | `development/dev_tools/build_augmentation.py` |
| `ontogsn-everything-shapes.ttl` | The SHACL shapes of OntoGSN-Main and of the Augmentation as one graph. | `development/dev_tools/build_augmentation.py` |

The sources of Everything are `augmentation/ontogsn-augmentation.ttl`,
`ontology/ontogsn-main.ttl`, `augmentation/shapes/ontogsn-augmentation-shapes.ttl` and
`ontology/shapes/ontogsn-main-shapes.ttl`. After a change of a source, make the stored files
again:

```bash
python development/dev_tools/check_all.py --fix
```

## The files that are made on request

The repository does not store a file with a smaller scope, or a shapes file in RDF/XML or
JSON-LD. The [download table of the website](https://fortiss.github.io/OntoGSN/) makes such
a file in the browser when you click its cell. The script
`development/dev_tools/variants.py` makes the same file in a copy of the repository:

```bash
python development/dev_tools/variants.py --list
python development/dev_tools/variants.py --row everything --scope pruned --format rdf -o ontogsn-everything-pruned.rdf
```

| Name | Holds | Imports |
| :--- | :--- | :--- |
| `ontogsn-augmentation-<scope>` | The Augmentation only | OntoGSN-Main and PROV-O, as the source does |
| `ontogsn-everything-<scope>` | The Augmentation and OntoGSN-Main together | PROV-O only |
| `ontogsn-augmentation-shapes` | The shapes of the Augmentation, in RDF/XML and JSON-LD. The Turtle file is the source. | |
| `ontogsn-everything-shapes` | The shapes of the two, in RDF/XML and JSON-LD | |

The scopes `pruned` and `skeletal` and the three formats are those of the
[files of OntoGSN-Main](../../ontology/serializations/README.md). A name with no scope is a
complete file.

## The ontology node

Each file of an ontology has one ontology node, with the IRI
`https://w3id.org/OntoGSN/augmentation`.

| Statement | Value |
| :--- | :--- |
| `owl:versionInfo` | The version of the Augmentation |
| `gsnaug:augmentedOntoGSNVersion` | The version of OntoGSN-Main that the file holds or imports |
| `owl:imports` | The imports of the Augmentation. A file of Everything does not import OntoGSN-Main, because it holds its terms |
| `dc:source` | The IRI of each source |

A complete file also carries the publication metadata of the Augmentation, for example the
license, the citation and the dates. A file of Everything does not carry the publication
metadata of OntoGSN-Main.

`build_augmentation.py` stops if the Augmentation names another version of OntoGSN-Main
than `ontogsn-main.ttl` has.

## The shapes of Everything

The graph is the union of `ontology/shapes/ontogsn-main-shapes.ttl` and
`augmentation/shapes/ontogsn-augmentation-shapes.ttl`. The script adds nothing and removes
nothing, so the file has the ontology nodes of both sources.
