# Contributing

Thank you for taking an interest in OntoGSN. This repository holds the core ontology in Turtle (TTL) format, and the tooling needed for automatically deriving other serializations (JSON-LD, RDF/XML) and versions (separated by section, and `pruned` and `skeletal` versions).

All contributions need to have an issue and a corresponding pull request (PR). 

We welcome the following contributions, ordered by priority:
1. Case-based augmentations and extensions of OntoGSN;
2. Non-normative augmentations and extensions from the GSN community papers;
3. Alignments with external ontologies and other assurance case standards;
4. Improvements or comments with respect to the interpretation of the GSN standard (v3) in OntoGSN-Main.

Any modifications to the URLs (e.g., W3ID permalink), the website (`./docs`), existing design-record information (`./development/design`) or the auto-generated files (e.g., `.jsonld`, `.rdf`) in underived ways, will be rejected.

## Setup

- **Prerequisite**: Install Python 3.12+
- Install the requirements: `pip install -r development/dev_tools/requirements.txt -c development/dev_tools/constraints.txt`
- Enable the pre-commit checks: `git config core.hooksPath development/dev_tools/hooks`

Note: The pre-commit hook ensures that any change is also propagated to the derived files, by refusing commits where the derivations deviate. It runs only the checks your commit affects, so it usually costs a second or two. `git commit --no-verify` bypasses it.

## Augmenting the ontology

If you wish to add an augmentation to OntoGSN, please create a separate ontology under `./augmentations`. Make sure that the ontology imports OntoGSN-Main and links to it.

## Adding or changing an axiom

The `ontology/ontogsn-main.ttl` is the core file containing the axioms. Every axiom in the ontology has a design decision recorded against it: which passage of the GSN Community Standard v3 it came from, and why it is interpreted in such a way in OntoGSN-Main. Before making a change to any axiom, please review its design decision.

If you are adding an axiom, add the reasoning using `python development/dev_tools/prov_add.py --write`. If you are modifying an existing axiom, add your comment to the design decision. If you are *removing* an axiom, retire its decision rather than deleting it.

A list of the statements of the standard shows which statements have a decision. If a decision gets a passage or loses one, run `python development/dev_tools/coverage_check.py`. The section ["Coverage of the standard"](development/design/README.md#coverage-of-the-standard) of `development/design/README.md` gives the rule for that list.

## Adding a query or a rule

The file name of a stored query or a rule is its ID, and each file has a row in the registry of its component. The section ["The ID of a query or a rule"](development/dev_tools/README.md#the-id-of-a-query-or-a-rule) of `development/dev_tools/README.md` gives the form of the ID, the folder of the file and the columns of the registry.

To ask for a query or a rule, open an issue with the form "New query" or "New rule". The forms are in `.github/ISSUE_TEMPLATE/`, and they ask for the fields that `development/dev_tools/new_query.py` needs.

## Run checks

```bash
python development/dev_tools/check_all.py
```

Local checks ensure that everything is current and consistent: derived serializations, the shapes files of the sections, the stored queries, and the design record. CI runs the same thing with `--strict` on every push and pull request; if it passes locally, it will pass there.

## How to generate derivations

| If you change... | ...regenerate with |
| :--- | :--- |
| `ontology/ontogsn-main.ttl` | `development/dev_tools/build.py` and `development/dev_tools/build_augmentation.py` |
| `augmentation/ontogsn-augmentation.ttl` or `augmentation/shapes/ontogsn-augmentation-shapes.ttl` | `development/dev_tools/build_augmentation.py` |
| `ontology/shapes/ontogsn-main-shapes.ttl` | `development/dev_tools/build_augmentation.py` |
| anything in `ontology/queries/` | `development/dev_tools/query_check.py` |
| `development/design/ontogsn-design-data.ttl`, `development/design/requirements.csv` or a registry of the queries | `development/dev_tools/prov_inventory.py` |

`python development/dev_tools/check_all.py --fix` runs the four build scripts of the first three rows, corrects the counts in the READMEs and the website pages with `development/dev_tools/doc_counts.py`, and then runs every check. With `--verify`, it also runs the scripts of the last two rows.

Commit the regenerated files alongside your change. Never hand-edit a generated file.

The website reports in `docs/documentation/` and `docs/evaluation/` are generated too, but you do not regenerate them. When your change reaches `main`, CI regenerates them and opens a pull request.

## The website

[`docs/`](docs/) is the source of <https://fortiss.github.io/OntoGSN/>, hosted on Github Pages. Note: `docs/` is required by GitHub.

## Licensing

By contributing you agree that your contribution is licensed on the same terms as the rest of the repository: [CC BY 4.0](LICENSE) for the ontology, shapes, queries and design record, and [Apache 2.0](development/dev_tools/LICENSE-CODE) for the Python. The Apache licence covers every script in the repository, not only the ones under `development/dev_tools/` — `development/dev_tools/build.py`, `development/dev_tools/build_augmentation.py` and `development/dev_tools/variants.py` are the same tooling, kept next to the files they generate.
