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

"""Password checks and signed session cookies for the hosted mas-studio gateway."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
from pathlib import Path

COOKIE_NAME = "mas_studio_session"
SESSION_TTL_SECONDS = 12 * 60 * 60
PBKDF2_ITERATIONS = 200_000
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MIN_PASSWORD_LENGTH = 8
MIN_SECRET_LENGTH = 32
PLACEHOLDER_SECRET = "replace-with-a-long-random-secret"
PLACEHOLDER_MARKERS = ("replace", "changeme", "placeholder", "example-secret")


class HostedAuthError(ValueError):
    """Raised when hosted login configuration is missing or invalid."""


def require_session_secret(environ: dict[str, str] | None = None) -> bytes:
    """Return the session secret, or raise when it is missing, short, or a placeholder."""
    source = os.environ if environ is None else environ
    secret = source.get("MAS_STUDIO_SESSION_SECRET", "").strip()
    if len(secret) < MIN_SECRET_LENGTH:
        raise HostedAuthError(
            "MAS_STUDIO_SESSION_SECRET must be set to at least "
            f"{MIN_SECRET_LENGTH} characters before the hosted app starts."
        )
    lowered = secret.lower()
    if secret == PLACEHOLDER_SECRET or any(marker in lowered for marker in PLACEHOLDER_MARKERS):
        raise HostedAuthError("MAS_STUDIO_SESSION_SECRET must be a generated secret, not the documented placeholder.")
    return secret.encode("utf-8")


def load_users(environ: dict[str, str] | None = None) -> dict[str, str]:
    """Load hosted users from MAS_STUDIO_USERS or MAS_STUDIO_USERS_FILE.

    Each entry is ``username:password``. Passwords are kept only as PBKDF2 hashes
    in the returned map. The hosted app refuses to start with an empty user list.
    """
    source = os.environ if environ is None else environ
    raw_entries: list[str] = []
    users_file = source.get("MAS_STUDIO_USERS_FILE", "").strip()
    if users_file:
        path = Path(users_file)
        if not path.is_file():
            raise HostedAuthError(f"MAS_STUDIO_USERS_FILE does not exist: {users_file}")
        raw_entries.extend(path.read_text(encoding="utf-8").splitlines())
    inline = source.get("MAS_STUDIO_USERS", "").strip()
    if inline:
        raw_entries.extend(inline.split(","))

    users: dict[str, str] = {}
    for entry in raw_entries:
        line = entry.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise HostedAuthError("Each hosted user must be written as username:password.")
        username, password = line.split(":", 1)
        username = username.strip()
        if not USERNAME_PATTERN.fullmatch(username):
            raise HostedAuthError(f"Hosted username is not allowed: {username}")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise HostedAuthError(f"Hosted password for {username} must be at least {MIN_PASSWORD_LENGTH} characters.")
        if username in users:
            raise HostedAuthError(f"Hosted username is listed more than once: {username}")
        users[username] = hash_password(password)
    if not users:
        raise HostedAuthError("Set MAS_STUDIO_USERS or MAS_STUDIO_USERS_FILE with at least one username:password.")
    return users


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Return a salted PBKDF2 hash for a hosted password."""
    salt_bytes = salt if salt is not None else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_bytes.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Return True when password matches a stored PBKDF2 hash."""
    try:
        algorithm, iterations_text, salt_hex, digest_hex = stored.split("$", 3)
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def authenticate(users: dict[str, str], username: str, password: str) -> bool:
    """Check a username and password without revealing which field failed."""
    stored = users.get(username)
    # Always hash so a missing user takes a similar amount of time.
    probe = stored if stored is not None else hash_password("missing-user-password", salt=b"0" * 16)
    matched = verify_password(password, probe)
    return stored is not None and matched


def issue_session(secret: bytes, username: str, now: int | None = None) -> str:
    """Return a signed session cookie value for username."""
    expires = int(now if now is not None else time.time()) + SESSION_TTL_SECONDS
    payload = f"{username}.{expires}"
    signature = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def read_session(secret: bytes, cookie_value: str | None, now: int | None = None) -> str | None:
    """Return the username from a valid session cookie, or None."""
    username = None
    if cookie_value:
        # Usernames may contain dots, so the expiry and signature are the last two fields.
        parts = cookie_value.rsplit(".", 2)
        if len(parts) == 3 and USERNAME_PATTERN.fullmatch(parts[0]):
            try:
                expires = int(parts[1])
            except ValueError:
                expires = -1
            current = int(now if now is not None else time.time())
            payload = f"{parts[0]}.{expires}"
            expected = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
            if expires >= current and hmac.compare_digest(parts[2], expected):
                username = parts[0]
    return username
