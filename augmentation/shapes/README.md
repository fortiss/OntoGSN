# The shapes of the Augmentation

`ontogsn-augmentation-shapes.ttl` holds the SHACL shapes of OntoGSN-Augmentation. This file
is the source. The shapes of OntoGSN-Main are in
[`ontology/shapes/`](../../ontology/shapes/README.md).

[`../serializations/`](../serializations/) holds the generated files: the same shapes in
RDF/XML and in JSON-LD, and one file with the shapes of the Augmentation and of OntoGSN-Main
together.

`development/dev_tools/augmentation_check.py` makes sure that each shape reports the wrong
node that [`../testdata/example_violations.ttl`](../testdata/README.md) has for it.
