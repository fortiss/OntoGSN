# The rules of the Augmentation as SPARQL updates

[count]: <> (aug_rule_twins)

Each of the 22 SWRL rules of [`ontogsn-augmentation.ttl`](../../ontogsn-augmentation.ttl) has a
twin in this folder: one SPARQL update with the same name. The twins are for a store with no
reasoner. [`../README.md`](../README.md) describes what the rules do, and
[`../HOW-TO.md`](../../HOW-TO.md) shows how to run them.

Each file starts with one line that tools read: the name of the rule (`# name:`). The name is
the `rdfs:label` of the SWRL rule. A file holds no other comment.

The updates with no SWRL rule are in [`../derivations/`](../derivations/README.md).

## How a twin differs from its rule

A SWRL rule and its twin state the same rule. SWRL only adds facts, and it cannot test that a
fact is absent. A SPARQL update can remove a fact, and it can test for absence. So a twin can
do something that its rule cannot.
[`ontology/queries/rules/README.md`](../../../ontology/queries/rules/README.md) describes the
kinds of difference and the three levels, and what each difference means if you run the SWRL
rule in a reasoner.

[count]: <> (aug_rule_twins_exact aug_rule_twins_retracting aug_rule_twins_guarding)

Of the twins, 5 draw exactly the conclusions of their rule, 12 have a retraction and 11 have a
guard. No twin has node content, because no rule of the Augmentation makes a node.

| Group | What its twins do, and the rule does not |
| :--- | :--- |
| `truth_from_report`, `validity_from_report` | A twin finds the newest report of each mechanism by itself, and it leaves out a struck report. The SWRL rule reads the link `gsnaug:currentReport`, which the derivation `RL-AUG-current_report` sets. A twin that confirms the truth also makes sure that no current report over the artefact or its parts fails. Each twin of `truth_from_report`, and each twin that writes `false` for the validity, deletes the old value first. A twin that confirms the validity writes only to a solution with no value of `gsn:valid`. |
| `issue_goal` | A twin writes the statement and the contexts only to a goal that has none, so a text that a person wrote stays. |
| `resolve_issue_defeats` | A twin deletes the old value of `gsn:defeated` before it writes `true`. |
| `validity_propagation` | A twin that writes `gsn:valid false` deletes the old value first. The two twins that hand down a context draw exactly the conclusions of their rules. |

## The rules

The design record states the differences of each twin with `gsndesign:differsBy`.
`development/dev_tools/prov_inventory.py` derives them from the text of the update and from
the text of the rule in `development/design/ontogsn-augmentation-design.ttl`.
`development/dev_tools/doc_counts.py` writes this table from the record. Do not edit it by hand.

[table]: <> (augmentation_rule_twins)

| Rule and its SPARQL update | Name | Group | Level | Differs by |
| :--- | :--- | :--- | :--- | :--- |
| [`RL-AUG-part_inherits_checkable_with`](RL-AUG-part_inherits_checkable_with.rq) | Part Inherits Checkable With |  | exact | none |
| [`RL-AUG-issue_goal_context`](RL-AUG-issue_goal_context.rq) | Issue Goal Context | `issue_goal` | narrower | guard |
| [`RL-AUG-issue_goal_context_from_solution`](RL-AUG-issue_goal_context_from_solution.rq) | Issue Goal Context From Solution | `issue_goal` | narrower | guard |
| [`RL-AUG-issue_goal_statement`](RL-AUG-issue_goal_statement.rq) | Issue Goal Statement | `issue_goal` | narrower | guard |
| [`RL-AUG-resolve_issue_defeats_goal`](RL-AUG-resolve_issue_defeats_goal.rq) | Resolve Issue Defeats Goal | `resolve_issue_defeats` | close | retraction |
| [`RL-AUG-resolve_issue_defeats_solution`](RL-AUG-resolve_issue_defeats_solution.rq) | Resolve Issue Defeats Solution | `resolve_issue_defeats` | close | retraction |
| [`RL-AUG-revise_issue_challenges_goal`](RL-AUG-revise_issue_challenges_goal.rq) | Revise Issue Challenges Goal | `revise_issue_challenges` | exact | none |
| [`RL-AUG-revise_issue_challenges_solution`](RL-AUG-revise_issue_challenges_solution.rq) | Revise Issue Challenges Solution | `revise_issue_challenges` | exact | none |
| [`RL-AUG-conforming_part_report_confirms_solution`](RL-AUG-conforming_part_report_confirms_solution.rq) | Conforming Part Report Confirms Solution | `truth_from_report` | narrower | guard, retraction |
| [`RL-AUG-conforming_report_confirms_solution`](RL-AUG-conforming_report_confirms_solution.rq) | Conforming Report Confirms Solution | `truth_from_report` | narrower | guard, retraction |
| [`RL-AUG-failing_part_report_refutes_solution`](RL-AUG-failing_part_report_refutes_solution.rq) | Failing Part Report Refutes Solution | `truth_from_report` | narrower | guard, retraction |
| [`RL-AUG-failing_report_refutes_solution`](RL-AUG-failing_report_refutes_solution.rq) | Failing Report Refutes Solution | `truth_from_report` | narrower | guard, retraction |
| [`RL-AUG-conforming_part_report_validates_solution`](RL-AUG-conforming_part_report_validates_solution.rq) | Conforming Part Report Validates Solution | `validity_from_report` | narrower | guard |
| [`RL-AUG-conforming_report_validates_solution`](RL-AUG-conforming_report_validates_solution.rq) | Conforming Report Validates Solution | `validity_from_report` | narrower | guard |
| [`RL-AUG-failing_part_report_invalidates_solution`](RL-AUG-failing_part_report_invalidates_solution.rq) | Failing Part Report Invalidates Solution | `validity_from_report` | narrower | guard, retraction |
| [`RL-AUG-failing_report_invalidates_solution`](RL-AUG-failing_report_invalidates_solution.rq) | Failing Report Invalidates Solution | `validity_from_report` | narrower | guard, retraction |
| [`RL-AUG-invalid_context`](RL-AUG-invalid_context.rq) | Invalid Context | `validity_propagation` | close | retraction |
| [`RL-AUG-invalid_context_scope_goal`](RL-AUG-invalid_context_scope_goal.rq) | Invalid Context Scope Goal | `validity_propagation` | exact | none |
| [`RL-AUG-invalid_context_scope_strategy`](RL-AUG-invalid_context_scope_strategy.rq) | Invalid Context Scope Strategy | `validity_propagation` | exact | none |
| [`RL-AUG-invalid_context_solution`](RL-AUG-invalid_context_solution.rq) | Invalid Context Solution | `validity_propagation` | close | retraction |
| [`RL-AUG-invalid_support`](RL-AUG-invalid_support.rq) | Invalid Support | `validity_propagation` | close | retraction |
| [`RL-AUG-uninstantiated_invalid`](RL-AUG-uninstantiated_invalid.rq) | Uninstantiated Invalid | `validity_propagation` | close | retraction |
