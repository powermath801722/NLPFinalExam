// Data access: fetch + cache + envelope check + rowsToObjects + friendly errors (docs/architecture.md section 5.1).
//
// Dev-only flag: open the site with ?fixtures=1 to read tests/browser/fixtures/data/ through the dev server
// (tests/browser/serve.mjs maps /__fixtures__/data/ there). The flag is ignored for nothing else: it only changes
// the base path of read-only JSON GETs. Production builds read /data/.

const QS = new URLSearchParams(location.search);
export const USE_FIXTURES = QS.get("fixtures") === "1";
export const DATA_BASE = USE_FIXTURES ? "/__fixtures__/data/" : "/data/";
export const SUPPORTED_MAJOR = 1;

export class DataError extends Error {
  constructor(message, { kind = "network", url = "", status = 0 } = {}) {
    super(message);
    this.name = "DataError";
    this.kind = kind; // network | http | parse | schema | stale | missing
    this.url = url;
    this.status = status;
  }
}

const cache = new Map();

/** Expected `schema` value for a data path ("records/shard-000" -> eduintel/records_shard). */
const schemaFor = (name) => `eduintel/${name.startsWith("records/") ? "records_shard" : name}`;

/**
 * Fetch /data/<name>.json once per page session. Checks the ADR-0001 envelope and the supported major version.
 * Failures are not cached, so "Try again" works. Resolves to the full envelope.
 */
export function loadJSON(name) {
  if (cache.has(name)) return cache.get(name);
  const p = fetchEnvelope(name).catch((e) => { cache.delete(name); throw e; });
  cache.set(name, p);
  return p;
}

async function fetchEnvelope(name) {
  const url = `${DATA_BASE}${name}.json`;
  let resp;
  try {
    resp = await fetch(url, { headers: { Accept: "application/json" } });
  } catch (e) {
    throw new DataError("The data could not be loaded. Check your connection and try again.", { kind: "network", url });
  }
  if (!resp.ok) {
    if (resp.status === 404 && name.startsWith("records/")) {
      throw new DataError("EDUINTEL was updated while this tab was open. Please reload the page.", { kind: "stale", url, status: 404 });
    }
    if (resp.status === 404) {
      throw new DataError(`The data file "${name}.json" is not available in this build (HTTP 404).`, { kind: "missing", url, status: 404 });
    }
    throw new DataError(`The server answered HTTP ${resp.status} for "${name}.json".`, { kind: "http", url, status: resp.status });
  }
  let env;
  try { env = await resp.json(); } catch { throw new DataError(`"${name}.json" is not valid JSON.`, { kind: "parse", url }); }
  if (env?.schema !== schemaFor(name)) {
    throw new DataError(`"${name}.json" has an unexpected schema (${env?.schema ?? "none"}). Reload the page; if it persists the deploy is inconsistent.`, { kind: "schema", url });
  }
  const major = Number(String(env.schema_version).split(".")[0]);
  if (major !== SUPPORTED_MAJOR) {
    throw new DataError(`"${name}.json" uses schema version ${env.schema_version}, which this page does not support. Please reload.`, { kind: "schema", url });
  }
  return env;
}

/** Data payload only. */
export async function loadData(name) { return (await loadJSON(name)).data; }
/** Load several files in parallel; resolves to an object keyed by name (payloads in `.data`, envelopes in `.env`). */
export async function loadMany(...names) {
  const envs = await Promise.all(names.map(loadJSON));
  const out = { env: {} };
  names.forEach((n, i) => { out[n] = envs[i].data; out.env[n] = envs[i]; });
  return out;
}

/** Convert tuple rows to objects using the file's column list (ADR-0006). */
export function rowsToObjects(columns, rows) {
  return rows.map((row) => {
    const o = {};
    for (let i = 0; i < columns.length; i++) o[columns[i]] = row[i];
    return o;
  });
}

// ---- records index -----------------------------------------------------------------------------------------------

/** Records index as objects, plus lookup maps. Cached. */
export async function loadIndex() {
  const env = await loadJSON("records_index");
  if (!env._prepared) {
    const d = env.data;
    d.items = rowsToObjects(d.columns, d.records).map((r) => ({
      ...r,
      venue: r.venue_index == null ? null : d.venues[r.venue_index] ?? null,
      categories: (r.categories ?? []).map(([id, confidence]) => ({ id, confidence })),
    }));
    d.byId = new Map(d.items.map((r) => [r.record_id, r]));
    env._prepared = true;
  }
  return env.data;
}

const shardName = (n) => `records/shard-${String(n).padStart(3, "0")}`;

/** One shard with row tables converted to objects. Cached. */
export async function loadShard(n) {
  const env = await loadJSON(shardName(n));
  if (!env._prepared) {
    const d = env.data;
    for (const rec of d.records) {
      rec.sentences = rowsToObjects(d.columns.sentences, rec.sentences);
      rec.cues = rowsToObjects(d.columns.cues, rec.cues);
      rec.entities = rowsToObjects(d.columns.entities, rec.entities);
    }
    env._prepared = true;
  }
  return env.data;
}

/** Index row + shard record for the record view. Returns null when the id is unknown. */
export async function loadRecord(id) {
  const index = await loadIndex();
  const row = index.byId.get(id);
  if (!row) return null;
  const shard = await loadShard(row.shard);
  const detail = shard.records.find((r) => r.record_id === id);
  if (!detail) throw new DataError("This record is listed in the index but missing from its data shard. Please reload.", { kind: "stale" });
  return { row, detail, captions: shard.captions, snapshot: (await loadJSON("records_index")).provenance.snapshot_date };
}

// ---- provenance -> method label (CLAUDE.md section 6) --------------------------------------------------------------

const METHOD_ORDER = ["NLTK", "spaCy", "rule-based classifier", "scikit-learn", "benchmark scoring", "source metadata", "curated specification"];
/** "NLTK + spaCy + rule-based classifier" from provenance.generated_by. */
export function methodLabel(...envs) {
  const set = new Set(envs.flatMap((e) => e?.provenance?.generated_by ?? []));
  const parts = METHOD_ORDER.filter((m) => set.has(m));
  return parts.length ? parts.join(" + ") : "see provenance";
}
