import httpx
import pytest
from cosmosforge.client import cli


def test_retries_only_known_unqueued_response(monkeypatch):
    calls = []
    monkeypatch.setattr(cli.time, 'sleep', lambda _: None)
    def handle(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(503, headers={'X-Cosmosforge-Not-Queued': 'true'})
        return httpx.Response(202, json={'run_id': 'run-one'})
    with httpx.Client(transport=httpx.MockTransport(handle), base_url='http://test') as client:
        assert cli._submit_run(client, '/eval/k8s', {}).status_code == 202
    assert len(calls) == 2


def test_retries_when_storage_accounting_exceeds_one_minute(monkeypatch):
    clock = 0
    monkeypatch.setattr(cli.time, 'monotonic', lambda: clock)

    def sleep(seconds):
        nonlocal clock
        clock += seconds

    monkeypatch.setattr(cli.time, 'sleep', sleep)

    def handle(request):
        if clock < 90:
            return httpx.Response(503, headers={'X-Cosmosforge-Not-Queued': 'true'})
        return httpx.Response(202, json={'run_id': 'run-one'})

    with httpx.Client(transport=httpx.MockTransport(handle), base_url='http://test') as client:
        assert cli._submit_run(client, '/eval/k8s', {}).status_code == 202


@pytest.mark.parametrize('timeout', [False, True])
def test_ambiguous_failure_is_not_retried(timeout):
    calls = []
    def handle(request):
        calls.append(request)
        if timeout:
            raise httpx.ReadTimeout('timed out', request=request)
        return httpx.Response(503)
    with httpx.Client(transport=httpx.MockTransport(handle), base_url='http://test') as client:
        if timeout:
            with pytest.raises(httpx.ReadTimeout):
                cli._submit_run(client, '/eval/k8s', {})
        else:
            assert cli._submit_run(client, '/eval/k8s', {}).status_code == 503
    assert len(calls) == 1
