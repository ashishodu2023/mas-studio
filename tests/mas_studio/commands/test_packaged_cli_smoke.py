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

"""Smoke test for a wheel built from this checkout."""

import os
import subprocess
import sys
import venv
from pathlib import Path
from typing import Dict
from typing import List
from typing import Set

import pytest

pytestmark = pytest.mark.smoke

REPO_ROOT: Path = Path(__file__).resolve().parents[3]
INHERITED_VARIABLES: Set[str] = {
    "PATH",
    "HOME",
    "TMPDIR",
    "TEMP",
    "TMP",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "SYSTEMROOT",
    "COMSPEC",
    "PATHEXT",
    "USERPROFILE",
    "LOCALAPPDATA",
}
INHERITED_PREFIXES: tuple = ("PIP_", "SSL_CERT_", "REQUESTS_CA_", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY")
INSTALL_TIMEOUT_SECONDS: int = 1800


def _clean_env() -> Dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if key in INHERITED_VARIABLES or key.upper().startswith(INHERITED_PREFIXES)
    }


def test_packaged_cli_help_lists_run_and_host(tmp_path: Path) -> None:
    """A wheel install exposes mas-studio run and host."""
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    env = _clean_env()
    if "SETUPTOOLS_SCM_PRETEND_VERSION" in os.environ:
        env["SETUPTOOLS_SCM_PRETEND_VERSION"] = os.environ["SETUPTOOLS_SCM_PRETEND_VERSION"]
    subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--outdir", str(dist_dir), str(REPO_ROOT)],
        cwd=dist_dir,
        env=env,
        input="",
        text=True,
        check=True,
        timeout=INSTALL_TIMEOUT_SECONDS,
    )
    wheels: List[Path] = sorted(dist_dir.glob("*.whl"))
    assert len(wheels) == 1
    venv_dir = tmp_path / "venv"
    venv.EnvBuilder(with_pip=True).create(venv_dir)
    bindir = venv_dir / ("Scripts" if os.name == "nt" else "bin")
    python = bindir / ("python.exe" if os.name == "nt" else "python")
    studio = bindir / ("mas-studio.exe" if os.name == "nt" else "mas-studio")
    subprocess.run(
        [str(python), "-m", "pip", "install", "--quiet", str(wheels[0])],
        env=env,
        input="",
        text=True,
        check=True,
        timeout=INSTALL_TIMEOUT_SECONDS,
    )
    env["PATH"] = os.pathsep.join([str(bindir), env.get("PATH", "")])
    result = subprocess.run(
        [str(studio), "--help"],
        cwd=tmp_path,
        env=env,
        input="",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout
    assert "run" in result.stdout
    assert "host" in result.stdout
