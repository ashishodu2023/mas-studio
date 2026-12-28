# mas-studio

<p align="center">
  <img src="docs/images/mas-studio-icon.png" alt="mas-studio icon" width="96" height="96">
</p>

mas-studio is a local studio for designing and running multi-agent networks.
The local web UI is mas-studio flow.

This repository supplies the mas-studio command line, the starter catalog, and the local
launch defaults. The runtime and the mas-studio flow UI are installed from the packages
pinned in `requirements.txt`.

## Install

Python 3.12 or newer is required.

```bash
git clone https://github.com/ashishodu2023/mas-studio.git
cd mas-studio
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -c constraints.txt
pip install -e . -c constraints.txt
cp .env.example .env
```

Put at least one provider credential in `.env`, for example `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`,
or `GOOGLE_API_KEY`. Bedrock can use `AWS_ACCESS_KEY_ID`, `AWS_PROFILE`,
`AWS_BEARER_TOKEN_BEDROCK`, or the default AWS credential chain. Placeholder values are rejected.
See [docs/api_key.md](docs/api_key.md) and [docs/user_guide.md](docs/user_guide.md) for the other
providers the runtime already supports.

## Run the local studio

From the repository root, with the virtual environment active:

```bash
mas-studio check-llm-keys --tier 1
mas-studio run
```

`mas-studio run` binds to localhost and stops with a clear error when no usable LLM credential is set.
mas-studio flow is at [http://localhost:4173/](http://localhost:4173/).
The agent HTTP API is on port 8080. Stop both processes with Ctrl+C.
A busy port stops the launch. The command does not kill the process that owns the port.
Web UI reload stays off unless you pass `--reload` or set `MAS_STUDIO_DEV=true`.
Optional Phoenix and Langfuse tracing stay off unless you install their extras and enable them.

The same commands work as `python -m mas_studio`.

## Run the hosted app

`mas-studio host` starts the web UI and the agent server behind one login.
Set `MAS_STUDIO_SESSION_SECRET` and `MAS_STUDIO_USERS` first.
The public port is 8000. See [docs/hosted.md](docs/hosted.md).

```bash
mas-studio host
```

A local run sets `AGENT_TOOL_PATH_ONLY=true` unless you override it, so a network can load coded
tools only from the configured tool path. Each served starter network sets `max_steps` and
`max_execution_seconds`. The default catalog is a small starter set:

- `basic/hello_world`
- `basic/music_nerd`
- `tools/internet_info_gatherer`
- the Agent Network Designer and its support networks

Experimental networks, industry demos, and networks that need extra credentials, the local
filesystem, or code execution are in the tree for reference. They are not served by default.
The experimental Flask apps under `apps/` are not part of the local launch.

Chat with a served network without the UI:

```bash
mas-studio chat basic/music_nerd
```

## Start a separate project

```bash
mkdir my-agents
cd my-agents
mas-studio init --providers openai
```

`mas-studio init` writes the same starter catalog. Add another bundled network with
`mas-studio import`, then serve it only after you have reviewed what it can access.

## Checks that do not need a live model

```bash
mas-studio --help
mas-studio validate registries/basic/hello_world.hocon
python -m pytest tests/ --verbose -m "not integration and not smoke"
```

`mas-studio check-llm-keys --tier 3` and `mas-studio check-config` call the provider and need a
real key. Unit tests do not.

## Screenshots

These screens are from a local `mas-studio run` on this repository. The landing page and the
starter networks opened without sending a chat message.

![mas-studio flow landing page](docs/images/mas-studio-flow-landing.png)

mas-studio flow landing page after the local studio starts.

![Starter networks in the basic folder](docs/images/mas-studio-flow-basic-folder-expanded.png)

The basic folder lists the hello_world and music_nerd starter networks.

![hello_world starter network](docs/images/mas-studio-flow-hello-world.png)

The basic/hello_world starter network open in mas-studio flow.

![music_nerd starter network](docs/images/mas-studio-flow-music-nerd.png)

The basic/music_nerd starter network open in mas-studio flow.

## License

Apache License 2.0. See [LICENSE.txt](LICENSE.txt). Files changed for mas-studio keep the
original copyright notices and are marked as modified.
