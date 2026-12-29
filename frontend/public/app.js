const statusLine = document.getElementById("status-line");
const sidebar = document.getElementById("sidebar");
const graphEl = document.getElementById("graph");
const logList = document.getElementById("log-list");
const infoBody = document.getElementById("info-body");
const chatPane = document.getElementById("chat-pane");
const searchInput = document.getElementById("agent-search");

const state = {
  networks: [],
  status: null,
  network: null,
  connectedId: "",
  selectedId: "",
  filter: "",
  hiddenTags: new Set(),
  openFolders: new Set(["basic"]),
  tab: "chat",
  logs: [],
  chat: [],
  internal: [],
  slyData: "{}",
  useSlyData: false,
  arranged: false,
  host: "localhost",
  port: "8080",
  loadToken: 0,
  chatToken: 0,
  connectors: [],
};

function networkPath(id) {
  const [folder, name] = String(id).split("/");
  return `/network-${encodeURIComponent(folder)}/${encodeURIComponent(`/${name || ""}`)}`;
}

function currentNetworkId() {
  const studio = window.location.pathname.match(/^\/network-([^/]+)\/(.+)$/);
  if (studio) {
    const folder = decodeURIComponent(studio[1]);
    const rest = decodeURIComponent(studio[2]).replace(/^\/+/, "");
    return rest ? `${folder}/${rest}` : "";
  }
  const current = window.location.pathname.match(/^\/networks\/(.+)$/);
  return current ? decodeURIComponent(current[1]) : "";
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function svg(tag) {
  return document.createElementNS("http://www.w3.org/2000/svg", tag);
}

function stamp() {
  return new Date().toISOString().replace("T", " ").slice(0, 19);
}

function addLog(message) {
  state.logs.push(`[${stamp()}] ${message}`);
  if (state.logs.length > 200) {
    state.logs.shift();
  }
  logList.textContent = state.logs.join("\n");
  logList.scrollTop = logList.scrollHeight;
}

function agentHeaders(extra) {
  return {
    "x-mas-studio-agent-host": state.host,
    "x-mas-studio-agent-port": state.port,
    ...(extra || {}),
  };
}

async function fetchJson(path, options) {
  const headers = agentHeaders(options?.headers);
  const response = await fetch(path, { ...(options || {}), headers });
  const payload = await response.json().catch(() => ({}));
  return { response, payload };
}

function setStatus(status) {
  if (!status) {
    statusLine.textContent = "Python backend unavailable";
    return;
  }
  statusLine.textContent = status.chat_available
    ? "Local model ready"
    : (status.chat_message || "Chat needs a local model.");
}

async function loadStatus() {
  try {
    const { response, payload } = await fetchJson("/api/flow/status");
    if (!response.ok) {
      setStatus(null);
      return null;
    }
    setStatus(payload);
    return payload;
  } catch {
    setStatus(null);
    return null;
  }
}

function visibleNetworks() {
  const query = state.filter.trim().toLowerCase();
  return state.networks.filter((network) => {
    const tags = network.tags || [];
    if (tags.some((tag) => state.hiddenTags.has(tag))) {
      return false;
    }
    if (!query) {
      return true;
    }
    const haystack = `${network.id} ${network.title || ""} ${network.description || ""}`.toLowerCase();
    return haystack.includes(query);
  });
}

function renderAgentTree() {
  const tree = document.getElementById("agent-tree");
  if (!tree) {
    return;
  }
  const nodes = [];
  const folders = new Map();
  for (const network of visibleNetworks()) {
    const folder = network.folder || "basic";
    if (!folders.has(folder)) {
      folders.set(folder, []);
    }
    folders.get(folder).push(network);
  }
  for (const [folder, networks] of folders) {
    const folderButton = element("button", "folder", state.openFolders.has(folder) ? `▾ ${folder}` : `▸ ${folder}`);
    folderButton.type = "button";
    folderButton.addEventListener("click", () => {
      if (state.openFolders.has(folder)) {
        state.openFolders.delete(folder);
      } else {
        state.openFolders.add(folder);
      }
      renderAgentTree();
    });
    nodes.push(folderButton);
    if (state.openFolders.has(folder)) {
      for (const network of networks) {
        const item = element(
          "button",
          network.id === state.selectedId ? "agent active" : "agent",
          network.title || network.id,
        );
        item.type = "button";
        item.addEventListener("click", () => {
          state.selectedId = network.id;
          renderAgentTree();
        });
        nodes.push(item);
      }
    }
  }
  tree.replaceChildren(...nodes);
}

function renderSidebar() {
  const heading = element("h2", "", "Agent Networks");
  const form = element("form", "connect-form");
  form.id = "connect-form";
  const hostLabel = element("label", "", "Host");
  hostLabel.htmlFor = "connect-host";
  const host = element("input");
  host.id = "connect-host";
  host.value = state.host;
  host.addEventListener("input", () => {
    state.host = host.value;
  });
  const portLabel = element("label", "", "Port");
  portLabel.htmlFor = "connect-port";
  const port = element("input");
  port.id = "connect-port";
  port.value = state.port;
  port.addEventListener("input", () => {
    state.port = port.value;
  });
  const connect = element("button", "connect", "CONNECT");
  connect.type = "submit";
  form.append(hostLabel, host, portLabel, port, connect);

  const tags = element("div", "tags");
  const allTags = [...new Set(state.networks.flatMap((network) => network.tags || []))];
  for (const tag of allTags) {
    const chip = element("button", state.hiddenTags.has(tag) ? "tag off" : "tag", tag);
    chip.type = "button";
    chip.addEventListener("click", () => {
      if (state.hiddenTags.has(tag)) {
        state.hiddenTags.delete(tag);
      } else {
        state.hiddenTags.add(tag);
      }
      renderSidebar();
    });
    tags.append(chip);
  }

  const available = element("h2", "", "Available Agents");
  const tree = element("div", "agent-tree");
  tree.id = "agent-tree";
  sidebar.replaceChildren(heading, form, tags, available, tree);
  renderAgentTree();

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    connectSelected();
  });
}

