# -*- coding: utf-8 -*-
"""Draw OntoGSN-Augmented as one Graffoo page with four panels, as SVG.

    python development/dev_tools/graffoo_augmented.py            # write the page, report problems
    python development/dev_tools/graffoo_augmented.py --check    # also exit 1 on any problem
    python development/dev_tools/graffoo_augmented.py --out DIR  # write it to another folder

This writes development/design/Graffoo Diagram OntoGSN-Augmented.svg. The page is a second
view of the page "OntoGSN-Augmented" of development/design/Graffoo Diagram.drawio, laid out
by hand in this file: every box has its place and every arrow its path. The four panels are
the three groups of augmentation/README.md and its link properties.

The page has the text sizes and the low boxes of the compact page of graffoo_combined.py,
and it is narrower: 1248 units against 1340. The two pages have the same scale when their
print widths have this proportion. That script holds the drawing code, and the two checks
that run here:

  layout    no box, label or line lies on another, every text fits its box, and no two
            lines cross
  content   the page shows the boxes, the arrows and the property names of the drawio
            page, no more and no fewer, and the ontology has every arrow

Change the drawio page first, then change the panel functions here until both checks
pass. The text is measured with Arial, so this needs Pillow and the Arial font files.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graffoo_check as gc  # noqa: E402
import graffoo_combined as page  # noqa: E402

NAME = "Graffoo Diagram OntoGSN-Augmented.svg"
TITLE = "OntoGSN-Augmented as a Graffoo diagram: artefact provenance, roles, issues and links"
DRAWIO_PAGE = "OntoGSN-Augmented"
W = 1248   # the compact page of graffoo_combined.py is 1340 wide
EVERY = ("(gsn:Argument or gsn:Artefact\nor gsn:AssuranceCase or gsn:GSNElement\n"
         "or gsn:Pattern or gsn:Relationship)")
EVERY_WIDE = ("(gsn:Argument or gsn:Artefact or gsn:AssuranceCase\n"
              "or gsn:GSNElement or gsn:Pattern or gsn:Relationship)")

D = B = E = None   # the page that build() is drawing, and its two drawing calls


def provenance():
    D.start_panel("provenance", "Artefact Provenance", 24, 68, W - 48, 400, "#EDF7F5", "#2E7D6B")
    # ---- what an artefact comes from, and its report
    B("Agent", "class", "prov:Agent", 252, 40, 100)
    B("Report", "class", "sh:ValidationReport", 388, 40, 160)
    B("Entity", "class", "prov:Entity", 16, 138, 92, 52)
    B("Art", "class", "gsn:Artefact", 284, 138, 200, 52)
    E("obj", "Art.t@302 | Agent.b", "gsnaug:generatedBy", lp=(296, 110), la="r")
    E("obj", "Art.t@468 | Report.b", "gsnaug:currentReport", lp=(474, 110), la="l")
    E("obj", "Art.t@356 | y=112 | x=416 | Art.t", "gsnaug:replaces", lp=(386, 97))
    E("obj", "Art.l@151 | Entity.r", "gsnaug:generatedFrom", lp=(196, 151))
    E("sub", "Art.l@177 | Entity.r", "rdfs:subClassOf", lp=(196, 177))
    # ---- the mechanism
    B("bool", "dtype", "xsd:boolean", 684, 40, 124)
    B("str", "dtype", "xsd:string", 820, 40, 108)
    B("set", "dtypex", '{"truth", "validity"}', 940, 40, 158)
    B("Mech", "class", "gsnaug:Mechanism", 794, 138, 160, 52, own=True)
    B("Thing", "class", "owl:Thing", 1104, 144, 82)
    B("IDR", "class", "gsn:InstantiationDataReference", 700, 250, 242)
    E("obj", "Art.r | Mech.l",
      "gsnaug:retrievableWith, gsnaug:retrievedWith\ngsnaug:generableWith, gsnaug:generatedWith\n"
      "gsnaug:checkableWith, gsnaug:checkedWith", lp=(639, 164),
      props=["gsnaug:retrievableWith", "gsnaug:retrievedWith", "gsnaug:generableWith",
             "gsnaug:generatedWith", "gsnaug:checkableWith", "gsnaug:checkedWith"])
    E("data", "Mech.t@814 | y=116 | x=746 | bool.b", "gsnaug:automated", lp=(740, 98), la="r")
    E("data", "Mech.t@874 | str.b", "gsnaug:script", lp=(880, 98), la="l")
    E("data", "Mech.t@934 | y=116 | x=1019 | set.b", "gsnaug:decides", lp=(1025, 98), la="l")
    E("obj", "Mech.r | Thing.l", "gsnaug:readsTerm\ngsnaug:writesTerm\nterms:requires", lp=(1029, 164))
    E("obj", "IDR.t@920 | Mech.b", "gsnaug:instantiableWith\ngsnaug:instantiatedWith",
      lp=(914, 220), la="r")
    B("req", "note",
      "terms:requires is reused\non a mechanism for what\nit needs to run; no axiom\nis stated on it.",
      984, 216, 196, 74)
    # ---- where an artefact is, and its parts
    B("Sys", "class", "gsnaug:System", 16, 250, 130, own=True)
    B("Part", "class", "gsnaug:ArtefactPart", 384, 250, 170, own=True)
    E("sub", "Sys.t | Entity.b", "rdfs:subClassOf", lp=(68, 220), la="l")
    E("obj", "Art.b@296 | y=270 | Sys.r", "gsnaug:storedIn", lp=(221, 270))
    E("obj", "Part.t@400 | Art.b", "gsnaug:partOf", lp=(394, 220), la="r")
    E("sub", "Part.t@468 | Art.b", "rdfs:subClassOf", lp=(474, 220), la="l")
    B("ann", "note",
      "Annotations:\n gsnaug:augmentedOntoGSNVersion\n gsnaug:implements (range gsnaug:Mechanism)",
      16, 310, 326, 60)
    B("subp", "note",
      "Sub-properties of PROV and Dublin Core:\n"
      " generatedBy, generatedWith -> prov:wasAttributedTo   replaces -> prov:wasRevisionOf\n"
      " generatedFrom -> prov:wasDerivedFrom                 partOf -> terms:isPartOf",
      350, 310, 624, 60)


def roles():
    D.start_panel("roles", "Roles", 24, 480, W - 48, 110, "#F6F1FA", "#6B4C9A")
    B("case", "classx", "(gsn:Argument or gsn:AssuranceCase\nor gsn:Goal)", 16, 44, 270)
    B("Sys", "class", "gsnaug:System", 414, 50, 128, own=True)
    B("elem", "classx", "(gsn:Artefact or\ngsn:GSNElement)", 564, 44, 138)
    B("Agent", "class", "prov:Agent", 851, 50, 92)
    B("Role", "class", "gsnaug:Role", 1073, 50, 108, own=True)
    E("obj", "case.r | Sys.l", "gsnaug:assures")
    E("obj", "elem.r | Agent.l", "gsnaug:ownedBy\ngsnaug:reviewedBy")
    E("obj", "Agent.r | Role.l", "gsnaug:hasRole")


def issues():
    D.start_panel("issues", "Issues", 24, 602, W - 48, 250, "#FBF1F3", "#A8475F")
    # ---- upper band: the issue, its response and its audit cycle
    B("Resp", "class", "gsnaug:Response", 16, 50, 150, own=True)
    B("Issue", "class", "gsnaug:Issue", 320, 44, 160, 52, own=True)
    B("Cycle", "class", "gsnaug:AuditCycle", 790, 50, 160, own=True)
    B("Act", "class", "prov:Activity", 1082, 50, 100)
    E("obj", "Resp.r | Issue.l", "gsnaug:respondsTo")
    E("obj", "Issue.r | Cycle.l", "gsnaug:raisedIn")
    E("sub", "Cycle.r | Act.l", "rdfs:subClassOf")
    E("obj", "Issue.r@84 | x=506 | y=112 | x=464 | Issue.b", "gsnaug:supersedes",
      lp=(512, 102), la="l")
    B("irr", "note", "gsnaug:supersedes\nis irreflexive.", 740, 104, 152, 46)
    # ---- lower band: what an issue points at
    B("Agent", "class", "prov:Agent", 16, 177, 100)
    B("types", "classx", "{gsnaug:clarify,\ngsnaug:revise,\ngsnaug:resolve}", 128, 162, 142)
    B("outcomes", "dtypex", '{"resolved", "cannot answer",\n"declined", "infeasible"}', 282, 171, 236)
    B("every", "classx", EVERY, 530, 162, 308)
    B("AC", "class", "gsn:AssuranceCase", 850, 177, 150)
    E("obj", "Issue.b@338 | y=116 | x=66 | Agent.t", "gsnaug:raisedBy\ngsnaug:heldBy", lp=(180, 116))
    E("obj", "Issue.b@368 | y=142 | x=199 | types.t", "gsnaug:issueType", lp=(290, 142))
    E("data", "Issue.b@400 | outcomes.t", "gsnaug:issueOutcome", lp=(406, 151), la="l")
    E("obj", "Issue.b@440 | y=130 | x=684 | every.t", "gsnaug:raisedAgainst", lp=(600, 130))
    E("obj", "AC.t@925 | Cycle.b", "gsnaug:coveredIn", lp=(931, 134), la="l")


def links():
    D.start_panel("links", "Links", 24, 864, W - 48, 190, "#FDF4EA", "#B8691F")
    # ---- an element, the part it comes from and the requirement behind it
    B("Entity", "class", "prov:Entity", 72, 44, 100)
    B("Req", "class", "gsnaug:Requirement", 310, 44, 170, own=True)
    B("GE", "class", "gsn:GSNElement", 634, 44, 134)
    B("Part", "class", "gsnaug:ArtefactPart", 956, 44, 170, own=True)
    E("sub", "Req.l | Entity.r", "rdfs:subClassOf")
    E("obj", "GE.l | Req.r", "gsnaug:requiredBy")
    E("obj", "GE.r | Part.l", "gsnaug:instantiatedFrom")
    # ---- a link or a tag on anything in a case
    B("Thing", "class", "owl:Thing", 185, 104, 82)
    B("every", "classx", EVERY_WIDE, 403, 98, 388)
    B("str", "dtype", "xsd:string", 905, 104, 108)
    E("obj", "every.l | Thing.r", "gsnaug:linksTo")
    E("data", "every.r | str.l", "gsnaug:tag")


PANELS = [provenance, roles, issues, links]


def build():
    """Draw the page. Each panel gets the height that its content needs."""
    global D, B, E
    D = page.Diagram(W, 940, compact=True, title=TITLE, mm=round(210 * W / 1340, 1))
    B, E = D.box, D.edge
    for panel in PANELS:
        panel()
    D.reflow([[p["key"]] for p in D.panels], gap=10, top=34, bottom=10)
    page.legend(D, own="class of the Augmentation", other="class of another vocabulary",
                note="annotations and remarks",
                remark="Several names on one arrow: one property for each name.")
    return D


def compare():
    """Every difference between this page and the drawio page or the ontology."""
    onto = gc.Ontology(gc.AUGMENT, gc.ONTOGSN)
    own = {t: k for t, k in gc.Ontology(gc.AUGMENT).terms.items() if t.startswith("gsnaug:")}
    return page.compare(D, {p["key"]: DRAWIO_PAGE for p in D.panels}, onto, own)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=page.OUT_DIR, help="the folder to write the SVG file to")
    ap.add_argument("--check", action="store_true", help="exit 1 on any problem")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    build()
    layout = D.check()
    content = compare()
    target = os.path.join(args.out, NAME)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(D.svg() + "\n")
    print(f"{target}\n  {D.w} x {D.h}, {len(D.boxes)} boxes, {len(D.edges)} arrows; "
          f"{len(layout)} layout problem(s), {len(content)} content difference(s)")
    for p in layout:
        print("  layout   ", p)
    for p in content:
        print("  content  ", p)
    if args.check and (layout or content):
        sys.exit(1)


if __name__ == "__main__":
    main()
