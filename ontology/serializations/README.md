# The generated files of OntoGSN-Main

The folder holds the files that are generated from the source, [`../ontogsn-main.ttl`](../ontogsn-main.ttl).

| File | Content |
| :--- | :--- |
| `ontogsn-main.rdf`, `ontogsn-main.jsonld` | The graph of the source in RDF/XML and in JSON-LD. |
| [`separated/`](separated/README.md) | The ontology in parts, by section of the GSN standard and by scope. |

After a change of `ontogsn-main.ttl`, make the generated files again:

```bash
python development/dev_tools/check_all.py --fix
```
