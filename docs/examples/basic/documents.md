# Local documents

`basic/documents` lists, searches, and summarizes files in `data/documents`.

Place `.txt` or `.md` files in that folder. The agent calls `list_documents`,
`search_documents`, and `summarize_document`. Summaries are extractive and stay
on this machine.

Sample queries:

- List the local documents.
- Search the local documents for calculator.
- Summarize `welcome.txt`.

The same tools are available from the [local MCP server](../../local_mcp.md).
