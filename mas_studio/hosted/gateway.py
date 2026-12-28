# Copyright © 2025-2026 Cognizant Technology Solutions Corp, www.cognizant.com.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# END COPYRIGHT
# New file for the mas-studio hosted app.

"""Login gateway in front of the hosted mas-studio UI and agent API."""

from __future__ import annotations

import asyncio
import html
import time
from pathlib import Path
from urllib.parse import urlparse

from aiohttp import ClientSession
from aiohttp import WSMsgType
from aiohttp import web

from mas_studio.hosted.auth import COOKIE_NAME
from mas_studio.hosted.auth import authenticate
from mas_studio.hosted.auth import issue_session
from mas_studio.hosted.auth import read_session

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
    "content-encoding",
}
PUBLIC_PATHS = {"/login", "/logout", "/healthz", "/mas-studio-icon.png"}
ICON_PATH = Path(__file__).with_name("mas-studio-icon.png")
LOGIN_FAILURE_LIMIT = 5
LOGIN_FAILURE_WINDOW_SECONDS = 60
LOGIN_FAILURE_MAP_LIMIT = 1024

# Product strings that ship inside the prebuilt UI package. The hosted gateway
# rewrites them when it serves the UI, because this repository does not contain
# that UI source.
UI_REWRITES = (
    ("<title>Neuro AI MAA</title>", "<title>mas-studio flow</title>"),
    ("Neuro AI - Multi-Agent Accelerator Client", "mas-studio flow"),
    ('href="/nsflow.svg"', 'href="/mas-studio-icon.png"'),
)


