"""Point a local mas-studio process at a local model only."""

from __future__ import annotations

import os

from mas_studio.hosted.isolation import LOCAL_MODEL_KEY
from mas_studio.hosted.isolation import local_model_url
from mas_studio.hosted.isolation import reject_public_cloud_settings


def apply_local_model_environment() -> None:
    """Refuse public cloud settings and aim model calls at the local URL."""
    reject_public_cloud_settings()
    model_url = local_model_url()
    os.environ["OPENAI_API_BASE"] = model_url
    os.environ["OPENAI_API_KEY"] = LOCAL_MODEL_KEY
    os.environ.setdefault("MAS_STUDIO_LOCAL_MODEL_URL", model_url)
    os.environ.setdefault("MAS_STUDIO_FLOW_HOST", "127.0.0.1")
    os.environ.setdefault("MAS_STUDIO_FLOW_PORT", "8090")
    os.environ.setdefault("MAS_STUDIO_DATA_DIR", "data")
    os.environ["MAS_STUDIO_AGENT_ORIGIN"] = f"http://127.0.0.1:{os.environ.get('NEURO_SAN_SERVER_HTTP_PORT', '8080')}"
    os.environ["MAS_STUDIO_BACKEND_URL"] = f"http://127.0.0.1:{os.environ.get('MAS_STUDIO_FLOW_PORT', '8090')}"
    os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
    os.environ["LANGFUSE_ENABLED"] = "false"
    os.environ["PHOENIX_ENABLED"] = "false"
