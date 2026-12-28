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

"""Start the hosted mas-studio UI, agent server, and login gateway."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from aiohttp import web

from mas_studio.commands.project_environment import ProjectEnvironment
from mas_studio.hosted.auth import HostedAuthError
from mas_studio.hosted.auth import load_users
from mas_studio.hosted.auth import require_session_secret
from mas_studio.hosted.gateway import create_app
from mas_studio.hosted.isolation import HostedCloudError
from mas_studio.hosted.settings import apply_hosted_environment


class HostedLauncher:
    """Run the multi-user mas-studio processes behind one login."""

    def __init__(self, root_dir: Path | None = None) -> None:
        """Create a launcher rooted at the current project directory."""
        self.root_dir = root_dir or Path.cwd()
        self.processes: list[subprocess.Popen[str]] = []

    def run(self) -> None:
        """Validate configuration, start the hosted processes, and wait."""
        ProjectEnvironment(str(self.root_dir)).load_env_file()
        try:
            users = load_users()
            secret = require_session_secret()
        except HostedAuthError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc

        try:
            apply_hosted_environment(self.root_dir)
        except HostedCloudError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc
        self._check_ports()

        logs_dir = self.root_dir / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        self._start(
            [sys.executable, "-u", "-m", "mas_studio.hosted.agent_server"],
            logs_dir / "hosted-server.log",
        )
        os.environ.setdefault("MAS_STUDIO_FLOW_HOST", "127.0.0.1")
        os.environ.setdefault("MAS_STUDIO_FLOW_PORT", "8090")
        os.environ["MAS_STUDIO_AGENT_ORIGIN"] = (
            f"http://127.0.0.1:{os.environ['NEURO_SAN_SERVER_HTTP_PORT']}"
        )
        os.environ["MAS_STUDIO_BACKEND_URL"] = (
            f"http://127.0.0.1:{os.environ['MAS_STUDIO_FLOW_PORT']}"
        )
        self._start(
            [sys.executable, "-u", "-m", "mas_studio.flow"],
            logs_dir / "hosted-flow.log",
        )
        ui_port = os.environ["NSFLOW_PORT"]
        frontend = self.root_dir / "frontend" / "server.js"
        self._start(
            ["node", str(frontend)],
            logs_dir / "hosted-ui.log",
        )

        agent_port = int(os.environ["NEURO_SAN_SERVER_HTTP_PORT"])
        self._wait_for_port(agent_port, "agent server")
        self._wait_for_port(int(os.environ["MAS_STUDIO_FLOW_PORT"]), "flow API")
        self._wait_for_port(int(ui_port), "web UI")

        hosted_host = os.environ["MAS_STUDIO_HOSTED_HOST"]
        hosted_port = int(os.environ["MAS_STUDIO_HOSTED_PORT"])
        app = create_app(
            users=users,
            secret=secret,
            ui_origin=f"http://127.0.0.1:{ui_port}",
            agent_origin=f"http://127.0.0.1:{agent_port}",
            cookie_secure=os.environ.get("MAS_STUDIO_COOKIE_SECURE", "").strip().lower() in {"1", "true", "yes"},
        )
        print(f"mas-studio hosted app is listening on {hosted_host}:{hosted_port}")
        print("Sign in before opening the UI or calling the agent API.")

        def _stop(_signum: int, _frame: object) -> None:
            self.stop()
            raise SystemExit(0)

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        web.run_app(app, host=hosted_host, port=hosted_port, print=None)

    def stop(self) -> None:
        """Stop child processes started by this launcher."""
        for process in self.processes:
            if process.poll() is None:
                process.terminate()
        for process in self.processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

    def _start(self, command: list[str], log_file: Path) -> None:
        """Start one child process and send its output to a log file."""
        # pylint: disable=consider-using-with
        log_handle = log_file.open("w", encoding="utf-8")
        runtime = os.environ.get("MAS_STUDIO_HOSTED_RUNTIME") or str(self.root_dir)
        process = subprocess.Popen(
            command,
            cwd=runtime,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=os.name != "nt",
        )
        self.processes.append(process)

    def _check_ports(self) -> None:
        """Stop when a hosted port is already taken. Do not kill the other process."""
        ports = {
            "agent server": int(os.environ["NEURO_SAN_SERVER_HTTP_PORT"]),
            "flow API": int(os.environ.get("MAS_STUDIO_FLOW_PORT", "8090")),
            "web UI": int(os.environ["NSFLOW_PORT"]),
            "login gateway": int(os.environ["MAS_STUDIO_HOSTED_PORT"]),
            "health probe": int(os.environ.get("AGENT_HEALTH_PROBE_PORT", "8081")),
        }
        busy = [f"{name} port {port} is already in use." for name, port in ports.items() if _port_open(port)]
        if busy:
            print("\n".join(busy), file=sys.stderr)
            raise SystemExit(1)

    def _wait_for_port(self, port: int, name: str) -> None:
        """Wait until a loopback port accepts connections, or fail."""
        deadline = time.time() + 60
        while time.time() < deadline:
            if _port_open(port):
                return
            for process in self.processes:
                if process.poll() is not None:
                    print(f"{name} exited before it started listening.", file=sys.stderr)
                    self.stop()
                    raise SystemExit(1)
            time.sleep(0.25)
        print(f"{name} did not start listening on port {port}.", file=sys.stderr)
        self.stop()
        raise SystemExit(1)


def _port_open(port: int) -> bool:
    """Return True when something accepts TCP connections on the loopback port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        try:
            sock.connect(("127.0.0.1", port))
            return True
        except OSError:
            return False


def main() -> None:
    """CLI entry point for ``python -m mas_studio.hosted.launch``."""
    HostedLauncher().run()


if __name__ == "__main__":
    main()
