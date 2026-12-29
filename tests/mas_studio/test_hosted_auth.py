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
import re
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
from mas_studio.hosted.gateway import login_page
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
    with pytest.raises(HostedAuthError):
        require_session_secret({"MAS_STUDIO_SESSION_SECRET": "replace-with-a-long-random-secret"})


def test_users_are_required_and_hashed() -> None:
    """Hosted users load from the environment and authenticate by password."""
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one,bob:password-two"})
    assert authenticate(users, "alice", "password-one")
    assert not authenticate(users, "alice", "wrong-password")
    assert not authenticate(users, "nobody", "password-one")
    with pytest.raises(HostedAuthError):
        load_users({})
    with pytest.raises(HostedAuthError):
        load_users({"MAS_STUDIO_USERS": "alice:password-one,alice:password-two"})


def test_session_cookie_round_trip() -> None:
    """A signed session cookie returns the username until it expires or is forged."""
    cookie = issue_session(SECRET, "alice", now=1_000)
    assert read_session(SECRET, cookie, now=1_001) == "alice"
    assert read_session(SECRET, cookie, now=1_000 + 12 * 60 * 60 + 1) is None
    assert read_session(SECRET, cookie + "x", now=1_001) is None
    dotted = issue_session(SECRET, "alice.ops", now=1_000)
    assert read_session(SECRET, dotted, now=1_001) == "alice.ops"


class TestLoginPageStudioLook:  # pylint: disable=too-few-public-methods
    """Hosted login page branding."""

    def test_login_page_uses_the_studio_look(self) -> None:
        """The hosted login page uses the mas-studio icon and the slate and teal studio header."""
        page = login_page()
        assert "<title>mas-studio</title>" in page
        assert "/mas-studio-icon.png" in page
        assert "mas-studio flow" in page
        assert "--header: #134e4a" in page
        assert "--paper: #f1f5f9" in page
        assert "#2c1458" not in page
        assert "Sign in" in page
        for forbidden in ("Cognizant", "Neuro AI", "nsflow", "NeuroSan"):
            assert forbidden not in page
        assert re.search(r"\bSAN\b", page) is None


def test_ui_rewrite_changes_the_served_title() -> None:
    """The gateway rewrites the prebuilt UI title when it serves HTML."""
    page = b'<html><title>Neuro AI MAA</title><link href="/nsflow.svg"></html>'
    rewritten = rewrite_ui_body(page, "text/html").decode("utf-8")
    assert "<title>mas-studio flow</title>" in rewritten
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
    assert {"/basic/notes", "/basic/calculator", "/basic/documents"} <= set(served)
    assert "/basic/hello_world" not in served
    assert "/tools/internet_info_gatherer" not in served
    assert os.environ["AGENT_TOOL_PATH_ONLY"] == "true"
    assert os.environ["AGENT_NETWORK_DESIGNER_USE_RESERVATIONS"] == "true"
    assert os.environ["AGENT_NETWORK_DESIGNER_TOOLBOX_INFO_FILE"].endswith("empty_toolbox.hocon")
    assert os.environ["MCP_SERVERS_INFO_FILE"].endswith("empty_mcp.hocon")
    assert os.environ["AGENT_FORWARDED_REQUEST_METADATA"] == "request_id user_id"
    runtime = Path(os.environ["MAS_STUDIO_HOSTED_RUNTIME"])
    data_dir = Path(os.environ["MAS_STUDIO_DATA_DIR"])
    assert data_dir == runtime / "data"
    assert data_dir.is_dir()
    probe = data_dir / "notes" / ".write-check"
    probe.write_text("ok", encoding="utf-8")
    probe.unlink()
    assert not (runtime / "coded_tools" / "file_management").exists()
    assert not (runtime / "package_coded_tools" / "file_management").exists()
    assert not (runtime / "package_coded_tools" / "anthropic_code_execution.py").exists()
    assert str(runtime / "coded_tools") in os.environ["AGENT_TOOL_PATH"]
    assert "mas_studio.coded_tools" not in os.environ["AGENT_TOOL_PATH"]
    assert os.environ["PYTHONPATH"].split(os.pathsep)[0] == str(runtime)
    llm_config = (runtime / "config" / "llm_config.hocon").read_text(encoding="utf-8")
    assert "127.0.0.1:11434" in llm_config
    assert "gpt-5.2" not in llm_config
    assert os.environ["OPENAI_API_BASE"].startswith("http://127.0.0.1:")
    os.environ.clear()
    os.environ.update(original)


