from uuid import UUID, uuid4

from blokhus_common.commands import CommandSpec

from . import _transport, models
from ._generated import sandboxes_api as api
from .command import Command


class CommandsClient:
    def __init__(self, target: _transport.Target) -> None:
        self._target = target

    def exec(
        self,
        cmd: str,
        *,
        timeout_ms: int | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        user: str | None = None,
    ) -> Command:
        """Await for a result, stream output, or start detached through the handle."""
        spec = CommandSpec(
            cmd=cmd, timeout_ms=timeout_ms, cwd=cwd, env=env or {}, user=user
        )
        return Command(self._target, str(uuid4()), spec)

    def get_command(self, command_id: str) -> Command:
        return Command(self._target, str(UUID(command_id)), None)

    async def processes(self) -> list[models.ProcessInfo]:
        payload = await self._target.send(
            self._target.route(api.list_processes, api.sidecar_list_processes)
        )
        return models.ProcessList.model_validate_json(payload).processes
