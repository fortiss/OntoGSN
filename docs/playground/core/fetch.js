import { APP } from "@core/app.config.js";

// The functions that find a file and load it: a path, a text, a style sheet, a script.

// --- Paths ----------------------------------------------------------------

// The import map in index.html is the one place that knows where the folders are.
// Code and HTML name a file through an alias of that map: "@data/queries/read_graph.sparql".
// A path with no alias is a path from the store, and it is relative to the data folder.
// The result is an absolute URL.
export function resolvePath(path) {
  if (path instanceof URL) return path.href;

  const s = String(path ?? "").trim();
  if (!s) throw new Error("resolvePath: the path is empty");

  // Already an absolute URL (http:, https:, data:, blob:, etc.)
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(s)) return s;

  if (s.startsWith("@")) return import.meta.resolve(s);

  return import.meta.resolve("@data/" + s.replace(/^(\.?\/)+/, ""));
}

// --- Text -----------------------------------------------------------------

// The development flag of core/app.config.js sets the default for each request.
//   dev true:  each request goes to the network, so an edited file shows after a reload
//              of the page, or the next time that a pane reads it.
//   dev false: the HTTP cache of the browser answers, and a file is read one time
//              for each page load.
// A call site passes no fetch parameters.
const DEV = APP.dev === true;

const _textCache = new Map();     // key: url.href -> text

// Fetch a text file. The path goes through resolvePath().
export async function fetchText(path, { cache = DEV ? "no-store" : "default", bust = DEV } = {}) {
  const u = new URL(resolvePath(path));
  const key = u.href;

  const memoize = (!bust && cache !== "no-store");

  if (memoize && _textCache.has(key)) return _textCache.get(key);

  const reqUrl = new URL(u.href);
  if (bust) reqUrl.searchParams.set("v", String(performance.timeOrigin));

  const res = await fetch(reqUrl.href, { cache });
  if (!res.ok) throw new Error(`Fetch failed ${res.status} for ${reqUrl.href}`);

  const txt = (await res.text()).replace(/^\uFEFF/, "");
  if (memoize) _textCache.set(key, txt);
  return txt;
}

const _onceTextCache = new Map(); // key: resolved URL -> text

// Fetch a file one time for each page load, then answer from memory.
export async function fetchTextCached(path) {
  const key = resolvePath(path);
  if (_onceTextCache.has(key)) return _onceTextCache.get(key);
  const txt = await fetchText(key);
  _onceTextCache.set(key, txt);
  return txt;
}

// --- Style sheets and scripts ---------------------------------------------

const _cssLinked = new Set();     // key: url.href

// Link a style sheet one time.
export function ensureCss(href) {
  const key = resolvePath(href);

  if (_cssLinked.has(key)) return;

  // The page can have the link already, for example from index.html.
  for (const l of document.querySelectorAll('link[rel="stylesheet"]')) {
    try {
      if (new URL(l.href, document.baseURI).href === key) {
        _cssLinked.add(key);
        return;
      }
    } catch { /* ignore */ }
  }

  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = key;
  document.head.appendChild(link);

  _cssLinked.add(key);
}

const _scripts = new Map();       // key: url.href -> Promise

// Load a classic script one time. A pane calls it for a library that sets a global name,
// so that the page does not fetch the library before the pane opens.
export function ensureScript(src) {
  const key = resolvePath(src);

  if (!_scripts.has(key)) {
    _scripts.set(key, new Promise((resolve, reject) => {
      const el = document.createElement("script");
      el.src = key;
      el.onload = () => resolve();
      el.onerror = () => {
        _scripts.delete(key);
        reject(new Error(`The script did not load: ${key}`));
      };
      document.head.appendChild(el);
    }));
  }

  return _scripts.get(key);
}
