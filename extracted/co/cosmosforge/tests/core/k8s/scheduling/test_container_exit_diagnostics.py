import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from harbor.models.trial.paths import TrialPaths

from cosmosforge.core.k8s.environment import KubernetesEnvironment


@pytest.mark.parametrize('check', [True, False])
def test_missing_container_retains_oom_without_replaying_exec(tmp_path, check):
    env = object.__new__(KubernetesEnvironment)
    env.pod = 'task-pod'
    env.trial_paths = TrialPaths(tmp_path)
    snapshot = {
        'spec': {'containers': [{'name': 'task', 'env': [{'name': 'SECRET', 'value': 'never-save'}],
                                 'resources': {'limits': {'memory': '2Gi'}}}]},
        'status': {'phase': 'Running', 'containerStatuses': [{'name': 'task', 'state': {
            'terminated': {'reason': 'OOMKilled', 'exitCode': 137}}}]},
    }
    env._kubectl = AsyncMock(side_effect=[
        (1, b'', b'error: container not found ("task")'),
        (0, json.dumps(snapshot).encode(), b''),
    ])
    async def execute():
        return await env._call(['exec', env.pod, '--', 'sh', '-c', 'echo command'], check=check)
    if check:
        with pytest.raises(RuntimeError, match='OOMKilled.*137.*2Gi'):
            asyncio.run(execute())
    else:
        code, _, error = asyncio.run(execute())
        assert code == 1 and b'OOMKilled' in error
    assert [call.args[0][0] for call in env._kubectl.await_args_list] == ['exec', 'get']
    evidence = (tmp_path / 'k8s-container-exit.json').read_text()
    assert 'OOMKilled' in evidence and 'never-save' not in evidence


def test_unavailable_diagnostics_preserve_original_error():
    env = object.__new__(KubernetesEnvironment)
    env.pod = 'deleted-pod'
    env._kubectl = AsyncMock(side_effect=[
        (1, b'', b'error: container not found ("task")'), TimeoutError(),
    ])
    with pytest.raises(RuntimeError, match='container not found'):
        asyncio.run(env._call(['exec', env.pod, '--', 'true']))
