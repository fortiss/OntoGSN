# Development TODO

Work for the time after the release 2026.12.0 and after the paper submission. This file is the one place for that work. The tasks of a release in progress are not in this file.

| Part | Content |
| :--- | :--- |
| Tooling | Improvements to the tools and the design record in `development/`. A workflow file under `.github/workflows/` that only runs these scripts counts as part of this folder |
| Speed of development | Ideas that make the development and the maintenance quicker. Most of them are tooling |
| Flaws | Flaws of the repository that need a change outside `development/` |
| Reports to other projects | Defects of other projects that nobody reported yet |
| Design work | Deferred ideas for OntoGSN-Main, the Augmentation, the alignments, the tooling and the website. Nothing of it is implemented |

These rules apply to a row:

- A task of another repository goes into the task file of that repository.
- This file is public. A row names no person and no file that is not in the repository.
- A closed row leaves the file, and the numbers of the other rows stay.

## Tooling

Sections 4, 9 and 10 of the design work are tooling too, and so are the three checks of section 28.

| Item | Where | Why | Status |
| :--- | :--- | :--- | :--- |
| Turn the check "Graffoo diagrams" on again, and draw the terms that the pages do not show. On 2026-12-09 the page "OntoGSN-Provenance" did not show `gsndesign:CitedArtefact`, `gsndesign:CitedPassage`, `gsndesign:locator` and `gsndesign:passageText`. One cell of `Graffoo Diagram.drawio` draws `gsn:coreOrExtension`, which left OntoGSN-Main with 1.5.0: delete the cell then, and delete the name from the note "Custom annotations" in `dev_tools/graffoo_combined.py` | `dev_tools/check_all.py`, where a comment in the table `CHECKS` marks the place of the entry, `dev_tools/graffoo_check.py` and `design/Graffoo Diagram.drawio` | The check is off since 2026-12-09, because the figures of the paper come from the diagrams, and a change of a page changes a figure. `graffoo_check.py --check` still runs by hand | Open. Small. After the paper |
| A workflow that a person starts by hand, which runs `check_all.py --fix` and opens a pull request with the result | `.github/workflows/`, in the style of `reports.yml` | A contributor without Python can then get current derived files. A person starts the job and a person merges the pull request, so CI still never regenerates a file by itself. A job that pushes a commit to the branch is not an option: it cannot push to a fork, and a commit from a bot does not start the checks again. | Open. Wait until outside contributions need it. |
| Keep the compact diagram of OntoGSN-Main as it is in the paper. Where the website or a document shows OntoGSN-Main as a diagram, it shows the compact diagram. A new drawing keeps the layout and the styling. After each change of the SVG file, render the figure for the paper again | `design/Graffoo Diagram OntoGSN-Main compact.svg` | A figure of the paper is a render of this file at commit `66354fd`: 4020 x 5256 pixels, three times the size of the SVG, made with a headless browser | Open. Small. After the paper, with the row on the check "Graffoo diagrams" |
| Decide which parts of the configuration of the agent go into the repository: the instructions, the deny rules, the hooks, the skills and the rule files | The root of the repository and the folder of the agent | These files are in one clone only, so a second clone or a second computer does not have them. Row 32 of "Speed of development" found the same gap for a worktree | Open. After the paper. A decision first |
| The store of the results keeps more than one result for each check, with the inputs as the key | `dev_tools/check_all.py` | The store keeps one result for each check, so a change and its undo run the check again | Open. Small |
| A fast check that gates fails for a restriction on a class that no file declares | `dev_tools/check_all.py`, the checks of `--fast` | Such a restriction passes each fast check that gates. Found on 2026-12-09, at commit `ee6bd2a` | Open. Medium |
| `diff_kind.py` names each code that it found, and not only the highest one | `dev_tools/diff_kind.py` | The script takes the highest code, so "in doubt" (11) hides "logic changed" (10) when two files differ. Both codes mean that the evaluations of the RSC audit hub run again, so no answer is wrong | Open. Small |
| `diff_kind.py` counts only the triples of a rule that differ | `dev_tools/diff_kind.py`, `dev_tools/views.py` | When a rule loses one annotation, the script counts each triple of the rule as changed. The removal of `gsn:coreOrExtension` gave the code 10 with no change of logic | Open. Small |

## Speed of development

Recorded on 2026-12-09, from a review of the tools, the workflows and the 300 commits before that day. The numbers of the rows are fixed. Rows 24 to 35 are from a second review on the same day, mostly of the work with an agent. Row 36 is from the same day. Row 14 extends a row of the part "Tooling". Rows 2, 3, 7, 10, 11, 12, 13, 18, 19, 20, 21, 24, 25, 27, 28, 30, 31, 35 and 36 are closed. Row 31 is closed with no change: a parse of `ontogsn-main.ttl` takes 0.13 s, so one shared parse saves too little. For row 2, one script does the work: `dev_tools/new_query.py` starts a query or a rule. For rows 7 and 19, `check_all.py --changed` selects the checks from the files that differ from the last commit, and a local hook of the agent runs it when a turn ends. A row that changes a rule file or a name waits for the paper, as lesson 4 of `development/README.md` states.

| # | Item | Why | Status |
| :--- | :--- | :--- | :--- |
| 1 | Generate the SPARQL form of a rule from its SWRL form. A person writes by hand only a rule whose two forms differ on purpose | The 61 rules have two forms, and a person writes both. Lesson 2 asks for one specification, and section 28 plans only the comparison | Open. Large. After the paper, because it changes rule files |
| 4 | Generate the list of the scripts and the tables of the checks in `dev_tools/README.md` from the tables `CHECKS` and `READS` of `check_all.py`, with the marker `[table]` | `dev_tools/README.md` changed in 42 of the 300 commits, mostly to follow the scripts | Open. Medium |
| 5 | `prov_add.py` prints the five statements of the coverage file that are nearest to a new axiom | A person still selects the passage. The search in the standard is the slow step | Open. Medium |
| 6 | Split `design/ontogsn-design-data.ttl`, which has about 29,000 lines, into one file for each section | Smaller differences in a commit, and shorter reads | Open. Medium |
| 8 | A stored expected output for each rule, as lesson 8 states | `query_check.py` passes a rule with `expect: insert` for any change. With an expected output, a wrong rule fails here, and not in an evaluation of the RSC audit hub | Open. Medium |
| 9 | Unit tests for the scripts, and `ruff` and `mypy` as checks of `check_all.py` | The scripts have about 15,000 lines and no test. A refactoring relies on the generated files alone | Open. Medium |
| 14 | Take `Design Documentation.xlsx` out of the repository first, as step one of the row on the assets of a release in "Tooling" | The file is binary, and it changed in 46 of the 300 commits | Open. Small. With the row in "Tooling" |
| 15 | A check that each source Turtle file has one canonical order | A save from Protégé and an edit by hand then give the same difference | Open. Medium |
| 16 | A CI job, which a person starts by hand, that runs the short tests of the RSC audit hub and of the Workbench against a release branch | A break shows before the tag, and not after another repository copied the commit (lessons 3 and 4) | Open. Medium |
| 17 | `release.py publish` opens the pull request that updates the copy of OntoGSN in the RSC audit hub and in the Workbench | A person updates each copy by hand | Open. Medium |
| 22 | A dev container with Python, a JVM, Maven and draw.io | All checks then run on any machine and in a cloud session. It also answers flaw 5 | Open. Medium |
| 23 | `check_all.py --fix` also runs `prov_inventory.py` | The design inventory holds the checksum of each generated file. `--fix` writes those files, but only `--fix --verify` writes the inventory again. After `--fix` alone, the check "generated design record" reports a stale inventory, and a person runs the script by hand | Open. Small |
| 26 | A check of the wording rules of the section "Texts" of `development/README.md`, on the lines that a change adds | Only a reader enforces these rules today. The check reads the added lines only, because an old text does not change | Open. Medium. After the paper. Needs a skill of the agent that applies the catalog of tropes.fyi, and the check uses the patterns of that skill |
| 29 | `check_all.py --explain <check>`, which prints what the check reads, its triggers and its fix command, from the tables `CHECKS` and `READS` | A person or an agent then asks the tool, and does not read `dev_tools/README.md`, which has about 46,000 characters. It fits row 4 | Open. Small |
| 32 | One git worktree for each session of an agent | Open. Small. Tested on 2026-12-09: a worktree works, but it holds no local instructions and no local configuration of the agent, so no hook runs there. The worktree tool of the agent starts from `main`. A worktree from `git worktree add`, with the branch in work as its start, is the safe form |
| 33 | Work on independent rows at the same time, with one session and one work branch for each row | Independent rows, for example 5 and 22, do not wait for each other | Open. Small. Needs row 32 |
| 34 | A scheduled agent that reads the pull requests of Dependabot and the results of the online checks each week, and writes one summary | Row 12 opens an issue. The agent adds the first diagnosis, for example that a new version of rdflib changes the serialized text | Open. Medium. The agent sees committed files only, so its prompt holds its instructions |

## Flaws

Recorded on 2026-11-12. Rows 5 and 6 are judgments, not tasks. Flaws 2, 4, 7 and 8 are closed. Row 9 is from 2026-12-22.

| # | Flaw | What "fixed" looks like | Status |
| :--- | :--- | :--- | :--- |
| 1 | Nothing executes. No tool in this repository runs a check over a case of a user and applies the augmentation rules. The place is `QUICK-START.md`, section "Dynamic assurance case" | A documented path from a tool run to a report in the graph, either in this repository or by a named external producer | Proposal in `QUICK-START.md`: a worked example with a script of 45 lines that the reader saves. Open: make the script a tool file. |
| 3 | The SPARQL twins of the groups `truth_from_report` and `validity_from_report` are slow in rdflib. The RSC audit hub measured more than 4 minutes for 33 reports and 23 parts. The places are `augmentation/README.md` (section "Run time of the SPARQL rules in rdflib"), `dev_tools/augmentation_check.py` and `ontology/example/run_rules.py` | A fixed join order in the tools, or Oxigraph for the augmentation rules as for the core rules | Open. The README documents the limit since 2026-11-11. The maintainer tests a fix in another repository. |
| 5 | The process is heavy for the size, and one person wrote all commits. The places are `dev_tools/` and `design/` | A short contributor path that needs only `check_all.py` reduces the risk | Judgment |
| 6 | Little evidence of outside use. The one named consumer is the RSC audit hub | A list of known users on the website is the usual answer | Judgment |
| 9 | The website is not optimized for a phone. A look at the published site on a phone on 2026-12-22 found no defect in the tooltips of the table of the front page, in the submenus of Documentation and Evaluation, and in the two figures of `/alignments/`. Nobody listed yet what to optimize | Each page reads well on a narrow screen. The Playground gets its fixes from the Workbench, with the sync | Open. After the paper. First list what to optimize |

