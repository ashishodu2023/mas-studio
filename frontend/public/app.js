const app = document.getElementById("app");
const statusLine = document.getElementById("status-line");

function networkPath(id) {
  return `/networks/${id}`;
}

function currentNetworkId() {
  const match = window.location.pathname.match(/^\/networks\/(.+)$/);
  return match ? decodeURIComponent(match[1]) : "";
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

function renderLanding(networks, status) {
  const banner = status && !status.chat_available
    ? `<p class="banner">${status.chat_message || "Chat needs a local model."}</p>`
    : "";
  const cards = networks.map((network) => `
    <article class="card">
      <h2><a href="${networkPath(network.id)}" data-link>${network.title}</a></h2>
      <p>${network.description}</p>
      <a href="${networkPath(network.id)}" data-link>Open network</a>
    </article>
  `).join("");
  app.innerHTML = `
    <h1>Starter networks</h1>
    <p class="lead">Open a network and use the chat panel. mas-studio flow talks to the local Python backend.</p>
    ${banner}
    <section class="grid">${cards || "<p>No starter networks are available.</p>"}</section>
  `;
}

function renderNetwork(network, status) {
  const chatBlocked = !network.chat_available;
  const banner = chatBlocked
    ? `<p class="banner">${network.chat_message || "Chat needs a local model."}</p>`
    : "";
  const samples = (network.sample_queries || []).map((query) => `<li>${query}</li>`).join("");
  app.innerHTML = `
    <a class="back" href="/" data-link>Back to starter networks</a>
    <div class="layout">
      <section class="panel">
        <h1>${network.title}</h1>
        <p>${network.description}</p>
        ${samples ? `<h2>Sample queries</h2><ul class="samples">${samples}</ul>` : ""}
      </section>
      <section class="panel">
        <h2>Chat</h2>
        ${banner}
        <div class="chat-log" id="chat-log"><p class="lead">Send a message to start.</p></div>
        <form class="chat" id="chat-form">
          <input id="chat-input" name="message" placeholder="Type a message" ${chatBlocked ? "disabled" : ""}>
          <button type="submit" ${chatBlocked ? "disabled" : ""}>Send</button>
        </form>
      </section>
    </div>
  `;
  const form = document.getElementById("chat-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (chatBlocked) {
      return;
    }
    const input = document.getElementById("chat-input");
    const message = input.value.trim();
    if (!message) {
      return;
    }
    const log = document.getElementById("chat-log");
    log.insertAdjacentHTML("beforeend", `<p class="bubble user">${escapeHtml(message)}</p>`);
    input.value = "";
    const { response, payload } = await fetchJson("/api/flow/chat", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ network: network.id, message }),
    });
    const reply = response.ok ? payload.reply : (payload.error || "Chat needs a local model.");
    log.insertAdjacentHTML("beforeend", `<p class="bubble">${escapeHtml(reply)}</p>`);
  });
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function render() {
  const status = await loadStatus();
  const networkId = currentNetworkId();
  if (!networkId) {
    const { payload } = await fetchJson("/api/flow/networks");
    renderLanding(payload.networks || [], status);
    return;
  }
  const { response, payload } = await fetchJson(`/api/flow/networks/${networkId}`);
  if (!response.ok) {
    app.innerHTML = `<p class="banner">That network is not available.</p><a class="back" href="/" data-link>Back to starter networks</a>`;
    return;
  }
  renderNetwork(payload, status);
}

document.body.addEventListener("click", (event) => {
  const link = event.target.closest("[data-link]");
  if (!link) {
    return;
  }
  event.preventDefault();
  window.history.pushState({}, "", link.getAttribute("href"));
  render();
});

window.addEventListener("popstate", render);
render();
