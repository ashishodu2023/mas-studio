const app = document.getElementById("app");
const statusLine = document.getElementById("status-line");

function networkPath(id) {
  return `/networks/${String(id).split("/").map(encodeURIComponent).join("/")}`;
}

function currentNetworkId() {
  const match = window.location.pathname.match(/^\/networks\/(.+)$/);
  return match ? decodeURIComponent(match[1]) : "";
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

function link(href, text, className) {
  const node = element("a", className, text);
  node.href = href;
  node.dataset.link = "";
  return node;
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

function bannerFor(message) {
  return element("p", "banner", message);
}

function renderEmpty(message) {
  const section = element("section", "empty");
  section.append(
    element("h1", "", "mas-studio flow"),
    element("p", "", message),
    link("/", "Back to starter networks", "back"),
  );
  app.replaceChildren(section);
}

function renderLanding(networks, status) {
  const nodes = [
    element("h1", "", "Starter networks"),
    element(
      "p",
      "lead",
      "Open a network and use the chat panel. mas-studio flow talks to the local Python backend.",
    ),
  ];
  if (status && !status.chat_available) {
    nodes.push(bannerFor(status.chat_message || "Chat needs a local model."));
  }
  if (!networks.length) {
    const empty = element("section", "empty");
    empty.append(element("p", "", "No starter networks are available."));
    nodes.push(empty);
    app.replaceChildren(...nodes);
    return;
  }
  const grid = element("section", "grid");
  for (const network of networks) {
    const card = element("article", "card");
    const title = element("h2");
    title.append(link(networkPath(network.id), network.title || ""));
    card.append(
      title,
      element("p", "", network.description || ""),
      link(networkPath(network.id), "Open network", "open"),
    );
    grid.append(card);
  }
  nodes.push(grid);
  app.replaceChildren(...nodes);
}

function addChatBubble(log, text, fromUser) {
  const bubble = element("p", fromUser ? "bubble user" : "bubble", text);
  log.append(bubble);
}

function renderNetwork(network) {
  const chatBlocked = !network.chat_available;
  const back = link("/", "Back to starter networks", "back");
  const layout = element("div", "layout");
  const details = element("section", "panel");
  details.append(
    element("p", "network-id", network.id || ""),
    element("h1", "", network.title || ""),
    element("p", "", network.description || ""),
  );
  const samples = network.sample_queries || [];
  if (samples.length) {
    const list = element("ul", "samples");
    for (const query of samples) {
      list.append(element("li", "", query));
    }
    details.append(element("h2", "", "Sample queries"), list);
  }

  const chat = element("section", "panel");
  chat.append(element("h2", "", "Chat"));
  if (chatBlocked) {
    chat.append(bannerFor(network.chat_message || "Chat needs a local model."));
  }
  const log = element("div", "chat-log");
  log.id = "chat-log";
  log.append(element("p", "chat-empty", "Send a message to start."));
  const form = element("form", "chat");
  form.id = "chat-form";
  const input = element("input");
  input.id = "chat-input";
  input.name = "message";
  input.placeholder = "Type a message";
  input.disabled = chatBlocked;
  const send = element("button", "", "Send");
  send.type = "submit";
  send.disabled = chatBlocked;
  form.append(input, send);
  chat.append(log, form);
  layout.append(details, chat);
  app.replaceChildren(back, layout);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (chatBlocked) {
      return;
    }
    const message = input.value.trim();
    if (!message) {
      return;
    }
    const empty = log.querySelector(".chat-empty");
    if (empty) {
      empty.remove();
    }
    addChatBubble(log, message, true);
    input.value = "";
    try {
      const { response, payload } = await fetchJson("/api/flow/chat", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ network: network.id, message }),
      });
      const reply = response.ok ? payload.reply : (payload.error || "Chat needs a local model.");
      addChatBubble(log, reply || "Chat needs a local model.", false);
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Chat did not answer.";
      addChatBubble(log, `Chat did not answer. ${detail}`, false);
    }
  });
}

async function render() {
  const status = await loadStatus();
  const networkId = currentNetworkId();
  try {
    if (!networkId) {
      const { payload } = await fetchJson("/api/flow/networks");
      renderLanding(payload.networks || [], status);
      return;
    }
    const { response, payload } = await fetchJson(`/api/flow/networks/${networkId}`);
    if (!response.ok) {
      renderEmpty("That network is not available.");
      return;
    }
    renderNetwork(payload);
  } catch (error) {
    const detail = error instanceof Error ? error.message : "The page did not load.";
    renderEmpty(`mas-studio flow could not load this page. ${detail}`);
  }
}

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
render();
