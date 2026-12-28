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

"""Hosted login checks that do not start the agent server."""

import os
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient
from aiohttp.test_utils import TestServer

from mas_studio.discovery.served_network_lister import ServedNetworkLister
from mas_studio.hosted.auth import COOKIE_NAME
from mas_studio.hosted.auth import HostedAuthError
from mas_studio.hosted.auth import authenticate
from mas_studio.hosted.auth import issue_session
from mas_studio.hosted.auth import load_users
from mas_studio.hosted.auth import read_session
from mas_studio.hosted.auth import require_session_secret
from mas_studio.hosted.gateway import create_app
from mas_studio.hosted.gateway import rewrite_ui_body
from mas_studio.hosted.isolation import HostedCloudError
from mas_studio.hosted.isolation import reject_public_cloud_settings
from mas_studio.hosted.settings import apply_hosted_environment

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET = b"0123456789abcdef0123456789abcdef"


def test_missing_session_secret_fails_closed() -> None:
    """The hosted app refuses to start without a long session secret."""
    with pytest.raises(HostedAuthError):
        require_session_secret({})
    with pytest.raises(HostedAuthError):
        require_session_secret({"MAS_STUDIO_SESSION_SECRET": "short"})


def test_users_are_required_and_hashed() -> None:
    """Hosted users load from the environment and authenticate by password."""
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one,bob:password-two"})
    assert authenticate(users, "alice", "password-one")
    assert not authenticate(users, "alice", "wrong-password")
    assert not authenticate(users, "nobody", "password-one")
    with pytest.raises(HostedAuthError):
        load_users({})


def test_session_cookie_round_trip() -> None:
    """A signed session cookie returns the username until it expires or is forged."""
    cookie = issue_session(SECRET, "alice", now=1_000)
    assert read_session(SECRET, cookie, now=1_001) == "alice"
    assert read_session(SECRET, cookie, now=1_000 + 12 * 60 * 60 + 1) is None
    assert read_session(SECRET, cookie + "x", now=1_001) is None


def test_ui_rewrite_changes_the_served_title() -> None:
    """The gateway rewrites the prebuilt UI title when it serves HTML."""
    page = b'<html><title>Neuro AI MAA</title><link href="/nsflow.svg"></html>'
    rewritten = rewrite_ui_body(page, "text/html").decode("utf-8")
    assert "<title>mas-studio</title>" in rewritten
    assert "Neuro AI MAA" not in rewritten
    assert "/mas-studio-icon.png" in rewritten


