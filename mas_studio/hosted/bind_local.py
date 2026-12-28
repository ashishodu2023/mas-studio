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

"""Keep the agent server on loopback so only the login gateway is reachable."""

from __future__ import annotations

LOOPBACK = "127.0.0.1"


def install_loopback_binds() -> None:
    """Force the agent HTTP server and its health probe to bind 127.0.0.1."""
    # pylint: disable=import-outside-toplevel
    import tornado.httpserver
    import tornado.netutil

    original_bind_sockets = tornado.netutil.bind_sockets
    original_server_bind = tornado.httpserver.HTTPServer.bind

    def bind_sockets(port, address=None, **kwargs):
        """Bind agent HTTP sockets on loopback only."""
        del address
        return original_bind_sockets(port, address=LOOPBACK, **kwargs)

    def server_bind(self, port, address=None, **kwargs):
        """Bind the health-probe server on loopback only."""
        del address
        return original_server_bind(self, port, address=LOOPBACK, **kwargs)

    tornado.netutil.bind_sockets = bind_sockets
    tornado.httpserver.HTTPServer.bind = server_bind
