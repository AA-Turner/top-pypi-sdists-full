from rich.console import Console

from cosmosforge.client.panels import print_report


def test_rubric_panel_shows_fail_count_and_each_critic():
    console = Console(force_terminal=False, width=130, color_system=None)
    with console.capture() as capture:
        print_report({"task_id": "default/task", "passed": False, "checks": [{
            "name": "rubrics", "status": "failed", "criteria": [
                {"name": "clarity", "outcome": "fail", "explanation": "ambiguous units"},
                {"name": "verifiable", "outcome": "pass", "explanation": "deterministic"}]}]}, console)
    output = capture.get()
    assert "1 fail / 2 criteria" in output
    assert "clarity" in output and "FAIL" in output
    assert "verifiable" not in output
    assert "ambiguous units" in output
    assert "deterministic" not in output


def test_rubric_panel_can_show_full_explanations():
    console = Console(force_terminal=False, width=130, color_system=None)
    with console.capture() as capture:
        print_report({"task_id": "task", "checks": [{"name": "rubrics",
            "status": "passed", "criteria": [{"name": "verifiable", "outcome": "pass",
            "explanation": "deterministic verifier"}]}]}, console, details=True)
    assert "deterministic verifier" in capture.get()


def test_rubric_reason_keeps_literal_brackets():
    console = Console(force_terminal=False, width=130, color_system=None)
    with console.capture() as capture:
        print_report({"task_id": "task", "checks": [{"name": "rubrics",
            "status": "failed", "criteria": [{"name": "schema", "outcome": "fail",
            "explanation": "Missing [metadata] in task.toml"}]}]}, console)
    assert "[metadata]" in capture.get()


def test_rollout_panel_shows_metrics_and_trials():
    console = Console(force_terminal=False, width=100, color_system=None)
    with console.capture() as capture:
        print_report({"task_id": "task", "kind": "rollout", "harness": "codex",
                      "model": "deepseek-flash", "n": 1, "best_at_n": 1.0,
                      "mean_at_n": 1.0, "pass_at_n": 1,
                      "trials": [{"index": 1, "reward": 1.0, "trace": "/tmp/trace",
                                  "error": None, "agent_usage": {"input_tokens": 1534,
                                      "cached_input_tokens": 0, "cost_usd": 0.0025,
                                      "steps": 4}}]}, console)
    output = capture.get()
    assert "best@N" in output and "pass@N" in output
    assert "trace=yes  in=1,534 out=- cached=0 cost=$0.0025 steps=4" in output


def test_rubric_panel_shows_usage_by_attempt():
    console = Console(force_terminal=False, width=100, color_system=None)
    with console.capture() as capture:
        print_report({"task_id": "task", "checks": [{"name": "rubrics", "status": "passed",
            "attempts": [{"attempt": 1, "trials": [{"index": 1, "agent_usage": {"steps": 3}}]},
                         {"attempt": 2, "trials": [{"index": 1, "agent_usage": {"steps": 8}}]}]}]},
                     console)
    output = capture.get()
    assert "rubrics attempt #1 trial #1  in=- out=- cached=- cost=- steps=3" in output
    assert "rubrics attempt #2 trial #1  in=- out=- cached=- cost=- steps=8" in output


def test_rollout_panel_discloses_backend_fallback():
    console = Console(force_terminal=False, width=160, color_system=None)
    with console.capture() as capture:
        print_report({'task_id': 'task', 'kind': 'rollout', 'n': 1, 'trials': [],
                      'backend': 'docker', 'requested_backend': 'k8s',
                      'fallback_reason': 'agent memory_mb=16384 exceeds K8s limit 8192'}, console)
    assert 'Backend: docker (requested k8s;' in capture.get()
    assert 'memory_mb=16384' in capture.get()
