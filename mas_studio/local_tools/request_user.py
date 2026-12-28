"""Resolve the signed-in user for a hosted notes request."""

from __future__ import annotations

import os
import re
from typing import Any

HOSTED_RUNTIME_ENV = "MAS_STUDIO_HOSTED_RUNTIME"
_SAFE_USER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")


class RequestUser:  # pylint: disable=too-few-public-methods
    """Find the authenticated user without trusting a client-supplied note path."""

    def folder_name(self, args: dict[str, Any], sly_data: dict[str, Any]) -> str:
        """Return a safe folder name for the current user, or an empty string locally."""
        del sly_data
        user_id = self._metadata_user(args)
        if user_id:
            if _SAFE_USER.fullmatch(user_id) is None:
                raise ValueError("The signed-in user id cannot be used as a notes folder.")
            return user_id
        if os.environ.get(HOSTED_RUNTIME_ENV, "").strip():
            raise ValueError("A signed-in user is required to use notes.")
        return ""

    def _metadata_user(self, args: dict[str, Any]) -> str:
        """Read user_id from the agent request metadata when the capsule is present."""
        capsule = args.get("activation_capsule")
        if capsule is None:
            return ""
        # ActivationCapsule has no metadata accessor. The runtime capsule carries the
        # request run context, whose invocation metadata holds the forwarded user_id.
        run_context = getattr(capsule, "parent_run_context", None)
        if run_context is None:
            return ""
        try:
            metadata = run_context.get_invocation_context().get_metadata()
        except AttributeError:
            return ""
        return str(metadata.get("user_id", "")).strip()
