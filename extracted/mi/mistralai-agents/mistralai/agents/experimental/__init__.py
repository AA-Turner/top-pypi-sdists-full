"""Public names whose shape is not settled yet.

A minor release may change or remove a name here, and its changelog entry starts with
"Experimental:". A patch release does not. Importing or using these names gives no warning.
"""

import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mistralai.agents.experimental import channels, pattern, session_protocol
    from mistralai.vibe.harness.runtime.sandbox import SandboxExecuteRequest as CustomSandboxExecuteRequest
    from mistralai.vibe.harness.runtime.sandbox import SandboxExecuteResult as CustomSandboxExecuteResult
    from mistralai.vibe.harness.runtime.sandbox import SandboxReadFileRequest as CustomSandboxReadFileRequest
    from mistralai.vibe.harness.runtime.sandbox import SandboxReadFileResult as CustomSandboxReadFileResult
    from mistralai.vibe.harness.runtime.sandbox import SandboxWriteFilesRequest as CustomSandboxWriteFilesRequest
    from mistralai.vibe.harness.runtime.sandbox import SandboxWriteFilesResult as CustomSandboxWriteFilesResult
    from mistralai.vibe.harness.runtime.sandbox import resolve_file_source
    from mistralai.vibe_agents.sdk.assembly.mocked_tools import MockedTool
    from mistralai.vibe_agents.sdk.authoring.agent import with_mocked_tools
    from mistralai.vibe_agents.sdk.authoring.contracts import (
        CustomSandbox,
        HookSessionClient,
        agent_settings,
        hook_session_client,
        sandbox_exists,
    )
    from mistralai.vibe_agents.sdk.authoring.errors import (
        FileUploadError,
        SandboxPreparationFailedError,
        SessionDecryptionError,
        SessionEncryptionMismatchError,
        SessionEncryptionRequiredError,
    )
    from mistralai.vibe_agents.sdk.authoring.notices import notice
    from mistralai.vibe_agents.sdk.authoring.progress import OperationProgress, progress
    from mistralai.vibe_agents.sdk.authoring.subagent import with_idle_starts
    from mistralai.vibe_agents.sdk.client.uploads import upload_file
    from mistralai.vibe_agents.sdk.sandbox.blokhus import BlokhusSandbox, BlokhusVolume
    from mistralai.vibe_agents.sdk.sandbox.socket import SocketSandbox
    from mistralai.vibe_agents.sdk.transport.session_journal import JsonFileSessionJournal
    from mistralai.vibe_agents.sdk.transport.socket import SocketSessionTransport, create_socket_session
    from mistralai.vibe_agents.session_workflow.outputs import (
        AgentFailureCode,
        GitProviderFailureCode,
        WorkspacePersistenceFailureCode,
        WorkspaceSetupFailureCode,
    )


__all__ = [
    "AgentFailureCode",
    "BlokhusSandbox",
    "BlokhusVolume",
    "CustomSandbox",
    "CustomSandboxExecuteRequest",
    "CustomSandboxExecuteResult",
    "CustomSandboxReadFileRequest",
    "CustomSandboxReadFileResult",
    "CustomSandboxWriteFilesRequest",
    "CustomSandboxWriteFilesResult",
    "FileUploadError",
    "GitProviderFailureCode",
    "HookSessionClient",
    "JsonFileSessionJournal",
    "MockedTool",
    "OperationProgress",
    "SandboxPreparationFailedError",
    "SessionDecryptionError",
    "SessionEncryptionMismatchError",
    "SessionEncryptionRequiredError",
    "SocketSandbox",
    "SocketSessionTransport",
    "WorkspacePersistenceFailureCode",
    "WorkspaceSetupFailureCode",
    "agent_settings",
    "channels",
    "create_socket_session",
    "hook_session_client",
    "notice",
    "pattern",
    "progress",
    "resolve_file_source",
    "sandbox_exists",
    "session_protocol",
    "upload_file",
    "with_idle_starts",
    "with_mocked_tools",
]

_SUBMODULES = frozenset({"channels", "pattern", "session_protocol"})

_HARNESS_SANDBOX = "mistralai.vibe.harness.runtime.sandbox"