## Reports to other projects

The entry in Linked Open Vocabularies (row 4) goes out after the release. The other reports go out after the paper.

| # | Defect or gap | Report to | After the report |
| :--- | :--- | :--- | :--- |
| 1 | ARGO declares `conclusionIn` functional, which is a defect. `NCOR-Organization/Argument-Ontology` had no issue on 2026-12-04 | Open an issue there. The text is in `alignments/README.md`, section "A defect in ARGO, to report upstream" | Nothing |
| 2 | OOPS! pitfall P06 (cycles in a class hierarchy) throws `ConcurrentModificationException` on OntoGSN-Main, so OOPS! never evaluates P06. `oops_check.py` runs P06 as a local query | `oeg-upm/OOPS` | Remove the local query after the fix |
| 3 | SACM 2.3 names one class in two ways: `ArtifactAssetRelationship` in clause 12.14, and `ArtifactAssertedRelationship` in the normative `SACM.xml`. Two more differences are in `alignments/README.md`, "Notes on the source" | https://issues.omg.org/issues/spec/SACM/2.3 | Nothing |
| 4 | OntoGSN has no entry in Linked Open Vocabularies | https://lov.linkeddata.es/dataset/lov/suggest | Nothing |
| 5 | WIDOCO `v1.4.25` prints the heading "Release:" with the date of `terms:created`, the day of the first version. The place is `Constants.java`, lines 999 and 1000, and `Configuration.java`, lines 738 to 757. `reports.py`, `correct_release_heading()`, writes the date of `terms:issued` after each run | Propose to `dgarijo/Widoco`: print the issued date in the heading when the ontology has one | Remove the function and its call, and raise `TEMPLATE_VERSION["widoco"]` |
| 6 | WIDOCO `v1.4.25` writes eleven links to an annotation property with no `#`, so they answer 404: `implements` on the page of the Augmentation, and ten on the page of OntoGSN-Main (`intent`, `motivation`, `applicability`, `structure`, `participants`, `collaboration`, `consequences`, `implementation`, `examples`, `knownUses`). `reports.py`, `correct_term_links`, adds the `#` since `1705f9e` | Find the place in the WIDOCO source first, then report to `dgarijo/Widoco` | Remove the function |
| 7 | Eleven defects of five engines, which the evaluations of the RSC audit hub found: HermiT 1.4.5.519 (2), Openllet 2.6.5 (2), the SWRLAPI 2.1.4 with Drools (4), Oxigraph 0.5.13 (2) and rdflib 7.6.0 (1). `docs/FINDINGS.md` of the hub, "Defects of the engines", has each defect and the workaround of the hub. The defect of rdflib is the cause of flaw 3 | The project of each engine: `Galigator/openllet`, `protegeproject/swrlapi`, `oxigraph/oxigraph` and `RDFLib/rdflib`. Find the place for HermiT first. One issue for each defect, with a minimal case | The hub gets no change after its evaluations. Remove a workaround in the tool that takes over its reasoner package. For rdflib, close flaw 3 |

## Design work

Checked on 2026-11-17 against `release/1.3.1` at `b147b3a`. Line references are to `ontology/ontogsn-main.ttl` at that commit, version 1.3.1. Sections 15 to 19 were checked again on 2026-11-19 against `release/1.4.0` at `aad2bcc`.

The section numbers are fixed, because the RSC audit hub and the notes of the paper cite them. Until 2026-12-08 the sections were in a notes file outside the repository, `NOTES-futureWork.md`. A reference to a section of that file means the section with the same number here. Sections 5, 8, 12, 13, 16, 20 and 21 are implemented and deleted: 5 in 1.3.0, 8, 12 and 13 in 1.3.1, and 16, 20 and 21 in 1.4.0 with Augmentation 0.7.0. `CHANGELOG.md` and the design record hold what they decided. Decision `dd-1141` gives the reason why each other proposal of the RSC audit hub waits.

| # | Topic | What it changes | Version, or what it waits for |
| :--- | :--- | :--- | :--- |
| 0 | Connecting with domain ontologies | Augmentation, shapes, the example | Four options, none selected |
| 1 | Branch | Augmentation: one inferred class and one property | Waits until something attaches to a branch |
| 2 | The earlier speculative set | Augmentation: terms for concerns, places and time | Not grounded in a case |
| 3 | Away references as two individuals | OntoGSN-Main, Modular Extension | Breaking |
| 4 | Changelog from the design record | Tooling | Needs a stamp "first appeared in" on each decision |
| 6 | Claim-driven instantiation from a domain ontology | Augmentation: one class and two properties | Four questions to settle |
| 7 | Class disjointness | OntoGSN-Main | Changes what a reasoner infers. Closes OOPS! P10 |
| 9 | Release automation | Tooling | Two decisions on tokens |
| 10 | Graffoo page of the provenance | Tooling | No dependency |
| 11 | Checks beyond the evidence | Augmentation | Three questions to settle |
| 14 | Stale evidence by content | Augmentation: two data properties and one query | Minor release of the Augmentation |
| 15 | When a challenge counts, and when a doubt ends | OntoGSN-Main, rule `RL-GSN-challenge_doubt` | Breaking for reasoners |
| 17 | A shape for the identifier of a relationship with confidence | Shapes of OntoGSN-Main | Minor release of the shapes |
| 18 | Three proposals from the rule study of the RSC audit hub | OntoGSN-Main: rules, and one functional property | Minor by the protocol. Not tested |
| 19 | The order of the rules changes their result | OntoGSN-Main, rules | Breaking for reasoners |
| 22 | OWL axioms with closures for the closed-world rules | OntoGSN-Main and Augmentation | Breaking for reasoners. Needs section 7 |
| 23 | Two points from the work-item keys of the RSC audit hub | OntoGSN-Main or Augmentation | First decide if they are a concern of the ontology |
| 24 | The OWL 2 DL profile | OntoGSN-Main | Major version, next to section 7 |
| 25 | A copy of the AIF ontology | `alignments/vendor/` | Waits for a permission of ARG-tech |
| 26 | A Technology Readiness Level on the website | Website | No dependency |
| 27 | Simple English for the texts with no Claudism | 308 texts in 14 Turtle files | No version. One question on the modal verbs of the standard |
| 28 | Open work on the alignments, and three checks from the lessons | Alignment, tooling | A new version of the Alignment |
| 29 | The view that names the contract of a module | OntoGSN-Main, Modular Extension | The next version of OntoGSN-Main |
| 30 | What an audit read of an artefact, and the period that it audits | Augmentation: four data properties | Minor release of the Augmentation. Next to section 14 |
| 31 | A form of a rule that starts from the changed triples | The SPARQL forms of the rules, tooling | After the paper. Not tested |
| 32 | OntoGSN subsumes the GSN models of other tools | A comparison of the models, then the Augmentation and the alignments | After the paper. One minor release of the Augmentation for each set of new terms |
| 33 | The truth value of a defeated goal | OntoGSN-Main, rule `RL-GSN-solution_propagation_true` | Breaking for reasoners |

### 0. Connecting with domain ontologies

Prompted by the objection that `gsnaug:Mechanism` accepts anything, so a SHACL shape, a SWRL rule and a PowerShell script are indistinguishable and nothing but traceability connects a domain ontology to the case.

| Option | What changes | Where | What it buys |
| :--- | :--- | :--- | :--- |
| Give System and Requirement domain content | `gsnaug:System` and `gsnaug:Requirement` become anchors for domain individuals: a component from a system ontology, a control from a regulatory catalogue. Add a shape that requires every top goal to have one of each. | augmentation, shapes, RSC example | Queries across cases: which goals share a requirement, which claims concern component X, which goals have no domain anchor. Identity, not strings. |
| Add a domain coherence shape | A shape that only a shared vocabulary can express, for example: a solution under a goal about a component must refer to an artefact produced by that component. | shapes, RSC example | Catches a wrong artefact under a right claim. No script can do this, because scripts do not share a vocabulary across claims. |
| Make a context artefact a domain ontology | A `gsn:Context` is already a `gsn:ArtefactReference`, so it can `gsn:refersTo` a `gsn:Artefact`. The artefact is a container for a segment of a domain ontology: the classes and properties the claims under that context are read in, as a named graph, an `owl:Ontology` that imports the full one, or a file. It is `checkableWith` a query mechanism that checks the segment against the full ontology, so the context's "still holds" has a mechanism behind it. Needs a way to say what the artefact is: a subclass (`gsnaug:OntologySegment ⊑ gsn:Artefact`), or no new class and `prov:specializationOf` / `dcterms:isPartOf` to the ontology. The segment's terms are either the query's `readsTerm` list or the segment's own contents. | augmentation, shapes, RSC example | The domain ontology enters the case as context, which is where GSN puts the vocabulary a claim is read in, rather than only through the provenance of a solution. Change impact gets a second path: from the ontology to the segment, to the context, and by `gsn:inContextOf` and a walk down `gsn:supportedBy*` to every goal under it, as `RQ-GSN-context_in_scope_for_goal` and `RQ-AUG-context_revised` do (rule `RL-GSN-context_inheritance` inherits assumptions only, not contexts), with no mechanism in between. `RQ-AUG-term_impact` then answers from both sides, the mechanism that reads a term and the context that names it. The verification query is the one mechanism a case cannot do without, which makes a case with no such context visibly weaker. |
| Evaluate by competency question | Add a column to the catalog of the RSC audit hub (`docs/cq-audit-catalog.csv`, which generates `docs/CQ-AUDIT.md`): answerable with opaque mechanisms, yes or no. Run the same case twice, once with scripts and once with shapes over the domain ontology. | notes, testdata | The scientific answer to "someone may claim". A list of questions that one setup answers and the other does not. |

### 1. Branch

A single unbroken line of nodes from a top goal to one leaf, to carry branch-level operations
("is this branch complete", "who owns this branch", "re-verify this branch"). Deferred because
nothing attaches to a branch yet, so the same information is a property path at query time.

| Term | Kind | Reading |
| :--- | :--- | :--- |
| `gsnaug:Branch` | class | a single unbroken chain of nodes, no sub-branching. Inferred |
| `gsnaug:inBranch` | obj property | `GSNElement` → `Branch`, inferred alongside the `Branch` individual |

#### 1a. Settled

