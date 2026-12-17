/* =========================================================================
   audit.js: the Audit tab: the compliance process, drawn as SVG.

   The diagram is DIAGRAM below: the swimlanes, the steps (rectangles and
   the start, end and fail ellipses) and the arrows, taken from the user's
   draw.io drawing of the process once, with the ids draw.io gave them: the
   Background and
   Process layers; the Watermark and Extra layers are left out. The arrows
   keep the routing the drawing gives them: where they leave and enter a
   step (as fractions of its box), their waypoints, orthogonal or straight,
   rounded or not, thick or thin.

   Only the drawing's own words appear: the lane titles and the step
   labels. The step numbers and the attributes the arrows carry in the
   drawing (kind, guard, msg, sets, cq) are not on the page.

   The process behind it (process/<name>.json, read by tools/ac/process.py)
   names a step per box and arrow: an activity is a SPARQL update that
   writes the case, a transfer a SPARQL read, the competency question the
   next activity relies on. /api/process is the steps with their queries;
   the page marks the boxes and arrows that have a step and shows a step's
   queries on a click.

   The Overview subtab shows the steps in one of two vocabularies, chosen
   under "Show coverage". OntoGSN shows the queries of OntoGSN proper and
   colours each box and arrow by its step's `ontogsn`: green where OntoGSN
   covers it, yellow where the case lacks some of its data, red where it
   needs the OntoGSN Augmentation. OntoGSN-Augmentation shows what each
   step runs in the Augmentation: the OntoGSN queries it reuses and the
   Augmentation's own, and on an arrow the Augmentation's competency
   queries the drawing names; a step with something to run there
   is green, one with nothing red. "Show coverage" turns the colours off,
   and the drawing's own return: its darker steps are the happy path, the
   lighter ones the deviations. The legend left of the diagram names
   whichever colours are on the page.

   The other subtab, Run, drives a run of the process (/api/run, run by
   tools/ac/runner.py): the boxes with work waiting are marked, a click on
   a box shows its tasks, and the panel beside the diagram holds the open
   tasks with what each asks for, the arrows to choose between (named by
   the box they lead to, in the drawing's own words), the simulated data
   entry and the log.
   ========================================================================= */
