# Local calculator

`basic/calculator` evaluates arithmetic and converts units on this machine.

The agent calls `calculate` and `convert_units`. The tools accept numbers,
arithmetic operators, and a fixed unit table. They do not call a public API.

Sample queries:

- What is `(12 + 8) * 3`?
- Convert 5 kilometers to miles.

The same tools are available from the [local MCP server](../../local_mcp.md).
