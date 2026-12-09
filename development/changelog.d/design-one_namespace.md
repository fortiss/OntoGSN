
- The records of the Augmentation and of the alignments use the namespace
  `https://w3id.org/OntoGSN/design#` and the prefix `gsndesign:`. The prefixes `gsnaugdesign:` and
  `gsnaligndesign:` are gone. A name of the Augmentation record starts with `aug-`, and a name of
  the alignment record starts with `align-`: `gsnaugdesign:dd-0001` is now `gsndesign:aug-dd-0001`.
- The ontology IRI of the Augmentation record is `https://w3id.org/OntoGSN/design/augmentation`,
  and the one of the alignment record is `https://w3id.org/OntoGSN/design/alignment`. Of the IRIs
  of the design record, only `https://w3id.org/OntoGSN/design` has a rule at w3id.org.
- The vocabulary has four new terms: `gsndesign:CitedArtefact`, `gsndesign:CitedPassage`,
  `gsndesign:passageText` and `gsndesign:locator`. They replace the local terms of the two
  records. The domain of `gsndesign:locator` is `gsndesign:SourcePassage` or
  `gsndesign:CitedPassage`.
