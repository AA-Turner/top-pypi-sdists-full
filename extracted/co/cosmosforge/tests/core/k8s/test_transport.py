import asyncio
import io
import tarfile
from unittest.mock import AsyncMock

import pytest

from cosmosforge.core.k8s.environment import KubernetesEnvironment
from cosmosforge.core.k8s.capacity_wait import CapacityWait, check_wait
from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError


@pytest.mark.parametrize("final,shared", [(b"first\nsecond\n", True), (b"other\n", False)])
def test_agent_download_retains_one_copy_when_full_log_covers_checkpoint(tmp_path, final, shared):
    from harbor.models.trial.paths import TrialPaths

    env = object.__new__(KubernetesEnvironment)
    env.created = True
    env.pod = "test"
    env.trial_paths = TrialPaths(tmp_path)
    env._guard = lambda args: args
    agent = env.trial_paths.agent_dir
    agent.mkdir()
    checkpoint = agent / "claude-code.partial.jsonl"
    checkpoint.write_bytes(b"first\n")

    async def download(*args, stdout, **kwargs):
        with tarfile.open(fileobj=stdout, mode="w") as archive:
            log = tarfile.TarInfo("claude-code.txt")
            log.size = len(final)
            archive.addfile(log, io.BytesIO(final))

    env._call = download
    raw_log = agent / "claude-code.txt"
    for _ in range(2):
        asyncio.run(env.download_dir("/logs/agent", agent))
        assert raw_log.read_bytes() == final
        assert checkpoint.read_bytes() == (final if shared else b"first\n")
        assert raw_log.samefile(checkpoint) is shared


@pytest.mark.parametrize(("storage", "fallback", "expected"), [(None, 20480, "20480Mi"),
                                                              (4096, 20480, "4096Mi"),
                                                              (None, None, "1024Mi")])
def test_separate_verifier_inherits_unspecified_resources(tmp_path, storage, fallback, expected):
    import json
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths

    env = KubernetesEnvironment(
        cluster={"kubeconfig": "/test", "namespace": "test"}, attempt="test",
        images={"verifier": "test"}, environment_dir=tmp_path, environment_name="test",
        session_id="test__verifier__x", trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig(storage_mb=storage, memory_mb=storage),
        verifier_storage_mb=fallback, verifier_memory_mb=fallback)
    env._call = AsyncMock(side_effect=[
        (0, b"", b""),
        (0, b'{"status":{"containerStatuses":[{"name":"task","ready":true}]}}', b""),
    ])
    asyncio.run(env.start())
    pod = json.loads(env._call.call_args_list[0].kwargs["data"])
    resources = pod["spec"]["containers"][0]["resources"]
    assert resources["requests"]["ephemeral-storage"] == expected
    assert resources["limits"]["ephemeral-storage"] == expected
    assert resources["requests"]["memory"] == expected
    assert resources["limits"]["memory"] == expected
    security = pod['spec']['containers'][0]['securityContext']
    assert 'KILL' in security['capabilities']['add']
    assert security['allowPrivilegeEscalation'] is False


