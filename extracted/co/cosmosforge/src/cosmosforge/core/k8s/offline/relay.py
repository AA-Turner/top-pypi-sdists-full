"""Run the model bridge on the worker for an ACK Pod with no network egress."""
import asyncio
import logging
import os
import secrets
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi import HTTPException

from cosmosforge.core.environment.metto_proxy import _claude_app, serve_bridge
from cosmosforge.core.k8s.offline import stream
from cosmosforge.core.k8s.scheduling.bridge_admission import BoundedBridge
from cosmosforge.core.providers.deepseek import MESSAGES_MODELS, messages_settings

CONTAINER = 'model-bridge'
SOURCE = Path(stream.__file__).read_text()
BODY_LIMIT = 32 * 1024 * 1024
LOG = logging.getLogger(__name__)


class LimitBody:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        size = 0

        async def limited():
            nonlocal size
            message = await receive()
            size += len(message.get('body', b''))
            if size > BODY_LIMIT:
                raise HTTPException(413, 'Model request body is too large')
            return message

        await self.app(scope, limited, send)


def container(config):
    resources = {'cpu': '100m', 'memory': '128Mi', 'ephemeral-storage': '64Mi'}
    return {
        'name': CONTAINER, 'image': config['image'],
        'command': ['/bin/sh', '-ec', 'exec sleep infinity'],
        'resources': {'requests': resources, 'limits': resources},
        'securityContext': {'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}},
    }


def credentials():
    return secrets.token_urlsafe(32)


@contextmanager
def model_socket(config, client_key):
    if config['model'] not in MESSAGES_MODELS or config['harness'] != 'claude-code':
        raise ValueError('Unsupported offline Compose model bridge')
    key, base = messages_settings(config['model'])
    app = _claude_app(os.environ[key], client_key=client_key,
                      upstream_base=base, upstream_model=config['model'])
    with TemporaryDirectory(prefix='cf-ack-model-', dir='/tmp') as directory:
        path = Path(directory) / 'api.sock'
        with serve_bridge(BoundedBridge(LimitBody(app)), '127.0.0.1', unix_socket=path):
            yield str(path)


class Relay:
    def __init__(self, command, config, client_key):
        self.command = [*command, config.get('python', 'python'), '-u', '-c', SOURCE]
        self.pod = command[-4]
        self.config, self.client_key = config, client_key
        self.runner = None

    async def start(self):
        self.ready = asyncio.Event()
        self.runner = asyncio.create_task(self.run())
        readiness = asyncio.create_task(self.ready.wait())
        try:
            done, _ = await asyncio.wait({self.runner, readiness}, timeout=75,
                                        return_when=asyncio.FIRST_COMPLETED)
            if self.runner in done:
                self.runner.result()
                raise RuntimeError('ACK offline model relay stopped before readiness')
            if readiness not in done:
                raise RuntimeError('ACK offline model relay did not become ready')
        except BaseException:
            await self.stop()
            raise
        finally:
            readiness.cancel()
            await asyncio.gather(readiness, return_exceptions=True)

    async def stop(self):
        runner, self.runner = self.runner, None
        if runner:
            runner.cancel()
            await asyncio.gather(runner, return_exceptions=True)

    async def run(self):
        with model_socket(self.config, self.client_key) as target:
            while True:
                try:
                    await self.session(target)
                except (OSError, ValueError, TimeoutError, asyncio.IncompleteReadError) as exc:
                    LOG.warning('ACK model relay for %s is reconnecting (%s)', self.pod, type(exc).__name__)
                await asyncio.sleep(2)

    async def session(self, target):
        proc = await asyncio.create_subprocess_exec(
            *self.command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL)
        heartbeat = None
        try:
            mux = stream.Mux(proc.stdout, proc.stdin, target=target)
            if await mux.frame() != (stream.READY, 0, b''):
                raise ValueError('Unexpected ACK relay startup frame')
            self.ready.set()

            async def keepalive():
                while True:
                    await mux.send(stream.PING)
                    await asyncio.sleep(10)

            heartbeat = asyncio.create_task(keepalive())
            await mux.run()
        finally:
            if heartbeat:
                heartbeat.cancel()
                await asyncio.gather(heartbeat, return_exceptions=True)
            if proc.returncode is None:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
            # Drain any bytes still available after the local exec client exits.
            await proc.communicate()
