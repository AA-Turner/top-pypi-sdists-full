import json
import re
import subprocess
import sys

import pytest

from cosmosforge.core.images import builder
from cosmosforge.core.images.policy import gpu


@pytest.mark.parametrize('line', [
    '#6 2.0 Collecting nvidia-cublas-cu12>=12.1 (from torch)',
    '#5 1.4 Downloading nvidia_cudnn_cu13-9.2.whl (519 MB)',
    'Using cached cuda_toolkit-13.2.whl',
    'Unpacking libcudnn9-cuda-12 (9.1) ...',
    'Setting up cuda-cudart-12-1 (12.1) ...',
    'Downloading torch-2.7.0+cu128-cp311.whl',
    'Installing collected packages: numpy, nvidia-cufft-cu12, torch',
    '+ nvidia-cublas-cu12==12.4.0',
    'cuda-cudart         12.4.1 | h99ab3_0 120 MB nvidia',
    'Unpacking nvidia-driver-535 (535.0) ...',
])
def test_cuda_installation_is_detected(line):
    assert gpu.dependency(line)


@pytest.mark.parametrize('line', [
    '#6 [2/8] RUN pip install torch --index-url https://download.pytorch.org/whl/cpu',
    'Collecting torch==2.7.0+cpu', 'Downloading torchvision-0.22.0+cpu-cp311.whl',
    'Collecting nvidia-ml-py', 'CUDA is unavailable; using CPU', 'Downloading numpy-2.1.whl',
    '#6 [2/8] RUN echo "Collecting cuda-toolkit"',
])
def test_cpu_packages_and_command_mentions_are_allowed(line):
    assert gpu.dependency(line) is None


def test_live_install_is_stopped_and_its_step_is_cleaned(tmp_path, monkeypatch):
    cleaned = []
    monkeypatch.setattr(gpu, '_discard', lambda args, command, log, env: cleaned.append(command))
    marker = tmp_path / 'should-not-install'
    program = (
        'import time; from pathlib import Path; '
        'print("#6 [2/3] RUN pip install torch", flush=True); '
        'print("#6 0.1 Collecting nvidia-cublas-cu12", flush=True); '
        f'time.sleep(10); Path({str(marker)!r}).touch()'
    )
    log = tmp_path / 'build.log'
    with log.open('a+b') as stream, pytest.raises(gpu.UnsupportedGPUError, match=gpu.MESSAGE):
        gpu.monitored_run([sys.executable, '-c', program], log, stream, env=None, timeout=3)
    assert cleaned == ['pip install torch']
    assert not marker.exists()
    assert gpu.MESSAGE in log.read_text()


def test_short_finished_build_still_checks_last_unterminated_line(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, '_discard', lambda *args: None)
    log = tmp_path / 'build.log'
    with log.open('a+b') as stream, pytest.raises(gpu.UnsupportedGPUError):
        gpu.monitored_run([sys.executable, '-c', 'print("Collecting cuda-toolkit", end="", flush=True)'],
                          log, stream, env=None, timeout=3)


def test_cleanup_is_limited_to_the_failed_command_and_builder(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(gpu.subprocess, 'run', lambda args, **kw: (
        calls.append(args) or subprocess.CompletedProcess(args, 0)))
    gpu._discard(['docker', 'buildx', 'build', '--builder', 'cf-overseas'],
                 'pip install torch>=2.0', tmp_path / 'build.log', None)
    assert calls[0][:-1] == ['docker', 'buildx', 'prune', '--builder', 'cf-overseas', '--force', '--filter']
    pattern = json.loads(calls[0][-1].removeprefix('description~='))
    assert re.search(pattern, 'mount / from exec /bin/sh -c pip install torch>=2.0')
    assert not re.search(pattern, 'mount / from exec /bin/sh -c pip install numpy')


def test_rejection_skips_all_build_fallbacks(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, 'cached', lambda image: False)
    calls = []
    def reject(args, log, **kwargs):
        calls.append(log.name)
        raise gpu.UnsupportedGPUError(gpu.MESSAGE)
    monkeypatch.setattr(builder, 'run', reject)
    with pytest.raises(gpu.UnsupportedGPUError):
        builder.build(tmp_path, tmp_path, 'test:v1', tmp_path)
    assert calls == ['build-mirrors.log']


def test_k8s_review_rejection_is_not_retried(tmp_path):
    from cosmosforge.core.k8s.review import _retry_check
    calls = []
    def reject(output):
        calls.append(output)
        raise gpu.UnsupportedGPUError(gpu.MESSAGE)
    result, runs = _retry_check(tmp_path, 'oracle-nop', {}, reject)
    assert len(calls) == 1
    assert result.status == 'error' and gpu.MESSAGE in result.details[0]
    assert len(result.attempts) == 1 and runs == []


@pytest.mark.parametrize("line,finish", [("#7 exporting to image", True),
                                         ("#7 0.3 exporting to image", False)])
def test_export_uses_reserved_time_only_after_buildkit_finishes_steps(tmp_path, line, finish):
    log = tmp_path / "build.log"
    program = f"import time; print({line!r}, flush=True); time.sleep(0.8)"
    with log.open("ab") as stream:
        def run():
            return gpu.monitored_run([sys.executable, "-c", program], log, stream,
                                     env=None, timeout=0.5, export_deadline=gpu.monotonic() + 3)
        if finish:
            assert run().returncode == 0
        else:
            with pytest.raises(subprocess.TimeoutExpired):
                run()
