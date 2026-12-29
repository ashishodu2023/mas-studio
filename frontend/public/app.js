const statusLine = document.getElementById("status-line");
const sidebar = document.getElementById("sidebar");
const graphEl = document.getElementById("graph");
const logList = document.getElementById("log-list");
const infoBody = document.getElementById("info-body");
const chatPane = document.getElementById("chat-pane");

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
  layoutShift: 0,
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

async function fetchJson(path, options) {
  const response = await fetch(path, options);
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

function renderSidebar() {
  const heading = element("h2", "", "Agent Networks");
  const form = element("form", "connect-form");
  form.id = "connect-form";
  const hostLabel = element("label", "", "Host");
  hostLabel.htmlFor = "connect-host";
  const host = element("input");
  host.id = "connect-host";
  host.value = "localhost";
  const portLabel = element("label", "", "Port");
  portLabel.htmlFor = "connect-port";
  const port = element("input");
  port.id = "connect-port";
  port.value = "8080";
  const connect = element("button", "connect", "CONNECT");
  connect.type = "submit";
  form.append(hostLabel, host, portLabel, port, connect);

  const searchLabel = element("label", "", "Search");
  searchLabel.htmlFor = "agent-search";
  const search = element("input");
  search.id = "agent-search";
  search.placeholder = "Search…";
  search.value = state.filter;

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
      renderSidebar();
    });
    tree.append(folderButton);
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
          renderSidebar();
        });
        tree.append(item);
      }
    }
  }
  sidebar.replaceChildren(heading, form, searchLabel, search, tags, available, tree);

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    connectSelected();
  });
  search.addEventListener("input", () => {
    state.filter = search.value;
    renderSidebar();
  });
}

function connectSelected() {
  const chosen = state.selectedId || state.networks[0]?.id || "";
  if (!chosen) {
    addLog("No starter network is selected.");
    return;
  }
  window.history.pushState({}, "", networkPath(chosen));
  render();
}

function graphNodes() {
  return state.network?.graph?.nodes || [];
}

function graphEdges() {
  return state.network?.graph?.edges || [];
}

function layoutNodes() {
  const nodes = graphNodes();
  const front = nodes[0];
  const rest = nodes.slice(1);
  const positions = {};
  const shift = state.layoutShift;
  if (front) {
    positions[front.id] = { x: 70 + shift, y: 110 };
  }
  rest.forEach((node, index) => {
    positions[node.id] = { x: 320 + shift, y: 50 + index * 78 };
  });
  return positions;
}

function renderGraph() {
  graphEl.replaceChildren();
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
    line.setAttribute("x1", String(from.x + 150));
    line.setAttribute("y1", String(from.y + 24));
    line.setAttribute("x2", String(to.x));
    line.setAttribute("y2", String(to.y + 24));
    line.setAttribute("stroke", "#0f766e");
    line.setAttribute("stroke-width", "2");
    drawing.append(line);
  }
  for (const node of nodes) {
    const point = positions[node.id];
    if (!point) {
      continue;
    }
    const group = svg("g");
    const rect = svg("rect");
    rect.setAttribute("x", String(point.x));
    rect.setAttribute("y", String(point.y));
    rect.setAttribute("width", "150");
    rect.setAttribute("height", "48");
    rect.setAttribute("rx", "8");
    rect.setAttribute("fill", node.kind === "coded_tool" ? "#115e59" : "#0f766e");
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
  }
  graphEl.append(drawing);
}

