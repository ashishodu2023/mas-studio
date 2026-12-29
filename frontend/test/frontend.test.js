import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const PUBLIC = join(ROOT, "public");

test("the page title and brand are mas-studio flow", async () => {
  const html = await readFile(join(PUBLIC, "index.html"), "utf8");
  const script = await readFile(join(PUBLIC, "app.js"), "utf8");
  const styles = await readFile(join(PUBLIC, "styles.css"), "utf8");
  assert.match(html, /<title>mas-studio flow<\/title>/);
  assert.match(html, /mas-studio-icon\.png/);
  assert.match(html, /mas-studio flow/);
  assert.match(script, /Agent Networks/);
  assert.match(script, /Available Agents/);
  assert.match(script, /CONNECT/);
  assert.match(script, /Chat needs a local model/);
  assert.match(html, /id="graph"/);
  assert.match(html, /id="logs-pane"/);
  assert.match(html, /id="info-pane"/);
  assert.match(styles, /--header: #134e4a/);
  assert.match(styles, /--paper: #f1f5f9/);
  assert.match(styles, /--accent: #0d9488/);
  assert.doesNotMatch(styles, /#2c1458|#f4eefc|#6b34c9/);
  assert.doesNotMatch(html, /Cognizant|Neuro|\bSAN\b|nsflow/);
  assert.doesNotMatch(script, /Cognizant|Neuro|\bSAN\b|nsflow/);
  assert.doesNotMatch(styles, /Cognizant|Neuro|\bSAN\b|nsflow/);
  assert.match(script, /textContent/);
  assert.doesNotMatch(script, /innerHTML/);
  assert.match(script, /Chat did not answer/);
});

let backend;
let frontend;
let uiPort;
let backendPort;

function listen(server) {
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve(server.address().port));
  });
}

before(async () => {
  backend = createServer((req, res) => {
    if (req.url === "/api/flow/status") {
      res.writeHead(200, { "content-type": "application/json" });
      res.end(JSON.stringify({
        chat_available: false,
        chat_message: "Chat needs a local model.",
        networks: ["basic/notes", "basic/calculator", "basic/documents"],
      }));
      return;
    }
    if (req.url === "/api/flow/user") {
      res.writeHead(200, { "content-type": "application/json" });
      res.end(JSON.stringify({ user_id: req.headers.user_id || "" }));
      return;
    }
    if (req.url === "/api/flow/networks") {
      res.writeHead(200, { "content-type": "application/json" });
      res.end(JSON.stringify({
        networks: [
          { id: "basic/notes", title: "notes", description: "Notes" },
          { id: "basic/calculator", title: "calculator", description: "Calculator" },
          { id: "basic/documents", title: "documents", description: "Documents" },
        ],
      }));
      return;
    }
    res.writeHead(404);
    res.end();
  });
  backendPort = await listen(backend);
  uiPort = 41730 + Math.floor(Math.random() * 200);
  frontend = spawn(process.execPath, [join(ROOT, "server.js")], {
    env: {
      ...process.env,
      MAS_STUDIO_UI_HOST: "127.0.0.1",
      MAS_STUDIO_UI_PORT: String(uiPort),
      NSFLOW_HOST: "127.0.0.1",
      NSFLOW_PORT: String(uiPort),
      MAS_STUDIO_BACKEND_URL: `http://127.0.0.1:${backendPort}`,
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  await once(frontend.stdout, "data");
});

after(() => {
  frontend?.kill();
  backend?.close();
});

test("the Node frontend serves the landing page and proxies the Python backend", async () => {
  const page = await fetch(`http://127.0.0.1:${uiPort}/`);
  const html = await page.text();
  assert.equal(page.status, 200);
  assert.match(html, /mas-studio flow/);

  const status = await fetch(`http://127.0.0.1:${uiPort}/api/flow/status`);
  const payload = await status.json();
  assert.equal(status.status, 200);
  assert.equal(payload.chat_available, false);
  assert.equal(payload.chat_message, "Chat needs a local model.");

  const networks = await fetch(`http://127.0.0.1:${uiPort}/api/flow/networks`);
  const catalog = await networks.json();
  assert.deepEqual(catalog.networks.map((item) => item.id), ["basic/notes", "basic/calculator", "basic/documents"]);

  const forwarded = await fetch(`http://127.0.0.1:${uiPort}/api/flow/user`, {
    headers: { user_id: "alice" },
  });
  const identity = await forwarded.json();
  assert.equal(identity.user_id, "alice");
});
