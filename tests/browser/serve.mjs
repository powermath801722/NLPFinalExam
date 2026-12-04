// Dev/test static server: serves site/ at "/" and tests/browser/fixtures/data/ at "/__fixtures__/data/".
// Same as `python -m http.server -d site`, plus the fixtures mapping used by the ?fixtures=1 flag (site/js/data.js).
//
//   node tests/browser/serve.mjs [port]        then open http://localhost:8000/?fixtures=1
//
// Fixtures are development placeholders built from schema examples (build_fixtures.py); never real research data.
import http from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { dirname, extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SITE = join(HERE, "..", "..", "site");
const FIXTURES = join(HERE, "fixtures", "data");
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".py": "text/plain; charset=utf-8", ".zip": "application/zip", ".wasm": "application/wasm", ".txt": "text/plain" };

export function startServer(port = 0, { log = null } = {}) {
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    let path = decodeURIComponent(url.pathname);
    let root = SITE;
    if (path.startsWith("/__fixtures__/data/")) { root = FIXTURES; path = path.slice("/__fixtures__/data".length); }
    if (path.endsWith("/")) path += "index.html";
    const file = normalize(join(root, path));
    if (!file.startsWith(root) || !existsSync(file) || !statSync(file).isFile()) {
      log?.push({ url: req.url, status: 404 }); res.writeHead(404, { "content-type": "text/plain" }); res.end("not found"); return;
    }
    log?.push({ url: req.url, status: 200 });
    res.writeHead(200, { "content-type": MIME[extname(file)] ?? "application/octet-stream", "cache-control": "no-store" });
    res.end(readFileSync(file));
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve({ server, port: server.address().port })));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { port } = await startServer(Number(process.argv[2] ?? 8000));
  console.log(`EDUINTEL dev server: http://127.0.0.1:${port}/?fixtures=1  (fixtures) or http://127.0.0.1:${port}/ (site/data)`);
}
