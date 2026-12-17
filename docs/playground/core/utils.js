// General helpers with no role of their own. A helper with a role is in its own file:
//   core/fetch.js       paths, text files, style sheets, scripts
//   core/dom.js         templates, elements, HTML text, files of the user
//   core/rdf/sparql.js  RDF terms, binding values, query templates

// Put a value on window when the page URL has the parameter ?debug.
export function exposeForDebug(name, value, { param = "debug" } = {}) {
  if (new URLSearchParams(location.search).has(param)) {
    window[name] = value;
  }
}

// Add a value to the Set that a Map holds for a key.
export function addToSetMap(map, key, value) {
  if (!map.has(key)) map.set(key, new Set());
  map.get(key).add(value);
}

export function uid(prefix = "") {
  const id = (globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2));
  return prefix ? `${prefix}${id}` : id;
}

// The parts of a list in a data-* attribute: "a; b, c" gives ["a", "b", "c"].
export function splitTokens(raw, re = /[;,]/) {
  return String(raw ?? "")
    .split(re)
    .map(s => s.trim())
    .filter(Boolean);
}

// Call a method if the object has it. An error of the method is a warning.
export function safeInvoke(obj, method, ...args) {
  const fn = obj?.[method];
  if (typeof fn !== "function") return;
  try {
    return fn.apply(obj, args);
  } catch (e) {
    console.warn(`[safeInvoke] ${method} failed:`, e);
  }
}
