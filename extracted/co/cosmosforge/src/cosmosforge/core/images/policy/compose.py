"""Apply CUDA installation rejection to Harbor's custom Compose builds."""

import asyncio

from cosmosforge.core.images.policy.dependencies import dependency_error
from cosmosforge.core.images.policy.gpu import (
    _STEP,
    MESSAGE,
    UnsupportedGPUError,
    _discard,
    dependency,
)


async def guarded_build(environment, run, command, kwargs):
    log = environment.trial_paths.trial_dir / 'build' / 'compose.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    from cosmosforge.core.images.remote import telemetry

    with telemetry.track(), telemetry.phase("Building image", log):
        return await _guarded_build(environment, run, command, kwargs, log)


async def _guarded_build(environment, run, command, kwargs, log):
    commands = {}
    failed_command = None
    callback = kwargs.get('on_output')
    with log.open('a') as stream:
        offset = stream.tell()

        async def on_output(text, channel):
            nonlocal failed_command
            stream.write(text)
            stream.flush()
            for line in text.splitlines():
                line = line.strip()
                step = _STEP.match(line)
                if step:
                    commands[step[1]] = step[2]
                    continue
                package = dependency(line)
                if package:
                    failed_command = commands.get(line.split(' ', 1)[0])
                    message = f'{MESSAGE} Detected CUDA dependency: {package}. See {log}'
                    stream.write(message + '\n')
                    stream.flush()
                    raise UnsupportedGPUError(message)
            if callback:
                await callback(text, channel)

        try:
            result = await run(command, **{**kwargs, 'on_output': on_output})
        except UnsupportedGPUError:
            # Harbor terminates the streaming Compose process on callback errors
            # before re-raising, releasing its incomplete execution layers.
            await asyncio.to_thread(_discard, [], failed_command, log,
                                    environment._compose_env_vars(include_os_env=True))
            raise
        except RuntimeError as exc:
            if str(exc).startswith("Docker compose command failed"):
                with log.open("rb") as evidence:
                    evidence.seek(max(offset, evidence.seek(0, 2) - 65536))
                    if error := dependency_error(evidence.read().decode(errors="replace"), log):
                        raise error from exc
            raise
        if result.return_code and (error := dependency_error((result.stdout or "")[-65536:], log)):
            raise error
        return result
