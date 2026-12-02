"""Explicit ChatGPT-plan inference verification for Codex account readiness."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx

from agntspace.agent_execution.accounts import AccountObservation, RuntimeAccountService
from agntspace.agent_execution.models import BillingKind
from agntspace.agent_execution.siwc import TOKEN_SERVICE

MODELS_ENDPOINT = "https://api.openai.com/v1/models"
RESPONSES_ENDPOINT = "https://api.openai.com/v1/responses"


class SubscriptionVerificationError(RuntimeError):
    def __init__(self, reason_code: str, *, request_id: str = "") -> None:
        self.reason_code = reason_code
        self.request_id = request_id
        super().__init__(reason_code)


@dataclass(frozen=True)
class SubscriptionModel:
    slug: str
    display_name: str


class CodexSubscriptionVerifier:
    """List account models and prove one completed subscription inference."""

    def __init__(
        self,
        accounts: RuntimeAccountService,
        credential_store,  # noqa: ANN001
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._accounts = accounts
        self._credentials = credential_store
        self._transport = transport

    def _access_token(self) -> tuple[str, dict[str, Any]]:
        self._credentials.refresh_if_changed()
        record = self._credentials.get(TOKEN_SERVICE) or {}
        token = str(record.get("access_token") or "")
        scopes = set(record.get("scopes") or [])
        if record.get("auth_mode") != "siwc" or not token:
            raise SubscriptionVerificationError("login_required")
        if "chatgpt.tokens.use.direct" not in scopes:
            raise SubscriptionVerificationError("chatgpt_plan_permission_missing")
        return token, record

    @staticmethod
    def _headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    @staticmethod
    def _http_reason(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, dict) and error.get("code"):
            return str(error["code"])
        if response.status_code == 401:
            return "subscription_authentication_failed"
        if response.status_code == 403:
            return "subscription_permission_denied"
        if response.status_code == 429:
            return "subscription_quota_limited"
        if response.status_code >= 500:
            return "subscription_service_unavailable"
        return "subscription_request_failed"

    async def list_models(self) -> tuple[SubscriptionModel, ...]:
        token, _record = self._access_token()
        try:
            async with httpx.AsyncClient(timeout=30, transport=self._transport) as client:
                response = await client.get(MODELS_ENDPOINT, headers=self._headers(token))
        except httpx.HTTPError as exc:
            raise SubscriptionVerificationError("subscription_transport_error") from exc
        request_id = str(response.headers.get("x-request-id") or "")
        if not response.is_success:
            raise SubscriptionVerificationError(
                self._http_reason(response), request_id=request_id
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise SubscriptionVerificationError("model_catalog_malformed") from exc
        rows = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise SubscriptionVerificationError("model_catalog_malformed")
        models = tuple(
            SubscriptionModel(str(row["slug"]), str(row.get("display_name") or row["slug"]))
            for row in rows
            if isinstance(row, dict)
            and row.get("visibility") == "list"
            and isinstance(row.get("slug"), str)
            and row["slug"].strip()
        )
        if not models:
            raise SubscriptionVerificationError("no_subscription_models_available")
        return models

    async def verify(self, model: str) -> dict[str, Any]:
        model = model.strip()
        if not model:
            raise SubscriptionVerificationError("model_required")
        models = await self.list_models()
        if model not in {item.slug for item in models}:
            raise SubscriptionVerificationError("model_not_available")
        token, credential = self._access_token()
        completed: dict[str, Any] | None = None
        request_id = ""
        try:
            async with httpx.AsyncClient(timeout=90, transport=self._transport) as client:
                async with client.stream(
                    "POST",
                    RESPONSES_ENDPOINT,
                    headers={**self._headers(token), "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "input": [{
                            "role": "user",
                            "content": "Reply with exactly: AgntSpace connection verified.",
                        }],
                        "store": False,
                        "stream": True,
                    },
                ) as response:
                    request_id = str(response.headers.get("x-request-id") or "")
                    if not response.is_success:
                        body = await response.aread()
                        synthetic = httpx.Response(
                            response.status_code,
                            headers=response.headers,
                            content=body,
                        )
                        raise SubscriptionVerificationError(
                            self._http_reason(synthetic), request_id=request_id
                        )
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            event = json.loads(raw)
                        except json.JSONDecodeError as exc:
                            raise SubscriptionVerificationError(
                                "subscription_stream_malformed", request_id=request_id
                            ) from exc
                        event_type = str(event.get("type") or "")
                        if event_type == "response.failed":
                            error = (event.get("response") or {}).get("error") or {}
                            raise SubscriptionVerificationError(
                                str(error.get("code") or "subscription_response_failed"),
                                request_id=request_id,
                            )
                        if event_type == "response.incomplete":
                            raise SubscriptionVerificationError(
                                "subscription_response_incomplete", request_id=request_id
                            )
                        if event_type == "response.completed":
                            completed = event.get("response") or {}
        except SubscriptionVerificationError:
            raise
        except httpx.HTTPError as exc:
            raise SubscriptionVerificationError(
                "subscription_transport_error", request_id=request_id
            ) from exc
        if completed is None:
            raise SubscriptionVerificationError(
                "subscription_stream_ended_without_completion", request_id=request_id
            )
        observed_model = str(completed.get("model") or model)
        account = await self._accounts.record_observation(AccountObservation(
            backend="codex",
            account_ref=str(credential.get("email") or credential.get("subject") or ""),
            runtime_id="codex-app-server",
            runtime_version="",
            runtime_profile="",
            identity_verified=True,
            inference_verified=True,
            billing=BillingKind.SUBSCRIPTION,
            entitlement_status="eligible",
            quota={"status": "available", "freshness": "completed-inference"},
            evidence="siwc-response.completed; Windows isolation not yet qualified",
            reason_code="isolation_not_qualified",
            model=observed_model,
        ))
        return {
            "inference_verified": True,
            "ready": account.status.value == "ready",
            "model": observed_model,
            "request_id": request_id,
            "next_gate": "windows_isolation" if account.status.value != "ready" else "none",
        }