function isLocalHost(host) {
  const value = host.trim().toLowerCase().replace(/^\[|\]$/g, "");
  if (value === "localhost" || value === "127.0.0.1" || value === "::1") {
    return true;
  }
  const ipv4 = value.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (ipv4) {
    const parts = ipv4.slice(1).map(Number);
    if (parts.some((part) => part > 255)) {
      return false;
    }
    return parts[0] === 10
      || parts[0] === 127
      || (parts[0] === 192 && parts[1] === 168)
      || (parts[0] === 172 && parts[1] >= 16 && parts[1] <= 31)
      || (parts[0] === 169 && parts[1] === 254);
  }
  return value.includes(":");
}

async function connectSelected() {
  const chosen = state.selectedId || state.networks[0]?.id || "";
  const hostField = document.getElementById("connect-host");
  const portField = document.getElementById("connect-port");
  state.host = hostField ? hostField.value.trim() : state.host;
  state.port = portField ? portField.value.trim() : state.port;
  if (!chosen) {
    addLog("No starter network is selected.");
    return;
  }
  if (!isLocalHost(state.host)) {
    addLog("CONNECT accepts localhost or a local address only.");
    return;
  }
  const portNumber = Number(state.port);
  if (!Number.isInteger(portNumber) || portNumber < 1 || portNumber > 65535) {
    addLog("Enter a numeric port before connecting.");
    return;
  }
  try {
    const { response, payload } = await fetchJson("/api/flow/connect", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ host: state.host, port: state.port, network: chosen }),
    });
    if (!response.ok) {
      addLog(payload.error || "The agent server did not answer.");
      return;
    }
    addLog(`Connecting to ${payload.origin || `${state.host}:${state.port}`}`);
    window.history.pushState({}, "", networkPath(chosen));
    render();
  } catch (error) {
    const detail = error instanceof Error ? error.message : "The agent server did not answer.";
    addLog(`CONNECT failed. ${detail}`);
  }
}

