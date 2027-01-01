import asyncio
import json

import pytest

from cosmosforge.core.k8s.scheduling import admission


def pod(name, cpu, role="agent", phase="Running", *, sidecar=None):
    requests = [{"resources": {"requests": {"cpu": value}}}
                for value in (cpu, sidecar) if value]
    return {"metadata": {"name": name, "labels": {"cosmosforge-role": role}},
            "spec": {"containers": requests}, "status": {"phase": phase}}


def test_agent_cannot_consume_reserved_cpu():
    pods = [pod("agent", "7", sidecar="500m"), pod("complete", "10", phase="Succeeded")]
    gate = admission.admission_block
    assert gate(pods, 500, "agent", 10000, 2000) is None
    assert gate(pods, 1000, "agent", 10000, 2000)
    assert gate(pods, 2500, "verifier", 10000, 2000) is None
    assert gate(pods, 3000, "verifier", 10000, 2000)
    assert gate([pod("pending", "1", "verifier", "Pending")], 1000, "agent", 10000, 2000)


def test_waiting_verifier_leads_admission_across_process_gate(tmp_path, monkeypatch):
    policy = {"directory": str(tmp_path), "cpu_millis": 10000, "verifier_reserve_millis": 2000}
    async def run():
        waiting, release = asyncio.Event(), asyncio.Event()
        pods = [pod("active", "9")]
        created = []

        async def call(args, **kwargs):
            if args[0] == "get":
                return 0, json.dumps({"items": pods}).encode(), b""
            created.append(json.loads(kwargs["data"])["metadata"]["name"])

        async def wait(seconds):
            waiting.set()
            await release.wait()

        monkeypatch.setattr(admission.asyncio, "sleep", wait)
        verify = asyncio.create_task(admission.create_pod(
            call, pod("verify", "2", "verifier"), "verifier", policy, lambda _: None))
        await waiting.wait()
        pods.clear()
        with pytest.raises(admission.AdmissionWait, match="verifier is waiting"):
            await admission.create_pod(call, pod("next", "1"), "agent", policy, lambda _: None)
        retry_waiting = asyncio.Event()
        def on_retry_wait(reason):
            assert reason == "reserved"
            retry_waiting.set()

        retry = asyncio.create_task(admission.create_pod(
            call, pod("next", "1"), "agent", policy, on_retry_wait, wait_for_agent=True))
        await retry_waiting.wait()
        release.set()
        await asyncio.gather(verify, retry)
        assert created == ["verify", "next"]

    asyncio.run(run())


def test_admission_dns_recovery_releases_lock_and_creates_once(tmp_path, monkeypatch):
    import fcntl
    from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
    policy = {'directory': str(tmp_path), 'cpu_millis': 10000, 'verifier_reserve_millis': 2000}
    calls, waits = [], []
    async def call(args, **kwargs):
        calls.append(args[0])
        if args[0] == 'get':
            if calls.count('get') <= 3:
                raise KubernetesTransportError('dial tcp: lookup api: Try again')
            return 0, b'{"items":[]}', b''
    async def sleep(seconds):
        with (tmp_path / 'admission.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        waits.append(seconds)
        assert admission._has_waiter(tmp_path)
    monkeypatch.setattr(admission.asyncio, 'sleep', sleep)
    asyncio.run(admission.create_pod(call, pod('verify', '2', 'verifier'),
                                   'verifier', policy, lambda _: None))
    assert calls == ['get'] * 4 + ['create']
    assert len(waits) == 3
    assert not admission._has_waiter(tmp_path)


@pytest.mark.parametrize('error', [RuntimeError('Forbidden'), asyncio.CancelledError()])
def test_admission_does_not_retry_permanent_errors_or_cancellation(tmp_path, error):
    calls = []
    async def call(args, **kwargs):
        calls.append(args)
        raise error
    policy = {'directory': str(tmp_path), 'cpu_millis': 10000, 'verifier_reserve_millis': 2000}
    with pytest.raises(type(error)):
        asyncio.run(admission.create_pod(call, pod('verify', '2'), 'verifier', policy, lambda _: None))
    assert len(calls) == 1
    assert not admission._has_waiter(tmp_path)


def test_admission_persistent_outage_is_bounded(tmp_path, monkeypatch):
    from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
    from unittest.mock import AsyncMock
    monkeypatch.setattr(admission, 'API_OUTAGE_LIMIT_SEC', 0)
    call = AsyncMock(side_effect=KubernetesTransportError('DNS unavailable'))
    policy = {'directory': str(tmp_path), 'cpu_millis': 10000, 'verifier_reserve_millis': 2000}
    with pytest.raises(KubernetesTransportError):
        asyncio.run(admission.create_pod(call, pod('verify', '2'), 'verifier', policy, lambda _: None))
    assert call.await_count == 1
