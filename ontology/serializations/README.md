# The files of OntoGSN-Main

The folder holds OntoGSN-Main in three formats.

| File | Content |
| :--- | :--- |
| `ontogsn.ttl` | The ontology in Turtle. This file is the source. Edit only this file. |
| `ontogsn.rdf`, `ontogsn.jsonld` | The same graph in RDF/XML and in JSON-LD. Generated. |
| [`separated/`](separated/README.md) | The ontology in parts, by section of the GSN standard and by scope. Generated. |

After a change of `ontogsn.ttl`, make the generated files again:

```bash
python development/dev_tools/check_all.py --fix
```
