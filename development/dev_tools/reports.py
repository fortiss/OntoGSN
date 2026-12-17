# -*- coding: utf-8 -*-
"""Regenerate the reports the website publishes about the ontology and the Augmentation.

    python development/dev_tools/reports.py                  # regenerate every report that is stale
    python development/dev_tools/reports.py --fetch          # the same, getting a missing tool first
    python development/dev_tools/reports.py oops --force     # regenerate one, even if it is current
    python development/dev_tools/reports.py --check          # exit 1 if a report is stale; runs nothing
    python development/dev_tools/reports.py --online         # also regenerate a report if an IRI that it depends on answers differently

    report               tool     written to                           made from
    widoco               WIDOCO   docs/documentation/                  ontology/ontogsn-main.ttl
    widoco-augmentation  WIDOCO   docs/augmentation/                   augmentation/ontogsn-augmentation.ttl
    oops                 OOPS!    docs/evaluation/oops/                ontology/serializations/ontogsn-main.rdf
    foops                FOOPS!   docs/evaluation/foops/               https://w3id.org/OntoGSN/ontology
    oops-augmentation    OOPS!    docs/evaluation/augmentation/oops/   OntoGSN-Main and the Augmentation, merged
    foops-augmentation   FOOPS!   docs/evaluation/augmentation/foops/  https://w3id.org/OntoGSN/augmentation

.github/workflows/reports.yml runs this when the ontology changes on main, and proposes the
result as a pull request. Run by hand, it does the same thing on this machine.

None of the tools is vendored. --fetch clones a missing one into the folder that holds this
repository, at the version pinned in TOOLS - the layout a person gets by cloning the four
repositories side by side. WIDOCO and FOOPS! publish a JAR with each release, which is
downloaded into the clone and checked against a recorded SHA-256. OOPS! publishes none, so
it is built from the clone with Maven. A tool is fetched only for a report that is about to
be regenerated. --tools-dir puts the clones somewhere else.

Each report folder holds a build.json naming the tool, its version, the input and the
input's checksum. A report whose build.json matches what a run would record is current and
is left alone, and --force regenerates it anyway. That is what stops a re-run from
proposing a change: WIDOCO's page is byte-identical between runs, but the four copies of
the ontology and the WebVOWL data it writes beside it are not - blank-node labels and key
order move - so regenerating and diffing would always find a difference that means nothing.

Two reports also depend on an IRI that is not their input. WIDOCO asks the IRI of the prior
version for a changelog, and FOOPS! tests the version IRI of the published ontology. Such an
IRI can start to answer with no change in this repository: a version IRI answers when the
tag of the version exists, and an IRI of the Augmentation answers when its rule at w3id.org
exists. A run records in build.json, under "resolves", if each of these IRIs answered. With
--online, the script asks them again, and a report whose IRI answers differently is stale.
Without --online, the script asks no host and does not compare the field. The reports
workflow passes --online, and it also runs one time each week, so that such a report is
proposed again with no push.

What each tool is given, and why:

WIDOCO documents ontology/ontogsn-main.ttl, the hand-maintained source. It always names its
page index-en.html, and a copy is saved as index.html so that /documentation/ serves it.
WIDOCO 1.4.25 writes the heading "Release:" with the date of terms:created, which is the
day the ontology was created. The run replaces that date with terms:issued, the date of the
release, and it fails if the heading or the date is missing. WIDOCO 1.4.25 also writes the
link to an annotation property in a list of a domain or a range with no "#", so the link
leaves the page and answers 404. The run adds the "#", and it fails if the page has no
anchor for such a link.

WIDOCO documents the Augmentation from augmentation/ontogsn-augmentation.ttl, on a page of
its own in docs/augmentation/. The page holds the terms that the Augmentation declares, and
not the terms of OntoGSN-Main, which it imports. The import resolves to the file of OntoGSN-Main in
this repository (-import), so the page is made from this commit and not from main. The
folder is not inside docs/documentation/, because the report of OntoGSN-Main replaces that folder
as a whole. WIDOCO also asks the IRI of the prior version for a changelog. While that IRI
does not resolve, the page has no changelog section.

OOPS! reads RDF/XML only. It is given ontology/serializations/ontogsn-main.rdf with the ontology node
retyped, by the function oops_check.py uses for the same reason: written the way rdflib
writes it, that node makes OOPS! report P38 and P39 against an ontology that declares both.
Its command line writes Turtle whose resource names are random UUIDs, so what is published
is a sorted summary of it, oops.json. A checker can stop with an exception, and OOPS! then
logs it and carries on. The page names such a checker in a footnote, so that its missing
row does not read as a pass. The checker of P06 stops in this way, and oops_check.py runs
P06 as a local query instead. The footnote gives the result of that query.

The Augmentation is not a standalone ontology. OOPS! therefore scans it together with
OntoGSN-Main, as the graph that oops_check.augmentation_content() builds: one ontology node, the
Augmentation's, and its import of PROV-O, which OOPS! follows. FOOPS! assesses the
Augmentation as it is published at its own IRI, because the FAIR checks are about that
publication: its metadata, its IRI and its licence.

FOOPS! is given the ontology IRI, not a file. Nine of its 24 checks are about publication -
does the IRI resolve, does it negotiate content, does the version IRI resolve, is the prefix
registered - and a file cannot answer them. The IRI serves main through
raw.githubusercontent.com, which caches for five minutes, so the published copies are first
compared with the files here, and the run waits (--wait) or stops rather than assess the
version before this one. --file assesses ontology/ontogsn-main.ttl instead, 15 checks, to
preview a change that is not on main yet. --check accepts such a report as current, and says
that it is from the file. What the published ontology scores also depends
on things no build.json records - a registry entry, a licence URL that resolves - and
--force re-assesses it.
"""
import argparse
import hashlib
import html
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import oops_check
import ttl_model

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ONTOLOGY_TTL = "ontology/ontogsn-main.ttl"
ONTOLOGY_RDF = "ontology/serializations/ontogsn-main.rdf"
ONTOLOGY_IRI = "https://w3id.org/OntoGSN/ontology"
AUGMENTATION_TTL = "augmentation/ontogsn-augmentation.ttl"
AUGMENTATION_IRI = "https://w3id.org/OntoGSN/augmentation"

