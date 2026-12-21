"""
Secure sandboxed cloud environments made for AI agents and AI apps.

Check docs [here](https://novita.ai/docs/guides/sandbox-overview).

Novita AI sandbox is a secure cloud sandbox environment made for AI agents and AI
apps.
Sandboxes allow AI agents and apps to have long running cloud secure environments.
In these environments, large language models can use the same tools as humans do.

Novita AI sandbox Python SDK supports both sync and async API:

```py
from novita_sandbox.core import Sandbox

# Create sandbox
sandbox = Sandbox.create()
```

```py
from novita_sandbox.core import AsyncSandbox

# Create sandbox
sandbox = await AsyncSandbox.create()
```
"""

from .api import (
    ApiClient,
    client,
)
from .connection_config import (
    ApiParams,
    ConnectionConfig,
    ProxyTypes,
    Username,
)
from .exceptions import (
    AuthenticationException,
    FileNotFoundException,
    GitAuthException,
    GitUpstreamException,
    BuildException,
    InvalidImageReferenceException,
    RegistryAuthenticationException,
    ImageConfigException,
    TemplateBuildTimeoutException,
    SandboxCreateException,
    FileUploadException,
    InvalidArgumentException,
    NotEnoughSpaceException,
    NotFoundException,
    RateLimitException,
    SandboxException,
    SandboxNotFoundException,
    TemplateException,
    TimeoutException,
    VolumeException,
)
from .job import (
    AsyncJob,
    CancelTooLateError,
    Job,
    JobCancelledError,
    JobFailedError,
    JobPage,
    JobStatus,
    JobType,
    MigrationConflictError,
    MigrationItemStatus,
    MigrationNotSupportedError,
    MigrationStatus,
    ResourceAlreadyMigratingError,
    SharedDependencyError,
    TemplateAliasConflictError,
    TERMINAL_JOB_STATUSES,
)
from .sandbox.commands.command_handle import (
    CommandExitException,
    CommandResult,
    PtyOutput,
    PtySize,
    Stderr,
    Stdout,
)
from .sandbox.commands.main import ProcessInfo
from .sandbox.filesystem.filesystem import EntryInfo, FileType, WriteInfo
from .sandbox.filesystem.watch_handle import (
    FilesystemEvent,
    FilesystemEventType,
)
from .sandbox._git import GitBranches, GitFileStatus, GitStatus
from .sandbox_sync.git import Git
from .sandbox.network import ALL_TRAFFIC
from .sandbox.signature import get_signature
from .sandbox.sandbox_api import (
    GitHubMcpServer,
    GitHubMcpServerConfig,
    McpServer,
    SandboxInfo,
    SandboxResizeItem,
    SandboxResizeResult,
    SandboxResourceTargets,
    SandboxInfoLifecycle,
    SandboxMetrics,
    SandboxLifecycle,
    SandboxNetworkOpts,
    SandboxQuery,
    SandboxState,
    SnapshotInfo,
    SandboxQuota,
    SandboxQuotaLimit,
    SandboxQuotaUsage,
    SandboxEventItem,
    SandboxEventsResult,
)
from .sandbox_async.commands.command_handle import AsyncCommandHandle
from .sandbox_async.filesystem.watch_handle import AsyncWatchHandle
from .sandbox_async.main import AsyncSandbox
from .sandbox_async.paginator import AsyncSandboxPaginator, AsyncSnapshotPaginator
from .sandbox_async.utils import OutputHandler
from .sandbox_sync.commands.command_handle import CommandHandle
from .sandbox_sync.filesystem.watch_handle import WatchHandle
from .sandbox_sync.main import Sandbox
from .sandbox_sync.paginator import SandboxPaginator, SnapshotPaginator
from .client import Novita
from .template.image_config import (
    ImageConfig,
    clear_image_config_cache,
    effective_start_cmd,
    fetch_image_config,
    parse_image_ref,
    unsupported_base,
)
from .template.logger import (
    LogEntry,
    LogEntryEnd,
    LogEntryLevel,
    LogEntryStart,
    default_build_logger,
)
from .template.main import TemplateBase, TemplateClass
from .template.readycmd import (
    ReadyCmd,
    wait_for_file,
    wait_for_port,
    wait_for_process,
    wait_for_timeout,
    wait_for_url,
)
from .template.types import (
    BuildInfo,
    BuildStatusReason,
    CopyItem,
    TemplateBuildStatus,
    TemplateBuildStatusResponse,
    TemplateInfo,
    TemplateList,
    TemplateTag,
    TemplateTagInfo,
)
from .template_async.main import AsyncTemplate
from .template_sync.main import Template

