import { fetchText } from "@core/fetch.js";

const BOX_ON_QUERY      = "@data/queries/update_box_on.sparql";
const BOX_OFF_QUERY     = "@data/queries/update_box_off.sparql";
const LUGGAGE_ON_QUERY  = "@data/queries/update_luggage_on.sparql";
const LUGGAGE_OFF_QUERY = "@data/queries/update_luggage_off.sparql";

let overloadedQueryTextPromise = null;
let carLoadWeightQueryTextPromise = null;
let overloadStateQueryTextPromise = null;

export async function setLoadActive(queries, name, active) {
  let path = null;
  if (name === "Box") {
    path = active ? BOX_ON_QUERY : BOX_OFF_QUERY;
  } else if (name === "Luggage") {
    path = active ? LUGGAGE_ON_QUERY : LUGGAGE_OFF_QUERY;
  }
  if (!path) return;

  // The query facade emits store:changed after the update.
  await queries.runPath(path);
}

export function ensureModelQueriesCached() {
  if (!overloadedQueryTextPromise) {
    overloadedQueryTextPromise = fetchText("@data/queries/propagate_overloadedCar.sparql");
  }
  if (!carLoadWeightQueryTextPromise) {
    carLoadWeightQueryTextPromise = fetchText("@data/queries/read_carLoadWeight.sparql");
  }
  // The state query of the overload rule, the same file that graph.html names.
  if (!overloadStateQueryTextPromise) {
    overloadStateQueryTextPromise = fetchText("@data/queries/read_challenge_overloadedCar.sparql");
  }
}

export function getOverloadedQueryTextPromise() {
  ensureModelQueriesCached();
  return overloadedQueryTextPromise;
}

export function getCarLoadWeightQueryTextPromise() {
  ensureModelQueriesCached();
  return carLoadWeightQueryTextPromise;
}

export function getOverloadStateQueryTextPromise() {
  ensureModelQueriesCached();
  return overloadStateQueryTextPromise;
}