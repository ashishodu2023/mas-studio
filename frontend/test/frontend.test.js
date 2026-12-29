import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { dirname, join } from "node:path";
import { pathToFileURL } from "node:url";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";
import { JSDOM } from "jsdom";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const PUBLIC = join(ROOT, "public");

test("the page title and brand are mas-studio flow", async () => {
  const html = await readFile(join(PUBLIC, "index.html"), "utf8");
  const script = await readFile(join(PUBLIC, "app.js"), "utf8");
  const styles = await readFile(join(PUBLIC, "styles.css"), "utf8");
  assert.match(html, /<title>mas-studio flow<\/title>/);
  assert.match(html, /mas-studio-icon\.png/);
  assert.match(html, /width="40" height="40"/);
  assert.match(html, /mas-studio flow/);
  assert.match(script, /Agent Networks/);
  assert.match(script, /Available Agents/);
  assert.match(script, /CONNECT/);
  assert.match(script, /Chat needs a local model/);
  assert.match(html, /id="graph"/);
  assert.match(html, /id="logs-pane"/);
  assert.match(html, /id="info-pane"/);
  assert.match(html, /id="agent-search"/);
  assert.match(html, /id="sidebar"/);
  assert.match(html, /id="chat-pane"/);
  assert.ok(html.indexOf('id="chat-pane"') < html.indexOf('id="graph"'));
  assert.ok(html.indexOf('id="graph"') < html.indexOf('id="sidebar"'));
  assert.ok(html.indexOf('id="info-pane"') < html.indexOf('id="logs-pane"'));
  assert.match(styles, /slide-in-left/);
  assert.match(styles, /slide-in-right/);
  assert.match(styles, /--header: #4c1d95/);
  assert.match(styles, /--paper: #f5f3ff/);
  assert.match(styles, /--accent: #7c3aed/);
  assert.doesNotMatch(styles, /#134e4a|#0d9488|#f1f5f9/);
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
          { id: "basic/notes", title: "notes", description: "Notes", folder: "basic", tags: ["basic"] },
          { id: "basic/calculator", title: "calculator", description: "Calculator", folder: "basic", tags: ["basic"] },
          { id: "basic/documents", title: "documents", description: "Documents", folder: "basic", tags: ["basic"] },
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

test("the studio panes render after the frontend script runs", async () => {
  const html = await readFile(join(PUBLIC, "index.html"), "utf8");
  const dom = new JSDOM(html, { url: "http://127.0.0.1:4173/", pretendToBeVisual: true });
  const { window } = dom;
  globalThis.window = window;
  globalThis.document = window.document;
  globalThis.history = window.history;
  window.fetch = async (path) => {
    if (String(path).includes("/api/flow/status")) {
      return {
        ok: true,
        json: async () => ({ chat_available: false, chat_message: "Chat needs a local model." }),
      };
    }
    if (String(path).includes("/api/flow/networks")) {
      return {
        ok: true,
        json: async () => ({
          networks: [
            { id: "basic/notes", title: "notes", description: "Notes", folder: "basic", tags: ["basic", "local"] },
          ],
        }),
      };
    }
    if (String(path).includes("/api/flow/connectors")) {
      return {
        ok: true,
        json: async () => ({
          connectors: [
            {
              title: "Notes MCP",
              url: "http://127.0.0.1:8766/mcp",
              tools: ["list_notes", "read_note", "write_note"],
              listening: false,
              start: "mas-studio mcp",
            },
            {
              title: "Clock MCP",
              url: "http://127.0.0.1:8769/mcp",
              tools: ["current_time"],
              listening: false,
              start: "mas-studio mcp",
            },
          ],
        }),
      };
    }
    return { ok: false, json: async () => ({}) };
  };
  globalThis.fetch = window.fetch;
  await import(`${pathToFileURL(join(PUBLIC, "app.js")).href}?render=${Date.now()}`);
  await new Promise((resolve) => {
    setTimeout(resolve, 40);
  });
  assert.match(window.document.getElementById("sidebar").textContent, /Agent Networks/);
  assert.match(window.document.getElementById("sidebar").textContent, /CONNECT/);
  assert.match(window.document.getElementById("sidebar").textContent, /notes/);
  assert.equal(window.document.getElementById("agent-search").placeholder, "Search agents…");
  assert.match(window.document.getElementById("graph").textContent, /Select a network and click CONNECT/);
  assert.match(window.document.getElementById("chat-pane").textContent, /Chat/);
  assert.match(window.document.getElementById("logs-pane").textContent, /Logs/);
  assert.match(window.document.getElementById("info-pane").textContent, /Info/);
  const studio = window.document.querySelector(".studio");
  const paneIds = [...studio.children].map((node) => node.id);
  assert.deepEqual(paneIds, ["chat-pane", "", "sidebar"]);
  const dockIds = [...window.document.querySelector(".dock").children].map((node) => node.id);
  assert.deepEqual(dockIds, ["info-pane", "logs-pane"]);
  const search = window.document.getElementById("agent-search");
  search.focus();
  search.value = "note";
  search.dispatchEvent(new window.Event("input"));
  assert.equal(window.document.activeElement, search);
  assert.match(window.document.getElementById("sidebar").textContent, /notes/);
  const connectorTab = [...window.document.querySelectorAll(".tab")].find((node) => node.textContent.includes("Connector"));
  connectorTab.click();
  assert.match(window.document.getElementById("chat-pane").textContent, /Notes MCP/);
  assert.match(window.document.getElementById("chat-pane").textContent, /Clock MCP/);
  assert.match(window.document.getElementById("chat-pane").textContent, /127\.0\.0\.1:8766/);
  window.close();
});
