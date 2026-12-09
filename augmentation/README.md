# OntoGSN-Augmentation

Terms for linking a GSN assurance case to the things GSN deliberately does not model: the people
and roles behind an element, the tool that produced a piece of evidence and where it is kept, the
review issues raised against the case, and the regulatory requirement a claim answers to.

Written against **OntoGSN-Main 1.4.1**. Nothing in this repository imports it, and it restates no `gsn:`
domain or range.

[count]: <> (augmentation_classes augmentation_properties augmentation_issue_types augmentation_rules augmentation_shapes)

| File | Role |
| :--- | :--- |
| `ontogsn-augmentation.ttl` | the vocabulary. 8 classes, 38 properties, 3 issue types, 22 SWRL rules |
| `shapes/ontogsn-augmentation-shapes.ttl` | 26 SHACL shapes |
| `serializations/` | the vocabulary alone, and together with OntoGSN-Main as one file: complete, pruned and skeletal, each in Turtle, RDF/XML and JSON-LD. Also the shapes of the two as one file, and the shapes of the Augmentation in RDF/XML and JSON-LD. Generated. [`serializations/README.md`](serializations/README.md) describes the files |
| `HOW-TO.md` | the manual: how to use the vocabulary on a case, for what the vocabulary does not enforce |
| `queries/rules/*.rq` | a SPARQL twin of each SWRL rule, runnable without a reasoner. [`queries/rules/README.md`](queries/rules/README.md) lists how each twin differs from its rule |
| `queries/derivations/*.rq` | four SPARQL updates with no SWRL form: the terms that a mechanism reads and writes, and the current report of an artefact. [`queries/derivations/README.md`](queries/derivations/README.md) describes each one |
| `queries/*.rq` | one SPARQL query for each competency question of the compliance process. [`queries/README.md`](queries/README.md) lists them with their parameters |
| `example/example_issues.ttl` | a minimal case exercising every rule branch |
| `example/example_violations.ttl` | a deliberately wrong case, one node per shape |
| `development/dev_tools/augmentation_check.py` | parses, runs each shape mechanism and keeps its report, runs the rules to a fixpoint, and validates both fixtures |

```bash
python development/dev_tools/augmentation_check.py
```

Standalone on purpose. `development/dev_tools/check_all.py` globs `ontology/serializations/`, `ontology/shapes/` and `ontology/queries/`, so it
never sees this directory — the augmentation cannot break the core checks.

## The three groups

| Group | Terms | Idea |
| :--- | :--- | :--- |
| **Artefact provenance** | `storedIn`, `retrievableWith`/`retrievedWith`, `generableWith`/`generatedWith`, `generatedBy`, `generatedFrom`, `checkableWith`/`checkedWith`, `currentReport`, `replaces`, `partOf` | how a piece of evidence came to be, and how to get it again |
| **Roles** | `assures`, `ownedBy`, `reviewedBy`, `hasRole` | who stands behind what |
| **Issues** | `Issue`, `Response`, `raisedAgainst`, `issueType`, `respondsTo`, `issueOutcome`, `supersedes`, `raisedIn`, `coveredIn` | what was asked of the case, by whom, and whether it has been closed |

Plus four link properties — `instantiatedFrom`, `requiredBy`, `linksTo`, `tag`.

An `InstantiationDataReference` names the `Mechanism` that turns its data into elements, such as a SPARQL query or a SWRL rule: `instantiableWith` for the one meant to do it, `instantiatedWith` for the one that did.

A SHACL shape, a SWRL rule or a SPARQL query that carries out a mechanism is a separate node. It names the mechanism with `implements`, and it can be a blank node. The mechanism keeps its IRI, so that an artefact and a report in another file can name it.

**A mechanism says what it depends on.** `readsTerm` and `writesTerm` name the domain classes and properties that a mechanism reads and asserts. With them, "if this term changes, which claims are affected" is a query (`RQ-AUG-term_impact`), not a code search. A shape, a rule or a query that `implements` a mechanism holds its terms in the graph, and the derivations of the group `mechanism_terms` read them off that node. A mechanism that is code carries its text in `script`. A person can read it, but no tool here derives terms from it. A mechanism that is neither, for example an interview, can list its terms by hand or carry only its provenance. `RQ-AUG-inspectable_mechanisms` reports which of these states each piece of evidence rests on. The vocabulary requires none of this. A case made only of opaque mechanisms is visibly weaker than one made of inspectable ones.

