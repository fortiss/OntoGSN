# -*- coding: utf-8 -*-
"""Draw OntoGSN-Main as one Graffoo page: Core GSN and the four extensions, as SVG.

    python development/dev_tools/graffoo_combined.py            # write both pages, report problems
    python development/dev_tools/graffoo_combined.py --check    # also exit 1 on any problem
    python development/dev_tools/graffoo_combined.py --out DIR  # write them to another folder

This writes two files to development/design/:

    Graffoo Diagram OntoGSN-Main.svg           portrait, in the proportion of A4
    Graffoo Diagram OntoGSN-Main compact.svg   the same page with lower boxes and no spare
                                               height in the panels

Both are a second view of five pages of development/design/Graffoo Diagram.drawio (Core
GSN and the four extension pages), laid out by hand in this file: every box has its place
and every arrow its path. The compact page is made from the same layout. It is for a text
block that is wider than A4 in proportion, where the A4 page cannot use the full width.

Two checks run on each page:

  layout    no box, label or line lies on another, every text fits its box, and no two
            lines cross
  content   the page shows the boxes, the arrows and the property names of the five
            drawio pages, no more and no fewer, and the ontology has every arrow

Change the drawio pages first, then change the panel functions here until both checks
pass. The text is measured with Arial, so this needs Pillow and the Arial font files.
"""
import argparse
import math
import os
import re
import sys
from xml.sax.saxutils import escape

from PIL import ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graffoo_check as gc  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(REPO, "development", "design")
# name -> is it the compact page
PAGES_OUT = {"Graffoo Diagram OntoGSN-Main.svg": False,
             "Graffoo Diagram OntoGSN-Main compact.svg": True}

_F = {}


def tw(text, size, face="arial.ttf"):
    f = _F.setdefault(face, ImageFont.truetype(face, 200))
    return f.getlength(text) * size / 200


FS_BOX, FS_LAB, FS_NOTE, LH = 15, 13, 12, 18
SQUEEZE = 6   # how much lower a box is on the compact page
SKEW = 12
FILL = {"class": "#FFFF00", "classx": "#FFFF99", "dtype": "#CCFFCC", "dtypex": "#ECFFEC",
        "note": "#CCFFFF"}
STROKE = {"sub": "#000000", "obj": "#000080", "data": "#008000"}


TITLE = "OntoGSN-Main as a Graffoo diagram: Core GSN and its four extensions"