@pytest.mark.parametrize(("kind", "selected", "tier", "cpus", "memory", "role", "label", "changes"), [
    ("review", True, True, 4, 8192, "agent", "reduced", {"cpu": "2", "memory": "4096Mi"}),
    ("tbs-analyze", True, True, 4, 9216, "agent", "reduced", {"cpu": "2", "memory": "4096Mi"}),
    ("review", True, True, 4, 2048, "agent", "reduced", {"cpu": "2"}),
    ("review", True, True, 1, 8192, "agent", "reduced", {"memory": "4096Mi"}),
    ("review", True, False, 2, 4096, "agent", None, {}),
    ("review", True, True, 2, 4096, "agent", "reduced", {"cpu": "1", "memory": "2048Mi"}),
    ("tbs-analyze", True, True, 2, 4096, "agent", "reduced", {"cpu": "1", "memory": "2048Mi"}),
    ("trace-audit", True, True, 2, 4096, "agent", "reduced", {"cpu": "1", "memory": "2048Mi"}),
    ("tbs-analyze", True, True, 2, 2048, "agent", None, {}),
    ("tbs-analyze", True, True, 1, 4096, "agent", None, {}),
    ("review", False, True, 2, 4096, "agent", "control", {}),
    ("review", True, True, 2, 4096, "verifier", None, {}),
    (None, True, True, 2, 4096, "agent", None, {}),
])
def test_review_canary_caps_agent_requests(tmp_path, kind, selected, tier, cpus, memory, role, label, changes):
    import json
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths

    cluster = {"kubeconfig": "/test", "namespace": "test"}
    if kind:
        cluster["review_request_canary"] = {"kind": kind, "selected": selected, "standard_tier": tier}
    env = KubernetesEnvironment(
        cluster=cluster, attempt="test", images={role: "test"}, environment_dir=tmp_path,
        environment_name="test", session_id="test__verifier__x" if role == "verifier" else "test__env",
        trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig(cpus=cpus, memory_mb=memory, storage_mb=4096))
    env._call = AsyncMock(side_effect=[
        (0, b"", b""),
        (0, b'{"status":{"containerStatuses":[{"name":"task","ready":true}]}}', b""),
        *([(0, b"", b"")] if role == "agent" else []),
    ])
    asyncio.run(env.start())
    pod = json.loads(env._call.call_args_list[0].kwargs["data"])
    resources = pod["spec"]["containers"][0]["resources"]
    assert pod["metadata"]["labels"].get("cosmosforge-review-request") == label
    assert pod["metadata"]["labels"].get("cosmosforge-review-kind") == (kind if label else None)
    expected_tier = "2cpu-4gi" if label and tier and (cpus, memory) == (2, 4096) else None
    assert pod["metadata"]["labels"].get("cosmosforge-review-request-tier") == expected_tier
    assert resources["limits"] == {"cpu": f"{cpus:g}", "memory": f"{memory}Mi", "ephemeral-storage": "4096Mi"}
    assert resources["requests"] == {**resources["limits"], **changes}


def test_verifier_download_keeps_pod_eviction_reason(tmp_path):
    import json
    from harbor.models.trial.paths import TrialPaths

    env = object.__new__(KubernetesEnvironment)
    env.created = True
    env.role = "verifier"
    env.pod = "test"
    env.trial_paths = TrialPaths(tmp_path)
    env._guard = lambda args: args
    env._call = AsyncMock(side_effect=[
        RuntimeError('container not found ("task")'),
        (0, b'{"status":{"phase":"Failed","reason":"Evicted","message":"storage limit"}}', b""),
    ])
    with pytest.raises(RuntimeError, match="container not found"):
        asyncio.run(env.download_dir("/logs/verifier", tmp_path / "verifier"))
    detail = json.loads((tmp_path / "k8s-verifier-download-error.json").read_text())
    assert detail["reason"] == "Evicted"
    assert detail["message"] == "storage limit"


@pytest.mark.parametrize('timeout', [None, 600, 0.05])
def test_exec_preserves_harbor_timeout(timeout):
    environment = object.__new__(KubernetesEnvironment)
    environment.pod = 'test'
    environment._guard = lambda args: args
    environment._resolve_user = lambda user: user
    environment._merge_env = lambda env: env
    environment._call = AsyncMock(return_value=(0, b'finished', b''))
    result = asyncio.run(environment.exec('sleep 310; echo finished', timeout_sec=timeout))
    assert result.stdout == 'finished'
    assert environment._call.call_args.kwargs['timeout'] is timeout


def test_transport_cancellation_kills_kubectl(monkeypatch):
    environment = object.__new__(KubernetesEnvironment)
    environment.cluster = {'kubeconfig': '/test', 'namespace': 'test'}

    class Process:
        returncode = None
        killed = False
        finished = asyncio.Event()

        async def communicate(self, data):
            await self.finished.wait()
            return b'', b''

        def kill(self):
            self.killed = True
            self.returncode = -9
            self.finished.set()

    process = Process()
    monkeypatch.setattr(asyncio, 'create_subprocess_exec', AsyncMock(return_value=process))

    async def run():
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(environment._call(['exec'], timeout=None), 0.01)

    asyncio.run(run())
    assert process.killed


@pytest.mark.parametrize("error", [b"error: read: connection reset by peer",
                                   b"error: unexpected error when reading response body. Please retry. "
                                   b"Original error: http2: client connection lost"])
