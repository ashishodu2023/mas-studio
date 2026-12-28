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

"""Multi-user environment defaults for a hosted mas-studio process."""

from __future__ import annotations

import os
from pathlib import Path

from mas_studio.commands.project_environment import ProjectEnvironment
from mas_studio.hosted.hosted_data import HostedData
from mas_studio.hosted.isolation import HOSTED_DIR
from mas_studio.hosted.isolation import isolate_hosted_environment


def apply_hosted_environment(root_dir: Path) -> None:
    """Apply the multi-user server settings used by the hosted deploy.

    Reservations, the multi-user manifests, the empty hosted toolbox, and
    AGENT_TOOL_PATH_ONLY keep the hosted process on the multi-user path.
    The hosted launch always keeps the agent server and the UI on loopback.
    """
    project = ProjectEnvironment(str(root_dir))
    project.set_pythonpath()

    # Later manifests override earlier ones, but only within the same storage
    # class. The public tombstone and the protected tombstone together stop
    # the network that calls a public web service.
    registries = root_dir / "registries"
    os.environ["AGENT_MANIFEST_FILE"] = os.pathsep.join(
        [
            str(registries / "manifest.hocon"),
            str(registries / "manifest_multiuser_overlay.hocon"),
            str(registries / "manifest_hosted_public.hocon"),
            str(registries / "manifest_hosted.hocon"),
        ]
    )
    os.environ["AGENT_TOOL_PATH_ONLY"] = "true"
    os.environ["AGENT_FORWARDED_REQUEST_METADATA"] = "request_id user_id"
    os.environ["AGENT_TOOLBOX_INFO_FILE"] = str(HOSTED_DIR / "empty_toolbox.hocon")
    # Hosted designer tools and MCP lists stay empty so the process does not
    # fetch a public URL or call a public MCP service.
    os.environ["AGENT_NETWORK_DESIGNER_TOOLBOX_INFO_FILE"] = str(HOSTED_DIR / "empty_toolbox.hocon")
    os.environ["MCP_SERVERS_INFO_FILE"] = str(HOSTED_DIR / "empty_mcp.hocon")
    os.environ["AGENT_NETWORK_DESIGNER_MCP_INFO_FILE"] = str(HOSTED_DIR / "empty_mcp.hocon")
    os.environ["AGENT_NETWORK_DESIGNER_USE_RESERVATIONS"] = "true"
    os.environ.setdefault("AGENT_NETWORK_DESIGNER_PROGRESS_STYLE", "connectivity")
    os.environ.setdefault("AGENT_NETWORK_DESIGNER_DEMO_MODE", "true")
    os.environ.setdefault("AGENT_HTTP_SERVER_INSTANCES", "1")
    os.environ.setdefault("AGENT_HEALTH_PROBE_PORT", "8081")
    os.environ.setdefault("AGENT_SERVER_NAME", "mas-studio.Agent")
    os.environ.setdefault("AGENT_SERVER_NAME_FOR_LOGS", "mas-studio")
    # The browser reaches the agent server through the login gateway on plain HTTP
    # inside the host. TLS, when used, terminates in front of the gateway.
    os.environ.setdefault("AGENT_SESSION_REQUIRE_HTTPS", "false")
    os.environ["NEURO_SAN_SERVER_HOST"] = "127.0.0.1"
    os.environ.setdefault("NEURO_SAN_SERVER_HTTP_PORT", "8080")
    os.environ.setdefault("NEURO_SAN_SERVER_CONNECTION", "http")
    os.environ["NSFLOW_HOST"] = "127.0.0.1"
    os.environ.setdefault("NSFLOW_PORT", "4173")
    os.environ.setdefault("MAS_STUDIO_FLOW_HOST", "127.0.0.1")
    os.environ.setdefault("MAS_STUDIO_FLOW_PORT", "8090")
    os.environ["NSFLOW_PLUGIN_CRUSE"] = "false"
    os.environ.setdefault("MAS_STUDIO_HOSTED_HOST", "0.0.0.0")
    os.environ.setdefault("MAS_STUDIO_HOSTED_PORT", "8000")
    os.environ.setdefault("LOGBRIDGE_ENABLED", "false")

    generated = root_dir / "registries" / "generated" / "manifest.hocon"
    if not generated.is_file():
        generated.parent.mkdir(parents=True, exist_ok=True)
        generated.write_text("{\n}\n", encoding="utf-8")

    isolate_hosted_environment(root_dir)
    # The hosted runtime is a writable temp tree. The image source directory is not.
    data_dir = HostedData().writable_dir(root_dir, Path(os.environ["MAS_STUDIO_HOSTED_RUNTIME"]))
    os.environ["MAS_STUDIO_DATA_DIR"] = str(data_dir)
    # Isolation points AGENT_TOOL_PATH at the hosted runtime after this returns.