class Diagram:
    def __init__(self, w, h, compact=False, title=TITLE, mm=210):
        self.compact = compact
        self.title = title
        self.mm = mm   # the print width of the page
        self._f = lambda y: y
        self.w, self.h = w, h
        self.boxes, self.edges, self.panels, self.extra = {}, [], [], []
        self.ox = self.oy = 0
        self.panel = None
        self._pending = []

    def pad(self, n):
        """Move what follows down by n. The compact page centres each panel itself."""
        if not self.compact:
            self.oy += n

    def _squeeze(self):
        """Make every box of the panel SQUEEZE lower and close the rows up by as much.

        The boxes that share a height range are one band. A band loses SQUEEZE for each
        row of boxes it stacks, the space between two bands stays as it is, and self._f
        maps an old height to the new one. A band beside a note keeps its height, because
        a note keeps its lines."""
        mine = [b for b in self.boxes.values() if b["panel"] is self.panel]
        notes = [b for b in mine if b["kind"] == "note"]
        rest = [b for b in mine if b["kind"] != "note"]
        bands = []
        for b in sorted(rest, key=lambda b: b["y"]):
            if bands and b["y"] <= bands[-1][1]:
                bands[-1][1] = max(bands[-1][1], b["y"] + b["h"])
                bands[-1][2].append(b)
            else:
                bands.append([b["y"], b["y"] + b["h"], [b]])
        cuts = []
        for a, z, members in bands:
            if any(n["y"] < z and a < n["y"] + n["h"] for n in notes):
                continue
            rows, end = 0, None
            for b in sorted(members, key=lambda b: b["y"] + b["h"]):
                if end is None or b["y"] >= end:
                    rows, end = rows + 1, b["y"] + b["h"]
            cuts.append((a, z, SQUEEZE * rows))

        def f(y):
            return y - sum(r if y >= z else r * (y - a) / (z - a) for a, z, r in cuts if y > a)
        for b in rest:
            centre = f(b["y"] + b["h"] / 2)
            b["h"] -= SQUEEZE
            b["y"] = round(centre - b["h"] / 2, 1)
        for n in notes:
            n["y"] = round(f(n["y"]), 1)
        self._f = f

    def reflow(self, rows, gap=12, top=36, bottom=14):
        """Give each row of panels the height its content needs, and stack the rows.

        top and bottom are the space between the edge of a panel and its content."""
        self.flush()
        y = min(p["y"] for p in self.panels)
        for keys in rows:
            row = [p for p in self.panels if p["key"] in keys]
            extent = {}
            for p in row:
                ys = [v for b in self.boxes.values() if b["panel"] is p
                      for v in (b["y"], b["y"] + b["h"])]
                for e in self.edges:
                    if e["panel"] is p:
                        ys += [pt[1] for pt in e["pts"]]
                        r = self.label_rect(e)
                        ys += [r[1], r[1] + r[3]] if r else []
                extent[p["key"]] = (min(ys), max(ys))
            h = math.ceil(max(z - a for a, z in extent.values())) + top + bottom
            for p in row:
                a, z = extent[p["key"]]
                dy = round(y + top + (h - top - bottom - (z - a)) / 2 - a, 1)
                for b in self.boxes.values():
                    if b["panel"] is p:
                        b["y"] = round(b["y"] + dy, 1)
                for e in self.edges:
                    if e["panel"] is p:
                        e["pts"] = [(px, py + dy) for px, py in e["pts"]]
                        e["lp"] = (e["lp"][0], e["lp"][1] + dy) if e["lp"] else None
                p["y"], p["h"] = y, h
            y += h + gap
        self.h = y

    def flush(self):
        if self.compact and self.panel is not None and not self.panel.get("squeezed"):
            self.panel["squeezed"] = True
            self._squeeze()
        for a, k in self._pending:
            self._edge(*a, **k)
        self._pending = []

    def edge(self, *a, **k):
        self._pending.append((a, k))

    # ------------------------------------------------------------------ building
    def start_panel(self, key, title, x, y, w, h, bg, accent):
        self.flush()
        self.panel = {"key": key, "title": title, "x": x, "y": y, "w": w, "h": h, "bg": bg,
                      "accent": accent}
        self.panels.append(self.panel)
        self.ox, self.oy = x, y
        self._f = lambda v: v

    def box(self, bid, kind, text, x, y, w, h=None, own=False):
        lines = text.split("\n")
        if h is None:
            h = {1: 40, 2: 52, 3: 70}.get(len(lines), 18 * len(lines) + 16)
        key = f"{self.panel['key']}/{bid}"
        self.boxes[key] = {"id": key, "kind": kind, "lines": lines, "x": x + self.ox,
                           "y": y + self.oy, "w": w, "h": h, "own": own, "panel": self.panel}
        return key

    def _port(self, spec, other=None):
        """'id.side', 'id.side:t' (fraction) or 'id.side@c' (local coordinate)."""
        m = re.match(r"(.+)\.([tblr])(?:([:@])(-?[\d.]+))?$", spec)
        b = self.boxes[f"{self.panel['key']}/{m.group(1)}"]
        side, mode, val = m.group(2), m.group(3), m.group(4)
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        if side in "tb":
            if mode == ":":
                px = x + w * float(val)
            elif mode == "@":
                px = float(val) + self.ox
            elif other is not None and x + 6 <= other[0] <= x + w - 6:
                px = other[0]
            else:
                px = x + w / 2
            return (px, y if side == "t" else y + h), b
        if mode == ":":
            py = y + h * float(val)
        elif mode == "@":
            py = self._f(float(val) + self.oy)
        elif other is not None and y + 5 <= other[1] <= y + h - 5:
            py = other[1]
        else:
            py = y + h / 2
        t = (py - y) / h
        if b["kind"] in ("dtype", "dtypex"):
            px = x + SKEW * (1 - t) if side == "l" else x + w - SKEW * t
        else:
            px = x if side == "l" else x + w
        return (px, py), b

    def _edge(self, kind, path, label=None, lp=None, props=None, bus=None, diag=False,
             la="m"):
        """path: 'A.b | y=200 | x=300 | B.t'. label: text, lines split by newline.
        lp: local centre of the label. props: property names when they differ from label."""
        toks = [t.strip() for t in path.split("|")]
        mids = toks[1:-1]
        # resolve the way points first with a provisional start, so ports can align
        p0, src = self._port(toks[0])
        first = None
        if mids:
            k, v = mids[0].split("=")
            first = (float(v) + self.ox, None) if k == "x" else (None, self._f(float(v) + self.oy))
        if first and not re.search(r"[:@]", toks[0]):
            side = toks[0].rsplit(".", 1)[1][0]
            if side in "tb" and first[0] is not None:
                p0, _ = self._port(toks[0], (first[0], 0))
            if side in "lr" and first[1] is not None:
                p0, _ = self._port(toks[0], (0, first[1]))
        pts = [p0]
        for mtok in mids:
            k, v = mtok.split("=")
            px, py = pts[-1]
            pts.append((float(v) + self.ox, py) if k == "x" else (px, self._f(float(v) + self.oy)))
        p1, tgt = self._port(toks[-1], pts[-1])
        if not mids and not re.search(r"[:@]", toks[0]) and not diag:
            p0, _ = self._port(toks[0], p1)
            pts = [p0]
            p1, tgt = self._port(toks[-1], p0)
        pts.append(p1)
        labels = label.split("\n") if label else []
        if props is None:
            props = [x for x in labels]
        e = {"kind": kind, "src": src["id"], "tgt": tgt["id"], "pts": pts, "labels": labels,
             "props": props, "bus": bus, "diag": diag, "panel": self.panel, "la": la,
             "lp": (lp[0] + self.ox, self._f(lp[1] + self.oy)) if lp else None}
        self.edges.append(e)
        return e

    # ------------------------------------------------------------------ geometry
    @staticmethod
    def label_rect(e):
        if not e["labels"]:
            return None
        if e["lp"]:
            cx, cy = e["lp"]
        else:
            best = max(zip(e["pts"], e["pts"][1:]),
                       key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
            cx, cy = (best[0][0] + best[1][0]) / 2, (best[0][1] + best[1][1]) / 2
        w = max(tw(t, FS_LAB) for t in e["labels"]) + 6
        h = 16 * len(e["labels"]) + 2
        x = cx - w / 2 if e["la"] == "m" else (cx if e["la"] == "l" else cx - w)
        return (x, cy - h / 2, w, h)

    def check(self):
        self.flush()
        out = []

        def hit(r1, r2, m=0):
            return (r1[0] < r2[0] + r2[2] + m and r2[0] < r1[0] + r1[2] + m
                    and r1[1] < r2[1] + r2[3] + m and r2[1] < r1[1] + r1[3] + m)

        def seg_rect(a, b, r, m=0):
            x0, y0, x1, y1 = r[0] - m, r[1] - m, r[0] + r[2] + m, r[1] + r[3] + m
            n = 40
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                if x0 < x < x1 and y0 < y < y1:
                    return True
            return False

        bs = list(self.boxes.values())
        rect = lambda b: (b["x"], b["y"], b["w"], b["h"])
        for b in bs:
            pad = 8 + (SKEW if b["kind"] in ("dtype", "dtypex") else 0)
            face = "cour.ttf" if b["kind"] == "note" else ("arialbd.ttf" if b["own"] else "arial.ttf")
            size = FS_NOTE if b["kind"] == "note" else FS_BOX
            need = max(tw(t, size, face) for t in b["lines"]) + 2 * pad
            if need > b["w"] + 0.5:
                out.append(f"text too wide: {b['id']} needs {need:.0f}, has {b['w']}")
            p = b["panel"]
            if not (p["x"] + 8 <= b["x"] and b["x"] + b["w"] <= p["x"] + p["w"] - 8
                    and p["y"] + 34 <= b["y"] and b["y"] + b["h"] <= p["y"] + p["h"] - 8):
                out.append(f"box outside panel: {b['id']}")
        for i, a in enumerate(bs):
            for b in bs[i + 1:]:
                if hit(rect(a), rect(b), 7):
                    out.append(f"boxes too close: {a['id']} / {b['id']}")
        labs = [(e, self.label_rect(e)) for e in self.edges if e["labels"]]
        for i, (e, r) in enumerate(labs):
            p = e["panel"]
            if not (p["x"] + 4 <= r[0] and r[0] + r[2] <= p["x"] + p["w"] - 4
                    and p["y"] + 30 <= r[1] and r[1] + r[3] <= p["y"] + p["h"] - 4):
                out.append(f"label outside panel: {e['labels']}")
            for b in bs:
                if hit(r, rect(b), 1):
                    out.append(f"label on box: {e['labels']} / {b['id']}")
            for e2, r2 in labs[i + 1:]:
                if hit(r, r2, 1):
                    out.append(f"labels overlap: {e['labels']} / {e2['labels']}")
            for e2 in self.edges:
                if e2 is e or (e["bus"] and e["bus"] == e2["bus"]):
                    continue
                for a, b in zip(e2["pts"], e2["pts"][1:]):
                    if seg_rect(a, b, r, 1):
                        out.append(f"label on line: {e['labels']} / {e2['src']}->{e2['tgt']}")
                        break
        for e in self.edges:
            segs = list(zip(e["pts"], e["pts"][1:]))
            for a, b in segs:
                if not e["diag"] and abs(a[0] - b[0]) > 0.01 and abs(a[1] - b[1]) > 0.01:
                    out.append(f"diagonal: {e['src']}->{e['tgt']} {a} {b}")
            for k, (a, b) in enumerate(segs):
                for bx in bs:
                    m = 4
                    if bx["id"] in (e["src"], e["tgt"]):
                        # the end segments may touch their own box, nothing else may
                        if (bx["id"] == e["src"] and k == 0) or (bx["id"] == e["tgt"] and k == len(segs) - 1):
                            if seg_rect(a, b, rect(bx), -(SKEW + 1) if bx['kind'] in ('dtype', 'dtypex') else -3):
                                out.append(f"line through own box: {e['src']}->{e['tgt']}")
                            continue
                        m = -1
                    if seg_rect(a, b, rect(bx), m):
                        out.append(f"line on box: {e['src']}->{e['tgt']} / {bx['id']}")
        # crossings and shared runs
        for i, e in enumerate(self.edges):
            for e2 in self.edges[i + 1:]:
                same = e["bus"] and e["bus"] == e2["bus"]
                for a, b in zip(e["pts"], e["pts"][1:]):
                    for c, d in zip(e2["pts"], e2["pts"][1:]):
                        k = _relate(a, b, c, d)
                        if k == "overlap" and not same:
                            out.append(f"lines overlap: {e['src']}->{e['tgt']} / {e2['src']}->{e2['tgt']}")
                        if k == "cross" and not same:
                            out.append(f"crossing: {e['src']}->{e['tgt']} / {e2['src']}->{e2['tgt']}")
        return out

    # ------------------------------------------------------------------ output
    def svg(self):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
             f'width="{self.mm:g}mm" height="{self.mm * self.h / self.w:.1f}mm" '
             f'font-family="Arial, Helvetica, sans-serif">',
             f'<title>{escape(self.title)}</title>',
             f'<rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>']
        for p in self.panels:
            o.append(f'<rect x="{p["x"]}" y="{p["y"]}" width="{p["w"]}" height="{p["h"]}" rx="10" '
                     f'fill="{p["bg"]}" stroke="{p["accent"]}" stroke-width="1.5"/>')
            wt = tw(p["title"], 16, "arialbd.ttf") + 24
            o.append(f'<path d="M{p["x"]},{p["y"] + 26} v-16 a10,10 0 0 1 10,-10 h{wt - 10} v16 '
                     f'a10,10 0 0 1 -10,10 z" fill="{p["accent"]}"/>')
            o.append(f'<text x="{p["x"] + 12}" y="{p["y"] + 18.5}" font-size="16" font-weight="bold" '
                     f'fill="#FFFFFF">{escape(p["title"])}</text>')
        o.extend(self.extra)
        for e in self.edges:
            o.append(self._edge_svg(e))
        for b in self.boxes.values():
            o.append(self._box_svg(b))
        for e in self.edges:
            r = self.label_rect(e)
            if not r:
                continue
            col = STROKE[e["kind"]]
            o.append(f'<rect x="{r[0]:.1f}" y="{r[1]:.1f}" width="{r[2]:.1f}" height="{r[3]:.1f}" '
                     f'rx="3" fill="{e["panel"]["bg"]}"/>')
            for i, t in enumerate(e["labels"]):
                o.append(f'<text x="{r[0] + r[2] / 2:.1f}" y="{r[1] + 13.5 + 16 * i:.1f}" font-size="{FS_LAB}" '
                         f'text-anchor="middle" fill="{col}">{escape(t)}</text>')
        o.append("</svg>")
        return "\n".join(o)

    def _box_svg(self, b):
        x, y, w, h, k = b["x"], b["y"], b["w"], b["h"], b["kind"]
        dash = ' stroke-dasharray="2.5 3"' if k in ("classx", "dtypex") else ""
        sw = 1.8 if b["own"] else 1.1
        col = "#000000" if k != "note" else "#5BA4C7"
        if k in ("class", "classx"):
            shape = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{FILL[k]}" '
                     f'stroke="{col}" stroke-width="{sw}"{dash}/>')
        elif k in ("dtype", "dtypex"):
            s = SKEW
            shape = (f'<polygon points="{x + s},{y} {x + w},{y} {x + w - s},{y + h} {x},{y + h}" '
                     f'fill="{FILL[k]}" stroke="{col}" stroke-width="{sw}"{dash}/>')
        else:
            c = 12
            shape = (f'<path d="M{x},{y} h{w - c} l{c},{c} v{h - c} h{-w} z" fill="{FILL[k]}" '
                     f'stroke="{col}" stroke-width="1"/>'
                     f'<path d="M{x + w - c},{y} v{c} h{c}" fill="#A9E3EE" stroke="{col}" stroke-width="1"/>')
        n = len(b["lines"])
        out = [shape]
        if k == "note":
            for i, t in enumerate(b["lines"]):
                out.append(f'<text x="{x + 9}" y="{y + 18 + 15 * i}" font-size="{FS_NOTE}" xml:space="preserve" '
                           f'font-family="\'Courier New\', Courier, monospace" fill="#103040">{escape(t)}</text>')
        else:
            y0 = y + h / 2 - (n - 1) * LH / 2 + 5.2
            wt = ' font-weight="bold"' if b["own"] else ""
            for i, t in enumerate(b["lines"]):
                out.append(f'<text x="{x + w / 2:.1f}" y="{y0 + LH * i:.1f}" font-size="{FS_BOX}" '
                           f'text-anchor="middle"{wt} fill="#000000">{escape(t)}</text>')
        return "".join(out)

    def _edge_svg(self, e):
        return arrow_svg(e["kind"], e["pts"])


