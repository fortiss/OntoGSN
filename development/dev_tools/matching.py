# -*- coding: utf-8 -*-
"""Normalize a subject, compute checksums, and name what a design decision points at.

The scripts of the design record share these functions: the normal form of a subject,
the checksum of a statement and of a file, the structural key of a record, and the terms
that a statement names.
"""
import hashlib
import re

# the owl:Ontology node; its metadata is not a design decision (decision D7)
ONTOLOGY_NODE = "ontology"

QUOTES = dict.fromkeys(map(ord, "“”„‟"), '"')
QUOTES.update(dict.fromkeys(map(ord, "‘’‚‛"), "'"))
PREFIXES = r"(?:xsd|gsn|rdfs|rdf|owl|skos|schema|dc|terms|vann|swrl|swrlb|swrlx|swrla|cc)"


# --- normalization ------------------------------------------------------------
def norm(s):
    s = (s or "").translate(QUOTES).replace("\xa0", " ").replace("…", "...")
    return re.sub(r"\s+", " ", s).strip()


def nexpr(s):
    s = re.sub(rf"\b{PREFIXES}:", "", norm(s))
    s = s.replace("'", "").replace('"', "").replace("_", "")
    s = re.sub(r"\s+", " ", s).strip()

    def sort_group(m):
        inner = m.group(1)
        for op in (" or ", " and "):
            if op in inner:
                return "(" + op.join(sorted(x.strip() for x in inner.split(op))) + ")"
        return "(" + inner + ")"
    for _ in range(4):
        nxt = re.sub(r"\(([^()]*)\)", sort_group, s)
        if nxt == s:
            break
        s = nxt
    return s.lower()


def nsubj(s):
    s = norm(s)
    if s.startswith("<") and s.endswith(">"):
        inner = despace_names(s[1:-1])
        toks = inner.split()
        if len(toks) >= 2 and toks[1].startswith("("):        # implicit subClassOf
            inner = f"{toks[0]} subClassOf {' '.join(toks[1:])}"
        return nexpr(f"<{inner}>")
    return "ontology" if s == "gsn" else nexpr(s)


def despace_names(t):
    """'assurance claim point' -> assuranceclaimpoint, so a quoted multi-word property
    name tokenizes as one word. Never touches the inside of a "double-quoted literal",
    where single quotes are content (e.g. renderedAs "cross ('X') superimposed ...")."""
    return "".join(
        part if part.startswith('"')
        else re.sub(r"'([^']+)'", lambda m: m.group(1).replace(" ", ""), part)
        for part in re.split(r'("[^"]*")', t))


def checksum(ttl):
    """Short fingerprint of the axiom a sentence was written for."""
    return hashlib.sha1((ttl or "").encode("utf-8")).hexdigest()[:8] if ttl else ""


def file_checksum(path):
    """SHA-256 of a text file's content, with line endings normalised.

    Hashing the raw bytes makes the value depend on how git checked the file out: the
    same commit hashes one way on Windows (CRLF) and another on Linux (LF), so a checksum
    recorded on one platform reports the file as edited in place on the other. CI caught
    exactly that on its first run. Normalising makes this a fingerprint of the content,
    which is what it was always meant to be.
    """
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read().replace(b"\r\n", b"\n")).hexdigest()


# --- identity -----------------------------------------------------------------
# The two below answer "what do I call a record, and which terms does it name?" - the identity a
# design decision stores, and the IRIs it links to. prov_add.py and prov_check.py
# both need them, so they live here rather than in either.

QNAME_RE = re.compile(r"\b(gsn|gsnsh):([A-Za-z][A-Za-z0-9_]*)")
PREDICATE_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s*\(")


def structural_key(record):
    """The blank-node-free identity of whatever a decision points at.

    Three shapes, because the three inventories key differently: an axiom by subject /
    predicate / object, a SHACL unit by shape / kind / discriminator, and a rule by its
    name, which is unique across the rule set.
    """
    if "dl" in record:
        return "rule|" + (record.get("label") or record["dl"][:40])
    return "|".join(str(part) for part in record["key"])


def terms_in(text, known):
    """Every ontology or shapes term the statement names.

    Turtle spells them with a prefix; SWRL's DL syntax does not, so bare predicate names
    are admitted only when the ontology actually declares them - otherwise every variable
    and built-in would be reported as a term.
    """
    found = {f"{prefix}:{local}" for prefix, local in QNAME_RE.findall(text)}
    for name in PREDICATE_RE.findall(text):
        if name in known:
            found.add("gsn:" + name)
    return sorted(found)
