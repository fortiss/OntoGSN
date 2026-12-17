# -*- coding: utf-8 -*-
"""Check the version graph of the framework, and draw it.

    python development/dev_tools/version_graph.py            # draw the SVG, then check
    python development/dev_tools/version_graph.py --check    # check only, exit 1 on a difference

The version graph is docs/assets/versions/ontogsn-versions.ttl. A person writes it. It
states the version of the OntoGSN framework, the version of each component file, and what
each version depends on. The header of that file names the five kinds of link.

The check compares the graph with the headers of the component files:

- each file states the version that the graph gives it
- each terms:requires link is an owl:imports of the file, and each owl:imports of a file
  in the graph is a terms:requires link
- each version that an alignment file records, for example gsnalign:alignedARGOVersion, is
  the version of a node that the file references, or that it requires directly or through
  another file
- each file is a part of the framework
- the SVG was drawn from the graph as it is now

The drawing has a fixed plan, and SLOTS gives each component its place: OntoGSN-Main and
OntoGSN-Augmentation in the centre, OntoGSN-Design on the left, OntoGSN-Alignments on the
right, and the models outside the framework around the frame. The lines have right angles,
and the lines to one target share a trunk. The script writes the SVG itself, so it needs no
drawing program. The SVG records the checksum of the graph that it was drawn from, and the
check compares that value.
"""
import argparse
import html
import io
import os
import re
import sys

from rdflib import Graph, Namespace, OWL, RDFS
from rdflib.namespace import DCTERMS, PROV

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matching  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GRAPH = "docs/assets/versions/ontogsn-versions.ttl"
SVG = "docs/assets/versions/ontogsn-versions.svg"
GSNDESIGN = Namespace("https://w3id.org/OntoGSN/design#")

FRAMEWORK_VERSION = r"\d{4}\.\d{2}\.\d+"

# the place of each component in the drawing, by the name of its node without the version
SLOTS = {"main": "top", "augmentation": "bottom", "design": "left", "alignments": "right"}

# slot -> (fill of a node, border, fill of the panel)
COLORS = {
    "top": ("#d3e4f5", "#1f5a93", "#eff5fb"),
    "bottom": ("#d5ecd5", "#2f6f3a", "#f0f8f0"),
    "right": ("#fadfc0", "#9a5a12", "#fdf4e8"),
    "left": ("#e3d9f1", "#5b3f8c", "#f5f1fa"),
}
OUTSIDE = ("#efefef", "#777777")
INK = "#2b2b2b"
FONT = "Helvetica, Arial, sans-serif"

# link -> (words of the legend, colour, dashes, width, arrowhead)
LINKS = (
    (DCTERMS.requires, "imports", INK, None, 1.5, "solid"),
    (DCTERMS.references, "names terms of", INK, "5 4", 1.5, "solid"),
    (DCTERMS.source, "renders", INK, "1.5 4.5", 2.0, "solid"),
    (DCTERMS.subject, "is a design record of", "#8a8a8a", None, 1.4, "open"),
)

# The x positions of the plan. The y positions follow from the number of files.
FRAME_X, FRAME_Y = 24, 58
LEFT_PANEL_X, LEFT_PANEL_W, LEFT_NODE_X, LEFT_NODE_W, LEFT_TRUNK_X = 44, 286, 82, 232, 60
RECORD_TRUNK_X = 362          # the design records of the top component join here
RECORD_LANES = (388, 402)     # to a part of the top component, to the bottom component
CENTRE_PANEL_X, CENTRE_PANEL_W, CENTRE_NODE_X, LEAD_W, PART_W = 420, 300, 438, 264, 200
CENTRE_LANE_X = 670           # between the two centre components, and down to a model
IMPORT_TRUNK_X, IMPORT_LANE_X = 768, 744
RIGHT_PANEL_X, RIGHT_PANEL_W, RIGHT_LEAD_X, RIGHT_LEAD_W = 816, 266, 830, 238
RIGHT_TRUNK_X, RIGHT_NODE_X, RIGHT_NODE_W = 844, 864, 204
OUTSIDE_X, OUTSIDE_W = 1140, 228
FIRST_ROW_Y, LEFT_PITCH, RIGHT_FIRST_Y, RIGHT_PITCH = 128, 73, 200, 58


