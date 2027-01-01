from pathlib import Path
from types import SimpleNamespace

import pytest

from cosmosforge.core import checks
from cosmosforge.core.evaluation import evaluate_task
from cosmosforge.core.report import CheckResult


@pytest.mark.parametrize("values,expected", [
    (None, ["oracle-nop"]),
    (["format,ngrams"], ["format", "ngrams"]),
    (["format", "ngrams,rubrics", "format"], ["format", "ngrams", "rubrics"]),
])
def test_parse_checks(values, expected):
    assert checks.parse_checks(values) == expected


@pytest.mark.parametrize("values", [[""], ["format,"], ["unknown"]])
def test_invalid_checks(values):
    with pytest.raises(ValueError):
        checks.parse_checks(values)


def test_ngrams_uses_reference_instructions(tmp_path: Path, monkeypatch):
    corpus = tmp_path / "reference" / "tasks" / "science" / "example"
    corpus.mkdir(parents=True)
    sentence = "one two three four five six seven eight nine ten eleven twelve thirteen"
    (corpus / "instruction.md").write_text(sentence)
    task = tmp_path / "candidate"
    task.mkdir()
    (task / "instruction.md").write_text(f"Please do this: {sentence} now.")
    monkeypatch.setenv("COSMOSFORGE_NGRAM_CORPUS", str(tmp_path / "reference" / "tasks"))
    result = checks._ngrams(task)
    assert result.status == "failed"
    assert result.details == ["science/example/instruction.md"]
    (task / "instruction.md").write_text("a completely unrelated instruction")
    assert checks._ngrams(task).status == "passed"


def test_ngrams_missing_corpus_is_error(tmp_path: Path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "instruction.md").write_text("some text")
    monkeypatch.setenv("COSMOSFORGE_NGRAM_CORPUS", str(tmp_path / "missing"))
    assert checks._ngrams(task).status == "error"


def test_evaluation_runs_only_selected_checks(tmp_path: Path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text("")
    called = []

    def fake_evaluate(task_dir, jobs_dir, selected, mirrors=True, model="deepseek-flash", harness="codex"):
        called.extend(selected)
        return [CheckResult(name, "passed") for name in selected], []

    monkeypatch.setattr("cosmosforge.core.evaluation.evaluate", fake_evaluate)
    report = evaluate_task("task", task, tmp_path / "jobs", ["format,ngrams"])
    assert called == ["format", "ngrams"]
    assert report.passed
    assert [check.name for check in report.checks] == called


def test_rubrics_uses_harbor_results(tmp_path: Path, monkeypatch):
    (tmp_path / "task.toml").write_text("")
    seen = {}
    async def fake_run_checks(**kwargs):
        seen.update(kwargs)
        criterion = SimpleNamespace(outcome=SimpleNamespace(value="fail"),
                                    explanation="unclear requirement")
        result = SimpleNamespace(error=None, checks={"clarity": criterion})
        raw = {"results": [{"checks": {"clarity": {"outcome": "fail",
                                                 "explanation": "unclear requirement"}},
                            "error": None}]}
        return SimpleNamespace(results=[result], model_dump=lambda **kwargs: raw), tmp_path / "harbor-job"

    monkeypatch.setattr("cosmosforge.core.images.review.run_checks", fake_run_checks)
    result = checks._rubrics(tmp_path, tmp_path / "jobs")
    assert result.status == "failed"
    assert "clarity: fail" in result.details[0]
    assert result.harbor_report["results"][0]["checks"]["clarity"]["outcome"] == "fail"
    assert result.artifacts == str(tmp_path / "harbor-job")
    assert "PIP_INDEX_URL" in seen["environment_kwargs"]["persistent_env"]


def test_rubric_mirrors_can_be_disabled(tmp_path: Path, monkeypatch):
    (tmp_path / "task.toml").write_text("")
    seen = {}
    async def fake_run_checks(**kwargs):
        seen.update(kwargs)
        result = SimpleNamespace(error=None, checks={})
        return SimpleNamespace(results=[result], model_dump=lambda **kwargs: {"results": []}), tmp_path / "job"
    monkeypatch.setattr("cosmosforge.core.images.review.run_checks", fake_run_checks)
    checks._rubrics(tmp_path, tmp_path / "jobs", mirrors=False)
    assert "PIP_INDEX_URL" not in seen["environment_kwargs"].get("persistent_env", {})
    assert "HTTPS_PROXY" not in seen["environment_kwargs"].get("persistent_env", {})


def test_rubric_error_preserves_harbor_report_and_artifacts(tmp_path: Path, monkeypatch):
    (tmp_path / "task.toml").write_text("")
    async def fake_run_checks(**kwargs):
        return SimpleNamespace(results=[SimpleNamespace(error="verifier failed")],
                               model_dump=lambda **kwargs: {"results": [{"error": "verifier failed"}]}), tmp_path / "job"
    monkeypatch.setattr("cosmosforge.core.images.review.run_checks", fake_run_checks)
    result = checks._rubrics(tmp_path, tmp_path / "jobs")
    assert result.status == "error"
    assert result.artifacts == str(tmp_path / "job")
    assert result.harbor_report["results"][0]["error"] == "verifier failed"


def test_rubrics_keep_usage_from_unsuccessful_attempts(tmp_path, monkeypatch):
    async def fake_run_checks(**kwargs):
        retry = "retries" in kwargs["jobs_dir"].parts
        job = kwargs["jobs_dir"] / "harbor-job"
        trial = job / "trial"
        trial.mkdir(parents=True)
        (trial / "result.json").write_text('{"agent_result":{"n_output_tokens":45}}' if retry
                                           else '{"agent_result":{"n_output_tokens":17}}')
        result = SimpleNamespace(error=None if retry else "verifier failed",
                                 checks={"criterion": SimpleNamespace(
                                     outcome=SimpleNamespace(value="pass"), explanation="ok")})
        return SimpleNamespace(results=[result], model_dump=lambda **kwargs: {}), job

    monkeypatch.setattr("cosmosforge.core.images.review.run_checks", fake_run_checks)
    monkeypatch.setattr(checks.time, "sleep", lambda _: None)
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "1")
    (tmp_path / "task.toml").write_text("")
    (result,), _ = checks.evaluate(tmp_path, tmp_path / "jobs", ["rubrics"])
    assert result.status == "passed"
    assert [(attempt["status"], attempt["trials"][0]["agent_usage"]["output_tokens"])
            for attempt in result.attempts] == [("error", 17), ("passed", 45)]


