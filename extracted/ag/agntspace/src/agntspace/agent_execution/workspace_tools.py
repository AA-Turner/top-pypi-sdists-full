"""Run-scoped tools that can touch only an authorized staged workspace."""

from __future__ import annotations

import asyncio
import hashlib
import os
import stat
from collections.abc import Awaitable, Callable
from pathlib import Path, PurePosixPath
from typing import Any

from agntspace.agent_execution.admission import policy_revision_for
from agntspace.agent_execution.bridge import (
    RunToolBridge,
    RunToolDefinition,
    RunToolSession,
    ToolBridgeRefused,
)
from agntspace.agent_execution.edit_workspace import revalidate_edit_workspace
from agntspace.agent_execution.models import ExecutionRequest
from agntspace.agent_execution.policy import OPERATION_ACTIONS
from agntspace.infra.path_security import PathEscape, confine

WORKSPACE_READ_OPERATION = "workspace:read"
WORKSPACE_WRITE_OPERATION = "workspace:write"
WORKSPACE_READ_TOOL = "agntspace_workspace_read"
WORKSPACE_WRITE_TOOL = "agntspace_workspace_write"
WORKSPACE_DELETE_TOOL = "agntspace_workspace_delete"
_MAX_TEXT_BYTES = 512 * 1024


def _is_reparse(path: Path, info: os.stat_result) -> bool:
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    return path.is_symlink() or bool(attributes & reparse)


def _authorized(binding, raw: Any) -> tuple[PurePosixPath, Path]:  # noqa: ANN001
    value = str(raw or "").replace("\\", "/").strip()
    if value not in binding.authorized_paths:
        raise ToolBridgeRefused("workspace_path_not_authorized")
    rel = PurePosixPath(value)
    try:
        candidate = confine(
            binding.staged_root.joinpath(*rel.parts),
            binding.staged_root,
            root_is_resolved=True,
        )
    except PathEscape as exc:
        raise ToolBridgeRefused("workspace_path_escape") from exc
    current = binding.staged_root
    for part in rel.parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except OSError as exc:
            raise ToolBridgeRefused("workspace_parent_unavailable") from exc
        if _is_reparse(current, info) or not stat.S_ISDIR(info.st_mode):
            raise ToolBridgeRefused("workspace_parent_unsafe")
    return rel, candidate


