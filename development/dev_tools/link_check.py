# -*- coding: utf-8 -*-
"""Make sure that each link of the website leads somewhere.

    python development/dev_tools/link_check.py            # the links to this repository and to the website
    python development/dev_tools/link_check.py --check    # the same, the form check_all.py calls
    python development/dev_tools/link_check.py --online   # also ask each link for an answer

The pages of the website link to files of this repository on the branch main, for example
to a serialization or to an entry of the CHANGELOG. Such a link breaks when a file moves,
and a link to a new file answers 404 until the file is on main.

Without --online, the script asks no host. It reads each link to the branch main of this
repository as a path of the working tree, and the path must exist. So a link to a file that
a release adds passes before the merge, and a link to a file that does not exist fails
before the merge. A link with an anchor to a Markdown file must name a heading of that
file. A link to a page of the website must name a page: a permalink, or a folder with an
index file.

With --online, the script also asks each link for an answer. A link to this repository, to
the website or to w3id.org must answer 200. Another host can refuse a script, so its
failure is a note. Run it after a merge into main, when GitHub Pages has built the site.

The script also knows what the website must offer: OFFERS lists the things that a reader
of the paper looks for on the website. A thing that no page links to is a note, and no
failure, because a person decides where the link goes.

The script reads the pages that a person writes: the front page, the pages of _pages/,
the Evaluation pages and the navigation. It does not read the pages that a tool
generates, and not the includes of the theme.
"""
import argparse
import concurrent.futures
import glob
import io
import os
import posixpath
import re
import sys
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEBSITE = "docs"

PAGES = ("docs/index.html", "docs/404.md", "docs/_pages/*", "docs/_data/navigation.yml",
         "docs/evaluation/index.md", "docs/evaluation/databases/index.md",
         "docs/evaluation/reasoners/index.md")

# The repository and the website, as the links name them.
REPOSITORY = "https://github.com/fortiss/OntoGSN"
RAW = "https://raw.githubusercontent.com/fortiss/OntoGSN/main/"
SITE = "https://fortiss.github.io/OntoGSN"
W3ID = "https://w3id.org/OntoGSN"
ON_MAIN = re.compile(r"(?:{}/(?:blob|tree)/main/|{})([^#?]*)(?:#(.*))?$".format(
    re.escape(REPOSITORY), re.escape(RAW)))

LINK = re.compile(r'(?:href|src)="([^"]+)"|\]\(([^)\s]+)\)|^\s*url:\s*"?([^"\s]+)', re.M)
SITE_PATH = re.compile(r"\{\{\s*'([^']+)'\s*\|\s*relative_url\s*\}\}")

# What the website must offer, because the paper names it and gives no link to it: a name,
# and a pattern that one link of a page must match.
OFFERS = (
    ("the Augmentation", r"^/augmentation/$"),
    ("the documents of the Augmentation", r"/(?:blob|tree)/main/augmentation(?:/README\.md)?$"),
    ("the OOPS! report of OntoGSN-Main", r"^/evaluation/oops/$"),
    ("the FOOPS! report of OntoGSN-Main", r"^/evaluation/foops/$"),
    ("the OOPS! report of the Augmentation", r"^/evaluation/augmentation/oops/$"),
    ("the FOOPS! report of the Augmentation", r"^/evaluation/augmentation/foops/$"),
    ("the design record", r"/(?:blob|tree)/main/development/design(?:/README\.md)?$"),
    ("the alignments", r"/(?:blob|tree)/main/alignments(?:/README\.md)?$"),
    ("the examples", r"/(?:blob|tree)/main/ontology/example(?:/|$)"),
    ("the replication package", r"(?i)replication"),
)


def read(relative):
    with io.open(os.path.join(REPO, relative), encoding="utf-8") as handle:
        return handle.read()