(function () {
  'use strict';
  if (typeof document === 'undefined') return;
  const canvas = document.getElementById('au-canvas');
  const host = document.getElementById('tab-audit');
  if (!canvas || !host) return;

  /* ---------- the drawing ---------- */
  // box: [x, y, width, height] in the drawing's units. An edge's exit and
  // entry are [fx, fy] on its step's box (0..1 each); points are its
  // waypoints; orth routes it orthogonally, curved rounds the bends.
  const DIAGRAM = {
  lanes: [
    {"id": "dev", "label": ["Developer"], "box": [40, -110, 324, 500], "head": 28},
    {"id": "co", "label": ["Compliance Officer"], "box": [626, -110, 210, 500], "head": 28},
    {"id": "au", "label": ["Auditor"], "box": [860, -110, 325, 500], "head": 28},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-21", "label": ["Process/Software Owner"], "box": [390, -110, 210, 500], "head": 28}
  ],
  nodes: [
    {"id": "n10", "label": ["Retrieve", "Evidence"], "box": [167, 20, 70, 50], "shape": "rect", "filled": true},
    {"id": "n11", "label": ["Provide Evidence"], "box": [284, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "n12", "label": ["Revise Evidence Generation"], "box": [167, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "n13", "label": ["Request", "Evidence"], "box": [636, 20, 70, 50], "shape": "rect", "filled": true},
    {"id": "n14", "label": ["Check", "Evidence", "Correctness"], "box": [636, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "n16", "label": ["Provide Evidence"], "box": [753, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "n17", "label": ["Request", "Revision"], "box": [636, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "n18", "label": ["Define Control"], "box": [753, 20, 70, 50], "shape": "rect", "filled": true},
    {"id": "n19", "label": ["Revise Controls"], "box": [753, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "n20", "label": ["Interpret", "Law"], "box": [990, 20, 70, 50], "shape": "rect", "filled": true},
    {"id": "n21", "label": ["Provide", "Interpreted Requirement"], "box": [866, 20, 80, 50], "shape": "rect", "filled": true},
    {"id": "n22", "label": ["Check", "Evidence", "Correctness"], "box": [871, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "n23", "label": ["Check Control Compliance"], "box": [988, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "n24", "label": ["Request", "Revision"], "box": [870, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-5", "label": ["Generate Evidence"], "box": [167, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-7", "label": ["Automate Evidence Generation"], "box": [50, 100, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-14", "label": ["Check", "Evidence Correctness"], "box": [402, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-15", "label": ["Provide Evidence"], "box": [519, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-18", "label": ["Request", "Revision"], "box": [402, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-22", "label": ["Interpret", "Evidence Request"], "box": [520, 20, 70, 50], "shape": "rect", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-41", "label": ["End"], "box": [1110, -190, 60, 60], "shape": "ellipse", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-44", "label": ["Start"], "box": [995, -190, 60, 60], "shape": "ellipse", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-53", "label": ["Fail: Missing Evidence"], "box": [115, -190, 60, 60], "shape": "ellipse", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-61", "label": ["Generate Report", "Entry"], "box": [1105, 100, 70, 50], "shape": "rect", "filled": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-62", "label": ["Request Clarification"], "box": [988, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-66", "label": ["Interpret Clarification", "(Request)"], "box": [753, 260, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-68", "label": ["Interpret Clarification", "(Request)"], "box": [402, 260, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-69", "label": ["Generate Clarification"], "box": [167, 260, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-75", "label": ["Request Resolution"], "box": [1105, 180, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-78", "label": ["Interpret Resolution", "Request"], "box": [753, 330, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-79", "label": ["Interpret Resolution", "Request"], "box": [402, 330, 70, 50], "shape": "rect", "filled": false},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-80", "label": ["Implement Resolution"], "box": [167, 330, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-3", "label": ["Request Clarification"], "box": [753, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-5", "label": ["Generate Clarification"], "box": [870, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-8", "label": ["Request Clarification"], "box": [520, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-9", "label": ["Generate Clarification"], "box": [636, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-13", "label": ["Request Clarification"], "box": [167, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-18", "label": ["Generate Clarification"], "box": [402, -60, 70, 50], "shape": "rect", "filled": false},
    {"id": "5LuLEtVydwy9YMeLHUeV-23", "label": ["Fail: Cannot Resolve"], "box": [407, 430, 60, 60], "shape": "ellipse", "filled": false}
  ],
  edges: [
    {"id": "e25", "from": "n10", "to": "n11", "exit": [1, 0.75], "entry": [0.25, 0], "orth": true, "curved": true, "thick": true},
    {"id": "e27", "from": "n11", "to": "ZXff6Ybwf3Hly8TBV8lQ-14", "exit": [1, 0.5], "entry": [0, 0.5], "thick": true},
    {"id": "e30", "from": "n16", "to": "n22", "thick": true},
    {"id": "e31", "from": "n22", "to": "n23", "exit": [1, 0.5], "thick": true},
    {"id": "e32", "from": "n24", "to": "n19"},
    {"id": "e33", "from": "n14", "to": "n17", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true, "curved": true},
    {"id": "e34", "from": "n18", "to": "n13", "thick": true},
    {"id": "e35", "from": "n21", "to": "n18", "thick": true},
    {"id": "e36", "from": "n20", "to": "n21", "thick": true},
    {"id": "e37", "from": "n17", "to": "ZXff6Ybwf3Hly8TBV8lQ-18", "exit": [0, 0.5], "entry": [1, 0.5], "curved": true},
    {"id": "e38", "from": "ZXff6Ybwf3Hly8TBV8lQ-22", "to": "n10", "exit": [0, 0.5], "entry": [1, 0.5], "orth": true, "curved": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-26", "from": "n10", "to": "ZXff6Ybwf3Hly8TBV8lQ-5", "exit": [0.25, 1], "entry": [0.25, 0], "orth": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-54", "from": "n10", "to": "ZXff6Ybwf3Hly8TBV8lQ-53", "exit": [0, 0.5], "entry": [0.5, 1], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-14", "from": "n10", "to": "5LuLEtVydwy9YMeLHUeV-13", "exit": [0.5, 0], "entry": [0.5, 1], "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-8", "from": "n12", "to": "ZXff6Ybwf3Hly8TBV8lQ-5", "exit": [0.5, 0], "entry": [0.5, 1]},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-34", "from": "n14", "to": "n16", "exit": [1, 0.5], "entry": [0, 0.5], "orth": true, "thick": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-4", "from": "n18", "to": "5LuLEtVydwy9YMeLHUeV-3", "exit": [0.5, 0], "entry": [0.5, 1], "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-6", "from": "n19", "to": "n13", "exit": [0, 0.5], "entry": [1, 0.75], "points": [[720, 205], [720, 58]], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-32", "from": "n22", "to": "n24", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-43", "from": "n23", "to": "ZXff6Ybwf3Hly8TBV8lQ-61", "exit": [1, 0.5], "entry": [0, 0.5], "orth": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-63", "from": "n23", "to": "ZXff6Ybwf3Hly8TBV8lQ-62", "exit": [0.25, 1], "entry": [0.25, 0], "orth": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-33", "from": "n24", "to": "n17", "exit": [0.5, 1], "entry": [0.5, 1], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-11", "from": "ZXff6Ybwf3Hly8TBV8lQ-5", "to": "ZXff6Ybwf3Hly8TBV8lQ-7", "exit": [0, 0.25], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-27", "from": "ZXff6Ybwf3Hly8TBV8lQ-5", "to": "n10", "exit": [0.75, 0], "entry": [0.75, 1], "orth": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-28", "from": "ZXff6Ybwf3Hly8TBV8lQ-7", "to": "ZXff6Ybwf3Hly8TBV8lQ-5", "exit": [1, 0.75], "entry": [0, 0.75], "orth": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-16", "from": "ZXff6Ybwf3Hly8TBV8lQ-14", "to": "ZXff6Ybwf3Hly8TBV8lQ-15", "exit": [1, 0.5], "entry": [0, 0.5], "orth": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-19", "from": "ZXff6Ybwf3Hly8TBV8lQ-14", "to": "ZXff6Ybwf3Hly8TBV8lQ-18", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-17", "from": "ZXff6Ybwf3Hly8TBV8lQ-15", "to": "n14", "exit": [1, 0.5], "entry": [0, 0.5], "orth": true, "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-20", "from": "ZXff6Ybwf3Hly8TBV8lQ-18", "to": "n12", "exit": [0, 0.5], "entry": [1, 0.5], "orth": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-23", "from": "n13", "to": "ZXff6Ybwf3Hly8TBV8lQ-22", "exit": [0, 0.5], "entry": [1, 0.5], "orth": true, "curved": true, "thick": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-10", "from": "ZXff6Ybwf3Hly8TBV8lQ-22", "to": "5LuLEtVydwy9YMeLHUeV-8", "exit": [0.5, 0], "entry": [0.5, 1], "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-45", "from": "ZXff6Ybwf3Hly8TBV8lQ-44", "to": "n20", "exit": [0.5, 1], "entry": [0.5, 0], "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-65", "from": "ZXff6Ybwf3Hly8TBV8lQ-61", "to": "ZXff6Ybwf3Hly8TBV8lQ-41", "exit": [0.5, 0], "entry": [0.5, 1], "thick": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-76", "from": "ZXff6Ybwf3Hly8TBV8lQ-61", "to": "ZXff6Ybwf3Hly8TBV8lQ-75", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-67", "from": "ZXff6Ybwf3Hly8TBV8lQ-62", "to": "ZXff6Ybwf3Hly8TBV8lQ-66", "exit": [0.5, 1], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-77", "from": "ZXff6Ybwf3Hly8TBV8lQ-62", "to": "n23", "exit": [0.75, 0], "entry": [0.75, 1], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-28", "from": "ZXff6Ybwf3Hly8TBV8lQ-62", "to": "n24", "exit": [0, 0.5], "entry": [1, 0.5], "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-70", "from": "ZXff6Ybwf3Hly8TBV8lQ-66", "to": "ZXff6Ybwf3Hly8TBV8lQ-68", "exit": [0, 0.25], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-71", "from": "ZXff6Ybwf3Hly8TBV8lQ-68", "to": "ZXff6Ybwf3Hly8TBV8lQ-69", "exit": [0, 0.25], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-73", "from": "ZXff6Ybwf3Hly8TBV8lQ-68", "to": "ZXff6Ybwf3Hly8TBV8lQ-66", "exit": [1, 0.75], "entry": [0, 0.75], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-74", "from": "ZXff6Ybwf3Hly8TBV8lQ-69", "to": "ZXff6Ybwf3Hly8TBV8lQ-68", "exit": [1, 0.75], "entry": [0, 0.75], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-29", "from": "ZXff6Ybwf3Hly8TBV8lQ-69", "to": "n12", "exit": [0.5, 0], "entry": [0.5, 1], "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-72", "from": "ZXff6Ybwf3Hly8TBV8lQ-66", "to": "ZXff6Ybwf3Hly8TBV8lQ-62", "exit": [1, 0.75], "entry": [0.75, 1], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-81", "from": "ZXff6Ybwf3Hly8TBV8lQ-75", "to": "ZXff6Ybwf3Hly8TBV8lQ-78", "exit": [0.5, 1], "entry": [1, 0.5], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-82", "from": "ZXff6Ybwf3Hly8TBV8lQ-78", "to": "ZXff6Ybwf3Hly8TBV8lQ-79", "exit": [0, 0.5], "entry": [1, 0.5], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-27", "from": "ZXff6Ybwf3Hly8TBV8lQ-78", "to": "5LuLEtVydwy9YMeLHUeV-23", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true, "curved": true},
    {"id": "ZXff6Ybwf3Hly8TBV8lQ-83", "from": "ZXff6Ybwf3Hly8TBV8lQ-79", "to": "ZXff6Ybwf3Hly8TBV8lQ-80", "exit": [0, 0.5], "entry": [1, 0.5], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-26", "from": "ZXff6Ybwf3Hly8TBV8lQ-79", "to": "5LuLEtVydwy9YMeLHUeV-23", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-1", "from": "ZXff6Ybwf3Hly8TBV8lQ-80", "to": "ZXff6Ybwf3Hly8TBV8lQ-5", "exit": [0, 0], "entry": [0, 1], "points": [[120, 260]], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-6", "from": "5LuLEtVydwy9YMeLHUeV-3", "to": "5LuLEtVydwy9YMeLHUeV-5", "exit": [1, 0.5], "entry": [0, 0.5], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-7", "from": "5LuLEtVydwy9YMeLHUeV-5", "to": "n18", "exit": [0, 0.75], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-11", "from": "5LuLEtVydwy9YMeLHUeV-8", "to": "5LuLEtVydwy9YMeLHUeV-9", "exit": [1, 0.5], "entry": [0, 0.5], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-16", "from": "5LuLEtVydwy9YMeLHUeV-18", "to": "n10", "exit": [0, 0.75], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-12", "from": "5LuLEtVydwy9YMeLHUeV-9", "to": "ZXff6Ybwf3Hly8TBV8lQ-22", "exit": [0, 0.75], "entry": [1, 0.25], "orth": true, "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-22", "from": "5LuLEtVydwy9YMeLHUeV-9", "to": "5LuLEtVydwy9YMeLHUeV-3", "exit": [1, 0.5], "entry": [0, 0.5], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-19", "from": "5LuLEtVydwy9YMeLHUeV-13", "to": "5LuLEtVydwy9YMeLHUeV-18", "exit": [1, 0.5], "entry": [0, 0.5], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-21", "from": "5LuLEtVydwy9YMeLHUeV-18", "to": "5LuLEtVydwy9YMeLHUeV-8", "exit": [1, 0.5], "entry": [0, 0.5], "curved": true},
    {"id": "5LuLEtVydwy9YMeLHUeV-24", "from": "ZXff6Ybwf3Hly8TBV8lQ-80", "to": "5LuLEtVydwy9YMeLHUeV-23", "exit": [0.5, 1], "entry": [0.5, 0], "orth": true, "curved": true}
  ],
  };

  const SVGNS = 'http://www.w3.org/2000/svg';
  const XHTML = 'http://www.w3.org/1999/xhtml';
  const PAD = 28;        // margin around the drawing, in drawing units
  const JETTY = 20;      // how far an orthogonal route steps out when it must turn back
  const CORNER = 8;      // radius of a rounded bend
  const SNAP = 2;        // points closer than this are treated as aligned
  // How far OntoGSN proper covers a box or arrow (a step's `ontogsn`).
  const COVERAGE = ['covered', 'partial', 'needs-augmentation'];

  function el(name, attrs) {
    const e = document.createElementNS(SVGNS, name);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    return e;
  }

  const fmt = n => (Math.round(n * 100) / 100).toString();
  const boxOf = v => ({ x: v.box[0], y: v.box[1], w: v.box[2], h: v.box[3] });
  const center = b => ({ x: b.x + b.w / 2, y: b.y + b.h / 2 });

  /* ---------- geometry ---------- */

  /** Which side of the unit box a relative point sits on. */
  function sideOf(rx, ry) {
    const d = { n: ry, s: 1 - ry, w: rx, e: 1 - rx };
    let best = 'n';
    for (const k in d) if (d[k] < d[best]) best = k;
    return best;
  }

  /** The point a [fx, fy] constraint names on a box. */
  function constraintPoint(b, c) {
    return { x: b.x + c[0] * b.w, y: b.y + c[1] * b.h, dir: sideOf(c[0], c[1]) };
  }

  /** Where a ray from the step's centre towards `aim` leaves its shape. */
  function perimeterPoint(v, aim) {
    const b = boxOf(v), c = center(b);
    let dx = aim.x - c.x, dy = aim.y - c.y;
    if (Math.abs(dx) < 1e-6 && Math.abs(dy) < 1e-6) dx = 1;
    if (v.shape === 'ellipse') {
      const a = Math.atan2(dy, dx);
      const x = c.x + (b.w / 2) * Math.cos(a), y = c.y + (b.h / 2) * Math.sin(a);
      return { x, y, dir: sideOf((x - b.x) / b.w, (y - b.y) / b.h) };
    }
    const tx = dx !== 0 ? (b.w / 2) / Math.abs(dx) : Infinity;
    const ty = dy !== 0 ? (b.h / 2) / Math.abs(dy) : Infinity;
    const t = Math.min(tx, ty);
    return {
      x: c.x + dx * t, y: c.y + dy * t,
      dir: tx < ty ? (dx > 0 ? 'e' : 'w') : (dy > 0 ? 's' : 'n'),
    };
  }

  const horizontal = d => d === 'e' || d === 'w';

  /** An orthogonal route from p0 to p1, each with the side it leaves or
   *  enters, through the waypoints if there are any. */
  function orthogonal(p0, p1, wps) {
    const pts = [p0];
    if (!wps.length) {
      const h0 = horizontal(p0.dir), h1 = horizontal(p1.dir);
      if (h0 && h1) {
        if (Math.abs(p0.y - p1.y) < SNAP) { /* straight */ }
        else if (p0.dir === p1.dir) {
          const x = p0.dir === 'e' ? Math.max(p0.x, p1.x) + JETTY : Math.min(p0.x, p1.x) - JETTY;
          pts.push({ x, y: p0.y }, { x, y: p1.y });
        } else {
          const x = (p0.x + p1.x) / 2;
          pts.push({ x, y: p0.y }, { x, y: p1.y });
        }
      } else if (!h0 && !h1) {
        if (Math.abs(p0.x - p1.x) < SNAP) { /* straight */ }
        else if (p0.dir === p1.dir) {
          const y = p0.dir === 's' ? Math.max(p0.y, p1.y) + JETTY : Math.min(p0.y, p1.y) - JETTY;
          pts.push({ x: p0.x, y }, { x: p1.x, y });
        } else {
          const y = (p0.y + p1.y) / 2;
          pts.push({ x: p0.x, y }, { x: p1.x, y });
        }
      } else if (h0) pts.push({ x: p1.x, y: p0.y });
      else pts.push({ x: p0.x, y: p1.y });
      pts.push(p1);
      return pts;
    }
    // With waypoints the segments alternate direction at each one, starting
    // with the side the route leaves by.
    let horiz = horizontal(p0.dir);
    let cur = p0;
    wps.concat([p1]).forEach(s => {
      const dx = Math.abs(s.x - cur.x), dy = Math.abs(s.y - cur.y);
      let arrivedHorizontal;
      if (dx >= SNAP && dy >= SNAP) {
        pts.push(horiz ? { x: s.x, y: cur.y } : { x: cur.x, y: s.y });
        arrivedHorizontal = !horiz;
      } else arrivedHorizontal = dy < SNAP;
      pts.push(s);
      cur = s;
      horiz = !arrivedHorizontal;
    });
    return pts;
  }

  /** The points an edge runs through, from where it leaves its source to
   *  where it reaches its target. */
  function route(e, byId) {
    const src = byId[e.from], tgt = byId[e.to];
    if (!src || !tgt) return null;
    const sb = boxOf(src), tb = boxOf(tgt);
    const wps = (e.points || []).map(p => ({ x: p[0], y: p[1] }));
    let p0 = e.exit ? constraintPoint(sb, e.exit) : null;
    let p1 = e.entry ? constraintPoint(tb, e.entry) : null;
    if (!p0) p0 = perimeterPoint(src, wps[0] || p1 || center(tb));
    if (!p1) p1 = perimeterPoint(tgt, wps[wps.length - 1] || p0);
    if (e.orth) return orthogonal(p0, p1, wps);
    return [p0].concat(wps, [p1]);
  }

  /** The SVG path of a polyline, with its bends rounded when asked. */
  function polylinePath(pts, rounded) {
    if (pts.length < 2) return '';
    let d = 'M' + fmt(pts[0].x) + ',' + fmt(pts[0].y);
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i];
      if (rounded && i < pts.length - 1) {
        const a = pts[i - 1], b = pts[i + 1];
        const la = Math.hypot(p.x - a.x, p.y - a.y), lb = Math.hypot(b.x - p.x, b.y - p.y);
        const r = Math.min(CORNER, la / 2, lb / 2);
        if (r > 0.5) {
          const q1 = { x: p.x + (a.x - p.x) * r / la, y: p.y + (a.y - p.y) * r / la };
          const q2 = { x: p.x + (b.x - p.x) * r / lb, y: p.y + (b.y - p.y) * r / lb };
          d += ' L' + fmt(q1.x) + ',' + fmt(q1.y) + ' Q' + fmt(p.x) + ',' + fmt(p.y) + ' ' + fmt(q2.x) + ',' + fmt(q2.y);
          continue;
        }
      }
      d += ' L' + fmt(p.x) + ',' + fmt(p.y);
    }
    return d;
  }

  /** A smooth curve through every point (Catmull-Rom as cubic Béziers). */
  function curvePath(pts) {
    if (pts.length < 3) return polylinePath(pts, false);
    let d = 'M' + fmt(pts[0].x) + ',' + fmt(pts[0].y);
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
      const c1 = { x: p1.x + (p2.x - p0.x) / 6, y: p1.y + (p2.y - p0.y) / 6 };
      const c2 = { x: p2.x - (p3.x - p1.x) / 6, y: p2.y - (p3.y - p1.y) / 6 };
      d += ' C' + fmt(c1.x) + ',' + fmt(c1.y) + ' ' + fmt(c2.x) + ',' + fmt(c2.y) + ' ' + fmt(p2.x) + ',' + fmt(p2.y);
    }
    return d;
  }

  /* ---------- drawing ---------- */

  function label(box, lines, cls) {
    const fo = el('foreignObject', { x: fmt(box.x), y: fmt(box.y), width: fmt(box.w), height: fmt(box.h) });
    const div = document.createElementNS(XHTML, 'div');
    div.setAttribute('class', 'au-label' + (cls ? ' ' + cls : ''));
    lines.forEach((l, i) => {
      if (i) div.appendChild(document.createElementNS(XHTML, 'br'));
      div.appendChild(document.createTextNode(l));
    });
    fo.appendChild(div);
    return fo;
  }

  function draw(dia) {
    const svg = el('svg', { class: 'au-svg', xmlns: SVGNS });
    const defs = el('defs', {});
    const marker = el('marker', {
      id: 'au-arrow', viewBox: '0 0 10 10', refX: '10', refY: '5',
      markerWidth: '8', markerHeight: '8', markerUnits: 'userSpaceOnUse', orient: 'auto-start-reverse',
    });
    marker.appendChild(el('path', { d: 'M0,0 L10,5 L0,10 Z', class: 'au-arrowhead' }));
    defs.appendChild(marker);
    // One arrowhead per coverage level, so a coloured arrow ends in its own
    // colour; styles.css picks the marker by the arrow's class.
    COVERAGE.forEach(c => {
      const m = marker.cloneNode(false);
      m.setAttribute('id', 'au-arrow-' + c);
      m.appendChild(el('path', { d: 'M0,0 L10,5 L0,10 Z', class: 'au-arrowhead au-arrowhead-' + c }));
      defs.appendChild(m);
    });
    svg.appendChild(defs);

    const back = el('g', { class: 'au-layer au-back' });
    const edges = el('g', { class: 'au-layer au-edges' });
    const nodes = el('g', { class: 'au-layer au-nodes' });
    svg.appendChild(back);
    svg.appendChild(edges);
    svg.appendChild(nodes);

    const box = { x1: Infinity, y1: Infinity, x2: -Infinity, y2: -Infinity };
    const grow = (x, y) => {
      if (x < box.x1) box.x1 = x; if (x > box.x2) box.x2 = x;
      if (y < box.y1) box.y1 = y; if (y > box.y2) box.y2 = y;
    };
    const growBox = b => { grow(b.x, b.y); grow(b.x + b.w, b.y + b.h); };

    dia.lanes.forEach(l => {
      const b = boxOf(l);
      growBox(b);
      const g = el('g', { class: 'au-lane', 'data-id': l.id });
      g.appendChild(el('rect', { class: 'au-lane-box', x: fmt(b.x), y: fmt(b.y), width: fmt(b.w), height: fmt(b.h) }));
      g.appendChild(el('rect', { class: 'au-lane-head', x: fmt(b.x), y: fmt(b.y), width: fmt(b.w), height: fmt(l.head) }));
      g.appendChild(label({ x: b.x, y: b.y, w: b.w, h: l.head }, l.label, 'au-lane-title'));
      back.appendChild(g);
    });

    // The drawing marks its happy path with thick arrows; a step a thick
    // arrow leaves or enters is on the happy path too.
    const happy = new Set();
    dia.edges.forEach(e => { if (e.thick) { happy.add(e.from); happy.add(e.to); } });

    const byId = {};
    dia.nodes.forEach(n => {
      byId[n.id] = n;
      const b = boxOf(n);
      growBox(b);
      const cls = ['au-node', n.shape === 'ellipse' ? 'au-end' : 'au-step'];
      if (n.filled) cls.push('au-filled');
      if (happy.has(n.id)) cls.push('au-happy');
      const g = el('g', { class: cls.join(' '), 'data-id': n.id });
      if (n.shape === 'ellipse') {
        const c = center(b);
        g.appendChild(el('ellipse', { cx: fmt(c.x), cy: fmt(c.y), rx: fmt(b.w / 2), ry: fmt(b.h / 2) }));
      } else {
        g.appendChild(el('rect', { x: fmt(b.x), y: fmt(b.y), width: fmt(b.w), height: fmt(b.h) }));
      }
      g.appendChild(label(b, n.label));
      nodes.appendChild(g);
    });

    dia.edges.forEach(e => {
      const pts = route(e, byId);
      if (!pts) return;
      pts.forEach(p => grow(p.x, p.y));
      const d = e.orth || !e.curved ? polylinePath(pts, e.orth && e.curved) : curvePath(pts);
      const cls = ['au-edge'];
      if (e.thick) cls.push('au-thick');
      const g = el('g', { class: cls.join(' '), 'data-id': e.id, 'data-source': e.from, 'data-target': e.to });
      g.appendChild(el('path', { d, class: 'au-edge-line', 'marker-end': 'url(#au-arrow)' }));
      edges.appendChild(g);
    });

    const w = box.x2 - box.x1 + 2 * PAD, h = box.y2 - box.y1 + 2 * PAD;
    svg.setAttribute('viewBox', fmt(box.x1 - PAD) + ' ' + fmt(box.y1 - PAD) + ' ' + fmt(w) + ' ' + fmt(h));
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.style.maxWidth = Math.round(w * 1.35) + 'px';
    return svg;
  }

  /* ---------- the process: the steps and their queries ----------
     /api/process is the spec's steps (process/<name>.json), each with the
     diagram element it stands for and its queries, and the text of every
     query. The page marks the boxes and arrows that have a step and shows
     one step's queries when its box or arrow is clicked. */

  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  let record = null;      // the steps fetched from /api/process
  let selected = null;    // the diagram id whose step is shown

  const labelOf = id => {
    const n = DIAGRAM.nodes.find(x => x.id === id);
    if (n) return n.label.join(' ');
    const e = DIAGRAM.edges.find(x => x.id === id);
    return e ? labelOf(e.from) + ' → ' + labelOf(e.to) : '';
  };

  // What the page shows: "ontogsn", the queries of OntoGSN proper, each box
  // and arrow coloured by how far OntoGSN covers it; "augmentation", what a
  // step runs in the OntoGSN Augmentation (its `augmentation` list); "run",
  // the Run subtab. The first two are the Overview subtab, and `vocab` keeps
  // the one chosen under "Show coverage" while the Run subtab is open.
  let vocab = 'ontogsn';
  let mode = vocab;
  // The "Show coverage" checkbox: off, the Overview subtab keeps the
  // drawing's own colours (darker happy path, lighter deviations).
  let coverage = true;

  // The queries a step shows in the chosen vocabulary.
  const queriesOf = s => mode === 'augmentation'
    ? (s.augmentation || [])
    : (s.queries || (s.query ? [s.query] : []));

  // How far the chosen vocabulary covers a step: OntoGSN proper by the
  // step's `ontogsn`; the Augmentation covers a step it has a query for.
  const coverageOf = s => mode === 'augmentation'
    ? (queriesOf(s).length ? 'covered' : 'needs-augmentation')
    : s.ontogsn;

  function stepOf(diagramId) {
    return (record && (record.steps || []).find(x => x.diagram === diagramId)) || null;
  }

  function paint() {
    const running = mode === 'run';
    $('au-legend-run').hidden = !running;
    $('au-run').hidden = !running;
    if (running) {
      const pending = new Set(((run && run.tasks) || []).map(t => t.box));
      const shot = run && run.recorded && step && (run.snapshots || []).find(s => s.label === step);
      if (shot && shot.box) { pending.clear(); pending.add(shot.box); }
      const job = run && run.job;
      if (!shot && job && job.box && !['done', 'failed'].includes(job.state)) pending.add(job.box);
      canvas.querySelectorAll('.au-node, .au-edge').forEach(g => {
        const id = g.getAttribute('data-id');
        g.classList.toggle('au-coded', g.classList.contains('au-node'));
        g.classList.toggle('au-pending', pending.has(id));
        g.classList.toggle('au-selected', id === selected);
        COVERAGE.forEach(c => g.classList.remove('au-cov-' + c));
      });
      $('au-legend-coverage').hidden = true;
      $('au-legend-drawing').hidden = true;
      $('au-coverage-toggle').hidden = true;
      $('au-vocab').hidden = true;
      $('au-detail').hidden = true;
      host.classList.add('au-open');
      renderRun();
      paintTimes(true);
      showState();
      return;
    }
    paintTimes(false);
    showState();
    canvas.querySelectorAll('.au-pending').forEach(g => g.classList.remove('au-pending'));
    const byDiagram = {};
    ((record && record.steps) || []).forEach(s => { byDiagram[s.diagram] = s; });
    const coloured = coverage;
    canvas.querySelectorAll('.au-node, .au-edge').forEach(g => {
      const id = g.getAttribute('data-id');
      const s = byDiagram[id];
      g.classList.toggle('au-coded', !!s);
      g.classList.toggle('au-selected', id === selected);
      COVERAGE.forEach(c => g.classList.toggle('au-cov-' + c, coloured && !!s && coverageOf(s) === c));
    });
    // The legend names the colours on the page.
    $('au-legend-coverage').hidden = !coloured;
    $('au-legend-drawing').hidden = coloured;
    $('au-coverage-toggle').hidden = false;
    $('au-vocab').hidden = false;
    showDetail();
  }

  function showDetail() {
    const box = $('au-detail');
    if (!box) return;
    const s = selected && stepOf(selected);
    if (!s) { box.hidden = true; host.classList.remove('au-open'); return; }
    box.hidden = false;
    host.classList.add('au-open');
    const queries = queriesOf(s);
    const ontogsn = mode === 'ontogsn';
    const meta = [];
    meta.push(s.kind === 'activity' ? 'Activity' : 'Transfer');
    let html = '<h3>' + esc(labelOf(selected) || s.step) + '</h3>';
    html += '<p class="au-meta">' + meta.join(' · ') + '</p>';
    // An arrow's competency question is the OntoGSN read's; the competency
    // queries of the Augmentation carry theirs in their header.
    const question = s.about || s.question;
    if (question && (ontogsn || queries.includes(s.query))) html += '<p class="au-about">' + esc(question) + '</p>';
    // What OntoGSN proper leaves out of this box or arrow (process/rsc-audit.json).
    if (ontogsn && s.missing) html += '<p class="au-missing au-cov-' + esc(s.ontogsn) + '">' + esc(s.missing) + '</p>';
    if (!ontogsn && !queries.length) html += '<p class="au-missing au-cov-needs-augmentation">The Augmentation runs nothing for this step.</p>';
    // A box can stand for several write operations, one query each, in the
    // order they run; an arrow for one read, or for the Augmentation's
    // competency queries, named by their ID, the name of their file.
    queries.forEach(q => {
      html += '<p class="au-meta">' + esc(q.split('/').pop().replace(/\.rq$/, '')) + '</p>';
      html += '<pre class="au-query">' + esc(record && record.queries ? record.queries[q] : '') + '</pre>';
    });
    box.innerHTML = html;
  }

  function fetchRecord() {
    return fetch('/api/process', { cache: 'no-store' })
      .then(r => r.json())
      .then(rec => { if (rec && !rec.error) record = rec; paint(); return record; })
      .catch(() => { paint(); });
  }

  canvas.addEventListener('click', e => {
    const g = e.target.closest('.au-node, .au-edge');
    const id = g ? g.getAttribute('data-id') : null;
    if (mode === 'run') selected = id && g.classList.contains('au-node') ? (selected === id ? null : id) : null;
    else selected = id && stepOf(id) ? (selected === id ? null : id) : null;
    paint();
  });
  const subtabs = $('au-subtabs');
  if (subtabs) subtabs.addEventListener('click', e => {
    const b = e.target.closest('.ac-subtab');
    const next = b && (b.dataset.mode === 'run' ? 'run' : vocab);
    if (!b || next === mode) return;
    mode = next;
    subtabs.querySelectorAll('.ac-subtab').forEach(x => {
      x.classList.toggle('active', x === b);
      x.setAttribute('aria-selected', x === b ? 'true' : 'false');
    });
    selected = null;
    if (mode === 'run' && !run) loadRuns();
    if (mode === 'run' && run) follow();
    paint();
  });
  // The vocabulary under "Show coverage": the colours and the sidebar follow it.
  const vocabBox = $('au-vocab');
  const pickVocab = () => {
    const r = vocabBox.querySelector('input:checked');
    vocab = r ? r.value : 'ontogsn';
    if (mode !== 'run') mode = vocab;
  };
  // A browser may restore the choice on a reload: start from it.
  if (vocabBox) pickVocab();
  if (vocabBox) vocabBox.addEventListener('change', () => { pickVocab(); selected = selected && stepOf(selected) ? selected : null; paint(); });
  const coverageBox = $('au-coverage');
  // A browser may restore the box's state on a reload: start from it.
  if (coverageBox) coverage = coverageBox.checked;
  if (coverageBox) coverageBox.addEventListener('change', () => {
    coverage = coverageBox.checked;
    paint();
  });

  // ---- the Run subtab: one run of the process, from /api/run. A run is
  // one audit cycle; its name defaults to the year.

  let runs = [];
  // The recorded audits a run can be made from (/api/run `recordings`): the
  // public example's RSC 2025, played from its own data.
  let recordings = [];
  // The step of a recorded run whose case is shown below the diagram, by its
  // snapshot's label, and the timer that follows a recording being made.
  let step = null;
  let poll = null;
  let fresh = { next: '', namespace: '', rules: {} };
  let run = null;
  let runNote = '';
  let busy = false;
  // The files picked for an evidence entry, read as data URLs, sent with Enter.
  let uploads = [];

  const asJson = r => r.json().catch(() => ({ error: 'the hub answered ' + r.status }));

  function loadRuns(pick) {
    return fetch('/api/run', { cache: 'no-store' }).then(asJson).then(d => {
      runs = d.runs || [];
      recordings = d.recordings || [];
      recordings.forEach(r => { if (!runs.includes(r.run)) runs.push(r.run); });
      fresh = { next: d.next || '', namespace: d.namespace || '', rules: d.rules || {} };
      const name = pick || (run && run.name) || runs[0];
      if (name) return loadRun(name);
      paint();
    }).catch(() => { runNote = 'The hub does not answer.'; paint(); });
  }

  const recordingOf = name => recordings.find(r => r.run === name) || null;
  const making = r => !!(r && r.job && !['done', 'failed'].includes(r.job.state));

  function loadRun(name) {
    if (!run || run.name !== name) step = null;
    return fetch('/api/run?run=' + encodeURIComponent(name), { cache: 'no-store' }).then(asJson).then(d => {
      const rec = recordingOf(name);
      if (d.error && rec) {
        // A recorded run not made yet: the page offers to make it.
        run = { name, label: rec.label, recorded: rec, job: rec.job, snapshots: [], tasks: [], done: [], log: [],
                entries: [], entry_forms: [], namespace: '' };
        runNote = '';
      } else if (d.error) runNote = d.error;
      else { run = d; runNote = ''; }
      follow();
      paint();
    });
  }

  // While a recording is made, the page reads its progress every few seconds.
  function follow() {
    if (poll) { clearTimeout(poll); poll = null; }
    if (run && run.recorded && making(run)) {
      poll = setTimeout(() => { poll = null; if (mode === 'run' && run) loadRun(run.name); }, 4000);
    }
  }

  function post(body, note) {
    if (busy) return;
    busy = true;
    runNote = note || 'Running …';
    renderRun();
    fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(asJson)
      .then(d => {
        if (d.error) { runNote = d.error; return; }
        run = d;
        runNote = '';
        if (body.action === 'new') return loadRuns(d.name);
        if (body.action === 'record') return loadRuns(body.run);
      })
      .catch(() => { runNote = 'The hub does not answer.'; })
      .finally(() => { busy = false; paint(); });
  }

  const keysOf = keys => Object.values(keys || {}).join(' · ');

  // The labels of a label field: one per line, or between commas, each once;
  // per line only for texts that may hold a comma (tools/ac/runner.py, labels_of).
  const labelsOf = (text, lines) => {
    const out = [];
    String(text || '').split(lines ? /[\r\n]+/ : /[,\r\n]+/)
      .forEach(s => { s = s.trim(); if (s && !out.includes(s)) out.push(s); });
    return out;
  };
  // The identifier a label makes: its letters, digits and dots, without
  // spaces, accents or other signs (tools/ac/runner.py, identifier_of).
  const identifierOf = label => String(label).normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .replace(/[^A-Za-z0-9.]/g, '').replace(/^\.+|\.+$/g, '');
  // The identifiers the runner will make for the labels typed: the one an
  // entry of the same words has, else one from the label or the next number.
  function identifiersFor(f, text) {
    let next = f.next || 1;
    return labelsOf(text, f.lines).map(l => {
      const hit = (f.known || []).find(k => k.label === l);
      if (hit) return hit.id;
      if (f.scheme === 'label') return identifierOf(l) || '(no identifier)';
      return f.scheme + (next++);
    });
  }

  function field(f, prefix) {
    const id = prefix + '-' + f.name;
    let input;
    if (f.auto && f.from) {
      // The identifiers of a data entry, made as the labels are typed.
      const made = String(f.value || '');
      input = '<textarea id="' + esc(id) + '" class="au-auto" rows="' + Math.max(2, made.split('\n').length) +
        '" readonly tabindex="-1" data-ident="' + esc(f.from) + '">' + esc(made) + '</textarea>';
    } else if (f.fixed) {
      // A value the spec fixes: prefilled, shown, not changed here.
      input = f.list ? '<textarea id="' + esc(id) + '" class="au-auto" rows="1" readonly tabindex="-1" data-field="' +
        esc(f.name) + '">' + esc(f.value) + '</textarea>'
        : '<input type="text" id="' + esc(id) + '" class="au-auto" readonly tabindex="-1" data-field="' +
        esc(f.name) + '" value="' + esc(f.value) + '" />';
    } else if (f.auto) {
      // An identifier the box makes when it runs: shown, never typed.
      const shown = '<input type="text" id="' + esc(id) + '" class="au-auto" readonly tabindex="-1" value="' +
        esc(f.value || '') + '" />';
      input = f.toggle ? '<span class="au-toggle"><input type="checkbox" data-field="' + esc(f.name) +
        '" value="true" title="make it" />' + shown + '</span>' : shown;
    } else if (f.upload) {
      // Evidence files: their names become the labels, their contents go
      // into the run's files/ folder.
      input = '<input type="file" id="' + esc(id) + '" multiple data-upload="' + esc(f.name) + '" />';
    } else if (f.text) {
      input = '<textarea id="' + esc(id) + '" rows="3" data-field="' + esc(f.name) + '"></textarea>';
    } else if (f.list) {
      input = '<textarea id="' + esc(id) + '" rows="2" data-field="' + esc(f.name) +
        '" placeholder="' + (f.lines ? 'one or more, one per line' : 'one or more: a line or a comma between them') +
        '"></textarea>';
    } else if (f.options) {
      const labels = f.labels || f.options;
      input = '<select id="' + esc(id) + '" data-field="' + esc(f.name) + '">' +
        (f.required ? '' : '<option value=""></option>') +
        f.options.map((o, i) => '<option value="' + esc(o) + '">' + esc(labels[i]) + '</option>').join('') + '</select>';
    } else {
      const list = f.suggest ? ' list="' + esc(id) + '-list" autocomplete="off"' : '';
      input = '<input type="text" id="' + esc(id) + '" data-field="' + esc(f.name) + '" value="' +
        esc(f.default || '') + '"' + list + (f.new ? ' placeholder="pick one, or name a new one"' : '') + ' />';
      if (f.suggest) {
        input += '<datalist id="' + esc(id) + '-list">' + f.suggest.map(s =>
          '<option value="' + esc(s.value) + '">' + esc(s.id) + '</option>').join('') + '</datalist>';
      }
    }
    // A field every query of the box, or the entry's query, needs: marked,
    // and Enter stops at it while it is empty.
    const must = f.required && !f.auto;
    return '<div class="au-field' + (must ? ' au-required' : '') + '"><label for="' + esc(id) + '">' +
      esc(f.label || f.name) + (must ? ' *' : '') + '</label>' + input + '</div>';
  }

  function taskCard(t) {
    let html = '<div class="au-task" data-task="' + esc(t.id) + '"><h5>' + esc(labelOf(t.box) || t.step) + '</h5>' +
      '<p class="au-keys">' + esc(keysOf(t.keys)) + '</p>';
    if (t.kind === 'choice') {
      // A choice names each arrow by the box it leads to, in the drawing's
      // own words; the arrow's guard stays off the page.
      html += '<div class="au-row">' + t.options.map(o =>
        '<button type="button" class="btn btn-ghost" data-act="choose" data-arrow="' + esc(o.arrow) + '">' +
        esc(labelOf(o.box) || o.to) + '</button>').join('') + '</div>';
    } else {
      html += (t.form || []).map(f => field(f, t.id)).join('');
      html += '<div class="au-row"><button type="button" class="btn" data-act="do">Run</button>' +
        (t.repeat ? '<button type="button" class="btn btn-ghost" data-act="close">Done</button>' : '') + '</div>';
    }
    return html + '</div>';
  }

  const namespaceFor = name => (fresh.namespace || '').replace('{run}', name || fresh.next);

  function renderRun() {
    const box = $('au-run');
    if (!box) return;
    let html = '<h3>Run</h3>';
    if (runs.length) {
      html += '<div class="au-row"><select data-act="pick">' +
        runs.map(a => '<option value="' + esc(a) + '"' + (run && run.name === a ? ' selected' : '') + '>' +
          esc((recordingOf(a) || {}).label || a) + '</option>').join('') +
        '</select>' + (run && !run.recorded ? '<span class="au-meta">' + esc(run.audit || 'not started') + '</span>' : '') +
        '</div>';
      if (run) html += '<p class="au-meta au-ns">' + esc(run.namespace) + '</p>';
      // The rules the run applies after each box, and the engine it runs them with.
      if (run && run.rules) html += '<p class="au-meta au-ns">rules as ' + esc(String(run.rules.engine).toUpperCase()) +
        ': ' + esc((run.rules.select || []).join(', ')) + '</p>';
    }
    // A new run: its name is the cycle, the year when left empty; its
    // namespace follows the name unless typed.
    html += '<details class="au-new"' + (runs.length ? '' : ' open') + '><summary>New run</summary>' +
      '<div class="au-field"><label for="au-run-new">cycle</label><input type="text" id="au-run-new" placeholder="' +
      esc(fresh.next || '') + '" /></div>' +
      '<div class="au-field"><label for="au-run-ns">namespace</label><input type="text" id="au-run-ns" placeholder="' +
      esc(namespaceFor('')) + '" /></div>' +
      '<div class="au-field"><label for="au-run-rules">rules</label><select id="au-run-rules">' +
      (fresh.rules.engines || ['sparql']).map(e => '<option value="' + esc(e) + '"' +
        (e === fresh.rules.engine ? ' selected' : '') + '>' + esc(e === 'swrl' ? 'SWRL twins' : 'SPARQL twins') +
        '</option>').join('') + '</select></div>' +
      '<div class="au-row"><button type="button" class="btn btn-ghost" data-act="new">Start</button></div></details>';
    if (runNote) html += '<p class="au-error">' + esc(runNote) + '</p>';
    if (!run) { box.innerHTML = html + '<p class="au-meta">No run yet: start one.</p>'; return; }
    if (run.recorded) html += recordingBlock();
    // A recorded run is made by its recording: no tasks, no data entry here.
    if (run.recorded) { box.innerHTML = html + timingBlock(run.timing); return; }
    const tasks = (run.tasks || []).filter(t => !selected || t.box === selected);
    html += '<h4>' + (selected ? esc(labelOf(selected)) : 'Open tasks') + '</h4>';
    html += tasks.length ? tasks.map(taskCard).join('') : '<p class="au-meta">Nothing waiting here.</p>';
    const forms = run.entry_forms || [];
    const kind = box.dataset.kind || (forms[0] || {}).what;
    html += '<h4>Data entry</h4><div class="au-row"><select data-act="kind">' +
      forms.map(f => '<option' + (f.what === kind ? ' selected' : '') + '>' + esc(f.what) + '</option>').join('') +
      '</select></div>';
    const form = forms.find(f => f.what === kind);
    if (form) {
      html += '<div class="au-task" data-entry="' + esc(form.what) + '">' +
        form.fields.map(f => field(f, 'entry')).join('') +
        '<div class="au-row"><button type="button" class="btn btn-ghost" data-act="enter">Enter</button></div></div>';
    }
    const entries = run.entries || [];
    if (entries.length) {
      html += '<ul class="au-entries">' + entries.map(e => '<li>' + esc(String(e.class).split('#').pop()) + ': ' +
        esc(e.code || '') + (e.label ? ': ' + esc(e.label) : '') + '</li>').join('') + '</ul>';
    }
    const all = (run.tasks || []).concat(run.done || []);
    const log = (run.log || []).slice(-12).reverse();
    if (log.length) {
      html += '<h4>Log</h4><ol class="au-log" reversed>' + log.map(e => {
        const t = all.find(x => x.id === e.task);
        const what = e.do === 'enter' ? e.what + ((e.made || []).length ? ' ' + e.made.join(', ') : '')
          : (t ? labelOf(t.box) || t.step : '');
        // The rules that ran after a box: what each added and removed.
        const fired = Object.entries(e.rules || {}).filter(([, s]) => s.added || s.removed);
        const rules = fired.length ? '<span class="au-rules">' + fired.map(([k, s]) => esc(k) +
          (s.added ? ' +' + s.added : '') + (s.removed ? ' −' + s.removed : '')).join(', ') + '</span>' : '';
        return '<li>' + esc(e.do) + ' ' + esc(what) + rules + '</li>';
      }).join('') + '</ol>';
    }
    box.innerHTML = html + timingBlock(run.timing);
  }

  // ---- what the queries of the run cost (/api/run `timing`, from
  // tools/ac/timing.py): per kind, box, arrow, query file, rule and phase.

  // Whether the block is open: a redraw after each action keeps it so.
  let timingOpen = false;
  const msText = v => v >= 10000 ? (v / 1000).toFixed(1) + ' s' : (v >= 10 ? Math.round(v) : Number(v).toFixed(1)) + ' ms';

  function timesTable(title, rows, nameOf) {
    if (!rows || !rows.length) return '';
    const top = rows.slice(0, 12);
    return '<table class="au-times"><caption>' + esc(title) + '</caption><thead><tr><th></th><th>count</th>' +
      '<th>total</th><th>median</th><th>max</th></tr></thead><tbody>' + top.map(r =>
        '<tr><td title="' + esc(r.file || r.name) + '">' + esc(nameOf ? nameOf(r) : r.name) + '</td><td>' + esc(r.count) +
        '</td><td>' + msText(r.total) + '</td><td>' + msText(r.median) + '</td><td>' + msText(r.max) + '</td></tr>').join('') +
      (rows.length > top.length ? '<tr><td colspan="5" class="au-meta">' + (rows.length - top.length) + ' more</td></tr>' : '') +
      '</tbody></table>';
  }

  function timingBlock(t) {
    if (!t || !t.totals || !t.totals.actions) return '';
    const tot = t.totals;
    let html = '<details class="au-timing"' + (timingOpen ? ' open' : '') + '><summary>Query times</summary>';
    if (!tot.timed) return html + '<p class="au-meta">This run logged no query times: it was recorded before the ' +
      'runner timed its queries. Replay it to measure it (hub.py run replay).</p></details>';
    const m = t.machine || {};
    html += '<p class="au-meta">' + esc(tot.timed) + ' actions took ' + msText(tot.action) + ': the queries ' +
      msText(tot.queries) + ', the rules ' + msText(tot.rules) + ' (' + esc(String(t.engine || 'sparql').toUpperCase()) +
      '), the runner itself ' + msText(tot.overhead) + '. The writes of the run took ' + msText(tot.writes) + '.' +
      (m.python ? ' Python ' + esc(m.python) + ', rdflib ' + esc(m.rdflib) + (m.machine ? ', on ' + esc(m.machine) : '') + '.' : '') +
      ' A median and a maximum are per action.</p>';
    html += timesTable('Per kind of query', t.kinds);
    html += timesTable('Per box, its queries and rules', t.boxes, r => labelOf(r.box) || r.name);
    html += timesTable('Per arrow read', t.arrows);
    html += timesTable('Per query file', t.files, r => String(r.name).split('/').pop());
    html += timesTable('Per rule', t.rules);
    html += timesTable('Per data entry', t.entries);
    const phases = t.phases || [];
    if (phases.length) {
      html += '<table class="au-times"><caption>Per phase</caption><thead><tr><th></th><th>actions</th><th>queries</th>' +
        '<th>rules</th><th>writes</th></tr></thead><tbody>' + phases.map(p =>
          '<tr><td>' + esc(p.name || 'after the last snapshot') + '</td><td>' + esc(p.actions) + '</td><td>' + msText(p.queries) +
          '</td><td>' + msText(p.rules) + '</td><td>' + msText(p.writes) + '</td></tr>').join('') + '</tbody></table>';
    }
    return html + '</details>';
  }

  // The time of each box's queries and rules, beside the box, while the Run
  // subtab shows a run that logged its times.
  function paintTimes(show) {
    const svg = canvas.querySelector('svg.au-svg');
    if (!svg) return;
    const old = svg.querySelector('.au-times-layer');
    if (old) old.remove();
    const rows = show && run && run.timing && run.timing.boxes;
    if (!rows || !rows.length) return;
    const layer = el('g', { class: 'au-layer au-times-layer' });
    const per = {};
    rows.forEach(r => { if (r.box) per[r.box] = (per[r.box] || 0) + r.total; });
    DIAGRAM.nodes.forEach(n => {
      if (!(n.id in per)) return;
      const b = boxOf(n);
      const t = el('text', { x: fmt(b.x + b.w), y: fmt(b.y + b.h + 10), class: 'au-time', 'text-anchor': 'end' });
      t.textContent = msText(per[n.id]);
      layer.appendChild(t);
    });
    svg.appendChild(layer);
  }

  // A recorded run: how it is made, how far it is, and its steps, each the
  // case as it stood after one box of the drawing.
  function recordingBlock() {
    const rec = run.recorded;
    const job = run.job || rec.job;
    let html = '<h4>Recorded audit</h4><p class="au-meta">' + esc(rec.about || '') + '</p>';
    if (making(run)) {
      const what = { starting: 'Starting', loading: 'Entering the domain', playing: 'Playing the audit',
                     drawing: 'Drawing the steps', moving: 'Replacing the run' }[job.state] || job.state;
      html += '<p class="au-meta">' + esc(what) + ' \u2026' +
        (job.state === 'playing' ? ' ' + esc(String(job.done)) + ' tasks done, now ' + esc(labelOf(job.box) || job.step) +
          (job.keys ? ' (' + esc(job.keys) + ')' : '') : '') +
        (job.state === 'drawing' ? ' ' + esc(String(job.drawn)) + ' of ' + esc(String(job.snapshots)) : '') + '</p>';
    } else {
      if (job && job.state === 'failed') html += '<p class="au-error">' + esc(job.error) + '</p>';
      html += '<div class="au-row"><button type="button" class="btn" data-act="record">' +
        (rec.exists ? 'Run the recorded audit again' : 'Run the recorded audit') + '</button></div>' +
        '<p class="au-meta">The loader enters the domain, the play acts out every check, issue and response, ' +
        'and the run keeps the case after each box. It takes about ' + esc(String(rec.minutes)) + ' minutes' +
        (rec.exists ? ', and replaces the run that is there when it is done. Until then, that run stays as it is.' : '.') +
        '</p>';
    }
    const shots = run.snapshots || [];
    if (shots.length) {
      html += '<h4>Steps</h4><ol class="au-steps">' + shots.map(s =>
        '<li><button type="button" class="au-step' + (s.label === step ? ' active' : '') + '" data-act="step" data-label="' +
        esc(s.label) + '">' + esc(labelOf(s.box) || s.step) + '</button></li>').join('') + '</ol>';
    }
    return html;
  }

  // The case after the step picked, below the diagram.
  function showState() {
    const panel = $('au-state');
    if (!panel) return;
    const shots = (run && run.snapshots) || [];
    const at = shots.findIndex(s => s.label === step);
    const stepping = mode === 'run' && at >= 0;
    $('tab-audit').classList.toggle('au-stepping', stepping);
    if (!stepping) { panel.hidden = true; return; }
    const s = shots[at];
    panel.hidden = false;
    $('au-state-head').innerHTML = '<button type="button" class="btn btn-ghost" data-act="prev"' + (at ? '' : ' disabled') +
      '>\u2190</button><span><b>' + esc(run.label || run.name) + '</b>, step ' + (at + 1) + ' of ' + shots.length +
      ': after ' + esc(labelOf(s.box) || s.step) + (s.drawn ? '' : ' (drawn now, a few seconds)') +
      '</span><button type="button" class="btn btn-ghost" data-act="next"' + (at < shots.length - 1 ? '' : ' disabled') +
      '>\u2192</button>';
    const src = '/?run=' + encodeURIComponent(run.name) + '&state=' + encodeURIComponent(s.label);
    const frame = $('au-state-frame');
    if (frame.getAttribute('src') !== src) frame.setAttribute('src', src);
  }

  function pickStep(label, scroll) {
    step = label;
    const s = ((run && run.snapshots) || []).find(x => x.label === label);
    if (s) s.drawn = true;
    paint();
    if (scroll) $('au-state').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  const statePanel = $('au-state');
  if (statePanel) statePanel.addEventListener('click', e => {
    const b = e.target.closest('button[data-act]');
    const shots = (run && run.snapshots) || [];
    const at = shots.findIndex(s => s.label === step);
    if (!b || at < 0) return;
    const next = b.dataset.act === 'prev' ? at - 1 : at + 1;
    if (shots[next]) pickStep(shots[next].label);
  });

  function valuesIn(el) {
    const out = {};
    el.querySelectorAll('[data-field]').forEach(i => {
      if (i.type === 'checkbox') { if (i.checked) out[i.dataset.field] = 'true'; }
      else if (i.value !== '') out[i.dataset.field] = i.value;
    });
    return out;
  }

  const runBox = $('au-run');
  if (runBox) {
    runBox.addEventListener('click', e => {
      const b = e.target.closest('button[data-act]');
      if (!b) return;
      const act = b.dataset.act;
      if (act === 'new') {
        post({ action: 'new', run: ($('au-run-new').value || '').trim(),
               namespace: ($('au-run-ns').value || '').trim(), rules: $('au-run-rules').value }, 'Starting …');
        return;
      }
      if (!run) return;
      if (act === 'record') {
        // A recording runs for a long time and replaces the run: ask first.
        const exists = !!(run.recorded && run.recorded.exists);
        const ask = 'Recording the audit takes about ' + ((run.recorded || {}).minutes || '?') + ' minutes.' +
          (exists ? ' It replaces the current run. The current run stays until the new recording is done, ' +
                    'so if the recording stops, nothing is lost.' : '') +
          '\n\nStart the recording?';
        if (!window.confirm(ask)) return;
        post({ action: 'record', run: run.name }, 'Starting the recorded audit \u2026');
        return;
      }
      if (act === 'step') { pickStep(b.dataset.label, true); return; }
      const card = b.closest('[data-task]');
      if (act === 'do') post({ action: 'do', run: run.name, task: card.dataset.task, values: valuesIn(card) });
      if (act === 'close') post({ action: 'close', run: run.name, task: card.dataset.task });
      if (act === 'choose') post({ action: 'choose', run: run.name, task: card.dataset.task, arrow: b.dataset.arrow });
      if (act === 'enter') {
        const entry = b.closest('[data-entry]');
        const missing = Array.from(entry.querySelectorAll('.au-required [data-field]')).filter(i => !i.value.trim());
        if (missing.length) {
          missing.forEach(i => i.classList.add('au-unfilled'));
          missing[0].focus();
          return;
        }
        const values = valuesIn(entry);
        if (uploads.length) values.upload = uploads.map(u => u.name).join('\n');
        const files = uploads;
        uploads = [];
        post({ action: 'enter', run: run.name, what: entry.dataset.entry, values, files }, 'Entering …');
      }
    });
    runBox.addEventListener('change', e => {
      const picker = e.target.closest('input[type="file"][data-upload]');
      if (picker) {
        // Each file picked adds its name to the labels, and its contents to
        // what Enter sends.
        const entry = picker.closest('[data-entry]');
        const read = file => new Promise((done, fail) => {
          const r = new FileReader();
          r.onload = () => done({ name: file.name, data: r.result });
          r.onerror = () => fail(r.error);
          r.readAsDataURL(file);
        });
        Promise.all(Array.from(picker.files || []).map(read)).then(list => {
          uploads = list;
          const labels = entry.querySelector('textarea[data-field]');
          if (!labels) return;
          labels.value = labelsOf(labels.value + '\n' + list.map(u => u.name).join('\n')).join('\n');
          labels.dispatchEvent(new Event('input', { bubbles: true }));
        }).catch(() => { runNote = 'A file could not be read.'; renderRun(); });
        return;
      }
      const s = e.target.closest('select[data-act]');
      if (!s) return;
      if (s.dataset.act === 'pick') loadRun(s.value);
      if (s.dataset.act === 'kind') { runBox.dataset.kind = s.value; renderRun(); }
    });
    // A <details> toggle does not bubble: it is caught on the way down.
    runBox.addEventListener('toggle', e => {
      if (e.target.classList && e.target.classList.contains('au-timing')) timingOpen = e.target.open;
    }, true);
    runBox.addEventListener('input', e => {
      e.target.classList.remove('au-unfilled');
      // The new run's namespace follows the name typed, until it is typed itself.
      if (e.target.id === 'au-run-new') { $('au-run-ns').placeholder = namespaceFor(e.target.value.trim()); return; }
      // A data entry's identifiers follow its labels.
      const entry = e.target.closest('[data-entry]');
      const ident = entry && entry.querySelector('[data-ident="' + e.target.dataset.field + '"]');
      if (!ident || !run) return;
      const form = (run.entry_forms || []).find(f => f.what === entry.dataset.entry);
      const meta = form && form.fields.find(f => f.auto && f.from === e.target.dataset.field);
      if (!meta) return;
      const made = identifiersFor(meta, e.target.value);
      ident.value = made.join('\n');
      ident.rows = Math.max(2, made.length);
    });
  }

  canvas.replaceChildren(draw(DIAGRAM));
  fetchRecord();

  window.AuditView = { diagram: DIAGRAM, reload: fetchRecord, get record() { return record; }, get run() { return run; } };
})();