def _read_text(binding, raw: Any) -> dict:  # noqa: ANN001
    rel, candidate = _authorized(binding, raw)
    try:
        before = candidate.lstat()
        if _is_reparse(candidate, before) or not stat.S_ISREG(before.st_mode):
            raise ToolBridgeRefused("workspace_file_unsafe")
        if before.st_size > _MAX_TEXT_BYTES:
            raise ToolBridgeRefused("workspace_file_too_large")
        content = candidate.read_bytes()
        after = candidate.lstat()
    except ToolBridgeRefused:
        raise
    except OSError as exc:
        raise ToolBridgeRefused("workspace_file_unavailable") from exc
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
    ):
        raise ToolBridgeRefused("workspace_file_changed")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ToolBridgeRefused("workspace_file_not_utf8") from exc
    return {
        "path": rel.as_posix(),
        "content": text,
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def _write_text(binding, raw: Any, content: Any) -> dict:  # noqa: ANN001
    rel, candidate = _authorized(binding, raw)
    if not isinstance(content, str):
        raise ToolBridgeRefused("workspace_content_invalid")
    encoded = content.encode("utf-8")
    if len(encoded) > _MAX_TEXT_BYTES:
        raise ToolBridgeRefused("workspace_content_too_large")
    mode: int | None = None
    try:
        info = candidate.lstat()
        if _is_reparse(candidate, info) or not stat.S_ISREG(info.st_mode):
            raise ToolBridgeRefused("workspace_file_unsafe")
        mode = stat.S_IMODE(info.st_mode)
    except FileNotFoundError:
        pass
    temporary = candidate.with_name(f".{candidate.name}.agntspace-stage.tmp")
    if temporary.exists() or temporary.is_symlink():
        raise ToolBridgeRefused("workspace_temp_conflict")
    try:
        with temporary.open("xb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, candidate)
    finally:
        temporary.unlink(missing_ok=True)
    return {
        "path": rel.as_posix(),
        "size": len(encoded),
        "sha256": hashlib.sha256(encoded).hexdigest(),
    }


def _delete_file(binding, raw: Any) -> dict:  # noqa: ANN001
    rel, candidate = _authorized(binding, raw)
    try:
        info = candidate.lstat()
    except FileNotFoundError:
        return {"path": rel.as_posix(), "deleted": True, "already_absent": True}
    if _is_reparse(candidate, info) or not stat.S_ISREG(info.st_mode):
        raise ToolBridgeRefused("workspace_file_unsafe")
    candidate.unlink()
    return {"path": rel.as_posix(), "deleted": True, "already_absent": False}


def create_workspace_tool_session_factory(
    bridge: RunToolBridge,
    *,
    store_supplier: Callable[[], Any],
    accounts_supplier: Callable[[], Any],
    contract_supplier: Callable[[], Any],
    vault_dir_supplier: Callable[[], Path],
) -> Callable[[ExecutionRequest], Awaitable[RunToolSession | None]]:
    """Expose staged tools only when durable workspace authority exists."""
    locks: dict[str, asyncio.Lock] = {}

    async def open_session(request: ExecutionRequest) -> RunToolSession | None:
        operations = frozenset(request.allowed_operations)
        if not operations.intersection({WORKSPACE_READ_OPERATION, WORKSPACE_WRITE_OPERATION}):
            return None
        store = store_supplier()
        accounts = accounts_supplier()
        if store is None or accounts is None:
            raise ToolBridgeRefused("workspace_service_unavailable")
        binding = await store.load_edit_workspace(request.attempt_id)
        if binding is None or binding.execution_id != request.execution_id:
            raise ToolBridgeRefused("workspace_not_staged")
        lock = locks.setdefault(request.attempt_id, asyncio.Lock())

        def validate_live_policy(run_request: ExecutionRequest, operation: str) -> None:
            contract = contract_supplier()
            target_id = str(run_request.metadata.get("target_id") or "")
            parts = target_id.split(":", 3)
            action = OPERATION_ACTIONS.get(operation, "")
            if contract is None or len(parts) != 4 or parts[0] != "runtime" or not action:
                raise ToolBridgeRefused("workspace_policy_unavailable")
            try:
                current_revision = policy_revision_for(
                    contract, backend=parts[1], target_id=target_id
                )
                decision = contract.check(action, integration=f"runtime:{parts[1]}")
            except Exception as exc:
                raise ToolBridgeRefused("workspace_policy_unavailable") from exc
            if current_revision != run_request.policy_revision:
                raise ToolBridgeRefused("capability_policy_changed")
            if not decision.allowed:
                raise ToolBridgeRefused("contract_blocked")
            confirmation_operations = frozenset(
                run_request.metadata.get("confirmation_operations") or ()
            )
            if (
                bool(getattr(decision, "requires_confirmation", False))
                and operation not in confirmation_operations
            ):
                raise ToolBridgeRefused("contract_confirmation_required")

        async def validated(run_request: ExecutionRequest, operation: str):  # noqa: ANN202
            validate_live_policy(run_request, operation)
            account = await accounts.get(binding.runtime_backend)
            if account is None:
                raise ToolBridgeRefused("workspace_runtime_account_missing")
            try:
                revalidate_edit_workspace(
                    binding=binding,
                    account=account,
                    vault_dir=vault_dir_supplier(),
                )
            except Exception as exc:
                reason = getattr(exc, "reason_code", "edit_workspace_binding_stale")
                raise ToolBridgeRefused(reason) from exc
            return binding

        async def read(run_request: ExecutionRequest, arguments: dict[str, Any]) -> dict:
            async with lock:
                current = await validated(run_request, WORKSPACE_READ_OPERATION)
                return await asyncio.to_thread(_read_text, current, arguments.get("path"))

        async def write(run_request: ExecutionRequest, arguments: dict[str, Any]) -> dict:
            async with lock:
                current = await validated(run_request, WORKSPACE_WRITE_OPERATION)
                return await asyncio.to_thread(
                    _write_text, current, arguments.get("path"), arguments.get("content")
                )

        async def delete(run_request: ExecutionRequest, arguments: dict[str, Any]) -> dict:
            async with lock:
                current = await validated(run_request, WORKSPACE_WRITE_OPERATION)
                return await asyncio.to_thread(_delete_file, current, arguments.get("path"))

        path_schema = {
            "type": "object",
            "properties": {"path": {"type": "string", "maxLength": 500}},
            "required": ["path"],
            "additionalProperties": False,
        }
        definitions = [RunToolDefinition(
            WORKSPACE_READ_TOOL,
            WORKSPACE_READ_OPERATION,
            "Read one owner-authorized UTF-8 file from this attempt's staged copy.",
            path_schema,
            read,
            requires_confirmation=(
                WORKSPACE_READ_OPERATION
                in frozenset(request.metadata.get("confirmation_operations") or ())
            ),
        )]
        if WORKSPACE_WRITE_OPERATION in operations:
            definitions.extend((
                RunToolDefinition(
                    WORKSPACE_WRITE_TOOL,
                    WORKSPACE_WRITE_OPERATION,
                    "Replace one owner-authorized UTF-8 file in the staged copy only.",
                    {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "maxLength": 500},
                            "content": {"type": "string", "maxLength": _MAX_TEXT_BYTES},
                        },
                        "required": ["path", "content"],
                        "additionalProperties": False,
                    },
                    write,
                    requires_confirmation=(
                        WORKSPACE_WRITE_OPERATION
                        in frozenset(request.metadata.get("confirmation_operations") or ())
                    ),
                ),
                RunToolDefinition(
                    WORKSPACE_DELETE_TOOL,
                    WORKSPACE_WRITE_OPERATION,
                    "Delete one owner-authorized file from the staged copy only.",
                    path_schema,
                    delete,
                    requires_confirmation=(
                        WORKSPACE_WRITE_OPERATION
                        in frozenset(request.metadata.get("confirmation_operations") or ())
                    ),
                ),
            ))
        return await bridge.open(request, tuple(definitions), ttl_seconds=1800)

    return open_session
