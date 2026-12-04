// Hash router (knowledge/frontend-engineer/hash-routing.md). Routes: "#/<path>?<query>".
// Record ids may contain ":" (ERIC:EJ123), so the id is decoded before matching ADR-0006's pattern.
import { SECTIONS } from "./labels.js";

export const RECORD_ID = "(?:W[0-9]+|ERIC:E[DJ][0-9]+)";
const RECORD_RE = new RegExp(`^/record/(${RECORD_ID})$`);

/** Parse a hash into {path, params, section|null, kind}. */
export function parseHash(hash = location.hash) {
  const raw = hash.replace(/^#/, "") || "/";
  const qi = raw.indexOf("?");
  const rawPath = qi < 0 ? raw : raw.slice(0, qi);
  const params = new URLSearchParams(qi < 0 ? "" : raw.slice(qi + 1));
  let path;
  try { path = decodeURIComponent(rawPath); } catch { path = rawPath; }
  if (path.length > 1) path = path.replace(/\/+$/, "");
  const section = SECTIONS.find((s) => s.path === path);
  if (section) return { kind: "section", path, params, section };
  const m = path.match(RECORD_RE);
  if (m) return { kind: "record", path, params, id: m[1] };
  if (path === "/privacy") return { kind: "privacy", path, params };
  return { kind: "not-found", path, params };
}

/** Build a hash href for a path and optional params object (empty values dropped). */
export function href(path, params) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params ?? {})) if (v != null && v !== "") q.set(k, v);
  const s = q.toString();
  return `#${path}${s ? `?${s}` : ""}`;
}
export const recordHref = (id) => `#/record/${encodeURIComponent(id).replace(/%3A/g, ":")}`;

/** Replace the query in place (no history entry, no hashchange). Used by the Explorer while filtering. */
export function replaceQuery(path, params) {
  history.replaceState(null, "", location.pathname + location.search + href(path, params));
}

export function startRouter(render) {
  let token = 0;
  const run = async () => {
    // Plain in-page anchors such as #main (skip link) are not routes.
    if (location.hash && !location.hash.startsWith("#/") ) return;
    const t = ++token;
    await render(parseHash(), () => t === token);
  };
  window.addEventListener("hashchange", run);
  return run;
}