| Question | Answer |
| :--- | :--- |
| Where a branch starts and ends | one branch per complete line from a top goal to a leaf. A fan-out yields several branches, each a full line, so every branch carries the whole context an owner or an LLM needs to revise the leaf |
| Non-argument nodes on the path | included. The chain is the `gsn:supportedBy` spine; the `Context`, `Assumption` and `Justification` on spine nodes come along via `gsn:inContextOf`. Rule `RL-GSN-context_inheritance` (Context Inheritance) copies only the assumptions down the spine, so the query collects the contexts and justifications of every spine node itself |
| Paths that do not reach a solution | still a branch, an undeveloped one |
| How it is computed | SPARQL `CONSTRUCT` over `gsn:supportedBy+`. Not expressible in OWL or SWRL: enumerating paths and minting one individual per path is beyond both |

#### 1b. Distinct from the modular-extension classes

| Class | What it is | Who declares it |
| :--- | :--- | :--- |
| `gsnaug:Branch` | a single unbroken chain of nodes | inferred, same rule every time, from any AC structure |
| `gsn:Module` (`:1155`) | an entire (sub-)argument stored elsewhere | the user, or a custom rule |
| `gsn:View` (`:1345`) | a custom selection of things shown in the interface | the user |

#### 1c. To settle before implementing

| Item | Detail |
| :--- | :--- |
| Does anything attach to a branch? | the class earns its keep the moment an owner, a review status or an `Issue` points at one. If nothing does, keep the query and drop the class |
| Cost | the branch count is the number of distinct top-goal-to-leaf paths, which blows up on shared subtrees or away goals. Materialising them all may not be wanted |

| Rejected route | Why not |
| :--- | :--- |
| Reuse `gsn:contains` instead of `gsnaug:inBranch` | its domain would have to gain `gsnaug:Branch`, which `gsnaug` may not restate and `ontogsn` must not know about. Since 1.2.4 the range is no obstacle, the domain still is |
| `gsnaug:Branch ⊑ gsn:Argument` | `gsn:Argument` requires exactly one `schema:identifier`, which an inferred individual has no source for, and requires `∃contains.ArtefactReference ⊓ ∃contains.Goal` unless it carries a statement, which an undeveloped branch cannot satisfy |

### 2. The earlier speculative set

Proposed before the industrial case was on the table, and ungrounded in it. Everything that the
augmentation already covers is removed.

#### 2a. Classes

| Term | Reading |
| :--- | :--- |
| `Concern` | n-ary node for a link that needs its own metadata. Asserted. |
| `SpatialContext` | ⊑ `gsn:Context`. A context whose subject is a place. Asserted. |
| `RelationshipWithScope` | ⊑ `gsn:Relationship`. Carries validity window, strength, defeasibility conditions. Asserted. |

#### 2b. Properties

| Term | Kind | Domain → Range | Description |
| :--- | :--- | :--- | :--- |
| `concerns` / `concernedBy` | obj | any ↔ typed object | link to a system, organisation or similar. Narrower than `gsnaug:linksTo`: it presumes a kind of thing at the far end |
| `qualifiedConcern` | obj | any → `Concern` | when the link needs its own metadata |
| `concernRole` | obj | `Concern` → `skos:Concept` | what kind of link this is. A new kind is a concept, not an ontology release |
| `groundedIn` | obj | `Assumption` / `Justification` / `Strategy` → any | the three GSN elements with no outward link of any kind |
| ~~`operationalisedBy`~~ | obj | `Goal` / `Relationship` → `sh:NodeShape` | Retired 2026-10-16. A goal is internal argument structure and has no external interface; the shape that decides a claim enters as an artefact behind a `Solution` or `Context`, with `checkableWith` naming it. The claim-level intent is carried by §6 instead |
| `holdsUnder` | obj | `Relationship` → any | defeasibility conditions of the link |
| `triggeredBy` | obj | `Defeater` → any | what caused a defeat, as opposed to who asked about it |
| `inSpatialContextOf` | obj | `Goal` / `Strategy` → `SpatialContext` | ⊑ `gsn:inContextOf` |
| `refersToPlace` | obj | `SpatialContext` → `geo:Feature` | ⊑ `gsn:refersTo` |
| `hasSpatialScope` | obj | `GSNElement` / `Relationship` → `geo:Feature` | chained, never asserted |
| `hasTemporalScope` | obj | `GSNElement` / `Relationship` → `time:TemporalEntity` | chained likewise |

#### 2c. Axioms and chains

| Axiom | Effect |
| :--- | :--- |
| `geo:Feature rdfs:subClassOf gsn:Artefact` | one axiom replaces a per-instance `refersTo` assertion in every case |
| `hasSpatialScope ← (inSpatialContextOf ∘ refersToPlace)` | scope inferred from the context the element already has |
| `hasSpatialScope ← (inverse(gsn:supportedBy) ∘ hasSpatialScope)` | scope inherits down the argument tree |

| Caveat | Detail |
| :--- | :--- |
| Regularity | the recursive form is `R ∘ P ⊑ P`, legal OWL 2 DL |
| Non-simple | chained properties cannot appear in cardinality restrictions, nor be declared functional / asymmetric / irreflexive |
| Two chains, one property | untested whether both `owl:propertyChainAxiom` triples compose in the target reasoner |
| Alternative | SWRL, which is what rule `RL-GSN-context_inheritance`, Context Inheritance (`:1570`), already does for assumptions. Since 1.3.0 a rule has no IRI, only its `rdfs:label`. Chains win only where OWL RL/EL is the target |

Worked shape of the geospatial case:

```turtle
:G1 a gsn:Goal ; gsn:top true ;
    gsnaug:inSpatialContextOf :C-ODD .

:C-ODD a gsnaug:SpatialContext ;
    gsn:statement "The Munich inner-ring operational area." ;
    gsnaug:refersToPlace :munich-inner-ring .

:munich-inner-ring a geo:Feature ;
    geo:hasDefaultGeometry [ geo:asWKT "POLYGON((...))"^^geo:wktLiteral ] .
```

`:G1` and every goal beneath it gains an inferred `gsnaug:hasSpatialScope`, and GeoSPARQL runs over
the case unmodified. `:C-ODD` stays an ordinary `gsn:Context` to a GSN-only tool.

#### 2d. Reuse instead of minting

| Need | Reuse |
| :--- | :--- |
| claim ↔ standard clause | `dcterms:conformsTo` |
| authorship / accountability | `prov:wasAttributedTo`, `prov:qualifiedAttribution` + `prov:hadRole` |
| element versioning | `prov:specializationOf`, `dcterms:isVersionOf` |
| terminology alignment | `skos:exactMatch` / `closeMatch` / `broadMatch` |
| measurement evidence | `sosa:Observation` + `hasFeatureOfInterest` / `observedProperty` / `hasResult` |
| geometry | `geo:hasGeometry` / `hasDefaultGeometry` / `asWKT` |

### 3. Away references: one individual where there should be two

Not a `gsnaug` addition. A breaking change to `gsn:` itself, in the Modular Extension. Surfaced
by the FinComp template (`ontology/example/fincomp-assurance-case.ttl`), whose "Full" page draws three away goals.

GSN draws an away goal as its own box, with the home module named beneath it: the claim and the
reference to it are two things. OntoGSN has one flag, `gsn:away` (`:587`), and rule `RL-GSN-cross_module_away_support` writes it
onto the supported goal itself, the referent.

#### 3a. What is wrong

| Symptom | Detail |
| :--- | :--- |
| `gsn:away` is not relative to a viewer | it sits on the referent, so once set the goal is away from *every* module's perspective, including its home module |
| It says what `gsn:public` already says | as `RL-GSN-cross_module_away_support` derives it, `away` means "is referenced from another module", which is `gsn:public` (`:719`). On FinComp, `RL-GSN-cross_module_away_support` sets `away` on exactly the three module top goals, all three already `public` |
| References cannot be counted | two modules citing one away goal is indistinguishable from one citing it |
| The reference has nowhere to put its decorators | `gsn:away` renders as a bisecting line on the reference box, the thing that does not exist in the model |

#### 3b. The shape of the fix

Two individuals, one reference relation. Not a new class: `gsn:supportedBy` ranges over
(`Goal` ∪ `Module` ∪ `Solution` ∪ `Strategy`), so the reference is typed as whatever it references.
It is a `gsn:Goal` that carries `gsn:away true` and points at the original.

| Term | Kind | Reading |
| :--- | :--- | :--- |
| `gsn:referenceOf` (name TBD) | obj property | away element → the element it repeats. Domain and range both the away-able union (`Assumption` ∪ `Context` ∪ `Goal` ∪ `Justification` ∪ `Solution`) |
| `gsn:away` | unchanged as a term | authored on the reference, never true of a referent |
| `gsn:public` | unchanged | stays on the referent. Public is about being exported; away is about being cited |

Not `owl:sameAs`: it merges the two under OWL semantics, `away` collapses back onto both, and `RQ-GSN-duplicate_identifiers`
(`RQ-GSN-duplicate_identifiers`) sees one identifier on two nodes that are now one. What is wanted is
*reference*, not identity.

#### 3c. What has to move with it

| Thing | Today | After |
| :--- | :--- | :--- |
| `RL-GSN-cross_module_away_support` / `RL-GSN-cross_module_away_context` cross-module away support / context | derive `away(referent)` from a cross-module link | `away` becomes authored. `RL-GSN-cross_module_away_support` demotes to a diagnostic, *a cross-module support link whose object is not an away reference is a modelling error*, or is rewritten to mint the reference |
| `RL-GSN-module_support_propagation` module support propagation | fires on the cross-module `supportedBy`, deriving `M1 supportedBy M2`. Verified: `RL-GSN-module_support_propagation`, not `RL-GSN-cross_module_support`, produces the three FinComp module links | breaks. The support link becomes intra-module (`S0 → reference`) and the cross-module edge is `referenceOf`. `RL-GSN-module_support_propagation` needs a sibling rule over `referenceOf`, or a body that admits both |
| `RQ-GSN-away_elements` `RQ-GSN-away_elements` | reports the referent, finds a home module by `gsn:contains+` | reports reference → referent → home module, a real lookup rather than the accident that works today |
| `RQ-GSN-duplicate_identifiers` `RQ-GSN-duplicate_identifiers` | one identifier per element | the reference needs its own. GSN's away box shows the *referenced* identifier plus the module name |

#### 3d. To settle before implementing

| Question | Options |
| :--- | :--- |
| Authored or derived? | Authored: the away box is a drawing decision, and nothing in the graph can tell you the author drew one. The alternative is minting it in a rewritten `RL-GSN-cross_module_away_support`, as `RL-GSN-support_relation_creation` mints relationships, which means rewriting authored support links to point at a generated individual |
| Identifier convention for the reference | `JAP:G1@Root`? Or exempt references from `RQ-GSN-duplicate_identifiers` and let the pair share an identifier |
| Does anything still need `away` on the referent? | No. It would be false everywhere, and `gsn:public` carries exported-ness. Removing it is the breaking part |
| Migration | every existing case with away goals has one individual where it should have two, FinComp included |

