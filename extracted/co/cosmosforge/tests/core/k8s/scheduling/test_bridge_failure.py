import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.models.trial.paths import TrialPaths

from cosmosforge.core.k8s.scheduling import agent_exec


def test_confirmed_bridge_exit_stops_waiting_and_preserves_cause(tmp_path):
    commands = []
    async def call(args, **kwargs):
        commands.append(args[-1])
        return 0, b'', b''
    pod = {'status': {'phase': 'Running', 'containerStatuses': [
        {'name': 'model-bridge', 'state': {'terminated': {'reason': 'OOMKilled', 'exitCode': 137}}}]},
        'spec': {'containers': [{'name': 'model-bridge', 'resources': {'limits': {'memory': '1Gi'}}}]}}
    env = SimpleNamespace(pod='pod', model_bridge={'model': 'kimi-k3.1-pro'},
                          trial_paths=TrialPaths(tmp_path), _guard=lambda args: args,
                          _call=call, upload_file=AsyncMock(),
                          _kubectl=AsyncMock(return_value=(0, json.dumps(pod).encode(), b'')))
    with pytest.raises(RuntimeError, match='model-bridge.*OOMKilled.*137'):
        asyncio.run(agent_exec.run(env, b'agent'))
    assert any('kill -KILL' in command for command in commands)
    assert 'OOMKilled' in (tmp_path / 'k8s-container-exit.json').read_text()


def test_unavailable_bridge_status_does_not_abort_live_agent(tmp_path, monkeypatch):
    polls = 0
    commands = []
    async def call(args, **kwargs):
        nonlocal polls
        command = args[-1]
        commands.append(command)
        if command.startswith('if test -f'):
            polls += 1
            return 0, b'0' if polls == 2 else b'', b''
        return 0, b'', b''
    async def download(source, target):
        target.write_bytes(b'output')
    env = SimpleNamespace(pod='pod', model_bridge={'model': 'kimi-k3.1-pro'},
                          trial_paths=TrialPaths(tmp_path), _guard=lambda args: args,
                          _call=call, upload_file=AsyncMock(), download_file=download,
                          _kubectl=AsyncMock(side_effect=TimeoutError()))
    monkeypatch.setattr(agent_exec.random, 'uniform', lambda *args: .001)
    assert asyncio.run(agent_exec.run(env, b'agent')) == (0, b'output', b'output')
    assert not any('kill -KILL' in command for command in commands)
