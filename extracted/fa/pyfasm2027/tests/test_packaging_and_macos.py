"""Packaging, CLI --version, and Apple/macOS host-safety tests."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import pyfasm2027
import pyfasmc
from pyfasmc.cli.main import main as cli_main
from pyfasmc.driver.fasm_driver import locate_fasm_binary, locate_sdk_dir
from pyfasmc.errors import DriverError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"


def test_package_versions_match() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    expected = pyproject["project"]["version"]
    assert pyfasmc.__version__ == pyfasm2027.__version__ == expected
    assert locate_sdk_dir(SDK_DIR).is_dir()


def test_cli_version_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        cli_main(["--version"])
    assert exc.value.code == 0
    assert pyfasmc.__version__ in capsys.readouterr().out

    proc = subprocess.run(
        [sys.executable, "-m", "pyfasm2027", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert pyfasmc.__version__ in proc.stdout


def test_macos_rejects_bundled_linux_elf_fasm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr("pyfasmc.driver.fasm_driver.os.name", "posix")
    with pytest.raises(DriverError, match="macOS"):
        locate_fasm_binary(SDK_DIR)
