Entry: The copies at the old paths

- The four copies at the paths of before 2026.12.0 are deleted:
  `ontology/serializations/ontogsn.ttl`, `ontogsn.rdf` and `ontogsn.jsonld`, and
  `ontology/shapes/ontogsn-shapes_0_full.ttl`. The rules at w3id.org point to the new paths
  since 2026-12-17, so each IRI under `https://w3id.org/OntoGSN` answers as before. A tool that
  reads one of the four paths on the branch `main` now reads `ontology/ontogsn-main.ttl`,
  `ontology/serializations/ontogsn-main.rdf`, `ontology/serializations/ontogsn-main.jsonld` or
  `ontology/shapes/ontogsn-main-shapes.ttl`. The tags up to `ontogsn-2026.12.0` keep the copies.