def arrow_svg(kind, pts):
    col = STROKE[kind]
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    d = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / d, (by - ay) / d
    hl, hw = (11, 4.6) if kind != "sub" else (10, 4)
    base = (bx - ux * hl, by - uy * hl)
    line = list(pts[:-1]) + [(bx - ux * (hl - 1), by - uy * (hl - 1))]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in line)
    head = (f"{bx:.1f},{by:.1f} {base[0] - uy * hw:.1f},{base[1] + ux * hw:.1f} "
            f"{base[0] + uy * hw:.1f},{base[1] - ux * hw:.1f}")
    fill = "#FFFFFF" if kind == "data" else col
    out = [f'<path d="{path}" fill="none" stroke="{col}" stroke-width="1.4" stroke-linejoin="round"/>',
           f'<polygon points="{head}" fill="{fill}" stroke="{col}" stroke-width="1.4" stroke-linejoin="round"/>']
    if kind != "sub":
        sx, sy = pts[0]
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="4" fill="{fill}" stroke="{col}" stroke-width="1.4"/>')
    return "".join(out)


def _relate(a, b, c, d):
    """How two segments meet: None, 'cross' or 'overlap' (collinear, sharing a run)."""
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-6 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if o1 == o2 == o3 == o4 == 0:
        ax = 0 if abs(a[0] - b[0]) > abs(a[1] - b[1]) else 1
        lo = max(min(a[ax], b[ax]), min(c[ax], d[ax]))
        hi = min(max(a[ax], b[ax]), max(c[ax], d[ax]))
        return "overlap" if hi - lo > 1 else None
    if o1 * o2 < 0 and o3 * o4 < 0:
        return "cross"
    return None