Every link names what sits at its far end:

| Class | Reached by | Is |
| :--- | :--- | :--- |
| `System` | `assures` | the system, service or organisation the case is about |
| `Requirement` | `requiredBy` | the regulation or obligation an element answers to |
| `Role` | `hasRole` | what an agent is in the review process |
| `ArtefactPart` | `instantiatedFrom` | the row, clause or section of an artefact a claim was drawn from |

None of the four carries a taxonomy. They name the far end so a shape can check it; what a system or
a requirement *is* still belongs to the user's domain ontology.

## Three decisions worth knowing before reading the file

**Provenance hangs off `gsn:Artefact`, never off `gsn:Solution`.** A solution is the GSN element that
*references* an artefact; the storage location, the generating tool and the script that checks it are
facts about the file. Nothing extra is needed to query from the argument side, because the solution
already carries the hop:

```sparql
?claim gsn:supportedBy/gsn:refersTo ?artefact .
?artefact gsnaug:generatedWith ?tool ; gsnaug:checkedWith ?rule .
```

Hanging any of the six on a solution is reported as a warning rather than a violation, since the
data is not wrong so much as in the wrong place.

**An issue is an ask, not a status.** `gsn:inDoubt` and `gsn:defeated` are states of an element; an
issue is the request to move an element off one. Modelling the ask as an individual is what makes
"how many rounds has this claim taken" countable, and what lets an ask be superseded, responded to, and closed by an outcome.

**A range names, it does not reject.** `rdfs:range` is generative: a value outside it is not
refused, it is retyped. So every range in the vocabulary is repeated as a SHACL shape, and the shape
is what rejects a wrong value. `gsnaug:raisedAgainst` is the case that matters most — its range is a
six-way union covering everything in a case a reviewer can point at (`Argument`, `Artefact`,
`AssuranceCase`, `GSNElement`, `Pattern`, `Relationship`), wide enough to be worth stating and wide
enough that a target outside it is almost certainly a mistake. `gsn:Catalogue` and
`gsn:InstantiationDataReference` are deliberately outside it.

What the target *is* also still matters to the rules: only a `revise` or `resolve` issue against a
`Goal` or a `Solution` becomes a defeater.

## What the rules do, and what they refuse to do

Only two of the nine combinations of issue type and target produce a defeater:

| Issue type | Target is a `Goal` or `Solution` | Target is anything else |
| :--- | :--- | :--- |
| `clarify` | nothing inferred | nothing inferred |
| `revise` | `revise_issue_challenges` — becomes a challenge; the target goes `gsn:inDoubt` | nothing inferred |
| `resolve` | `resolve_issue_defeats` — becomes a challenge; the target is `gsn:defeated` | nothing inferred |

An auditor asking for a context to be better expressed is making a remark about the quality of a
contextual element, not a claim about the argument, and it must not move a truth value. The issue is
still recorded and still queryable.

Where a rule does fire, OntoGSN-Main's own dialectic rules take over: **`RL-GSN-defeater_declaration`** types anything that
`gsn:challenges` as a `gsn:Defeater`, and **`RL-GSN-challenge_doubt`** derives `gsn:inDoubt` from a true goal that
challenges. Only `gsn:defeated` has to be asserted here, because **`RL-GSN-challenge_defeat`** derives it from a *valid
`gsn:Solution`* and an issue is an ask rather than evidence.

