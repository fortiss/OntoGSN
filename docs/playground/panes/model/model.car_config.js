import { fetchText } from "@core/fetch.js";
import { resolveEl } from "@core/dom.js";
import { EX } from "./model.constants.js";

// One row for each part of the car, with its shape, its pose and its style.
const CAR_PARTS_QUERY = "@data/queries/read_carParts.sparql";

let _carConfig = null;

// --- Cell helpers -----------------------------------------------------------

function str(cell) {
  return cell ? cell.value : null;
}

function num(cell) {
  if (!cell) return null;
  const n = parseFloat(cell.value);
  return Number.isFinite(n) ? n : null;
}

function int(cell) {
  const n = num(cell);
  return n == null ? null : Math.max(0, Math.trunc(n));
}

function bool(cell) {
  if (!cell) return null;
  if (cell.value === "true") return true;
  if (cell.value === "false") return false;
  return null;
}

const SHAPE_KINDS = {
  [EX + "BoxShape"]: "box",
  [EX + "CylinderShape"]: "cylinder",
  [EX + "PlaneShape"]: "plane",
};

// --- Main loader ------------------------------------------------------------

// The store holds the car, so the pane does not read car.ttl a second time.
export async function loadCarConfig(queries) {
  const rows = await queries.selectBindings(await fetchText(CAR_PARTS_QUERY));
  if (!rows.length) throw new Error("The store has no schema:Car with parts.");

  const vin = str(rows[0].vin);
  const name = str(rows[0].carName);

  const parts = [];
  const sceneParts = [];
  const seen = new Set();

  for (const row of rows) {
    const iri = str(row.part);
    if (seen.has(iri)) continue;   // a second name or a second shape type gives a second row
    seen.add(iri);

    const label = str(row.label) || iri;
    parts.push({ iri, label });

    const shape = SHAPE_KINDS[str(row.shapeType)] ?? null;

    // A box has sizeX, sizeY and sizeZ. A plane has width and height2.
    // A cylinder has radius, height, segments and axis ("x", "y" or "z").
    let width = null, height = null, depth = null;
    let radius = null, cylHeight = null, segments = null, axis = null;

    if (shape === "box") {
      width = num(row.sizeX);
      height = num(row.sizeY);
      depth = num(row.sizeZ);
    } else if (shape === "plane") {
      width = num(row.width);
      height = num(row.height2);
    } else if (shape === "cylinder") {
      radius = num(row.radius);
      cylHeight = num(row.height);
      segments = int(row.segments);
      axis = str(row.axis);
    }

    sceneParts.push({
      iri,
      label,
      shape,
      size: { width, height, depth, radius, cylHeight, segments, axis },
      position: { x: num(row.posX) ?? 0, y: num(row.posY) ?? 0, z: num(row.posZ) ?? 0 },
      rotation: { x: num(row.rotX) ?? 0, y: num(row.rotY) ?? 0, z: num(row.rotZ) ?? 0 },
      material: {
        opacity: num(row.opacity),
        transparent: bool(row.transparent),
        color: str(row.fillColor) ?? "#ffffff"
      },
      uiToggleKey: str(row.toggleKey),
      // A load that is not active is hidden at the start.
      defaultVisible: bool(row.isActive) === false ? false : null,
      // The license plate shows the vehicle identification number.
      text: str(row.textFrom) === "vin" ? vin : null
    });
  }

  return {
    vin,
    name,
    parts, // for label->iri mapping / UI display
    scene: {
      parts: sceneParts
    }
  };
}

// Load the car configuration one time for each page load.
export async function ensureCarConfig({ root = document, queries } = {}) {
  if (_carConfig) return _carConfig;

  try {
    _carConfig = await loadCarConfig(queries);
  } catch (err) {
    console.error("Failed to read the car from the store:", err);

    const msg =
      resolveEl("#status-message", { root, required: false, name: "Model view: #status-message" }) ||
      document.getElementById("status-message");

    if (msg) msg.textContent = "Could not read the car from the store. The browser console has the details.";
  }

  return _carConfig;
}
