# Local MCP server

mas-studio can expose its local tools over MCP on localhost. The tools stay on
this machine. They do not call a public API, a web search service, or a cloud
model.

## Start the server

From the repository root, with the virtual environment active:

```bash
mas-studio mcp
```

The default address is `http://127.0.0.1:8765/mcp`.

The server binds only to a loopback address such as `127.0.0.1` or `::1`.
Wildcard and private-network addresses are refused.

```bash
mas-studio mcp --host 127.0.0.1 --port 8765
```

The same server starts with `python -m mas_studio.local_mcp`.

## Tools

| Tool | What it does |
| --- | --- |
| `list_notes` | Lists files in `data/notes` |
| `read_note` | Reads one note |
| `write_note` | Writes one note |
| `calculate` | Evaluates an arithmetic expression |
| `convert_units` | Converts length, mass, volume, or temperature |
| `list_documents` | Lists files in `data/documents` |
| `search_documents` | Searches those local documents |
| `summarize_document` | Returns an extractive summary of one document |

Note and document names must be a single `.txt` or `.md` file name. Paths that
leave the project data folder are refused. Symbolic links are refused.

## Starter agents

The local studio serves three agents that call these tools:

- `basic/notes`, documented in [examples/basic/notes.md](examples/basic/notes.md)
- `basic/calculator`, documented in [examples/basic/calculator.md](examples/basic/calculator.md)
- `basic/documents`, documented in [examples/basic/documents.md](examples/basic/documents.md)

Chat with those agents still needs a local model. The MCP tools themselves run
without a model and without a cloud key.