### 4. Changelog

Done (2026-08-18): `CHANGELOG.md` exists, hand-written back to 1.2, with `v1.2` to `v1.2.3` git
tags so tag-to-tag diffs work. Convention: write the entry when `owl:versionInfo` moves, tag when
the version is released.

| Open item | Detail |
| :--- | :--- |
| Generate the body from `development/design/` | decisions carry `gsndesign:positionKey`, `naturalLanguage`, `hasRationale` and `retirementReason`, but not which release they landed in: `gsndesign:inGraph` points at the current version, not the first. Needs a per-decision "first appeared in" stamp, which `prov_add.py` could write on creation |
| Shape | generated body, hand-written summary line per release, as `Design Documentation.xlsx` is already generated from the same graph |

### 6. Claim-driven instantiation from a domain ontology

Replaces `operationalisedBy` (§2b). An author writes a pattern claim and tags its placeholders with
domain classes. The domain ontology is the instantiation data, reached through a
`gsn:InstantiationDataReference`, so the goal stays internal and the boundary of §0 holds. A binding
query over the ontology then generates the contexts and solutions the claim needs, each with the
triples it expects as its artefact and a mechanism to verify them. Formal basis: the work of Denney and Pai on the instantiation of argument patterns.

#### 6a. Example

Example data: `ex:Alice` has role `ex:Teacher` and teaches `ex:Class5.2_2026`,
`ex:Bob` and `ex:Charlie` have role `ex:Pupil` and are in that class.

```turtle
:P-HW a gsn:Pattern ;
    gsnaug:hasParameter :p-teacher , :p-class , :p-pupil .
:p-teacher gsnaug:boundTo ex:Teacher .
:p-class   gsnaug:boundTo ex:Class .
:p-pupil   gsnaug:boundTo ex:Pupil .

:G-HW a gsn:Goal ; gsn:uninstantiated true ; gsn:instantiationOf :P-HW ;
    gsn:statement "{Teacher} reviewed the homework of every pupil in {Class}." ;
    gsn:inContextOf :C-HW ; gsn:supportedBy :Sn-HW .
:C-HW a gsn:Context ; gsn:uninstantiated true ;
    gsn:statement "{Teacher} teaches {Class}." .
:Sn-HW a gsn:Solution ; gsn:uninstantiated true ;
    gsn:statement "{Pupil} submitted homework that {Teacher} reviewed." .
:R-HW a gsn:Relationship ; rdf:subject :G-HW ; rdf:predicate gsn:supportedBy ;
    rdf:object :Sn-HW ; gsn:multiple true .          # one per pupil
:IDR-HW a gsn:InstantiationDataReference ; gsn:attachedTo :G-HW ;
    gsn:refersTo :school-ontology .                   # the §0 context-artefact row
```

The binding query (`?t ex:hasRole ex:Teacher ; ex:teaches ?c . ?p ex:in ?c ; ex:hasRole ex:Pupil`)
yields Alice / Class 5.2 / Bob and Alice / Class 5.2 / Charlie. Instantiation mints `C1` "Alice
teaches Class 5.2" and `Sn1`, `Sn2` for Bob and Charlie. Each generated artefact is the expected
triple pattern (`?hw a ex:Homework ; ex:submittedBy ex:Bob ; ex:reviewedBy ex:Alice`),
`generableWith` the CONSTRUCT that wrote it and `checkableWith` the ASK that tests it. If
`ex:Homework261015` carries no `ex:reviewedBy`, `Sn1` exists but is unchecked, which is the `RQ-AUG-manual_evidence` gap.

#### 6b. What is new

| Term | Kind | Reading |
| :--- | :--- | :--- |
| `gsnaug:Parameter` | class | a placeholder `{X}` in a pattern statement |
| `gsnaug:hasParameter` | obj | `gsn:Pattern` → `Parameter` |
| `gsnaug:boundTo` | obj | `Parameter` → the domain class it ranges over |
| binding query | mechanism | the SELECT that binds all parameters at once; stored as the mechanism of the IDR's artefact, no new term |

#### 6c. Already covered

| Need | Covered by |
| :--- | :--- |
| the ontology as instantiation data | `gsn:InstantiationDataReference` `gsn:refersTo` the ontological artefact |
| "every pupil" | `gsn:multiple` on the relationship; the cardinality is the binding count (`R_G1_2_Sn3` in `example_case.ttl` writes it) |
| generated expectations | artefact `generableWith` a CONSTRUCT over the domain graph |
| checking each | `checkableWith` a mechanism that a shape or an ASK `implements`; `RL-AUG-shape_mechanism_reads` reads the terms off the shape, so `RQ-AUG-term_impact` and `RQ-AUG-inspectable_mechanisms` need no `readsTerm` declarations |
| evidence still missing | a generated solution with no `checkedWith`, `RQ-AUG-manual_evidence` |
| completeness of the fan-out | the §0 domain coherence shape: solutions under `R-HW` must cover every binding |

#### 6d. To settle

| Question | Options |
| :--- | :--- |
| Where the parameter lives | on `gsn:Pattern` (above) or on each `uninstantiated` element, closer to the `{X}` in its statement |
| Minted or authored | mint the instances as `RL-GSN-support_relation_creation` mints relationships, or generate a file the author commits. Minting needs an identifier scheme that passes `RQ-GSN-duplicate_identifiers` |
| A binding appears or disappears | a new pupil joins the class: a new expected solution with no evidence. The reverse is a solution with no binding. Both are `RQ-AUG-term_impact` from the ontology side |
| Statement text | fill `{X}` with `rdfs:label` of the binding, or keep the pattern text and show the binding beside it |

### 7. Class disjointness

Not a `gsnaug` addition. A possible change to `gsn:` itself. It came up in 1.3.0, when twelve
SWRL rules moved from `swrlb:notEqual` to a `differentFrom` atom. OWL does not assume that two
names stand for two individuals. A `differentFrom` atom therefore holds only for individuals that
the case declares different.

The OOPS! evaluation is a second motivator. It reports pitfall P10 (missing disjointness) on the
ontology as a whole, and P10 stays in `development/dev_tools/testdata/oops_baseline.txt` until
this section is settled.

For now: a case declares its individuals different. In Protégé, Edit, then Make all
individuals different, adds one `owl:AllDifferent`. `reasoner_check.py` adds the same axiom to
every case graph. The SPARQL copies of the rules compare IRIs and need neither.

#### 7a. What disjoint classes would and would not do

| Effect | Detail |
| :--- | :--- |
| Proves distinctness across classes | if `gsn:Goal` and `gsn:Module` are disjoint, every goal differs from every module, with no declaration in the case |
| Does not prove distinctness within one class | two modules, two goals or two solutions stay possibly the same. Most of the twelve rules compare two individuals of one class, so `owl:AllDifferent` stays necessary (see 7b) |
| Turns a typing error into an inconsistency | an individual typed both `gsn:Goal` and `gsn:Solution` makes the case inconsistent, where today it passes |
| Turns a wrong domain inference into an inconsistency | before 1.3.0, the domain of `gsn:supportedBy` typed every module with a support link as a goal or a strategy, and no check noticed. With `gsn:Module` disjoint from both, the reasoner would have reported it |
| Risk | one wrong axiom makes every case that uses both classes inconsistent, and the reasoner then reports nothing else |

#### 7b. What the twelve rules compare

| Rule | Compared individuals | Same class? | Covered by disjointness? |
| :--- | :--- | :--- | :--- |
| `RL-GSN-cross_module_away_support`, `RL-GSN-cross_module_away_context` Cross-Module Away Support / Context | two modules | yes | no |
| `RL-GSN-duplicate_identifier_invalidation` Duplicate Identifier Invalidation | two elements in one module | any | only for a pair of different classes |
| `RL-GSN-contract_activation` Contract Activation | two modules | yes | no |
| `RL-GSN-substitution_invalidation` Substitution Invalidation | two modules | yes | no |
| `RL-GSN-module_support_propagation`, `RL-GSN-module_context_propagation`, `RL-GSN-cross_module_support` Module Support / Context Propagation, Cross-Module Support | two modules | yes | no |
| `RL-GSN-duplicate_acp_identifier_invalidation` Duplicate ACP Identifier Invalidation | two assurance claim points | any | only for a pair of different classes |
| `RL-GSN-solution_confidence_relation` Solution Confidence Relation | two solutions | yes | no |
| `RL-GSN-goal_confidence_relation` Goal Confidence Relation | two goals | yes | no |
| `RL-GSN-challenge_chain_invalidation` Challenge Chain Invalidation | two goals | yes | no |

#### 7c. Candidate disjoint classes

| Candidate | Why it looks disjoint | Why it might not be |
| :--- | :--- | :--- |
| `Goal`, `Strategy`, `Solution`, `Context`, `Assumption`, `Justification` | GSN draws each core element with its own symbol | `Solution` and `Context` are both subclasses of `gsn:ArtefactReference`, which is fine, but check that no rule or alignment types one individual as both |
| `Module` against the six core elements | a module is a container, not a node of the argument | a module is a `gsn:GSNElement`, and module-level `supportedBy` and `inContextOf` treat it like a node |
| `Relationship` against `GSNElement` | a link is not an element. Since 1.2.3, `gsn:Relationship` was kept out of `GSNElement` on purpose | none found yet |
| `Argument`, `Pattern`, `Catalogue` against each other and against the core elements | different kinds of containers | an argument pattern is a pattern of arguments, so check `gsn:Pattern` against `gsn:Argument` |
| Not `Defeater` against `Goal` or `Solution` | every defeater is a goal or a solution (`gsn:Defeater ⊑ Goal ⊔ Solution`, since 1.2.2) | |

#### 7d. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Which passage of the standard supports each pair | the design record needs a `prov:used` for each decision. GSN defines each element type separately, but whether it says that two types cannot apply to one thing still has to be found |
| Rule outputs | `RL-GSN-confidence_relation_creation`, the rules of the group `confidence_relations` and `RL-GSN-challenge_relation_creation` mint `gsn:Relationship` or `gsn:RelationshipWithConfidence` individuals, and `RL-GSN-challenge_chain_invalidation` mints a `gsn:Strategy`. Make sure that no rule types an individual into two disjoint classes |
| Alignments | `alignments/ontogsn-align-argo.ttl` already has `gsn:Strategy owl:disjointWith argo:actofinferring`. Check that new axioms do not clash with its equivalences and subclass axioms. The files for AIF, AMO and SACM (alignment 0.2.0) state SKOS mappings only, so a disjointness axiom cannot clash with them |
| Patterns and uninstantiated elements | a placeholder element in a pattern keeps its class, so disjointness applies to it too. Check the FinComp template and `example_case.ttl` |
| Form | `owl:AllDisjointClasses` for the six core elements, or pairwise `owl:disjointWith`. The first is shorter, and both are OWL 2 DL |
| Does it replace the `owl:AllDifferent` step? | no, see 7b. It only removes the need for that step between individuals of different classes |

