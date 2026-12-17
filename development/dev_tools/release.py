# -*- coding: utf-8 -*-
"""Do the steps of a release that need no decision.

    python development/dev_tools/release.py prepare --date 2026-12-15   # on the release branch, before the pull request
    python development/dev_tools/release.py prepare --date 2026-12-15 --no-reports
    python development/dev_tools/release.py changelog --check           # show the join of the fragments, write nothing
    python development/dev_tools/release.py changelog                   # join the fragments into CHANGELOG.md
    python development/dev_tools/release.py publish                     # after the merge: say what the release still needs
    python development/dev_tools/release.py publish --push              # create the tags, and update upstream

The steps of a release are in development/README.md, "The steps of a release". A person
decides the versions, writes the CHANGELOG entries and merges the pull request. This script
does the steps between these decisions.

prepare is steps 2 and 3. It runs on the branch release/<version of the framework>. It
first joins the changelog fragments, as the command changelog does. Then it
finds the entries of the CHANGELOG that the last release does not have: these are the
components that moved. It writes the release date into the heading of each such entry, into
terms:issued and terms:modified of the files of the component, into the release table of
the CHANGELOG and into CITATION.cff. Then it regenerates the derived files, writes the
checksum of each current release node of the design records, runs the stored queries,
makes the website reports from the files, and runs every check. It commits nothing: read
the diff, and commit.

A date is written only where the file states the date that the heading of the entry had.
So a second run with the same date changes nothing, and a date that a person set to
another day stays.

changelog joins the fragment files of development/changelog.d/ into the open entries of
the CHANGELOG, and it deletes each file that it joined. An entry is open if the last
release does not have its heading. The README of that folder gives the name and the
content of a fragment file. If one file has a defect, the command names each defect and
writes nothing. With --check it prints the items and the difference of the CHANGELOG,
and it writes and deletes nothing.

publish is steps 5 and 8. It reads the versions from the version graph on main of origin,
so it does not depend on the branch of the working tree. It creates each tag that the
release needs and that origin does not have, on the commit of main: the tag of the
framework, the tag of the ontology and the tag of the Augmentation. It never moves a tag.
Then it pushes main and the tags to upstream, and it runs release_check.py --online.
Without --push it only says what it would do.

The script uses the git login of the person who starts it. It stores no token.
"""
import argparse
import difflib
import io
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matching  # noqa: E402
import release_check  # noqa: E402

REPO = release_check.REPO
TOOLS = "development/dev_tools/"
VOCABULARY = "development/design/ontogsn-design.ttl"

