from cosmosforge.core.report import CheckResult, EvaluationReport, RunResult


def test_report_roundtrip():
    report = EvaluationReport(
        task_id="b1",
        task_name="hello",
        structure_ok=True,
        runs=[RunResult(agent="oracle", reward=1.0, passed=True)],
        checks=[CheckResult(name="oracle-nop", status="passed")],
        passed=True,
    )
    parsed = EvaluationReport.from_json(report.to_json())
    assert parsed == report
