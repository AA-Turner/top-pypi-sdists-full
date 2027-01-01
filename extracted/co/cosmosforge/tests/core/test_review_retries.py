import json

import pytest

from cosmosforge.core import checks
from cosmosforge.core.report import CheckResult, RunResult, EvaluationReport


@pytest.fixture(autouse=True)
def retry_defaults(monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_REVIEW_RETRIES', '2')
    monkeypatch.setattr(checks.time, 'sleep', lambda seconds: None)


@pytest.mark.parametrize('name', checks.CHECK_NAMES)
def test_each_check_retries_errors_and_exceptions(name, tmp_path, monkeypatch):
    calls = []
    def run(*args, **kwargs):
        if name in checks.MODEL_CHECKS:
            assert kwargs['name'] == name
        calls.append(args)
        if len(calls) == 1:
            raise RuntimeError('temporary execution failure')
        result = CheckResult(name, 'error' if len(calls) == 2 else 'passed')
        return (result, []) if name == 'oracle-nop' else result
    entry = '_rubrics' if name in checks.MODEL_CHECKS else '_' + name.replace('-', '_')
    monkeypatch.setattr(checks, entry, run)
    result, _ = checks.evaluate(tmp_path, tmp_path / 'jobs', [name], mirrors=False)
    assert len(calls) == 3
    assert result[0].status == 'passed'
    assert [a['status'] for a in result[0].attempts] == ['error', 'error', 'passed']
    paths = [a['report'] for a in result[0].attempts]
    assert len(set(paths)) == 3
    first = json.loads(__import__('pathlib').Path(paths[0]).read_text())
    assert 'RuntimeError' in first['check']['details'][0]
    assert len(json.loads((tmp_path / 'jobs' / f'{name}-attempts.json').read_text())) == 3
    if name in (*checks.MODEL_CHECKS, 'oracle-nop'):
        assert len({args[1] for args in calls}) == 3
    report = EvaluationReport('t', 't', True, checks=result)
    assert EvaluationReport.from_json(report.to_json()).checks[0].attempts == result[0].attempts


@pytest.mark.parametrize('status,expected', [('failed', 1), ('passed', 1), ('error', 3)])
def test_stops_on_verdict_or_exhaustion(status, expected, tmp_path, monkeypatch):
    calls = []
    def run(*args):
        calls.append(1)
        return CheckResult('ngrams', status)
    monkeypatch.setattr(checks, '_ngrams', run)
    results, _ = checks.evaluate(tmp_path, tmp_path / 'jobs', ['ngrams'])
    assert len(calls) == expected
    assert results[0].status == status


def test_only_failed_check_retries_with_backoff(tmp_path, monkeypatch):
    calls, delays = [], []
    monkeypatch.setattr(checks.time, 'sleep', delays.append)
    def format_check(*args):
        calls.append('format')
        return CheckResult('format', 'passed')
    def ngrams(*args):
        calls.append('ngrams')
        return CheckResult('ngrams', 'error')
    monkeypatch.setattr(checks, '_format', format_check)
    monkeypatch.setattr(checks, '_ngrams', ngrams)
    checks.evaluate(tmp_path, tmp_path / 'jobs', ['format', 'ngrams'])
    assert calls == ['format', 'ngrams', 'ngrams', 'ngrams']
    assert delays == [5, 10]


def test_review_does_not_retry_harbor_dependency_error(tmp_path, monkeypatch):
    def run(*args, **kwargs):
        return [RunResult("oracle", None, False, "BuildDependencyError: Missing Python module 'requests'.")], None

    monkeypatch.setattr(checks, "run_oracle_nop", run)
    results, _ = checks.evaluate(tmp_path, tmp_path / "jobs", ["oracle-nop"])
    assert results[0].status == "error"
    assert len(results[0].attempts) == 1
    assert "'requests'" in " ".join(results[0].details)


def test_retry_disabled_and_cancellation_not_swallowed(tmp_path, monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_REVIEW_RETRIES', '0')
    monkeypatch.setattr(checks, '_format', lambda *a: CheckResult('format', 'error'))
    result, _ = checks.evaluate(tmp_path, tmp_path / 'jobs', ['format'])
    assert len(result[0].attempts) == 1
    def cancelled(*a):
        raise KeyboardInterrupt()
    monkeypatch.setattr(checks, '_format', cancelled)
    with pytest.raises(KeyboardInterrupt):
        checks.evaluate(tmp_path, tmp_path / 'jobs2', ['format'])


@pytest.mark.parametrize('error,reward,status', [(None, 0.5, 'failed'), ('agent crashed', 0, 'error'), (None, None, 'error'), (None, 1, 'passed')])
def test_oracle_verdict_vs_execution_error(error, reward, status, tmp_path, monkeypatch):
    monkeypatch.setattr(checks, 'run_oracle_nop', lambda *a, **kw: ([
        RunResult('oracle', reward, False, error), RunResult('nop', 0, False)], None))
    result, _ = checks._oracle_nop(tmp_path, tmp_path)
    assert result.status == status
