import pytest
import shlex

from cosmosforge import config
from cosmosforge.server.views.download_activity import downloading_tasks, _preparing


@pytest.mark.parametrize('command,expected', [
    (['docker', 'compose', '-f', '/task/compose.yaml', 'build'], True),
    (['docker', 'buildx', 'build', '/task/environment'], True),
    (['docker', 'pull', 'ubuntu:24.04'], True),
    (['docker-compose', '-p', 'trial', 'exec', '-T', '-e', 'TOKEN=secret',
      'main', 'bash', '-c', 'apt-get update && apt-get install -y curl'], True),
    (['docker', 'exec', 'main', 'sh', '-c', 'pip install numpy'], True),
    (['docker', 'exec', 'main', 'bash', '-c', 'curl -fsSL https://example.org'], True),
    (['docker', 'compose', '-f', '/task/compose.yaml', 'down'], False),
    (['docker', 'exec', '-e', 'PROMPT=curl https://example.org', 'main',
      'codex', 'exec', 'build'], False),
    (['docker', 'inspect', 'build'], False),
    (['harbor', 'run', 'build'], False),
])
def test_recognizes_preparation_commands(command, expected):
    assert _preparing(command) is expected


@pytest.mark.parametrize('shell', [False, True])
@pytest.mark.parametrize('agent', ['codex', 'claude'])
def test_agent_prompts_are_not_download_commands(shell, agent):
    prompt = 'Review this task.\nRUN pip install numpy && curl https://example.org\napt-get update'
    command = [agent, 'exec', prompt]
    if shell:
        command = ['bash', '-lc', shlex.join(command) + ' 2>&1 </dev/null | tee /logs/agent.txt']
    assert not _preparing(['docker', 'exec', 'main', *command])


@pytest.mark.parametrize('script,expected', [
    ('echo "pip install numpy && curl https://example.org"', False),
    ('python -c "print(\'pip install numpy\')"', False),
    ('# pip install numpy\necho ready', False),
    ('cat <<EOF\npip install numpy\nEOF', False),
    ('echo "unterminated', False),
    ('cd /app && python -m pip install numpy', True),
    ('PIP_INDEX_URL=https://example.org pip install numpy', True),
    ('echo ready\nuv pip install numpy', True),
    ('bash -c "apt-get update && apt-get install -y curl"', True),
])
def test_shell_command_positions(script, expected):
    assert _preparing(['docker', 'exec', 'main', 'bash', '-c', script]) is expected


def _process(proc, pid, arguments, parent=1):
    directory = proc / str(pid)
    directory.mkdir(parents=True)
    (directory / 'cmdline').write_bytes('\0'.join(arguments).encode() + b'\0')
    (directory / 'stat').write_text(f'{pid} (docker process) S {parent} 0 0')
    return directory


def test_attempt_scoped_live_activity_and_parent_owned_pulls(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path / 'runs')
    root = tmp_path / 'runs/run/harbor/batch__a/current'
    proc = tmp_path / 'proc'
    _process(proc, 100, ['harbor', 'run', '-c', str(root / 'job-config.yaml')])
    pull = _process(proc, 101, ['docker', 'pull', 'ubuntu:24.04'], parent=100)
    _process(proc, 102, ['docker', 'build', str(root.parent / 'old/environment')])
    _process(proc, 103, ['docker', 'build', str(root.parent / 'current-other/environment')])
    tasks = [{'task_id': 'batch/a', 'attempt_id': 'current'}]
    assert downloading_tasks('run', tasks, proc) == {'batch/a'}
    (pull / 'cmdline').write_bytes(b'docker\0inspect\0ubuntu:24.04\0')
    assert downloading_tasks('run', tasks, proc) == set()
    assert downloading_tasks('run', tasks, tmp_path / 'missing') == set()


def test_builds_count_once_per_task_and_support_legacy_roots(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path / 'runs')
    root = tmp_path / 'runs/run/harbor/batch__a'
    proc = tmp_path / 'proc'
    for pid in (100, 101):
        _process(proc, pid, ['docker', 'buildx', 'build', str(root / 'environment')])
    assert downloading_tasks('run', [{'task_id': 'batch/a'}], proc) == {'batch/a'}


def test_active_agent_is_not_counted_but_real_install_is(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path / 'runs')
    root = tmp_path / 'runs/run/harbor/batch__a/current'
    proc = tmp_path / 'proc'
    prefix = ['docker', 'compose', '-f', str(root / 'compose.yaml'), 'exec', '-T', 'main']
    _process(proc, 100, [*prefix, 'bash', '-c',
                        "codex exec 'Check pip install numpy and curl https://example.org' | tee /logs/agent.txt"])
    tasks = [{'task_id': 'batch/a', 'attempt_id': 'current'}]
    assert downloading_tasks('run', tasks, proc) == set()
    _process(proc, 101, [*prefix, 'bash', '-c', 'python -m pip install numpy'])
    assert downloading_tasks('run', tasks, proc) == {'batch/a'}
