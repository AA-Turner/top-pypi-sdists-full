import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.environments.base import ExecResult
from harbor.environments.docker.docker import DockerEnvironment

from cosmosforge.core.environment.diagnostics.verifier import diagnostic
from cosmosforge.core.images.docker import DownloadEnvironment


@pytest.mark.parametrize("code, stderr", [(0, None), (1, None), (2, "prefix" + "x" * 2000)],
                         ids=["success", "failure", "long-stderr"])
def test_verifier_diagnostics_preserve_harbor_result(tmp_path, monkeypatch, code, stderr):
    monkeypatch.delenv("COSMOSFORGE_VERIFIER_VM_IMAGE", raising=False)
    result = ExecResult(return_code=code, stderr=stderr)
    monkeypatch.setattr(DockerEnvironment, "exec", AsyncMock(return_value=result))
    environment = object.__new__(DownloadEnvironment)
    environment.trial_paths = SimpleNamespace(trial_dir=tmp_path)
    command = "(/tests/test.sh) > /logs/verifier/test-stdout.txt 2>&1"

    assert asyncio.run(environment.exec(command)) is result
    assert result.stderr == stderr
    assert diagnostic(tmp_path) == {"return_code": code, "stderr": (stderr or "")[-2000:]}