# ---------------------------------------------------------------------------- the page

D = B = E = None   # the page that build() is drawing, and its two drawing calls


def core():
    D.start_panel("core", "Core GSN", 24, 68, 1292, 640, "#F3F5F8", "#4A5A70")
    D.ox += 50  # the panel is wider than the layout below; this centres it
    # ---- upper band: owl:Thing and its direct subclasses
    B("Thing", "class", "owl:Thing", 379, 38, 82)
    B("ann", "note",
      "Custom annotations:   gsn:coreOrExtension  gsn:renderedAs  gsn:inferredOnly\n"
      "Imported annotations: swrla:isRuleEnabled  schema:url  skos:altLabel  skos:definition  skos:note",
      476, 36, 708, 46)
    B("Artefact", "class", "gsn:Artefact", 24, 118, 106, own=True)
    B("AC", "class", "gsn:AssuranceCase", 150, 118, 162, own=True)
    B("Arg", "class", "gsn:Argument", 456, 118, 120, own=True)
    B("boolS", "dtype", "xsd:boolean", 700, 118, 124)
    B("Stmt", "class", "rdf:Statement", 1006, 118, 108)
    for k in ("Artefact", "AC", "Arg", "Stmt"):
        E("sub", f"{k}.t | y=100 | x=420 | Thing.b", bus="thing")
    E("sub", "GE.t | Thing.b", "rdfs:subClassOf", lp=(412, 89), la="r", bus="thing")
    # AssuranceCase
    B("acArt", "classx", "some gsn:Artefact", 190, 190, 140)
    B("acArg", "classx", "some gsn:Argument", 190, 238, 152)
    B("acOnly", "classx", "only (gsn:Argument\nor gsn:Artefact)", 190, 286, 156)
    E("obj", "AC.b@170 | y=210 | acArt.l", "gsn:contains", lp=(170, 174), bus="ac")
    E("obj", "AC.b@170 | y=258 | acArg.l", props=["gsn:contains"], bus="ac")
    E("obj", "AC.b@170 | y=312 | acOnly.l", props=["gsn:contains"], bus="ac")
    # Argument
    B("argGoal", "classx", "some gsn:Goal", 494, 190, 118)
    B("argAR", "classx", "some\ngsn:ArtefactReference", 494, 238, 166)
    B("argOnly", "classx", "only gsn:GSNElement", 494, 298, 164)
    E("obj", "Arg.b@474 | y=210 | argGoal.l", "gsn:contains", lp=(474, 174), bus="arg")
    E("obj", "Arg.b@474 | y=264 | argAR.l", props=["gsn:contains"], bus="arg")
    E("obj", "Arg.b@474 | y=318 | argOnly.l", props=["gsn:contains"], bus="arg")
    E("data", "Arg.r | boolS.l", "gsn:structured", lp=(640, 138))
    # Relationship
    B("Rel", "class", "gsn:Relationship", 990, 196, 140, own=True)
    B("relType", "dtypex", '{"contextual",\n"evidential",\n"inferential"}', 700, 181, 132)
    B("relSubj", "classx", "only (gsn:Goal\nor gsn:Strategy)", 852, 286, 128)
    B("relObj", "classx", "only (gsn:GSNElement\nor gsn:Relationship)", 1000, 286, 170)
    E("sub", "Rel.t | Stmt.b", "rdfs:subClassOf", lp=(1068, 177), la="l")
    E("data", "Rel.l | relType.r", "gsn:relationshipType", lp=(910, 216))
    E("obj", "Rel.b:0.25 | y=260 | x=916 | relSubj.t", "rdf:subject", lp=(972, 260))
    E("obj", "Rel.b:0.75 | relObj.t", "rdf:object", lp=(1101, 261), la="l")
    # ---- lower band: gsn:GSNElement and its subclasses
    B("GE", "class", "gsn:GSNElement", 350, 366, 140, 46, own=True)
    B("boolG", "dtype", "xsd:boolean", 76, 369, 124)
    B("str", "dtype", "xsd:string", 608, 355, 108)
    B("id", "dtypex", "(exactly 1 xsd:string)\nand (some xsd:string)", 760, 377, 186)
    E("data", "GE.l | boolG.r", "gsn:offDiagram\ngsn:true\ngsn:valid", lp=(275, 389))
    E("data", "GE.r@375 | str.l", "gsn:statement", lp=(549, 375))
    E("data", "GE.r@403 | id.l", "schema:identifier", lp=(549, 403))
    B("AR", "class", "gsn:ArtefactReference", 24, 470, 178, own=True)
    B("Asm", "class", "gsn:Assumption", 222, 470, 136, own=True)
    B("Jus", "class", "gsn:Justification", 378, 470, 138, own=True)
    B("Goal", "class", "gsn:Goal", 546, 470, 84, own=True)
    B("boolU", "dtype", "xsd:boolean", 780, 470, 124)
    B("Str", "class", "gsn:Strategy", 1054, 470, 110, own=True)
    for k in ("AR", "Asm", "Jus", "Goal", "Str"):
        E("sub", f"{k}.t | y=452 | x=420 | GE.b", bus="ge",
          **({"label": "rdfs:subClassOf", "lp": (428, 432), "la": "l"} if k == "AR" else {}))
    E("obj", "AR.t@44 | Artefact.b", "gsn:refersTo", lp=(44, 262))
    E("data", "Goal.r | boolU.l", "gsn:top\ngsn:undeveloped", lp=(706, 490))
    E("data", "Str.l | boolU.r", "gsn:undeveloped", lp=(979, 490))
    B("Sol", "class", "gsn:Solution", 24, 562, 110, own=True)
    B("Ctx", "class", "gsn:Context", 146, 562, 106, own=True)
    E("sub", "Sol.t | y=540 | x=113 | AR.b", bus="ar")
    E("sub", "Ctx.t | y=540 | x=113 | AR.b", bus="ar")
    B("gSup", "classx", "only (gsn:Goal or gsn:Solution\nor gsn:Strategy)", 436, 572, 220)
    B("inCtx", "classx", "only (gsn:Assumption or gsn:Context\nor gsn:Justification)", 710, 572, 264)
    B("sSup", "classx", "only (gsn:Goal)", 1046, 578, 120)
    E("obj", "Goal.b:0.3 | gSup.t", "gsn:supportedBy", lp=(564, 553), la="r")
    E("obj", "Goal.b:0.72 | y=532 | x=780 | inCtx.t", "gsn:inContextOf", lp=(694, 532))
    E("obj", "Str.b:0.3 | y=532 | x=904 | inCtx.t", "gsn:inContextOf", lp=(996, 532))
    E("obj", "Str.b:0.7 | sSup.t", "gsn:supportedBy", lp=(1125, 557), la="r")


