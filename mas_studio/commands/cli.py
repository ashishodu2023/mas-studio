# Copyright © 2025-2026 Cognizant Technology Solutions Corp, www.cognizant.com.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# END COPYRIGHT
# Modified for mas-studio.

"""Typer CLI dispatcher for the mas-studio package."""

import os
import sys
from typing import Optional

import typer

from mas_studio.commands.project_environment import ProjectEnvironment
from mas_studio.commands.run import NeuroSanRunner


class NeuroSanStudioCli:  # pylint: disable=too-few-public-methods
    """Typer CLI dispatcher: routes `mas-studio <subcommand>` invocations."""

    app = typer.Typer(
        name="mas-studio",
        help="mas-studio CLI.",
        no_args_is_help=True,
        add_completion=False,
    )

    @staticmethod
    def _version_callback(value: bool) -> bool:
        """Print the mas-studio version (and where it resolved from) and exit."""
        if value:
            # pylint: disable-next=import-outside-toplevel
            from mas_studio.utils.version import resolve_version

            version, source = resolve_version()
            typer.echo(f"mas-studio {version} ({source})")
            raise typer.Exit()
        return value

    @staticmethod
    @app.callback()
    def _main(
        ctx: typer.Context,
        _version: bool = typer.Option(
            False,
            "--version",
            "-V",
            help="Show the installed mas-studio version and exit.",
            callback=_version_callback,
            is_eager=True,
        ),
    ) -> None:
        """mas-studio CLI."""
        if any(arg in ctx.help_option_names for arg in sys.argv[1:]):
            return
        ProjectEnvironment(os.getcwd()).load_env_file()

    @staticmethod
    def _validate_run_flags(overrides: dict) -> None:
        """Reject mutually exclusive run-flag combinations."""
        client_only = "client_only" in overrides
        server_only = "server_only" in overrides
        if client_only and server_only:
            raise typer.BadParameter("You cannot specify both --client-only and --server-only at the same time.")
        if client_only and ("server_host" in overrides or "server_http_port" in overrides):
            raise typer.BadParameter(
                "You cannot specify --server-host or --server-http-port when using --client-only mode."
            )
        if server_only and "ui_port" in overrides:
            raise typer.BadParameter("You cannot specify --ui-port when using --server-only mode.")

    @staticmethod
    @app.command(
        "run",
        help="Start the local agent server, Python flow API, and Node.js web UI.",
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
        },
    )
    def _run_command(  # pylint: disable=too-many-arguments
        ctx: typer.Context,
        *,
        server_host: Optional[str] = typer.Option(None, "--server-host", help="Host address for the agent server."),
        server_http_port: Optional[int] = typer.Option(
            None, "--server-http-port", help="Port number for the agent server HTTP endpoint."
        ),
        ui_port: Optional[int] = typer.Option(None, "--ui-port", help="Port number for the local web UI."),
        log_level: Optional[str] = typer.Option(None, "--log-level", help="Log level for all processes."),
        thinking_file: Optional[str] = typer.Option(None, "--thinking-file", help="Path to the agent thinking file."),
        client_only: bool = typer.Option(
            False, "--client-only", help="Run only the local web UI without the agent server."
        ),
        server_only: bool = typer.Option(
            False, "--server-only", help="Run only the agent server without the local web UI."
        ),
        reload: bool = typer.Option(
            False, "--reload", help="Reload the web UI on code changes. Off unless this flag or MAS_STUDIO_DEV is set."
        ),
    ) -> None:
        """Pass Typer-parsed run flags straight to NeuroSanRunner."""
        run_flags: dict = {
            "server_host": server_host,
            "server_http_port": server_http_port,
            "ui_port": ui_port,
            "log_level": log_level,
            "thinking_file": thinking_file,
            "client_only": client_only,
            "server_only": server_only,
            "reload": reload,
        }
        overrides = {key: value for key, value in run_flags.items() if value not in (None, False)}

        NeuroSanStudioCli._validate_run_flags(overrides)
        if "ui_port" in overrides:
            overrides["nsflow_port"] = overrides.pop("ui_port")
        NeuroSanRunner(cli_overrides=overrides, extra_args=list(ctx.args)).run()

    @staticmethod
    @app.command("host", help="Start the hosted multi-user app behind a login.")
    def _host_command() -> None:
        """Start the UI, the agent server, and the login gateway."""
        # pylint: disable-next=import-outside-toplevel
        from mas_studio.hosted.launch import HostedLauncher

        HostedLauncher().run()

    @staticmethod
    @app.command("mcp", help="Start the local MCP servers for notes, calculator, documents, and other local tools.")
    def _mcp_command(
        host: str = typer.Option("127.0.0.1", "--host", help="Loopback bind address for the MCP servers."),
        port: int = typer.Option(8765, "--port", help="Local port when starting a single MCP profile."),
        profile: str = typer.Option(
            "fleet",
            "--profile",
            help="MCP profile to start: fleet, all, notes, calculator, documents, clock, text, json, or digest.",
        ),
    ) -> None:
        """Start the localhost MCP servers for the local tools."""
        # pylint: disable-next=import-outside-toplevel
        from mas_studio.commands.mcp import McpCommand

        raise typer.Exit(code=McpCommand(host=host, port=port, profile=profile).run())

    @staticmethod
    @app.command("check-config", help="Validate LLM configurations in a HOCON file.")
    def _check_config_command(
        hocon_path: Optional[str] = typer.Option(
            None,
            "--hocon-path",
            help="Path to the HOCON file to validate. Defaults to config/llm_config.hocon.",
        ),
    ) -> None:
        """Run the HOCON LLM-config validation and propagate its exit code."""
        # pylint: disable-next=import-outside-toplevel
        from mas_studio.commands.check_config import CheckConfigCommand

        raise typer.Exit(code=CheckConfigCommand(hocon_path=hocon_path).run())

    @staticmethod
    @app.command(
        "chat",
        help=(
            "Chat with an agent network directly (without starting the web UI).\n\n"
            "Pass the agent name as AGENT, e.g. mas-studio chat basic/notes"
        ),
        no_args_is_help=True,
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
        },
    )
    def _chat_command(  # pylint: disable=too-many-arguments
        ctx: typer.Context,
        *,
        connection: str = typer.Option(
            "direct",
            "--connection",
            help="Connection type: 'direct' (library call, default), 'http', or 'https'.",
        ),
        host: Optional[str] = typer.Option(
            None,
            "--host",
            help="Hostname of the agent server (for http/https connections).",
        ),
        port: Optional[int] = typer.Option(
            None,
            "--port",
            help="Port of the agent server.",
        ),
        one_shot: bool = typer.Option(
            False,
            "--one-shot",
            help="Send one prompt and exit (non-interactive mode).",
        ),
        list_agents: bool = typer.Option(
            False,
            "--list",
            help="List all available agents and exit.",
        ),
    ) -> None:
        """Chat with an agent network, forwarding extra options to AgentCli."""
        # pylint: disable-next=import-outside-toplevel
        from mas_studio.commands.chat import ChatCommand

        extra = list(ctx.args)
        agent = None
        if extra and not extra[0].startswith("--"):
            agent = extra.pop(0)

        raise typer.Exit(
            code=ChatCommand(
                agent=agent,
                connection=connection,
                host=host,
                port=port,
                one_shot=one_shot,
                list_agents=list_agents,
                extra_args=extra,
            ).run()
        )

    @staticmethod
    @app.command(
        "validate", help="Validate an agent network HOCON file and load its coded tool and middleware classes."
    )
    def _validate_command(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        hocon_path: str = typer.Argument(
            ...,
            help="Path to the agent network HOCON file to validate.",
        ),
        verbose: bool = typer.Option(
            False,
            "--verbose",
            help=(
                "Print the manifest discovery summary, an agent network summary when validation passes, "
                "and the full error for each class that cannot be loaded."
            ),
        ),
        external_agents: Optional[str] = typer.Option(
            None,
            "--external-agents",
            help=(
                "Additional comma-separated external agent references to treat as valid, on top of those "
                "discovered from the manifest (e.g. '/agent1,/agent2')."
            ),
        ),
        manifest: Optional[str] = typer.Option(
            None,
            "--manifest",
            help=(
                "Manifest HOCON whose served networks are accepted as external agents. "
                "Defaults to AGENT_MANIFEST_FILE, then <registry-dir>/registries/manifest.hocon."
            ),
        ),
        mcp_servers: Optional[str] = typer.Option(
            None,
            "--mcp-servers",
            help="Comma-separated MCP server URLs to treat as valid.",
        ),
        registry_dir: Optional[str] = typer.Option(
            None,
            "--registry-dir",
            help=(
                "Base directory for resolving HOCON includes and for locating registries/manifest.hocon. "
                "Defaults to the first manifest's project root, else the current directory."
            ),
        ),
    ) -> None:
        """Run the agent network HOCON validation and propagate its exit code."""
        # pylint: disable-next=import-outside-toplevel
        from mas_studio.commands.validate import ValidateCommand

        raise typer.Exit(
            code=ValidateCommand(
                hocon_path=hocon_path,
                verbose=verbose,
                external_agents=external_agents,
                mcp_servers=mcp_servers,
                registry_dir=registry_dir,
                manifest=manifest,
            ).run()
        )

    @staticmethod
    def is_clean_exit(exc: SystemExit) -> bool:
        """Tell whether a SystemExit from the app is a success or only a help screen."""
        if exc.code in (None, 0):
            return True
        return exc.code == 2 and type(exc.__context__).__name__ == "NoArgsIsHelpError"


def main() -> None:
    """Entry point for the `mas-studio` console script."""
    try:
        NeuroSanStudioCli.app()
    except SystemExit as exc:
        if not NeuroSanStudioCli.is_clean_exit(exc):
            raise


if __name__ == "__main__":
    main()