def test_experimental_apps_are_not_shipped() -> None:
    """The Node frontend and Python backend do not launch the old experimental apps."""
    assert not (REPO_ROOT / "apps").exists()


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

    seen_user_ids: list[str] = []

    async def upstream(request: web.Request) -> web.Response:
        seen_user_ids.append(request.headers.get("user_id", ""))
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
            assert anonymous_ui.status == 302
            assert anonymous_ui.headers.get("Location") == "/login"
            anonymous_api = await client.get("/api/v1/basic/notes/connectivity")
            assert anonymous_api.status == 401
            anonymous_agent = await client.get("/agent/api/v1/basic/notes/connectivity")
            assert anonymous_agent.status == 401

            gateway_origin = str(client.make_url("/")).rstrip("/")
            failed = await client.post(
                "/login",
                data={"username": "alice", "password": "wrong-password"},
                headers={"Origin": gateway_origin},
            )
            assert failed.status == 401
            assert "mas-studio" in await failed.text()

            cross_site = await client.post(
                "/login",
                data={"username": "alice", "password": "password-one"},
                headers={"Origin": "https://evil.example"},
                allow_redirects=False,
            )
            assert cross_site.status == 403
            assert COOKIE_NAME not in cross_site.cookies

            login = await client.post(
                "/login",
                data={"username": "alice", "password": "password-one"},
                headers={"Origin": gateway_origin},
                allow_redirects=False,
            )
            assert login.status == 302
            cookie = login.cookies[COOKIE_NAME].value
            headers = {"Cookie": f"{COOKIE_NAME}={cookie}"}

            page = await client.get("/", headers=headers)
            assert page.status == 200
            body = await page.text()
            assert "<title>mas-studio flow</title>" in body

            removed = create_app(users={}, secret=SECRET, ui_origin=origin, agent_origin=origin)
            removed_client = TestClient(TestServer(removed))
            await removed_client.start_server()
            try:
                stale = await removed_client.get("/", headers=headers, allow_redirects=False)
                assert stale.status == 302
            finally:
                await removed_client.close()

            connectivity = await client.get(
                "/api/v1/basic/notes/connectivity",
                headers={**headers, "User_Id": "mallory"},
            )
            assert connectivity.status == 200
            payload = await connectivity.json()
            connectivity_info = payload.get("connectivity_info")
            assert connectivity_info is not None
            assert connectivity_info[0].get("ok") is True
            assert seen_user_ids[-1] == "alice"

            foreign = await client.get(
                "/http://example.invalid/latest/meta-data/",
                headers=headers,
            )
            assert foreign.status == 400

            missing_origin = await client.post(
                "/login",
                data={"username": "alice", "password": "password-one"},
                allow_redirects=False,
            )
            assert missing_origin.status == 403
            assert COOKIE_NAME not in missing_origin.cookies
        finally:
            await client.close()
    finally:
        await upstream_server.close()