function renderInfo() {
  const rows = [];
  if (!state.network) {
    infoBody.replaceChildren(element("p", "info-row", "Connect to a network to see its agents and local tools."));
    return;
  }
  const fields = [
    ["Network", state.network.id],
    ["Front man", state.network.front_man || ""],
    ["Description", state.network.description || ""],
    ["Tags", (state.network.tags || []).join(", ")],
    ["Max steps", state.network.max_steps == null ? "" : String(state.network.max_steps)],
    ["Max seconds", state.network.max_execution_seconds == null ? "" : String(state.network.max_execution_seconds)],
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
    body.append(
      element("h2", "", "Connector"),
      element("p", "", "Local tools stay on this machine. Start the MCP server with mas-studio mcp."),
      element("p", "", "Default MCP address: http://127.0.0.1:8765/mcp"),
    );
  } else {
    body.append(element("h2", "", "Config"));
    const list = element("div", "config-list");
    const model = state.status?.model || {};
    list.append(
      element("p", "", `UI: mas-studio flow`),
      element("p", "", `Network: ${state.connectedId || "none"}`),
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
    log.append(element("p", item.fromUser ? "bubble user" : "bubble", item.text));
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

async function sendChat(input) {
  if (!state.connectedId || !state.network?.chat_available) {
    return;
  }
  const message = input.value.trim();
  if (!message) {
    return;
  }
  state.chat.push({ text: message, fromUser: true });
  input.value = "";
  addLog(`Sent chat to ${state.connectedId}`);
  renderChat();
  const payload = { network: state.connectedId, message };
  if (state.useSlyData) {
    try {
      payload.sly_data = JSON.parse(state.slyData || "{}");
    } catch (error) {
      const detail = error instanceof Error ? error.message : "SlyData is not valid JSON.";
      state.chat.push({ text: `SlyData is not valid JSON. ${detail}`, fromUser: false });
      renderChat();
      return;
    }
  }
  try {
    const { response, payload: reply } = await fetchJson("/api/flow/chat", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    const text = response.ok ? reply.reply : (reply.error || "Chat needs a local model.");
    state.chat.push({ text: text || "Chat needs a local model.", fromUser: false });
    state.internal.push(`${state.connectedId}: ${text || "Chat needs a local model."}`);
    addLog(`Chat answered for ${state.connectedId}`);
  } catch (error) {
    const detail = error instanceof Error ? error.message : "Chat did not answer.";
    state.chat.push({ text: `Chat did not answer. ${detail}`, fromUser: false });
    addLog("Chat did not answer.");
  }
  renderChat();
}

async function loadCatalog() {
  const { payload } = await fetchJson("/api/flow/networks");
  state.networks = payload.networks || [];
  addLog(`Loaded ${state.networks.length} starter networks.`);
}

async function loadNetwork(networkId) {
  const { response, payload } = await fetchJson(`/api/flow/networks/${networkId}`);
  if (!response.ok) {
    state.network = null;
    state.connectedId = "";
    addLog("That network is not available.");
    return;
  }
  state.network = payload;
  state.connectedId = payload.id;
  state.selectedId = payload.id;
  state.chat = [{ text: `Connected to Agent: ${payload.id}`, fromUser: false }];
  state.internal = [];
  addLog(`Connected to agent: ${payload.id}`);
}

async function render() {
  state.status = await loadStatus();
  try {
    await loadCatalog();
    const networkId = currentNetworkId();
    if (networkId) {
      await loadNetwork(networkId);
    } else {
      state.network = null;
      state.connectedId = "";
      state.chat = [];
    }
    renderSidebar();
    renderGraph();
    renderInfo();
    renderChat();
  } catch (error) {
    const detail = error instanceof Error ? error.message : "The page did not load.";
    addLog(`mas-studio flow could not load this page. ${detail}`);
    graphEl.replaceChildren(element("p", "empty-canvas", "mas-studio flow could not load this page."));
  }
}

document.getElementById("reload-button").addEventListener("click", () => {
  addLog("Reloaded mas-studio flow.");
  render();
});

document.getElementById("arrange-button").addEventListener("click", () => {
  state.layoutShift = 24;
  renderGraph();
  addLog("Auto arranged the agent graph.");
});

document.getElementById("reset-button").addEventListener("click", () => {
  state.layoutShift = 0;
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
