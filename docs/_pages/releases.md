---
layout: single
title: "Releases"
permalink: /releases/
classes: [wide, og-page]
---

OntoGSN is a framework of several parts. A release of the framework has a calendar version, and it holds one version of each part:

| OntoGSN | Date | OntoGSN-Main | SHACL shapes | Augmentation | Alignments | Design record |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| [2026.12.0](https://github.com/fortiss/OntoGSN/tree/ontogsn-2026.12.0) | 2026-12-04 | 1.5.0 | 1.4.0 | 0.8.0 | 0.2.0 | 2.0.0 |

Each part of OntoGSN has its own version number: the ontology OntoGSN-Main, the SHACL shapes, the augmentation, the alignment and the design record. The [changelog](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md) has the full entry for each release. This page lists the releases, newest first.

| Date | Part | Version | Breaking | Summary |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-04 | Ontology | [1.5.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-150--2026-12-04--shapes-140) | no | The property `gsn:inScopeOf` and two rules are new: they derive the contexts that are in scope for each element. The ontology has the name OntoGSN-Main, and OntoGSN is the name of the framework. The title, the description and the citation of the header change. No term and no axiom changes what a reasoner derives. The off-diagram decorator has a rendering. SHACL shapes 1.4.0 follow, with one new shape: a goal or a strategy of a final argument has support and is not undeveloped. |
| 2026-12-04 | Augmentation | [0.8.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-080-2026-12-04) | yes, for reasoners, if a tag is not a plain string | `gsnaug:tag`, `gsnaug:readsTerm` and `gsnaug:writesTerm` have a range. The two SHACL terms that the rules read, `sh:ValidationReport` and `sh:conforms`, are declared. The header has a version IRI, a citation and a DOI. |
| 2026-12-04 | Alignment | [0.2.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#alignment-020-2026-12-04) | yes, for a tool that reads `ontogsn-align.ttl` alone | One file for each aligned model. Three new alignments, as SKOS mappings: the Argument Interchange Format, the Argument Model Ontology and the Structured Assurance Case Metamodel. The alignment with ARGO has its own file and keeps its terms. |
| 2026-12-04 | Design record | [2.0.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#design-record-200-2026-12-04) | yes, for a tool that reads the words of a passage | The record can be measured against the standard, and each normative statement of the standard has a decision. The words of the standard are in one place: a passage holds them only where they differ from its statements. A new file lists each statement of Part 0, Part 1 and the Glossary of the GSN standard with its kind, and a check computes how many normative statements have a decision and how many axioms and rules cite a passage. |
| 2026-11-19 | Ontology | [1.4.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-140--2026-11-19--shapes-130) | yes, for reasoners | The range of `gsn:instantiationOf` includes GSN elements. A goal that challenges is not a top goal, in SWRL too. A goal is in the scope of a context above it. SHACL shapes 1.3.0 follow. The first release under the version protocol. |
| 2026-11-19 | Augmentation | [0.7.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-070-2026-11-19) | no | `schema:url` gives the location of an artefact, and `prov:wasRevisionOf` the revision of an element. `RQ-AUG-revision_diff` finds an issue against an earlier version of a goal. Two new reads. |
| 2026-11-19 | Alignment | [0.1.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#alignment-011-2026-11-19) | no | Checked against ontology 1.4.0. No axiom changes. |
| 2026-11-19 | Design record | [1.5.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#design-record-150-2026-11-19) | no | The record finds more differences between a SPARQL rule and its SWRL rule: a guard that the rule does not state, and node content. Ten rules change their level. |
| 2026-11-17 | Ontology | [1.3.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-131--2026-11-17--shapes-120) | yes, for reasoners | Doubt on a support link or a context link reaches the element that relies on it. `gsn:relatedTo` is symmetric. `gsn:undeveloped` is a Core GSN term. `schema:description` is a data property only. Six module rules read `gsn:inModule`. The four confidence rules stop at a node that a rule created. The SPARQL update of `RL-GSN-solution_propagation_true` does not make a defeated goal true. SHACL shapes 1.2.0 follow. |
| 2026-11-17 | Augmentation | [0.6.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-060-2026-11-17) | yes, for reasoners | The SWRL forms of the groups `truth_from_report` and `validity_from_report` read only the current report of an artefact, through the new `gsnaug:currentReport`. A derivation sets that link. The SPARQL forms of `RL-AUG-conforming_report_confirms_solution` and `RL-AUG-conforming_part_report_confirms_solution` finish on a large case. |
| 2026-11-12 | Design record | [1.4.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#design-record-140-2026-11-12) | no | The record states how each SPARQL update differs from its SWRL rule: it retracts an old value, or it has a guard. |
| 2026-11-11 | Design record | [1.3.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#design-record-131-2026-11-11) | no | The vocabulary declares `gsndesign:rationaleText`, which the record states on every rationale. |
| 2026-11-10 | Augmentation | [0.5.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-051-2026-11-10) | no, no term changes | A part of an artefact is an artefact. One failing artefact of a solution outweighs a conforming one. |
| 2026-11-06 | Augmentation | [0.5.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-050-2026-11-06) | no, no term changes | The goal that an issue becomes gets a statement and a context. A solution can name the parts of an artefact that it relies on. |
| 2026-11-05 | Ontology | [1.3.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-130--2026-11-05--shapes-110) | yes, for reasoners | Protégé reads the SWRL rules again. The rules find support cycles of any length. Top goals are scoped to their module. Twenty-four terms gain a definition. |
| 2026-11-05 | SHACL shapes | [1.1.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#shacl-shapes-111-2026-11-05) | no | Four checks report at the severity that they declare, not as violations. |
| 2026-11-05 | Augmentation | [0.4.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-040-2026-11-05) | yes, two properties are renamed | A mechanism checks an artefact. |
| 2026-11-05 | Augmentation | [0.3.2](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#augmentation-032--2026-11-05--first-release) | first release | Released together with ontology 1.3.0. |
| 2026-10-16 | Design record | [1.3.0](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#design-record-130-2026-10-16) | yes, for importers | The record moved to `development/design/`, and its namespace to `https://w3id.org/OntoGSN/design`. |
| 2026-08-15 | Ontology | [1.2.3](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-123--2026-08-15--shapes-100) | no | The domains of the decorators, for example `gsn:valid`, include each class that a rule writes them onto. |
| 2026-08-05 | Ontology | [1.2.2](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-122--2026-08-05--shapes-100-introduced-2026-08-06) | yes, for reasoners | `gsn:Defeater` is a subclass of goal or solution, not equal to it. The prefix `ontology:` becomes `gsn:`. SHACL shapes 1.0.0 follow on 2026-08-06. |
| 2026-01-23 | Ontology | [1.2.1](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-121--2026-01-23) | no | Fixes the rule Tri-Goal Conflict and adds annotations. |
| 2025-07-10 | Ontology | [1.2](https://github.com/fortiss/OntoGSN/blob/main/CHANGELOG.md#ontology-12--2025-07-10) | first version in the repository | |

Versions 1.0 and 1.1 came before the repository. The [paper](https://arxiv.org/abs/2506.11023) describes them.

Each major and minor release of the ontology is archived on Zenodo. A patch release has a git tag only. The DOI [10.5281/zenodo.17808330](https://doi.org/10.5281/zenodo.17808330) always resolves to the newest archived release.
