"""The shared native-pytest launcher (`integration-tests/python/native_pytest.py`) and its entrypoints.

The session and rppg entrypoints were identical apart from the service name, and each had its own copy of this
test. They now share one launcher, so the contract is tested once for both.
"""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

ENTRYPOINTS = {
    "session": "packages/pip/tests/session/session_live.py",
    "rppg": "packages/pip/tests/rppg/rppg_live.py",
}


@pytest.mark.parametrize("service", sorted(ENTRYPOINTS))
def test_missing_selection_or_config_fails_with_native_junit(service, tmp_path, child_env):
    script = ROOT / "integration-tests" / "python" / f"{service}_integration.py"
    module = ROOT / ENTRYPOINTS[service]
    commands = [
        [sys.executable, str(script)],
        [sys.executable, "-m", "pytest", "-q", "--tb=short", str(module)],
    ]
    commands.append(commands[0].copy())
    for index, command in enumerate(commands):
        directory = tmp_path / ("unselected" if index == 1 else "direct")
        directory.mkdir(exist_ok=True)
        if index == 1:
            command.append("--junitxml=" + str(directory / "junit.xml"))
        result = subprocess.run(
            command,
            cwd=ROOT,
            env=child_env(HC_INTEGRATION_REPORT_DIR=str(directory)),
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 1, result.stdout + result.stderr
        suites = ET.parse(list(directory.rglob("junit.xml"))[-1]).getroot()
        assert sum(int(s.get("tests", 0)) for s in suites) > 0


def test_the_shared_launcher_builds_a_unique_report_directory_and_returns_the_native_code(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "integration-tests" / "python"))
    try:
        import native_pytest
    finally:
        sys.path.pop(0)
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"], seen["env"] = command, kwargs["env"]

        class Result:
            returncode = 3

        return Result()

    monkeypatch.setattr(native_pytest.subprocess, "run", fake_run)
    monkeypatch.setenv("HC_INTEGRATION_REPORT_DIR", str(tmp_path))
    first = native_pytest.launch("demo", "packages/pip/tests/demo_live.py")
    directory_one = seen["env"]["HC_INTEGRATION_REPORT_DIR"]
    native_pytest.launch("demo", "packages/pip/tests/demo_live.py")

    assert first == 3
    assert "--demo-live" in seen["command"]
    assert seen["env"]["HC_INTEGRATION_REPORT_DIR"] != directory_one
    assert Path(directory_one).parent == tmp_path and Path(directory_one).name.startswith("demo-")
