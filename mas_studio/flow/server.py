"""HTTP API that the Node.js mas-studio flow frontend calls."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import unquote

import aiohttp
from aiohttp import web

from mas_studio.flow.catalog import get_network
from mas_studio.flow.catalog import list_networks
from mas_studio.flow.model import CHAT_NEEDS_LOCAL_MODEL
from mas_studio.flow.model import local_model_status

AGENT_ORIGIN_ENV = "MAS_STUDIO_AGENT_ORIGIN"


def agent_origin() -> str:
    """Return the loopback agent-server origin."""
    explicit = os.environ.get(AGENT_ORIGIN_ENV, "").strip()
    if explicit:
        return explicit.rstrip("/")
    host = os.environ.get("NEURO_SAN_SERVER_HOST", "127.0.0.1")
    if host in {"localhost", "0.0.0.0"}:
        host = "127.0.0.1"
    port = os.environ.get("NEURO_SAN_SERVER_HTTP_PORT", "8080")
    return f"http://{host}:{port}"


def create_app() -> web.Application:
    """Build the flow API application."""
    app = web.Application()
    app.router.add_get("/healthz", healthz)
    app.router.add_get("/api/flow/status", status)
    app.router.add_get("/api/flow/networks", networks)
    app.router.add_get("/api/flow/networks/{network_id:.*}", network_detail)
    app.router.add_post("/api/flow/chat", chat)
    app.router.add_route("*", "/api/{path:.*}", proxy_agent)
    return app


async def healthz(_request: web.Request) -> web.Response:
    """Liveness probe for the flow API."""
    return web.json_response({"status": "ok", "product": "mas-studio"})


async def status(_request: web.Request) -> web.Response:
    """Return starter catalog status and whether a local model is reachable."""
    model = local_model_status()
    return web.json_response(
        {
            "product": "mas-studio",
            "ui": "mas-studio flow",
            "chat_available": bool(model["available"]),
            "chat_message": model["message"] or "",
            "model": model,
            "networks": [item["id"] for item in list_networks()],
        }
    )


async def networks(_request: web.Request) -> web.Response:
    """List starter networks."""
    return web.json_response({"networks": list_networks()})


async def network_detail(request: web.Request) -> web.Response:
    """Return one starter network."""
    network_id = unquote(request.match_info["network_id"]).strip("/")
    payload = get_network(network_id)
    if payload is None:
        return web.json_response({"error": "Unknown network"}, status=404)
    model = local_model_status()
    payload = dict(payload)
    payload["chat_available"] = bool(model["available"])
    payload["chat_message"] = model["message"] or ""
    return web.json_response(payload)


async def chat(request: web.Request) -> web.Response:
    """Send one chat turn to a starter network when a local model is available."""
    model = local_model_status()
    if not model["available"]:
        return web.json_response({"error": CHAT_NEEDS_LOCAL_MODEL, "chat_available": False}, status=503)
    try:
        body = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"error": "Chat needs a JSON body."}, status=400)
    network_id = str(body.get("network", "")).strip().strip("/")
    message = str(body.get("message", "")).strip()
    if get_network(network_id) is None:
        return web.json_response({"error": "Unknown network"}, status=404)
    if not message:
        return web.json_response({"error": "Type a message to chat."}, status=400)
    target = f"{agent_origin()}/api/v1/{network_id}/streaming_chat"
    payload: dict[str, Any] = {"user_message": {"text": message}}
    sly_data = body.get("sly_data")
    if isinstance(sly_data, dict):
        payload["sly_data"] = sly_data
    timeout = aiohttp.ClientTimeout(total=120)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(target, json=payload, headers=_forward(request)) as upstream:
                text = await upstream.text()
                if upstream.status >= 400:
                    return web.json_response(
                        {"error": "The local model did not answer.", "detail": text[:500]},
                        status=502,
                    )
                reply = _extract_reply(text)
                return web.json_response({"reply": reply, "network": network_id})
    except aiohttp.ClientError:
        return web.json_response({"error": "The agent server did not answer."}, status=502)


async def proxy_agent(request: web.Request) -> web.StreamResponse:
    """Proxy remaining /api calls to the agent server."""
    target = f"{agent_origin()}{request.path_qs}"
    timeout = aiohttp.ClientTimeout(total=60)
    data = await request.read() if request.can_read_body else None
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.request(request.method, target, data=data, headers=_forward(request)) as upstream:
                body = await upstream.read()
                response = web.Response(body=body, status=upstream.status)
                content_type = upstream.headers.get("Content-Type")
                if content_type:
                    response.headers["Content-Type"] = content_type
                return response
    except aiohttp.ClientError:
        return web.json_response({"error": "The agent server did not answer."}, status=502)


def _forward(request: web.Request) -> dict[str, str]:
    """Forward the content type and the signed-in user id to the agent server."""
    headers = {}
    content_type = request.headers.get("Content-Type")
    if content_type:
        headers["Content-Type"] = content_type
    user_id = request.headers.get("user_id")
    if user_id:
        headers["user_id"] = user_id
    return headers


def _extract_reply(raw: str) -> str:
    """Pull assistant text out of a streaming-chat payload."""
    chunks: list[str] = []
    for line in raw.splitlines() or [raw]:
        line = line.strip()
        if not line:
            continue
        try:
            payload: Any = json.loads(line)
        except json.JSONDecodeError:
            chunks.append(line)
            continue
        text = _text_from_payload(payload)
        if text:
            chunks.append(text)
    if chunks:
        return "\n".join(chunks)
    return raw.strip()


def _text_from_payload(payload: Any) -> str:
    if isinstance(payload, str):
        return payload
    if not isinstance(payload, dict):
        return ""
    for key in ("text", "reply", "message"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    response = payload.get("response")
    if isinstance(response, dict):
        text = response.get("text")
        if isinstance(text, str):
            return text
    user_message = payload.get("user_message")
    if isinstance(user_message, dict):
        text = user_message.get("text")
        if isinstance(text, str):
            return text
    return ""


def main() -> None:
    """Start the flow API on loopback."""
    host = os.environ.get("MAS_STUDIO_FLOW_HOST", "127.0.0.1")
    port = int(os.environ.get("MAS_STUDIO_FLOW_PORT", "8090"))
    web.run_app(create_app(), host=host, port=port, print=None)


if __name__ == "__main__":
    main()
