---
layout: single
title: "Alignments"
permalink: /alignments/
classes: [wide, og-page]
---

OntoGSN-Alignments maps the terms of OntoGSN-Main to four other models of argument. Each mapping states a correspondence and changes neither model.

![One step of reasoning in GSN and in four other models](../assets/images/alignment-step.svg)

One fact decides the form of all four alignments. A step of reasoning in GSN is a set of links, and each other model has an individual for it.

![The mappings from OntoGSN-Main to four models of argument](../assets/images/alignment-mappings.svg)

The grid shows the main terms. The [README of the alignments](https://github.com/fortiss/OntoGSN/blob/main/alignments/README.md) has each mapping, what differs, and the terms that do not map.

| Model | What it is | The alignment | File |
| :--- | :--- | :--- | :--- |
| [ARGO](https://github.com/NCOR-Organization/Argument-Ontology) | An ontology of arguments, built on BFO | {{ site.data.counts.alignment_classes }} bridge classes, {{ site.data.counts.alignment_properties }} bridge properties, {{ site.data.counts.argo_direct_assertions }} subproperty axioms | [`ontogsn-align-argo.ttl`](https://github.com/fortiss/OntoGSN/blob/main/alignments/ontogsn-align-argo.ttl) |
| [AIF](https://arg-tech.org/research/contributing-to-the-argument-interchange-format/) | An exchange format for argument graphs | {{ site.data.counts.aif_mappings }} SKOS mappings | [`ontogsn-align-aif.ttl`](https://github.com/fortiss/OntoGSN/blob/main/alignments/ontogsn-align-aif.ttl) |
| [AMO](http://purl.org/spar/amo) | An ontology of the argument model of Toulmin | {{ site.data.counts.amo_mappings }} SKOS mappings | [`ontogsn-align-amo.ttl`](https://github.com/fortiss/OntoGSN/blob/main/alignments/ontogsn-align-amo.ttl) |
| [SACM](https://www.omg.org/spec/SACM/2.3/) | The metamodel for assurance cases of the Object Management Group | {{ site.data.counts.sacm_mappings }} SKOS mappings, also for the Augmentation | [`ontogsn-align-sacm.ttl`](https://github.com/fortiss/OntoGSN/blob/main/alignments/ontogsn-align-sacm.ttl) |

To load all four alignments, use [`ontogsn-align.ttl`](https://github.com/fortiss/OntoGSN/blob/main/alignments/ontogsn-align.ttl), which imports them.
