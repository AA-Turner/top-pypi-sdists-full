from typing import TYPE_CHECKING
from uuid import UUID

from blokhus_common.commands import CommandSpec

from . import _core, models
from .command import Command

if TYPE_CHECKING:
    import blokhus_core as core


class CommandsClient:
    def __init__(self, target: "core.Target") -> None:
        self._target = target

    def exec(
        self,
        cmd: str,
        *,
        timeout_ms: int | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        user: str | None = None,
        gpu: bool = False,
    ) -> Command:
        """Await for a result, stream output, or start detached through the handle."""
        spec = CommandSpec(
            cmd=cmd, timeout_ms=timeout_ms, cwd=cwd, env=env or {}, user=user, gpu=gpu
        )
        return Command(self._target.exec(spec.model_dump_json().encode()))

    def get_command(self, command_id: str) -> Command:
        return Command(self._target.get_command(str(UUID(command_id))))

    async def processes(self) -> list[models.ProcessInfo]:
        payload = await self._target.processes(_core.headers())
        return models.ProcessList.model_validate_json(payload).processes