from .secret import AsyncSecret, Secret, SecretBinding
from .volume.volume_sync import Volume
from .volume.volume_async import AsyncVolume
from .volume.types import (
    VolumeInfo,
    VolumeAndToken,
)

__all__ = [
    "ImageConfig",
    "clear_image_config_cache",
    "effective_start_cmd",
    "fetch_image_config",
    "parse_image_ref",
    "unsupported_base",
    # API
    "ApiClient",
    "client",
    # Connection config
    "ConnectionConfig",
    "ProxyTypes",
    "ApiParams",
    "Username",
    # Exceptions
    "SandboxException",
    "TimeoutException",
    "NotFoundException",
    "FileNotFoundException",
    "SandboxNotFoundException",
    "AuthenticationException",
    "GitAuthException",
    "GitUpstreamException",
    "InvalidArgumentException",
    "NotEnoughSpaceException",
    "TemplateException",
    "BuildException",
    "RegistryAuthenticationException",
    "InvalidImageReferenceException",
    "FileUploadException",
    "RateLimitException",
    "VolumeException",
    # Sandbox API
    "SandboxInfo",
    "SandboxResourceTargets",
    "SandboxResizeItem",
    "SandboxResizeResult",
    "SandboxInfoLifecycle",
    "SandboxMetrics",
    "ProcessInfo",
    "SandboxQuery",
    "SandboxState",
    "SandboxMetrics",
    "GitStatus",
    "GitBranches",
    "GitFileStatus",
    # Command handle
    "CommandResult",
    "Stderr",
    "Stdout",
    "CommandExitException",
    "PtyOutput",
    "PtySize",
    # Filesystem
    "FilesystemEvent",
    "FilesystemEventType",
    "EntryInfo",
    "WriteInfo",
    "FileType",
    # Network
    "SandboxNetworkOpts",
    "SandboxLifecycle",
    "ALL_TRAFFIC",
    # Snapshot
    "SnapshotInfo",
    "SnapshotPaginator",
    "AsyncSnapshotPaginator",
    # Quota & Events
    "SandboxQuota",
    "SandboxQuotaLimit",
    "SandboxQuotaUsage",
    "SandboxEventItem",
    "SandboxEventsResult",
    # Signature
    "get_signature",
    # Sync sandbox
    "Sandbox",
    "SandboxPaginator",
    "WatchHandle",
    "CommandHandle",
    # Async sandbox
    "OutputHandler",
    "AsyncSandboxPaginator",
    "AsyncSandbox",
    "AsyncWatchHandle",
    "AsyncCommandHandle",
    # Template
    "Template",
    "AsyncTemplate",
    "TemplateBase",
    "TemplateClass",
    "CopyItem",
    "BuildInfo",
    "BuildStatusReason",
    "TemplateBuildStatus",
    "TemplateBuildStatusResponse",
    "TemplateInfo",
    "TemplateList",
    "TemplateTag",
    "TemplateTagInfo",
    "ReadyCmd",
    "wait_for_file",
    "wait_for_url",
    "wait_for_port",
    "wait_for_process",
    "wait_for_timeout",
    "LogEntry",
    "LogEntryStart",
    "LogEntryEnd",
    "LogEntryLevel",
    "default_build_logger",
    # MCP
    "McpServer",
    "GitHubMcpServer",
    "GitHubMcpServerConfig",
    # Git
    "Git",
    # Volume
    "Secret",
    "AsyncSecret",
    "SecretBinding",
    "Volume",
    "AsyncVolume",
    "VolumeInfo",
    "VolumeAndToken",
    # Migration jobs
    "Job",
    "AsyncJob",
    "JobStatus",
    "JobType",
    "MigrationStatus",
    "MigrationItemStatus",
    "JobPage",
    "MigrationConflictError",
    "MigrationNotSupportedError",
    "ResourceAlreadyMigratingError",
    "CancelTooLateError",
    "SharedDependencyError",
    "JobFailedError",
    "JobCancelledError",
    "TemplateAliasConflictError",
    "TERMINAL_JOB_STATUSES",
    "Novita",
]
