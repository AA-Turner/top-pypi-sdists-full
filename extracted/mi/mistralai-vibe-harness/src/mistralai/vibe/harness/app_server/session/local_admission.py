"""Prepare local message files, then retain references only after accepted admission."""

from collections.abc import Awaitable, Callable, Sequence
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from ...core import protocol as core_protocol
from ...runtime.session.commands import (
    AgentMessageAccepted,
    SendMessageCommand,
    SessionCommand,
    SessionCommandAccepted,
    SessionCommandResult,
    StartTurnCommand,
    SteerTurnCommand,
)
from .resource_links import message_resource_link_blocks
from .transport import SessionMessageRejectedError
from .upload_uris import (
    AgentsUploadRef,
    linked_upload_references,
    mistral_file_uri,
    upload_uri,
)


class LocalMessageFiles(Protocol):
    def prepare(
        self, content: Sequence[core_protocol.ContentBlock]
    ) -> AbstractAsyncContextManager[Callable[[], None]]:
        """Restore files and protect them until exit; the returned function promotes them."""
        ...


def message_content(
    command: StartTurnCommand | SteerTurnCommand | SendMessageCommand,
) -> list[core_protocol.ContentBlock]:
    """Return every block the model reads from a message command: the message, then its context."""
    content = list(command.content or [])
    for context in command.model_context_messages:
        content.extend(context.content)
    return content


class LocalMessageAdmission:
    """Prepare files within the caller's owned operation and retain accepted references."""

    def __init__(self, files: LocalMessageFiles | None) -> None:
        self._files = files

    async def submit(
        self, command: SessionCommand, submit: Callable[[], Awaitable[SessionCommandResult]]
    ) -> SessionCommandResult:
        content: list[core_protocol.ContentBlock] = []
        if isinstance(command, StartTurnCommand | SteerTurnCommand | SendMessageCommand):
            content = message_content(command)
        return await self.admit(
            content,
            submit,
            accepted=lambda result: isinstance(
                result, SessionCommandAccepted | AgentMessageAccepted
            ),
        )

    async def import_history[T](
        self, content: Sequence[core_protocol.ContentBlock], start: Callable[[], Awaitable[T]]
    ) -> T:
        return await self.admit(content, start, accepted=lambda _result: True)

    async def admit[T](
        self,
        content: Sequence[core_protocol.ContentBlock],
        submit: Callable[[], Awaitable[T]],
        *,
        accepted: Callable[[T], bool],
    ) -> T:
        """Prepare files, submit once, and retain snapshots only when the result is accepted."""
        references = linked_upload_references(
            link.uri for link in message_resource_link_blocks(content)
        )
        if references:
            first = references[0]
            if isinstance(first, AgentsUploadRef):
                uri = upload_uri(first.upload_id)
                raise SessionMessageRejectedError(
                    f"Upload link cannot be resolved by this local host: {uri}",
                    code="upload_not_found",
                    upload_id=first.upload_id,
                )
            uri = mistral_file_uri(first.file_id)
            raise SessionMessageRejectedError(
                f"Upload link cannot be resolved by this local host: {uri}",
                code="upload_not_found",
            )
        if self._files is None:
            return await submit()
        async with self._files.prepare(content) as promote:
            result = await submit()
            if accepted(result):
                promote()
            return result
