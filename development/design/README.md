# OntoGSN-Design

The record of **why** OntoGSN says what it says: which passage of the GSN Community
Standard v3 each axiom came from, what was decided, the reasoning, and what the axiom said
at the time. PROV-O is the backbone; `gsndesign:` adds only the terms PROV-O has no room for.

[count]: <> (decisions passages rationales statements)

| File | Role |
| :--- | :--- |
| `ontogsn-design.ttl` | the vocabulary. Hand-written. |
| `ontogsn-design-data.ttl` | the record — 989 decisions, 320 passages, 284 rationales, 926 statements. **Source of truth**, edited by hand. |
| `ontogsn-design-coverage.ttl` | the statements of the standard that the record is measured against, each with its kind and the passages that quote it. **Source of truth**, edited by hand. See [Coverage of the standard](#coverage-of-the-standard). |
| `ontogsn-design-inventory.ttl` | requirements, competency questions, stored queries, build chains. **Generated**, rebuilt by `development/dev_tools/prov_inventory.py`. |
| `Design Documentation.xlsx` | a human-readable view of the record. **Generated**, never read back. |
| `requirements.csv` | the initial requirements R1 to R7. Hand-maintained; read by `development/dev_tools/prov_inventory.py`, with the registries of the queries, `ontology/queries/registry.csv` and `augmentation/registry.csv`. |
| `Graffoo Diagram.drawio` | the editable source of the Graffoo diagrams of the ontologies. Hand-maintained; `development/dev_tools/graffoo_check.py` compares it with the files that it draws. |
| `Graffoo Diagram OntoGSN-Main.svg`, `Graffoo Diagram OntoGSN-Main compact.svg` | Core GSN and the four extensions on one portrait page, in the proportion of A4 and in a lower, compact form. **Generated**, rebuilt by `development/dev_tools/graffoo_combined.py`, which also compares them with the five pages of `Graffoo Diagram.drawio` that they combine. |
| `Graffoo Diagram OntoGSN-Augmented.svg` | the Augmentation on one page with four panels: artefact provenance, roles, issues and links. It has the text sizes of the compact page of OntoGSN-Main, and it is 1248 units wide against 1340. **Generated**, rebuilt by `development/dev_tools/graffoo_augmented.py`, which also compares it with the page "OntoGSN-Augmented" of `Graffoo Diagram.drawio`. |

`ontogsn.ttl` does **not** `owl:imports` any of this. It would drag roughly two thousand
design-record individuals into the ABox of every reasoner run over an assurance case.

## How an axiom is identified

Two roles are kept apart, because conflating them is what broke the earlier attempts.

| Role | Mechanism |
| :--- | :--- |
| **Identity** — which axiom a record is *about*, across re-saves | `gsndesign:structuralKey`: the blank-node-free `(subject, predicate, object)` key from `development/dev_tools/ttl_model.py` and `development/dev_tools/shapes_model.py` |
| **Evidence** — what it said when the decision was taken | `gsndesign:statementText` + `gsndesign:statementChecksum` (`sha1[:8]`) |

Verbatim text cannot be identity. Whitespace, operand order and blank-node ids
(`_:genid83`) all change on re-save, and a namespace move once invalidated every record in
the design document. Structural keys survive all three. This is why neither RDF-star nor
`owl:Axiom` reification is used — see `development/dev_tools/README.md` for the full argument.

`gsndesign:aboutTerm` and `gsndesign:mentionsTerm` are a third, weaker thing: direct IRI links
into the ontology, so the two graphs can be joined in SPARQL. They name a **term**, never a
triple, so they are one-to-many and cannot distinguish two statements about the same
subject. They are a convenience for finding candidates, not the identity mechanism. Treat a
mismatch as a hint to look, never as evidence of drift.

## How a stored query reaches the ontology

[count]: <> (recorded_queries)

The 165 stored queries are `gsndesign:Query`, carry `gsndesign:formalism gsndesign:SPARQL`, and
hold their own text verbatim in `gsndesign:queryText` — the counterpart of
`gsndesign:statementText`, and evidence in the same way. Identity is the ID of the query,
which is its file name and its `rdfs:label`. `gsndesign:path` says where the file is, a
`skos:hiddenLabel` keeps each ID that the ID replaced, and `gsndesign:fileChecksum` detects a change.

Two links tie a query back to the ontology, and they are deliberately different strengths.

[count]: <> (_ queries_resting recorded_queries axioms_rested_on)

| Link | Strength | Coverage |
| :--- | :--- | :--- |
| `gsndesign:translatesStatement` | exact — this query *is* that axiom, re-expressed | the 61 rule queries, joined on the rule's name |
| `gsndesign:restsOnStatement` | derived — the axiom declaring a term the query names | 145 of 165 queries, 61 distinct axioms |

A rule query and its SWRL rule state the same rule, but the query can do two things that SWRL
cannot. `gsndesign:differsBy` records them: `gsndesign:Retraction`, where the query deletes the
old value of a flag, and `gsndesign:Guard`, where it draws its conclusion only if a stated fact
is absent. `prov_inventory.py` derives both from the text of the query, and
`ontology/queries/rules/README.md` lists them for each rule.

Both links point at a `gsndesign:StatementRecord`, so one further hop reaches the design decision,
its rationale and the passage of the standard. That is the chain the queries were missing:

```sparql
# Which passage of the standard is this SPARQL update ultimately carrying out?
SELECT ?query ?rule ?clause WHERE {
    ?q a gsndesign:Query ; rdfs:label ?query ; gsndesign:translatesStatement ?st .
    ?st gsndesign:ruleName ?rule ; prov:wasGeneratedBy/prov:used/gsndesign:clause ?clause .
}
```

[count]: <> (queries_resting_on_nothing augmentation_queries_resting_on_nothing)

`restsOnStatement` is the *declaring* axiom only — `Goal a Class`, not every restriction
ever written about goals. Linking a query to all of those would produce a few thousand
edges that say nothing. 20 queries rest on nothing, and each for a real reason, not a
gap in the record. `WQ-GSN-delete_element_and_its_links.rq` names no `gsn:` term at all,
because it deletes by identifier. The other 19 are queries and derivations of the Augmentation
that name only `gsnaug:` and other non-`gsn:` terms, and this record holds no axiom about them.

SPARQL sits in `gsndesign:Formalism` alongside OWL, SWRL, SHACL and RDF, but it is the odd
one out: the others say what an axiom is written in, this one says what a *question about a
case* is written in. A query therefore has no source passage and generates no statement of
its own. That is also why `gsndesign:formalism` carries no `rdfs:domain` — it applies to both
a decision and a query, and asserting either as the domain would make a reasoner type the
other as it.

Twenty-one decisions carry `gsndesign:SPARQL` themselves. Seven record a convention of every
stored query (`dd-1101` to `dd-1105`, `dd-1131` and `dd-1132`), for example that a query names
an element by its identifier, or that the ID of a query is its file name.
Fourteen record a choice in one query or in the SPARQL update of a rule (`dd-1116` to
`dd-1129`), for example that `RQ-GSN-element_status_flags.rq` returns one row for each flag.
Such a decision has a rationale, no source passage and no statement. The text that it is about
is the `gsndesign:queryText` of the query.

A query file itself holds no comment about its design. A description of a query is in the
README of its folder, and the reason for a choice is a decision here.

## Why a decision is an Activity

[count]: <> (decisions_for_nothing decisions)

`gsndesign:DesignDecision ⊑ prov:Activity`, not `prov:Entity`. It `prov:used` the passages it
rested on and `prov:generated` the statement it produced — so a decision to represent
**nothing** is still well-formed: it simply generated nothing. 135 of the 989 decisions are
of that kind, and PROV-O has no notion of an entity that deliberately does not exist.

That also makes the decision the natural home for the rationale, because the decision *is*
the mapping between a passage and the axiom it produced. The mapping is reachable as a node
from either end:

```turtle
gsndesign:st-0110
    prov:wasDerivedFrom gsndesign:src-0043 ;
    prov:qualifiedDerivation [ a prov:Derivation ;
        prov:entity gsndesign:src-0043 ;
        prov:hadActivity gsndesign:dd-0110 ] .
```

From a statement, follow the derivation to the activity; from a passage, follow the
decisions that used it. One hop either way reaches `gsndesign:hasRationale`.

## The deliberate `(none)`

`gsndesign:noSourceRecorded` and `gsndesign:noRationaleRecorded` distinguish *"checked, there
is none"* from *"nobody has looked yet"*, which is the absence of both the flag and the
value. The design document conflated the two — 137 cells said `(none)` and 347 were blank
for the same meaning — and the distinction is worth keeping.

## Coverage of the standard

`ontogsn-design-coverage.ttl` lists each statement of the GSN Community Standard v3 in the
scope below. With the record, it gives two measures, and
`development/dev_tools/coverage_check.py` computes both.

| Measure | Question | Direction |
| :--- | :--- | :--- |
| Completeness | Does each normative statement of the standard have a design decision? | From the standard to the ontology |
| Faithfulness | Does each axiom and each rule cite a passage of the standard? | From the ontology to the standard |

### The rule for a statement

Follow this rule when you add or change a statement of the list. `coverage_check.py` fails
on a statement that breaks the part of the rule that a script can test.

| Part of the rule | Content |
| :--- | :--- |
| Scope | Part 0 (pages 10 to 15), Part 1 (pages 16 to 56) and the Glossary (page 128). The front matter, Part 2, the annexes and the references are outside the scope. |
| Unit | One sentence. |
| Lists | If one item of a list has a sentence of its own, or is a term with its meaning, each item is a unit. In every other list, the sentence that introduces the list is one unit together with its items. |
| Text that is no unit | A heading, a caption, the table of contents, a running head, the name of a table row, and the text inside a figure. |
| Symbols | The picture of a symbol in a table is no unit. The definition next to the picture is the unit. |
| Figures | A figure is a unit only if it states a rule that no sentence states. The first pass found no such figure. |
| Identifier | `gsndesign:std-0001` and so on, in the order of the standard. An identifier never changes. A new statement gets the next free number. |
| Clause | `gsndesign:clause` is the numbered paragraph (`1:2.1.2`), the table (`Table 1:2-1`) or the entry of the glossary (`Glossary: Claim`). A footnote has the clause of its mark. |
| Page and position | `gsndesign:page` is the page on which the statement starts. `gsndesign:ordinal` is the position of the statement in its clause. |
| Section | `gsndesign:section` is the section of the record that holds the clause. Clause 1:1 counts with Core GSN, and the Glossary counts with Part 0. |
| Text | `gsndesign:quotedText` has the wording of the PDF. A list is on one line, with `•` before each item. A footnote mark is left out. |
| Passages | `gsndesign:quotedIn` names each passage of the record that quotes the statement, in whole or in part. A sentence that is only similar is no quote. |
| Words of a passage | A passage holds `gsndesign:quotedText` only if its words are not the sum of its statements: a part of a sentence, text that no statement holds, or text outside the scope. Otherwise its words are its statements, in the order of the standard, and each run of one clause starts with the name of that clause. Headings, row names, clause numbers and the mark `(...)` do not count. |
| Repetition | `gsndesign:restates` names a statement in another place of the standard that says all that this statement says: the same thing, or the same thing and more. A statement that is only related, or that says more than the other statement, gets no link. Both statements are normative. The link goes to a statement with a status of its own, and a statement has one link at most. |

Each statement has one kind, in `gsndesign:statementKind`.

| Kind | A statement has this kind if it | Usual wording |
| :--- | :--- | :--- |
| Requirement | Obliges, forbids or recommends. | "shall", "must", "should", "cannot", "needs to", "is not permitted", "preferred" |
| Permission | Allows something, or says that something is optional or not necessary. | "may", "can", "could", "permitted connections are", "optional" |
| Definition | Says what a term, a symbol or a structure is or means. | "is", "presents", "indicates", "is taken to be" |
| Informative | Explains, gives an example, describes a figure, or points to another place. | "Figure 1:2-1 shows", "This section", "For example" |

A requirement, a permission and a definition are normative. These rules decide a doubt:

| Case | Rule |
| :--- | :--- |
| A sentence with two parts | The stronger part gives the kind: a requirement before a permission, and a permission before a definition. |
| "can" and "may" | The sentence is a permission if it allows the user to do something that the notation leaves open. It is a definition if it says what an element is for. It is informative if it only says that something is possible. |
| A sentence about a figure | It is informative if it says what the figure shows. It is a definition if it says what the structure means. |
| Part 0 | The standard calls Part 0 informative and Part 1 normative. The kind follows the wording in both parts, and each table has a row for Part 1 alone. |
| The modal verb | `gsndesign:modalVerb` holds the modal verb that carries the kind of a requirement or of a permission. It is absent if no modal verb carries the kind. |
| A kind that stays in doubt | Give the statement the most likely kind, and say in a `skos:editorialNote` what the other kind is. |

### The status of a normative statement

The status is derived from the decisions that use a passage of the statement. It is not stored.

| Status | Condition |
| :--- | :--- |
| Represented | At least one live decision uses a passage that quotes the statement, and that decision is not a decision to represent nothing. |
| Deliberately not represented | Each live decision that uses such a passage is a decision to represent nothing (`gsndesign:NoFormalism`). |
| No decision | No passage quotes the statement, or only retired decisions use the passage. |
| Represented through another statement | The statement has no decision, and it restates a statement that is represented. |
| Deliberately not represented through another statement | The statement has no decision, and it restates a statement that is deliberately not represented. |

A passage is coarser than a statement. If a passage quotes several normative statements, read
it with its decisions. If the derived status of a statement is wrong, set
`gsndesign:coverageOverride` to the right status, and say why in a `skos:note`.

The standard says some things in more than one place, and the record cites one of them. The
last two rows keep such a statement apart from a statement with a decision of its own. The
link does not chain: only the decisions and the override of the restated statement count.

A represented statement has one or more forms, from the decisions of its passages. A statement
that is represented through another statement has the forms of that statement.

| Form | Condition |
| :--- | :--- |
| Axiom | An OWL decision that did not produce an annotation. |
| Rule | A SWRL decision. |
| Shape | A SHACL decision. |
| Annotation only | Each decision produced an annotation: a label, a definition, a note, a rendering, a section tag, or the declaration or the domain of an annotation property. A reasoner reads none of these. |

### The numbers

[count]: <> (standard_statements normative_statements informative_statements)

The list holds 487 statements. 358 of them are normative, and 129 are informative.

[count]: <> (passages_quoting passages passages_outside_scope)

302 of the 320 passages of the record quote a statement of the scope. The other 18 passages
quote the front matter or Part 2, and the list gives the reason for each one.

[count]: <> (coverage_overrides statements_in_doubt)

A person set the status of 9 statements, and 37 statements have a kind in doubt.

[count]: <> (statements_restating statements_through)

26 statements restate another statement, and 25 of them have no decision of their own.

The first table gives the completeness. "Represented, sum" adds the statements that are
represented through another statement to "Represented". "Decided" is each statement that is
not in "No decision".

[table]: <> (coverage_by_section)

| Section | Normative statements | Represented | Represented through another statement | Represented, sum | Deliberately not represented | Deliberately not represented through another statement | No decision | Represented, share | Represented, sum, share | Decided, share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Part 0 and Glossary | 40 | 23 | 4 | 27 | 13 | 0 | 0 | 57.5 % | 67.5 % | 100.0 % |
| Core GSN | 84 | 54 | 11 | 65 | 18 | 1 | 0 | 64.3 % | 77.4 % | 100.0 % |
| Argument Pattern Extension | 59 | 39 | 1 | 40 | 18 | 1 | 0 | 66.1 % | 67.8 % | 100.0 % |
| Modular Extension | 108 | 41 | 2 | 43 | 64 | 0 | 1 | 38.0 % | 39.8 % | 99.1 % |
| Confidence Argument Extension | 25 | 16 | 2 | 18 | 7 | 0 | 0 | 64.0 % | 72.0 % | 100.0 % |
| Dialectic Extension | 42 | 28 | 2 | 30 | 11 | 1 | 0 | 66.7 % | 71.4 % | 100.0 % |
| Part 1 | 318 | 178 | 18 | 196 | 118 | 3 | 1 | 56.0 % | 61.6 % | 99.7 % |
| All | 358 | 201 | 22 | 223 | 131 | 3 | 1 | 56.1 % | 62.3 % | 99.7 % |

The second table gives the forms of the statements in "Represented, sum". A statement with
several forms counts in each form.

[table]: <> (coverage_forms)

| Section | Represented, sum | As an axiom | As a rule | As a shape | As an annotation only |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Part 0 and Glossary | 27 | 18 | 8 | 4 | 3 |
| Core GSN | 65 | 44 | 23 | 9 | 3 |
| Argument Pattern Extension | 40 | 21 | 2 | 6 | 19 |
| Modular Extension | 43 | 17 | 17 | 4 | 15 |
| Confidence Argument Extension | 18 | 10 | 7 | 0 | 2 |
| Dialectic Extension | 30 | 11 | 10 | 0 | 11 |
| Part 1 | 196 | 103 | 59 | 19 | 50 |
| All | 223 | 121 | 67 | 23 | 53 |

The third table gives the faithfulness. Its unit is one live decision that produced a statement
record. The unit is not an axiom of `ontogsn.ttl`: one axiom can have several decisions. A
decision with no passage has `gsndesign:noSourceRecorded`, and it is an interpretation of the
ontology, not text of the standard.

[table]: <> (coverage_faithfulness)

| Decisions that produced | Decisions | Cite a passage | No passage: interpretation | Not examined | Cite a passage, share |
| :--- | ---: | ---: | ---: | ---: | ---: |
| OWL axioms | 215 | 185 | 30 | 0 | 86.0 % |
| SWRL rules | 62 | 55 | 7 | 0 | 88.7 % |
| OWL axioms and SWRL rules | 277 | 240 | 37 | 0 | 86.6 % |
| OWL annotations | 349 | 290 | 59 | 0 | 83.1 % |
| OWL and SWRL, with the annotations | 626 | 530 | 96 | 0 | 84.7 % |
| SHACL shapes | 188 | 21 | 167 | 0 | 11.2 % |

Three limits apply to these numbers.

| Limit | Meaning |
| :--- | :--- |
| One person classified the statements. | A second reader can give a statement another kind. The notes in the list mark the kinds in doubt. |
| A status says that a decision exists. | It does not say how much of the statement the axiom, the rule or the shape captures. |
| "No decision" is a statement about the record. | The ontology can represent the content through a decision that cites another statement. `gsndesign:restates` links the two statements only if the other statement says all that this statement says. |

### Asking the list things

```sparql
# Which normative statements does no passage of the record quote?
SELECT ?statement ?clause ?text WHERE {
    ?statement a gsndesign:StandardStatement ;
               gsndesign:statementKind ?kind ;
               gsndesign:clause ?clause ;
               gsndesign:quotedText ?text .
    FILTER (?kind != gsndesign:kind-informative)
    FILTER NOT EXISTS { ?statement gsndesign:quotedIn ?passage }
}
```

```sparql
# Which statements restate another statement, and what does the other statement say?
SELECT ?statement ?clause ?other ?otherClause ?otherText WHERE {
    ?statement gsndesign:restates ?other ;
               gsndesign:clause ?clause .
    ?other gsndesign:clause ?otherClause ;
           gsndesign:quotedText ?otherText .
}
```

```sparql
# Which decisions rest on a requirement with "shall"? Load the list and the record.
SELECT ?clause ?text ?decision WHERE {
    ?statement gsndesign:modalVerb "shall" ;
               gsndesign:clause ?clause ;
               gsndesign:quotedText ?text ;
               gsndesign:quotedIn ?passage .
    ?decision prov:used ?passage .
}
```

## Running it

```bash
python development/dev_tools/prov_check.py                # what has drifted
python development/dev_tools/prov_check.py --strict       # exit 1 if anything needs a human
python development/dev_tools/prov_inventory.py              # rebuild the inventory
python development/dev_tools/prov_to_workbook.py          # rebuild Design Documentation.xlsx
python development/dev_tools/coverage_check.py            # how the record covers the standard
python development/dev_tools/coverage_check.py -v         # also the statements to look at
```

The record began life as a hand-maintained spreadsheet, `OntoGSN Design Document.xlsx`,
and was imported once by `development/dev_tools/prov_migrate.py`. Both are gone: the graph is the source of
truth now, and `Design Documentation.xlsx` is generated *from* it rather than into it. The
import is in the history if it is ever needed again (`git log -- development/dev_tools/prov_migrate.py`),
but re-running it against an edited spreadsheet would renumber the deduplicated passages
and rationales and orphan every reference made since.

## Asking it things

```sparql
PREFIX gsndesign: <https://w3id.org/OntoGSN/design#>
PREFIX prov:    <http://www.w3.org/ns/prov#>
PREFIX gsn:     <https://w3id.org/OntoGSN/ontology#>

# Why does the ontology say anything at all about gsn:Solution?
SELECT ?clause ?passage ?why WHERE {
    ?statement gsndesign:mentionsTerm gsn:Solution ;
               prov:wasGeneratedBy ?decision .
    ?decision  prov:used ?src ; gsndesign:hasRationale ?rationale .
    ?src       gsndesign:clause ?clause .
    # the words of the passage, or of the statements that it quotes: load the list too
    { ?src gsndesign:quotedText ?passage }
    UNION
    { ?std gsndesign:quotedIn ?src ; gsndesign:quotedText ?passage }
    ?rationale gsndesign:rationaleText ?why .
}
```

```sparql
# What did we decide NOT to model, and why?
SELECT ?key ?why WHERE {
    ?decision gsndesign:formalism gsndesign:NoFormalism ;
              gsndesign:positionKey ?key ;
              gsndesign:hasRationale/gsndesign:rationaleText ?why .
}
```

```sparql
# Which passages of the standard carry the most weight?
SELECT ?clause (COUNT(?decision) AS ?axioms) WHERE {
    ?decision prov:used ?src . ?src gsndesign:clause ?clause .
} GROUP BY ?clause ORDER BY DESC(?axioms)
```

## Namespaces

| Prefix | Namespace |
| :----- | :-------- |
| `gsndesign:` | `https://w3id.org/OntoGSN/design#` |
| `gsn:` | `https://w3id.org/OntoGSN/ontology#` |
| `gsnsh:` | `https://w3id.org/OntoGSN/shapes#` |
| `prov:` | `http://www.w3.org/ns/prov#` |
