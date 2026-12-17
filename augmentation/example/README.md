# The example data of the Augmentation

| File | Content |
| :--- | :--- |
| `example_issues.ttl` | A small case with issues, reports and artefact parts. The rules run on it, and the result conforms to the shapes. |
| `example_violations.ttl` | One wrong node for each shape. Each shape must report its node. |

Run the test:

```bash
python development/dev_tools/augmentation_check.py
```