def test_disconnected_download_replaces_partial_bytes_without_replaying_agent(tmp_path, monkeypatch, error):
    environment = object.__new__(KubernetesEnvironment)
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    calls = 0

    async def kubectl(args, *, stdout, **kwargs):
        nonlocal calls
        calls += 1
        if stdout is not None:
            stdout.write(b'damaged-data' if calls == 1 else b'reward')
        if calls != 2:
            return 1, b'', error
        return 0, b'', b''

    environment._kubectl = kubectl
    target = tmp_path / 'download'
    with target.open('w+b') as stream:
        asyncio.run(environment._call(['exec', 'pod', '--', 'cat'], stdout=stream,
                                      replay_transfer=True))
    assert target.read_bytes() == b'reward'
    code, _, _ = asyncio.run(environment._call(['exec', 'pod', '--', 'agent'], check=False))
    assert code == 1
    assert calls == 3


def test_hung_pod_status_request_is_retried_within_lookup_budget(monkeypatch):
    environment = object.__new__(KubernetesEnvironment)
    environment._kubectl = AsyncMock(side_effect=[TimeoutError(), (0, b'pod', b'')])
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    assert asyncio.run(environment._call(['get', 'pod', 'test'], timeout=60))[1] == b'pod'
    assert [call.kwargs['timeout'] for call in environment._kubectl.call_args_list] == [12, 12]


def test_hung_detached_agent_poll_retries_within_lookup_budget(monkeypatch):
    environment = object.__new__(KubernetesEnvironment)
    environment._kubectl = AsyncMock(side_effect=[TimeoutError(), (0, b'finished', b'')])
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    result = asyncio.run(environment._call(['exec', 'pod', '--', 'cat', '/status'],
                                           timeout=60, replay_short_request=True))
    assert result[1] == b'finished'
    assert [call.kwargs['timeout'] for call in environment._kubectl.call_args_list] == [12, 12]


def test_detached_agent_survives_a_full_poll_reconnect_window(monkeypatch):
    from types import SimpleNamespace
    from cosmosforge.core.k8s.scheduling import agent_exec

    polls = launches = 0
    async def call(args, **kwargs):
        nonlocal polls, launches
        command = args[-1]
        if 'setsid -f' in command:
            launches += 1
        if command.startswith('if test -f'):
            polls += 1
            if polls == 1:
                raise KubernetesTransportError('kubectl API request timed out')
            return 0, b'0\n', b''
        assert 'kill -KILL' not in command
        return 0, b'', b''

    async def download(source, target):
        target.write_bytes(b'finished')

    environment = SimpleNamespace(pod='test', _guard=lambda args: args, _call=call,
                                  upload_file=AsyncMock(), download_file=download)
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    assert asyncio.run(agent_exec.run(environment, b'agent')) == (0, b'finished', b'finished')
    assert (launches, polls) == (1, 2)


def test_detached_agent_survives_a_replayed_launch(tmp_path, monkeypatch):
    import shutil
    import subprocess
    from types import SimpleNamespace
    from cosmosforge.core.k8s.scheduling import agent_exec

    if not shutil.which('setsid'):
        pytest.skip('requires setsid')
    monkeypatch.setattr(agent_exec.random, 'uniform', lambda *args: .02)
    environment = SimpleNamespace(pod='test', _guard=lambda args: args)

    async def call(args, **kwargs):
        result = subprocess.run(args[3:], capture_output=True, check=False, timeout=2)
        if 'setsid -f' in args[-1]:
            # The first launch reached the Pod but its acknowledgment was lost.
            result = subprocess.run(args[3:], capture_output=True, check=True, timeout=2)
        return result.returncode, result.stdout, result.stderr

    async def copy(source, target):
        shutil.copyfile(source, target)

    environment._call = call
    environment.upload_file = copy
    environment.download_file = copy
    import shlex
    counter = shlex.quote(str(tmp_path / 'launches'))
    script = f'echo launched >> {counter}; sleep .05; echo result; echo warning >&2; exit 7\n'
    assert asyncio.run(asyncio.wait_for(agent_exec.run(environment, script.encode()), 4)) == (
        7, b'result\n', b'warning\n')
    assert (tmp_path / 'launches').read_text() == 'launched\n'


