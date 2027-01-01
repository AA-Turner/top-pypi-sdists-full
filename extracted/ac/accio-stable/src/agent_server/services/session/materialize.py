from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

import anyio
import tomli_w

from agent_server.types import harness as HarnessType
from agent_server.utils.process import materialize_skills, write_json


async def prepare_harness_async(config: HarnessType.HarnessConfig) -> None:
    """Finish filesystem preparation before initializing or rolling back the Harness."""
    work = asyncio.create_task(asyncio.to_thread(prepare_harness, config))
    try:
        await asyncio.shield(work)
    except asyncio.CancelledError:
        # Cancelling the request cannot stop a filesystem operation already running.
        with anyio.CancelScope(shield=True):
            while not work.done():
                try:
                    await asyncio.wait({work})
                except asyncio.CancelledError:
                    continue
        if not work.cancelled():
            work.exception()
        raise


def prepare_harness(config: HarnessType.HarnessConfig, *, unified_artifacts=False) -> None:
    """Materialize the runtime filesystem before Harness initialization."""
    runtime = config.runtime
    paths = [runtime.agent_workspace, runtime.agent_home]
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)
    if runtime.settings_path is not None:
        _materialize_settings(config.settings, runtime.settings_path)
    if runtime.skills_path is not None:
        materialize_skills(config, runtime.skills_path)


def _materialize_settings(
    settings: HarnessType.HarnessSettings, destination: Path
) -> None:
    if not isinstance(settings, Path):
        if destination.suffix == ".toml":
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(
                tomli_w.dumps(dict(settings)), encoding="utf-8"
            )
            return
        write_json(destination, dict(settings))
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    if settings.resolve() != destination.resolve():
        shutil.copy2(settings, destination)
