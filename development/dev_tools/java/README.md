# The Java source of the profile check

`ProfileCheck.java` asks the OWL API if an ontology is in the OWL 2 DL profile.
`development/dev_tools/profile_check.py` runs the file from its source, so no build step
exists.

The check needs Java 11 or newer. The OWL API is the copy that the Python package owlready2
contains. If Java or owlready2 is missing, the check prints SKIPPED.
