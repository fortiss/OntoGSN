// Content types
export const MIME_TTL = "text/turtle";

// Base IRIs / prefixes
const BASE_ONTO = "https://w3id.org/OntoGSN/ontology#";
const BASE_CASE = "https://w3id.org/OntoGSN/cases/ACT-FAST-robust-llm#";
const BASE_CAR  = "https://example.org/car-demo#";
const BASE_CODE = "https://example.org/python-code#";

export const BASES = {
  onto: BASE_ONTO,
  case: BASE_CASE,
  car : BASE_CAR,
  code: BASE_CODE,
};

// Paths to data files
export const PATHS = {
  // Ontologies
  onto    : "@data/ontologies/ontogsn.ttl",
  did     : "@data/ontologies/defence_in_depth.ttl",
  example : "@data/ontologies/example_ac.ttl",
  car_ac  : "@data/ontologies/car_assurance.ttl",
  car     : "@data/ontologies/car.ttl",
  doclinks: "@data/ontologies/docLinks.ttl",
  code    : "@data/ontologies/example_python_code.ttl",
  check   : "@data/ontologies/example_checklist.ttl",

  // Base queries
  q: {
    nodes          : "@data/queries/read_all_nodes.sparql",
    rels           : "@data/queries/read_all_relations.sparql",
    visualize      : "@data/queries/visualize_graph.sparql",
    propCtx        : "@data/queries/propagate_context.sparql",
    propDef        : "@data/queries/propagate_challenge.sparql",
    listModules    : "@data/queries/list_modules.sparql",
    visualizeByMod : "@data/queries/visualize_graph_by_module.sparql",

    bridge_nodeToDoc : "@data/queries/read_graphToDoc.sparql",
    bridge_docToGraph: "@data/queries/read_docToGraph.sparql",
    read_docLinkIndex: "@data/queries/read_docLinkIndex.sparql",
  },
};

// --- Runtime overrides (UI writes JSON here) -------------------------------
// A storage key has the form "ontogsn.<owner>.<key>". The page does not read the overrides
// that an earlier version stored under another key, because their paths have an older form.
export const RUNTIME_CONFIG_KEY = "ontogsn.config.overrides";

function _isPlainObject(x) {
  return !!x && typeof x === "object" && (x.constructor === Object || Object.getPrototypeOf(x) === null);
}

function _deepMergeStrings(target, src) {
  if (!_isPlainObject(target) || !_isPlainObject(src)) return;

  for (const [k, v] of Object.entries(src)) {
    if (_isPlainObject(v)) {
      if (!_isPlainObject(target[k])) target[k] = {};
      _deepMergeStrings(target[k], v);
      continue;
    }
    // We only accept strings as config leaf values (paths/iris)
    if (typeof v === "string") target[k] = v;
  }
}

function _buildDefaultDatasets() {
  return [
    { path: PATHS.onto,    base: BASES.onto },
    { path: PATHS.did,     base: BASES.onto },
    { path: PATHS.example, base: BASES.case },
    { path: PATHS.car_ac,  base: BASES.car  },
    { path: PATHS.car,     base: BASES.car  },
    { path: PATHS.doclinks, base: BASES.car },
    { path: PATHS.code,    base: BASES.code },
    { path: PATHS.check,   base: BASES.case },
  ];
}

// Convenience: ordered datasets for load loops in store.js
export const DATASETS = _buildDefaultDatasets();

export function getConfigSnapshot() {
  // Avoid structuredClone for older browsers
  const clone = (x) => JSON.parse(JSON.stringify(x));
  return {
    MIME_TTL,
    BASES: clone(BASES),
    PATHS: clone(PATHS),
    DATASETS: clone(DATASETS),
  };
}

export function loadConfigOverrides(key = RUNTIME_CONFIG_KEY) {
  try {
    if (typeof localStorage === "undefined") return null;
    const raw = localStorage.getItem(key);
    if (!raw) return null;
    const obj = JSON.parse(raw);
    return _isPlainObject(obj) ? obj : null;
  } catch {
    return null;
  }
}

export function saveConfigOverrides(overrides, key = RUNTIME_CONFIG_KEY) {
  try {
    if (typeof localStorage === "undefined") return false;
    localStorage.setItem(key, JSON.stringify(overrides ?? {}));
    return true;
  } catch {
    return false;
  }
}

export function clearConfigOverrides(key = RUNTIME_CONFIG_KEY) {
  try {
    if (typeof localStorage === "undefined") return false;
    localStorage.removeItem(key);
    return true;
  } catch {
    return false;
  }
}

export function applyConfigOverrides(overrides) {
  if (!_isPlainObject(overrides)) {
    // Even if nothing provided, ensure DATASETS reflect current PATHS/BASES
    const def = _buildDefaultDatasets();
    DATASETS.splice(0, DATASETS.length, ...def);
    return { applied: false, reason: "no-overrides" };
  }

  // Apply BASES overrides
  if (_isPlainObject(overrides.BASES)) {
    for (const k of ["onto", "case", "car", "code"]) {
      if (typeof overrides.BASES[k] === "string") BASES[k] = overrides.BASES[k];
    }
  }

  // Apply PATHS overrides
  if (_isPlainObject(overrides.PATHS)) {
    _deepMergeStrings(PATHS, overrides.PATHS);
  }

  // Apply DATASETS overrides OR rebuild defaults from (possibly changed) PATHS/BASES
  if (Array.isArray(overrides.DATASETS)) {
    const next = [];
    for (const ds of overrides.DATASETS) {
      if (!_isPlainObject(ds)) continue;
      if (typeof ds.path !== "string") continue;
      const base = (typeof ds.base === "string") ? ds.base : "";
      next.push({ path: ds.path, base });
    }
    DATASETS.splice(0, DATASETS.length, ...next);
  } else {
    const def = _buildDefaultDatasets();
    DATASETS.splice(0, DATASETS.length, ...def);
  }

  return { applied: true };
}

// Apply saved overrides immediately at module evaluation time (before store loads)
applyConfigOverrides(loadConfigOverrides());