# what the IRI serves for each Accept header, and the file here it has to equal
PUBLISHED = [("text/turtle", "ontology/ontogsn-main.ttl"),
             ("application/rdf+xml", "ontology/serializations/ontogsn-main.rdf"),
             ("application/ld+json", "ontology/serializations/ontogsn-main.jsonld")]
POLL_SECONDS = 30

# Bump a tool's number when its page template or the content of its report changes, so that
# its reports are regenerated although no input moved. WIDOCO writes its own page, and the
# run corrects the heading "Release:" and the links to a term with no "#" on it.
TEMPLATE_VERSION = {"widoco": 3, "oops": 4, "foops": 4}

TOOLS = {
    "widoco": {
        "name": "WIDOCO",
        "repository": "https://github.com/dgarijo/Widoco",
        "clone": "Widoco",
        "ref": "v1.4.25",
        "version": "1.4.25",
        "jar": "JAR/widoco-1.4.25-jar-with-dependencies_JDK-17.jar",
        "download": "https://github.com/dgarijo/Widoco/releases/download/v1.4.25/"
                    "widoco-1.4.25-jar-with-dependencies_JDK-17.jar",
        "sha256": "be57a270fffb91e55810fa308717e704a44e2e7c027a3d68125a49da6c8b4e2b",
    },
    "oops": {
        "name": "OOPS!",
        "repository": "https://github.com/oeg-upm/OOPS",
        "clone": "OOPS",
        # the last release, 0.2.0, predates fixes to the P27, P31 and P32 checkers
        "ref": "11572ea6b31cba29dd3f8a443e24311652f059de",
        "version": "0.3.0-SNAPSHOT",
        "build": ["-B", "-q", "-Dmaven.test.skip=true", "clean", "package"],
        "webapp": "target/oops-0.3.0-SNAPSHOT/WEB-INF",
    },
    "foops": {
        "name": "FOOPS!",
        "repository": "https://github.com/oeg-upm/fair_ontologies",
        "clone": "fair_ontologies",
        "ref": "v0.4.0",
        "version": "0.4.0",
        "jar": "JAR/fair_ontologies-0.4.0.jar",
        "download": "https://github.com/oeg-upm/fair_ontologies/releases/download/v0.4.0/"
                    "fair_ontologies-0.4.0.jar",
        "sha256": "ed7db9f6fd029f933726f9305a6464583f30f8f590b07a6f87e499cfacc4f393",
    },
}

# What a report is about. "ttl" is the file whose version and checksum identify it, "iri"
# and "published" are what FOOPS! assesses, and the "oops_" keys are what OOPS! is given.
SUBJECTS = {
    "ontogsn": {
        "ttl": ONTOLOGY_TTL,
        "iri": ONTOLOGY_IRI,
        "published": PUBLISHED,
        "oops_file": ONTOLOGY_RDF,
        "oops_input": f"{ONTOLOGY_RDF}, ontology node retyped by development/dev_tools/oops_check.py",
        "oops_content": oops_check.normalised_ontology,
    },
    "augmentation": {
        "ttl": AUGMENTATION_TTL,
        "iri": AUGMENTATION_IRI,
        # the IRI serves the Turtle file whatever the Accept header asks for
        "published": [("text/turtle", AUGMENTATION_TTL)],
        # the imports that WIDOCO reads from a file of this repository
        "widoco_imports": [ONTOLOGY_TTL],
        "oops_file": f"{ONTOLOGY_TTL} and {AUGMENTATION_TTL}",
        "oops_input": f"{ONTOLOGY_TTL} and {AUGMENTATION_TTL}, merged with the import of PROV-O "
                      "by development/dev_tools/oops_check.py",
        "oops_content": oops_check.augmentation_content,
        # rdflib names the blank nodes of the merged graph anew on each run, so its RDF/XML
        # is not the same twice. The checksum is of what it is made from instead.
        "oops_digest": lambda content: sha256_bytes(b"".join(
            [open(repo_path(path), "rb").read() for path in (ONTOLOGY_TTL, AUGMENTATION_TTL)]
            + [inspect.getsource(f).encode("utf-8")
               for f in (oops_check.augmentation_graph, oops_check.augmentation_content,
                         oops_check.retyped)])),
    },
}

# report: (tool, subject, folder, permalink of the page)
REPORTS = {
    "widoco": ("widoco", "ontogsn", "docs/documentation", None),
    "oops": ("oops", "ontogsn", "docs/evaluation/oops", "/evaluation/oops/"),
    "foops": ("foops", "ontogsn", "docs/evaluation/foops", "/evaluation/foops/"),
    "widoco-augmentation": ("widoco", "augmentation", "docs/augmentation", None),
    "oops-augmentation": ("oops", "augmentation", "docs/evaluation/augmentation/oops",
                          "/evaluation/augmentation/oops/"),
    "foops-augmentation": ("foops", "augmentation", "docs/evaluation/augmentation/foops",
                           "/evaluation/augmentation/foops/"),
}
OUTPUT = {report: folder for report, (_, _, folder, _) in REPORTS.items()}

