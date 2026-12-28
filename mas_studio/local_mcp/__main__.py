"""Start the local MCP server: python -m mas_studio.local_mcp."""

from mas_studio.local_mcp.local_mcp_server import LocalMcpServer


class LocalMcpMain:  # pylint: disable=too-few-public-methods
    """Entry point for the local MCP server module."""

    @staticmethod
    def main() -> None:
        """Start the local MCP server on localhost."""
        LocalMcpServer().run()


if __name__ == "__main__":
    LocalMcpMain.main()