def test_rejected_pod_has_no_artifacts_to_collect(tmp_path):
    environment = object.__new__(KubernetesEnvironment)
    environment.created = False
    environment._call = AsyncMock(side_effect=AssertionError('nonexistent Pod'))
    asyncio.run(environment.download_file('/logs/file', tmp_path / 'file'))
    asyncio.run(environment.download_dir('/logs', tmp_path / 'logs'))
    assert not (tmp_path / 'file').exists()


def test_admission_rejection_does_not_mask_original_error(tmp_path):
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths
    environment = KubernetesEnvironment(
        cluster={'kubeconfig': '/test', 'namespace': 'test'}, attempt='test',
        images={'agent': 'test-image'}, environment_dir=tmp_path,
        environment_name='test', session_id='test', trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig(cpus=1, memory_mb=16384, storage_mb=1024))
    environment._call = AsyncMock(side_effect=RuntimeError('Error from server (Forbidden): limit is 16Gi'))
    with pytest.raises(RuntimeError, match='Forbidden'):
        asyncio.run(environment.start())
    assert environment.created is False
    asyncio.run(environment.download_dir('/logs', tmp_path / 'logs'))
    asyncio.run(environment.stop())
    assert environment._call.call_count == 1


@pytest.mark.parametrize("role", ["agent", "verifier"])
def test_review_waits_for_namespace_quota_in_same_attempt(tmp_path, monkeypatch, role):
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths

    environment = KubernetesEnvironment(
        cluster={"kubeconfig": "/test", "namespace": "test"}, attempt="test",
        images={role: "test-image"}, environment_dir=tmp_path, environment_name="test",
        session_id="test__verifier__x" if role == "verifier" else "test",
        trial_paths=TrialPaths(tmp_path), task_env_config=EnvironmentConfig())
    environment._call = AsyncMock(side_effect=[
        RuntimeError("Error from server (Forbidden): exceeded quota: cpu, requested: requests.cpu=4"),
        (0, b"", b""),
        (0, b'{"status":{"containerStatuses":[{"name":"task","ready":true}]}}', b""),
    ])
    wait = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", wait)
    monkeypatch.setattr("cosmosforge.core.environment.cpu_budget.install_cpu_budget", AsyncMock())
    monkeypatch.setattr(environment, "_upload_environment_dir_after_start", AsyncMock())
    asyncio.run(environment.start())
    wait.assert_awaited_once()
    calls = environment._call.await_args_list
    assert calls[0] == calls[1]
    assert calls[2].args[0][:2] == ["get", "pod"]
    assert environment.created


def test_non_root_exec_is_not_silently_elevated():
    environment = object.__new__(KubernetesEnvironment)
    environment._resolve_user = lambda user: user
    environment._call = AsyncMock()
    with pytest.raises(ValueError, match='Docker fallback'):
        asyncio.run(environment.exec('id', user='solver'))
    environment._call.assert_not_called()


@pytest.mark.parametrize("role", ["agent", "verifier"])
def test_node_shortage_only_requeues_an_unstarted_agent(tmp_path, monkeypatch, role):
    import json
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths

    environment = KubernetesEnvironment(
        cluster={'kubeconfig': '/test', 'namespace': 'test'}, attempt='test',
        images={role: 'test-image'}, environment_dir=tmp_path, capacity_path=tmp_path,
        environment_name='test', session_id='test__verifier__x' if role == 'verifier' else 'test',
        trial_paths=TrialPaths(tmp_path), task_env_config=EnvironmentConfig())
    status = {"phase": "Pending", "conditions": [{"type": "PodScheduled",
              "reason": "Unschedulable", "message": "2 Insufficient cpu"}]}
    polls = 0

    async def call(args, **kwargs):
        nonlocal polls
        if args[0] == 'create':
            return 0, b'', b''
        polls += 1
        if role == 'verifier' and polls == 6:
            return 0, b'{"status":{"containerStatuses":[{"name":"task","ready":true}]}}', b''
        return 0, json.dumps({"status": status}).encode(), b''

    environment._call = call
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    if role == 'agent':
        with pytest.raises(RuntimeError, match="Insufficient cpu"):
            asyncio.run(environment.start())
        assert polls == 5
        with pytest.raises(CapacityWait, match="nodes"):
            check_wait(tmp_path)
    else:
        (tmp_path / 'agent-started').touch()
        asyncio.run(environment.start())
        assert polls == 6
        assert check_wait(tmp_path) is None


