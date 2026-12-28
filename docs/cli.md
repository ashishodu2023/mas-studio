# CLI reference

The `mas-studio` console script dispatches the local studio commands.
`python -m mas_studio` runs the same CLI. A bare `mas-studio` prints help and does not start the server.

| Subcommand | Description |
|---|---|
| `run` | Start the local agent server and the web UI. |
| `host` | Start the hosted multi-user app behind a login. See [hosted.md](hosted.md). |
| `init` | Scaffold a starter project in the current directory. |
| [`import`](./cli/import.md) | Import networks from the installed mas-studio catalog, or from a `.hocon` or `.zip`. |
| [`export`](./cli/export.md) | Bundle a network from the current project into a shareable `.hocon` or `.zip`. |
| [`check-config`](./cli/check_config.md) | Validate LLM configuration in a HOCON file. Needs a live key. |
| [`check-llm-keys`](./cli/check_llm_keys.md) | Check LLM API keys. Tier 1 and tier 2 do not call a provider. |
| [`chat`](./cli/chat.md) | Chat with one network. Direct mode does not start the web UI. |
| [`consultant`](./cli/consultant.md) | Generate tests and repair failing agent-network behavior. |
| [`validate`](./cli/validate.md) | Validate an agent network file and load its coded tool and middleware classes. |
| `internalize-agents` | Inline external-agent references into one self-contained HOCON file. |

`mas-studio run` binds to localhost, sets `AGENT_TOOL_PATH_ONLY=true` when that variable is unset,
and refuses to start when no usable LLM credential is configured. Bedrock may use `AWS_PROFILE`,
`AWS_BEARER_TOKEN_BEDROCK`, or the default AWS credential chain. A busy port stops the launch. The
command does not kill the process that owns the port. Web UI reload stays off unless you pass
`--reload` or set `MAS_STUDIO_DEV=true`.