### 9. Release automation

Not an ontology change. Tooling for the repository, deferred so that the paper comes first.
The 1.3.0 release took many manual steps: the same version in about eight files, rebuilds,
baselines, the tag, the Zenodo upload, the w3id check and the push to the personal repository.
A script can do most of them. A person keeps the decisions only.

#### 9a. Pieces

| # | Piece | What it does | Manual work it removes |
| :--- | :--- | :--- | :--- |
| 1 | Done in #13: `release_check.py`, added to `check_all.py` | Makes sure that every version field agrees: `owl:versionInfo`, `owl:versionIRI` and `terms:modified` in `ontogsn-main.ttl`, the six shape files, `gsnaug:augmentedOntoGSNVersion`, `CITATION.cff`, the CHANGELOG component table, the release nodes in the design record, and the rule counts in the READMEs. Runs in the pre-commit hook and in CI | searching for missed version strings and wrong counts |
| 2 | Partly done: `release.py prepare --date <day>`. Open: `release.py bump <component> <version>` | `prepare` writes the release date and the checksums of the release nodes, regenerates the derived files and the reports, and runs every check. Open: write a new version into every field from row 1, rename `## Unreleased` in `CHANGELOG.md`, write a new release node, and end on a `release/<version>` branch | the dates and the checksums are done. The version fields are still manual edits |
| 3 | `.zenodo.json` | Keeps the Zenodo metadata in the repository: description, licenses (CC BY 4.0 and Apache 2.0), creators, related identifiers. Row 1 makes sure that its version agrees with `CITATION.cff` | typing the metadata again for each version |
| 4 | Partly done: `release.py publish --push`, on the machine of the maintainer. Open: the GitHub release and the Zenodo draft | `publish` creates the tags of the release on `main` of `origin`. Open: a GitHub release with the notes from the CHANGELOG section, and a draft of a new version of Zenodo record 17808330 with the release archive and `.zenodo.json`. A person publishes the draft | the tags are done. The release, the Zenodo upload and the archive md5 comparison are still manual |
| 5 | Done: `release_check.py --online` and `link_check.py --online` | The first asks w3id.org for the version IRIs and for the IRIs of the alignment files. The second asks each link of the website for an answer. The reports workflow runs each week and proposes a report again when an IRI that it depends on starts to answer | checking w3id and the links by hand |
| 6 | Done in another way: `release.py publish --push` | It pushes `main` and the tags to the personal repository with the git login of the maintainer, so no token is stored. A scheduled sync workflow in the personal repository stays an option | pushing to the personal repository after each release |
| 7 | Optional: Drools job in CI | Runs the 60 rules with SWRLAPI on the rule fixture, after an `owl:AllDifferent` step, and compares the result with a stored baseline | the Protégé rule test |
| 8 | Done: the table "The steps of a release" in `development/README.md` | It lists each step, who does it, and its check. The section "Branches" gives the rule for the branches | remembering the order |

#### 9b. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Zenodo route | a Zenodo token as a secret in fortiss/OntoGSN, used by the REST API to add a version to concept 17808330 (recommended). A token belongs to one account, so a maintainer must replace it after a handover. The Zenodo GitHub integration needs no token, but it is not known whether it can continue an existing concept DOI. If it cannot, it starts a new one |
| Personal sync token | the default `GITHUB_TOKEN` cannot push commits that change `.github/workflows/`. Row 6 needs a token with the `workflow` scope from the personal account, stored in the personal repository, so it keeps working after a handover |
| Order | the parts of rows 2, 4, 5, 6 and 8 that need no token are done since 2026-12-08. Next: the version fields of row 2 and row 3. The Zenodo part of row 4 and row 7 after the token decisions |
| Release node in the design record | `gsndesign:inGraph` points every statement at the current release node. Make sure that `release.py` reuses the `prov_*` tools for this, and does not write the design data itself |
| `owl:priorVersion` | `ontogsn-main.ttl` names the previous version, written by hand. `release.py` can write it from the previous tag. Since 2026-11-17, w3id sends a version IRI to the git tag of that version by a pattern, so a release needs no new w3id rule |

### 10. Graffoo diagrams: items left after the 2026-11-05 update

`development/dev_tools/graffoo_check.py` compares every page of `Graffoo Diagram.drawio` with the file it draws, and `check_all.py` runs it as a non-gating check. Two items are left.

| Item | Where | What to do | When |
| :--- | :--- | :--- | :--- |
| Provenance page is hard to read | Labels overlap at the left of `gsndesign:DesignDecision`, under `gsndesign:StatementRecord` and under the second `prov:Entity`. These overlaps were there before the update | Lay the page out again, as was done for the Augmented page | after the current milestone. The paper does not use this figure |
| Provenance page lacks the new terms | The page does not show the terms that are new in design records 1.4.0 and 2.0.0. `graffoo_check.py` accepts this in `ACCEPTED` | Draw the terms when the page is laid out again, then delete the entries of `ACCEPTED` | with the row above |

### 11. Checks beyond the evidence

Came up in augmentation 0.4.0, with `gsnaug:decides`. A mechanism checks evidence: whether it
matches what the solution claims (`gsn:true`) and whether it is appropriate for the claim
(`gsn:valid`). Two things are left out on purpose.

| Item | What it is | Why it waits | Possible form |
| :--- | :--- | :--- | :--- |
| Check the argument itself | A mechanism that checks a relationship or a GSN element, for example an LLM that judges whether a support link makes sense | `checkableWith` applies only to an artefact or a part of one. Widening it means deciding which elements and relationships a mechanism can check, and what each report sets | widen the domain of `checkableWith` to `gsn:Relationship` first, then to elements. A7 would set `gsn:valid` on the relationship |
| A report that names its solution | One artefact backs two solutions with different claims, for example a test log behind "the tests pass" and "coverage is above 80%". One report over the artefact sets both | Today a case avoids it with one artefact, or one artefact part, per claim. Since augmentation 0.5.0, a solution can also name the parts it relies on with `gsn:refersTo`, and only reports over those parts count for it. That covers two claims over two parts of one artefact, but not two claims over the same part | the report also names the solution with `prov:used`. A6 and A7 prefer that report for that solution, and fall back to the artefact |

#### 11a. To settle

| Question | Detail |
| :--- | :--- |
| Which elements a mechanism can check | a goal gets its status from its support, so a direct check of a goal would set a claim without evidence. `operationalisedBy` was retired for the same reason |
| What a check of a relationship sets | `gsn:valid` on the relationship only, or also something that the core rules carry up |
| Fallback order | if a report names the solution and another report covers only the artefact, which one counts when they disagree |

### 14. Stale evidence by content, not by age

Recorded on 2026-11-12, from a review of the repository.

`RQ-GSN-stale_evidence`, `ontology/queries/RQ-GSN-stale_evidence.rq`, calls an artefact stale when its
`terms:created` date is before a cutoff. The cutoff is a parameter, in the `VALUES` block on
line 9. So the query answers "which evidence is old", not "which evidence changed after the
claim was made". An old artefact can still be current, and a new one can already differ from
what the solution cites.

| Item | Detail |
| :--- | :--- |
| What is missing | a stored fingerprint of the content of an artefact, for example a SHA-256 hash, and the fingerprint that a report saw when it checked the artefact |
| Where | the augmentation, not the core. The core dates nothing and stores no content. A report already has `prov:generatedAtTime` and names its artefact |
| Possible form | a data property on `gsn:Artefact` for the current hash, and one on the report for the hash that it checked. A query then lists each solution whose newest report saw another hash than the artefact has now |
| Reuse before minting | check for an existing term first, for example a checksum term from SPDX or `schema:sha256`. The design record already has `gsndesign:statementChecksum`, but that is for the record, not for a case |
| Who writes the hash | the mechanism that generates or checks the artefact. Without a producer, the property stays empty, which is the same gap as flaw 1 of this file |

#### 14a. To settle

| Question | Detail |
| :--- | :--- |
| Does `RQ-GSN-stale_evidence` stay? | yes. Age is still a valid question, for example for a yearly review. The new query is a second one |
| An artefact without content | a person, a meeting or a physical test rig has no hash. The query must skip these, or report them as "not comparable" |
| Version | a new property is a minor release of the augmentation |

### 15. When a challenge counts, and when a doubt ends

Not a `gsnaug` addition. A possible change of the core rule `RL-GSN-challenge_doubt` in the Dialectic Extension.
Noted on 2026-11-17 by the RSC audit hub, after it compared its builder rule `RL-RSC-link_doubt` with `RL-GSN-challenge_doubt`, `RL-GSN-support_doubt_propagation` and
`RL-GSN-context_doubt_propagation` (then in `docs/UPSTREAM.md` of the hub, which the hub deleted in `d99bb5e`). Not needed for the release 1.3.1 or for
the paper.

`RL-GSN-support_doubt_propagation` and `RL-GSN-context_doubt_propagation` carry the doubt of a link to its subject, as the hub does. The hub and the core differ
only in the step before that: when a challenge puts its target in doubt, and when that doubt ends.
The difference holds for every challenged element, not only for a link.

#### 15a. What differs

| Question | `RL-GSN-challenge_doubt` in the core | The builder of the hub |
| :--- | :--- | :--- |
| Which challenger counts | a `gsn:Goal` only | a goal, and also a solution that challenges something |
| The truth value of the challenger | only `gsn:true true` counts | a defeater counts unless it is judged false. So one that nobody judged yet counts |
| A challenger that is `gsn:uninstantiated` | counts, if it is true | does not count |
| A challenger that was answered | the doubt stays. No rule clears it | a satisfied claim that challenges the challenger, or its evidence, clears it. The doubt of the target goes |

#### 15b. What the hub measured

The audit process of the hub selects `RL-GSN-challenge_doubt`. In an early evaluation of the audit, the graphs at the end of a play
differ between the SPARQL version and the SWRL version in one kind of line that comes from this
(`docs/FINDINGS.md` of the hub, "The SWRL version of a play"): elements that keep `gsn:inDoubt true` under SPARQL only.
A generated world has one such element per issue. Under SWRL, the runner derives again from the
asserted triples after each box, so a doubt whose premise is gone leaves the graph. The SPARQL form
of `RL-GSN-challenge_doubt` only writes `true`.

#### 15c. To settle before implementing

