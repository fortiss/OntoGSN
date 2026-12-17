import { fetchText } from "@core/fetch.js";
import { isUpdateQuery, bindingsToRows } from "@rdf/sparql.js";

/**
 * @typedef {Object} QueryResult
 * @property {"update"|"rows"} kind
 * @property {string} source
 * @property {string} queryText
 * @property {number} elapsedMs
 * @property {Array<Object>} [rows]
 */

/**
 * Create a small SPARQL service around an existing Oxigraph Store.
 * No DOM, no panes, no graph.
 * `onUpdate(result)` runs after each update query, so the caller can tell others.
 */
export function createQueryService(store, {
  onUpdate = null,
} = {}) {
  if (!store) throw new Error("createQueryService(store): store is required");

  const now = () => (globalThis.performance?.now?.() ?? Date.now());

  async function runText(queryText, { source = "inline" } = {}) {

    const t0 = now();

    if (isUpdateQuery(queryText)) {
      // Oxigraph update is sync today, but keep `await` for safety/future.
      await store.update(queryText);
      const result = /** @type {QueryResult} */ ({
        kind: "update",
        source,
        queryText,
        elapsedMs: now() - t0,
      });
      onUpdate?.(result);
      return result;
    }

    const iter = store.query(queryText);
    const rows = bindingsToRows(iter);

    return /** @type {QueryResult} */ ({
      kind: "rows",
      source,
      queryText,
      rows,
      elapsedMs: now() - t0,
    });
  }

  async function runPath(path) {
    const queryText = await fetchText(path);
    return runText(queryText, { source: path });
  }

  return { runText, runPath };
}