WIDOCO_OPTIONS = ["-getOntologyMetadata", "-rewriteAll", "-uniteSections", "-webVowl",
                  "-includeAnnotationProperties", "-excludeProvenance", "-noPlaceHolderText",
                  "-lang", "en"]

# All three tools are Java. Before Java 18 the default charset follows the platform, which
# on Windows is not UTF-8, and the ontology is not ASCII.
JAVA_OPTIONS = ["-Dfile.encoding=UTF-8"]

OOPS_NS = "http://oops.linkeddata.es/def#"
OOPS_CATALOGUE = "https://oops.linkeddata.es/catalogue.jsp"
IMPORTANCE = ["CRITICAL", "IMPORTANT", "MINOR"]

# what OOPS! logs around a checker, and when one of them throws
CHECKER_STARTED = re.compile(r"Checking (\S+) \.\.\.\s*$")
CHECKER_FINISHED = re.compile(r"Checking (\S+) done\.\s*$")
CHECKER_CRASHED = "General/unknown error occurred during checking"
EXCEPTION_LINE = re.compile(r"^\s*([\w.$]+(?:Exception|Error))\b")
CHECKER_FRAME = re.compile(r"\bat es\.upm\.fi\.oeg\.oops\.checkers\.(\w+)\.")

FAIR_ORDER = ["Findable", "Accessible", "Interoperable", "Reusable"]
FOOPS_STATUS = {"ok": "passed", "error": "failed"}


class Failed(Exception):
    """A report could not be made. The message says why, and what to do about it."""


def repo_path(relative):
    return os.path.join(REPO, *relative.split("/"))


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def last_lines(text, count=25):
    return "\n".join(text.strip().splitlines()[-count:])


def run(command, cwd=None):
    """Run a command and return what it printed. Raise Failed if it exits non-zero."""
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise Failed(f"{command[0]} is not installed, or not on the PATH") from None
    output = result.stdout + result.stderr
    if result.returncode != 0:
        raise Failed(f"{os.path.basename(command[0])} exited with status {result.returncode}:\n"
                     f"{last_lines(output)}")
    return output


def java():
    found = shutil.which("java")
    if not found:
        raise Failed("no java on the PATH - WIDOCO, OOPS! and FOOPS! all need a JDK 17 or newer")
    return found


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def replace_folder(source, target):
    """Make target hold exactly what source holds, so a file a tool stopped writing goes too.

    The folder itself is emptied rather than removed: on Windows, a folder that a shell or an
    editor has open cannot be removed, although everything in it can.
    """
    os.makedirs(target, exist_ok=True)
    for entry in os.listdir(target):
        path = os.path.join(target, entry)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
    shutil.copytree(source, target, dirs_exist_ok=True)


# ---------------------------------------------------------------------------------------
# the tools

def clone_dir(name, tools_dir):
    return os.path.join(tools_dir, TOOLS[name]["clone"])


def jar_path(name, tools_dir):
    return os.path.join(clone_dir(name, tools_dir), *TOOLS[name]["jar"].split("/"))


def oops_webapp(tools_dir):
    return os.path.join(clone_dir("oops", tools_dir), *TOOLS["oops"]["webapp"].split("/"))


def not_fetched(name, path):
    return Failed(f"{TOOLS[name]['name']} is not at {path} - "
                  f"run: python development/dev_tools/reports.py {name} --fetch")