| Question | Detail |
| :--- | :--- |
| An unjudged challenger | does a challenge cast doubt before anyone judged the challenger? The standard decides. If yes, `RL-GSN-challenge_doubt` loses its `gsn:true true` test, or a second rule covers the unjudged case |
| A solution as challenger | `RL-GSN-challenge_defeat` lets a valid solution defeat its target. Is there a case where a solution only casts doubt? |
| Clearing in SWRL | SWRL only adds, so a rule cannot remove `gsn:inDoubt true`. A reasoner that derives again from the asserted triples clears it without a rule. A store with the SPARQL forms needs a clearing update, or `WQ-GSN-delete_materialised_inferences.rq` before each run |
| Clearing in SPARQL | a form of `RL-GSN-challenge_doubt` that also deletes `gsn:inDoubt true` when no true goal challenges the element. It must not delete a doubt that a person stated, so it needs a way to tell a stated doubt from a derived one |
| `RL-GSN-support_doubt_propagation` and `RL-GSN-context_doubt_propagation` | they read the doubt of the relationship, so they follow whatever `RL-GSN-challenge_doubt` decides. A cleared doubt on the link must also clear the doubt on its subject |
| Version | breaking for reasoners: it changes what a reasoner infers from a challenge. `RL-GSN-challenge_doubt` is one of the 18 rules that the RSC audit selects, so its evaluation 2 must run again after the change |

### 17. A shape for the identifier of a relationship with confidence

Not a `gsnaug` addition. A possible new SHACL shape of the core. Noted on 2026-11-14 by the
RSC audit hub (then in `docs/UPSTREAM.md` of the hub, which the hub deleted in `d99bb5e`). Nothing is built. Not needed
for the release 1.3.1 or for the paper.

The SPARQL forms of the 9 rules that make a node (`RL-GSN-support_relation_creation`, `RL-GSN-context_relation_creation`, `RL-GSN-confidence_relation_creation`, the rules of the group `confidence_relations`, `RL-GSN-challenge_relation_creation` and `RL-GSN-challenge_chain_invalidation`) read the
`schema:identifier` of the elements, because they make the name of the new node from it. Since
1.3.1, the guard of the rules of the group `confidence_relations` reads the `schema:identifier` of the relationship. An element or a
relationship without one does not match, and no rule and no shape reports it. The rule is then
silent.

#### 17a. The proposal

| Item | Detail |
| :--- | :--- |
| The shape | one `schema:identifier` on each `gsn:RelationshipWithConfidence`, and on each `gsn:Relationship` that a person stated |
| What it reports | a relationship that the rules of the group `confidence_relations` cannot read, before a run |
| Severity | a warning. A violation breaks every case that has a stated relationship without an identifier |

#### 17b. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Stated or derived | the SWRL forms write no identifier on the node that they make, and the SPARQL forms write one. So the shape as stated also reports every node that a SWRL rule made. The shape needs a way to tell a stated relationship from a derived one |
| The guard depends on the gap | the guard of the rules of the group `confidence_relations` works because a derived node has no identifier. If the SWRL forms start to write one, the loop comes back. So the mark for "derived" cannot be the identifier |
| A possible mark | `prov:wasGeneratedBy` or a class for a derived relationship, written by both forms. That is a change of 9 rules |
| The elements | the SPARQL forms also need the identifier of the elements. `gsnsh` may already ask for it on each element. Check before a second shape is written |
| The name of a derived node | the head of the SWRL forms also writes no `rdf:predicate`. `swrlx:makeOWLThing` gives the node another IRI in each engine: GraphDB makes a blank node, and Drools gives a new IRI in each pass, so each pass adds a copy. Openllet, HermiT and owlready2 do not run the built-in. The SPARQL forms give the node a fixed IRI. A mark for "derived" does not solve this (see also §19) |
| Version | a new shape is a minor release of the shapes. As a warning it is not breaking for a case |

### 18. Three proposals from the rule study of the RSC audit hub

Not `gsnaug` additions. Possible changes of the core. They come from the study of what SWRL
can state of each rule (2026-11-16, then in `docs/PLAN-rules.md` of the hub, which the hub deleted
on 2026-11-20. Commit `3e9233f` of the hub holds its full text). The list of the rules is in
`process/README.md` of the hub, "What SWRL can state of each rule". The hub never wrote them
into a proposal. Noted here on 2026-11-17, and the third row on 2026-11-20. One more proposal, a
second rule of `RL-GSN-goal_top_flag`, is in 1.4.0 as `RL-GSN-goal_top_flag_challenge`. A fourth
proposal of the same study is §22.

| Item | Detail |
| :--- | :--- |
| `RL-GSN-context_consistency`, a missing guard | `RL-GSN-context_consistency` says: goal G1 with context C1 is supported by an away goal G2 with context C2, so C1 is consistent with C2. The SPARQL form skips the case C1 = C2, and the SWRL form does not. So the SWRL form states that a context is consistent with itself. The proposal: add `differentFrom(?C1, ?C2)` to the SWRL rule. The hub never ran this form on a reasoner, so it waits for a test. GraphDB compares terms. The other engines need the individuals declared different (`unique_names` in the reasoner package of the hub) |
| A functional `gsn:true` or `gsn:valid` | the ontology declares no functional property. With a functional `gsn:true`, an element with `true` and `false` makes the case inconsistent, and a reasoner reports it. Today both values stay side by side under SWRL. `gsn:valid` is the only other flag with rules for both values: `RL-AUG-conforming_report_validates_solution` and `RL-AUG-conforming_part_report_validates_solution` write `true`, and 25 rules write `false`. The hub planned a test on its five engines and never ran it. See §7 for the disjoint classes, which the same study names |
| The closure rules and `RL-GSN-module_membership` on a rule engine | the SWRL forms of `RL-GSN-support_closure`, `RL-GSN-module_context_closure` and `RL-GSN-challenge_closure` write one step, and the ontology declares the property transitive. The SWRL form of `RL-GSN-module_membership` needs the subclasses of `gsn:GSNElement`. An OWL reasoner does the rest. A rule engine that reads only the rules (GraphDB, or the SWRLAPI without its OWL 2 RL rules) does not. The proposal: one more SWRL rule per property, `p(?a, ?b) ^ p(?b, ?c) -> p(?a, ?c)`. For `RL-GSN-module_membership`, the case states the type `gsn:GSNElement` on each element. Not tested |

#### 18a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| `RL-GSN-context_consistency` and the individuals | a `differentFrom` atom holds only for individuals that the case declares different (§7). `RL-GSN-context_consistency` then joins the 12 rules with a DifferentIndividualsAtom, which cost the SWRLAPI its heap over 1000 matches in the evaluation of the hub |
| A functional data property and SWRL | the SWRL forms of `RL-GSN-solution_propagation_true` and `RL-GSN-solution_propagation_false` can both fire for one goal. With a functional `gsn:true`, that goal makes the whole case inconsistent, and a reasoner then answers nothing useful. The shapes already report a goal with two values |
| How an engine reports a functional property | Openllet and HermiT report an inconsistent ontology and infer nothing more. owlready2 keeps one value of a functional property in Python, so it can lose the second value before Pellet sees it. The SWRLAPI and GraphDB reason in OWL 2 RL or with rules only. For GraphDB, a consistency rule in the rule file can report the two values. None of this is tested |
| Version | the first two change what a reasoner infers, so both are breaking for reasoners, and both are minor by the protocol. The extra closure rules change what a rule engine infers, and nothing for an OWL reasoner |

### 19. The order of the rules changes their result

Found on 2026-11-18, when the rule files got their IDs as names. The runners applied the
rules in the order of their file names, so the new names changed the order, and the order changed
the result. The rules are not confluent: their fixpoint depends on the order in which they run.

| Item | Detail |
| :--- | :--- |
| The pair | `RL-GSN-support_relation_creation` makes a `gsn:Relationship` node for a `supportedBy` link, unless a node with the same subject, predicate and object exists. `RL-GSN-strategy_confidence_relation` makes a `gsn:RelationshipWithConfidence` node for the link from a strategy to a goal, unless a node of that class exists |
| The effect | When `RL-GSN-support_relation_creation` runs first, the link from a strategy to a goal gets two nodes. When `RL-GSN-strategy_confidence_relation` runs first, it gets one, because its node blocks the other rule |
| The fix in 1.3.1 | The column `order` of each registry keeps the order of the old file names, and `registry.rules_in_order()` gives it to `run_rules.py` and `augmentation_check.py`. The hub's runner reads the same column. The results are those of before |
| What stays open | A reasoner applies the SWRL rules in its own order. So a case can get one node or two, by reasoner. The evaluation of the reasoners runs each rule alone, so it does not show this |

#### 19a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| One node or two | Should the link from a strategy to a goal have a plain relationship and a relationship with confidence, or only the second? The answer decides the test of `RL-GSN-support_relation_creation` |
| Other pairs | A test that runs the rules in a few random orders over `example_case.ttl` and compares the fixpoints would find other pairs |
| Version | a change of what a rule derives is breaking for reasoners |

### 22. OWL axioms with closures for the closed-world rules

A design on paper. One change of the core and two of `gsnaug`. It comes from the same rule
study as §18 (commit `3e9233f` of the hub, `docs/PLAN-rules.md`, variant V2). Noted here on
2026-11-20. Nothing ran: the hub chose a guard in its runner and never tested the axioms.

Three rules set a value only if nothing beside it fails. SWRL cannot say "all of". An OWL class
with `only` can, when the case closes the property: a closure is an axiom that lists every value
of one property on one element, `X rdf:type (p only {Y1, ..., Yn})`. A closure with no value is
`p only owl:Nothing`.

| Rule | New class | What the case must state | The rule after the change |
| :--- | :--- | :--- | :--- |
| `RL-GSN-solution_propagation_true` | `AllTrueGoal` | one closure of `supportedBy` per goal, replaced when a solution is added or removed | `AllTrueGoal(?G) -> true(?G, true)`. Or no rule: `AllTrueGoal SubClassOf (gsn:true value true)` |
| `RL-AUG-conforming_report_confirms_solution` | `ConfirmedSolution`, with the helper `CleanTarget` | a closure of `currentReport` on each artefact and part. A closure of `refersTo` and one of the counted parts on each solution | `ConfirmedSolution(?S) -> true(?S, true)` |
| `RL-AUG-conforming_part_report_confirms_solution` | `ConfirmedByPart`, with the helper `CleanTarget` | the same | `ConfirmedByPart(?S) -> true(?S, true)` |

Every class name is a working name. `countedPart` is a working name too, for a link from a
solution to each part that counts for it. It was never built: since Augmentation 0.5.0 a solution
names its parts with `gsn:refersTo`, so the two `gsnaug` axioms need a second look.

