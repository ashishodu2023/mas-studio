# mas-studio

<p align="center">
  <img src="docs/images/mas-studio-icon.png" alt="mas-studio icon" width="96" height="96">
</p>

mas-studio is a local studio for designing and running multi-agent networks.
The local web UI is mas-studio flow.

This repository supplies the Node.js mas-studio flow frontend, the Python backend,
the starter catalog, and the local launch defaults. Python 3.12 or newer and
Node.js 20 or newer are required. mas-studio does not call a public cloud provider.

## Install and start

From the repository root:

```bash
git clone https://github.com/ashishodu2023/mas-studio.git
cd mas-studio
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -c constraints.txt
pip install -e . -c constraints.txt
mas-studio run
```

`mas-studio run` binds to localhost and starts:

- the agent server on port 8080
- the Python flow API on port 8090
- mas-studio flow at [http://localhost:4173/](http://localhost:4173/)

The landing page lists the starter networks. Open a network to see its chat panel.
If no local model is reachable, the UI still loads and says chat needs a local model.
Point `MAS_STUDIO_LOCAL_MODEL_URL` at a local OpenAI-compatible server when you have one.
The default URL is `http://127.0.0.1:11434/v1`.

Stop the processes with Ctrl+C. A busy port stops the launch. The command does not
kill the process that owns the port.

The same start command works as `python -m mas_studio run`.

## Run the hosted app

`mas-studio host` starts mas-studio flow and the Python backend behind one login.
Set `MAS_STUDIO_SESSION_SECRET` and `MAS_STUDIO_USERS` first.
The public port is 8000. See [docs/hosted.md](docs/hosted.md).

```bash
mas-studio host
```

The default catalog is:

- `basic/notes`
- `basic/calculator`
- `basic/documents`

These agents call local tools only. Notes stay in `data/notes`. Documents stay in
`data/documents`. The calculator and unit converter run on this machine.

## Local MCP server

The same local tools are available over MCP on localhost:

```bash
mas-studio mcp
```

The server listens at `http://127.0.0.1:8765/mcp`. See [docs/local_mcp.md](docs/local_mcp.md).

## Checks that do not need a live model

```bash
mas-studio --help
python -m pytest tests/ --verbose -m "not integration and not smoke"
npm --prefix frontend test
```

## Screenshots

These screens are from a local `mas-studio run` of the restyled Node.js frontend
talking to the Python backend. The landing page opened without sending a chat message.

![mas-studio flow landing page](docs/images/mas-studio-flow-local-landing.png)

mas-studio flow landing page after the local studio starts. It lists the notes,
calculator, and documents agents.

![hosted login page](docs/images/mas-studio-flow-login.png)

The hosted mas-studio login page uses the same purple studio header.

## License

Apache License 2.0. See [LICENSE.txt](LICENSE.txt). Files changed for mas-studio keep the
original copyright notices and are marked as modified.