def pattern():
    D.start_panel("pattern", "Argument Pattern Extension", 24, 720, 730, 530, "#F6F1FA", "#6B4C9A")
    D.pad(18)
    B("ann", "note",
      "Annotations:\n gsn:intent        gsn:applicability\n gsn:motivation    gsn:consequences\n"
      " gsn:structure     gsn:implementation\n gsn:participants  gsn:examples\n"
      " gsn:collaboration gsn:knownUses", 24, 34, 290, 102)
    B("Thing", "class", "owl:Thing", 344, 34, 82)
    B("onlyP", "classx", "only gsn:Pattern", 594, 34, 124)
    B("P", "class", "gsn:Pattern", 310, 150, 150, 52, own=True)
    B("Lit", "dtypex", "some\nrdfs:Literal", 24, 144, 126)
    B("Cat", "class", "gsn:Catalogue", 590, 150, 120, own=True)
    B("Arg", "class", "gsn:Argument", 110, 250, 110)
    B("T", "class", "gsn:Template", 360, 250, 112, own=True)
    B("IDR", "class", "gsn:InstantiationDataReference", 480, 250, 242, own=True)
    B("boolA", "dtype", "xsd:boolean", 80, 346, 124)
    B("GE", "class", "gsn:GSNElement", 490, 346, 132)
    B("nni", "dtype", "xsd:nonNegativeInteger", 16, 438, 198)
    B("Rel", "class", "gsn:Relationship", 350, 438, 128)
    B("boolR", "dtype", "xsd:boolean", 596, 438, 124)
    E("sub", "P.t | Thing.b", "rdfs:subClassOf", lp=(391, 126), la="l", bus="thing")
    E("sub", "IDR.t@576 | y=104 | x=385 | Thing.b", bus="thing")
    E("sub", "Cat.t@610 | y=104 | x=385 | Thing.b", bus="thing")
    E("sub", "T.t@396 | P.b")
    E("obj", "Cat.t@680 | onlyP.b", "gsn:contains", lp=(680, 114))
    E("data", "P.l@170 | Lit.r", "schema:description", lp=(230, 170))
    E("obj", "P.r@164 | x=484 | y=222 | x=444 | P.b", "gsn:relatedTo", lp=(490, 190), la="l")
    E("obj", "Arg.t@190 | y=192 | P.l", "gsn:contains\ngsn:instantiationOf", lp=(190, 222))
    E("data", "Arg.b@165 | boolA.t", "gsn:final\ngsn:published", lp=(159, 318), la="r")
    E("obj", "IDR.b@500 | y=308 | x=416 | T.b", "gsn:attachedTo", lp=(458, 322))
    E("obj", "IDR.b@556 | GE.t", "gsn:attachedTo", lp=(562, 318), la="l")
    E("obj", "GE.l@358 | x=346 | P.b", "gsn:instantiationOf", lp=(418, 358))
    E("obj", "GE.b@510 | y=408 | x=466 | y=376 | GE.l", "gsn:instantiationOf", lp=(460, 393), la="r")
    E("data", "GE.b@606 | boolR.t", "gsn:uninstantiated", lp=(612, 412), la="l")
    E("obj", "Rel.t@366 | y=414 | x=322 | P.b", "rdf:subject", lp=(316, 320), la="r")
    E("data", "Rel.r | boolR.l", "gsn:multiple\ngsn:optional\ngsn:choice", lp=(536, 458))
    E("data", "Rel.l | nni.r", "gsn:minCardinality\ngsn:maxCardinality", lp=(282, 458))


