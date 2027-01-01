import json
from concurrent.futures import ThreadPoolExecutor

from cosmosforge.server.views.resources import live_logs
from cosmosforge.server.views.resources.live_logs import clean, parse


def test_pod_discovery_is_shared_and_keeps_attempts_separate(monkeypatch):
    calls = []

    def run(args):
        calls.append(args)
        return json.dumps({"items": [
            {"metadata": {"name": name, "labels": {"cosmosforge-attempt": attempt,
                                                    "cosmosforge-role": role}},
             "status": {"phase": phase}}
            for name, attempt, role, phase in [
                ("pod-a", "a", "agent", "Running"), ("pod-b", "b", "verifier", "Running"),
                ("pending-a", "a", "verifier", "Pending"),
            ]
        ]})

    monkeypatch.setattr(live_logs, "run", run)
    inventory = live_logs.ContainerInventory()
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda attempt: inventory.pods(["kubectl"], attempt), ["a", "b", "c"]))
    assert results == [[(True, "pod-a")], [(False, "pod-b")], ()]
    assert len(calls) == 1


def test_verifier_tail_preserves_pytest_progress_and_file_age():
    body = "\nCFLOG /logs/verifier/test-stdout.txt 1234 575\ncollected 20 items\ntest_a ERROR [ 5%]\ntest_b "
    result = parse(body)
    assert result["stage"] == "Verifier"
    assert result["updated_at"] == 1234
    assert result["log_bytes"] == 575
    assert result["log_lines"][-2:] == ["test_a ERROR [ 5%]", "test_b "]


def test_raw_log_controls_credentials_and_urls_are_redacted():
    lines = clean(["TOKEN=private", "https://alice:secret@example.com/file",
                   "\x1b[31mERROR test_x\x1b[0m"])
    assert "private" not in repr(lines)
    assert "alice:secret" not in repr(lines)
    assert lines[-1] == "ERROR test_x"


def test_rejects_unexpected_source_and_empty_log():
    assert parse("\nCFLOG /etc/passwd 123 100\nsecret") is None
    assert parse("\nCFLOG /logs/verifier/test-stdout.txt 123 0\n") is None
