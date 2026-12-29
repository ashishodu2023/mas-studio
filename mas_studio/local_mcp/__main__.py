"""Start the local MCP servers: python -m mas_studio.local_mcp."""

from mas_studio.local_mcp.local_mcp_fleet import LocalMcpFleet


class LocalMcpMain:  # pylint: disable=too-few-public-methods
    """Entry point for the local MCP server module."""

    @staticmethod
    def main() -> None:
        """Start the local MCP fleet on localhost."""
        LocalMcpFleet().run()


if __name__ == "__main__":
    LocalMcpMain.main()
