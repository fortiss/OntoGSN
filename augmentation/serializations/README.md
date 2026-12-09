# OntoGSN-Augmentation Serialization Files

OntoGSN-Augmentation cut along two axes: whether the file also holds OntoGSN-Main, the
ontology that the Augmentation extends, and how much of the ontology is carried.

**Generated. Do not edit by hand.**

```bash
python development/dev_tools/build_augmentation.py            # rewrite all 23 files
python development/dev_tools/build_augmentation.py --check    # verify they are current (CI)
```

Two more files are in this folder: `ontogsn-augmentation.rdf` and `ontogsn-augmentation.jsonld`.
They hold the graph of the source with no change, in RDF/XML and in JSON-LD, and
`development/dev_tools/build.py` writes them. The IRI `https://w3id.org/OntoGSN/augmentation`
answers with them when a client asks for one of these formats.

The sources are `augmentation/ontogsn-augmentation.ttl` and
`ontology/ontogsn-main.ttl`, and the two shapes files that the last section names.
Edit those files, and then run the script.

## Filename structure

`ontogsn-augmentation-<scope>.<format>` and `ontogsn-augmentation-with-main-<scope>.<format>`

### Content

| Name | Holds | Imports |
| :--- | :--- | :--- |
| `ontogsn-augmentation-<scope>` | The Augmentation only | OntoGSN-Main and PROV-O, as the source does |
| `ontogsn-augmentation-with-main-<scope>` | The Augmentation and OntoGSN-Main together, so that a tool loads one file | PROV-O only |

### Scope

The three scopes are the scopes of the
[serialization files of OntoGSN-Main](../../ontology/serializations/separated/README.md).

| Scope | Carries | Drops |
| :--- | :--- | :--- |
| `complete` | The OWL axioms, the prose in annotations, the SWRL rules and the publication metadata | Nothing |
| `pruned` | The OWL axioms and the prose in annotations | The SWRL rules, the properties that only the rules derive, and the publication metadata |
| `skeletal` | The OWL axioms only | The prose in annotations, the SWRL rules, the properties that only the rules derive, and the publication metadata |

The properties that only the rules derive have the flag `gsn:inferredOnly true`. A case never
asserts them.

### Format

| Extension | Format |
| :--- | :--- |
| `.ttl` | Turtle |
| `.rdf` | RDF/XML |
| `.jsonld` | JSON-LD |

## The ontology node

Each file has one ontology node, with the IRI `https://w3id.org/OntoGSN/augmentation`.

| Statement | Value |
| :--- | :--- |
| `owl:versionInfo` | The version of the Augmentation |
| `gsnaug:augmentedOntoGSNVersion` | The version of OntoGSN-Main that the file holds or imports |
| `owl:imports` | The imports of the Augmentation. A file with OntoGSN-Main does not import that ontology, because it holds its terms |
| `dc:source` | The IRI of each source |

A `complete` file also carries the publication metadata of the Augmentation, for example
the license, the citation and the dates. A file with OntoGSN-Main does not carry the
publication metadata of OntoGSN-Main.

The script stops if the Augmentation names another version of OntoGSN-Main than `ontogsn-main.ttl`
has.

## The shapes

| Name | Holds | Formats |
| :--- | :--- | :--- |
| `ontogsn-augmentation-shapes` | The SHACL shapes of the Augmentation | RDF/XML and JSON-LD. The Turtle file is the source, `augmentation/shapes/ontogsn-augmentation-shapes.ttl` |
| `ontogsn-augmentation-with-main-shapes` | The SHACL shapes of OntoGSN-Main and of the Augmentation as one graph | Turtle, RDF/XML and JSON-LD |

The graph of the two is the union of `ontology/shapes/ontogsn-main-shapes.ttl` and
`augmentation/shapes/ontogsn-augmentation-shapes.ttl`. The script adds nothing and removes
nothing, so the file has the ontology nodes of both sources.
