"""Detect a local model server. Public cloud endpoints are rejected."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse

from mas_studio.hosted.isolation import DEFAULT_LOCAL_MODEL
from mas_studio.hosted.isolation import DEFAULT_LOCAL_MODEL_URL
from mas_studio.hosted.isolation import HostedCloudError
from mas_studio.hosted.isolation import local_model_url

CHAT_NEEDS_LOCAL_MODEL = "Chat needs a local model."


def configured_model_url() -> str:
    """Return the configured local model URL after the private-address check."""
    return local_model_url()


def configured_model_name() -> str:
    """Return the local model name."""
    return os.environ.get("MAS_STUDIO_LOCAL_MODEL", DEFAULT_LOCAL_MODEL).strip() or DEFAULT_LOCAL_MODEL


def local_model_status() -> dict[str, Any]:
    """Probe the local model URL and report whether chat can run."""
    try:
        url = configured_model_url()
    except HostedCloudError as exc:
        return {
            "available": False,
            "url": os.environ.get("MAS_STUDIO_LOCAL_MODEL_URL", DEFAULT_LOCAL_MODEL_URL),
            "model": configured_model_name(),
            "message": str(exc),
        }
    available = _probe(url)
    return {
        "available": available,
        "url": url,
        "model": configured_model_name(),
        "message": "" if available else CHAT_NEEDS_LOCAL_MODEL,
    }


def _probe(model_url: str) -> bool:
    """Return True when a local OpenAI-compatible or Ollama server answers."""
    parsed = urlparse(model_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    candidates = (
        model_url.rstrip("/") + "/models",
        origin + "/api/tags",
        origin + "/v1/models",
    )
    for candidate in candidates:
        if _get_ok(candidate):
            return True
    return False


def _get_ok(url: str) -> bool:
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=0.6) as response:
            if response.status >= 400:
                return False
            body = response.read(4096)
            if not body:
                return True
            try:
                json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return True
            return True
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False
