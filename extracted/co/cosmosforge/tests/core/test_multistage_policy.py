import pytest
from cosmosforge.core import checks
from cosmosforge.core.report import CheckResult
from cosmosforge.core.structure import MULTI_STAGE_ERROR


@pytest.fixture
def task(tmp_path):
    (tmp_path / 'task.toml').write_text('[environment]\ndocker_image="test"\n[[steps]]\nname="first"\n')
    return tmp_path


def test_format_and_oracle_fail_without_execution(task, monkeypatch):
    monkeypatch.setattr(checks, 'run_oracle_nop', lambda *a, **k: pytest.fail('executed'))
    assert checks._format(task).details == [MULTI_STAGE_ERROR]
    result, runs = checks._oracle_nop(task, task / 'output')
    assert result.status == 'failed' and result.details == [MULTI_STAGE_ERROR]
    assert runs == []


def test_rubrics_still_runs_after_failed_checks(task, monkeypatch):
    called = []
    monkeypatch.setattr(checks, '_rubrics', lambda *a, **k:
                        called.append(True) or CheckResult('rubrics', 'passed'))
    results, runs = checks.evaluate(task, task / 'output', ['format', 'oracle-nop', 'rubrics'])
    assert [(r.name, r.status) for r in results] == [
        ('format', 'failed'), ('oracle-nop', 'failed'), ('rubrics', 'passed')]
    assert called == [True] and runs == []
    assert all(len(r.attempts) == 1 for r in results)


@pytest.mark.parametrize('backend', ['docker', 'k8s'])
def test_rollout_rejects_before_model_or_environment(task, backend):
    if backend == 'docker':
        from cosmosforge.core.rollout import run_rollout
        call = lambda: run_rollout('task', task, task / 'output', 4)
    else:
        from cosmosforge.core.k8s.jobs import rollout
        call = lambda: rollout('owner', 'task', task, task / 'output', 4, 'claude-code', 'kimi-k3.1-pro')
    with pytest.raises(ValueError, match='Format error: multi-stage'):
        call()


def test_k8s_review_rejects_locally_but_keeps_rubrics(task, monkeypatch):
    from cosmosforge.core.k8s import review, jobs
    called = []
    monkeypatch.setattr(review, 'task_images', lambda *a, **k: pytest.fail('built images'))
    monkeypatch.setattr(jobs, 'rubrics', lambda *a, **k:
                        called.append(True) or CheckResult('rubrics', 'passed'))
    out = task / 'output'
    out.mkdir()
    result = review._evaluate('owner', 'task', task, out, ['format','oracle-nop','rubrics'], {}, {}, 'codex', 'deepseek-flash')
    assert [c.status for c in result.checks] == ['failed','failed','passed']
    assert not result.structure_ok and called == [True]
