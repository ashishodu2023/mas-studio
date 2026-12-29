"""Flow API checks for the Node.js frontend."""

from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient
from aiohttp.test_utils import TestServer

from mas_studio.flow.catalog import get_network
from mas_studio.flow.catalog import list_networks
from mas_studio.flow.model import CHAT_NEEDS_LOCAL_MODEL
from mas_studio.flow.server import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_starter_catalog_lists_the_local_agents(monkeypatch: pytest.MonkeyPatch) -> None:
    """The flow catalog exposes the local notes, calculator, and document networks."""
    monkeypatch.chdir(REPO_ROOT)
    names = [item["id"] for item in list_networks()]
    assert names == ["basic/notes", "basic/calculator", "basic/documents"]
    notes = get_network("basic/notes")
    calculator = get_network("basic/calculator")
    documents = get_network("basic/documents")
    assert notes is not None and "notes" in notes["description"].lower()
    assert calculator is not None and "unit" in calculator["description"].lower()
    assert documents is not None and "documents" in documents["description"].lower()
    assert notes["front_man"] == "notes_assistant"
    assert [node["id"] for node in notes["graph"]["nodes"]] == [
        "notes_assistant",
        "list_notes",
        "read_note",
        "write_note",
    ]
    assert {"source": "notes_assistant", "target": "list_notes"} in notes["graph"]["edges"]
    assert calculator["front_man"] == "calculator_assistant"
    assert documents["front_man"] == "documents_assistant"
    assert get_network("basic/hello_world") is None
    assert get_network("basic/music_nerd") is None
    assert get_network("tools/internet_info_gatherer") is None


@pytest.mark.asyncio
async def test_status_says_chat_needs_a_local_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a local model the API still lists networks and reports that chat needs one."""
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setenv("MAS_STUDIO_LOCAL_MODEL_URL", "http://127.0.0.1:9/v1")
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        status = await client.get("/api/flow/status")
        assert status.status == 200
        payload = await status.json()
        assert payload["ui"] == "mas-studio flow"
        assert payload["chat_available"] is False
        assert payload["chat_message"] == CHAT_NEEDS_LOCAL_MODEL
        networks = await client.get("/api/flow/networks")
        catalog = await networks.json()
        assert [item["id"] for item in catalog["networks"]] == [
            "basic/notes",
            "basic/calculator",
            "basic/documents",
        ]
        chat = await client.post("/api/flow/chat", json={"network": "basic/notes", "message": "hello"})
        assert chat.status == 503
        body = await chat.json()
        assert body["error"] == CHAT_NEEDS_LOCAL_MODEL
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_public_model_url_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """The flow API does not treat a public cloud URL as a local model."""
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setenv("MAS_STUDIO_LOCAL_MODEL_URL", "https://api.openai.com/v1")
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        status = await client.get("/api/flow/status")
        payload = await status.json()
        assert payload["chat_available"] is False
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_flow_api_forwards_the_signed_in_user_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """The flow API forwards the gateway user id to the agent server."""
    seen: list[str] = []

    async def agent(request: web.Request) -> web.Response:
        seen.append(request.headers.get("user_id", ""))
        return web.json_response({"ok": True})

    agent_app = web.Application()
    agent_app.router.add_route("*", "/{path:.*}", agent)
    agent_server = TestServer(agent_app)
    await agent_server.start_server()
    monkeypatch.setenv("MAS_STUDIO_AGENT_ORIGIN", str(agent_server.make_url("/")).rstrip("/"))
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        response = await client.get(
            "/api/v1/basic/notes/connectivity",
            headers={"user_id": "alice"},
        )
        assert response.status == 200
        assert seen == ["alice"]
    finally:
        await client.close()
        await agent_server.close()


@pytest.mark.asyncio
async def test_connect_rejects_a_public_host(monkeypatch: pytest.MonkeyPatch) -> None:
    """CONNECT refuses a public agent-server host."""
    monkeypatch.chdir(REPO_ROOT)
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        response = await client.post(
            "/api/flow/connect",
            json={"host": "example.com", "port": 8080, "network": "basic/notes"},
        )
        assert response.status == 400
        payload = await response.json()
        assert "local" in payload["error"].lower()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_connect_uses_the_entered_loopback_address(monkeypatch: pytest.MonkeyPatch) -> None:
    """CONNECT probes the host and port entered in the studio."""
    seen: list[str] = []

    async def agent(request: web.Request) -> web.Response:
        seen.append(str(request.url))
        return web.json_response({"ok": True})

    agent_app = web.Application()
    agent_app.router.add_route("*", "/{path:.*}", agent)
    agent_server = TestServer(agent_app)
    await agent_server.start_server()
    port = agent_server.port
    monkeypatch.chdir(REPO_ROOT)
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        response = await client.post(
            "/api/flow/connect",
            json={"host": "127.0.0.1", "port": port, "network": "basic/notes"},
        )
        assert response.status == 200
        payload = await response.json()
        assert payload["origin"] == f"http://127.0.0.1:{port}"
        assert seen
    finally:
        await client.close()
        await agent_server.close()


@pytest.mark.asyncio
async def test_chat_rejects_sly_data_that_is_not_an_object(monkeypatch: pytest.MonkeyPatch) -> None:
    """Edited SlyData must be a JSON object."""
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setattr(
        "mas_studio.flow.server.local_model_status",
        lambda: {"available": True, "message": "", "url": "http://127.0.0.1:11434/v1", "model": "local-model"},
    )
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        response = await client.post(
            "/api/flow/chat",
            json={"network": "basic/notes", "message": "hello", "sly_data": ["nope"]},
        )
        assert response.status == 400
        payload = await response.json()
        assert payload["error"] == "SlyData must be a JSON object."
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_connectors_list_local_mcp_servers(monkeypatch: pytest.MonkeyPatch) -> None:
    """The studio connector list includes local MCP servers and no public hosts."""
    monkeypatch.chdir(REPO_ROOT)
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        response = await client.get("/api/flow/connectors")
        assert response.status == 200
        payload = await response.json()
        urls = [item["url"] for item in payload["connectors"]]
        titles = [item["title"] for item in payload["connectors"]]
        assert "http://127.0.0.1:8765/mcp" in urls
        assert "http://127.0.0.1:8772/mcp" in urls
        assert "Notes MCP" in titles
        assert "Clock MCP" in titles
        assert all("127.0.0.1" in url or url.startswith("http://127.0.0.1") for url in urls)
        assert all("openai" not in url and "googleapis" not in url for url in urls)
    finally:
        await client.close()
