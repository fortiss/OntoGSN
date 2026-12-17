# The generated files of OntoGSN-Main

The source of OntoGSN-Main is [`../ontogsn-main.ttl`](../ontogsn-main.ttl). Each other file of
the ontology is generated from it. Do not edit a generated file by hand.

## The stored files

| File | Content |
| :--- | :--- |
| `ontogsn-main.rdf`, `ontogsn-main.jsonld` | The graph of the source in RDF/XML and in JSON-LD. |

After a change of `ontogsn-main.ttl`, make the stored files again:

```bash
python development/dev_tools/check_all.py --fix
```

## The files that are made on request

The repository does not store a file with a smaller scope, or the file of one section. The
[download table of the website](https://fortiss.github.io/OntoGSN/) makes such a file in the
browser when you click its cell. The script `development/dev_tools/variants.py` makes the
same file in a copy of the repository:

```bash
python development/dev_tools/variants.py --list
python development/dev_tools/variants.py --row main --scope pruned --section core -o ontogsn-main-pruned-core.ttl
```

The name of a file is `ontogsn-main[-<scope>][-<section>].<format>`. A name with no scope
is a complete file, and a name with no section holds all sections. For example,
`ontogsn-main-core.ttl` is the complete Core GSN section in Turtle.

### Scope

| Scope | Carries | Drops |
| :--- | :--- | :--- |
| `complete` | The OWL axioms, the prose in annotations, the SWRL rules and the publication metadata | Nothing |
| `pruned` | The OWL axioms and the prose in annotations | The SWRL rules, the properties that only the rules derive, and the publication metadata |
| `skeletal` | The OWL axioms only | The prose in annotations, the SWRL rules, the properties that only the rules derive, and the publication metadata |

The properties that only the rules derive have the flag `gsn:inferredOnly true`. A case
never asserts them. A file at each scope states `owl:versionInfo`.

### Section

| Name | Section of the GSN standard |
| :--- | :--- |
| `core` | Core GSN |
| `pattern` | Argument Pattern Extension |
| `modular` | Modular Extension |
| `confidence` | Confidence Argument Extension |
| `dialectic` | Dialectic Extension |

A term is in the section that `development/design/ontogsn-design-sections.ttl` states for it. Each blank node
that a term leads to goes with the term, so a class keeps its restrictions and a rule keeps
its atoms. The five section files hold each triple of the file with all sections.

A section file parses alone. If a section names a term of another section, the file holds
the declaration of that term, and no more of it.

No section has an IRI of its own. The file with all sections and the file of Core GSN have
the IRI of OntoGSN-Main, because each extension builds on Core GSN. The file of an extension
has a blank node as its ontology node, so that a tool can load it together with the file of
Core GSN. A section file states `owl:versionInfo`, and it does not state `owl:versionIRI`.

### Format

| Extension | Format |
| :--- | :--- |
| `.ttl` | Turtle |
| `.rdf` | RDF/XML |
| `.jsonld` | JSON-LD |

The script writes each format in a fixed order, so the same source gives the same file,
byte for byte.

## The check

`python development/dev_tools/variants.py --check` makes each file and stores no file. It
makes sure that each scope loses only what its row in the table names, that the five
sections cover the ontology, and that each file parses back to its graph.