function graphNodes() {
  return state.network?.graph?.nodes || [];
}

function graphEdges() {
  return state.network?.graph?.edges || [];
}

function layoutNodes() {
  const nodes = graphNodes();
  const positions = {};
  if (!nodes.length) {
    return positions;
  }
  if (!state.arranged) {
    const front = nodes[0];
    positions[front.id] = { x: 70, y: 120 };
    nodes.slice(1).forEach((node, index) => {
      positions[node.id] = { x: 340, y: 48 + index * 78 };
    });
    return positions;
  }
  const layers = new Map();
  const incoming = new Map(nodes.map((node) => [node.id, 0]));
  for (const edge of graphEdges()) {
    incoming.set(edge.target, (incoming.get(edge.target) || 0) + 1);
  }
  const roots = nodes.filter((node) => !incoming.get(node.id)).map((node) => node.id);
  const queue = roots.length ? [...roots] : [nodes[0].id];
  const depth = new Map(queue.map((id) => [id, 0]));
  while (queue.length) {
    const current = queue.shift();
    const nextDepth = (depth.get(current) || 0) + 1;
    for (const edge of graphEdges()) {
      if (edge.source === current && !depth.has(edge.target)) {
        depth.set(edge.target, nextDepth);
        queue.push(edge.target);
      }
    }
  }
  for (const node of nodes) {
    const layer = depth.get(node.id) || 0;
    if (!layers.has(layer)) {
      layers.set(layer, []);
    }
    layers.get(layer).push(node.id);
  }
  for (const [layer, ids] of layers) {
    ids.forEach((id, index) => {
      const gap = 280 / Math.max(ids.length, 1);
      positions[id] = {
        x: 48 + layer * 230,
        y: 36 + index * Math.max(gap, 70),
      };
    });
  }
  return positions;
}

function renderGraph() {
  graphEl.replaceChildren();
  graphEl.classList.remove("is-live");
  if (!state.connectedId || !state.network) {
    graphEl.append(element("p", "empty-canvas", "Select a network and click CONNECT."));
    return;
  }
  const nodes = graphNodes();
  if (!nodes.length) {
    graphEl.append(element("p", "empty-canvas", "This network has no agents to draw."));
    return;
  }
  const positions = layoutNodes();
  const drawing = svg("svg");
  drawing.setAttribute("viewBox", "0 0 640 360");
  drawing.setAttribute("role", "img");
  drawing.setAttribute("aria-label", `${state.network.title} agent graph`);
  for (const edge of graphEdges()) {
    const from = positions[edge.source];
    const to = positions[edge.target];
    if (!from || !to) {
      continue;
    }
    const line = svg("line");
    line.setAttribute("class", "graph-edge");
    line.setAttribute("x1", String(from.x + 150));
    line.setAttribute("y1", String(from.y + 24));
    line.setAttribute("x2", String(to.x));
    line.setAttribute("y2", String(to.y + 24));
    line.setAttribute("stroke", "#6d28d9");
    line.setAttribute("stroke-width", "2");
    drawing.append(line);
  }
  nodes.forEach((node, index) => {
    const point = positions[node.id];
    if (!point) {
      return;
    }
    const group = svg("g");
    group.setAttribute("class", "graph-node");
    group.style.animationDelay = `${index * 45}ms`;
    const rect = svg("rect");
    rect.setAttribute("x", String(point.x));
    rect.setAttribute("y", String(point.y));
    rect.setAttribute("width", "150");
    rect.setAttribute("height", "48");
    rect.setAttribute("rx", "8");
    rect.setAttribute("fill", node.kind === "coded_tool" ? "#5b21b6" : "#6d28d9");
    const title = svg("text");
    title.setAttribute("x", String(point.x + 12));
    title.setAttribute("y", String(point.y + 22));
    title.setAttribute("class", "node-label");
    title.textContent = node.id;
    const kind = svg("text");
    kind.setAttribute("x", String(point.x + 12));
    kind.setAttribute("y", String(point.y + 38));
    kind.setAttribute("class", "node-kind");
    kind.textContent = node.kind === "coded_tool" ? "local tool" : "agent";
    group.append(rect, title, kind);
    drawing.append(group);
  });
  graphEl.append(drawing);
}

