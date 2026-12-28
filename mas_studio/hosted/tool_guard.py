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
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

DEPLOY_DIR = Path(__file__).resolve().parents[2] / "deploy"


def install_hosted_tool_guards() -> None:
    """Refuse shell and file middleware in this process without changing the install."""
    shell = _load_stub("langchain.agents.middleware.shell_tool", DEPLOY_DIR / "disabled_shell_tool.py")
    file_search = _load_stub("langchain.agents.middleware.file_search", DEPLOY_DIR / "disabled_file_search.py")
    middleware = importlib.import_module("langchain.agents.middleware")
    _refuse_construction(getattr(middleware, "ShellToolMiddleware", None), shell.ShellToolMiddleware)
    _refuse_construction(
        getattr(middleware, "FilesystemFileSearchMiddleware", None),
        file_search.FilesystemFileSearchMiddleware,
    )
    middleware.ShellToolMiddleware = shell.ShellToolMiddleware
    middleware.FilesystemFileSearchMiddleware = file_search.FilesystemFileSearchMiddleware
    _disable_anthropic_file_tools()


def _refuse_construction(existing: object, stub: object) -> None:
    """Make an already imported middleware class refuse construction."""
    if existing is None or existing is stub:
        return
    existing.__init__ = stub.__init__


def _load_stub(module_name: str, stub_path: Path) -> ModuleType:
    """Load a deploy stub and register it under the installed module name."""
    spec = importlib.util.spec_from_file_location(module_name, stub_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load hosted middleware stub {stub_path}")
    module = importlib.util.module_from_spec(spec)
    # Execute before publishing the stub. The stub imports langchain middleware
    # helpers, and that package imports shell_tool while it initializes.
    spec.loader.exec_module(module)
    sys.modules[module_name] = module
    return module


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