def dialectic():
    D.start_panel("dialectic", "Dialectic Extension", 766, 720, 550, 530, "#EEF4FB", "#2F6DA8")
    D.pad(8)
    B("Thing", "class", "owl:Thing", 110, 34, 82)
    B("GorS", "classx", "(gsn:Goal or gsn:Solution)", 220, 34, 190)
    B("Def", "class", "gsn:Defeater", 130, 126, 108, own=True)
    B("Rel", "class", "gsn:Relationship", 400, 126, 127)
    B("AC", "class", "gsn:AssuranceCase", 24, 222, 150)
    B("bool", "dtype", "xsd:boolean", 400, 222, 124)
    B("Goal", "class", "gsn:Goal", 24, 318, 76)
    B("Sol", "class", "gsn:Solution", 114, 318, 99)
    B("GE", "class", "gsn:GSNElement", 394, 318, 132)
    B("only", "classx", "only (gsn:GSNElement\nor gsn:Relationship)", 24, 424, 170)
    B("Arg", "class", "gsn:Argument", 236, 446, 110)
    B("set", "dtypex", '{"dialectic"}', 404, 446, 118)
    E("sub", "Def.t@150 | Thing.b", "rdfs:subClassOf", lp=(144, 100), la="r")
    E("sub", "Def.t@230 | GorS.b", "rdfs:subClassOf", lp=(236, 100), la="l")
    E("obj", "Rel.l | Def.r", "rdf:subject", lp=(319, 146))
    E("data", "AC.r | bool.l", "gsn:inDoubt", lp=(288, 242))
    E("data", "Rel.b@463 | bool.t", "gsn:inDoubt\ngsn:defeated", lp=(457, 194), la="r")
    E("data", "GE.t@463 | bool.b", "gsn:inDoubt\ngsn:defeated", lp=(457, 290), la="r")
    E("obj", "Goal.b@62 | y=392 | x=463 | GE.b", "gsn:challenges", lp=(310, 392), bus="ch")
    E("obj", "Sol.b@163 | y=392 | x=463 | GE.b", props=["gsn:challenges"], bus="ch")
    E("obj", "Goal.b@62 | y=392 | x=109 | only.t", props=["gsn:challenges"], bus="ch")
    E("obj", "Sol.b@163 | y=392 | x=109 | only.t", props=["gsn:challenges"], bus="ch")
    E("data", "Arg.r | set.l", "gsn:argumentType", lp=(378, 428))


def modular():
    D.start_panel("modular", "Modular Extension", 24, 1262, 720, 621, "#FBF1F3", "#A8475F")
    D.pad(44)
    B("Thing", "class", "owl:Thing", 24, 40, 82)
    B("View", "class", "gsn:View", 150, 40, 82, own=True)
    B("M2", "class", "gsn:Module", 342, 40, 100, own=True)
    B("Rel", "class", "gsn:Relationship", 542, 40, 127)
    B("vt", "dtypex", '{"architecture",\n"argument"}', 118, 130, 146)
    B("AorC", "classx", "gsn:Assumption\nor gsn:Context", 272, 130, 124)
    B("Asm", "class", "gsn:Assumption", 436, 136, 123)
    B("GA", "classx", "Goal and\n(away value true)", 580, 130, 132)
    B("onlyM", "classx", "only gsn:Module", 24, 256, 125)
    B("Str", "class", "gsn:Strategy", 240, 256, 100)
    B("Ctx", "class", "gsn:Context", 463, 256, 96)
    B("Jus", "class", "gsn:Justification", 585, 256, 123)
    B("GE", "class", "gsn:GSNElement", 24, 362, 132)
    B("M", "class", "gsn:Module", 223, 350, 130, 52, own=True)
    B("Goal", "class", "gsn:Goal", 483, 356, 76)
    B("Sol", "class", "gsn:Solution", 585, 356, 99)
    B("onlyAM", "classx", "only (gsn:Argument\nor gsn:Module)", 24, 464, 154)
    B("min1", "classx", "min 1 gsn:Argument", 196, 470, 150)
    B("bool", "dtype", "xsd:boolean", 509, 470, 124)
    E("sub", "View.l | Thing.r")
    E("obj", "View.r | M2.l", "gsn:depicts", lp=(287, 60))
    E("obj", "Rel.l | M2.r", "rdf:subject", lp=(492, 60))
    E("data", "View.b | vt.t", "gsn:viewType", lp=(197, 105), la="l")
    E("sub", "M.l@382 | GE.r")
    E("obj", "M.t@232 | y=276 | onlyM.r", "gsn:supportedBy\ngsn:inContextOf", lp=(226, 323), la="r")
    E("obj", "Str.b@300 | M.t", "gsn:inContextOf", lp=(306, 323), la="l")
    E("obj", "Goal.l@368 | M.r", "gsn:inContextOf\ngsn:supportedBy", lp=(418, 368))
    E("data", "M.r@394 | x=380 | y=490 | bool.l", "gsn:contract", lp=(446, 490))
    E("obj", "M.b@271 | min1.t", props=["gsn:contains"], bus="mc")
    E("obj", "M.b@271 | y=436 | x=101 | onlyAM.t", "gsn:contains", lp=(186, 436), bus="mc")
    E("data", "Goal.b@543 | bool.t", "gsn:toBeSupported\nByContract", lp=(537, 433), la="r",
      props=["gsn:toBeSupportedByContract"])
    for k, side in (("Asm", "r"), ("Ctx", "r"), ("Goal", "r"), ("Jus", "l"), ("Sol", "l")):
        E("data", f"{k}.{side} | x=571 | bool.t", bus="away", props=["gsn:away", "gsn:public"],
          **({"label": "gsn:away\ngsn:public", "lp": (577, 436), "la": "l"} if k == "Asm" else {}))
    E("obj", "Jus.t | GA.b", "gsn:substitutedBy", lp=(646, 219))
    E("obj", "Asm.l | AorC.r", "gsn:consistentWith", lp=(416, 116))
    E("obj", "Ctx.l | x=354 | AorC.b", "gsn:consistentWith", lp=(360, 222), la="l")