function renderInfo() {
  if (!state.network) {
    infoBody.replaceChildren(element("p", "info-row", "Connect to a network to see its agents and local tools."));
    return;
  }
  const rows = [];
  const fields = [
    ["Network", state.network.id],
    ["Front man", state.network.front_man || ""],
    ["Description", state.network.description || ""],
    ["Tags", (state.network.tags || []).join(", ")],
    ["Max steps", state.network.max_steps == null ? "" : String(state.network.max_steps)],
    ["Max seconds", state.network.max_execution_seconds == null ? "" : String(state.network.max_execution_seconds)],
    ["Agent server", `${state.host}:${state.port}`],
  ];
  for (const [label, value] of fields) {
    const row = element("p", "info-row");
    row.append(element("strong", "", label), document.createTextNode(value));
    rows.push(row);
  }
  infoBody.replaceChildren(...rows);
}

function renderChat() {
  const tabs = element("div", "tabs");
  const names = [
    ["chat", "Chat"],
    ["internal", "Internal Chat"],
    ["sly", "SlyData"],
    ["connector", "Connector"],
    ["config", "Config"],
  ];
  for (const [id, label] of names) {
    const tab = element("button", state.tab === id ? "tab active" : "tab", label.replace(" ", "\u00a0"));
    tab.type = "button";
    tab.addEventListener("click", () => {
      state.tab = id;
      renderChat();
    });
    tabs.append(tab);
  }
  const body = element("div", "chat-body");
  if (state.tab === "chat") {
    renderChatTab(body);
  } else if (state.tab === "internal") {
    body.append(element("h2", "", "Internal Chat"));
    const log = element("div", "chat-log");
    if (!state.internal.length) {
      log.append(element("p", "", "Internal agent messages appear here after a chat turn."));
    }
    for (const line of state.internal) {
      log.append(element("p", "bubble", line));
    }
    body.append(log);
  } else if (state.tab === "sly") {
    body.append(element("h2", "", "SlyData"));
    const area = element("textarea", "sly-box");
    area.rows = 8;
    area.value = state.slyData;
    area.addEventListener("input", () => {
      state.slyData = area.value;
    });
    const use = element("label");
    const box = element("input");
    box.type = "checkbox";
    box.checked = state.useSlyData;
    box.addEventListener("change", () => {
      state.useSlyData = box.checked;
    });
    use.append(box, document.createTextNode(" Use edited Sly Data"));
    body.append(area, use);
  } else if (state.tab === "connector") {
    body.append(element("h2", "", "Connectors"));
    body.append(element("p", "", "Local connectors and MCP servers stay on this machine."));
    const list = element("div", "connector-list");
    const connectors = state.connectors.length
      ? state.connectors
      : [
          {
            title: "Agent server",
            url: `http://${state.host}:${state.port}`,
            tools: [],
            listening: false,
            start: "mas-studio run",
          },
        ];
    connectors.forEach((item, index) => {
      const card = element("article", "connector-card");
      card.style.animationDelay = `${index * 40}ms`;
      const status = item.listening ? "Listening" : "Not running";
      card.append(
        element("strong", "", item.title || "Connector"),
        element("p", "connector-url", item.url || ""),
        element("p", item.listening ? "connector-up" : "connector-down", status),
      );
      const tools = item.tools || [];
      if (tools.length) {
        card.append(element("p", "connector-tools", tools.join(", ")));
      }
      if (item.start) {
        card.append(element("p", "connector-start", `Start with ${item.start}`));
      }
      list.append(card);
    });
    body.append(list);
  } else {
    body.append(element("h2", "", "Config"));
    const list = element("div", "config-list");
    const model = state.status?.model || {};
    list.append(
      element("p", "", "UI: mas-studio flow"),
      element("p", "", `Network: ${state.connectedId || "none"}`),
      element("p", "", `Agent server: ${state.host}:${state.port}`),
      element("p", "", `Local model: ${model.model || "local-model"}`),
      element("p", "", `Model URL: ${model.url || "http://127.0.0.1:11434/v1"}`),
      element("p", "", state.status?.chat_available ? "Chat is ready." : "Chat needs a local model."),
    );
    body.append(list);
  }
  chatPane.replaceChildren(tabs, body);
}

