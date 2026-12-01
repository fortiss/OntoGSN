# OntoGSN Design Record

The record of **why** OntoGSN says what it says: which passage of the GSN Community
Standard v3 each axiom came from, what was decided, the reasoning, and what the axiom said
at the time. PROV-O is the backbone; `gsndesign:` adds only the terms PROV-O has no room for.

[count]: <> (decisions passages rationales statements)

| File | Role |
| :--- | :--- |
| `ontogsn-design.ttl` | the vocabulary. Hand-written. |
| `ontogsn-design-data.ttl` | the record — 971 decisions, 297 passages, 264 rationales, 923 statements. **Source of truth**, edited by hand. |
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
**nothing** is still well-formed: it simply generated nothing. 120 of the 971 decisions are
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

## Running it

```bash
python development/dev_tools/prov_check.py                # what has drifted
python development/dev_tools/prov_check.py --strict       # exit 1 if anything needs a human
python development/dev_tools/prov_inventory.py              # rebuild the inventory
python development/dev_tools/prov_to_workbook.py          # rebuild Design Documentation.xlsx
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
    ?src       gsndesign:clause ?clause ; gsndesign:quotedText ?passage .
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
