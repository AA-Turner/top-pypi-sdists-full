import json

import pytest

from cosmosforge.core.k8s import review,jobs
from cosmosforge.core.report import CheckResult, RunResult


@pytest.mark.parametrize("checks", [
    ["trace-audit"],
    ["rubrics", "trace-audit"],
    ["tbs-analyze", "trace-audit"],
])
def test_trace_audit_has_its_own_request_label(tmp_path, monkeypatch, checks):
    from cosmosforge.core.internal_analysis import harbor

    monkeypatch.setattr(harbor, "skipped", lambda: None)
    output = tmp_path / "00000000-0000-4000-8000-000000000000"
    config = {"kubeconfig": str(tmp_path / "config"), "namespace": "test",
              "review_request_canary_percent": 100}
    monkeypatch.setattr(review, "review_settings", lambda: config)
    seen = {}

    def rubrics(task, output, config, cluster, *args, analysis=None):
        stage = analysis or "rubrics"
        seen[stage] = cluster.get("review_request_canary")
        return CheckResult(stage, "passed")

    monkeypatch.setattr(jobs, "rubrics", rubrics)
    review.evaluate("alice", "task", tmp_path, output, checks)
    assert seen["trace-audit"] == {"kind": "trace-audit", "selected": True}
    cohort = json.loads((output / "k8s-attempt.json").read_text()).get("review_request_canary")
    if len(checks) == 1:
        assert cohort == seen["trace-audit"]
    else:
        assert seen[checks[0]] == cohort
        assert cohort == {"kind": "tbs-analyze" if checks[0] == "tbs-analyze" else "review", "selected": True}


def test_retry_only_execution_errors_preserves_attempts(tmp_path,monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_REVIEW_RETRIES','2')
    monkeypatch.setattr(review.time,'sleep',lambda _:None)
    seen=[]
    def rubric(task,output,*args):
        seen.append(output)
        return CheckResult('rubrics','error' if len(seen)==1 else 'failed',['missing result' if len(seen)==1 else 'quality failure'])
    monkeypatch.setattr(jobs,'rubrics',rubric)
    report=review._evaluate('alice','task',tmp_path,tmp_path/'out',['rubrics'],{}, {},'codex','deepseek-flash')
    assert len(seen)==2 and seen[0]!=seen[1]
    assert [x['status'] for x in report.checks[0].attempts]==['error','failed']
    assert report.checks[0].status=='failed'


def test_execution_error_does_not_conflate_failed_criteria():
    from cosmosforge.core.report import execution_error
    assert execution_error({'checks':[{'name':'rubrics','status':'failed','details':['bad task']}]}) is None
    assert execution_error({'checks':[{'name':'rubrics','status':'error','details':['missing result']}]})=='rubrics: missing result'
    assert execution_error({'checks':[{'name':'oracle-nop','status':'failed'}]}) is None


def test_oracle_retries_transport_error_and_keeps_both_reward_reports(tmp_path, monkeypatch):
    import json

    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    monkeypatch.setattr(review.time, "sleep", lambda _: None)
    builds = []

    def task_images(config, owner, task_id, task, output):
        (output / "build").mkdir()
        builds.append(output)
        return {"agent": "prebuilt"}

    monkeypatch.setattr(review, "task_images", task_images)
    seen = []

    def oracle(task, output, *args):
        seen.append(output)
        if len(seen) == 1:
            return (CheckResult("oracle-nop", "error"),
                    [RunResult("nop", 0.0, False, "Pod lookup timed out")])
        return (CheckResult("oracle-nop", "passed"),
                [RunResult("oracle", 1.0, True), RunResult("nop", 0.0, True)])

    monkeypatch.setattr(review, "oracle", oracle)
    report = review._evaluate("alice", "task", tmp_path, tmp_path / "out",
                              ["oracle-nop"], {}, {}, "codex", "deepseek-flash")
    assert report.passed
    assert builds == [tmp_path / "out"]
    assert [run.reward for run in report.runs] == [1.0, 0.0]
    assert [item["status"] for item in report.checks[0].attempts] == ["error", "passed"]
    first = json.loads((seen[0] / "oracle-nop-attempt.json").read_text())
    assert first["runs"][0]["error"] == "Pod lookup timed out"
