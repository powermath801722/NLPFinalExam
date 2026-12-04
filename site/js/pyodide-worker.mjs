// EDUINTEL "Analyze Your Own Research": module Web Worker (ADR-0002 protocol).
//
//   page -> worker : {type: "analyze", id, text}
//   worker -> page : {type: "status", stage: "loading-pyodide" | "loading-nltk" |
//                                             "loading-data" | "ready" | "analyzing"}
//                    {type: "result", id, result}   result = schemas/live_result.schema.json
//                                                   (+ sibling keys `computed`, `env` on the message)
//                    {type: "error", id | null, message}
//
// Pyodide 314.0.8 (CPython 3.14, nltk 3.9.4) is loaded from the version-pinned jsDelivr URL.
// The pasted text is only ever handed to Python in this worker: there is no fetch, XHR,
// beacon or WebSocket that carries it. The only requests made here are GETs for static
// files (Pyodide + wheels from jsDelivr; /nltk_data/*.zip and /py/*.py from this site).

const PYODIDE_VERSION = "314.0.8";
const INDEX_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
const INIT_TIMEOUT_MS = 60_000;
const ANALYZE_TIMEOUT_MS = 15_000;
const MAX_CHARS = 20_000;

// Zips are mounted as zips, keeping the layout of nlp/nltk_data (see scripts/dev/stage_browser_assets.py).
// nltk_core looks resources up by explicit zip name, e.g. tokenizers/punkt_tab.zip/punkt_tab/english/.
const NLTK_DATA_ROOT = "/nltk_data";
const DATA_FILES = [
  "tokenizers/punkt_tab.zip",
  "corpora/stopwords.zip",
  "sentiment/vader_lexicon.zip",
];
const PY_HOME = "/home/pyodide";

const post = (msg) => self.postMessage(msg);
const status = (stage) => post({ type: "status", stage });

function withTimeout(promise, ms, what) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`${what} timed out after ${ms / 1000} s`)), ms);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

async function fetchChecked(url, kind) {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`${url}: HTTP ${resp.status}`);
  return kind === "text" ? resp.text() : resp.arrayBuffer();
}

let analyzeFn = null;

async function init() {
  status("loading-pyodide");
  const { loadPyodide } = await import(`${INDEX_URL}pyodide.mjs`);
  const py = await loadPyodide({ indexURL: INDEX_URL });

  status("loading-nltk");
  await py.loadPackage(["nltk"]); // pulls in `regex`

  status("loading-data");
  const [core, wrapper, ...zips] = await Promise.all([
    fetchChecked("/py/nltk_core.py", "text"),
    fetchChecked("/py/live_nltk.py", "text"),
    ...DATA_FILES.map((rel) => fetchChecked(`/nltk_data/${rel}`, "buffer")),
  ]);
  DATA_FILES.forEach((rel, i) => {
    const dst = `${NLTK_DATA_ROOT}/${rel}`;
    py.FS.mkdirTree(dst.slice(0, dst.lastIndexOf("/")));
    py.FS.writeFile(dst, new Uint8Array(zips[i])); // kept as a zip
  });
  py.FS.mkdirTree(PY_HOME);
  py.FS.writeFile(`${PY_HOME}/nltk_core.py`, core);
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide') if '/home/pyodide' not in sys.path else None");
  await py.runPythonAsync(wrapper); // defines analyze(text) -> JSON string
  analyzeFn = py.globals.get("analyze");
  analyzeFn("Warm-up sentence. It confirms that the data zips are readable.");
}

const ready = withTimeout(init(), INIT_TIMEOUT_MS, "Loading the analyser");
ready.then(
  () => status("ready"),
  (e) => post({ type: "error", id: null, message: `Could not start the analyser: ${e?.message ?? e}` }),
);

self.onmessage = async ({ data }) => {
  if (!data || data.type !== "analyze") return;
  const id = data.id ?? null;
  try {
    const text = data.text;
    if (typeof text !== "string" || !text.trim()) throw new Error("Please enter some text to analyse.");
    if (text.length > MAX_CHARS) {
      throw new Error(`Text is ${text.length.toLocaleString("en-US")} characters; the limit is ${MAX_CHARS.toLocaleString("en-US")}. Please paste a shorter excerpt.`);
    }
    await ready;
    status("analyzing");
    // The Python call is synchronous: this timeout stops waiting but cannot interrupt it.
    // analyzer-client.js terminates and restarts the worker if the page-side timeout fires.
    const json = await withTimeout(Promise.resolve().then(() => analyzeFn(text)), ANALYZE_TIMEOUT_MS, "Analysis");
    const { result, computed, env } = JSON.parse(json);
    post({ type: "result", id, result, computed, env });
    status("ready");
  } catch (e) {
    post({ type: "error", id, message: String(e?.message ?? e) });
  }
};
