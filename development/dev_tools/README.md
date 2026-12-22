# Maintenance tooling

Keeps the ontology, the shapes, the derived serializations and the design record
honest against each other.

```bash
pip install -r development/dev_tools/requirements.txt -c development/dev_tools/constraints.txt
python development/dev_tools/check_all.py            # is everything current and consistent?
python development/dev_tools/check_all.py --strict   # exit 1 if a check that gates fails
python development/dev_tools/check_all.py --strict --release   # a stale generated file is a failure too
python development/dev_tools/check_all.py --fix      # regenerate the derived files, then check
python development/dev_tools/check_all.py --fix --verify   # also execute the stored queries and record the result
python development/dev_tools/check_all.py --strict --fast --quiet   # the checks that need no JVM and no Node
python development/dev_tools/check_all.py --strict --changed --fast --quiet   # the checks of the files in work
python development/dev_tools/diff_kind.py            # what kind of change do the Turtle files have?
```

The derived files are regenerated one time for each release, in step 3 of "The steps of a
release" in [`development/README.md`](../README.md). Between two releases, a generated file
can be stale. `check_all.py` then prints "stale, regenerate at the release" for its check,
and the exit code does not change. With `--release`, a stale generated file is a failure.
`release.py prepare` passes `--release`. Do not run `--fix` during other work.

`--fix` runs `build.py`, `build_augmentation.py`, `prov_to_workbook.py` and `doc_counts.py` before
the checks. Each script writes only the files that changed. Stage the files that it rewrote. `--fix` does not
run `query_check.py`, because that script executes the stored queries. `--verify` does: it
runs `query_check.py` and then `prov_inventory.py`, and it stops if a query fails.
`release.py prepare` runs `--fix --verify` for a release.

## Counts in the documents

A README that states a count names it with a marker, on a line of its own above the block:

```markdown
[count]: <> (queries)

`ontology/queries/` holds 50 CRUD SPARQL queries ...
```

GitHub shows nothing for the marker. `doc_counts.py` binds each name to a whole number of the
next block, in order, and `_` skips a number. `doc_counts.py --check` fails if a number differs
from its source, and `doc_counts.py` corrects it. The names and their definitions are in
`counts()` in the script. To cover a new number, add a marker, and add a count to the script
if none fits. A second marker, `[table]: <> (name)`, stands above a table that the script
writes as a whole from `tables()`, for example the list of the rules in
`ontology/queries/rules/README.md`. A Turtle header cannot hold a marker, so the script finds
its numbers with the patterns in `TEXTS`. The script skips a marker inside a fenced code block,
because such a marker is an example.

The output block of step 3 of the Tutorial is in `TEXTS` too. The script runs
`ontology/example/run_rules.py` over the case of the page, and it compares the block with
what the run printed.

A page of the website states no count as a number. It names the count as a Jekyll variable:

```liquid
The folder `ontology/queries/` has {{ site.data.counts.queries }} stored SPARQL queries.
```

`doc_counts.py` writes each count of `counts()` into `docs/_data/counts.json`, the data file
that Jekyll reads for these variables. `doc_counts.py --check` fails if the data file differs
from the counts, or if a variable of a page names no count. Do not edit the data file by hand.

The data file and a table under a `[table]` marker are generated. If they are the only
stale items, `doc_counts.py --check` ends with the exit code 3, and `check_all.py` gates on
it only with `--release`. A stale number in a text gates each time.

Four parts take almost all the time of a run: the counts of the design record, the measure of
the coverage, the tables of the rule twins and the run of the Tutorial. A document changes
none of them. So `doc_counts.py` keeps each part in a file of the git folder, with a checksum
of the files that the part reads, of the scripts and of the versions of the packages. A part
is computed again when its checksum changes. A run takes about 7 seconds with no stored part,
and about 1 second with each part stored. The table `PARTS` in the script names the sources
of each part. `--no-cache` computes each part. So does a run with the variable `CI`, and a
run from `check_all.py --no-store`. The output and the exit codes are the same with and
without the stored parts.

## Automation

`.github/workflows/checks.yml` runs `check_all.py --strict --no-store` on every push to `main` or to a
branch `release/**`, and on every pull request. `--no-store` runs each check, so CI takes no
result from a store. It verifies; it never regenerates. Regeneration stays a deliberate act
by a person, because a build that silently rewrites the ontology's derived files would hide
exactly the drift this is meant to surface.

Ten checks compare a generated file or a recorded value with what its source gives now: the
serializations, the files of Everything, the copies at the old paths, the ontology copy of
the Playground, the data file and the tables of `doc_counts.py`, the generated part of the
design record, the workbook, the picture of the version graph, the record of the stored
queries, and the `gsndesign:fileChecksum` of each release node in the records of the
Augmentation and of the alignment, which `release.py prepare` writes. The table gives where a stale generated file gates. Each other finding of these
checks gates in each place, for example a file that does not parse, an entry that the layout
does not name, or a stale number in a text.

| Place | Command | A stale generated file |
| :--- | :--- | :--- |
| `release.py prepare` | `check_all.py --strict --release --no-store` | Gates |
| CI: a pull request into `main`, a push to `main` | `check_all.py --strict --no-store --release` | Gates |
| CI: a push to a branch `release/**`, each other pull request | `check_all.py --strict --no-store` | Report |
| The pre-push hook | `check_all.py --strict --fast --quiet` | Report |
| The pre-commit hook | `check_all.py --strict --staged --quiet` | Report |
| The Stop hook of the agent | `check_all.py --strict --changed --fast --gating --skip-words --quiet` | Report |

The generated part of the design record and the workbook do not gate with `--release` either,
as before. The script of each of the ten checks ends with the exit code 3 if its one
finding is a stale generated file or a stale recorded value, and with 1 for each other
finding. For `query_check.py --check`, the one finding with the code 3 is a stale key. A
query with a static problem, a comment in a SPARQL file, and a query that the record states
as failing end with the code 1, also if a key is stale at the same time.

The table gives which checks each place runs, from the smallest run.

| Place | Which checks | Time |
| :--- | :--- | :--- |
| The Stop hook of the agent | The checks that gate, selected from the files that differ from the last commit. No JVM, no Node | 1 to 20 s |
| The pre-commit hook | The checks that the staged files select, also those that do not gate | 1 to 20 s |
| The pre-push hook | Each check that needs no JVM and no Node | 2 to 20 s |
| CI | Each check, with no store | 1 to 2 min |