def test_hosted_environment_uses_multiuser_hardening(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hosted defaults turn on reservations and keep model calls on a local address."""
    original = dict(os.environ)
    for name in (
        "AGENT_MANIFEST_FILE",
        "AGENT_TOOL_PATH",
        "AGENT_TOOLBOX_INFO_FILE",
        "AGENT_NETWORK_DESIGNER_TOOLBOX_INFO_FILE",
        "MCP_SERVERS_INFO_FILE",
        "AGENT_NETWORK_DESIGNER_PROGRESS_STYLE",
        "PYTHONPATH",
        "OPENAI_API_KEY",
        "MAS_STUDIO_HOSTED_RUNTIME",
    ):
        monkeypatch.delenv(name, raising=False)
    apply_hosted_environment(REPO_ROOT)
    hosted_manifests = os.environ["AGENT_MANIFEST_FILE"].split(os.pathsep)
    assert hosted_manifests == [
        str(REPO_ROOT / "registries" / "manifest.hocon"),
        str(REPO_ROOT / "registries" / "manifest_multiuser_overlay.hocon"),
        str(REPO_ROOT / "registries" / "manifest_hosted_public.hocon"),
        str(REPO_ROOT / "registries" / "manifest_hosted.hocon"),
    ]
    served = ServedNetworkLister(hosted_manifests, base_dir=str(REPO_ROOT)).list_names()
    assert "/basic/hello_world" in served
    assert "/basic/music_nerd" in served
    assert "/tools/internet_info_gatherer" not in served
    assert os.environ["AGENT_TOOL_PATH_ONLY"] == "true"
    assert os.environ["AGENT_NETWORK_DESIGNER_USE_RESERVATIONS"] == "true"
    assert os.environ["AGENT_NETWORK_DESIGNER_TOOLBOX_INFO_FILE"].endswith("empty_toolbox.hocon")
    assert os.environ["MCP_SERVERS_INFO_FILE"].endswith("empty_mcp.hocon")
    runtime = Path(os.environ["MAS_STUDIO_HOSTED_RUNTIME"])
    llm_config = (runtime / "config" / "llm_config.hocon").read_text(encoding="utf-8")
    assert "127.0.0.1:11434" in llm_config
    assert "gpt-5.2" not in llm_config
    assert os.environ["OPENAI_API_BASE"].startswith("http://127.0.0.1:")
    os.environ.clear()
    os.environ.update(original)


def test_experimental_flask_secret_is_not_hardcoded() -> None:
    """Experimental Flask apps no longer ship the placeholder secret."""
    for relative in (
        "apps/cruse/interface_flask.py",
        "apps/conscious_assistant/interface_flask.py",
    ):
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        assert 'SECRET_KEY"] = "secret!"' not in text
        assert "MAS_STUDIO_FLASK_SECRET" in text


def test_docker_hardening_and_hosted_entrypoint() -> None:
    """The hosted image keeps the multi-user exclusions and starts the login gateway."""
    dockerfile = (REPO_ROOT / "deploy" / "Dockerfile").read_text(encoding="utf-8")
    assert 'AGENT_TOOL_PATH_ONLY="true"' in dockerfile
    assert 'AGENT_NETWORK_DESIGNER_USE_RESERVATIONS="true"' in dockerfile
    assert "manifest_multiuser_overlay.hocon" in dockerfile
    assert "agent_network_designer_toolbox_info_multiuser.hocon" in dockerfile
    assert "coded_tools/file_management" in dockerfile
    assert "disable_middleware.sh" in dockerfile
    assert "hosted_entrypoint.sh" in dockerfile
    assert "EXPOSE 8000" in dockerfile
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "mas-studio is not Neuro SAN, Cognizant, or nsflow" not in readme
    assert (REPO_ROOT / "LICENSE.txt").is_file()


def test_hosted_rejects_public_cloud_credentials() -> None:
    """Hosted startup refuses a public cloud key or a public model endpoint."""
    with pytest.raises(HostedCloudError):
        reject_public_cloud_settings({"OPENAI_API_KEY": "sk-live-cloud-key-value"})
    with pytest.raises(HostedCloudError):
        reject_public_cloud_settings({"MAS_STUDIO_LOCAL_MODEL_URL": "https://api.openai.com/v1"})
    reject_public_cloud_settings({"OPENAI_API_KEY": "YOUR_OPENAI_API_KEY"})
    reject_public_cloud_settings({"MAS_STUDIO_LOCAL_MODEL_URL": "http://127.0.0.1:11434/v1"})


@pytest.mark.asyncio
async def test_gateway_rejects_anonymous_ui_and_api_and_allows_login() -> None:  # pylint: disable=too-many-locals
    """Unauthenticated UI and API calls fail. A signed-in request reaches the upstream."""

    async def upstream(request: web.Request) -> web.Response:
        if request.path.endswith("/connectivity"):
            return web.json_response({"connectivity_info": [{"ok": True}]})
        if request.path == "/":
            return web.Response(
                text="<html><title>Neuro AI MAA</title></html>",
                content_type="text/html",
            )
        return web.Response(text="missing", status=404)

    upstream_app = web.Application()
    upstream_app.router.add_route("*", "/{path:.*}", upstream)
    upstream_server = TestServer(upstream_app)
    await upstream_server.start_server()
    try:
        origin = str(upstream_server.make_url("/")).rstrip("/")
        users = load_users({"MAS_STUDIO_USERS": "alice:password-one"})
        gateway = create_app(users=users, secret=SECRET, ui_origin=origin, agent_origin=origin)
        client = TestClient(TestServer(gateway))
        await client.start_server()
        try:
            anonymous_ui = await client.get("/", allow_redirects=False)
            assert anonymous_ui.status in {302, 401}
            anonymous_api = await client.get("/api/v1/basic/hello_world/connectivity")
            assert anonymous_api.status == 401
            anonymous_agent = await client.get("/agent/api/v1/basic/hello_world/connectivity")
            assert anonymous_agent.status == 401

            failed = await client.post(
                "/login",
                data={"username": "alice", "password": "wrong-password"},
            )
            assert failed.status == 401
            assert "mas-studio" in await failed.text()

            login = await client.post(
                "/login",
                data={"username": "alice", "password": "password-one"},
                allow_redirects=False,
            )
            assert login.status == 302
            cookie = login.cookies[COOKIE_NAME].value
            headers = {"Cookie": f"{COOKIE_NAME}={cookie}"}

            page = await client.get("/", headers=headers)
            assert page.status == 200
            body = await page.text()
            assert "<title>mas-studio</title>" in body

            connectivity = await client.get(
                "/api/v1/basic/hello_world/connectivity",
                headers=headers,
            )
            assert connectivity.status == 200
            payload = await connectivity.json()
            assert payload["connectivity_info"][0]["ok"] is True
        finally:
            await client.close()
    finally:
        await upstream_server.close()