def test_terminated_task_is_detected_with_live_sidecar(tmp_path):
    import json
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths
    environment = KubernetesEnvironment(
        cluster={'kubeconfig': '/test', 'namespace': 'test'}, attempt='test',
        images={'agent': 'test-image'}, environment_dir=tmp_path,
        environment_name='test', session_id='test', trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig())
    status = {'phase': 'Running', 'containerStatuses': [
        {'name': 'task', 'ready': False, 'state': {'terminated': {'exitCode': 1}}},
        {'name': 'model-bridge', 'ready': True, 'state': {'running': {}}}]}
    environment._call = AsyncMock(side_effect=[(0, b'', b''),
        (0, json.dumps({'status': status}).encode(), b''),
        (0, b'mkdir: Permission denied', b'')])
    with pytest.raises(RuntimeError, match='mkdir: Permission denied'):
        asyncio.run(environment.start())
    assert environment._call.call_count == 3
    manifest = json.loads(environment._call.call_args_list[0].kwargs['data'])
    assert '/root/outputs' not in str(manifest)


@pytest.mark.parametrize('operation', ['get', 'create', 'exec'])
@pytest.mark.parametrize('dns', [b'Unable to connect to the server: dial tcp: lookup api.example: Try again',
                                 b'Unable to connect to the server: net/http: TLS handshake timeout'])
def test_connection_setup_recovers_without_failing_trial(monkeypatch, operation, dns):
    environment = object.__new__(KubernetesEnvironment)
    environment._kubectl = AsyncMock(side_effect=[(1, b'', dns)] * 5 + [(0, b'ok', b'')])
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    assert asyncio.run(environment._call([operation], timeout=180))[1] == b'ok'
    assert environment._kubectl.await_count == 6


@pytest.mark.parametrize('output', [b'already executed', b''])
def test_dns_message_with_output_does_not_replay_command(tmp_path, output):
    environment = object.__new__(KubernetesEnvironment)
    dns = b'error: dial tcp: lookup api.example: Try again'
    environment._kubectl = AsyncMock(return_value=(1, output, dns))
    with (tmp_path / 'out').open('w+b') as stream:
        if not output:
            stream.write(b'already executed')
        with pytest.raises(RuntimeError, match='Try again'):
            asyncio.run(environment._call(['exec'], stdout=stream))
    assert environment._kubectl.await_count == 1


def test_reconnection_expires_without_spending_command_deadline(monkeypatch):
    from cosmosforge.core.k8s import environment as transport
    environment = object.__new__(KubernetesEnvironment)
    dns = b'error: dial tcp: lookup api.example: Try again'
    environment._kubectl = AsyncMock(return_value=(1, b'', dns))
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    with pytest.raises(RuntimeError, match='Try again'):
        asyncio.run(environment._call(['exec'], timeout=None))
    assert environment._kubectl.await_count == 16
    environment._kubectl.reset_mock()
    monkeypatch.setattr(transport.random, 'uniform', lambda *args: 1)
    with pytest.raises(RuntimeError, match='Try again'):
        asyncio.run(environment._call(['get'], timeout=.01))
    assert environment._kubectl.await_count == 1


def test_cancellation_during_dns_backoff_is_immediate(monkeypatch):
    environment = object.__new__(KubernetesEnvironment)
    dns = b'error: dial tcp: lookup api.example: Try again'
    environment._kubectl = AsyncMock(return_value=(1, b'', dns))
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock(side_effect=asyncio.CancelledError))
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(environment._call(['get']))
    assert environment._kubectl.await_count == 1


def test_detached_agent_keeps_running_across_dns_outage(tmp_path, monkeypatch):
    from cosmosforge.core.k8s.scheduling import agent_exec
    environment = object.__new__(KubernetesEnvironment)
    environment.pod = 'test'
    environment._guard = lambda args: args
    environment.upload_file = AsyncMock()
    launches = polls = 0

    async def kubectl(args, **kwargs):
        nonlocal launches, polls
        command = args[-1]
        if 'setsid -f' in command:
            launches += 1
        if command.startswith('if test -f'):
            polls += 1
            if polls <= 5:
                return 1, b'', b'error: dial tcp: lookup api.example: Try again'
            return 0, b'0\n', b''
        assert 'kill -KILL' not in command
        return 0, b'', b''

    async def download(source, target):
        target.write_bytes(b'finished' if source.endswith('/stdout') else b'')

    environment._kubectl = kubectl
    environment.download_file = download
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    assert asyncio.run(agent_exec.run(environment, b'agent')) == (0, b'finished', b'')
    assert launches == 1
    assert polls == 6


