---
layout: single
title: "Evaluation"
permalink: /evaluation/
classes: [wide, og-page]
---

Two tools evaluate OntoGSN-Main and the Augmentation. The reports are regenerated for each new version of the ontology or the Augmentation.

The Augmentation extends OntoGSN-Main and is not used without it. OOPS! therefore scans the two together, as one graph. That graph keeps the import of PROV-O, so OOPS! also reports the pitfalls of PROV-O's own terms. FOOPS! assesses the Augmentation as it is published at its own IRI.

| Report | What it checks | Ontology | Tool | Result |
| :--- | :--- | :--- | :--- | :--- |
| [OOPS! pitfall scan](oops/) | Frequent modelling mistakes, for example a property without a domain, or a class that is used in its own definition | {{ site.data.counts.oops_ontology_version }} | OOPS! {{ site.data.counts.oops_tool_version }} | {{ site.data.counts.oops_important }} important and {{ site.data.counts.oops_minor }} minor pitfalls, {{ site.data.counts.oops_critical }} critical[^p06] |
| [FOOPS! FAIR assessment](foops/) | How findable, accessible, interoperable and reusable the published ontology is | {{ site.data.counts.foops_ontology_version }} | FOOPS! {{ site.data.counts.foops_tool_version }} | {{ site.data.counts.foops_passed }} of {{ site.data.counts.foops_checks }} checks pass, score {{ site.data.counts.foops_score }} % |
| [OOPS! pitfall scan of the Augmentation](augmentation/oops/) | The same pitfalls, in OntoGSN-Main and the Augmentation as one graph | {{ site.data.counts.aug_oops_ontology_version }} with Augmentation {{ site.data.counts.aug_oops_augmentation_version }} | OOPS! {{ site.data.counts.aug_oops_tool_version }} | {{ site.data.counts.aug_oops_important }} important and {{ site.data.counts.aug_oops_minor }} minor pitfalls, {{ site.data.counts.aug_oops_critical }} critical[^p06] |
| [FOOPS! FAIR assessment of the Augmentation](augmentation/foops/) | How findable, accessible, interoperable and reusable the published Augmentation is | Augmentation {{ site.data.counts.aug_foops_augmentation_version }} | FOOPS! {{ site.data.counts.aug_foops_tool_version }} | {{ site.data.counts.aug_foops_passed }} of {{ site.data.counts.aug_foops_checks }} checks pass, score {{ site.data.counts.aug_foops_score }} % |

WIDOCO generates the [documentation of OntoGSN-Main](../documentation/) and the [documentation of the Augmentation](../augmentation/) in the same way.

## The pitfalls that stay