def test_cuda_rejection_is_not_retried(tmp_path, monkeypatch):
    from cosmosforge.core.images.policy.gpu import MESSAGE
    calls = []
    def reject(*args, **kwargs):
        calls.append(1)
        return CheckResult('oracle-nop', 'error', [MESSAGE]), []
    monkeypatch.setattr(checks, '_oracle_nop', reject)
    results, _ = checks.evaluate(tmp_path, tmp_path / 'jobs', ['oracle-nop'])
    assert len(calls) == 1
    assert results[0].details == [MESSAGE]
    assert len(results[0].attempts) == 1


@pytest.mark.parametrize("backend", ["docker", "k8s"])
@pytest.mark.parametrize("stage", ["rubrics", "tbs-analyze", "trace-audit"])
def test_harbor_review_wrapper(tmp_path, monkeypatch, backend, stage):
    import asyncio
    import toml
    from harbor.job import Job
    from cosmosforge.core.images.review import run_checks
    from cosmosforge.core.k8s import jobs
    from cosmosforge.core.internal_analysis import harbor

    task = tmp_path / "original"
    task.mkdir()
    (task / "instruction.md").write_text("Compute.")
    (task / "task.toml").write_text('schema_version = "1.4"\n[environment]\ncpus=3\nmemory_mb=8192\n')
    output = tmp_path / "jobs"
    output.mkdir()
    tbs, audit = stage != "rubrics", stage == "trace-audit"

    async def create(config):
        wrapper = Path(config.tasks[0].path)
        definition = toml.load(wrapper / "task.toml")
        assert definition["agent"]["timeout_sec"] == (10800 if audit else 7200)
        assert config.agents[0].import_path == "cosmosforge.core.agents.codex:StdinCodex"
        assert (wrapper / "environment/evidence/manifest.json").exists() == tbs
        if tbs or backend == "k8s":
            assert config.job_name == "cosmosforge-rubrics"
        if backend == "k8s":
            assert config.environment.kwargs["lifetime_sec"] > definition["agent"]["timeout_sec"]
            assert definition["environment"]["memory_mb"] >= 8192
            assert definition["verifier"]["environment"]["network_mode"] == "no-network"
        else:
            assert config.environment.import_path.endswith(":DownloadEnvironment")

        async def run():
            return SimpleNamespace(trial_results=[])
        return SimpleNamespace(run=run, job_dir=output)

    monkeypatch.setattr(Job, "create", create)
    monkeypatch.setattr(harbor, "extract", lambda *args: args[-1])
    if backend == "k8s":
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test")
        config = {"rubric_images": {"agent": "a", "verifier": "v", "guarded": ["v"]},
                  "model_bridge": {"image": "bridge"}}
        result = jobs.rubrics(task, output, config, {}, "attempt", "codex", "deepseek-flash", analysis=stage if tbs else None)
    else:
        result, _ = asyncio.run(run_checks(path=task, jobs_dir=output, agent="codex", model="deepseek-flash",
                                           analysis=stage if tbs else None))
    if tbs:
        assert result == stage
        assert f"name: {stage}" in (output / "skill/SKILL.md").read_text()
        assert (output / "skill/scripts/validate.py").is_file()
        assert "/app/skill/SKILL.md" in (output / "instruction.md").read_text()
    else:
        assert (output / "check_report.json").exists()
