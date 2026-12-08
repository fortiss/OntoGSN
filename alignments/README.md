# OntoGSN-Alignments

This folder holds mappings from OntoGSN-Main to other models of argument. At present there are four.

| Model | What it is | Where it is published |
| :--- | :--- | :--- |
| ARGO | The Arguments Ontology of NCOR. It is built on BFO and models arguments themselves, not a notation for them | [NCOR-Organization/Argument-Ontology](https://github.com/NCOR-Organization/Argument-Ontology) |
| AIF | The Argument Interchange Format. It is an exchange format for argument graphs, with an ontology | [arg-tech.org](https://arg-tech.org/research/contributing-to-the-argument-interchange-format/) |
| AMO | The Argument Model Ontology of the SPAR ontologies. It encodes the argument model of Toulmin | [purl.org/spar/amo](http://purl.org/spar/amo) |
| SACM | The Structured Assurance Case Metamodel of the Object Management Group. It is a metamodel for assurance cases and has no ontology | [omg.org/spec/SACM](https://www.omg.org/spec/SACM/2.3/) |

Each mapping is a nominal alignment. A nominal alignment states a correspondence between two
models and changes neither. It records why each half of the correspondence holds or fails.
It creates no individuals. The gain for OntoGSN-Main is small. The value is an answer, with
its reasons, to a question that people ask often, so the analysis is done once.

[count]: <> (alignment_classes alignment_properties argo_direct_assertions argo_documentation_axioms aif_mappings amo_mappings sacm_mappings sacm_names alignment_decisions alignment_passages alignment_rationales)

| File | Role |
| :--- | :--- |
| `ontogsn-align.ttl` | Imports OntoGSN-Main and the four files below. It states no correspondence. |
| `ontogsn-align-argo.ttl` | The alignment with ARGO. Hand-written. 3 bridge classes, 8 bridge properties, 2 direct assertions, 4 documentation axioms. |
| `ontogsn-align-aif.ttl` | The alignment with AIF. Hand-written. 10 SKOS mappings. |
| `ontogsn-align-amo.ttl` | The alignment with AMO. Hand-written. 9 SKOS mappings. |
| `ontogsn-align-sacm.ttl` | The alignment with SACM. Hand-written. 45 SKOS mappings, and 29 names for elements of the SACM metamodel. |
| `ontogsn-align-design.ttl` | The record, in `development/design/`. It says why each axiom exists and why the rejected correspondences are absent. 85 decisions, 126 cited passages, 83 rationales. |
| `vendor/argo.ttl` | ARGO, byte for byte the same as upstream. Do not edit it. |
| `vendor/amo.ttl` | AMO 1.0.2, byte for byte the same as upstream. Do not edit it. |
| `catalog-v001.xml` | Maps the IRIs of the four alignment files, and the base IRI of ARGO, to local files. Tools built on the OWL API read it. |

The record holds the full analysis, including the correspondences that look right and are not.
This file holds what the record does not. It says how to load the files, and it gives the
tables of the mappings and the terms. It also gives the derivation rules, the pairs that share
a word, and the defects found in the sources.

## Which file to load

| You want | Load | It imports |
| :--- | :--- | :--- |
| One alignment | Its file, for example `ontogsn-align-sacm.ttl` | OntoGSN-Main. The ARGO file also imports ARGO, and with it BFO. The SACM file also imports the Augmentation |
| All four alignments | `ontogsn-align.ttl` | OntoGSN-Main and the four files |

To parse one file on its own, run this command in the root of the repository:

```bash
python -c "import rdflib; g=rdflib.Graph(); g.parse('alignments/ontogsn-align-aif.ttl'); print(len(g))"
```

`rdflib` ignores `owl:imports`, so this command parses the one file alone. That is enough to
inspect its mappings. For the same reason, `ontogsn-align.ttl` gives `rdflib` a header and no
mapping. To get all four alignments in one graph with `rdflib`, parse the four files into it.

For reasoning, load a file in a tool that reads `catalog-v001.xml`, such as Protégé, ROBOT or
the OWL API. The tool then resolves the four alignment files and ARGO to the local files.
Nothing in this repository does that automatically. There is no build step here.

Each of the four files has an ontology IRI under `https://w3id.org/OntoGSN/alignment/`, for
example `https://w3id.org/OntoGSN/alignment/aif`. No redirect is registered for these IRIs yet.
Until one is, a tool needs the catalog to follow the imports of `ontogsn-align.ttl`.

Only the ARGO file states OWL axioms over the terms of its model, so only that file imports its
model. The three other files state SKOS mappings and name the terms of the other model by IRI.
To see those terms next to the mappings, load the other model too.

## Versioning

An alignment is valid only against the versions it was written for. Each file records those
versions in its header.

| File | Annotation | Value |
| :--- | :--- | :--- |
| All five | `gsnalign:alignedOntoGSNVersion` | `1.4.1` |
| ARGO | `gsnalign:alignedARGOVersion` | `ArgO v.4 development release; git 59dd512f58cf, 2025-12-03` |
| AIF | `gsnalign:alignedAIFVersion` | `AIF ontology version 1.0, Spring 2012; AIF.owl as served by arg-tech.org on 2026-12-01` |
| AMO | `gsnalign:alignedAMOVersion` | `AMO 1.0.2, 2026-10-05; git af62a6848ace, 2026-11-02` |
| SACM | `gsnalign:alignedSACMVersion` | `SACM 2.3, formal/23-05-08; metamodel file ptc/22-03-13` |
| SACM | `gsnalign:alignedAugmentationVersion` | `0.8.0` |

Each file has its own version number in `owl:versionInfo`. The number of `ontogsn-align.ttl` is
the version of the alignment as a whole.

| File | Version |
| :--- | :--- |
| `ontogsn-align.ttl` | 0.2.0 |
| `ontogsn-align-argo.ttl` | 0.1.2 |
| `ontogsn-align-aif.ttl` | 0.1.0 |
| `ontogsn-align-amo.ttl` | 0.1.0 |
| `ontogsn-align-sacm.ttl` | 0.1.0 |

ARGO is a development release,
AMO had two releases in the autumn of 2026, and OntoGSN-Main changes with each release. Each can
change a term that these graphs use. If one of the strings changes, review that alignment
again. `development/dev_tools/release_check.py` compares the OntoGSN-Main version and the
Augmentation version of each file with the current versions, and it prints a note on a
difference.

`ontogsn-align-design.ttl` holds `gsndesign:fileChecksum` for the five files and for each
source that was read. A comparison of the checksums therefore shows a changed file.

Two sources are copied into this repository.

| Source | Copied here | Why |
| :--- | :--- | :--- |
| ARGO, `argo.ttl` | Yes, in `vendor/` | Its base IRI does not resolve |
| AIF, `AIF.owl` and the specification of 2011 | No | The file states no license. `align_check.py --online` reads the file from its host and looks up the terms of AIF |
| AMO, `amo.ttl` | Yes, in `vendor/` | Its license, CC BY 4.0, allows a copy. With the copy, `development/dev_tools/align_check.py` looks up each term of AMO that a mapping names. The creators are Fabio Vitali and Silvio Peroni. The copy is the file `docs/current/amo.ttl` of `SPAROntologies/amo` at commit `af62a6848ace` (2026-11-02), git blob `726ef35c83e625d57a5688bf173780c69ce5cd3c`, not modified |
| SACM 2.3, the specification and the metamodel file `SACM.xml` | No | The license of the specification does not allow a copy on a network computer |
| The mapping of GSN to SACM and the metamodel of GSN, both from the SCSC | No | They are at [scsc.uk/gsn-meta-model](https://scsc.uk/gsn-meta-model) |

## One step of reasoning in the five models

One fact decides the form of all four alignments: a GSN inference step has no individual. The
step is a parent goal and the elements that support it. Each other model has an individual
for the step.

| Model | One step is | It holds |
| :--- | :--- | :--- |
| GSN | Nothing. A set of `gsn:supportedBy` links, and a `gsn:Strategy` if the author gives one | |
| ARGO | An `argo:argument` | At least one premise or supposition, and exactly one conclusion |
| AIF | An `aif:RA-node` | At least one premise and exactly one conclusion |
| AMO | An `amo:Argument` | Exactly one claim, at least one piece of evidence and at least one warrant |
| SACM | An `AssertedInference` or an `AssertedEvidence` | One or more sources and exactly one target |

The ARGO alignment defines the bridge class `gsnalign:InferenceStep` for this step. The same
class is the counterpart of the RA-node of AIF and of the argument of AMO. This version states
that for ARGO only. Decision `dd-0068` records why. An axiom for AIF or AMO needs the bridge
class in a file that the alignments share. Each file is independent, so no such file exists,
and this section is the only place that states the two counterparts.

## The alignment with ARGO

Three sources were read for ARGO. The first is `argo.ttl`. The second is its first-order
axiomatization in `Axioms/ARGO Axioms REVISED.txt` (401 lines, Prover9 syntax, not copied
here). The third is the paper "ARGO: Arguments Ontology" (Beverley, Otte, Franda, Guillon,
Donohue, Ruttenberg, Schreiber). Line references of the form `argo.ttl:NNN` point into the
copy in `vendor/`.

### Terms

The record and this section use seven terms from the ARGO side. This table defines them.

| Term | Meaning |
| :--- | :--- |
| BFO | Basic Formal Ontology, the upper ontology that ARGO imports. It splits everything into continuants and occurrents |
| Continuant | A thing that persists through time and is wholly present at each moment. A goal, a document, a claim |
| Occurrent | A thing that happens and has temporal parts. A process, an act. Disjoint from continuant |
| ICE | Information Content Entity. Information that is about something. ARGO's sentence content, statement and argument are all ICEs. ARGO takes the class from CCO, the Common Core Ontologies, and declares it inline |
| Sentence content | ARGO's most general content class: what a meaningful sentence means. It covers declaratives, imperatives and questions |
| Statement | ARGO's narrower subclass: the meaning of a declarative sentence. It can be true or false, which logicians call a proposition |
| TBox | The class and property level of an ontology, as opposed to its individuals |

[count]: <> (argo_classes argo_object_properties ontology_classes ontology_object_properties ontology_datatype_properties)

ARGO has 16 classes, 22 object properties, no datatype properties and no rules. OntoGSN-Main has 20
classes, 16 object properties, 25 datatype properties and 61 SWRL rules. The missing datatype
properties are the shortest statement of the gap. ARGO stores no truth values and no flags as
data.

### Axioms about `gsn:` terms

Two of the axioms have a `gsn:` term as their subject:

```turtle
gsn:supportedBy rdfs:subPropertyOf argo:isSupportedBy .
gsn:challenges  rdfs:subPropertyOf argo:opposes .
```

The alignment graph asserts them. The file `ontology/serializations/ontogsn.ttl` never does. OntoGSN-Main is
a representation of the GSN Community Standard v3 and is the source of truth for it. A
claim about ARGO is not a claim that the standard makes. There is a second reason. A consumer
that uses only GSN never loads BFO and CCO, because nothing in the repository imports this
folder.

### The three layers

| Layer | What | Entails |
| :--- | :--- | :--- |
| 1, direct assertion | The two sub-property axioms above | Nothing. Both ARGO properties have only a label. They have no domain, no range and no characteristics, and `ARGO Axioms REVISED.txt` does not use them. Their authors left them for extension |
| 2, documentation | Three `skos:*Match` axioms plus one `owl:disjointWith` | Nothing. SKOS mapping properties do not entail. BFO already entails the disjointness. The alignment asserts it only as a warning |
| 3, bridge | `InferenceStep`, `CaseArgument`, `ElementContent` and eight properties | Only this layer adds inferences |

Layer 3 exists because a GSN inference step has no individual. ARGO's premise and conclusion
relations therefore have no individual to point at. `gsnalign:InferenceStep` is that
individual. The alignment creates one for each parent goal, and not one for each
relationship. A relationship is a single edge, and a step with three supporting goals needs
one individual that holds three premises.

Two more rules say when an individual is created. Read them before you read the file.

| Class | One individual for each | Why |
| :--- | :--- | :--- |
| `CaseArgument` | top goal, not `gsn:Argument` | ARGO requires exactly one conclusion, and GSN permits several top goals. With one argument for each top goal, each argument has exactly one conclusion. A structure with two top goals yields two complex arguments. Each concludes one top goal and omits the other. The two can overlap where the subtrees share elements, and ARGO permits that |
| `ElementContent` | distinct statement string, not element | A GSN away element repeats a claim from another module as a separate individual. ARGO sentence contents are identical across bearers. With the string as the key, the two agree |

The limitations in this section apply to the two versions that the ARGO file records. They can
stop applying after them.

### The local copy of ARGO

ARGO declares its base IRI as `http://www.github/argumentsontology/`. That host does not
resolve, so `owl:imports` cannot fetch the file over the network. The file is therefore
vendored, that is, copied into this repository.

| | |
| :--- | :--- |
| Source | `NCOR-Organization/Argument-Ontology`, `Ontology/argo.ttl` |
| Commit | `59dd512f58cf` (2025-12-03) |
| Git blob | `340166f4372ca7277243347351dfccf132b79a47`. To make sure that the copy is unchanged, run `git hash-object vendor/argo.ttl` and compare |
| Modified | No. The copy is byte for byte the same, so a diff against a later release is meaningful |

Only `argo.ttl` is copied. BFO 2020 core comes from a stable OBO PURL. ARGO declares CCO's
`Information Content Entity` inline in `argo.ttl`, so ARGO's own `imports/ice.ttl` is not
needed here.

One detail of the IRIs explains why `ontogsn-align-argo.ttl` declares two ARGO prefixes. ARGO
gives `complexargument` the IRI `http://www.github/argumentsontology#complexargument`, a hash IRI. Every
other term uses the slash base. If you write `argo:complexargument`, you get a different,
undefined term and no error.

### The derivation rules

The bridge classes are empty until a rule creates their individuals. Nine rules do that. All
nine derive from what a case already asserts, so they add no authoring work. They are specified
here and not implemented (`dd-0027`). In the table, "support" means any `gsn:supportedBy` edge,
including one from a solution.

| Derive | From | Note |
| :--- | :--- | :--- |
| `gsnalign:InferenceStep` | one per `gsn:Goal` that at least one element supports | Two links when a strategy is present: a strategy supports the goal, and goals support the strategy. One link otherwise. Both give the same step |
| `gsnalign:CaseArgument` | one per `gsn:Goal` with `gsn:top true` | |
| `argo:conclusion` | the content of a top goal | |
| `argo:subconclusion` | the content of a goal that is both supported and supporting | The strongest correspondence between the two ontologies. ARGO defines a subconclusion as the input to one act of inferring and the output of another, in distinct arguments that are proper parts of one complex argument. An intermediate GSN goal is that |
| `argo:premise` | the content of a goal that nothing supports | Goals only. Solutions are excluded by `dd-0019` |
| `argo:supposition` | the content of a `gsn:Assumption` reached by `gsn:inContextOf` | Requires the commitment recorded on `dd-0007`: contextual inputs are inputs to the inference |
| `argo:contradicts` | `gsn:challenges` with a `gsn:Goal` as target | Rebut |
| `argo:undermines` | `gsn:challenges` with a `gsn:Solution`, `gsn:Context` or `gsn:Assumption` as target | Undermine |
| `gsnalign:undercuts` | `gsn:challenges` with a `gsn:Relationship` as target | Undercut. ARGO has no equivalent |

The last three rows are a gain in the other direction. GSN encodes rebut, undermine and undercut
by what is targeted. ARGO encodes them by relation name. The rules translate one into the other.

These points are open.

| Question | Status |
| :--- | :--- |
| Where the rules live, and in what formalism | SPARQL CONSTRUCT in `alignments/rules/`, as in `ontology/queries/rules`, is the likely answer. Settle the step rule first. Support through a strategy has two links and support without one has one link, and both must produce the same step |
| Whether the `argo:supposition` rule interacts badly with `gsn:ContextInheritance` | Accepted risk under `dd-0007`. Write one fixture for it |
| Whether a step with no premises (`dd-0019`) is tolerable in the long term | That depends on whether anything queries the ARGO view. The limitation is scoped to version 0.1.0 so that a later version can remove it |
| Whether a fixture exercises the alignment, as `development/dev_tools/testdata/` does for the rules | Not before the rules exist, because the bridge classes have no individuals until then |

The three other alignments have no derivation rules, because they create no individual.

### Same word, different thing

Each pair below looks like a mapping and is not one. The record holds the rejected pairs that
produced a decision. These four did not, because they mislead a reader and not a reasoner.

| OntoGSN-Main | ARGO | Why it fails |
| :--- | :--- | :--- |
| `gsn:Strategy` | `argo:actofinferring` | Continuant against occurrent, disjoint under BFO. A strategy has an identifier, a statement and decorators. An act of inferring is a process. Most readers try this mapping first. Use `gsnalign:describedByStrategy` |
| `gsn:statement` (a datatype property) | `argo:statement` (a class) | The label is the same, and the terms are unrelated. One is an `xsd:string`. The other is an ICE |
| `gsn:Relationship` | `argo:statement` | `gsn:Relationship` is a subclass of `rdf:Statement`, which is a reified triple, that is, a triple described as a resource. A third unrelated meaning of the same word |
| `gsn:Defeater` | ARGO's counterargument (paper, section on extensions) | Granularity. A defeater is an element. An ARGO counterargument is a whole argument. `gsn:Defeater` is also inferred and never asserted |

### A defect in ARGO, to report upstream

This defect does not concern the alignment. It was found during the read of ARGO and is not
filed yet against `NCOR-Organization/Argument-Ontology`. The text below is ready to file.

At `argo.ttl:53`, `:conclusionIn` is typed `owl:FunctionalProperty`. A sentence content can
then be the conclusion of at most one argument. The first-order axiomatization requires the
opposite:

```
all x all y all t((ComplexArgument(y) & conclusionIn(x,y,t))
  -> exists z(Argument(z) & properContinuantPartOfAt(z,y,t) & conclusionIn(x,z,t))).
```

The conclusion of a complex argument must also be the conclusion of one of its proper parts. A
proper part is distinct from the whole, so one content is `conclusionIn` two distinct arguments.
Under the functionality declaration, a reasoner infers that the two arguments are `owl:sameAs`.
Proper parthood rejects that. The first-order relations are ternary and time-indexed, so
functionality does not arise there. The OWL serialization probably got it when the
time index was dropped. The suggested fix is to remove `owl:FunctionalProperty` from
`:conclusionIn`. The restriction at `argo.ttl:301-305` already requires exactly one
`hasConclusion` per argument, which gives the intended reading from the other direction.

Two smaller items belong in the same report. ARGO gives `complexargument` a hash IRI, and
every other term uses the slash base. The base IRI `http://www.github/` is not a valid host.

The defect has no effect on this alignment. `gsnalign:concludes` is asserted at the step level only
(`dd-0013`), so no content here is the conclusion of two arguments.

### What is absent

Each item below is a decision, and `ontogsn-align-design.ttl` records its rationale.
Decisions `dd-0019` through `dd-0027` produced no statement.

| Absent | Why |
| :--- | :--- |
| The derivation rules | The nine rules above are specified and not implemented. Without them this is a TBox only. Settle against a fixture how support over two links through a strategy combines with support over one link |
| Any mapping for `gsn:Solution` | The standard says that a solution makes no claim and is a noun phrase. An ARGO premise must be affirmed, and a noun phrase cannot be. A bridge needs a claim that the author did not write. A step that only evidence supports therefore has no ARGO premises. An ARGO query for the premises of a case returns claims and never evidence. ARGO's requirement is existential, that is, it requires that a premise exists and not that one is named. So the missing premises are no inconsistency. They are the main limitation at this version |
| Occurrent individuals | ARGO's requirements are existential restrictions. The assertion that something is an argument entails that a creation act exists, and the act needs no name. Individuals for the acts add four nodes per step, and the requirement is satisfied without them |
| Any mapping for `gsn:true`, `gsn:valid`, `gsn:defeated` or `gsn:inDoubt` | ARGO argues against truth values on information entities and recommends an evaluation process instead. ARGO has no term to map to |
| `gsn:Argument ⊑ argo:argument` | This conflicts with ARGO's exactly-one-conclusion restriction, and a reasoner reports no error. `gsnalign:CaseArgument` replaces it |
| SHACL shapes | Not written |

## The alignment with AIF

Two sources were read for AIF. The first is the ontology file `AIF.owl`, version 1.0. The
second is "The Argument Interchange Format (AIF) Specification" of the Argumentation Research
Group at the University of Dundee (2011). Line references of the form `AIF.owl:NNN` point into
the file as ARG-tech served it on 2026-12-01.

An AIF argument is a graph of two kinds of node. An I-node holds information, such as a claim.
An S-node stands for a relation between nodes: an inference (RA-node), a conflict (CA-node) or
a preference (PA-node). Two I-nodes connect only through an S-node. Each node fulfils a form,
which is a general pattern such as an argumentation scheme.

### What maps

In this table and the tables below, "close", "broad" and "related" stand for
`skos:closeMatch`, `skos:broadMatch` and `skos:relatedMatch`. A broad match means that the term
of the other model is the broader one.

| OntoGSN-Main | Match | AIF | What differs |
| :--- | :--- | :--- | :--- |
| `gsn:Goal` | close | `aif:I-node` | An I-node also holds the statement of an assumption or of a justification. `gsn:Goal` also holds the uninstantiated goals of a pattern, which AIF files under its forms |
| `gsn:Strategy` | close | `aif:RA-node` | AIF requires this node between two connected I-nodes. GSN lets a goal support a goal with no strategy |
| `gsn:Relationship` | close | `aif:S-node` | A relationship is one link. An RA-node takes several premises. A contextual relationship has no scheme node |
| `gsn:Assumption` | related | `aif:hasPresumption` | AIF has no class for a presumption. A presumption is the object of this property |
| `gsn:supportedBy` | related | `aif:hasPremise`, `aif:hasConclusion` | AIF states support from the inference node. GSN states it from the supported element |
| `gsn:challenges` | related | `aif:CA-node` | AIF states a conflict as a node. GSN states it as a link |
| `gsn:statement` | close | `aif:claimText` | `gsn:statement` also holds the text of a strategy and of a solution |
| `gsn:instantiationOf` | close | `aif:fulfils` | `gsn:instantiationOf` also relates a whole argument to a pattern. AIF requires each node to fulfil a form |
| `gsn:Pattern` | related | `aif:Scheme` | A scheme is the form of one step. A pattern is the form of a whole structure |

AIF and GSN agree on one point where ARGO differs. An AIF conflict can have an inference as
its conflicted element, and a GSN challenge can have a relationship as its target. Both models
can therefore direct a challenge at a step of reasoning.

### What does not map

| Term | Why | Decision |
| :--- | :--- | :--- |
| `gsn:Solution` | An I-node is a statement with a claim text. A solution makes no claim | `dd-0070` |
| `gsn:Context`, `gsn:Justification` | AIF has no node for the scope of a claim. The rationale of an AIF inference is its scheme, and a justification is not a scheme | `dd-0071` |
| `gsn:true`, `gsn:valid`, `gsn:defeated`, `gsn:inDoubt` | AIF describes the structure of a graph and has no term for the result of an evaluation | `dd-0072` |
| `gsn:Argument`, `gsn:Module`, `gsn:AssuranceCase`, `gsn:Artefact`, `gsn:View` | AIF has classes for nodes and for forms. An argument is a set of nodes and has no individual | `dd-0073` |
| `aif:PA-node` | GSN has no relation of preference between elements | `dd-0074` |
| The terms of the Augmentation | AIF declares the nodes of its dialogue extension and a property for the author of a node, and it defines none of them. It does not model artefacts or mechanisms | `dd-0075` |
| Any OWL axiom | A subclass axiom brings the disjointness of I-nodes and S-nodes into OntoGSN-Main, which declares no disjointness | `dd-0069` |

### Notes on the source

| Finding | Detail |
| :--- | :--- |
| The ontology IRI does not resolve | `http://www.arg.dundee.ac.uk/aif` did not answer on 2026-12-01. ARG-tech serves the file at `https://arg-tech.org/wp-content/uploads/AIF.owl` |
| The file is in the OWL/XML syntax | `rdflib` does not read this syntax. Protégé and the OWL API do |
| One form has two names | Figure 2 of the specification names a form "Assumption". The ontology file names it a presumption, in `aif:hasPresumption` |
| The number of conclusions differs | Definition 1.1 of the specification gives an RA-node exactly one conclusion. The text after the definition says "at most one". The ontology file says exactly one |

## The alignment with AMO

One source was read for AMO: the ontology file `amo.ttl`, version 1.0.2. Line references of
the form `amo.ttl:NNN` point into the file of commit `af62a6848ace` of `SPAROntologies/amo`.

AMO encodes the argument model of Toulmin. An argument has six kinds of component. Three are
essential: the claim, the evidence on which it is founded, and the warrant that bridges from
the evidence to the claim. Three are optional. The backing certifies the warrant. The qualifier
states the degree of certainty. The rebuttal states when the claim does not hold. AMO defines
each component class by its role: a thing is a claim if it is the claim of some argument.

### What maps

| OntoGSN-Main | Match | AMO | What differs |
| :--- | :--- | :--- | :--- |
| `gsn:Goal` | close | `amo:Claim` | A goal that nothing supports is the claim of no argument. A goal that supports a goal is also evidence |
| `gsn:Solution` | close | `amo:Evidence` | A solution refers to an evidence item and states no fact. A goal that supports a goal is also evidence |
| `gsn:Strategy` | close | `amo:Warrant` | A strategy names the bridge from the evidence to the claim and need not state it |
| `gsn:Justification` | related | `amo:Warrant`, `amo:Backing` | GSN has one element for the bridging statement and for its credentials. The wording of a justification decides which of the two it is |
| `gsn:Defeater` | related | `amo:Rebuttal` | The author writes a rebuttal as a part of the argument. A defeater can come from a reviewer and can challenge any element |
| `gsn:challenges` | related | `amo:isValidUnless` | The two point in opposite directions |
| `gsn:supportedBy` | related | `amo:proves` | The two point in opposite directions. `gsn:supportedBy` also covers the links of a strategy and of a module |
| `gsn:Argument` | related | `amo:Argument` | An AMO argument is one step with exactly one claim. A GSN argument is a whole structure of steps |

### What does not map

| Term | Why | Decision |
| :--- | :--- | :--- |
| `amo:Qualifier` | GSN states a claim without a degree of certainty. A confidence argument is not a qualifier | `dd-0077` |
| `gsn:Assumption`, `gsn:Context`, and the packaging and pattern classes | The six components of the model include none of them | `dd-0078` |
| The terms of the Augmentation | The Augmentation describes artefacts, agents and the review of a case. AMO describes the components of one argument | `dd-0079` |
| Any OWL axiom | AMO defines each class by a role. A subclass axiom then states that each goal is the claim of some argument, which is false | `dd-0076` |

### Notes on the source

| Finding | Detail |
| :--- | :--- |
| The version IRI serves the current file | `http://purl.org/spar/amo/2026-10-05` returns the newest release. The record therefore names the git commit of the file that was read |
| The namespace has a slash, and the ontology IRI has none | The terms are under `http://purl.org/spar/amo/`. The ontology is `http://purl.org/spar/amo`. The file gives the IRI without the slash as its `vann:preferredNamespaceUri` |
| AMO imports CiTO | A tool that loads AMO also loads the Citation Typing Ontology, `http://purl.org/spar/cito/` |

## The alignment with SACM

Four sources were read for SACM. The first is the specification, version 2.3. The second is
its normative metamodel file, `SACM.xml`. The third and the fourth are two documents of the
SCSC Assurance Case Working Group, which maintains the GSN standard. They are "Relationship of
GSN to SACM" and "GSN Metamodel Specification", version 2.2. The GSN Community Standard v3
points to the site of the SCSC for the relationship of GSN to SACM, and both documents are
there.

A SACM model is a set of packages. An assurance case package holds argument packages, artifact
packages and terminology packages. An argument package holds claims, references to artifacts,
and the relationships that the author asserts between them. An artifact package describes the
evidence: the artifacts, the activities and techniques that produced them, and the participants.

This alignment covers the Augmentation too, because the artifact package of SACM models what
the Augmentation adds to OntoGSN-Main.

### Names for the elements of SACM

SACM has no ontology, and its metamodel file identifies each element by an opaque identifier.
The alignment file therefore gives a name to each SACM element that it maps to. A name is a
`skos:Concept` in the namespace `gsnsacm:`, and `terms:source` points at the element.

```turtle
gsnsacm:Claim rdf:type skos:Concept ;
    skos:prefLabel "Claim"@en ;
    skos:notation "Argumentation::Claim" ;
    terms:source sacmxmi:_19_0_4_68a022b_1650982060096_568983_5779 .
```

[count]: <> (sacm_names)

The file has 29 names. They cover the classes, the literals of `AssertionDeclaration`, and the
attributes and association ends that a mapping needs. The names are not OWL classes, so the
file is not an OWL rendering of SACM.

### What maps: elements and packages

| OntoGSN-Main | Match | SACM | What differs |
| :--- | :--- | :--- | :--- |
| `gsn:AssuranceCase` | close | `AssuranceCasePackage` | A package can contain other packages and terminology |
| `gsn:Module` | close | `ArgumentPackage` | The SCSC mapping states it. `gsn:Argument` has no mapping, because the standard defines it as a body of information and not as a container |
| `gsn:contract` | related | `ArgumentPackageBinding` | SACM states with a class what GSN states with a decorator |
| `gsn:public` | related | `ArgumentPackageInterface` | SACM lists the public elements in an interface. GSN marks each one |
| `gsn:Goal` | broad | `Claim` | A SACM claim also covers an assumption and a justification |
| `gsn:Assumption` | broad, related | `Claim`, `assumed` | An assumption is a claim with the declaration `assumed` |
| `gsn:Justification` | broad, related | `Claim`, `axiomatic` | A justification is a claim with the declaration `axiomatic` |
| `gsn:Strategy` | close | `ArgumentReasoning` | Reasoning is attached to a relationship. A strategy is a node on the path |
| `gsn:ArtefactReference` | close | `ArtifactReference` | OntoGSN-Main files each context under the reference. SACM does not |
| `gsn:Solution` | broad | `ArtifactReference` | An artifact reference also cites context |
| `gsn:Context` | broad | `ArgumentAsset` | A context that refers is an artifact reference. A context that explains is an axiomatic claim |
| `gsn:Artefact` | close | `Artifact` | |

### What maps: relationships, content and state

| OntoGSN-Main | Match | SACM | What differs |
| :--- | :--- | :--- | :--- |
| `gsn:Relationship` | close | `AssertedRelationship` | A SACM relationship has one or more sources. An OntoGSN-Main relationship is one link |
| `gsn:supportedBy` | related | `AssertedInference`, `AssertedEvidence` | Inference for the support by a goal, and evidence for the support by a solution. Source and target are reversed |
| `gsn:inContextOf` | close | `AssertedContext` | Source and target are reversed |
| `gsn:challenges` | related | `isCounter` | SACM marks a relationship as counter and has no class for a challenge |
| `gsn:refersTo` | close | `referencedArtifactElement` | The SACM range includes each element of an argument, so a reference can cite a claim |
| `gsn:associatedWith` | related | `metaClaim` | The target is a claim in SACM and a confidence argument in GSN |
| `gsn:statement` | close | `description` | A description can also hold text that is not the content |
| `gsn:undeveloped` | close | `needsSupport` | The SACM literal applies to assertions only |
| `gsn:defeated` | close | `defeated` | The SACM literal applies to assertions only |
| `gsn:away` | close | `isCitation` | |
| `gsn:uninstantiated` | close | `isAbstract` | |
| `gsn:instantiationOf` | close | `abstractForm` | SACM has no class for a pattern |

The property `gsn:relationshipType` states the kind of a link with one of four values. Each
value has a SACM counterpart.

| Value of `gsn:relationshipType` | SACM |
| :--- | :--- |
| `inferential` | `AssertedInference` |
| `evidential` | `AssertedEvidence` |
| `contextual` | `AssertedContext` |
| `dialectic` | A relationship with `isCounter` true |

### What maps: the Augmentation

| Augmentation | Match | SACM | What differs |
| :--- | :--- | :--- | :--- |
| `gsnaug:Mechanism` | close | `Technique` | A mechanism can hold the script that performs it, and it can be automated |
| `gsnaug:AuditCycle` | broad | `Activity` | An audit cycle is one kind of activity |
| `gsnaug:ArtefactPart` | broad | `Artifact` | SACM lets artifacts form a composite |
| `gsnaug:tag` | close | `TaggedValue` | A tag is a keyword. A tagged value is a key and a value |
| `gsnaug:linksTo` | related | `externalReference` | The SACM attribute belongs to a term of the terminology |
| `gsnaug:generableWith`, `gsnaug:generatedWith`, `gsnaug:generatedBy`, `gsnaug:generatedFrom`, `gsnaug:retrievableWith`, `gsnaug:retrievedWith`, `gsnaug:checkableWith`, `gsnaug:checkedWith`, `gsnaug:storedIn`, `gsnaug:replaces`, `gsnaug:partOf` | broad | `ArtifactAssetRelationship` | SACM has one class for each link of an artifact. The name of the relationship states its meaning |
| `gsnaug:ownedBy`, `gsnaug:reviewedBy` | related | `ArtifactAssetRelationship` | The two properties also apply to an element of the argument |

The agents of the Augmentation are instances of `prov:Agent`, which is not a term of the
Augmentation. Their SACM counterpart is the `Participant`.

### What does not map

| Term | Why | Decision |
| :--- | :--- | :--- |
| `gsn:true`, `gsn:valid`, `gsn:inDoubt` | SACM excludes the evaluation of an argument by another party | `dd-0081` |
| `gsn:Pattern`, `gsn:Template`, `gsn:Catalogue`, `gsn:optional`, `gsn:multiple`, `gsn:choice` | SACM has no class for a pattern. It marks an element as abstract | `dd-0082` |
| `gsn:top`, `gsn:View`, `gsn:InstantiationDataReference` | SACM does not mark a top claim, and it defines no view | `dd-0083` |
| `gsnaug:Issue`, `gsnaug:Response`, `gsnaug:Requirement`, `gsnaug:Role`, `gsnaug:System` | The review of a case is outside SACM. A requirement and a system appear in the text of claims | `dd-0084` |
| The terminology package of SACM | OntoGSN-Main links an element to a concept with RDF. It does not model terms and expressions | `dd-0085` |
| Any OWL axiom | SACM publishes no ontology. A subclass axiom needs an OWL rendering of SACM | `dd-0080` |

### Same word, different thing

| Word | In OntoGSN-Main | In SACM |
| :--- | :--- | :--- |
| Element | A node of the argument, such as a goal or a solution | `ArgumentationElement` covers the nodes and the relationships |
| Artefact | `gsn:Artefact` is a thing outside the argument that a reference points at | `ArtifactElement` is the base class of the elements of an argument, of an artifact package and of the terminology. A claim is one |
| Defeated | `gsn:defeated` applies to each element | The literal `defeated` applies to an assertion, which is a claim or a relationship |

### Notes on the source

| Finding | Detail |
| :--- | :--- |
| The mapping documents describe earlier versions | The SCSC mapping is for version 2 of the GSN standard and for SACM 2.1. OntoGSN-Main represents version 3, and the names point into SACM 2.3. The dialectic extension of version 3 has no SCSC mapping |
| One class has two names | Clause 12.14 of the specification calls the class `ArtifactAssetRelationship` and gives it the superclass `ArtifactAsset`. The metamodel file calls it `ArtifactAssertedRelationship` and gives it no superclass. The name `gsnsacm:ArtifactAssetRelationship` follows the clause |
| Two more differences between the clauses and the file | `Event` has the attribute `occurece` in the file and `date` in clause 12.9. `Resource` has the attribute `location` in clause 12.10 and no attribute in the file. Neither class is mapped |

## Namespaces

| Prefix | Namespace |
| :----- | :-------- |
| `gsnalign:` | `https://w3id.org/OntoGSN/alignment#` |
| `gsnsacm:` | `https://w3id.org/OntoGSN/alignment/sacm#`. The names for elements of SACM |
| `gsnaligndesign:` | `https://w3id.org/OntoGSN/alignment/design#` |
| `gsn:` | `https://w3id.org/OntoGSN/ontology#` |
| `gsnaug:` | `https://w3id.org/OntoGSN/augmentation#` |
| `gsndesign:` | `https://w3id.org/OntoGSN/design#` |
| `argo:` | `http://www.github/argumentsontology/` |
| `argoh:` | `http://www.github/argumentsontology#`. For `complexargument` only |
| `aif:` | `http://www.arg.dundee.ac.uk/aif#` |
| `amo:` | `http://purl.org/spar/amo/` |
| `sacmxmi:` | `https://www.omg.org/spec/SACM/20220301/SACM.xml#`. The elements of the SACM metamodel file |

## Querying the record

The record reuses the `gsndesign:` vocabulary. The SPARQL in `development/design/README.md` therefore
works here unchanged.

```sparql
PREFIX gsnaligndesign: <https://w3id.org/OntoGSN/alignment/design#>
PREFIX gsndesign:      <https://w3id.org/OntoGSN/design#>
PREFIX prov:         <http://www.w3.org/ns/prov#>

# Which correspondences were considered and rejected, and why?
SELECT ?what ?why WHERE {
    ?d gsndesign:formalism gsndesign:NoFormalism ;
       gsndesign:naturalLanguage ?what ;
       gsndesign:hasRationale/gsndesign:rationaleText ?why .
}
```

```sparql
# What does this axiom rest on in the other model, verbatim?
SELECT ?axiom ?passage ?where WHERE {
    ?st gsndesign:statementText ?axiom ;
        prov:wasGeneratedBy/prov:used ?src .
    ?src gsnaligndesign:passageText ?passage ;
         gsnaligndesign:locator ?where .
}
```

```sparql
# Which correspondences does the alignment with SACM state, and why?
SELECT ?axiom ?why WHERE {
    ?st gsndesign:inGraph/gsndesign:path "alignments/ontogsn-align-sacm.ttl" ;
        gsndesign:statementText ?axiom ;
        prov:wasGeneratedBy/gsndesign:hasRationale/gsndesign:rationaleText ?why .
}
```
