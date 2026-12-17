import init, { Store } from "oxigraph";
import { MIME_TTL, DATASETS } from "@rdf/config.js";
import { fetchText } from "@core/fetch.js";

let _initPromise = null;

async function fetchTTL(pathOrUrl) {
  const txt = await fetchText(pathOrUrl);

  const first = txt.split(/\r?\n/).find(l => l.trim().length) || "";
  if (first.startsWith("<!")) {
    throw new Error(`Got HTML instead of Turtle from ${pathOrUrl}. Check the path.`);
  }
  return txt;
}

// The Turtle text of each dataset of DATASETS, in load order.
async function fetchDatasets() {
  const items = [];
  for (const ds of DATASETS) items.push({ ds, ttl: await fetchTTL(ds.path) });
  return items;
}

function loadDatasets(store, items) {
  for (const { ds, ttl } of items) {
    try {
      store.load(ttl, { format: MIME_TTL, base_iri: ds.base || undefined });
    } catch (e) {
      const preview = ttl.slice(0, 300);
      throw new Error(
        `Parse error while loading TTL from ${ds.path}: ${e?.message || e}\n\nPreview:\n${preview}`
      );
    }
  }
}

export async function initStore() {
  if (_initPromise) return _initPromise;

  _initPromise = (async () => {
    await init();
    const store = new Store();
    loadDatasets(store, await fetchDatasets());
    return store;
  })();

  return _initPromise;
}

// Load the datasets again into the same store. Each change of the session goes away.
// The files load first, so a failed download leaves the store as it is.
export async function reloadStore(store) {
  const items = await fetchDatasets();
  store.update("CLEAR ALL");
  loadDatasets(store, items);
}
