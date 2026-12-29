# Hosted mas-studio

`mas-studio host` starts the multi-user app. The web UI and the agent API are
reachable only after login. The login gateway is the public port. The UI and the
agent server listen on loopback.

## Required settings

Set these before starting:

- `MAS_STUDIO_SESSION_SECRET`: a generated secret of at least 32 characters. Signs the session cookie.
  Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`.
  The documented placeholder is rejected at startup.
- `MAS_STUDIO_USERS`: comma-separated `username:password` entries, or
  `MAS_STUDIO_USERS_FILE` with one `username:password` per line.
- A local model server. The default URL is `http://127.0.0.1:11434/v1`.
  Override it with `MAS_STUDIO_LOCAL_MODEL_URL` and `MAS_STUDIO_LOCAL_MODEL`.
  The URL must be localhost or a private address.

Passwords must be at least 8 characters. Do not commit real passwords or the
session secret. The hosted app refuses public cloud credentials and public
model endpoints.

## Start

```bash
export MAS_STUDIO_SESSION_SECRET="$(python -c "import secrets; print(secrets.token_hex(32))")"
export MAS_STUDIO_USERS="alice:replace-this-password,bob:replace-this-password"
export MAS_STUDIO_LOCAL_MODEL_URL="http://127.0.0.1:11434/v1"
export MAS_STUDIO_LOCAL_MODEL="local-model"
mas-studio host
```

Open [http://localhost:8000/](http://localhost:8000/). Unauthenticated requests to
the UI and to `/api/` are rejected. After sign-in, the gateway proxies the UI and
the agent API. Direct agent API calls use the `/agent/` prefix, for example
`/agent/api/v1/basic/notes/connectivity`.

The hosted launch turns on designer reservations, applies the local and
multi-user manifests, then applies `registries/manifest_hosted_public.hocon`
and `registries/manifest_hosted.hocon`, and sets `AGENT_TOOL_PATH_ONLY=true`.
It serves `basic/notes`, `basic/calculator`, and `basic/documents`. It does not
serve the old demo networks, and it does not load public MCP servers.
Hosted notes are stored per signed-in user under a writable runtime data folder.
Model calls go only to the local model URL.
The hosted launch also leaves out filesystem coded tools and refuses shell
and file middleware, including when it starts outside the Docker image and
from a wheel install. When TLS ends at a local reverse proxy, the gateway
uses `X-Forwarded-Proto` and `X-Forwarded-Host` to accept the public HTTPS
sign-in.
It forwards the signed-in `user_id` through the Node frontend and the flow
API so a per-user memory network can keep records separate.

## Container

```bash
./deploy/build.sh
SERVICE_ENV_FILE=./hosted.env ./deploy/run.sh
```

The image keeps the multi-user hardening in `deploy/`: file-management and code
execution tools are left out, and shell and filesystem middleware are stubbed.
The container entrypoint starts the UI, the agent server, and the login gateway.
Publish port 8000. Ports 8080, 8081, and 4173 stay inside the container.

`hosted.env` must include the session secret and the user list. Set
`MAS_STUDIO_LOCAL_MODEL_URL` when the local model is not at the default address.
Do not put public cloud credentials in that file.

## UI

The hosted gateway serves the Node.js mas-studio flow frontend after login.
The frontend talks to the Python flow API on loopback. The login page title
stays mas-studio. The flow UI title is mas-studio flow. Both pages use the
slate and teal studio header, the paper-plane icon, and the studio layout with
search in the header, chat on the left, the network graph in the center,
available agents on the right, and info plus logs along the bottom. The
Connector tab lists the local agent server, flow API, and MCP servers.
