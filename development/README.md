# Development

Everything in this folder is for the people and agents who maintain OntoGSN. You do not need any of it to use the framework.

| Folder | Contents |
| :--- | :--- |
| `design/` | The design record: why each axiom, shape, rule and query exists, as a PROV-O graph. See [`design/README.md`](design/README.md). |
| `dev_tools/` | The checks and generators that keep the repository consistent. See [`dev_tools/README.md`](dev_tools/README.md). |
| `TODO.md` | Possible improvements to this folder, and known flaws that need a change outside it. |

The build scripts that generate derived files are located next to the files they generate:
`development/dev_tools/build.py`, `development/dev_tools/build_augmentation.py` and `development/dev_tools/variants.py`.

## Names

| Name | What it is | Where |
| :--- | :--- | :--- |
| OntoGSN | The framework, with the four components below. It has a version of its own, for example 2026.12.0. | The repository |
| OntoGSN-Main | The ontology of the GSN Community Standard, with its SHACL shapes, queries and rules. | `ontology/` |
| OntoGSN-Augmentation | The terms that link a case to its evidence, people, issues and system. | `augmentation/` |
| OntoGSN-Alignments | The mappings from OntoGSN-Main to other models of argument. | `alignments/` |
| OntoGSN-Design | The record of why each axiom, shape, rule and query exists. | `development/design/` |

Until v2026.12.0, the name OntoGSN stood for the OntoGSN-Main ontology. Only older design records and CHANGELOG.md entries hold that deprecated reference. `docs/assets/versions/ontogsn-versions.ttl` states the components and their versions.

## AI Usage Policy

Developers can use AI agents to maintain and contribute to this repository. However, all AI-generated content needs to be reviewed by the developers themselves. All contributions need to be traceable to a human developer, even when mediated or created by AI agents; otherwise, they may be rejected without further explanation.

## Texts

