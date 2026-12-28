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

"""Local launch checks that do not need a live model key."""

from pathlib import Path

import pytest

from neuro_san_studio.commands.chat import ChatCommand
from neuro_san_studio.commands.run import NeuroSanRunner


def test_chat_rejects_invalid_network_name(capsys: pytest.CaptureFixture[str]) -> None:
    """A path-like or empty network name fails before any model call."""
    assert ChatCommand("../secret").run() == 1
    assert "Invalid network name" in capsys.readouterr().err
    assert ChatCommand("bad name").run() == 1


def test_missing_key_stops_the_local_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """mas-studio run exits when every LLM credential is missing or still a placeholder."""
    for name in (
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GOOGLE_API_KEY",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_ENDPOINT",
        "MISTRAL_API_KEY",
        "OPENROUTER_API_KEY",
        "GOOGLE_GENAI_USE_VERTEXAI",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "YOUR_OPENAI_API_KEY")
    runner = NeuroSanRunner.__new__(NeuroSanRunner)
    runner.root_dir = tmp_path
    runner.args = {"client_only": False}
    with pytest.raises(SystemExit) as exited:
        runner._require_llm_credentials()  # pylint: disable=protected-access
    assert exited.value.code == 1


def test_generated_manifest_is_created_when_absent(tmp_path: Path) -> None:
    """A checkout without registries/generated gets an empty manifest before the server starts."""
    runner = NeuroSanRunner.__new__(NeuroSanRunner)
    runner.root_dir = tmp_path
    runner._ensure_generated_manifest()  # pylint: disable=protected-access
    manifest = tmp_path / "registries" / "generated" / "manifest.hocon"
    assert manifest.is_file()
    assert manifest.read_text(encoding="utf-8").strip() in ("{}", "{\n}")


def test_busy_port_exits_without_killing(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A port conflict stops startup and does not offer to kill the other process."""
    runner = NeuroSanRunner.__new__(NeuroSanRunner)
    runner.args = {"client_only": False, "server_only": True}
    conflict = (["Agent server HTTP port 8080 is already in use."], [8080])
    monkeypatch.setattr(runner, "_check_port_conflicts", lambda: conflict)
    killed = {"called": False}

    def _boom(_ports: list[int]) -> None:
        killed["called"] = True

    monkeypatch.setattr(runner, "_kill_processes_on_ports", _boom)
    with pytest.raises(SystemExit) as exited:
        runner.conditional_start_servers()
    assert exited.value.code == 1
    assert killed["called"] is False
    assert "Stop the process" in capsys.readouterr().out
