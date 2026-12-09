# The hooks

`pre-commit` runs `check_all.py --strict --staged --quiet` before each commit. It runs only the
checks that the staged files affect. It refuses the commit if a generated file is out of
date. It also refuses a commit on the branch `main`.

`pre-push` refuses a push to the branch `main` of `fortiss/OntoGSN`. The section "Branches"
of [`development/README.md`](../../README.md) gives the rule and its one exception.

Enable the hooks one time in each clone:

```bash
git config core.hooksPath development/dev_tools/hooks
```

To commit without the checks, use `git commit --no-verify`. This also skips the rule for
`main`.