def confidence():
    D.start_panel("confidence", "Confidence Argument Extension", 756, 1262, 560, 621, "#FDF4EA", "#B8691F")
    D.pad(8)
    B("set", "dtypex", '{"confidence",\n"risk"}', 24, 40, 138)
    B("someStr", "dtypex", "some\nxsd:string", 176, 40, 108)
    B("one", "dtypex", "exactly 1\nxsd:string", 298, 40, 108)
    B("Rel", "class", "gsn:Relationship", 417, 46, 127)
    B("Arg", "class", "gsn:Argument", 24, 190, 110)
    B("RWC", "class", "gsn:RelationshipWithConfidence", 276, 190, 252, own=True)
    B("AR", "class", "gsn:ArtefactReference", 24, 320, 166)
    B("someArg", "classx", "some gsn:Argument", 322, 320, 150)
    B("onlyConf", "classx", 'only (gsn:Argument and\n(gsn:argumentType\nvalue "confidence"))', 322, 384, 182)
    B("bool", "dtype", "xsd:boolean", 140, 490, 124)
    B("cgss", "classx", "only (gsn:Context or\ngsn:Goal or gsn:Solution\nor gsn:Strategy)", 360, 484, 184)
    B("someBool", "dtypex", "some\nxsd:boolean", 140, 548, 124)
    E("data", "Arg.t@75 | set.b", "gsn:argumentType", lp=(75, 146))
    E("data", "Arg.t@124 | y=168 | x=215 | someStr.b", "gsn:statement", lp=(209, 122), la="r")
    E("data", "RWC.t@300 | y=140 | x=250 | someStr.b", "schema:identifier", lp=(306, 166), la="l", bus="id")
    E("data", "RWC.t@300 | y=140 | x=350 | one.b", props=["schema:identifier"], bus="id")
    E("sub", "RWC.t@480 | Rel.b", "rdfs:subClassOf", lp=(474, 138), la="r")
    E("obj", "RWC.l | Arg.r", "gsn:associatedWith", lp=(205, 210))
    E("obj", "AR.t@56 | Arg.b", "gsn:associatedWith", lp=(62, 280), la="l")
    E("obj", "RWC.b@304 | y=340 | someArg.l", "gsn:associatedWith", lp=(310, 262), la="l", bus="aw")
    E("obj", "RWC.b@304 | y=419 | onlyConf.l", props=["gsn:associatedWith"], bus="aw")
    E("obj", "RWC.b@516 | cgss.t", "rdf:object", lp=(510, 468), la="r")
    E("data", "RWC.b@284 | y=510 | bool.r", "gsn:assuranceClaimPoint", lp=(278, 462), la="r", bus="acp")
    E("data", "RWC.b@284 | y=574 | someBool.r", props=["gsn:assuranceClaimPoint"], bus="acp")
    E("data", "AR.b@86 | y=510 | bool.l", "gsn:assuranceClaimPoint", lp=(92, 420), la="l")


REMARK = ("Several names on one arrow: one property for each name. "
          "Joined arrows: the same property for each source and each target.")


def legend(d, own="class of this part", other="class of another part or vocabulary",
           note="annotation properties", remark=REMARK):
    """Draw the legend of the page d. The four texts are the ones that differ by page."""
    x0, y0, w, h = 24, 8, d.w - 48, 52
    o = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10" fill="#FFFFFF" stroke="#9AA3AF" stroke-width="1"/>',
         f'<text x="{x0 + 14}" y="{y0 + 31}" font-size="16" font-weight="bold" fill="#333333">Legend</text>']

    def shape(kind, x, y, own=False):
        dash = ' stroke-dasharray="2.5 3"' if kind in ("classx", "dtypex") else ""
        sw = 1.8 if own else 1.1
        if kind in ("class", "classx"):
            return (f'<rect x="{x}" y="{y - 8}" width="30" height="16" rx="4" fill="{FILL[kind]}" '
                    f'stroke="#000" stroke-width="{sw}"{dash}/>')
        if kind in ("dtype", "dtypex"):
            return (f'<polygon points="{x + 6},{y - 8} {x + 30},{y - 8} {x + 24},{y + 8} {x},{y + 8}" '
                    f'fill="{FILL[kind]}" stroke="#000" stroke-width="{sw}"{dash}/>')
        return (f'<path d="M{x},{y - 8} h23 l7,7 v9 h-30 z" fill="{FILL["note"]}" stroke="#5BA4C7"/>'
                f'<path d="M{x + 23},{y - 8} v7 h7" fill="#A9E3EE" stroke="#5BA4C7"/>')

    rows = [[("class", True, own, True), ("class", False, other, False),
             ("classx", False, "class restriction", False), ("dtype", False, "datatype", False),
             ("dtypex", False, "datatype restriction", False), ("note", False, note, False)],
            [("sub", None, "rdfs:subClassOf", False), ("obj", None, "object property", False),
             ("data", None, "data property", False), (None, None, remark, False)]]
    for r, items in enumerate(rows):
        x, y = x0 + 96, y0 + 15 + 22 * r
        for kind, own, text, bold in items:
            if kind in STROKE:
                o.append(arrow_svg(kind, [(x + 2, y), (x + 34, y)]))
                x += 42
            elif kind:
                o.append(shape(kind, x, y, own))
                x += 37
            wt = ' font-weight="bold"' if bold else ""
            o.append(f'<text x="{x}" y="{y + 4.5}" font-size="13" fill="#222222"{wt}>{text}</text>')
            x += tw(text, 13, "arialbd.ttf" if bold else "arial.ttf") + 26
    d.extra.extend(o)


