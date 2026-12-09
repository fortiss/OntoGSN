
- `development/design/ontogsn-design-sections.ttl` is new. It states the section of the standard
  of each term, each SWRL rule and each shape of OntoGSN-Main with `gsndesign:section`: 74 terms,
  63 rules and 87 shapes. A rule has its `rdfs:label` as the key. One entry gives the axiom
  annotation of `gsn:Argument` the Confidence Argument Extension. `variants.py` reads the file and
  makes the file of one section. Its ontology IRI is `https://w3id.org/OntoGSN/design/sections`,
  and it has no rule at w3id.org.
- `gsndesign:section` has no `rdfs:domain`. It applies to a decision, to a statement of the
  standard, and to a term, a rule and a shape of OntoGSN-Main. Its range stays
  `gsndesign:StandardSection`.
- 86 decisions about `gsn:coreOrExtension` are retired: 76 about the value of a term, 7 about
  the value of an axiom annotation and 3 about the declaration of the property. Decision
  `dd-1178` supersedes them, with the rationale `why-0291`. The record has 916 live decisions.
- The statement records of the 87 shape nodes state the shapes without `gsn:coreOrExtension`.
- The record states the new checksum of `ontogsn-main.ttl` and of `ontogsn-main-shapes.ttl`.