| Rule | Reads |
| :--- | :--- |
| `RL-AUG-revise_issue_challenges_goal` / `RL-AUG-revise_issue_challenges_solution` | a revise issue against a goal / a solution becomes a true goal challenging it |
| `RL-AUG-resolve_issue_defeats_goal` / `RL-AUG-resolve_issue_defeats_solution` | a resolve issue against a goal / a solution becomes a goal challenging it, and defeats it |
| `RL-AUG-part_inherits_checkable_with` | a part of an artefact is checkable with whatever its artefact is checkable with |
| `RL-AUG-conforming_report_confirms_solution` / `RL-AUG-failing_report_refutes_solution` | a solution is true / not true when the newest report that the mechanism that can check its artefact left over it conforms / fails |
| `RL-AUG-conforming_part_report_confirms_solution` / `RL-AUG-failing_part_report_refutes_solution` | the same, when the report is over a part of the artefact: the newest report the mechanism that can check the part left over the part |
| `RL-AUG-conforming_report_validates_solution` to `RL-AUG-failing_part_report_invalidates_solution` | the same four for `gsn:valid`, from a mechanism that decides validity. The rules of the group `truth_from_report` read only a mechanism that decides truth |
| `RL-AUG-issue_goal_statement` | the goal that an issue becomes takes the issue's `schema:description` as its statement |
| `RL-AUG-issue_goal_context` / `RL-AUG-issue_goal_context_from_solution` | that goal takes the contexts of the goal it challenges / of the goal above the solution it challenges |
| `RL-AUG-uninstantiated_invalid` | an element that is an instantiation of a pattern element, and that is still `gsn:uninstantiated`, is not valid |
| `RL-AUG-invalid_support` | an element with a support that is not valid is not valid |
| `RL-AUG-invalid_context` | the holder of a `gsn:Context` that is not valid is not valid |
| `RL-AUG-invalid_context_scope_goal` / `RL-AUG-invalid_context_scope_strategy` | a context that is not valid reaches each goal / each strategy that supports its holder |
| `RL-AUG-invalid_context_solution` | a solution that supports the holder of such a context is not valid |

The groups `revise_issue_challenges` and `resolve_issue_defeats` have two rules each, because a SWRL body is a conjunction and cannot express "a goal **or** a
solution" in one rule. The group `truth_from_report` has four rules for the same reason: the report is over the artefact or over a
part of it. The group `validity_from_report` is `truth_from_report` for `gsn:valid`, because a SWRL rule cannot take the property it writes from the
data. `RL-AUG-part_inherits_checkable_with` copies `checkableWith` only. The other seven provenance properties admit a
part in their domain, but a part states them for itself. The group `issue_goal` gives the goal that an issue becomes
the statement and the context that the core shapes ask of every goal. Its SPARQL twins write them
only to a goal that has none, so a statement or a context that a person wrote wins.

The group `validity_propagation` carries `gsn:valid false` through the argument. OntoGSN-Main carries it upward only beside
a valid support, and it hands down only an assumption. With the six rules of the group, a change to one
element reaches the top goal. `RL-AUG-invalid_support` carries the value from a support to the element above it. The two
rules `RL-AUG-invalid_context_scope_goal` and `RL-AUG-invalid_context_scope_strategy` hand a context that is not valid down
to each goal and each strategy under its holder, and `RL-AUG-invalid_context` then makes each of them not valid. A
solution gets no context, because `gsn:inContextOf` does not admit a solution.
`RL-AUG-invalid_context_solution` makes the solution not valid directly. The six rules name only terms of
OntoGSN-Main. They are rules of the Augmentation, because OntoGSN-Main keeps its narrow reading of
`gsn:valid`.

No rule writes `gsn:valid true` on a goal or a strategy. So a SPARQL twin does not take the value back
after a repair. If you repair an element in a store with no reasoner, delete the derived values of
`gsn:valid`, and then run the rules again.

### Run time of the SPARQL rules in rdflib

The SPARQL twins of the groups `truth_from_report` and `validity_from_report` can be slow in rdflib on a large case. Each of them names a solution,
an artefact and a report by its type, for example `?S a gsn:Solution`. rdflib does not plan a join.
It orders the patterns of a group by the number of unbound terms, and a typed pattern has only one.
The RSC audit hub found that rdflib then joins the typed patterns first, before the patterns that
link them. The hub measured more than 4 minutes for `RL-AUG-conforming_report_confirms_solution`, `RL-AUG-failing_report_refutes_solution` and `RL-AUG-conforming_part_report_confirms_solution` over a case with 33 reports and 23
parts. Since 0.5.0 the guard of the group `truth_from_report` is split into smaller groups, which shortens the run. Since 0.6.0
`RL-AUG-conforming_report_confirms_solution` and `RL-AUG-conforming_part_report_confirms_solution` find the current reports in a subquery, which also finishes on a large case in
Oxigraph.
`augmentation_check.py` takes about 20 seconds on the fixture of this repository.

If the rules are slow on your case, you have two options. Run them in an engine that plans the
join, for example Oxigraph, which `ontology/example/run_rules.py` uses for the core rules. Or fix
the order of the patterns in rdflib with `rdflib.plugins.sparql.CUSTOM_EVALS`, as the RSC audit hub
does.

## The result of a check stays in the graph