def test_completed_agent_recovers_log_download_without_relaunch(monkeypatch):
    from cosmosforge.core.k8s.scheduling import agent_exec
    from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
    environment = object.__new__(KubernetesEnvironment)
    environment.pod = 'test'
    environment._guard = lambda args: args
    environment.upload_file = AsyncMock()
    commands, reads = [], {}
    async def call(args, **kwargs):
        command = args[-1]
        commands.append(command)
        return (0, b'0\n' if command.startswith('if test -f') else b'', b'')
    async def download(source, target):
        reads[source] = reads.get(source, 0) + 1
        if reads[source] < 3:
            raise KubernetesTransportError('connection reset by peer')
        target.write_bytes(b'finished')
    environment._call = call
    environment.download_file = download
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    assert asyncio.run(agent_exec.run(environment, b'agent')) == (0, b'finished', b'finished')
    assert sum('setsid -f' in c for c in commands) == 1
    assert list(reads.values()) == [3, 3]


@pytest.mark.parametrize("role", ["agent", "verifier"])
def test_verifier_readiness_recovers_without_recreating_pod(tmp_path, monkeypatch, role):
    from harbor.models.task.config import EnvironmentConfig
    from harbor.models.trial.paths import TrialPaths
    from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
    environment = KubernetesEnvironment(
        cluster={'kubeconfig': '/test', 'namespace': 'test'}, attempt='test',
        images={'verifier': 'test-image'}, environment_dir=tmp_path,
        environment_name='test', session_id='test__verifier__x', trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig())
    environment.role = role
    from cosmosforge.core.environment import cpu_budget
    monkeypatch.setattr(cpu_budget, 'install_cpu_budget', AsyncMock())
    environment._upload_environment_dir_after_start = AsyncMock()
    environment._call = AsyncMock(side_effect=[(0, b'', b''),
        KubernetesTransportError('DNS unavailable'),
        (0, b'{"status":{"containerStatuses":[{"name":"task","ready":true}]}}', b'')])
    monkeypatch.setattr(asyncio, 'sleep', AsyncMock())
    asyncio.run(environment.start())
    assert environment.created
    assert [c.args[0][0] for c in environment._call.call_args_list] == ['create', 'get', 'get']


def test_harbor_oracle_uses_detached_execution():
    from harbor.utils.scripts import build_execution_command

    from cosmosforge.core.k8s.scheduling.agent_exec import is_agent_command

    assert is_agent_command(build_execution_command("/solution/solve.sh", "/logs/agent/oracle.txt"))
    assert not is_agent_command("chmod +x /solution/solve.sh")
    assert not is_agent_command(build_execution_command("/tests/test.sh", "/logs/verifier/test-stdout.txt"))


@pytest.mark.parametrize("cut", [515, 1024, 1536])
def test_incomplete_successful_exec_retries_only_download(tmp_path, cut):
    env = object.__new__(KubernetesEnvironment)
    env.created = True
    env.pod = "test"
    env._guard = lambda args: args
    target = tmp_path / "logs"
    calls = []

    async def download(args, *, stdout, **kwargs):
        calls.append(args)
        assert args[:4] == ["exec", "test", "--", "tar"]
        assert not (target / "stale").exists()
        compressed = len(calls) > 1
        assert args[4] == ("-czf" if compressed else "-cf")
        with tarfile.open(fileobj=stdout, mode="w:gz" if compressed else "w") as tar:
            info = tarfile.TarInfo("reward.txt" if compressed else "stale")
            info.size = 4
            tar.addfile(info, io.BytesIO(b"1.0\n"))
        if not compressed:
            stdout.truncate(cut)

    env._call = download
    asyncio.run(env.download_dir("/logs/verifier", target))
    assert len(calls) == 2
    assert (target / "reward.txt").read_text() == "1.0\n"
    assert not (target / "stale").exists()