def path_of(relative):
    return os.path.join(REPO, relative)


def read(relative):
    return io.open(path_of(relative), encoding="utf-8").read()


def local(node):
    return str(node).split("#")[-1]


class Versions:
    """The graph, with the lookups that the check and the drawing share."""

    def __init__(self):
        self.graph = Graph().parse(path_of(GRAPH), format="turtle")
        g = self.graph
        self.nodes = sorted(set(g.subjects(OWL.versionInfo, None)), key=str)
        self.version = {n: str(g.value(n, OWL.versionInfo)) for n in self.nodes}
        self.label = {n: str(g.value(n, RDFS.label)) for n in self.nodes}
        self.path = {n: str(p) for n, p in g.subject_objects(GSNDESIGN.path)}
        self.iri = {n: str(o) for n, o in g.subject_objects(PROV.specializationOf)}
        self.frameworks = [n for n in self.nodes if n not in self.iri]

    def targets(self, node, link):
        return sorted(self.graph.objects(node, link), key=str)

    def closure(self, node, link):
        """The node and each node that the link leads to, directly or through another."""
        found, queue = [], [node]
        while queue:
            current = queue.pop(0)
            if current not in found:
                found.append(current)
                queue.extend(self.targets(current, link))
        return found

    def parts(self, node):
        return self.closure(node, DCTERMS.hasPart)

    def name(self, node):
        """The label without the version at its end."""
        label, version = self.label[node], self.version[node]
        return label[:-len(version)].strip() if label.endswith(version) else label


def header_imports(text):
    """The IRIs of the owl:imports that follows the owl:Ontology declaration."""
    match = re.search(r"owl:Ontology\s*;\s*owl:imports\s+((?:<[^>]+>\s*,?\s*)+)", text)
    return set(re.findall(r"<([^>]+)>", match.group(1))) if match else set()


def check(versions):
    problems = []
    v = versions
    if len(v.frameworks) != 1:
        return ["the graph must have one node without prov:specializationOf, the framework; "
                "it has %d" % len(v.frameworks)]
    framework = v.frameworks[0]
    if not re.fullmatch(FRAMEWORK_VERSION, v.version[framework]):
        problems.append("the framework version %r is not of the form year.month.counter"
                        % v.version[framework])
    in_framework = set(v.parts(framework))
    by_iri = {iri: node for node, iri in v.iri.items()}

    for node in v.nodes:
        if node not in v.path:
            continue
        name, relative = local(node), v.path[node]
        if not os.path.exists(path_of(relative)):
            problems.append("%s: the file %s does not exist" % (name, relative))
            continue
        text = read(relative)
        stated = re.search(r'owl:versionInfo\s+"([^"]+)"', text)
        stated = stated.group(1) if stated else None
        if stated != v.version[node]:
            problems.append("%s: the graph states %s, and %s states %s"
                            % (name, v.version[node], relative, stated))
        if not v.label[node].endswith(v.version[node]):
            problems.append("%s: the label %r does not end with the version"
                            % (name, v.label[node]))
        if node not in in_framework:
            problems.append("%s: no terms:hasPart leads from the framework to this node" % name)

        imports = header_imports(text)
        required = v.targets(node, DCTERMS.requires)
        for target in required:
            if v.iri.get(target) not in imports:
                problems.append("%s: terms:requires %s, but %s does not import <%s>"
                                % (name, local(target), relative, v.iri.get(target)))
        for iri in sorted(imports):
            if iri in by_iri and by_iri[iri] not in required:
                problems.append("%s: %s imports <%s>, but the graph has no terms:requires %s"
                                % (name, relative, iri, local(by_iri[iri])))

        near = v.closure(node, DCTERMS.requires)[1:] + v.targets(node, DCTERMS.references)
        near_versions = {v.version[target] for target in near}
        for kind, value in re.findall(r'^\s+gsnalign:aligned(\w+)Version\s+"([^"]+)"', text,
                                      re.MULTILINE):
            if value not in near_versions:
                problems.append("%s: %s records %s version %r, and no node that it requires "
                                "or references has that version" % (name, relative, kind, value))

    if not os.path.exists(path_of(SVG)):
        problems.append("%s does not exist; run version_graph.py" % SVG)
    else:
        recorded = re.search(r"drawn from sha256 ([0-9a-f]{64})", read(SVG))
        if not recorded or recorded.group(1) != matching.file_checksum(path_of(GRAPH)):
            problems.append("%s was not drawn from the current %s; run version_graph.py"
                            % (SVG, GRAPH))
    return problems


