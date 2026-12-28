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

"""Start the agent server on loopback for the hosted mas-studio app."""

import os
import sys
from pathlib import Path

from mas_studio.hosted.bind_local import install_loopback_binds
from mas_studio.hosted.tool_guard import install_hosted_tool_guards


def configured_http_port() -> str:
    """Return the hosted agent HTTP port."""
    return os.environ.get("NEURO_SAN_SERVER_HTTP_PORT", "8080").strip() or "8080"


def main() -> None:
    """Bind the agent server to loopback, then run the studio server wrapper."""
    runtime = os.environ.get("MAS_STUDIO_HOSTED_RUNTIME", "").strip()
    if runtime:
        os.chdir(Path(runtime))
    install_loopback_binds()
    install_hosted_tool_guards()
    http_port = configured_http_port()
    os.environ["AGENT_HTTP_PORT"] = http_port
    # ServerMainLoop reads --http_port from argv. The local launcher passes the same flag.
    sys.argv = [sys.argv[0], "--http_port", http_port]
    from mas_studio.runner.neuro_san_server_wrapper import NeuroSanServerWrapper

    NeuroSanServerWrapper().run()


if __name__ == "__main__":
    main()
