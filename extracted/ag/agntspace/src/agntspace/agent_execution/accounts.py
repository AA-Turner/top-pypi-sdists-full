"""Encrypted runtime credentials plus truthful entitlement/readiness state."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from agntspace.agent_execution.models import BillingKind


class AccountStatus(StrEnum):
    DISCONNECTED = "disconnected"
    CONNECTED_UNVERIFIED = "connected_unverified"
    READY = "ready"
    LOGIN_REQUIRED = "login_required"
    QUOTA_LIMITED = "quota_limited"
    INCOMPATIBLE = "incompatible"


@dataclass(frozen=True)
class AccountObservation:
    backend: str
    account_ref: str
    runtime_id: str
    runtime_version: str
    runtime_profile: str
    identity_verified: bool
    inference_verified: bool
    billing: BillingKind
    entitlement_status: str
    quota: dict[str, Any]
    evidence: str
    reason_code: str = ""
    model: str = ""


@dataclass(frozen=True)
class RuntimeAccount:
    backend: str
    account_ref: str
    status: AccountStatus
    entitlement_status: str
    billing: BillingKind
    runtime_id: str
    runtime_version: str
    runtime_profile: str
    quota: dict[str, Any]
    readiness_evidence: str
    reason_code: str
    generation: int
    verified_at: str | None
    model: str = ""


def _now() -> str:
    return datetime.now(UTC).isoformat()


class RuntimeAccountService:
    def __init__(
        self,
        db,
        credential_store,
        *,
        connection_lock: asyncio.Lock | None = None,
    ) -> None:  # noqa: ANN001
        self._db = db
        self._credentials = credential_store
        self._lock = connection_lock or asyncio.Lock()

    @staticmethod
    def credential_service(backend: str) -> str:
        return f"agent-runtime:{backend.strip().lower()}"

    async def connect(self, backend: str, credentials: dict[str, Any]) -> RuntimeAccount:
        backend = backend.strip().lower()
        if not backend or not credentials:
            raise ValueError("backend and credentials are required")
        service = self.credential_service(backend)
        self._credentials.set(service, dict(credentials))
        async with self._lock:
            now = _now()
            await self._db.execute(
                "INSERT INTO agent_execution_accounts "
                "(backend, status, entitlement_status, billing, credential_service, "
                "readiness_evidence, reason_code, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(backend) DO UPDATE SET status = excluded.status, "
                "entitlement_status = excluded.entitlement_status, billing = excluded.billing, "
                "credential_service = excluded.credential_service, "
                "readiness_evidence = excluded.readiness_evidence, "
                "reason_code = excluded.reason_code, generation = generation + 1, "
                "updated_at = excluded.updated_at, verified_at = NULL, account_ref = '', "
                "runtime_id = '', runtime_version = '', runtime_profile = '', model = '', "
                "quota_json = '{}'",
                (
                    backend,
                    AccountStatus.CONNECTED_UNVERIFIED.value,
                    "unknown",
                    BillingKind.UNKNOWN.value,
                    service,
                    "credentials-stored; inference-not-verified",
                    "verification_required",
                    now,
                ),
            )
            await self._db.commit()
        account = await self.get(backend)
        assert account is not None
        return account

    async def connect_external_runtime(self, backend: str) -> RuntimeAccount:
        """Register direct vendor-managed auth without collecting a credential."""
        backend = backend.strip().lower()
        if not backend:
            raise ValueError("backend is required")
        service = self.credential_service(backend)
        # The store contains only a non-secret ownership marker. Vendor login,
        # refresh tokens, and session credentials stay in the published CLI.
        self._credentials.set(service, {"auth_mode": "external_user_managed"})
        async with self._lock:
            now = _now()
            await self._db.execute(
                "INSERT INTO agent_execution_accounts "
                "(backend, status, entitlement_status, billing, credential_service, "
                "readiness_evidence, reason_code, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(backend) DO UPDATE SET status = excluded.status, "
                "entitlement_status = excluded.entitlement_status, billing = excluded.billing, "
                "credential_service = excluded.credential_service, "
                "readiness_evidence = excluded.readiness_evidence, "
                "reason_code = excluded.reason_code, generation = generation + 1, "
                "updated_at = excluded.updated_at, verified_at = NULL, account_ref = '', "
                "runtime_id = '', runtime_version = '', runtime_profile = '', model = '', "
                "quota_json = '{}'",
                (
                    backend,
                    AccountStatus.CONNECTED_UNVERIFIED.value,
                    "unknown",
                    BillingKind.UNKNOWN.value,
                    service,
                    "external-user-managed-auth; inference-not-verified",
                    "verification_required",
                    now,
                ),
            )
            await self._db.commit()
        account = await self.get(backend)
        assert account is not None
        return account

    async def record_observation(self, observation: AccountObservation) -> RuntimeAccount:
        backend = observation.backend.strip().lower()
        if not backend or not self._credentials.has(self.credential_service(backend)):
            raise ValueError("runtime credentials are not connected")
        if (
            observation.identity_verified
            and observation.inference_verified
            and bool(observation.model.strip())
            and observation.billing == BillingKind.SUBSCRIPTION
            and observation.entitlement_status == "eligible"
            and bool(observation.runtime_id.strip())
            and bool(observation.runtime_version.strip())
            and bool(observation.runtime_profile.strip())
        ):
            status = AccountStatus.READY
            reason = ""
        elif observation.reason_code == "quota_limited":
            status = AccountStatus.QUOTA_LIMITED
            reason = observation.reason_code
        elif observation.reason_code == "incompatible":
            status = AccountStatus.INCOMPATIBLE
            reason = observation.reason_code
        elif not observation.identity_verified:
            status = AccountStatus.LOGIN_REQUIRED
            reason = observation.reason_code or "identity_not_verified"
        elif observation.inference_verified and not observation.model.strip():
            status = AccountStatus.CONNECTED_UNVERIFIED
            reason = "runtime_model_not_verified"
        elif observation.inference_verified and (
            not observation.runtime_id.strip()
            or not observation.runtime_version.strip()
            or not observation.runtime_profile.strip()
        ):
            status = AccountStatus.CONNECTED_UNVERIFIED
            reason = observation.reason_code or "runtime_not_qualified"
        else:
            status = AccountStatus.CONNECTED_UNVERIFIED
            reason = observation.reason_code or "subscription_inference_not_verified"
        now = _now()
        async with self._lock:
            await self._db.execute(
                "UPDATE agent_execution_accounts SET account_ref = ?, status = ?, "
                "entitlement_status = ?, billing = ?, runtime_id = ?, runtime_version = ?, "
                "runtime_profile = ?, model = ?, quota_json = ?, readiness_evidence = ?, "
                "reason_code = ?, generation = generation + 1, updated_at = ?, verified_at = ? "
                "WHERE backend = ?",
                (
                    observation.account_ref,
                    status.value,
                    observation.entitlement_status,
                    observation.billing.value,
                    observation.runtime_id,
                    observation.runtime_version,
                    observation.runtime_profile,
                    observation.model,
                    json.dumps(observation.quota, sort_keys=True),
                    observation.evidence,
                    reason,
                    now,
                    now if observation.inference_verified else None,
                    backend,
                ),
            )
            await self._db.commit()
        account = await self.get(backend)
        assert account is not None
        return account

    async def record_runtime_failure(
        self,
        backend: str,
        reason_code: str,
        *,
        attempt_id: str = "",
    ) -> RuntimeAccount | None:
        """Project a classified live failure onto the selectable account state.

        Only failures that invalidate present readiness are handled here.
        Ordinary task failures and transient provider outages retain the last
        verified account observation; authentication, quota and compatibility
        failures must immediately stop the catalogue advertising the runtime
        as ready.
        """
        backend = backend.strip().lower()
        reason = reason_code.strip().lower()
        transition = {
            "auth_expired": (
                AccountStatus.LOGIN_REQUIRED,
                "unknown",
                "runtime-observed-auth-expired; sign-in-required",
                True,
            ),
            "auth_required": (
                AccountStatus.LOGIN_REQUIRED,
                "unknown",
                "runtime-observed-auth-required; sign-in-required",
                True,
            ),
            "quota_exhausted": (
                AccountStatus.QUOTA_LIMITED,
                "eligible",
                "runtime-observed-quota-exhausted",
                False,
            ),
            "runtime_incompatible": (
                AccountStatus.INCOMPATIBLE,
                "unknown",
                "runtime-observed-incompatible",
                True,
            ),
        }.get(reason)
        if not backend or transition is None:
            return await self.get(backend) if backend else None
        status, entitlement, evidence, clear_verification = transition
        async with self._lock:
            generation = None
            quota = {"status": "exhausted", "freshness": "live"}
            if attempt_id:
                cursor = await self._db.execute(
                    "SELECT a.metadata_json, (SELECT e.payload_json FROM agent_execution_events e "
                    "WHERE e.attempt_id = a.attempt_id AND e.kind = 'failed' AND e.reason_code = ? "
                    "ORDER BY e.sequence DESC LIMIT 1) FROM agent_execution_attempts a "
                    "WHERE a.attempt_id = ? AND a.backend_id = ?",
                    (reason, attempt_id, backend),
                )
                row = await cursor.fetchone()
                if row is None:
                    return None
                generation = json.loads(row[0]).get("runtime_account_generation")
                if type(generation) is not int:
                    return None
                reset = json.loads(row[1] or "{}").get("quota_resets_at")
                if isinstance(reset, str) and reset:
                    quota["resets_at"] = reset
            cursor = await self._db.execute(
                "UPDATE agent_execution_accounts SET status = ?, entitlement_status = ?, "
                "readiness_evidence = ?, reason_code = ?, generation = generation + 1, "
                "quota_json = COALESCE(?, quota_json), "
                "updated_at = ?, verified_at = CASE WHEN ? THEN NULL ELSE verified_at END "
                "WHERE backend = ? AND (? IS NULL OR generation = ?)",
                (
                    status.value,
                    entitlement,
                    evidence,
                    reason,
                    json.dumps(quota) if status == AccountStatus.QUOTA_LIMITED else None,
                    _now(),
                    clear_verification,
                    backend,
                    generation,
                    generation,
                ),
            )
            await self._db.commit()
        return await self.get(backend) if cursor.rowcount == 1 else None

    async def disconnect(self, backend: str) -> bool:
        backend = backend.strip().lower()
        service = self.credential_service(backend)
        existed = self._credentials.has(service)
        self._credentials.delete(service)
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_accounts SET status = ?, entitlement_status = ?, "
                "billing = ?, reason_code = ?, generation = generation + 1, "
                "updated_at = ?, verified_at = NULL, account_ref = '', runtime_id = '', "
                "runtime_version = '', runtime_profile = '', model = '', quota_json = '{}' "
                "WHERE backend = ?",
                (
                    AccountStatus.DISCONNECTED.value,
                    "unknown",
                    BillingKind.UNKNOWN.value,
                    "disconnected",
                    _now(),
                    backend,
                ),
            )
            await self._db.commit()
        return existed or cursor.rowcount == 1

    async def get(self, backend: str) -> RuntimeAccount | None:
        cursor = await self._db.execute(
            "SELECT backend, account_ref, status, entitlement_status, billing, runtime_id, "
            "runtime_version, runtime_profile, quota_json, readiness_evidence, reason_code, "
            "generation, verified_at, model FROM agent_execution_accounts WHERE backend = ?",
            (backend.strip().lower(),),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return RuntimeAccount(
            backend=str(row[0]),
            account_ref=str(row[1]),
            status=AccountStatus(str(row[2])),
            entitlement_status=str(row[3]),
            billing=BillingKind(str(row[4])),
            runtime_id=str(row[5]),
            runtime_version=str(row[6]),
            runtime_profile=str(row[7]),
            quota=json.loads(row[8] or "{}"),
            readiness_evidence=str(row[9]),
            reason_code=str(row[10]),
            generation=int(row[11]),
            verified_at=str(row[12]) if row[12] else None,
            model=str(row[13] or ""),
        )

    async def target_rows(
        self,
        *,
        model_by_backend: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        cursor = await self._db.execute(
            "SELECT backend FROM agent_execution_accounts ORDER BY backend"
        )
        backends = [str(row[0]) for row in await cursor.fetchall()]
        fallbacks = model_by_backend or {}
        for backend in backends:
            account = await self.get(backend)
            if account is None:
                continue
            model = account.model or fallbacks.get(backend, "")
            if not model:
                continue
            readiness = {
                AccountStatus.READY: "ready",
                AccountStatus.LOGIN_REQUIRED: "login_required",
                AccountStatus.QUOTA_LIMITED: "quota_limited",
                AccountStatus.INCOMPATIBLE: "incompatible",
                AccountStatus.DISCONNECTED: "login_required",
                AccountStatus.CONNECTED_UNVERIFIED: "unknown",
            }[account.status]
            rows.append({
                "backend": account.backend,
                "model": model,
                "runtime_id": account.runtime_id or account.backend,
                "version": account.runtime_version,
                "profile": account.runtime_profile,
                "account_ref": account.account_ref,
                "billing": account.billing.value,
                "readiness": readiness,
                "readiness_evidence": account.readiness_evidence,
                "reason_code": account.reason_code,
                "verified_at": account.verified_at,
                "quota": account.quota,
            })
        return rows