```
AllTrueGoal ≡ Goal
  and (supportedBy some Solution)
  and (supportedBy only ((not Solution) or (gsn:true value true)))

CleanTarget ≡ currentReport only (
      (conforms value true)
   or not (wasGeneratedBy some (decides value "truth")))

ConfirmedSolution ≡ Solution
  and (refersTo some (Artefact and (currentReport some (
        (conforms value true)
    and (wasGeneratedBy some (decides value "truth"))))))
  and (refersTo only CleanTarget)
  and (countedPart only CleanTarget)

ConfirmedByPart ≡ Solution
  and (countedPart some (currentReport some (
        (conforms value true)
    and (wasGeneratedBy some (decides value "truth")))))
  and (refersTo only CleanTarget)
  and (countedPart only CleanTarget)
```

#### 22a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Disjoint classes | `AllTrueGoal` needs `Goal`, `Strategy` and `Solution` declared disjoint (§7) |
| Which reasoner | only an OWL 2 DL reasoner classifies with `only` and nominals. The SWRLAPI reasons in OWL 2 RL, and GraphDB runs rules only. Openllet is expected to work. owlready2 returns only the most specific classes, so it is not known whether it returns `AllTrueGoal`. HermiT does not apply `RL-GSN-solution_propagation_true` as a rule, because body and head hold the same data property with the same constant. The form without a rule avoids that |
| A missing closure | it gives no error and no value. Who writes and replaces the closures in a case that is edited by hand? |
| The guard "not defeated" | the SPARQL form of `RL-GSN-solution_propagation_true` skips a defeated goal (since 1.3.1). In OWL that needs an asserted `gsn:defeated false` on every other goal, because a missing value is not a false value. Leave the guard to the SPARQL form, or to the shape `DefeatedElementIsNotTrueShape` |
| The guard "no false assumption" | it needs a closure of `inContextOf` and a decided value on each assumption |
| The tests that the hub planned | a goal with two solutions: both true, one false, one without a value, and a third solution without a new closure. The same goal with the axiom alone, and with the axiom and the rule. The time of a pass over 3,841 and 93,408 triples: no evaluation measured an axiom with nominals and `only` |
| Version | a new class and a changed rule change what a reasoner infers, so this is breaking for reasoners |

### 23. Two points from the work-item keys of the RSC audit hub

Noted on 2026-11-20. On 2026-11-18 the hub replaced its own keys of a work item (`ap:audit`,
`ap:cycle` and others) with OntoGSN data: `gsn:instantiationOf`, and an instantiation data
reference per key (`process/README.md` of the hub, "The id and the IRI of a copy"). Two points of
that work stay open for the ontology. Nothing is built.

| Item | Detail |
| :--- | :--- |
| Two cycles of one audit | the core has no term that tells the copies of one cycle from the copies of the next. The hub needs none: a run is one cycle and has its own graph, and the IRIs of its nodes hold the cycle. With the Augmentation, the case is `gsnaug:coveredIn` its `gsnaug:AuditCycle`. A case that holds two cycles in one graph, with OntoGSN alone, cannot say which copy belongs to which cycle |
| The builder's terms without an upstream term | the builder of the hub writes its own `hub:` terms. Most have an upstream fit, and the backlog of the hub names it. These have none. For the record of a run of a mechanism: `hub:rows`, `hub:outcomeTrue`, `hub:outcomeFalse`, `hub:connected`. For what a viewer shows of an artefact: `hub:snippet`, `hub:snippetTable`, `hub:items`, `hub:position`, `hub:cleared`. The builder is in the Workbench now. The Workbench keeps them as exceptions, or proposes terms here. Its task list holds the rows |

#### 23a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Is the cycle a concern of the core? | an audit cycle is a term of the Augmentation. For the core, one instantiation argument per cycle can be enough: each copy is then in the argument of its cycle |
| Are the viewer terms a concern of the ontology at all? | what a page shows of an artefact is presentation. The record of a run of a mechanism is closer to the Augmentation, which already has the report of a check |

### 24. The OWL 2 DL profile

After the paper. Noted on 2026-12-01, from the work on the paper. OWL 2 DL is
not a goal of the paper, which states the exception. `development/dev_tools/profile_check.py` reports
the violations and compares them with a baseline.

| Graph | Violations | Cause |
| :--- | :--- | :--- |
| OntoGSN-Main 1.4.0 | 63 | The RDF reification terms as OWL entities: `rdf:subject` (31), `rdf:object` (29), `rdf:Statement` (2), `rdf:predicate` (1). They are in 4 declarations, 4 subclass axioms and 25 of the 61 rules |
| Augmentation 0.8.0 with OntoGSN-Main | 94 | The 63 of OntoGSN-Main, and 31 terms of PROV-O, which the check does not load. None is the Augmentation's own, since 0.8.0 declares `sh:conforms` |

Pellet, Openllet, HermiT and Drools accept the ontology, so the consistency results stand. What is
lost is the formal guarantee of the profile.

| Item | Detail | When |
| :--- | :--- | :--- |
| The reification terms of OntoGSN-Main | Option A keeps them and states the exception. Option B gives `gsn:Relationship` terms of its own, for example `gsn:source` and `gsn:target`, drops the superclass `rdf:Statement`, and states the link to RDF reification in the alignment file or in an annotation. Option B changes 4 subclass axioms, 25 rules with their SPARQL twins, the shapes, the queries, the hub and the supplement of the paper. OntoGSN-Main is then in OWL 2 DL | A major version, next to class disjointness (section 7). Look at RDF 1.2 and its `rdf:reifies` first, so that the terms change only one time |
| The declaration of `rdf:predicate` | No axiom and no rule uses it. To remove it is one line, and 63 becomes 62. It needs a release of OntoGSN-Main | After the paper, by the decision of the maintainer of 2026-12-01. A small release, or together with option B |
| The Augmentation with PROV-O loaded | The 31 violations go, and 14 punning violations come. 13 are inside PROV-O, which declares `prov:wasRevisionOf` as an object property and as an annotation property. 1 is `gsnaug:replaces rdfs:subPropertyOf prov:wasRevisionOf`. This is from one run outside the script | Not planned. PROV-O is outside our control. The one axiom of the Augmentation can go with a major version |

#### 24a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Does a reviewer ask for OWL 2 DL as a condition? | Then option B becomes paper work, with new evaluation runs |
| Does option B keep a link to RDF reification? | A tool that reads `rdf:subject` and `rdf:object` finds nothing after the change. An annotation or the alignment file can state the link |
| Does the profile check load PROV-O? | With PROV-O, the baseline holds the 13 violations of PROV-O in place of the 31 undeclared terms |

### 25. A copy of the AIF ontology

Waits for a permission. Noted on 2026-12-01. The alignment with AIF maps 10 terms of `AIF.owl`.
The file states no license, so this repository holds no copy of it. A real copy needs the permission
of ARG-tech, the group at the University of Dundee that publishes the file at arg-tech.org.

For now: `python development/dev_tools/align_check.py --online` downloads the file, compares it
with the checksum in `ontogsn-align-design.ttl` (`gsndesign:align-aif-owl-1.0`), and looks up the 10
terms. `check_all.py` runs the check without `--online`, so CI counts the terms of AIF and does not
look them up. ARGO and AMO are vendored in `alignments/vendor/`.

| Step | Detail |
| :--- | :--- |
| Ask ARG-tech | ask for the license of `AIF.owl`, version 1.0, or for the permission to keep an unchanged copy with a reference to the source |
| With a permission | copy the file to `alignments/vendor/`, as for AMO in commit `904fc5e`. Set `gsndesign:path` of `gsndesign:align-aif-owl-1.0`, set the `source` of AIF in `MODELS` of `align_check.py`, and change the row of AIF in the table of sources in `alignments/README.md` |
| A point for the reader | `AIF.owl` is in the OWL/XML syntax, which rdflib does not read. `align_check.py` reads its declarations from the XML, and it must do the same for a vendored copy |

### 26. A Technology Readiness Level on the website

Not for the paper. Noted on 2026-12-02. A co-author of the paper suggested a paragraph on the
Technology Readiness Level (TRL) of OntoGSN. A TRL is not usual in a
paper of the Journal of Web Semantics, and a level that the authors assign to their own work
invites questions. The website can state it at some point.

| Step | Detail |
| :--- | :--- |
| Select the scale | the TRL scale of the EU, from 1 to 9, or another scale that the readers of the website know |
| Assess each part | OntoGSN-Main, OntoGSN-Augmentation, the alignments and the Workbench can have different levels |
| Give the evidence | the checks and the evaluations of the paper, and the use of an adapted Workbench in the projects |
| Publish | one short section of the website, with the date of the assessment |

### 27. Simple English for the texts with no Claudism

Came up on 2026-12-07, with the check of the ontology texts for Claudisms (commit `fd7a91a`). That check proposed a new wording only for a text with a Claudism. 308
other texts of the 14 Turtle files break a mechanical rule of simple English and have no
proposal. The maintainer decided on 2026-12-07 that they wait.

| File | Texts | Usual hit |
| :--- | :--- | :--- |
| `ontogsn-design-data.ttl` | 209 | a modal verb ("should", "may") in a decision sentence that repeats the standard, or a sentence over 25 words in a rationale |
| `ontogsn-augmentation-design.ttl` | 47 | a sentence over 25 words |
| `ontogsn-design-coverage.ttl` | 30 | "could" in a `skos:editorialNote`, for example "It could be a requirement." |
| `ontogsn-design-inventory.ttl` | 8 | "should" in the requirements R1 to R7, which come from `requirements.csv` |
| `ontogsn-align-design.ttl`, `ontogsn-design.ttl`, `ontogsn-augmentation.ttl`, `ontogsn-main.ttl` | 14 | a sentence over 25 words |

The numbers are from the lint of the simple-english plugin: 162 texts have a long sentence, 155
have a modal verb, 5 have a present perfect, and 1 has "e.g.". A text can have more than one hit.

#### 27a. To settle before the pass

| Question | Detail |
| :--- | :--- |
| The modal verbs of the standard | A decision sentence such as "A context should carry a statement" keeps the modal verb of the standard, and for a shape the verb states the severity. Simple English replaces "should" with "must" or deletes it, which changes the meaning here. Decide if these sentences are in the pass |
| The texts of 2025 | 298 texts are from before 2026-08-05. The maintainer decided on 2026-12-07 that they do not change. The pass leaves them out |
| The source of each text | The requirements are in `requirements.csv`, and a decision sentence of a shape repeats `sh:message`. Change a text in its source |

### 28. Open work on the alignments, and three checks from the lessons