function renderChatTab(body) {
  body.append(element("h2", "", "Chat"));
  const chatBlocked = !state.connectedId || !state.network?.chat_available;
  if (!state.connectedId) {
    body.append(element("p", "banner", "Connect to a network to chat."));
  } else if (!state.network?.chat_available) {
    body.append(element("p", "banner", state.network?.chat_message || "Chat needs a local model."));
  }
  const samples = state.network?.sample_queries || [];
  if (samples.length && state.connectedId) {
    const row = element("div", "samples");
    for (const query of samples) {
      const chip = element("button", "sample", query);
      chip.type = "button";
      chip.disabled = chatBlocked;
      chip.addEventListener("click", () => {
        const input = document.getElementById("chat-input");
        if (input) {
          input.value = query;
          input.focus();
        }
      });
      row.append(chip);
    }
    body.append(row);
  }
  const log = element("div", "chat-log");
  log.id = "chat-log";
  if (!state.chat.length) {
    log.append(element("p", "", "Welcome to the chat!"));
  }
  for (const item of state.chat) {
    const bubble = element("p", item.fromUser ? "bubble user" : "bubble", item.text);
    if (item.error) {
      bubble.classList.add("error");
    }
    log.append(bubble);
  }
  const form = element("form", "chat");
  form.id = "chat-form";
  const input = element("input");
  input.id = "chat-input";
  input.placeholder = "Type a message…";
  input.disabled = chatBlocked;
  const send = element("button", "", "SEND");
  send.type = "submit";
  send.disabled = chatBlocked;
  form.append(input, send);
  body.append(log, form);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    await sendChat(input);
  });
}

function parseSlyData() {
  let parsed;
  try {
    parsed = JSON.parse(state.slyData || "{}");
  } catch (error) {
    const detail = error instanceof Error ? error.message : "SlyData is not valid JSON.";
    throw new Error(`SlyData is not valid JSON. ${detail}`);
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("SlyData must be a JSON object.");
  }
  return parsed;
}

