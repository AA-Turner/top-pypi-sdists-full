"""Static reviews must use the release checker even with an older image."""

import asyncio
import shlex
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

from cosmosforge.core.k8s.review import static_checks


def test_static_checks_retry_transport_in_the_same_run(tmp_path, monkeypatch):
    from cosmosforge.core.k8s import review
    from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
    from cosmosforge.core.report import CheckResult

    attempts = []

    async def run(task, output, checks, cluster, image, attempt):
        attempts.append((output, attempt))
        if len(attempts) == 1:
            raise KubernetesTransportError("ACK static review task upload: timed out")
        return [CheckResult("format", "passed"), CheckResult("ngrams", "failed")]

    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    monkeypatch.setattr(review, "static_checks", run)
    monkeypatch.setattr(review.time, "sleep", lambda seconds: None)
    results = {}
    review._retry_static_checks(tmp_path, tmp_path, ["format", "ngrams"], {}, "image", results)

    assert attempts == [(tmp_path, tmp_path.name),
                        (tmp_path / "retries/static/attempt-2", tmp_path.name)]
    assert [attempt["status"] for attempt in results["format"].attempts] == ["error", "passed"]
    assert [attempt["status"] for attempt in results["ngrams"].attempts] == ["error", "failed"]
from cosmosforge.core.report import CheckResult


def test_static_review_uploads_and_imports_current_checker(tmp_path, monkeypatch):
    uploads = []
    commands = []

    class Environment:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

        async def stop(self):
            pass

        async def upload_dir(self, source, target):
            pass

        async def upload_file(self, source, target):
            uploads.append((Path(source).read_text(), target))

        async def exec(self, command, **kwargs):
            commands.append(command)
            return SimpleNamespace(return_code=0, stdout='[{"name":"ngrams","status":"passed","details":[]}]')

    monkeypatch.setattr('cosmosforge.core.k8s.environment.KubernetesEnvironment', Environment)
    monkeypatch.setenv('COSMOSFORGE_NGRAM_CORPUS', str(tmp_path))
    result = asyncio.run(static_checks(tmp_path, tmp_path, ['ngrams'], {}, 'old-image', 'attempt'))
    assert result[0].status == 'passed'
    assert uploads[0][1] == '/tmp/cosmosforge_overlap.py'
    assert 'def instruction_ngrams(' in uploads[0][0]
    assert 'from cosmosforge_overlap import _ngrams' in commands[0]
    assert 'from cosmosforge.core.checks import _format, _ngrams' not in commands[0]


def test_missing_test_script_preserves_ngram_result(tmp_path, monkeypatch, capsys):
    class Environment:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

        async def stop(self):
            pass

        async def upload_dir(self, source, target):
            pass

        async def upload_file(self, source, target):
            pass

        async def exec(self, command, **kwargs):
            _, _, script, *checks = shlex.split(command)
            monkeypatch.setattr(sys, 'argv', ['-c', *checks])
            monkeypatch.setattr(sys, 'path', sys.path.copy())
            exec(script, {})
            return SimpleNamespace(return_code=0, stdout=capsys.readouterr().out)

    def missing_tests(task):
        raise FileNotFoundError("Task directory /task declares [environment].os = 'linux' "
                                "but does not contain tests/test.sh.")

    overlap = ModuleType('cosmosforge_overlap')
    overlap._ngrams = lambda task: CheckResult('ngrams', 'passed')
    monkeypatch.setitem(sys.modules, overlap.__name__, overlap)
    monkeypatch.setattr('cosmosforge.core.checks._format', missing_tests)
    monkeypatch.setattr('cosmosforge.core.k8s.environment.KubernetesEnvironment', Environment)
    monkeypatch.setenv('COSMOSFORGE_NGRAM_CORPUS', str(tmp_path))
    results = asyncio.run(static_checks(tmp_path, tmp_path, ['format', 'ngrams'], {}, 'old-image', 'attempt'))
    assert [(result.name, result.status) for result in results] == [('format', 'failed'), ('ngrams', 'passed')]
