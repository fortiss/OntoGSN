
- `development/design/ontogsn-design-sections.ttl` is new. It states the section of the standard
  of each term, each SWRL rule and each shape of OntoGSN-Main with `gsndesign:section`: 74 terms,
  63 rules and 87 shapes. A rule has its `rdfs:label` as the key. An axiom annotation has the
  section of the term that it annotates. So the annotation on the subclass axiom of `gsn:Argument`
  moves from the Confidence Argument Extension to Core GSN, and the shape
  `gsnsh:ArgumentContentShape` moves with it. `variants.py` reads the file and makes
  the file of one section. Its ontology IRI is `https://w3id.org/OntoGSN/design/sections`,
  and it has no rule at w3id.org.
- `gsndesign:section` has no `rdfs:domain`. It applies to a decision, to a statement of the
  standard, and to a term, a rule and a shape of OntoGSN-Main. Its range stays
  `gsndesign:StandardSection`.
- 86 decisions about `gsn:coreOrExtension` are retired: 76 about the value of a term, 7 about
  the value of an axiom annotation and 3 about the declaration of the property. Decision
  `dd-1178` supersedes them, with the rationale `why-0291`. The record has 916 live decisions.
- The statement records of the 87 shape nodes state the shapes without `gsn:coreOrExtension`.
- The record states the new checksum of `ontogsn-main.ttl` and of `ontogsn-main-shapes.ttl`.
