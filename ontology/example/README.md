# The example case

| File | Content |
| :--- | :--- |
| `example_case.ttl` | A test case. Each stored query of [`../queries/`](../queries/README.md) returns a row on it. The last section is malformed on purpose, so that the diagnostic queries and the shapes find something. Do not use it as a model for a real case. |
| `run_rules.py` | Applies the SPARQL rules of [`../queries/rules/`](../queries/rules/README.md) to a case until no rule changes it. |
| [`patterns/`](patterns/README.md) | One GSN pattern. |

Run the rules on a case of your own:

```bash
python ontology/example/run_rules.py case.ttl --out case-materialised.ttl
python ontology/example/run_rules.py case.ttl --dry-run
```

With no file, the script runs on `example_case.ttl` and on the test data in
`development/dev_tools/testdata/`.
