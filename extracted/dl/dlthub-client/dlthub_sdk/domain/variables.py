"""Workspace variables: the values that the runtime gives to job runs.

Variables are on the data plane of the workspace, not with the rest of its
record.
"""

from __future__ import annotations

# Python internals
from collections.abc import Awaitable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, Final, overload

# Current package
from dlthub_sdk._glue.base import Namespace
from dlthub_sdk._glue.context import Async, M, Sync, _Ctx
from dlthub_sdk._glue.enums import EntityKind, StrEnum
from dlthub_sdk._glue.keep import KEEP, Keep
from dlthub_sdk.errors import InvalidResponse, NotFound

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.dataplane_api.models import (
        PlainPublicVariable,
        ScopeVariablesResponse,
        SecretPublicVariable,
        UpdatedVariablesResponse,
        WorkspaceVariablesResponse,
    )

    VariablePayload = PlainPublicVariable | SecretPublicVariable

WORKSPACE_PROFILE: Final[None] = None
"""The workspace-level variable scope, which every profile inherits.

With it as ``profile``, a call reads or writes only that scope.
"""


class VariableChangeStatus(StrEnum):
    """What became of one name in a change."""

    UPSERTED = "upserted"
    """Stored, whether it existed before or not."""
    REMOVED = "removed"
    """Deleted."""
    NOT_FOUND = "not_found"
    """The change named it for deletion, but it did not exist."""
    UNKNOWN = "unknown"
    """A status that this SDK version does not know."""


@dataclass(frozen=True)
class VariableChange:
    """What a change did to one name."""

    name: str
    """Environment variable name."""
    status: VariableChangeStatus
    """What happened to this variable: `upserted` (created or updated), `removed`, or
    `not_found` (a delete named a variable that does not exist).
    """

    @staticmethod
    def _all_from_payload(
        _ctx: _Ctx[Any], payload: UpdatedVariablesResponse
    ) -> tuple[VariableChange, ...]:
        return tuple(
            VariableChange(name=r.name, status=VariableChangeStatus(str(r.status)))
            for r in payload.results
        )


@dataclass(frozen=True)
class Variable:
    """One variable, as the runtime reports it.

    The ``value`` of a secret is ``None`` because the runtime withholds it, not
    because it is empty.
    """

    name: str
    """Environment variable name."""
    secret: bool
    """Whether the runtime stores it as a secret."""
    value: str | None
    """The value, or ``None`` for a secret."""
    created_at: datetime
    """When the variable was created."""
    created_by: str
    """ID of the user who created the variable."""
    updated_at: datetime
    """When the variable was last updated."""
    updated_by: str
    """ID of the user who last updated the variable."""

    @staticmethod
    def _from_payload(payload: VariablePayload) -> Variable:
        secret = str(payload.type_) == "secret"
        raw = getattr(payload, "value", None)
        return Variable(
            name=payload.name,
            secret=secret,
            value=None if secret or not isinstance(raw, str) else raw,
            created_at=payload.created_at,
            created_by=str(payload.created_by),
            updated_at=payload.updated_at,
            updated_by=str(payload.updated_by),
        )


@dataclass(frozen=True)
class VariableScope:
    """The variables that one profile sees, or the workspace-level set."""

    profile: str | None
    """Profile owning this scope; `None` is the workspace-wide scope."""
    variables: tuple[Variable, ...]
    """Variables in this scope, secrets redacted."""

    @staticmethod
    def _from_payload(payload: ScopeVariablesResponse) -> VariableScope:
        return VariableScope(
            profile=payload.profile,
            variables=tuple(Variable._from_payload(v) for v in payload.variables),
        )

    @staticmethod
    def _all_from_payload(
        _ctx: _Ctx[Any], payload: WorkspaceVariablesResponse
    ) -> tuple[VariableScope, ...]:
        return tuple(VariableScope._from_payload(s) for s in payload.scopes)


