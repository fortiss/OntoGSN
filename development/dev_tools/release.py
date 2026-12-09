# -*- coding: utf-8 -*-
"""Do the steps of a release that need no decision.

    python development/dev_tools/release.py prepare --date 2026-12-15   # on the release branch, before the pull request
    python development/dev_tools/release.py prepare --date 2026-12-15 --no-reports
    python development/dev_tools/release.py publish                     # after the merge: say what the release still needs
    python development/dev_tools/release.py publish --push              # create the tags, and update upstream

The steps of a release are in development/README.md, "The steps of a release". A person
decides the versions, writes the CHANGELOG entries and merges the pull request. This script
does the steps between these decisions.

prepare is steps 2 and 3. It runs on the branch release/<version of the framework>. It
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

publish is steps 5 and 8. It reads the versions from the version graph on main of origin,
so it does not depend on the branch of the working tree. It creates each tag that the
release needs and that origin does not have, on the commit of main: the tag of the
framework, the tag of the ontology and the tag of the Augmentation. It never moves a tag.
Then it pushes main and the tags to upstream, and it runs release_check.py --online.
Without --push it only says what it would do.

The script uses the git login of the person who starts it. It stores no token.
"""
import argparse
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
    "SHACL shapes": release_check.SHAPES,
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


def last_release():
    """The git reference of the last release: the newest tag of the framework, or main of
    origin if the framework has no tag yet."""
    tags = [tag for tag in git("tag", "--list", "ontogsn-*").split() if tag]
    if tags:
        return max(tags, key=lambda tag: release_check.version_tuple(tag[len("ontogsn-"):]))
    return "origin/main"


def moved_entries():
    """The entries of the CHANGELOG that the last release does not have."""
    base = last_release()
    before = entries(git("show", base + ":" + release_check.CHANGELOG))
    now = entries(read(release_check.CHANGELOG))
    return base, {key: heading for key, heading in now.items() if key not in before}


def set_dates(date):
    """Write the release date for each component that moved. -> the files that changed."""
    base, moved = moved_entries()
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

    for path in set_dates(args.date):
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
    run("check_all.py", "--strict")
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


def main():
    ap = argparse.ArgumentParser(description="Do the steps of a release that need no decision.")
    commands = ap.add_subparsers(dest="command", required=True)
    one = commands.add_parser("prepare", help="write the release date and the checksums, "
                                              "regenerate the derived files, run every check")
    one.add_argument("--date", required=True, help="the day of the merge, as year-month-day")
    one.add_argument("--no-reports", action="store_true",
                     help="do not regenerate the website reports, which need a JVM")
    two = commands.add_parser("publish", help="create the tags of the release on main of origin, "
                                              "and update upstream")
    two.add_argument("--push", action="store_true",
                     help="create and push. Without it, the script only says what it would do")
    args = ap.parse_args()
    {"prepare": prepare, "publish": publish}[args.command](args)


if __name__ == "__main__":
    main()