@pytest.mark.asyncio
async def test_repeated_failed_logins_are_limited() -> None:
    """Repeated failed logins from one client are refused before another password check."""
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one,bob:password-two"})
    gateway = create_app(
        users=users,
        secret=SECRET,
        ui_origin="http://127.0.0.1:9",
        agent_origin="http://127.0.0.1:9",
    )
    client = TestClient(TestServer(gateway))
    await client.start_server()
    try:
        gateway_origin = str(client.make_url("/")).rstrip("/")
        for _ in range(5):
            failed = await client.post(
                "/login",
                data={"username": "alice", "password": "wrong-password"},
                headers={"Origin": gateway_origin},
            )
            assert failed.status == 401
        blocked = await client.post(
            "/login",
            data={"username": "alice", "password": "password-one"},
            headers={"Origin": gateway_origin},
            allow_redirects=False,
        )
        assert blocked.status == 429
        assert COOKIE_NAME not in blocked.cookies

        other_user = await client.post(
            "/login",
            data={"username": "bob", "password": "wrong-password"},
            headers={"Origin": gateway_origin},
        )
        assert other_user.status == 401
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_https_login_behind_a_local_proxy_is_accepted() -> None:
    """A public HTTPS sign-in is accepted when TLS ends at a local reverse proxy."""
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one"})
    gateway = create_app(
        users=users,
        secret=SECRET,
        ui_origin="http://127.0.0.1:9",
        agent_origin="http://127.0.0.1:9",
    )
    client = TestClient(TestServer(gateway))
    await client.start_server()
    try:
        host = client.make_url("/").authority
        login = await client.post(
            "/login",
            data={"username": "alice", "password": "password-one"},
            headers={
                "Origin": f"https://{host}",
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Host": host,
            },
            allow_redirects=False,
        )
        assert login.status == 302
        assert COOKIE_NAME in login.cookies
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_login_burst_cannot_bypass_the_failure_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Concurrent failed logins are counted before the password checks finish."""
    import asyncio

    from mas_studio.hosted import gateway as gateway_module

    started = 0

    async def slow_check(func: object, /, *args: object, **kwargs: object) -> object:
        nonlocal started
        started += 1
        await asyncio.sleep(0.05)
        return func(*args, **kwargs)

    monkeypatch.setattr(gateway_module.asyncio, "to_thread", slow_check)
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one"})
    gateway = create_app(
        users=users,
        secret=SECRET,
        ui_origin="http://127.0.0.1:9",
        agent_origin="http://127.0.0.1:9",
    )
    client = TestClient(TestServer(gateway))
    await client.start_server()
    try:
        gateway_origin = str(client.make_url("/")).rstrip("/")

        async def fail_once() -> int:
            response = await client.post(
                "/login",
                data={"username": "alice", "password": "wrong-password"},
                headers={"Origin": gateway_origin},
            )
            return response.status

        statuses = await asyncio.gather(*[fail_once() for _ in range(8)])
        assert statuses.count(401) == 5
        assert statuses.count(429) == 3
        assert started == 5
    finally:
        await client.close()


def test_failed_login_map_stays_bounded() -> None:
    """Expired and excess client entries are removed from the failed-login map."""
    from mas_studio.hosted.gateway import LOGIN_FAILURE_MAP_LIMIT
    from mas_studio.hosted.gateway import _prune_login_failures
    from mas_studio.hosted.gateway import _reserve_login_attempt

    failures: dict[str, list[float]] = {}
    for index in range(LOGIN_FAILURE_MAP_LIMIT + 25):
        assert _reserve_login_attempt(failures, f"client-{index}", now=1000.0)
    assert len(failures) == LOGIN_FAILURE_MAP_LIMIT
    _prune_login_failures(failures, now=1000.0 + 61)
    assert failures == {}


def test_hosted_tool_guard_does_not_need_deploy_stubs() -> None:
    """Wheel installs can disable middleware without the deploy directory."""
    source = (REPO_ROOT / "mas_studio" / "hosted" / "tool_guard.py").read_text(encoding="utf-8")
    assert "deploy" not in source
    assert "disabled_shell_tool" not in source


def test_hosted_agent_server_uses_the_configured_http_port(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hosted agent server passes the configured HTTP port to the runtime."""
    import sys

    from mas_studio.hosted import agent_server
    from mas_studio.runner import neuro_san_server_wrapper

    seen: dict[str, object] = {}

    class FakeWrapper:
        """Record the port the hosted server process would start with."""

        def run(self) -> None:
            """Capture argv and the agent HTTP port."""
            seen["argv"] = list(sys.argv)
            seen["port"] = os.environ.get("AGENT_HTTP_PORT")

    monkeypatch.setenv("NEURO_SAN_SERVER_HTTP_PORT", "18080")
    monkeypatch.delenv("MAS_STUDIO_HOSTED_RUNTIME", raising=False)
    monkeypatch.setattr(agent_server, "install_loopback_binds", lambda: None)
    monkeypatch.setattr(agent_server, "install_hosted_tool_guards", lambda: None)
    monkeypatch.setattr(neuro_san_server_wrapper, "NeuroSanServerWrapper", FakeWrapper)
    original_argv = list(sys.argv)
    try:
        agent_server.main()
    finally:
        sys.argv = original_argv
    assert seen["port"] == "18080"
    assert seen["argv"] == [original_argv[0], "--http_port", "18080"]


