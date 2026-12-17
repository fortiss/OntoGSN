import { initStore, reloadStore } from "@rdf/store.js";
import { createQueryService } from "@rdf/query_service.js";
import { isUpdateQuery } from "@rdf/sparql.js";
import { MIME_TTL } from "@rdf/config.js";
import { bus } from "@core/events.js";

// The one way for a pane to reach the store. PaneManager gives this object to each
// pane as the parameter `queries` of mount(), resume() and suspend().
class QueriesApp {
  constructor() {
    this._store = null;
    this._qs = null;
    this._initPromise = null;
  }

  async init() {
    if (this._initPromise) return this._initPromise;
    this._initPromise = (async () => {
      this._store = await initStore();
      this._qs = createQueryService(this._store, {
        // One place tells the panes that the data changed.
        onUpdate: ({ source }) => bus.emit("store:changed", { source }),
      });
    })();
    return this._initPromise;
  }

  // Run a query file. A read query gives rows of display strings, and an update gives kind "update".
  async runPath(queryPath) {
    await this.init();
    return this._qs.runPath(queryPath);
  }

  // Run query text. The result is the same as for runPath().
  async runText(queryText, { source = "inline" } = {}) {
    await this.init();
    return this._qs.runText(queryText, { source });
  }

  // Run the text of an update, or a list of such texts.
  // The panes hear store:changed one time for each call, also for a list.
  async update(updateText, { source = "inline" } = {}) {
    await this.init();

    const texts = Array.isArray(updateText) ? updateText : [updateText];
    for (const text of texts) {
      if (!isUpdateQuery(text)) throw new Error("update(): the text is not a SPARQL update");
    }

    let changed = false;
    try {
      for (const text of texts) {
        this._store.update(text);
        changed = true;
      }
    } finally {
      if (changed) bus.emit("store:changed", { source });
    }

    return { kind: "update", source };
  }

  // Load Turtle text into the store. The panes hear store:changed one time.
  async load(turtleText, { base = null, source = "inline" } = {}) {
    await this.init();

    this._store.load(String(turtleText ?? ""), { format: MIME_TTL, base_iri: base || undefined });
    bus.emit("store:changed", { source });

    return { kind: "update", source };
  }

  // Load the datasets again from their files. Each change of the session goes away, for
  // example the result of a rule or of an editor action. The panes hear store:changed one time.
  async reset({ source = "reset" } = {}) {
    await this.init();

    await reloadStore(this._store);
    bus.emit("store:changed", { source });

    return { kind: "update", source };
  }

  // Run a read query and keep the RDF terms. Each cell of a row is { value, term }.
  async selectBindings(queryText) {
    await this.init();

    const q = String(queryText || "").trim();
    const res = this._store.query(q);

    const rows = [];
    for (const binding of res) {
      const row = {};
      for (const [name, term] of binding) {
        row[name] = { value: term.value, term };
      }
      rows.push(row);
    }
    return rows;
  }
}

export default new QueriesApp();
