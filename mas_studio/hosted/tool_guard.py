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

"""Disable shell and filesystem middleware for a hosted mas-studio process."""

from __future__ import annotations

import importlib


def install_hosted_tool_guards() -> None:
    """Refuse shell and file middleware in this process without changing the install."""
    _refuse_middleware("langchain.agents.middleware", "ShellToolMiddleware", "Shell middleware")
    _refuse_middleware(
        "langchain.agents.middleware",
        "FilesystemFileSearchMiddleware",
        "Filesystem search middleware",
    )
    _disable_anthropic_file_tools()


def _refuse_middleware(module_name: str, class_name: str, label: str) -> None:
    """Replace one middleware constructor with a refusal."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return
    middleware = getattr(module, class_name, None)
    if middleware is None:
        return

    def _refuse(self: object, *args: object, **kwargs: object) -> None:
        """Refuse construction. Nested because it replaces a method on the imported class."""
        del self, args, kwargs
        raise RuntimeError(f"{label} is disabled for hosted mas-studio.")

    middleware.__init__ = _refuse


def _disable_anthropic_file_tools() -> None:
    """Make Anthropic filesystem middleware refuse construction in this process."""
    try:
        anthropic_tools = importlib.import_module("langchain_anthropic.middleware.anthropic_tools")
    except ImportError:
        return
    base = getattr(anthropic_tools, "_FilesystemClaudeFileToolMiddleware", None)
    if base is None:
        return

    def _refuse(self: object, *args: object, **kwargs: object) -> None:
        """Refuse construction of filesystem middleware. Nested because it replaces a method."""
        del self, args, kwargs
        raise RuntimeError("Filesystem Claude file tool middleware is disabled for hosted mas-studio.")

    base.__init__ = _refuse
