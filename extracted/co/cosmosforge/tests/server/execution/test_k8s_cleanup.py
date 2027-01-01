import json
from types import SimpleNamespace

from cosmosforge.core.k8s import cluster


def test_cleanup_deletes_only_attempt_pods(tmp_path, monkeypatch):
    root = tmp_path / "attempt-1"
    root.mkdir()
    (root / "k8s-attempt.json").write_text(json.dumps({"kubeconfig": "/test", "namespace": "test"}))
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            return SimpleNamespace(stdout=b'{"items":[{"metadata":{"name":"owned"}}]}')
        return SimpleNamespace(stdout=b'{"items":[]}')

    monkeypatch.setattr(cluster.subprocess, "run", run)
    assert cluster.attempt_resources(root, delete=True) is False
    assert calls[0][-4:] == ["-l", "cosmosforge-attempt=attempt-1", "-o", "json"]
    assert calls[1][-5:] == ["delete", "pods", "owned", "--ignore-not-found", "--wait=false"]
    assert calls[0] == calls[2]
