# The hooks

`pre-commit` runs `check_all.py --strict --staged --quiet` before each commit. It runs only the
checks that the staged files affect. It refuses the commit if a check that gates fails. A
stale generated file does not gate here: the hook reports it, and the release regenerates
the derived files. The hook also refuses a commit on the branch `main`.

`pre-push` refuses a push to the branch `main` of `fortiss/OntoGSN`. The section "Branches"
of [`development/README.md`](../../README.md) gives the rule and its one exception.

Then `pre-push` runs `check_all.py --strict --fast --quiet`: each check that needs no JVM and
no Node. It refuses the push if a check that gates fails. The run takes about 20 seconds. It
takes about 2 seconds if the result store holds the results, because a check does not run
again while its inputs are the same. The checks read the working tree, and not the commits
of the push.

Enable the hooks one time in each clone:

```bash
git config core.hooksPath development/dev_tools/hooks
```

To commit without the checks, use `git commit --no-verify`. To push without the checks, use
`git push --no-verify`. Each one also skips the rule for `main`.
