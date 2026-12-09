
- The annotation property `gsn:coreOrExtension` is removed, with its 145 values: on 74 terms, on
  the 63 SWRL rules, on 7 axiom annotations and on 1 general class axiom. No axiom, no rule and
  no shape constraint read it, so a reasoner derives the same triples. The section of the
  standard of each term and each rule is now in `development/design/ontogsn-design-sections.ttl`,
  as `gsndesign:section`. A file of one section holds the same terms and rules as before. Its
  header does not state `gsn:coreOrExtension`, and its `dc:title` names the section. By the
  protocol "Which number moves", the removal is minor. Decision `dd-1178` of the design record
  gives the reason.
- Shapes 1.4.0: the 87 shapes do not state `gsn:coreOrExtension`. No constraint changed, and the
  shapes report the same results. The section of each shape is in
  `development/design/ontogsn-design-sections.ttl`. The `dc:description` of the shapes file names
  that file.