# ---------------------------------------------------------------------------------------
# The drawing
# ---------------------------------------------------------------------------------------

class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    left = property(lambda self: self.x)
    right = property(lambda self: self.x + self.w)
    top = property(lambda self: self.y)
    bottom = property(lambda self: self.y + self.h)
    cx = property(lambda self: self.x + self.w / 2.0)
    cy = property(lambda self: self.y + self.h / 2.0)

    def holds(self, x, y):
        return self.left < x < self.right and self.top < y < self.bottom


class Plan:
    """Where each node, panel and line of the drawing is."""

    def __init__(self, versions):
        self.v = v = versions
        self.framework = v.frameworks[0]
        self.component = {}                       # slot -> the node of the component
        for component in v.targets(self.framework, DCTERMS.hasPart):
            key = local(component).rsplit("-", 1)[0]
            if key not in SLOTS:
                sys.exit("version_graph.py has no place for the component %r; add it to SLOTS"
                         % key)
            self.component[SLOTS[key]] = component
        if set(self.component) != set(SLOTS.values()):
            sys.exit("the drawing needs the components %s" % ", ".join(sorted(SLOTS)))
        self.slot = {}                            # node -> its slot, or where it is outside
        for slot, component in self.component.items():
            for node in v.parts(component):
                self.slot[node] = slot
        self.leads = set(self.component.values())
        self.box, self.panels, self.lines, self.unplaced = {}, [], [], []
        self.place()
        self.route()

    def members(self, slot):
        return self.v.parts(self.component[slot])[1:]

    def links(self, node, *kinds):
        return [t for kind in kinds for t in self.v.targets(node, kind)]

    def place(self):
        v, box = self.v, self.box
        top, bottom = self.component["top"], self.component["bottom"]
        left, right = self.component["left"], self.component["right"]

        # the right column: the files that import the bottom component stand last
        parts = sorted(self.members("right"),
                       key=lambda n: (bottom in v.targets(n, DCTERMS.requires), v.label[n]))
        box[right] = Box(RIGHT_LEAD_X, FIRST_ROW_Y - 24, RIGHT_LEAD_W, 48)
        for i, node in enumerate(parts):
            box[node] = Box(RIGHT_NODE_X, RIGHT_FIRST_Y + RIGHT_PITCH * i - 22, RIGHT_NODE_W, 44)
        self.right_parts = parts

        # the left column: a record stands near the component that it describes
        rank = {"right": 0, "top": 1, "bottom": 2}

        def record_key(node):
            subjects = v.targets(node, DCTERMS.subject)
            ranks = [rank.get(self.slot.get(s), 3) for s in subjects] or [3]
            return (min(ranks), len(subjects), v.label[node])

        records = sorted(self.members("left"), key=record_key)
        for i, node in enumerate(records):
            box[node] = Box(LEFT_NODE_X, FIRST_ROW_Y + LEFT_PITCH * i - 22, LEFT_NODE_W, 44)
        lead_y = FIRST_ROW_Y + LEFT_PITCH * len(records)
        box[left] = Box(LEFT_NODE_X, lead_y - 26, LEFT_NODE_W, 52)
        self.records = records

        # the centre: the top component, and below it the bottom component
        def centre(component, lead_y):
            box[component] = Box(CENTRE_NODE_X, lead_y - 32, LEAD_W, 64)
            low = box[component].bottom
            for i, node in enumerate(self.members(self.slot[component])):
                box[node] = Box(CENTRE_NODE_X, lead_y + 54 + 54 * i, PART_W, 44)
                low = box[node].bottom
            return Box(CENTRE_PANEL_X, lead_y - 46, CENTRE_PANEL_W, low + 14 - (lead_y - 46))

        top_panel = centre(top, 220)
        wanted = [top_panel.bottom + 74]
        wanted += [box[n].bottom + 24 for n in parts if bottom in v.targets(n, DCTERMS.requires)]
        wanted += [box[n].cy for n in records if bottom in v.targets(n, DCTERMS.subject)][:1]
        bottom_panel = centre(bottom, max(wanted))

        left_panel = Box(LEFT_PANEL_X, 92, LEFT_PANEL_W, box[left].bottom + 14 - 92)
        right_low = max([box[n].bottom for n in parts] + [box[right].bottom])
        if any(bottom in v.targets(n, DCTERMS.requires) for n in parts):
            right_low = max(right_low, box[bottom].cy)
        right_panel = Box(RIGHT_PANEL_X, 92, RIGHT_PANEL_W, right_low + 16 - 92)
        self.panels = [("left", left_panel), ("top", top_panel), ("bottom", bottom_panel),
                       ("right", right_panel)]
        low = max(panel.bottom for _, panel in self.panels)
        self.frame = Box(FRAME_X, FRAME_Y, right_panel.right + 20 - FRAME_X, low + 18 - FRAME_Y)

        # the models outside the framework: next to the file on the right that names them,
        # above the frame if a component renders them, and below the frame otherwise
        outside = [n for n in v.nodes if n not in self.slot and n != self.framework]
        above, below = [], []
        for node in outside:
            users = [p for p in parts if node in self.links(p, DCTERMS.requires,
                                                            DCTERMS.references)]
            if users:
                box[node] = Box(OUTSIDE_X, box[users[0]].cy - 20, OUTSIDE_W, 40)
                self.slot[node] = "outside right"
            elif any(node in v.targets(s, DCTERMS.source) for s in v.nodes):
                above.append(node)
            else:
                below.append(node)
        for i, node in enumerate(above):
            box[node] = Box(box[top].cx - OUTSIDE_W / 2.0 + 250 * i, 8, OUTSIDE_W, 38)
            self.slot[node] = "outside above"
        for i, node in enumerate(below):
            box[node] = Box(CENTRE_LANE_X - OUTSIDE_W / 2.0 + 250 * i, self.frame.bottom + 26,
                            OUTSIDE_W, 38)
            self.slot[node] = "outside below"
        self.outside = outside
        low = max([self.frame.bottom] + [box[n].bottom for n in below])
        self.legend_y = low + 36
        self.width = max([self.frame.right] + [box[n].right for n in outside]) + 24
        self.height = self.legend_y + 24

    def route(self):
        """One list of points for each link. Each line has right angles only."""
        v, box, slot = self.v, self.box, self.slot
        top, bottom = self.component["top"], self.component["bottom"]
        left, right = self.component["left"], self.component["right"]

        def kind(node):
            where = slot.get(node, "")
            return where if where.startswith("outside") or node in self.leads else where + " part"

        def exits(node, targets):
            """The y of each line that leaves the node on one side, the upper target first."""
            ordered = sorted(targets, key=lambda t: box[t].cy)
            step = 16.0 if len(ordered) > 1 else 0
            start = box[node].cy - step * (len(ordered) - 1) / 2.0
            return {t: start + step * i for i, t in enumerate(ordered)}

        for link, _, _, _, _, _ in LINKS:
            for s in v.nodes:
                targets = [t for t in v.targets(s, link) if t in box]
                if s not in box or not targets:
                    continue
                a, leave = box[s], exits(s, targets)
                for t in targets:
                    b, ks, kt = box[t], kind(s), kind(t)
                    if ks == "right part" and kt == "outside right":
                        points = [(a.right, a.cy), (OUTSIDE_X - 19, a.cy),
                                  (OUTSIDE_X - 19, b.cy), (b.left, b.cy)]
                    elif s == right and kt == "right part":
                        points = [(RIGHT_TRUNK_X, a.bottom), (RIGHT_TRUNK_X, b.cy - 8),
                                  (b.left, b.cy - 8)]
                    elif s == right and t == top:
                        points = [(a.left, a.cy + 13), (IMPORT_TRUNK_X, a.cy + 13),
                                  (IMPORT_TRUNK_X, b.cy), (b.right, b.cy)]
                    elif ks == "right part" and t == top:
                        points = [(a.left, a.cy + 8), (IMPORT_TRUNK_X, a.cy + 8),
                                  (IMPORT_TRUNK_X, b.cy), (b.right, b.cy)]
                    elif ks == "right part" and t == bottom and s == self.right_parts[-1] \
                            and b.cy > a.bottom + 8:
                        points = [(a.left + 44, a.bottom), (a.left + 44, b.cy), (b.right, b.cy)]
                    elif ks == "right part" and t == bottom:
                        points = [(a.left, a.cy + 16), (IMPORT_LANE_X, a.cy + 16),
                                  (IMPORT_LANE_X, b.cy), (b.right, b.cy)]
                    elif ks == "left part" and t == left:
                        points = [(a.left, a.cy), (LEFT_TRUNK_X, a.cy), (LEFT_TRUNK_X, b.cy),
                                  (b.left, b.cy)]
                    elif ks == "left part" and t == right:
                        lane = RIGHT_PANEL_X - 24
                        points = [(a.right, leave[t]), (lane, leave[t]), (lane, b.cy),
                                  (b.left, b.cy)]
                    elif ks == "left part" and kt in ("top", "top part", "bottom", "bottom part"):
                        lane = {"top": RECORD_TRUNK_X, "top part": RECORD_LANES[0]}.get(
                            kt, RECORD_LANES[1])
                        points = [(a.right, leave[t]), (lane, leave[t]), (lane, b.cy),
                                  (b.left, b.cy)]
                    elif ks in ("top part", "bottom part") and t in (top, bottom):
                        points = [(a.cx, a.top), (a.cx, b.bottom)]
                    elif s == bottom and t == top:
                        points = [(CENTRE_LANE_X, a.top), (CENTRE_LANE_X, b.bottom)]
                    elif s in (top, bottom) and kt == "outside above":
                        points = [(b.cx, a.top), (b.cx, b.bottom)]
                    elif s in (top, bottom) and kt == "outside below":
                        points = [(CENTRE_LANE_X, a.bottom), (CENTRE_LANE_X, b.top)]
                    elif s == left and kt == "outside below":
                        points = [(a.cx, a.bottom), (a.cx, b.cy), (b.left, b.cy)]
                    else:
                        self.unplaced.append("%s to %s" % (local(s), local(t)))
                        points = [(a.cx, a.cy), (b.cx, b.cy)]
                    self.lines.append((link, tidy(points)))

    def ground(self, x, y):
        """The colour behind a point."""
        for slot, panel in self.panels:
            if panel.holds(x, y):
                return COLORS[slot][2]
        return "#ffffff"