Some pitfalls are correct findings that OntoGSN-Main keeps on purpose. The [design record](https://github.com/fortiss/OntoGSN/tree/main/development/design) gives the reason for each decision.

| Pitfall | Importance | Affects | Status |
| :--- | :--- | :--- | :--- |
| P10 Missing disjointness | Important | The class hierarchy | Open |
| P11 Missing domain or range | Important | `schema:description`, `schema:identifier` | Kept. A domain on a term of another vocabulary changes that vocabulary. |
| P24 Recursive definitions | Important | `gsn:Goal`, `gsn:Module`, `gsn:Relationship` | Kept. Design decision dd-1087. |
| P30 Equivalent classes not declared | Important | `rdf:Statement` and `gsn:Argument` | Kept. A false match, design decision dd-1088. |
| P08 Missing label and comment | Minor | `schema:description`, `schema:identifier` | Kept. Each OntoGSN-Main term has a definition. |
| P13 Inverse relationships not declared | Minor | {{ site.data.counts.oops_p13_elements }} object properties | Kept. Design decision dd-1086. |
| P34 Untyped class | Minor | {{ site.data.counts.oops_p34_elements }} terms of the SWRL vocabulary | Kept. The SWRL vocabulary is not OntoGSN-Main's to declare. |

The scan of the Augmentation finds these pitfalls in addition to the ones above.

| Pitfall | Importance | Affects | Status |
| :--- | :--- | :--- | :--- |
| P19 Multiple domains or ranges | Critical | `prov:hadActivity`, `prov:hadRole` | Kept. The axioms are PROV-O's own, and the Augmentation does not change them. |
| P30 Equivalent classes not declared | Important | `prov:End` and `gsn:Goal`, `prov:Organization` and `gsnaug:System` | Kept. False matches on the names. |
| P11 Missing domain or range | Important | `dcterms:isPartOf`, `dcterms:requires`, `sh:conforms` | Kept. A domain on a term of another vocabulary changes that vocabulary. |
| P08 Missing label and comment | Minor | `dcterms:isPartOf`, `dcterms:requires` | Kept, for the same reason as P11. |
| P13 Inverse relationships not declared | Minor | The object properties of the Augmentation | Kept, as for OntoGSN-Main. |

Most of the other new cases in that report are terms of PROV-O.

[^p06]: OOPS! did not evaluate P06 (cycles in the class hierarchy), because its checker stopped with an error. A local query in `development/dev_tools/oops_check.py` runs the same check. It found no cycle.

## The OWL 2 DL profile and the consistency

Two checks of the repository also run on OntoGSN-Main and the Augmentation, locally and in CI. The table gives their results for OntoGSN-Main {{ site.data.counts.oops_ontology_version }} and Augmentation {{ site.data.counts.aug_oops_augmentation_version }}.

| Check | Tool | Graph | Result |
| :--- | :--- | :--- | :--- |
| OWL 2 DL profile | The profile checker of the OWL API 3.4.3 | OntoGSN-Main | Not in OWL 2 DL. {{ site.data.counts.profile_violations }} violations, all from the RDF reification terms. |
| OWL 2 DL profile | The profile checker of the OWL API 3.4.3 | OntoGSN-Main with the Augmentation | Not in OWL 2 DL. {{ site.data.counts.aug_profile_violations }} violations: the same {{ site.data.counts.aug_profile_reification }}, and {{ site.data.counts.aug_profile_import }} from terms of PROV-O. |
| Consistency | Pellet, the copy in owlready2 | OntoGSN-Main | Consistent. No class is unsatisfiable. |
| Consistency | Pellet, the copy in owlready2 | OntoGSN-Main with the Augmentation | Consistent. No class is unsatisfiable. |
| Consistency | Pellet, the copy in owlready2 | Each of the two with its example case | Consistent. |

OWL 2 DL reserves the terms of RDF reification. OntoGSN-Main declares `rdf:Statement`, `rdf:subject`, `rdf:predicate` and `rdf:object`, and it uses three of them in axioms and rules. The checker reports each use, and it counts each occurrence, not each axiom. The violations from PROV-O come from the setup of the check: it does not load PROV-O, so the checker finds no declaration for those terms.

Pellet rejects two test files that are wrong on purpose. One closes a cycle of `gsn:supportedBy`, and in the other an issue supersedes itself. Pellet does not apply the {{ site.data.counts.reasoner_ignored_rules }} rules that create an individual, because it has no `swrlx:makeOWLThing` builtin. The SPARQL updates in [`ontology/queries/rules/`](https://github.com/fortiss/OntoGSN/tree/main/ontology/queries/rules) apply them.

Each check compares its result with a baseline in [`development/dev_tools/testdata/`](https://github.com/fortiss/OntoGSN/tree/main/development/dev_tools/testdata), and it fails when the result changes.

## Reasoners

The [reasoner evaluation](reasoners/) runs the SWRL rules of OntoGSN in four rule engines, and their SPARQL form in Oxigraph. It links to the replication package.

## Databases

The [database evaluation](databases/) compares rdflib, Oxigraph and GraphDB on one task: a complete run of an audit process on an OntoGSN assurance case.