# the files that state the release date of a component, by its name in the CHANGELOG
FILES = {
    "Ontology": [release_check.ONTOLOGY],
    "SHACL shapes": [release_check.SHAPES_FULL, release_check.AUGMENTATION_SHAPES],
    "Augmentation": [release_check.AUGMENTATION, release_check.AUGMENTATION_SHAPES],
    "Alignment": [release_check.ALIGNMENT] + release_check.ALIGNMENT_PARTS,
    "Design record": [VOCABULARY] + list(release_check.DESIGN_RECORDS),
}
ENTRY = re.compile(r"^## ({}) (\d+\.\d+(?:\.\d+)?)\b.*$".format("|".join(FILES)), re.M)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def read(path):
    with io.open(os.path.join(REPO, path), encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with io.open(os.path.join(REPO, path), "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def git(*arguments, check=True):
    done = subprocess.run(["git"] + list(arguments), cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8")
    if check and done.returncode:
        sys.exit("git {} failed:\n{}".format(" ".join(arguments), done.stderr.strip()))
    return done.stdout.strip()


def run(script, *arguments):
    """Run a script of this folder, and stop if it fails."""
    print("\n--- {} {}".format(script, " ".join(arguments)).rstrip(), flush=True)
    done = subprocess.run([sys.executable, TOOLS + script] + list(arguments), cwd=REPO)
    if done.returncode:
        sys.exit("\n{} failed. Correct what it reports, and run release.py again.".format(script))


def entries(text):
    """{(component, version): the heading line} for each release entry of a CHANGELOG."""
    return {(match.group(1), match.group(2)): match.group(0).rstrip("\r")
            for match in ENTRY.finditer(text)}


def last_release(since=None):
    """The git reference of the last release: since, if given, else the newest tag of the
    framework, or main of origin if the framework has no tag yet."""
    if since:
        git("rev-parse", "--verify", since + "^{commit}")
        return since
    tags = [tag for tag in git("tag", "--list", "ontogsn-*").split() if tag]
    if tags:
        return max(tags, key=lambda tag: release_check.version_tuple(tag[len("ontogsn-"):]))
    return "origin/main"


def moved_entries(since=None):
    """The entries of the CHANGELOG that the last release does not have."""
    base = last_release(since)
    before = entries(git("show", base + ":" + release_check.CHANGELOG))
    now = entries(read(release_check.CHANGELOG))
    return base, {key: heading for key, heading in now.items() if key not in before}


# The changelog fragments. Each change adds one small file, so two branches do not change
# the same lines of the CHANGELOG. The README of the folder is the standard of the format.
FRAGMENTS = "development/changelog.d/"
# the first part of the name of a fragment file, and the component in the CHANGELOG
FRAGMENT_COMPONENTS = {
    "ontology": "Ontology",
    "shapes": "SHACL shapes",
    "augmentation": "Augmentation",
    "alignment": "Alignment",
    "design": "Design record",
}
# a fragment for an entry that belongs to no component, for example "File names and folders"
GENERAL = "general"
FRAGMENT_NAME = re.compile(r"^({})-[a-z0-9_]+(?:-[a-z0-9_]+)*\.md$".format(
    "|".join(list(FRAGMENT_COMPONENTS) + [GENERAL])))
FIELD = re.compile(r"^(Entry|Heading):[ \t]*(.*?)[ \t]*$")


def fragment_files():
    """The names of the fragment files, in the order of the join."""
    folder = os.path.join(REPO, FRAGMENTS)
    if not os.path.isdir(folder):
        return []
    return sorted(name for name in os.listdir(folder)
                  if name.endswith(".md") and name != "README.md")


def read_fragment(name):
    """-> (the component or None, the title of a general entry or None, the heading or None,
    the lines of the body), or a sentence that states the defect."""
    match = FRAGMENT_NAME.match(name)
    if not match:
        return "the name does not have the form <component>-<slug>.md, with one of {}".format(
            ", ".join(list(FRAGMENT_COMPONENTS) + [GENERAL]))
    lines = [line.rstrip() for line in read(FRAGMENTS + name).replace("\r\n", "\n").split("\n")]
    fields = {}
    while lines and FIELD.match(lines[0]):
        key, value = FIELD.match(lines[0]).groups()
        if key in fields or not value:
            return 'the line "{}:" is empty, or the file has two of them'.format(key)
        fields[key] = value
        lines.pop(0)
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return "the file has no text below its first lines"
    if any(line.startswith("#") for line in lines):
        return 'a line of the text starts with "#". Name a heading in the line "Heading:"'
    component = FRAGMENT_COMPONENTS.get(match.group(1))
    if component and "Entry" in fields:
        return 'the line "Entry:" is only for a file with the name {}-<slug>.md'.format(GENERAL)
    if not component and "Entry" not in fields:
        return 'a file with the name {}-<slug>.md needs the line "Entry:"'.format(GENERAL)
    return component, fields.get("Entry"), fields.get("Heading"), lines


def open_entry(lines, released, component, title):
    """The index of the heading line of the open entry of a component, or of the open entry
    with a title. -> the index, or a sentence that states the defect."""
    for index, line in enumerate(lines):
        if not line.startswith("## "):
            continue
        if component:
            match = ENTRY.match(line)
            if not (match and match.group(1) == component):
                continue
            # the newest entry of the component is the first one
            if line in released:
                return ('the newest entry of the component, "{}", is in the last release. Write '
                        "the heading of the new entry first".format(line))
            return index
        if line[3:] == title or line[3:].startswith(title + " ("):
            if line in released:
                return 'the entry "{}" is in the last release'.format(line)
            return index
    return "CHANGELOG.md has no entry {}".format(
        "of the component " + component if component else 'with the title "{}"'.format(title))


def place(lines, start, heading, body):
    """Put the body at the end of a part of the entry that starts at the line start: the
    part before the first "###" heading, or the part of one "###" heading. A heading that
    the entry does not have becomes a new part at the end of the entry."""
    end = next((index for index in range(start + 1, len(lines))
                if lines[index].startswith("## ")), len(lines))
    parts = [index for index in range(start + 1, end) if lines[index].startswith("### ")]
    if heading is None:
        first, stop = start, (parts[0] if parts else end)
    else:
        first = next((index for index in parts if lines[index] == "### " + heading), None)
        if first is None:
            last = max(index for index in range(start, end) if lines[index])
            lines[last + 1:last + 1] = ["", "### " + heading, ""] + body
            return
        stop = next((index for index in parts if index > first), end)
    last = max(index for index in range(first, stop) if lines[index])
    block = last
    while block > first and lines[block - 1]:
        block -= 1
    # an item joins the list above it, and each other text starts a paragraph
    in_list = block > first and any(line.startswith("- ") for line in lines[block:last + 1])
    lines[last + 1:last + 1] = ([] if in_list and body[0].startswith("- ") else [""]) + body


def join_fragments(check=False, since=None):
    """Join the fragment files into the open entries of the CHANGELOG, and delete them.
    With check, print the result and write nothing. -> the names of the files."""
    names = fragment_files()
    if not names:
        print("no changelog fragment in " + FRAGMENTS)
        return []
    base = last_release(since)
    released = {line.rstrip("\r") for line in
                git("show", base + ":" + release_check.CHANGELOG).split("\n")
                if line.startswith("## ")}
    before = read(release_check.CHANGELOG)
    ending = "\r\n" if "\r\n" in before else "\n"
    lines = before.replace("\r\n", "\n").split("\n")
    defects = []
    for name in names:
        fragment = read_fragment(name)
        if not isinstance(fragment, str):
            component, title, heading, body = fragment
            fragment = open_entry(lines, released, component, title)
        if isinstance(fragment, str):
            defects.append("{}{}: {}".format(FRAGMENTS, name, fragment))
            continue
        print('{}{} -> "{}"{}'.format(FRAGMENTS, name, lines[fragment],
                                      ', "### {}"'.format(heading) if heading else ""))
        place(lines, fragment, heading, body)
    if defects:
        sys.exit("\n".join(defects) + "\nNothing is written. The format is in {}README.md."
                 .format(FRAGMENTS))
    after = ending.join(lines)
    if check:
        print()
        sys.stdout.writelines(difflib.unified_diff(
            before.splitlines(True), after.splitlines(True),
            release_check.CHANGELOG, release_check.CHANGELOG + ", with the fragments", n=2))
        print("\n--check: {} fragment(s) fit. Nothing is written.".format(len(names)))
        return names
    write(release_check.CHANGELOG, after)
    for name in names:
        os.remove(os.path.join(REPO, FRAGMENTS, name))
    print("joined {} fragment(s) into {}, and deleted the files".format(
        len(names), release_check.CHANGELOG))
    return names


def changelog(args):
    join_fragments(check=args.check, since=args.since)


def set_dates(date, since=None):
    """Write the release date for each component that moved. -> the files that changed."""
    base, moved = moved_entries(since)
    if not moved:
        sys.exit("CHANGELOG.md has no entry that {} does not have. Nothing moved.".format(base))
    print("since {}: {}".format(base, ", ".join("{} {}".format(*key) for key in sorted(moved))))

    texts, changed = {}, []

    def change(path, pattern, replacement):
        text = texts.setdefault(path, read(path))
        texts[path] = re.sub(pattern, replacement, text, flags=re.M)

    olds = set()
    for (component, version), heading in sorted(moved.items()):
        stated = DATE.search(heading)
        if not stated:
            sys.exit('CHANGELOG.md: the heading "{}" has no date'.format(heading))
        old = stated.group()
        olds.add(old)
        if old == date:
            continue
        # the first date of the heading is the release date
        change(release_check.CHANGELOG, "^" + re.escape(heading),
               lambda match, heading=heading, old=old: heading.replace(old, date, 1))
        for path in FILES[component]:
            change(path, r'(terms:(?:issued|modified)\s+"){}"'.format(re.escape(old)),
                   r'\g<1>{}"'.format(date))
        if component == "Ontology":
            # the row of the version in the release table
            change(release_check.CHANGELOG,
                   r"^(\| {} \| ){}( \|)".format(re.escape(version), re.escape(old)),
                   r"\g<1>{}\g<2>".format(date))
    # CITATION.cff cites the framework, and a release of the framework has one date
    for old in sorted(olds - {date}):
        change(release_check.CITATION, r'^(date-released:\s*"?){}'.format(re.escape(old)),
               r"\g<1>" + date)

    for path, text in sorted(texts.items()):
        if text != read(path):
            write(path, text)
            changed.append(path)
    return changed


# a release node of a design record, up to the blank line after it
NODE = re.compile(r"^\S+[ \t]*\r?\n[ \t]+a gsndesign:FormalGraph\b.*?(?=\r?\n[ \t]*\r?\n)",
                  re.M | re.S)


def set_checksums():
    """Write gsndesign:fileChecksum of each release node of the design records that describes
    the current version of a file. -> the nodes that changed."""
    changed = []
    for record in release_check.DESIGN_RECORDS:

        def current(match, record=record):
            node = match.group(0)
            path = release_check.first(r'gsndesign:path\s+"([^"]+)"', node)
            recorded = release_check.first(r'gsndesign:fileChecksum\s+"([^"]+)"', node)
            if not (path and recorded and os.path.isfile(os.path.join(REPO, path))):
                return node
            # an older node of the same file stays as it is
            if release_check.first(r'owl:versionInfo\s+"([^"]+)"', node) \
                    != release_check.version_info(path):
                return node
            actual = matching.file_checksum(os.path.join(REPO, path))
            if actual != recorded:
                changed.append("{}: {}".format(record, node.split()[0]))
            return node.replace(recorded, actual, 1)

        text = read(record)
        corrected = NODE.sub(current, text)
        if corrected != text:
            write(record, corrected)
    return changed


def prepare(args):
    if not DATE.fullmatch(args.date):
        sys.exit("--date must have the form year-month-day, for example 2026-12-15")
    framework = release_check.framework_version()
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != "release/" + framework:
        sys.exit("The version graph states OntoGSN {0}, so the release branch is release/{0}. "
                 "This branch is {1}.".format(framework, branch))

    # the fragments first, because the entries of the CHANGELOG state what moved
    join_fragments(since=args.since)
    for path in set_dates(args.date, args.since):
        print("wrote the date into " + path)
    # the generators first, because a checksum is of a generated file too
    run("check_all.py", "--fix", "--no-check")
    for node in set_checksums():
        print("wrote the checksum of " + node)
    run("check_all.py", "--fix", "--verify", "--no-check")
    if args.no_reports:
        print("\n--no-reports: the website reports are not regenerated", flush=True)
    else:
        # from the files, because the published IRIs serve main until the merge
        run("reports.py", "--file")
        run("doc_counts.py")
    # --release: a stale generated file is a failure here, and only here and for main.
    # --no-store: a release runs each check, and takes no result from the result store.
    run("check_all.py", "--strict", "--release", "--no-store")
    print("\nOntoGSN {} is prepared with the date {}. Read the diff, commit, and open the "
          "pull request to main.".format(framework, args.date))


def publish(args):
    git("fetch", "--tags", release_check.WORK_REMOTE)
    main = release_check.WORK_REMOTE + "/main"
    commit = git("rev-parse", main)
    graph = git("show", main + ":" + release_check.VERSION_GRAPH, check=False)
    releases = release_check.framework_releases(graph) if graph else []
    if not releases:
        sys.exit("{} has no version graph. Merge the release branch into main first.".format(main))
    framework, parts = releases[0]
    wanted = [("ontogsn-" + framework, "OntoGSN " + framework),
              ("v" + parts["Ontology"], "OntoGSN-Main {}, in OntoGSN {}".format(
                  parts["Ontology"], framework)),
              ("augmentation-v" + parts["Augmentation"], "OntoGSN-Augmentation {}, in OntoGSN {}"
               .format(parts["Augmentation"], framework))]

    work, why = release_check.remote_refs(release_check.WORK_REMOTE)
    release, why_not = release_check.remote_refs(release_check.RELEASE_REMOTE)
    if work is None or release is None:
        sys.exit("a remote did not answer: {}".format(why or why_not))

    print("{} is at {}, with OntoGSN {}".format(main, commit[:7], framework))
    new = []
    for tag, message in wanted:
        at = work.get("refs/tags/" + tag)
        if at:
            print("  the tag {} exists at {}. It does not move".format(tag, at[:7]))
        else:
            print("  the tag {} does not exist. It goes on {}".format(tag, commit[:7]))
            new.append((tag, message))
    # the tags that upstream lacks: those of origin, and the new ones
    behind = sorted({name for name, at in work.items()
                     if name.startswith("refs/tags/") and release.get(name) != at}
                    | {"refs/tags/" + tag for tag, _ in new})
    main_behind = release.get("refs/heads/main") != commit
    print("  {} lacks {} tag(s){}".format(
        release_check.RELEASE_REMOTE, len(behind),
        ", and its main is behind" if main_behind else ", and its main is current"))

    if not args.push:
        print("\nNothing is pushed. To do these steps, run: python development/dev_tools/"
              "release.py publish --push")
        return
    for tag, message in new:
        git("tag", "-a", tag, "-m", message, commit)
    if new:
        git("push", release_check.WORK_REMOTE, *["refs/tags/" + tag for tag, _ in new])
        print("pushed {} tag(s) to {}".format(len(new), release_check.WORK_REMOTE))
    if main_behind:
        git("push", release_check.RELEASE_REMOTE, commit + ":refs/heads/main")
        print("pushed main to " + release_check.RELEASE_REMOTE)
    if behind:
        git("push", release_check.RELEASE_REMOTE, *behind)
        print("pushed {} tag(s) to {}".format(len(behind), release_check.RELEASE_REMOTE))
    run("release_check.py", "--online")


# a release merged into main before its tags: main holds its entries, so the base is the
# commit of main before the merge
SINCE = ("compare the CHANGELOG with this commit, and not with the last tag of the framework "
         "or main of origin. Use it if the release is merged into main and has no tag yet")


def main():
    ap = argparse.ArgumentParser(description="Do the steps of a release that need no decision.")
    commands = ap.add_subparsers(dest="command", required=True)
    one = commands.add_parser("prepare", help="write the release date and the checksums, "
                                              "regenerate the derived files, run every check")
    one.add_argument("--date", required=True, help="the day of the merge, as year-month-day")
    one.add_argument("--no-reports", action="store_true",
                     help="do not regenerate the website reports, which need a JVM")
    one.add_argument("--since", metavar="COMMIT", help=SINCE)
    two = commands.add_parser("publish", help="create the tags of the release on main of origin, "
                                              "and update upstream")
    two.add_argument("--push", action="store_true",
                     help="create and push. Without it, the script only says what it would do")
    three = commands.add_parser("changelog", help="join the fragment files of "
                                                  "development/changelog.d/ into CHANGELOG.md")
    three.add_argument("--check", action="store_true",
                       help="print the result, and write and delete nothing")
    three.add_argument("--since", metavar="COMMIT", help=SINCE)
    args = ap.parse_args()
    {"prepare": prepare, "publish": publish, "changelog": changelog}[args.command](args)


if __name__ == "__main__":
    main()
