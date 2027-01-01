"""Private child entry point. Secrets arrive on stdin, never on the child argv."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import signal
import sys
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl

from model_proxy.diagnostics import redact, secrets_from

from model_proxy.server import ModelProxyServer
from model_proxy.standalone_config import build_config


async def run(packet: dict) -> None:
    config, state = packet["config"], packet["state"]
    stopping = asyncio.Event()
    stopped = asyncio.Event()
    loop = asyncio.get_running_loop()
    for number in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(number, stopping.set)
    runtime = build_config(config)
    runtime = replace(runtime, instance_name=state["instance_name"], instance_id=state["instance_id"])
    server = ModelProxyServer.from_config(runtime)

    async def on_control(reader, writer):
        try:
            raw = await asyncio.wait_for(reader.readline(), timeout=2)
            request = json.loads(raw)
            if not hmac.compare_digest(request.get("token", ""), state["token"]):
                return
            action = request.get("action")
            if action == "stop":
                server.proxy.closed = True
                stopping.set()
                await stopped.wait()
            elif action != "status":
                return
            telemetry = server.proxy.telemetry if server.is_running else None
            writer.write(json.dumps({"instance_id": state["instance_id"],
                                     "langfuse_url": telemetry.session_url if telemetry else None,
                                     "langfuse_error": telemetry.last_error if telemetry else None,
                                     "status": ("stopped" if stopped.is_set() else
                                                "stopping" if stopping.is_set() else
                                                "running" if server.is_running else "failed")}).encode() + b"\n")
            await writer.drain()
        except (OSError, ValueError, TypeError, TimeoutError):
            return
        finally:
            writer.close()
            await writer.wait_closed()

    control_server = None
    try:
        control_server = await asyncio.start_unix_server(on_control, path=state["socket"], limit=65536)
        os.chmod(state["socket"], 0o600)
        url = await server.start(timeout=10)
        print(url, flush=True)
        sys.stdout.close()
        # Startup stderr belongs to the parent; runtime logs belong to ArtifactStore.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), sys.stderr.fileno())
        await stopping.wait()
        proxy = server.proxy
        proxy.closed = True
        await server.close(timeout=5)
        stopped.set()
        # Let authenticated stop clients observe successful listener/connection cleanup.
        await asyncio.sleep(0.05)
    finally:
        if server.is_running:
            await server.close(timeout=5)
        if control_server is not None:
            control_server.close()
            await control_server.wait_closed()
        Path(state["socket"]).unlink(missing_ok=True)


def main() -> None:
    packet = json.load(sys.stdin)
    config = packet["config"]
    secrets = secrets_from(tuple(config.get("headers", {}).items()),
                           tuple(parse_qsl(urlsplit(config["url"]).query)))
    if config.get("api_key"):
        secrets.add(config["api_key"])
    if config.get('langfuse'):
        secrets.update((config['langfuse']['public_key'], config['langfuse']['secret_key']))

    class Formatter(logging.Formatter):
        def format(self, record):
            return redact(super().format(record), secrets)

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.basicConfig(handlers=[handler], level=logging.INFO, force=True)
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    try:
        asyncio.run(run(packet))
    except (OSError, ValueError, RuntimeError, TimeoutError):
        logging.getLogger(__name__).exception("Model Proxy daemon failed")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
