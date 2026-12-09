# OntoGSN-Main Serialization Files

The ontology cut along two axes: which section of the GSN Community Standard a term
belongs to, and how much of the ontology is carried with it.

**Generated. Do not edit by hand.**

[count]: <> (separated_files)

```bash
python development/dev_tools/build_separated.py            # rewrite all 54 files
python development/dev_tools/build_separated.py --check    # verify they are current (CI)
```

## Filename structure

`ontogsn-main-<scope>-<module>.<format>`, and `ontogsn-main-<scope>.<format>` for the file with all modules

### Scope

Three levels, with exactly one thing removed at each step, so that a comparison between
any two of them has a single variable in it.

| Scope | Contents | Size with all modules |
| :--- | :--- | ---: |
| `complete` | Declarations, logical axioms, annotations, SWRL rules | ~160 KB |
| `pruned` | **minus the SWRL rules**, the inferred-only properties and the ontology's publication metadata | ~35 KB |
| `skeletal` | **minus all prose.** Declarations and logical axioms only | ~16 KB |

`pruned` removes the rule layer, not the documentation: `rdfs:label`, `skos:definition`,
`skos:note`, `skos:altLabel`, `gsn:renderedAs` and `gsn:coreOrExtension` all survive, so
the terms stay readable. What goes is the 61 SWRL rules with their atoms and variables,
the properties flagged `gsn:inferredOnly true`, and the licence/citation/disclaimer block
on the ontology node. A rule derives each flagged property, and a case never asserts one,
so the flagged properties belong to the rule layer. They are `gsn:inModule`,
`gsn:transitivelySupportedBy`, `gsn:transitivelyInContextOf` and
`gsn:transitivelyChallenges`.

`skeletal` then drops the words and keeps the logic. It is not an opaque file — `gsn:Goal`,
`gsn:Solution` and `gsn:supportedBy` say what they are, and every class expression survives
intact. What goes is the GSN Community Standard's own wording. `skos:definition` is about
two thirds of the prose by weight and is the only annotation with real mass;
`rdfs:label` costs well under a thousand characters across the whole ontology, so it is
dropped for consistency rather than for economy. `gsn:renderedAs` describes the diagram
notation, and `gsn:coreOrExtension` is the same value on every term inside a section file.

The three exist so that "does the rule layer help?" and "do the definitions earn their
tokens?" can be asked separately.

Every file, at every scope, declares an ontology node with `owl:versionInfo`, which is what lets
`prov_check.py` notice when it has gone stale. The previous pruned files carried no version
at all, so nothing could tell.

### Module

| Module | Section |
| :--- | :--- |
| none | Everything |
| `core` | Core GSN |
| `pattern` | Argument Pattern Extension |
| `modular` | Modular Extension |
| `confidence` | Confidence Argument Extension |
| `dialectic` | Dialectic Extension |

A term belongs to the module its `gsn:coreOrExtension` annotation names — the same
annotation the SHACL shapes are sliced by. Everything reachable from a term through blank
nodes travels with it, so a class keeps its restrictions and a rule keeps its atoms.

The file with no module in its name is assembled from the five sections, and the build refuses to write anything
unless every named triple of `ontogsn-main.ttl` survives into it. That is what guarantees the
five modules between them account for the whole ontology.

### Format

`ttl` (Turtle), `rdf` (RDF/XML) and `jsonld` (JSON-LD). All three are canonicalised the same way
`development/dev_tools/build.py` canonicalises `ontogsn-main.rdf` and `ontogsn-main.jsonld`: blank nodes are
relabelled from their own structure and the output is sorted, so an unchanged ontology
produces byte-identical files and git shows only real changes.

## Each file stands alone

A section that references a term it does not own — `gsn:Goal` in a Modular axiom, say —
gets a bare `rdf:type` declaration for it, and every external annotation property or
datatype the section actually uses is declared. So each file parses on its own with no
dangling references. The stub says what kind of thing the name is; for its definition, load
the section that owns it.

No section has an IRI of its own. The file with no module in its name and the file of Core
GSN use the IRI of OntoGSN-Main, because each extension builds on Core GSN. The file of an
extension has a blank node as its ontology node. A tool can then load it beside the file of
Core GSN: the OWL API refuses two files with one ontology IRI. A section file states
`owl:versionInfo`, and it does not state `owl:versionIRI`.

## Three things the build reports

These are properties of `ontogsn-main.ttl`, not of the build, and are printed on every run
rather than silently patched:

* **`gsn:TriGoalConflict` carries no `gsn:coreOrExtension`.** It is the one SWRL rule of 51
  with no section; the other 50 are annotated. It lands in Core GSN by default.
* **The general class axiom** (the one defining a top goal as a goal that supports nothing)
  has an anonymous subject, so it cannot carry a section annotation at all. Also Core.
* **Five declarations are never referenced by any axiom** — `dc:created`, `terms:abstract`,
  `schema:citation`, `schema:license` and `xsd:date`. They are kept, in Core, rather than
  dropped, but they look vestigial.
