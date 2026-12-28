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

"""Keep the hosted mas-studio process off public cloud providers."""

from __future__ import annotations

import ipaddress
import os
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

HOSTED_DIR = Path(__file__).resolve().parent
EXCLUDED_TOOL_NAMES = frozenset({"file_management", "anthropic_code_execution.py", "copyist.py", "__pycache__"})
DEFAULT_LOCAL_MODEL_URL = "http://127.0.0.1:11434/v1"
DEFAULT_LOCAL_MODEL = "local-model"
LOCAL_MODEL_KEY = "local-model"

# Credentials and endpoints that would send the hosted process to a public cloud.
CLOUD_ENV_VARS = (
    "OPENAI_API_KEY",
    "OPENAI_ORG_ID",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
    "GOOGLE_GENAI_USE_VERTEXAI",
    "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_CLOUD_LOCATION",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_DEPLOYMENT_NAME",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_PROFILE",
    "AWS_BEARER_TOKEN_BEDROCK",
    "MISTRAL_API_KEY",
    "OPENROUTER_API_KEY",
    "NVIDIA_API_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_HOST",
    "AGENT_RESERVATIONS_S3_BUCKET",
    "AGENT_EXTERNAL_RESERVATIONS_STORAGE",
)

CLOUD_ENDPOINT_VARS = (
    "OPENAI_API_BASE",
    "OPENAI_API_BASE_URL",
    "AZURE_OPENAI_ENDPOINT",
    "LANGFUSE_HOST",
)

PLACEHOLDER_MARKERS = ("YOUR_", "REPLACE", "CHANGEME", "INSERT", "TODO", "<", ">", "...")


class HostedCloudError(ValueError):
    """Raised when hosted configuration would call a public cloud provider."""


def is_placeholder(value: str) -> bool:
    """Return True when a value is an unset example placeholder."""
    stripped = value.strip()
    if not stripped:
        return True
    upper = stripped.upper()
    return any(marker in upper for marker in PLACEHOLDER_MARKERS)


def local_model_url(environ: dict[str, str] | None = None) -> str:
    """Return the local model URL, or raise when it is not a private address."""
    source = os.environ if environ is None else environ
    url = source.get("MAS_STUDIO_LOCAL_MODEL_URL", DEFAULT_LOCAL_MODEL_URL).strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise HostedCloudError(
            "MAS_STUDIO_LOCAL_MODEL_URL must be an http or https URL on a local or private address."
        )
    if not _is_local_host(parsed.hostname):
        raise HostedCloudError(
            "The hosted app uses a local model only. "
            "MAS_STUDIO_LOCAL_MODEL_URL must be localhost or a private address."
        )
    return url


def reject_public_cloud_settings(environ: dict[str, str] | None = None) -> None:
    """Refuse hosted startup when a public cloud credential or endpoint is configured."""
    source = os.environ if environ is None else environ
    found: list[str] = []
    for name in CLOUD_ENV_VARS:
        value = source.get(name, "")
        if value and not is_placeholder(value):
            found.append(name)
    for name in CLOUD_ENDPOINT_VARS:
        value = source.get(name, "").strip()
        if value and not is_placeholder(value) and not _endpoint_is_local(value):
            found.append(name)
    if found:
        names = ", ".join(sorted(set(found)))
        raise HostedCloudError(
            "The hosted app does not call public cloud providers. "
            f"Unset {names} and point MAS_STUDIO_LOCAL_MODEL_URL at a local model."
        )
    local_model_url(source)


def isolate_hosted_environment(root_dir: Path) -> Path:
    """Drop public cloud settings and point hosted model calls at a local endpoint."""
    reject_public_cloud_settings()
    for name in CLOUD_ENV_VARS:
        os.environ.pop(name, None)
    for name in CLOUD_ENDPOINT_VARS:
        os.environ.pop(name, None)
    model_url = local_model_url()
    os.environ["OPENAI_API_BASE"] = model_url
    os.environ["OPENAI_API_KEY"] = LOCAL_MODEL_KEY
    os.environ["LANGFUSE_ENABLED"] = "false"
    os.environ["PHOENIX_ENABLED"] = "false"
    os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
    os.environ["AGENT_EXTERNAL_RESERVATIONS_STORAGE"] = ""
    os.environ["AGENT_FETCHABLE_TOOL_SCHEMES"] = ""
    runtime = prepare_hosted_runtime(root_dir, model_url)
    os.environ["MAS_STUDIO_HOSTED_RUNTIME"] = str(runtime)
    _prepend_pythonpath(runtime)
    # Directory tool roots must sit under PYTHONPATH. The runtime copies omit
    # the file tools that the Docker image leaves out of the build.
    roots: list[str] = []
    for name in ("coded_tools", "package_coded_tools"):
        tool_root = runtime / name
        if tool_root.is_dir():
            roots.append(str(tool_root))
    designer_tools = root_dir / "mas_studio" / "agent_network_designer" / "tools"
    if designer_tools.is_dir() and any(designer_tools.glob("*.py")):
        roots.append("mas_studio.agent_network_designer.tools")
    if not roots:
        fallback = runtime / "coded_tools"
        fallback.mkdir(exist_ok=True)
        roots.append(str(fallback))
    os.environ["AGENT_TOOL_PATH"] = os.pathsep.join(roots)
    return runtime