def tidy(points):
    """Drop a point that repeats the point before it or lies on a straight run."""
    out = []
    for point in points:
        if out and out[-1] == point:
            continue
        if len(out) > 1 and ((out[-2][0] == out[-1][0] == point[0])
                             or (out[-2][1] == out[-1][1] == point[1])):
            out[-1] = point
        else:
            out.append(point)
    return out


def number(value):
    text = "%.1f" % value
    return text[:-2] if text.endswith(".0") else text


def rounded(points, radius=7.0):
    """The SVG path of a line, with a small arc at each corner."""
    out = ["M%s,%s" % (number(points[0][0]), number(points[0][1]))]
    for before, corner, after in zip(points, points[1:], points[2:]):
        into = abs(corner[0] - before[0]) + abs(corner[1] - before[1])
        away = abs(after[0] - corner[0]) + abs(after[1] - corner[1])
        r = min(radius, into / 2.0, away / 2.0)
        start = (corner[0] - r * (corner[0] - before[0]) / into,
                 corner[1] - r * (corner[1] - before[1]) / into)
        end = (corner[0] + r * (after[0] - corner[0]) / away,
               corner[1] + r * (after[1] - corner[1]) / away)
        out.append("L%s,%s Q%s,%s %s,%s" % tuple(number(n) for n in start + corner + end))
    out.append("L%s,%s" % (number(points[-1][0]), number(points[-1][1])))
    return " ".join(out)


