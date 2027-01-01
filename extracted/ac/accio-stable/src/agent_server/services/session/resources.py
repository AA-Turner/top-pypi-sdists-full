from __future__ import annotations

import asyncio
import traceback
from typing import Optional

from model_proxy.server import ModelProxyServer
from model_proxy.diagnostics import sanitize, secret_values

from agent_server.app import AgentServerContext
from agent_server.harnesses.base import BaseHarness


async def initialize_resources(
    proxy: ModelProxyServer, harness: BaseHarness
) -> None:
    context = AgentServerContext.get_context()
    harness.register_model_proxy_hooks()
    tasks = (
        asyncio.create_task(proxy.start(context.config.timeouts.proxy_start_seconds)),
        asyncio.create_task(harness.initialize_with_trajectory()),
    )
    try:
        await asyncio.wait_for(asyncio.gather(*tasks), timeout=context.config.timeouts.initialize_seconds)
    except BaseException:
        # Rollback must not race with an initializer that still owns resources.
        for task in tasks:
            if not task.done() and not task.cancelling():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


async def rollback_resources(
    harness: Optional[BaseHarness], proxy: Optional[ModelProxyServer]
) -> list[dict]:
    context = AgentServerContext.get_context()
    timeout = context.config.timeouts.stop_seconds
    failures = []
    secrets = secret_values(harness.config if harness is not None else {},
                            proxy.config.provider if proxy is not None else {})
    if harness is not None:
        try:
            await asyncio.wait_for(harness.close(), timeout=timeout)
        except BaseException as exc:
            failures.append(sanitize({
                "component": "agent_server", "operation": "rollback.harness_close",
                "exception_type": type(exc).__name__, "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            }, secrets))
    if proxy is not None:
        try:
            await proxy.close(timeout=timeout)
        except BaseException as exc:
            failures.append(sanitize({
                "component": "agent_server", "operation": "rollback.proxy_close",
                "exception_type": type(exc).__name__, "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            }, secrets))
    return failures
