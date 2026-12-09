---
layout: single
title: "Reasoner evaluation"
permalink: /evaluation/reasoners/
classes: [wide, og-page]
---

We ran the 77 SWRL rules of OntoGSN in four rule engines: 61 rules of OntoGSN-Main and 16 rules of the Augmentation. A fifth engine, Oxigraph, ran the SPARQL form of the same rules. All runs were on one laptop, with a Java heap of 4 GB and a limit of 600 seconds for one pass.

| Engine | Rules that run alone | Rules that run together | Largest input |
| :--- | ---: | ---: | ---: |
| Drools 7.74.1, through the SWRLAPI 2.1.4 | 77 | 77 | 401 triples |
| Openllet 2.6.5 | 68 | 65 | 4,010 triples |
| HermiT 1.4.5.519 | 59 | 51 | 401 triples |
| GraphDB 10.5.0 | 77 | 77 | 401,000 triples |
| SPARQL 1.1, in Oxigraph 0.5.13 | 77 | 77 | 40,100 triples |

The table has two kinds of run. In the first, each rule ran alone over data that holds exactly one match of its body. In the second, all rules ran together in one pass, over graphs of 401 to 401,000 triples. The last column gives the largest of these graphs that the engine completed.

## The rules that an engine does not run

| Engine | Rules | Reason |
| :--- | :--- | :--- |
| Openllet, HermiT | 9, alone and together | The engine has no `swrlx:makeOWLThing` builtin, with which these rules create a node. |
| HermiT | 9 more, alone and together | The body and the head of the rule hold the same data property with the same constant. |
| Openllet | 3 more, together | The engine applies three cycle rules incorrectly next to their related rules. |
| HermiT | 8 more, together | The engine does not apply a rule next to a rule that tests the same data property with another constant. |

Each engine derived all expected triples of each rule that it ran alone. The engines agreed, except for the names of new nodes. The SPARQL forms differ from the SWRL rules where they delete values or test for absence, because SWRL cannot express the two.

## Replication package

The [replication package](https://github.com/Tomas-Bueno-Momcilovic/OntoGSN-Evals-Replication-Bundle) holds the tools, the inputs and the results of the evaluation.