def login_page(error: str = "") -> str:
    """Return the mas-studio login page."""
    error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>mas-studio</title>
    <link rel="icon" href="/mas-studio-icon.png">
    <style>
      :root {{
        --ink: #24163f;
        --muted: #5c5274;
        --line: #d8c9f0;
        --paper: #f4eefc;
        --card: #ffffff;
        --header: #2c1458;
        --header-ink: #f7f1ff;
        --accent: #6b34c9;
        --accent-dark: #4d2199;
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        min-height: 100vh;
        font-family: "Segoe UI", "Trebuchet MS", sans-serif;
        background:
          radial-gradient(circle at top right, rgba(107, 52, 201, 0.12), transparent 28rem),
          var(--paper);
        color: var(--ink);
        line-height: 1.5;
      }}
      .top {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.95rem 1.5rem;
        background: var(--header);
        color: var(--header-ink);
        box-shadow: 0 8px 20px rgba(28, 10, 56, 0.28);
      }}
      .top img {{
        background: #ffffff;
        border-radius: 10px;
        padding: 3px;
      }}
      .brand-copy {{ display: flex; flex-direction: column; line-height: 1.15; }}
      .brand-product {{
        font-size: 0.78rem;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #d8c6f7;
      }}
      .brand-ui {{ font-size: 1.15rem; font-weight: 700; }}
      main {{
        max-width: 24rem;
        margin: 8vh auto 2rem;
        background: var(--card);
        padding: 1.6rem 1.5rem 1.7rem;
        border: 1px solid var(--line);
        border-top: 4px solid var(--accent);
        border-radius: 16px;
        box-shadow: 0 12px 28px rgba(44, 20, 88, 0.1);
      }}
      h1 {{ text-align: center; font-size: 1.45rem; margin: 0 0 0.35rem; }}
      .lead {{ text-align: center; color: var(--muted); margin: 0 0 1.1rem; }}
      label {{ display: block; margin: 0.8rem 0 0.3rem; font-weight: 600; }}
      input {{
        width: 100%;
        padding: 0.7rem 0.8rem;
        border: 1px solid var(--line);
        border-radius: 10px;
        font: inherit;
        color: var(--ink);
      }}
      input:focus {{ outline: 2px solid #c3a6f0; border-color: var(--accent); }}
      button {{
        margin-top: 1.25rem;
        width: 100%;
        padding: 0.75rem;
        background: var(--accent);
        color: white;
        border: 0;
        border-radius: 10px;
        font: inherit;
        font-weight: 700;
        cursor: pointer;
      }}
      button:hover {{ background: var(--accent-dark); }}
      .error {{
        color: #9b1c1c;
        background: #fdecec;
        border: 1px solid #f0c2c2;
        border-radius: 10px;
        padding: 0.65rem 0.75rem;
      }}
      @media (max-width: 760px) {{
        main {{ margin: 1.2rem 0.9rem 2rem; }}
        .top {{ padding: 0.85rem 0.9rem; }}
      }}
    </style>
  </head>
  <body>
    <header class="top">
      <img src="/mas-studio-icon.png" alt="mas-studio" width="40" height="40">
      <span class="brand-copy">
        <span class="brand-product">mas-studio</span>
        <span class="brand-ui">mas-studio flow</span>
      </span>
    </header>
    <main>
      <h1>Sign in</h1>
      <p class="lead">Open mas-studio flow after you sign in.</p>
      {error_html}
      <form method="post" action="/login">
        <label for="username">Username</label>
        <input id="username" name="username" autocomplete="username" required>
        <label for="password">Password</label>
        <input id="password" name="password" type="password" autocomplete="current-password" required>
        <button type="submit">Sign in</button>
      </form>
    </main>
  </body>
</html>
"""


def rewrite_ui_body(body: bytes, content_type: str) -> bytes:
    """Rewrite hosted UI product strings in HTML and JavaScript responses."""
    lowered = content_type.lower()
    if "text/html" not in lowered and "javascript" not in lowered:
        return body
    text = body.decode("utf-8", errors="surrogateescape")
    for old, new in UI_REWRITES:
        text = text.replace(old, new)
    return text.encode("utf-8", errors="surrogateescape")


def _wants_html(request: web.Request) -> bool:
    """Return True when the client is a browser navigation rather than an API call."""
    if (
        request.path.startswith("/api/")
        or request.path.startswith("/agent/")
        or request.path == "/agent"
        or request.path.startswith("/mcp")
    ):
        return False
    accept = request.headers.get("Accept", "")
    return "text/html" in accept or accept in ("", "*/*")


def create_app(
    *,
    users: dict[str, str],
    secret: bytes,
    ui_origin: str,
    agent_origin: str,
    cookie_secure: bool = False,
) -> web.Application:
    """Build the hosted gateway application."""
    app = web.Application()
    app["users"] = users
    app["secret"] = secret
    app["ui_origin"] = ui_origin.rstrip("/")
    app["agent_origin"] = agent_origin.rstrip("/")
    app["cookie_secure"] = cookie_secure
    app["login_failures"] = {}
    app.router.add_get("/healthz", healthz)
    app.router.add_get("/mas-studio-icon.png", icon)
    app.router.add_get("/login", login_get)
    app.router.add_post("/login", login_post)
    app.router.add_route("*", "/logout", logout)
    app.router.add_route("*", "/{path:.*}", proxy)
    return app


async def healthz(_request: web.Request) -> web.Response:
    """Liveness probe for the gateway. It does not expose the UI or the agent API."""
    return web.json_response({"status": "ok", "product": "mas-studio"})


async def icon(_request: web.Request) -> web.FileResponse:
    """Serve the mas-studio icon."""
    return web.FileResponse(ICON_PATH)


async def login_get(request: web.Request) -> web.Response:
    """Show the login form, or send an already signed-in user to the UI."""
    if _current_user(request):
        raise web.HTTPFound("/")
    return web.Response(text=login_page(), content_type="text/html")


async def login_post(request: web.Request) -> web.Response:
    """Check the submitted credentials and set a session cookie."""
    if not _same_origin_login(request):
        return web.Response(text=login_page("Sign-in failed."), content_type="text/html", status=403)
    form = await request.post()
    username = str(form.get("username", "")).strip()
    password = str(form.get("password", ""))
    client = _login_client(request, username)
    # Reserve the attempt before the password check so a burst cannot pass the limit.
    if not _reserve_login_attempt(request.app["login_failures"], client):
        return web.Response(text=login_page("Sign-in failed."), content_type="text/html", status=429)
    # PBKDF2 is deliberately expensive. Keep it off the gateway event loop.
    matched = await asyncio.to_thread(authenticate, request.app["users"], username, password)
    if not matched:
        return web.Response(text=login_page("Sign-in failed."), content_type="text/html", status=401)
    request.app["login_failures"].pop(client, None)
    response = web.HTTPFound("/")
    response.set_cookie(
        COOKIE_NAME,
        issue_session(request.app["secret"], username),
        httponly=True,
        samesite="Lax",
        secure=bool(request.app["cookie_secure"]),
        path="/",
    )
    raise response


async def logout(_request: web.Request) -> web.Response:
    """Clear the session cookie."""
    response = web.HTTPFound("/login")
    response.del_cookie(COOKIE_NAME, path="/")
    raise response


async def proxy(request: web.Request) -> web.StreamResponse:
    """Require login, then proxy the UI and the agent API."""
    user = _current_user(request)
    if user is None:
        if _wants_html(request):
            raise web.HTTPFound("/login")
        return web.json_response({"error": "login required"}, status=401)

    if request.headers.get("Upgrade", "").lower() == "websocket":
        return await _proxy_websocket(request, user)

    origin, upstream_path = _upstream_target(request)
    target = _upstream_url(origin, upstream_path)
    headers = _forward_headers(request.headers, user)
    timeout = request.app.get("client_timeout")
    session_kwargs = {}
    if timeout is not None:
        session_kwargs["timeout"] = timeout
    async with ClientSession(**session_kwargs) as session:
        async with session.request(
            request.method,
            target,
            headers=headers,
            data=request.content if request.can_read_body else None,
            allow_redirects=False,
        ) as upstream:
            content_type = upstream.headers.get("Content-Type", "")
            rewrite = "text/html" in content_type.lower() or "javascript" in content_type.lower()
            response = web.StreamResponse(status=upstream.status, reason=upstream.reason)
            _copy_upstream_headers(upstream.headers, response)
            if rewrite:
                body = rewrite_ui_body(await upstream.read(), content_type)
                response.headers["Content-Length"] = str(len(body))
                await response.prepare(request)
                await response.write(body)
                await response.write_eof()
                return response
            await response.prepare(request)
            async for chunk in upstream.content.iter_chunked(64 * 1024):
                await response.write(chunk)
            await response.write_eof()
            return response


async def _proxy_websocket(request: web.Request, user: str) -> web.WebSocketResponse:
    """Proxy a browser websocket to the UI backend after login."""
    origin, upstream_path = _upstream_target(request)
    origin = origin.replace("http://", "ws://").replace("https://", "wss://")
    target = _upstream_url(origin, upstream_path)
    client_ws = web.WebSocketResponse()
    await client_ws.prepare(request)
    headers = _forward_headers(request.headers, user)
    async with ClientSession() as session:
        async with session.ws_connect(target, headers=headers) as upstream:

            async def client_to_upstream() -> None:
                async for message in client_ws:
                    if message.type == WSMsgType.TEXT:
                        await upstream.send_str(message.data)
                    elif message.type == WSMsgType.BINARY:
                        await upstream.send_bytes(message.data)
                    elif message.type in (WSMsgType.CLOSE, WSMsgType.ERROR):
                        break

            async def upstream_to_client() -> None:
                async for message in upstream:
                    if message.type == WSMsgType.TEXT:
                        await client_ws.send_str(message.data)
                    elif message.type == WSMsgType.BINARY:
                        await client_ws.send_bytes(message.data)
                    elif message.type in (WSMsgType.CLOSE, WSMsgType.ERROR):
                        break

            await asyncio.wait(
                [
                    asyncio.create_task(client_to_upstream()),
                    asyncio.create_task(upstream_to_client()),
                ],
                return_when=asyncio.FIRST_COMPLETED,
            )
    await client_ws.close()
    return client_ws


def _current_user(request: web.Request) -> str | None:
    """Return the signed-in username when the cookie is valid and the user is still configured."""
    username = read_session(request.app["secret"], request.cookies.get(COOKIE_NAME))
    if username is None or username not in request.app["users"]:
        return None
    return username


def _upstream_target(request: web.Request) -> tuple[str, str]:
    """Return the upstream origin and path for a hosted request.

    The UI backend serves the browser app and the same-origin agent routes the
    browser calls. Paths under ``/agent/`` go to the agent server itself, with
    that prefix removed, so an authenticated client can call the agent API
    directly. Both paths require login before this function runs.
    """
    path_qs = request.path_qs
    if request.path == "/agent" or request.path.startswith("/agent/"):
        stripped = path_qs[len("/agent") :] or "/"
        if not stripped.startswith("/"):
            stripped = "/" + stripped
        return request.app["agent_origin"], stripped
    if request.path == "/mcp" or request.path.startswith("/mcp/"):
        return request.app["agent_origin"], path_qs
    return request.app["ui_origin"], path_qs


def _copy_upstream_headers(headers: object, response: web.StreamResponse) -> None:
    """Copy upstream response headers except hop-by-hop headers."""
    for key, value in headers.items():  # type: ignore[attr-defined]
        if key.lower() not in HOP_BY_HOP:
            response.headers[key] = value


def _upstream_url(origin: str, path_qs: str) -> str:
    """Join a loopback origin with a request path that cannot name another host."""
    path = path_qs.split("?", 1)[0]
    if not path.startswith("/") or path.startswith("//") or "://" in path or "\\" in path:
        raise web.HTTPBadRequest(text="The hosted gateway only proxies local paths.")
    target = origin.rstrip("/") + path_qs
    expected = urlparse(origin)
    actual = urlparse(target)
    if actual.scheme != expected.scheme or actual.netloc != expected.netloc:
        raise web.HTTPBadRequest(text="The hosted gateway only proxies local paths.")
    return target


def _same_origin_login(request: web.Request) -> bool:
    """Return True when the login post comes from this gateway's public origin."""
    origin = request.headers.get("Origin", "").strip()
    candidate = origin or request.headers.get("Referer", "").strip()
    if not candidate:
        return False
    parsed = urlparse(candidate)
    scheme, host = _public_origin(request)
    return parsed.scheme == scheme and parsed.netloc == host


def _public_origin(request: web.Request) -> tuple[str, str]:
    """Return the browser-facing scheme and host, including TLS ended at a proxy."""
    scheme = request.scheme
    host = request.host
    if _from_loopback_proxy(request):
        forwarded_proto = request.headers.get("X-Forwarded-Proto", "").split(",", 1)[0].strip().lower()
        forwarded_host = request.headers.get("X-Forwarded-Host", "").split(",", 1)[0].strip()
        if forwarded_proto in {"http", "https"}:
            scheme = forwarded_proto
        if forwarded_host:
            host = forwarded_host
    return scheme, host


def _from_loopback_proxy(request: web.Request) -> bool:
    """Return True when the immediate peer is a local reverse proxy."""
    return (request.remote or "") in {"127.0.0.1", "::1"}


def _login_client(request: web.Request, username: str) -> str:
    """Return the rate-limit key for one username and one client address."""
    address = request.remote or "unknown"
    if _from_loopback_proxy(request):
        forwarded = request.headers.get("X-Forwarded-For", "").split(",", 1)[0].strip()
        if forwarded:
            address = forwarded
    return f"{address}\n{username}"


def _reserve_login_attempt(failures: dict[str, list[float]], client: str, now: float | None = None) -> bool:
    """Record one login attempt and return False when this client is already limited."""
    current = time.time() if now is None else now
    _prune_login_failures(failures, current)
    recent = failures.get(client, [])
    if len(recent) >= LOGIN_FAILURE_LIMIT:
        return False
    recent.append(current)
    failures[client] = recent
    _prune_login_failures(failures, current)
    return True


def _prune_login_failures(failures: dict[str, list[float]], now: float) -> None:
    """Drop expired attempts and keep the failure map within its size limit."""
    stale = []
    for client, stamps in failures.items():
        recent = [stamp for stamp in stamps if now - stamp < LOGIN_FAILURE_WINDOW_SECONDS]
        if recent:
            failures[client] = recent
        else:
            stale.append(client)
    for client in stale:
        failures.pop(client, None)
    overflow = len(failures) - LOGIN_FAILURE_MAP_LIMIT
    if overflow <= 0:
        return
    oldest = sorted(failures, key=lambda client: max(failures[client]))
    for client in oldest[:overflow]:
        failures.pop(client, None)


def _forward_headers(headers: object, user: str) -> dict[str, str]:
    """Copy request headers for the upstream call and attach the signed-in user."""
    forwarded: dict[str, str] = {}
    items = headers.items()  # type: ignore[attr-defined]
    for key, value in items:
        lowered = key.lower()
        if (
            lowered in HOP_BY_HOP
            or lowered == "cookie"
            or lowered == "accept-encoding"
            or lowered == "user_id"
            or lowered == "x-mas-studio-user"
        ):
            continue
        forwarded[key] = value
    forwarded["Accept-Encoding"] = "identity"
    forwarded["X-Mas-Studio-User"] = user
    forwarded["user_id"] = user
    return forwarded