def anchor(heading):
    """The anchor that GitHub gives a heading: lower case, no punctuation, and a hyphen for
    each space."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def pages():
    found = []
    for pattern in PAGES:
        found += sorted(glob.glob(os.path.join(REPO, pattern)))
    return [os.path.relpath(path, REPO).replace(os.sep, "/") for path in found]


def site_path(page, text):
    """The path at which the website serves a page: its permalink, or its folder."""
    permalink = re.search(r"^permalink:\s*(\S+)", text[:2000], re.M)
    if permalink:
        return permalink.group(1)
    return "/" + posixpath.dirname(page)[len(WEBSITE):].strip("/") + "/"


def links():
    """{link: the pages that have it}. A link to a page of the website is its path, for
    example /tutorial/. A relative link is read from the path of its page."""
    found = {}
    for page in pages():
        text = read(page)
        for groups in LINK.findall(text):
            link = next(group for group in groups if group)
            path = SITE_PATH.fullmatch(link)
            if path:
                link = path.group(1)
            elif "{{" in link or "{%" in link:
                continue
            if link.startswith(("#", "mailto:")):
                continue
            if not link.startswith(("/", "http://", "https://")):
                base = site_path(page, text)
                base = base if base.endswith("/") else posixpath.dirname(base) + "/"
                link = posixpath.normpath(base + link) + ("/" if link.endswith("/") else "")
            found.setdefault(link, []).append(page)
    return found


def site_paths():
    """The paths that the website serves, as far as a link of a page names them: each
    permalink, each folder with an index file, and each file."""
    served = set()
    for folder, folders, files in os.walk(os.path.join(REPO, WEBSITE)):
        folders[:] = [name for name in folders if name not in ("_site", "node_modules", "vendor")]
        relative = os.path.relpath(folder, os.path.join(REPO, WEBSITE)).replace(os.sep, "/")
        base = "/" if relative == "." else "/" + relative + "/"
        for name in files:
            served.add(base + name)
            if name.startswith("index."):
                served.add(base)
            if name.endswith((".md", ".html")):
                with io.open(os.path.join(folder, name), encoding="utf-8", errors="replace") as fh:
                    permalink = re.search(r"^permalink:\s*(\S+)", fh.read(2000), re.M)
                if permalink:
                    served.add(permalink.group(1))
    return served


def local_problem(link, served):
    """Why the link leads nowhere, read without a host. None if it leads somewhere, or if
    only a host can tell."""
    on_main = ON_MAIN.match(link)
    if on_main:
        path, fragment = on_main.group(1).rstrip("/"), on_main.group(2)
        if not os.path.exists(os.path.join(REPO, path)):
            return "the working tree has no {}".format(path)
        if fragment and path.endswith(".md"):
            anchors = {anchor(heading) for heading in re.findall(r"^#+ (.+?)\s*$", read(path), re.M)}
            if re.sub(r"-\d+$", "", fragment) not in anchors and fragment not in anchors:
                return "{} has no heading with the anchor #{}".format(path, fragment)
        return None
    if link.startswith("/"):
        path = link.split("#")[0].split("?")[0]
        if path not in served and path.rstrip("/") + "/" not in served:
            return "the website has no page {}".format(path)
    return None


def address(link):
    return SITE + link if link.startswith("/") else link


def answer(link):
    """The HTTP status of the link, or the name of the error."""
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(address(link), method=method, headers={
            "User-Agent": "link_check", "Accept": "text/html,*/*"})
        try:
            with urllib.request.urlopen(request, timeout=30) as reply:
                return reply.status
        except urllib.error.HTTPError as error:
            # some hosts refuse HEAD, so the second try is a GET
            if method == "GET" or error.code not in (403, 405, 501):
                return error.code
        except (OSError, ValueError) as error:
            return type(error).__name__
    return None


def ours(link):
    return link.startswith(("/", REPOSITORY, RAW, SITE, W3ID))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="accepted for symmetry with the other checks; the script never writes")
    ap.add_argument("--online", action="store_true",
                    help="also ask each link for an answer. Run it after a merge into main")
    args = ap.parse_args()

    found, served = links(), site_paths()
    errors, notes = [], []
    for link in sorted(found):
        problem = local_problem(link, served)
        if problem:
            errors.append("{}: {} ({})".format(found[link][0], link, problem))

    if args.online:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            statuses = dict(zip(sorted(found), pool.map(answer, sorted(found))))
        for link, status in statuses.items():
            if status != 200:
                line = "{}: {} answers {}".format(found[link][0], address(link), status)
                (errors if ours(link) else notes).append(line)

    for name, pattern in OFFERS:
        if not any(re.search(pattern, link) for link in found):
            notes.append("no page of the website links to {}".format(name))

    for line in notes:
        print("note: " + line)
    for line in errors:
        print("BROKEN: " + line)
    print("{} link(s) on {} page(s){}: {} broken, {} note(s)".format(
        len(found), len(pages()), ", asked online" if args.online else "",
        len(errors), len(notes)))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
