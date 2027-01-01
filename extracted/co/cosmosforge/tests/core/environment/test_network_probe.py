import subprocess

import pytest

from cosmosforge.core.environment.network_probe import prepare_docker_network_probe


def test_public_task_does_not_probe_docker(tmp_path, monkeypatch):
    (tmp_path / "task.toml").write_text('[environment]\nnetwork_mode = "public"\n')
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: 1 / 0)
    prepare_docker_network_probe(tmp_path)


def test_static_separate_verifier_does_not_probe_docker(tmp_path, monkeypatch):
    (tmp_path / 'task.toml').write_text(
        '[environment]\nnetwork_mode = "public"\n'
        '[verifier]\nenvironment_mode = "separate"\n'
        '[verifier.environment]\nnetwork_mode = "no-network"\n')
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: 1 / 0)
    prepare_docker_network_probe(tmp_path)


@pytest.mark.parametrize("step_override", ["", '[steps.agent]\nnetwork_mode = "public"\n'])
def test_offline_oracle_nop_checks_effective_step_policy(tmp_path, monkeypatch, step_override):
    (tmp_path / "task.toml").write_text(
        '[environment]\nnetwork_mode = "no-network"\n'
        '[verifier]\nenvironment_mode = "separate"\n'
        '[verifier.environment]\nnetwork_mode = "no-network"\n'
        '[[steps]]\nname = "stage-a"\n' + step_override
    )
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kwargs:
                        calls.append(cmd) or subprocess.CompletedProcess(cmd, 0))
    prepare_docker_network_probe(tmp_path, oracle_nop=True)
    assert bool(calls) == bool(step_override)


def test_restricted_task_prepares_probe_image(tmp_path, monkeypatch):
    from harbor.environments.docker.docker import DockerEnvironment

    (tmp_path / "task.toml").write_text(
        '[environment]\nnetwork_mode = "public"\n'
        '[verifier.environment]\nnetwork_mode = "no-network"\n'
    )
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 1 if cmd[1:3] == ["image", "inspect"] else 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    from cosmosforge.core.images.docker import DownloadEnvironment
    monkeypatch.setattr(DownloadEnvironment, "_egress_control_kernel_support",
                        lambda: True)
    prepare_docker_network_probe(tmp_path)
    image = DockerEnvironment._EGRESS_CONTROL_KERNEL_PROBE_IMAGE
    assert calls[:2] == [["docker", "image", "inspect", image], ["docker", "pull", image]]
    assert calls[2][1:3] == ["image", "inspect"]
    assert calls[2][3].startswith("docker.1ms.run/gogost/gost:")
    assert calls[3] == ["docker", "pull", calls[2][3]]


def test_persistent_probe_failure_remains_rejected(tmp_path, monkeypatch):
    from cosmosforge.core.environment import network_probe
    from cosmosforge.core.images.docker import DownloadEnvironment
    (tmp_path / 'task.toml').write_text('[environment]\nnetwork_mode="no-network"\n')
    monkeypatch.setattr(DownloadEnvironment, '_egress_control_kernel_support', lambda: False)
    monkeypatch.setattr(network_probe, '_ensure_image', lambda image: None)
    with pytest.raises(RuntimeError, match='network-policy support'):
        prepare_docker_network_probe(tmp_path)


@pytest.mark.parametrize('failure', ['timeout', 'exit'])
def test_probe_is_offline_retries_and_cleans_up(monkeypatch, failure):
    from cosmosforge.core.images import docker
    calls = []
    attempts = []
    def run(command, **kwargs):
        calls.append(command)
        if 'run' in command:
            assert command[command.index('--network') + 1] == 'none'
            attempts.append(command[command.index('--name') + 1])
            if len(attempts) == 1:
                if failure == 'timeout':
                    raise subprocess.TimeoutExpired(command, 30)
                return subprocess.CompletedProcess(command, 1)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(docker.subprocess, 'run', run)
    monkeypatch.setattr(docker.time, 'sleep', lambda _: None)
    assert docker.DownloadEnvironment._egress_control_kernel_support()
    assert len(attempts) == 2
    assert len(set(attempts)) == 2
    assert [cmd[-1] for cmd in calls if 'rm' in cmd] == attempts


def test_probe_never_accepts_persistent_failure(monkeypatch):
    from cosmosforge.core.images import docker
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1)
    monkeypatch.setattr(docker.subprocess, 'run', run)
    monkeypatch.setattr(docker.time, 'sleep', lambda _: None)
    with pytest.raises(RuntimeError, match="capability probe unavailable"):
        docker.DownloadEnvironment._egress_control_kernel_support()
    assert sum('run' in command for command in calls) == 3
    assert sum('rm' in command for command in calls) == 3
