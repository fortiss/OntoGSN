// Make each file of variants.py in Pyodide under Node, with the module that the front page
// uses, and print the SHA-256 of each one. browser_check.py starts this script and compares
// the result with the files that Python makes.
//
//   node development/dev_tools/browser_check.mjs <root of the repository>
//
// The last line of the output is one JSON object: the name of a file -> its SHA-256.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const repo = process.argv[2];
if (!repo) {
  console.error("usage: node browser_check.mjs <root of the repository>");
  process.exit(2);
}

const page = await import(pathToFileURL(path.join(repo, "docs/assets/js/og-generate.js")).href);
const { loadPyodide } = await import("pyodide");
const py = await loadPyodide();
if (py.version !== page.PYODIDE_VERSION) {
  console.error(`the installed Pyodide is ${py.version}, and og-generate.js names ` +
                `${page.PYODIDE_VERSION}: npm install pyodide@${page.PYODIDE_VERSION}`);
  process.exit(2);
}

// as the page does: pyparsing from the Pyodide distribution, rdflib from the wheel of the website
await py.loadPackage("pyparsing", { messageCallback: () => {} });
const wheel = fs.readFileSync(path.join(repo, "docs/assets/py", page.RDFLIB_WHEEL));
py.unpackArchive(new Uint8Array(wheel), "wheel");

const generator = await page.createGenerator({
  py,
  readText: async (file) => fs.readFileSync(path.join(repo, file), "utf8"),
});

const hashes = {};
for (const [row, scope, section, format, name] of generator.cells()) {
  const made = await generator.make(row, scope, section, format);
  if (made.name !== name) throw new Error(`asked for ${name}, and got ${made.name}`);
  hashes[name] = crypto.createHash("sha256").update(made.text, "utf8").digest("hex");
}
console.log(JSON.stringify(hashes));