def crossings(first, second):
    """The points where a run of the second line crosses a run of the first line."""
    found = []
    for a, b in zip(second, second[1:]):
        for c, d in zip(first, first[1:]):
            if a[1] == b[1] and c[0] == d[0]:           # the second runs across, the first up
                x, y = c[0], a[1]
                if min(a[0], b[0]) < x < max(a[0], b[0]) and min(c[1], d[1]) < y < max(c[1], d[1]):
                    found.append((x, y, True))
            elif a[0] == b[0] and c[1] == d[1]:
                x, y = a[0], c[1]
                if min(c[0], d[0]) < x < max(c[0], d[0]) and min(a[1], b[1]) < y < max(a[1], b[1]):
                    found.append((x, y, False))
    return found


def text(x, y, size, words, weight="normal", fill=INK, anchor="middle"):
    return ('<text x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s">'
            '%s</text>' % (number(x), number(y), size, weight, fill, anchor, words))


def node_svg(plan, node):
    v, b = plan.v, plan.box[node]
    slot = plan.slot[node]
    fill, border = COLORS[slot][:2] if slot in COLORS else OUTSIDE
    lead = node in plan.leads
    name = html.escape(v.name(node))
    out = ['<rect x="%s" y="%s" width="%s" height="%s" rx="9" fill="%s" stroke="%s" '
           'stroke-width="%s"/>' % (number(b.x), number(b.y), number(b.w), number(b.h), fill,
                                    border, "2.4" if lead else "1")]
    if node not in v.path:                          # a model outside the framework
        out.append(text(b.cx, b.cy - 3, 12, name, "bold"))
        out.append(text(b.cx, b.cy + 12, 9.5, html.escape(v.version[node].split(";")[0]),
                        fill="#555555"))
    elif slot in ("top", "bottom") and lead:        # a component of the centre
        out.append(text(b.cx, b.cy - 8, 17, name, "bold"))
        out.append(text(b.cx, b.cy + 11, 13, html.escape(v.version[node]), "bold", border))
        out.append(text(b.cx, b.cy + 25, 9.5, html.escape(os.path.basename(v.path[node])),
                        fill="#555555"))
    else:
        out.append(text(b.cx, b.cy - 3, 13 if lead else 12, name, "bold" if lead else "normal"))
        out.append(text(b.cx, b.cy + 12, 9.5,
                        '<tspan font-weight="bold" fill="%s">%s</tspan><tspan fill="#555555">'
                        ' · %s</tspan>' % (border, html.escape(v.version[node]),
                                           html.escape(os.path.basename(v.path[node])))))
    return "\n".join(out)


