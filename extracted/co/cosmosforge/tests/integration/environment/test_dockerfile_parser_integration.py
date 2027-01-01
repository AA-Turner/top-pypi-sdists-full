"""Opt-in parser checks against Docker, without pulling images or running tasks."""
import os
import subprocess

import pytest

from cosmosforge.core.environment.mirror_task import _dockerfile_with_mirrors

pytestmark = pytest.mark.skipif(os.environ.get('COSMOSFORGE_DOCKER_TESTS') != '1',
                                reason='set COSMOSFORGE_DOCKER_TESTS=1 for Docker parser checks')

CASES = [
    'FROM python:3.12-slim AS base\nRUN python -c "\\\nfrom pathlib import Path; \\\nprint(Path())"\nFROM base AS final\n',
    'FROM alpine:3 AS base\nRUN <<\'PY\'\nFROM scratch AS phantom\nPY\nFROM base AS final\n',
    'FROM alpine:3 AS base\nCOPY <<EOF /data\nFROM scratch AS phantom\nEOF\nFROM base AS final\n',
    'FROM alpine:3 AS base\nRUN cat <<A <<-B\nFROM scratch AS phantom\nA\n\tFROM scratch AS phantom2\n\tB\nFROM base AS final\n',
    '# escape=`\nFROM python:3.12-slim AS base\nRUN python -c "`\nfrom pathlib import Path; print(Path())"\nFROM base AS final\n',
    'FROM \\\npython:3.12-slim AS base\nFROM base AS final\n',
    'FROM alpine:3 AS base\nRUN ["sh", "-c", "echo <<NOT_A_HEREDOC"]\nFROM base AS final\n',
    'FROM alpine:3 AS base\nRUN echo "<<NOT_A_HEREDOC"\nFROM base AS final\n',
]


@pytest.mark.parametrize('source', CASES)
def test_rewrite_preserves_docker_parse_and_build_targets(source, tmp_path):
    targets = []
    for name, text in [('original', source), ('mirrored', _dockerfile_with_mirrors(source))]:
        path = tmp_path / name
        path.write_text(text)
        run = subprocess.run(['docker', 'buildx', 'build', '--call=targets',
                              '-f', str(path), str(tmp_path)],
                             capture_output=True, text=True, timeout=30)
        assert run.returncode == 0, run.stderr
        targets.append(run.stdout)
    assert targets[0] == targets[1]


def test_same_size_epoch_files_are_not_reused_between_tasks(tmp_path):
    from cosmosforge.core.images import builder

    dockerfile = tmp_path / "Dockerfile"
    dockerfile.write_text("FROM scratch\nCOPY requirements.txt /requirements.txt\n")
    for i in range(5):
        root = tmp_path / str(i)
        context = root / "environment"
        context.mkdir(parents=True)
        req = context / "requirements.txt"
        expected = f"numpy==2.2.{i}\n"
        req.write_text(expected)
        os.utime(req, (0, 0))
        builder.run(["docker", "build", "-f", str(dockerfile), "--output",
                     f"type=local,dest={root / 'out'}", str(context)], root / "docker.log", timeout=120)
        assert (root / "out/requirements.txt").read_text() == expected
