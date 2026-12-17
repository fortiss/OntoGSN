#!/usr/bin/env python3
"""Make sure that the front page makes the same files as Python does.

    python development/dev_tools/browser_check.py --check

The front page makes a pruned file, a skeletal file, the file of a section and the other
formats of a shapes file in the browser: docs/assets/js/og-generate.js runs variants.py in
Pyodide. This check runs the same module in Pyodide under Node, makes each file, and compares
its SHA-256 with the file that variants.py makes in this Python. It does not open a browser.

The check also makes sure that the wheel of rdflib under docs/assets/py/ is the file that
og-generate.js names, in the version of constraints.txt.

It needs Node 22 or later and the package `pyodide` in development/dev_tools/node_modules/.
Without them it reports SKIPPED and exits 0, as the checks that need a JVM do. To install
the package in the version that og-generate.js names:

    python development/dev_tools/browser_check.py --install

The first run reads the package pyparsing from the server of Pyodide, and keeps it in
node_modules/. The later runs read no server.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import variants

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(REPO, "docs", "assets", "js", "og-generate.js")
WHEELS = os.path.join(REPO, "docs", "assets", "py")
CONSTRAINTS = os.path.join(HERE, "constraints.txt")


def constant(name):
    with open(PAGE, encoding="utf-8") as handle:
        found = re.search(r'export const %s = "([^"]+)";' % name, handle.read())
    if not found:
        sys.exit(f"docs/assets/js/og-generate.js states no {name}")
    return found.group(1)


def wheel_problems(wheel):
    """The wheel of the website is the one that the page names, in the pinned version."""
    problems = []
    with open(CONSTRAINTS, encoding="utf-8") as handle:
        pin = re.search(r"^rdflib==(\S+)", handle.read(), re.MULTILINE)
    if not pin:
        problems.append("constraints.txt pins no rdflib")
    elif wheel != f"rdflib-{pin.group(1)}-py3-none-any.whl":
        problems.append(f"og-generate.js names {wheel}, and constraints.txt pins rdflib "
                        f"{pin.group(1)}")
    present = sorted(os.listdir(WHEELS)) if os.path.isdir(WHEELS) else []
    if present != [wheel]:
        problems.append(f"docs/assets/py/ holds {present or 'nothing'}, and the page loads "
                        f"only {wheel}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if a file differs")
    ap.add_argument("--install", action="store_true",
                    help="install the package pyodide with npm, and run no check")
    args = ap.parse_args()

    version, wheel = constant("PYODIDE_VERSION"), constant("RDFLIB_WHEEL")
    problems = wheel_problems(wheel)
    if problems:
        print("\n".join(problems))
        sys.exit(1 if args.check else 0)

    install = ["npm", "install", "--prefix", "development/dev_tools", "--no-save",
               "--no-package-lock", f"pyodide@{version}"]
    if args.install:
        npm = shutil.which("npm")
        if not npm:
            sys.exit("no npm on this machine. Install Node 22 or later.")
        sys.exit(subprocess.run([npm] + install[1:], cwd=REPO).returncode)
    install = "python development/dev_tools/browser_check.py --install"
    node = shutil.which("node")
    if not node:
        print(f"SKIPPED: no Node on this machine. The check needs Node 22 or later, and: {install}")
        return
    if not os.path.isdir(os.path.join(HERE, "node_modules", "pyodide")):
        print(f"SKIPPED: the package pyodide is not installed. Run: {install}")
        return

    result = subprocess.run([node, os.path.join(HERE, "browser_check.mjs"), REPO],
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        print((result.stderr or result.stdout).strip())
        sys.exit(1 if args.check else 0)
    in_browser = json.loads(result.stdout.strip().splitlines()[-1])

    sources = variants.read_sources(variants.SOURCES)
    different, count = [], 0
    for row, scope, section, extension in variants.cells():
        name = variants.name(row, scope, section, extension)
        text = variants.make(sources, row, scope, section, extension)
        count += 1
        if in_browser.get(name) != hashlib.sha256(text.encode("utf-8")).hexdigest():
            different.append(name)
    extra = sorted(set(in_browser) - {variants.name(*cell) for cell in variants.cells()})
    if different or extra:
        if different:
            print(f"{len(different)} of {count} files differ between Pyodide {version} and "
                  f"this Python: {', '.join(different[:10])}")
        if extra:
            print(f"Pyodide made files that variants.py does not list: {', '.join(extra)}")
        sys.exit(1 if args.check else 0)
    print(f"Pyodide {version} with {wheel} makes each of the {count} files as this Python "
          "does, byte for byte")


if __name__ == "__main__":
    main()
