import asyncio
import sys
from types import SimpleNamespace

import pytest
from harbor.environments.docker.docker import DockerEnvironment

from cosmosforge.core.images.policy import compose, gpu


@pytest.mark.parametrize('output,blocked', [
    ('#3 [main 2/3] RUN pip install torch\n#3 1.0 Collecting nvidia-cublas-cu12\n', True),
    ('#3 [main 2/3] RUN pip install numpy\n#3 1.0 Collecting numpy\n', False),
])
def test_compose_uses_harbor_stream_cancellation_before_cleanup(tmp_path, monkeypatch, output, blocked):
    processes = []
    cleaned = []
    environment = SimpleNamespace(
        trial_paths=SimpleNamespace(trial_dir=tmp_path),
        _compose_env_vars=lambda **kwargs: {},
    )
    def discard(args, command, log, env):
        assert processes[0].returncode is not None
        cleaned.append(command)
    monkeypatch.setattr(compose, '_discard', discard)

    async def run(command, **kwargs):
        assert command == ['build']
        proc = await asyncio.create_subprocess_exec(
            sys.executable, '-c',
            f'import time; print({output!r}, end="", flush=True); time.sleep({10 if blocked else 0})',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
        processes.append(proc)
        return await DockerEnvironment._collect_streamed_output(
            proc, timeout_sec=3, on_output=kwargs['on_output'])

    async def exercise():
        if blocked:
            with pytest.raises(gpu.UnsupportedGPUError, match=gpu.MESSAGE):
                await compose.guarded_build(environment, run, ['build'], {})
        else:
            result = await compose.guarded_build(environment, run, ['build'], {})
            assert result.return_code == 0
    asyncio.run(exercise())
    assert cleaned == (['pip install torch'] if blocked else [])
    assert (tmp_path/'build/compose.log').read_text().startswith(output)