def prepare_hosted_runtime(root_dir: Path, model_url: str) -> Path:
    """Build a runtime tree whose llm_config points at the local model."""
    runtime = Path(os.environ.get("MAS_STUDIO_HOSTED_RUNTIME") or tempfile.mkdtemp(prefix="mas-studio-hosted-"))
    runtime.mkdir(parents=True, exist_ok=True)
    for name in ("registries", "middleware", "skills", "mas_studio", "deploy"):
        source = root_dir / name
        if source.exists():
            _replace_link(runtime / name, source)
    coded_tools = root_dir / "coded_tools"
    if coded_tools.is_dir():
        _link_tools_without_file_access(runtime / "coded_tools", coded_tools)
    package_tools = root_dir / "mas_studio" / "coded_tools"
    if package_tools.is_dir():
        _link_tools_without_file_access(runtime / "package_coded_tools", package_tools)
    config_dir = runtime / "config"
    if config_dir.exists() and not config_dir.is_symlink():
        shutil.rmtree(config_dir)
    elif config_dir.is_symlink() or config_dir.exists():
        config_dir.unlink()
    config_dir.mkdir()
    source_config = root_dir / "config"
    if source_config.is_dir():
        for item in source_config.iterdir():
            if item.name == "llm_config.hocon":
                continue
            _replace_link(config_dir / item.name, item)
    model_name = os.environ.get("MAS_STUDIO_LOCAL_MODEL", DEFAULT_LOCAL_MODEL).strip() or DEFAULT_LOCAL_MODEL
    if any(char in model_name for char in '"\\\n\r'):
        raise HostedCloudError("MAS_STUDIO_LOCAL_MODEL must be a model name without quotes.")
    if any(char in model_url for char in '"\\\n\r'):
        raise HostedCloudError("MAS_STUDIO_LOCAL_MODEL_URL must not contain quotes.")
    (config_dir / "llm_config.hocon").write_text(
        _local_llm_config(model_name, model_url),
        encoding="utf-8",
    )
    return runtime


def _local_llm_config(model_name: str, model_url: str) -> str:
    """Return a hosted llm_config that calls only the local model URL."""
    return (
        "{\n"
        '    "llm_config": {\n'
        '        "class": "openai",\n'
        f'        "model_name": "{model_name}",\n'
        f'        "openai_api_base": "{model_url}"\n'
        "    }\n"
        "}\n"
    )


def _is_local_host(hostname: str) -> bool:
    """Return True for localhost and literal private or loopback addresses."""
    if hostname == "localhost":
        return True
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return bool(address.is_loopback or address.is_private or address.is_link_local)


def _endpoint_is_local(value: str) -> bool:
    """Return True when an endpoint URL stays on a local or private host."""
    parsed = urlparse(value if "://" in value else f"https://{value}")
    return bool(parsed.hostname) and _is_local_host(parsed.hostname)


def _link_tools_without_file_access(link_dir: Path, source: Path) -> None:
    """Expose coded tools in the hosted runtime without filesystem tools."""
    if link_dir.is_symlink() or link_dir.is_file():
        link_dir.unlink()
    elif link_dir.is_dir():
        shutil.rmtree(link_dir)
    link_dir.mkdir()
    for item in source.iterdir():
        if item.name in EXCLUDED_TOOL_NAMES:
            continue
        if item.is_dir() and _contains_excluded_tool(item):
            _link_tools_without_file_access(link_dir / item.name, item)
            continue
        _replace_link(link_dir / item.name, item)


def _contains_excluded_tool(directory: Path) -> bool:
    """Return True when a tool directory contains a hosted exclusion."""
    for item in directory.rglob("*"):
        if item.name in EXCLUDED_TOOL_NAMES:
            return True
    return False


def _prepend_pythonpath(runtime: Path) -> None:
    """Put the hosted runtime first on PYTHONPATH so its tool roots resolve."""
    runtime_text = str(runtime)
    existing = [part for part in os.environ.get("PYTHONPATH", "").split(os.pathsep) if part and part != runtime_text]
    os.environ["PYTHONPATH"] = os.pathsep.join([runtime_text, *existing])


def _replace_link(link: Path, target: Path) -> None:
    """Point link at target, replacing an earlier runtime entry."""
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link.symlink_to(target, target_is_directory=target.is_dir())
