---
layout: single
title: "Evaluation"
permalink: /evaluation/
classes: [wide, og-page]
---

Two tools evaluate OntoGSN and the Augmentation. The reports are regenerated for each new version of the ontology or the Augmentation.

The Augmentation extends OntoGSN and is not used without it. OOPS! therefore scans the two together, as one graph. That graph keeps the import of PROV-O, so OOPS! also reports the pitfalls of PROV-O's own terms. FOOPS! assesses the Augmentation as it is published at its own IRI.

| Report | What it checks | Ontology | Tool | Result |
| :--- | :--- | :--- | :--- | :--- |
| [OOPS! pitfall scan](oops/) | Frequent modelling mistakes, for example a property without a domain, or a class that is used in its own definition | 1.4.0 | OOPS! 0.3.0-SNAPSHOT | 4 important and 3 minor pitfalls, 0 critical[^p06] |
| [FOOPS! FAIR assessment](foops/) | How findable, accessible, interoperable and reusable the published ontology is | 1.4.0 | FOOPS! 0.4.0 | 24 of 24 checks pass, score 100 % |
| [OOPS! pitfall scan of the Augmentation](augmentation/oops/) | The same pitfalls, in OntoGSN and the Augmentation as one graph | 1.4.0 with Augmentation 0.8.0 | OOPS! 0.3.0-SNAPSHOT | 3 important and 5 minor pitfalls, 1 critical[^p06] |
| [FOOPS! FAIR assessment of the Augmentation](augmentation/foops/) | How findable, accessible, interoperable and reusable the published Augmentation is | Augmentation 0.8.0 | FOOPS! 0.4.0 | 15 of 15 checks pass, score 100 % |

WIDOCO generates the [documentation of OntoGSN](../documentation/) and the [documentation of the Augmentation](../augmentation/) in the same way.

## The pitfalls that stay

Some pitfalls are correct findings that OntoGSN keeps on purpose. The [design record](https://github.com/fortiss/OntoGSN/tree/main/development/design) gives the reason for each decision.

| Pitfall | Importance | Affects | Status |
| :--- | :--- | :--- | :--- |
| P10 Missing disjointness | Important | The class hierarchy | Open |
| P11 Missing domain or range | Important | `schema:description`, `schema:identifier` | Kept. A domain on a term of another vocabulary changes that vocabulary. |
| P24 Recursive definitions | Important | `gsn:Goal`, `gsn:Module`, `gsn:Relationship` | Kept. Design decision dd-1087. |
| P30 Equivalent classes not declared | Important | `rdf:Statement` and `gsn:Argument` | Kept. A false match, design decision dd-1088. |
| P08 Missing label and comment | Minor | `schema:description`, `schema:identifier` | Kept. Each OntoGSN term has a definition. |
| P13 Inverse relationships not declared | Minor | 13 object properties | Kept. Design decision dd-1086. |
| P34 Untyped class | Minor | 8 terms of the SWRL vocabulary | Kept. The SWRL vocabulary is not OntoGSN's to declare. |

The scan of the Augmentation finds these pitfalls in addition to the ones above.

| Pitfall | Importance | Affects | Status |
| :--- | :--- | :--- | :--- |
| P19 Multiple domains or ranges | Critical | `prov:hadActivity`, `prov:hadRole` | Kept. The axioms are PROV-O's own, and the Augmentation does not change them. |
| P30 Equivalent classes not declared | Important | `prov:End` and `gsn:Goal`, `prov:Organization` and `gsnaug:System` | Kept. False matches on the names. |
| P11 Missing domain or range | Important | `dcterms:isPartOf`, `dcterms:requires`, `sh:conforms` | Kept. A domain on a term of another vocabulary changes that vocabulary. |
| P08 Missing label and comment | Minor | `dcterms:isPartOf`, `dcterms:requires` | Kept, for the same reason as P11. |
| P13 Inverse relationships not declared | Minor | The object properties of the Augmentation | Kept, as for OntoGSN. |

Most of the other new cases in that report are terms of PROV-O.

[^p06]: OOPS! did not evaluate P06 (cycles in the class hierarchy), because its checker stopped with an error. A local query in `development/dev_tools/oops_check.py` runs the same check. It found no cycle.

## Database Evaluations

We compared three databases on the same task: rdflib, Oxigraph and GraphDB. The task is one complete run of an audit process that reads and changes an OntoGSN assurance case with SPARQL queries and rules. We ran it on synthetic cases of five sizes, from about 900 to about 11,400 triples at the end of the run. Each database ran each size once, on one laptop. Only Oxigraph ran the largest size.

![The total database time of one run, by size and database](time-by-world-size.svg)

The first chart shows the total time that the database worked in one run. Oxigraph is the fastest at every size, and its lead grows with the size. At 5,970 triples it took 55 s, GraphDB took 566 s and rdflib took 841 s.

![The time of one query, by size and database](query-time-by-world-size.svg)

The second chart shows the time of one query, on a logarithmic scale. The dot is the median, and the bar goes from the shortest query to the longest. The median changes little with the size. The longest query grows, most of all on rdflib: from 0.7 s to 19.5 s.