def head_commit(clone):
    result = subprocess.run(["git", "-C", clone, "rev-parse", "HEAD"],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def fetch(name, tools_dir):
    tool = TOOLS[name]
    clone = clone_dir(name, tools_dir)
    if not os.path.isdir(clone):
        print(f"cloning {tool['repository']} at {tool['ref']} into {clone}")
        # blobless: the whole history, but only the files of the commit that is checked out
        run(["git", "clone", "--quiet", "--filter=blob:none", "--no-checkout",
             tool["repository"] + ".git", clone])
        run(["git", "-C", clone, "checkout", "--quiet", tool["ref"]])
    if "jar" in tool:
        download_jar(name, tools_dir)
    else:
        build_oops(tools_dir)


def download_jar(name, tools_dir):
    tool = TOOLS[name]
    jar = jar_path(name, tools_dir)
    if not (os.path.isfile(jar) and sha256_file(jar) == tool["sha256"]):
        os.makedirs(os.path.dirname(jar), exist_ok=True)
        print(f"downloading {tool['download']}")
        partial = jar + ".part"
        try:
            with urllib.request.urlopen(tool["download"], timeout=300) as response, \
                    open(partial, "wb") as fh:
                shutil.copyfileobj(response, fh)
        except OSError as error:
            raise Failed(f"could not download {tool['download']} ({error})") from None
        digest = sha256_file(partial)
        if digest != tool["sha256"]:
            os.remove(partial)
            raise Failed(f"{tool['download']} has SHA-256 {digest}, not the recorded "
                         f"{tool['sha256']} - refusing to run it")
        os.replace(partial, jar)
    print(f"{tool['name']} {tool['version']}: {jar}")


def build_oops(tools_dir):
    tool = TOOLS["oops"]
    clone = clone_dir("oops", tools_dir)
    webapp = oops_webapp(tools_dir)
    head = head_commit(clone)
    if head != tool["ref"]:
        print(f"note: {clone} is at {head}, not the pinned {tool['ref']}. The report records "
              "the commit it was made with, and CI will regenerate it from the pinned one.")
    # names the commit the build in target/ was made from, so that checking out another
    # commit in the clone causes a rebuild
    marker = os.path.join(clone, "target", "ontogsn-reports-built-from")
    try:
        with open(marker, encoding="utf-8") as fh:
            built = fh.read().strip()
    except OSError:
        built = None
    if built != head or not os.path.isdir(os.path.join(webapp, "classes")):
        maven = os.environ.get("MVN") or shutil.which("mvn")
        if not maven:
            raise Failed("OOPS! publishes no JAR and is built from source, which needs Maven: "
                         "put mvn on the PATH, or its full path in the MVN environment variable")
        print(f"building OOPS! in {clone} - about two minutes the first time")
        run([maven] + tool["build"], cwd=clone)
        write_text(marker, f"{head}\n")
    print(f"OOPS! {tool['version']} ({(head or '?')[:7]}): {webapp}")


# ---------------------------------------------------------------------------------------
# what a report is made from

def version_of(path):
    with open(repo_path(path), encoding="utf-8") as fh:
        match = re.search(r'owl:versionInfo\s+"([^"]+)"', fh.read())
    return match.group(1) if match else "unknown"


def ontology_version():
    return version_of(ONTOLOGY_TTL)


def subject_of(report):
    return SUBJECTS[REPORTS[report][1]]


def tool_of(report):
    return REPORTS[report][0]


def about(record):
    """What a report is about, in words: OntoGSN-Main 1.4.0, or the Augmentation 0.7.0 on it."""
    if "augmentation_version" in record:
        return (f"OntoGSN-Augmentation {record['augmentation_version']}, on OntoGSN-Main "
                f"{record['ontology_version']}")
    return f"OntoGSN-Main {record['ontology_version']}"


def widoco_inputs(report):
    subject = subject_of(report)
    inputs = {"input": subject["ttl"],
              "input_sha256": sha256_file(repo_path(subject["ttl"])),
              "options": WIDOCO_OPTIONS}
    if subject.get("widoco_imports"):
        inputs["imports"] = subject["widoco_imports"]
    return inputs


def oops_inputs(report, content):
    # the checksum is of what OOPS! is given, so a change to the normalisation counts too
    subject = subject_of(report)
    digest = subject.get("oops_digest") or (lambda text: sha256_bytes(text.encode("utf-8")))
    return {"input": subject["oops_input"], "input_sha256": digest(content)}


def foops_inputs(report, from_file):
    # Assessed by IRI, the input is what the IRI serves. The run refuses to start until that
    # equals the files here, so the local Turtle's checksum identifies it.
    subject = subject_of(report)
    return {"input": subject["ttl"] if from_file else subject["iri"],
            "input_sha256": sha256_file(repo_path(subject["ttl"]))}


def depends_on(report, from_file):
    """The IRIs whose answer shapes a report, apart from its input. WIDOCO asks the prior
    version for a changelog. FOOPS! tests the version IRI when it assesses the published
    ontology, and not when it assesses the file."""
    properties = {"widoco": "owl:priorVersion", "foops": "owl:versionIRI"}
    if tool_of(report) not in properties or (tool_of(report) == "foops" and from_file):
        return []
    with open(repo_path(subject_of(report)["ttl"]), encoding="utf-8") as fh:
        match = re.search(properties[tool_of(report)] + r"\s+<([^>]+)>", fh.read())
    return [match.group(1)] if match else []


def resolves(iri):
    """Does the IRI answer 200, to a request for Turtle?"""
    request = urllib.request.Request(iri, headers={"Accept": "text/turtle",
                                                   "User-Agent": "reports.py"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status == 200
    except (OSError, ValueError):
        return False


def with_answers(record, report, from_file):
    """The record with the answer of each IRI that the report depends on, asked now."""
    answers = {iri: resolves(iri) for iri in depends_on(report, from_file)}
    if answers:
        record["resolves"] = answers
    return record


def build_record(report, tool_ref, inputs):
    """What a report is made from. Two runs with the same record make the same report."""
    tool = TOOLS[tool_of(report)]
    record = {"generator": "development/dev_tools/reports.py",
              "template_version": TEMPLATE_VERSION[tool_of(report)],
              "tool": tool["name"],
              "tool_version": tool["version"],
              "tool_source": f"{tool['repository']}/tree/{tool_ref}",
              "ontology_version": ontology_version()}
    if REPORTS[report][1] == "augmentation":
        record["augmentation_version"] = version_of(AUGMENTATION_TTL)
    record.update(inputs)
    return record


def expected_record(report, from_file):
    """The record a run would write now, with every tool at its pinned version."""
    ref = TOOLS[tool_of(report)]["ref"]
    if tool_of(report) == "widoco":
        return build_record(report, ref, widoco_inputs(report))
    if tool_of(report) == "oops":
        return build_record(report, ref, oops_inputs(report, subject_of(report)["oops_content"]()))
    return build_record(report, ref, foops_inputs(report, from_file))


def recorded(name):
    try:
        with open(os.path.join(repo_path(OUTPUT[name]), "build.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def stale_fields(name, from_file, online=False):
    """The fields of build.json a run would change. Empty means the report is current.
    The field "resolves" is compared only with `online`, because it needs a host."""
    old = recorded(name)
    if old is None:
        return ["build.json, which is missing"]
    new = expected_record(name, from_file)
    if online:
        with_answers(new, name, from_file)
    elif "resolves" in old:
        new["resolves"] = old["resolves"]
    return sorted(key for key in set(old) | set(new) if old.get(key) != new.get(key))


# ---------------------------------------------------------------------------------------
# the pages

def e(text):
    return html.escape(str(text), quote=True)


def page(title, permalink, body):
    """A page of the website. Jekyll puts it in the site's layout."""
    return ("---\n"
            "layout: single\n"
            f'title: "{title}"\n'
            f"permalink: {permalink}\n"
            # the full width of the page, as the other text pages of the site
            "classes: [wide, og-page]\n"
            "---\n"
            "<!-- Generated by development/dev_tools/reports.py. Do not edit by hand. -->\n"
            # what the tools write is text, never Liquid
            "{% raw %}\n" + body + "{% endraw %}\n")


def facts(rows):
    cells = "".join(f"<tr><th>{e(key)}</th><td>{value}</td></tr>\n" for key, value in rows)
    return f"<table>\n{cells}</table>\n"


def tool_link(record):
    label = f"{record['tool']} {record['tool_version']}"
    return f'<a href="{e(record["tool_source"])}">{e(label)}</a>'


def term(iri):
    """An IRI as the code element a reader recognises: gsn:Goal, with the IRI as its tooltip."""
    name = ttl_model.qname(iri)
    return f'<code title="{e(iri)}">{e(iri if name.startswith("<") else name)}</code>'


# ---------------------------------------------------------------------------------------
# WIDOCO

RELEASE_HEADING = re.compile(rb"<h2>Release: [^<]*</h2>")


def issued_date(path):
    """The date of terms:issued in the header of an ontology file."""
    with open(repo_path(path), encoding="utf-8") as fh:
        match = re.search(r'terms:issued\s+"(\d{4}-\d{2}-\d{2})"', fh.read())
    if not match:
        raise Failed(f"{path} has no terms:issued date for the heading of the WIDOCO page")
    return match.group(1)


def correct_release_heading(page_path, ttl):
    """Write the date of the release into the heading that WIDOCO fills from terms:created."""
    with open(page_path, "rb") as fh:
        content = fh.read()
    heading = f"<h2>Release: {issued_date(ttl)}</h2>".encode("utf-8")
    content, found = RELEASE_HEADING.subn(heading, content)
    if found != 1:
        raise Failed(f'the WIDOCO page has {found} headings "Release:", and the run expects 1')
    with open(page_path, "wb") as fh:
        fh.write(content)


# a link whose target is the local name of the IRI in its title, with no "#" before it
TERM_LINK = re.compile(rb'<a href="([^"#:/]+)" title="([^"]*#)\1"')


def correct_term_links(page_path):
    """Add the "#" that WIDOCO leaves out of a link to a term of the page.

    The title of the link is the IRI of the term, and the target is its local name. With no
    "#", a browser reads the target as a file next to the page. Returns the number of links
    that changed, which is 0 when WIDOCO writes the "#" itself."""
    with open(page_path, "rb") as fh:
        content = fh.read()
    missing = sorted({name.decode("utf-8") for name, _ in TERM_LINK.findall(content)
                      if b'id="' + name + b'"' not in content})
    if missing:
        raise Failed("the WIDOCO page links to a term that has no anchor on it: "
                     + ", ".join(missing))
    content, found = TERM_LINK.subn(rb'<a href="#\1" title="\2\1"', content)
    if found:
        with open(page_path, "wb") as fh:
            fh.write(content)
    return found


def make_widoco(tools_dir, report):
    jar = jar_path("widoco", tools_dir)
    if not os.path.isfile(jar):
        raise not_fetched("widoco", jar)
    subject = subject_of(report)
    record = with_answers(build_record(report, TOOLS["widoco"]["ref"], widoco_inputs(report)),
                          report, False)
    # an import that is a file of this repository is read from it, and not from its IRI
    imports = [part for path in subject.get("widoco_imports", [])
               for part in ("-import", repo_path(path))]
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "documentation")
        log = run([java()] + JAVA_OPTIONS + ["-jar", jar, "-ontFile", repo_path(subject["ttl"])]
                  + imports + ["-outFolder", out] + WIDOCO_OPTIONS, cwd=tmp)
        # WIDOCO exits 0 when it cannot load the ontology, so judge it by what it wrote
        written = os.path.join(out, "index-en.html")
        if not os.path.isfile(written):
            raise Failed(f"WIDOCO wrote no index-en.html:\n{last_lines(log)}")
        correct_release_heading(written, subject["ttl"])
        correct_term_links(written)
        shutil.copyfile(written, os.path.join(out, "index.html"))
        write_json(os.path.join(out, "build.json"), record)
        replace_folder(out, repo_path(OUTPUT[report]))
    return f"documents {about(record)} with WIDOCO {record['tool_version']}"


# ---------------------------------------------------------------------------------------
# OOPS!

def importance_rank(level):
    return IMPORTANCE.index(level) if level in IMPORTANCE else len(IMPORTANCE)


def oops_pitfalls(model_path):
    """The pitfalls in the Turtle the OOPS! command line writes, sorted so that a re-run
    produces the same list: most important first, then by code."""
    from rdflib import Graph, Namespace, RDF, URIRef
    oops = Namespace(OOPS_NS)
    graph = Graph()
    graph.parse(model_path, format="turtle")
    pitfalls = []
    for node in graph.subjects(RDF.type, oops.pitfall):
        elements = []
        for value in graph.objects(node, oops.hasAffectedElement):
            # A value can name a group OOPS! describes on its own - for P30, the classes it
            # suspects are equivalent - rather than a term of the ontology. The group's IRI is
            # a random UUID, so it is replaced by its members.
            members = sorted(str(member) for member in
                             graph.objects(URIRef(str(value)), oops.hasAffectedElement))
            elements.append(members or [str(value)])
        pitfalls.append({
            "code": str(graph.value(node, oops.hasCode) or "").split(" - ", 1)[0].strip(),
            "title": str(graph.value(node, oops.hasName) or ""),
            "importance": str(graph.value(node, oops.hasImportanceLevel) or "").upper(),
            "cases": int(str(graph.value(node, oops.hasNumberAffectedElements) or 0)),
            "description": str(graph.value(node, oops.hasDescription) or ""),
            "elements": sorted(elements),
        })
    pitfalls.sort(key=lambda p: (importance_rank(p["importance"]), p["code"]))
    return pitfalls


def oops_crashes(log):
    """The checkers that stopped with an exception. OOPS! logs each one and carries on."""
    crashes, running, crash = [], None, None
    for line in log.splitlines():
        started, finished = CHECKER_STARTED.search(line), CHECKER_FINISHED.search(line)
        if started or finished:
            running, crash = (started.group(1) if started else None), None
        elif CHECKER_CRASHED in line and running:
            crash = {"checker": running, "pitfall": None, "error": None}
            crashes.append(crash)
        elif crash:
            exception, frame = EXCEPTION_LINE.match(line), CHECKER_FRAME.search(line)
            if exception and not crash["error"]:
                crash["error"] = exception.group(1)
            if frame and not crash["pitfall"]:
                crash["pitfall"] = frame.group(1)
    return sorted(crashes, key=lambda c: c["checker"])


def oops_counts(result):
    pitfalls = result["pitfalls"]
    counts = ", ".join(f"{sum(1 for p in pitfalls if p['importance'] == level)} {level.lower()}"
                       for level in IMPORTANCE)
    return f"{len(pitfalls)} pitfalls ({counts})"


def oops_summary(result):
    summary = oops_counts(result)
    missed = [c["pitfall"] or c["checker"] for c in result["not_evaluated"]]
    if missed:
        summary += f", {', '.join(missed)} not evaluated by OOPS!"
    return summary


def local_checks(report, crashes):
    """Add the result of the local query to each crashed checker that oops_check.py replaces.

    That is P06 only: oops_check.py runs it as a SPARQL query, on the graph that OOPS! scans.
    """
    for crash in crashes:
        if crash["pitfall"] == "P06":
            graph = oops_check.SUBJECTS[REPORTS[report][1]][1]()
            crash["local_check"] = {"script": "development/dev_tools/oops_check.py",
                                    "cycles": oops_check.class_cycles(graph)}
    return crashes


def oops_footnote(crash):
    """What a reader has to know about a pitfall that OOPS! did not evaluate."""
    text = (f"OOPS! did not evaluate {e(crash['pitfall'] or crash['checker'])}"
            + (" (cycles in the class hierarchy)" if crash["pitfall"] == "P06" else "")
            + f", because its checker stopped with <code>{e(crash['error'] or 'an error')}</code>.")
    local = crash.get("local_check")
    if local is None:
        return text + " The table does not show this pitfall, even if the ontology has it."
    cycles = local["cycles"]
    found = ("It found no cycle." if not cycles else
             f"It found {len(cycles)} classes in a cycle: "
             + ", ".join(f"<code>{e(name)}</code>" for name in cycles) + ".")
    return (f"{text} A local query in <code>{e(local['script'])}</code> runs the same check "
            f"on the same graph. {found}")


def oops_page(report, result, record):
    subject = subject_of(report)
    pitfalls, crashes = result["pitfalls"], result["not_evaluated"]
    body = [
        "<p>OOPS! (OntOlogy Pitfall Scanner!) compares an ontology with a "
        f'<a href="{OOPS_CATALOGUE}">catalogue of frequent modelling mistakes</a>. The '
        "catalogue calls each mistake a pitfall, and gives it an importance: critical, "
        f"important or minor. This page lists the pitfalls that OOPS! found in "
        f"{e(about(record))}.</p>\n",
        oops_scope(report),
        facts([("Ontology", f"{e(about(record)[:1].upper() + about(record)[1:])}, "
                            f"<code>{e(subject['oops_file'])}</code>"),
               ("Tool", tool_link(record)),
               ("Result", e(oops_counts(result)) + "".join(
                   f'<sup id="fnref:{n}"><a href="#fn:{n}" class="footnote" rel="footnote" '
                   f'role="doc-noteref">{n}</a></sup>' for n in range(1, len(crashes) + 1))),
               ("Data", '<a href="oops.json">oops.json</a>, <a href="build.json">build.json</a>')]),
        "<h2>Pitfalls</h2>\n",
    ]
    if pitfalls:
        rows = []
        for p in pitfalls:
            elements = ", ".join(" and ".join(term(iri) for iri in group)
                                 for group in p["elements"]) or "the ontology as a whole"
            rows.append(f"<tr><td>{e(p['code'])}</td><td>{e(p['title'])}</td>"
                        f"<td>{e(p['importance'].capitalize())}</td><td>{p['cases']}</td>"
                        f"<td>{elements}</td></tr>\n")
        body.append("<table>\n<thead><tr><th>Code</th><th>Pitfall</th><th>Importance</th>"
                    "<th>Cases</th><th>Affected elements</th></tr></thead>\n<tbody>\n"
                    + "".join(rows) + "</tbody>\n</table>\n")
        body.append("<h2>What the pitfalls mean</h2>\n<dl>\n" + "".join(
            f"<dt>{e(p['code'])} {e(p['title'])}</dt>\n<dd>{e(p['description'])}</dd>\n"
            for p in pitfalls) + "</dl>\n")
    else:
        body.append("<p>OOPS! found no pitfalls.</p>\n")
    if crashes:
        # the markup that the site's Markdown converter writes for a footnote
        body.append(
            '<div class="footnotes" role="doc-endnotes">\n<ol>\n' + "".join(
                f'<li id="fn:{n}"><p>{oops_footnote(c)} <a href="#fnref:{n}" '
                f'class="reversefootnote" role="doc-backlink">&#8617;</a></p></li>\n'
                for n, c in enumerate(crashes, 1))
            + "</ol>\n</div>\n")
    title = "OOPS! pitfall scan" + (" of the Augmentation" if REPORTS[report][1] == "augmentation"
                                    else "")
    return page(title, REPORTS[report][3], "".join(body))


def oops_scope(report):
    """For the Augmentation, what the scan covers. Nothing for OntoGSN-Main."""
    if REPORTS[report][1] != "augmentation":
        return ""
    return ("<p>The Augmentation extends OntoGSN-Main and is not used without it. OOPS! therefore "
            "scans the two as one graph. The graph keeps the Augmentation's import of PROV-O, "
            "which OOPS! loads, so the table also lists the pitfalls of PROV-O's own terms. "
            f'The <a href="{e("../../oops/")}">scan of OntoGSN-Main</a> lists the pitfalls of '
            "OntoGSN-Main alone.</p>\n")


def make_oops(tools_dir, report):
    webapp = oops_webapp(tools_dir)
    if not os.path.isdir(os.path.join(webapp, "classes")):
        raise not_fetched("oops", webapp)
    content = subject_of(report)["oops_content"]()
    ref = head_commit(clone_dir("oops", tools_dir)) or TOOLS["oops"]["ref"]
    record = build_record(report, ref, oops_inputs(report, content))
    classpath = os.pathsep.join([os.path.join(webapp, "classes"), os.path.join(webapp, "lib", "*")])
    with tempfile.TemporaryDirectory() as tmp:
        write_text(os.path.join(tmp, "ontogsn-main.rdf"), content)
        # The command line has no option for where to write: it is always tstOut.model.ttl,
        # in the working directory.
        log = run([java()] + JAVA_OPTIONS + ["-cp", classpath, "es.upm.fi.oeg.oops.Cli",
                                             "--input-file", "ontogsn-main.rdf"], cwd=tmp)
        model = os.path.join(tmp, "tstOut.model.ttl")
        if not os.path.isfile(model):
            raise Failed(f"OOPS! wrote no tstOut.model.ttl:\n{last_lines(log)}")
        result = {"pitfalls": oops_pitfalls(model),
                  "not_evaluated": local_checks(report, oops_crashes(log))}
        out = os.path.join(tmp, "oops")
        os.makedirs(out)
        write_json(os.path.join(out, "oops.json"), result)
        write_json(os.path.join(out, "build.json"), record)
        write_text(os.path.join(out, "index.html"), oops_page(report, result, record))
        replace_folder(out, repo_path(OUTPUT[report]))
    return oops_summary(result)


# ---------------------------------------------------------------------------------------
# FOOPS!

def published_differences(subject):
    """The local files that differ from what the IRI serves for the same format."""
    differing = []
    for accept, local in subject["published"]:
        request = urllib.request.Request(subject["iri"], headers={"Accept": accept})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                served = response.read()
        except OSError as error:
            differing.append(f"{local} (the {accept} request failed: {error})")
            continue
        with open(repo_path(local), "rb") as fh:
            if fh.read() != served:
                differing.append(local)
    return differing


def wait_for_publication(wait, subject):
    iri = subject["iri"]
    deadline = time.monotonic() + wait
    while True:
        differing = published_differences(subject)
        if not differing:
            return
        if time.monotonic() >= deadline:
            raise Failed(
                f"{iri} does not serve this commit's {', '.join(differing)}, so FOOPS! "
                "would assess another version. The IRI serves main: run this on main, wait a "
                "few minutes for the cache, or use --file to assess the local file instead.")
        print(f"{iri} still serves another version of {', '.join(differing)}; "
              f"checking again in {POLL_SECONDS} seconds")
        time.sleep(POLL_SECONDS)


def fair_rank(category):
    return FAIR_ORDER.index(category) if category in FAIR_ORDER else len(FAIR_ORDER)


def foops_summary(data):
    checks = data["checks"]
    passed = sum(1 for c in checks if c.get("status") == "ok")
    return (f"{round(float(data.get('overall_score', 0)) * 100)}%, "
            f"{passed} of {len(checks)} checks passed")


def foops_page(report, data, record):
    version = e(record["ontology_version"])
    source = subject_of(report)
    if REPORTS[report][1] == "augmentation":
        name = f"OntoGSN-Augmentation {e(record['augmentation_version'])}"
    else:
        name = f"OntoGSN-Main {version}"
    if record["input"] == source["iri"]:
        subject = (f'{name} as published at <a href="{source["iri"]}">'
                   f"{source['iri']}</a>")
    else:
        subject = (f"the file <code>{e(source['ttl'])}</code> of {name}. An "
                   "assessment of a file leaves out the checks that need the published "
                   "ontology")
    checks = sorted(data["checks"], key=lambda c: (fair_rank(c.get("category_id")),
                                                   c.get("principle_id", ""),
                                                   c.get("abbreviation", "")))
    rows = "".join(
        f"<tr><td>{e(c.get('category_id', ''))} ({e(c.get('principle_id', ''))})</td>"
        f"<td><a href=\"{e(c.get('id', ''))}\">{e(c.get('abbreviation', ''))}</a> "
        f"{e(c.get('title', ''))}</td>"
        f"<td>{e(FOOPS_STATUS.get(c.get('status'), c.get('status', '')))}</td>"
        f"<td>{c.get('total_passed_tests', 0)} of {c.get('total_tests_run', 0)}</td>"
        f"<td>{e(c.get('explanation', ''))}</td></tr>\n" for c in checks)
    body = (
        "<p>FOOPS! checks an ontology against the FAIR principles. FAIR stands for findable, "
        f"accessible, interoperable and reusable. FOOPS! assessed {subject}.</p>\n"
        + facts([("Ontology", f"{name[:1].upper() + name[1:]}, <code>{e(record['input'])}</code>"),
                 ("Tool", tool_link(record)),
                 ("Score", e(foops_summary(data))),
                 ("Data", '<a href="foops.json">foops.json</a>, '
                          '<a href="build.json">build.json</a>')])
        + "<h2>Checks</h2>\n<table>\n<thead><tr><th>FAIR principle</th><th>Check</th>"
          "<th>Result</th><th>Tests passed</th><th>Explanation</th></tr></thead>\n<tbody>\n"
        + rows + "</tbody>\n</table>\n")
    title = "FOOPS! FAIR assessment" + (" of the Augmentation"
                                        if REPORTS[report][1] == "augmentation" else "")
    return page(title, REPORTS[report][3], body)


def make_foops(tools_dir, report, from_file, wait):
    jar = jar_path("foops", tools_dir)
    if not os.path.isfile(jar):
        raise not_fetched("foops", jar)
    subject = subject_of(report)
    if from_file:
        target = ["-ontFile", repo_path(subject["ttl"])]
    else:
        wait_for_publication(wait, subject)
        target = ["-ontURI", subject["iri"]]
    record = with_answers(build_record(report, TOOLS["foops"]["ref"],
                                       foops_inputs(report, from_file)), report, from_file)
    with tempfile.TemporaryDirectory() as tmp:
        # The release JAR starts the FOOPS! web service. PropertiesLauncher starts its command
        # line instead, from the same JAR.
        log = run([java()] + JAVA_OPTIONS + ["-Dloader.main=fair.FOOPS", "-cp", jar,
                                             "org.springframework.boot.loader.PropertiesLauncher"]
                  + target + ["-out", "foops.json"], cwd=tmp)
        # FOOPS! also exits 0 when it fails, so judge it by what it wrote
        try:
            with open(os.path.join(tmp, "foops.json"), encoding="utf-8") as fh:
                text = fh.read()
            data = json.loads(text)
        except (OSError, ValueError):
            raise Failed(f"FOOPS! wrote no readable foops.json:\n{last_lines(log)}") from None
        if not data.get("checks"):
            raise Failed(f"FOOPS! ran no checks:\n{last_lines(log)}")
        out = os.path.join(tmp, "foops")
        os.makedirs(out)
        write_text(os.path.join(out, "foops.json"), text.replace("\r\n", "\n"))
        write_json(os.path.join(out, "build.json"), record)
        write_text(os.path.join(out, "index.html"), foops_page(report, data, record))
        replace_folder(out, repo_path(OUTPUT[report]))
    return foops_summary(data)


# ---------------------------------------------------------------------------------------

def report_summary(name, text):
    print(f"{name}: {text}")
    # in GitHub Actions, the job hands this line to the pull request it proposes
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"{name}={text}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Regenerate the WIDOCO, OOPS! and FOOPS! reports the website publishes.")
    parser.add_argument("reports", nargs="*", metavar="REPORT",
                        help=f"{', '.join(REPORTS)} (default: all of them)")
    parser.add_argument("--fetch", action="store_true",
                        help="before regenerating a report, clone, download or build its tool "
                             "if it is missing")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if a report is stale; runs no tool")
    parser.add_argument("--force", action="store_true",
                        help="regenerate a report even when it is current")
    parser.add_argument("--tools-dir", default=os.path.dirname(REPO), metavar="DIR",
                        help="where the tool clones live (default: the folder that holds "
                             "this repository)")
    parser.add_argument("--file", action="store_true",
                        help="FOOPS!: assess the local Turtle file instead of the published one")
    parser.add_argument("--online", action="store_true",
                        help="also ask the IRIs that a report depends on, and count a changed "
                             "answer as stale")
    parser.add_argument("--wait", type=int, default=0, metavar="SECONDS",
                        help="FOOPS!: how long to wait for the published ontology to match "
                             "the files here (default: 0)")
    args = parser.parse_args()

    names = args.reports or list(OUTPUT)
    unknown = [name for name in names if name not in OUTPUT]
    if unknown:
        parser.error(f"unknown report {', '.join(unknown)} - choose from {', '.join(OUTPUT)}")
    tools_dir = os.path.abspath(args.tools_dir)

    if args.check:
        stale = {name: stale_fields(name, args.file, args.online) for name in names}
        for name in names:
            # A FOOPS! report of a change that is not on main yet can only come from the
            # file. It is current for this commit, and the reports workflow assesses the
            # published ontology after the merge.
            if stale[name] and tool_of(name) == "foops" and not stale_fields(name, True, args.online):
                stale[name] = []
                print(f"{name}: current, from the file. FOOPS! assesses the published one "
                      "after the merge to main")
                continue
            print(f"{name}: " + (f"STALE ({', '.join(stale[name])} changed)"
                                 if stale[name] else "current"))
        if any(stale.values()):
            print("\nregenerate with: python development/dev_tools/reports.py "
                  + " ".join(name for name in names if stale[name]))
            sys.exit(1)
        return

    builders = {"widoco": lambda report: make_widoco(tools_dir, report),
                "oops": lambda report: make_oops(tools_dir, report),
                "foops": lambda report: make_foops(tools_dir, report, args.file, args.wait)}
    failures = []
    for name in names:
        if not args.force and not stale_fields(name, args.file, args.online):
            report_summary(name, "current, not regenerated")
            continue
        try:
            # fetched only now, so that a run with nothing stale costs no download or build
            if args.fetch:
                fetch(tool_of(name), tools_dir)
            report_summary(name, builders[tool_of(name)](name))
        except Failed as error:
            print(f"{name}: FAILED\n{error}")
            failures.append(name)
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
