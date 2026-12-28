# Local notes

`basic/notes` lists, reads, and writes notes in `data/notes`.

The agent calls `list_notes`, `read_note`, and `write_note`. Those tools refuse
paths outside the notes folder. They do not use a public network.

Sample queries:

- List my notes.
- Write a note named `ideas.md` that says try the local calculator next.

The same tools are available from the [local MCP server](../../local_mcp.md).
