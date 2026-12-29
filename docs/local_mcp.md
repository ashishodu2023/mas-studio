# Local MCP servers

mas-studio can expose its local tools over MCP on localhost. The tools stay on
this machine. They do not call a public API, a web search service, or a cloud
model.

## Start the servers

From the repository root, with the virtual environment active:

```bash
mas-studio mcp
```

That command starts the local MCP fleet:

| MCP | Address | Tools |
| --- | --- | --- |
| Local tools | `http://127.0.0.1:8765/mcp` | Every local tool |
| Notes | `http://127.0.0.1:8766/mcp` | `list_notes`, `read_note`, `write_note` |
| Calculator | `http://127.0.0.1:8767/mcp` | `calculate`, `convert_units` |
| Documents | `http://127.0.0.1:8768/mcp` | `list_documents`, `search_documents`, `summarize_document` |
| Clock | `http://127.0.0.1:8769/mcp` | `current_time`, `current_date`, `timezone_name` |
| Text | `http://127.0.0.1:8770/mcp` | `count_text`, `change_case` |
| JSON | `http://127.0.0.1:8771/mcp` | `validate_json`, `format_json` |
| Digest | `http://127.0.0.1:8772/mcp` | `hash_text`, `hash_document` |

The servers bind only to a loopback address such as `127.0.0.1` or `::1`.
Wildcard and private-network addresses are refused.

Start one profile on a chosen port:

```bash
mas-studio mcp --profile notes --port 8766
```

The same fleet starts with `python -m mas_studio.local_mcp`.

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
| `current_time` | Returns the local date and time |
| `current_date` | Returns the local calendar date |
| `timezone_name` | Returns the local timezone name |
| `count_text` | Counts characters, words, and lines |
| `change_case` | Converts text to upper, lower, or title case |
| `validate_json` | Checks whether text is valid JSON |
| `format_json` | Pretty-prints JSON |
| `hash_text` | Returns a SHA-256 digest of text |
| `hash_document` | Returns a SHA-256 digest of one local document |

Note and document names must be a single `.txt` or `.md` file name. Paths that
leave the project data folder are refused. Symbolic links are refused.

## Studio connectors

The Connector tab in mas-studio flow lists the local agent server, the flow
API, and each MCP server. It also shows whether each loopback address is
listening.

## Starter agents

The local studio serves three agents that call the notes, calculator, and
document tools:

- `basic/notes`, documented in [examples/basic/notes.md](examples/basic/notes.md)
- `basic/calculator`, documented in [examples/basic/calculator.md](examples/basic/calculator.md)
- `basic/documents`, documented in [examples/basic/documents.md](examples/basic/documents.md)

Chat with those agents still needs a local model. The MCP tools themselves run
without a model and without a cloud key.