# The module and the name that define each name.
_SOURCES = {
    "BlokhusSandbox": ("mistralai.vibe_agents.sdk.sandbox.blokhus", "BlokhusSandbox"),
    "BlokhusVolume": ("mistralai.vibe_agents.sdk.sandbox.blokhus", "BlokhusVolume"),
    "CustomSandbox": ("mistralai.vibe_agents.sdk.authoring.contracts", "CustomSandbox"),
    "CustomSandboxExecuteRequest": (_HARNESS_SANDBOX, "SandboxExecuteRequest"),
    "CustomSandboxExecuteResult": (_HARNESS_SANDBOX, "SandboxExecuteResult"),
    "CustomSandboxReadFileRequest": (_HARNESS_SANDBOX, "SandboxReadFileRequest"),
    "CustomSandboxReadFileResult": (_HARNESS_SANDBOX, "SandboxReadFileResult"),
    "CustomSandboxWriteFilesRequest": (_HARNESS_SANDBOX, "SandboxWriteFilesRequest"),
    "CustomSandboxWriteFilesResult": (_HARNESS_SANDBOX, "SandboxWriteFilesResult"),
    "HookSessionClient": ("mistralai.vibe_agents.sdk.authoring.contracts", "HookSessionClient"),
    "JsonFileSessionJournal": ("mistralai.vibe_agents.sdk.transport.session_journal", "JsonFileSessionJournal"),
    "FileUploadError": ("mistralai.vibe_agents.sdk.authoring.errors", "FileUploadError"),
    "SessionDecryptionError": ("mistralai.vibe_agents.sdk.authoring.errors", "SessionDecryptionError"),
    "SessionEncryptionMismatchError": ("mistralai.vibe_agents.sdk.authoring.errors", "SessionEncryptionMismatchError"),
    "SessionEncryptionRequiredError": ("mistralai.vibe_agents.sdk.authoring.errors", "SessionEncryptionRequiredError"),
    "SandboxPreparationFailedError": ("mistralai.vibe_agents.sdk.authoring.errors", "SandboxPreparationFailedError"),
    "AgentFailureCode": ("mistralai.vibe_agents.session_workflow.outputs", "AgentFailureCode"),
    "GitProviderFailureCode": ("mistralai.vibe_agents.session_workflow.outputs", "GitProviderFailureCode"),
    "WorkspacePersistenceFailureCode": (
        "mistralai.vibe_agents.session_workflow.outputs",
        "WorkspacePersistenceFailureCode",
    ),
    "WorkspaceSetupFailureCode": ("mistralai.vibe_agents.session_workflow.outputs", "WorkspaceSetupFailureCode"),
    "SocketSandbox": ("mistralai.vibe_agents.sdk.sandbox.socket", "SocketSandbox"),
    "SocketSessionTransport": ("mistralai.vibe_agents.sdk.transport.socket", "SocketSessionTransport"),
    "agent_settings": ("mistralai.vibe_agents.sdk.authoring.contracts", "agent_settings"),
    "create_socket_session": ("mistralai.vibe_agents.sdk.transport.socket", "create_socket_session"),
    "hook_session_client": ("mistralai.vibe_agents.sdk.authoring.contracts", "hook_session_client"),
    "resolve_file_source": (f"{_HARNESS_SANDBOX}.files", "resolve_file_source"),
    "sandbox_exists": ("mistralai.vibe_agents.sdk.authoring.contracts", "sandbox_exists"),
    "notice": ("mistralai.vibe_agents.sdk.authoring.notices", "notice"),
    "progress": ("mistralai.vibe_agents.sdk.authoring.progress", "progress"),
    "OperationProgress": ("mistralai.vibe_agents.sdk.authoring.progress", "OperationProgress"),
    "upload_file": ("mistralai.vibe_agents.sdk.client.uploads", "upload_file"),
    "with_idle_starts": ("mistralai.vibe_agents.sdk.authoring.subagent", "with_idle_starts"),
    "with_mocked_tools": ("mistralai.vibe_agents.sdk.authoring.agent", "with_mocked_tools"),
    "MockedTool": ("mistralai.vibe_agents.sdk.assembly.mocked_tools", "MockedTool"),
}


def __getattr__(name: str) -> object:
    # Load each name on first use, so `import mistralai.agents.experimental` stays cheap.
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    if name in _SUBMODULES:
        # The submodule imports through `_silence.sdk_imports()` itself, since a direct
        # `import mistralai.agents.experimental.session_protocol` does not come through here.
        return importlib.import_module(f"{__name__}.{name}")
    module_name, attribute = _SOURCES[name]
    from mistralai.agents import _silence  # noqa: PLC0415

    with _silence.sdk_imports():
        module = importlib.import_module(module_name)
    value = getattr(module, attribute)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