async function sendChat(input) {
  if (!state.connectedId || !state.network?.chat_available) {
    return;
  }
  const message = input.value.trim();
  if (!message) {
    return;
  }
  const networkId = state.connectedId;
  const token = ++state.chatToken;
  state.chat.push({ text: message, fromUser: true });
  input.value = "";
  addLog(`Sent chat to ${networkId}`);
  renderChat();
  const payload = { network: networkId, message };
  if (state.useSlyData) {
    try {
      payload.sly_data = parseSlyData();
    } catch (error) {
      const detail = error instanceof Error ? error.message : "SlyData must be a JSON object.";
      if (token === state.chatToken && state.connectedId === networkId) {
        state.chat.push({ text: detail, fromUser: false, error: true });
        renderChat();
      }
      return;
    }
  }
  try {
    const { response, payload: reply } = await fetchJson("/api/flow/chat", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (token !== state.chatToken || state.connectedId !== networkId) {
      return;
    }
    if (!response.ok) {
      const text = reply.error || "Chat did not answer.";
      state.chat.push({ text, fromUser: false, error: true });
      addLog(`Chat failed for ${networkId}.`);
    } else {
      state.chat.push({ text: reply.reply || "Chat needs a local model.", fromUser: false });
      state.internal = Array.isArray(reply.internal) ? reply.internal : [];
      addLog(`Chat answered for ${networkId}`);
    }
  } catch (error) {
    if (token !== state.chatToken || state.connectedId !== networkId) {
      return;
    }
    const detail = error instanceof Error ? error.message : "Chat did not answer.";
    state.chat.push({ text: `Chat did not answer. ${detail}`, fromUser: false, error: true });
    addLog("Chat did not answer.");
  }
  renderChat();
}

function clearConversation() {
  state.chat = [];
  state.internal = [];
  state.chatToken += 1;
}

function showLoadError(message) {
  state.network = null;
  state.connectedId = "";
  clearConversation();
  sidebar.replaceChildren(element("p", "", message));
  graphEl.replaceChildren(element("p", "empty-canvas", message));
  infoBody.replaceChildren(element("p", "info-row", message));
  chatPane.replaceChildren(element("p", "banner", message));
}

async function loadCatalog() {
  const { response, payload } = await fetchJson("/api/flow/networks");
  if (!response.ok) {
    throw new Error(payload.error || "The starter catalog did not load.");
  }
  state.networks = payload.networks || [];
  addLog(`Loaded ${state.networks.length} starter networks.`);
}

async function loadConnectors() {
  const { response, payload } = await fetchJson("/api/flow/connectors");
  if (!response.ok) {
    state.connectors = [];
    return;
  }
  state.connectors = payload.connectors || [];
}

async function loadNetwork(networkId, token) {
  state.chatToken += 1;
  const { response, payload } = await fetchJson(`/api/flow/networks/${networkId}`);
  if (token !== state.loadToken) {
    return;
  }
  if (!response.ok) {
    state.network = null;
    state.connectedId = "";
    clearConversation();
    addLog("That network is not available.");
    return;
  }
  state.network = payload;
  state.connectedId = payload.id;
  state.selectedId = payload.id;
  state.arranged = false;
  state.chat = [{ text: `Connected to Agent: ${payload.id}`, fromUser: false }];
  state.internal = [];
  addLog(`Connected to agent: ${payload.id} at ${state.host}:${state.port}`);
}

async function render() {
  const token = ++state.loadToken;
  state.status = await loadStatus();
  if (token !== state.loadToken) {
    return;
  }
  try {
    await loadCatalog();
    await loadConnectors();
    if (token !== state.loadToken) {
      return;
    }
    const networkId = currentNetworkId();
    if (networkId) {
      await loadNetwork(networkId, token);
    } else {
      state.network = null;
      state.connectedId = "";
      clearConversation();
    }
    if (token !== state.loadToken) {
      return;
    }
    renderSidebar();
    renderGraph();
    renderInfo();
    renderChat();
  } catch (error) {
    if (token !== state.loadToken) {
      return;
    }
    const detail = error instanceof Error ? error.message : "The page did not load.";
    const message = `mas-studio flow could not load this page. ${detail}`;
    addLog(message);
    showLoadError(message);
  }
}

searchInput.addEventListener("input", () => {
  state.filter = searchInput.value;
  renderAgentTree();
});

document.getElementById("reload-button").addEventListener("click", () => {
  addLog("Reloaded mas-studio flow.");
  render();
});

document.getElementById("arrange-button").addEventListener("click", () => {
  state.arranged = true;
  renderGraph();
  addLog("Auto arranged the agent graph.");
});

document.getElementById("reset-button").addEventListener("click", () => {
  state.arranged = false;
  renderGraph();
  addLog("Reset the agent graph layout.");
});

document.body.addEventListener("click", (event) => {
  const target = event.target.closest("[data-link]");
  if (!target) {
    return;
  }
  event.preventDefault();
  window.history.pushState({}, "", target.getAttribute("href"));
  render();
});

window.addEventListener("popstate", render);
addLog("System initialized.");
render();