`gsnaug:checkableWith` says that a mechanism can check an artefact. `RL-AUG-conforming_report_confirms_solution` and `RL-AUG-failing_report_refutes_solution` read what the check
found. The finding is a `sh:ValidationReport`, the form every SHACL engine writes, with two PROV links:
`prov:wasGeneratedBy` names the mechanism, and `prov:used` names the artefact, or the part of it the
check ran over. `gsnaug:decides` on the mechanism says what the check decides: `"truth"`, whether the
evidence matches what the solution claims, or `"validity"`, whether the evidence is appropriate for the
claim. If a report of truth conforms, the solution that refers to the artefact is `gsn:true`. If it
does not conform, the solution is not. A report of validity sets `gsn:valid` in the same way, except
that a `false` stays: the core rules only ever write `gsn:valid false`, and `RL-AUG-conforming_report_validates_solution` and `RL-AUG-conforming_part_report_validates_solution` write `true`
only where the solution has no validity value. A mechanism with no value decides nothing. A report over a part reaches the solution through `gsnaug:partOf`,
because `gsn:refersTo` ranges on `gsn:Artefact` and a solution refers to the whole. A solution can
also name the parts it relies on, with `gsn:refersTo` next to the whole. Then only the reports over
those parts count for it. A solution that names no part is decided by every part. The core rules `RL-GSN-solution_propagation_true`
and `RL-GSN-solution_propagation_false` then carry the result up to the goal. No term is added for this.

A mechanism that a SHACL shape implements produces the report by itself. `augmentation_check.py` runs each such mechanism in
the fixture over its artefact and keeps the report that the engine returns, plus the two links and a
timestamp. A mechanism that is a script needs a wrapper that writes the same form, or a person writes
the report by hand. The fixture has one of each.

A SWRL rule cannot find the newest report, because SWRL has no maximum and no negation. So the
SWRL forms of the groups `truth_from_report` and `validity_from_report` read `gsnaug:currentReport`, a link from an artefact or a part to the
newest report of each mechanism over it that is not struck. The derivation
`queries/derivations/RL-AUG-current_report.rq` sets the link from the reports in the graph, and removes a
link that no longer holds. Run it after each new report and before a reasoner reads the case. A
writer of reports can also set the link itself. A graph without the link gives no value under
the SWRL forms. `gsnaugsh:CurrentReportShape` reports a link that names something other than a
report over its subject. The SPARQL twins do not read the link.

The SPARQL twins carry two guards that the SWRL rules do not, in the way the core rule `RL-GSN-solution_propagation_true` does. The
guards are not in the SWRL, and each twin deletes the old truth value before it writes the new one.
The newest-report guard reads `prov:generatedAtTime`: a report counts only while no report from the
same mechanism over the same target is later, so a re-run retires the run before it and the history
stays in the graph. The composition guard, on `RL-AUG-conforming_report_confirms_solution` and `RL-AUG-conforming_part_report_confirms_solution` only: a conforming report confirms the
solution only while no current report over the artefact, or over a part of it that counts for the
solution, fails. One failing check
is enough, two mechanisms that disagree do not make the rules alternate, and no solution ends up both
true and not true. A report without a timestamp is never retired and retires nothing;
`gsnaugsh:ReportTimestampShape` warns about it, and `gsnaugsh:ReportConflictShape` names two reports
from one mechanism over one target that disagree and that no timestamp puts in order. A report with
`prov:invalidatedAtTime` or `prov:wasInvalidatedBy` is struck: the rules skip it and it retires nothing,
so the report before it counts again. That is how a run that was wrong is taken out of the derivation
without deleting it, and `gsnaugsh:ReportInvalidationShape` warns when the strike names no activity. A
report without the two PROV links is ignored.

## PROV-O

Three properties are subproperties of PROV rather than bare PROV terms:

| Term | PROV anchor |
| :--- | :--- |
| `generatedBy` | `prov:wasAttributedTo` — the person |
| `generatedWith` | `prov:wasAttributedTo` — the tool, as a `prov:SoftwareAgent` |
| `generatedFrom` | `prov:wasDerivedFrom` |

Subproperties, because bare `prov:wasAttributedTo` cannot tell the author from the tool, because a
domain may be declared on our own term but never restated on a `prov:` one, and because a shape can
then constrain this repository's cases without constraining everyone's PROV.

`storedIn`, `retrievableWith` and `checkedWith` have no PROV anchor and are minted outright: PROV
records what happened, and those three describe future access.

