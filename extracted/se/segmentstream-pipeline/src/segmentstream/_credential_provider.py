"""Capabilities available to local and managed SDK execution."""

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from segmentstream._runtime_context import _RuntimeConnection


class ExecutionCredentialsProvider(Protocol):
    def get_connection_request(self, key: str) -> tuple[str, dict[str, str]]: ...

    def get_secret(self, name: str) -> str: ...

    def get_connection_configuration(self, key: str) -> "_RuntimeConnection": ...