def test_hosted_tool_guard_disables_shell_middleware() -> None:
    """Hosted startup refuses the shell middleware outside the Docker image."""
    from langchain.agents.middleware import ShellToolMiddleware

    from mas_studio.hosted.tool_guard import install_hosted_tool_guards

    already_imported = ShellToolMiddleware
    install_hosted_tool_guards()
    from langchain.agents.middleware import ShellToolMiddleware as guarded

    with pytest.raises(RuntimeError, match="disabled"):
        guarded()
    with pytest.raises(RuntimeError, match="disabled"):
        already_imported()


def test_hosted_tool_guard_loads_before_langchain_middleware() -> None:
    """A fresh hosted process can install the shell stub before LangChain imports it."""
    import subprocess
    import sys

    script = (
        "from mas_studio.hosted.tool_guard import install_hosted_tool_guards\n"
        "install_hosted_tool_guards()\n"
        "from langchain.agents.middleware import ShellToolMiddleware\n"
        "try:\n"
        "    ShellToolMiddleware()\n"
        "except RuntimeError as exc:\n"
        "    assert 'disabled' in str(exc)\n"
        "else:\n"
        "    raise SystemExit('shell middleware was not disabled')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_generated_session_secret_is_accepted() -> None:
    """A generated session secret is accepted at startup."""
    secret = "0123456789abcdef0123456789abcdef"
    assert require_session_secret({"MAS_STUDIO_SESSION_SECRET": secret}) == secret.encode("utf-8")


@pytest.mark.asyncio
async def test_login_checks_the_password_off_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    """Password checks run in a worker thread instead of on the gateway event loop."""
    import asyncio

    from mas_studio.hosted import gateway as gateway_module

    scheduled: list[object] = []
    real_to_thread = asyncio.to_thread

    async def spy(func: object, /, *args: object, **kwargs: object) -> object:
        scheduled.append(func)
        return await real_to_thread(func, *args, **kwargs)

    monkeypatch.setattr(gateway_module.asyncio, "to_thread", spy)
    users = load_users({"MAS_STUDIO_USERS": "alice:password-one"})
    gateway = create_app(
        users=users,
        secret=SECRET,
        ui_origin="http://127.0.0.1:9",
        agent_origin="http://127.0.0.1:9",
    )
    client = TestClient(TestServer(gateway))
    await client.start_server()
    try:
        gateway_origin = str(client.make_url("/")).rstrip("/")
        failed = await client.post(
            "/login",
            data={"username": "alice", "password": "wrong-password"},
            headers={"Origin": gateway_origin},
        )
        assert failed.status == 401
        assert authenticate in scheduled
    finally:
        await client.close()


def test_hosted_launch_keeps_the_node_frontend() -> None:
    """Hosted launch starts the Node frontend and the flow API."""
    launch = (REPO_ROOT / "mas_studio" / "hosted" / "launch.py").read_text(encoding="utf-8")
    assert "frontend" in launch and "server.js" in launch
    assert "mas_studio.flow" in launch
    assert "nsflow.backend" not in launch
    assert "ui_server" not in launch
    assert not (REPO_ROOT / "mas_studio" / "hosted" / "ui_server.py").exists()