PANELS = [core, pattern, dialectic, modular, confidence]
PAGE = {"core": "Core GSN", "pattern": "Argument Pattern Ext", "modular": "Modular Ext",
        "confidence": "Confidence Argument Ext", "dialectic": "Dialectic Extension"}


def compare(d, panels, onto=None, own=None):
    """Every difference between the page d and its drawio pages or the ontology.

    panels: the key of a panel -> the drawio page that the panel draws. Several panels
    can draw one page together. onto: the ontology of those pages. own: the terms that
    the pages must show."""
    kinds = {"class": "class", "classx": "class-expr", "dtype": "datatype",
             "dtypex": "data-expr", "note": "note"}
    arrow_kind = {"sub": "subclass", "obj": "object", "data": "data"}
    if onto is None:
        onto = gc.Ontology(gc.ONTOGSN)
    if own is None:
        own = {t: k for t, k in onto.terms.items() if t.startswith("gsn:")}
    pages = dict(gc.read_pages())
    out = []

    def key(kind, text):
        return (kind, gc.keyword(text), frozenset(gc.tokens(text)))

    def show(k):
        return f"{k[0]} {k[1] or ''} {sorted(k[2])}"

    for name in dict.fromkeys(panels.values()):
        keys = {k for k, n in panels.items() if n == name}
        page = gc.read_page(pages[name])
        gc.check_page(name, page, onto, own)
        boxes = {b["id"]: (kinds[b["kind"]], gc.flat(" ".join(b["lines"])))
                 for b in d.boxes.values() if b["panel"]["key"] in keys}
        mine = {key(*v) for v in boxes.values() if v[0] != "note"}
        theirs = {key(k, v) for k, v in page["boxes"].values() if k != "note"}
        out += [f"{name}: box {show(d)} is only {'here' if d in mine else 'on the drawio page'}"
                for d in mine ^ theirs]
        pairs, props = set(), set()
        for e in d.edges:
            if e["panel"]["key"] not in keys:
                continue
            s, t = boxes[e["src"]], boxes[e["tgt"]]
            pairs.add((arrow_kind[e["kind"]], key(*s), key(*t)))
            if e["kind"] == "sub":
                if t[0] == "class":
                    ok = ((s[1], t[1]) in onto.sub
                          or (t[1] == "owl:Thing" and not any(x == s[1] for x, _ in onto.sub)))
                else:
                    ok = onto.has_axiom(s[1], "rdfs:subClassOf", t[0], t[1])
                if not ok:
                    out.append(f"{name}: the ontology has no {s[1]} subClassOf {t[1]}")
                continue
            if not e["props"]:
                out.append(f"{name}: the arrow from {s[1]} to {t[1]} names no property")
            for p in e["props"]:
                props.add(p)
                out += [f"{name}: {r[0]} {r[1]} ({r[2]})"
                        for r in gc._check_arrow(onto, s[1], p, t[0], t[1])]
        their_pairs = {(a["kind"], key(a["source_kind"], a["source"]),
                        key(a["target_kind"], a["target"]))
                       for a in page["arrows"] if not a["dangling"]}
        out += [f"{name}: arrow {d[0]} {show(d[1])} -> {show(d[2])} is only "
                f"{'here' if d in pairs else 'on the drawio page'}" for d in pairs ^ their_pairs]
        their_props = {p.replace(" ", "") for a in page["arrows"]
                       if not a["dangling"] and a["kind"] != "subclass"
                       for p in a["label"].split("||") if p}
        out += [f"{name}: property {d} is only {'here' if d in props else 'on the drawio page'}"
                for d in props ^ their_props]

        def noted(lines):
            return {w for line in lines for w in line.split() if ":" in w and not w.endswith(":")}
        mine_notes = noted(line for b in d.boxes.values()
                           if b["panel"]["key"] in keys and b["kind"] == "note" for line in b["lines"])
        out += [f"{name}: the note entry {d} differs" for d in mine_notes ^ noted(page["notes"])]
    return out


def build(compact):
    """Draw the page. The compact page has lower boxes and panels without spare height."""
    global D, B, E
    D = Diagram(1340, 1895, compact)
    B, E = D.box, D.edge
    for panel in PANELS:
        panel()
    if compact:
        D.reflow([["core"], ["pattern", "dialectic"], ["modular", "confidence"]])
    legend(D)
    return D


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=OUT_DIR, help="the folder to write the two SVG files to")
    ap.add_argument("--check", action="store_true", help="exit 1 on any problem")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    problems = 0
    for name, compact in PAGES_OUT.items():
        build(compact)
        layout = D.check()
        content = compare(D, PAGE)
        target = os.path.join(args.out, name)
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write(D.svg() + "\n")
        print(f"{target}\n  {D.w} x {D.h}, {len(D.boxes)} boxes, {len(D.edges)} arrows; "
              f"{len(layout)} layout problem(s), {len(content)} content difference(s)")
        for p in layout:
            print("  layout   ", p)
        for p in content:
            print("  content  ", p)
        problems += len(layout) + len(content)
    if args.check and problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
