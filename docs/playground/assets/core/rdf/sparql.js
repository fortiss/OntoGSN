const RX_COMMENT = /^#[^\r\n]*/;
const RX_PREFIX  = /^PREFIX\s+[^\s:<]*:\s*<[^>]*>/i;
const RX_BASE    = /^BASE\s*<[^>]*>/i;

// The first word after the comments and the PREFIX and BASE declarations.
// A declaration and the operation can be on one line.
export function getFirstKeyword(queryText) {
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

export function termToDisplay(t) {
  if (!t) return "";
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
      return t.value ?? String(t);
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

export function shortenIri(iriOrLabel) {
  try {
    const u = new URL(iriOrLabel);
    if (u.hash && u.hash.length > 1) return u.hash.slice(1);
    const parts = u.pathname.split("/").filter(Boolean);
    return parts[parts.length - 1] || iriOrLabel;
  } catch {
    return String(iriOrLabel).replace(/^.*[#/]/, "");
  }
}
