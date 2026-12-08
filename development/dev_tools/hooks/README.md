# The commit hook

`pre-commit` runs `check_all.py --strict --staged` before each commit. It runs only the
checks that the staged files affect. It refuses the commit if a generated file is out of
date.

Enable the hook one time in each clone:

```bash
git config core.hooksPath development/dev_tools/hooks
```

To commit without the hook, use `git commit --no-verify`.
