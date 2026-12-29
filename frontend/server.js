import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL(".", import.meta.url));
const PUBLIC_DIR = join(ROOT, "public");
const HOST = process.env.NSFLOW_HOST || process.env.MAS_STUDIO_UI_HOST || "127.0.0.1";
const PORT = Number(process.env.NSFLOW_PORT || process.env.MAS_STUDIO_UI_PORT || "4173");
const BACKEND = (process.env.MAS_STUDIO_BACKEND_URL || "http://127.0.0.1:8090").replace(/\/$/, "");

const TYPES = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
};

function send(res, status, body, headers = {}) {
  res.writeHead(status, headers);
  res.end(body);
}

function safePublicPath(urlPath) {
  const decoded = decodeURIComponent(urlPath.split("?")[0]);
  const relative = decoded === "/" ? "/index.html" : decoded;
  const resolved = normalize(join(PUBLIC_DIR, relative));
  if (!resolved.startsWith(PUBLIC_DIR)) {
    return null;
  }
  return resolved;
}

async function proxy(req, res) {
  const target = `${BACKEND}${req.url}`;
  const headers = {};
  if (req.headers["content-type"]) {
    headers["content-type"] = req.headers["content-type"];
  }
  if (req.headers["user_id"]) {
    headers.user_id = req.headers["user_id"];
  }
  if (req.headers["x-mas-studio-agent-host"]) {
    headers["x-mas-studio-agent-host"] = req.headers["x-mas-studio-agent-host"];
  }
  if (req.headers["x-mas-studio-agent-port"]) {
    headers["x-mas-studio-agent-port"] = req.headers["x-mas-studio-agent-port"];
  }
  const chunks = [];
  for await (const chunk of req) {
    chunks.push(chunk);
  }
  const body = chunks.length ? Buffer.concat(chunks) : undefined;
  try {
    const upstream = await fetch(target, {
      method: req.method,
      headers,
      body: req.method === "GET" || req.method === "HEAD" ? undefined : body,
    });
    const payload = Buffer.from(await upstream.arrayBuffer());
    res.writeHead(upstream.status, {
      "content-type": upstream.headers.get("content-type") || "application/json; charset=utf-8",
    });
    res.end(payload);
  } catch {
    send(res, 502, JSON.stringify({ error: "The Python backend did not answer." }), {
      "content-type": "application/json; charset=utf-8",
    });
  }
}

function serveFile(res, filePath) {
  const type = TYPES[extname(filePath)] || "application/octet-stream";
  res.writeHead(200, { "content-type": type });
  createReadStream(filePath).pipe(res);
}

const server = createServer(async (req, res) => {
  const url = req.url || "/";
  if (url.startsWith("/api/") || url === "/healthz") {
    await proxy(req, res);
    return;
  }
  const filePath = safePublicPath(url);
  if (filePath && existsSync(filePath) && statSync(filePath).isFile()) {
    serveFile(res, filePath);
    return;
  }
  serveFile(res, join(PUBLIC_DIR, "index.html"));
});

server.listen(PORT, HOST, () => {
  process.stdout.write(`mas-studio flow listening on http://${HOST}:${PORT}/\n`);
});