def line_svg(link, points):
    _, _, colour, dashes, width, head = next(row for row in LINKS if row[0] == link)
    extra = ' stroke-dasharray="%s" stroke-linecap="round"' % dashes if dashes else ""
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s"%s marker-end="url(#%s)"/>'
            % (rounded(points), colour, width, extra, "head-" + head))


def svg_source(plan):
    v, frame = plan.v, plan.frame
    title = ("The versions of the components of %s and what each depends on"
             % v.label[plan.framework])
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'role="img" aria-labelledby="versions-title" font-family="%s">'
           % (plan.width, plan.height, plan.width, plan.height, FONT),
           '<title id="versions-title">%s</title>' % html.escape(title),
           '<defs>',
           '<marker id="head-solid" markerUnits="userSpaceOnUse" markerWidth="10" '
           'markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L9,4 L0,8 z" '
           'fill="%s"/></marker>' % INK,
           '<marker id="head-open" markerUnits="userSpaceOnUse" markerWidth="11" '
           'markerHeight="10" refX="9.5" refY="5" orient="auto"><path d="M1,1 L9.5,5 L1,9 z" '
           'fill="#ffffff" stroke="#8a8a8a" stroke-width="1.2"/></marker>',
           '</defs>',
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (plan.width, plan.height),
           '<rect x="%d" y="%d" width="%d" height="%d" rx="16" fill="#ffffff" stroke="#444444" '
           'stroke-width="1.3"/>' % (frame.x, frame.y, frame.w, frame.h),
           text(frame.x + 20, frame.y + 23, 15, html.escape(v.label[plan.framework]), "bold",
                anchor="start")]
    for slot, panel in plan.panels:
        out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="13" fill="%s" stroke="%s" '
                   'stroke-opacity="0.55"/>' % (number(panel.x), number(panel.y), number(panel.w),
                                                number(panel.h), COLORS[slot][2], COLORS[slot][1]))
    out.append('<g id="links">')
    for index, (link, points) in enumerate(plan.lines):
        for _, earlier in plan.lines[:index]:
            for x, y, across in crossings(earlier, points):
                # a short gap in the line below, so that the two lines do not look joined
                a, b = ((x - 5, y), (x + 5, y)) if across else ((x, y - 5), (x, y + 5))
                out.append('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="6"/>'
                           % (number(a[0]), number(a[1]), number(b[0]), number(b[1]),
                              plan.ground(x, y)))
        out.append(line_svg(link, points))
    out.append('</g>')
    out.append('<g id="nodes">')
    for node in v.nodes:
        if node in plan.box:
            out.append(node_svg(plan, node))
    out.append('</g>')

    out.append('<g id="legend" font-size="11">')
    x, y = frame.x + 4, plan.legend_y
    for link, words, _, _, _, _ in LINKS:
        out.append(line_svg(link, [(x, y), (x + 44, y)]))
        out.append(text(x + 52, y + 4, 11, words, anchor="start"))
        x += 80 + 6.3 * len(words)
    lead_fill, lead_border = OUTSIDE
    out.append('<rect x="%s" y="%s" width="26" height="16" rx="5" fill="#ffffff" stroke="%s" '
               'stroke-width="2.4"/>' % (number(x), number(y - 8), INK))
    out.append(text(x + 34, y + 4, 11, "gives the component its version", anchor="start"))
    x += 34 + 6.3 * 31 + 28
    out.append('<rect x="%s" y="%s" width="26" height="16" rx="5" fill="%s" stroke="%s"/>'
               % (number(x), number(y - 8), lead_fill, lead_border))
    out.append(text(x + 34, y + 4, 11, "is outside the framework", anchor="start"))
    out.append('</g>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


def draw(versions):
    plan = Plan(versions)
    for line in plan.unplaced:
        print("  NO PLAN    the drawing has no rule for the link %s; it is a straight line" % line)
    note = ("<!-- Written by development/dev_tools/version_graph.py. Do not edit.\n"
            "     drawn from sha256 %s of %s -->\n"
            % (matching.file_checksum(path_of(GRAPH)), GRAPH))
    with io.open(path_of(SVG), "w", encoding="utf-8", newline="\n") as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n' + note
                     + svg_source(plan))
    print("wrote %s" % SVG)


STALE = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="write nothing. Exit 3 if only the SVG is older than the graph, "
                         "and exit 1 for each other difference")
    args = ap.parse_args()
    versions = Versions()
    if not args.check:
        draw(versions)
    problems = check(versions)
    for problem in problems:
        print("  DIFFERENT  " + problem)
    if problems:
        print("%d difference(s) between the version graph and the files" % len(problems))
        # A drawing that is older than the graph is a stale generated file. check_all.py
        # reads the code 3: such a result gates only with --release.
        stale_only = all("was not drawn from the current" in problem for problem in problems)
        sys.exit(STALE if stale_only else 1)
    print("version graph: %d versions agree with the files" % len(versions.path))


if __name__ == "__main__":
    main()
