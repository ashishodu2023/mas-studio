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

"""Tests for the Typer CLI dispatcher and `main()` entry point."""

import sys
from pathlib import Path

import pytest
from pytest import MonkeyPatch

from mas_studio.commands import cli as cli_module
from mas_studio.commands import validate as validate_module
from mas_studio.commands.cli import main


@pytest.fixture(autouse=True)
def _isolate_cwd(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Run every test in this module from an empty directory."""
    monkeypatch.chdir(tmp_path)


class TestMainEntryPoint:
    """Tests for the `main()` console script entry point."""

    @staticmethod
    def _install_fake_runner(monkeypatch: MonkeyPatch) -> list[str]:
        """Replace NeuroSanRunner with a recording stand-in and return the call log."""
        call_order: list[str] = []

        class FakeRunner:  # pylint: disable=too-few-public-methods
            """Stand-in for NeuroSanRunner that records method calls."""

            # pylint: disable-next=unused-argument
            def __init__(self, cli_overrides: dict | None = None, extra_args: list | None = None) -> None:
                call_order.append("init")
                call_order.append(str(cli_overrides or {}))

            def run(self) -> None:
                """Record that run() was invoked."""
                call_order.append("run")

        monkeypatch.setattr(cli_module, "NeuroSanRunner", FakeRunner)
        return call_order

    @pytest.mark.parametrize("argv", [["mas-studio"], ["mas-studio", "chat"]])
    def test_main_with_no_args_shows_help(self, monkeypatch: MonkeyPatch, argv: list[str]) -> None:
        """A command with no_args_is_help, called without arguments, shows help and exits cleanly."""
        call_order = self._install_fake_runner(monkeypatch)
        monkeypatch.setattr(sys, "argv", argv)
        main()
        assert not call_order

    @pytest.mark.parametrize(
        "args",
        [
            ["validate"],
            ["validate", "x.hocon", "--no-such-option"],
            ["no-such-command"],
        ],
    )
    def test_main_exits_with_code_2_on_a_usage_error(self, monkeypatch: MonkeyPatch, args: list[str]) -> None:
        """A missing argument, an unknown option or an unknown command reaches the shell as exit code 2."""
        monkeypatch.setattr(sys, "argv", ["mas-studio", *args])

        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 2

    def test_main_with_run_subcommand_runs_server(self, monkeypatch: MonkeyPatch) -> None:
        """Explicit `mas-studio run` should start the server."""
        call_order = self._install_fake_runner(monkeypatch)
        monkeypatch.setattr(sys, "argv", ["mas-studio", "run"])
        main()
        assert call_order[0] == "init"
        assert call_order[-1] == "run"

    def test_main_with_validate_forwards_manifest(self, monkeypatch: MonkeyPatch) -> None:
        """`mas-studio validate x.hocon --manifest m.hocon` forwards every option to ValidateCommand."""
        captured: list = []

        class FakeValidate:  # pylint: disable=too-few-public-methods
            """Stand-in for ValidateCommand that records constructor kwargs."""

            def __init__(self, hocon_path: str, **kwargs: object) -> None:
                captured.append({"hocon_path": hocon_path, **kwargs})

            def run(self) -> int:
                """Report success."""
                return 0

        monkeypatch.setattr(validate_module, "ValidateCommand", FakeValidate)
        monkeypatch.setattr(sys, "argv", ["mas-studio", "validate", "x.hocon", "--manifest", "m.hocon"])
        main()
        assert captured == [
            {
                "hocon_path": "x.hocon",
                "verbose": False,
                "external_agents": None,
                "mcp_servers": None,
                "registry_dir": None,
                "manifest": "m.hocon",
            }
        ]

    def test_help_lists_the_local_and_hosted_commands(
        self, monkeypatch: MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The CLI help names the commands the Node frontend and Python backend still use."""
        monkeypatch.setattr(sys, "argv", ["mas-studio", "--help"])
        main()
        output = capsys.readouterr().out
        for command in ("run", "host", "chat", "validate", "check-config", "mcp"):
            assert command in output
        for removed in ("consultant", "import", "export", "init"):
            assert removed not in output