Noted on 2026-12-08. The maintainer decided on that day that none of this is in the release 2026.12.0. Alignment 0.2.0 stays as it is.

| Item | Detail | Where |
| :--- | :--- | :--- |
| The derivation rules of the ARGO alignment | Nine rules fill the bridge classes. They are specified and not implemented (`dd-0027`). Without them the alignment is a TBox only. Four questions are open: where the rules are and in which formalism, the `argo:supposition` rule next to Context Inheritance, a step with no premises (`dd-0019`), and a fixture for the alignment | `alignments/README.md`, section "The derivation rules" |
| SHACL shapes for the ARGO alignment | Not written | `alignments/README.md`, section "What is absent" |
| The AIF dialogue nodes | L-node, TA-node and YA-node have no definition in `AIF.owl` or in the specification of 2011, so `gsnaug:Issue` and `gsnaug:Response` have no mapping (`dd-0075`). Read Reed et al., "AIF+: Dialogue in the Argument Interchange Format", COMMA 2008, then take `dd-0075` again. arg-tech.org answered 503 on 2026-12-01. | `alignments/ontogsn-align-aif.ttl` |
| Lesson 1: each SWRL rule in a real engine | A check in `check_all.py` and in CI that each rule derives its head from one minimal input case. The RSC audit hub has such a check in `tools/reasoners/` | `development/README.md`, section "Lessons" |
| Lesson 2: the two forms of a rule against each other | On each change, run the SWRL form and the SPARQL form on the same input and compare the output | the same section |
| Lesson 11: each permanent IRI answers | `release_check.py --online` makes sure that each IRI with a rule at w3id.org answers. It can pass only after the w3id pull request is merged | the same section, and section 9 of this file |

#### 28a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Version | The derivation rules, the shapes and a mapping for the dialogue nodes each move the version of the Alignment |
| Which engine runs the check of lesson 1 | CI has no Drools and no GraphDB. The reasoner check uses Pellet, which has no `swrlx:makeOWLThing` |

### 29. The view that names the contract of a module

`std-0305` (1:4.3.6) says that a goal structure with an unspecified contract refers to the higher-level view, for example the architecture view, which names the contract details. The decision `dd-0573` represents nothing for it, with the rationale `why-0292`: this release has no term for such a view. A later release represents the statement. Retire `dd-0573` then.

| Item | Detail |
| :--- | :--- |
| The change | A link from a module with an unspecified contract to the view that names the contract |
| The record | One decision that cites `src-0186` |
| Version | The next version of OntoGSN-Main. A new term is a minor release by the protocol |

### 30. What an audit read of an artefact, and the period that it audits

Noted on 2026-12-13 by the RSC audit hub. The change impact analysis of the hub must tell a change after an audit from the state that the audit read. The Augmentation has no term for that, so the hub states four data properties in a namespace of its own (`process/impact/cia/audit-reading.ttl` of the hub). They are candidates for the Augmentation. Nothing is built here.

| Property of the hub | Domain and range | Reading |
| :--- | :--- | :--- |
| `dom:auditedFrom` | `gsnaug:AuditCycle` → `xsd:dateTime` | the start of the period that the audit cycle audits. The cycle itself runs from `prov:startedAtTime` to `prov:endedAtTime` |
| `dom:auditedUntil` | `gsnaug:AuditCycle` → `xsd:dateTime` | the end of that period |
| `dom:sourceRevision` | `gsn:Artefact` → `xsd:integer` | the revision or the version of the item that the artefact was derived from, as the audit read it |
| `dom:sourceChecksum` | `gsn:Artefact` → `xsd:string` | the checksum of the text that the artefact was derived from, as the audit read it |

#### 30a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| One term with section 14 | section 14 searches for a fingerprint of the content of an artefact. `dom:sourceChecksum` is the fingerprint of the source of the artefact. Decide on both together, and reuse an existing checksum term first |
| The audited period | check `prov:` and `time:` for a term before a new one. The period is not the time of the cycle |
| Version | a new property is a minor release of the Augmentation |

### 31. A form of a rule that starts from the changed triples

Noted on 2026-12-13 by the RSC audit hub. A runner applies every selected rule over the whole graph, in rounds until a round changes nothing. So the time of a change impact analysis follows the size of the graph, and not the number of changes. In an analysis of the hub, only a few of the 82 rules derive a triple (`docs/FINDINGS.md` of the hub, "The change impact analysis"). Nothing is built.

| Item | Detail |
| :--- | :--- |
| The idea | a second SPARQL form of each rule, which matches one body atom against the changed triples only, and the other atoms against the whole graph |
| Where | the SPARQL forms and the tools. The SWRL forms do not change: a reasoner decides itself what it derives again |
| Who writes the form | a generator, and not a person. Row 1 of the part "Speed of development" plans a generator of the SPARQL form, which can write this form too |
| What it waits for | a runner that records the changed triples of a write. Not tested |

### 32. OntoGSN subsumes the GSN models of other tools

Noted on 2026-12-15, after the review of the related work for the paper. The aim of the maintainer: OntoGSN subsumes the GSN model of each other tool. Each term of another model maps to a term of OntoGSN with the same meaning, so a case of that tool converts into OntoGSN with no loss. The reverse conversion loses terms, so no other model can replace OntoGSN. The review found no tool that scores higher than OntoGSN on the representation of GSN, the typed referents, the open formats, the derived status, the review data and the provenance. A score is coarse, so it does not prove subsumption. A mapping of each model proves it. The terms of the standard go into OntoGSN-Main, and the other terms into the Augmentation, each one with its tool as a source in the design record. A pilot of step 1 exists in the repository `ontogsn_relwork`: the models of ARCADE, RACK, RITE and Open-DSC, each at a named commit, with a term list. No other step is built.

| Step | Detail |
| :--- | :--- |
| 1. The models | the public models of the tools. OWL: ARCADE (with SAO), Open-DSC. SADL: RACK, which commits no OWL, and RITE, which also holds the OWL that SADL generates. EMF: OpenCert of AMASS, ACCESS / ACME, CertWare (GSN, ARM and SACM 1.0), D-Case Editor, AGSN, MMINT-A, the safety cases of AutoFOCUS 3 (ExplicitCase). MPS: FASTEN. Languages: Resolute, s(CASP) of Clarissa. Other: gsn2x (YAML), SGSN (Java classes). Each model at a named commit |
| 2. The coverage table | one row for each term of a model: its OntoGSN term, and the kind of match (same meaning, broader, narrower, none) |
| 3. A decision for each gap | a new term of the Augmentation, an axiom of an alignment in `alignments/`, or out of scope with a reason |
| 4. The converters | a converter of a case reads the coverage table. The converters belong to the Workbench, and its task list holds them |

#### 32a. Probable gaps

A search of the names in `ontology/ontogsn-main.ttl` and `augmentation/ontogsn-augmentation.ttl` on 2026-12-15. It reads names only, and step 2 replaces it.

| Feature of another model | Tools | OntoGSN on 2026-12-15 |
| :--- | :--- | :--- |
| Multiple, optional, choice, uninstantiated | OpenCert of AMASS, MMINT-A, D-Case Editor | OntoGSN-Main has them. No gap |
| A typed parameter or a placeholder of a template | D-Case Editor, MMINT-A, ACCELERATE, a model-based instantiation of patterns | No term |
| A maintenance status: challenged, actually impacted, potentially impacted | ExplicitCase, MMINT-A | No status. The Augmentation names an impact once |
| The approval and the custody of evidence | CertWare (SACM 1.0), OpenCert of AMASS (CACM) | The Augmentation has provenance, and no approval |
| A numeric confidence: a Bayesian network, an evidential reasoning score | Open-DSC, AGSN | Only the confidence of the standard |
| Dialogue moves, and the acceptance of a claim by a person | DiaSAR | No term |
| A formal property of a claim, which a solver or a prover checks | MMINT-A (Lean), Resolute, Clarissa / s(CASP), FASTEN.Safe (NuSMV) | No term. A claim is text |
| A recipe that runs a tool for evidence: a command and a test of its output | FASTEN, ETB2 | `gsnaug:Mechanism` with a flag for a run with no manual step, and no command or test |
| A monitor node that reads a live value | D-Case Editor | The Augmentation names a monitor once |

#### 32b. To settle before implementing

| Question | Detail |
| :--- | :--- |
| Same meaning | a test for a match: the definition of each term, or a case that converts both ways with no loss |
| Scope | GSN models only, or also the metamodels of evidence and of the domain (RACK, Open-DSC). SACM has an alignment already. The pilot found that no file of the RACK model names GSN, and that SAO of ARCADE has no goal and no solution. Of the four models, only RITE and Open-DSC hold GSN terms |
| Order | the OWL models first, because an alignment there is one file. Then the EMF models |
| Version | each set of new terms is a minor release of the Augmentation |

#### 32c. Where the work goes

Noted on 2026-12-18. The release 2026.12.0 and its tags do not move.

| Part | Place |
| :--- | :--- |
| The coverage table | the repository `ontogsn_relwork` |
| The alignment files | a work branch of this repository, which starts from the release branch after the tag of 2026.12.0. A new file has the name `ontogsn-align-{tool}.ttl`, and it starts at 0.1.0 |
| The release | a later release of the framework, in which the alignment moves. OntoGSN-Main keeps its version. The Augmentation moves its minor number only if a gap needs a new term |
| Before the first file | make sure that `layout_check.py` accepts a new alignment file, and that the hub loads no alignment file. A new file needs a rule at w3id.org for its IRI |

### 33. The truth value of a defeated goal

Noted on 2026-12-18 by the RSC audit hub, from the plays of the worlds `n20` and `worst`. Nothing is built.

| Item | Detail |
| :--- | :--- |
| What the SPARQL form does | `RL-GSN-solution_propagation_true` sets no `gsn:true true` on a defeated goal, and it does not remove an old `gsn:true false`. `RL-GSN-solution_propagation_false` has no test of the defeat. So a defeated goal can turn false, but not true again |
| What the hub saw | in the play of `worst`, 9 defeated goals end with `gsn:true false`, and each of their solutions is true |
| What the SWRL form does | it cannot state "the goal is not defeated". Under SWRL, the same goals are true |
| What it changes | the truth value of a defeated goal. `RL-GSN-solution_propagation_true` is one of the 18 rules that the RSC audit selects, so its evaluation 2 must run again after the change |

#### 33a. To settle before implementing

| Question | Detail |
| :--- | :--- |
| The meaning | does a defeated goal have a truth value? If not, the defeat removes `gsn:true`, and both propagation rules skip a defeated goal |
| The other premises | the SPARQL form also tests that each other solution is true and that no assumption is false. The same question holds for a stale false value there |