All texts (e.g., README's, website content, issues) should be human-readable, without any AI writing patterns. We recommend using the ASD-STE100 Simplified Technical English (STE) standard and tropes.fyi for revising AI-generated content.

| Rule | Detail |
| :--- | :--- |
| A README is as short as possible. | It says what the folder holds, what to load and how to run it. The reason for a design choice goes into the design record. |
| A text has short sentences, the active voice and simple tenses. | Write one fact in one sentence. |
| An ontology file has as few `#` comments as possible. | Add no `#` line to the source or to a shapes file of a component, and `layout_check.py` gates on one. A file in `example/` and a test data file can hold comments that say what a case shows. An annotation such as `rdfs:comment` should only exist when necessary to understand the element. A reason goes into the design record as a `gsndesign:Rationale`. A note on the use goes into the README of the folder. |
| A change of wording goes into the release in progress. | It gets the version numbers of that release, while these versions have no tag. |


To change an annotation of a component, do these steps:

1. Change the text in the Turtle source.
2. Change the statement record of the annotation in the design record: the text, the key, the
   checksum and the decision sentence.
3. Add a fragment file with the item to `development/changelog.d/`. The README of that folder
   gives the format. `release.py prepare` joins the file into the open entry of `CHANGELOG.md`.

The release writes the new `gsndesign:fileChecksum` of the file: `release.py prepare` writes
the checksum of each release node of the three design records. Until then, `record_check.py`
and `prov_check.py` report the checksum as stale, and it does not gate.

The generated files and the record of the stored queries are then stale. Do not regenerate
them: step 3 of "The steps of a release" does that one time for each release.

To see if a change holds the words of annotations only, run
`python development/dev_tools/diff_kind.py`. It ends with the exit code 0 for such a change.

## The layout of a component

The three component folders `ontology/`, `augmentation/` and `alignments/` have one layout. The
layout is frozen since the framework release 2026.12.0, because the redirects at w3id.org, the
tools of this repository and the copies in other repositories name these paths. A folder holds
only the entries of this table.

| Entry | Contents | In |
| :--- | :--- | :--- |
| `README.md` | What the folder holds and how to use it. | All three |
| `ontogsn-<component>.ttl` | The source in Turtle. A person edits this file. The alignments have one more file for each model, `ontogsn-align-<model>.ttl`. | All three |
| `serializations/` | Generated files only: the source in other formats. In `augmentation/`, also the files of Everything, which hold the Augmentation together with OntoGSN-Main. | `ontology/`, `augmentation/` |
| `shapes/` | The SHACL shapes, `ontogsn-<component>-shapes*.ttl`. | `ontology/`, `augmentation/` |
| `queries/` | The stored queries as `.rq` files, with `registry.csv`. The SPARQL forms of the rules are in `queries/rules/`, and the updates with no SWRL form are in `queries/derivations/`. | `ontology/`, `augmentation/` |
| `example/` | Example cases and example data. | `ontology/`, `augmentation/` |
| `catalog-v001.xml` | The local file for each IRI that the source imports. | `augmentation/`, `alignments/` |
| `HOW-TO.md` | The manual of the Augmentation. | `augmentation/` |
| `vendor/` | Copies of the models of other parties. | `alignments/` |

These rules apply to the names:

- The name of an RDF file starts with the prefix of its component: `ontogsn-main`,
  `ontogsn-augmentation` or `ontogsn-align`. A file of Everything in
  `augmentation/serializations/` starts with `ontogsn-everything`. The files in `example/`,
  `vendor/` and `queries/` have names of their own.
- The parts of a file name join with a hyphen, and a name has no number, for example
  `ontogsn-everything-shapes.ttl`. A file with all sections has no section in its name, for
  example `ontogsn-main-shapes.ttl`. A complete file has no scope in its name.
- A file that `development/dev_tools/variants.py` makes on request has a name by the same rules,
  for example `ontogsn-main-pruned-core.ttl`. The repository does not store such a file.
- The folder of OntoGSN-Main is `ontology/`, as its IRI is `https://w3id.org/OntoGSN/ontology`. A
  folder `main/` has the name of the branch `main`, and git then cannot tell the two apart.
- The design record stays in `development/design/`.

`development/dev_tools/layout_check.py` makes sure that the folders agree with this section, and
it gates. A change of the layout is a change of this section, of that script, of the rules at
w3id.org and of the copies in the Workbench and in the hub. Make such a change only with a
framework release.

The redirects that are live at w3id.org point to the paths of before 2026.12.0. Until the new
rules are live, 4 files have a copy at their old path, for example
`ontology/serializations/ontogsn.ttl`. `layout_check.py` writes the copies and keeps each one
equal to its source. Its header says what to delete when the new rules are live.

## Branches

Each change starts on a branch that is not `main`. The branch `main` holds the last release, and
it changes only through a pull request, so that the checks run before the change is on `main`.

| Branch | What it holds | How it reaches `main` |
| :--- | :--- | :--- |
| A work branch, with any other name | Work in progress. Start it from the release branch that the work is planned for, or from `main`. | Work that is planned for a release: merge the branch into the release branch. Work that changes no component file, for example the website or the tooling: open a pull request into `main`. |
| `release/{version}` | The next release of the framework, for example `release/2026.12.0`. The version is the one in `docs/assets/versions/ontogsn-versions.ttl`. | A pull request into `main`, when the release is ready. The merge is the release. |
| `reports/regenerate` | The website reports that the reports workflow proposes. | A pull request into `main`, which the workflow opens and a person merges. |

These rules apply:

- Make no commit on `main`, and push no commit to `main` of `origin`. The hooks `pre-commit` and
  `pre-push` refuse both.
- A change to a component file reaches `main` only through a release branch. The component files
  are the ontology, the shapes, the Augmentation, the alignments and the design record.
- `release.py prepare` runs only on the branch `release/{version}` of the version graph.
- One exception exists: a defect that cannot wait for a pull request, for example a security
  issue. Set `ONTOGSN_ALLOW_MAIN=1` for that one command. Then merge `main` into each open release
  branch.

The hooks apply to one clone. The setting "Require a pull request before merging" for `main`, in
the branch rules of the repository on GitHub, applies the same rule to each clone.

## Releases

The repository has two kinds of version. A component has a semantic version, for example
OntoGSN-Main 1.5.0, and the section "Which number moves" gives its protocol. The framework has a
calendar version of the form `year.month.counter`, for example 2026.12.0. The counter starts at 0
in each month. A release is a new version of the framework, and it holds one version of each
component. `docs/assets/versions/ontogsn-versions.ttl` states which.

The version of the ontology is `owl:versionInfo` in `ontology/ontogsn-main.ttl`. The
kind of change decides the tags of a release:

| Change | Example | Git tag |
| :--- | :--- | :--- |
| A release of the framework | 2026.12.0 | `ontogsn-2026.12.0` |
| A new version of the ontology in that release | 1.5.0 | `v1.5.0`, in addition |
| A new version of the Augmentation in that release | 0.8.0 | `augmentation-v0.8.0`, in addition |
| A change around an unchanged ontology version, before the framework had a version | header metadata, shapes, design record | `v1.3.0+1` |

The Zenodo record 17808330 holds the framework. A release in which a component moves its major
number gets a new version of that record, with the version of the framework as its version. A
release that moves minor or patch numbers only gets no copy. One copy is an exception: the
release that the paper states gets a copy when the paper is submitted. A citation names the
component, and then the framework with its calendar version, for example "OntoGSN-Main
(Version 1.5.0) [Ontology]. In OntoGSN (Version 2026.12.0)". `CITATION.cff` cites the framework.

The tag `augmentation-v{x.y.z}` goes on the same commit as the tag of that release. It is
the target of the Augmentation's `owl:versionIRI`, `https://w3id.org/OntoGSN/augmentation/{x.y.z}`.
At a release of the Augmentation, set `owl:versionIRI`, `owl:priorVersion`, `terms:issued`,
`terms:modified` and `terms:bibliographicCitation` in its header.

A commit that changes no component file, for example a change of the website or the tooling,
needs no tag and no CHANGELOG entry. If something outside this repository must point at that
exact state, create a tag with a build suffix. Examples are the paper, a replication package and
an evaluation run that records the tool versions. Do not move an existing tag to a later commit.

One exception exists: the grace period of a release. For one day after the tags of a release, a
fix of that release keeps the version numbers, and the tags of the release move to the new
commit of `main`. The grace period ends earlier if a copy of the release exists outside the two
remotes, for example a version of the Zenodo record. After the grace period, a fix gets a new
number. The CHANGELOG item of such a fix states its date and that the tags moved.

The DOI `10.5281/zenodo.17808330` resolves to the newest Zenodo copy. After a release that
moves no major number, that copy is older than this repository. The git tag is then the archive of that
release. Until ontology 1.3.0, the record held the ontology, with the version of the ontology.

The repository has two remotes. The work is in `fortiss/OntoGSN`, the remote `origin`.
`Tomas-Bueno-Momcilovic/OntoGSN`, the remote `upstream`, gets an update at each release: push
`main` and the tags of the release to it, after the merge into `main` of `origin`. Between two
releases, `upstream` can be behind `origin`. Do not push a work branch to `upstream`.

### The steps of a release

Do the steps in this order. A step with a check is done when the check passes. The work is on
the branch `release/{version}`, as the section "Branches" states. `release.py` does the steps
that need no decision, and it runs on the machine of the person who starts it.

| # | Step | Who | Check |
| :--- | :--- | :--- | :--- |
| 1 | Set the version of the framework and of each component that moved in `docs/assets/versions/ontogsn-versions.ttl`. Write the CHANGELOG entry of each component, and the cells "Breaking" and "Summary" of its row in `docs/_pages/releases.md` | A person | `version_graph.py --check`, `doc_counts.py --check` |
| 2 | Set the release date of each component that moved to the day of the merge, and write the checksum of each release node | `release.py prepare --date {day}` | `release_check.py` |
| 3 | Regenerate the derived files, the counts and the website reports. This is the one time that a release regenerates them: between two releases, a generated file can be stale | The same command | `check_all.py --strict --release` |
| 4 | Read the diff and commit. Open the pull request from the release branch to `main` of `origin`, and merge it when CI passes | A person | CI on the pull request |
| 5 | Create the tags of the table above on the commit of `main`, and push them to `origin` | `release.py publish --push` | `git ls-remote --tags origin` |
| 6 | Push `main` and the tags to `upstream` | The same command | `release_check.py --online` |
| 7 | Merge the pull request of the reports workflow, which assesses the published files | A person | `reports.py --check` |
| 8 | If the release has a new IRI, open the pull request for its rule at w3id.org. The section "The w3id redirects" gives the form | A person | The IRI answers 200 |
| 9 | If a component moved its major number, add a new version to the Zenodo record 17808330 from the tag `ontogsn-{year.month.counter}`, with the version of the framework | A person | `release_check.py --online` |
| 10 | Make sure that each link of the website answers | `link_check.py --online` | The same command |

`release.py prepare` first joins the fragment files of `development/changelog.d/` into the open
entries of the CHANGELOG, and it deletes each file that it joined. `release.py changelog` does
this join alone, and with `--check` it prints the result and writes nothing. Then
`release.py prepare` finds the components that moved: it compares the entries of the CHANGELOG
with the last tag of the framework. If the framework has no tag, it compares them with `main`
of `origin`. If the release is merged into `main` and has no tag yet, pass
`--since {commit}`: the commit of `main` before the merge. It commits nothing.
`release.py publish` reads the versions
from `main` of `origin`, and without `--push` it only says what it would do. It never moves a tag.
To move the tags in the grace period, a person deletes the tags of the release on both remotes,
and then runs `release.py publish --push` again.

Three things happen with no command after the merge. The reports workflow assesses the
published files and proposes the reports. It runs again each Monday, and it proposes a report
again when an IRI that the report depends on starts to answer, for example a version IRI
after its tag exists. `doc_counts.py` keeps the tables of the Releases page current: the
dates, the versions and the links come from the CHANGELOG and from the version graph.

`release_check.py --online` is the last check. It asks Zenodo for the newest version of the
record and compares it with the version of the framework. It compares the branch `main` and
the tags of `upstream` with `origin`. It asks w3id.org for the version IRIs and for the IRIs of
the alignment files. It needs a network, so `check_all.py` does not run it.

### Which number moves

Each component has its own number: the ontology, the SHACL shapes, the Augmentation and its
shapes, the alignment and the design record. The kind of change decides which part of that number
moves. The protocol follows Semantic Versioning 2.0.0. The public interface of a component is
its terms, what a reasoner derives from a case with its axioms and rules, and what its shapes
report on a case.

| Part | When | Example |
| :--- | :--- | :--- |
| Major | A term is removed or renamed, or a term changes its meaning. Or a case that was consistent and conformed becomes inconsistent, or fails a shape that it passed. | 2.0.0 |
| Minor | A term, an axiom, a rule or a shape is added. A domain or a range becomes wider. A rule derives other triples than before. | 1.5.0 |
| Patch | Only labels, definitions, notes or header metadata change. A reasoner derives the same triples, and the shapes report the same results. | 1.2.3 |
| None, a build suffix on the tag | The file of the component does not change, for example a change of the tooling or the documents. | `v1.4.0+1` |

These rules apply to the protocol:

- If one release holds changes of several parts, the highest part moves.
- While a component is at 0.x, a major change moves the minor number, as at Augmentation 0.4.0.
- A new shape of severity Violation is minor if it reports what the standard or the axioms
  already forbid. It is major if it rejects a use that an earlier version documented as valid.
- The removal of an annotation property that no axiom, no rule and no shape constraint reads is
  minor. A reasoner derives the same triples, and the shapes report the same results.
- A change that alters what a reasoner derives keeps the label "Breaking for reasoners" in the
  CHANGELOG. The label describes the effect, and the part gives the number.
- The first line under the heading of each CHANGELOG entry states the part, for example
  `Version part: minor.` If shapes ship with an ontology release, the line also names their part:
  `Version part: minor. Shapes: minor.`
- `development/dev_tools/release_check.py` makes sure that each entry states its part, and that
  the part agrees with the step from the version before.

The protocol applies from ontology 1.4.0, shapes 1.3.0, Augmentation 0.7.0, alignment 0.1.1 and
design record 1.5.0 on. Earlier numbers do not follow it. For example, 1.2.2 and 1.3.1 are patch numbers, and
the protocol makes both minor versions.

## The w3id redirects

Every IRI under `https://w3id.org/OntoGSN` is a redirect. The rules are in the repository
[perma-id/w3id.org](https://github.com/perma-id/w3id.org), in `ids/OntoGSN/.htaccess`. With a
clone of that repository next to this one, the path from this folder is
`../../w3id.org/ids/OntoGSN/.htaccess`. `README.md` in the same folder lists the redirects.

Volunteers maintain that repository, so change the rules only in these two cases:

- You register a new ontology IRI, for example a new extension with its own `owl:Ontology`.
- You correct a defect in a rule.
- A path changes. The section "The layout of a component" freezes the paths, so this case needs
  a framework release.

A new version of the ontology is not such a case. The rule for `/ontology/{x.y.z}` redirects
to the file at the git tag `v{x.y.z}`, so the tag is the only step. The tags up to `v1.4.0` hold
the files at the paths of before the release 2026.12.0, so these versions have rules of their own. In the same way, the rule
for `/augmentation/{x.y.z}` redirects to the file at the git tag `augmentation-v{x.y.z}`. The IRIs
of OntoGSN-Main and of the Augmentation answer in Turtle, RDF/XML and JSON-LD. The other IRIs
answer in Turtle only. A tag with a build suffix,
such as `v1.3.0+1`, has no IRI. A path without a rule answers 404.

## Lessons

These lessons come from the releases 1.2.2 to 1.5.0 and from the evaluations in the RSC audit
hub. Each row says what went wrong and what to do the next time.

| # | Lesson | What happened | What to do |
| :--- | :--- | :--- | :--- |
| 1 | Test each SWRL rule in real engines from the start. | In 1.2.2 each rule got an IRI, and after that Protégé read no rules from the Turtle and JSON-LD files. Nobody saw this until 1.3.0, where 18 rules stopped Drools. In 1.3.1, six module rules never matched, and the four confidence rules never stopped. In 1.4.0, `RL-GSN-goal_top_flag` had no second branch. `reasoner_check.py` tests consistency only. | Make sure that each rule derives its head from one minimal input case, in `check_all.py` and in CI, before the rule is merged. The RSC audit hub has such a check in `tools/reasoners/`. |
| 2 | Decide which form of a rule is normative, and test the two forms against each other. | Only 10 of the 60 rule pairs were exact. Design records 1.4.0 and 1.5.0 exist mainly to list the differences. A log recorded under SPARQL failed under SWRL at entry 454. | Write both forms from one specification. On each change, run both forms on the same input and compare the output. |
| 3 | Fix a rule here first, and let other projects copy only a tagged version. | The hub ran its evaluations on 1.3.0 with improved copies of some rules. Its copy of OntoGSN changed four times in eight days. | Do not keep a local patch of a rule while you measure. A patch goes into a release first. |
| 4 | Freeze the names and the data model before the main measurement runs. | The query ID standard came on 2026-11-18, after the evaluations, so the result folders got new names. A change of the data model on the same day made every evaluation run again. | Set a date after which no rename and no model change happens until the runs are done. |
| 5 | Choose the reasoner and the store with a short test before you build on them. | The first measurements used a Python matcher and rdflib. The matcher was removed two days later, and nobody can repeat those runs. The join order of rdflib cost minutes for each rule. | Compare the candidate engines on a small case first. Then measure. |
| 6 | Write the version protocol before the first release, and never move a tag. | The protocol applies only from 1.4.0. `v1.3.1` moved twice and `v1.4.0` once. The header of 1.3.0 needed the tags `+1` and `+2`, so `/ontology/1.3.0` serves the file without the corrections. | Use a release branch. Create a tag only after `release_check.py` passes. A fix after the tag gets a new number. |
| 7 | Let the release step make every derived file. | Five pull requests only made the website reports again. The P13 row of the Evaluation page was wrong after 1.3.1, because no script counted it. | Make the reports and each count that a document states a part of the checks of a release. |
| 8 | Test the expected output of a rule, not only that the graph changed. | `query_check.py` passes a rule with `expect: insert` for any change. A `BIND` in a `UNION` made six rules invalidate the whole case, and no test found it. | Give each rule an expected number of changed triples, or a stored expected output. |
| 9 | Make the key of a cache from its inputs. | A cache of the hub did not see a change of the data model. A run measured the input of two days before. | Put a hash of the input files into the key of the cache, or into each result folder. |
| 10 | Record how to repeat a run while you run it. | The script of one trial was not kept, and two early runs cannot be repeated. | Each run writes its command, its commits and the hashes of its input into its folder. Keep each script that made a reported number. |
| 11 | A published file with a new name breaks its permanent IRI. | A commit renamed the file of the design augmentations, and `/design/augmentations` now answers 404. `/design/inventory` never got a rule. | Make sure in the checks of a release that each IRI with a rule at w3id.org answers. An IRI of the design record other than `/design` has no rule. |
