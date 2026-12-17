const RX_COMMENT = /^#[^\r\n]*/;
const RX_PREFIX  = /^PREFIX\s+[^\s:<]*:\s*<[^>]*>/i;
const RX_BASE    = /^BASE\s*<[^>]*>/i;

// The first word after the comments and the PREFIX and BASE declarations.
// A declaration and the operation can be on one line.
function getFirstKeyword(queryText) {
  let rest = String(queryText ?? "");

  for (;;) {
    rest = rest.trimStart();
    const skip = RX_COMMENT.exec(rest) ?? RX_PREFIX.exec(rest) ?? RX_BASE.exec(rest);
    if (!skip) break;
    rest = rest.slice(skip[0].length);
  }

  return (/^[A-Za-z]+/.exec(rest)?.[0] ?? "").toUpperCase();
}

// The words that start a SPARQL update operation.
const UPDATE_KEYWORDS = new Set([
  "INSERT", "DELETE", "WITH", "LOAD", "CREATE", "DROP", "CLEAR", "COPY", "MOVE", "ADD",
]);

export function isUpdateQuery(queryText) {
  return UPDATE_KEYWORDS.has(getFirstKeyword(queryText));
}

// --- Terms and binding values for display ---------------------------------

// The text of a term. The parameter is a term of the store, or a cell { value, term }
// that selectBindings() of the query facade returns.
export function termToDisplay(cell) {
  if (cell == null) return "";

  const t = cell?.term ?? cell;

  if (!t || typeof t !== "object" || !("termType" in t)) {
    return String(cell?.value ?? cell);
  }

  switch (t.termType) {
    case "NamedNode": return t.value;
    case "BlankNode": return "_:" + t.value;
    case "Literal": {
      const dt = t.datatype?.value;
      const lg = t.language;
      if (lg) return `"${t.value}"@${lg}`;
      if (dt && dt !== "http://www.w3.org/2001/XMLSchema#string") return `"${t.value}"^^${dt}`;
      return t.value;
    }
    default:
      return t.value ?? String(cell?.value ?? cell);
  }
}

export function bindingsToRows(iter) {
  const rows = [];
  for (const b of iter) {
    const obj = {};
    for (const [k, v] of b) obj[k] = termToDisplay(v);
    rows.push(obj);
  }
  return rows;
}

// The fragment of an IRI, or its last path segment.
export function shortenIri(iriOrLabel) {
  try {
    const u = new URL(String(iriOrLabel));
    if (u.hash && u.hash.length > 1) return u.hash.slice(1);
    const parts = u.pathname.split("/").filter(Boolean);
    return parts[parts.length - 1] || String(iriOrLabel);
  } catch {
    return String(iriOrLabel ?? "").replace(/^.*[#/]/, "");
  }
}

// The text of a literal that termToDisplay() wrote as "Text"@en or "Text"^^datatype.
export function cleanRdfLiteral(x) {
  const s = String(x ?? "").trim();
  const m = s.match(/^"([\s\S]*)"(?:@[\w-]+|\^\^.+)?$/);
  return m ? m[1] : s;
}

// The value of one variable in a row of selectBindings().
export function pickBindingValue(row, name, fallback = "") {
  const cell = row?.[name];
  return cell?.value ?? fallback;
}

// true or false for the text of a boolean literal, and null for another text.
export function asBool(v) {
  if (v == null) return null;
  const s = String(v).trim().toLowerCase();
  if (s === "true") return true;
  if (s === "false") return false;
  return null;
}

// "true" or "false" for the text of a boolean literal, and the text itself otherwise.
export function asBoolText(v) {
  if (v == null) return "";
  const s = String(v).trim().toLowerCase();
  if (s === "true" || s === "false") return s;
  return String(v);
}

// --- Terms in query text ---------------------------------------------------

function iriText(value) {
  const s = String(value ?? "").trim();
  if (!s) throw new Error("A query parameter needs an IRI, and the value is empty.");
  if (/[<>"{}|^`\\\s]/.test(s)) throw new Error(`Not a valid IRI for a query: ${s}`);
  return `<${s}>`;
}

// The text between the quotes of a "short" literal, in Turtle and in SPARQL.
export function turtleEscapeLiteral(str) {
  return String(str)
    .replace(/(["\\])/g, "\\$1")
    .replace(/\r/g, "\\r")
    .replace(/\n/g, "\\n")
    .replace(/\t/g, "\\t");
}

// For a """long""" literal. A line break can stay, but a backslash and a quote cannot:
// a backslash starts an escape, and a quote at the end runs into the closing quotes.
export function turtleEscapeMultilineLiteral(str) {
  return String(str).replace(/(["\\])/g, "\\$1");
}

function literalText(value) {
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return `"${turtleEscapeLiteral(value ?? "")}"`;
}

// --- Query templates -------------------------------------------------------

// A query template names a parameter as {{NAME}}. The caller gives each value with its
// kind, and the kind decides the escape:
//   asIri(v)       <v>. An empty value or a character that an IRI cannot hold is an error.
//   asIris(list)   the IRIs with a space between them, for a VALUES block.
//   asLiteral(v)   "v" with escapes. A boolean gives true or false, a number its digits.
export const asIri = (value) => ({ kind: "iri", value });
export const asIris = (values) => ({ kind: "iris", value: values });
export const asLiteral = (value) => ({ kind: "literal", value });

function termText(param, name) {
  switch (param?.kind) {
    case "iri": return iriText(param.value);
    case "iris": return Array.from(param.value ?? [], iriText).join(" ");
    case "literal": return literalText(param.value);
    default:
      throw new Error(`fillTemplate: the value of ${name} needs asIri(), asIris() or asLiteral()`);
  }
}

// Replace each {{NAME}} of the template. A parameter with no value is an error.
// A value that the template does not name has no effect.
export function fillTemplate(template, params = {}) {
  return String(template ?? "").replace(/\{\{(\w+)\}\}/g, (whole, name) => {
    if (!(name in params)) throw new Error(`fillTemplate: no value for the parameter ${name}`);
    return termText(params[name], name);
  });
}
