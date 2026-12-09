// Make a derived file of OntoGSN in the browser.
//
// The repository stores the complete files only. A pruned file, a skeletal file, the file of
// one section and a shapes file in RDF/XML or JSON-LD are made on request. The rules are in
// development/dev_tools/variants.py. This module runs that Python file in Pyodide, so the
// browser and the repository use the same code.
//
// The module has two parts. createGenerator() needs no page: the test
// development/dev_tools/browser_check.mjs runs it under Node. wire() connects it to the table
// of the front page.

// The versions of the two parts that are no file of the repository. browser_check.py makes
// sure that the wheel is the version of development/dev_tools/constraints.txt.
export const PYODIDE_VERSION = "314.0.8";
export const RDFLIB_WHEEL = "rdflib-7.6.0-py3-none-any.whl";
const PYODIDE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;

// The Python files that make a file, as paths in the repository. sections.py reads the
// design file development/design/ontogsn-design-sections.ttl, which states the section of each
// term, rule and shape. That file is one of the sources of variants.py, as og_needs() gives
// them.
export const MODULES = [
  "development/dev_tools/build.py",
  "development/dev_tools/sections.py",
  "development/dev_tools/variants.py",
];

export const TYPES = {
  ttl: "text/turtle",
  rdf: "application/rdf+xml",
  jsonld: "application/ld+json",
};

const GLUE = `
import sys
sys.path.insert(0, "/og")
import variants

def og_needs(row, scope):
    return [[key, variants.SOURCES[key]] for key in variants.needs(row, scope)]

def og_make(texts, row, scope, section, extension):
    section = section or None
    return [variants.name(row, scope, section, extension),
            variants.make(texts.to_py(), row, scope, section, extension)]

def og_cells():
    return [[row, scope, section or "", extension, variants.name(row, scope, section, extension)]
            for row, scope, section, extension in variants.cells()]
`;

// py: a Pyodide instance in which rdflib imports.
// readText(path): the text of a file of the repository, as a promise.
// -> { make(row, scope, section, format) -> { name, text }, cells() }
export async function createGenerator({ py, readText }) {
  py.FS.mkdirTree("/og");
  for (const path of MODULES) {
    py.FS.writeFile("/og/" + path.slice(path.lastIndexOf("/") + 1), await readText(path));
  }
  py.runPython(GLUE);
  const needs = py.globals.get("og_needs");
  const makeFile = py.globals.get("og_make");
  const listCells = py.globals.get("og_cells");
  const sources = new Map();

  // each source is read one time
  function source(path) {
    if (!sources.has(path)) sources.set(path, readText(path));
    return sources.get(path);
  }

  return {
    async make(row, scope, section, format) {
      const texts = {};
      for (const [key, path] of needs(row, scope).toJs()) texts[key] = await source(path);
      const [name, text] = makeFile(texts, row, scope, section || "", format).toJs();
      return { name, text };
    },
    cells() {
      return listCells().toJs();
    },
  };
}

// ---------------------------------------------------------------------------- the page

// The table states where the parts come from:
//   data-og-source   the folder of the repository, for the Python files and the sources
//   data-og-wheels   the folder of this website that holds the wheel of rdflib
// Pyodide comes from jsDelivr, at the first click only.
// A cell that is made on request is a button with data-og-row, data-og-scope,
// data-og-section and data-og-format.
function wire(table) {
  const { ogSource, ogWheels } = table.dataset;
  const status = document.querySelector("[data-og-status]");
  let generator;

  function say(text, failed) {
    if (!status) return;
    status.hidden = false;
    status.textContent = text;
    status.classList.toggle("is-failed", Boolean(failed));
  }

  async function readText(path) {
    const response = await fetch(ogSource + path);
    if (!response.ok) throw new Error(`${path} answered ${response.status}`);
    return response.text();
  }

  async function start() {
    say("Loading the generator. This takes some seconds the first time, and it transfers about 7 MB.");
    const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
    const py = await loadPyodide({ indexURL: PYODIDE });
    // pyparsing is a package of Pyodide, and rdflib needs nothing more
    await py.loadPackage(["pyparsing", new URL(ogWheels + RDFLIB_WHEEL, location.href).href]);
    return createGenerator({ py, readText });
  }

  function save(name, text, format) {
    const url = URL.createObjectURL(new Blob([text], { type: TYPES[format] }));
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  table.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-og-row]");
    if (!button || button.getAttribute("aria-busy") === "true") return;
    const { ogRow, ogScope, ogSection, ogFormat } = button.dataset;
    button.setAttribute("aria-busy", "true");
    button.classList.remove("is-failed");
    try {
      generator ??= start();
      const made = await generator;
      say(`Making the file: ${button.getAttribute("aria-label")}.`);
      // let the browser show the message before the work starts
      await new Promise((resolve) => setTimeout(resolve, 20));
      const { name, text } = await made.make(ogRow, ogScope, ogSection, ogFormat);
      save(name, text, ogFormat);
      say(`${name} is in your downloads.`);
    } catch (error) {
      // a start that failed runs again at the next click
      if (await generator.then(() => false, () => true)) generator = undefined;
      button.classList.add("is-failed");
      say(`The file was not made: ${error.message}. The complete files are stored files, and their links work without the generator.`, true);
      console.error(error);
    } finally {
      button.removeAttribute("aria-busy");
    }
  });
}

if (typeof document !== "undefined") {
  const table = document.querySelector("table[data-og-source]");
  if (table) wire(table);
}