`.github/workflows/reports.yml` regenerates the reports that the website publishes about
the ontology. It runs when the ontology changes on `main`, and opens a pull request with the
new reports. A person merges it. See [The website reports](#the-website-reports).

The same workflow has the job `online`. It runs each Monday, and when a person starts the
workflow. It runs `link_check.py --online`, `release_check.py --online --no-upstream` and
`align_check.py --online`, each one also if the one before it fails. If a check fails, the job
opens the issue "The weekly online checks fail" with the output of each failed check. If an
open issue has that title, the job adds a comment to it and opens no second issue. Close the
issue when the cause is gone. The job ends green after it wrote the issue, so the issue is
the one signal. The job fails only if a step itself fails, for example if it cannot write
the issue. This job does not stop the reports. It runs on `main`, so it tests the last
release. `--no-upstream` leaves out the comparison of the remote `upstream` with `origin`,
because `upstream` can be behind `origin` between two releases. One finding needs no repair in
this repository: the IRI of an alignment file answers only after its rule at w3id.org exists.

`.github/workflows/site.yml` builds the website from `docs/`. It runs on a pull request and
on a push to `main` or to a branch `release/**`, if a file under `docs/` or the workflow
changes. GitHub Pages builds the site only for `main`, so without this workflow an error in
a Liquid tag or in a style rule shows only after the merge. The workflow runs the container
image of the action `actions/jekyll-build-pages`, which is the build of GitHub Pages: Jekyll
in safe mode with the gem `github-pages`. The workflow names the tag of the image. If the
action gets a new version, change the tag. The workflow fails if the build fails, if the
output has no `index.html`, or if the log of the build has a line with `Liquid Warning:`. It
deploys nothing. `docs/_config.yml` sets no `liquid:` option, so the public build stops at a
tag that it cannot read, and it only warns about a tag that it reads with a correction. It
does not stop at an unknown filter or an unknown variable, and the workflow does not either.

`.github/dependabot.yml` lets Dependabot propose a new version of a pin in `constraints.txt`
or of an action, one time each month, as a pull request. The checks run on that pull request.
If a new version changes the text of a generated file, the checks fail. Then check out the
branch of the pull request, run `check_all.py --fix`, read the difference and commit it.

A pre-commit hook runs the checks of the staged files before a commit. A pre-push hook
refuses a push to the branch `main`, and it runs each check that needs no JVM and no Node
before a push. [`hooks/README.md`](hooks/README.md) describes the two hooks. Enable them once
per clone:

```bash
git config core.hooksPath development/dev_tools/hooks
```

`core.hooksPath` points git at the versioned `development/dev_tools/hooks/` rather than copying into
`.git/hooks/`, so everyone gets the same hook instead of a stale copy of it.

The hook runs `check_all.py --strict --staged --quiet`, which selects checks by what the commit
touches. `check_all.py` runs its checks at the same time, and prints them in a fixed order.
The full run takes about 55 seconds on eight processors. `--jobs 1` runs one check at a
time. `--fast` leaves out the profile check, the reasoner check, the OOPS! scan and the
check of the files made in the browser, which take the most time and do not gate. The run
then takes about 20 seconds. CI runs all
checks. Editing a SHACL shape does not re-verify the RDF/XML, and a commit touching no
derived artefact costs about a quarter of a second.

`check_all.py --strict --changed --quiet` selects the checks in the same way, but from each
file that differs from the last commit: a staged file, a file that is not staged, and a new
file that git does not ignore. Run it while you work, before you stage. `--changed` leaves
out no check, so pass `--fast` with it to leave out the slow checks.

A check runs under `--staged` or `--changed` if a path starts with one of its triggers in the
table `CHECKS`. A trigger that starts with `*` is the end of a path: `*.md` is each Markdown
file. The triggers of a check also hold its script and each module of this repository that
the script imports. `check_all.py` reads the import statements, so nobody lists the modules
by hand. A change of `ttl_model.py` selects each check that imports it.

`--gating` leaves out the checks that do not gate: the design record, its generated part, the
workbook, the coverage of the standard and the website reports. Each one is a report for a
person. The Stop hook of the agent reads the exit code only, so it passes `--gating`. The
pre-commit hook, the pre-push hook and CI run these checks.

`check_all.py` keeps the result of each check in a file of the git folder, the result store.
A check does not run again while its inputs are the same: the command, the versions of
Python and of the packages, and the content of each file that the check can read. These
files are the triggers of the check and its entry in the table `READS`, which names what the
check reads and no trigger names. A second full run with no change takes about 2 seconds. A
stored result is used for one day. The store keeps a result that passed and a result with a
stale generated file, each one with its exit code, and the line of the check then says
`stored`. A stored stale result is a report without `--release` and a failure with it. A
check that fails, and a check that prints SKIPPED, is not stored. `--no-store` runs each
check, and it tells `doc_counts.py` to count each part again. CI passes `--no-store`. The
variable `CI`, which GitHub sets, has the same effect. If you add a check, give it an entry
in `READS`. A check with no entry is taken to read the whole repository.

Four checks do not read the words of an annotation: the fixtures against the shapes, the run
of the Augmentation, the counts in the documents and the files made on request. For a Turtle
source, the input of such a check is the view of `views.py`: the graph of the file, with one
constant in the place of the words of each `skos:definition`, `skos:note`, `skos:scopeNote`,
`skos:example` and `rdfs:comment` of a term, and of each `sh:message`, `sh:name`,
`sh:description`, `rdfs:label` and `rdfs:comment` of a shapes file. So new words in such an
annotation, another order of the lines and another blank line do not run these checks again.
A new annotation, a removed annotation, a label of a term, the header and each axiom, rule
and constraint change the view. The table `VIEWS` in `check_all.py` names the files of each
check that have a view.

The view has a guard. If a shape or a rule that the check runs names one of these predicates,
or has a variable as a predicate, or is not SPARQL that rdflib reads, the check can read the
words. Its input is then the bytes of each file. The same holds for a file that does not
parse and for a file whose blank nodes have a cycle.

For the check "files made on request", the view counts only with `--skip-words`, which the
Stop hook of the agent passes. That check reads each literal back from three formats, so new
words can change its result. The pre-commit hook, the pre-push hook and CI run it after new
words.

`--quiet` prints one line for each check and each script that passes, one line for a check
that reports a stale generated file, and the full output only for one that fails.

`development/dev_tools/build.py --check` takes about 2 seconds. A run that writes the two
files of OntoGSN-Main takes about 30 seconds, because the script compares each new file
with the source by isomorphism. The comparisons run at the same time, each in a process of
its own, and a file is written only after every comparison agrees.

`git commit --no-verify` bypasses the pre-commit hook, and `git push --no-verify` bypasses the
pre-push hook.

This is a build system, not a library. `nl.py` hardcodes 41 OntoGSN-Main terms; `variants.py`
encodes OntoGSN-Main's section structure. None of it transfers to another
ontology without rewriting, which is why it lives here rather than in a repository of its
own — and why the design record, whose `gsndesign:structuralKey` values these scripts
produce and re-derive, would become unverifiable if they were separated from it.

## What is maintained by hand, and what is generated

| Hand-maintained | |
| :--- | :--- |
| `ontology/ontogsn-main.ttl` | the ontology |
| `ontology/shapes/ontogsn-main-shapes.ttl` | the SHACL shapes of all sections |
| `development/design/ontogsn-design.ttl` | the design-record vocabulary |
| `development/design/ontogsn-design-data.ttl` | **the design record** — ~36,000 words of quoted standard passages, rationale and prose that exist nowhere else |
| `development/design/ontogsn-design-coverage.ttl` | the statements of the GSN standard that the record is measured against, each with its kind |
| `development/design/ontogsn-design-sections.ttl` | the section of the GSN standard of each term, each rule and each shape of OntoGSN-Main |
| `development/design/requirements.csv` | the initial requirements R1 to R7 |
| `ontology/queries/registry.csv`, `augmentation/queries/registry.csv` | the ID, the question and the order of each query and rule |
| `ontology/queries/*.rq` | the stored CRUD queries, one per competency question |
| `ontology/queries/rules/*.rq` | the 63 SWRL rules as SPARQL updates |
| `ontology/example/example_case.ttl` | the example ABox the queries and checks run against |
| `development/dev_tools/testdata/*.ttl` | one trigger per rule, and the recorded baselines |

| Generated | From | By |
| :--- | :--- | :--- |
| `ontology/serializations/ontogsn-main.{rdf,jsonld}` | `ontogsn-main.ttl` | `development/dev_tools/build.py` |
| `augmentation/serializations/ontogsn-augmentation.{rdf,jsonld}` | `ontogsn-augmentation.ttl` | `development/dev_tools/build.py` |
| `augmentation/serializations/ontogsn-everything.{ttl,rdf,jsonld}` and `ontogsn-everything-shapes.ttl` | `ontogsn-augmentation.ttl`, `ontogsn-main.ttl` and the shapes of the two | `development/dev_tools/build_augmentation.py` |
| `development/design/ontogsn-design-inventory.ttl` | the repo, and the record it links into | `development/dev_tools/prov_inventory.py` |
| `development/design/ontogsn-design-queries.ttl` | `ontology/queries/`, the ontology, the fixture | `development/dev_tools/query_check.py` |
| `development/design/Design Documentation.xlsx` | the design record | `development/dev_tools/prov_to_workbook.py` |
| `docs/playground/` | the OntoGSN Workbench at the commit in `docs/playground/VENDOR.json`, and `ontogsn-main.ttl` | `development/dev_tools/playground_sync.py` |
| `docs/documentation/` | `ontogsn-main.ttl` | WIDOCO, run by `development/dev_tools/reports.py` |
| `docs/augmentation/` | `ontogsn-augmentation.ttl` | WIDOCO, run by `development/dev_tools/reports.py` |
| `docs/evaluation/oops/` | `ontogsn-main.rdf` | OOPS!, run by `development/dev_tools/reports.py` |
| `docs/evaluation/foops/` | the published ontology | FOOPS!, run by `development/dev_tools/reports.py` |
| `docs/evaluation/augmentation/oops/` | `ontogsn-main.ttl` and `ontogsn-augmentation.ttl` | OOPS!, run by `development/dev_tools/reports.py` |
| `docs/evaluation/augmentation/foops/` | the published Augmentation | FOOPS!, run by `development/dev_tools/reports.py` |

`variants.py` holds the rules for the scopes `complete`, `pruned` and `skeletal`, for the five
sections and for the shapes of a section. It reads the section of a term, a rule and a shape
from `development/design/ontogsn-design-sections.ttl`, through `sections.py`. OntoGSN-Main and
its shapes do not state the section. The repository stores no pruned file, no skeletal
file, no file of a section and no shapes file in RDF/XML or JSON-LD. `build_augmentation.py`
calls `variants.py` and writes the four files of Everything. The command line of
`variants.py` makes each other file:

```bash
python development/dev_tools/variants.py --list     # the name of each file that it makes
python development/dev_tools/variants.py --row main --scope pruned --section core --format ttl
python development/dev_tools/variants.py --check    # each file is what its name says
```

`--check` reads what the module makes, and no stored file. It makes sure that the complete
files hold each triple of their sources, that a pruned file loses only the rule layer, and that
a skeletal file loses only the rule layer and the prose. It makes sure that the five section
files hold each triple of the file with all sections. It makes sure that each term, each rule
and each shape of OntoGSN-Main has exactly one section in `ontogsn-design-sections.ttl`, and
that each entry of that file names something that exists. It reads each file again in each
format, and it compares the result with the graph.

No section of OntoGSN-Main has an IRI of its own. The file of Core GSN has the IRI of
OntoGSN-Main, and the file of an extension has a blank node as its ontology node. A person
loads the file of an extension together with the file of Core GSN. The shapes follow the
same rule. Each shapes file of a section also holds `<https://w3id.org/OntoGSN/shapes>` with
the prefix declarations, because each SPARQL constraint reads its prefixes from that node.

The front page of the website makes the same files in the browser. A visitor clicks a cell
of the download table, and `docs/assets/js/og-generate.js` loads Pyodide, which is Python
for a browser. Pyodide runs `variants.py`, `sections.py` and `build.py` as they are in the repository, with
the wheel of rdflib in `docs/assets/py/`. The page reads the sources of the file from the branch
`main`, of five sources in all, and it saves the file that the scripts make. The wheel has the version that
`constraints.txt` pins, because a different rdflib can write a different text.

`browser_check.py --check` runs `og-generate.js` in Pyodide under Node. It makes each file,
and it compares the SHA-256 of each one with the file that `variants.py` makes in Python.
It needs Node 22 or later and the package `pyodide`, and it prints SKIPPED without them.
The command `browser_check.py --install` installs the package in
`development/dev_tools/node_modules/`, which git ignores. If you change the pin of rdflib,
replace the wheel in `docs/assets/py/` and its name in `og-generate.js`. If you change the
version of Pyodide in `og-generate.js`, run `browser_check.py --install` again.

Every generator has a `--check` mode. CI and the hook run those checks. They never run a
generator, with one exception: CI runs `reports.py` (see
[The website reports](#the-website-reports)). `check_all.py` is the one command to run
before committing.

## The scripts

```
check_all.py       every check, one command. It selects the checks of the files in work,
                   and it keeps the result of a check while its inputs are the same
views.py           a Turtle file without the words of its annotations, as a checksum, and
                   the kinds of the triples that differ between two versions of a file. A
                   module: check_all.py and diff_kind.py use it
diff_kind.py       the kind of the change of a Turtle file since the last commit: annotation
                   words only, or also a label, the header, an axiom, a SWRL rule or a shape
                   constraint. It says if the evaluations of the RSC audit hub run again. The
                   exit code is 0 for annotation words only, and 10, 11 or 12 otherwise
release.py         the steps of a release that need no decision: prepare writes the release
                   date and the checksums, regenerates the derived files and the reports, and
                   runs every check; publish creates the tags and updates upstream;
                   changelog joins the fragment files of development/changelog.d/ into the
                   open entries of CHANGELOG.md and deletes them, which prepare does first;
                   with --check it prints the result and writes nothing
query_check.py     the stored queries vs an actual SPARQL engine
release_check.py   every place that states a version or a rule count vs the ontology header
                   and the version part of each CHANGELOG entry vs its version step; with
                   --online, after a release, also the newest Zenodo version vs the version
                   of the framework, the remote upstream vs origin, and the version IRIs
                   and the IRIs of the alignment files vs what w3id.org answers. With
                   --online --no-upstream, it leaves out the remote upstream
link_check.py      each link of a website page vs the working tree and the pages; with
                   --online, vs the answer of its host. It also notes what the website
                   must offer and no page links to
layout_check.py    each file of a component folder vs the section "The layout of a component"
                   of development/README.md, and each source and shapes file vs the rule
                   that it holds no # comment line; without --check, it also writes the copies at
                   the old paths, which stay until the new rules are live at w3id.org
version_graph.py   the version graph (docs/assets/versions/ontogsn-versions.ttl) vs the
                   headers of the component files; without --check, it also draws the SVG
                   of the graph
doc_counts.py      every count that a README or a website page states vs its source: the
                   design record, the coverage of the standard, the query folder, the
                   augmentation, the alignment, the last reports and the baselines of the
                   profile check and the reasoner check; without --check, it
                   corrects the stale numbers. It also reports what registry.py finds, and
                   what breaks the rule of the list of statements
coverage_check.py  the design record vs the statements of the GSN standard: how many
                   normative statements have a decision, and how many axioms and rules
                   cite a passage, vs a recorded baseline
registry.py        the registries of the queries and rules vs the files and the ID standard
new_query.py       start a stored query or a rule: its file with the header lines, and its
                   row in the registry
where.py           each place of a term, of a query or rule ID, or of a node of the design
                   record, in groups and as path:line; it reads only
align_check.py     the alignment files vs the catalog, and each term that a mapping names vs
                   OntoGSN-Main, the Augmentation and the local copy of the aligned model
ontology/example/run_rules.py   apply ontology/queries/rules/ to a case until nothing more is derived (user-facing, so it lives in ontology/example/)
shacl_check.py     the fixtures vs ontology/shapes/, before and after the rules run, and one
                   wrong node for each shape, which the shape must report
augmentation_check.py  the Augmentation vs its fixture: its files parse, its rules reach a
                   fixpoint, and its shapes validate the fixture before and after the rules run
reasoner_check.py  the ontology, the Augmentation, the fixtures and the ARGO alignment vs an OWL-DL reasoner (needs a JVM)
profile_check.py   the ontology, and the ontology with the Augmentation, vs the OWL 2 DL profile
                   checker of the OWL API (needs a JVM)
oops_check.py      the ontology, and the ontology with the Augmentation, vs the OOPS! pitfall
                   scanner (needs a JVM and the build of OOPS!, except for P06)
variants.py        make one file in a scope, a section and a format from the sources, as
                   text; with --check, each file that it makes vs what its name says, and
                   the sections file vs the terms, the rules and the shapes of OntoGSN-Main
sections.py        read development/design/ontogsn-design-sections.ttl: the section of each
                   term, each rule and each shape of OntoGSN-Main; variants.py, ttl_model.py
                   and shapes_model.py call it
browser_check.py   the files that the front page makes in Pyodide vs the files that
                   variants.py makes in Python, and the wheel of rdflib of the website vs
                   the pin (needs Node and the package pyodide); browser_check.mjs is
                   its part that runs under Node
reports.py         regenerate the WIDOCO, OOPS! and FOOPS! reports the website publishes; with
                   --online, also a report whose IRI answers differently than at its last run
playground_sync.py copy the OntoGSN Workbench into docs/playground/, and make sure that the copy is current
prov_check.py      the design record vs the ontology, the shapes and the queries
graffoo_check.py   the Graffoo diagrams vs the ontologies they draw
graffoo_export.py  the diagram pages as PNG or SVG, optionally before and after a change
                   (needs the draw.io desktop app)
graffoo_edit.py    layout-preserving edits to the diagram, and the rebuild of
                   "All Extensions" from the four extension pages
record_check.py    the records of the Augmentation and of the alignment: each link leads
                   to a node that the record defines, and each node has its text. Each
                   SWRL rule of the Augmentation has one statement record with its text. A
                   gsndesign:fileChecksum of a release node that differs from its file is
                   stale, with the exit code 3: release.py prepare writes it
graffoo_combined.py  Core GSN and the four extensions on one portrait page, as SVG (A4 and
                   compact), vs the five diagram pages they combine (needs Pillow and Arial)
graffoo_augmented.py  the Augmentation on one page with four panels, as SVG, vs the diagram
                   page "OntoGSN-Augmented" (needs Pillow and Arial)
prov_add.py        draft a decision for an axiom nobody has documented
prov_retire.py     retire a decision, or bring it back
prov_inventory.py    rebuild the requirements / questions / queries / build-chain graph
                   (--check compares the committed file and writes nothing)
prov_to_workbook.py  rebuild the readable spreadsheet, if a cell differs from the record
                   (--check compares the committed file and writes nothing)
prov_ttl.py        deterministic Turtle writer (rdflib's ordering is not stable)
ttl_model.py       ontogsn-main.ttl -> a flat inventory of statements and rules
shapes_model.py    ontology/shapes/*.ttl -> a flat inventory of constraints
matching.py        normalisation of a subject, checksums, structural keys
nl.py              a statement -> an English sentence
workbook_io.py     one definition of the spreadsheet's columns and styling
```

## The working loop

**Changing a term, a query or a decision?** Start with `where.py`. It prints each place of the
name as `path:line`: the declaration, the other uses in the sources, the shapes, the queries,
the data, the nodes of the design record, the coverage, the tools and the documents.

```bash
python development/dev_tools/where.py gsn:Goal                  # a term, exact: not gsn:GoalStructure
python development/dev_tools/where.py "Context Scope" --count   # a rule by its name: the counts only
python development/dev_tools/where.py dd-0125 --group record    # a decision, with its statement and rationale
```

It leaves out the generated files and the copies, and `--all` lists them. `--help` states the
forms of a name that it accepts, and what matches.

**Added an axiom to `ontogsn-main.ttl`?**

The derived formats and the files of Everything stay stale until the release. Do not run
`build.py` or `build_augmentation.py` for the change.

```bash
python development/dev_tools/prov_add.py                  # see what is undocumented
python development/dev_tools/prov_add.py --write          # draft the decisions
```

`prov_add.py` computes everything computable — statement text, checksum, structural key,
section, formalism, and an English sentence from `nl.py`. It deliberately leaves
`prov:used` (which passage of the standard) and `gsndesign:hasRationale` (why) empty. Those
two are the reason the design record exists, and inventing them would defeat it.

**Removed one?** Retire its decision rather than deleting it — the reasoning is still the
record of a real decision:

```bash
python development/dev_tools/prov_retire.py dd-0680 --reason "..." --superseded-by dd-0646
```

**Changed one?** `prov_check.py` reports it three ways: `statement-unmatched` (the recorded
axiom is gone), `undocumented` (the new one has no decision), and `release-edited-in-place`
(the file's checksum moved while `owl:versionInfo` did not). Fix the record. `release.py
prepare` writes `gsndesign:fileChecksum` on the `gsndesign:FormalGraph` node at the release.

**Does the hub need a new evaluation?** A change of a rule, a query or a shape constraint
means that the evaluations of the RSC audit hub run again. `diff_kind.py` judges the change
of each Turtle file since the last commit from the graphs of the two versions.

```bash
python development/dev_tools/diff_kind.py                             # each changed file
python development/dev_tools/diff_kind.py ontology/ontogsn-main.ttl    # one file
python development/dev_tools/diff_kind.py --old a.ttl --new b.ttl      # two files
```

| Exit code | Meaning | The evaluations |
| :--- | :--- | :--- |
| 0 | Annotation words only: the words of an existing annotation, or the format of the file | Do not run again |
| 10 | A rule, a query, a shape constraint or an axiom changed | Run again |
| 11 | In doubt: a label, the header, a fixture, or an annotation that came or went | Run again |
| 12 | No answer: a file does not parse, or its blank nodes have a cycle | Run again |

## The coverage of the standard

`coverage_check.py` measures how the design record covers the GSN Community Standard v3. It
reads `development/design/ontogsn-design-coverage.ttl`, which lists each statement of Part 0,
Part 1 and the Glossary, and the design record.

```bash
python development/dev_tools/coverage_check.py                    # the report
python development/dev_tools/coverage_check.py -v                 # also list the statements to look at
python development/dev_tools/coverage_check.py --check            # exit 1 on a difference from the baseline
python development/dev_tools/coverage_check.py --write-baseline   # record the current report
python development/dev_tools/coverage_check.py --source FILE      # compare the list with a copy of the standard
```

| | `coverage_check.py` |
| :--- | :--- |
| Needs | `rdflib` only. `--source` with a PDF also needs PyMuPDF (`pip install pymupdf`) |
| Asks | how many normative statements of the standard have a decision, for which reason a statement is not represented, and how many axioms and rules cite a passage |
| Costs | about four seconds |
| Baseline | `development/dev_tools/testdata/coverage_baseline.txt` |
| Gates | No. `doc_counts.py` reads the same numbers, and it gates |

The section ["Coverage of the standard"](../design/README.md#coverage-of-the-standard) of
`development/design/README.md` gives the rule for a statement, the kinds and the status. Follow
that rule when you add or change a statement.

| Change | What to do |
| :--- | :--- |
| A decision gets a passage, loses one, or is retired | Run `coverage_check.py`. If the new numbers are right, run it with `--write-baseline`, and then run `doc_counts.py`. |
| A new decision to represent nothing | Give it one `gsndesign:noFormalismReason`. `development/design/README.md` has the list of the reasons. The script fails if the reason is missing. |
| A new passage in the record | Add `gsndesign:quotedIn` to each statement that the passage quotes. If the passage quotes no statement of the scope, give it a `skos:scopeNote` in the coverage file. |
| A statement of the list is wrong | Correct it by hand, by the rule. Never change an identifier. |
| A statement repeats another statement of the standard | Add `gsndesign:restates` to it, with the statement that has the decision as the object. Do this only if the other statement says all that this statement says. |

The check does not fail because a statement has no decision. It fails when the report differs
from the baseline. It also fails, with or without `--check`, when the list breaks its rule: a
statement without one kind, clause, page and position, a `gsndesign:quotedIn` to a passage that
does not hold the text, an override without a note, a `gsndesign:restates` to a statement with
no decision of its own, or a passage with neither a statement nor a reason.

The standard is not in this repository. With a copy of it, `--source` makes sure that the text
of each statement is in the copy, in the order of the list and on the page that the list
states. It also prints the text between two statements, so that you can see that the list
leaves out only headings, captions and the labels of figures and tables. Use the PDF from
<http://scsc.uk/SCSC-141C>. A text file from a conversion can have paragraphs in another order.

## Stored queries

`ontology/queries/` holds one SPARQL file per competency question; `ontology/queries/rules/` holds the 63
SWRL rules as SPARQL updates. Both are verified by executing them against
`ontology/ontogsn-main.ttl` and the fixtures in `development/dev_tools/testdata/`, in Oxigraph:

```bash
python development/dev_tools/query_check.py            # verify what changed, update the record
python development/dev_tools/query_check.py --all      # re-verify everything
python development/dev_tools/query_check.py --check    # CI: is the record current? executes nothing
python development/dev_tools/query_check.py -v         # one line per query
```

A SPARQL file holds only what an engine or a tool needs to run it. So it holds no comments,
except the header lines at the top of the file that a tool reads:

| Line | In which files | What reads it | Why |
| :--- | :--- | :--- | :--- |
| `# name:` | rule files and derivations | `query_check.py`, `prov_inventory.py`, `run_rules.py`, the RSC audit hub | The name of the SWRL rule that the file translates, as its `rdfs:label` in the ontology. It joins the file to that rule, and through the rule to its section. The slug of the ID comes from it. |
| `# expect:` | every file under `ontology/queries/` | `query_check.py` | What a run against the example case gives: `rows`, `empty`, `insert`, `delete`, `change` or `none`. It is the test of each run. |

The other facts about a query are in one place each:

| Fact | Where it is |
| :--- | :--- |
| The ID, and so the kind, the scope and the operation | The file name, see [The ID of a query or a rule](#the-id-of-a-query-or-a-rule) |
| The question, the role, the order of a rule, and the IDs that the ID replaced | The registry of the component: `ontology/queries/registry.csv` or `augmentation/queries/registry.csv` |
| The SWRL rule itself | `ontology/ontogsn-main.ttl` |
| The section of a rule | `development/design/ontogsn-design-sections.ttl`, under the `rdfs:label` of the rule |
| What a query returns, its parameters, and what to do before a run | The README of its folder |
| Why a query is written the way it is | The design record: `ontogsn-design-data.ttl` for the core, `ontogsn-augmentation-design.ttl` for the Augmentation |

When you add or change a query, write its description in the README of the folder and the
reason for a choice in the design record, not in the query.

### The ID of a query or a rule

Each stored query and each rule has one ID, and the ID is also its file name without `.rq`.
The ID has three parts, joined by hyphens: `<KIND>-<SCOPE>-<slug>`. For example, the read
`RQ-GSN-goal_support_tree` is the file `ontology/queries/RQ-GSN-goal_support_tree.rq`.

| Kind | The query | SPARQL forms |
| :--- | :--- | :--- |
| `RQ` | Reads. It answers a question and changes nothing. | SELECT, ASK, and a CONSTRUCT whose result a tool only reads |
| `WQ` | Writes. It carries out an action on a case. | INSERT, DELETE, and a CONSTRUCT whose triples a tool adds to a case |
| `RL` | Is a rule. It derives what follows from the graph. | The SPARQL form of a SWRL rule, and a derivation |

| Scope | The query needs | Folder of a read or a write | Folder of a rule |
| :--- | :--- | :--- | :--- |
| `GSN` | OntoGSN-Main alone. It names no `gsnaug:` term. | `ontology/queries/` | `ontology/queries/rules/` |
| `AUG` | The Augmentation. It names at least one `gsnaug:` term. | `augmentation/queries/` | `augmentation/queries/rules/`, or `augmentation/queries/derivations/` for a derivation |

A SWRL rule and its SPARQL twin are the exception. They have the scope of the component whose
source file holds the SWRL rule. So a rule of the Augmentation has the scope `AUG`, also if it
names only terms of OntoGSN-Main. The rules of the group `validity_propagation` are such rules:
the standard states none of them, so they are not rules of OntoGSN-Main.
A derivation follows the table.

A term of a standard vocabulary that OntoGSN uses, for example `schema:`, `dcterms:`, `prov:`
or `sh:`, does not change the scope. A project that uses OntoGSN can add scopes of its own,
for its own queries. Such a project never gives its own file a `GSN` or `AUG` ID. A query
that any user of OntoGSN can ask belongs in this repository.

| Kind | Slug | Example |
| :--- | :--- | :--- |
| `RQ` | Name what the query returns. Leave out the word "read". | `goal_support_tree` |
| `WQ` | Start with the verb: `create`, `update` or `delete`. | `create_goal_under_parent` |
| `RL` | The `rdfs:label` of the rule in lowercase, with an underscore for each run of spaces and punctuation | "Inferential Relation (Goal)" gives `inferential_relation_goal` |

A slug holds only `a` to `z`, `0` to `9` and `_`. Keep it to five words or fewer. A rule is
the exception, because its slug follows its label. A slug is unique in its registry.

The registry of a component has one row for each file, and one file for each row:

| Column | Content |
| :--- | :--- |
| `id` | The ID |
| `file` | The path of the file in the repository |
| `text` | The question of a read, the operation of a write, or the name of a rule |
| `parameters` | The parameters in the `VALUES` block of the query, or empty |
| `role` | The role that asks the question in the compliance process, or empty |
| `origin` | `core`, or `rsc-audit` for a question of the RSC audit procedure |
| `group` | The name of a family of rules that a text names together, or empty |
| `order` | For a rule, the place in which a runner applies it, in steps of 10. The rules do not all reach the same result in every order. Empty for a read or a write |
| `replaces` | The IDs and the file names that this ID replaces, or empty |

Put a text with a comma in quotation marks. A comma with no quotation marks starts a new column,
and `prov_inventory.py` then reads the wrong field.

| Change | What happens |
| :--- | :--- |
| A fix that keeps the meaning of the query | The ID stays. |
| A new meaning | Write a new file with a new ID, and delete the old file. The `replaces` of the new row names the old ID. |
| A new label of a rule | The slug follows the label, so the ID changes. The `replaces` of the row names the old ID. |

An ID that a row names in `replaces` is never used again. `prov_inventory.py` keeps each old
ID and file name as a `skos:hiddenLabel` of the query in `ontogsn-design-inventory.ttl`, so an
old name still finds the query.

To add a query or a rule:

1. Choose the kind and the scope.
2. Write the slug.
3. Save the file as `<ID>.rq` in the folder of its kind and scope.
4. Add the lines at the top of the file.
5. Add a row with its text to the registry of its component. For a rule, give it an order.
6. Run `python development/dev_tools/query_check.py --only <slug>`. It executes the new query
   against the example case, and it writes no file. The record of the stored queries and the
   generated part of the design record wait for the release.
7. If the check "counts in the documents" fails for a number in a text, run
   `python development/dev_tools/doc_counts.py`. It corrects the counts of the queries in the
   documents.

`new_query.py` does steps 3 to 5. It takes the ID of a read or a write, or the name of a rule:

```bash
python development/dev_tools/new_query.py RQ-GSN-goal_owner --text "Which person owns each goal?"
python development/dev_tools/new_query.py --rule "Context Inheritance"
python development/dev_tools/new_query.py --rule "Shape Mechanism Reads" --scope AUG --derivation
```

With `--dry-run`, it prints the file and the row, and it writes nothing. The script refuses
an ID that breaks the standard, an ID that a row names in `replaces`, and a rule whose name
is on no SWRL rule of the source file. The file that it writes finds nothing, because its
`WHERE` block ends with `FILTER(false)`. Write the body. Until then, `query_check.py` fails
for a file of OntoGSN-Main. The script prints the steps that stay for a person.

`doc_counts.py` fails on a file without a row, a row without a file, a malformed ID, a scope
that does not match the folder, a `GSN` file that names a `gsnaug:` term, and a rule whose slug
differs from the slug of its `# name:`. `registry.py` holds this test.

The script makes sure that the header lines are complete, that the `gsn:` namespace is
correct, and that every `gsn:` term named exists in the ontology. It runs the query and makes
sure that the result is what `expect` says. It fails when any SPARQL file in `ontology/queries/`,
`augmentation/` or `docs/playground/data/queries/` holds any other comment.

`development/design/ontogsn-design-queries.ttl` records a `gsndesign:verificationKey` per query,
hashed over the query, the ontology, the fixtures and `CHECKER_VERSION`. Edit one query and
one query re-runs; edit the ontology and all of them do. `--check` only compares keys, so a
stale key means "not verified since it changed". `--check` then ends with the exit code 3, and
`check_all.py` gates on it only with `--release`. `release.py prepare` runs the queries again
and writes the record. A query that the record states as failing gates each time.

To apply the rules to a case:

```bash
python ontology/example/run_rules.py mycase.ttl --out mycase-materialised.ttl
```

## The three checks that leave the repository

Everything else here is pure Python over files in this repository. These three are not, and
all are recorded against a baseline rather than against zero findings — several of the
things they report are correct and deliberate, so the question is whether the answer
*changed*.

```bash
python development/dev_tools/reasoner_check.py            # is any of it inconsistent?
python development/dev_tools/oops_check.py                # what does OOPS! make of it?
python development/dev_tools/reasoner_check.py --check    # CI: exit 1 on any difference
python development/dev_tools/oops_check.py --write-baseline
```

| | `reasoner_check.py` | `oops_check.py` |
| :--- | :--- | :--- |
| Needs | a JVM on the `PATH`, and `owlready2`, which ships the Pellet it runs | a JVM on the `PATH`, and the build of OOPS! that `reports.py oops --fetch` makes in the folder next to this repository |
| Asks | is the ontology, alone and with the Augmentation, consistent, is any class unsatisfiable, does a real case still reason | does the pitfall scanner find anything new in the ontology, alone and with the Augmentation, and is a class its own superclass (P06, a local query, because OOPS! fails on P06) |
| Costs | about eleven seconds | about one minute |
| Baseline | `development/dev_tools/testdata/reasoner_baseline.txt` | `development/dev_tools/testdata/oops_baseline.txt` and `oops_baseline_augmentation.txt` |
| When it cannot run | prints `SKIPPED`, exits 0 | prints `SKIPPED`, exits 0. The local P06 query runs first and still fails `--check` on a cycle |

Neither gates, and neither runs in the pre-commit hook. `check_all.py` runs both; an entry
marked `"in_hook": False` is skipped under `--staged`.

Three things are worth knowing before reading their output.

**Two graphs are meant to be inconsistent.** The tail of `example_case.ttl` is malformed on
purpose, and it closes a `gsn:supportedBy` cycle. That property is asymmetric and
irreflexive, so the cycle is an OWL contradiction rather than merely bad practice, and the
reasoner is right to reject it. `reasoner_check.py` therefore checks the file twice: cut at
the malformed banner, where the expectation is *consistent*, and whole, where it is
*inconsistent, for that reason*. The Augmentation's `testdata/example_violations.ttl` is
wrong on purpose too. One of its issues supersedes itself, and `gsnaug:supersedes` is
irreflexive.

**The Augmentation is checked together with OntoGSN-Main.** It extends OntoGSN-Main and is not used
without it. `reasoner_check.py` adds it to OntoGSN-Main for three graphs: the TBox, its example
case, and its violations. `oops_check.py` scans OntoGSN-Main and the Augmentation as one graph,
with the Augmentation's import of PROV-O. OOPS! loads PROV-O, so that baseline also holds
the pitfalls of PROV-O's own terms, for example the critical P19 on `prov:hadActivity`.

**The alignment with ARGO is checked together with ARGO.** One graph holds OntoGSN-Main,
`alignments/ontogsn-align-argo.ttl` and the vendored `alignments/vendor/argo.ttl`. The reasoner
reports it as consistent, with no unsatisfiable class. The import of BFO by ARGO is not
followed. A finding in this graph can belong to ARGO and not to the alignment.

**Pellet does not run nine of the rules.** It has no `swrlx:makeOWLThing` builtin, so every
rule that mints an individual is dropped with a warning — Support Relation Creation,
Context Relation Creation, Challenge Relation Creation, the four confidence-relation rules
and two others. A rule is a blank node, so Pellet cannot name it, and the check names the
dropped rules by their `rdfs:label`. Those are exactly the rules the SWRLAPI's Drools engine
covers in Protégé, and exactly the ones `ontology/queries/rules/` executes here. The baseline lists them so the gap is
visible; a rule joining or leaving that list is a finding about the rule set.

`oops_check.py` rewrites the ontology node as a typed `<owl:Ontology>` element before
submitting. rdflib writes it as an `<rdf:Description>` with an `rdf:type` child — the same
graph — which OOPS! does not recognise, and it then reports P39 (critical, "no ontology URI
declared") and P38 against an ontology that declares both. Fixing `development/dev_tools/build.py`
would work equally well and would change a published artefact, so the normalisation lives
in the check.

### The OWL 2 DL profile check

`profile_check.py` is a third check of this kind. It asks the OWL API which axioms leave
the OWL 2 DL profile. It also compares its result with a baseline, because the ontology is
not in OWL 2 DL today.

```bash
python development/dev_tools/profile_check.py                    # which violations are there?
python development/dev_tools/profile_check.py -v                 # list every violation
python development/dev_tools/profile_check.py --check            # CI: exit 1 on any difference
python development/dev_tools/profile_check.py --write-baseline   # record the current result
```

| | `profile_check.py` |
| :--- | :--- |
| Needs | a JVM on the `PATH`, Java 11 or newer, and `owlready2`, which ships the OWL API 3.4.3 that it runs |
| Asks | is the ontology, alone and with the Augmentation, in OWL 2 DL, and which violations does the profile checker report |
| Costs | about six seconds |
| Baseline | `development/dev_tools/testdata/profile_baseline.txt` |
| When it cannot run | prints `SKIPPED`, exits 0 |

It does not gate, and it does not run in the pre-commit hook. `check_all.py` runs it.

The check does not fail because the ontology is outside OWL 2 DL. It fails when the
violations differ from the baseline. After a change that you intend, record the result
again with `--write-baseline`.

The report counts the violations of each graph in four ways.

| Count | Meaning |
| :--- | :--- |
| By violation kind | The class name of the violation in the OWL API, for example `UseOfReservedVocabularyForClassIRI` |
| By entity | The class or the property that the violation names |
| By ontology | The ontology that holds the axiom: OntoGSN-Main or the Augmentation |
| By cause | One of the three causes in the next table |

| Cause | Meaning |
| :--- | :--- |
| The RDF reification terms | An axiom or a rule names `rdf:Statement`, `rdf:subject`, `rdf:predicate` or `rdf:object`. OWL 2 DL reserves these names. |
| The terms of an import that is not followed | The check does not load PROV-O. The checker then finds no declaration for a `prov:` term. These violations come from the setup, not from the Augmentation. |
| Everything else | Any other violation. The report always lists these violations in full. |

Four things are worth knowing before reading the output.

| Topic | What to know |
| :--- | :--- |
| The Augmentation | The check loads it together with OntoGSN-Main, which it imports. Its graph therefore holds the violations of OntoGSN-Main too. |
| The totals | The checker counts each occurrence. A rule that names `rdf:object` two times gives two violations. |
| The SWRL rules | The checker does not report a rule as such. It reports a rule only when the rule names a term that breaks the profile. |
| The Java part | `java/ProfileCheck.java` calls the OWL API. Java runs it from the source, so there is no compile step. |

## The website reports

`reports.py` regenerates the six reports that the website publishes about the ontology and the Augmentation.

| Report | Tool | Written to | Made from |
| :--- | :--- | :--- | :--- |
| Documentation | [WIDOCO](https://github.com/dgarijo/Widoco) 1.4.25 | `docs/documentation/` | `ontology/ontogsn-main.ttl` |
| Pitfall scan | [OOPS!](https://github.com/oeg-upm/OOPS) 0.3.0-SNAPSHOT | `docs/evaluation/oops/` | `ontology/serializations/ontogsn-main.rdf` |
| FAIR assessment | [FOOPS!](https://github.com/oeg-upm/fair_ontologies) 0.4.0 | `docs/evaluation/foops/` | the ontology at `https://w3id.org/OntoGSN/ontology` |
| Documentation of the Augmentation | WIDOCO 1.4.25 | `docs/augmentation/` | `augmentation/ontogsn-augmentation.ttl`, with `ontogsn-main.ttl` as its import |
| Pitfall scan of the Augmentation | OOPS! 0.3.0-SNAPSHOT | `docs/evaluation/augmentation/oops/` | `ontogsn-main.ttl` and `ontogsn-augmentation.ttl`, merged |
| FAIR assessment of the Augmentation | FOOPS! 0.4.0 | `docs/evaluation/augmentation/foops/` | the Augmentation at `https://w3id.org/OntoGSN/augmentation` |

`.github/workflows/reports.yml` runs it when the ontology or the Augmentation changes on `main`, and opens a
pull request with the result. To run it yourself, you need Java 17 or newer. OOPS! also
needs Maven, because it is built from source.

```bash
python development/dev_tools/reports.py --fetch          # regenerate every report that is stale
python development/dev_tools/reports.py --check          # exit 1 if a report is stale
python development/dev_tools/reports.py foops --force    # regenerate one report, even if it is current
```

WIDOCO 1.4.25 writes the heading "Release:" of its page with the date of `terms:created`.
`reports.py` replaces that date with the date of `terms:issued`, which is the date of the
release. WIDOCO 1.4.25 also writes the link to an annotation property with no `#`, so the link
answers 404. `reports.py` adds the `#`.

`--fetch` gets a missing tool before it regenerates a report. It clones the tool next to
this repository, at the version that `reports.py` pins. For example, WIDOCO goes to
`../Widoco`. WIDOCO and FOOPS! run from the JAR of that release, which `--fetch` downloads
into the clone and verifies. OOPS! has no release JAR, so `--fetch` builds it in the clone
with Maven. Nothing is copied into this repository. `--tools-dir` puts the clones in a
different folder.

Each report folder has a `build.json` with the tool version and a checksum of the input. If
neither changed, the report is current, and `reports.py` does not regenerate it.

FOOPS! assesses the published ontology, which is the version on `main`. If the published
copy differs from your files, the run stops. `--wait SECONDS` waits for the published copy
to catch up. `--file` assesses your local Turtle file instead, with fewer checks.

To move to a newer version of a tool, change its entry in `TOOLS` in `reports.py`. The
next run with `--fetch` then regenerates every report that the tool makes. For a tool you
already cloned, check out the new version in the clone first.

## The Playground

The Playground on the website is a copy of the
[OntoGSN Workbench](https://github.com/Tomas-Bueno-Momcilovic/ontogsn_workbench), which has
its own repository. `playground_sync.py` writes the copy to `docs/playground/`.

```bash
python development/dev_tools/playground_sync.py --workbench ../ontogsn_workbench --commit <rev>
python development/dev_tools/playground_sync.py --ontology-only    # copy ontogsn-main.ttl again
python development/dev_tools/playground_sync.py --check            # exit 1 if the copy is not current
```

The script reads the Workbench at one commit, not from the working tree. It leaves out the
paths in `EXCLUDE`, which are the experimental panes and the documentation of the Workbench.
It removes the comments from the SPARQL files, and it replaces the ontology of the Workbench
with `ontology/ontogsn-main.ttl` of this branch.

| File in `docs/playground/` | Who changes it |
| :--- | :--- |
| A copied file | Nobody here. Change the Workbench, then sync again. |
| `core/app.config.js`, `data/documents/welcome.md` | You. They are the Playground versions of two Workbench files. The first gives the name, the link back to the website and the panes, without the excluded panes. The welcome text names the Playground. The script does not overwrite them. It tells you when the Workbench file changed. After you bring the change over, run the sync with `--reviewed`. |
| `README.md` | You |
| `VENDOR.json` | The script. It records the commit and a checksum of each copied file. |

`--check` needs no Workbench, so CI and the hook can run it. After a change to
`ontogsn-main.ttl`, the ontology copy is stale until the release. `check_all.py --fix` then
copies the ontology again.

## How an axiom is identified, and why not the obvious way

A decision points at its axiom through `gsndesign:structuralKey` — the blank-node-free
`(subject, predicate, object)` key from `ttl_model.py` and `shapes_model.py`. The verbatim
Turtle is stored too, as `gsndesign:statementText` plus a checksum, but as *evidence*, never
as identity.

Two approaches were rejected:

- **Quoting the triple** (RDF-star / `owl:Axiom` reification). Only ~62% of decisions are
  triple-shaped; 17% record a decision *not* to add anything, and ~20% are OWL restrictions
  or SWRL rules that are blank-node subgraphs. The ontology already shows the failure mode —
  its `owl:Axiom` blocks point at `owl:annotatedTarget _:genid83`, and blank-node ids are
  regenerated on every re-save.
- **Storing the verbatim RDF/XML** and diffing it. It was already stale: the design document
  still carried `http://www.semanticweb.org/momcilovic/ontologies/2024/1/gsn#` after the
  ontology moved to `https://w3id.org/OntoGSN/ontology#`, so every record would have failed.
  Serialized text also varies in whitespace, attribute order and nesting.

So axioms are compared **structurally** and rendered blank-node-free. Neither `ttl_model.py`
nor `shapes_model.py` ever emits a blank-node identifier, which is what lets a decision keep
pointing at the same axiom when a file is re-saved or reformatted.

## Two deliberate rules in `prov_check.py`

- **Ontology file metadata is out of scope.** Statements on the `owl:Ontology` node
  (`dc:modified`, `owl:versionInfo`, `schema:url`, …) are never reported as undocumented.
  They re-drift on every release, are recoverable from the ontology, and are not design
  decisions.
- **Several decisions may document one axiom, and several axioms may share a rendering.**
  A decision consumes an unclaimed statement before falling back to a claimed one, so
  `dc:description` and `schema:description` — which both render as
  `description a AnnotationProperty` — are each matched by their own record.