class Variables(Namespace[M]):
    """The variables of one workspace, across its scopes.

    The SDK reads a whole scope at once. There is no paging and no per-variable
    address.
    """

    @overload
    def list(
        self: Variables[Sync], *, profile: str | None | Keep = KEEP
    ) -> tuple[VariableScope, ...]: ...

    @overload
    def list(
        self: Variables[Async], *, profile: str | None | Keep = KEEP
    ) -> Awaitable[tuple[VariableScope, ...]]: ...

    def list(
        self, *, profile: str | None | Keep = KEEP
    ) -> tuple[VariableScope, ...] | Awaitable[tuple[VariableScope, ...]]:
        """Read the variables of the workspace, by scope.

        Args:
            profile: A profile name reads the scope of that profile.
                :data:`WORKSPACE_PROFILE` reads the workspace-level scope.
                :data:`KEEP`, the default, reads every scope.

        Returns:
            One entry per scope read, as scopes even when the call selected one.
            Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        # One argument in, so the wire's exclusive pair cannot both be set.
        workspace = profile is None
        wanted: str | Keep = KEEP if profile is None else profile
        return self._ctx.run(
            lambda t: t.list_variables(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                profile=wanted,
                workspace=workspace,
            ),
            VariableScope._all_from_payload,
        )

    @overload
    def apply(
        self: Variables[Sync],
        *,
        profile: str | None,
        upserts: Mapping[str, str] | None = None,
        secrets: Mapping[str, str] | None = None,
        deletes: Sequence[str] | None = None,
    ) -> tuple[VariableChange, ...]: ...

    @overload
    def apply(
        self: Variables[Async],
        *,
        profile: str | None,
        upserts: Mapping[str, str] | None = None,
        secrets: Mapping[str, str] | None = None,
        deletes: Sequence[str] | None = None,
    ) -> Awaitable[tuple[VariableChange, ...]]: ...

    def apply(
        self,
        *,
        profile: str | None,
        upserts: Mapping[str, str] | None = None,
        secrets: Mapping[str, str] | None = None,
        deletes: Sequence[str] | None = None,
    ) -> tuple[VariableChange, ...] | Awaitable[tuple[VariableChange, ...]]:
        """Store and remove variables in one scope, in a single request.

        Args:
            profile: The scope to write to, or :data:`WORKSPACE_PROFILE` for the
                workspace-level one. Required, because a write always names one
                scope.
            upserts: Names and values to store as plain text.
            secrets: Names and values to store as secrets.
            deletes: Names to remove. The result reports an absent name, and the
                call does not raise.

        Returns:
            One result per name in the request. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            Conflict: Another change to the same scope is in progress
                (`variables_scope_locked`). A retry can succeed.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
            ValueError: Nothing to do, or a name appears in more than one of the
                three arguments, which has no defined outcome.
        """
        plain = dict(upserts or {})
        hidden = dict(secrets or {})
        removed = list(deletes or ())
        if not plain and not hidden and not removed:
            raise ValueError("pass upserts, secrets or deletes — one must be set")
        for label, first, second in (
            ("upserts and secrets", plain, hidden),
            ("upserts and deletes", plain, set(removed)),
            ("secrets and deletes", hidden, set(removed)),
        ):
            clash = sorted(set(first) & set(second))
            if clash:
                raise ValueError(
                    f"{clash} are in both {label}. Name each variable in one "
                    "argument only."
                )
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        return self._ctx.run(
            lambda t: t.change_variables(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                profile=profile,
                plain=plain,
                secret=hidden,
                deletes=removed,
            ),
            VariableChange._all_from_payload,
        )

    @overload
    def set(
        self: Variables[Sync],
        name: str,
        value: str,
        *,
        profile: str | None,
        secret: bool = False,
    ) -> VariableChange: ...

    @overload
    def set(
        self: Variables[Async],
        name: str,
        value: str,
        *,
        profile: str | None,
        secret: bool = False,
    ) -> Awaitable[VariableChange]: ...

    def set(
        self,
        name: str,
        value: str,
        *,
        profile: str | None,
        secret: bool = False,
    ) -> VariableChange | Awaitable[VariableChange]:
        """Store one variable.

        Args:
            name: The name of the variable.
            value: Its value.
            profile: The scope to write to, or :data:`WORKSPACE_PROFILE`.
            secret: Whether the runtime stores it as a secret. A read never
                returns a secret value.

        Returns:
            What the runtime did with it. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            Conflict: Another change to the same scope is in progress
                (`variables_scope_locked`). A retry can succeed.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        pair = {name: value}
        return self._ctx.run(
            lambda t: t.change_variables(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                profile=profile,
                plain={} if secret else pair,
                secret=pair if secret else {},
                deletes=(),
            ),
            _one_change,
        )

    @overload
    def delete(
        self: Variables[Sync], name: str, *, profile: str | None
    ) -> VariableChange: ...

    @overload
    def delete(
        self: Variables[Async], name: str, *, profile: str | None
    ) -> Awaitable[VariableChange]: ...

    def delete(
        self, name: str, *, profile: str | None
    ) -> VariableChange | Awaitable[VariableChange]:
        """Remove one variable.

        Args:
            name: The name of the variable.
            profile: The scope to remove it from, or :data:`WORKSPACE_PROFILE`.

        Returns:
            What the runtime did. An absent name comes back as
            :attr:`VariableChangeStatus.NOT_FOUND`, and the call does not raise.
            Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            Conflict: Another change to the same scope is in progress
                (`variables_scope_locked`). A retry can succeed.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        return self._ctx.run(
            lambda t: t.change_variables(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                profile=profile,
                plain={},
                secret={},
                deletes=(name,),
            ),
            _one_change,
        )

    @overload
    def get(self: Variables[Sync], name: str, *, profile: str | None) -> Variable: ...

    @overload
    def get(
        self: Variables[Async], name: str, *, profile: str | None
    ) -> Awaitable[Variable]: ...

    def get(self, name: str, *, profile: str | None) -> Variable | Awaitable[Variable]:
        """Return one variable from one scope.

        There is no single-variable endpoint, so the call reads the whole scope.

        Args:
            name: The name of the variable.
            profile: The scope to read, or :data:`WORKSPACE_PROFILE`.

        Returns:
            The variable. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: No variable of that name in that scope.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        return self._ctx.run(
            lambda t: t.list_variables(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                profile=KEEP if profile is None else profile,
                workspace=profile is None,
            ),
            lambda ctx, payload: _named(name, payload, ctx),
        )


def _one_change(ctx: _Ctx[Any], payload: UpdatedVariablesResponse) -> VariableChange:
    """Unwrap a single-name change.

    Args:
        ctx: The calling context.
        payload: The change response, which carries one result.

    Returns:
        That result.

    Raises:
        InvalidResponse: The runtime reported no result for the name.
    """
    changes = VariableChange._all_from_payload(ctx, payload)
    if not changes:
        raise InvalidResponse("the runtime reported no result for the change")
    return changes[0]


def _named(name: str, payload: WorkspaceVariablesResponse, ctx: _Ctx[Any]) -> Variable:
    """Pick one variable from a scope read.

    Args:
        name: The variable to find.
        payload: The scopes that the runtime returned.
        ctx: The calling context.

    Returns:
        The matching variable.

    Raises:
        NotFound: No variable of that name in the scope read.
    """
    for scope in VariableScope._all_from_payload(ctx, payload):
        for variable in scope.variables:
            if variable.name == name:
                return variable
    raise NotFound(EntityKind.VARIABLE, name)
