# The test data and the baselines of the checks

A baseline is the recorded result of a check. The check fails if its result differs from the
baseline. Do not edit a baseline by hand. After an intended change, run the script with
`--write-baseline`, and commit the new file.

| File | Script | Content |
| :--- | :--- | :--- |
| `rule_cases.ttl` | `query_check.py`, `reasoner_check.py`, `shacl_check.py` | One small case for each SWRL rule that the example case does not fire. It is test data, and no baseline. |
| `shape_violations.ttl` | `shacl_check.py` | One wrong node for each shape of OntoGSN-Main. Each shape must report its node. It is test data, and no baseline. |
| `coverage_baseline.txt` | `coverage_check.py` | How the design record covers the statements of the GSN standard. |
| `oops_baseline.txt`, `oops_baseline_augmentation.txt` | `oops_check.py` | The pitfalls that OOPS! reports for OntoGSN-Main and for the Augmentation. |
| `profile_baseline.txt` | `profile_check.py` | The violations of the OWL 2 DL profile. |
| `reasoner_baseline.txt` | `reasoner_check.py` | What Pellet derives from the test cases. |
| `shacl_baseline.txt` | `shacl_check.py` | What the shapes report on the example case, before and after the rules, and on the wrong nodes. |