This is why the file carries one axiom whose subject is a `gsn:` term:

```turtle
gsn:Artefact rdfs:subClassOf prov:Entity .
```

Asserted here and never in `ontology/ontogsn-main.ttl` — same call, for the same reason, as the two
`gsn:` axioms in `alignments/ontogsn-align-argo.ttl`. Without it the three subproperties have a domain of
`gsn:Artefact` under superproperties whose domain is `prov:Entity`, and a PROV-aware consumer sees
nothing.

Two more terms are reused as they are, and not minted:

| Term | Use |
| :--- | :--- |
| `prov:wasRevisionOf` | From a revised GSN element to its earlier version, for example a goal with new words. `gsnaug:replaces` is for artefacts only. |
| `schema:url` | On an artefact, the place where its file is found, such as a path. `gsnaug:storedIn` names the system that keeps it. The term stays an annotation property, as OntoGSN-Main declares it. |

## No top-level context subclasses

An earlier version of this vocabulary carried `TopSubjectContext` and `TopObjectContext`, two
subclasses of `gsn:Context` marking the context that names what is claimed and the one that names
what it is claimed of, with two rules deriving `assures` and `requiredBy` from them.

Both classes and both rules are gone. `gsnaug:assures` and `gsnaug:requiredBy` say the same thing
directly, and they work for a case that draws no top-level context at all — which is a conforming
case, since declaring one is GSN best practice but **not normative**. Two ways of saying one fact
also needed a shape to check that they agreed, and the derivation reached the system through
`gsn:refersTo`, whose range is `gsn:Artefact`, so the system a case was about ended up typed as a
piece of evidence. Naming the far ends fixed that as well.

A case that marks its top-level contexts in a diagram loses nothing: the contexts are still ordinary
`gsn:Context` elements, and what they mean is now asserted on the goal.

## Namespaces

| Prefix | Namespace |
| :----- | :-------- |
| `gsnaug:` | `https://w3id.org/OntoGSN/augmentation#` |
| `gsnaugsh:` | `https://w3id.org/OntoGSN/augmentation/shapes#` |
| `gsnaugswrl:` | `https://w3id.org/OntoGSN/augmentation/swrl#` |
| `gsn:` | `https://w3id.org/OntoGSN/ontology#` |
| `prov:` | `http://www.w3.org/ns/prov#` |

## Versioning

`gsnaug:augmentedOntoGSNVersion "1.4.1"` scopes the whole file, and two things in it would not hold
before that release: `gsnaug:instantiatedFrom` assumes an `InstantiationDataReference` may carry
`gsn:refersTo`, and the groups `revise_issue_challenges` and `resolve_issue_defeats` assume `gsn:challenges` reaches the class of target the rule matches.
Re-check this directory whenever that string moves.

Version 0.4.0 renames the two properties that link an artefact to the mechanism that checks it.
They are now `gsnaug:checkableWith` and `gsnaug:checkedWith`, and the old terms are gone. The
changelog names the old terms and gives an update that rewrites data to the new ones.

Version 0.5.0 adds the rules of the group `issue_goal`, and lets a solution name the parts of an artefact it relies on.
No term changes.

Version 0.5.1 makes a part of an artefact an artefact, and widens the composition guard of `RL-AUG-conforming_report_confirms_solution`
and `RL-AUG-conforming_part_report_confirms_solution` to every artefact a solution refers to. No term changes.

Version 0.6.0 adds `gsnaug:currentReport`, which the SWRL forms of the groups `truth_from_report` and `validity_from_report` now read, and the
derivation `RL-AUG-current_report` that sets it. The SPARQL twins of `RL-AUG-conforming_report_confirms_solution` and `RL-AUG-conforming_part_report_confirms_solution` have a faster text with the same
results.

Version 0.7.0 reuses `schema:url` for the location of an artefact and `prov:wasRevisionOf` for the
revision of an element. `RQ-AUG-revision_diff` also finds an issue against an earlier version of a
goal. Two reads are new: `RQ-AUG-element_revisions` and `RQ-AUG-tagged_elements`. No term is
renamed or removed.

Version 0.8.0 gives `gsnaug:tag`, `gsnaug:readsTerm` and `gsnaug:writesTerm` a range. It declares
the two SHACL terms that the rules read on a report, `sh:ValidationReport` and `sh:conforms`. The
header has a version IRI for each release. No term is renamed or removed.
